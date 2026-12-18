#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Split each country catalogue into small on-demand chunks so the home page never
downloads the whole thing."""
import json, pathlib, re, collections
from static import MULTI, VERIFIED, shows_price, shows_discount, KEYWORDS, EXCLUDE, BUILD_DAY
from catalogue import order as cat_order, words as title_words, brand_of

ROOT = pathlib.Path(__file__).resolve().parents[2]  # repo root; this file lives in .github/scripts/
DATA = ROOT / "data"
CH = 192
SLUG = {
    "موبايلات": "mobiles", "لابتوبات": "laptops", "تابلت": "tablets", "صوتيات": "audio",
    "ساعات ذكية": "smartwatches", "شاشات وتلفزيون": "tv", "شواحن وكابلات": "chargers",
    "إكسسوارات كمبيوتر": "computer-accessories", "تخزين": "storage", "شبكات": "networking",
    "كاميرات": "cameras", "طابعات ومكتب": "printers-office", "مطبخ": "kitchen",
    "بيت ومفروشات": "home-furniture", "أجهزة منزلية": "appliances", "موضة رجالي": "mens-fashion",
    "موضة حريمي": "womens-fashion", "أحذية": "shoes", "شنط": "bags", "عطور": "fragrance",
    "مكياج": "makeup", "عناية بالبشرة": "skincare", "عناية بالشعر": "haircare",
    "أطفال": "baby-kids", "مدرسة": "school", "رياضة": "sports", "سفر": "travel",
    "سيارات": "automotive", "عدد وأدوات": "tools", "حيوانات أليفة": "pets", "كتب": "books",
    "ألعاب فيديو": "gaming", "ساعات": "watches",
}


def pid(href):
    parts = [x for x in href.split("?")[0].split("/") if x]
    if len(parts) > 1 and parts[-1] == "p":
        return parts[-2]
    return parts[-1].replace(".html", "")


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), "utf-8")


def main():
    for cc in ("eg", "ae"):
        f = DATA / f"{cc}.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text("utf-8"))
        prods = d["products"]
        MULTI.update(d.get("multiseller", []))
        VERIFIED.update(d.get("verified", {}))
        out = DATA / cc
        for old in ("d", "cheap", "disc", "cat"):
            d = out / old
            if d.exists():
                for p in d.rglob("*.json"):
                    p.unlink()
        def small(u):
            return u if "?" in u else u + "?width=400"
        # a row carries a price only when the page may state one (read recently, single seller)
        # index 8: the ISO date the price was last confirmed, empty when the public
        # price is withheld, so a card can never print a date it cannot stand behind
        rows = [[pid(p[3]), p[0],
                 (p[1] if shows_price(pid(p[3])) else 0),
                 (p[2] if shows_discount(pid(p[3])) else 0),
                 p[3], small(p[4]), p[5], (p[6] if len(p) > 6 else "noon"),
                 (VERIFIED.get(pid(p[3]), "") if shows_price(pid(p[3])) else ""),
                 brand_of(p[0])]
                for p in prods]

        def dump_pages(seq, folder):
            n = 0
            for i in range(0, len(seq), CH):
                n += 1
                write(out / folder / f"{n}.json", seq[i:i + CH])
            return n

        pages_default = dump_pages(rows, "d")
        cheap = sorted([r for r in rows if r[2]], key=lambda r: r[2])
        pages_cheap = dump_pages(cheap, "cheap")
        disc = [r for r in rows if r[3] and r[2] and r[3] > r[2]]
        disc.sort(key=lambda r: (1 - r[2] / r[3]), reverse=True)
        pages_disc = dump_pages(disc, "disc")

        cats = {}
        for r in rows:
            cats.setdefault(r[6], []).append(r)
        cat_meta = []
        for name, items in sorted(cats.items(), key=lambda kv: -len(kv[1])):
            slug = SLUG.get(name, "all")
            items = cat_order(items, KEYWORDS.get(name, []), EXCLUDE.get(name, []),
                              title=lambda r: r[1], price=lambda r: r[2], old=lambda r: r[3])
            n = 0
            for i in range(0, len(items), CH):
                n += 1
                write(out / "cat" / slug / f"{n}.json", items[i:i + CH])
            cat_meta.append({"n": name, "s": slug, "c": len(items), "p": n})

        # what people type: the words that actually recur in real titles
        stop = set("""من في على مع او أو إلى الى عن كل عدد قطعة قطع لون جديد اصلي
            أصلي مصرى مصر السعودية الإمارات بضمان ضمان توفير توصيل مجانا مجاناً
            للبيع و ثم أو التى التي هذا هذه ذلك وهو وهي the and for with from""".split())
        freq = collections.Counter()
        for r in rows:
            for w in set(title_words(r[1])):
                if len(w) >= 3 and w not in stop and not w.isdigit():
                    freq[w] += 1
        tokens = [w for w, n in freq.most_common(400) if n >= 5][:260]
        write(out / "t.json", tokens)

        search = [[r[0], r[1], r[2], r[6], r[8]] for r in rows]
        write(out / "s.json", search)
        # The same rows, one per line, so the browser can start matching while the
        # file is still arriving instead of waiting for the last byte. Named .json
        # so the host compresses it: an unknown extension would ship 1.8MB raw.
        with open(out / "s-lines.json", "w", encoding="utf-8") as fh:
            for row in search:
                fh.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
        write(out / "meta.json", {
            "count": len(rows), "cats": cat_meta, "built": BUILD_DAY.isoformat(),
            "merchants": {k: {kk: vv for kk, vv in v.items() if kk != "commission"}
                          for k, v in json.loads(f.read_text("utf-8"))["meta"].get("merchants", {}).items()},
            "pages": {"d": pages_default, "cheap": pages_cheap, "disc": pages_disc},
            "deals": len(disc),
        })
        print(f"{cc}: {len(rows)} products, pages d={pages_default} cheap={pages_cheap} disc={pages_disc}, "
              f"{len(cat_meta)} categories, search index {len(search)}")


if __name__ == "__main__":
    main()
