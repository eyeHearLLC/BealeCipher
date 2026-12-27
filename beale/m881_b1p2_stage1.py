"""M8.81 (ledger H299): M8.62's OCR-robust statistic for B1 part 2 (B1[206:], 314 numbers, largest 2906),
with its two untried items: (a) the stage-1 Viterbi path as an initial profile of the refinement; (b) 64
stage-1 peaks per scan unit instead of 16.

Configurations (all four come out of one computation per unit, so they share units, null and controls):
  base16  M8.62 as frozen: 16 best stage-1 peaks, newspapers.ocr_refine_batch (its own chains)
  a16     16 peaks; each refined by M8.62's chains AND by one more ICM chain started from the stage-1 path
          (beale.m862_b1p2_ocr.trace_core traceback, offset per occupied number); the better penalized total wins
  b64     64 peaks, M8.62's chains
  ab64    64 peaks, both
The 16 best peaks are the first 16 of the 64 (same ordering), and the extra chain can only raise a candidate's
penalized total, so every candidate of base16 is computed exactly as in M8.62 (checked by `selftest`).

Family. Every configuration tried (4, base16 included because it is scored on the pilot) is counted: each
configuration's threshold is the GPD tail at alpha = 0.01 / 4 over its own K (units x peaks), so the four
thresholds together hold family-wise alpha 0.01. The configuration is chosen on pilot seeds only (rule written
to design_rule.json before the pilot runs; choice to design.json before the null and controls); the gate
(natural power >= 0.50, B1 part 2) is read on the chosen configuration only.

Same units, null and natural controls as M8.62: the null and natural-control generators below are copies of
M8.62's with the same seeds and the same order of random draws, so the units, shuffles and planted keys are
the same ones (selftest compares with M8.62's stored rows).

Stages: selftest, rule, pilot, design, null, natural, thresholds, freeze, scan (gate), report.
Run as  NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m881_b1p2_stage1.py <stage>   (-I: inputs are downloads).
Imports and never edits m862_b1p2_ocr, newspapers, drift_refine, m6_keysearch, newspapers_scan.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m862_b1p2_ocr as M  # noqa: E402
from beale import newspapers as NP  # noqa: E402
from beale.newspapers import _icm  # noqa: E402

DER = ROOT / "data/derived/b1p2_stage1"
RES_MD = ROOT / "results/b1p2_stage1.md"
RES_JSON = ROOT / "results/b1p2_stage1.json"
FROZEN = DER / "frozen.json"
LOG = DER / "run.log"
STOP = DER / "STOP"

TOPM = 64
CONFIGS = {"base16": (16, False), "a16": (16, True), "b64": (64, False), "ab64": (64, True)}
CONFIG_ORDER = ("base16", "a16", "b64", "ab64")      # also the tie order (cheaper first)
N_CONFIGS = len(CONFIGS)
ALPHA = 0.01
ALPHA_CFG = ALPHA / N_CONFIGS
GATE = 0.50
TR_R = 40                 # stage-1 traceback range (offsets +-40; the refinement's R is 60)
TARGET_NAMES = M.TARGET_NAMES
SEEDS_PILOT = {"null": 881001, "natural": 881002}
PILOT_NULL_UNITS = 500
PILOT_NATURAL = 200
DEC = 3


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    DER.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{now()} {msg}\n")
    print(msg, flush=True)


jdump, jl, jappend, wilson = M.jdump, M.jl, M.jappend, M.wilson


def stopped():
    return STOP.exists()


# ------------------------------------------------------------------------------------- the extra chain
@njit(parallel=True, cache=True)
def s1_chain_batch(W, c, starts, inits, p4, floor, bpos, bptr, bidx, nbk, cross, R, pen, pen_m, escale, max_iter, band):
    """ICM of newspapers' matcher (same objective and parameters) started from a given profile per start."""
    m = starts.shape[0]
    n = c.shape[0]
    out = np.empty((m, 3))
    profs = np.empty((m, nbk), np.int64)
    for k in prange(m):
        base = np.empty(n, np.int64)
        for i in range(n):
            base[i] = starts[k] + c[i] - 1
        prof = inits[k].copy()
        tot, cost, it = _icm(W, base, p4, floor, bpos, bptr, bidx, cross, R, pen, pen_m, escale, max_iter, band, prof)
        out[k, 0] = tot
        out[k, 1] = cost
        out[k, 2] = it
        profs[k] = prof
    return out, profs


