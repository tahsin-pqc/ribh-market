import { allowBurst, cataloguePage, COUNTRIES, ID, securityHeaders, sameOriginPost } from '../_lib/security.js';

export async function onRequest({ request, env }) {
  const url = new URL(request.url);
  const done = status => new Response(null, { status, headers: { ...securityHeaders, 'Cache-Control': 'no-store' } });
  if (request.method === 'GET' && url.searchParams.get('probe') === '1') return done(204);
  if (request.method !== 'POST') return done(405);
  if (!sameOriginPost(request)) return done(403);
  const id = url.searchParams.get('id') || '', cc = url.searchParams.get('cc') || '';
  const type = url.searchParams.get('t');
  if (!ID.test(id) || !COUNTRIES.has(cc) || !['c', 'v'].includes(type)) return done(400);
  const ref = request.headers.get('referer');
  // For shared navigation or private browsers, a missing referrer is skipped.
  if (!ref) return done(403);
  try {
    const from = new URL(ref);
    if (from.origin !== url.origin || from.pathname !== `/p/${cc}/${id}/`) return done(403);
  } catch { return done(403); }
  if (!env.HITS) return done(501);
  if (!await allowBurst(request, env, 'hit', 45, 60)) return done(429);
  const product = await cataloguePage(env, cc, id, 'HEAD');
  if (!product) return done(404);
  const key = `${type}:${cc}:${id}`;
  const count = Number(await env.HITS.get(key)) || 0;
  try {
    await env.HITS.put(key, String(Math.min(Math.max(0, count) + 1, Number.MAX_SAFE_INTEGER)));
  } catch (error) {
    // KV allows one write per second per key; popular products can collide.
    if (error?.status !== 429 && !/429/.test(String(error))) throw error;
    return done(429);
  }
  // A second bucket per day, so "viewed today" can be answered without keeping a
  // log: the total above says how popular a product is, this one says whether
  // somebody looked at it today, which is what decides if its price is read next.
  // Its own try/catch: a failure here must never cost the reader the page or the
  // cumulative count.
  if (type === 'v') {
    try {
      const day = new Date().toISOString().slice(0, 10);
      const dkey = `d:${day}:${cc}:${id}`;
      const seen = Number(await env.HITS.get(dkey)) || 0;
      await env.HITS.put(dkey, String(Math.min(Math.max(0, seen) + 1, Number.MAX_SAFE_INTEGER)), { expirationTtl: 60 * 60 * 24 * 30 });
    } catch { /* the daily bucket is best effort */ }
  }
  return done(204);
}
