// GET /api/stats — how many demo stores are stored right now. Counts only.
export async function onRequestGet(context) {
  const { env } = context;
  if (!env.HITS) return Response.json({ error: 'no store' }, { status: 501 });
  let cursor;
  const keys = [];
  do {
    const page = await env.HITS.list({ prefix: 'demo:', cursor, limit: 1000 });
    for (const k of page.keys) {
      const name = k.name;
      if (name === 'demo:n' || name.startsWith('demo:v:') || name.startsWith('demo:ip:')) continue;
      keys.push(name);
    }
    cursor = page.list_complete ? null : page.cursor;
  } while (cursor);
  let owner = 0;
  for (const name of keys) {
    const raw = await env.HITS.get(name);
    if (!raw) continue;
    try {
      if (JSON.parse(raw).src === 'owner') owner++;
    } catch (e) {}
  }
  return Response.json(
    { stores: keys.length, owner, visitors: keys.length - owner, cap: 500 },
    { headers: { 'cache-control': 'no-store' } }
  );
}
