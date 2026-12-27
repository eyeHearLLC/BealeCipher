"""M8.50 (H268): power to claim next to power to flag, for planted true keys.

A planted key that the pipeline flags (scan z >= 7.0, or the refinement gain at a top-3 start) is not yet a
claim: acceptance rule A2 (held-out halves, both directions, z >= 3.0) must also pass. The stored planted-key
trials (results/edition_drift.md, results/drift_refine.md) stop at the flag. This module re-runs those trials at
their stored seeds, adds the A2 check to every flagged cell, and reports both rates with intervals.

    NUMBA_NUM_THREADS=2 .venv/bin/python -I -m beale.m850_power_to_claim freeze      # frozen.json (before anything is computed)
    NUMBA_NUM_THREADS=2 .venv/bin/python -I -m beale.m850_power_to_claim edition     # 1,512 edition-drift units, A2 on flagged cells
    NUMBA_NUM_THREADS=2 .venv/bin/python -I -m beale.m850_power_to_claim synth       # drift_refine's synthetic trials (cal_synth, seed 2026)
    NUMBA_NUM_THREADS=2 .venv/bin/python -I -m beale.m850_power_to_claim blind       # A2 values stored in the blind challenge
    NUMBA_NUM_THREADS=2 .venv/bin/python -I -m beale.m850_power_to_claim report      # results/power_to_claim.json + tables

Resumable (one JSON line per unit or trial). `touch data/derived/power_to_claim/STOP` stops after the current unit.
Nothing here scores B1, B1 part 2 or B3: only their number distributions are used as weights for synthetic ciphers,
as in the two modules it re-runs. Shared modules are imported, never edited. Writes only data/derived/power_to_claim/
and results/power_to_claim.{md,json}.
"""
import argparse
import json
import math
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

OUT = Path(os.environ.get("M850_OUT", ROOT / "data/derived/power_to_claim"))
FROZEN = OUT / "frozen.json"
ED_F = OUT / "edition_units.jsonl"
SY_F = OUT / "synth_trials.jsonl"
BL_F = OUT / "blind_a2.json"
RES_JSON = ROOT / "results/power_to_claim.json"

A2_MIN = 3.0           # acceptance rule A2
IOC_MAX = 0.12         # acceptance rule A4, decode tag (the blind challenge's claim rule used it too)
Z_HIT = 7.0
TOP = 3
A2_SHUFFLES = 400      # scan_triage.zshuf default
BOOT_B = 10_000
BOOT_SEED = 20261206
WILSON_Z = 1.959964
ED_THR = {"B3": 3.71, "B1_part2": 3.59}          # edition_drift's frozen gain thresholds (every book's top 3)
TARGETS = ("B3", "B1_part2")
CELLS = [(copy, pt, slip) for copy in ("same", "period") for pt in ("prose", "names") for slip in ("0", "doi")]
CELL_KEYS = ["/".join(c) for c in CELLS]
THIN_PAIRS = 10


def now():
    return datetime.now().isoformat(timespec="seconds")


# ------------------------------------------------------------------------------------------------ statistics
def wilson(k, n, z=WILSON_Z):
    """Wilson score interval, no continuity correction."""
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def prop(k, n):
    return {"k": int(k), "n": int(n), "p": (round(k / n, 4) if n else None), "wilson": wilson(k, n)}


def _a2_pass(a2):
    return bool(a2) and all(x["z_heldout"] is not None and np.isfinite(x["z_heldout"]) and x["z_heldout"] >= A2_MIN for x in a2)


def _ioc(dec):
    dec = dec[(dec >= 0) & (dec < 26)]
    if len(dec) < 2:
        return None
    n = np.bincount(dec, minlength=26).astype(float)
    return float((n * (n - 1)).sum() / max(1.0, len(dec) * (len(dec) - 1)))


def _a2_scan(W, c, seed):
    """A2 for a flag from the sliding scan: scan_triage.a2 (start fitted on one half over every start of the book)."""
    from beale.scan_triage import a2
    return a2(W, np.asarray(c, np.int64), np.random.default_rng(seed))


def _a2_refined(W, c, seed):
    """A2 for a flag from the refinement: blind_challenge.a2_refined (top-3 starts of the half refined, best
    penalized score; the other half decoded with that start and slip profile)."""
    from beale.blind_challenge import a2_refined
    return a2_refined(W, np.asarray(c, np.int64), seed=seed)


def stream_flags(r, thr):
    """Which routes flag this (cell, stream) result: scan z >= 7.0; refinement rank <= 3 and gain >= thr."""
    if not r or r.get("z") is None:
        return False, False
    return bool(r["z"] >= Z_HIT), bool(r["rank"] <= TOP and r["gain"] >= thr)


def cell_outcome(cell, thr, enc_conv=None):
    """From one stored cell {stream: result}: flagged, claimed (any flagged route on any stream passes A2),
    claimed with the decode tag, and the same on the encoder's own stream alone."""
    flagged = claimed = claimed_tag = False
    f_enc = c_enc = False
    per_stream = {}
    for s, r in cell.items():
        sf, rf = stream_flags(r, thr)
        if not (sf or rf):
            continue
        flagged = True
        ok = (sf and _a2_pass(r.get("a2_scan"))) or (rf and _a2_pass(r.get("a2_ref")))
        okt = (sf and _a2_pass(r.get("a2_scan")) and r.get("ioc_scan") is not None and r["ioc_scan"] <= IOC_MAX) or \
              (rf and _a2_pass(r.get("a2_ref")) and r.get("ioc_ref") is not None and r["ioc_ref"] <= IOC_MAX)
        claimed |= bool(ok)
        claimed_tag |= bool(okt)
        per_stream[s] = bool(ok)
        if s == enc_conv:
            f_enc, c_enc = True, bool(ok)
    return {"flagged": flagged, "claimed": claimed, "claimed_tag": claimed_tag, "flag_enc": f_enc, "claim_enc": c_enc,
            "stream_flagged": len(per_stream), "stream_pass": sum(per_stream.values()),
            "one_stream_only": len(per_stream) == 2 and sum(per_stream.values()) == 1}


