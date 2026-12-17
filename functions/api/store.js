import { allowBurst, cataloguePage, COUNTRIES, ID, limitedText, noonImage, ORIGIN, ownerStatus, sameOriginPost, json } from '../_lib/security.js';
import { boundedList, isDemo } from '../_lib/kv.js';

// POST /api/store — builds one demo store from the live catalogue.
//
// A demo store is a preview, not a shop: it holds a name, a country and up to five
// products copied out of the same catalogue the real store reads, with the merchant's
// own price and image. Nothing is invented here. If a chosen product's page or image
// cannot be read, the whole request fails and nothing is written: a demo store that
// silently loses a product would look like a broken shop.
//
// Storage: Workers KV (the HITS namespace, keys under the "demo:" prefix).
// Limits: 3 stores per visitor per day, 6 per network per day, 500 stores in total.

const TOTAL_CAP = 500;
const LIFE_DAYS = 30;   // a demo store is live for this long
const KEEP_DAYS = 45;   // the record outlives it so the page can say it expired
const PER_VISITOR_PER_DAY = 3;
const PER_NETWORK_PER_DAY = 6;
const MAX_PRODUCTS = 5;
const NAME_MAX = 40;
const MAX_BODY_BYTES = 2048;
const MAX_PRODUCT_BYTES = 192 * 1024;
const NOON_HEADERS = { accept: 'image/*' };
const CUR = { eg: 'ج.م', ae: 'د.إ' };
const CC_NAME = { eg: 'مصر', ae: 'الإمارات' };

const today = () => new Date().toISOString().slice(0, 10);

function cleanName(raw) {
  if (typeof raw !== 'string') return '';
  const s = raw.replace(/[\u0000-\u001f\u007f\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, ' ').replace(/\s+/g, ' ').trim();
  return s.slice(0, NAME_MAX);
}

function visitorId(request) {
  const cookie = request.headers.get('cookie') || '';
  const m = cookie.match(/(?:^|;\s*)rbv=([A-Za-z0-9-]{8,40})/);
  return m ? m[1] : '';
}

async function networkHash(request) {
  const ip = request.headers.get('cf-connecting-ip') || '';
  if (!ip) return '';
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode('rbh-demo-v1|' + ip));
  return [...new Uint8Array(buf)]
    .slice(0, 8)
    .map((b) => b.toString(16).padStart(2, '0'))
    .join('');
}

// How many demo stores are stored right now. Counted from the keys rather than a
// running counter, so a store that has expired and been dropped by KV frees its slot
// and the 500 cap can never be exhausted permanently by abandoned demos.
async function countStores(env) {
  // Quota decision must not proceed with a partial view of KV.
  const keys = await boundedList(env.HITS, 'demo:', isDemo, 6);
  return keys?.length ?? TOTAL_CAP;
}

async function bump(env, key, ttl) {
  const cur = parseInt((await env.HITS.get(key)) || '0', 10);
  const opts = ttl ? { expirationTtl: ttl } : {};
  await env.HITS.put(key, String(cur + 1), opts);
  return cur + 1;
}

function rand(n) {
  const alphabet = 'abcdefghijkmnpqrstuvwxyz23456789';
  const bytes = crypto.getRandomValues(new Uint8Array(n));
  let out = '';
  for (let i = 0; i < n; i++) out += alphabet[bytes[i] % alphabet.length];
  return out;
}

function latinSlug(name) {
  return name
    .normalize('NFKD')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 20);
}

async function makeSlug(env, name) {
  const base = latinSlug(name) || 'store';
  for (let i = 0; i < 5; i++) {
    const slug = base + '-' + rand(5);
    if (!(await env.HITS.get('demo:' + slug))) return slug;
  }
  return 'store-' + rand(9);
}

