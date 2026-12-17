(function () {
  var CUR = { eg: 'ج.م', ae: 'د.إ' };
  var MAX = 5;
  var state = { cc: 'eg', picked: [], index: null, loading: null, q: '' };
  var elName = document.getElementById('sname');
  var elQ = document.getElementById('q');
  var elRes = document.getElementById('results');
  var elHint = document.getElementById('search-hint');
  var elPicked = document.getElementById('picked');
  var elCounter = document.getElementById('counter');
  var elGo = document.getElementById('go');
  var elStatus = document.getElementById('status');

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function nf(n) {
    var v = Number(n);
    if (!isFinite(v)) return '';
    var parts = v.toFixed(2).replace(/\.00$/, '').split('.');
    return parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',') + (parts[1] ? '.' + parts[1] : '');
  }
  function norm(s) {
    return String(s || '').toLowerCase()
      .replace(/[\u064B-\u0652\u0670\u0640]/g, '')
      .replace(/[\u0623\u0625\u0622\u0671]/g, '\u0627')
      .replace(/\u0649/g, '\u064A')
      .replace(/\u0629/g, '\u0647')
      .replace(/\u0624/g, '\u0648')
      .replace(/\u0626/g, '\u064A')
      .replace(/\s+/g, ' ').trim();
  }

  function load(cc) {
    if (state.index) return Promise.resolve(state.index);
    if (state.loading) return state.loading;
    elHint.textContent = 'بنجهز الكتالوج…';
    state.loading = fetch('/data/' + cc + '/s.json')
      .then(function (r) { if (!r.ok) throw new Error('x'); return r.json(); })
      .then(function (rows) {
        var out = rows.map(function (r) { return { id: r[0], title: r[1], price: r[2], cat: r[3], n: norm(r[1]) }; });
        state.index = out;
        state.loading = null;
        elHint.textContent = 'الكتالوج جاهز: ' + nf(out.length) + ' منتج. اكتب أي حاجة واختار.';
        return out;
      })
      .catch(function () {
        state.loading = null;
        elHint.textContent = 'مش قادر أجيب الكتالوج دلوقتي. جرّب تعمل تحديث للصفحة.';
        throw new Error('index');
      });
    return state.loading;
  }

  function renderResults() {
    var q = norm(state.q);
    if (!state.index || q.length < 2) { elRes.hidden = true; elRes.innerHTML = ''; return; }
    var hits = [];
    for (var i = 0; i < state.index.length && hits.length < 40; i++) {
      if (state.index[i].n.indexOf(q) > -1) hits.push(state.index[i]);
    }
    hits.sort(function (a, b) { return (b.n.indexOf(q) === 0) - (a.n.indexOf(q) === 0); });
    hits = hits.slice(0, 15);
    if (!hits.length) {
      elRes.innerHTML = '<div class="res" aria-disabled="true"><span class="res-t">مفيش نتايج للكلمة دي. جرّب كلمة تانية.</span></div>';
      elRes.hidden = false;
      return;
    }
    elRes.innerHTML = hits.map(function (h) {
      var taken = state.picked.some(function (p) { return p.id === h.id; });
      var full = state.picked.length >= MAX;
      return '<button type="button" class="res" data-id="' + esc(h.id) + '" aria-disabled="' + (taken || full) + '">' +
        '<span class="res-t">' + esc(h.title) + '</span>' +
        '<span class="res-m">' + nf(h.price) + ' ' + CUR[state.cc] + (h.cat ? ' · ' + esc(h.cat) : '') + '</span>' +
        '<span class="res-plus">' + (taken ? '✓' : '+') + '</span></button>';
    }).join('');
    elRes.hidden = false;
  }

  function renderPicked() {
    elCounter.textContent = state.picked.length + ' من ' + MAX;
    elPicked.innerHTML = state.picked.map(function (p) {
      return '<span class="pchip"><span>' + esc(p.title) + '</span><button type="button" data-remove="' + esc(p.id) + '" aria-label="شيل">×</button></span>';
    }).join('');
    updateGo();
    if (!elRes.hidden) renderResults();
  }

  function updateGo() {
    var ok = elName.value.trim().length > 0 && state.picked.length > 0;
    elGo.disabled = !ok;
    if (!elStatus.classList.contains('err') && !elStatus.classList.contains('ok')) {
      elStatus.textContent = ok
        ? 'جاهز. اضغط الزرار وهنعملك المتجر.'
        : 'اكتب اسم المتجر واختار منتج واحد على الأقل.';
    }
  }

  elName.addEventListener('input', updateGo);

  document.querySelectorAll('.seg-b').forEach(function (b) {
    b.addEventListener('click', function () {
      var cc = b.dataset.cc;
      if (cc === state.cc) return;
      state.cc = cc;
      document.querySelectorAll('.seg-b').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
      state.index = null;
      state.picked = [];
      renderPicked();
      load(cc).then(renderResults).catch(function () {});
    });
  });

  elQ.addEventListener('input', function () {
    state.q = elQ.value;
    load(state.cc).then(renderResults).catch(function () {});
  });
  elQ.addEventListener('focus', function () { load(state.cc).then(renderResults).catch(function () {}); });

  elRes.addEventListener('click', function (e) {
    var b = e.target.closest('.res');
    if (!b || !b.dataset.id) return;
    if (b.getAttribute('aria-disabled') === 'true') return;
    var row = state.index.find(function (r) { return r.id === b.dataset.id; });
    if (!row) return;
    if (state.picked.length >= MAX) return;
    state.picked.push({ id: row.id, title: row.title });
    renderPicked();
    elQ.focus();
  });

  elPicked.addEventListener('click', function (e) {
    var b = e.target.closest('[data-remove]');
    if (!b) return;
    state.picked = state.picked.filter(function (p) { return p.id !== b.dataset.remove; });
    renderPicked();
  });

  elGo.addEventListener('click', function () {
    if (elGo.disabled) return;
    var name = elName.value.trim();
    if (!name || !state.picked.length) return;
    elGo.disabled = true;
    elStatus.className = '';
    elStatus.textContent = 'بنجهز متجرك… بنقرا المنتجات من المتاجر ونتأكد إن صورها وصفحاتها شغالة.';
    fetch('/api/store', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ name: name, cc: state.cc, ids: state.picked.map(function (p) { return p.id; }) })
    }).then(function (r) {
      return r.json().then(function (j) { return { ok: r.ok, body: j }; });
    }).then(function (res) {
      if (!res.ok || !res.body || !(/^[a-z0-9-]{3,40}$/).test(res.body.slug)) {
        throw new Error((res.body && res.body.error) || 'حصلت مشكلة ومقدرتش أعمل المتجر.');
      }
      elStatus.className = 'ok';
      elStatus.textContent = 'تمام. بنفتح متجرك…';
      window.location.href = '/s/' + res.body.slug;
    }).catch(function (err) {
      elStatus.className = 'err';
      elStatus.textContent = err.message || 'حصلت مشكلة ومقدرتش أعمل المتجر. جرّب تاني.';
      elGo.disabled = false;
    });
  });

  // Start reading the catalogue straight away: the search is the whole demo.
  load(state.cc).then(renderResults).catch(function () {});
})();