def stage1_profile(W, cp, a0):
    """The stage-1 Viterbi path from start a0 (M8.62's trace_core), as one offset per occupied number of the
    refinement's blocks (block = 1: every distinct number), clipped to the refinement's range."""
    _, offs = M.trace_core(W, cp.cs, cp.cost, M.STEPS, M.LLR_F, M.OOR, int(a0), TR_R)
    vals = cp.ocr.ublocks + 1                            # the distinct numbers, ascending
    idx = np.searchsorted(cp.cs, vals, side="left")
    R = int(NP.DEFAULTS["R"])
    return np.clip(offs[idx], -R, R).astype(np.int64)


def unit_scan(W, cp, topm=TOPM):
    """Stage 1 (M8.62's ndp, peaks radius 12) then, for each of the `topm` peaks, M8.62's refinement and the
    stage-1-path chain. -> starts, z_orig, z_s1, profiles of both, z_v."""
    from beale.m6_keysearch import P4, slide_scores
    W = np.ascontiguousarray(W, np.int64)
    V = M.ndp(W, cp)
    if len(V) < 100:
        return None
    starts = np.ascontiguousarray(M.peak_starts(V, topm), np.int64)
    sc = slide_scores(W, cp.c, P4)
    mu, sd = float(sc.mean()), float(sc.std())
    out, profs = NP.ocr_refine_batch(W, cp.ocr, starts)
    _, _, z_o, _ = NP.stats_rows(out, cp.ocr.nq, mu, sd)
    inits = np.ascontiguousarray(np.stack([stage1_profile(W, cp, s) for s in starts]), np.int64)
    p = NP._p({})
    o = cp.ocr
    out1, profs1 = s1_chain_batch(W, o.c, starts, inits, NP.P4, NP.FLOOR, o.bpos, o.bptr, o.bidx, o.nbk, o.cross,
                                  int(p["R"]), float(p["pen"]), float(p["pen_marker"]), float(p["escale"]),
                                  int(p["max_iter"]), int(p["band"]))
    z_s1 = ((out1[:, 0] - out1[:, 1]) / o.nq - mu) / (sd + 1e-12)
    zv = (V[starts] - np.median(V)) / (np.median(np.abs(V - np.median(V))) * 1.4826 + 1e-9)
    return {"starts": starts, "z_o": z_o, "z_s1": z_s1, "profs": profs, "profs1": profs1, "z_v": zv, "N": len(V)}


def key_stats(W, cp, pl_sl, key_pos):
    """Per candidate (64, stage-1 order): z of M8.62's chains, z of the stage-1 chain, decode accuracy of each."""
    r = unit_scan(W, cp)
    if r is None:
        return None
    rows = []
    for i in range(len(r["starts"])):
        st = int(r["starts"][i])
        d0 = NP.decode_profile(W, cp.ocr, st, r["profs"][i])
        d1 = NP.decode_profile(W, cp.ocr, st, r["profs1"][i])
        rows.append([st, round(float(r["z_o"][i]), DEC), round(float((d0 == pl_sl).mean()), DEC),
                     round(float(r["z_s1"][i]), DEC), round(float((d1 == pl_sl).mean()), DEC)])
    return {"cand": rows, "key_pos": int(key_pos)}


# ------------------------------------------------------------------------------------- configurations
def cfg_cands(cand, cfg):
    """(z, acc) per candidate of a configuration from the stored 64-candidate rows."""
    k, use_s1 = CONFIGS[cfg]
    out = []
    for st, zo, ao, z1, a1 in cand[:k]:
        if use_s1 and z1 > zo:
            out.append((z1, a1))
        else:
            out.append((zo, ao))
    return out


def cfg_null_z(z_o, z_s1, cfg):
    k, use_s1 = CONFIGS[cfg]
    a = np.asarray(z_o[:k], float)
    return np.maximum(a, np.asarray(z_s1[:k], float)) if use_s1 else a


def z_key(res, cfg):
    """Best z among candidates whose decode is the planted message (>= KEY_ACC), or None."""
    if not res:
        return None
    ks = [z for z, a in cfg_cands(res["cand"], cfg) if a >= M.KEY_ACC]
    return max(ks) if ks else None


