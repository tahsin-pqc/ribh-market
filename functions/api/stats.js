// GET /api/stats — how many demo stores are stored right now. Counts only.
export async function onRequestGet(context) {
  const { env } = context;
  if (!env.HITS) return Response.json({ error: 'no store' }, { status: 501 });
  let cursor;
  let n = 0;
  do {
    const page = await env.HITS.list({ prefix: 'demo:', cursor, limit: 1000 });
    for (const k of page.keys) {
      const name = k.name;
      if (name === 'demo:n' || name.startsWith('demo:v:') || name.startsWith('demo:ip:')) continue;
      n++;
    }
    cursor = page.list_complete ? null : page.cursor;
  } while (cursor);
  return Response.json({ stores: n, cap: 500 }, { headers: { 'cache-control': 'no-store' } });
}
