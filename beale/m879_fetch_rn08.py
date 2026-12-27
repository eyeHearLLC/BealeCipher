"""M8.79 add-on: polite fetch of the optional RN08 marriage-bond pages (25 files, 1,599,377 bytes).

Approved 2026-12-13. Reuses m879_fetch's
fetch loop unchanged, with its approved list and output manifest pointed at RN08 only, so
data/raw/real_names.manifest.tsv (RN01-RN07) is left as it is. Local use only, never
redistributed. Writes data/raw/real_names_rn08.manifest.tsv; log lines go to the same
data/raw/real_names.fetch.log.

Usage: .venv/bin/python -I beale/m879_fetch_rn08.py
"""
from __future__ import annotations

import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from beale import m879_fetch as f  # noqa: E402

rows = [r["id"] for r in csv.DictReader(open(f.PLANNED), delimiter="\t") if r["id"].startswith("RN08")]
f.APPROVED = rows
f.MANIFEST = os.path.join(f.RAW, "real_names_rn08.manifest.tsv")

if __name__ == "__main__":
    assert len(rows) == 25, rows
    sys.exit(f.main())