# ------------------------------------------------------------------------------------------------ edition-drift arm
def _unit(P, tname, c_target, unit, letters_of, n_pairs, seed, stored=None):
    """edition_drift.run_unit, line for line (same random-number use), with the key kept and A2 run on every flagged
    (cell, stream). `stored` is the original trial line, used to confirm the regeneration."""
    from beale.b3_fabrication_model import names_list
    from beale.drift_refine import (DEFAULTS, DOI_SLIP_RATE, Cipher, decode, encode, number_weights, refine_batch,
                                    slipped_numbering, text_stats)
    from beale.edition_drift import CELLS as ED_CELLS
    from beale.edition_drift import TARGETS as ED_TARGETS
    assert ED_CELLS == CELLS and tuple(ED_TARGETS) == TARGETS
    ti = TARGETS.index(tname)
    rng = np.random.default_rng([seed, P.index, ti, unit])
    lab = "hs" if (P.index + unit) % 2 else "h1"
    n, nmax = len(c_target), int(c_target.max())
    wts = number_weights(c_target, nmax)
    num = {"0": slipped_numbering(nmax, 0.0, rng), "doi": slipped_numbering(nmax, DOI_SLIP_RATE, rng)}
    span = max(int(v[1].max()) for v in num.values()) + 1
    ma, (b0, b1) = P.ma[lab], P.body[lab]
    Wb = P.Wb[lab]
    Wa = P.Wa[lab]
    cand = np.arange(b0, max(b0, b1 - span - 100))
    cand = cand[(ma[cand] >= 0) & (ma[cand] + span + 100 < len(Wb))]
    if not len(cand):
        return {"pair": P.index, "target": tname, "unit": unit, "skipped": "no room for the key span"}
    p0 = int(rng.choice(cand))
    j0 = int(ma[p0])
    q = int(rng.integers(0, n_pairs - 1))
    q += q >= P.index
    L = letters_of(q)
    a = int(rng.integers(0, len(L) - n))
    plain = {"prose": L[a:a + n], "names": names_list(rng, n).astype(np.int64)}
    rec = {"pair": P.index, "doc": P.p["period"]["doc"], "stratum": P.p["stratum"], "period_bin": P.p["period_bin"],
           "target": tname, "unit": unit, "enc_conv": lab, "cells": {}}
    w = DEFAULTS["window"]
    thr = ED_THR[tname]
    same_streams = len(P.Wb["h1"]) == len(P.Wb["hs"])
    mismatches = []
    for ci, (copy, pt, slip) in enumerate(CELLS):
        crng = np.random.default_rng([seed, P.index, ti, unit, ci + 1])
        nums, words, _ = num[slip]
        key = Wb[j0:] if copy == "same" else Wa[p0:]
        cs = encode(plain[pt], key, nums, words, wts, crng)
        cp = Cipher(cs)
        res = {}
        for si, slab in enumerate((lab, "hs" if lab == "h1" else "h1")):
            W = P.Wb[slab]
            if slab != lab and same_streams:
                res[slab] = dict(res[lab])
                continue
            true = P.convert(j0, lab, slab)
            sc, mu, sd = text_stats(W, cs)
            lo, hi = max(0, true - w), min(len(sc) - 1, true + w)
            if lo > hi:
                res[slab] = {"z": None, "rank": None, "gain": None}
                continue
            s0 = lo + int(np.argmax(sc[lo:hi + 1]))
            rank = int((sc > sc[s0]).sum()) + 1
            out, profs = refine_batch(W, cp, [s0], pen=DEFAULTS["pen"])
            o = out[0]
            zf = lambda v: (v / cp.nq - mu) / (sd + 1e-12)  # noqa: E731
            zr, zc, z0 = zf(o[0] - DEFAULTS["pen"] * o[1]), zf(o[5]), zf(o[3])
            r = {"z": round(float(z0), 3), "rank": rank, "gain": round(float(zr - zc), 3)}
            sf, rf = stream_flags(r, thr)
            if sf or rf:
                W64 = np.ascontiguousarray(W, np.int64)
                sd_ = [seed, P.index, ti, unit, ci, si]
                if sf:
                    idx = s0 + cs - 1
                    r["ioc_scan"] = _ioc(W64[idx[(idx >= 0) & (idx < len(W64))]])
                    r["a2_scan"] = _a2_scan(W64, cs, sd_ + [0])
                if rf:
                    ds = decode(W64, cp, s0, profs[0])
                    r["ioc_ref"] = _ioc(np.array([ord(x) - 97 for x in ds if "a" <= x <= "z"], np.int64))
                    r["a2_ref"] = _a2_refined(W64, cs, sd_ + [1])
            res[slab] = r
        rec["cells"][CELL_KEYS[ci]] = res
        if stored is not None:
            sc_ = stored["cells"][CELL_KEYS[ci]]
            for s in ("h1", "hs"):
                a_, b_ = res[s], sc_[s]
                if (a_.get("z"), a_.get("rank"), a_.get("gain")) != (b_.get("z"), b_.get("rank"), b_.get("gain")):
                    mismatches.append(f"{CELL_KEYS[ci]}/{s}")
    rec["matches_stored"] = (not mismatches) if stored is not None else None
    rec["mismatch_cells"] = mismatches
    return rec


