"""M8.63 (H281): stride-60 OCR-matcher pass over the 1823-1885 bulk books for B3, on the GPU.

M8.33 ran the strided matcher (rz, M8.8's statistic) at stride 300 over the 1823-1885 tier (threshold 9.72,
no candidates). This module runs it at stride 60 (M8.8's own stride, as M8.33 did for the tier to 1822), with
the refine step on the GPU (`beale/gpu_refine.py`, parity-gated against numba). Its own null, planted
controls and frozen threshold; M8.33's texts, inventory, pairs and stored controls are read only.

Cell `rz60|hs|B3`: B3, hyphenated = 2 words, books of 10,000 words or more of the 1823-1885 tier (both
collections), stride 60. Family K = every window of that family.

    .venv/bin/python -m beale.m863_stride60 null        # order-shuffled B3 over a random sample of the family
    .venv/bin/python -m beale.m863_stride60 controls    # natural plants on the tier's keyed pairs (M8.33's plants)
    .venv/bin/python -m beale.m863_stride60 freeze      # threshold + control power -> frozen.json (then COMMIT it)
    .venv/bin/python -m beale.m863_stride60 scan        # the real B3 pass (needs the committed freeze)
    .venv/bin/python -m beale.m863_stride60 report      # results/stride60.{md,json}

GPU jobs run outside the command sandbox. `touch data/derived/stride60/STOP` stops after the current shard.
Every step resumes when rerun; progress in data/derived/stride60/run.log.
"""
import argparse
import json
import os
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import drift_refine as DR  # noqa: E402
from beale import gpu_refine as G  # noqa: E402
from beale import m833_bulk_books as MB  # noqa: E402
from beale import newspapers as NP  # noqa: E402

DER = ROOT / "data/derived/stride60"
NULL = DER / "null"
CTRL = DER / "controls"
SCAN = DER / "scan"
FROZEN = DER / "frozen.json"
CELL = "rz60|hs|B3"
TIER = "t2"
STRIDE = 60
MIN_WORDS = 10_000
NULL_FRACTION = 0.03
ALPHA_FW = 0.01
N_CELLS = 24                      # M8.33's 23 cells plus this one
ALPHA_CELL = ALPHA_FW / N_CELLS
SEED = MB.SEED + 63


def log(msg):
    DER.mkdir(parents=True, exist_ok=True)
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(DER / "run.log", "a") as fh:
        fh.write(line + "\n")


def stop():
    return (DER / "STOP").exists()


def family():
    return sorted((r for r in MB.load_inventory() if MB.eligible(r) and r["tier"] == TIER and r["n_words_hs"] >= MIN_WORDS), key=MB.book_key)


