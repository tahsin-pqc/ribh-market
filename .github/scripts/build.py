#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the country storefronts with real products in the first view."""
import json
from static import (ROOT, DATA, BASE, SLUG, COUNTRY, NAV_PICKS, MULTI, VERIFIED,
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
    ldjson = ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "name": "رِبح", "url": BASE + "/", "inLanguage": "ar"},
        {"@type": "Organization", "name": "رِبح", "url": BASE + "/", "logo": BASE + "/assets/favicon.svg",
         "description": "دليل تسوّق لمنتجات نون في مصر والإمارات، بأسعار المتجر وتاريخ آخر تحقق."}]},
        ensure_ascii=False).replace('<', '\\u003c') + '</script>')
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
<link rel="alternate" type="application/atom+xml" title="رِبح — عروض" href="{BASE}/feed.xml">{ldjson}
<link rel="icon" href="{rp}assets/favicon.svg"><link rel="stylesheet" href="{rp}assets/style.css">
</head><body>{header}<main id="main">'''
    if not count:
        return (out + f'<div class="wrap browse-shell"><div class="empty"><h1>سوق {name} مش متاح لسه</h1>'
                f'<a href="{rp}">اتفرّج على سوق مصر {icon("arrow")}</a></div></div>' + FOOT.replace('{rp}', rp))
    tiles = ''.join(f'<a href="{rp}c/{cc}/{SLUG[cat]}/" class="door"><span>{icon(shape)}</span>{label}</a>'
                    for cat, label, shape in NAV_PICKS if cat in cats)
    links = ''.join(f'<li><a href="{rp}c/{cc}/{SLUG[cat]}/">{esc(cat)} {icon("arrow")}</a></li>'
                    for cat in sorted(cats) if cat in SLUG)
    cards = ''.join(card_html(p, cc, rp) for p in featured(products, cc))
    shop = COUNTRY[cc]['merchant']
    out += f'''<div class="wrap home-shell" data-catalog="home" data-base="{rp}data/{cc}/" data-page-base="{rp}p/{cc}/" data-cc="{cc}" data-total="{count}">
<section class="market-hero" aria-label="سوق {name}">
  <div class="hero-copy"><p class="eyebrow"><span></span> سوق {name}</p>
    <h1>دور هنا. اشتري من نون.</h1>
    <p>منتجات {shop} في مكان واحد. اختار اللي يناسبك وكمل الشراء عند المتجر.</p>
  </div>
  <nav class="hero-doors" aria-label="تسوّق حسب القسم">{tiles}</nav>
</section>
<div class="market-facts"><span>{icon('external')} الشراء عند نون</span><span>{icon('check')} السعر المعروض عليه تاريخ التحقق</span></div>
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
        MULTI.update(d.get('multiseller', []))
        VERIFIED.update(d.get('verified', {}))
        dpath = ROOT / folder
        dpath.mkdir(parents=True, exist_ok=True)
        (dpath / 'index.html').write_text(home(cc, name, folder, d['products']), 'utf-8')
        print(f'{cc}: {len(d["products"])} products')


if __name__ == '__main__':
    main()