# ------------------------------------------------------------------------------------- null and controls
def null_unit(rng, cps):
    """M8.62's null_unit, same draws in the same order (pair, place, one fresh shuffle per target)."""
    P = M.pairs()
    while True:
        pr = P[int(rng.integers(len(P)))]
        _, Wo, _ = M.pair_streams(pr["key"])
        if len(Wo) >= M.UNIT + 3000:
            break
    t = M.targets()
    a = int(rng.integers(0, len(Wo) - (M.UNIT + 2906 - 1) + 1))
    W = Wo[a:a + M.UNIT + 2906 - 1]
    out = {"key": pr["key"], "stratum": pr["stratum"], "at": a}
    for name, (cp, _) in cps.items():
        c = rng.permutation(t[name])
        r = unit_scan(W, M.Cipher(c, cp.mult, cp.scale))
        out[name] = {"zo": np.round(r["z_o"], DEC).tolist(), "z1": np.round(r["z_s1"], DEC).tolist()}
    return out


def natural_trial(rng, pair, cps, c_target):
    """M8.62's natural_trial, same draws in the same order."""
    Wc, Wo, _ = M.pair_streams(pair["key"])
    ba, bb = pair["h1"]["body_a"], pair["h1"]["body_b"]
    nmax = int(c_target.max())
    if ba[1] - ba[0] < nmax + 2000 or len(Wo) < M.UNIT + nmax:
        return None
    s0 = int(rng.integers(ba[0], ba[1] - nmax - 500))
    cs, pl, _ = M.plant_slipped(Wc, s0, c_target, rng)
    est = int(bb[0] + (s0 - ba[0]) * (bb[1] - bb[0]) / max(1, ba[1] - ba[0]))
    o = M.locate(Wc, Wo, s0, est)
    if o is None:
        return {"key": pair["key"], "stratum": pair["stratum"], "located": False}
    u = M.cut_unit(Wo, o, nmax, rng)
    if u is None:
        return None
    W, kp = u
    res = {name: key_stats(W, cp, pl[sl], kp) for name, (cp, sl) in M.planted_ciphers(cs, cps["mult"], cps["scale"]).items()}
    return {"key": pair["key"], "stratum": pair["stratum"], "located": True, "events10": pair["h1"]["events_per_10_words"],
            "res": res}


def run_null(path, seed, n_units):
    d = M.load_design()                                   # M8.62's step model (mult 1.0, scale 2.0), unchanged
    cps = M.cipher_pair(d["mult"], d["scale"])
    have = len(jl(path))
    for i in range(have, n_units):
        if stopped():
            return
        rng = np.random.default_rng([seed, i])
        row = null_unit(rng, cps)
        row["i"] = i
        jappend(path, row)
        if (i + 1) % 50 == 0:
            log(f"{path.name} {i + 1}/{n_units}")
    log(f"{path.name} done {n_units}")


def run_natural(path, seed, n):
    d = M.load_design()
    cps = {"mult": d["mult"], "scale": d["scale"]}
    t = M.targets()
    have = len(jl(path))
    for i in range(have, n):
        if stopped():
            return
        rng = np.random.default_rng([seed, i])
        row = None
        for _ in range(6):
            pr = M.trial_pair(rng, i, "natural")
            row = natural_trial(rng, pr, cps, t["B1_part2"])
            if row and row.get("located"):
                break
        if row is None:
            row = {"located": False}
        row["i"] = i
        jappend(path, row)
        if (i + 1) % 25 == 0:
            log(f"{path.name} {i + 1}/{n}")
    log(f"{path.name} done {n}")


# ------------------------------------------------------------------------------------- thresholds and power
_PASS = None


def pass_size():
    """Units of the planned pass (M8.62's: 2,907 units over the 658 accepted OCR texts)."""
    global _PASS
    if _PASS is None:
        p = M.DER / "pass_size.json"
        v = json.loads(p.read_text()) if p.exists() else None     # [K at 16 peaks, units, OCR words]
        _PASS = {"units": int(v[1]), "words": int(v[2])} if isinstance(v, list) and len(v) == 3 else None
        if _PASS is None:
            _, n_units, n_words = M.total_windows()
            _PASS = {"units": n_units, "words": n_words}
    return _PASS


def thresholds(null_path):
    from beale.newspapers_scan import gpd_threshold
    rows = jl(null_path)
    ps = pass_size()
    out = {"null_units": len(rows), "pass_units": ps["units"], "pass_words": ps.get("words"), "alpha_cfg": ALPHA_CFG}
    for cfg in CONFIG_ORDER:
        k = CONFIGS[cfg][0]
        K = ps["units"] * k
        pooled = np.concatenate([cfg_null_z(r[n]["zo"], r[n]["z1"], cfg) for r in rows for n in TARGET_NAMES])
        g = gpd_threshold(pooled, K, ALPHA_CFG)
        out[cfg] = {"K": K, "n": g["n"], "u": round(g["u"], 4), "xi": round(g["xi"], 4), "T_point": round(g["T_point"], 4),
                    "threshold": round(g["T_up95"], 4), "max": round(g["max"], 4),
                    "max_by_target": {n: round(float(max(cfg_null_z(r[n]["zo"], r[n]["z1"], cfg).max() for r in rows)), 4)
                                      for n in TARGET_NAMES}}
    return out