def _stored_trials():
    d = ROOT / "data/derived/edition_drift/power"
    rows = {}
    for f in sorted(d.glob("trials_*.jsonl")):
        for ln in open(f):
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if "cells" in r:
                rows[(r["pair"], r["target"], r["unit"])] = r
    return rows


def _read_jsonl(p):
    out = []
    if Path(p).exists():
        for ln in open(p):
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def cmd_edition(args):
    assert FROZEN.exists(), "freeze first"
    from beale import edition_drift as E
    from beale.ngram import to_idx
    OUT.mkdir(parents=True, exist_ok=True)
    des = json.loads(E.DESIGN_F.read_text())
    pairs = E.load_pairs()
    assert [p["period"]["doc"] for p in pairs] == [x["doc"] for x in des["pairs"]]
    seed = des["trial_unit"]["seed"]
    stored = _stored_trials()
    f = Path(args.out) if args.out else ED_F
    done = {(r["pair"], r["target"], r["unit"]) for r in _read_jsonl(f)}
    T = E._targets()
    lcache = {}

    def letters_of(q):
        if q not in lcache:
            if len(lcache) > 40:
                lcache.clear()
            lcache[q] = to_idx((ROOT / pairs[q]["cached_text"]["gutenberg"]).read_text(encoding="utf-8"))
        return lcache[q]

    t0, nrun = time.time(), 0
    for idx, p in enumerate(pairs):
        units = range(E.EXTRA_UNITS if p["period_bin"] == E.EXTRA_BIN and p["stratum"] == "keyed" else E.UNITS_PER_PAIR)
        if all((idx, t, u) in done for t in TARGETS for u in units):
            continue
        if args.pairs and idx not in args.pairs:
            continue
        P = E.PairData(p, idx)
        for t in TARGETS:
            for u in units:
                if (idx, t, u) in done:
                    continue
                if (OUT / "STOP").exists():
                    print("STOP file: stopping", flush=True)
                    return
                if args.max_units and nrun >= args.max_units:
                    return
                t1 = time.time()
                rec = _unit(P, t, T[t], u, letters_of, len(pairs), seed, stored.get((idx, t, u)))
                rec["secs"] = round(time.time() - t1, 1)
                with open(f, "a") as fh:
                    fh.write(json.dumps(rec) + "\n")
                nrun += 1
                o = {k: cell_outcome(v, ED_THR[t], rec["enc_conv"]) for k, v in rec.get("cells", {}).items()}
                print(f"{now()} pair {idx} {t} u{u} {rec['secs']} s match {rec.get('matches_stored')} "
                      f"flag {sum(x['flagged'] for x in o.values())} claim {sum(x['claimed'] for x in o.values())}", flush=True)
    print(f"{now()} edition arm done in {time.time() - t0:.0f} s", flush=True)


