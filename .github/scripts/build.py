#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the رِبح market pages from data/*.json."""
import json, os, pathlib, re
from static import SLUG as CATSLUG, short_title, shows_price, shows_discount, VERIFIED, MULTI

MULTI = set()  # listings with more than one seller: never print a single price for these

ROOT = pathlib.Path(__file__).resolve().parents[2]  # repo root; this file lives in .github/scripts/
DATA = ROOT / "data"

# noon affiliate tracking template for this account (from noon's own copy-link response).
# utm_source / utm_medium identify the account, so one template covers every product URL.
TRACK = "utm_campaign=CMP2ce0b63a6a1anoon&utm_medium=AFFc3620bbcfc99&adjust_deeplink_js=1&utm_source=C1000264L"

COUNTRIES = [
    {"key": "eg", "name": "مصر", "file": "eg.json", "dir": ""},
    {"key": "sa", "name": "السعودية", "file": "sa.json", "dir": "sa"},
    {"key": "ae", "name": "الإمارات", "file": "ae.json", "dir": "ae"},
]

HERO = {
    "eg": ("حاجات حقيقية، من متاجر حقيقية، بسعرها اللي انت شايفه.",
           "رِبح سوق بيجمع منتجات من نون مصر في مكان واحد. كل منتج بيوديك على المتجر الأصلي، وكل سعر مكتوب جنبه آخر يوم اتأكدنا منه من المتجر — والمنتج اللي مأكدناش سعره قريب مكتوب عليه «السعر عند المتجر» بدل رقم. احنا مش بنشحن ولا بنخزّن حاجة."),
    "sa": ("سوق السعودية، من غير ما تلف على عشرة مواقع.",
           "منتجات من نون السعودية بسعرها الحقيقي وبالريال. تختار، وتشتري من المتجر الأصلي على طول. مفيش شحن ولا مخزون علينا."),
    "ae": ("سوق الإمارات، مرتّب في مكان واحد.",
           "منتجات من نون الإمارات بسعرها الحقيقي وبالدرهم. كل كارت بيوديك على المتجر الأصلي. مفيش شحن ولا مخزون علينا."),
}

TPL = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta name="google-site-verification" content="2UKWfm1voA5ANZrSbdiVSGdPwpEZbdiHe5QzF3QvneQ">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#F7F6F1">
<link rel="canonical" href="{canon}">
<link rel="alternate" hreflang="ar-EG" href="https://rebh.pages.dev/">
<link rel="alternate" hreflang="ar-AE" href="https://rebh.pages.dev/ae/">
<link rel="alternate" hreflang="x-default" href="https://rebh.pages.dev/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="رِبح">
<meta property="og:locale" content="ar_AR">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{ogimg}">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=IBM+Plex+Sans+Arabic:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{p}assets/style.css">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='8' fill='%230F6B50'/><text x='16' y='23' font-size='19' text-anchor='middle' fill='%23F7F6F1' font-family='serif'>ر</text></svg>">
</head>
<body>
<header class="top"><div class="top-in">
  <a class="brand" href="{p}index.html"><b>رِبح</b><span>سوق مختار</span></a>
  <nav class="countries" aria-label="البلد">
    {nav}
  </nav>
  <button class="search-btn" type="button" aria-label="بحث">
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="#0F6B50" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4.2-4.2"/></svg>
  </button>
</div></header>

