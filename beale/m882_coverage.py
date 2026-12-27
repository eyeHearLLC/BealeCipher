"""Coverage of M8.13's sampled records of American books, 1801-1822, after M8.82.

M8.33 redid M8.13's coverage estimate by matching each sampled record against the two national
libraries' catalogs (results/bulk_books.md, "Coverage estimate redone"): 52 of the 264 records of
the two US 1801-1822 samples were held as scans in that search. This module asks the same
question after M8.82 added 7,913 Internet Archive texts of 1801-1822, and counts the other
Internet Archive passes that hold sampled records by identifier (M8.44 Virginia imprints, M8.32
bookseller keys, M8.36 named period books).

A record counts as searched as a scan if any of:
  (a) M8.33's match: same printing (imprint years within 2) and in its scan family;
  (b) its Internet Archive identifier is a text M8.82 kept, or one of the other passes' items;
  (c) M8.33's title rule (unchanged: the record's first six title content words, weighted by
      rarity over the M8.82 catalog, at least 90% present; the holding's title words at least 60%
      present in the record's; surnames not in conflict) matches a text M8.82 kept, with imprint
      years within 2.
Not adjudicated by hand. Clean-text coverage (Gutenberg, M8.13's 2.6-5.2%) is a separate figure.

    .venv/bin/python -m beale.m882_coverage
writes data/derived/ia_rest/coverage.json and prints the table.
"""
import csv
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from beale import edition_drift as ED
from beale.m833_bulk_books import _surname

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ["US_1801_1822", "US_1801_1822_b", "VA_1800_1820"]


def ia_ids_from_tsv(p, col):
    out = set()
    with open(p, newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            v = r.get(col) or ""
            m = re.search(r"archive\.org/download/([^/]+)/", v)
            out.add(m.group(1) if m else v.strip())
    out.discard("")
    return out


def main():
    S = json.loads((ROOT / "data/derived/m8_13/coverage_samples.json").read_text())
    step0 = json.loads((ROOT / "data/derived/ia_rest/step0.json").read_text())["items"]
    kept = [x for x in step0 if x["keep"]]
    kept_ids = {x["ident"]: x for x in kept}
    others = {
        "M8.44 Virginia imprints": ia_ids_from_tsv(ROOT / "data/raw/ia_virginia_1801_1822.fetched.tsv", "url"),
        "M8.32 bookseller keys": ia_ids_from_tsv(ROOT / "data/raw/bookseller_keys.fetched.tsv", "identifier"),
        "M8.36 named period books": {p.name for p in (ROOT / "data/raw/period_targets_ia").iterdir() if p.is_dir()},
    }
    m833 = json.loads((ROOT / "data/derived/bulk_books/coverage.json").read_text())
    m833_held = {(m["frame"], m["sid"]) for m in m833["matches"] if m["kind"] == "same_printing" and m["in_scan_family"]}

    tw = [ED._title_words(x["title"], 8) for x in kept]
    df = Counter()
    for w in tw:
        df.update(set(w))
    idf = {w: math.log(len(kept) / c) for w, c in df.items()}
    post = defaultdict(list)
    for i, w in enumerate(tw):
        for x in set(w):
            post[x].append(i)

    def title_match(it):
        t6 = list(dict.fromkeys(ED._title_words(it.get("short_title") or it["title"], 6)))
        if len(t6) < 2:
            return None
        wsum = sum(idf.get(w, math.log(len(kept))) for w in t6)
        sc = Counter()
        for w in t6:
            if w in idf and len(post[w]) <= 8000:
                for i in post[w]:
                    sc[i] += idf[w]
        sur = set(_surname(it.get("author")))
        try:
            y = int(str(it.get("year"))[:4])
        except ValueError:
            y = None
        best = None
        for i, v in sc.items():
            if v / wsum < 0.9:
                continue
            r = kept[i]
            den = sum(idf[w] for w in set(tw[i]))
            if den <= 0 or sum(idf[w] for w in set(tw[i]) & set(t6)) / den < 0.6:
                continue
            rs = set(_surname(r.get("author")))
            if sur and rs and not (sur & rs):
                continue
            try:
                ry = int(str(r["year"])[:4])
            except ValueError:
                ry = None
            dy = abs(y - ry) if (y and ry) else 999
            if dy > 2:
                continue
            cand = (r.get("matcher") is not False, -dy, v / wsum, i)
            if best is None or cand > best:
                best = cand
        return kept[best[3]] if best else None

    out = {"frames": {}, "records": []}
    for fr in FRAMES:
        c = Counter()
        for it in S[fr]["items"]:
            sid = it["sid"]
            ident = sid[3:] if sid.startswith("IA:") else None
            why = []
            if (fr, sid) in m833_held:
                why.append("M8.33 national libraries")
            for name, ids in others.items():
                if ident and ident in ids:
                    why.append(name)
            new = None
            if ident and ident in kept_ids:
                new = "M8.82 by identifier"
            else:
                tm = title_match(it)
                if tm:
                    new = "M8.82 by title (" + tm["ident"] + ")"
            if new:
                why.append(new)
            c["n"] += 1
            c["before_m882"] += int(any(not w.startswith("M8.82") for w in why))
            c["after_m882"] += int(bool(why))
            c["m882_id"] += int(new == "M8.82 by identifier")
            c["m882_title"] += int(bool(new) and new != "M8.82 by identifier")
            c["m882_only"] += int(bool(why) and all(w.startswith("M8.82") for w in why))
            out["records"].append({"frame": fr, "sid": sid, "title": it["title"][:120], "year": it.get("year"), "searched_as": why})
        out["frames"][fr] = dict(c)
    us = Counter()
    for fr in FRAMES[:2]:
        us.update(out["frames"][fr])
    out["us_1801_1822"] = dict(us)
    p = ROOT / "data/derived/ia_rest/coverage.json"
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({"frames": out["frames"], "us_1801_1822": out["us_1801_1822"]}, indent=1))


if __name__ == "__main__":
    main()
