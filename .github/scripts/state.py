#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Daily catalogue state: every product the site publishes, with the price it was
showing that day and the day that price was last read from the store.

This is not a reading history, and the two must never be compared row for row.
A history row is a reading taken that day. A state row is what the site showed
that day, which for most products is a price read days earlier. The history file
held the whole catalogue until 20 December only because it was a stamp; since
21 December it holds readings alone, which is a much smaller number by design.

Files are gzipped (`data/state/YYYY-MM-DD.json.gz`), about a tenth of the plain
size. A reader must accept both: `load_state()` here does, and anything else that
opens these files should go through it or the same two-line check, because the
plain files written before the switch are still on disk.
"""
import datetime, gzip, json, os, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
FLOOR = 0.9   # a state file under 90% of the previous day's is a failed run, not a quiet day


def pid(href):
    parts = [x for x in href.split("?")[0].split("/") if x]
    if len(parts) > 1 and parts[-1] == "p":
        return parts[-2]
    return parts[-1].replace(".html", "")


def load_state(path):
    """Read a state file whether it is gzipped or plain. Both are on disk."""
    if str(path).endswith(".gz"):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return json.load(f)
    return json.loads(pathlib.Path(path).read_text("utf-8"))


def state_files():
    """Every state file, newest first, gzipped or plain, one entry per day."""
    folder = DATA / "state"
    if not folder.exists():
        return []
    days = {}
    for f in folder.iterdir():
        name = f.name[:-3] if f.name.endswith(".gz") else f.name
        if name.endswith(".json"):
            days[name[:-5]] = f
    return [days[d] for d in sorted(days, reverse=True)]


def main():
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    day = os.environ.get("STATE_DATE") or today
    if day != today and os.environ.get("SNAPSHOT_ALLOW_PAST") != "1":
        print(f"FAILED: refusing to write state for {day}: today is {today}. A past day is closed.")
        return 1
    # see docs/operations/price-batches.md rule 9: this is the catalogue, not the readings
    out = {"kind": "catalogue-state", "date": day, "counts": {}}
    for cc in ("eg", "ae"):
        f = DATA / f"{cc}.json"
        if not f.exists():
            continue
        doc = json.loads(f.read_text("utf-8"))
        verified = doc.get("verified") or {}
        out[cc] = {pid(p[3]): [p[1], p[2], verified.get(pid(p[3])) or ""] for p in doc["products"]}
        out["counts"][cc] = len(out[cc])

    # priced vs unpriced, recorded as a state rather than a missing number: a product
    # whose last read is older than 14 days stops showing a price, and the count of
    # each has to be reportable without guessing from a zero
    day_d = datetime.date.fromisoformat(day)
    out["price_state"] = {"priced": {}, "store": {}}
    for cc in ("eg", "ae"):
        for sku, row in (out.get(cc) or {}).items():
            iso = row[2]
            age = None if not iso else (day_d - datetime.date.fromisoformat(iso)).days
            state = "priced" if (row[0] and age is not None and age <= 14) else "store"
            row.append(state)
            out["price_state"][state][cc] = out["price_state"][state].get(cc, 0) + 1

    prev = None
    for f in state_files():
        stem = f.name[:-3] if f.name.endswith(".gz") else f.name[:-5]
        if stem < day:
            prev = (stem, f)
            break
    problems = []
    if prev:
        was = load_state(prev[1]).get("counts") or {}
        for cc, n in out["counts"].items():
            if was.get(cc) and n < was[cc] * FLOOR:
                problems.append(f"{cc}: {n} products, down from {was[cc]} on {prev[0]}")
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

    dest = DATA / "state" / f"{day}.json.gz"
    dest.parent.mkdir(parents=True, exist_ok=True)
    blob = json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    # mtime=0 keeps the bytes identical for identical content, so an unchanged
    # catalogue does not create a new commit every night
    with gzip.GzipFile(dest, "wb", mtime=0) as f:
        f.write(blob)
    plain = DATA / "state" / f"{day}.json"
    if plain.exists():
        plain.unlink()
    print(day, out["counts"], "priced", {k: sum(v.values()) for k, v in out["price_state"].items()}, "->", dest.relative_to(ROOT),
          f"({dest.stat().st_size // 1024} KB from {len(blob) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
