// Hard ceilings on both list operations and bulk reads. Reject partial counts
// rather than silently displaying them or making quota decisions from them.
export async function boundedList(kv, prefix, accept, maxPages = 4) {
  let cursor;
  const keys = [];
  for (let n = 0; n < maxPages; n++) {
    const page = await kv.list({ prefix, cursor, limit: 500 });
    for (const key of page.keys) if (accept(key.name)) keys.push(key.name);
    if (page.list_complete) return keys;
    if (!page.cursor || page.cursor === cursor) break;
    cursor = page.cursor;
  }
  return null;
}
export async function bulk(kv, keys) {
  const values = new Map();
  // Workers KV bulk get accepts at most 100 keys per call.
  for (let i = 0; i < keys.length; i += 100) {
    const batch = await kv.get(keys.slice(i, i + 100));
    for (const [key, value] of batch) values.set(key, value);
  }
  return values;
}
export const isDemo = key => /^demo:[a-z0-9-]{3,40}$/.test(key) && key !== 'demo:n';
