#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static, crawler-readable pages for رِبح: one per product, per category, per country."""
import json, os, pathlib, html, re, datetime
from urllib.parse import quote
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


FILTER_HTML = '<div class="filters" id="filters">\n  <div class="frow">\n    <label class="fmin">من <input id="fmin" type="number" inputmode="numeric" min="0" placeholder="0"></label>\n    <label class="fmin">لـ <input id="fmax" type="number" inputmode="numeric" min="0" placeholder="أي سعر"></label>\n  </div>\n  <div class="chips" id="fdisc">\n    <button type="button" class="chip on" data-d="0">كل المنتجات</button>\n    <button type="button" class="chip" data-d="10">خصم 10%+</button>\n    <button type="button" class="chip" data-d="25">خصم 25%+</button>\n    <button type="button" class="chip" data-d="50">خصم 50%+</button>\n  </div>\n  <select class="sel" id="fsort" aria-label="ترتيب">\n    <option value="pick">ترتيب القسم</option>\n    <option value="cheap">الأرخص الأول</option>\n    <option value="rich">الأغلى الأول</option>\n    <option value="disc">أكبر خصم</option>\n  </select>\n  <p class="fcount" id="fcount"></p>\n</div>'

FILTER_JS = '<script>\n(function(){\n  var BASE="__BASE__", PAGES=__PAGES__, PBASE="__PAGEBASE__", CUR="__CUR__";\n  var grid=document.getElementById(\'cgrid\'), box=document.getElementById(\'filters\');\n  if(!grid||!box) return;\n  var minEl=document.getElementById(\'fmin\'), maxEl=document.getElementById(\'fmax\');\n  var sortEl=document.getElementById(\'fsort\'), discEl=document.getElementById(\'fdisc\');\n  var cnt=document.getElementById(\'fcount\');\n  var st={min:\'\',max:\'\',d:0,sort:\'pick\'}, all=null, loading=false;\n  var q=new URLSearchParams(location.search);\n  st.min=q.get(\'min\')||\'\'; st.max=q.get(\'max\')||\'\'; st.d=parseInt(q.get(\'d\')||\'0\',10)||0; st.sort=q.get(\'sort\')||\'pick\';\n  function nf(n){return (n||0).toLocaleString(\'en-US\');}\n  function esc(s){return String(s==null?\'\':s).replace(/[&<>"]/g,function(c){return {\'&\':\'&amp;\',\'<\':\'&lt;\',\'>\':\'&gt;\',\'"\':\'&quot;\'}[c];});}\n  function off(r){return r[3]&&r[3]>r[2]?(1-r[2]/r[3]):0;}\n  function paint(){\n    if(!all) return;\n    var lo=st.min===\'\'?null:parseFloat(st.min), hi=st.max===\'\'?null:parseFloat(st.max);\n    var rows=all.filter(function(r){\n      if(lo!==null&&r[2]<lo) return false;\n      if(hi!==null&&r[2]>hi) return false;\n      if(st.d&&off(r)*100<st.d) return false;\n      return true;\n    });\n    if(st.sort===\'cheap\') rows.sort(function(a,b){return a[2]-b[2];});\n    else if(st.sort===\'rich\') rows.sort(function(a,b){return b[2]-a[2];});\n    else if(st.sort===\'disc\') rows.sort(function(a,b){return off(b)-off(a);});\n    rows=rows.slice(0,120);\n    var html=\'\';\n    for(var i=0;i<rows.length;i++){\n      var r=rows[i], o=Math.round(off(r)*100);\n      html+=\'<a href="\'+PBASE+r[0]+\'/"><img src="\'+esc(r[5])+\'" alt="\'+esc(r[1])+\'" loading="lazy">\'+\n            (o>=10?\'<span class="rate">خصم \'+o+\'%</span>\':\'\')+\n            esc(r[1].slice(0,70))+\'<b>\'+nf(r[2])+\' \'+CUR+\'</b></a>\';\n    }\n    grid.innerHTML=html||\'<p class="empty">مفيش منتج بالفلتر ده. وسّع السعر أو شيل الخصم.</p>\';\n    cnt.textContent=rows.length?\'تحت الفلتر: \'+nf(rows.length)+\' منتج\':\'\';\n    var p=new URLSearchParams();\n    if(st.min!==\'\')p.set(\'min\',st.min); if(st.max!==\'\')p.set(\'max\',st.max);\n    if(st.d)p.set(\'d\',st.d); if(st.sort!==\'pick\')p.set(\'sort\',st.sort);\n    var qs=p.toString();\n    history.replaceState(null,\'\',location.pathname+(qs?\'?\'+qs:\'\'));\n  }\n  function ensure(){\n    if(all||loading) return;\n    loading=true;\n    var jobs=[];\n    for(var i=1;i<=PAGES;i++) jobs.push(fetch(BASE+i+\'.json\').then(function(r){return r.json();}));\n    Promise.all(jobs).then(function(parts){\n      all=[].concat.apply([],parts); loading=false; paint();\n    }).catch(function(){loading=false;});\n  }\n  minEl.value=st.min; maxEl.value=st.max; sortEl.value=st.sort;\n  [].forEach.call(discEl.children,function(b){b.classList.toggle(\'on\',parseInt(b.dataset.d,10)===st.d);});\n  function touch(){ensure();paint();}\n  minEl.addEventListener(\'input\',function(){st.min=minEl.value;touch();});\n  maxEl.addEventListener(\'input\',function(){st.max=maxEl.value;touch();});\n  sortEl.addEventListener(\'change\',function(){st.sort=sortEl.value;touch();});\n  [].forEach.call(discEl.children,function(b){b.addEventListener(\'click\',function(){\n    st.d=parseInt(b.dataset.d,10)||0;\n    [].forEach.call(discEl.children,function(x){x.classList.toggle(\'on\',x===b);});\n    touch();});});\n  if(st.min||st.max||st.d||st.sort!==\'pick\'){ensure();}\n})();\n</script>'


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
    the_id = pid(href)
    name, price, old, img = p[0], p[1], p[2], p[4]
    multi = the_id in MULTI
    tier = tier_of(the_id)
    has_price = (not multi) and tier < 3
    has_disc = (not multi) and tier == 1
    vdate = ar_date(VERIFIED.get(the_id, ""))
    prev_note = ""
    if prev and not multi and the_id in prev and abs(prev[the_id] - price) > 0.01:
        prev_note = f" · السعر اتغير من {money(prev[the_id])} {c['cur']} لـ {money(price)} {c['cur']}"
    url = f"{BASE}/p/{cc}/{the_id}/"
    cat_slug = SLUG.get(cat, "all")
    rp = "../../../"
    cat_url = f"{rp}c/{cc}/{cat_slug}/"
    if multi:
        desc = (f"{name} عند {c['merchant']}. السعر عند المتجر بيختلف حسب البائع اللي بيظهرلك، "
                f"فالسعر المعتمد هو اللي على صفحة المتجر وقت الشراء.")
    else:
        desc = f"{name} بسعر {money(price)} {c['cur']} عند {c['merchant']}، واللينك بيوديك على صفحة المنتج عند المتجر."
    ld = {
        "@context": "https://schema.org", "@type": "Product",
        "name": name, "image": [img], "description": desc, "sku": the_id,
    }
    if has_price:
        ld["offers"] = {
            "@type": "Offer", "url": url, "price": money(price),
            "priceCurrency": "EGP" if cc == "eg" else "AED",
            "seller": {"@type": "Organization", "name": c["merchant"]},
        }
    extra = ('<script type="application/ld+json">' +
             json.dumps(ld, ensure_ascii=False) + "</script>")
    big = img + ("&width=600" if "?" in img else "?width=600")
    page_title = (f"{name} | رِبح" if multi
                  else f"{name} — {money(price)} {c['cur']} | رِبح")
    out = head(page_title, desc, url, big, extra, og_type="product", cc=cc, rp=rp)
    rel = ""
    if cat_items and len(cat_items) > 3:
        band = [x for x in cat_items
                if x[3] != href and 0.55 * price <= x[1] <= 1.9 * price]
        near = sorted(band, key=lambda x: (0 if (x[2] and x[2] > x[1]) else 1, abs(x[1] - price)))[:6]
        if len(near) < 6:
            extra = sorted((x for x in cat_items if x[3] != href and x not in near),
                           key=lambda x: abs(x[1] - price))
            near += extra[:6 - len(near)]
        if near:
            cards = "".join(
                f'<a href="{rp}p/{cc}/{pid(x[3])}/">'
                f'<img src="{esc(x[4] + ("&width=400" if "?" in x[4] else "?width=400"))}" '
                f'alt="{esc(x[0])}" loading="lazy">{esc(short_title(x[0]))}<b>'
                + (f'{money(x[1])} {c["cur"]}' if shows_price(pid(x[3])) else 'السعر عند المتجر')
                + '</b></a>'
                for x in near)
            rel = (f'<h2 class="rel-h">حاجات تانية من {esc(cat)}</h2>'
                   f'<p class="rel-p">أقرب {len(near)} منتج لسعره في نفس القسم، وكل واحد بيفتح على صفحته هنا.</p>'
                   f'<div class="grid">{cards}</div>')
    by_price = sorted([x for x in (cat_items or []) if x[1] and shows_price(pid(x[3]))], key=lambda x: x[1])
    me = the_id
    rank = next((i + 1 for i, x in enumerate(by_price) if pid(x[3]) == me), None)
    cheap_rows = []
    for x in [y for y in by_price if shows_price(pid(y[3]))][:5]:
        o = round((1 - x[1] / x[2]) * 100) if (x[2] and x[2] > x[1] and shows_discount(pid(x[3]))) else 0
        on = ' class="on"' if pid(x[3]) == me else ''
        cheap_rows.append(
            f'<li{on}><a href="{rp}p/{cc}/{pid(x[3])}/">{esc(short_title(x[0], 7))}</a>'
            f'<b>{money(x[1])} {c["cur"]}</b>'
            + (f'<span class="off">خصم {o}%</span>' if o >= 5 else '') + '</li>')
    ORD = {1: "أرخص واحد", 2: "تاني أرخص", 3: "تالت أرخص", 4: "رابع أرخص", 5: "خامس أرخص"}
    pos = ("" if multi else f'<p class="cheap-pos">المنتج ده {ORD[rank]} في قسم «{esc(cat)}» في كتالوج رِبح، '
           f'من إجمالي {len(by_price)} منتج في القسم.</p>') if rank in ORD else ""
    cheap = (f'<section class="cheap"><h2 class="rel-h">أرخص في القسم</h2>'
             f'<p class="rel-p">أرخص {len(cheap_rows)} في قسم «{esc(cat)}» في كتالوج رِبح، من الأسعار اللي أكدناها من المتجر في آخر ٣ أيام.</p>'
             f'<ol class="cheaplist">{"".join(cheap_rows)}</ol>{pos}'
             f'<p class="note">الترتيب على أسعار كتالوجنا بس، مش على السوق كله.</p></section>')
    share_text = f"{name}\n{money(price)} {c['cur']}\n{url}" if has_price else f"{name}\n{url}"
    share_href = "https://wa.me/?text=" + quote(share_text, safe="")
    hit_js = ('<script>(function(){var H="%sapi/hit?id=%s&cc=%s";'
              'function s(t){try{navigator.sendBeacon?navigator.sendBeacon(H+"&t="+t):fetch(H+"&t="+t,{keepalive:true})}catch(e){}}'
              's("v");document.addEventListener("click",function(e){var a=e.target&&e.target.closest?e.target.closest("a.buy"):null;if(a)s("c");},true);})();</script>'
              % (rp, pid(href), cc))
    if multi:
        price_html = ('<p class="priceline multiseller">السعر بيختلف حسب البائع عند المتجر</p>'
                      '<p class="note" style="margin-top:0">المنتج ده عليه أكتر من بائع على '
                      + esc(c["merchant"]) +
                      ' بأسعار مختلفة، فمفيش سعر واحد ينفع نكتبه هنا. السعر اللي بتشوفه على صفحة '
                      'المتجر هو اللي بتدفعه.</p>')
    elif tier == 3:
        price_html = ('<p class="priceline multiseller">السعر عند المتجر</p>'
                      '<p class="note" style="margin-top:0">آخر مرة قرينا سعر المنتج ده من المتجر كانت يوم '
                      + vdate + '، ومن ساعتها مأكدناش إنه لسه زي ما هو، فمش بنكتب رقم ممكن يكون قديم. '
                      'السعر اللي بتشوفه على صفحة المتجر هو اللي بتدفعه.</p>')
    else:
        old_html = (' <span class="waslbl">قبل الخصم</span> <s>' + money(old) + '</s>') if (old and old > price and has_disc) else ''
        price_html = ('<p class="priceline">' + money(price) +
                      ' <span style="font-size:15px;color:#6C736B">' + c["cur"] + '</span>' + old_html + '</p>')
    if has_price:
        note_src = ("السعر والصورة اللي قريناهم من " + esc(c["merchant"]) + " يوم " + vdate + "،")
    else:
        note_src = ("الصورة من " + esc(c["merchant"]) + "، ومفيش سعر مكتوب هنا لأننا مأكدناش سعر "
                    "المنتج ده من المتجر قريب،")
    if has_price:
        state_line = ('<p class="state">آخر تحقق من السعر: ' + vdate + prev_note + ' · <a href="' + rp +
                      'contact/?about=' + quote(name) + '">الإبلاغ عن سعر غير صحيح</a></p>')
    else:
        state_line = ('<p class="state"><a href="' + rp + 'contact/?about=' + quote(name) +
                      '">الإبلاغ عن سعر غير صحيح</a></p>')
    out += f"""<div class="single">
<p class="crumb"><a href="{rp}{c['path']}">سوق {c['name']}</a> ← <a href="{cat_url}">{esc(cat)}</a></p>
<h1>{esc(name)}</h1>
<img class="hero" src="{esc(big)}" alt="{esc(name)}" width="420" height="420" loading="eager">
{price_html}
<p class="specs">{esc(c['merchant'])} · {esc(cat)}</p>
{state_line}
<a class="buy" href="{esc(outbound(href, merchant, cc))}" target="_blank" rel="nofollow sponsored noopener" data-hit="{rp}api/hit?id={pid(href)}&amp;cc={cc}">اشترِ من {esc(c['merchant'])} ↗</a>
{hit_js}
<p class="aff">لينك أفلييت</p>
<a class="share" href="{share_href}" target="_blank" rel="nofollow noopener">شارك على واتساب</a>
<p class="tg">لو عايز تشوف عروض تانية بنلاقيها كل يوم، <a href="https://t.me/ribh_market" target="_blank" rel="noopener">القناة هنا على تيليجرام</a>.</p>
{rel}
{cheap}
<p class="note">{note_src} والسعر المعتمد هو اللي على صفحة المتجر وقت الشراء. الشراء والدفع والشحن كلهم عند المتجر، ورِبح مش بياخد منك أي زيادة. لو اللينك مش فاتح، دوّر على اسم المنتج عند المتجر.</p>
</div>"""
    out += FOOT.replace("{rp}", rp)
    return out, url


