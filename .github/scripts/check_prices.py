#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Price honesty checks. Fails the build if the site would state something untrue.

Rules, learned from real defects:
 1. A listing with more than one seller must never show a single price.
 2. A product the source marks unavailable must never keep a price.
 3. A page that states a count must state the count it renders.
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"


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

    for page in sorted(ROOT.glob("budget/*/*/*/index.html")):
        html = page.read_text("utf-8")
        m = re.search(r'<p class="heading-meta"><bdi>([\d,]+)</bdi> منتج', html)
        if not m:
            continue
        stated = int(m.group(1).replace(",", ""))
        cards = html.count('class="card"')
        if stated != cards:
            problems.append(f"{page.relative_to(ROOT)} states {stated} products but renders {cards} cards")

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
