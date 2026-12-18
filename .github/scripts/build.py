#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the country storefronts with real products in the first view."""
import json
from static import (ROOT, DATA, BASE, SLUG, COUNTRY, NAV_PICKS, MULTI, VERIFIED, BUILD_DAY, HIST, price_history, drop_info,
                    esc, pid, shows_price, shows_discount, icon, card_html, market_header, FOOT)

COUNTRIES = (("eg", "مصر", ""), ("ae", "الإمارات", "ae/"), ("sa", "السعودية", "sa/"))
FEATURE_ORDER = ("إكسسوارات كمبيوتر", "صوتيات", "موبايلات", "بيت ومفروشات",
                 "عناية بالبشرة", "أجهزة منزلية", "أحذية", "شنط", "شواحن وكابلات",
                 "مطبخ", "أطفال", "عطور")


def featured(products, cc, n=24):
    """Spread the first view across departments, without using withheld prices to rank."""
    band = (60, 1600) if cc == 'eg' else (20, 450)
    buckets = {}
    for p in products:
        if p[4]:
            buckets.setdefault(p[5], []).append(p)
    def rank(p):
        sku = pid(p[3])
        if not p[1] or not shows_price(sku):
            return (2, 0)
        off = (1 - p[1] / p[2]) if p[2] and p[2] > p[1] and shows_discount(sku) else 0
        return (0 if band[0] <= p[1] <= band[1] else 1, -off)
    order = list(dict.fromkeys(FEATURE_ORDER + tuple(sorted(buckets))))
    picks = [sorted(buckets[cat], key=rank) for cat in order if cat in buckets]
    return [p[i] for i in range(n) for p in picks if i < len(p)][:n]


def deals_strip(products, cc, rp, skip, n=6):
    """The biggest confirmed discounts, kept out of the featured grid below."""
    rows = [p for p in products if p[1] and p[2] and p[2] > p[1]
            and shows_discount(pid(p[3])) and pid(p[3]) not in skip]
    rows.sort(key=lambda p: 1 - p[1] / p[2], reverse=True)
    rows.sort(key=lambda p: 0 if drop_info(HIST.get(pid(p[3]))) else 1)
    if not rows:
        return ''
    return (f'<section class="strip" aria-labelledby="strip-h"><div class="sec-head"><h2 id="strip-h">أكبر خصومات النهاردة</h2>'
            f'<a href="{rp}deals/{cc}/">كل الخصومات {icon("arrow")}</a></div>'
            f'<div class="grid strip-grid">{"".join(card_html(p, cc, rp) for p in rows[:n])}</div></section>')


def cat_strip(products, cc, rp, limit=10):
    counts = {}
    for p in products:
        counts[p[5]] = counts.get(p[5], 0) + 1
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:limit]
    pills = ''.join(f'<a href="{rp}c/{cc}/{SLUG[c]}/">{esc(c)} <bdi>{n:,}</bdi></a>'
                    for c, n in top if c in SLUG)
    return f'<nav class="cat-strip" aria-label="أقسام سريعة">{pills}</nav>'


def today_band(products, cc, rp):
    """What actually happened in today's build. Every number is counted, never
    smoothed: a zero is shown as nothing at all rather than dressed up."""
    priced = sum(1 for p in products if p[1] and shows_price(pid(p[3])))
    changed = dropped = 0
    moved = []
    for p in products:
        pts = [(d, pr) for d, pr, _ in HIST.get(pid(p[3]), []) if pr]
        if len(pts) < 2:
            continue
        prev, last = pts[-2][1], pts[-1][1]
        if last == prev:
            continue
        changed += 1
        if last < prev:
            dropped += 1
            moved.append((prev - last, p))
    moved.sort(key=lambda x: -x[0])
    bits = [f'<span><bdi>{priced:,}</bdi> سعر اتأكدنا منه</span>']
    if changed:
        bits.append(f'<span><bdi>{changed:,}</bdi> سعر اتغير عن آخر قراءة</span>')
    if dropped:
        bits.append(f'<span class="up"><bdi>{dropped:,}</bdi> منهم نزل</span>')
    if not changed:
        bits.append('<span>مفيش سعر اتغير عن آخر قراءة</span>')
    cards = ''.join(card_html(p, cc, rp) for _, p in moved[:6])
    row = (f'<div class="grid strip-grid">{cards}</div>' if cards else '')
    return (f'<section class="today" aria-labelledby="today-h">'
            f'<div class="sec-head"><h2 id="today-h">النهاردة في رِبح</h2>'
            f'<a href="{rp}deals/{cc}/">شوف اللي نزل {icon("arrow")}</a></div>'
            f'<p class="today-stats">{" · ".join(bits)}</p>{row}</section>')


