"""M8.18 / H206: re-date the letters' late words with dated historical dictionaries.

Sources (public-domain scans on the Internet Archive, OCR text layers `*_djvu.txt`):
Pickering 1816; Webster 1828, 1847/48, 1864/65; Worcester 1846, 1860; Bartlett 1848,
1859, 1877 (4th ed., 1884 printing); Schele de Vere 1872; Farmer 1889; Century
Dictionary 1889-91; Murray's New English Dictionary (NED, OED first edition,
1888-1928); Thornton's American Glossary 1912. Mathews 1951 and the DAE are
in-copyright: only public search-inside snippets are used.

Commands (each fetch is logged in data/raw/m818/fetched.tsv):
    .venv/bin/python -I beale/m818_h206.py sizes      # metadata: djvu.txt sizes
    .venv/bin/python -I beale/m818_h206.py fetch      # download the text layers
    .venv/bin/python -I beale/m818_h206.py scan       # extract headword contexts
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m818_fetch as F  # noqa: E402

ROOT = F.ROOT
RAW = os.path.join(F.RAW, "dict")
OUT = os.path.join(ROOT, "data", "derived", "m818", "h206")

# (key, identifier, label, year, letters wanted)
DICTS = [
    ("pickering1816", "vocabularyorcoll00pick", "Pickering, Vocabulary of Americanisms (Boston 1816)", 1816, "*"),
    ("webster1828_v1", "americandictiona01websrich", "Webster, American Dictionary, 1828, vol. 1", 1828, "FGI"),
    ("webster1828_v2", "americandictiona02websrich", "Webster, American Dictionary, 1828, vol. 2", 1828, "ORS"),
    ("webster1848", "websteramericand00webs", "Webster, American Dictionary, rev. Goodrich (1847; 1848 printing)", 1847, "*"),
    ("webster1865", "americandictiona00websuoft", "Webster, American Dictionary, 'Unabridged' (1864; 1865 printing)", 1864, "*"),
    ("worcester1846", "cu31924027443336", "Worcester, Universal and Critical Dictionary (1846)", 1846, "*"),
    ("worcester1860", "cu31924027443393", "Worcester, Dictionary of the English Language (1860)", 1860, "*"),
    ("bartlett1848", "dictionaryofamer00bart", "Bartlett, Dictionary of Americanisms, 1st ed. (1848)", 1848, "*"),
    ("bartlett1859", "dictionaryofamer00bartiala", "Bartlett, Dictionary of Americanisms, 2nd ed. (1859)", 1859, "*"),
    ("bartlett1877", "dictionaryofamer00bart_1", "Bartlett, Dictionary of Americanisms, 4th ed. (1877; cataloged 1884)", 1877, "*"),
    ("schele1872", "americanismsengl00scheuoft", "Schele de Vere, Americanisms (1872)", 1872, "*"),
    ("farmer1889", "americanismsoldn00farmuoft", "Farmer, Americanisms Old and New (1889)", 1889, "*"),
    ("thornton1912_v1", "b3136066x_0001", "Thornton, An American Glossary (1912), vol. 1 A-L", 1912, "FGI"),
    ("thornton1912_v2", "b3136066x_0002", "Thornton, An American Glossary (1912), vol. 2 M-Z", 1912, "ORS"),
    ("ned_v4", "newenglishdictio04murruoft", "NED vol. 4 F-G (1901)", 1901, "FG"),
    ("ned_v5_2", "newenglishdicpt205murruoft", "NED vol. 5 pt 2 I-K (1901)", 1901, "I"),
    ("ned_v7", "newenglishdic07murruoft", "NED vol. 7 O-P (1909)", 1909, "O"),
    ("ned_v8_1", "newenglishdicpt108murruoft", "NED vol. 8 pt 1 Q-R (1910)", 1910, "R"),
    ("ned_v9_1", "newenglishdicpt109murruoft", "NED vol. 9 pt 1 Si-St (1919)", 1919, "S"),
]

# headword patterns (regex on upper-cased OCR); the context printed is inspected by eye
HEADWORDS = {
    "stampede": r"STAMPED[EO]|STAMPEDING|STAMPEDED|ESTAMPID",
    "grizzly": r"GRIZZL",
    "reliable": r"RELIABL|RELY-?ABLE",
    "financially": r"FINANCIAL",
    "improvise": r"IMPROVIS",
    "objective point": r"OBJECTIVE",
    "exhilarating": r"EXHILARAT",
    "appliance": r"APPLIANCE",
}


def meta(ident):
    p = os.path.join(F.RAW, "meta", ident + ".json")
    if not os.path.exists(p):
        F.fetch(f"https://archive.org/metadata/{ident}", ident + ".json", sub="meta")
    return json.load(open(p))


def djvu_file(m):
    fs = [f for f in m.get("files", []) if f["name"].endswith("_djvu.txt")]
    return fs[0] if fs else None


def sizes():
    tot = 0
    for key, ident, label, year, _ in DICTS:
        m = meta(ident)
        f = djvu_file(m)
        restricted = m.get("metadata", {}).get("access-restricted-item")
        print(f"{key:16s} {ident:30s} {f['size'] if f else None:>10} restricted={restricted} date={m.get('metadata', {}).get('date')}")
        tot += int(f["size"]) if f else 0
    print("total bytes", tot)


def fetch_all():
    for key, ident, label, year, _ in DICTS:
        out = os.path.join(RAW, key + ".txt")
        if os.path.exists(out):
            continue
        m = meta(ident)
        f = djvu_file(m)
        if not f:
            print("no text layer", ident)
            continue
        url = f"https://archive.org/download/{ident}/{f['name']}"
        F.fetch(url, key + ".txt", sub="dict")
        print("fetched", key, os.path.getsize(out))


def entry_contexts(text, pat, width=900):
    """Return contexts around lines whose start matches the headword pattern (dictionary entries)."""
    out = []
    U = text.upper()
    for m in re.finditer(pat, U):
        # entry heuristic: match near a line start (headwords begin lines in these layouts)
        ls = U.rfind("\n", 0, m.start()) + 1
        lead = U[ls:m.start()]
        is_head = len(lead.strip(" *|'\"-.,;:0-9")) <= 2
        out.append(dict(pos=m.start(), head=is_head, ctx=text[max(0, m.start() - 80): m.start() + width]))
    return out


def scan():
    os.makedirs(OUT, exist_ok=True)
    res = {}
    for key, ident, label, year, letters in DICTS:
        p = os.path.join(RAW, key + ".txt")
        if not os.path.exists(p):
            continue
        text = open(p, errors="replace").read()
        res[key] = {"label": label, "year": year, "identifier": ident,
                    "url": f"https://archive.org/details/{ident}", "words": {}}
        for w, pat in HEADWORDS.items():
            if letters != "*" and w[0].upper() not in letters:
                continue
            ctx = entry_contexts(text, pat)
            res[key]["words"][w] = dict(n_matches=len(ctx), n_head=sum(c["head"] for c in ctx),
                                        heads=[c["ctx"] for c in ctx if c["head"]][:6],
                                        others=[c["ctx"][:400] for c in ctx if not c["head"]][:6])
    json.dump(res, open(os.path.join(OUT, "contexts.json"), "w"), indent=1)
    for k, v in res.items():
        print(k, {w: (x["n_head"], x["n_matches"]) for w, x in v["words"].items()})


FTS_TERMS = [  # (term as IA full-text query, latest year to keep)
    ('"stampede"', 1835), ('"stampeding"', 1840), ('"stampedo"', 1835), ('"stampeded"', 1840),
    ('"grizzlies"', 1830), ('"improvised"', 1830), ('"reliable"', 1822), ('"financially"', 1822),
    ('"objective point"', 1850),
]


def fts(max_pages=3):
    """Internet Archive full-text search, year-filtered; every hit must then be checked by hand."""
    import urllib.parse
    os.makedirs(os.path.join(F.RAW, "fts"), exist_ok=True)
    rows = []
    for term, ylast in FTS_TERMS:
        fm = json.dumps({"year": {"1600": "gte", str(ylast): "lte"}})
        for page in range(1, max_pages + 1):
            name = re.sub(r"\W+", "_", term).strip("_") + f"_le{ylast}_p{page}.json"
            p = os.path.join(F.RAW, "fts", name)
            if not os.path.exists(p):
                url = ("https://archive.org/services/search/beta/page_production/?service_backend=fts"
                       f"&user_query={urllib.parse.quote(term)}&hits_per_page=100&page={page}"
                       f"&filter_map={urllib.parse.quote(fm)}")
                F.fetch(url, name, sub="fts")
            d = json.load(open(p))
            h = d["response"]["body"]["hits"]
            for x in h["hits"]:
                f = x["fields"]
                rows.append(dict(term=term, year=f.get("year"), identifier=f.get("identifier"),
                                 title=str(f.get("title"))[:120], creator=str(f.get("creator"))[:60],
                                 snippet=" | ".join((x.get("highlight") or {}).get("text", []))[:300]))
            if page * 100 >= h["total"]:
                break
        print(term, "total", h["total"])
    json.dump(rows, open(os.path.join(OUT, "fts_hits.json"), "w"), indent=1)
    print("rows", len(rows))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "sizes"
    {"sizes": sizes, "fetch": fetch_all, "scan": scan, "fts": fts}[cmd]()
