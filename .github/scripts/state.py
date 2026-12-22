#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Daily catalogue state: every product the site publishes, with the price it was
showing that day and the day that price was last read from the store.

This is not a reading history, and the two must never be compared row for row.
A history row is a reading taken that day. A state row is what the site showed
that day, which for most products is a price read days earlier. The history file
held the whole catalogue until 20 December only because it was a stamp; since
21 December it holds readings alone, which is a much smaller number by design.
"""
import datetime, json, os, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
FLOOR = 0.9   # a state file under 90% of yesterday's is a failed run, not a quiet day


def pid(href):
    parts = [x for x in href.split("?")[0].split("/") if x]
    if len(parts) > 1 and parts[-1] == "p":
        return parts[-2]
    return parts[-1].replace(".html", "")


def main():
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    day = os.environ.get("STATE_DATE") or today
    if day != today and os.environ.get("SNAPSHOT_ALLOW_PAST") != "1":
        print(f"FAILED: refusing to write state for {day}: today is {today}. A past day is closed.")
        return 1
    out = {"date": day, "counts": {}}
    for cc in ("eg", "ae"):
        f = DATA / f"{cc}.json"
        if not f.exists():
            continue
        doc = json.loads(f.read_text("utf-8"))
        verified = doc.get("verified") or {}
        out[cc] = {pid(p[3]): [p[1], p[2], verified.get(pid(p[3])) or ""] for p in doc["products"]}
        out["counts"][cc] = len(out[cc])

    folder = DATA / "state"
    prev = None
    for f in sorted(folder.glob("*.json"), reverse=True) if folder.exists() else []:
        if f.stem < day:
            prev = f
            break
    problems = []
    if prev:
        was = json.loads(prev.read_text("utf-8")).get("counts") or {}
        for cc, n in out["counts"].items():
            if was.get(cc) and n < was[cc] * FLOOR:
                problems.append(f"{cc}: {n} products, down from {was[cc]} on {prev.stem}")
    for cc, n in out["counts"].items():
        if n == 0:
            problems.append(f"{cc}: no products at all")
    if problems:
        print("FAILED: this state file is short and was not written.")
        for p in problems:
            print("  -", p)
        print("A short file that looks valid is worse than a loud failure: fix the source "
              "and run again.")
        return 1

    dest = folder / f"{day}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(day, out["counts"], "->", dest.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
