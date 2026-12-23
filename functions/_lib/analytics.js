import { boundedList, bulk } from './kv.js';

const counterKey = /^[cv]:(eg|ae):[A-Za-z0-9_-]{4,40}$/;
export async function analytics(kv) {
  const clicks = await boundedList(kv, 'c:', key => counterKey.test(key));
  const views = await boundedList(kv, 'v:', key => counterKey.test(key));
  if (!clicks || !views) return null;
  const values = await bulk(kv, [...clicks, ...views]);
  const map = new Map();
  for (const [key, value] of values) {
    if (value == null || !counterKey.test(key)) continue;
    const [type, cc, id] = key.split(':');
    const product = cc + '/' + id;
    const row = map.get(product) || { cc, id, views: 0, clicks: 0 };
    const count = Number(value);
    row[type === 'c' ? 'clicks' : 'views'] = Number.isSafeInteger(count) && count > 0 ? count : 0;
    map.set(product, row);
  }
  // today's bucket, written by the hit counter: which products somebody opened today,
  // which is the question the price scheduler asks before it decides what to read
  const day = new Date().toISOString().slice(0, 10);
  const dailyKey = /^d:\d{4}-\d{2}-\d{2}:(eg|ae):[A-Za-z0-9_-]{4,40}$/;
  const dailyKeys = await boundedList(kv, `d:${day}:`, (key) => dailyKey.test(key));
  let today = { date: day, products: 0, top: [] };
  if (dailyKeys && dailyKeys.length) {
    const dailyValues = await bulk(kv, dailyKeys);
    const seen = new Map();
    for (const [key, value] of dailyValues) {
      if (value == null || !dailyKey.test(key)) continue;
      const [, , cc, id] = key.split(':');
      const count = Number(value);
      seen.set(cc + '/' + id, { cc, id, views: Number.isSafeInteger(count) && count > 0 ? count : 0 });
    }
    const list = [...seen.values()].sort((a, b) => b.views - a.views);
    today = { date: day, products: list.length, top: list.slice(0, 100).map((r) => [r.cc, r.id, r.views]) };
  }

  const rows = [...map.values()];
  const counts = rows.reduce((a, r) => ({ views: a.views + r.views, clicks: a.clicks + r.clicks }), { views: 0, clicks: 0 });
  rows.sort((a, b) => b.clicks - a.clicks || b.views - a.views);
  const { views: nViews, clicks: nClicks } = counts;
  return {
    ...counts, ratio: nViews ? nClicks / nViews : 0, products: rows.length, today,
    top: rows.slice(0, 50).map((r) => [r.cc, r.id, r.views, r.clicks]),
  };
}