def home(cc, name, folder, products):
    rp = '../' if folder else './'
    market = rp + folder
    cats = {p[5] for p in products}
    count = len(products)
    title = f'رِبح | سوق {name}'
    desc = f'دليل تسوّق لمنتجات نون في {name}. دوّر في الكتالوج وروح للمتجر الأصلي عشان تشتري.'
    canonical = BASE + '/' + folder
    ogimg = f'<meta property="og:image" content="{esc(products[0][4])}">' if products else ''
    header = market_header(rp, cc, cats, local=bool(count))
    out = f'''<!doctype html><html lang="ar" dir="rtl"><head>
<meta name="google-site-verification" content="2UKWfm1voA5ANZrSbdiVSGdPwpEZbdiHe5QzF3QvneQ">
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title><meta name="description" content="{desc}"><meta name="theme-color" content="#102820">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="ar-EG" href="{BASE}/"><link rel="alternate" hreflang="ar-AE" href="{BASE}/ae/">
<link rel="alternate" hreflang="x-default" href="{BASE}/">
<meta property="og:type" content="website"><meta property="og:site_name" content="رِبح">
<meta property="og:locale" content="ar_AR"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<meta property="og:url" content="{canonical}">{ogimg}
<link rel="preconnect" href="https://f.nooncdn.com" crossorigin><link rel="icon" href="{rp}assets/favicon.svg"><link rel="preload" href="{rp}assets/fonts/readex-pro-arabic.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="{rp}assets/style.css">
</head><body>{header}<main id="main">'''
    if not count:
        return (out + f'<div class="wrap browse-shell"><div class="empty"><h1>سوق {name} مش متاح لسه</h1>'
                f'<a href="{rp}">اتفرّج على سوق مصر {icon("arrow")}</a></div></div>' + FOOT.replace('{rp}', rp))
    tiles = ''.join(f'<a href="{rp}c/{cc}/{SLUG[cat]}/" class="door"><span>{icon(shape)}</span>{label}</a>'
                    for cat, label, shape in NAV_PICKS if cat in cats)
    links = ''.join(f'<li><a href="{rp}c/{cc}/{SLUG[cat]}/">{esc(cat)} {icon("arrow")}</a></li>'
                    for cat in sorted(cats) if cat in SLUG)
    cards = ''.join(card_html(p, cc, rp) for p in featured(products, cc))
    seen_skus = {pid(p[3]) for p in featured(products, cc)}
    strip = deals_strip(products, cc, rp, seen_skus)
    today = today_band(products, cc, rp)
    strip_cats = cat_strip(products, cc, rp)
    shop = COUNTRY[cc]['merchant']
    out += f'''<div class="wrap home-shell" data-catalog="home" data-base="{rp}data/{cc}/" data-page-base="{rp}p/{cc}/" data-cc="{cc}" data-total="{count}" data-built="{BUILD_DAY.isoformat()}">
<section class="market-hero" aria-label="سوق {name}">
  <div class="hero-copy"><p class="eyebrow"><span></span> سوق {name}</p>
    <h1>دور هنا. اشتري من نون.</h1>
    <p class="hero-lead">منتجات {shop} في مكان واحد. اختار اللي يناسبك وكمل الشراء عند المتجر.</p>
    <p class="hero-stat"><bdi>{count:,}</bdi> منتج في {len(cats)} قسم · الأسعار بتاريخ التحقق</p>
  </div>
  <nav class="hero-doors" aria-label="تسوّق حسب القسم">{tiles}</nav>
</section>
<div class="market-facts"><span>{icon('external')} الشراء عند نون</span><span>{icon('check')} السعر المعروض عليه تاريخ التحقق</span></div>
{strip_cats}
{today}
<div class="returning" id="returning" hidden></div>
{strip}
<section class="recent" id="recent" hidden aria-labelledby="recent-h">
  <div class="sec-head"><h2 id="recent-h">شوفته قبل كدا</h2><button class="ghost" id="recent-clear" type="button">امسح</button></div>
  <div class="grid" id="recent-grid"></div>
</section>
<section class="catalog" id="all-sec">
  <div class="catalog-tools"><div class="catalog-heading"><h2 id="catalog-title">تصفّح المنتجات</h2><p id="count" role="status"><bdi>{count:,}</bdi> منتج</p></div>
    <label class="sort-label" id="home-sort" hidden><span>الترتيب</span><select id="sort" aria-label="ترتيب المنتجات"><option value="d">ترتيب رِبح</option><option value="cheap">الأرخص الأول</option><option value="rich">الأغلى الأول</option><option value="disc">أكبر خصم</option></select></label>
  </div>
  <div class="grid" id="grid">{cards}</div>
  <div class="more-wrap" hidden><button class="more" id="more" type="button">شوف منتجات أكتر {icon('arrow')}</button></div>
  <noscript><p class="note">البحث وعرض منتجات أكتر محتاجين جافاسكريبت. تقدر تتصفّح الأقسام من الروابط.</p></noscript>
</section>
<nav class="catindex" aria-label="دليل الأقسام" id="categories"><h2>كل الأقسام</h2><ul>{links}</ul></nav>
</div><script src="{rp}assets/app.js" defer></script>'''
    return out + FOOT.replace('{rp}', rp)


def main():
    for cc, name, folder in COUNTRIES:
        fp = DATA / f'{cc}.json'
        d = json.loads(fp.read_text('utf-8')) if fp.exists() else {'products': []}
        MULTI.clear()
        VERIFIED.clear()
        HIST.clear()
        HIST.update(price_history(cc))
        MULTI.update(d.get('multiseller', []))
        VERIFIED.update(d.get('verified', {}))
        dpath = ROOT / folder
        dpath.mkdir(parents=True, exist_ok=True)
        (dpath / 'index.html').write_text(home(cc, name, folder, d['products']), 'utf-8')
        print(f'{cc}: {len(d["products"])} products')


if __name__ == '__main__':
    main()
