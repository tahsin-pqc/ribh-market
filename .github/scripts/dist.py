#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Assemble the directory a visitor is actually served.

The repository used to be the site: every tracked file was uploaded, so the build
scripts, the operations notes, the price history and the state files were all
readable at their repo paths. This copies only what a browser or the Pages runtime
needs into `dist/`, so the deployment can point at that instead of the repo root.

Nothing is invented here. Every file is a copy of a file the site already serves,
and `verify.py` checks that every local path a page references exists in `dist/`.
"""
import pathlib, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"

# directories and files a visitor or the Pages runtime reads
DIRS = ["p", "c", "deals", "about", "privacy", "terms", "contact", "best", "saved",
        "all", "budget", "top", "sa", "ae", "assets", "functions"]
FILES = ["index.html", "404.html", "demo.html", "sitemap.xml", "sitemap-core.xml",
         "feed.xml", "robots.txt", "_headers", "_routes.json", ".nojekyll"]

# data the pages fetch at runtime; the records (history, state) are build-time only
DATA_DIRS = ["eg", "ae"]
DATA_FILES = ["eg.json", "ae.json", "sa.json"]


def copy_tree(src, dest):
    if not src.exists():
        return 0
    n = 0
    for f in src.rglob("*"):
        if f.is_file():
            target = dest / f.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, target)
            n += 1
    return n


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    total = 0
    missing = []
    for d in DIRS:
        src = ROOT / d
        if not src.exists():
            missing.append(d)
            continue
        total += copy_tree(src, DIST / d)
    for f in FILES:
        src = ROOT / f
        if not src.exists():
            missing.append(f)
            continue
        shutil.copy2(src, DIST / f)
        total += 1
    for d in DATA_DIRS:
        total += copy_tree(ROOT / "data" / d, DIST / "data" / d)
    for f in DATA_FILES:
        src = ROOT / "data" / f
        if not src.exists():
            missing.append(f"data/{f}")
            continue
        (DIST / "data").mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, DIST / "data" / f)
        total += 1
    print(f"dist: {total} files")
    if missing:
        print("missing from the repo (not copied):", ", ".join(missing))
    return 0


if __name__ == "__main__":
    sys.exit(main())
