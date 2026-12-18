#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Catalogue ordering shared by the static pages and the on-demand chunks.

The merchant feed files each product under one department, but the department is
loose: an engine-oil bottle can sit under "موبايلات" and a laptop bag under
"لابتوبات". Nothing is deleted here. Products are scored by how well their own
title supports the department (and whether a known brand is named), so a
department page leads with what the department is actually about and the
mismatches fall to the end of the list.
"""
import re

AR_NORM = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي",
                         "ة": "ه", "ؤ": "و", "ئ": "ي", "ـ": ""})
TASHKEEL = re.compile(r"[\u064b-\u065f\u0670]")
SPLIT = re.compile(r"[^0-9a-z\u0600-\u06ff]+")

# brands that appear in real product titles; a named brand lifts a row
BRANDS = (
    "apple", "iphone", "ipad", "macbook", "samsung", "galaxy", "xiaomi", "redmi",
    "poco", "oppo", "realme", "vivo", "infinix", "tecno", "nokia", "honor",
    "huawei", "oneplus", "motorola", "lenovo", "dell", "hp", "asus", "acer", "msi",
    "toshiba", "jbl", "anker", "baseus", "ugreen", "logitech", "razer", "sony",
    "philips", "braun", "beko", "fresh", "cerave", "nivea", "garnier", "loreal",
    "maybelline", "essence", "dior", "chanel", "versace", "adidas", "nike", "puma",
    "crocs", "ikea", "tefal", "moulinex", "kenwood", "bosch", "dremel", "casio",
    "seiko", "garmin", "dyson", "persil", "ariel", "tide", "comfort", "dove",
    "rexona", "sunsilk", "pantene", "colgate", "pampers", "huggies", "chicco",
    "lego", "disney", "tcl", "hisense", "lg", "midea", "torabika", "delonghi",
    "beurer", "omron", "gillette", "oral", "ambipur", "vimto", "nivea", "loreal",
)


def words(text):
    """Normalised word tokens: no diacritics, unified alef/ya/ta-marbuta."""
    t = str(text or "").lower().translate(AR_NORM)
    t = TASHKEEL.sub("", t)
    return [w for w in SPLIT.split(t) if w]


def hits(tokens, keywords):
    """How many keywords the title supports.

    A keyword matches a whole word or the start of one, so «زيت» matches «زيت
    محرك» but never «زيتون», and «سماع» matches «سماعة». Multi-word keywords
    match as a phrase.
    """
    joined = " ".join(tokens)
    n = 0
    for kw in keywords:
        k = str(kw).lower().translate(AR_NORM)
        if not k:
            continue
        if " " in k:
            if k in joined:
                n += 1
        elif any(w.startswith(k) for w in tokens):
            n += 1
    return n


def score(title, keywords, exclude=()):
    """Relevance of a title to a department: positive words lift, mismatches sink."""
    t = words(title)
    return hits(t, keywords) * 2 + hits(t, BRANDS) * 3 - hits(t, exclude) * 2


def order(rows, keywords, exclude=(), title=lambda r: r[1], price=lambda r: r[2],
          old=lambda r: r[3]):
    """Relevant first, then priced rows, then the biggest discount, then cheapest.

    Only the ordering changes: every row stays in the department.
    """
    def key(r):
        pr, op = price(r) or 0, old(r) or 0
        disc = (1 - pr / op) if pr and op > pr else 0
        return (-score(title(r), keywords, exclude), 0 if pr else 1,
                -round(disc * 100), pr if pr else 1e18)
    return sorted(rows, key=key)


# Model families whose name contains a different brand: a laptop called a Vivobook
# is an ASUS, not a Vivo. Matched as whole words before anything else.
BRAND_ALIASES = {
    "vivobook": "asus", "zenbook": "asus", "rog": "asus",
    "thinkpad": "lenovo", "ideapad": "lenovo", "legion": "lenovo",
    "pocophone": "poco", "redmibook": "redmi",
}


def _tokens(title):
    """Word tokens with punctuation and glued digits handled: "iphone17," -> "iphone17"."""
    out = set()
    for w in words(title):
        w = "".join(ch for ch in w if ch.isalnum())
        if w:
            out.add(w)
    return out


def brand_of(title):
    """The brand a title actually names, or '' when it names none of ours.

    A brand is only claimed when the title contains it as a whole word, as a known
    model-family alias, or as that word with a number glued on (iphone17). Matching
    on bare prefixes is what once labelled every Vivobook a Vivo.
    """
    tokens = _tokens(title)
    for t in tokens:
        if t in BRAND_ALIASES:
            return BRAND_ALIASES[t]
    for brand in BRANDS:
        if brand in tokens:
            return brand
    for brand in BRANDS:
        if len(brand) >= 4 and any(t.startswith(brand) and t[len(brand):].isdigit() for t in tokens):
            return brand
    return ''


# size and capacity words a title uses to name a variant of the same product
SIZE_UNITS = ("جيجابايت", "جيجا", "gb", "tb", "تيرا", "بوصة", "انش", "إنش", "inch",
              "مل", "مللي", "لتر", "كجم", "كيلو", "وات", "w", "mah", "امبير", "أمبير",
              "مم", "سم", "شاشة")


def variant_key(title):
    """(signature, sizes) for a title: the title with every number+unit pair
    replaced by a placeholder, plus the pairs themselves.

    Two products are variants of each other only when the signatures match
    exactly and the size pairs differ, so a block built on this can never claim
    a relationship the titles do not show.
    """
    toks = words(title)
    sig, sizes = [], []
    i = 0
    while i < len(toks):
        t = toks[i]
        if t.isdigit() and i + 1 < len(toks) and toks[i + 1] in SIZE_UNITS:
            sig.append("#")
            sizes.append(f"{t} {toks[i + 1]}")
            i += 2
            continue
        sig.append(t)
        i += 1
    return tuple(sig), tuple(sizes)
