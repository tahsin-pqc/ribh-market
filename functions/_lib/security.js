import { OWNER_SALT, OWNER_HASH } from './owner-verifier.js';

// Security policy for Pages Function responses. Static assets use /_headers.
export const ORIGIN = 'https://rebh.pages.dev';
export const ID = /^[A-Za-z0-9_-]{4,40}$/;
export const COUNTRIES = new Set(['eg', 'ae']);
const ownerRealm = 'Basic realm="Ribh owner analytics", charset="UTF-8"';
const enc = new TextEncoder();

export const securityHeaders = {
  'Content-Security-Policy': "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' https://f.nooncdn.com; font-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
};
export const privateHeaders = {
  ...securityHeaders,
  'Cache-Control': 'private, no-store',
  'X-Robots-Tag': 'noindex, nofollow',
  Vary: 'Authorization',
};
export function json(value, status = 200, extra = {}) {
  return Response.json(value, { status, headers: { ...securityHeaders, 'Cache-Control': 'no-store', ...extra } });
}

const fromHex = value => Uint8Array.from(value.match(/.{2}/g) || [], pair => parseInt(pair, 16));
const configured = /^[0-9a-f]{32}$/.test(OWNER_SALT) && /^[0-9a-f]{64}$/.test(OWNER_HASH);
const unauthorized = () => new Response('Owner sign-in required', { status: 401, headers: { ...privateHeaders, 'WWW-Authenticate': ownerRealm } });

export async function ownerStatus(request, env) {
  if (new URL(request.url).origin !== ORIGIN || !configured) return 503;
  const header = request.headers.get('authorization') || '';
  if (!/^Basic [A-Za-z0-9+/=]{1,256}$/i.test(header)) return 401;
  let decoded;
  try { decoded = atob(header.slice(6)); } catch { return 401; }
  if (!/^owner:[A-Za-z0-9]{40}$/.test(decoded)) return 401;
  // Limit expensive credential attempts before doing any CPU-intensive work.
  if (!await allowBurst(request, env, 'owner', 6, 300)) return 429;
  const key = await crypto.subtle.importKey('raw', enc.encode(decoded.slice(6)), 'PBKDF2', false, ['deriveBits']);
  const actual = new Uint8Array(await crypto.subtle.deriveBits({name:'PBKDF2', hash:'SHA-256', salt:fromHex(OWNER_SALT), iterations:25000}, key, 256));
  const expected = fromHex(OWNER_HASH);
  let different = 0;
  for (let i = 0; i < actual.length; i++) different |= actual[i] ^ expected[i];
  if (different !== 0) return 401;
  // A successful owner login does not eat the failed-attempt allowance.
  windows.delete(`owner:${request.headers.get('cf-connecting-ip')}`);
  return 200;
}
export async function requireOwner(request, env) {
  const status = await ownerStatus(request, env);
  if (status === 200) return null;
  if (status === 401) return unauthorized();
  if (status === 429) return new Response('Try again in a few minutes', { status, headers: { ...privateHeaders, 'Retry-After': '300' } });
  return new Response('Dashboard unavailable', { status: 503, headers: privateHeaders });
}

export function sameOriginPost(request) {
  const origin = new URL(request.url).origin;
  if (origin !== ORIGIN) return false;
  const source = request.headers.get('origin');
  if (source !== origin) return false;
  const site = request.headers.get('sec-fetch-site');
  return !site || site === 'same-origin';
}
export function noonImage(value) {
  try {
    const url = new URL(value);
    return url.origin === 'https://f.nooncdn.com' && !url.username && !url.password ? url : null;
  } catch { return null; }
}
export async function cataloguePage(env, cc, id, method = 'GET') {
  if (!COUNTRIES.has(cc) || !ID.test(id)) return null;
  const url = new URL(`/p/${cc}/${id}/`, ORIGIN);
  const request = new Request(url, { method, redirect: 'manual', signal: AbortSignal.timeout(5000) });
  // Read from our static assets only. Fixed-origin fallback is for Pages
  // environments that do not expose the asset binding.
  const response = env.ASSETS?.fetch ? await env.ASSETS.fetch(request) : await fetch(request);
  if (response.status !== 200 || !/^text\/html\b/i.test(response.headers.get('content-type') || '')) {
    if (response.body) await response.body.cancel().catch(() => {});
    return null;
  }
  return response;
}
export async function limitedText(request, maxBytes) {
  const declared = request.headers.get('content-length');
  if (declared && (!/^\d+$/.test(declared) || Number(declared) > maxBytes)) throw new RangeError('Content too large');
  if (!request.body) return '';
  const reader = request.body.getReader();
  const decoder = new TextDecoder('utf-8', { fatal: true });
  let size = 0, value = '';
  try {
    while (true) {
      const { done, value: chunk } = await reader.read();
      if (done) break;
      size += chunk.byteLength;
      if (size > maxBytes) throw new RangeError('Content too large');
      value += decoder.decode(chunk, { stream: true });
    }
    return value + decoder.decode();
  } catch (error) {
    void reader.cancel().catch(() => {});
    throw error;
  } finally {
    reader.releaseLock();
  }
}

// Bounded, per-isolate fallback only. An optional edge rate limiter binding
// provides a separate deployment-side control when available. No IPs are saved.
const windows = new Map();
const WINDOW_KEYS = 4096;
export async function allowBurst(request, env, route, max, seconds) {
  const ip = request.headers.get('cf-connecting-ip');
  if (!ip) return false;
  if (env.RIBH_RATE_LIMITER?.limit) {
    const result = await env.RIBH_RATE_LIMITER.limit({ key: `${route}:${ip}` });
    if (!result.success) return false;
  }
  const now = Date.now(), bucket = Math.floor(now / (seconds * 1000));
  const key = `${route}:${ip}`;
  const row = windows.get(key);
  if (!row || row.bucket !== bucket) {
    if (windows.size >= WINDOW_KEYS) {
      for (const [k, v] of windows) if (now >= v.expires) windows.delete(k);
      if (windows.size >= WINDOW_KEYS) return false;
    }
    windows.set(key, { bucket, count: 1, expires: (bucket + 1) * seconds * 1000 });
    return true;
  }
  return ++row.count <= max;
}
