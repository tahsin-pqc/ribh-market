// One counter per product: how many times someone left for the merchant from its page.
// No cookies, no identifiers, no personal data — a number going up.
export async function onRequest(context) {
  const { request, env } = context;
  const url = new URL(request.url);
  const id = (url.searchParams.get('id') || '').slice(0, 40);
  if (!/^[A-Za-z0-9_-]{4,40}$/.test(id)) return new Response('bad id', { status: 400 });
  if (!env.HITS) return new Response('no store', { status: 501 });
  const day = new Date().toISOString().slice(0, 10);
  const bump = async (key) => {
    const cur = parseInt((await env.HITS.get(key)) || '0', 10) + 1;
    await env.HITS.put(key, String(cur));
    return cur;
  };
  await bump('p:' + id);
  await bump('d:' + day + ':' + id);
  return new Response(null, { status: 204 });
}