def power(nat_path, thr):
    rows = [r for r in jl(nat_path) if r.get("located")]
    out = {}
    for cfg in CONFIG_ORDER:
        T = thr[cfg]["threshold"]
        out[cfg] = {}
        for name in TARGET_NAMES:
            cell = {}
            for lab, rr in (("all", rows), ("t1", [r for r in rows if "|t1|" in r["stratum"]]),
                            ("t2", [r for r in rows if "|t2|" in r["stratum"]])):
                zs = [z_key(r["res"].get(name), cfg) for r in rr]
                k = sum(1 for z in zs if z is not None and z >= T)
                cell[lab] = {"found": k, "n": len(rr), "power": (k / len(rr) if rr else None), "ci": wilson(k, len(rr)),
                             "decoded": sum(1 for z in zs if z is not None)}
            out[cfg][name] = cell
    out["tried"] = len(jl(nat_path))
    out["located"] = len(rows)
    return out


def band(p):
    if p is None:
        return "unmeasured"
    return "closed" if p >= 0.80 else ("evidence against" if p >= 0.50 else "too weak to decide")


# ------------------------------------------------------------------------------------- stages
def cmd_selftest(args):
    """(1) the first 16 candidates' z_orig equal M8.62's stored null and natural rows; (2) the stage-1 chain from
    the planted path improves or matches; (3) timing."""
    d = M.load_design()
    cps = M.cipher_pair(d["mult"], d["scale"])
    m862_null = M.jl(M.DER / "null.jsonl")
    m862_nat = M.jl(M.DER / "controls_natural.jsonl")
    rep = {"null": [], "natural": []}
    for i in range(args.n):
        t0 = time.time()
        r = null_unit(np.random.default_rng([M.SEEDS["null"], i]), cps)
        dt = time.time() - t0
        for name in TARGET_NAMES:
            a = np.array(r[name]["zo"][:16])
            b = np.array(m862_null[i][name]["z"])
            rep["null"].append({"i": i, "t": name, "max_abs_diff": float(np.abs(a - b).max()), "same_key": r["key"] == m862_null[i]["key"],
                                "s1_gt_o": int((np.array(r[name]["z1"]) > np.array(r[name]["zo"])).sum()), "sec_unit": round(dt, 2)})
    t = M.targets()
    for i in range(args.n):
        rng = np.random.default_rng([M.SEEDS["controls"], i])
        t0 = time.time()
        row = None
        for _ in range(6):
            pr = M.trial_pair(rng, i, "natural")
            row = natural_trial(rng, pr, {"mult": d["mult"], "scale": d["scale"]}, t["B1_part2"])
            if row and row.get("located"):
                break
        dt = time.time() - t0
        ref = m862_nat[i]
        if not (row and row.get("located")):
            rep["natural"].append({"i": i, "located": False, "ref_located": ref.get("located")})
            continue
        for name in TARGET_NAMES:
            mine = row["res"][name]["cand"][:16]
            theirs = ref["res"][name]["top"]
            rep["natural"].append({"i": i, "t": name, "same_starts": [c[0] for c in mine] == [x["start"] for x in theirs],
                                   "max_abs_diff": max(abs(c[1] - x["z"]) for c, x in zip(mine, theirs)),
                                   "acc_same": [c[2] for c in mine] == [x["acc"] for x in theirs],
                                   "zkey": {cfg: z_key(row["res"][name], cfg) for cfg in CONFIG_ORDER},
                                   "ref_zkey": ref["res"][name]["z_key"], "sec_trial": round(dt, 2)})
    jdump(rep, DER / "selftest.json", indent=1)
    ok = all(x["max_abs_diff"] < 2e-3 and x["same_key"] for x in rep["null"]) and \
        all(x.get("same_starts", True) and x.get("max_abs_diff", 0) < 2e-3 for x in rep["natural"])
    log(f"selftest {'OK' if ok else 'MISMATCH'}: " + json.dumps(rep)[:1500])