<main>
<div class="wrap">
  <section class="hero">
    <p class="eyebrow">سوق مختار · أسعار المتاجر زي ما هي</p>
    <h1>{h1}</h1>
    <p class="lede">{lede}</p>
    <div class="stats">
      <div class="stat"><b id="n-count">—</b><span>منتج حقيقي</span></div>
      <div class="stat"><b>{ncat}</b><span>قسم</span></div>
      <div class="stat"><b>{updated}</b><span>آخر تحديث للكتالوج</span></div>
    </div>
  </section>

  <section class="cats"><div class="chips" id="chips"></div></section>

  <section class="sec" id="all-sec">
    <div class="sec-head"><h2>كل المنتجات</h2><p id="count">—</p></div>
    <div class="bar">
      <label class="field">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#6C736B" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4.2-4.2"/></svg>
        <input id="q" type="search" placeholder="دوّر على حاجة…" autocomplete="off">
      </label>
      <select class="sel" id="sort" aria-label="ترتيب">
        <option value="pick">ترتيب رِبح</option>
        <option value="off">أكبر خصم</option>
        <option value="cheap">الأرخص الأول</option>
        <option value="rich">الأغلى الأول</option>
      </select>
    </div>
    <div class="grid" id="grid">{firstcards}</div>
    <div class="more-wrap"><button class="more" id="more" type="button">شوف المزيد</button></div>
  </section>

  <section class="trust">
    <div><span class="n">01</span><h3>السعر من المتجر</h3><p>كل سعر هنا هو سعر المتجر وقت الجمع، ومكتوب على الكارت المتجر اللي هتشتري منه. لو السعر اتغير، اللي على المتجر هو الصح.</p></div>
    <div><span class="n">02</span><h3>مفيش زيادة على السعر</h3><p>اللي بتدفعه هو سعر المتجر نفسه. إحنا مش بنضيف مليم، والدفع والشحن والاستبدال كلهم عند المتجر.</p></div>
    <div><span class="n">03</span><h3>مفيش شحن علينا</h3><p>مفيش مخزون ولا شحن ولا استبدال عندنا. الشحن والدفع والاستبدال كلها من المتجر الأصلي وبشروطه.</p></div>
  </section>

  <section class="earn">
    <h2>إزاي رِبح بيكسب</h2>
    <p>رِبح مش بيبيع حاجة بنفسه. لما حد يشتري من لينك هنا، المتجر بيدفع عمولة أفلييت. العمولة دي هي كل دخل السوق، ومفيش أي زيادة على السعر.</p>
    <ul>
      <li><b>نون:</b> حساب الأفلييت شغّال، وكل لينك نون هنا شايل كود الحساب. نون هي اللي بتحدد العمولة حسب قسم المنتج. وحسب شروط نون، الشراء بيتحسب لو حصل خلال 24 ساعة من الضغط على اللينك، والعمولة بتتحسب بعد التسليم وخلاص فترة الاسترجاع — مش لحظة الشراء. السعر اللي بتدفعه هو سعر المتجر زي ما هو.</li>
      <li><b>متاجر تانية:</b> بتتضاف لما يبقى ليها برنامج أفلييت مقبول ومتاح.</li>
    </ul>
  </section>

  <nav class="catindex" aria-label="الأقسام">
    <h2>الأقسام</h2>
    {dealslink}
    <ul>{catlinks}</ul>
  </nav>

  <footer class="foot">
    <div class="row"><b>المصدر</b><span>{source}</span></div>
    <div class="row"><b>الأسعار</b><span>كل سعر مكتوب جنبه آخر يوم اتأكدنا منه من المتجر. المنتجات والأسعار بتتغير، والسعر المعتمد هو اللي على المتجر وقت الشراء.</span></div>
    <div class="row"><b>الإفصاح</b><span>بعض اللينكات هنا أفلييت، والسعر اللي بتدفعه هو سعر المتجر.</span></div>
    <div class="row"><b>ملاحظة</b><span>الصور والمنتجات ملك المتاجر الأصلية. رِبح مش متجر ومش بيبيع ومش بيشحن.</span></div>
    <div class="row"><b>تيليجرام</b><span>لو حابب تشوف عروض تانية بنلاقيها كل يوم: <a href="https://t.me/ribh_market" target="_blank" rel="noopener">قناة رِبح</a></span></div>
    <div class="row"><b>الموقع</b><span><a href="{p}about/">من نحن</a> · <a href="{p}privacy/">سياسة الخصوصية</a> · <a href="{p}terms/">شروط الاستخدام</a> · <a href="{p}contact/">تواصل</a></span></div>
  </footer>
</div>
</main>

