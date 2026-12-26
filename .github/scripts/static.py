#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static, crawler-readable pages for رِبح: one per product, per category, per country."""
import json, os, pathlib, html, re, datetime, bisect
from urllib.parse import quote, urlsplit, urlunsplit, parse_qsl, urlencode
from toppage import HTML as TOP_HTML
from notfound import HTML as NF_HTML
from catalogue import (order as cat_order, score as cat_score, words as title_words,
                       hits as kw_hits, BRANDS, brand_of, variant_key)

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

CAT_PER_PAGE = 24    # cards per static category page; every product gets an internal link

# Budget ("under X") landing pages. The Pages ceiling is permanent, so files are
# not free: one page per department, and only when the band is a real filter.
BANDS = {
    "eg": (500, 1000, 2000, 3000, 5000, 10000, 20000),
    "ae": (50, 100, 200, 500, 1000, 2000, 5000),
}
# Caps people actually type, taken from Google autocomplete for Egypt
# («موبايل تحت 5000»، «افضل لابتوب تحت 20000»، «ساعة ذكية تحت 2000»). A cap here
# is only used when it also passes the share test below, so the page stays a
# filter rather than the whole department. The UAE has no equivalent data, so it
# keeps the share-based rule alone.
DEMAND_EG = {
    "موبايلات": (5000, 7000, 10000),
    "لابتوبات": (20000, 30000),
    "تابلت": (5000, 10000),
    "صوتيات": (1000, 2000),
    "ساعات ذكية": (1000, 2000, 3000),
    "شاشات وتلفزيون": (10000, 15000),
    "أجهزة منزلية": (3000, 5000),
    "مطبخ": (1000, 2000),
    "أحذية": (1000, 2000),
    "شنط": (500, 1000),
    "عطور": (1000, 2000),
    "عناية بالبشرة": (500, 1000),
}
BAND_MIN = 25          # enough products to be worth a page
BAND_MAX_SHARE = 0.6   # a band holding most of the department is not a filter
BAND_PER_DEPT = 3
BAND_PAGES = 40        # hard cap per country


# A title that opens with these is the mount or the stand, not the device itself:
# «حامل تلفزيون», «حامل لاب توب», «حامل كاميرا». Only checked at the head of the
# title, so a real product that merely bundles a holder is untouched.
ACCESSORY_HEAD = ("حامل", "holder")


def band_good(cc, cat, items):
    """Products with a verified price that the catalogue scorer puts in this department."""
    kws = KEYWORDS.get(cat)
    if not kws:
        return []
    exc = EXCLUDE.get(cat, ())
    out = []
    for p in items:
        if not (p[1] and p[1] > 0 and shows_price(pid(p[3]))):
            continue
        if cat_score(p[0], kws, exc) <= 0:
            continue
        if kw_hits(title_words(p[0])[:2], ACCESSORY_HEAD):
            continue
        out.append(p)
    return out


def band_pages(cc, cat, items):
    """Which budget pages this department gets.

    Egypt: the caps people actually search for, kept only when each one holds at
    least BAND_MIN products and covers at most BAND_MAX_SHARE of the department.
    Elsewhere, or when no demanded cap qualifies: the tightest band that passes
    the same two tests, so a department still gets one page rather than none.
    """
    good = band_good(cc, cat, items)
    total = len(good)
    if total < BAND_MIN:
        return []
    out = []
    for cap in DEMAND_EG.get(cat, ()) if cc == "eg" else ():
        sel = [p for p in good if p[1] <= cap]
        n = len(sel)
        if BAND_MIN <= n <= BAND_MAX_SHARE * total:
            out.append((cap, sel))
        if len(out) >= BAND_PER_DEPT:
            return out
    if out:
        return out
    for cap in sorted(BANDS.get(cc, ())):
        sel = [p for p in good if p[1] <= cap]
        n = len(sel)
        if BAND_MIN <= n <= BAND_MAX_SHARE * total:
            return [(cap, sel)]
    return []

CAT_MAX_PAGES = 3    # temporary cap: Cloudflare Pages Free allows 20,000 files per deployment
FEED_ROWS = []       # (cc, product) for the atom feed


def cat_sorted(items):
    """The order the category page has always shown: priced first, cheapest first."""
    return sorted(items, key=lambda p: (not shows_price(pid(p[3])),
                                        p[1] if shows_price(pid(p[3])) else 0))


def pager(cc, slug, page, pages, rp):
    """Plain links to the other pages of the category, so a crawler can walk them."""
    if pages <= 1:
        return ""
    base = rp + "c/" + cc + "/" + slug + "/"

    def link(n, label, cls="", rel=""):
        href = base if n == 1 else base + str(n) + "/"
        attrs = ' rel="' + rel + '"' if rel else ""
        if n == page:
            attrs += ' aria-current="page"'
        klass = "page-link" + (" " + cls if cls else "")
        return '<a class="' + klass + '" href="' + href + '"' + attrs + ">" + label + "</a>"

    parts = []
    if page > 1:
        parts.append(link(page - 1, "الصفحة اللي فاتت", "prev", "prev"))
    last = 0
    for n in sorted({1, pages, page - 1, page, page + 1}):
        if not 1 <= n <= pages:
            continue
        if n - last > 1:
            parts.append('<span class="page-gap" aria-hidden="true">…</span>')
        parts.append(link(n, str(n)))
        last = n
    if page < pages:
        parts.append(link(page + 1, "الصفحة اللي جاية", "next", "next"))
    return '<nav class="pager" aria-label="صفحات القسم">' + "".join(parts) + "</nav>"


def feed_xml(rows, n=100):
    """Atom feed of the catalogue: something an aggregator or a bot can follow."""
    stamp = BUILD_DAY.isoformat() + "T09:00:00+02:00"
    rows = sorted(rows, key=lambda r: (bool(shows_discount(pid(r[1][3]))),
                                       VERIFIED.get(pid(r[1][3]), ""), r[1][1] or 0), reverse=True)
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           '<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="ar">',
           "<title>رِبح — منتجات وعروض من نون</title>",
           '<link href="' + BASE + '/feed.xml" rel="self"/>',
           '<link href="' + BASE + '/"/>',
           "<id>" + BASE + "/</id>",
           "<updated>" + stamp + "</updated>",
           "<author><name>رِبح</name></author>"]
    for cc, p in rows[:n]:
        c = COUNTRY[cc]
        sku = pid(p[3])
        url = BASE + "/p/" + cc + "/" + sku + "/"
        day = VERIFIED.get(sku) or BUILD_DAY.isoformat()
        price = money(p[1]) + " " + c["cur"] if p[1] and shows_price(sku) else "السعر عند المتجر"
        summary = p[0] + " — " + price + " عند " + c["merchant"] + "."
        out += ["<entry>",
                "<title>" + esc(p[0]) + "</title>",
                '<link href="' + url + '"/>',
                "<id>" + url + "</id>",
                "<updated>" + day + "T09:00:00+02:00</updated>",
                "<summary>" + esc(summary) + "</summary>",
                '<category term="' + esc(p[5]) + '"/>',
                "</entry>"]
    out.append("</feed>")
    return "\n".join(out)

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
    """1 = fresh (price, discount, date), 2 = last known price with its date (no discount),
    3 = no price (unverified for more than 30 days)."""
    a = age_days(sku)
    if a <= 3:
        return 1
    if a <= 30:
        return 2
    return 3


# Past this many days the page stops printing a number and sends the reader to the
# store instead, which is the same state a product with no readable buy box already
# uses. A hundred and twenty days, not thirty: at 160 reads a day the rotation takes
# 119 days, so this window is the one the read budget can actually hold, and nothing
# falls off a cliff while the catalogue-size decision is pending. The number still
# carries its own check date, so a four-month-old price is a dated observation, not
# a claim of freshness. The three-day line that governs promotion is a different
# question and lives in the queue rules.
PRICE_MAX_AGE_DAYS = 120


