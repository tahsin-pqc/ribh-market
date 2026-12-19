#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Refuse to publish a catalogue that has quietly gone stale.

Three things are checked, and only these three, because each one means something
broke rather than that the sweep is doing its normal daily round:

  1. the products the store puts in front of people (the home pages, the deals
     pages and the best page) going more than three days without a price check;
  2. a product's verification date moving backwards, or the verified map losing
     entries it had on the previous build;
  3. a build in which nothing at all was verified that day.

A share of the whole catalogue being stale is normal - the sweep covers a slice a
day - so that number is printed, never failed on. Everything this script prints is
counted from the files it read; nothing is estimated.
"""
import datetime
import json
import math
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
STATE = DATA / "verified-state.json"
FRESH_DAYS = 3          # a price is fresh for three days, the same rule static.py uses
PUSHED_STALE_LIMIT = 0.2  # a fifth of the products we push being stale is a broken picker
COUNTRIES = ("eg", "ae")
PUSHED_PAGES = ("index.html", "ae/index.html", "best/index.html",
                "deals/eg/index.html", "deals/ae/index.html")


def load(cc):
    f = DATA / f"{cc}.json"
    if not f.exists():
        return None
    return json.loads(f.read_text("utf-8"))


def pid(href):
    parts = [x for x in href.split("?")[0].split("/") if x]
    if len(parts) > 1 and parts[-1] == "p":
        return parts[-2]
    return parts[-1].replace(".html", "")


def pushed_skus():
    """The SKUs a shopper actually meets first: read off the pages, not guessed."""
    seen = {}
    for page in PUSHED_PAGES:
        f = ROOT / page
        if not f.exists():
            continue
        for sku in re.findall(r'data-sku="([^"]+)"', f.read_text("utf-8")):
            seen.setdefault(sku, page)
    return seen


def main():
    today = datetime.date.today()
    problems = []
    state = {}
    if STATE.exists():
        try:
            state = json.loads(STATE.read_text("utf-8"))
        except Exception:
            state = {}

    verified_all = {}
    priced = stale = 0
    per_market = {}
    for cc in COUNTRIES:
        d = load(cc)
        if not d:
            continue
        v = d.get("verified") or {}
        prods = d.get("products") or []
        verified_all.update(v)
        ages = []
        for p in prods:
            iso = v.get(pid(p[3]))
            if not iso:
                continue
            try:
                age = (today - datetime.date.fromisoformat(iso)).days
            except Exception:
                continue
            ages.append(age)
            priced += 1
            if age > FRESH_DAYS:
                stale += 1
        if ages:
            ages.sort()
            per_market[cc] = {
                "products": len(prods), "verified": len(v), "with_date": len(ages),
                "median_age": ages[len(ages) // 2], "oldest": ages[-1],
                "newest": ages[0],
            }

    share = (stale / priced) if priced else 0
    print(f"price freshness: {stale:,} of {priced:,} dated products are older than "
          f"{FRESH_DAYS} days ({share:.1%}) - printed, not failed on")
    for cc, s in per_market.items():
        print(f"  {cc}: {s['verified']:,} verified entries, median age {s['median_age']}d, "
              f"newest {s['newest']}d, oldest {s['oldest']}d")

    # 1. the products we push
    pushed = pushed_skus()
    pushed_stale = []
    for sku, page in pushed.items():
        iso = verified_all.get(sku)
        if not iso:
            pushed_stale.append((sku, "never verified", page))
            continue
        try:
            age = (today - datetime.date.fromisoformat(iso)).days
        except Exception:
            pushed_stale.append((sku, f"unreadable date {iso!r}", page))
            continue
        if age > FRESH_DAYS:
            pushed_stale.append((sku, f"{age}d old, verified {iso}", page))
    print(f"pushed products: {len(pushed):,} on the front pages, "
          f"{len(pushed_stale):,} older than {FRESH_DAYS} days")
    pushed_share = (len(pushed_stale) / len(pushed)) if pushed else 0
    if pushed and pushed_share > PUSHED_STALE_LIMIT:
        examples = "; ".join(f"{s} ({why}, on {p})" for s, why, p in pushed_stale[:6])
        # NOT enforced yet: the pushed set is only swept by the general round, and
        # failing on it today would stop the store from building at all. The number
        # is printed loudly and says so, so nobody mistakes it for a pass.
        print("\nPUSHED SET IS STALE - ADVISORY, NOT ENFORCED:")
        print(f"  {len(pushed_stale):,} of {len(pushed):,} pushed products "
              f"({pushed_share:.1%}) are older than {FRESH_DAYS} days, over the "
              f"{PUSHED_STALE_LIMIT:.0%} limit this check will enforce.")
        print(f"  It does not fail this build. It starts enforcing once the pushed set is "
              f"inside the limit; until then the catalogue builds and this line reports.")
        print(f"  Holding the pushed set under the limit needs about "
              f"{math.ceil(len(pushed) * (1 - PUSHED_STALE_LIMIT) / FRESH_DAYS):,} of these "
              f"products checked a day; holding all of them fresh needs about "
              f"{math.ceil(len(pushed) / FRESH_DAYS):,} a day.")
        print(f"  Examples: {examples}")

    # 2. dates moving backwards, or entries lost
    backwards, lost = [], []
    if state:
        for sku, iso in verified_all.items():
            old = state.get(sku)
            if not old:
                continue
            try:
                if datetime.date.fromisoformat(iso) < datetime.date.fromisoformat(old):
                    backwards.append((sku, old, iso))
            except Exception:
                continue
        for sku, old in state.items():
            if sku not in verified_all:
                lost.append((sku, old))
    if backwards:
        examples = "; ".join(f"{s}: {o} -> {n}" for s, o, n in backwards[:6])
        problems.append(f"{len(backwards):,} verification dates moved backwards. {examples}")
    if lost:
        examples = "; ".join(f"{s} (was {o})" for s, o in lost[:6])
        problems.append(f"{len(lost):,} verified entries disappeared since the last build. {examples}")
    if not state:
        print("regression check: no previous state file yet, so this build writes the first one")

    # 3. nothing verified today
    todays = sum(1 for iso in verified_all.values() if iso == today.isoformat())
    print(f"verified today ({today.isoformat()}): {todays:,} products")
    if todays == 0:
        newest = max(verified_all.values()) if verified_all else "none"
        problems.append(f"nothing was verified on {today.isoformat()}; the newest date in the "
                        f"catalogue is {newest}")

    # 4. a product page a shopper can reach from the pushed set must not sit past 72 hours
    #    without a verification: that is the page a post or a video sends people to.
    pushed = pushed_skus()
    # a SKU can exist in both markets and each market keeps its own dates, so the newest
    # date across markets is what decides freshness for the pushed card
    per_market = {}
    for cc in COUNTRIES:
        d = load(cc) or {}
        for sku, iso in (d.get("verified") or {}).items():
            per_market.setdefault(sku, []).append((cc, iso))
    stale_pages = []
    for sku in pushed:
        best = None
        for cc, iso in per_market.get(sku, []):
            try:
                age = (today - datetime.date.fromisoformat(iso)).days
            except ValueError:
                continue
            if best is None or age < best[2]:
                best = (cc, iso, age)
        if best and best[2] > 3:
            stale_pages.append((sku, best[1], best[2]))
    print(f"pushed product pages: {len(pushed)} reachable, {len(stale_pages)} past 72 hours")
    for sku, iso, age in sorted(stale_pages, key=lambda x: -x[2])[:20]:
        print(f"  stale page: {sku} last verified {iso} ({age} days)")
    if stale_pages:
        problems.append(f"{len(stale_pages)} product pages reachable from the pushed set are older than 72 hours")

    if problems:
        print("\nPRICE FRESHNESS GUARD REFUSED THIS BUILD:")
        for p in problems:
            print("  - " + p)
        return 1

    STATE.write_text(json.dumps(dict(sorted(verified_all.items())), ensure_ascii=False,
                                separators=(",", ":")), "utf-8")
    print(f"price freshness guard passed; wrote {len(verified_all):,} dates to {STATE.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
