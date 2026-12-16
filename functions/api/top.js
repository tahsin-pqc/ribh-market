// Views and outbound clicks per product. Numbers only, no identifiers.
export async function onRequest(context) {
  const { env } = context;
  if (!env.HITS) return Response.json({ error: 'no store' }, { status: 501 });
  const map = new Map();
  for (const prefix of ['c:', 'v:']) {
    let cursor;
    do {
      const page = await env.HITS.list({ prefix, cursor, limit: 1000 });
      for (const k of page.keys) {
        const rest = k.name.slice(2);
        const i = rest.indexOf(':');
        if (i < 0) continue;
        const cc = rest.slice(0, i), id = rest.slice(i + 1);
        const key = cc + '/' + id;
        const row = map.get(key) || { cc, id, views: 0, clicks: 0 };
        row[prefix === 'c:' ? 'clicks' : 'views'] = parseInt((await env.HITS.get(k.name)) || '0', 10);
        map.set(key, row);
      }
      cursor = page.list_complete ? null : page.cursor;
    } while (cursor);
  }
  const rows = [...map.values()];
  const views = rows.reduce((a, r) => a + r.views, 0);
  const clicks = rows.reduce((a, r) => a + r.clicks, 0);
  rows.sort((a, b) => b.clicks - a.clicks || b.views - a.views);
  return Response.json({
    views, clicks, ratio: views ? clicks / views : 0,
    products: rows.length,
    top: rows.slice(0, 50).map((r) => [r.cc, r.id, r.views, r.clicks]),
  }, { headers: { 'cache-control': 'no-store' } });
}
