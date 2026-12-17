(() => {
  'use strict';
  const link = document.querySelector('a.buy[data-hit]');
  if (!link) return;
  const endpoint = new URL(link.dataset.hit, location.href);
  if (endpoint.origin !== location.origin || endpoint.pathname !== '/api/hit') return;
  function count(type) {
    const url = new URL(endpoint);
    url.searchParams.set('t', type);
    try {
      if (!navigator.sendBeacon?.(url)) fetch(url, { method: 'POST', keepalive: true }).catch(() => {});
    } catch { /* Analytics never blocks the buy link. */ }
  }
  count('v');
  link.addEventListener('click', () => count('c'));
})();