<script>window.CHUNK_BASE="{p}data/{cc}/";window.PAGE_BASE="{p}p/{cc}/";window.CC="{cc}";window.TRACK="{track}";</script>
<script src="{p}assets/app.js"></script>
</body>
</html>
"""


def _pid(href):
    parts = [x for x in href.split("?")[0].split("/") if x]
    if len(parts) > 1 and parts[-1] == "p":
        return parts[-2]
    return parts[-1].replace(".html", "")


def _nf(n):
    return "{:,}".format(int(n)) if float(n).is_integer() else "{:,.2f}".format(n)


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def featured(d, cc, n=24):
    """A spread across categories, weighted to the cheap everyday things.

    One pass takes the cheapest item from each category in turn, so no category
    can flood the front page; phones are capped at one.
    """
    # everyday band: what people buy without thinking, not the 14-pound filler
    band = {"eg": (60.0, 800.0), "ae": (20.0, 300.0), "sa": (20.0, 300.0)}.get(cc, (60.0, 800.0))
    buckets = {}
    for p in d.get("products", []):
        if not p[4] or not p[1]:
            continue
        if _pid(p[3]) in MULTI:
            continue
        buckets.setdefault(p[5], []).append(p)
    for cat, items in buckets.items():
        def off(x):
            return (1 - x[1] / x[2]) if x[2] and x[2] > x[1] else 0
        inside = [x for x in items if band[0] <= x[1] <= band[1]]
        pool = inside or [x for x in items if x[1] <= band[1]] or items
        pool.sort(key=lambda x: (-off(x), x[1]))
        buckets[cat] = pool[:12]
    order = sorted(buckets, key=lambda c: (-len(buckets[c]), c))
    limit = {c: (1 if c == "موبايلات" else 2) for c in order}
    out = []
    while len(out) < n:
        added = False
        for cat in order:
            if len(out) >= n:
                break
            used = sum(1 for x in out if x[5] == cat)
            if used >= limit[cat] or used >= len(buckets[cat]):
                continue
            out.append(buckets[cat][used])
            added = True
        if not added:
            break
    return out


def first_page(d, cc, pre=""):
    """Server-rendered first screen: 24 cards, so the grid paints with no catalogue fetch."""
    meta = d.get("meta", {})
    merchants = meta.get("merchants", {})
    cur = meta.get("currency", "")
    out = []
    for p in featured(d, cc):
        mk = p[7] if len(p) > 7 else "noon"
        m = merchants.get(mk, {})
        name = m.get("name") or m.get("merchant") or meta.get("merchant", "")
        href = f"{pre}p/{cc}/{_pid(p[3])}/"
        off = round((1 - p[1] / p[2]) * 100) if (p[2] and p[2] > p[1] and shows_discount(_pid(p[3]))) else 0
        out.append(
            f'<a class="card in" href="{_esc(href)}">'
            f'<div class="thumb"><img loading="lazy" decoding="async" src="{_esc(p[4] + ("?width=400" if "?" not in p[4] else ""))}" alt="{_esc(p[0])}"></div>'
            f'<div class="card-body"><div class="tags"><span class="tag">{_esc(p[5])}</span>'
            + (f'<span class="tag gold">خصم {off}%</span>' if off >= 5 else "")
            + f'</div><h3 class="title">{_esc(short_title(p[0]))}</h3><p class="merchant">{_esc(name)}</p>'
            f'<div class="price-row">' + ('<span class="price">السعر عند المتجر</span>' if not shows_price(_pid(p[3])) else f'<span class="price">{_nf(p[1])} <i>{_esc(cur)}</i></span>')
            + (f'<span class="old">{_nf(p[2])}</span>' if p[2] and p[2] > p[1] else "")
            + f'</div></div></a>')
    return "".join(out)


def load(f):
    p = DATA / f
    if not p.exists():
        return {"meta": {}, "products": []}
    return json.loads(p.read_text("utf-8"))


def main():
    import time
    v = str(int(time.time()))
    metas = {}
    for c in COUNTRIES:
        d = load(c["file"])
        metas[c["key"]] = d
    total = sum(len(d["products"]) for d in metas.values())

    for c in COUNTRIES:
        d = metas[c["key"]]
        MULTI.update(d.get("multiseller", []))
        VERIFIED.update(d.get("verified", {}))
        meta = d.get("meta", {})
        cats = sorted({p[5] for p in d["products"]})
        nav = []
        for o in COUNTRIES:
            if o["key"] != c["key"] and not metas[o["key"]].get("products"):
                continue
            href = ("../" if c["dir"] else "") + (o["dir"] + "/" if o["dir"] else "index.html")
            if o["key"] == c["key"]:
                nav.append(f'<a href="{href}" aria-current="page">{o["name"]}</a>')
            else:
                nav.append(f'<a href="{href}">{o["name"]}</a>')
        empty = not d["products"]
        h1, lede = HERO[c["key"]]
        if empty:
            h1 = f'سوق {c["name"]} لسه مفتوحش'
            lede = (f'مفيش منتجات في سوق {c["name"]} لحد دلوقتي. بنضيفه لما يبقى عندنا كتالوج من '
                    f'المتجر بسعر نتحقق منه، ومش بنحط منتج من غير سعر مقروء من المتجر نفسه.')
        pre = "../" if c["dir"] else ""
        html = TPL.format(
            title=(f'رِبح — سوق {c["name"]} · منتجات حقيقية بأسعار المتاجر' if d["products"]
                   else f'رِبح — سوق {c["name"]} (لسه مفتوحش)'),
            desc=(f'{len(d["products"])} منتج حقيقي من متاجر {c["name"]}، بسعر المتجر وبلينك مباشر. رِبح مش بيبيع ومش بيشحن.'
                  if d["products"] else
                  f'سوق {c["name"]} في رِبح لسه مفتوحش. بنضيف المنتجات لما يبقى عندنا سعر متحقَّق منه من المتجر.'),
            p=("../" if c["dir"] else ""),
            nav="".join(nav),
            h1=h1, lede=lede,
            ncat=len(cats),
            dealslink=((f'<p style="margin:0 0 8px"><a class="dealslink" href="{pre}best/">أفضل العروض ←</a></p>'
                        f'<p style="margin:0 0 12px"><a class="dealslink" href="{pre}deals/{c["key"]}/">أكبر الخصومات ←</a></p>')
                       if d["products"] else ""),
            updated=meta.get("updated", "—"),
            source=meta.get("source", "—"),
            file=c["file"], v=v, track=TRACK, cc=c["key"],
            canon=("https://rebh.pages.dev/" + (c["dir"] + "/" if c["dir"] else "")),
            ogimg=(d["products"][0][4] if d["products"] else "https://rebh.pages.dev/assets/og.png"),
            firstcards=first_page(d, c["key"], ("../" if c["dir"] else "")),
            catlinks="".join(
                f'<li><a href="{pre}c/{c["key"]}/{CATSLUG.get(x, "all")}/">{x}</a></li>'
                for x in sorted(cats)),
        )
        if empty:
            html = re.sub(r'<div class="stats">.*?</div>\s*</section>', '</section>', html, flags=re.S)
            body = (f'<section class="sec">'
                    f'<div class="sec-head"><h2>مفيش منتجات هنا لسه</h2>'
                    f'<p>الصفحة دي موجودة، بس الكتالوج لسه فاضي.</p></div>'
                    f'<p class="lead">سوق {c["name"]} بيتفتح لما يبقى عندنا كتالوج من {c["name"]} بسعر مقروء من '
                    f'المتجر نفسه. مش بنحط منتجات من غير سعر نتحقق منه، ومش بنحط منتجات من متجر تاني ونسميها '
                    f'سوق {c["name"]}.</p>'
                    f'<p class="lead">في الوقت ده سوق مصر شغّال: <a class="dealslink" href="{pre}index.html">'
                    f'اتفرج على سوق مصر ←</a></p></section>\n\n  ')
            html = re.sub(r'<section class="cats">.*?(?=<section class="trust">)', body, html, flags=re.S)
        outdir = ROOT / c["dir"] if c["dir"] else ROOT
        outdir.mkdir(parents=True, exist_ok=True)
        (outdir / "index.html").write_text(html, "utf-8")
        print(f'{c["key"]}: {len(d["products"])} products, {len(cats)} cats -> {outdir}/index.html')
    print("total products:", total)


if __name__ == "__main__":
    main()
