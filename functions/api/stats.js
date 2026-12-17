import { json, privateHeaders, requireOwner } from '../_lib/security.js';
import { boundedList, bulk, isDemo } from '../_lib/kv.js';

export async function onRequestGet({ request, env }) {
  const denied = await requireOwner(request, env);
  if (denied) return denied;
  if (!env.HITS) return json({ error: 'no store' }, 501, privateHeaders);
  const keys = await boundedList(env.HITS, 'demo:', isDemo);
  if (!keys) return json({ error: 'stats limit' }, 503, privateHeaders);
  const records = await bulk(env.HITS, keys);
  let owner = 0, stores = 0;
  for (const raw of records.values()) {
    if (!raw) continue;
    try {
      const record = JSON.parse(raw);
      stores++;
      // Legacy labels were client-controlled, so never claim they were verified.
      if (record.src === 'owner' && record.v >= 2) owner++;
    } catch { /* malformed record */ }
  }
  return json({ stores, owner, visitors: stores - owner, cap: 500 }, 200, privateHeaders);
}