def shows_price(sku):
    return sku not in MULTI and tier_of(sku) < 3 and age_days(sku) <= PRICE_MAX_AGE_DAYS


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
    "down": '<path d="M12 5v14m-6-6 6 6 6-6"/>',
    "compare": '<path d="M4 8h13m0 0-3-3m3 3-3 3M20 16H7m0 0 3-3m-3 3 3 3"/>',
    "link": '<path d="M9.5 14.5 14.5 9.5M8.5 11.5 7 13a3.5 3.5 0 0 0 5 5l1.5-1.5m0-9L15 5a3.5 3.5 0 0 1 5 5l-1.5 1.5"/>',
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
      <input id="q" name="q" type="search" placeholder="دوّر على منتج أو ماركة" aria-label="ابحث عن منتج أو ماركة" autocomplete="off" list="qs" maxlength="120" required>
      <datalist id="qs"></datalist>
      <button type="submit" aria-label="بحث">{icon('search')}<span>بحث</span></button>
    </form>
    <div class="top-actions">
      <a class="saved-link" href="{rp}saved/" aria-label="المنتجات المحفوظة" title="المنتجات المحفوظة"><svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20s-7-4.35-7-9.5A3.9 3.9 0 0 1 12 7.6 3.9 3.9 0 0 1 19 10.5c0 5.15-7 9.5-7 9.5Z"/></svg><span class="saved-count" data-saved-count hidden></span><i class="saved-drop" data-saved-drop hidden>نزل</i></a>
      <nav class="countries" aria-label="اختار السوق">{icon('map')}{country}</nav>
    </div>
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


HEART = ('<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" '
         'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
         '<path d="M12 20s-7-4.35-7-9.5A3.9 3.9 0 0 1 12 7.6 3.9 3.9 0 0 1 19 10.5c0 5.15-7 9.5-7 9.5Z"/></svg>')


CMP = ('<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" '
       'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
       '<path d="M4 8h13m0 0-3-3m3 3-3 3M20 16H7m0 0 3-3m-3 3 3 3"/></svg>')


def ar_day(iso):
    """A short date for a card line: 16 ديسمبر."""
    try:
        y, m, d = [int(x) for x in iso.split("-")]
        return f"{d} {MONTHS_AR[m - 1]}"
    except Exception:
        return UPDATED_AR


def drop_info(series):
    """A drop we measured ourselves: the latest reading against the one before it.

    Returns (amount, previous_day, latest_day, readings) or None. One reading is
    not a trend, so a product with a single stored price never claims a drop, and
    a price that went up never gets a drop badge.
    """
    pts = [(d, pr) for d, pr, _ in (series or []) if pr]
    if len(pts) < 2:
        return None
    prev_day, prev = pts[-2]
    last_day, last = pts[-1]
    if last >= prev:
        return None
    return (prev - last, prev_day, last_day, len(pts))



MIN_RANK_POP = 30          # below this, a percentile is not worth claiming
PRICE_RANK = {}            # sku -> (percent of the population priced higher, population size)
VARIANTS = {}              # sku -> products that differ from it only by size
BRAND_PEERS = {}           # sku -> other products of the same brand in the category
CHEAPER = {}               # sku -> up to three cheaper products from the same category
_BRAND = {}                # title -> brand, computed once per title


def brand_of_cached(title):
    if title not in _BRAND:
        _BRAND[title] = brand_of(title)
    return _BRAND[title]
_VK = {}                   # title -> variant_key, computed once per title


def _vk(title):
    if title not in _VK:
        _VK[title] = variant_key(title)
    return _VK[title]


def fresh_label(iso):
    """How old the price reading is, in words a shopper reads without thinking."""
    try:
        d = datetime.date.fromisoformat(iso)
    except Exception:
        return ar_date(iso) if iso else ""
    days = (BUILD_DAY - d).days
    if days <= 0:
        return "النهاردة"
    if days == 1:
        return "امبارح"
    if days == 2:
        return "قبل يومين"
    if days <= 10:
        return f"قبل {days} أيام"
    return ar_date(iso)


def rel_span(iso):
    """The date the price was actually read, printed as a date.

    This used to be a word («النهاردة», «امبارح») recomputed in the browser, which
    was only true while the build and the reader agreed on what day it was. On the
    morning of 26 December 2026 a page built the day before still said «النهاردة»,
    and that word meant 25 December. A date cannot drift that way: it is the
    product's own check date, printed as written, and a reader can compare it with
    today without trusting us. The span keeps its class and its data-verified
    attribute so app.js can still judge staleness from the same date.
    """
    return f'<span class="rel" data-verified="{esc(iso or "")}">{ar_date(iso) if iso else ""}</span>'


def days_word(n):
    """A gap between two readings, in words: one day, two days, four days."""
    return "يوم واحد" if n == 1 else ("يومين" if n == 2 else f"{n} أيام")


def price_population(items):
    """The prices a percentile may be computed from: only products whose price
    this site is allowed to print. A withheld price never enters the population,
    so the rank can never leak a number the withholding rule hides."""
    out = []
    for p in items:
        if p[1] and shows_price(pid(p[3])):
            out.append(float(p[1]))
    out.sort()
    return out


def price_rank(price, prices):
    """(percent of the population more expensive than this price, population)."""
    n = len(prices)
    if n < MIN_RANK_POP or not price:
        return None
    higher = len(prices) - bisect.bisect_right(prices, float(price))
    pct = round(higher * 100 / n)
    if pct < 3 or pct > 99:
        return None
    return pct, n



def saving_amount(price, old):
    """(amount saved, percent) from one pair of numbers, so the two can never disagree."""
    if not price or not old or old <= price:
        return 0, 0
    return old - price, round((1 - price / old) * 100)


def stability(series):
    """How often our own readings moved, and how many readings that is based on.

    Returns (changes, readings). Never describes a price as stable on fewer than
    three readings, because two points cannot show stability.
    """
    pts = [(d, pr) for d, pr, _ in (series or []) if pr]
    changes = sum(1 for i in range(1, len(pts)) if pts[i][1] != pts[i - 1][1])
    return changes, len(pts)


_CARD = {}   # (sku, cc, rp) -> rendered card, because the same product appears on many pages


def card_html(p, cc, rp):
    key = (pid(p[3]), cc, rp)
    if key in _CARD:
        return _CARD[key]
    _CARD[key] = html_out = _card_html(p, cc, rp)
    return html_out


def _card_html(p, cc, rp):
    c = COUNTRY[cc]
    sku = pid(p[3])
    unavail_since = UNAVAIL.get(sku)
    has_price = bool(p[1]) and shows_price(sku) and not unavail_since
    has_disc = has_price and shows_discount(sku) and p[2] and p[2] > p[1]
    off = PCT.get(sku) if has_disc else None   # merchant's printed percentage only
    old = f'<s class="old"><bdi>{money(p[2])}</bdi></s>' if off else ''
    chip = f'<span class="tag sale">خصم <bdi>{off}%</bdi></span>' if off else ''
    drop = drop_info(HIST.get(sku)) if has_price else None
    drop_tag = (f'<span class="tag drop">نزل <bdi>{money(drop[0])}</bdi> {c["cur"]}</span>' if drop else '')
    img = image_variant(p[4], 320)
    saved_amount, _pct = saving_amount(p[1], p[2]) if has_disc else (0, 0)
    # the saving is arithmetic on two prices we read; it is not a percentage claim
    save_chip = (f'<span class="saving-amt">وفّر <bdi>{money(saved_amount)}</bdi></span>'
                 if saved_amount and has_disc else '')
    if unavail_since:
        value = '<span class="price price-store">غير متوفر</span>'
        sub = 'المتجر بيقول مش متوفر دلوقتي'
    elif has_price:
        value = f'<span class="price"><bdi>{money(p[1])}</bdi> <small>{c["cur"]}</small></span>{old}{save_chip}'
        sub = 'آخر تحقق: ' + rel_span(VERIFIED[sku])
    else:
        value = '<span class="price price-store">السعر عند المتجر</span>'
        sub = 'شوف السعر الحالي عند نون'
    brand = brand_of(p[0])
    return (f'<article class="card" data-sku="{esc(sku)}" data-cat="{esc(p[5])}" data-brand="{esc(brand)}" data-price="{p[1] if has_price else ""}" data-old="{p[2] if has_disc else ""}">'
            f'<button class="save" type="button" aria-pressed="false" aria-label="حفظ المنتج">{HEART}</button>'
            f'<button class="cmp" type="button" aria-pressed="false" aria-label="ضيف للمقارنة">{CMP}</button>'
            f'<a class="card-hit" href="{rp}p/{cc}/{esc(sku)}/">'
            f'<div class="thumb"><img src="{esc(img)}" alt="" decoding="async" loading="lazy" width="300" height="300">{chip}{drop_tag}</div>'
            f'<div class="card-body"><p class="merchant">{c["merchant"]} <span aria-hidden="true">·</span> {esc(p[5])}</p>'
            f'<h3 class="title" dir="auto">{esc(p[0])}</h3><div class="price-row">{value}</div>'
            f'<p class="price-meta">{sub}</p></div></a></article>')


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
<link rel="alternate" type="application/atom+xml" title="رِبح — عروض" href="{BASE}/feed.xml">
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
<link rel="preconnect" href="https://f.nooncdn.com" crossorigin>
<link rel="preload" href="{rp}assets/fonts/readex-pro-arabic.woff2" as="font" type="font/woff2" crossorigin>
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
  <div class="row"><b>التحديث</b><span>آخر تحديث للكتالوج: {updated}. بنقرا الأسعار على دفعات كل يوم، وكل منتج مكتوب جنبه آخر يوم اتأكدنا منه.</span></div>
  <div class="row"><b>الموقع</b><span><a href="{rp}about/">من نحن</a> · <a href="{rp}privacy/">سياسة الخصوصية</a> · <a href="{rp}terms/">شروط الاستخدام</a> · <a href="{rp}contact/">تواصل</a></span></div>
