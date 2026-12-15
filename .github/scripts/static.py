#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static, crawler-readable pages for رِبح: one per product, per category, per country."""
import json, os, pathlib, html, re, datetime

ROOT = pathlib.Path(__file__).resolve().parents[2]  # repo root; this file lives in .github/scripts/
DATA = ROOT / "data"
BASE = "https://tahsin-pqc.github.io/ribh-market"
TRACK = ("utm_campaign=CMP2ce0b63a6a1anoon&utm_medium=AFFc3620bbcfc99"
         "&adjust_deeplink_js=1&utm_source=C1000264L")
# words that actually appear in a product title for that category; used only to rank the
# category page list, never to drop products from the catalogue
KEYWORDS = {
    "موبايلات": ["موبايل", "هاتف", "phone", "smart", "galaxy", "iphone", "infinix", "honor", "redmi", "nokia", "realme", "poco", "oppo", "vivo"],
    "لابتوبات": ["لابتوب", "laptop", "notebook", "macbook", "ideapad", "thinkpad"],
    "تابلت": ["تابلت", "tablet", "ipad"],
    "صوتيات": ["سماع", "سماعة", "headphone", "earbud", "speaker", "سبيكر", "airpods", "audio"],
    "ساعات ذكية": ["ساعة", "watch", "smartwatch", "band"],
    "شاشات وتلفزيون": ["تلفزيون", "شاشة", "tv", "television", "monitor"],
    "شواحن وكابلات": ["شاحن", "كابل", "charger", "cable", "adapter", "usb"],
    "إكسسوارات كمبيوتر": ["ماوس", "كيبورد", "mouse", "keyboard", "mousepad"],
    "تخزين": ["هارد", "فلاشة", "ssd", "hdd", "memory card", "flash"],
    "شبكات": ["راوتر", "router", "wifi", "wi-fi", "mesh"],
    "كاميرات": ["كاميرا", "camera", "lens", "gopro"],
    "مطبخ": ["خلاط", "قلاية", "قهوة", "مطبخ", "blender", "air fryer", "coffee", "طقم", "أواني", "مقلاة"],
    "بيت ومفروشات": ["سجاد", "مفروش", "ديكور", "لمبة", "مخدة", "بطانية", "rug", "curtain", "lamp"],
    "أجهزة منزلية": ["مكنسة", "مكواة", "مروحة", "vacuum", "iron", "fan", "heater"],
    "موضة رجالي": ["قميص", "تيشيرت", "بنطلون", "shirt", "t-shirt", "men"],
    "موضة حريمي": ["فستان", "بلوزة", "dress", "women", "abaya", "عباية"],
    "أحذية": ["حذاء", "شوز", "shoe", "sneaker", "boot", "صندل"],
    "شنط": ["شنطة", "حقيبة", "bag", "backpack", "wallet", "محفظة"],
    "عطور": ["عطر", "perfume", "fragrance", "cologne"],
    "مكياج": ["مكياج", "makeup", "lipstick", "mascara", "أحمر شفاه"],
    "عناية بالبشرة": ["كريم", "سيروم", "cream", "serum", "lotion", "بشرة"],
    "عناية بالشعر": ["شامبو", "شعر", "shampoo", "hair", "conditioner"],
    "أطفال": ["طفل", "بيبي", "baby", "kids", "حفاض", "لعبة"],
    "مدرسة": ["مدرسة", "قلم", "pen", "notebook", "school", "كشكول"],
    "رياضة": ["رياضة", "دمبل", "dumbbell", "fitness", "yoga", "مكمل"],
    "سيارات": ["سيارة", "car", "motor", "زيت", "إطار", "tire"],
    "كتب": ["كتاب", "book", "رواية"],
    "ألعاب فيديو": ["بلايستيشن", "playstation", "xbox", "nintendo", "game"],
    "ساعات": ["ساعة", "watch"],
}

EXCLUDE = {
    "موبايلات": ["زيت", "لتر", "20w", "10w", "إطار", "بطارية سيارة", "حامل", "غطاء", "كفر", "case", "holder", "حماية", "شاشة حماية", "ستاند"],
    "لابتوبات": ["حقيبة", "bag", "كابل"],
    "ساعات ذكية": ["ساعة حائط", "wall"],
}