# ------------------------------------------------------------------------------------------------ drift_refine arm
def cmd_synth(args):
    """drift_refine.cal_synth, line for line (seed 2026, 60 trials per case, 60 HF hosts), with the key kept and A2
    run on every flagged trial. The random stream of the generator is untouched by A2 (separate generators)."""
    assert FROZEN.exists(), "freeze first"
    from beale import drift_refine as D
    from beale.drift_refine import (DEFAULTS, DOI_SLIP_RATE, Cipher, decode, encode, hyphen_map, number_weights,
                                    refine_batch, slipped_numbering, text_stats, word_initials)
    OUT.mkdir(parents=True, exist_ok=True)
    cal = json.loads(D.CAL_PATH.read_text())
    syn = cal["synthetic"]
    n_trials, seed = int(syn["n_trials"]), 2026
    T = D.targets()
    rng = np.random.default_rng(seed)
    hosts = D._hosts(60)
    assert len(hosts) == syn["n_hosts"], (len(hosts), syn["n_hosts"])
    cache = {}

    def get(i):
        if i not in cache:
            cache[i] = (word_initials(hosts[i][1]), D._letters(hosts[i][1]))
        return cache[i]

    f = Path(args.out) if args.out else SY_F
    stored = {(r["target"], r["case"], r["trial"]): r for r in _read_jsonl(f)}
    rates = (0.0, 0.03, DOI_SLIP_RATE, 0.09, 0.12, 0.18)
    t0 = time.time()
    for t in D.TARGET_NAMES:
        c = T[t]
        n, nmax = len(c), int(c.max())
        wts = number_weights(c, nmax)
        tu = syn["by_target"][t]["thresholds_used"]
        cut = syn["by_target"][t]["shortlist_cut_z"]
        for rate, hmis in [(r, False) for r in rates] + [(DOI_SLIP_RATE, True)]:
            case = f"{rate:.3f}" + ("_hyphen_mismatch" if hmis else "")
            for trial in range(n_trials):
                while True:
                    ih, ip = rng.choice(len(hosts), 2, replace=False)
                    W, _ = get(ih)
                    if len(W) >= nmax + 5000:
                        break
                P_ = get(ip)[1]
                a = int(rng.integers(0, len(P_) - n))
                pl = P_[a:a + n]
                nums, words, ev = slipped_numbering(nmax, rate, rng)
                p0 = int(rng.integers(0, len(W) - words.max() - 100))
                if hmis:
                    Wh = word_initials(hosts[ih][1], split_hyphens=True)
                    hm = hyphen_map(hosts[ih][1])
                    cs = encode(pl, Wh[hm[p0]:], nums, words, wts, rng)
                else:
                    cs = encode(pl, W[p0:], nums, words, wts, rng)
                cp = Cipher(cs)
                sc, mu, sd = text_stats(W, cs)
                w = DEFAULTS["window"]
                lo = max(0, p0 - w)
                s0 = lo + int(np.argmax(sc[lo:p0 + w + 1]))
                rank = int((sc > sc[s0]).sum()) + 1
                out, profs = refine_batch(W, cp, [s0], pen=DEFAULTS["pen"])
                o = out[0]
                zf = lambda v: (v / cp.nq - mu) / sd  # noqa: E731
                zr, zc, z0 = zf(o[0] - DEFAULTS["pen"] * o[1]), zf(o[5]), zf(o[3])
                key = (t, case, trial)
                base = {"target": t, "case": case, "trial": trial, "z0": float(z0), "rank": rank, "gain": float(zr - zc),
                        "z_ref": float(zr), "n_words_host": int(len(W))}
                hit = z0 >= Z_HIT
                ref180 = rank <= TOP and (zr - zc) >= tu["K180000_a0.01"]
                ref300 = rank <= TOP and (zr - zc) >= tu["K300_a0.01"]
                if key in stored:
                    r = stored[key]
                    if abs(r["z0"] - base["z0"]) > 1e-9 or abs(r["gain"] - base["gain"]) > 1e-9:
                        sys.exit(f"stored trial {key} differs from the regenerated one: generator out of step")
                    continue
                W64 = np.ascontiguousarray(W, np.int64)
                sd_ = [seed, TARGETS.index(t), trial, int(round(rate * 1000)), int(hmis)]
                if hit:
                    idx = s0 + cs - 1
                    base["ioc_scan"] = _ioc(W64[idx[(idx >= 0) & (idx < len(W64))]])
                    base["a2_scan"] = _a2_scan(W64, cs, sd_ + [0])
                if ref300 or ref180:
                    ds = decode(W64, cp, s0, profs[0])
                    base["ioc_ref"] = _ioc(np.array([ord(x) - 97 for x in ds if "a" <= x <= "z"], np.int64))
                    base["a2_ref"] = _a2_refined(W64, cs, sd_ + [1])
                base.update({"hit": bool(hit), "ref180": bool(ref180), "ref300": bool(ref300),
                             "z0_ge_cut": bool(z0 >= cut)})
                with open(f, "a") as fh:
                    fh.write(json.dumps(base) + "\n")
                if (OUT / "STOP").exists():
                    print("STOP file: stopping", flush=True)
                    return
            print(f"{now()} {t} {case} done ({time.time() - t0:.0f} s)", flush=True)
    print(f"{now()} synth arm done in {time.time() - t0:.0f} s", flush=True)


# ------------------------------------------------------------------------------------------------ blind challenge (stored)
def cmd_blind(args):
    BC = ROOT / "data/derived/blind_challenge"
    score = json.loads((BC / "score.json").read_text())
    rep = json.loads((BC / "blue_report.json").read_text())
    rows = []
    for ch, s in sorted(score.items()):
        if not s.get("keyed"):
            continue
        gid = int(s["answer"]["gutenberg_id"])
        fl = [f for f in rep["challenges"][ch]["flags"] if int(f["id"]) == gid]
        rows.append({"challenge": ch, "tier": s["tier"], "shape": s["shape"], "slip_rate": s["answer"]["slip_rate"],
                     "plaintext": s["answer"]["plaintext_kind"], "numbered_on": s["answer"]["numbered_on"][:40],
                     "flagged": bool(fl),
                     "flags_on_true_book": [{"route": f["route"], "stream": f["stream"], "z": f.get("z"), "gain": f.get("gain"),
                                             "decode_ioc": f.get("decode_ioc"), "tag_ok": f.get("tag_ok"),
                                             "a2": [x["z_heldout"] for x in (f.get("a2") or [])], "a2_pass": f.get("a2_pass")}
                                            for f in fl],
                     "claimed_on_true_book": any(f["tag_ok"] and f["a2_pass"] for f in fl)})
    OUT.mkdir(parents=True, exist_ok=True)
    BL_F.write_text(json.dumps(rows, indent=1))
    for r in rows:
        print(r["challenge"], r["tier"], r["shape"], "flagged", r["flagged"], "claimed", r["claimed_on_true_book"],
              [(x["route"], x["stream"], x["a2"], x["a2_pass"]) for x in r["flags_on_true_book"]])


# ------------------------------------------------------------------------------------------------ report
def _units():
    rows = {}
    for r in _read_jsonl(ED_F):
        if "cells" in r:
            rows[(r["pair"], r["target"], r["unit"])] = r
    return list(rows.values())


def _group_rows(rows, t, group, base_units=4):
    R = [r for r in rows if r["target"] == t]
    if group == "keyed":
        return [r for r in R if r["stratum"] == "keyed" and r["unit"] < base_units]
    if group == "ocr":
        return [r for r in R if r["stratum"] == "ocr" and r["unit"] < base_units]
    if group == "keyed_to1799":
        return [r for r in R if r["stratum"] == "keyed" and r["period_bin"] in ("1640-1749", "1750-1799")]
    return [r for r in R if r["stratum"] == "keyed" and r["period_bin"] == group.replace("keyed_", "")]


GROUPS = ["keyed", "ocr", "keyed_1640-1749", "keyed_1750-1799", "keyed_to1799", "keyed_1800-1849", "keyed_1850-1885"]


