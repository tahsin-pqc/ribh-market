import { privateHeaders, requireOwner } from '../_lib/security.js';
import { analytics } from '../_lib/analytics.js';

export async function onRequestGet({ request, env }) {
  const denied = await requireOwner(request, env);
  if (denied) return denied;
  const stats = env.HITS ? await analytics(env.HITS) : null;
  const pct = stats?.views ? (100 * stats.clicks / stats.views).toFixed(1) : '0';
  // IDs and countries were validated by the counter key parser. All other
  // interpolated values are numbers formatted here, never raw KV text.
  const rows = stats?.top.map(([cc, id, views, clicks], i) =>
    `<tr><td>${i+1}</td><td><a href="/p/${cc}/${id}/">${id}</a></td><td>${views}</td><td>${clicks}</td><td>${views ? (100 * clicks / views).toFixed(1) : '0'}%</td></tr>`).join('');
  const summary = stats ? `الزوار: ${stats.views} · الضغطات: ${stats.clicks} · النسبة: ${pct}%` : 'الإحصاءات مش متاحة دلوقتي.';
  const html = `<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>الضغطات · رِبح</title><link rel="icon" href="/assets/favicon.svg"><link rel="stylesheet" href="/assets/style.css"><link rel="stylesheet" href="/assets/static.css"></head><body><main class="wrap"><div class="single"><h1>الضغطات</h1><p class="lead">${summary}</p>${rows ? `<table style="width:100%;text-align:right"><thead><tr><th>#</th><th>المنتج</th><th>زوار</th><th>ضغطات</th><th>النسبة</th></tr></thead><tbody>${rows}</tbody></table>` : ''}<p class="note">الأرقام تقريبية، وممكن تمنع بعض المتصفحات تسجيل الزيارة.</p></div></main></body></html>`;
  return new Response(html, { status: stats ? 200 : 503, headers: { ...privateHeaders, 'Content-Type': 'text/html; charset=utf-8' } });
}
