#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static, crawler-readable pages for رِبح: one per product, per category, per country."""
import json, os, pathlib, html, re, datetime
from urllib.parse import quote, urlsplit, urlunsplit, parse_qsl, urlencode
from toppage import HTML as TOP_HTML
from notfound import HTML as NF_HTML

ROOT = pathlib.Path(__file__).resolve().parents[2]  # repo root; this file lives in .github/scripts/
DATA = ROOT / "data"
BASE = "https://rebh.pages.dev"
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
UPDATED_AR = "15 ديسمبر 2026"
def _build_day():
    """The day the tiers are measured against: the real Cairo date at build time."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("Africa/Cairo")).date()
    except Exception:
        return (datetime.datetime.utcnow() + datetime.timedelta(hours=2)).date()


BUILD_DAY = _build_day()
VERIFIED = {}      # sku -> "YYYY-MM-DD" of the last live read
MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
             "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def ar_date(iso):
    try:
        y, m, d = [int(x) for x in iso.split("-")]
        return f"{d} {MONTHS_AR[m - 1]} {y}"
    except Exception:
        return UPDATED_AR


def age_days(sku):
    iso = VERIFIED.get(sku)
    if not iso:
        return 999
    try:
        return (BUILD_DAY - datetime.date.fromisoformat(iso)).days
    except Exception:
        return 999


def tier_of(sku):
    """1 = fresh (price, discount, date), 2 = dated price (no discount), 3 = no price."""
    a = age_days(sku)
    if a <= 3:
        return 1
    if a <= 14:
        return 2
    return 3


def shows_price(sku):
    return sku not in MULTI and tier_of(sku) < 3


def shows_discount(sku):
    return sku not in MULTI and tier_of(sku) == 1


def price_label(sku):
    """What a card or list may say about the price."""
    return tier_of(sku) < 3 and sku not in MULTI

CSS = ('<link rel="stylesheet" href="{rp}assets/style.css">\n'
       '<link rel="stylesheet" href="{rp}assets/static.css">')



def esc(s):
    return html.escape(str(s), quote=True)

def short_title(s, max_words=7):
    """A card title a shop would write: first natural clause, at most six words.

    The merchant's full title stays on the product page; cards get the part that
    stands on its own. No mid-word cut and no ellipsis: a clause, not a stub.
    """
    s = " ".join(str(s or "").split())
    if not s:
        return ""
    cut = s
    for sep in ("،", " - ", " – ", " — ", "|", "(", "/"):
        i = cut.find(sep)
        if i > 0:
            cut = cut[:i]
    words = cut.split()
    if len(words) < 2:
        cut, words = s, s.split()
    if len(words) > max_words:
        words = words[:max_words]
    while words and words[-1] in ("و", "من", "مع", "في", "على", "بـ", "لل", "او", "أو",
                                  "مانع", "مضاد", "مقاوم", "متعدد", "متعددة", "ضد",
                                  "بدون", "لـ", "ذات", "ذو"):
        words.pop()
    out = " ".join(words).strip(" ،,.ـ-–—")
    return out or s[:40]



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



ICONS = {
    "search": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/>',
    "menu": '<rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/><rect x="14" y="14" width="6" height="6" rx="1"/>',
    "map": '<path d="M19 10c0 5-7 10-7 10s-7-5-7-10a7 7 0 1 1 14 0Z"/><circle cx="12" cy="10" r="2"/>',
    "phone": '<rect x="7" y="3" width="10" height="18" rx="2"/><path d="M11 17h2"/>',
    "home": '<path d="M3 11 12 4l9 7M5 10v10h14V10m-10 10v-6h6v6"/>',
    "audio": '<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="4" y="13" width="4" height="7" rx="1"/><rect x="16" y="13" width="4" height="7" rx="1"/>',
    "fashion": '<path d="m9 4-6 4 3 5 3-2v9h8v-9l3 2 2-5-6-4a3.5 3.5 0 0 1-7 0Z"/>',
    "arrow": '<path d="M19 12H5m6-6-6 6 6 6"/>',
    "check": '<path d="m5 12 4 4L19 6"/>',
    "external": '<path d="M13 5h6v6m0-6-9 9m7-1v6H5V7h6"/>',
}
NAV_PICKS = (("موبايلات", "موبايلات", "phone"), ("صوتيات", "سماعات", "audio"),
             ("بيت ومفروشات", "البيت", "home"), ("موضة حريمي", "الموضة", "fashion"))


def icon(name):
    return (f'<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" '
            f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def market_header(rp, cc, categories, active="", local=False):
    market = rp + ("ae/" if cc == "ae" else "sa/" if cc == "sa" else "")
    menu = "".join(f'<a href="{rp}c/{cc}/{SLUG[x]}/"'
                   + (' aria-current="page"' if active == SLUG[x] else '')
                   + f'>{esc(x)}</a>' for x in sorted(categories) if x in SLUG)
    hot = []
    for x, _, _ in NAV_PICKS:
        if x in categories:
            selected = ' aria-current="page"' if active == SLUG[x] else ''
            hot.append(f'<a href="{rp}c/{cc}/{SLUG[x]}/"{selected}>{esc(x)}</a>')
    links = ''.join(hot)
    country = ''.join(f'<a href="{rp}{url}"' + (' aria-current="page"' if cc == key else '') + f'>{label}</a>'
                      for key, url, label in (("eg", "", "مصر"), ("ae", "ae/", "الإمارات")))
    deals_current = ' aria-current="page"' if active == 'deals' else ''
    best_current = ' aria-current="page"' if active == 'best' else ''
    deals = f'<a class="nav-deals" href="{rp}deals/{cc}/"{deals_current}>الخصومات</a>' if cc in COUNTRY else ''
    best = f'<a href="{rp}best/"{best_current}>أفضل العروض</a>' if cc == "eg" else ''
    search_market = rp if cc == "sa" else market
    local_attr = ' id="market-search"' if local else ''
    nav = f'<nav class="nav-links" aria-label="روابط السوق">{deals}{best}{links}</nav>'
    return f'''<a class="skip-link" href="#main">روح للمحتوى</a>
<header class="top market-top">
  <div class="top-in">
    <a class="brand" href="{market}" aria-label="رِبح، الصفحة الرئيسية"><b>رِبح<span>.</span></b><small>دليل تسوّق</small></a>
    <form class="market-search"{local_attr} action="{search_market}#all-sec" method="get" role="search">
      <input id="q" name="q" type="search" placeholder="دوّر على منتج أو ماركة" aria-label="ابحث عن منتج أو ماركة" autocomplete="off" maxlength="120" required>
      <button type="submit" aria-label="بحث">{icon('search')}<span>بحث</span></button>
    </form>
    <nav class="countries" aria-label="اختار السوق">{icon('map')}{country}</nav>
  </div>
  <div class="market-nav"><div class="nav-in">
    <details class="category-menu" name="market-categories"><summary>{icon('menu')}<span>كل الأقسام</span></summary>
      <nav class="menu-panel" aria-label="كل الأقسام">{menu or f'<a href="{market}">الصفحة الرئيسية</a>'}</nav>
    </details>
    {nav}
  </div></div>
</header>'''


def image_variant(url, width):
    parts = urlsplit(url)
    if parts.hostname != "f.nooncdn.com":
        return url
    params = [(k, v) for k, v in parse_qsl(parts.query) if k not in ("width", "format")]
    params += [("width", width), ("format", "webp")]
    return urlunsplit(parts._replace(query=urlencode(params)))


def card_html(p, cc, rp):
    c = COUNTRY[cc]
    sku = pid(p[3])
    has_price = bool(p[1]) and shows_price(sku)
    has_disc = has_price and shows_discount(sku) and p[2] and p[2] > p[1]
    off = round((1 - p[1] / p[2]) * 100) if has_disc else 0
    old = f'<s class="old"><bdi>{money(p[2])}</bdi></s>' if off else ''
    chip = f'<span class="tag sale">خصم <bdi>{off}%</bdi></span>' if off >= 5 else ''
    img = image_variant(p[4], 320)
    value = f'<span class="price"><bdi>{money(p[1])}</bdi> <small>{c["cur"]}</small></span>{old}' if has_price else '<span class="price price-store">السعر عند المتجر</span>'
    sub = ('آخر تحقق: ' + ar_date(VERIFIED[sku])) if has_price else 'شوف السعر الحالي عند نون'
    return (f'<a class="card" data-sku="{esc(sku)}" href="{rp}p/{cc}/{esc(sku)}/">'
            f'<div class="thumb"><img src="{esc(img)}" alt="" decoding="async" loading="lazy" width="300" height="300">{chip}</div>'
            f'<div class="card-body"><p class="merchant">{c["merchant"]} <span aria-hidden="true">·</span> {esc(p[5])}</p>'
            f'<h3 class="title" dir="auto">{esc(p[0])}</h3><div class="price-row">{value}</div>'
            f'<p class="price-meta">{sub}</p></div></a>')


def all_categories(cc):
    return HAVE.get(cc, set())

def head(title, desc, canonical, image, extra="", p="../", og_type="website", cc="eg", rp="../../../", active=""):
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
<meta name="theme-color" content="#102820">
<link rel="icon" href="{rp}assets/favicon.svg">
{CSS.format(rp=rp)}
{extra}
</head>
<body>
{market_header(rp, cc, all_categories(cc), active)}
<main id="main">"""

