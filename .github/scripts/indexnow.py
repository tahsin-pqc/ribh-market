#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tell IndexNow which pages changed. No account, no token, no card.

Bing, Yandex, Seznam and Naver read IndexNow directly; the key file at the site
root (c1abf5cbf4e4ab7a98d5fe88b0780e54.txt) is what proves we own the host.

A push lands before Cloudflare serves it, so nothing is submitted until the key
file and a sample of the pages we announce actually answer 200. If they never
do, this exits non-zero and submits nothing rather than announcing URLs the
search engines will find 404.
"""
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

KEY = "c1abf5cbf4e4ab7a98d5fe88b0780e54"
HOST = "rebh.pages.dev"
KEY_URL = "https://" + HOST + "/" + KEY + ".txt"
ENDPOINT = "https://api.indexnow.org/indexnow"
BATCH = 10000

KEY_BUDGET = 900      # seconds to wait for the key file to be served
PAGE_BUDGET = 600     # seconds to wait for the pages we are about to announce
SAMPLE = 5            # how many announced URLs must answer 200 first
MAX_DELAY = 180       # longest single wait
KEY_RETRY = (60, 120, 180)  # extra waits when IndexNow still answers 403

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
        return "/" + path[: -len("index.html")]
    return None


def from_sitemap():
    text = open("sitemap.xml", encoding="utf-8").read()
    return [u for u in re.findall(r"<loc>([^<]+)</loc>", text) if "/top/" not in u]


def changed():
    base = os.environ.get("BASE_SHA", "").strip()
    head = os.environ.get("HEAD_SHA", "").strip() or "HEAD"
    rng = base + ".." + head if base and set(base) != {"0"} else "HEAD~1..HEAD"
    try:
        # --diff-filter=d drops deletions: a removed page can never answer 200
        paths = git("diff", "--name-only", "--diff-filter=d", rng).splitlines()
    except subprocess.CalledProcessError:
        # a shallow checkout has no parent to diff against: read the last commit itself
        try:
            paths = git("show", "--name-only", "--pretty=format:", "HEAD").splitlines()
        except subprocess.CalledProcessError as err:
            print("could not read the changed files:", err.stderr.strip())
            return []
    return sorted({("https://" + HOST + u) for u in (url_for(p) for p in paths) if u})


def status_of(url, read_body=False):
    req = urllib.request.Request(url, headers={"User-Agent": "ribh-indexnow/1.0 (+https://" + HOST + "/)"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read(4000).decode("utf-8", "replace") if read_body else ""
            return resp.status, body
    except urllib.error.HTTPError as err:
        return err.code, ""
    except Exception as err:
        return 0, str(err)


def delays(start=10):
    d = start
    while True:
        yield d
        d = min(int(d * 1.5) + 5, MAX_DELAY)


def wait_until(label, check, budget):
    """Poll check() -> (ok, detail) with backoff until it passes or the budget runs out."""
    waited = 0
    for delay in delays():
        ok, detail = check()
        if ok:
            print("%s: ready after %ss (%s)" % (label, waited, detail))
            return True
        if waited >= budget:
            print("%s: still not ready after %ss (%s)" % (label, waited, detail))
            return False
        print("%s: not ready yet (%s); next check in %ss" % (label, detail, delay))
        time.sleep(delay)
        waited += delay
    return False


def key_ready():
    status, body = status_of(KEY_URL, read_body=True)
    return status == 200 and KEY in body, "HTTP %s" % status


def pages_ready(sample):
    bad = []
    for url in sample:
        status, _ = status_of(url)
        if status != 200:
            bad.append("%s -> %s" % (url, status))
    detail = "%s/%s served" % (len(sample) - len(bad), len(sample))
    if bad:
        detail += ", first failure " + bad[0]
    return not bad, detail


def post(urls):
    payload = {"host": HOST, "key": KEY, "keyLocation": KEY_URL, "urlList": urls}
    req = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status
    except urllib.error.HTTPError as err:
        return err.code
    except Exception as err:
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

    # 1. the key must be served before anything is announced
    if not wait_until("key file " + KEY_URL, key_ready, KEY_BUDGET):
        print("FAILED: the key file is not being served; nothing was submitted.")
        print("Check that the deploy carrying %s.txt is live." % KEY)
        return 1

    # 2. the pages we announce must already answer 200
    sample = sorted({urls[0], *random.sample(urls, min(SAMPLE, len(urls)))})
    if not wait_until("announced pages", lambda: pages_ready(sample), PAGE_BUDGET):
        print("FAILED: the pages are not being served yet; nothing was submitted.")
        print("Waited on: " + ", ".join(sample))
        return 1

    # 3. submit, and give IndexNow a moment if it has not cached the key yet
    for i in range(0, len(urls), BATCH):
        chunk = urls[i:i + BATCH]
        status = post(chunk)
        attempt = 0
        while status == 403 and attempt < len(KEY_RETRY):
            print("batch", i // BATCH + 1, "answered 403; waiting", KEY_RETRY[attempt], "s and retrying")
            time.sleep(KEY_RETRY[attempt])
            attempt += 1
            status = post(chunk)
        print("batch", i // BATCH + 1, "of", -(-len(urls) // BATCH), "->", status)
        if status not in (200, 202):
            print("FAILED: the endpoint did not accept this batch; stopping.")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