</div></footer>
</body></html>
"""
FOOT = FOOT.replace("{updated}", ar_date(BUILD_DAY.isoformat()))


# The first day a history row is a reading we actually took. Files written before
# this date were whole-catalogue snapshots of the prices we were publishing, so a
# row's date there is a publication date, not a reading date. The page has to say
# which is which instead of calling both a قراءة.
REAL_READINGS_FROM = "2026-12-21"


def is_reading(day):
    """True when a history row for this day is a reading we took on that day."""
    return day >= REAL_READINGS_FROM


def about_phrase(day):
    """Name a past day in a comparison by what it actually is."""
    return f'قراءة {ar_day(day)}' if is_reading(day) else f'السعر المنشور في {ar_day(day)}'


def days_word_hist(n):
    """How many days the record holds, in words, without calling each one a reading."""
    return "يوم واحد" if n == 1 else ("يومين" if n == 2 else f"{n} أيام")


def reads_word(n):
    """How many readings we hold, in words: a count of two is قراءتين, not 2 قراءات."""
    return 'قراءتين' if n == 2 else f'{n} قراءات'


def history_block(cc, sku, series):
    """What our own daily readings say about this price.

    Every number here is a price this site published on that day; nothing is
    estimated and nothing is back-filled. With one reading there is no block at
    all, because one point is not a history.
    """
    c = COUNTRY[cc]
    pts = [(d, pr) for d, pr, _ in (series or []) if pr]
    if len(pts) < 2:
        return ''
    lo = min(p for _, p in pts)
    hi = max(p for _, p in pts)
    n_real = sum(1 for d, _ in pts if is_reading(d))
    n_pub = len(pts) - n_real
    first_day, first_price = pts[0]
    last_day, last_price = pts[-1]
    delta = last_price - first_price
    if delta < 0:
        change = f'نزل <bdi>{money(-delta)}</bdi> {c["cur"]} عن {about_phrase(first_day)}'
    elif delta > 0:
        change = f'زاد <bdi>{money(delta)}</bdi> {c["cur"]} عن {about_phrase(first_day)}'
    else:
        change = f'مستقر من {about_phrase(first_day)}'
    lo_days = [d for d, p in pts if p == lo]
    chart = ''
    if len(pts) >= 3:
        w, h = 320, 76
        n = len(pts)
        span = (hi - lo) or 1
        coords = [(6 + i * (w - 12) / (n - 1), h - 10 - (p - lo) / span * (h - 26))
                  for i, (_, p) in enumerate(pts)]
        line = ' '.join(f'{x:.1f},{y:.1f}' for x, y in coords)
        dots = ''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.4"/>' for x, y in coords[:-1])
        last_x, last_y = coords[-1]
        chart = (f'<svg class="spark" viewBox="0 0 {w} {h}" role="img" '
                 f'aria-label="سعر المنتج في {n} {"قراءات" if not n_pub else "أيام"} من {ar_day(first_day)} لـ {ar_day(last_day)}">'
                 f'<polyline points="{line}" fill="none" stroke="#175941" stroke-width="2" '
                 f'stroke-linecap="round" stroke-linejoin="round"/>'
                 f'<g fill="#175941" opacity=".45">{dots}</g>'
                 f'<circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="4" fill="#175941"/></svg>')
    readings = ('<details class="readings"><summary>آخر الأيام</summary><table><thead><tr><th>اليوم</th>'
                '<th>السعر</th><th>النوع</th></tr></thead><tbody>'
                + ''.join(f'<tr><td>{ar_day(d)}</td><td><bdi>{money(pr)}</bdi> {c["cur"]}</td>'
                          f'<td>{"قراءة" if is_reading(d) else "سعر منشور"}</td></tr>'
                          for d, pr in reversed(pts[-5:]))
                + '</tbody></table></details>')
    span_txt = f'{days_word_hist(len(pts))} من {ar_day(first_day)} لـ {ar_day(last_day)}'
    if n_pub == 0:
        hist_note = (f'السجل هنا فيه {span_txt}، وكل يوم منها قراءة أخدناها من '
                     f'{esc(c["merchant"])} في اليوم المكتوب جنبه.')
    elif n_real == 0:
        hist_note = (f'السجل هنا فيه {span_txt}، وكلها قبل {ar_day(REAL_READINGS_FROM)}: '
                     f'كل رقم فيها هو السعر اللي كنا بننشره في اليوم المكتوب جنبه، مش قراءة أخدناها فيه.')
    else:
        first_real = next(d for d, _ in pts if is_reading(d))
        earlier = (f'الأيام اللي قبل {ar_day(first_real)} هي السعر اللي كنا بننشره في اليوم المكتوب '
                   f'جنبها، مش قراءات أخدناها فيه')
        if n_real == 1:
            later = (f'{ar_day(last_day)} هي القراءة الوحيدة اللي أخدناها من '
                     f'{esc(c["merchant"])} في اليوم المكتوب جنبها')
        else:
            later = (f'ومن {ar_day(first_real)} لـ {ar_day(last_day)} كل يوم قراءة أخدناها من '
                     f'{esc(c["merchant"])} في اليوم المكتوب جنبه')
        hist_note = f'السجل هنا فيه {span_txt}. {earlier}، و{later}.'
    head_html = (f'<div class="phist-head"><h2 id="phist-h">سجل السعر</h2>'
                 f'<p>{hist_note}</p></div>')
    changes, n_reads = stability(series)
    if n_reads >= 3:
        unit = reads_word(n_reads) if not n_pub else days_word_hist(n_reads)
        stab = (f'<p class="phist-stab">السعر اتغير <bdi>{changes}</bdi> مرة في آخر {unit}.</p>'
                if changes else
                f'<p class="phist-stab">السعر زي ما هو في آخر {unit}.</p>')
    else:
        stab = ''
    if lo == hi:
        # a flat price does not need a chart, a heading and two lines saying the
        # same thing: one sentence, and the readings stay behind the fold-out
        return (f'<section class="phist is-flat">'
                f'<p class="phist-flat">السعر زي ما هو على <bdi>{money(lo)}</bdi> {c["cur"]} '
                f'من {ar_day(first_day)} لـ {ar_day(last_day)} '
                f'({reads_word(n_reads) if not n_pub else days_word_hist(n_reads)}).</p>'
                f'{readings}</section>')
    body = f'''{chart}
  <dl class="phist-facts">
    <div><dt>أقل سعر</dt><dd><bdi>{money(lo)}</bdi> <small>{c["cur"]}</small><span>{ar_day(lo_days[0])}</span></dd></div>
    <div><dt>أعلى سعر</dt><dd><bdi>{money(hi)}</bdi> <small>{c["cur"]}</small></dd></div>
    <div><dt>آخر يوم في السجل</dt><dd><bdi>{money(last_price)}</bdi> <small>{c["cur"]}</small><span>{ar_day(last_day)}</span></dd></div>
  </dl>
  <p class="phist-change">{change}</p>'''
    return f'''<section class="phist" aria-labelledby="phist-h">
  {head_html}
  {body}
  {stab}
  {readings}
</section>'''


def product_page(cc, p, cat_items=None, hist=None):
    c = COUNTRY[cc]
    href, cat, merchant = p[3], p[5], (p[6] if len(p) > 6 else "noon")
    sku, name, price, old, img = pid(href), p[0], p[1], p[2], p[4]
    unavail_since = UNAVAIL.get(sku)
    has_price = bool(price) and shows_price(sku) and not unavail_since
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
    other = COUNTRY[cc]["other"]
    if sku in SKUS.get(other, ()):
        extra = (f'<link rel="alternate" hreflang="ar-{cc.upper()}" href="{url}">'
                 f'<link rel="alternate" hreflang="ar-{other.upper()}" href="{BASE}/p/{other}/{sku}/">'
                 f'<link rel="alternate" hreflang="x-default" href="{url}">' + extra)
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
    tg = ("https://t.me/share/url?url=" + quote(url, safe="") +
          "&text=" + quote("\n".join(filter(None, (name, public_price))), safe=""))
    report = rp + 'contact/?about=' + quote(name)
    rank = PRICE_RANK.get(sku)
    if has_price:
        old_html = f' <s><bdi>{money(old)}</bdi></s>' if has_disc else ''
        off = PCT.get(sku) if has_disc else None   # the merchant's own printed number
        badge = f'<span class="tag sale">خصم <bdi>{off}%</bdi></span>' if off else ''
        drop = drop_info((hist or {}).get(sku))
        amount, pct = saving_amount(price, old)
        # the saving is the merchant's was-price arithmetic, not our measurement, so it is
        # attributed to the merchant instead of reading like a Ribh finding
        save_line = (f'<p class="saving">توفير معلن من {esc(c["merchant"])}: '
                     f'<bdi>{money(amount)}</bdi> {c["cur"]}</p>' if amount else '')
        low_pts = [(d, pr) for d, pr, _ in (hist or {}).get(sku, []) if pr]
        low_val = min((pr for _, pr in low_pts), default=None) if (has_price and low_pts) else None
        low_day = ([d for d, pr in low_pts if pr == low_val][0] if low_val is not None else None)
        verdict_items = []
        # a ranking is a stronger claim than a price, so it only stands while the price is
        # fresh: past 72 hours the comparison is drawn from a number we just told the
        # reader may be wrong, and it goes.
        if rank and age_days(sku) < 3:
            pct_rank, pop = rank
            verdict_items.append(
                f'<li class="v-rank"><span class="v-text">ترتيب السعر: أرخص من <bdi>{pct_rank}%</bdi> من المنتجات '
                f'اللي بنتابعها في القسم (<bdi>{pop:,}</bdi> منتج)، بأسعار آخر قراءة لكل واحد</span>'
                f'<span class="rank-bar" role="img" aria-label="أرخص من {pct_rank}% من المنتجات اللي بنتابعها في القسم">'
                f'<i style="width:{max(2, pct_rank)}%"></i></span></li>')
        if drop:
            verdict_items.append(
                f'<li class="v-drop">{icon("down")} نزل <bdi>{money(drop[0])}</bdi> {c["cur"]} '
                f'عن {about_phrase(drop[1])}</li>')
        if low_val is not None and low_val == price and len(low_pts) >= 2:
            # the current price IS the lowest we ever read: say that once, without
            # printing the same number twice in a row. One reading is not a record, so
            # a single point never gets called a low.
            verdict_items.append(
                f'<li class="v-low"><span class="v-text">ده أقل سعر في سجلنا للمنتج ده '
                f'<span class="v-when">'
                f'({reads_word(len(low_pts)) if all(is_reading(d) for d, _ in low_pts) else days_word_hist(len(low_pts))}'
                f' من {ar_day(low_pts[0][0])})</span></span></li>')
        elif low_val is not None and len(low_pts) >= 2:
            verdict_items.append(
                f'<li class="v-low"><span class="v-text">أقل سعر في سجلنا <bdi>{money(low_val)}</bdi> '
                f'{c["cur"]} <span class="v-when">يوم {ar_day(low_day)}</span></span></li>')
        verdict = '<ul class="verdict">' + ''.join(verdict_items) + '</ul>'
        # the verification date is what makes an old price honest, so it sits with the price.
        # Past three days it stops being a price we stand behind: the pill turns amber, loses
        # its tick, and says in plain words that the number may have moved.
        # Green is only honest inside a day, the only window where "verified" is true of a
        # merchant price. 24-72h is amber and says it may have moved; past 72h a pill of any
        # colour is decoration, so the page uses a sentence instead.
        age_d = age_days(sku)
        # the pill carries its own date and the merchant name so app.js can re-age it
        # against the visitor's today: a green pill on a price read five days ago is a
        # false claim of freshness, and a static page cannot notice the day turning.
        pill_attrs = (f'data-verified="{esc(VERIFIED.get(sku) or "")}" '
                      f'data-date="{esc(ar_date(VERIFIED.get(sku)))}" '
                      f'data-merchant="{esc(c["merchant"])}"')
        if age_d == 0:
            verify_pill = (f'<p class="verified-pill" {pill_attrs}>{icon("check")} آخر تحقق: '
                           f'{rel_span(VERIFIED[sku])}</p>')
            age_note = ''
        elif age_d <= 2:
            verify_pill = (f'<p class="verified-pill is-stale" {pill_attrs}>آخر تحقق: {rel_span(VERIFIED[sku])}'
                           f' — السعر ممكن يكون اتغير عند {esc(c["merchant"])}</p>')
            age_note = ''
        else:
            verify_pill = ''
            age_note = (f'<p class="price-age is-old">السعر ده اتأكدنا منه {ar_date(VERIFIED.get(sku))}'
                        f' — {rel_span(VERIFIED[sku])}. ممكن يكون اتغير، والسعر الحالي على نون.</p>')
        price_html = (f'<div class="purchase-value">{age_note}<p class="priceline"><bdi>{money(price)}</bdi> '
                      f'<small>{c["cur"]}</small>{old_html}</p>{badge}</div>{verify_pill}{save_line}{verdict}')
    else:
        if unavail_since:
            gone = (BUILD_DAY - datetime.date.fromisoformat(unavail_since)).days if unavail_since else 0
            label = ('غير متوفر عند المتجر من ' + ar_date(unavail_since)) if gone >= 7 \
                    else 'غير متوفر عند المتجر دلوقتي'
            price_html = (f'<p class="priceline price-store">غير متوفر</p>'
                          f'<p class="state">{label}. شوف صفحة نون لو رجع تاني.</p>')
        else:
            why = ('السعر ممكن يختلف حسب البائع. راجع السعر النهائي على صفحة نون.' if sku in MULTI
                   else 'السعر مش متأكد منه دلوقتي. شوف السعر الحالي على صفحة نون.')
            price_html = f'<p class="priceline price-store">السعر عند المتجر</p><p class="state">{why}</p>'
    facts_items = []
    brand = brand_of_cached(name)
    if brand:
        facts_items.append(('الماركة', esc(brand.title())))
    facts_items.append(('القسم', f'<a href="{cat_url}">{esc(cat)}</a>'))
    facts_items.append(('المتجر', esc(c['merchant'])))
    facts = ('<dl class="facts">' + ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in facts_items) + '</dl>')
    brand_peers = BRAND_PEERS.get(sku, [])
    variants = VARIANTS.get(sku, [])
    cheaper = CHEAPER.get(sku, []) if (has_price and rank and rank[0] < 50) else []
    def peer_cards(rows):
        return ''.join(card_html(x, cc, rp) for x in rows)
    peers = ''
    if variants:
        peers += (f'<section class="related peers"><div class="sec-head"><h2>نفس الموديل بسعة أو مقاس تاني</h2>'
                  f'<a href="{cat_url}">شوف القسم {icon("arrow")}</a></div>'
                  f'<div class="grid">{peer_cards(variants)}</div></section>')
    if cheaper:
        # the cards carry their own dates, but a row of prices with different ages still
        # invites a conclusion the page has not earned: say the ages differ, and by how
        # much at the worst, in the comparison's own line
        aged = [(age_days(s), s) for s in [sku] + [pid(x[3]) for x in cheaper] if VERIFIED.get(s)]
        old_age, old_sku = max(aged) if aged else (0, sku)
        new_age, new_sku = min(aged) if aged else (0, sku)
        if len(aged) < 2:
            age_note = ''
        elif old_age == new_age:
            age_note = (f'<p class="sec-note">كل الأسعار هنا من قراءة واحدة، '
                        f'{rel_span(VERIFIED.get(sku))}.</p>')
        else:
            age_note = (f'<p class="sec-note">الأسعار هنا مش كلها من نفس اليوم: أقدمها '
                        f'{rel_span(VERIFIED.get(old_sku))} وأحدثها {rel_span(VERIFIED.get(new_sku))}. '
                        f'المقارنة بسعر آخر قراءة لكل منتج، وبين أقدمهم وأحدثهم '
                        f'{days_word(old_age - new_age)} فرق.</p>')
        peers += (f'<section class="related peers cheaper"><div class="sec-head"><h2>أرخص منه في نفس القسم</h2>'
                  f'<a href="{cat_url}">شوف القسم {icon("arrow")}</a></div>'
                  f'{age_note}<div class="grid">{peer_cards(cheaper)}</div></section>')
    if brand_peers:
        peers += (f'<section class="related peers"><div class="sec-head"><h2>من نفس الماركة</h2>'
                  f'<a href="{cat_url}">شوف القسم {icon("arrow")}</a></div>'
                  f'<div class="grid">{peer_cards(brand_peers)}</div></section>')
    hit_js = f'<script src="{rp}assets/hit.js" defer></script>'
    # one label for every surface that sends the reader to the merchant: once a price is
    # more than three days old, the honest promise is the live price, not this number
    buy_label = "شوف السعر الحالي على نون" if age_days(sku) >= 3 else "شوف المنتج على نون"
    hist_html = history_block(cc, sku, (hist or {}).get(sku)) if has_price else ''
    bar_price = (f'<bdi>{money(price)}</bdi> <small>{c["cur"]}</small>' if has_price
                 else f'<span class="bar-store">السعر عند المتجر</span>')
    bar = (f'<div class="buybar"><div class="buybar-in"><span class="buybar-price">{bar_price}</span>'
           f'<a class="buy" href="{esc(outbound(href, merchant, cc))}" target="_blank" rel="nofollow sponsored noopener" data-hit="{rp}api/hit?id={sku}&amp;cc={cc}">{buy_label} {icon("external")}</a></div></div>')
    out += f'''<div class="wrap product-shell" data-product data-sku="{esc(sku)}" data-cc="{cc}" data-cat="{esc(cat)}" data-price="{price if has_price else ''}" data-old="{old if has_disc else ''}">
<p class="crumb"><a href="{rp}{c['path']}">سوق {c['name']}</a> <span aria-hidden="true">‹</span> <a href="{cat_url}">{esc(cat)}</a> <span aria-hidden="true">‹</span> <span>تفاصيل المنتج</span></p>
<article class="product-main">
  <div class="product-heading"><img class="head-thumb" src="{esc(small)}" alt="" aria-hidden="true" width="76" height="76" loading="lazy" decoding="async"><p class="eyebrow">{esc(c['merchant'])} <span aria-hidden="true">·</span> {esc(cat)}</p><h1 dir="auto">{esc(display)}</h1></div>
  <figure class="product-picture"><img src="{esc(small)}" srcset="{esc(small)} 320w, {esc(large)} 640w" sizes="(max-width: 700px) calc(100vw - 48px), 480px" alt="{esc(name)}" width="600" height="600" fetchpriority="high"><figcaption>الصورة من {esc(c['merchant'])}</figcaption></figure>
  <div class="purchase">
    <p class="eyebrow">عند {esc(c['merchant'])}</p>
    {price_html}
    <a class="buy" href="{esc(outbound(href, merchant, cc))}" target="_blank" rel="nofollow sponsored noopener" data-hit="{rp}api/hit?id={sku}&amp;cc={cc}">{buy_label} {icon('external')}</a>
    <p class="aff">إحنا دليل، مش متجر: بنقرا أسعار نون على دفعات، وكل منتج مكتوب جنبه تاريخ آخر قراءة. الشراء والدفع والشحن عند نون. بعض اللينكات أفلييت والسعر ما بيتغيرش عليك.</p>
  </div>
  <div class="product-details">
    <p class="shop-note">{icon('check')} <span>الشراء والدفع والشحن عند نون. السعر النهائي هو اللي على صفحة المتجر.</span></p>
    <div class="product-actions"><button class="product-save" type="button" aria-pressed="false">{HEART}<span>احفظ</span></button><button class="compare" type="button" data-compare aria-pressed="false">{icon('compare')} قارن</button><div class="share-wrap"><button class="share" type="button" data-share-menu aria-expanded="false">{icon('link')} شارك</button><div class="share-menu" hidden><a href="{share}" target="_blank" rel="nofollow noopener">واتساب</a><a href="{tg}" target="_blank" rel="nofollow noopener">تيليجرام</a><button type="button" data-copy="{url}">انسخ اللينك</button></div></div><a href="{report}">بلّغ عن مشكلة</a></div>
    <p class="hesitate">مش مستعجل؟ <button class="linkish" type="button" data-save-hint>احفظه</button> — بنسجّل السعر اللي شفته، ولما ترجع هتلاقي اللي نزل.</p>
    {facts}
    <p class="tg"><a href="https://t.me/ribh_market" target="_blank" rel="noopener">تابع عروض رِبح على تيليجرام {icon('arrow')}</a></p>
    {details}
  </div>
</article>
{hist_html}
{bar}
{hit_js}
{peers}
{rel}
</div><script src="{rp}assets/app.js" defer></script>'''
    return out + FOOT.replace("{rp}", rp), url


def brand_chips(cc, items, rp, limit=8):
    """The brands these products actually name, as links into search."""
    counts = {}
    for p in items:
        t = set(title_words(p[0]))
        for b in BRANDS:
            if b in t or any(w.startswith(b) and len(b) >= 4 for w in t):
                counts[b] = counts.get(b, 0) + 1
    top = [b for b, n in sorted(counts.items(), key=lambda kv: -kv[1]) if n >= 3][:limit]
    return ''.join(f'<a class="chip" href="?b={quote(b)}" data-brand="{esc(b)}">{esc(b.title())}</a>' for b in top)


PRICE_BUCKETS = ((0, 500, 'أقل من 500'), (500, 1000, '500–1,000'),
                 (1000, 2500, '1,000–2,500'), (2500, 5000, '2,500–5,000'),
                 (5000, 0, 'أكثر من 5,000'))


def category_page(cc, cat, items, n_all, page=1):
    c = COUNTRY[cc]
    rp = "../../../" if page == 1 else "../../../../"
    slug = SLUG.get(cat, "all")
    static_pages = min(max(1, -(-len(items) // CAT_PER_PAGE)), CAT_MAX_PAGES)
    page = max(1, min(page, static_pages))
    url = f"{BASE}/c/{cc}/{slug}/" + ("" if page == 1 else f"{page}/")
    other = COUNTRY[cc]["other"]
    hreflang = f'<link rel="alternate" hreflang="ar-{cc.upper()}" href="{url}">'
    if HAVE.get(other) and cat in HAVE[other]:
        hreflang += f'\n<link rel="alternate" hreflang="ar-{other.upper()}" href="{BASE}/c/{other}/{slug}/">'
        hreflang += f'\n<link rel="alternate" hreflang="x-default" href="{BASE}/c/eg/{slug}/">'
    ordered = items  # already relevance-ordered by catalogue.order() in main()
    visible = ordered[(page - 1) * CAT_PER_PAGE: page * CAT_PER_PAGE]
    title = f"{cat} في {c['name']} | رِبح"
    desc = f"اتفرّج على منتجات {cat} من {c['merchant']}. الشراء عند المتجر نفسه."
    cards = ''.join(card_html(p, cc, rp) for p in visible)
    out = head(title, desc, url, visible[0][4] if visible else '', hreflang, cc=cc, rp=rp, active=slug)
    pager_html = pager(cc, slug, page, static_pages, rp)
    _bands = band_pages(cc, cat, items) if page == 1 else []
    band_row = ('<p class="plain-link"><a href="' + rp + 'budget/' + cc + '/">تسوّق بالميزانية</a> <span>—</span> '
                + ' '.join('<a href="' + rp + 'budget/' + cc + '/' + slug + '/' + str(k) + '/">أقل من '
                           + money(k) + ' ' + c["cur"] + '</a>' for k, _ in _bands)
                + ' <a href="' + rp + 'budget/' + cc + '/">كل الميزانيات</a></p>') if _bands else ''

    pages = max(1, -(-n_all // 192))
    buckets = ''.join(
        f'<a class="chip" href="?min={lo or ""}&amp;max={hi or ""}" data-min="{lo or ""}" data-max="{hi or ""}">{label}</a>'
        for lo, hi, label in PRICE_BUCKETS)
    brands = brand_chips(cc, items, rp)
    out += f'''<div class="wrap browse-shell" data-catalog="category" data-base="{rp}data/{cc}/cat/{slug}/" data-page-base="{rp}p/{cc}/" data-cc="{cc}" data-pages="{pages}" data-total="{n_all}" data-built="{BUILD_DAY.isoformat()}">
<p class="crumb"><a href="{rp}{c['path']}">سوق {c['name']}</a> <span aria-hidden="true">‹</span> {esc(cat)}</p>
<div class="page-heading">
  <div class="ph-main"><p class="eyebrow">تسوّق حسب القسم</p><h1>{esc(cat)}</h1></div>
  <p class="heading-meta"><bdi>{n_all:,}</bdi> منتج من {esc(c['merchant'])} · السعر النهائي عند المتجر</p>
</div>
<section id="all-sec" aria-label="منتجات القسم">
<div class="catalog-tools"><p id="count" role="status"><bdi>{n_all:,}</bdi> منتج في القسم</p>
  <div class="catalog-controls">
    <details class="filters"><summary>فلترة السعر</summary>
      <div class="filter-body"><div class="frow"><label>من<input id="fmin" type="number" inputmode="numeric" min="0" placeholder="أي سعر"></label>
      <label>إلى<input id="fmax" type="number" inputmode="numeric" min="0" placeholder="أي سعر"></label></div>
      <label class="market-label">أقل خصم<select id="fdisc"><option value="0">أي خصم</option><option value="10">10%+</option><option value="25">25%+</option><option value="50">50%+</option></select></label></div>
    </details>
    <label class="sort-label"><span>الترتيب</span><select id="sort" aria-label="ترتيب المنتجات"><option value="d">ترتيب القسم</option><option value="cheap">الأرخص الأول</option><option value="rich">الأغلى الأول</option><option value="disc">أكبر خصم</option></select></label>
  </div>
</div>
<nav class="chips" aria-label="فلترة سريعة بالسعر">{buckets}<a class="chip chip-sort" href="?sort=disc" data-sort="disc">الأعلى خصماً</a><button class="chip chip-clear" type="button" id="clear-filters" hidden>امسح الفلاتر</button></nav>
{'<nav class="chips brands" aria-label="ماركات في القسم">' + brands + '</nav>' if brands else ''}
<div class="grid" id="grid">{cards}</div>
{pager_html}
<div class="more-wrap" hidden><button class="more" id="more" type="button">شوف منتجات أكتر {icon('arrow')}</button></div>
</section>
{band_row}
<p class="plain-link"><a href="{rp}all/{cc}/{slug}/">قائمة نصية بكل منتجات القسم</a> <span>— كل الأسماء والروابط في صفحة واحدة، من غير صور</span></p>
</div><script src="{rp}assets/app.js" defer></script>'''
    return out + FOOT.replace("{rp}", rp), url


def all_page(cc, cat, items):
    """A plain text index of one department: every product as a link, no images, no prices.

    This exists so a crawler can reach every product page from a category in one
    hop without shipping 486 cards. It is deliberately not a shopping page.
    """
    c = COUNTRY[cc]
    slug = SLUG.get(cat, "all")
    url = BASE + "/all/" + cc + "/" + slug + "/"
    rp = "../../../"
    cat_url = rp + "c/" + cc + "/" + slug + "/"
    rows = sorted(items, key=lambda p: (p[0] or ""))
    title = "كل منتجات " + cat + " في " + c["name"] + " — قائمة نصية | رِبح"
    desc = ("قائمة نصية بكل منتجات قسم " + cat + " عند " + c["merchant"]
            + "، بالاسم والكود، من غير صور ولا أسعار. السعر على صفحة كل منتج.")
    # a crawl surface, not a landing page: walk the links, do not index the list
    robots = '<meta name="robots" content="noindex, follow">'
    out = head(title, desc, url, "", robots, cc=cc, rp=rp, active=slug)
    lis = "".join(
        '<li><a href="' + rp + "p/" + cc + "/" + pid(p[3]) + '/" dir="auto">' + esc(p[0])
        + '</a> <span class="sku">' + esc(pid(p[3])) + "</span></li>" for p in rows)
    out += ('<div class="wrap single">'
            '<p class="crumb"><a href="' + rp + c["path"] + '">سوق ' + c["name"]
            + '</a> <span aria-hidden="true">‹</span> <a href="' + cat_url + '">' + esc(cat)
            + '</a> <span aria-hidden="true">‹</span> قائمة نصية</p>'
            '<div class="page-heading"><div class="ph-main"><p class="eyebrow">قائمة نصية</p>'
            '<h1>كل منتجات ' + esc(cat) + '</h1></div>'
            '<p class="heading-meta"><bdi>' + format(len(rows), ",") + '</bdi> منتج · من غير صور ولا أسعار</p></div>'
            '<p class="lead">دي قائمة نصية بأسماء المنتجات وروابطها، عشان توصل لأي منتج بسرعة. '
            'مش صفحة عرض: مفيش صور ولا أسعار هنا، والسعر وآخر تاريخ تحقق تلاقيهم على صفحة المنتج نفسه.</p>'
            '<ul class="plain-index">' + lis + '</ul>'
            '<p class="note"><a href="' + cat_url + '">ارجع لعرض القسم</a></p>'
            '</div>')
    return out + FOOT.replace("{rp}", rp), url



def budget_page(cc, cat, cap, sel, bands):
    c = COUNTRY[cc]
    slug = SLUG.get(cat, "all")
    url = BASE + "/budget/" + cc + "/" + slug + "/" + str(cap) + "/"
    rp = "../../../../"
    cat_url = rp + "c/" + cc + "/" + slug + "/"
    hub = rp + "budget/" + cc + "/"
    unit = "جنيه" if cc == "eg" else "درهم"
    cap_txt = money(cap) + " " + unit
    shown = sel[:48]
    n = len(sel)
    title = cat + " تحت " + cap_txt + " في " + c["name"] + " | رِبح"
    desc = (str(len(shown)) + " منتج من قسم " + cat + " بسعر أقل من " + cap_txt + " عند " + c["merchant"]
            + "، بأسعار مكتوب جنبها تاريخ آخر تحقق من المتجر.")
    ld = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "سوق " + c["name"], "item": BASE + "/" + c["path"]},
              {"@type": "ListItem", "position": 2, "name": cat, "item": BASE + "/c/" + cc + "/" + slug + "/"},
              {"@type": "ListItem", "position": 3, "name": "تحت " + cap_txt}]},
          {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [
              {"@type": "ListItem", "position": i + 1, "url": BASE + "/p/" + cc + "/" + pid(p[3]) + "/"}
              for i, p in enumerate(shown)]}]
    extra = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c') + '</script>'
    cards = ''.join(card_html(p, cc, rp) for p in shown)
    # the headline and the grid must never disagree
    # the headline states the number of cards actually rendered, never the total that exists
    count_html = '<bdi>' + format(len(shown), ",") + '</bdi> منتج' 
    out = head(title, desc, url, shown[0][4] if shown else '', extra, cc=cc, rp=rp, active=slug)
    others = "".join('<a class="band-chip" href="' + rp + "budget/" + cc + "/" + slug + "/" + str(k) + '/">تحت '
                     + money(k) + " " + c["cur"] + "</a>" for k, _ in bands if k != cap)
    out += ('<div class="wrap browse-shell">'
            '<p class="crumb"><a href="' + rp + c["path"] + '">سوق ' + c["name"]
            + '</a> <span aria-hidden="true">‹</span> <a href="' + cat_url + '">' + esc(cat)
            + '</a> <span aria-hidden="true">‹</span> تحت ' + cap_txt + '</p>'
            '<div class="page-heading"><div class="ph-main"><p class="eyebrow">تسوّق بالميزانية</p>'
            '<h1>' + esc(cat) + ' تحت ' + cap_txt + '</h1></div>'
            '<p class="heading-meta">' + count_html + ' بسعر أقل من ' + cap_txt + '</p></div>'
            '<p class="lead">منتجات من ' + esc(c["merchant"]) + ' سعرها أقل من ' + cap_txt
            + '، مرتبة من الأرخص. كل سعر جنبه تاريخ آخر تحقق من صفحة المتجر، والسعر المعتمد هو اللي على المتجر.</p>'
            + ('<p class="note">بنعرض أرخص ' + str(len(shown)) + ' هنا. الباقي في صفحة القسم.</p>' if n > len(shown) else '')
            + '<div class="grid">' + cards + '</div>'
            + ('<nav class="bands" aria-label="ميزانيات تانية في القسم"><span>ميزانيات تانية:</span>' + others + '</nav>' if others else '')
            + '<p class="note"><a href="' + hub + '">كل الميزانيات</a> · <a href="' + cat_url + '">كل '
            + esc(cat) + '</a></p></div>')
    return out + FOOT.replace("{rp}", rp), url


def budget_hub(cc, index):
    c = COUNTRY[cc]
    url = BASE + "/budget/" + cc + "/"
    rp = "../../"
    title = "تسوّق حسب الميزانية في " + c["name"] + " | رِبح"
    desc = ("اختار ميزانيتك وشوف منتجات " + c["merchant"] + " اللي سعرها أقل منها، بأقسامها، "
            "وبأسعار مكتوب جنبها تاريخ آخر تحقق.")
    other = COUNTRY[cc]["other"]
    links = ('<link rel="alternate" hreflang="ar-' + cc.upper() + '" href="' + url + '">'
             + '\n<link rel="alternate" hreflang="ar-' + other.upper() + '" href="' + BASE + '/budget/' + other + '/">'
             + '\n<link rel="alternate" hreflang="x-default" href="' + BASE + '/budget/eg/">')
    out = head(title, desc, url, '', links, cc=cc, rp=rp, active='')
    out += ('<div class="wrap browse-shell"><p class="crumb"><a href="' + rp + c["path"] + '">سوق '
            + c["name"] + '</a> <span aria-hidden="true">‹</span> الميزانية</p>'
            '<div class="page-heading"><div class="ph-main"><p class="eyebrow">تسوّق بالميزانية</p>'
            '<h1>اختار ميزانيتك</h1></div>'
            '<p class="heading-meta">منتجات ' + esc(c["merchant"]) + ' بأقسامها، مرتبة بالسعر</p></div>'
            '<p class="lead">كل رقم جنبه تاريخ آخر تحقق من صفحة المتجر، والسعر المعتمد هو اللي على المتجر وقت الشراء.</p>')
    for cap in sorted(index):
        rows = sorted(index[cap], key=lambda t: -t[2])
        chips = "".join('<a class="band-chip" href="' + rp + "budget/" + cc + "/" + slug + "/" + str(cap)
                        + '/">' + esc(cat) + " (" + str(n) + ")</a>" for cat, slug, n in rows)
        out += ('<section class="band-sec"><h2>أقل من ' + money(cap) + ' ' + c["cur"] + '</h2>'
                '<nav class="bands" aria-label="أقسام فيها منتجات أقل من ' + money(cap) + ' ' + c["cur"] + '">'
                + chips + '</nav></section>')
    out += '</div>'
    return out + FOOT.replace("{rp}", rp), url



def deals_page(cc, prods, n_top=48, best=False):
    c = COUNTRY[cc]
    rp = "../" if best else "../../"
    url = f"{BASE}/best/" if best else f"{BASE}/deals/{cc}/"
    top = [p for p in prods if p[1] and p[2] and p[2] > p[1] and shows_discount(pid(p[3]))]
    top.sort(key=(lambda p: p[2] - p[1]) if best else (lambda p: 1 - p[1] / p[2]), reverse=True)
    # a price we measured moving down outranks a merchant's own percentage
    top.sort(key=lambda p: 0 if drop_info(HIST.get(pid(p[3]))) else 1)
    top = top[:n_top]
    label = 'أفضل العروض' if best else 'أكبر الخصومات'
    by = 'بقيمة التوفير' if best else 'بنسبة الخصم'
    # a national superlative needs a national population, and we do not have one: the
    # ranking runs over the products we track in this market, so the title and the line
    # under it say that instead of implying Noon's whole catalogue
    held = len(prods)
    title = f"{label} اللي بنتابعها في {c['name']} | رِبح"
    desc = (f"خصومات اتأكدنا منها عند {c['merchant']} في آخر ٣ أيام، بين {held:,} منتج بنتابعهم. "
            f"العروض اللي سعرها نزل عندنا من آخر قراءة بتيجي الأول، وبعدها مرتّبة {by}.")
    alt = '' if best else '\n'.join(
        f'<link rel="alternate" hreflang="{lang}" href="{BASE}/deals/{key}/">'
        for lang, key in (("ar-EG", "eg"), ("ar-AE", "ae"), ("x-default", "eg")))
    out = head(title, desc, url, top[0][4] if top else '', alt, cc=cc, rp=rp, active='best' if best else 'deals')
    cards = (f'<div class="grid">{"".join(card_html(p, cc, rp) for p in top)}</div>' if top else
             f'<div class="empty"><h2>مفيش خصومات اتأكدنا منها دلوقتي</h2><p>الصفحة دي بتعرض بس الخصومات اللي اتأكدنا منها في آخر ٣ أيام.</p><a href="{rp}{c["path"]}">اتفرّج على كل المنتجات {icon("arrow")}</a></div>')
    out += f'''<div class="wrap browse-shell">
<p class="crumb"><a href="{rp}{c['path']}">سوق {c['name']}</a> <span aria-hidden="true">‹</span> {label}</p>
<div class="page-heading"><div class="ph-main"><p class="eyebrow">عروض {esc(c['merchant'])}</p><h1>{label}</h1></div><p class="heading-meta">بين <bdi>{held:,}</bdi> منتج بنتابعهم عند {esc(c['merchant'])}. خصومات اتأكدنا منها في آخر ٣ أيام، واللي سعره نزل عندنا من آخر قراءة بيجي الأول، وبعدها مرتّبة {by}. السعر النهائي عند المتجر.</p></div>
<div class="catalog-tools"><p><bdi>{len(top):,}</bdi> عرض ظاهر</p></div>
{cards}
</div>'''
    return out + FOOT.replace("{rp}", rp), url


HAVE = {}
MULTI = set()
UNAVAIL = {}   # sku -> "YYYY-MM-DD" the source first said unavailable
PCT = {}       # sku -> the discount percentage the merchant itself printed
SKUS = {}
HIST = {}   # sku -> [(day, price, old)] from our own daily readings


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
<script src="../assets/contact.js" defer></script>"""),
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