RULE = {
    "time": None,
    "configs": {k: {"peaks": v[0], "stage1_chain": v[1]} for k, v in CONFIGS.items()},
    "pilot": f"pilot seeds only ({SEEDS_PILOT}); {PILOT_NULL_UNITS} null units (M8.62's null generator, both targets shuffled "
             f"afresh) and {PILOT_NATURAL} natural trials (M8.62's natural generator); no real cipher.",
    "pilot_threshold": "per configuration: GPD tail (newspapers_scan.gpd_threshold, upper 95%) of the pooled pilot null "
                       f"candidates at alpha = 0.01 / {N_CONFIGS} over K = pass units x peaks",
    "choice": None,
}


def cmd_rule(args):
    """Write the pilot choice rule before the pilot runs."""
    p = DER / "design_rule.json"
    if p.exists():
        raise SystemExit("design_rule.json exists")
    r = dict(RULE)
    r["choice"] = ("the configuration with the most pilot natural trials found for B1 part 2 (a candidate whose decode "
                   "matches >= 25% of the planted plaintext and whose z is at or above that configuration's pilot "
                   "threshold); ties broken in the order base16, a16, b64, ab64 (cheaper first)")
    r["time"] = now()
    jdump(r, p, indent=1)
    log("rule written")


def cmd_pilot(args):
    if not (DER / "design_rule.json").exists():
        raise SystemExit("write the rule first")
    if args.arm == "null":
        run_null(DER / "pilot_null.jsonl", SEEDS_PILOT["null"], PILOT_NULL_UNITS)
    else:
        run_natural(DER / "pilot_natural.jsonl", SEEDS_PILOT["natural"], PILOT_NATURAL)


def cmd_design(args):
    if (DER / "design.json").exists():
        raise SystemExit("design.json exists")
    if len(jl(DER / "pilot_null.jsonl")) < PILOT_NULL_UNITS or len(jl(DER / "pilot_natural.jsonl")) < PILOT_NATURAL:
        raise SystemExit("pilot incomplete")
    thr = thresholds(DER / "pilot_null.jsonl")
    pw = power(DER / "pilot_natural.jsonl", thr)
    score = {c: pw[c]["B1_part2"]["all"]["found"] for c in CONFIG_ORDER}
    best = max(CONFIG_ORDER, key=lambda c: (score[c], -CONFIG_ORDER.index(c)))
    d = {"time": now(), "chosen": best, "rule": json.loads((DER / "design_rule.json").read_text())["choice"],
         "pilot_thresholds": thr, "pilot_power": pw}
    jdump(d, DER / "design.json", indent=1)
    log(f"design: chosen {best}; pilot found " + ", ".join(f"{c} {score[c]}/{pw[c]['B1_part2']['all']['n']} "
                                                          f"(T {thr[c]['threshold']})" for c in CONFIG_ORDER))


def cmd_null(args):
    if not (DER / "design.json").exists():
        raise SystemExit("choose the configuration first")
    run_null(DER / "null.jsonl", M.SEEDS["null"], args.units)


def cmd_natural(args):
    if not (DER / "design.json").exists():
        raise SystemExit("choose the configuration first")
    run_natural(DER / "controls_natural.jsonl", M.SEEDS["controls"], args.n)


def cmd_thresholds(args):
    thr = thresholds(DER / "null.jsonl")
    jdump(thr, DER / "thresholds.json", indent=1)
    for c in CONFIG_ORDER:
        log(f"{c}: K {thr[c]['K']} threshold {thr[c]['threshold']} (point {thr[c]['T_point']}, null max {thr[c]['max']})")


def cmd_freeze(args):
    if (DER / "scan.jsonl").exists():
        raise SystemExit("scan.jsonl exists: the freeze must precede the real pass")
    des = json.loads((DER / "design.json").read_text())
    thr = json.loads((DER / "thresholds.json").read_text())
    pw = power(DER / "controls_natural.jsonl", thr)
    ch = des["chosen"]
    p = pw[ch]["B1_part2"]["all"]["power"]
    fz = {"time": now(), "chosen": ch, "configs": RULE["configs"], "alpha": ALPHA, "alpha_cfg": ALPHA_CFG,
          "n_configs": N_CONFIGS, "step_model": M.load_design(), "key_acc": M.KEY_ACC, "unit": M.UNIT,
          "seeds": {"null": M.SEEDS["null"], "natural": M.SEEDS["controls"], "pilot": SEEDS_PILOT},
          "thresholds": thr, "power": pw, "gate": GATE,
          "bands": {c: {n: band(pw[c][n]["all"]["power"]) for n in TARGET_NAMES} for c in CONFIG_ORDER},
          "run_real_pass": bool(p is not None and p >= GATE), "pilot": {"thresholds": des["pilot_thresholds"],
                                                                         "power": des["pilot_power"], "time": des["time"]}}
    jdump(fz, FROZEN, indent=1)
    jdump({"frozen": fz}, RES_JSON, indent=1)
    ex = DER / "report_extra.json"
    write_report(fz, None, json.loads(ex.read_text()) if ex.exists() else None)
    log(f"frozen; chosen {ch}; natural power {p}; real pass {'will' if fz['run_real_pass'] else 'will not'} run")