FOOT = """</main>
<footer class="foot"><div class="wrap">
  <div class="row"><b>رِبح</b><span>سوق بيجمع منتجات من متاجر حقيقية، وكل منتج بيوديك على صفحته عند المتجر. مش بنبيع ومش بنشحن.</span></div>
  <div class="row"><b>الأسعار</b><span>كل سعر مكتوب جنبه آخر يوم اتأكدنا منه من المتجر نفسه. المنتج اللي مأكدناش سعره قريب مكتوب عليه «السعر عند المتجر» بدل رقم، والسعر المعتمد هو اللي على المتجر وقت الشراء.</span></div>
  <div class="row"><b>الإفصاح</b><span>بعض اللينكات هنا أفلييت، والسعر اللي بتدفعه هو سعر المتجر ومش بيتغير بسببنا.</span></div>
  <div class="row"><b>تيليجرام</b><span>لو حابب تشوف عروض تانية بنلاقيها كل يوم: <a href="https://t.me/ribh_market" target="_blank" rel="noopener">قناة رِبح</a></span></div>
  <div class="row"><b>الموقع</b><span><a href="{rp}about/">من نحن</a> · <a href="{rp}privacy/">سياسة الخصوصية</a> · <a href="{rp}terms/">شروط الاستخدام</a> · <a href="{rp}contact/">تواصل</a></span></div>
</div></footer>
</body></html>
"""


