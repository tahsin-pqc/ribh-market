/* رِبح — سوق مختار · client (chunked: never loads the whole catalogue) */
(function () {
  var root = document.getElementById('grid');
  var moreBtn = document.getElementById('more');
  var countEl = document.getElementById('count');
  var chipsEl = document.getElementById('chips');
  var searchEl = document.getElementById('q');
  var sortEl = document.getElementById('sort');
  var base = window.CHUNK_BASE;      // e.g. "data/eg/"
  var st = { mode: 'd', page: 0, cat: null, q: '', loading: false, shown: 0, meta: null, index: null };
  var MONEY = { eg: 'ج.م', ae: 'د.إ' };
  var CUR = MONEY[window.CC] || '';

  function nf(n) { return (n || 0).toLocaleString('en-US'); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function shopKey(r) { return r[7] || 'noon'; }
  function shop(r) {
    var k = shopKey(r), m = (st.meta && st.meta.merchants && st.meta.merchants[k]) || {};
    return { key: k, base: m.base || m.merchantBase || '', name: m.name || m.merchant || '' };
  }
  function link(s, r) {
    var href = r[4];
    if (s.key === 'noon' && window.TRACK && href.charAt(0) === '/') {
      return s.base + href + (href.indexOf('?') > -1 ? '&' : '?') + window.TRACK;
    }
    return s.base + href;
  }

  function shortTitle(s) {
    s = String(s || '').replace(/\s+/g, ' ').trim();
    if (!s) return '';
    var cut = s, i;
    ['،', ' - ', ' – ', ' — ', '|', '(', '/'].forEach(function (sep) {
      i = cut.indexOf(sep);
      if (i > 0) cut = cut.slice(0, i);
    });
    var w = cut.split(' ');
    if (w.length < 2) { cut = s; w = cut.split(' '); }
    if (w.length > 7) w = w.slice(0, 7);
    var tail = ['و', 'من', 'مع', 'في', 'على', 'بـ', 'لل', 'أو', 'او', 'مانع', 'مضاد', 'مقاوم', 'متعدد', 'متعددة', 'ضد', 'بدون', 'لـ', 'ذات', 'ذو'];
    while (w.length && tail.indexOf(w[w.length - 1]) > -1) w.pop();
    var out = w.join(' ').replace(/[ ،,.ـ\-–—]+$/, '');
    return out || s.slice(0, 40);
  }

  function card(r) {
    var s = shop(r), a = document.createElement('a');
    a.className = 'card in';
    a.href = window.PAGE_BASE + r[0] + '/';
    var off = r[3] && r[3] > r[2] ? Math.round((1 - r[2] / r[3]) * 100) : 0;
    a.innerHTML =
      '<div class="thumb"><img loading="lazy" decoding="async" src="' + esc(r[5]) + '" alt="' + esc(r[1]) + '"></div>' +
      '<div class="card-body">' +
        '<div class="tags"><span class="tag">' + esc(r[6]) + '</span>' +
          (off >= 5 ? '<span class="tag gold">خصم ' + off + '%</span>' : '') + '</div>' +
        '<h3 class="title">' + esc(shortTitle(r[1])) + '</h3>' +
        '<p class="merchant">' + esc(s.name) + '</p>' +
        '<div class="price-row"><span class="price">' + (r[2] ? nf(r[2]) + ' <i>' + esc(CUR) + '</i>' : 'السعر عند المتجر') + '</span>' +
          (r[3] && r[3] > r[2] ? '<span class="old">' + nf(r[3]) + '</span>' : '') + '</div>' +
      '</div>';
    return a;
  }

  function url(page) {
    if (st.cat) return base + 'cat/' + st.cat + '/' + page + '.json';
    return base + st.mode + '/' + page + '.json';
  }

  function load(page, replace) {
    if (st.loading) return;
    st.loading = true;
    fetch(url(page)).then(function (r) {
      if (!r.ok) throw new Error('x');
      return r.json();
    }).then(function (rows) {
      if (replace) { root.innerHTML = ''; st.shown = 0; }
      var frag = document.createDocumentFragment();
      rows.forEach(function (r) { frag.appendChild(card(r)); });
      root.appendChild(frag);
      st.shown += rows.length;
      st.page = page;
      moreBtn.parentElement.style.display = rows.length ? 'grid' : 'none';
      if (!st.shown) root.innerHTML = '<p class="empty">مفيش نتايج هنا.</p>';
      st.loading = false;
    }).catch(function () {
      st.loading = false;
      if (!st.shown) root.innerHTML = '<p class="empty">مش قادر أجيب المنتجات دلوقتي. جرّب تاني.</p>';
    });
  }

  function setCount(n, label) {
    countEl.textContent = nf(n) + ' ' + (label || 'منتج');
  }

  function chips() {
    chipsEl.innerHTML = '';
    var all = document.createElement('button');
    all.className = 'chip'; all.type = 'button'; all.textContent = 'كل الأقسام';
    all.setAttribute('aria-pressed', 'true');
    all.addEventListener('click', function () { pick(null, all); });
    chipsEl.appendChild(all);
    st.meta.cats.forEach(function (c) {
      var b = document.createElement('button');
      b.className = 'chip'; b.type = 'button'; b.textContent = c.n;
      b.setAttribute('aria-pressed', 'false');
      b.dataset.slug = c.s; b.dataset.count = c.c;
      b.addEventListener('click', function () { pick(c, b); });
      chipsEl.appendChild(b);
    });
  }

  function pick(cat, el) {
    [].forEach.call(chipsEl.children, function (c) { c.setAttribute('aria-pressed', 'false'); });
    el.setAttribute('aria-pressed', 'true');
    if (searchEl) { searchEl.value = ''; st.q = ''; }
    st.cat = cat ? cat.s : null;
    setCount(cat ? cat.c : st.meta.count);
    load(1, true);
    document.getElementById('all-sec').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  // Arabic-aware normalisation: alef forms, ta marbuta, alef maqsura, diacritics, tatweel
  function norm(s) {
    return String(s).toLowerCase()
      .replace(/[\u064B-\u065F\u0670\u06D6-\u06ED\u0640]/g, '')
      .replace(/[\u0623\u0625\u0622\u0671]/g, '\u0627')
      .replace(/\u0649/g, '\u064A')
      .replace(/\u0629/g, '\u0647')
      .replace(/[^\w\u0600-\u06FF\s]/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }

  function search(q) {
    var nq = norm(q);
    st.q = nq;
    if (!nq) { st.cat = null; setCount(st.meta.count); load(1, true); return; }
    if (!st.index) {
      root.innerHTML = '<p class="empty">بدوّر…</p>';
      fetch(base + 's.json').then(function (r) { return r.json(); }).then(function (rows) {
        for (var i = 0; i < rows.length; i++) rows[i][4] = norm(rows[i][1]);
        st.index = rows;
        search(q);
      });
      return;
    }
    var tokens = nq.split(' ');
    var hits = [];
    for (var i = 0; i < st.index.length; i++) {
      var r = st.index[i], t = r[4];
      var ok = true, score = 0;
      for (var k = 0; k < tokens.length; k++) {
        var pos = t.indexOf(tokens[k]);
        if (pos === -1) { ok = false; break; }        // every token must be there
        score += tokens[k].length * 2 + (pos === 0 ? 6 : 0) + (t.charAt(pos - 1) === ' ' ? 3 : 0);
      }
      if (!ok) continue;
      if (t.indexOf(nq) > -1) score += 12;             // whole phrase in the title
      hits.push([score, r]);
    }
    hits.sort(function (a, b) { return b[0] - a[0] || a[1][2] - b[1][2]; });
    root.innerHTML = '';
    if (!hits.length) {
      root.innerHTML = '<p class="empty">مفيش منتج في الكتالوج فيه «' + esc(q.trim()) +
        '». جرّب كلمة أقصر أو اسم الماركة.</p>';
      setCount(0, 'نتيجة');
      moreBtn.parentElement.style.display = 'none';
      return;
    }
    var list = document.createElement('div');
    list.className = 'results';
    hits.slice(0, 60).forEach(function (h) {
      var row = h[1], a = document.createElement('a');
      a.className = 'res';
      a.href = window.PAGE_BASE + row[0] + '/';
      a.innerHTML = '<span class="res-t">' + esc(row[1]) + '</span>' +
                    '<span class="res-p">' + (row[2] ? nf(row[2]) + ' ' + esc(CUR) : 'السعر عند المتجر') + '</span>' +
                    '<span class="res-c">' + esc(row[3]) + '</span>';
      list.appendChild(a);
    });
    root.appendChild(list);
    setCount(Math.min(hits.length, 60), 'نتيجة');
    moreBtn.parentElement.style.display = 'none';
  }

  function boot() {
    fetch(base + 'meta.json').then(function (r) { return r.json(); }).then(function (m) {
      st.meta = m;
      var n = document.getElementById('n-count');
      if (n) n.textContent = nf(m.count);
      setCount(m.count);
      chips();
      st.page = 1;
      st.shown = root.querySelectorAll('.card').length;
      moreBtn.parentElement.style.display = st.shown < m.count ? 'grid' : 'none';
    }).catch(function () {});

    if (searchEl) {
      var t = null;
      searchEl.addEventListener('input', function (e) {
        clearTimeout(t);
        var v = e.target.value;
        t = setTimeout(function () { search(v); }, 260);
      });
    }
    if (sortEl) sortEl.addEventListener('change', function (e) {
      st.mode = e.target.value; st.cat = null;
      [].forEach.call(chipsEl.children, function (c, i) { c.setAttribute('aria-pressed', i === 0 ? 'true' : 'false'); });
      load(1, true);
    });
    moreBtn.addEventListener('click', function () { load(st.page + 1, false); });

    var q0 = null;
    try { q0 = new URLSearchParams(location.search).get('q'); } catch (e) {}
    if (q0 && searchEl) { searchEl.value = q0; search(q0); }

    var sb = document.querySelector('.search-btn');
    if (sb) sb.addEventListener('click', function () {
      if (searchEl) { searchEl.focus(); searchEl.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
    });
  }
  boot();
})();
