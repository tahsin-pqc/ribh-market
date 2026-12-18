// Probe: can a GitHub runner read a Noon buy box at all?
import { chromium } from 'playwright';

const targets = [
  { cc: 'eg', loc: 'egypt-ar', sku: 'N70012463V' },
  { cc: 'ae', loc: 'uae-ar', sku: 'N11200841A' },
];

const browser = await chromium.launch({ args: ['--no-sandbox'] });
const ctx = await browser.newContext({
  locale: 'ar-EG',
  userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
  viewport: { width: 390, height: 844 },
});

for (const t of targets) {
  const page = await ctx.newPage();
  const url = `https://www.noon.com/${t.loc}/p/${t.sku}/p/`;
  let status = 0, title = '', price = null, blocked = false, note = '';
  try {
    const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
    status = resp ? resp.status() : 0;
    await page.waitForTimeout(4000);
    title = (await page.title()).slice(0, 80);
    const body = (await page.evaluate(() => document.body.innerText || '')).replace(/\s+/g, ' ');
    blocked = /Access Denied|unusual traffic|are you a robot|تم حجب|captcha/i.test(body) || status === 403 || status === 429;
    const m = body.match(/جنيه\s*([\d,]+\.\d{2})|AED\s*([\d,]+\.\d{2})|([\d,]+\.\d{2})\s*(?:جنيه|درهم)/);
    price = m ? (m[1] || m[2] || m[3]) : null;
    note = body.slice(0, 160);
  } catch (e) {
    note = String(e).slice(0, 120);
  }
  console.log(JSON.stringify({ sku: t.sku, cc: t.cc, status, blocked, price, title, note }));
  await page.close();
  await new Promise(r => setTimeout(r, 3000));
}
await browser.close();
