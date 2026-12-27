"""M8.16: cipher-side closures for ledger rows H031, H062, H063, H064, H110, H126, H197, H198, H219.

Every row has a positive control with its power at family-wise alpha = 0.01, a null, and a family-wise
threshold that each module computes and saves (data/derived/closures_m816/<row>*.json, with a
'prereg_written' / 'written' time) before it scores the real ciphers ('scored' time). Status bands follow
results/acceptance_rule.md section C (control found >= 80% closed, 50-80% evidence against, < 50% too weak).

Run everything, one process at a time (the machine is CPU-bound), then merge:
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.closures_m816 all
    .venv/bin/python -m beale.closures_m816 json        # -> results/closures_m816.json
Single rows:
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h031 ctrl && ... null && ... prereg && ... score
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h031_followup   # H031 follow-up A2 (post hoc, ~5 s)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h062      # checkerboard
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h063      # nulls / separators
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h064 all  # pair-avoiding genuine encoder
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h064_tail # H064 resolution check (post hoc, ~1 min)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h110      # DoI + following document
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h126      # keyed transposition
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h197      # second-range fabricator
    .venv/bin/python -m beale.m816_h198                          # first homophones (exact)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h219      # reporting form
H110 needs data/derived/closures_m816/h110_raw_docs.json (PG 11314 and 45757 read from the local Hugging
Face copy data/raw/hf_manu_gutenberg; see extract_docs below).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "data/derived/closures_m816"
RES_JSON = ROOT / "results/closures_m816.json"
PY = str(ROOT / ".venv/bin/python")

STEPS = [["beale.m816_h198"], ["beale.m816_h031", "ctrl"], ["beale.m816_h031", "null"], ["beale.m816_h031", "prereg"],
         ["beale.m816_h031", "score"], ["beale.m816_h031_followup"], ["beale.m816_h062"], ["beale.m816_h063"],
         ["beale.m816_h126"], ["beale.m816_h064", "all"], ["beale.m816_h064_tail"], ["beale.m816_h197"], ["beale.m816_h110"], ["beale.m816_h219"]]


def extract_docs():
    """PG 11314 (Richardson vol. 1: DoI, Articles, Constitution, Washington incl. the Farewell Address) and
    PG 45757 from the local Hugging Face parquet copy (beale/hf_scan.py's Source)."""
    from beale.hf_scan import Source
    src = Source("manu")
    want = {"en-00009-of-00052-f2f126633fa25668.parquet": 11314, "en-00020-of-00052-31ef1cece5305678.parquet": 45757}
    out = {}
    for f in src.files():
        if f.name in want:
            for pid, raw, text in src.iter_books(f):
                if pid == want[f.name]:
                    out[str(pid)] = text
    OUT.mkdir(parents=True, exist_ok=True)   # a fresh clone has no data/derived/closures_m816 yet
    (OUT / "h110_raw_docs.json").write_text(json.dumps(out))


def merge():
    rows = {}
    for name in ("h031_prereg", "h031_score", "h031_followup_A2", "h062", "h063", "h064_prereg", "h064_score", "h064_tail", "h110", "h126",
                 "h197", "h198", "h219"):
        f = OUT / f"{name}.json"
        if f.exists():
            d = json.loads(f.read_text())
            if name in ("h064_score", "h197"):   # drop the bulky full ppc tables (kept in data/derived)
                d = {k: v for k, v in d.items() if k != "ppc"}
                if name == "h064_score":
                    d["models"] = {m: {k: v for k, v in x.items() if k != "ppc"} for m, x in d["models"].items()}
            if name == "h031_prereg":
                for t in d["targets"].values():
                    t.pop("mu", None)
                    t.pop("sd", None)
            if name in ("h062",):
                for t in d["targets"].values():
                    t.pop("mu", None)
                    t.pop("sd", None)
            rows[name] = d
    RES_JSON.write_text(json.dumps({"workstream": "M8.16", "rows": rows}, indent=1, default=str))
    print("wrote", RES_JSON)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "docs":
        extract_docs()
    elif cmd == "json":
        merge()
    elif cmd == "all":
        if not (OUT / "h110_raw_docs.json").exists():
            extract_docs()
        for st in STEPS:
            subprocess.run([PY, "-m", *st], check=True, cwd=ROOT)
        merge()
