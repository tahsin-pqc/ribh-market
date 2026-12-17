import { COUNTRIES, ID, noonImage, ORIGIN, securityHeaders } from '../_lib/security.js';

// GET /s/<slug> — one demo store, rendered from KV.
//
// The page is a preview: it shows the store name the visitor typed and the products
// they picked, at the merchant's own price, in the store's own look. It has no cart,
// no checkout and no buy button, and it says so plainly.

const MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];

const esc = (s) =>
  String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

function money(n) {
  const v = Number(n);
  if (!Number.isFinite(v)) return '';
  const [int, frac] = v.toFixed(2).replace(/\.00$/, '').split('.');
  const grouped = int.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  return frac ? grouped + '.' + frac : grouped;
}

function arabicDate(iso) {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return '';
  return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
}

function notFound() {
  const html = `<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>المتجر مش موجود — رِبح</title>
<link rel="stylesheet" href="/assets/style.css">
</head>
<body>
<header class="top"><div class="top-in">
  <a class="brand" href="/"><b>رِبح</b><span>سوق مختار</span></a>
  <nav class="countries" aria-label="البلد"><a href="/">السوق</a><a href="/demo">اعمل متجرك</a></nav>
</div></header>
<main><div class="wrap" style="padding:64px 20px">
  <h1 style="font-size:30px;margin:0 0 12px">المتجر ده مش موجود</h1>
  <p style="color:#6C736B;margin:0 0 24px">يمكن اللينك غلط، أو المتجر ده لسه ما اتعملش.</p>
  <a class="buy" style="display:inline-block" href="/demo">اعمل متجر تجريبي</a>
</div></main>
</body></html>`;
  return new Response(html, {
    status: 404,
    headers: { ...securityHeaders, 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' },
  });
}

function expired(rec, slug) {
  const name = esc(rec.name || '');
  const when = rec.exp ? arabicDate(rec.exp) : '';
  const html = `<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>المتجر ده انتهت صلاحيته — رِبح</title>
<link rel="stylesheet" href="/assets/style.css">
</head>
<body>
<header class="top"><div class="top-in">
  <a class="brand" href="/"><b>رِبح</b><span>سوق مختار</span></a>
  <nav class="countries" aria-label="البلد"><a href="/">السوق</a><a href="/demo">اعمل متجرك</a></nav>
</div></header>
<main><div class="wrap" style="padding:64px 20px">
  <p style="display:inline-block;background:#F6E7C2;color:#7A5A14;border-radius:999px;padding:6px 13px;font-size:12px;margin:0 0 16px">نسخة تجريبية · انتهت</p>
  <h1 style="font-size:30px;margin:0 0 12px">${name ? name + ' — ' : ''}المتجر ده انتهت صلاحيته</h1>
  <p style="color:#6C736B;margin:0 0 8px;max-width:60ch">المتاجر التجريبية على رِبح بتفضل شغالة ٣٠ يوم${when ? ' (ده كان شغال لحد ' + esc(when) + ')' : ''}، وبعد كده بتتقفل لوحدها.</p>
  <p style="color:#6C736B;margin:0 0 24px;max-width:60ch">لو عايز متجر تاني، اعمله في دقيقة من نفس الصفحة.</p>
  <a class="buy" style="display:inline-block" href="/demo">اعمل متجر جديد</a>
</div></main>
</body></html>`;
  return new Response(html, {
    status: 410,
    headers: { ...securityHeaders, 'content-type': 'text/html; charset=utf-8', 'cache-control': 'public, max-age=60', 'x-robots-tag': 'noindex' },
  });
}

function card(p) {
  return `<a class="card in" href="/p/${esc(p.cc || '')}/${esc(p.id)}/">
  <div class="thumb"><img loading="lazy" decoding="async" src="${esc(p.image)}" alt="${esc(p.title)}"></div>
  <div class="card-body">
    <div class="tags">${p.category ? `<span class="tag">${esc(p.category)}</span>` : ''}</div>
    <h3 class="title">${esc(p.title)}</h3>
    <p class="merchant">${esc(p.seller || '')}</p>
    <div class="price-row"><span class="price">${money(p.price)} <i>${esc(p.cur)}</i></span></div>
  </div>
</a>`;
}

function page(rec, slug, origin) {
  const products = rec.products.slice(0, 5)
    .filter(p => p && typeof p.id === 'string' && ID.test(p.id) && noonImage(p.image))
    .map(p => ({ ...p, cc: rec.cc }));
  const first = products[0] || {};
  const share = `${origin}/s/${slug}`;
  const title = `${rec.name} — متجر تجريبي على رِبح`;
  const desc = `متجر تجريبي معمول على رِبح: ${rec.name}، فيه ${products.length} منتجات من كتالوج رِبح بأسعار المتاجر زي ما هي. المتجر ده للعرض بس ومش بيبيع.`;
  const when = arabicDate(rec.created);
  const until = rec.exp ? arabicDate(rec.exp) : '';

  const cards = products.map(card).join('\n');

  return `<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#F7F6F1">
<meta name="robots" content="noindex, follow">
<title>${esc(title)}</title>
<meta name="description" content="${esc(desc)}">
<link rel="canonical" href="${esc(share)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="رِبح">
<meta property="og:locale" content="ar_AR">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(desc)}">
<meta property="og:url" content="${esc(share)}">
${first.image ? `<meta property="og:image" content="${esc(first.image)}">` : ''}
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/assets/style.css">
<style>
.store-head{padding:38px 0 6px}
.store-kicker{display:inline-flex;align-items:center;gap:8px;font-size:12px;letter-spacing:.04em;color:#7A5A14;background:var(--gold-soft);border-radius:999px;padding:6px 13px;margin:0 0 16px}
.store-head h1{font-family:var(--display);font-weight:700;font-size:clamp(28px,6vw,44px);line-height:1.25;margin:0 0 10px;color:var(--ink)}
.store-sub{color:var(--muted);margin:0 0 22px;font-size:15px;max-width:62ch}
.demo-note{background:var(--paper);border:1px solid var(--line);border-inline-start:3px solid var(--gold);border-radius:14px;padding:14px 16px;margin:0 0 30px;font-size:14.5px;color:var(--ink)}
.demo-note b{color:var(--green-deep)}
.store-grid{padding-bottom:8px}
.store-foot-note{color:var(--muted);font-size:13.5px;margin:22px 0 0;max-width:70ch}
.cta{background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);padding:26px 22px;margin:34px 0 10px;text-align:center}
.cta h2{font-family:var(--display);font-size:24px;margin:0 0 8px}
.cta p{color:var(--muted);margin:0 0 16px;font-size:14.5px}
.cta a{display:inline-block;background:var(--green);color:#fff;border-radius:999px;padding:12px 26px;font-weight:600;transition:background .18s ease}
.cta a:hover{background:var(--green-deep)}
</style>
</head>
<body>
<header class="top"><div class="top-in">
  <a class="brand" href="/"><b>رِبح</b><span>سوق مختار</span></a>
  <nav class="countries" aria-label="البلد"><a href="/">السوق</a><a href="/demo">اعمل متجرك</a></nav>
</div></header>
<main><div class="wrap">
  <div class="store-head">
    <p class="store-kicker">نسخة تجريبية · للعرض بس</p>
    <h1>${esc(rec.name)}</h1>
    <p class="store-sub">متجر تجريبي اتعمل على رِبح${when ? ' في ' + esc(when) : ''}، فيه ${products.length} ${products.length === 1 ? 'منتج' : 'منتجات'} من كتالوج رِبح. الأسعار والصور من المتاجر نفسها زي ما هي.</p>
  </div>
  <div class="demo-note"><b>المتجر ده ديمو، مش متجر شغّال.</b> مش بيبيع، ومش بياخد أوردرات ولا فلوس، ومفيش فيه سلة ولا دفع. المنتجات بتوديك على صفحتها عند المتجر الأصلي، والشراء لو حبيت بيحصل هناك وبس.</div>
  <div class="grid store-grid">
${cards}
  </div>
  <p class="store-foot-note">السعر اللي مكتوب هنا هو اللي كان على صفحة المتجر وقت ما اتعمل المتجر ده، وممكن يتغير عند المتجر في أي وقت. السعر المعتمد هو اللي على صفحة المتجر وقت الشراء.${until ? ' والمتجر ده بيفضل شغال لحد ' + esc(until) + '، وبعد كده بيتقفل لوحده.' : ''}</p>
  <section class="cta">
    <h2>عايز متجرك انت كمان؟</h2>
    <p>اكتب اسم متجرك، اختار لحد ٥ منتجات، وهتطلعلك صفحة زي دي على لينك خاص بيك. من غير تسجيل ولا إيميل.</p>
    <a href="/demo">اعمل متجرك التجريبي</a>
  </section>
</div></main>
<footer class="foot"><div class="wrap">
  <div class="row"><b>رِبح</b><span>سوق بيجمع منتجات من متاجر حقيقية، وكل منتج بيوديك على صفحته عند المتجر. مش بنبيع ومش بنشحن.</span></div>
  <div class="row"><b>المتاجر التجريبية</b><span>صفحة عرض بس: مفيش بيع، ومفيش أوردرات، ومفيش دفع.</span></div>
</div></footer>
</body></html>`;
}

export async function onRequestGet(context) {
  const { params, env } = context;
  const slug = String((params && params.slug) || '').toLowerCase();
  if (!/^[a-z0-9-]{3,40}$/.test(slug)) return notFound();
  if (!env.HITS) return notFound();
  const raw = await env.HITS.get('demo:' + slug);
  if (!raw) return notFound();
  let rec;
  try {
    rec = JSON.parse(raw);
  } catch (e) {
    return notFound();
  }
  if (!rec || typeof rec.name !== 'string' || !rec.name || !COUNTRIES.has(rec.cc) || !Array.isArray(rec.products) || !rec.products.length) return notFound();
  // Records written before expiry existed fall back to 30 days from creation.
  const expires = rec.exp ? Date.parse(rec.exp) : Date.parse(rec.created) + 30 * 86400000;
  if (!Number.isFinite(expires)) return notFound();
  const exp = new Date(expires).toISOString();
  if (expires < Date.now()) return expired({ ...rec, exp }, slug);
  rec = { ...rec, exp };
  return new Response(page(rec, slug, ORIGIN), {
    headers: {
      ...securityHeaders,
      'content-type': 'text/html; charset=utf-8',
      'cache-control': 'public, max-age=300',
      'x-robots-tag': 'noindex',
    },
  });
}
