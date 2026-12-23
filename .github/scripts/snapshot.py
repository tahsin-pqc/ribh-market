#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Daily price snapshot. Writes one file per day under data/history/.

Records what the site itself showed that day: product id -> [price, old price].
Nothing is displayed from these files yet; they are the start of a real price
history, which is the only way to say honestly later whether a discount is real.
"""
import datetime, json, os, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"


def pid(href):
    parts = [x for x in href.split("?")[0].split("/") if x]
    if len(parts) > 1 and parts[-1] == "p":
        return parts[-2]
    return parts[-1].replace(".html", "")


def main():
    day = os.environ.get("SNAPSHOT_DATE") or datetime.datetime.utcnow().strftime("%Y-%m-%d")
    # a day's file is written on that day and never after it. Rewriting a past day
    # would let a deploy change what a reader was told yesterday, and every claim on
    # the site rests on those dates being real.
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    if day != today and os.environ.get("SNAPSHOT_ALLOW_PAST") != "1":
        print(f"refusing to write {day}: today is {today}. A past day is closed; "
              f"set SNAPSHOT_ALLOW_PAST=1 only for a deliberate repair.")
        return 1
    # the kind is written into the file so no reader can mistake a readings list for
    # the catalogue snapshot: they are different objects with different sizes
    out = {"kind": "readings", "date": day}
    counts = {}
    for cc in ("eg", "ae"):
        f = DATA / f"{cc}.json"
        if not f.exists():
            continue
        doc = json.loads(f.read_text("utf-8"))
        verified = doc.get("verified") or {}
        # only products actually read today: a snapshot of the whole catalogue would
        # date a reading for products nobody opened, and the product page would then
        # show a history date newer than the date it says it last checked
        out[cc] = {pid(p[3]): [p[1], p[2]] for p in doc["products"]
                   if verified.get(pid(p[3])) == day}
        counts[cc] = len(out[cc])
    # a short file must fail loudly. Half of the previous reading day is the floor:
    # below that the run was cut short, and a file that looks valid would let every
    # later comparison be drawn against a fragment. A mid-day batch is partial by
    # design, so it says so with SNAPSHOT_PARTIAL=1 instead of pretending to be the day.
    total = sum(counts.values())
    prev, prev_count = None, 0
    for f in sorted((DATA / "history").glob("*.json"), reverse=True):
        if f.stem < day:
            prev = f
            try:
                prev_count = sum(len(v) for v in json.loads(f.read_text("utf-8")).values()
                                 if isinstance(v, dict))
            except Exception:
                prev_count = 0
            break
    if os.environ.get("SNAPSHOT_PARTIAL") != "1":
        if total == 0:
            print(f"FAILED: {day} would hold no readings at all. Nothing was written.")
            return 1
        if prev and prev_count and total < prev_count * 0.5:
            print(f"FAILED: {day} holds {total} readings against {prev_count} on {prev.stem}. "
                  f"Under half is a run cut short, not a quiet day. Nothing was written; "
                  f"set SNAPSHOT_PARTIAL=1 only for a mid-day batch.")
            return 1
    dest = DATA / "history" / f"{day}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(day, counts, ("(partial)" if os.environ.get("SNAPSHOT_PARTIAL") == "1" else ""), "->", dest.relative_to(ROOT))


if __name__ == "__main__":
    import sys
    sys.exit(main())