def cmd_scan(args):
    """The real pass with the chosen configuration only. Refuses before the freeze or if the gate failed."""
    if not FROZEN.exists():
        raise SystemExit("not frozen")
    fz = json.loads(FROZEN.read_text())
    if not fz["run_real_pass"]:
        raise SystemExit("the frozen gate (natural power >= 0.50) was not met: no real pass")
    ch = fz["chosen"]
    k, use_s1 = CONFIGS[ch]
    t = M.targets()
    sm = fz["step_model"]
    cps = {n: M.Cipher(t[n], sm["mult"], sm["scale"]) for n in TARGET_NAMES}
    path = DER / "scan.jsonl"
    done = {(r["key"], r["unit"]) for r in jl(path)}
    for pr in M.pairs():
        _, Wo, _ = M.pair_streams(pr["key"])
        for ui, (a, b) in enumerate(M.units_of(len(Wo))):
            if (pr["key"], ui) in done:
                continue
            if stopped():
                return
            W = Wo[a:b + 2906 - 1]
            row = {"key": pr["key"], "stratum": pr["stratum"], "unit": ui, "a": a, "n_starts": b - a}
            for n in TARGET_NAMES:
                r = unit_scan(W, cps[n], topm=k)
                z = np.maximum(r["z_o"], r["z_s1"]) if use_s1 else r["z_o"]
                o = np.argsort(-z)[:3]
                row[n] = {"z_max": float(z.max()), "top": [{"z": float(z[i]), "start": a + int(r["starts"][i])} for i in o]}
            jappend(path, row)
    log("scan done")


CFG_NAME = {"base16": "base16 (M8.62: 16 peaks)", "a16": "a16 (16 peaks + stage-1 path)",
            "b64": "b64 (64 peaks)", "ab64": "ab64 (64 peaks + stage-1 path)"}
TNAME = M.TNAME


def fmt_p(c):
    return M.fmt_p(c)


def scan_summary(fz):
    rows = jl(DER / "scan.jsonl")
    out = {"units": len(rows), "texts": len({r["key"] for r in rows})}
    T = fz["thresholds"][fz["chosen"]]["threshold"]
    for n in TARGET_NAMES:
        best = max(rows, key=lambda r: r[n]["z_max"]) if rows else None
        out[n] = {"threshold": T, "max_z": best[n]["z_max"] if best else None,
                  "at": {"key": best["key"], "unit": best["unit"], "start": best[n]["top"][0]["start"]} if best else None,
                  "units_at_or_above": sum(1 for r in rows if r[n]["z_max"] >= T)}
    return out


