// Probe 2: why did the runner get ERR_HTTP2_PROTOCOL_ERROR? Try plain curl,
// then Chromium with HTTP/2 disabled, then Chromium with a plain UA.
import { execSync } from 'node:child_process';
import { chromium } from 'playwright';

const url = 'https://www.noon.com/egypt-ar/p/N70012463V/p/';

try {
  const out = execSync(`curl -s -o /dev/null -w '%{http_code} %{http_version} %{size_download}' -A 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36' --max-time 30 '${url}'`, { encoding: 'utf8' });
  console.log('CURL', out);
} catch (e) { console.log('CURL error', String(e).slice(0, 120)); }

for (const [label, args, ua] of [
  ['http1', ['--no-sandbox', '--disable-http2'], undefined],
  ['plainUA', ['--no-sandbox'], 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'],
]) {
  const browser = await chromium.launch({ args });
  const ctx = await browser.newContext({ locale: 'ar-EG', userAgent: ua, viewport: { width: 390, height: 844 } });
  const page = await ctx.newPage();
  try {
    const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 40000 });
    await page.waitForTimeout(4000);
    const body = (await page.evaluate(() => document.body.innerText || '')).replace(/\s+/g, ' ');
    const price = (body.match(/جنيه\s*([\d,]+\.\d{2})/) || [])[1] || null;
    console.log(label, JSON.stringify({ status: resp ? resp.status() : 0, title: (await page.title()).slice(0, 60), price, note: body.slice(0, 100) }));
  } catch (e) {
    console.log(label, 'ERROR', String(e).slice(0, 140));
  }
  await browser.close();
}