SLUG = {
    "موبايلات": "mobiles", "لابتوبات": "laptops", "تابلت": "tablets", "صوتيات": "audio",
    "ساعات ذكية": "smartwatches", "شاشات وتلفزيون": "tv", "شواحن وكابلات": "chargers",
    "إكسسوارات كمبيوتر": "computer-accessories", "تخزين": "storage", "شبكات": "networking",
    "كاميرات": "cameras", "طابعات ومكتب": "printers-office", "مطبخ": "kitchen",
    "بيت ومفروشات": "home-furniture", "أجهزة منزلية": "appliances", "موضة رجالي": "mens-fashion",
    "موضة حريمي": "womens-fashion", "أحذية": "shoes", "شنط": "bags", "عطور": "fragrance",
    "مكياج": "makeup", "عناية بالبشرة": "skincare", "عناية بالشعر": "haircare",
    "أطفال": "baby-kids", "مدرسة": "school", "رياضة": "sports", "سفر": "travel",
    "سيارات": "automotive", "عدد وأدوات": "tools", "حيوانات أليفة": "pets", "كتب": "books",
    "ألعاب فيديو": "gaming", "ساعات": "watches",
}
COUNTRY = {
    "eg": {"name": "مصر", "cur": "ج.م", "merchant": "نون مصر", "other": "ae",
           "base": "https://www.noon.com", "path": ""},
    "ae": {"name": "الإمارات", "cur": "د.إ", "merchant": "نون الإمارات", "other": "eg",
           "base": "https://www.noon.com", "path": "ae/"},
}
UPDATED = "2026-12-15"

CSS = ('<link rel="stylesheet" href="{rp}assets/style.css">\n'
       '<link rel="stylesheet" href="{rp}assets/static.css">')


def esc(s):
    return html.escape(str(s), quote=True)


MBASE = {"noon": "https://www.noon.com", "jumia": "https://www.jumia.com.eg"}


def outbound(href, merchant, cc):
    """Absolute merchant URL. The catalogue stores site-relative merchant paths."""
    url = (MBASE.get(merchant, COUNTRY[cc]["base"]) + href) if href.startswith("/") else href
    if merchant == "jumia" or not href.startswith("/"):
        return url
    return url + ("&" if "?" in url else "?") + TRACK


def tracked(href, merchant):
    if merchant == "jumia" or not href.startswith("/"):
        return href
    return href + ("&" if "?" in href else "?") + TRACK


def pid(href):
    parts = [x for x in href.split("?")[0].split("/") if x]
    if len(parts) > 1 and parts[-1] == "p":
        return parts[-2]
    return parts[-1].replace(".html", "")


def money(n):
    if n % 1:
        return "{:,.2f}".format(n).rstrip("0").rstrip(".")
    return "{:,}".format(int(n))


def head(title, desc, canonical, image, extra="", p="../", og_type="website", cc="eg", rp="../../../"):
    return f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="رِبح">
