#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch the merchant's own rating and review count for a shortlist of products.

Only candidates are fetched: the biggest real discounts, spread across categories.
Results are cached in data/ratings.json so the page build never touches the network.
Runs on the daily job; the cache keeps entries it could not refresh today.
"""
import collections, datetime, json, os, pathlib, re, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
CACHE = DATA / "ratings.json"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
LIMIT = int(os.environ.get("RATINGS_LIMIT", "220"))


def pid(href):
    parts = [x for x in href.split("?")[0].split("/") if x]
    if len(parts) > 1 and parts[-1] == "p":
        return parts[-2]
    return parts[-1].replace(".html", "")


def candidates(cc, limit):
    f = DATA / f"{cc}.json"
    if not f.exists():
        return []
    prods = [p for p in json.loads(f.read_text("utf-8"))["products"] if p[2] and p[2] > p[1]]
    prods.sort(key=lambda p: (1 - p[1] / p[2]), reverse=True)
    seen = collections.Counter()
    out = []
    for p in prods:
        if seen[p[5]] >= 16:
            continue
        seen[p[5]] += 1
        out.append((cc, pid(p[3]), p[3]))
        if len(out) >= limit:
            break
    return out


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ar-EG,ar;q=0.9,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "replace")


def parse(html):
    r = re.search(r'"ratingValue"\s*:\s*"?([0-9.]+)', html)
    n = re.search(r'"(?:reviewCount|ratingCount)"\s*:\s*"?([0-9]+)', html)
    if not r:
        return None
    try:
        rating = float(r.group(1))
    except ValueError:
        return None
    if not (0 < rating <= 5):
        return None
    count = int(n.group(1)) if n else 0
    return rating, count


def main():
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    cache = {}
    if CACHE.exists():
        try:
            cache = json.loads(CACHE.read_text("utf-8"))
        except Exception:
            cache = {}
    got = failed = 0
    for cc, the_id, href in candidates("eg", LIMIT):
        url = "https://www.noon.com" + href
        try:
            parsed = parse(fetch(url))
        except Exception:
            parsed = None
        if parsed:
            cache[the_id] = {"r": parsed[0], "n": parsed[1], "at": today}
            got += 1
        else:
            failed += 1
        time.sleep(0.6)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"ratings: {got} fetched, {failed} without a rating, {len(cache)} in cache")


if __name__ == "__main__":
    main()
