#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check that dist/ can actually serve the site: every local path a page refers to
must exist in it, and every file in it must be byte-identical to the repo copy.

The failure this guards against is quiet: a page that keeps working but loses its
stylesheet, its data file or its search index because it lived in a directory the
assembler stopped copying.
"""
import hashlib, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"
REF = re.compile(r'(?:href|src)="(/[^"#?]*)"|fetch\(\s*[\'"`](/[^\'"`?#]*)|url\((/[^)#?]+)\)')

ROUTES = ("/api/", "/s/", "/top")
REF_REL = re.compile(r'(?:href|src)="([^"#?:]+)"|fetch\(\s*[\'"`]([^\'"`?#]+)')

def targets():
    seen = set()
    for f in DIST.rglob("*.html"):
        text = f.read_text("utf-8", "ignore")
        for m in REF.finditer(text):
            path = next(g for g in m.groups() if g)
            if path.startswith("//"):
                continue
            seen.add(path)
        # relative references, resolved against the page's own directory
        base = "/" + str(f.parent.relative_to(DIST)).lstrip(".")
        for m in REF_REL.finditer(text):
            ref = next(g for g in m.groups() if g)
            if ref.startswith(("//", "http", "mailto:", "tel:", "data:", "#")):
                continue
            if ref.startswith("/"):
                seen.add(ref)
                continue
            joined = str(pathlib.PurePosixPath(base) / ref)
            seen.add(re.sub(r"/\./", "/", joined))
    for f in list(DIST.rglob("*.js")) + list(DIST.rglob("*.css")):
        text = f.read_text("utf-8", "ignore")
        for m in re.finditer(r'[\'"`](/[A-Za-z0-9_\-./]*\.(?:json|js|css|xml|txt))[\'"`]', text):
            seen.add(m.group(1))
    return seen

def resolve(path):
    if any(path == r or path.startswith(r) for r in ROUTES):
        return True   # served by a Pages Function, not a file
    p = DIST / path.lstrip("/")
    if p.is_file():
        return True
    if p.is_dir() and (p / "index.html").is_file():
        return True
    if path.endswith("/") and (p / "index.html").is_file():
        return True
    if (DIST / (path.lstrip("/") + ".html")).is_file():
        return True
    return False

def main():
    refs = targets()
    missing = sorted(p for p in refs if not resolve(p))
    print(f"local references checked: {len(refs)}")
    print(f"missing from dist: {len(missing)}")
    for m in missing[:20]:
        print("  -", m)
    changed = 0
    for f in DIST.rglob("*"):
        if not f.is_file():
            continue
        rel = f.relative_to(DIST)
        src = ROOT / rel
        if not src.is_file():
            print("  extra file with no repo source:", rel)
            changed += 1
            continue
        a = hashlib.sha256(f.read_bytes()).hexdigest()
        b = hashlib.sha256(src.read_bytes()).hexdigest()
        if a != b:
            print("  differs from the repo copy:", rel)
            changed += 1
    print(f"files differing from the repo: {changed}")
    return 1 if missing or changed else 0

if __name__ == "__main__":
    sys.exit(main())