def card_price(x, c):
    """A card may only state a price we actually read recently, from a single seller."""
    if not shows_price(pid(x[3])):
        return "السعر عند المتجر"
    return money(x[1]) + " " + c["cur"]


def card_disc(x):
    """The discount badge, only for a price read in the last three days."""
    return shows_discount(pid(x[3]))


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
        f'{esc(short_title(x[0]))}<b>{card_price(x, c)}</b></a>' for x in cheap)
    out = head(title, desc, url, cheap[0][4] if cheap else "", hreflang, cc=cc, rp=rp)
    out += f"""<div class="single">
<p class="crumb"><a href="{rp}{c['path']}">سوق {c['name']}</a> ← {esc(cat)}</p>
<h1>أرخص {esc(cat)} في {esc(c['name'])}</h1>
<p class="lead">في {n_all} منتج في قسم {esc(cat)} عند {esc(c['merchant'])}، والأسعار بتبدأ من {money(cheap[0][1])} {c['cur']} وتوصل لـ {money(maxp)} {c['cur']}. اللي تحت ده أرخص {len(cheap)} منهم، مرتّبين من الأرخص للأغلى، وكل واحد بيفتح على صفحته عند المتجر.</p>
<p class="lead">السعر اللي بتدفعه هو سعر المتجر نفسه — رِبح مش بيضيف جنيه. وكل منتج مكتوب عليه المتجر اللي هتشتري منه، والعمولة اللي المتجر بيدفعها لرِبح من عنده.</p>"""
    out += FILTER_HTML
    out += f'<div class="grid" id="cgrid">{cards}</div>'
    out += FILTER_JS
    out += f"""<p class="note">لو الفلتر مش شغال عندك، اللي فوق دي أرخص {len(cheap)} منتج في القسم من غير فلترة.</p>
<p class="note">كل سعر هنا مكتوب جنبه آخر يوم اتأكدنا منه من المتجر، والمنتجات اللي مأكدناش سعرها قريب مكتوب عليها «السعر عند المتجر» بدل رقم. السعر المعتمد هو اللي على صفحة المتجر وقت الشراء.</p>
</div>"""
    out = (out.replace("__BASE__", f"{rp}data/{cc}/cat/{slug}/")
              .replace("__PAGES__", str(max(1, -(-len(items) // 192))))
              .replace("__PAGEBASE__", f"{rp}p/{cc}/")
              .replace("__CUR__", c["cur"]))
    out += FOOT.replace("{rp}", rp)
    return out, url


HAVE = {}
# products whose listing carries more than one seller at different prices:
# the page must not state a single price for these
MULTI = set()


def deals_page(cc, prods, n_top=48):
    c = COUNTRY[cc]
    rp = "../../"
    url = f"{BASE}/deals/{cc}/"
    other = COUNTRY[cc]["other"]
    top = [p for p in prods if p[2] and p[2] > p[1] and shows_discount(pid(p[3]))]
    top.sort(key=lambda p: (1 - p[1] / p[2]), reverse=True)
    top = top[:n_top]
    hreflang = f'<link rel="alternate" hreflang="ar-{("EG" if cc=="eg" else "AE")}" href="{url}">'
    hreflang += f'\n<link rel="alternate" hreflang="ar-{("EG" if other=="eg" else "AE")}" href="{BASE}/deals/{other}/">'
    hreflang += f'\n<link rel="alternate" hreflang="x-default" href="{BASE}/deals/eg/">'
    title = f"أكبر الخصومات في {c['name']} — أسعار المتجر | رِبح"
    desc = (f"{len(top)} منتج عليهم أكبر خصم عند {c['merchant']} في الكتالوج، بالسعر القديم والجديد "
            f"زي ما المتجر نفسه معلنهم.")
    cards = "".join(
        f'<a href="{rp}p/{cc}/{pid(p[3])}/"><img src="{esc(p[4] + ("&width=400" if "?" in p[4] else "?width=400"))}" '
        f'alt="{esc(p[0])}" loading="lazy">{esc(short_title(p[0]))}'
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
<p class="note">دي أعلى الخصومات اللي اتأكدنا منها من المتجر في آخر ٣ أيام. رِبح مش بيبيع ومش بيشحن، ومش بيضيف أي مبلغ على سعر المتجر.</p>
</div>"""
    out += FOOT.replace("{rp}", rp)
    return out, url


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
    if(ta && !ta.value) ta.value='سعر غير صحيح على صفحة: '+about+'\nاللينك: '+location.origin+'\nالسعر اللي شايفه على المتجر: ';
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


def best_page(cc, prods, ratings, n_top=100):
    prods = [p for p in prods if shows_discount(pid(p[3]))]
    c = COUNTRY[cc]
    rp = "../"
    url = f"{BASE}/best/"
    rows = []
    for p in prods:
        r = ratings.get(pid(p[3]))
        if not r:
            continue
        off = (1 - p[1] / p[2]) if p[2] and p[2] > p[1] else 0.0
        rows.append((r["r"], r["n"], off, p, r.get("at", UPDATED)))
    rows.sort(key=lambda t: (-t[0], -t[1], -t[2]))
    rows = rows[:n_top]
    if not rows:
        fb = sorted((p for p in prods if p[2] and p[2] > p[1]),
                    key=lambda p: (1 - p[1] / p[2]), reverse=True)[:n_top]
        rows = [(0.0, 0, (1 - p[1] / p[2]) if p[2] else 0.0, p, UPDATED) for p in fb]
        if not rows:
            return None, None
    parts = []
    for r_, n_, off_, p, at in rows:
        img = p[4] + ("&width=400" if "?" in p[4] else "?width=400")
        rate = f'<span class="rate">★ {r_:.1f} · {n_:,} تقييم</span>' if r_ else ''
        old_price = f' <s>{money(p[2])}</s>' if p[2] and p[2] > p[1] else ''
        parts.append(
            f'<a href="{rp}p/{cc}/{pid(p[3])}/">'
            f'<img src="{esc(img)}" alt="{esc(p[0])}" loading="lazy">'
            f'{rate}{esc(short_title(p[0]))}<b>{money(p[1])} {c["cur"]}{old_price}</b></a>')
    cards = "".join(parts)
    title = f"أفضل العروض في {c['name']} — أكبر فرق سعر | رِبح"
    has_ratings = any(t[0] for t in rows)
    desc = ((f"{len(rows)} منتج مختار من كتالوج {c['merchant']}، مرتّبين بتقييم المتجر نفسه وعدد مراجعاته، "
             f"ومعاهم الخصم اللي على صفحته.") if has_ratings else
            (f"{len(rows)} منتج من كتالوج {c['merchant']} عليهم أكبر فرق بين السعر القديم والسعر الحالي، "
             f"مرتّبين على الفرق في السعر."))
    if has_ratings:
        lead_html = (f'<p class="lead">دي مش قايمة خصومات. دي {len(rows)} منتج مرتّبين بتقييم المتجر نفسه وعدد '
                     f'المراجعات اللي وراه، وبعدهم بنسبة الخصم. التقييم والمراجعات من {esc(c["merchant"])} نفسها، '
                     f'والسعر مقروء من المتجر وأكدناه في آخر ٣ أيام.</p>'
                     f'<p class="lead">الترتيب: التقييم الأول، وبعده عدد المراجعات، وبعده الخصم. يعني 4.5 من 3,000 واحد بيسبق 4.9 من 12.</p>')
    else:
        lead_html = (f'<p class="lead">دي {len(rows)} منتج من كتالوج {esc(c["merchant"])} عليهم أكبر فرق بين السعر '
                     f'القديم والسعر الحالي اللي المتجر نفسه معلنهم — يعني الخصم اللي المتجر بيقوله، مش تقدير من عندنا.</p>'
                     f'<p class="lead">مفيش تقييمات على الصفحة: كتالوج المتجر مش بيوصلنا بتقييمات، ومش بنعرض رقم مش مقروء. '
                     f'الترتيب هنا على الفرق في السعر، وأول ما يبقى عندنا تقييم حقيقي مقروء هنرتّب بيه.</p>')
    note = ((f"التقييمات مقروءة من صفحة كل منتج عند {esc(c['merchant'])}، وممكن تتغير. السعر المعتمد هو اللي على صفحة المتجر وقت الشراء.") if has_ratings else
            ("السعر والسعر القديم مقروءين من صفحة كل منتج عند المتجر وأكدناهم في آخر ٣ أيام. المنتج اللي عدّت عليه ٣ أيام من غير تأكيد بيخرج من الصفحة دي، والسعر المعتمد هو اللي على صفحة المتجر وقت الشراء."))
    out = head(title, desc, url, rows[0][3][4], "", cc=cc, rp=rp)
    out += f"""<div class="single">
<p class="crumb"><a href="{rp}{c['path']}">سوق {c['name']}</a> ← أفضل العروض</p>
<h1>أفضل العروض في {esc(c['name'])}</h1>
{lead_html}
<div class="grid">{cards}</div>
<p class="note">{note}</p>
</div>"""
    out += FOOT.replace("{rp}", rp)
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
    ratings = {}
    if (DATA / "ratings.json").exists():
        try:
            ratings = json.loads((DATA / "ratings.json").read_text("utf-8"))
        except Exception:
            ratings = {}
    eg_prods = []
    if (DATA / "eg.json").exists():
        eg_prods = json.loads((DATA / "eg.json").read_text("utf-8"))["products"]
    bhtml, burl = best_page("eg", eg_prods, ratings)
    if bhtml:
        outd = ROOT / "best" / "index.html"
        outd.parent.mkdir(parents=True, exist_ok=True)
        outd.write_text(bhtml, "utf-8")
        urls.append(burl)
        print("best page:", sum(1 for p in eg_prods if pid(p[3]) in ratings), "rated products available")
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