def _outcomes(R, t):
    return [{k: cell_outcome(r["cells"][k], ED_THR[t], r["enc_conv"]) for k in CELL_KEYS} for r in R]


def _boot(R, outs, ck, rng):
    """Pair-clustered bootstrap (resample pairs with their units) of the flag rate, claim rate and A2 miss rate."""
    pairs = sorted({r["pair"] for r in R})
    pi = {p: i for i, p in enumerate(pairs)}
    n = np.zeros(len(pairs))
    fl = np.zeros(len(pairs))
    cl = np.zeros(len(pairs))
    for r, o in zip(R, outs):
        i = pi[r["pair"]]
        n[i] += 1
        fl[i] += o[ck]["flagged"]
        cl[i] += o[ck]["claimed"]
    idx = rng.integers(0, len(pairs), (BOOT_B, len(pairs)))
    N, F, C = n[idx].sum(1), fl[idx].sum(1), cl[idx].sum(1)
    pf, pc = F / N, C / N
    miss = np.where(F > 0, 1 - C / np.maximum(F, 1), np.nan)
    q = lambda x: [round(float(np.nanquantile(x, 0.025)), 4), round(float(np.nanquantile(x, 0.975)), 4)]  # noqa: E731
    return {"flag": q(pf), "claim": q(pc), "miss": q(miss)}


def edition_tables():
    rows = _units()
    res = {"n_units_read": len(rows), "reproduction": {}, "targets": {}}
    stored = _stored_trials()
    ok = [r.get("matches_stored") for r in rows]
    res["reproduction"] = {"units": len(rows), "z_rank_gain_identical_to_stored": int(sum(1 for x in ok if x)),
                           "differing": [(r["pair"], r["target"], r["unit"], r["mismatch_cells"]) for r in rows if r.get("matches_stored") is False][:50],
                           "stored_units": len(stored)}
    from beale.edition_drift import detected as ed_detected
    n_cells = n_same = 0
    for r in rows:
        st = stored.get((r["pair"], r["target"], r["unit"]))
        if st is None:
            continue
        for k in CELL_KEYS:
            n_cells += 1
            n_same += int(cell_outcome(r["cells"][k], ED_THR[r["target"]])["flagged"] == ed_detected(st["cells"][k], r["target"]))
    res["reproduction"]["cells_whose_flag_equals_edition_drift_detected"] = [n_same, n_cells]
    rng = np.random.default_rng(BOOT_SEED)
    for t in TARGETS:
        res["targets"][t] = {}
        for g in GROUPS:
            R = _group_rows(rows, t, g)
            if not R:
                continue
            outs = _outcomes(R, t)
            npairs = len({r["pair"] for r in R})
            cells = {}
            for ck in CELL_KEYS:
                n = len(R)
                kf = sum(o[ck]["flagged"] for o in outs)
                kc = sum(o[ck]["claimed"] for o in outs)
                kct = sum(o[ck]["claimed_tag"] for o in outs)
                kfe = sum(o[ck]["flag_enc"] for o in outs)
                kce = sum(o[ck]["claim_enc"] for o in outs)
                sflag = sum(o[ck]["stream_flagged"] for o in outs)
                spass = sum(o[ck]["stream_pass"] for o in outs)
                one = sum(o[ck]["one_stream_only"] for o in outs)
                cells[ck] = {"flag": prop(kf, n), "claim": prop(kc, n), "claim_with_tag": prop(kct, n),
                             "a2_miss": prop(kf - kc, kf), "a2_miss_enc_stream": prop(kfe - kce, kfe),
                             "a2_miss_per_flagged_stream": prop(sflag - spass, sflag),
                             "flagged_both_streams_one_passes": int(one),
                             "boot": _boot(R, outs, ck, rng) if npairs >= 2 else None}
            res["targets"][t][g] = {"n_units": len(R), "n_pairs": npairs, "thin": npairs < THIN_PAIRS, "cells": cells}
    return res


def synth_tables():
    from beale import drift_refine as D
    cal = json.loads(D.CAL_PATH.read_text())["synthetic"]
    rows = _read_jsonl(SY_F)
    out = {"n_trials_read": len(rows), "reproduction": {}, "targets": {}}
    mism = []
    for t in TARGETS:
        out["targets"][t] = {}
        cases = sorted({r["case"] for r in rows if r["target"] == t})
        for case in cases:
            R = [r for r in rows if r["target"] == t and r["case"] == case]
            n = len(R)
            st = cal["by_target"][t]["rates"][case]
            z0 = np.array([r["z0"] for r in R])
            g = np.array([r["gain"] for r in R])
            re = {"power_all_books_top3_K180k": float(np.mean([r["hit"] or r["ref180"] for r in R])),
                  "power_shortlist_K300": float(np.mean([r["hit"] or (r["ref300"] and r["z0_ge_cut"]) for r in R])),
                  "power_scan_alone": float(np.mean([r["hit"] for r in R])),
                  "gain_median": float(np.median(g)), "z_raw_median": float(np.median(z0))}
            for k, v in re.items():
                if n == 60 and abs(v - st[k]) > 1e-9:
                    mism.append((t, case, k, v, st[k]))

            def agg(flag_fn):
                kf = kc = kct = 0
                for r in R:
                    sf = bool(r.get("hit"))
                    rf = flag_fn(r)
                    if not (sf or rf):
                        continue
                    kf += 1
                    okc = (sf and _a2_pass(r.get("a2_scan"))) or (rf and _a2_pass(r.get("a2_ref")))
                    okt = (sf and _a2_pass(r.get("a2_scan")) and (r.get("ioc_scan") or 9) <= IOC_MAX) or \
                          (rf and _a2_pass(r.get("a2_ref")) and (r.get("ioc_ref") or 9) <= IOC_MAX)
                    kc += bool(okc)
                    kct += bool(okt)
                return {"flag": prop(kf, n), "claim": prop(kc, n), "claim_with_tag": prop(kct, n), "a2_miss": prop(kf - kc, kf)}
            out["targets"][t][case] = {"n": n, "reproduced_from_stored": re, "stored": {k: st[k] for k in re},
                                       "all_books_top3_K180k": agg(lambda r: bool(r.get("ref180"))),
                                       "shortlist_K300": agg(lambda r: bool(r.get("ref300") and r.get("z0_ge_cut")))}
    out["reproduction"] = {"mismatches": mism, "all_match": not mism and len(rows) == 840}
    return out


