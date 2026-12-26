/* Progressive enhancement for the server-rendered catalogue.
   One script for four surfaces: the catalogue (home + category), the product
   page, the saved list, and the header badge that all of them share. */
(() => {
  'use strict';

  /* A static page bakes the day it was built into a freshness word like «امبارح».
     The label has to be true on the day the visitor reads it, not the day the build
     ran, so every freshness word carries the product's own check date and is rewritten
     here against the visitor's today. The date is never inferred from the word. */
  const DAY_MS = 86400000;
  const dayDiff = iso => {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || '');
    if (!m) return null;
    const read = new Date(+m[1], +m[2] - 1, +m[3]);
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    return Math.round((today - read) / DAY_MS);
  };
  const relWord = days =>
    days <= 0 ? 'النهاردة' : days === 1 ? 'امبارح' : days === 2 ? 'قبل يومين' :
    days <= 10 ? `قبل ${days} أيام` : null;

  const refreshFreshness = () => {
    /* The .rel label is the date the price was read, printed by the generator, and
       it is not rewritten here: a word like «امبارح» is only true while the build
       and the reader agree on the day, and on 26 December 2026 «النهاردة» on a
       page built the day before meant 25 December. */
    document.querySelectorAll('.verified-pill[data-verified]').forEach(el => {
      const days = dayDiff(el.dataset.verified);
      if (days === null || days < 1) return;
      const merchant = el.dataset.merchant || '';
      if (days > 2) {
        // past 72h a chip of any colour is decoration: say it in a sentence instead
        const p = document.createElement('p');
        p.className = 'price-age is-old';
        p.textContent = `السعر ده اتأكدنا منه ${el.dataset.date || ''} — ${relWord(days) || el.dataset.date || ''}.`
          + ' ممكن يكون اتغير، والسعر الحالي على نون.';
        el.replaceWith(p);
        return;
      }
      el.classList.add('is-stale');
      // the build already prints the warning on a pill it knew was stale; only a
      // pill that was green when the page was built needs it added here
      if (!el.dataset.noted && !/ممكن يكون اتغير/.test(el.textContent)) {
        const note = document.createElement('span');
        note.textContent = ` — السعر ممكن يكون اتغير عند ${merchant}`;
        el.appendChild(note);
      }
      el.dataset.noted = '1';
    });
  };

  const HEART = '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20s-7-4.35-7-9.5A3.9 3.9 0 0 1 12 7.6 3.9 3.9 0 0 1 19 10.5c0 5.15-7 9.5-7 9.5Z"/></svg>';
  const SAVED_KEY = 'ribh:saved:v1';
  const SEEN_KEY = 'ribh:seen:v1';
  const CMP_KEY = 'ribh:cmp:v1';
  const MAX_CMP = 3;
  const MAX_SAVED = 200, MAX_SEEN = 12;

  const h = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const store = {
    get(key, fallback) {
      try { const raw = localStorage.getItem(key); return raw ? JSON.parse(raw) : fallback; }
      catch (_) { return fallback; }
    },
    set(key, value) {
      try { localStorage.setItem(key, JSON.stringify(value)); return true; }
      catch (_) { return false; }
    },
    drop(key) { try { localStorage.removeItem(key); } catch (_) {} }
  };
  /* How people actually type a brand in Arabic, against how the shop titles spell it.
     One line per brand: add a line when you meet a spelling this table misses.
     Anything not in this table is left alone and falls through to the fuzzy search,
     so a missing brand costs a worse result, never a wrong one. */
  const BRAND_ALIASES = {
    'ريلمي': 'realme', 'ريال مي': 'realme', 'اوبو': 'oppo', 'فيفو': 'vivo',
    'شاومي': 'xiaomi', 'شياومي': 'xiaomi', 'ريدمي': 'redmi', 'بوكو': 'poco',
    /* a value may list more than one spelling, separated by | : titles spell
       Samsung phones either "Samsung" or "Galaxy", so both are the same brand */
    'سامسونج': 'samsung|galaxy', 'سامسونغ': 'samsung|galaxy', 'جالاكسي': 'galaxy',
    'ايفون': 'iphone', 'أيفون': 'iphone', 'ابل': 'apple', 'أبل': 'apple', 'ايباد': 'ipad',
    'هواوي': 'huawei', 'هونر': 'honor', 'انفينكس': 'infinix', 'تكنو': 'tecno',
    'نوكيا': 'nokia', 'ون بلس': 'oneplus', 'موتورولا': 'motorola', 'لينوفو': 'lenovo',
    'ديل': 'dell', 'اسوس': 'asus', 'اسر': 'acer', 'اتش بي': 'hp', 'ابل ماك': 'macbook',
    'انكر': 'anker', 'بيزوس': 'baseus', 'يوجرين': 'ugreen', 'لوجيتك': 'logitech',
    'سوني': 'sony', 'جيه بي ال': 'jbl', 'جي بي ال': 'jbl', 'فيليبس': 'philips',
    'براون': 'braun', 'تيفال': 'tefal', 'مولينكس': 'moulinex', 'كينوود': 'kenwood',
    'بوش': 'bosch', 'كاسيو': 'casio', 'جيرمن': 'garmin', 'دايسون': 'dyson',
    'نايك': 'nike', 'اديداس': 'adidas', 'بوما': 'puma', 'كروكس': 'crocs',
    'ايكيا': 'ikea', 'نيفيا': 'nivea', 'جيرنييه': 'garnier', 'لوريال': 'loreal',
    'مايبيلين': 'maybelline', 'دوف': 'dove', 'برسيل': 'persil', 'اريال': 'ariel'
  };
  const AR_DIGITS = {'٠':'0','١':'1','٢':'2','٣':'3','٤':'4','٥':'5','٦':'6','٧':'7','٨':'8','٩':'9'};
  const norm = s => {
    let text = String(s).toLowerCase()
      .replace(/[\u064b-\u065f\u0670\u0640]/g, '').replace(/[أإآٱ]/g, 'ا')
      .replace(/ى/g, 'ي').replace(/ة/g, 'ه')
      .replace(/[٠-٩]/g, d => AR_DIGITS[d])
      .replace(/[^\w\u0600-\u06ff\s]/g, ' ')
      .replace(/\s+/g, ' ').trim();
    /* two-word aliases first, then single words */
    for (const [arabic, latin] of Object.entries(BRAND_ALIASES)) {
      if (arabic.includes(' ') && text.includes(arabic)) text = text.split(arabic).join(latin);
    }
    return text.split(' ').map(word => (BRAND_ALIASES[word] || word).split('|')[0]).join(' ').trim();
  };
  /* every spelling that means the same brand, so a query word can match a title
     that spells the brand the other way */
  const SAME_BRAND = (() => {
    const map = {};
    for (const value of Object.values(BRAND_ALIASES)) {
      const parts = value.split('|');
      if (parts.length > 1) parts.forEach(part => { map[part] = parts; });
    }
    return map;
  })();
  /* how well one product's normalized text answers a normalized query, or -1
     when it does not answer it at all */
  const matchScore = (text, needle, words) => {
    let score = text.includes(needle) ? 14 : 0;
    for (const word of words) {
      let best = -1;
      for (const alt of (SAME_BRAND[word] || [word])) {
        const at = text.indexOf(alt);
        if (at >= 0 && (best < 0 || at < best)) best = at;
      }
      if (best < 0) return -1;
      score += best === 0 ? 8 : (text[best - 1] === ' ' ? 3 : 1);
    }
    return score;
  };
  const month = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر'];
  const day = iso => {
    const m = typeof iso === 'string' && /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
    return (m && month[+m[2] - 1]) ? `${+m[3]} ${month[+m[2] - 1]}` : '';
  };
  const currency = cc => cc === 'eg' ? 'ج.م' : 'د.إ';
  const merchantOf = cc => cc === 'eg' ? 'نون مصر' : 'نون الإمارات';
  const fmt = new Intl.NumberFormat('en-US', {maximumFractionDigits: 2});
  const fmtNum = n => fmt.format(n);
  const discount = r => r[3] > 0 && r[2] > 0 && r[3] > r[2] ? (1 - r[2] / r[3]) * 100 : 0;

  /* ---------- compare tray ---------- */
  const readCmp = () => {
    const list = store.get(CMP_KEY, []);
    return Array.isArray(list) ? list.filter(x => x && x.sku).slice(0, MAX_CMP) : [];
  };
  const inCmp = sku => readCmp().some(x => x.sku === sku);
  function cmpItem(node) {
    const link = node.querySelector('.card-hit') || node.querySelector('a[href]') || node;
    const img = node.querySelector('.thumb img');
    const title = node.querySelector('.title') || node.querySelector('.res-t') || node.querySelector('h1');
    const owner = node.closest('[data-cc]') || node;
    return {
      sku: node.dataset.sku,
      t: title ? title.textContent.trim() : '',
      p: Number(node.dataset.price) || 0,
      old: Number(node.dataset.old) || 0,
      i: img ? img.getAttribute('src') : '',
      c: node.dataset.cat || '',
      b: node.dataset.brand || '',
      href: link ? link.getAttribute('href') : '',
      cc: owner.dataset ? (owner.dataset.cc || 'eg') : 'eg'
    };
  }
  function toggleCmp(node) {
    const sku = node.dataset.sku;
    if (!sku) return;
    let list = readCmp();
    if (list.some(x => x.sku === sku)) list = list.filter(x => x.sku !== sku);
    else {
      if (list.length >= MAX_CMP) list = list.slice(1);
      list.push(cmpItem(node));
    }
    store.set(CMP_KEY, list);
    paintCmp();
    paintCompareButtons(document);
    return inCmp(sku);
  }
  function paintCompareButtons(root) {
    (root || document).querySelectorAll('[data-sku]').forEach(node => {
      const button = node.querySelector('.cmp') || node.querySelector('[data-compare]');
      if (!button) return;
      const on = inCmp(node.dataset.sku);
      button.setAttribute('aria-pressed', String(on));
      button.classList.toggle('on', on);
    });
  }
  function paintCmp() {
    const list = readCmp();
    let bar = document.getElementById('cmp-tray');
    if (!list.length) {
      if (bar) bar.remove();
      return;
    }
    if (!bar) {
      bar = document.createElement('div');
      bar.id = 'cmp-tray';
      bar.className = 'cmp-tray';
      document.body.appendChild(bar);
    }
    bar.innerHTML = `<span class="cmp-count">مقارنة <bdi>${list.length}</bdi>/${MAX_CMP}</span>` +
      `<button class="cmp-open" type="button">قارن</button>` +
      `<button class="cmp-clear" type="button" aria-label="امسح المقارنة">×</button>`;
    document.body.classList.add('has-tray');
  }
  function compareDialog() {
    const list = readCmp();
    if (!list.length) return;
    let dialog = document.getElementById('cmp-dialog');
    if (!dialog) {
      dialog = document.createElement('dialog');
      dialog.id = 'cmp-dialog';
      document.body.appendChild(dialog);
    }
    const cc = list[0].cc || 'eg';
    const cheapest = Math.min(...list.filter(x => x.p > 0).map(x => x.p));
    const rows = [
      ['السعر', it => it.p > 0 ? `<bdi>${fmtNum(it.p)}</bdi> ${currency(it.cc || cc)}${it.p === cheapest && list.length > 1 ? ' <span class="cmp-best">الأرخص</span>' : ''}` : 'عند المتجر'],
      ['قبل الخصم', it => it.old > it.p ? `<bdi>${fmtNum(it.old)}</bdi> ${currency(it.cc || cc)}` : '—'],
      ['الخصم', it => it.old > it.p ? `${Math.round((1 - it.p / it.old) * 100)}%` : '—'],
      ['الماركة', it => it.b ? h(it.b[0].toUpperCase() + it.b.slice(1)) : '—'],
      ['القسم', it => h(it.c || '—')]
    ];
    dialog.innerHTML = `<form method="dialog" class="cmp-head"><h2>مقارنة</h2><button class="cmp-close" type="button" aria-label="اقفل">×</button></form>` +
      `<div class="cmp-scroll"><table class="cmp-table"><thead><tr><th></th>` +
      list.map(it => `<th><a href="${h(it.href || '#')}"><img src="${h(it.i || '')}" alt="" width="80" height="80"><span>${h(it.t)}</span></a></th>`).join('') +
      `</tr></thead><tbody>` +
      rows.map(([label, fn]) => `<tr><th>${label}</th>` + list.map(it => `<td>${fn(it)}</td>`).join('') + `</tr>`).join('') +
      `</tbody></table></div>`;
    if (!dialog.open) dialog.showModal();
  }
  document.addEventListener('click', event => {
    const button = event.target.closest && event.target.closest('.cmp, [data-compare]');
    if (!button) return;
    event.preventDefault();
    event.stopPropagation();
    const node = button.closest('[data-sku]');
    if (node) toggleCmp(node);
  }, true);
  document.addEventListener('click', event => {
    if (event.target.closest && event.target.closest('.cmp-open')) { compareDialog(); return; }
    if (event.target.closest && event.target.closest('.cmp-clear')) {
      store.drop(CMP_KEY); paintCmp(); paintCompareButtons(document);
      const d = document.getElementById('cmp-dialog'); if (d) d.close();
      return;
    }
    if (event.target.closest && event.target.closest('.cmp-close')) {
      const d = document.getElementById('cmp-dialog'); if (d) d.close();
    }
  });

  /* ---------- saved list, shared by every surface ---------- */
  const readSaved = () => {
    const list = store.get(SAVED_KEY, []);
    return Array.isArray(list) ? list.filter(x => x && x.sku) : [];
  };
  const isSaved = sku => readSaved().some(x => x.sku === sku);
  function paintBadge() {
    const n = readSaved().length;
    const dropped = readSaved().filter(it => Number(it.p) > 0 && Number(it.now) > 0 && Number(it.now) < Number(it.p)).length;
    document.querySelectorAll('[data-saved-drop]').forEach(el => { el.hidden = !dropped; });
    document.querySelectorAll('[data-saved-count]').forEach(el => {
      el.textContent = n > 99 ? '99+' : String(n);
      el.hidden = !n;
    });
  }
  function paintPressed(root) {
    (root || document).querySelectorAll('[data-sku]').forEach(card => {
      const button = card.querySelector('.save');
      if (!button) return;
      const on = isSaved(card.dataset.sku);
      button.setAttribute('aria-pressed', String(on));
      button.classList.toggle('on', on);
      button.setAttribute('aria-label', on ? 'شيل من المحفوظات' : 'حفظ المنتج');
    });
  }
  function itemFromCard(node) {
    const link = node.querySelector('.card-hit') || node.querySelector('a[href]');
    const img = node.querySelector('.thumb img');
    const title = node.querySelector('.title') || node.querySelector('.res-t');
    const owner = node.closest('[data-cc]') || node;
    return {
      sku: node.dataset.sku,
      t: title ? title.textContent.trim() : '',
      p: Number(node.dataset.price) || 0,
      i: img ? img.getAttribute('src') : '',
      c: node.dataset.cat || '',
      href: link ? link.getAttribute('href') : '',
      cc: owner.dataset ? (owner.dataset.cc || 'eg') : 'eg',
      at: Date.now()
    };
  }
  function toggleSave(card) {
    const sku = card.dataset.sku;
    let list = readSaved();
    if (list.some(x => x.sku === sku)) list = list.filter(x => x.sku !== sku);
    else list.unshift(itemFromCard(card));
    store.set(SAVED_KEY, list.slice(0, MAX_SAVED));
    paintPressed(document);
    paintBadge();
    document.dispatchEvent(new CustomEvent('ribh:saved'));
    return !list.every(x => x.sku !== sku) && list.some(x => x.sku === sku);
  }
  document.addEventListener('click', event => {
    const button = event.target.closest && event.target.closest('.save');
    if (!button) return;
    event.preventDefault();
    event.stopPropagation();
    const card = button.closest('[data-sku]');
    if (!card) return;
    const added = toggleSave(card);
    const label = added ? 'اتحفظ في المحفوظات' : 'اتشال من المحفوظات';
    button.setAttribute('aria-label', label);
    button.title = label;
    if (document.body.dataset.savedPage === '1') renderSaved();
  }, true);

  /* ---------- one card, two renderers (server and client) ---------- */
  function smallImage(raw) {
    try {
      const u = new URL(raw);
      if (u.hostname !== 'f.nooncdn.com') return raw;
      u.searchParams.set('width', '320'); u.searchParams.set('format', 'webp');
      return u.href;
    } catch (_) { return raw; }
  }
  function priceHTML(value, old, cc) {
    if (!(value > 0)) return '<span class="price price-store">السعر عند المتجر</span>';
    const was = old > value ? `<s class="old"><bdi>${fmtNum(old)}</bdi></s>` : '';
    return `<span class="price"><bdi>${fmtNum(value)}</bdi> <small>${currency(cc)}</small></span>${was}`;
  }
  function cardHTML(r, cc, pageBase) {
    const pct = Math.round(discount(r));
    const badge = pct >= 5 ? `<span class="tag sale">خصم <bdi>${pct}%</bdi></span>` : '';
    const meta = r[2] > 0 ? `آخر تحقق ${day(r[8])}` : 'شوف السعر الحالي عند نون';
    return `<article class="card" data-sku="${h(r[0])}" data-cat="${h(r[6])}" data-brand="${h(r[9] || '')}" data-price="${r[2] || ''}">` +
      `<button class="save" type="button" aria-pressed="false" aria-label="حفظ المنتج">${HEART}</button>` +
      `<a class="card-hit" href="${pageBase}${encodeURIComponent(r[0])}/">` +
      `<div class="thumb"><img loading="lazy" decoding="async" src="${h(smallImage(r[5]))}" alt="" width="300" height="300">${badge}</div>` +
      `<div class="card-body"><p class="merchant">${merchantOf(cc)} <span aria-hidden="true">·</span> ${h(r[6])}</p>` +
      `<h3 class="title" dir="auto">${h(r[1])}</h3><div class="price-row">${priceHTML(r[2], r[3], cc)}</div>` +
      `<p class="price-meta">${meta}</p></div></a></article>`;
  }
  /* The price he saw when he saved it is a fact about that moment, so it is
     labelled as such; the "now" price is only what this browser last saw on the
     product page, never an estimate. */
  function storedCard(it) {
    const cc = it.cc || 'eg';
    const saved = Number(it.p) || 0, now = Number(it.now) || 0;
    const current = now > 0 ? now : saved;
    let note = saved > 0 ? 'السعر اللي شفته وقت الحفظ' : 'شوف السعر الحالي عند نون';
    let chip = '';
    if (saved > 0 && now > 0 && now !== saved) {
      const diff = saved - now;
      chip = diff > 0
        ? `<span class="tag drop">نزل <bdi>${fmtNum(diff)}</bdi></span>`
        : `<span class="tag up">زاد <bdi>${fmtNum(-diff)}</bdi></span>`;
      note = `السعر اللي شفته وقت الحفظ: ${fmtNum(saved)} ${currency(cc)}`;
    }
    return `<article class="card" data-sku="${h(it.sku)}" data-cat="${h(it.c || '')}" data-price="${current || ''}" data-cc="${cc}">` +
      `<button class="save on" type="button" aria-pressed="true" aria-label="شيل من المحفوظات">${HEART}</button>` +
      `<a class="card-hit" href="${h(it.href || '#')}">` +
      `<div class="thumb">${it.i ? `<img loading="lazy" decoding="async" src="${h(it.i)}" alt="" width="300" height="300">` : `<span class="noimg" aria-hidden="true">${h((it.c || "ر").slice(0, 1))}</span>`}${chip}</div>` +
      `<div class="card-body"><p class="merchant">${merchantOf(cc)}${it.c ? ' <span aria-hidden="true">·</span> ' + h(it.c) : ''}</p>` +
      `<h3 class="title" dir="auto">${h(it.t)}</h3><div class="price-row">${priceHTML(current, 0, cc)}</div>` +
      `<p class="price-meta">${note}</p></div></a></article>`;
  }

  /* ---------- the catalogue: home and category ---------- */
  function initCatalogue() {
    const catalog = document.querySelector('[data-catalog]');
    if (!catalog) return;
    const get = id => document.getElementById(id);
    const { catalog: kind, base, pageBase, cc, pages, total, built } = catalog.dataset;
    const grid = get('grid'), more = get('more'), count = get('count'), sort = get('sort');
    const category = kind === 'category', input = get('q'), section = get('all-sec');
    const form = get('market-search') || document.querySelector('form.market-search');
    const merchant = merchantOf(cc);
    const cache = new Map();
    let epoch = 0, busy = false, query = '', page = 0, buffer = [], searchIndex = [], matched = 0, searchRows = [];
    let categoryRows, meta, filtered = false, mode = 'd', serverHTML = grid.innerHTML;
    let seen = new Set();
    const PAGE_SIZE = 24;
    const SEARCH_PAINT = 96;   /* a search shows this many rows before the button */
    const min = get('fmin'), max = get('fmax'), off = get('fdisc');
    const allowedModes = ['d', 'cheap', 'rich', 'disc'];
    const params0 = new URLSearchParams(location.search);
    let brand = (params0.get('b') || '').trim();
    /* the category page paints its filter chips from state; every other surface
       leaves this as the no-op it starts as */
    let paintFilters = () => {};

    function read(url) {
      if (!cache.has(url)) {
        cache.set(url, fetch(url).then(r => {
          if (!r.ok) throw new Error('Catalogue unavailable');
          return r.json();
        }).catch(err => { cache.delete(url); throw err; }));
      }
      return cache.get(url);
    }
    function price(value, old = 0) { return priceHTML(value, old, cc); }
    function card(r) { return cardHTML(r, cc, pageBase); }
    function hit(r) {
      return `<div class="res-row" data-sku="${h(r[0])}" data-cat="${h(r[3])}" data-price="${r[2] || ''}" data-cc="${cc}">` +
        `<a class="res" href="${pageBase}${encodeURIComponent(r[0])}/"><div><p class="merchant">${merchant} · ${h(r[3])}</p>` +
        `<p class="res-t" dir="auto">${h(r[1])}</p></div><div class="res-value"><div>${price(r[2])}</div>` +
        `<p class="price-meta">${r[2] > 0 ? 'آخر تحقق ' + day(r[4]) : 'شوف السعر الحالي عند نون'}</p></div></a>` +
        `<button class="save save-sm" type="button" aria-pressed="false" aria-label="حفظ المنتج">${HEART}</button></div>`;
    }
    function note(message, suggestions) {
      const chips = (suggestions || []).length
        ? `<div class="chips">${suggestions.map(w => `<button class="chip" type="button" data-try="${h(w)}">${h(w)}</button>`).join('')}</div>`
        : '';
      grid.innerHTML = `<div class="empty"><p>${h(message)}</p>${chips}<a href="${base.replace(/data\/.*$/, '')}">اتفرّج على كل الأقسام</a></div>`;
      grid.classList.remove('search-results');
    }
    function updateCount(n, label = 'منتج') { count.textContent = `${fmtNum(n)} ${label}`; }
    function btn(show) { more.parentElement.hidden = !show; }
    function setBusy(state) {
      busy = state;
      more.disabled = state;
      grid.setAttribute('aria-busy', String(state));
    }
    function addRows(rows) {
      const next = rows.filter(r => {
        if (seen.has(r[0])) return false;
        seen.add(r[0]);
        return true;
      });
      grid.insertAdjacentHTML('beforeend', next.map(card).join(''));
      paintPressed(grid);
    }
    async function appendCurrent(token) {
      let maxPages, folder;
      if (category) {
        maxPages = +pages;
      } else {
        meta = meta || await read(`${base}meta.json`);
        if (token !== epoch) return;
        folder = mode === 'rich' ? 'cheap' : mode;
        maxPages = Number(meta.pages[folder] || 0);
      }
      let output = [];
      while (output.length < PAGE_SIZE && (buffer.length || page < maxPages)) {
        if (!buffer.length) {
          const next = page + 1;
          const url = category ? `${base}${next}.json` : `${base}${folder}/${mode === 'rich' ? maxPages - page : next}.json`;
          const rows = await read(url);
          if (token !== epoch) return;
          page = next;
          buffer = (mode === 'rich' ? rows.slice().reverse() : rows.slice()).filter(r => !seen.has(r[0]));
        }
        output = output.concat(buffer.splice(0, PAGE_SIZE - output.length));
      }
      addRows(output);
      btn(buffer.length > 0 || page < maxPages);
      if (!seen.size) note('مفيش منتجات بالترتيب ده دلوقتي.');
      if (!category && mode !== 'd') updateCount(mode === 'disc' ? meta.deals : seen.size, mode === 'disc' ? 'عرض' : 'منتج ظاهر');
    }
    function appendFiltered() {
      addRows(buffer.splice(0, PAGE_SIZE));
      btn(buffer.length > 0);
      if (!seen.size) note('مفيش منتجات بالفلتر ده. جرّب توسّع السعر أو تقلّل الخصم.');
    }
    function appendSearch(size) {
      const set = buffer.splice(0, size || PAGE_SIZE);
      grid.insertAdjacentHTML('beforeend', set.map(hit).join(''));
      btn(buffer.length > 0);
      paintPressed(grid);
    }
    /* which departments the results actually come from */
    function facets(rows) {
      const counts = new Map();
      rows.forEach(r => counts.set(r[3], (counts.get(r[3]) || 0) + 1));
      return [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8);
    }
    function drawFacets(rows) {
      let bar = get('search-facets');
      if (!bar) {
        bar = document.createElement('div');
        bar.id = 'search-facets';
        bar.className = 'chips facets';
        bar.setAttribute('aria-label', 'نتايج حسب القسم');
        grid.parentElement.insertBefore(bar, grid);
      }
      const list = facets(rows);
      bar.innerHTML = list.length > 1
        ? `<button class="chip chip-on" type="button" data-facet="">كل النتايج <bdi>${fmtNum(rows.length)}</bdi></button>` +
          list.map(([cat, n]) => `<button class="chip" type="button" data-facet="${h(cat)}">${h(cat)} <bdi>${fmtNum(n)}</bdi></button>`).join('')
        : '';
      bar.hidden = !bar.innerHTML;
    }
    function params(p) {
      const qs = p.toString();
      history.replaceState(null, '', location.pathname + (qs ? '?' + qs : '') + location.hash);
    }
    function reset(restore = false) {
      const token = ++epoch;
      page = 0; buffer = []; seen = new Set();
      grid.classList.remove('search-results');
      const bar = get('search-facets');
      if (bar) bar.remove();
      const near = document.querySelector('.near-note');
      if (near) near.remove();
      grid.innerHTML = restore ? serverHTML : '';
      if (restore) grid.querySelectorAll('[data-sku]').forEach(el => seen.add(el.dataset.sku));
      setBusy(false);
      return token;
    }
    function failure(token, message, initial) {
      if (token !== epoch) return;
      if (initial) note(message);
      count.textContent = message;
      btn(true);
    }
    /* the whole search index is heavy, so it is fetched once per build and kept
       for the next visit; a stale build can never be served because the key
       carries the build date */
    async function index() {
      if (searchIndex.length) return searchIndex;
      const key = `ribh:idx:${cc}:${built || 'x'}`;
      const cached = store.get(key, null);
      if (Array.isArray(cached) && cached.length) {
        searchIndex = cached.map(r => [r, norm(r[1])]);
        return searchIndex;
      }
      const rows = await read(`${base}s.json`);
      searchIndex = rows.map(r => [r, norm(r[1])]);
      store.set(key, rows);
      return searchIndex;
    }
    /* The same index, one row per line, so matching can start before the last
       byte arrives. Cards are appended as they are found and nothing already on
       screen ever moves: the first screenful is the order those matches arrived
       in, and the rest follow behind them. If the stream fails at any point the
       caller falls back to the whole-file path above, which returns exactly what
       the site returned before this existed. */
    async function streamSearch(needle, words, token) {
      if (!window.fetch || !window.TextDecoder || !window.AbortController) return false;
      let res;
      try { res = await fetch(`${base}s-lines.json`); } catch (_) { return false; }
      if (!res.ok || !res.body || !res.body.getReader) return false;
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      const all = [], found = [], pending = [], shown = new Set();
      let carry = '', started = false, painted = 0;
      btn(false);
      const paint = rows => {
        if (!started) {
          started = true;
          grid.innerHTML = '';
          grid.classList.add('search-results');
        }
        grid.insertAdjacentHTML('beforeend', rows.map(hit).join(''));
        paintPressed(grid);
      };
      const flush = final => {
        if (!pending.length) return;
        pending.sort((a, b) => b[0] - a[0]);
        const room = Math.max(0, SEARCH_PAINT - painted);
        const take = pending.splice(0, final ? Math.min(room, pending.length) : Math.min(room, PAGE_SIZE));
        if (!take.length) return;
        painted += take.length;
        for (const x of take) shown.add(x[1][0]);
        paint(take.map(x => x[1]));
      };
      const consume = line => {
        if (!line) return;
        let row;
        try { row = JSON.parse(line); } catch (_) { return; }
        all.push(row);
        const score = matchScore(norm(row[1]), needle, words);
        if (score < 0) return;
        found.push([score, row]);
        pending.push([score, row]);
        if (pending.length >= PAGE_SIZE) flush(false);
      };
      try {
        for (;;) {
          const step = await reader.read();
          if (step.done) break;
          if (token !== epoch) { try { reader.cancel(); } catch (_) {} return true; }
          carry += decoder.decode(step.value, {stream: true});
          const parts = carry.split('\n');
          carry = parts.pop();
          for (const part of parts) consume(part);
          if (found.length) updateCount(found.length, 'نتيجة لحد دلوقتي');
        }
        consume(carry);
      } catch (_) {
        try { reader.cancel(); } catch (_) {}
        return false;   /* a broken stream is not an answer: use the whole file */
      }
      if (token !== epoch) return true;
      searchIndex = all.map(r => [r, norm(r[1])]);
      store.set(`ribh:idx:${cc}:${built || 'x'}`, all);
      if (!found.length) return false;
      const paintedOrder = [...grid.querySelectorAll('[data-sku]')].map(el => el.dataset.sku);
      flush(true);
      found.sort((a, b) => b[0] - a[0]);
      searchRows = found.map(x => x[1]);
      matched = searchRows.length;
      /* Offer the true order when the screen is measurably worse than it could be,
         not merely different: either the first screen misses more than half of the
         ten best matches, or the best match scores a whole grade above the card
         that leads. Measured on 16 real queries, the "different top card" test
         missed every case where the top agreed but the screen was thin. */
      if (paintedOrder.length && searchRows.length) {
        const painted = new Set(paintedOrder);
        const topN = Math.min(10, searchRows.length);
        const inTop = searchRows.slice(0, topN).filter(r => painted.has(r[0])).length;
        const bestPainted = found.find(x => x[1][0] === paintedOrder[0]);
        const margin = found[0][0] - (bestPainted ? bestPainted[0] : found[0][0]);
        if (inTop * 2 < topN || margin >= 5) offerBestOrder();
      }
      /* everything not on screen yet stays reachable behind the same button */
      buffer = searchRows.filter(r => !shown.has(r[0]));
      updateCount(matched, 'نتيجة');
      btn(buffer.length > 0);
      drawFacets(searchRows);
      return true;
    }
    /* one quiet control, only when the streamed order differs from the global one */
    function offerBestOrder() {
      let best = get('best-order');
      if (!best) {
        best = document.createElement('button');
        best.type = 'button';
        best.id = 'best-order';
        best.className = 'chip chip-sort chip-order';
        /* the label says what the order is, not that it is "best": the button re-sorts the
           results by how closely they match what was typed, and that is all it knows */
        best.textContent = 'الأقرب للي كتبته';
        best.setAttribute('aria-label', 'رتّب النتايج حسب الأقرب للي كتبته');
        best.addEventListener('click', () => {
          grid.innerHTML = '';
          buffer = searchRows.slice();
          appendSearch(SEARCH_PAINT);
          updateCount(matched, 'نتيجة');
          best.hidden = true;
        });
        grid.parentElement.insertBefore(best, grid);
      }
      best.hidden = false;
    }
    async function suggest() {
      const list = get('qs');
      if (list && !list.options.length) {
        try {
          const words = await read(`${base}t.json`);
          list.innerHTML = words.map(w => `<option value="${h(w)}"></option>`).join('');
          suggest.words = words;
        } catch (_) { /* suggestions are a nicety */ }
      }
    }
    async function find(raw, scroll) {
      query = raw.trim();
      const needle = norm(query), token = reset(!needle);
      const heading = get('catalog-title');
      const sortLabel = get('home-sort');
      if (sortLabel) sortLabel.hidden = Boolean(needle);
      if (sort) sort.value = mode = 'd';
      const p = new URLSearchParams();
      if (needle) p.set('q', query);
      params(p);
      if (scroll) section.scrollIntoView({block: 'start'});
      if (!needle) {
        query = ''; heading.textContent = 'تصفّح المنتجات'; updateCount(+total); btn(seen.size < +total); return;
      }
      btn(false);
      heading.textContent = 'نتائج البحث';
      count.textContent = 'بندوّر في الكتالوج…';
      note('بندوّر في الكتالوج…'); setBusy(true);
      try {
        const words = needle.split(' ');
        if (!searchIndex.length) {
          const streamed = await streamSearch(needle, words, token);
          if (token !== epoch) return;
          if (streamed) return;
        }
        const rows = await index();
        if (token !== epoch) return;
        const found = [];
        rows.forEach(([r, text]) => {
          const score = matchScore(text, needle, words);
          if (score >= 0) found.push([score, r]);
        });
        found.sort((a, b) => b[0] - a[0]);
        if (!found.length) {
          /* nothing matched every word: offer the closest titles by how many of
             the words they carry, and say plainly that these are near matches */
          const near = [];
          rows.forEach(([r, text]) => {
            const hitWords = words.filter(w => text.includes(w)).length;
            if (hitWords && hitWords < words.length) near.push([hitWords / words.length, r]);
          });
          near.sort((a, b) => b[0] - a[0]);
          const best = near.slice(0, 12).map(x => x[1]);
          if (best.length) {
            searchRows = best; buffer = best.slice(); matched = best.length;
            updateCount(matched, 'نتيجة قريبة');
            grid.innerHTML = '';
            grid.classList.add('search-results');
            const hint = document.createElement('p');
            hint.className = 'near-note';
            hint.textContent = `مفيش نتيجة مطابقة لـ «${query}». دي أقرب حاجات لقيناها:`;
            grid.parentElement.insertBefore(hint, grid);
            appendSearch(SEARCH_PAINT);
            return;
          }
          const words2 = (suggest.words || []).slice(0, 6);
          note(`مفيش نتيجة لـ «${query}». جرّب اسم أقصر أو اسم الماركة.`, words2);
          return;
        }
        searchRows = found.map(x => x[1]);
        buffer = searchRows.slice(); matched = buffer.length;
        updateCount(matched, 'نتيجة');
        grid.innerHTML = ''; grid.classList.add('search-results');
        drawFacets(buffer); appendSearch(SEARCH_PAINT);
      } catch (_) { failure(token, 'البحث ما فتحش. جرّب تاني.', true); }
      finally { if (token === epoch) setBusy(false); }
    }
    async function apply() {
      const chosen = allowedModes.includes(sort.value) ? sort.value : 'd';
      mode = chosen;
      if (category) paintFilters();
      if (!category) {
        const token = reset(chosen === 'd');
        if (chosen === 'd') { updateCount(+total); btn(seen.size < +total); return; }
        btn(false); count.textContent = 'بنرتّب المنتجات…'; setBusy(true);
        try { await appendCurrent(token); }
        catch (_) { failure(token, 'الترتيب ما فتحش. جرّب تاني.', true); }
        finally { if (token === epoch) setBusy(false); }
        return;
      }
      const low = min.value === '' ? null : Number(min.value), high = max.value === '' ? null : Number(max.value);
      const percent = Number(off.value);
      filtered = low !== null || high !== null || percent > 0 || mode !== 'd' || Boolean(brand);
      const token = reset(!filtered);
      const p = new URLSearchParams();
      if (low !== null) p.set('min', low);
      if (high !== null) p.set('max', high);
      if (percent) p.set('d', percent);
      if (mode !== 'd') p.set('sort', mode);
      if (brand) p.set('b', brand);
      params(p);
      if (!filtered) { updateCount(+total, 'منتج في القسم'); btn(seen.size < +total); return; }
      if (low !== null && high !== null && low > high) { updateCount(0); note('السعر من لازم يكون أقل من السعر إلى.'); btn(false); return; }
      btn(false); count.textContent = 'بنفلتر المنتجات…'; setBusy(true);
      try {
        if (!categoryRows) categoryRows = (await Promise.all(Array.from({length: +pages}, (_, i) => read(`${base}${i + 1}.json`)))).flat();
        if (token !== epoch) return;
        buffer = categoryRows.filter(r => {
          if (brand && (r[9] || '') !== brand) return false;
          if ((low !== null || high !== null) && !(r[2] > 0)) return false;
          if (low !== null && r[2] < low) return false;
          if (high !== null && r[2] > high) return false;
          return !percent || discount(r) >= percent;
        });
        if (mode === 'cheap' || mode === 'rich') buffer.sort((a, b) => Number(!(a[2] > 0)) - Number(!(b[2] > 0)) || (mode === 'cheap' ? a[2] - b[2] : b[2] - a[2]));
        if (mode === 'disc') buffer.sort((a, b) => discount(b) - discount(a));
        updateCount(buffer.length, 'منتج مطابق'); appendFiltered();
      } catch (_) { failure(token, 'الفلتر ما فتحش. جرّب تاني.', true); }
      finally { if (token === epoch) setBusy(false); }
    }
    async function moreRows() {
      if (busy) return;
      if (query) { if (matched && buffer.length) appendSearch(); else find(query, false); return; }
      if (filtered) { if (buffer.length) appendFiltered(); else apply(); return; }
      setBusy(true); const token = epoch;
      try { if (!seen.size) grid.innerHTML = ''; await appendCurrent(token); }
      catch (_) { failure(token, 'التحميل ما كملش. جرّب تاني.', !seen.size); }
      finally { if (token === epoch) setBusy(false); }
    }
    /* search inside the department you are already in, instead of throwing the
       visitor back to the home page. Same scoring as the global search, but the
       haystack is only this department's rows. */
    let catText = null;
    const categoryText = () => catText || (catText = categoryRows.map(r => [r, norm(r[1])]));
    async function findInCategory(raw) {
      query = raw.trim();
      const needle = norm(query);
      const heading = get('catalog-title') || document.querySelector('main h1');
      const token = reset(true);
      const p = new URLSearchParams();
      if (needle) p.set('q', query);
      params(p);
      if (!needle) {
        query = '';
        if (heading) heading.textContent = categoryTitle;
        updateCount(+total, 'منتج في القسم');
        btn(seen.size < +total);
        return;
      }
      setBusy(true);
      if (heading) heading.textContent = 'نتائج البحث';
      count.textContent = 'بندوّر في القسم…';
      try {
        if (!categoryRows) categoryRows = (await Promise.all(Array.from({length: +pages}, (_, i) => read(`${base}${i + 1}.json`)))).flat();
        if (token !== epoch) return;
        const words = needle.split(' '), found = [];
        for (const [r, text] of categoryText()) {
          const score = matchScore(text, needle, words);
          if (score >= 0) found.push([score, r]);
        }
        found.sort((a, b) => b[0] - a[0]);
        const rows = found.map(x => x[1]);
        buffer = rows.slice();
        grid.innerHTML = '';
        if (!rows.length) {
          updateCount(0, 'نتيجة في القسم');
          btn(false);
          note(`مفيش «${query}» في القسم ده.`, []);
          const all = document.createElement('p');
          all.className = 'near-note';
          all.innerHTML = `<a href="/?q=${encodeURIComponent(query)}#all-sec">دوّر على «${h(query)}» في كل السوق</a>`;
          (grid.querySelector('.empty') || grid).appendChild(all);
          return;
        }
        if (heading) heading.textContent = `نتايج «${query}» في القسم`;
        updateCount(rows.length, 'نتيجة في القسم');
        grid.classList.add('search-results');
        appendSearch(SEARCH_PAINT);
      } catch (_) { failure(token, 'البحث ما فتحش. جرّب تاني.', true); }
      finally { if (token === epoch) setBusy(false); }
    }
    const p = new URLSearchParams(location.search);
    const categoryTitle = ((get('catalog-title') || document.querySelector('main h1') || {}).textContent || 'تصفّح المنتجات').trim();
    reset(true); btn(seen.size < +total);
    paintPressed(grid);
    more.addEventListener('click', moreRows);
    if (sort) sort.addEventListener('change', apply);
    if (category) {
      for (const [el, val] of [[min, 'min'], [max, 'max'], [off, 'd'], [sort, 'sort']]) {
        if (!el) continue;
        if (p.has(val)) el.value = p.get(val);
        let t;
        el.addEventListener(el === min || el === max ? 'input' : 'change', () => {
          clearTimeout(t); t = setTimeout(apply, el === min || el === max ? 220 : 0);
        });
      }
      /* The price buckets, the discount chip and the brands are real links, so
         they still work with JavaScript off. With it, the same click filters the
         page you are already on: no reload, no second download of the catalogue. */
      const chips = document.querySelectorAll('.browse-shell .chips a[href^="?"]');
      const clearBtn = get('clear-filters');
      paintFilters = function paintFilters() {
        const low = min ? min.value : '', high = max ? max.value : '';
        chips.forEach(chip => {
          const on = chip.dataset.brand
            ? chip.dataset.brand === brand
            : chip.dataset.sort
              ? Boolean(sort) && sort.value === chip.dataset.sort
              : String(low) === String(chip.dataset.min) && String(high) === String(chip.dataset.max);
          chip.classList.toggle('chip-on', on);
          chip.setAttribute('aria-pressed', String(on));
        });
        const active = Boolean(brand) || low !== '' || high !== '' || (sort && sort.value !== 'd') || (off && Number(off.value) > 0);
        if (clearBtn) clearBtn.hidden = !active;
      }
      chips.forEach(chip => chip.addEventListener('click', event => {
        event.preventDefault();
        const on = chip.classList.contains('chip-on');
        if (chip.dataset.brand) {
          brand = on ? '' : chip.dataset.brand;
        } else if (chip.dataset.sort) {
          if (sort) sort.value = on ? 'd' : chip.dataset.sort;
        } else if (min && max) {
          min.value = on ? '' : chip.dataset.min;
          max.value = on ? '' : chip.dataset.max;
        }
        paintFilters();
        apply();
        const top = section || grid;
        if (top) top.scrollIntoView({block: 'start'});
      }));
      if (clearBtn) clearBtn.addEventListener('click', () => {
        brand = '';
        if (min) min.value = '';
        if (max) max.value = '';
        if (off) off.value = '0';
        if (sort) sort.value = 'd';
        paintFilters();
        apply();
      });
      paintFilters();
      if (p.has('min') || p.has('max') || p.has('d') || p.has('sort') || brand) apply();
      if (form) form.addEventListener('submit', event => {
        event.preventDefault();
        findInCategory(input.value);
        if (section) section.scrollIntoView({block: 'start'});
        else grid.scrollIntoView({block: 'start'});
      });
      if (input) input.addEventListener('search', () => { if (!input.value && query) findInCategory(''); });
      if (p.has('q')) { if (input) input.value = p.get('q').slice(0, 120); findInCategory(p.get('q')); }
    } else {
      const homeSort = get('home-sort');
      if (homeSort) homeSort.hidden = false;
      form.addEventListener('submit', e => { e.preventDefault(); find(input.value, true); });
      input.addEventListener('search', () => { if (!input.value && query) find('', false); });
      input.addEventListener('focus', suggest, {once: true});
      if (p.has('q')) { input.value = p.get('q').slice(0, 120); find(input.value, false); }
    }
    grid.addEventListener('click', event => {
      const chip = event.target.closest('[data-try]');
      if (!chip) return;
      event.preventDefault();
      if (input) input.value = chip.dataset.try;
      find(chip.dataset.try, true);
    });
    grid.parentElement.addEventListener('click', event => {
      const chip = event.target.closest && event.target.closest('[data-facet]');
      if (!chip) return;
      event.preventDefault();
      const cat = chip.dataset.facet;
      const rows = cat ? searchRows.filter(r => r[3] === cat) : searchRows.slice();
      const total = rows.length;
      grid.innerHTML = '';
      grid.classList.add('search-results');
      buffer = rows.slice();
      appendSearch(SEARCH_PAINT);
      chip.parentElement.querySelectorAll('[data-facet]').forEach(el => {
        const on = el === chip;
        el.classList.toggle('chip-on', on);
        el.setAttribute('aria-pressed', String(on));
      });
      updateCount(total, 'نتيجة');
    });
    /* a card saved on this page is stored with the market it came from */
    paintBadge();
  }

  /* ---------- the sticky buy bar follows the purchase block ---------- */
  function initBuybar() {
    const bar = document.querySelector('.buybar');
    const purchase = document.querySelector('.purchase');
    if (!bar || !purchase || !('IntersectionObserver' in window)) return;
    bar.classList.add('is-hidden');
    const io = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        bar.classList.toggle('is-hidden', entry.isIntersecting);
      });
    }, {rootMargin: '0px 0px -8% 0px'});
    io.observe(purchase);
  }

  /* ---------- share menu ---------- */
  document.addEventListener('click', event => {
    const trigger = event.target.closest && event.target.closest('[data-share-menu]');
    const openMenus = document.querySelectorAll('.share-menu:not([hidden])');
    if (trigger) {
      event.preventDefault();
      const menu = trigger.parentElement.querySelector('.share-menu');
      const wasOpen = menu && !menu.hidden;
      openMenus.forEach(m => { m.hidden = true; });
      if (menu) { menu.hidden = wasOpen; trigger.setAttribute('aria-expanded', String(!wasOpen)); }
      return;
    }
    if (!event.target.closest || !event.target.closest('.share-menu')) {
      openMenus.forEach(m => { m.hidden = true; });
    }
  });

  /* ---------- copy a link ---------- */
  document.addEventListener('click', event => {
    const hint = event.target.closest && event.target.closest('[data-save-hint]');
    if (!hint) return;
    event.preventDefault();
    const save = document.querySelector('.product-save');
    if (save) save.click();
  });
  document.addEventListener('click', async event => {
    const button = event.target.closest && event.target.closest('[data-copy]');
    if (!button) return;
    event.preventDefault();
    const text = button.dataset.copy || location.href;
    try {
      await navigator.clipboard.writeText(text);
      button.classList.add('done');
      const old = button.innerHTML;
      button.innerHTML = 'اتنسخ';
      setTimeout(() => { button.innerHTML = old; button.classList.remove('done'); }, 1800);
    } catch (_) {
      window.prompt('انسخ اللينك:', text);
    }
  });

  /* ---------- product page ---------- */
  function initProduct() {
    const page = document.querySelector('[data-product]');
    if (!page) return;
    const item = {
      sku: page.dataset.sku,
      t: (document.querySelector('.product-heading h1') || {}).textContent || '',
      p: Number(page.dataset.price) || 0,
      i: (document.querySelector('.product-picture img') || {}).currentSrc || (document.querySelector('.product-picture img') || {}).src || '',
      c: page.dataset.cat || '',
      href: location.pathname,
      cc: page.dataset.cc || 'eg',
      at: Date.now()
    };
    item.t = item.t.trim();
    const list = store.get(SEEN_KEY, []);
    const kept = (Array.isArray(list) ? list : []).filter(x => x && x.sku && x.sku !== item.sku);
    kept.unshift(item);
    store.set(SEEN_KEY, kept.slice(0, MAX_SEEN));
    const savedList = readSaved();
    const hit = savedList.find(x => x.sku === item.sku);
    if (hit) {
      if (item.p > 0) { hit.now = item.p; hit.nowAt = Date.now(); }
      if (item.i && !hit.i) hit.i = item.i;
      store.set(SAVED_KEY, savedList);
    }
    paintBadge();
    const button = document.querySelector('.product-save');
    if (button) {
      button.addEventListener('click', () => {
        const on = isSaved(item.sku);
        let saved = readSaved();
        saved = on ? saved.filter(x => x.sku !== item.sku) : [item, ...saved];
        store.set(SAVED_KEY, saved.slice(0, MAX_SAVED));
        button.setAttribute('aria-pressed', String(!on));
        button.classList.toggle('on', !on);
        button.querySelector('span').textContent = on ? 'احفظ' : 'اتحفظ';
        paintBadge();
      });
    }
  }

  /* ---------- saved page ---------- */
  function renderSaved() {
    const grid = document.getElementById('saved-grid');
    if (!grid) return;
    const list = readSaved();
    const empty = document.getElementById('saved-empty');
    const line = document.getElementById('saved-count-line');
    const clear = document.getElementById('saved-clear');
    const onlyDrops = document.body.dataset.savedFilter === 'drop';
    const shown = onlyDrops ? list.filter(it => Number(it.p) > 0 && Number(it.now) > 0 && Number(it.now) < Number(it.p)) : list;
    grid.innerHTML = shown.map(storedCard).join('');
    document.querySelectorAll('[data-saved-filter]').forEach(chip => {
      const on = chip.dataset.savedFilter === (onlyDrops ? 'drop' : 'all');
      chip.classList.toggle('chip-on', on);
      chip.setAttribute('aria-pressed', String(on));
    });
    if (empty) empty.hidden = list.length > 0;
    const drops = list.filter(it => Number(it.p) > 0 && Number(it.now) > 0 && Number(it.now) < Number(it.p)).length;
    if (line) line.textContent = list.length
      ? `${fmtNum(list.length)} منتج محفوظ${drops ? ` · ${fmtNum(drops)} منهم نزل سعره` : ''}`
      : 'مفيش حاجة محفوظة';
    if (clear) clear.hidden = !list.length;
    paintPressed(grid);
    paintBadge();
  }
  document.addEventListener('click', event => {
    const chip = event.target.closest && event.target.closest('[data-saved-filter]');
    if (!chip) return;
    document.body.dataset.savedFilter = chip.dataset.savedFilter;
    renderSaved();
  });
  function initSavedPage() {
    const shell = document.querySelector('[data-saved-page]');
    if (!shell) return;
    document.body.dataset.savedPage = '1';
    renderSaved();
    const clear = document.getElementById('saved-clear');
    if (clear) clear.addEventListener('click', () => {
      if (!confirm('تمسح كل المحفوظات؟')) return;
      store.drop(SAVED_KEY);
      renderSaved();
    });
  }

  /* ---------- returning visitor, home only ---------- */
  function initReturning() {
    const slot = document.getElementById('returning');
    if (!slot) return;
    const list = readSaved();
    if (!list.length) { slot.hidden = true; return; }
    const dropped = list.filter(it => Number(it.p) > 0 && Number(it.now) > 0 && Number(it.now) < Number(it.p)).length;
    slot.innerHTML = `<a class="returning-link" href="saved/">في محفوظاتك <bdi>${fmtNum(list.length)}</bdi>` +
      `${dropped ? ` · <bdi>${fmtNum(dropped)}</bdi> منهم نزل سعره` : ''} — افتح المحفوظات ←</a>`;
    slot.hidden = false;
  }

  /* ---------- recently viewed, home only ---------- */
  function initRecent() {
    const section = document.getElementById('recent');
    if (!section) return;
    const grid = document.getElementById('recent-grid');
    const list = (store.get(SEEN_KEY, []) || []).filter(x => x && x.sku);
    if (!list.length) { section.hidden = true; return; }
    const onlyDrops = document.body.dataset.savedFilter === 'drop';
    const shown = onlyDrops ? list.filter(it => Number(it.p) > 0 && Number(it.now) > 0 && Number(it.now) < Number(it.p)) : list;
    grid.innerHTML = shown.map(storedCard).join('');
    document.querySelectorAll('[data-saved-filter]').forEach(chip => {
      const on = chip.dataset.savedFilter === (onlyDrops ? 'drop' : 'all');
      chip.classList.toggle('chip-on', on);
      chip.setAttribute('aria-pressed', String(on));
    });
    section.hidden = false;
    paintPressed(grid);
    const clear = document.getElementById('recent-clear');
    if (clear) clear.addEventListener('click', () => {
      store.drop(SEEN_KEY);
      section.hidden = true;
    });
  }

  paintCmp();
  paintCompareButtons(document);
  document.addEventListener('ribh:saved', paintBadge);
  initCatalogue();
  initProduct();
  initBuybar();
  initSavedPage();
  initRecent();
  initReturning();
  paintBadge();
  refreshFreshness();

})();
