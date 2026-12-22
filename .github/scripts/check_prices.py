#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Price honesty checks. Fails the build if the site would state something untrue.

Rules, learned from real defects:
 1. A listing with more than one seller must never show a single price.
 2. A product the source marks unavailable must never keep a price.
 3. A page that states a count must state the count it renders.
 4. A percentage shown is the merchant's own printed number, never one we computed.
 5. A price or percentage may only come from the default product page buy box,
    never from an offer-specific listing (a noon URL carrying an o= parameter).
 6. The price we publish today must match today's reading in the price history,
    or the page tells the reader two different numbers for the same product.
 7. A brand shown on a page must be a brand the merchant's own title names, as a
    whole word or a known model-family alias. A Vivobook is an ASUS, not a Vivo.
"""
import datetime, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
BUILD_TODAY = datetime.date.today().isoformat()


def pid(href):
    parts = [x for x in href.split("?")[0].split("/") if x]
    return parts[-2] if len(parts) > 1 and parts[-1] == "p" else parts[-1]


def main():
    problems = []
    for cc in ("eg", "ae"):
        f = DATA / f"{cc}.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text("utf-8"))
        multi = set(d.get("multiseller") or [])
        unavailable = set(d.get("unavailable") or [])
        v = d.get("verified") or {}
        for p in d["products"]:
            sku = pid(p[3])
            price, old = p[1], p[2]
            if sku in multi and price:
                problems.append(f"{cc}:{sku} is multi-seller but carries a price ({price})")
            if sku in unavailable and (price or old):
                problems.append(f"{cc}:{sku} is marked unavailable but carries a price ({price}/{old})")
            if price and not v.get(sku):
                problems.append(f"{cc}:{sku} shows a price with no verification date")

    # rule 4: a discount percentage is the merchant's printed number, never ours
    # keyed by market and sku: the same sku can exist in both catalogues with two
    # different merchant percentages, and a sku-only key made the check compare one
    # market's printed figure against the other's page
    pct = {}
    for cc in ("eg", "ae"):
        f = DATA / f"{cc}.json"
        if f.exists():
            for sku, val in (json.loads(f.read_text("utf-8")).get("merchant_pct") or {}).items():
                pct[(cc, sku)] = val
    for page in sorted(ROOT.glob("p/*/*/index.html")):
        cc = page.parent.parent.name
        sku = page.parent.name
        html = page.read_text("utf-8")
        i = html.find('class="purchase-value"')   # the page's own price block, never a related card
        m = re.search(r'خصم\s*<bdi>(\d+)%</bdi>', html[i:i+600] if i >= 0 else '')
        if m:
            shown = int(m.group(1))
            if (cc, sku) not in pct:
                problems.append(f"{page.relative_to(ROOT)} prints خصم {shown}% with no merchant figure stored")
            elif int(pct[(cc, sku)]) != shown:
                problems.append(f"{page.relative_to(ROOT)} prints خصم {shown}% but the merchant printed {pct[(cc, sku)]}%")

    for page in sorted(ROOT.glob("budget/*/*/*/index.html")):
        html = page.read_text("utf-8")
        m = re.search(r'<p class="heading-meta"><bdi>([\d,]+)</bdi> منتج', html)
        if not m:
            continue
        stated = int(m.group(1).replace(",", ""))
        cards = html.count('class="card"')
        if stated != cards:
            problems.append(f"{page.relative_to(ROOT)} states {stated} products but renders {cards} cards")

    # rule 5: prices come from the default product page, never an offer-specific listing
    for cc in ("eg", "ae"):
        f = DATA / f"{cc}.json"
        if not f.exists():
            continue
        for p in json.loads(f.read_text("utf-8"))["products"]:
            if re.search(r"[?&]o=", p[3]):
                problems.append(f"{cc}:{pid(p[3])} links an offer-specific listing ({p[3]})")

    # rule 6: today's history reading must be the price we publish today
    snaps = sorted((DATA / "history").glob("*.json")) if (DATA / "history").exists() else []
    if snaps:
        latest = json.loads(snaps[-1].read_text("utf-8"))
        for cc in ("eg", "ae"):
            snap = latest.get(cc) or {}
            f = DATA / f"{cc}.json"
            if not f.exists():
                continue
            for p in json.loads(f.read_text("utf-8"))["products"]:
                sku = pid(p[3])
                if sku in snap:
                    hist_price = float(snap[sku][0] or 0)
                    if abs(hist_price - float(p[1] or 0)) > 0.001:
                        problems.append(f"{cc}:{sku} publishes {p[1]} but the {snaps[-1].stem} reading is {hist_price}")

    # rule 7: the brand a page shows must be a brand the title actually names
    import catalogue
    for cc in ("eg", "ae"):
        f = DATA / f"{cc}.json"
        if not f.exists():
            continue
        for p in json.loads(f.read_text("utf-8"))["products"]:
            brand = catalogue.brand_of(p[0])
            if not brand:
                continue
            toks = catalogue._tokens(p[0])
            aliased = any(alias == brand and tok in toks
                          for tok, alias in catalogue.BRAND_ALIASES.items())
            glued = any(t.startswith(brand) and t[len(brand):].isdigit() for t in toks)
            if brand not in toks and not aliased and not glued:
                problems.append(f"{cc}:{pid(p[3])} shows brand {brand} that its title does not name")

    # rule 8: a history row is never newer than the product's own check date, and a
    # product read today always has today's row. The two fields are written by
    # different steps (the read stamps the check date, the snapshot writes the row),
    # and a page that states two different dates for one product teaches a reader to
    # trust neither.
    snaps = sorted((DATA / "history").glob("*.json")) if (DATA / "history").exists() else []
    if snaps:
        latest = json.loads(snaps[-1].read_text("utf-8"))
        for cc in ("eg", "ae"):
            f = DATA / f"{cc}.json"
            if not f.exists():
                continue
            doc = json.loads(f.read_text("utf-8"))
            ver = doc.get("verified") or {}
            today_rows = latest.get(cc) or {}
            for sku, iso in ver.items():
                if iso > snaps[-1].stem:
                    continue
            for sku in today_rows:
                iso = ver.get(sku)
                if iso and iso < snaps[-1].stem:
                    problems.append(f"{cc}:{sku} has a {snaps[-1].stem} history row but its last check is {iso}")
            if snaps[-1].stem == BUILD_TODAY:
                for p in doc["products"]:
                    sku = pid(p[3])
                    if ver.get(sku) == BUILD_TODAY and sku not in today_rows:
                        problems.append(f"{cc}:{sku} was read today but has no {BUILD_TODAY} history row")

    if problems:
        print("price checks failed:")
        for x in problems[:50]:
            print(" -", x)
        print(f"{len(problems)} problem(s)")
        return 1
    print("price checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
