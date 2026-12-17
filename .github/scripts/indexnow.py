#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tell IndexNow which pages changed. No account, no token, no card.

Bing, Yandex, Seznam and Naver read IndexNow directly; the key file at the site
root (c1abf5cbf4e4ab7a98d5fe88b0780e54.txt) is what proves we own the host.
Submitting only the pages that actually changed keeps it honest and stays inside
the endpoint's per-request limit of 10,000 URLs.
"""
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

KEY = "c1abf5cbf4e4ab7a98d5fe88b0780e54"
HOST = "rebh.pages.dev"
ENDPOINT = "https://api.indexnow.org/indexnow"
BATCH = 10000
SKIP_DIRS = ("assets/", "data/", "functions/", ".github/", "top/")
SKIP_FILES = ("404.html", "demo.html", "feed.xml", "sitemap.xml", "robots.txt")


def git(*args):
    return subprocess.run(("git",) + args, capture_output=True, text=True, check=True).stdout


def url_for(path):
    """Map a generated file to the URL it serves, or None if it is not a page."""
    path = path.strip()
    if not path or path.startswith(SKIP_DIRS) or path in SKIP_FILES:
        return None
    if path.endswith("index.html"):
        rest = path[: -len("index.html")]
        return "/" + rest
    return None


def from_sitemap():
    text = open("sitemap.xml", encoding="utf-8").read()
    urls = re.findall(r"<loc>([^<]+)</loc>", text)
    return [u for u in urls if "/top/" not in u]


def changed():
    base = os.environ.get("BASE_SHA", "").strip()
    head = os.environ.get("HEAD_SHA", "").strip() or "HEAD"
    if base and set(base) != {"0"}:
        rng = base + ".." + head
    else:
        rng = "HEAD~1..HEAD"
    try:
        paths = git("diff", "--name-only", rng).splitlines()
    except subprocess.CalledProcessError as err:
        print("could not diff", rng, err.stderr.strip())
        return []
    out = []
    for p in paths:
        u = url_for(p)
        if u:
            out.append("https://" + HOST + u)
    return sorted(set(out))


def post(urls):
    payload = {
        "host": HOST,
        "key": KEY,
        "keyLocation": "https://" + HOST + "/" + KEY + ".txt",
        "urlList": urls,
    }
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        ENDPOINT, data=body, headers={"Content-Type": "application/json; charset=utf-8"}
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status
    except urllib.error.HTTPError as err:
        return err.code
    except Exception as err:  # network failure: say so, do not pretend it worked
        return "error: " + str(err)


def main():
    full = os.environ.get("FULL", "").strip().lower() in ("1", "true", "yes")
    urls = from_sitemap() if full else changed()
    if not urls:
        print("nothing changed, nothing to submit")
        return 0
    print("urls to submit:", len(urls), "(full)" if full else "(changed)")
    if os.environ.get("DRY", "").strip() in ("1", "true", "yes"):
        for u in urls[:5]:
            print("  ", u)
        return 0
    for i in range(0, len(urls), BATCH):
        chunk = urls[i:i + BATCH]
        status = post(chunk)
        print("batch", i // BATCH + 1, "of", -(-len(urls) // BATCH), "->", status)
        if status not in (200, 202):
            print("stopping: the endpoint did not accept this batch")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
