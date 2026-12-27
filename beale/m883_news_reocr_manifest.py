"""M8.83 (ledger H301), phase 1: manifest of page images for a fresh OCR of the Alexandria and Petersburg
newspapers of 1801-1810 (source S79). Metadata requests only; nothing is downloaded here.

    .venv/bin/python -I beale/m883_news_reocr_manifest.py pilot   # /files of the 20 pilot issues
    .venv/bin/python -I beale/m883_news_reocr_manifest.py all     # /files of every issue (exact total; resumable)
    .venv/bin/python -I beale/m883_news_reocr_manifest.py write   # manifest + summary

Pilot choice (fixed here before any request): the 135 issues that reprint a reference text (tier `pilot` of
data/raw/ia_va_news_chocr.planned_manifest.tsv, the only issues where word-count error can be measured
against a known text), held-out half of M8.53 first (results/news_columns.json, split), spread over
title x year cells round-robin (seed 883), 20 issues; the Petersburg Intelligencer has no issue in the
pilot tier, so its 2 earliest-listed issues of different years are added from tier `rest` (22 rows in all).
Image formats compared per issue: the item's JPEG 2000 zip of page images (`_jp2.zip`), the original
scan if the item serves one (`_orig_jp2.tar`, `_tif.zip`), and the PDF. Requests: beale/m882_ia.py.
"""
import collections
import csv
import json
import random
import re
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # runs under -I as a plain script
from beale import m882_ia as ia  # noqa: E402

ROOT = ia.ROOT
RAW = ROOT / "data/raw"
CACHE = RAW / "news_reocr_meta"
REQLOG = CACHE / "requests.log"
RUNLOG = RAW / "news_reocr.run.log"
MANIFEST = RAW / "news_reocr.planned_manifest.tsv"
SUMMARY = RAW / "news_reocr.summary.tsv"
SRC = RAW / "ia_va_news_chocr.planned_manifest.tsv"
N_PILOT = 20


def log(msg):
    with open(RUNLOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}\n")


def paper(r):
    i = r["ia_identifier"]
    if i.startswith("per_"):
        return i.split("_")[2].rstrip("-")[:40]
    return re.sub(r"[,:].*", "", r["title"]).strip().lower().replace(" ", "-")[:40]


def issues():
    return list(csv.DictReader(open(SRC, encoding="utf-8"), delimiter="\t"))


def pilot_choice():
    rows = issues()
    split = json.loads((ROOT / "results/news_columns.json").read_text())["split"]
    dev = set(split["development"])
    rng = random.Random(883)
    cells = collections.defaultdict(list)
    for r in rows:
        if r["tier"] == "pilot":
            cells[(paper(r), r["year"])].append(r)
    for k in cells:
        lst = sorted(cells[k], key=lambda r: r["id"])
        rng.shuffle(lst)
        cells[k] = sorted(lst, key=lambda r: r["id"] in dev)       # held-out first, shuffled within
    out, keys = [], sorted(cells)
    while len(out) < N_PILOT and any(cells[k] for k in keys):
        for k in keys:
            if cells[k] and len(out) < N_PILOT:
                out.append(cells[k].pop(0))
    pet = sorted((r for r in rows if paper(r).startswith("petersburg")), key=lambda r: r["id"])
    seen_y = set()
    for r in pet:
        if r["year"] not in seen_y and len(seen_y) < 2:
            seen_y.add(r["year"])
            out.append(r)
    return out, dev


def kinds(fl):
    """file list -> {kind: (name, size, md5, format)} for the image-bearing files."""
    out = {}
    for f in fl:
        n, fmt = f.get("name", ""), f.get("format", "")
        size = int(f.get("size", 0) or 0)
        k = None
        if n.endswith("_orig_jp2.tar"):
            k = "orig_jp2_tar"
        elif n.endswith("_jp2.zip"):
            k = "jp2_zip"
        elif n.endswith("_tif.zip") or n.endswith("_tiff.zip"):
            k = "tif_zip"
        elif n.endswith(".pdf") and "Text PDF" in fmt:
            k = "text_pdf"
        elif n.endswith(".pdf"):
            k = "pdf"
        if k:
            prev = out.get(k)
            if not prev or size > prev[1]:
                out[k] = (n, size, f.get("md5", ""), fmt)
    return out


def size_all(rows, label):
    failed = []
    for n, r in enumerate(rows, 1):
        try:
            ia.files(r["ia_identifier"], CACHE, REQLOG)
        except Exception as ex:  # noqa: BLE001
            failed.append(r["ia_identifier"])
            log(f"FAILED {r['ia_identifier']}: {repr(ex)[:100]}")
        if n % 100 == 0 or n == len(rows):
            log(f"{label}: {n}/{len(rows)}, {len(failed)} failed")
    return failed