def band(p):
    return "closed" if p >= 0.80 else ("evidence against" if p >= 0.50 else "too weak to decide")


def band_moves(res):
    """Decision rule of the freeze: a cell moves when the band of power to claim (point estimate) is lower than the band of power to
    flag; it could move when the lower Wilson bound of power to claim is below a band edge that the flag's point estimate clears."""
    rows = []

    def one(label, flag, claim):
        bf, bc = band(flag["p"]), band(claim["p"])
        lo = claim["wilson"][0]
        could = bool(bf == bc and ((flag["p"] >= 0.80 and lo < 0.80) or (0.50 <= flag["p"] < 0.80 and lo < 0.50)))
        rows.append({"cell": label, "flag": flag["p"], "claim": claim["p"], "band_flag": bf, "band_claim": bc,
                     "moves": bf != bc, "could_move": could})
    for t in TARGETS:
        for ck in CELL_KEYS:
            c = res["edition_drift"]["targets"][t]["keyed"]["cells"][ck]
            one(f"edition drift, {t}, keyed pooled, {ck}", c["flag"], c["claim"])
        for case, v in res["drift_refine_synthetic"]["targets"][t].items():
            one(f"drift_refine synthetic, {t}, slip {case}, every book's top 3", v["all_books_top3_K180k"]["flag"], v["all_books_top3_K180k"]["claim"])
            one(f"drift_refine synthetic, {t}, slip {case}, K = 300 shortlist", v["shortlist_K300"]["flag"], v["shortlist_K300"]["claim"])
    return rows


def cmd_report(args):
    res = {"module": "beale/m850_power_to_claim.py", "written": now(), "frozen": json.loads(FROZEN.read_text())["frozen_at"],
           "edition_drift": edition_tables(), "drift_refine_synthetic": synth_tables()}
    res["band_moves"] = band_moves(res)
    if BL_F.exists():
        res["blind_challenge"] = json.loads(BL_F.read_text())
    RES_JSON.write_text(json.dumps(res, indent=1))
    print("wrote", RES_JSON)


# ------------------------------------------------------------------------------------------------ markdown tables (formatting only)
def _f(x):
    return "-" if x is None else f"{x:.2f}"


def _pi(d):
    return f"{_f(d['p'])} ({_f(d['wilson'][0])}-{_f(d['wilson'][1])})" if d["n"] else "-"


def _pk(d):
    return f"{d['k']}/{d['n']} = {_f(d['p'])} ({_f(d['wilson'][0])}-{_f(d['wilson'][1])})" if d["n"] else "0/0"


