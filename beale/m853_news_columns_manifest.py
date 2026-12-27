"""M8.53 (ledger H271): planned manifest of the word-coordinate files of the Alexandria and Petersburg
newspaper issues scanned in M8.44. Metadata requests only; nothing is downloaded here.

    .venv/bin/python -I beale/m853_news_columns_manifest.py        # resumable: rerun the same command

Reads  results/virginia_imprints.json (the 2,213 newspaper issues M8.44 scanned and the 135 that reprint a
       reference text) and data/raw/ia_virginia_1801_1822.planned_manifest.tsv (their archive identifiers).
Asks   https://archive.org/metadata/<identifier>/files for each issue, at least 1.5 s apart, with a generic
       User-Agent and TLS verification on, and keeps the row of the `_chocr.html.gz` file (the OCR with
       page, block, line, word and character boxes, gzipped: the smallest file that carries coordinates).
Writes data/raw/ia_va_news_chocr.planned_manifest.tsv (exact size and md5 from the archive's metadata) and
       data/raw/ia_va_news_chocr.manifest.log. Tier `pilot` marks the 135 issues that reprint a reference
       text, the only ones on which reading order and OCR error can be measured; tier `rest` is the others.
No file of the manifest may be fetched before it is approved.
"""
import csv
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw"
UA = "generic-research-client/0.1"
GAP = 1.5
OUT = RAW / "ia_va_news_chocr.planned_manifest.tsv"
LOG = RAW / "ia_va_news_chocr.manifest.log"
COLS = ["id", "tier", "title", "year", "ia_identifier", "url", "filename", "format", "exact_size_bytes", "md5",
        "size_source", "notes"]


def log(msg):
    with LOG.open("a") as f:
        f.write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + msg + "\n")


def main():
    res = json.load(open(ROOT / "results/virginia_imprints.json"))
    news = [i["id"] for i in res["step0"]["items"] if i["kind"] == "news" and i["keep"]]
    pilot = {o["id"] for o in res["news_order_per_occurrence"]}
    src = {r["id"]: r for r in csv.DictReader(open(RAW / "ia_virginia_1801_1822.planned_manifest.tsv"),
                                             delimiter="\t")}
    done = {}
    if OUT.exists():
        done = {r["id"]: r for r in csv.DictReader(open(OUT), delimiter="\t")}
    else:
        with OUT.open("w") as f:
            f.write("\t".join(COLS) + "\n")
    today = time.strftime("%Y-%m-%d", time.gmtime())
    log(f"start: {len(news)} issues, {len(done)} already listed")
    for n, vid in enumerate(news):
        if vid in done:
            continue
        ident = src[vid]["ia_identifier"]
        row = {"id": vid, "tier": "pilot" if vid in pilot else "rest", "title": src[vid]["title"],
               "year": src[vid]["year"], "ia_identifier": ident, "url": "", "filename": "",
               "format": "chOCR (hOCR with character boxes, gzip)", "exact_size_bytes": "", "md5": "",
               "size_source": f"archive.org metadata API {today}", "notes": ""}
        p = subprocess.run(["curl", "-sS", "--retry", "3", "--retry-delay", "20", "-A", UA,
                            f"https://archive.org/metadata/{ident}/files"], capture_output=True, text=True)
        try:
            files = json.loads(p.stdout)["result"]
            hit = [f for f in files if f["name"].endswith("_chocr.html.gz")]
            if len(hit) == 1:
                row.update(url=f"https://archive.org/download/{ident}/{hit[0]['name']}",
                           filename=f"{ident}/{hit[0]['name']}", exact_size_bytes=hit[0]["size"],
                           md5=hit[0]["md5"],
                           notes="Terms: Internet Archive item; a newspaper of 1801-1810, public domain.")
            else:
                row["notes"] = f"NO FILE: {len(hit)} chOCR files in the item"
        except Exception as e:  # a failed request is logged and retried on the next run
            log(f"{vid} {ident}: metadata request failed ({type(e).__name__}); will retry on rerun")
            time.sleep(GAP)
            continue
        with OUT.open("a") as f:
            f.write("\t".join(str(row[c]).replace("\t", " ") for c in COLS) + "\n")
        if n % 100 == 0:
            log(f"{n}/{len(news)}")
        time.sleep(GAP)
    rows = list(csv.DictReader(open(OUT), delimiter="\t"))
    ok = [r for r in rows if r["exact_size_bytes"]]
    for tier in ("pilot", "rest"):
        t = [r for r in ok if r["tier"] == tier]
        log(f"tier {tier}: {len(t)} files, {sum(int(r['exact_size_bytes']) for r in t):,} bytes")
    log(f"done: {len(rows)} of {len(news)} issues listed, {len(rows) - len(ok)} without a chOCR file")


if __name__ == "__main__":
    main()