def finfo(ident):
    p = CACHE / "files" / (ident + ".json")
    if not p.exists():
        return None
    fl = json.loads(p.read_bytes()).get("result", [])
    return {"kinds": kinds(fl), "date": time.strftime("%Y-%m-%d", time.gmtime(p.stat().st_mtime))}


COLS = ["id", "issue_id", "paper", "year", "split_half", "ia_identifier", "url", "filename", "format", "exact_size_bytes",
        "md5", "size_source", "alt_formats_bytes", "notes"]
PREF = ("jp2_zip", "orig_jp2_tar", "tif_zip", "text_pdf", "pdf")


def cmd_write():
    pil, dev = pilot_choice()
    out = []
    for n, r in enumerate(pil, 1):
        i = r["ia_identifier"]
        fi = finfo(i)
        row = dict.fromkeys(COLS, "")
        row.update(id=f"N{n:03d}", issue_id=r["id"], paper=paper(r), year=r["year"], ia_identifier=i,
                   split_half=("development" if r["id"] in dev else "held-out") if r["tier"] == "pilot" else "rest (no reference text)")
        if fi is None:
            row["notes"] = "metadata call not yet made"
        else:
            k = fi["kinds"]
            pick = next((x for x in PREF if x in k), None)
            alts = "; ".join(f"{x}={k[x][1]}" for x in PREF if x in k)
            if pick:
                name, size, md5, fmt = k[pick]
                row.update(url=f"https://archive.org/download/{urllib.parse.quote(i)}/{urllib.parse.quote(name)}",
                           filename=f"{i}/{name}", format=f"{pick} ({fmt})", exact_size_bytes=size, md5=md5,
                           size_source=f"archive.org metadata API {fi['date']}", alt_formats_bytes=alts,
                           notes="REC=fetch. Terms: Internet Archive item; a newspaper of 1801-1810, public domain.")
            else:
                row["notes"] = f"no page-image file found ({alts or 'none'})"
        out.append(row)
    with open(MANIFEST, "w", encoding="utf-8") as f:
        f.write("\t".join(COLS) + "\n")
        for row in out:
            f.write("\t".join(str(row[c]).replace("\t", " ") for c in COLS) + "\n")
    # ---- all issues
    tot = collections.Counter()
    sized = 0
    per_paper = collections.defaultdict(collections.Counter)
    for r in issues():
        fi = finfo(r["ia_identifier"])
        if fi is None:
            continue
        sized += 1
        for x, v in fi["kinds"].items():
            tot[x] += v[1]
            tot[x + "_n"] += 1
            per_paper[paper(r)][x] += v[1]
        per_paper[paper(r)]["issues"] += 1
    summ = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "issues": len(issues()), "sized": sized, "totals": dict(tot),
            "per_paper": {k: dict(v) for k, v in per_paper.items()},
            "pilot_rows": len(out), "pilot_bytes": {x: sum(finfo(r["ia_identifier"])["kinds"].get(x, (0, 0))[1]
                                                          for r in pil if finfo(r["ia_identifier"])) for x in PREF}}
    (CACHE / "summary.json").write_text(json.dumps(summ, indent=1))
    with open(SUMMARY, "w", encoding="utf-8") as f:
        f.write("set\tissues\tformat\tfiles\tbytes\tnote\n")
        for x in PREF:
            f.write(f"pilot\t{len(out)}\t{x}\t{sum(1 for r in pil if finfo(r['ia_identifier']) and x in finfo(r['ia_identifier'])['kinds'])}"
                    f"\t{summ['pilot_bytes'][x]}\texact\n")
        for x in PREF:
            if tot.get(x + "_n"):
                f.write(f"all\t{sized}\t{x}\t{tot[x + '_n']}\t{tot[x]}\t{'exact' if sized == len(issues()) else 'exact for sized issues only'}\n")
    print(json.dumps(summ, indent=1))
    return 0


def main(argv):
    cmd = argv[0] if argv else "write"
    if cmd == "pilot":
        pil, _ = pilot_choice()
        return 2 if size_all(pil, "pilot") else 0
    if cmd == "all":
        rows = issues()
        f = size_all(rows, "all")
        if f:
            f = size_all([r for r in rows if r["ia_identifier"] in set(f)], "all retry")
        return 2 if f else 0
    if cmd == "write":
        return cmd_write()
    if cmd == "choice":
        for r in pilot_choice()[0]:
            print(r["id"], r["tier"], paper(r), r["year"], r["ia_identifier"][:60])
        return 0
    raise SystemExit(cmd)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