def cmd_md(args):
    res = json.loads(RES_JSON.read_text())
    L = []
    names = {"same": "same Gutenberg copy", "period": "period edition", "prose": "prose", "names": "name list", "0": "0", "doi": "0.062"}
    for t in TARGETS:
        g = res["edition_drift"]["targets"][t]["keyed"]
        L += [f"### {t}, keyed pairs pooled ({g['n_units']} units per cell, {g['n_pairs']} pairs)", "",
              "| Key numbered on | Plaintext | Slips | Power to flag (Wilson) | Power to claim (Wilson) | Claim, clustered bootstrap | A2 miss, k/flagged (Wilson) | Miss, clustered bootstrap |",
              "|---|---|---|---|---|---|---|---|"]
        for ck in CELL_KEYS:
            c = g["cells"][ck]
            cp, pt, sl = ck.split("/")
            b = c["boot"]
            L.append(f"| {names[cp]} | {names[pt]} | {names[sl]} | {_pi(c['flag'])} | **{_pi(c['claim'])}** | {_f(b['claim'][0])}-{_f(b['claim'][1])} | "
                     f"{_pk(c['a2_miss'])} | {_f(b['miss'][0])}-{_f(b['miss'][1])} |")
        L.append("")
        L += [f"Secondary, {t} keyed pooled: claim with the decode tag; the encoder's own stream alone; stream-level A2 miss.", "",
              "| Cell | Flag | Claim | Claim with tag | Flag, encoder stream only | A2 miss, encoder stream only | A2 miss per flagged stream | Flagged on both streams, one passes |",
              "|---|---|---|---|---|---|---|---|"]
        for ck in CELL_KEYS:
            c = g["cells"][ck]
            ne = c["a2_miss_enc_stream"]["n"]
            L.append(f"| {ck} | {_f(c['flag']['p'])} | {_f(c['claim']['p'])} | {_f(c['claim_with_tag']['p'])} | {ne}/{c['flag']['n']} | "
                     f"{c['a2_miss_enc_stream']['k']}/{ne} | {c['a2_miss_per_flagged_stream']['k']}/{c['a2_miss_per_flagged_stream']['n']} | {c['flagged_both_streams_one_passes']} |")
        L.append("")
    L += ["### By imprint period of the period edition (period edition, flag / claim / A2 miss; units, pairs)", ""]
    for t in TARGETS:
        for ck in ("period/names/doi", "period/prose/doi", "period/names/0", "period/prose/0"):
            L += [f"**{t}, {ck}**", "", "| Group | Units | Pairs | Flag | Claim | A2 miss (k/flagged) | Claim, clustered bootstrap |", "|---|---|---|---|---|---|---|"]
            for gk, g in res["edition_drift"]["targets"][t].items():
                c = g["cells"][ck]
                b = c["boot"]
                L.append(f"| {gk}{' (too thin)' if g['thin'] else ''} | {g['n_units']} | {g['n_pairs']} | {_pi(c['flag'])} | {_pi(c['claim'])} | "
                         f"{c['a2_miss']['k']}/{c['a2_miss']['n']} | {_f(b['claim'][0]) + '-' + _f(b['claim'][1]) if b else '-'} |")
            L.append("")
    L += ["### Every cell by group (flag / claim)", ""]
    for t in TARGETS:
        gk = list(res["edition_drift"]["targets"][t])
        L += [f"**{t}**", "", "| Cell | " + " | ".join(gk) + " |", "|---|" + "---|" * len(gk)]
        for ck in CELL_KEYS:
            L.append(f"| {ck} | " + " | ".join(f"{_f(res['edition_drift']['targets'][t][g]['cells'][ck]['flag']['p'])} / {_f(res['edition_drift']['targets'][t][g]['cells'][ck]['claim']['p'])}" for g in gk) + " |")
        L.append("")
    sy = res["drift_refine_synthetic"]
    for t in TARGETS:
        L += [f"### Drift-refine synthetic keys, {t} (60 trials per case; one scanned stream)", "",
              "| Slip rate | Flag, every book's top 3 | Claim | A2 miss | Flag, K = 300 shortlist | Claim | A2 miss | Claim with tag (top 3) |", "|---|---|---|---|---|---|---|---|"]
        for case, v in sy["targets"][t].items():
            a, b = v["all_books_top3_K180k"], v["shortlist_K300"]
            L.append(f"| {case} | {_pi(a['flag'])} | **{_pi(a['claim'])}** | {_pk(a['a2_miss'])} | {_pi(b['flag'])} | {_pi(b['claim'])} | {_pk(b['a2_miss'])} | {_pi(a['claim_with_tag'])} |")
        L.append("")
    if "blind_challenge" in res:
        L += ["### Blind challenge: A2 on the keyed challenges (stored)", "", "| Challenge | Tier | Shape | Slips | Flagged | Flags on the true book: route, stream, A2 z (fit first / fit second), pass | Claimed |", "|---|---|---|---|---|---|---|"]
        for r in res["blind_challenge"]:
            fl = "; ".join(f"{x['route']} {x['stream']} {x['a2']} {'pass' if x['a2_pass'] else 'FAIL'}" for x in r["flags_on_true_book"]) or "none"
            L.append(f"| {r['challenge']} | {r['tier']} | {r['shape']} | {_f(r['slip_rate'])} | {r['flagged']} | {fl} | {r['claimed_on_true_book']} |")
        L.append("")
    (OUT / "tables.md").write_text("\n".join(L))
    print("wrote", OUT / "tables.md")


