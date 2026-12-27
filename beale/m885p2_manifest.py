"""M8.85 phase 2 (H303): manifest of the page-image zips still to fetch, from metadata already held.

No network request is made here. The exact size and md5 of every issue's `_jp2.zip` come from the
archive.org /metadata/<id>/files answers that M8.83 cached in data/raw/news_reocr_meta/files/
(2026-12-10). The 2,213 issues are the rows of data/raw/ia_va_news_chocr.planned_manifest.tsv
(source S79); the 22 already held are the rows of data/raw/news_reocr.manifest.tsv.

Order of the fetch: first the issues of tier `pilot` (the 135 that reprint a reference text) not yet
held, then tier `rest`, each by issue id.

    .venv/bin/python -I beale/m885p2_manifest.py
-> data/raw/news_reader_p2.planned_manifest.tsv; prints the total, which must equal the approved
   349,637,016,647 bytes (2026-12-13).
"""
import csv
import json
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data/raw/ia_va_news_chocr.planned_manifest.tsv"
HELD = ROOT / "data/raw/news_reocr.manifest.tsv"
META = ROOT / "data/raw/news_reocr_meta/files"
OUT = ROOT / "data/raw/news_reader_p2.planned_manifest.tsv"
APPROVED = 349_637_016_647
N_APPROVED = 2191
COLS = ["order", "issue_id", "tier", "title", "year", "ia_identifier", "url", "filename", "exact_size_bytes", "md5",
        "size_source"]


def jp2_zip(ident):
    """The item's `_jp2.zip` (largest if more than one) -> (name, size, md5, metadata date) or None."""
    p = META / f"{ident}.json"
    if not p.exists():
        return None
    fl = json.loads(p.read_bytes()).get("result", [])
    best = None
    for f in fl:
        n = f.get("name", "")
        if n.endswith("_jp2.zip"):
            s = int(f.get("size", 0) or 0)
            if best is None or s > best[1]:
                best = (n, s, f.get("md5", ""))
    return best


def main():
    rows = list(csv.DictReader(SRC.open(encoding="utf-8"), delimiter="\t"))
    held = {r["issue_id"] for r in csv.DictReader(HELD.open(encoding="utf-8"), delimiter="\t")}
    todo = [r for r in rows if r["id"] not in held]
    todo.sort(key=lambda r: (r["tier"] != "pilot", r["id"]))
    out, missing = [], []
    for k, r in enumerate(todo, 1):
        z = jp2_zip(r["ia_identifier"])
        if z is None:
            missing.append(r["id"])
            continue
        name, size, md5 = z
        i = r["ia_identifier"]
        out.append({"order": k, "issue_id": r["id"], "tier": r["tier"], "title": r["title"], "year": r["year"],
                    "ia_identifier": i,
                    "url": f"https://archive.org/download/{urllib.parse.quote(i)}/{urllib.parse.quote(name)}",
                    "filename": f"{i}/{name}", "exact_size_bytes": size, "md5": md5,
                    "size_source": "archive.org metadata API 2026-12-10 (cached by M8.83)"})
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLS, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    total = sum(r["exact_size_bytes"] for r in out)
    pil = [r for r in out if r["tier"] == "pilot"]
    print(f"issues {len(rows)}, held {len(held)}, to fetch {len(out)}, missing metadata {len(missing)}")
    print(f"tier pilot to fetch {len(pil)} ({sum(r['exact_size_bytes'] for r in pil):,} bytes)")
    print(f"total {total:,} bytes; approved {APPROVED:,}; match {total == APPROVED and len(out) == N_APPROVED}")
    if total != APPROVED or len(out) != N_APPROVED or missing:
        sys.exit(2)


if __name__ == "__main__":
    main()