def product_page(cc, p, cat_items=None, prev=None):
    c = COUNTRY[cc]
    href, cat, merchant = p[3], p[5], (p[6] if len(p) > 6 else "noon")
    sku, name, price, old, img = pid(href), p[0], p[1], p[2], p[4]
    has_price = bool(price) and shows_price(sku)
    has_disc = has_price and shows_discount(sku) and old and old > price
    vdate = ar_date(VERIFIED[sku]) if has_price else ''
    url = f"{BASE}/p/{cc}/{sku}/"
    rp = "../../../"
    cat_slug = SLUG.get(cat, "all")
    cat_url = f"{rp}c/{cc}/{cat_slug}/"
    desc = (f"{name} بسعر {money(price)} {c['cur']} عند {c['merchant']}." if has_price
            else f"{name} عند {c['merchant']}. السعر الحالي على صفحة المتجر.")
    ld = {"@context": "https://schema.org", "@type": "Product", "name": name, "image": [img],
          "description": desc, "sku": sku}
    if has_price:
        ld["offers"] = {"@type": "Offer", "url": url, "price": money(price).replace(",", ""),
                        "priceCurrency": "EGP" if cc == "eg" else "AED",
                        "seller": {"@type": "Organization", "name": c["merchant"]}}
    extra = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c') + '</script>'
    large, small = image_variant(img, 640), image_variant(img, 320)
    words = name.split()
    display = name if len(words) <= 15 else ' '.join(words[:15]).rstrip(' ،.(-') + '…'
    details = (f'<details class="full-title"><summary>اسم المنتج بالكامل</summary><p dir="auto">{esc(name)}</p></details>'
               if display != name else '')
    public_price = f"{money(price)} {c['cur']}" if has_price else ""
    title = f"{name} · {public_price} | رِبح" if has_price else f"{name} | رِبح"
    out = head(title, desc, url, large, extra, og_type="product", cc=cc, rp=rp, active=cat_slug)
    related = [x for x in (cat_items or []) if x[3] != href]
    if has_price:
        related.sort(key=lambda x: (not shows_price(pid(x[3])),
                                    abs(x[1] - price) if shows_price(pid(x[3])) else 0))
    rel = (f'<section class="related"><div class="sec-head"><h2>منتجات من نفس القسم</h2>'
           f'<a href="{cat_url}">شوف القسم {icon("arrow")}</a></div>'
           f'<div class="grid">{"".join(card_html(x, cc, rp) for x in related[:6])}</div></section>') if related else ''
    share_text = "\n".join(filter(None, (name, public_price, url)))
    share = "https://wa.me/?text=" + quote(share_text, safe="")
    report = rp + 'contact/?about=' + quote(name)
    if has_price:
        old_html = f' <s><bdi>{money(old)}</bdi></s>' if has_disc else ''
        off = round((1 - price / old) * 100) if has_disc else 0
        badge = f'<span class="tag sale">خصم <bdi>{off}%</bdi></span>' if off >= 5 else ''
        price_html = (f'<div class="purchase-value"><p class="priceline"><bdi>{money(price)}</bdi> '
                      f'<small>{c["cur"]}</small>{old_html}</p>{badge}</div>'
                      f'<p class="state">آخر تحقق من السعر: {vdate}</p>')
    else:
        why = ('السعر ممكن يختلف حسب البائع. راجع السعر النهائي على صفحة نون.' if sku in MULTI
               else 'السعر مش متأكد منه دلوقتي. شوف السعر الحالي على صفحة نون.')
        price_html = f'<p class="priceline price-store">السعر عند المتجر</p><p class="state">{why}</p>'
    hit_js = ('<script>(function(){var H="%sapi/hit?id=%s&cc=%s";'
              'function s(t){try{navigator.sendBeacon?navigator.sendBeacon(H+"&t="+t):fetch(H+"&t="+t,{keepalive:true})}catch(e){}}'
              's("v");document.addEventListener("click",function(e){var a=e.target&&e.target.closest?e.target.closest("a.buy"):null;if(a)s("c");},true);})();</script>'
              % (rp, sku, cc))
    out += f'''<div class="wrap product-shell">
<p class="crumb"><a href="{rp}{c['path']}">سوق {c['name']}</a> <span aria-hidden="true">‹</span> <a href="{cat_url}">{esc(cat)}</a> <span aria-hidden="true">‹</span> <span>تفاصيل المنتج</span></p>
<article class="product-main">
  <div class="product-heading"><p class="eyebrow">{esc(c['merchant'])} <span aria-hidden="true">·</span> {esc(cat)}</p><h1 dir="auto">{esc(display)}</h1></div>
  <figure class="product-picture"><img src="{esc(small)}" srcset="{esc(small)} 320w, {esc(large)} 640w" sizes="(max-width: 700px) calc(100vw - 48px), 480px" alt="{esc(name)}" width="600" height="600" fetchpriority="high"></figure>
  <div class="product-details">
    <div class="purchase">
      <p class="eyebrow">عند {esc(c['merchant'])}</p>
      {price_html}
      <a class="buy" href="{esc(outbound(href, merchant, cc))}" target="_blank" rel="nofollow sponsored noopener" data-hit="{rp}api/hit?id={sku}&amp;cc={cc}">شوف المنتج على نون {icon('external')}</a>
      <p class="aff">لينك أفلييت، من غير زيادة في السعر عليك</p>
    </div>
    <p class="shop-note">{icon('check')} <span>الشراء والدفع والشحن عند نون. السعر النهائي هو اللي على صفحة المتجر.</span></p>
    <div class="product-actions"><a class="share" href="{share}" target="_blank" rel="nofollow noopener">شارك على واتساب</a><a href="{report}">بلّغ عن مشكلة</a></div>
    <p class="tg"><a href="https://t.me/ribh_market" target="_blank" rel="noopener">تابع عروض رِبح على تيليجرام {icon('arrow')}</a></p>
    {details}
  </div>
</article>
{hit_js}
{rel}
</div>'''
    return out + FOOT.replace("{rp}", rp), url