# ------------------------------------------------------------------------------------------------ freeze
def cmd_freeze(args):
    if FROZEN.exists() and not args.force:
        sys.exit(f"{FROZEN} exists; not overwritten")
    OUT.mkdir(parents=True, exist_ok=True)
    fz = {
        "frozen_at": now(), "workstream": "M8.50 (H268)",
        "question": "how often is a planted true key that the pipeline flags also claimed, i.e. does it pass acceptance rule A2?",
        "inputs": {
            "edition_drift_trials": "data/derived/edition_drift/power/trials_part{0,1}of2.jsonl: z, rank, gain per cell and hyphen stream only; "
                                    "no cipher numbers, no decodes. Regenerated at the stored seed 2026120501 with edition_drift's own run_unit logic "
                                    "(units 0-3 for every pair, units 0-11 for keyed 1800-1849 pairs).",
            "drift_refine_synthetic": "results/drift_refine_calibration.json 'synthetic': aggregates only (60 trials per case, seed 2026). "
                                      "Regenerated with cal_synth's loop (60 Hugging Face hosts + corpus hosts).",
            "blind_challenge": "data/derived/blind_challenge/blue_report.json and score.json: A2 values already stored for every flag; read, not rerun."},
        "regeneration_check": "every regenerated cell's (z, rank, gain) is compared with the stored value; the number of units that differ is reported; "
                              "the synthetic arm's regenerated power_all_books_top3_K180k, power_shortlist_K300, power_scan_alone, gain_median and "
                              "z_raw_median are compared with the stored calibration values",
        "flag_rule": {
            "scan_flag": f"z >= {Z_HIT} at the best raw start within +-12 words of the true start (edition arm: either hyphen stream; "
                         "synthetic arm: the one scanned stream)",
            "refine_flag": f"that start is among the book's top {TOP} raw starts AND refinement gain >= threshold",
            "edition_arm_thresholds": ED_THR,
            "synthetic_arm_thresholds": "the calibration's own: K = 180,000 (every book's top 3) as the primary flag, "
                                        "K = 300 shortlist as the secondary flag (thresholds and shortlist cut read from the stored calibration)"},
        "A2_as_applied": {
            "rule": "results/acceptance_rule.md A2: fix every free parameter on one half of the cipher, decode the other half unchanged, "
                    "quadgram z >= 3.0 against 400 shuffles of that decode, both directions",
            "halves": "first n//2 numbers and the remaining numbers (cipher order)",
            "scan_route": "beale.scan_triage.a2: the start is the best quadgram sliding score over every start of the stream, using the fit half only; "
                          "the other half is decoded at that start; held-out z = (q - mean of shuffles) / sd of 400 shuffles",
            "refine_route": "beale.blind_challenge.a2_refined: with the fit half only, slide over the stream, refine the top 3 starts "
                            "(drift_refine.refine_batch, pen 30), take the best penalized score; decode the other half with that start and "
                            "slip profile; same z",
            "pass": "both directions finite and z_heldout >= 3.0",
            "which_flags_get_A2": "every flagged (cell, hyphen stream, route). A flag from the scan route gets the scan A2; a flag from the refinement route "
                                  "gets the refined A2; a (cell, stream) flagged by both routes gets both. A2 does not use the flagged start: it "
                                  "re-fits the start from each half, as for a real hit.",
            "claimed": "a cell is claimed when it is flagged and at least one flagged (stream, route) passes A2 (the blind challenge's rule: a claim through "
                       "either hyphen stream counts). This is the primary 'power to claim'.",
            "secondary_variants": {
                "claim_with_tag": "claimed and the same route's decode passes the decode tag decode_ioc <= 0.12 (acceptance rule A4; the blind challenge's claim rule)",
                "encoder_stream_only": "flag and A2 on the encoder's own hyphen convention stream alone (a single-stream pipeline)",
                "per_flagged_stream": "share of flagged (cell, stream) pairs on which no flagged route passes A2 (the stream-level miss the audit saw once)"},
            "seeds": "A2's shuffle generators are seeded from [trial seed, pair, target, unit, cell, stream, route]; they do not touch the generators that make the trials"},
        "primary_statistics": {
            "power_to_flag": "flagged cells / trials (the edition_drift 'detected' rule, recomputed)",
            "power_to_claim": "claimed cells / trials",
            "a2_miss_rate": "(flagged - claimed) / flagged",
            "a2_cost": "power to flag - power to claim, in points, with the ratio claim / flag"},
        "cells": {"design": "2 x 2 x 2 per target (B3: 618 numbers; B1 part 2 = B1[206:], 314 numbers; key length 1312 is the cipher's range, not used here): "
                            "key numbered on same Gutenberg copy or period edition x prose or name list x Beale slips 0 or 0.062",
                  "groups": {"keyed": "keyed pairs pooled, units 0-3 (460 units per cell, as the published headline table)",
                             "ocr": "uncorrected-OCR pairs, units 0-3, reported apart",
                             "by_period": "keyed pairs by imprint period of the period edition: 1640-1749, 1750-1799, 1800-1849 (all 12 units per pair), 1850-1885, "
                                          "and 'to 1799' = the first two (all stored units); a stratum with fewer than 10 pairs is labeled too thin"},
                  "synthetic_arm": "per target, per case: slip rates 0, 0.03, 0.062, 0.09, 0.12, 0.18 and 0.062 with hyphen mismatch; 60 trials each"},
        "intervals": {"wilson": f"95% Wilson score interval, z = {WILSON_Z}, no continuity correction, on trials (the denominator is flagged cells for the A2 miss rate)",
                      "pair_clustered_bootstrap": f"edition arm only: resample pairs with their units, {BOOT_B} draws, seed {BOOT_SEED}, 2.5 and 97.5 percentiles of the "
                                                  "flag rate, claim rate and A2 miss rate (ratio of sums)"},
        "decision_rules": {
            "band": "acceptance_rule.md C: >= 0.80 closed, 0.50-0.80 evidence against, < 0.50 too weak to decide, applied to the point estimate of power to claim",
            "a_band_moves": "a closed key-search row moves when the power cell it rests on has a power-to-claim point estimate in a lower band than its power to flag "
                            "(the cell that corresponds to the row's own control: clean key on the scanned copy for the Gutenberg and letter-count rows, "
                            "Beale-slip cells for the rows that cite the slipped-key power). A row also goes on a 'could move' list when the lower Wilson bound "
                            "of power to claim falls below the threshold that the flag's point estimate clears. The report lists rows; it does not reband.",
            "A2_miss_is_material": "the A2 miss rate on true keys is called material when its point estimate is >= 0.10 or its upper Wilson bound >= 0.25",
            "thin_strata": "fewer than 10 pairs: labeled, shown, not used for a band statement",
            "nothing_tuned_after_looking": "the flag thresholds and the A2 rule are those of the stored reports; no threshold, window, seed or A2 setting is chosen after "
                                           "any result of this workstream is seen"},
        "budget": "one process, NUMBA_NUM_THREADS=2; if the regeneration were to need more than 2 h on one process the arm is reported as stored-data-only",
        "no_real_cipher_scored": True,
        "timing_smoke_test": "a handful of units were run into a scratch folder (M850_OUT) to time the code and catch errors before this freeze; "
                             "they are not in any reported number",
    }
    FROZEN.write_text(json.dumps(fz, indent=1))
    print("frozen", FROZEN)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("freeze", cmd_freeze), ("edition", cmd_edition), ("synth", cmd_synth), ("blind", cmd_blind), ("report", cmd_report), ("md", cmd_md)):
        p = sp.add_parser(name)
        p.add_argument("--force", action="store_true")
        p.add_argument("--out")
        p.add_argument("--max-units", type=int, default=0)
        p.add_argument("--pairs", type=int, nargs="*")
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
