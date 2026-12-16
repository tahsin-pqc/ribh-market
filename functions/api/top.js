// The products people actually left for, by outbound clicks. Numbers only.
export async function onRequest(context) {
  const { env } = context;
  if (!env.HITS) return Response.json({ error: 'no store' }, { status: 501 });
  const list = await env.HITS.list({ prefix: 'p:', limit: 1000 });
  const rows = [];
  for (const k of list.keys) {
    const n = parseInt((await env.HITS.get(k.name)) || '0', 10);
    if (n > 0) rows.push([k.name.slice(2), n]);
  }
  rows.sort((a, b) => b[1] - a[1]);
  return Response.json({ total_keys: list.keys.length, top: rows.slice(0, 50) },
    { headers: { 'cache-control': 'no-store' } });
}