def pre_registration(fz):
    thr, pw, pil = fz["thresholds"], fz["power"], fz["pilot"]
    ch = fz["chosen"]
    L = [f"Frozen {fz['time']} (local time), before any real cipher was scored with these configurations. Frozen file: "
         "`data/derived/b1p2_stage1/frozen.json` (force-added; its content is in `results/b1p2_stage1.json` under `frozen`). "
         "The commit that holds it is the proof of order.", ""]
    L.append(f"- **Pilot and choice.** Rule written {json.loads((DER / 'design_rule.json').read_text())['time']} "
             "(`design_rule.json`, committed before the pilot ran): the configuration with the most pilot natural trials found "
             "for B1 part 2, at each configuration's own pilot threshold; ties to the cheaper. Pilot seeds only "
             f"({PILOT_NULL_UNITS} null units, {PILOT_NATURAL} natural trials, seeds {SEEDS_PILOT['null']} and "
             f"{SEEDS_PILOT['natural']}). Chosen {pil['time']}: **{CFG_NAME[ch]}**, before the null and controls below ran.")
    L.append("")
    L.append("| Pilot | Threshold | B1 part 2 found |")
    L.append("|---|---|---|")
    for c in CONFIG_ORDER:
        L.append(f"| {CFG_NAME[c]} | {pil['thresholds'][c]['threshold']} | {fmt_p(pil['power'][c]['B1_part2']['all'])} |")
    L.append("")
    L.append(f"- **Family.** {N_CONFIGS} configurations tried (base16 counted because it was scored on the pilot). Each has its "
             f"threshold at alpha = 0.01 / {N_CONFIGS} = {ALPHA_CFG} over its own K (pass units x peaks), so all four together "
             "hold family-wise alpha 0.01; the real pass uses the chosen configuration only.")
    L.append(f"- **Null.** M8.62's {thr['null_units']:,} null units, regenerated with M8.62's seed and draws (same OCR units, "
             "same shuffles of B1 part 2 and B1[207:]); every candidate's z pooled over both targets; generalized Pareto tail "
             "above the 0.99 quantile, bootstrap upper 95% (as M8.62).")
    L.append(f"- **Controls.** M8.62's 400 natural trials regenerated with its seed and draws (same pairs, same planted keys with "
             "Beale-like slips, same OCR units). Found: a candidate whose decode matches at least 25% of the planted plaintext "
             "and whose z is at or above the configuration's threshold.")
    L.append(f"- **Selftest.** base16 reproduces M8.62's stored null z values and natural-control candidates exactly "
             "(`selftest.json`, first 3 units and trials: difference 0.000, same starts and decodes).")
    L.append("")
    L.append("| Configuration | K | Null max | GPD point | **Threshold** | B1 part 2 (`B1[206:]`) natural | B1[207:] natural |")
    L.append("|---|---|---|---|---|---|---|")
    for c in CONFIG_ORDER:
        t = thr[c]
        L.append(f"| {CFG_NAME[c]}{' (chosen)' if c == ch else ''} | {t['K']:,} | {t['max']} | {t['T_point']} | **{t['threshold']}** | "
                 f"{fmt_p(pw[c]['B1_part2']['all'])} | {fmt_p(pw[c]['B1_207']['all'])} |")
    L.append("")
    L.append("| Natural controls, chosen configuration | " + " | ".join(TNAME[n] for n in TARGET_NAMES) + " |")
    L.append("|---|---|---|")
    for lab, nm in (("all", "all pairs"), ("t1", "older books (t1)"), ("t2", "later books (t2)")):
        L.append(f"| {nm} | " + " | ".join(fmt_p(pw[ch][n][lab]) for n in TARGET_NAMES) + " |")
    L.append("")
    L.append(f"Natural trials tried {pw['tried']}, located in the OCR copy {pw['located']}.")
    L.append("")
    p = pw[ch]["B1_part2"]["all"]
    L.append(f"**Gate.** The real pass runs only if the chosen configuration's natural power for B1 part 2 is at least {GATE:.2f}. "
             f"Frozen outcome: {fmt_p(p)}; real pass **{'to run' if fz['run_real_pass'] else 'not run'}**. Bands by acceptance "
             "rule C: closed at 0.80 or more, evidence against 0.50-0.80, too weak to decide below 0.50.")
    return "\n".join(L)