<meta property="og:locale" content="ar_AR">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{esc(image)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=IBM+Plex+Sans+Arabic:wght@400;500;600&display=swap" rel="stylesheet">
{CSS.format(rp=rp)}
{extra}
</head>
<body>
<header class="top"><div class="top-in">
  <a class="brand" href="{rp}"><b>رِبح</b><span>سوق مختار</span></a>
  <nav class="countries" aria-label="البلد">
    <a href="{rp}" {'aria-current="page"' if cc == 'eg' else ''}>مصر</a>
    <a href="{rp}ae/" {'aria-current="page"' if cc == 'ae' else ''}>الإمارات</a>
  </nav>
</div></header>
<main>"""

FOOT = """</main>
<footer class="foot"><div class="wrap">
  <div class="row"><b>رِبح</b><span>سوق بيجمع منتجات من متاجر حقيقية، وكل منتج بيوديك على صفحته عند المتجر. مش بنبيع ومش بنشحن.</span></div>
  <div class="row"><b>الأسعار</b><span>مجموعة يوم 15 ديسمبر 2026 من المتجر نفسه. السعر المعتمد هو اللي على المتجر وقت الشراء.</span></div>
  <div class="row"><b>الإفصاح</b><span>اللينكات هنا أفلييت: لو اشتريت من لينك، المتجر بيدفع لرِبح عمولة من عنده، والسعر اللي بتدفعه هو سعر المتجر ومش بيتغير بسببنا. التتبّع ما اتأكدش لحد أول أوردر حقيقي.</span></div>
</div></footer>
</body></html>
"""


def product_page(cc, p, cat_items=None):
    c = COUNTRY[cc]
    href, cat, merchant = p[3], p[5], (p[6] if len(p) > 6 else "noon")
    the_id = pid(href)
    name, price, old, img = p[0], p[1], p[2], p[4]
    url = f"{BASE}/p/{cc}/{the_id}/"
    cat_slug = SLUG.get(cat, "all")
    rp = "../../../"
    cat_url = f"{rp}c/{cc}/{cat_slug}/"
    desc = f"{name} بسعر {money(price)} {c['cur']} عند {c['merchant']}، واللينك بيوديك على صفحة المنتج عند المتجر."
    ld = {
        "@context": "https://schema.org", "@type": "Product",
        "name": name, "image": [img], "description": desc, "sku": the_id,
        "offers": {
            "@type": "Offer", "url": url, "price": money(price),
            "priceCurrency": "EGP" if cc == "eg" else "AED",
            "seller": {"@type": "Organization", "name": c["merchant"]},
        },
    }
    extra = ('<script type="application/ld+json">' +
             json.dumps(ld, ensure_ascii=False) + "</script>")
    big = img + ("&width=600" if "?" in img else "?width=600")
    out = head(f"{name} — {money(price)} {c['cur']} | رِبح", desc, url, big, extra,
               og_type="product", cc=cc, rp=rp)
    ctx = rel = ""
    if cat_items and len(cat_items) > 3:
        prices = sorted(x[1] for x in cat_items)
        lo, hi = prices[0], prices[-1]
        cheaper = sum(1 for x in prices if x < price)
        pct = int(round(100.0 * cheaper / len(prices)))
        band = "من أرخص حاجة في القسم" if pct < 25 else (
            "في النص" if pct < 75 else "من أعلى حاجة في القسم")
        ctx = (f'<p class="ctx"><b>مكانه في القسم:</b> {esc(cat)} عند {esc(c["merchant"])} فيه '
               f'{len(cat_items):,} منتج، وأسعاره من {money(lo)} لـ {money(hi)} {c["cur"]}. '
               f'المنتج ده {band}: أرخص من {pct}% من القسم.</p>')
        near = sorted((x for x in cat_items if x[3] != href), key=lambda x: abs(x[1] - price))[:6]
        if near:
            cards = "".join(
                f'<a href="{rp}p/{cc}/{pid(x[3])}/">'
                f'<img src="{esc(x[4] + ("&width=400" if "?" in x[4] else "?width=400"))}" '
                f'alt="{esc(x[0])}" loading="lazy">{esc(x[0][:64])}<b>{money(x[1])} {c["cur"]}</b></a>'
                for x in near)
            rel = (f'<h2 class="rel-h">حاجات تانية من {esc(cat)}</h2>'
                   f'<p class="rel-p">أقرب {len(near)} منتج لسعره في نفس القسم، وكل واحد بيفتح على صفحته هنا.</p>'
                   f'<div class="grid">{cards}</div>')
    out += f"""<div class="single">
<p class="crumb"><a href="{rp}{c['path']}">سوق {c['name']}</a> ← <a href="{cat_url}">{esc(cat)}</a></p>
<h1>{esc(name)}</h1>
<img class="hero" src="{esc(big)}" alt="{esc(name)}" width="420" height="420" loading="eager">
<p class="priceline">{money(price)} <span style="font-size:15px;color:#6C736B">{c['cur']}</span>{f' <s>{money(old)}</s>' if old and old > price else ''}</p>
<p class="specs">{esc(c['merchant'])} · {esc(cat)}</p>
<a class="buy" href="{esc(outbound(href, merchant, cc))}" target="_blank" rel="nofollow sponsored noopener">شوف عند {esc(c['merchant'])} ↗</a>
<p class="disc">إفصاح: اللينك ده لينك أفلييت. لو اشتريت منه، {esc(c['merchant'])} بيدفع لرِبح عمولة من عنده — مش من جيبك. اللي بتدفعه هو سعر المتجر نفسه ومش بيتغير عشانك.</p>
{ctx}
{rel}
<p class="note">السعر والصورة من {esc(c['merchant'])} وقت الجمع ({UPDATED})، وممكن يتغير. الشراء والدفع والشحن كلهم عند المتجر، ورِبح مش بياخد منك أي زيادة. لو اللينك مش فاتح، دوّر على اسم المنتج عند المتجر.</p>
</div>"""
    out += FOOT
    return out, url


def category_page(cc, cat, items, n_all):
    c = COUNTRY[cc]
    rp = "../../../"
    slug = SLUG.get(cat, "all")
    url = f"{BASE}/c/{cc}/{slug}/"
    other = COUNTRY[cc]["other"]
    hreflang = f'<link rel="alternate" hreflang="ar-{("EG" if cc=="eg" else "AE")}" href="{url}">'
    if HAVE.get(other) and cat in HAVE[other]:
        hreflang += f'\n<link rel="alternate" hreflang="ar-{("EG" if other=="eg" else "AE")}" href="{BASE}/c/{other}/{slug}/">'
        hreflang += f'\n<link rel="alternate" hreflang="x-default" href="{BASE}/c/eg/{slug}/">'
    title = f"أرخص {cat} في {c['name']} — أسعار المتجر | رِبح"
    desc = f"{n_all} منتج في قسم {cat} من {c['merchant']}، مرتّبين من الأرخص، بسعر المتجر ولينك مباشر على صفحة كل منتج."
    words = KEYWORDS.get(cat, [])
    bad = EXCLUDE.get(cat, [])
    def score(x):
        t = x[0].lower()
        if bad and any(w in t for w in bad):
            return 2
        return 0 if (words and any(w in t for w in words)) else 1
    cheap = sorted(items, key=lambda x: (score(x), x[1]))[:24]
    maxp = max(x[1] for x in items) if items else 0
    cards = "".join(
        f'<a href="{rp}p/{cc}/{pid(x[3])}/"><img src="{esc(x[4])}" alt="{esc(x[0])}" loading="lazy">'
        f'{esc(x[0][:70])}<b>{money(x[1])} {c["cur"]}</b></a>' for x in cheap)
    out = head(title, desc, url, cheap[0][4] if cheap else "", hreflang, cc=cc, rp=rp)
    out += f"""<div class="single">
<p class="crumb"><a href="{rp}{c['path']}">سوق {c['name']}</a> ← {esc(cat)}</p>
<h1>أرخص {esc(cat)} في {esc(c['name'])}</h1>
<p class="lead">في {n_all} منتج في قسم {esc(cat)} عند {esc(c['merchant'])}، والأسعار بتبدأ من {money(cheap[0][1])} {c['cur']} وتوصل لـ {money(maxp)} {c['cur']}. اللي تحت ده أرخص {len(cheap)} منهم، مرتّبين من الأرخص للأغلى، وكل واحد بيفتح على صفحته عند المتجر.</p>
<p class="lead">السعر اللي بتدفعه هو سعر المتجر نفسه — رِبح مش بيضيف جنيه. وكل منتج مكتوب عليه المتجر اللي هتشتري منه، والعمولة اللي المتجر بيدفعها لرِبح من عنده.</p>
<div class="grid">{cards}</div>
<p class="note">الأسعار مجموعة يوم {UPDATED} وممكن تتغير. القسم بيتحدّث لما الكتالوج يتحدّث، والترتيب هنا من الأرخص للأغلى.</p>
</div>"""
    out += FOOT
    return out, url


HAVE = {}


def deals_page(cc, prods, n_top=48):
    c = COUNTRY[cc]
    rp = "../../"
    url = f"{BASE}/deals/{cc}/"
    other = COUNTRY[cc]["other"]
    top = [p for p in prods if p[2] and p[2] > p[1]]
    top.sort(key=lambda p: (1 - p[1] / p[2]), reverse=True)
    top = top[:n_top]
    hreflang = f'<link rel="alternate" hreflang="ar-{("EG" if cc=="eg" else "AE")}" href="{url}">'
    hreflang += f'\n<link rel="alternate" hreflang="ar-{("EG" if other=="eg" else "AE")}" href="{BASE}/deals/{other}/">'
    hreflang += f'\n<link rel="alternate" hreflang="x-default" href="{BASE}/deals/eg/">'
    title = f"أكبر الخصومات في {c['name']} — أسعار المتجر | رِبح"
    desc = (f"{len(top)} منتج عليهم أكبر خصم عند {c['merchant']} النهاردة، بالسعر القديم والجديد "
            f"زي ما المتجر نفسه معلنهم.")
    cards = "".join(
        f'<a href="{rp}p/{cc}/{pid(p[3])}/"><img src="{esc(p[4] + ("&width=400" if "?" in p[4] else "?width=400"))}" '
        f'alt="{esc(p[0])}" loading="lazy">{esc(p[0][:70])}'
        f'<b>{money(p[1])} {c["cur"]} <s style="font-size:11px;color:#6C736B">{money(p[2])}</s></b></a>'
        for p in top)
    out = head(title, desc, url, top[0][4] if top else "", hreflang, cc=cc, rp=rp)
    out += f"""<div class="single">
<p class="crumb"><a href="{rp}{c['path']}">سوق {c['name']}</a> ← الخصومات</p>
<h1>أكبر الخصومات في {esc(c['name'])}</h1>
<p class="lead">دي أعلى {len(top)} خصم في الكتالوج، مرتّبين من أكبر نسبة خصم لأصغرها. الخصم هنا مش
حساب من عندنا: ده السعر القديم والسعر الحالي اللي المتجر نفسه معلنهم على المنتج، والنسبة بينهم.</p>
<p class="lead">السعر اللي بتدفعه هو السعر الحالي عند المتجر. الخصم ممكن يخلص في أي وقت، وسعر المتجر
هو المعتمد. كل منتج بيفتح على صفحته عند المتجر.</p>
<div class="grid">{cards}</div>
<p class="note">الأسعار مجموعة يوم {UPDATED}. رِبح مش بيبيع ومش بيشحن، ومش بيضيف أي مبلغ على سعر المتجر.</p>
</div>"""
    out += FOOT
    return out, url


def main():
    urls = []
    for cc in ("eg", "ae"):
        f0 = DATA / f"{cc}.json"
        if f0.exists():
            HAVE[cc] = {p[5] for p in json.loads(f0.read_text("utf-8"))["products"]}
    for cc in ("eg", "ae"):
        f = DATA / f"{cc}.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text("utf-8"))
        prods = d["products"]
        by_cat = {}
        for p in prods:
            by_cat.setdefault(p[5], []).append(p)
        HAVE[cc] = set(by_cat.keys())
        body, durl = deals_page(cc, prods)
        outd = ROOT / "deals" / cc / "index.html"
        outd.parent.mkdir(parents=True, exist_ok=True)
        outd.write_text(body, "utf-8")
        urls.append(durl)
        for cat, items in by_cat.items():
            body, url = category_page(cc, cat, items, len(items))
            out = ROOT / "c" / cc / SLUG.get(cat, "all") / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(body, "utf-8")
            urls.append(url)
        for p in prods:
            body, url = product_page(cc, p, by_cat.get(p[5]))
            out = ROOT / "p" / cc / pid(p[3]) / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(body, "utf-8")
            urls.append(url)
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
          f"<url><loc>{BASE}/</loc><lastmod>{UPDATED}</lastmod><priority>1.0</priority></url>",
          f"<url><loc>{BASE}/ae/</loc><lastmod>{UPDATED}</lastmod><priority>1.0</priority></url>"]
    for u in urls:
        sm.append(f"<url><loc>{u}</loc><lastmod>{UPDATED}</lastmod></url>")
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm), "utf-8")
    (ROOT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE, "utf-8")
    print("pages:", len(urls), "sitemap entries:", len(urls) + 2)


if __name__ == "__main__":
    main()