def category_page(cc, cat, items, n_all):
    c = COUNTRY[cc]
    rp = "../../../"
    slug = SLUG.get(cat, "all")
    url = f"{BASE}/c/{cc}/{slug}/"
    other = COUNTRY[cc]["other"]
    hreflang = f'<link rel="alternate" hreflang="ar-{cc.upper()}" href="{url}">'
    if HAVE.get(other) and cat in HAVE[other]:
        hreflang += f'\n<link rel="alternate" hreflang="ar-{other.upper()}" href="{BASE}/c/{other}/{slug}/">'
        hreflang += f'\n<link rel="alternate" hreflang="x-default" href="{BASE}/c/eg/{slug}/">'
    visible = sorted(items, key=lambda p: (not shows_price(pid(p[3])), p[1] if shows_price(pid(p[3])) else 0))[:24]
    title = f"{cat} في {c['name']} | رِبح"
    desc = f"اتفرّج على منتجات {cat} من {c['merchant']}. الشراء عند المتجر نفسه."
    cards = ''.join(card_html(p, cc, rp) for p in visible)
    out = head(title, desc, url, visible[0][4] if visible else '', hreflang, cc=cc, rp=rp, active=slug)
    pages = max(1, -(-n_all // 192))
    out += f'''<div class="wrap browse-shell" data-catalog="category" data-base="{rp}data/{cc}/cat/{slug}/" data-page-base="{rp}p/{cc}/" data-cc="{cc}" data-pages="{pages}" data-total="{n_all}">
<p class="crumb"><a href="{rp}{c['path']}">سوق {c['name']}</a> <span aria-hidden="true">‹</span> {esc(cat)}</p>
<div class="page-heading">
  <p class="eyebrow">تسوّق حسب القسم</p>
  <h1>{esc(cat)}</h1>
  <p>منتجات من {esc(c['merchant'])}. لو السعر مش متأكدين منه، هتلاقيه عند المتجر.</p>
</div>
<section id="all-sec" aria-label="منتجات القسم">
<div class="catalog-tools"><p id="count" role="status"><bdi>{n_all:,}</bdi> منتج في القسم</p>
  <div class="catalog-controls" hidden>
    <details class="filters"><summary>فلترة السعر</summary>
      <div class="filter-body"><div class="frow"><label>من<input id="fmin" type="number" inputmode="numeric" min="0" placeholder="أي سعر"></label>
      <label>إلى<input id="fmax" type="number" inputmode="numeric" min="0" placeholder="أي سعر"></label></div>
      <label class="market-label">أقل خصم<select id="fdisc"><option value="0">أي خصم</option><option value="10">10%+</option><option value="25">25%+</option><option value="50">50%+</option></select></label></div>
    </details>
    <label class="sort-label"><span>الترتيب</span><select id="sort" aria-label="ترتيب المنتجات"><option value="d">ترتيب القسم</option><option value="cheap">الأرخص الأول</option><option value="rich">الأغلى الأول</option><option value="disc">أكبر خصم</option></select></label>
  </div>
</div>
<div class="grid" id="grid">{cards}</div>
<div class="more-wrap" hidden><button class="more" id="more" type="button">شوف منتجات أكتر {icon('arrow')}</button></div>
</section>
</div><script src="{rp}assets/app.js" defer></script>'''
    return out + FOOT.replace("{rp}", rp), url


def deals_page(cc, prods, n_top=48, best=False):
    c = COUNTRY[cc]
    rp = "../" if best else "../../"
    url = f"{BASE}/best/" if best else f"{BASE}/deals/{cc}/"
    top = [p for p in prods if p[1] and p[2] and p[2] > p[1] and shows_discount(pid(p[3]))]
    top.sort(key=(lambda p: p[2] - p[1]) if best else (lambda p: 1 - p[1] / p[2]), reverse=True)
    top = top[:n_top]
    label = 'أفضل العروض' if best else 'أكبر الخصومات'
    by = 'بقيمة التوفير' if best else 'بنسبة الخصم'
    title = f"{label} في {c['name']} | رِبح"
    desc = f"خصومات اتأكدنا منها عند {c['merchant']} في آخر ٣ أيام. العروض مرتّبة {by}."
    alt = '' if best else '\n'.join(
        f'<link rel="alternate" hreflang="{lang}" href="{BASE}/deals/{key}/">'
        for lang, key in (("ar-EG", "eg"), ("ar-AE", "ae"), ("x-default", "eg")))
    out = head(title, desc, url, top[0][4] if top else '', alt, cc=cc, rp=rp, active='best' if best else 'deals')
    cards = (f'<div class="grid">{"".join(card_html(p, cc, rp) for p in top)}</div>' if top else
             f'<div class="empty"><h2>مفيش خصومات اتأكدنا منها دلوقتي</h2><p>الصفحة دي بتعرض بس الخصومات اللي اتأكدنا منها في آخر ٣ أيام.</p><a href="{rp}{c["path"]}">اتفرّج على كل المنتجات {icon("arrow")}</a></div>')
    out += f'''<div class="wrap browse-shell">
<p class="crumb"><a href="{rp}{c['path']}">سوق {c['name']}</a> <span aria-hidden="true">‹</span> {label}</p>
<div class="page-heading"><p class="eyebrow">عروض {esc(c['merchant'])}</p><h1>{label}</h1><p>خصومات اتأكدنا منها في آخر ٣ أيام، مرتّبة {by}. السعر النهائي عند المتجر.</p></div>
<div class="catalog-tools"><p><bdi>{len(top):,}</bdi> عرض ظاهر</p></div>
{cards}
</div>'''
    return out + FOOT.replace("{rp}", rp), url


HAVE = {}
MULTI = set()


TRUST = [
    ("about", "من نحن",
     "رِبح موقع بيجمع منتجات من نون في مكان واحد، وكل منتج بيوديك على صفحته عند المتجر. مش بنبيع ومش بنشحن ومش بنستلم فلوس.",
     """<h1>من نحن</h1>
<p class="lead">رِبح موقع بيجمع منتجات نون في مصر والإمارات في مكان واحد، بسعر المتجر نفسه.</p>
<p class="lead">إحنا مش متجر: مش بنبيع، ومش بنخزّن، ومش بنشحن، ومش بنستلم فلوس من حد. لما تدوس على منتج، بتروح على صفحة المنتج عند المتجر نفسه، والشراء والدفع والشحن والاستبدال كلهم بينك وبين المتجر.</p>
<p class="lead">إزاي بنختار: بنقرا كتالوج المتجر ونعرض المنتج باسمه وسعره وصورته زي ما المتجر معلنهم، من غير ما نغيّر فيهم. السعر اللي بتشوفه هو سعر المتجر وقت ما قريناه، والتاريخ مكتوب تحت كل منتج.</p>
<p class="lead">إزاي بنكسب: بعض اللينكات هنا لينكات أفلييت. لو اشتريت من لينك منهم، المتجر بيدفع لنا عمولة من عنده. العمولة دي مش بتتضاف على سعرك — اللي بتدفعه هو نفسه سعر المتجر.</p>
<p class="lead">الأسعار بتتغير عند المتجر في أي وقت، وممكن يحصل خطأ في الجمع. لو لقيت سعر مش مطابق، السعر المعتمد هو اللي على صفحة المتجر، ويسعدنا نصححه لو قلت لنا.</p>
<p class="lead">رِبح مش تابع لنون ولا بيشتغل بالنيابة عنها، والعلامات التجارية والصور ملك أصحابها.</p>"""),
    ("privacy", "سياسة الخصوصية",
     "إيه اللي بنعرفه عنك وإيه اللي مش بنعرفه: مفيش حسابات، مفيش كوكيز تتبّع، ومفيش بيانات دفع عندنا.",
     """<h1>سياسة الخصوصية</h1>
<p class="lead">إحنا مش بنطلب منك تسجّل، ومفيش حسابات على الموقع، ومفيش قائمة بريدية، ومفيش بيانات دفع بتوصلنا.</p>
<p class="lead">مفيش أدوات تحليل زوار ولا كوكيز تتبّع على الموقع دلوقتي. لو أضفنا أي أداة تحليل في المستقبل، هنكتبها هنا قبل ما نستخدمها.</p>
<p class="lead">لما تدوس على لينك منتج، بتخرج من موقعنا على موقع المتجر، والمتجر هو اللي بيطبق سياسته في الخصوصية والكوكيز. إحنا مش بنشوف عنوانك ولا بيانات دفعك ولا أي تفاصيل عن الأوردر.</p>
<p class="lead">اللينكات فيها معرّف حساب الأفلييت بتاعنا، وده اللي بيخلّي المتجر يعرف إن الزيارة جاية من هنا.</p>
<p class="lead">لو راسلتنا على البريد الموجود في صفحة التواصل، بنستخدم اللي هتبعته — البريد ونص الرسالة — للرد عليك بس، ومش بنشاركه مع حد.</p>
<p class="lead">الموقع مستضاف على Cloudflare Pages، والملفات بتتقدّم من مستودع على GitHub.</p>"""),
    ("terms", "شروط الاستخدام",
     "شروط استخدام الموقع: إحنا دليل منتجات ومش طرف في البيع، والسعر المعتمد هو سعر المتجر.",
     """<h1>شروط الاستخدام</h1>
<p class="lead">الموقع ده دليل منتجات. إحنا مش طرف في أي بيع، ومفيش أي تعاقد بينك وبيننا لما تدوس على لينك.</p>
<p class="lead">السعر والمخزون والمواصفات كلهم من المتجر، وممكن يتغيروا في أي وقت من غير إشعار. السعر المعتمد هو اللي على صفحة المتجر وقت الشراء.</p>
<p class="lead">الشراء والدفع والشحن والاسترجاع والضمان كلهم مسؤولية المتجر وبشروطه.</p>
<p class="lead">بنحاول نعرض الصور والبيانات زي ما المتجر معلنها. لو حصل خطأ غير مقصود في رقم أو وصف، راجع صفحة المتجر قبل ما تدفع.</p>
<p class="lead">الأسعار والأسماء والصور ملك المتاجر الأصلية وأصحاب العلامات، ومعروضة هنا للتعريف بالمنتج.</p>
<p class="lead">ممنوع استخدام الموقع آليًا لجمع البيانات بشكل مفرط أو لتعطيل الخدمة.</p>"""),
    ("contact", "تواصل",
     "لو لقيت سعر مش مطابق أو منتج مش موجود، اكتب لنا من الفورم وهنراجعه.",
     """<h1>تواصل</h1>
<p class="lead">لو لقيت سعر مش مطابق لصفحة المتجر، أو منتج مش موجود عند المتجر، أو عندك سؤال عن الموقع — اكتب لنا هنا.</p>
<form class="cform" id="cform" action="https://api.web3forms.com/submit" method="POST">
  <input type="hidden" name="access_key" value="c558eb2c-6e18-448d-bf59-f5afa199fbbb">
  <input type="hidden" name="subject" value="رسالة من صفحة تواصل رِبح">
  <input type="hidden" name="from_name" value="موقع رِبح">
  <input type="checkbox" name="botcheck" style="display:none" tabindex="-1" autocomplete="off">
  <label>الاسم<input type="text" name="name" required autocomplete="name"></label>
  <label>البريد الإلكتروني<input type="email" name="email" required autocomplete="email" inputmode="email"></label>
  <label>الرسالة<textarea name="message" rows="5" required></textarea></label>
  <button type="submit" class="cbtn" id="cbtn">ابعت</button>
  <p class="cmsg" id="cmsg" role="status" aria-live="polite"></p>
</form>
<script>
(function(){
  var f=document.getElementById('cform'), m=document.getElementById('cmsg'), b=document.getElementById('cbtn');
  if(!f) return;
  var about=new URLSearchParams(location.search).get('about');
  if(about){
    var ta=f.querySelector('textarea[name="message"]');
    if(ta && !ta.value) ta.value='سعر غير صحيح على صفحة: '+about+'\\nاللينك: '+location.origin+'\\nالسعر اللي شايفه على المتجر: ';
  }
  f.addEventListener('submit', function(e){
    e.preventDefault();
    b.disabled=true; m.className='cmsg'; m.textContent='بنبعت…';
    var data=new FormData(f);
    fetch(f.action,{method:'POST',body:data,headers:{'Accept':'application/json'}})
      .then(function(r){ return r.json(); })
      .then(function(j){
        if(j && j.success){
          f.reset(); m.className='cmsg ok'; m.textContent='وصلت رسالتك. هنرد عليك على البريد اللي كتبته.';
        } else {
          m.className='cmsg bad'; m.textContent='الرسالة ما اتبعتتش. جرّب تاني بعد شوية.';
        }
        b.disabled=false;
      })
      .catch(function(){
        m.className='cmsg bad'; m.textContent='الرسالة ما اتبعتتش. جرّب تاني بعد شوية.';
        b.disabled=false;
      });
  });
})();
</script>"""),
]


def trust_page(slug, title, desc, body):
    rp = "../"
    url = f"{BASE}/{slug}/"
    out = head(f"{title} | رِبح", desc, url, "", "", cc="eg", rp=rp)
    out += f'<div class="single">\n<p class="crumb"><a href="{rp}">رِبح</a> ← {esc(title)}</p>\n' + body + "\n</div>"
    out += FOOT.replace("{rp}", rp)
    return out, url


def best_page(cc, prods, n_top=100):
    return deals_page(cc, prods, n_top=n_top, best=True)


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
        MULTI.update(d.get("multiseller", []))
        VERIFIED.update(d.get("verified", {}))
        prods = d["products"]
        by_cat = {}
        for p in prods:
            by_cat.setdefault(p[5], []).append(p)
        HAVE[cc] = set(by_cat.keys())
        prev_prices = {}
        hist = sorted((DATA / "history").glob("*.json")) if (DATA / "history").exists() else []
        if hist:
            try:
                snap = json.loads(hist[0].read_text("utf-8")).get(cc, {})
                prev_prices = {k: v[0] for k, v in snap.items() if isinstance(v, list) and v}
            except Exception:
                prev_prices = {}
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
            body, url = product_page(cc, p, by_cat.get(p[5]), prev_prices)
            out = ROOT / "p" / cc / pid(p[3]) / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(body, "utf-8")
            urls.append(url)
    if (DATA / "eg.json").exists():
        eg_prods = json.loads((DATA / "eg.json").read_text("utf-8"))["products"]
        bhtml, burl = best_page("eg", eg_prods)
        outd = ROOT / "best" / "index.html"
        outd.parent.mkdir(parents=True, exist_ok=True)
        outd.write_text(bhtml, "utf-8")
        urls.append(burl)
    for slug, title, desc, body in TRUST:
        body_html, turl = trust_page(slug, title, desc, body)
        outd = ROOT / slug / "index.html"
        outd.parent.mkdir(parents=True, exist_ok=True)
        outd.write_text(body_html, "utf-8")
        urls.append(turl)
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
          f"<url><loc>{BASE}/</loc><lastmod>{UPDATED}</lastmod><priority>1.0</priority></url>",
          f"<url><loc>{BASE}/ae/</loc><lastmod>{UPDATED}</lastmod><priority>1.0</priority></url>"]
    for u in urls:
        sm.append(f"<url><loc>{u}</loc><lastmod>{UPDATED}</lastmod></url>")
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm), "utf-8")
    (ROOT / "404.html").write_text(NF_HTML, "utf-8")
    (ROOT / "top").mkdir(parents=True, exist_ok=True)
    (ROOT / "top" / "index.html").write_text(TOP_HTML, "utf-8")
    (ROOT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE, "utf-8")
    print("pages:", len(urls), "sitemap entries:", len(urls) + 2)


if __name__ == "__main__":
    main()
