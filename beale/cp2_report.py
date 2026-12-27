"""M8.17: results/corpus_passes2.{md,json} from the calibration files and, once they exist, the run outputs.

    .venv/bin/python -I beale/corpus_passes2.py report
"""
import glob
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.corpus_passes2 import LANG_NAMES, LANGS, OUT, RES_JSON, RES_MD, ROWS, row_tests  # noqa: E402

TSV = ROOT / "data/raw/gutenberg_mirror.fetched.tsv"


def _j(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def fetch_summary():
    rows = {}
    if TSV.exists():
        for ln in TSV.read_text().splitlines()[1:]:
            p = ln.split("\t")
            if len(p) >= 9:
                rows[int(p[0])] = p
    by = {}
    nbytes = nreq = 0
    for p in rows.values():
        by.setdefault(p[1], {}).setdefault(p[2], 0)
        by[p[1]][p[2]] += 1
        if p[2] == "ok":
            nbytes += int(p[4])
        nreq += int(p[7] or 0)
    from beale.cp2_fetch import plan
    pl = plan()
    planned = {"mirror_only": sum(g == "mirror_only" for _, g, _ in pl),
               "sedthh_only": sum(g == "sedthh_only" for _, g, _ in pl)}
    return {"planned": planned, "logged": len(rows), "by_group": by, "bytes_ok": nbytes, "requests": nreq,
            "files_ok": sum(1 for p in rows.values() if p[2] == "ok")}


def band(power):
    if power is None:
        return "no control"
    return "closed" if power >= 0.8 else ("evidence against" if power >= 0.5 else "too weak to decide")


def run_summary():
    """Per row: books scored, best z per test, hits."""
    files = sorted(glob.glob(str(OUT / "run" / "results_*.jsonl")))
    if not files:
        return None
    out = {}
    for f in files:
        for ln in open(f):
            r = json.loads(ln)
            for row, rr in r["res"].items():
                o = out.setdefault(row, {"books": set(), "best": {}, "n_starts": 0})
                o["books"].add(r["key"])
                for k, v in rr.items():
                    if isinstance(v, dict):
                        o["n_starts"] += v["n_starts"]
                        b = o["best"].get(k)
                        if b is None or v["z"] > b[0]:
                            o["best"][k] = (v["z"], r["key"], r["title"][:50])
    hits = []
    for f in sorted(glob.glob(str(OUT / "run" / "hits_*.jsonl"))):
        hits += [json.loads(x) for x in open(f)]
    for row, o in out.items():
        o["books"] = len(o["books"])
        o["hits"] = sum(1 for h in hits if h["row"] == row)
        o["hits_untagged"] = sum(1 for h in hits if h["row"] == row and not h.get("likely_artifact"))
    return out


def report(log=print):
    th = _j(OUT / "thresholds.json") or {"rows": {}}
    ctl = _j(OUT / "controls.json") or {}
    val = _j(OUT / "validate_streams.json") or {}
    gpu = _j(ROOT / "data/derived/gpu_backend/speed_scan.json") or {}
    fs = fetch_summary()
    runs = run_summary()
    gpu_md = ROOT / "results/gpu_backend.md"
    gpu_status = None
    if gpu_md.exists():
        first = [ln for ln in gpu_md.read_text().splitlines() if ln.strip()][:3]
        gpu_status = next((ln for ln in first if ln.lower().startswith("status")), None)
    J = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "fetch": fs, "thresholds": th, "controls": ctl,
         "validate_streams": val, "gpu_backend_status_line": gpu_status, "run": runs}
    RES_JSON.write_text(json.dumps(J, indent=1, default=str))
    log(f"-> {RES_JSON.relative_to(ROOT)}")
    return J
