/* Progressive enhancement for the server-rendered catalogue. */
(() => {
  'use strict';
  const catalog = document.querySelector('[data-catalog]');
  if (!catalog) return;
  const get = id => document.getElementById(id);
  const { catalog: kind, base, pageBase, cc, pages, total } = catalog.dataset;
  const grid = get('grid'), more = get('more'), count = get('count'), sort = get('sort');
  const category = kind === 'category', form = get('market-search'), input = get('q'), section = get('all-sec');
  const money = cc === 'eg' ? 'ج.م' : 'د.إ', merchant = cc === 'eg' ? 'نون مصر' : 'نون الإمارات';
  const fmt = new Intl.NumberFormat('en-US', {maximumFractionDigits: 2});
  const month = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر'];
  const date = iso => {
    const m = typeof iso === 'string' && /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
    return (m && month[+m[2]-1]) ? `آخر تحقق: ${+m[3]} ${month[+m[2]-1]} ${m[1]}` : 'السعر عند آخر تحقق';
  };
  const fmtNum = n => fmt.format(n);
  const h = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const discount = r => r[2] > 0 && r[3] > r[2] ? (1 - r[2] / r[3]) * 100 : 0;
  const cache = new Map();
  let epoch = 0, busy = false, query = '', page = 0, buffer = [], searchIndex = [], matched = 0;
  let categoryRows, meta, filtered = false, mode = 'd', serverHTML = grid.innerHTML;
  let seen = new Set();
  const PAGE_SIZE = 24;
  const min = get('fmin'), max = get('fmax'), off = get('fdisc');
  const allowedModes = ['d', 'cheap', 'rich', 'disc'];

  function read(url) {
    if (!cache.has(url)) {
      cache.set(url, fetch(url).then(r => {
        if (!r.ok) throw new Error('Catalogue unavailable');
        return r.json();
      }).catch(err => { cache.delete(url); throw err; }));
    }
    return cache.get(url);
  }
  function price(value, old = 0) {
    return value > 0 ? `<span class="price"><bdi>${fmtNum(value)}</bdi> <small>${money}</small></span>${old > value ? `<s class="old"><bdi>${fmtNum(old)}</bdi></s>` : ''}` : '<span class="price price-store">السعر عند المتجر</span>';
  }
  function smallImage(raw) {
    try {
      const u = new URL(raw);
      if (u.origin !== 'https://f.nooncdn.com' || u.username || u.password) return '';
      u.searchParams.set('width','320'); u.searchParams.set('format','webp');
      return u.href;
    } catch (_) { return ''; }
  }
  function card(r) {
    const pct = Math.round(discount(r));
    const badge = pct >= 5 ? `<span class="tag sale">خصم <bdi>${pct}%</bdi></span>` : '';
    return `<a class="card" data-sku="${h(r[0])}" href="${pageBase}${encodeURIComponent(r[0])}/">` +
      `<div class="thumb"><img loading="lazy" decoding="async" src="${h(smallImage(r[5]))}" alt="" width="300" height="300">${badge}</div>` +
      `<div class="card-body"><p class="merchant">${merchant} <span aria-hidden="true">·</span> ${h(r[6])}</p>` +
      `<h3 class="title" dir="auto">${h(r[1])}</h3><div class="price-row">${price(r[2], r[3])}</div>` +
      `<p class="price-meta">${r[2] > 0 ? date(r[8]) : 'شوف السعر الحالي عند نون'}</p></div></a>`;
  }
  function hit(r) {
    return `<a class="res" href="${pageBase}${encodeURIComponent(r[0])}/"><div><p class="merchant">${merchant} · ${h(r[3])}</p>` +
      `<p class="res-t" dir="auto">${h(r[1])}</p></div><div class="res-value"><div>${price(r[2])}</div>` +
      `<p class="price-meta">${r[2] > 0 ? date(r[4]) : 'شوف السعر الحالي عند نون'}</p></div></a>`;
  }
  function norm(s) {
    return s.toLowerCase().replace(/[\u064b-\u065f\u0670\u0640]/g, '').replace(/[أإآٱ]/g,'ا')
      .replace(/ى/g,'ي').replace(/ة/g,'ه').replace(/[^\w\u0600-\u06ff\s]/g,' ').replace(/\s+/g,' ').trim();
  }
  function note(message) { grid.innerHTML = `<p class="empty">${h(message)}</p>`; }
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
  function appendSearch() {
    const set = buffer.splice(0, PAGE_SIZE);
    grid.insertAdjacentHTML('beforeend', set.map(hit).join(''));
    btn(buffer.length > 0);
  }
  function params(p) {
    const qs = p.toString();
    history.replaceState(null, '', location.pathname + (qs ? '?' + qs : '') + location.hash);
  }
  function reset(restore = false) {
    const token = ++epoch;
    page = 0; buffer = []; seen = new Set();
    grid.classList.remove('search-results');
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
  async function find(raw, scroll) {
    query = raw.trim();
    const needle = norm(query), token = reset(!needle);
    const heading = get('catalog-title');
    get('home-sort').hidden = Boolean(needle);
    sort.value = mode = 'd';
    const p = new URLSearchParams();
    if (needle) p.set('q', query);
    params(p);
    if (scroll) section.scrollIntoView({block:'start'});
    if (!needle) {
      query = ''; heading.textContent = 'تصفّح المنتجات'; updateCount(+total); btn(seen.size < +total); return;
    }
    btn(false);
    heading.textContent = 'نتائج البحث';
    count.textContent = 'بندوّر في الكتالوج…';
    note('بندوّر في الكتالوج…'); setBusy(true);
    try {
      if (!searchIndex.length) searchIndex = (await read(`${base}s.json`)).map(r => [r, norm(r[1])]);
      if (token !== epoch) return;
      const words = needle.split(' '), found = [];
      searchIndex.forEach(([r, text]) => {
        let score = text.includes(needle) ? 14 : 0;
        for (const word of words) {
          const where = text.indexOf(word);
          if (where < 0) return;
          score += where === 0 ? 8 : (text[where - 1] === ' ' ? 3 : 1);
        }
        found.push([score, r]);
      });
      found.sort((a,b) => b[0] - a[0]);
      buffer = found.map(x => x[1]); matched = buffer.length;
      updateCount(matched, 'نتيجة');
      if (!matched) { note(`مفيش نتيجة لـ «${query}». جرّب اسم أقصر أو اسم الماركة.`); return; }
      grid.innerHTML = ''; grid.classList.add('search-results'); appendSearch();
    } catch (_) { failure(token, 'البحث ما فتحش. جرّب تاني.', true); }
    finally { if (token === epoch) setBusy(false); }
  }
  async function apply() {
    const chosen = allowedModes.includes(sort.value) ? sort.value : 'd';
    mode = chosen;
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
    filtered = low !== null || high !== null || percent > 0 || mode !== 'd';
    const token = reset(!filtered);
    const p = new URLSearchParams();
    if (low !== null) p.set('min', low);
    if (high !== null) p.set('max', high);
    if (percent) p.set('d', percent);
    if (mode !== 'd') p.set('sort', mode);
    params(p);
    if (!filtered) { updateCount(+total, 'منتج في القسم'); btn(seen.size < +total); return; }
    if (low !== null && high !== null && low > high) { updateCount(0); note('السعر من لازم يكون أقل من السعر إلى.'); btn(false); return; }
    btn(false); count.textContent = 'بنفلتر المنتجات…'; setBusy(true);
    try {
      if (!categoryRows) categoryRows = (await Promise.all(Array.from({ length: +pages }, (_, i) => read(`${base}${i+1}.json`)))).flat();
      if (token !== epoch) return;
      buffer = categoryRows.filter(r => {
        if ((low !== null || high !== null) && !(r[2] > 0)) return false;
        if (low !== null && r[2] < low) return false;
        if (high !== null && r[2] > high) return false;
        return !percent || discount(r) >= percent;
      });
      if (mode === 'cheap' || mode === 'rich') buffer.sort((a,b) => Number(!(a[2] > 0)) - Number(!(b[2] > 0)) || (mode === 'cheap' ? a[2]-b[2] : b[2]-a[2]));
      if (mode === 'disc') buffer.sort((a,b) => discount(b) - discount(a));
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
  const p = new URLSearchParams(location.search);
  reset(true); btn(seen.size < +total);
  more.addEventListener('click', moreRows);
  sort.addEventListener('change', apply);
  if (category) {
    catalog.querySelector('.catalog-controls').hidden = false;
    for (const [el, val] of [[min,'min'],[max,'max'],[off,'d'],[sort,'sort']]) {
      if (p.has(val)) el.value = p.get(val);
      let t;
      el.addEventListener(el === min || el === max ? 'input' : 'change', () => {
        clearTimeout(t); t = setTimeout(apply, el === min || el === max ? 220 : 0);
      });
    }
    if (p.has('min') || p.has('max') || p.has('d') || p.has('sort')) apply();
  } else {
    get('home-sort').hidden = false;
    form.addEventListener('submit', e => { e.preventDefault(); find(input.value, true); });
    input.addEventListener('search', () => { if (!input.value && query) find('', false); });
    if (p.has('q')) { input.value = p.get('q').slice(0,120); find(input.value, false); }
  }
})();