def price_history(cc):
    """sku -> [(day, price, old price)] in day order, from our own daily readings.

    A day only counts as a reading of this product when the product was actually
    read that day. The snapshot files written before 21 December recorded the whole
    catalogue every day, which dated a "reading" for products nobody had opened, so
    any point later than the product's own verification date is dropped here. The
    page can then never state a reading date newer than the date it last checked.
    """
    out = {}
    folder = DATA / "history"
    for f in sorted(folder.glob("*.json")) if folder.exists() else []:
        try:
            snap = json.loads(f.read_text("utf-8")).get(cc, {})
        except Exception:
            continue
        for sku, v in snap.items():
            if isinstance(v, list) and v and v[0]:
                last_read = VERIFIED.get(sku)
                if last_read and f.stem > last_read:
                    continue
                out.setdefault(sku, []).append((f.stem, float(v[0]), float(v[1] or 0)))
    return out


def saved_page(cc="eg"):
    """The saved list lives in the visitor's own browser; this page is just its shell."""
    rp = "../"
    url = f"{BASE}/saved/"
    desc = "المنتجات اللي حفظتها من رِبح، محفوظة على الجهاز ده."
    out = head("المحفوظات | رِبح", desc, url, "", '<meta name="robots" content="noindex,follow">',
               cc=cc, rp=rp)
    out += f'''<div class="wrap saved-shell" data-saved-page data-base="{rp}data/eg/" data-cc="eg">
<p class="crumb"><a href="{rp}">رِبح</a> <span aria-hidden="true">‹</span> المحفوظات</p>
<div class="page-heading"><div class="ph-main"><p class="eyebrow">على الجهاز ده</p><h1>المحفوظات</h1></div>
<p class="heading-meta">المنتجات اللي حفظتها بتتخزن في المتصفح على جهازك، من غير حساب ولا تسجيل.</p></div>
<div class="saved-bar"><p id="saved-count-line" role="status">—</p><button class="ghost" type="button" id="saved-clear" hidden>امسح الكل</button></div>
<nav class="chips saved-filter" aria-label="فلترة المحفوظات"><button class="chip chip-on" type="button" data-saved-filter="all" aria-pressed="true">الكل</button><button class="chip" type="button" data-saved-filter="drop" aria-pressed="false">نزل سعره</button></nav>
<div class="grid" id="saved-grid"></div>
<div class="empty" id="saved-empty" hidden><h2>مفيش حاجة محفوظة لسه</h2>
<p>دوس على القلب في أي منتج وهتلاقيه هنا في المرة الجاية.</p><a href="{rp}">اتفرّج على السوق {icon("arrow")}</a></div>
</div><script src="{rp}assets/app.js" defer></script>'''
    return out + FOOT.replace("{rp}", rp), url


