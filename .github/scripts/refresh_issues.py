#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read the posting lane's refresh requests from GitHub issues, and answer them.

The content lane can read this repository and open issues, but it cannot write
files here. So the handoff is an issue: a title that starts with `refresh:` and
SKUs in the title or the body, one per line or separated by commas or spaces.
This script is how the price sweep picks those SKUs up and how it answers.

    python3 .github/scripts/refresh_issues.py list            # SKUs to read now
    python3 .github/scripts/refresh_issues.py done --issue 12 --verified 2026-12-26 \
        --url https://rebh.pages.dev/p/eg/ZD25DC82347CB831CF888Z/

`list` prints one `issue<TAB>sku` line per request. `done` comments the date and
URL on the issue and closes it. Both need GITHUB_TOKEN with issues access;
without it `list` prints NO_TOKEN, which the sweep treats as "no requests",
never as "nothing to do".
"""
import json
import os
import re
import sys
import urllib.request

REPO = os.environ.get("REFRESH_REPO", "tahsin-pqc/ribh-market")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
API = "https://api.github.com"
SKU_RE = re.compile(r"\b(?:[A-Z0-9]{10,24}Z|[NZ][A-Z0-9]{8,12}[AV])\b")


def call(path, method="GET", payload=None):
    req = urllib.request.Request(f"{API}{path}", method=method)
    req.add_header("Authorization", f"Bearer {TOKEN}")
    req.add_header("Accept", "application/vnd.github+json")
    body = None
    if payload is not None:
        body = json.dumps(payload).encode()
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, data=body, timeout=30) as r:
        return json.loads(r.read().decode())


def main(argv):
    if not TOKEN:
        print("NO_TOKEN")
        return 0
    cmd = argv[1] if len(argv) > 1 else "list"
    if cmd == "list":
        for issue in call(f"/repos/{REPO}/issues?state=open&per_page=50"):
            if "pull_request" in issue:
                continue
            title = issue.get("title") or ""
            if not title.lower().startswith("refresh:"):
                continue
            text = (title + "\n" + (issue.get("body") or "")).upper()
            seen = []
            for sku in SKU_RE.findall(text):
                if sku not in seen:
                    seen.append(sku)
            for sku in seen:
                print(f"{issue['number']}\t{sku}")
        return 0
    if cmd == "done":
        args = dict(zip(argv[2::2], argv[3::2]))
        num = args.get("--issue")
        if not num:
            print("done needs --issue", file=sys.stderr)
            return 2
        note = f"Verified on the live page: {args.get('--verified','')}"
        if args.get("--url"):
            note += f" — {args['--url']}"
        call(f"/repos/{REPO}/issues/{num}/comments", "POST", {"body": note})
        call(f"/repos/{REPO}/issues/{num}", "PATCH", {"state": "closed"})
        print(f"closed {num}: {note}")
        return 0
    print(f"unknown command {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
