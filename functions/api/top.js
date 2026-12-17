import { json, privateHeaders, requireOwner } from '../_lib/security.js';
import { analytics } from '../_lib/analytics.js';

export async function onRequestGet({ request, env }) {
  const denied = await requireOwner(request, env);
  if (denied) return denied;
  if (!env.HITS) return json({ error: 'no store' }, 501, privateHeaders);
  const data = await analytics(env.HITS);
  return data ? json(data, 200, privateHeaders) : json({ error: 'analytics limit' }, 503, privateHeaders);
}