def main():
    urls = []
    for cc in ("eg", "ae"):
        f0 = DATA / f"{cc}.json"
        if f0.exists():
            prods0 = json.loads(f0.read_text("utf-8"))["products"]
            HAVE[cc] = {p[5] for p in prods0}
            SKUS[cc] = {pid(p[3]) for p in prods0}
    for cc in ("eg", "ae"):
        f = DATA / f"{cc}.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text("utf-8"))
        MULTI.update(d.get("multiseller", []))
        VERIFIED.update(d.get("verified", {}))
        UNAVAIL.update(d.get("unavailable") or {})
        PCT.update(d.get("merchant_pct") or {})
        prods = d["products"]
        FEED_ROWS.extend((cc, p) for p in prods)
        by_cat = {}
        for p in prods:
            by_cat.setdefault(p[5], []).append(p)
        HAVE[cc] = set(by_cat.keys())
        hist = price_history(cc)
        HIST.update(hist)
        for cat in list(by_cat):
            by_cat[cat] = cat_order(by_cat[cat], KEYWORDS.get(cat, []), EXCLUDE.get(cat, []),
                                    title=lambda p: p[0], price=lambda p: p[1], old=lambda p: p[2])
        for cat, items in by_cat.items():
            prices = price_population(items)
            for p in items:
                r = price_rank(p[1] if shows_price(pid(p[3])) else 0, prices)
                if r:
                    PRICE_RANK[pid(p[3])] = r
            ranked = sorted([x for x in items if x[1] and shows_price(pid(x[3]))], key=lambda x: x[1])
            for idx, x in enumerate(ranked):
                window = ranked[max(0, idx - 60):idx]
                if not window:
                    continue
                mine = brand_of_cached(x[0])
                pick, seen = [], set()
                for cand in sorted(window, key=lambda y: (brand_of_cached(y[0]) != mine, -y[1])):
                    if cand[0] in seen:
                        continue
                    seen.add(cand[0])
                    pick.append(cand)
                    if len(pick) == 3:
                        break
                CHEAPER[pid(x[3])] = pick
            sig_map, brand_map = {}, {}
            for p in items:
                sig, sizes = _vk(p[0])
                sig_map.setdefault(sig, []).append((sizes, p))
                b = brand_of_cached(p[0])
                if b:
                    brand_map.setdefault(b, []).append(p)
            for p in items:
                sku_p = pid(p[3])
                sig, sizes = _vk(p[0])
                if sizes and len(sig) >= 4:
                    best = {}
                    for s2, x in sig_map.get(sig, []):
                        if not s2 or s2 == sizes or x[3] == p[3]:
                            continue
                        cur = best.get(s2)
                        if cur is None or (x[1] or 1e18) < (cur[1] or 1e18):
                            best[s2] = x
                    VARIANTS[sku_p] = sorted(best.values(), key=lambda x: (x[1] or 1e18))[:4]
                b = brand_of_cached(p[0])
                if b:
                    BRAND_PEERS[sku_p] = [x for x in brand_map.get(b, []) if x[3] != p[3]][:4]
        body, durl = deals_page(cc, prods)
        outd = ROOT / "deals" / cc / "index.html"
        outd.parent.mkdir(parents=True, exist_ok=True)
        outd.write_text(body, "utf-8")
        urls.append(durl)
        for cat, items in by_cat.items():
            n_static = min(max(1, -(-len(items) // CAT_PER_PAGE)), CAT_MAX_PAGES)
            for page in range(1, n_static + 1):
                body, url = category_page(cc, cat, items, len(items), page)
                folder = ROOT / "c" / cc / SLUG.get(cat, "all")
                out = folder / "index.html" if page == 1 else folder / str(page) / "index.html"
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(body, "utf-8")
                urls.append(url)
        for cat, items in by_cat.items():
            body, url = all_page(cc, cat, items)
            out = ROOT / "all" / cc / SLUG.get(cat, "all") / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(body, "utf-8")
            # on purpose not added to the sitemap: a crawl surface, not a landing page
        made, hub_index = 0, {}
        for cat, items in by_cat.items():
            bands = band_pages(cc, cat, items)
            for cap, sel in bands:
                if made >= BAND_PAGES:
                    break
                body, url = budget_page(cc, cat, cap, sel, bands)
                out = ROOT / "budget" / cc / SLUG.get(cat, "all") / str(cap) / "index.html"
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(body, "utf-8")
                urls.append(url)
                hub_index.setdefault(cap, []).append((cat, SLUG.get(cat, "all"), len(sel)))
                made += 1
        if hub_index:
            body, url = budget_hub(cc, hub_index)
            out = ROOT / "budget" / cc / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(body, "utf-8")
            urls.append(url)
        print(cc, "budget pages:", made)
        for p in prods:
            body, url = product_page(cc, p, by_cat.get(p[5]), hist)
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
    sbody, surl = saved_page()
    (ROOT / "saved").mkdir(parents=True, exist_ok=True)
    (ROOT / "saved" / "index.html").write_text(sbody, "utf-8")
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
          f"<url><loc>{BASE}/</loc><lastmod>{UPDATED}</lastmod><priority>1.0</priority></url>",
          f"<url><loc>{BASE}/ae/</loc><lastmod>{UPDATED}</lastmod><priority>1.0</priority></url>"]
    for u in urls:
        # a product page is only "changed" when its price was actually re-read
        mod = UPDATED
        if u.startswith(BASE + "/p/"):
            mod = VERIFIED.get(u.rstrip("/").rsplit("/", 1)[-1], UPDATED)
        sm.append(f"<url><loc>{u}</loc><lastmod>{mod}</lastmod></url>")
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm), "utf-8")
    # A deliberately small sitemap of pages that certainly exist. If Google cannot
    # read this one either, the problem is the host or the property, not the file.
    core = [f"{BASE}/", f"{BASE}/ae/", f"{BASE}/best/", f"{BASE}/deals/eg/", f"{BASE}/deals/ae/",
            f"{BASE}/budget/eg/", f"{BASE}/budget/ae/"]
    core += [u for u in urls if "/c/" in u][:8]
    core += [u for u in urls if "/p/" in u][:15]
    csm = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    csm += [f"<url><loc>{u}</loc><lastmod>{UPDATED}</lastmod></url>" for u in core]
    csm.append("</urlset>")
    (ROOT / "sitemap-core.xml").write_text("\n".join(csm), "utf-8")
    print("core sitemap urls:", len(core))
    (ROOT / "feed.xml").write_text(feed_xml(FEED_ROWS), "utf-8")
    (ROOT / "404.html").write_text(NF_HTML, "utf-8")
    (ROOT / "top").mkdir(parents=True, exist_ok=True)
    (ROOT / "top" / "index.html").write_text(TOP_HTML, "utf-8")
    (ROOT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\nSitemap: %s/sitemap-core.xml\n" % (BASE, BASE),
        "utf-8")
    print("pages:", len(urls), "sitemap entries:", len(urls) + 2)


if __name__ == "__main__":
    main()