def n_windows(nw, maxc):
    return max(0, -(-(nw - maxc + 1) // STRIDE))


def hs_stream(coll, raw):
    text, _ = MB.clean_text(coll, raw)
    return np.ascontiguousarray(MB.word_initials(text, split_hyphens=True), np.int64)


def shard_books(coll, stem, rows):
    """Tokenized books of one shard (CPU work; run in a prefetch thread): [(meta, W)]."""
    out = []
    for meta, get in MB.iter_wanted(coll, MB.RAW[coll] / f"{stem}.parquet", rows):
        try:
            out.append((meta, hs_stream(coll, get())))
        except Exception as ex:  # noqa: BLE001
            out.append((meta, ex))
    return out


def prefetched(units, rows_of):
    """Yield (unit, books) with the next unit's books tokenized in a background thread."""
    with ThreadPoolExecutor(1) as ex:
        fut = ex.submit(shard_books, *units[0], rows_of[units[0]]) if units else None
        for i, u in enumerate(units):
            books = fut.result()
            fut = ex.submit(shard_books, *units[i + 1], rows_of[units[i + 1]]) if i + 1 < len(units) else None
            yield u, books


# ============================================================================================ null
def null_sample():
    f = NULL / "sample.json"
    d = MB.jload(f)
    if d is None:
        fam = family()
        rng = np.random.default_rng(SEED)
        keys = [MB.book_key(r) for r, k in zip(fam, rng.random(len(fam)) < NULL_FRACTION) if k]
        d = {"t": MB.now(), "cell": CELL, "family_books": len(fam), "fraction": NULL_FRACTION, "n": len(keys), "keys": keys}
        NULL.mkdir(parents=True, exist_ok=True)
        MB.jdump(d, f)
    return d


def cmd_null(args):
    NULL.mkdir(parents=True, exist_ok=True)
    c0 = MB.GS.TARGETS["quad"]["B3"]
    cp_proto = None
    smp = null_sample()
    by_shard = defaultdict(set)
    for k in smp["keys"]:
        coll, stem, row = k.split(":")
        by_shard[(coll, stem)].add(int(row))
    todo = [k for k in sorted(by_shard) if not (NULL / f"{k[0]}_{k[1]}.done").exists()]
    log(f"null: {len(todo)} shards to do; sample {smp['n']} of {smp['family_books']} books")
    for (coll, stem), books in prefetched(todo, by_shard):
        if stop():
            log("null: STOP")
            return 3
        t0 = time.time()
        rng = np.random.default_rng([SEED + 1, int.from_bytes(f"{coll}{stem}".encode(), "little") % (2 ** 32)])
        rz, zr, per = [], [], []
        for meta, W in books:
            if isinstance(W, Exception) or len(W) < max(MIN_WORDS, int(c0.max()) + 500):
                continue
            cp = NP.OCRCipher(rng.permutation(c0))
            r = G.scan_texts_gpu([W], cp, stride=STRIDE)[0]
            k = NP._dedupe(r)
            rz.append(r["rz"][k])
            zr.append(r["z_ref"][k])
            per.append({"key": MB.book_key(meta), "n_words_hs": int(len(W)), "n": int(len(k)), "rz_max": float(r["rz"][k].max())})
        np.savez_compressed(NULL / f"{coll}_{stem}.tmp.npz", rz=np.concatenate(rz) if rz else np.zeros(0),
                            z_ref=np.concatenate(zr) if zr else np.zeros(0))
        os.replace(NULL / f"{coll}_{stem}.tmp.npz", NULL / f"{coll}_{stem}.npz")
        with open(NULL / f"{coll}_{stem}.jsonl", "w") as fh:
            for r_ in per:
                fh.write(json.dumps(r_) + "\n")
        (NULL / f"{coll}_{stem}.done").write_text(MB.now())
        log(f"null {coll} {stem}: {len(per)} books, {sum(x['n'] for x in per):,} candidates, {time.time() - t0:.0f} s")
    return 0


def null_values():
    parts = []
    nb = 0
    for f in sorted(NULL.glob("*.npz")):
        if not (NULL / (f.stem + ".done")).exists():
            continue
        a, off = np.load(f)["rz"], 0
        for r in MB.jsonl(NULL / (f.stem + ".jsonl")):
            parts.append(a[off:off + r["n"]])
            nb += 1
            off += r["n"]
    return (np.concatenate(parts) if parts else np.zeros(0)), nb


# ============================================================================================ controls
def cmd_controls(args):
    """Natural controls: the plants of M8.33's `controls-rz300` (same seeds, hence the same plants: two B3-shaped
    plants per keyed pair of the tier, key numbered on the clean copy, searched in the OCR copy), through the stride-60
    scan on the GPU. Resumable (controls/natural_<part>.jsonl)."""
    CTRL.mkdir(parents=True, exist_ok=True)
    f = CTRL / "natural.jsonl"
    done = {r["key"] for r in MB.jsonl(f)}
    pairs = sorted((p for p in MB.accepted_pairs() if p["stratum"].split("|")[1] == TIER), key=lambda r: r["key"])
    todo = [p for p in pairs if p["key"] not in done]
    log(f"controls: {len(todo)} pairs to do of {len(pairs)}")
    shape = MB.ctrl_shape("B3")
    nmax = int(shape.max())
    for p_ in todo:
        if stop():
            log("controls: STOP")
            return 3
        t0 = time.time()
        rng = np.random.default_rng([MB.SEED + 40, int.from_bytes(p_["key"].encode()[-8:], "little") % (2 ** 32)])
        try:
            clean, ocr = MB.load_pair_texts(p_["key"])
        except OSError:
            continue
        Wc = {"h1": np.ascontiguousarray(MB.word_initials(clean), np.int64), "hs": np.ascontiguousarray(MB.word_initials(clean, True), np.int64)}
        Wo = np.ascontiguousarray(MB.word_initials(ocr, True), np.int64)
        rows = []
        for rep_ in range(MB.N_REP):
            conv = "hs" if rep_ % 2 else "h1"
            b0, b1 = p_[conv]["body_a"]
            if b1 - b0 < nmax + 100:
                continue
            s0 = int(rng.integers(b0, b1 - nmax - 1))
            plain = MB.plain_letters(len(shape), rng)
            c = MB.plant(Wc[conv][s0:s0 + nmax], shape, plain, rng, "shaped")
            row = {"key": p_["key"], "stratum": p_["stratum"], "rep": rep_, "s0": s0, "conv_key": conv, "rz60": None}
            if len(Wo) >= max(MIN_WORDS, int(c.max()) + 500):
                cp = NP.OCRCipher(c)
                r = G.scan_texts_gpu([Wo], cp, stride=STRIDE)[0]
                acc = np.array([MB._acc(NP.decode_profile(Wo, cp, int(s_), pr), plain) for s_, pr in zip(r["starts"], r["profs"])])
                k = acc >= MB.KEY_ACC
                row["rz60"] = {"rz_key": float(r["rz"][k].max()) if k.any() else None, "rz_max": float(r["rz"].max()),
                               "acc": float(acc[k].max()) if k.any() else float(acc.max()), "n": int(len(acc))}
            rows.append(row)
        with open(f, "a") as fh:
            for r in rows:
                fh.write(json.dumps(r, default=float) + "\n")
        log(f"controls {p_['key']} {p_['stratum']}: {len(rows)} trials, {time.time() - t0:.0f} s")
    return 0


def control_power(T):
    """Power of the stride-60 cell alone, and (from M8.33's stored natural2 rows for the same plants) of M8.33's routes
    alone and of both together, per stratum, with Wilson 95% intervals."""
    ours = {(r["key"], r["rep"]): r for r in MB.jsonl(CTRL / "natural.jsonl")}
    old = {(r["key"], r["rep"]): r for g in sorted(MB.CTRL.glob("natural2_*.jsonl")) for r in MB.jsonl(g)}
    fz = MB.jload(MB.FROZEN)
    thr = fz["thresholds"]
    thr_no_rz = {k: v for k, v in thr.items() if not k.startswith("rz")}
    thr_300 = {"rz300|hs|B3": thr["rz300|hs|B3"]}
    groups = defaultdict(lambda: defaultdict(int))
    same_plants = same_total = 0
    for key, r in ours.items():
        o = old.get(key)
        a60 = bool(r["rz60"] and r["rz60"]["rz_key"] is not None and r["rz60"]["rz_key"] >= T)
        row = {"n": 1, "found60": int(a60)}
        if o is not None:
            same_total += 1
            same_plants += int(o["s0"] == r["s0"])
            f_old_no300 = MB.found(o, thr_no_rz)
            f_old = MB.found(o, thr)
            f300 = MB.found(o, thr_300)
            row.update(n_old=1, found_old_no_rz=int(f_old_no300), found_old=int(f_old), found300=int(f300),
                       found_union=int(f_old_no300 or a60), found_union_with300=int(f_old or a60))
        s = r["stratum"]
        for g in (s, "|".join(s.split("|")[:2]) + "|all", "all"):
            for k, v in row.items():
                groups[g][k] += v
    out = {}
    for g, d in groups.items():
        n, n_old = d["n"], d.get("n_old", 0)
        e = {"trials": n, "stride60_k": d["found60"], "stride60_power": d["found60"] / n, "stride60_ci95": MB.wilson(d["found60"], n)}
        if n_old:
            for nm in ("found_old_no_rz", "found_old", "found300", "found_union", "found_union_with300"):
                e[nm] = {"k": d[nm], "n": n_old, "power": d[nm] / n_old, "ci95": MB.wilson(d[nm], n_old)}
        out[g] = e
    out["_plants_reproduced"] = {"same_s0": same_plants, "compared": same_total}
    return out


# ============================================================================================ freeze
def compute_threshold():
    g, nb = null_values()
    fam = family()
    maxc = int(MB.GS.TARGETS["quad"]["B3"].max())
    K = int(sum(n_windows(r["n_words_hs"], maxc) for r in fam))
    gp = MB.gpd_threshold(g, K, ALPHA_CELL)
    tm = DR.tail_model(g, 0.999)
    ex = float(DR.tail_threshold(tm, K, ALPHA_CELL))
    return {"n_null": int(len(g)), "null_books": nb, "K": K, "family_books": len(fam), "alpha_cell": ALPHA_CELL, "gpd": gp,
            "exp_tail": tm, "exp_tail_quantile": 0.999, "exp_tail_threshold": round(ex, 3), "null_max": gp["max"],
            "threshold": round(max(gp["T_up95"], ex), 3)}


def cmd_freeze(args):
    th = compute_threshold()
    T = th["threshold"]
    pw = control_power(T)
    fz = {"frozen_at": MB.now(), "workstream": "M8.63 (H281)", "ledger": "H281", "cell": CELL, "tier": TIER, "stride": STRIDE,
          "min_words": MIN_WORDS, "hyphenated": "2 words", "target": "B3", "threshold_detail": th, "threshold": T,
          "alpha_fw": ALPHA_FW, "n_cells": N_CELLS, "alpha_cell": ALPHA_CELL,
          "power": pw, "gpu_parity": MB.jload(G.OUT_DIR / "parity.json", {}).get("totals"),
          "band_rule": "closed: power >= 0.80 with r_total <= 1.25% and >= 30 pairs; evidence against: 0.50-0.80; too weak: < 0.50 "
                       "(acceptance_rule.md C). The band for B3 over 1823-1885 uses the 'found_union' power (M8.33's word routes "
                       "without the stride-300 pass, plus this stride-60 pass) on the tier's pairs.",
          "scan_rule": "a book is a candidate when its rz_max >= threshold; any candidate goes through the acceptance rule in full"}
    DER.mkdir(parents=True, exist_ok=True)
    MB.jdump(fz, FROZEN, indent=1)
    print(json.dumps({"threshold": T, "n_null": th["n_null"], "K": th["K"], "gpd": {k: th["gpd"][k] for k in ("T_point", "T_up95", "xi")},
                      "exp": th["exp_tail_threshold"], "power_all": pw.get("t2|all", pw.get("all")),
                      "reproduced": pw["_plants_reproduced"]}, indent=1, default=float))
    return 0


# ============================================================================================ scan
def require_freeze():
    import subprocess
    fz = MB.jload(FROZEN)
    if fz is None:
        raise SystemExit("no frozen.json: run null, controls and freeze first")
    rel = str(FROZEN.relative_to(ROOT))
    h = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%H %cI", "--", rel], capture_output=True, text=True).stdout.strip()
    if not h:
        raise SystemExit("frozen.json is not committed: commit the freeze before the real pass")
    if subprocess.run(["git", "-C", str(ROOT), "diff", "--quiet", "HEAD", "--", rel]).returncode != 0:
        raise SystemExit("frozen.json differs from the committed freeze")
    return fz, h


def cmd_scan(args):
    fz, commit = require_freeze()
    T = fz["threshold"]
    cuts = MB.jload(MB.FROZEN)["strata_cuts"]["cuts"]
    SCAN.mkdir(parents=True, exist_ok=True)
    by_shard = defaultdict(dict)
    for r in family():
        by_shard[(r["coll"], r["shard"])][r["row"]] = MB.stratum_of(r, cuts)
    todo = [k for k in sorted(by_shard) if not (SCAN / f"{k[0]}_{k[1]}.done").exists()]
    if args.part:
        todo = MB.part_of(todo, args.part)
    log(f"scan {CELL} (freeze commit {commit[:10]}, threshold {T}): {len(todo)} shards to do")
    c = MB.GS.TARGETS_HS["quad"]["B3"]
    cp = NP.OCRCipher(c)
    for (coll, stem), books in prefetched(todo, {k: set(v) for k, v in by_shard.items()}):
        if stop():
            log("scan: STOP")
            return 3
        t0 = time.time()
        want = by_shard[(coll, stem)]
        recs, ok = [], []
        for meta, W in books:
            rec = {"key": MB.book_key(meta), "id": meta["id"], "title": meta["title"][:140], "year": meta["year"], "stratum": want[meta["row"]]}
            if isinstance(W, Exception):
                rec.update(status="error", error=repr(W)[:300])
            elif len(W) < max(MIN_WORDS, int(c.max()) + 500):
                rec.update(status="too_short", n_words_hs=int(len(W)))
            else:
                rec["n_words_hs"] = int(len(W))
                ok.append((rec, W))
            recs.append(rec)
        res = G.scan_texts_gpu([W for _, W in ok], cp, stride=STRIDE)
        for (rec, W), r in zip(ok, res):
            order = np.argsort(r["rz"])[::-1]
            keep = [int(j) for j in order[:3]] + [int(j) for j in order[3:] if r["rz"][j] >= 4.0]
            top = []
            for j in keep:
                dec = NP.decode_profile(W, cp, int(r["starts"][j]), r["profs"][j])
                top.append({"rz": round(float(r["rz"][j]), 3), "z_ref": round(float(r["z_ref"][j]), 3), "z_const": round(float(r["z_const"][j]), 3),
                            "start": int(r["implied"][j]) + 1, "window_start": int(r["starts"][j]) + 1, "slips": float(r["out"][j, 1]),
                            "decode": "".join(chr(97 + int(x)) if x >= 0 else "?" for x in dec)[:160]})
            rec.update(status="ok", n_cand=int(len(r["rz"])), rz_max=top[0]["rz"], hit=bool(top[0]["rz"] >= T), top=top[:12])
        tmp = SCAN / f"{coll}_{stem}.jsonl.tmp"
        with open(tmp, "w") as fh:
            for r_ in recs:
                fh.write(json.dumps(r_, default=float) + "\n")
        os.replace(tmp, SCAN / f"{coll}_{stem}.jsonl")
        (SCAN / f"{coll}_{stem}.done").write_text(MB.now())
        log(f"scan {coll} {stem}: {len(recs)} books, {sum(x.get('n_cand', 0) for x in recs):,} windows, "
            f"{sum(1 for x in recs if x.get('hit'))} at or above the threshold, {time.time() - t0:.0f} s")
    return 0


def scan_summary():
    recs = [r for f in sorted(SCAN.glob("*.jsonl")) if (SCAN / (f.stem + ".done")).exists() for r in MB.jsonl(f)]
    ok = [r for r in recs if r.get("status") == "ok"]
    best = sorted(ok, key=lambda r: -r["rz_max"])[:10]
    return {"shards_done": len(list(SCAN.glob("*.done"))), "books_ok": len(ok), "books_too_short": sum(r.get("status") == "too_short" for r in recs),
            "books_error": sum(r.get("status") == "error" for r in recs), "words": int(sum(r["n_words_hs"] for r in ok)),
            "windows": int(sum(r["n_cand"] for r in ok)), "hits": [r for r in ok if r["hit"]],
            "best": [{"rz": r["rz_max"], "z_ref": r["top"][0]["z_ref"], "id": r["id"], "key": r["key"], "title": r["title"][:80], "year": r["year"],
                      "stratum": r["stratum"], "decode": r["top"][0]["decode"][:60]} for r in best]}


def cmd_report(args):
    fz = MB.jload(FROZEN)
    sm = scan_summary()
    out = {"frozen": fz, "scan": {k: v for k, v in sm.items() if k != "hits"}, "candidates": [
        {"key": r["key"], "id": r["id"], "title": r["title"], "year": r["year"], "rz_max": r["rz_max"], "top": r["top"][:3]} for r in sm["hits"]]}
    MB.jdump(out, ROOT / "results/stride60.json", indent=1)
    print(json.dumps(out["scan"], indent=1, default=float)[:3000])
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["null", "controls", "freeze", "scan", "report"])
    ap.add_argument("--part", default=None)
    a = ap.parse_args(argv)
    sys.exit({"null": cmd_null, "controls": cmd_controls, "freeze": cmd_freeze, "scan": cmd_scan, "report": cmd_report}[a.cmd](a) or 0)


if __name__ == "__main__":
    main()