def write_report(fz, summ, extra=None):
    pw, ch = fz["power"], fz["chosen"]
    ran = summ is not None
    p2, p207 = pw[ch]["B1_part2"]["all"], pw[ch]["B1_207"]["all"]
    bands = fz["bands"][ch]
    if ran:
        status = f"done ({time.strftime('%Y-%m-%d')}). Real pass run on {summ['texts']} OCR texts ({summ['units']:,} units)."
    elif fz["run_real_pass"]:
        status = f"threshold and control power frozen ({fz['time'][:16]}); real pass pending."
    else:
        status = (f"done ({time.strftime('%Y-%m-%d')}). Threshold and control power frozen {fz['time'][:16]}; the frozen gate "
                  f"(natural power >= {GATE:.2f}) was not met, so the real pass was not run.")
    L = [f"Status: {status}", "", "# M8.81 (H299): B1 part 2 OCR statistic refined from the stage-1 path, and 64 peaks", "",
         "## Bottom line", ""]
    if ran:
        L.append("- Real pass (" + CFG_NAME[ch] + "): " + "; ".join(
            f"{TNAME[n]}: highest z {summ[n]['max_z']:.2f} against a threshold of {summ[n]['threshold']}, "
            f"{summ[n]['units_at_or_above']} units at or above" for n in TARGET_NAMES) + ".")
    elif not fz["run_real_pass"]:
        L.append(f"- **No pass was run: the frozen gate was not met.** The configuration chosen on the pilot, {CFG_NAME[ch]}, finds "
                 f"a planted, Beale-slipped B1-part-2-shaped key in its real OCR copy {fmt_p(p2)} of the time (gate 0.50). "
                 "Nothing was scored against the real ciphers.")
    L.append(f"- B1 part 2 (`B1[206:]`): {fmt_p(p2)}, band {bands['B1_part2']}. B1[207:]: {fmt_p(p207)}, band {bands['B1_207']}.")
    L.append("- Power of every configuration tried, natural controls, family-wise alpha 0.01: " + "; ".join(
        f"{CFG_NAME[c]} {fmt_p(pw[c]['B1_part2']['all'])}" for c in CONFIG_ORDER) + ".")
    if extra:
        L += extra.get("bottom", [])
    L += ["", "## Question", "",
          "M8.62 (`results/b1p2_ocr.md`) built a two-stage OCR-robust statistic for B1 part 2 and reached natural power 0.36 "
          "against a gate of 0.50. It left two items untried: (a) the stage-1 Viterbi path as the refinement's initial profile; "
          "(b) a wider candidate list. Do either or both lift the natural power to the gate, on M8.62's own units, null and controls?",
          "", "## Design", "",
          "Stage 1 is M8.62's per-number drift DP (`ndp`, step model x1.0, scale 2.0) and its peaks (radius 12). Stage 2 refines "
          "each peak with M8.8's matcher (`newspapers.ocr_refine_batch`, frozen parameters: a constant-offset chain and four "
          "context-free Viterbi chains, the best penalized total kept). Item (a) adds one more chain: the same ICM started from "
          "the stage-1 traceback path (`m862_b1p2_ocr.trace_core`, offsets +-40, one offset per occupied number), kept if its "
          "penalized total is higher. Item (b) refines the 64 best peaks instead of 16. The four configurations come out of one "
          "computation per unit (the first 16 peaks of 64 are M8.62's 16), so they are scored on identical units.",
          "", "## Pre-registration", "", pre_registration(fz), "", "## Result", ""]
    if ran:
        L.append("| Cipher | Units | Highest z | Threshold | Units at or above |")
        L.append("|---|---|---|---|---|")
        for n in TARGET_NAMES:
            L.append(f"| {TNAME[n]} | {summ['units']:,} | {summ[n]['max_z']:.2f} | {summ[n]['threshold']} | {summ[n]['units_at_or_above']} |")
        L.append("")
        for n in TARGET_NAMES:
            a = summ[n]["at"]
            L.append(f"- {TNAME[n]}: best unit `{a['key']}` unit {a['unit']}, start {a['start']}.")
    else:
        L.append("The real pass was not run (the frozen gate was not met). Nothing was scored against the real ciphers.")
    if extra:
        L += extra.get("result", [])
    L += ["", "## Bands", "", "| Cipher | Natural control power (chosen) | Band |", "|---|---|---|"]
    for n in TARGET_NAMES:
        L.append(f"| {TNAME[n]} | {fmt_p(pw[ch][n]['all'])} | {fz['bands'][ch][n]}{'' if ran else ' (no pass run)'} |")
    if extra:
        for sec in ("Deviations", "What would change the verdict", "Not verified"):
            if extra.get(sec):
                L += ["", f"## {sec}", ""] + extra[sec]
    RES_MD.write_text("\n".join(L) + "\n")


def cmd_report(args):
    fz = json.loads(FROZEN.read_text())
    summ = scan_summary(fz) if (DER / "scan.jsonl").exists() else None
    ex = DER / "report_extra.json"
    write_report(fz, summ, json.loads(ex.read_text()) if ex.exists() else None)
    out = {"frozen": fz}
    if summ:
        out["scan"] = summ
    jdump(out, RES_JSON, indent=1)
    log("report written")


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("selftest")
    p.add_argument("--n", type=int, default=3)
    p.set_defaults(fn=cmd_selftest)
    sp.add_parser("rule").set_defaults(fn=cmd_rule)
    p = sp.add_parser("pilot")
    p.add_argument("arm", choices=("null", "natural"))
    p.set_defaults(fn=cmd_pilot)
    sp.add_parser("design").set_defaults(fn=cmd_design)
    p = sp.add_parser("null")
    p.add_argument("--units", type=int, default=1500)
    p.set_defaults(fn=cmd_null)
    p = sp.add_parser("natural")
    p.add_argument("--n", type=int, default=400)
    p.set_defaults(fn=cmd_natural)
    sp.add_parser("thresholds").set_defaults(fn=cmd_thresholds)
    sp.add_parser("freeze").set_defaults(fn=cmd_freeze)
    sp.add_parser("scan").set_defaults(fn=cmd_scan)
    sp.add_parser("report").set_defaults(fn=cmd_report)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