// Read one product from its own page on the live store. That page is generated from
// the same catalogue data the real store uses, so the price here is the merchant's
// price as the store itself shows it — never a number computed on the side.
async function readProduct(env, cc, id) {
  let res;
  try {
    res = await cataloguePage(env, cc, id);
  } catch (e) {
    return { error: 'مش قادر أفتح صفحة المنتج دلوقتي. جرّب تاني بعد شوية.' };
  }
  if (!res) {
    return { error: `المنتج (${id}) مش موجود في كتالوج ${CC_NAME[cc]}، فمش هينفع أحطه في المتجر.` };
  }
  let html;
  try { html = await limitedText(res, MAX_PRODUCT_BYTES); } catch { return { error: 'صفحة المنتج مش مقروءة.' }; }
  const m = html.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/);
  if (!m) return { error: `صفحة المنتج (${id}) مش مكتملة، فمش هينفع أحطه في المتجر.` };
  let ld;
  try {
    ld = JSON.parse(m[1]);
  } catch (e) {
    return { error: `صفحة المنتج (${id}) فيها بيانات مش مقروءة.` };
  }
  if (ld?.['@type'] !== 'Product' || ld.sku !== id) {
    return { error: `صفحة المنتج (${id}) بتشاور على منتج تاني.` };
  }
  const title = typeof ld.name === 'string' ? ld.name.trim() : '';
  const imageUrl = noonImage(Array.isArray(ld.image) ? ld.image[0] : ld.image);
  if (imageUrl && !imageUrl.searchParams.has('width')) imageUrl.searchParams.set('width', '600');
  const image = imageUrl?.href;
  const offer = (ld.offers && (Array.isArray(ld.offers) ? ld.offers[0] : ld.offers)) || {};
  // The catalogue writes thousands with commas ("8,950"), so read the digits rather
  // than trusting Number() with the raw string.
  const price = Number(
    String(offer.price == null ? '' : offer.price)
      .replace(/[\u0660-\u0669]/g, (d) => String(d.charCodeAt(0) - 0x0660))
      .replace(/[^0-9.]/g, '')
  );
  const seller = (offer.seller && offer.seller.name) || '';
  if (!title || !image || !Number.isFinite(price) || price <= 0) {
    return { error: `بيانات المنتج (${id}) ناقصة: الاسم أو الصورة أو السعر مش موجودين.` };
  }
  const specs = (html.match(/<p class="specs">([^<]*)<\/p>/) || [])[1] || '';
  const parts = specs.split('·').map((s) => s.trim()).filter(Boolean);
  const category = parts.length > 1 ? parts[parts.length - 1] : '';

  // The image must actually load, or the store would show a broken shop.
  let ok = false;
  try {
    const head = await fetch(image, { method: 'HEAD', headers: NOON_HEADERS, redirect: 'error', signal: AbortSignal.timeout(5000) });
    const type = head.headers.get('content-type') || '';
    ok = head.ok && type.startsWith('image/');
    if (!ok) {
      const get = await fetch(image, { headers: { ...NOON_HEADERS, range: 'bytes=0-2047' }, redirect: 'error', signal: AbortSignal.timeout(5000) });
      ok = get.ok && (get.headers.get('content-type') || '').startsWith('image/');
      if (get.body) await get.body.cancel().catch(() => {});
    }
  } catch (e) {
    ok = false;
  }
  if (!ok) {
    return { error: `صورة المنتج (${title.slice(0, 40)}) مش فاتحة، فمش هينفع أحطه في المتجر.` };
  }

  return { id, title, image, price, cur: CUR[cc], seller, category };
}

