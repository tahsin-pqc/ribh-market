(() => {
  'use strict';
  const links = [...document.querySelectorAll('a.buy[data-hit]')];
  if (!links.length) return;
  const endpoint = new URL(links[0].dataset.hit, location.href);
  if (endpoint.origin !== location.origin || endpoint.pathname !== '/api/hit') return;
  function count(type) {
    const url = new URL(endpoint);
    url.searchParams.set('t', type);
    try {
      if (!navigator.sendBeacon?.(url)) fetch(url, { method: 'POST', keepalive: true }).catch(() => {});
    } catch { /* Analytics never blocks the buy link. */ }
  }
  count('v');
  for (const link of links) link.addEventListener('click', () => count('c'));
})();
