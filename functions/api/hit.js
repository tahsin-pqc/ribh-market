// One counter per product, per country: page views and outbound buy clicks.
// No cookies, no identifiers, no personal data — two numbers going up.
export async function onRequest(context) {
  const { request, env } = context;
  const url = new URL(request.url);

  // Health probes must never touch the counter: this returns before any read,
  // write or validation, so nothing below can be reached from it.
  if (url.searchParams.get('probe') === '1') return new Response(null, { status: 204 });

  const id = (url.searchParams.get('id') || '').slice(0, 40);
  const t = (url.searchParams.get('t') || 'c').toLowerCase();
  if (!/^[A-Za-z0-9_-]{4,40}$/.test(id)) return new Response('bad id', { status: 400 });

  // Country comes from the page, and if it is missing we read it off the referring
  // page rather than guessing: guessing would file one product's traffic under the
  // wrong country. No country, no count.
  let cc = (url.searchParams.get('cc') || '').toLowerCase();
  if (!/^(eg|ae|sa)$/.test(cc)) {
    const ref = request.headers.get('referer') || '';
    const m = ref.match(/\/p\/(eg|ae|sa)\//) || ref.match(/rebh\.pages\.dev\/(ae|sa)\//);
    cc = m ? m[1] : '';
  }
  if (!/^(eg|ae|sa)$/.test(cc)) return new Response('bad cc', { status: 400 });

  if (!env.HITS) return new Response('no store', { status: 501 });
  const key = (t === 'v' ? 'v:' : 'c:') + cc + ':' + id;
  const cur = parseInt((await env.HITS.get(key)) || '0', 10) + 1;
  await env.HITS.put(key, String(cur));
  return new Response(null, { status: 204 });
}
