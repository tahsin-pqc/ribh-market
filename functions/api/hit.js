// One counter per product, per country: page views and outbound buy clicks.
// No cookies, no identifiers, no personal data — two numbers going up.
export async function onRequest(context) {
  const { request, env } = context;
  const url = new URL(request.url);
  const id = (url.searchParams.get('id') || '').slice(0, 40);
  const cc = (url.searchParams.get('cc') || 'eg').toLowerCase();
  const t = (url.searchParams.get('t') || 'c').toLowerCase();
  if (!/^[A-Za-z0-9_-]{4,40}$/.test(id)) return new Response('bad id', { status: 400 });
  if (!/^(eg|ae|sa)$/.test(cc)) return new Response('bad cc', { status: 400 });
  if (!env.HITS) return new Response('no store', { status: 501 });
  const key = (t === 'v' ? 'v:' : 'c:') + cc + ':' + id;
  const cur = parseInt((await env.HITS.get(key)) || '0', 10) + 1;
  await env.HITS.put(key, String(cur));
  return new Response(null, { status: 204 });
}