export async function onRequestPost(context) {
  const { request, env } = context;
  if (!env.HITS) return json({ error: 'التخزين مش مربوط دلوقتي، فمش هقدر أعمل متجر.' }, 501);

  if (!sameOriginPost(request)) return json({ error: 'الطلب لازم ييجي من رِبح.' }, 403);
  if (!/^application\/json(?:\s*;|$)/i.test(request.headers.get('content-type') || '')) return json({ error: 'الطلب لازم يبقى JSON.' }, 415);
  if (!await allowBurst(request, env, 'demo', 8, 60)) return json({ error: 'طلبات كتير. جرّب بعد دقيقة.' }, 429, { 'Retry-After': '60' });
  let body;
  try {
    body = JSON.parse(await limitedText(request, MAX_BODY_BYTES));
  } catch (e) {
    if (e instanceof RangeError) return json({ error: 'الطلب كبير زيادة.' }, 413);
    return json({ error: 'الطلب مش مفهوم.' }, 400);
  }
  if (!body || Object.getPrototypeOf(body) !== Object.prototype || Object.keys(body).some(key => !['name', 'cc', 'ids'].includes(key))) {
    return json({ error: 'الطلب مش مفهوم.' }, 400);
  }

  const name = cleanName(body && body.name);
  if (!name) return json({ error: `اكتب اسم المتجر (لحد ${NAME_MAX} حرف).` }, 400);

  const { cc, ids } = body;
  if (!COUNTRIES.has(cc) || !Array.isArray(ids) || !ids.length || ids.length > MAX_PRODUCTS ||
      new Set(ids).size !== ids.length || !ids.every(id => typeof id === 'string' && ID.test(id))) {
    return json({ error: 'اختار من منتج واحد لحد خمسة منتجات مختلفة من الكتالوج.' }, 400);
  }

  const day = today();
  const vid = visitorId(request);
  const net = await networkHash(request);

  const total = await countStores(env);
  if (total >= TOTAL_CAP) {
    return json({ error: 'وصلنا للحد الأقصى للمتاجر التجريبية دلوقتي. جرّب تاني بعد شوية.' }, 429);
  }
  if (vid) {
    const mine = parseInt((await env.HITS.get(`demo:v:${vid}:${day}`)) || '0', 10);
    if (mine >= PER_VISITOR_PER_DAY) {
      return json({ error: `عملت ${PER_VISITOR_PER_DAY} متاجر تجريبية النهاردة. جرّب بكرة.` }, 429);
    }
  }
  if (net) {
    const fromNet = parseInt((await env.HITS.get(`demo:ip:${net}:${day}`)) || '0', 10);
    if (fromNet >= PER_NETWORK_PER_DAY) {
      return json({ error: 'فيه متاجر كتير اتعملت من الشبكة دي النهاردة. جرّب بكرة.' }, 429);
    }
  }

  const picked = [];
  for (const id of ids) {
    const p = await readProduct(env, cc, id);
    if (p.error) return json({ error: p.error }, 400);
    picked.push(p);
  }

  const slug = await makeSlug(env, name);
  const created = new Date();
  const record = {
    v: 2,
    name,
    cc,
    created: created.toISOString(),
    exp: new Date(created.getTime() + LIFE_DAYS * 86400000).toISOString(),
    src: (await ownerStatus(request, env)) === 200 ? 'owner' : '',
    products: picked,
  };
  await env.HITS.put('demo:' + slug, JSON.stringify(record), { expirationTtl: KEEP_DAYS * 86400 });

  // Count this store against the visitor too, including a visitor who arrived without
  // a cookie: otherwise the first store of every new visitor would go uncounted.
  const countedVid = vid || crypto.randomUUID();
  await bump(env, `demo:v:${countedVid}:${day}`, 172800);
  if (net) await bump(env, `demo:ip:${net}:${day}`, 172800);

  const cookie = vid
    ? null
    : `rbv=${countedVid}; Path=/; Max-Age=31536000; HttpOnly; Secure; SameSite=Lax`;

  const headers = cookie ? { 'set-cookie': cookie } : {};
  return json({ slug, url: `${ORIGIN}/s/${slug}`, name, products: picked.length, exp: record.exp }, 200, headers);
}

export async function onRequestGet() {
  return json({ error: 'الطريقة دي مش مدعومة.' }, 405);
}
