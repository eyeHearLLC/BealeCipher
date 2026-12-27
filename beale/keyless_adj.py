"""M8.24: power of the frozen M8.9 key-free solver on genuine controls that cluster like B3.

Why. M8.9's B3-shaped controls (beale/keyless_b3.py, power phase) have 56-83 adjacent-number pairs (two used
numbers one apart) where B3 has 168. The solver's key-side adjacency prior (ADJ) rewards neighboring numbers
mapping to the initials of neighboring key words, so controls that cluster like B3 may be easier, and M8.9's
0/76 power may be too pessimistic for a genuine B3.

Encoder (the only change from M8.9's power phase). M8.9's genuine encoder, unchanged except for one habit:
  * key: a random window of K word initials from the held-out books (K as M8.9: 988 for 618 letters, 783 for
    314); plaintexts: held-out period prose or name lists (names_cribs for the cribs configuration), as M8.9;
  * homophone re-use: Chinese-restaurant style, a new homophone with probability alpha / (alpha + uses so far
    of that letter), otherwise an old one in proportion to its past use (as M8.9);
  * NEW, early-word (top-of-key) habit: a new homophone x is drawn from the letter's unused key positions with
    weight exp(-x / lam_top) (B2's own habit: Beale favored early DoI words), and is taken with the CRP
    probability times exp(-x / lam_reach) (the further in the next new word lies, the likelier the writer
    re-uses a homophone he already has). lam_top = lam_reach = inf is M8.9's encoder;
  * no key position with the initial: a random number (encoder error); Beale-like +-1 slips at 0.5% (as M8.9).
Why this form (course correction, see results/keyless_b3.md, M8.24 addendum): locality to the PREVIOUS number
(Laplace weight exp(-|x - prev|/lam), anchored on the last number or the last new lookup, with or without local
re-use) and a forward-scanning pointer with restarts both top out at about 110-125 gap-1 pairs at B3's ratio,
far below 168. B3's adjacency comes from dense use of the start of the key (92 of the numbers 1-99, 150 below
200), so the habit that reproduces it is an early-word preference. That alone saturates near 155 at ratio
0.426; the reach factor carries it to 168. One knob per shape: stage 1 lowers lam_top (lam_reach = inf); only
if that cannot reach the target, stage 2 fixes lam_top = 10 and lowers lam_reach.

Tuning (synthetic only, never the solver): for each kind, (alpha, knob) are set so the mean distinct-symbol
ratio and the mean count of gap-1 pairs match the target shape (B3: 0.426, 168; B1 part 2: 0.685, 81). Each
control is then redrawn (as M8.9 redrew on the ratio) until its ratio is within +-0.02 of the target and its
gap-1 count inside the band (B3: 150-190; B1 part 2: 71-91).

Freezing. `freeze` writes data/derived/keyless_adj/encoder_frozen.json (refuses to overwrite) with the tuned
settings, a timestamp and every control cipher with its statistics, before the solver sees any control.
The solver config (frozen_config.json) and the thresholds (thresholds.json) are read from
data/derived/keyless_b3/ and never written. B3 and B1 part 2 are never scored here.

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.keyless_adj tune       # -> data/derived/keyless_adj/tune.json
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.keyless_adj freeze     # -> encoder_frozen.json (+ controls)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.keyless_adj smoke      # 2 controls, base config
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.keyless_adj run power --worker 0 --nworkers 2   (and 1)
    .venv/bin/python -m beale.keyless_adj report
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import keyless_b3 as KB  # noqa: E402
from beale import stats as S  # noqa: E402

OUT = ROOT / "data/derived/keyless_adj"
RUNS = OUT / "runs"
FROZEN = OUT / "encoder_frozen.json"
SLIP = 0.005

# target shapes: n, distinct ratio, gap-1 target, gap-1 band, K (M8.9's encoder_cache values), reps per kind
SHAPES = {
    "B3": {"n": 618, "ratio": 0.426, "gap1": 168, "band": [150, 190], "K": 988},
    "B1P2": {"n": 314, "ratio": 0.685, "gap1": 81, "band": [71, 91], "K": 783},
}
CONTROLS = {  # (shape, kind): reps  -- kinds as in M8.9's power phase
    ("B3", "prose"): 10, ("B3", "names"): 10, ("B3", "names_cribs"): 10,
    ("B1P2", "prose"): 8, ("B1P2", "names"): 8,
}


# ============================================================================================ encoder
def encode_local(rng, plain, K, alpha, lam_top, lam_reach=np.inf, slip=SLIP):
    """M8.9's genuine book-cipher encoder (keyless_b3.encode) with an early-word (top-of-key) habit.
    For each plaintext letter L, x = a new homophone drawn from L's unused key positions with weight
    exp(-x / lam_top) (B2's early-word preference; lam_top = inf is M8.9's uniform draw). The writer takes x
    with probability alpha / (alpha + uses of L so far) * exp(-x / lam_reach) -- the CRP of M8.9 times a
    reach factor (the further into the key the next new word lies, the likelier he re-uses one he has;
    lam_reach = inf is M8.9) -- otherwise he re-uses an old homophone of L in proportion to its past use."""
    _, I = KB.heldout()
    s = int(rng.integers(0, len(I) - K))
    key = I[s:s + K]
    pos = [np.nonzero(key == c)[0] + 1 for c in range(26)]
    used = [[] for _ in range(26)]
    useds = [set() for _ in range(26)]
    c = np.empty(len(plain), np.int64)
    top, reach = np.isfinite(lam_top), np.isfinite(lam_reach)
    for i, ch in enumerate(plain):
        P = pos[ch]
        if len(P) == 0:  # no key word with this initial: an encoder error
            c[i] = int(rng.integers(1, K + 1))
            continue
        U = used[ch]
        su = useds[ch]
        x = -1
        if len(su) < len(P):
            fresh = P[~np.isin(P, list(su))] if su else P
            if top:
                f = fresh.astype(float)
                w = np.exp(-(f - f[0]) / lam_top)
                x = int(fresh[rng.choice(len(fresh), p=w / w.sum())])
            else:
                x = int(fresh[int(rng.integers(len(fresh)))])
            if U:
                pf = alpha / (alpha + len(U)) * (math.exp(-x / lam_reach) if reach else 1.0)
                if rng.random() >= pf:
                    x = -1
        if x < 0:
            x = U[int(rng.integers(len(U)))]
        U.append(x)
        su.add(x)
        c[i] = x
    sl = rng.random(len(c)) < slip
    c[sl] = np.clip(c[sl] + rng.choice([-1, 1], sl.sum()), 1, K)
    return c


def gap1(c):
    v = np.unique(c)
    return int((np.diff(v) == 1).sum())


def seq_stats(c):
    """Headline statistics compared with B3 (b3_fabrication_model.stat_vec definitions) plus gap-d counts."""
    from beale import b3_fabrication_model as F
    c = np.asarray(c, np.int64)
    d = dict(zip(F.STAT_NAMES, F.stat_vec(c)))
    k = len(set(c.tolist()))
    out = {"n": int(len(c)), "k": k, "ratio": k / len(c), "uses_per_symbol": len(c) / k,
           "serial_corr": float(d["sc_lag1"]), "repeated_pairs_R1": int(d["repeated_pairs_R1"]),
           "coverage_1_99": float(d["coverage_1_99"]), "median_value": float(np.median(c)),
           "max_value": int(c.max())}
    out.update(KB.adjacency_counts(c.tolist()))
    return out


# ============================================================================================ tuning
LAM_TOP_FIXED = 10.0   # stage-2 value of lam_top when the early-word habit alone cannot reach the target


def _draws(n, K, alpha, lt, lr, kind, seed, reps):
    """Mean ratio and gap-1 count over `reps` ciphers; a fixed seed gives common random numbers across settings."""
    rng = np.random.default_rng(seed)
    R, G = [], []
    for _ in range(reps):
        c = encode_local(rng, KB.plaintext(rng, n, kind), K, alpha, lt, lr)
        R.append(len(set(c.tolist())) / n)
        G.append(gap1(c))
    return float(np.mean(R)), float(np.mean(G))


TUNE_REPS = 24


def tune_alpha(n, K, lt, lr, ratio, kind, seed, reps=TUNE_REPS, steps=16):
    lo, hi = -6.0, 10.0
    for _ in range(steps):
        mid = (lo + hi) / 2
        if _draws(n, K, math.exp(mid), lt, lr, kind, seed, reps)[0] < ratio:
            lo = mid
        else:
            hi = mid
    return math.exp((lo + hi) / 2)


def _point(n, K, lt, lr, ratio, kind, seed, log, tag):
    a = tune_alpha(n, K, lt, lr, ratio, kind, seed)
    r, g = _draws(n, K, a, lt, lr, kind, seed, TUNE_REPS)
    log(f"  {tag} lam_top {lt:>8.2f} lam_reach {lr:>8.1f} alpha {a:9.3f} ratio {r:.3f} gap1 {g:6.1f}")
    return {"lam_top": lt, "lam_reach": lr, "alpha": a, "ratio": r, "gap1": g}


def tune_shape(shape, kind, seed=0, log=print):
    """One locality knob, two stages. Stage 1: lam_top from inf (M8.9) down, lam_reach = inf. If the early-word
    habit alone cannot reach the gap-1 target, stage 2: lam_top = LAM_TOP_FIXED and lam_reach from inf down.
    alpha is re-tuned to the distinct-symbol ratio at every point (common random numbers: every point uses the
    same TUNE_REPS plaintexts and keys); the knob is bisected in log space; a final check uses fresh draws."""
    sh = SHAPES[shape]
    n, K, ratio, target = sh["n"], sh["K"], sh["ratio"], sh["gap1"]
    tag = f"{shape} {kind}"
    grid = [_point(n, K, lt, np.inf, ratio, kind, seed, log, tag) for lt in (np.inf, 1000.0, 300.0, 100.0, 30.0, 10.0)]
    feas = [x for x in grid if abs(x["ratio"] - ratio) <= 0.01]
    if max(x["gap1"] for x in feas) >= target:
        stage, which = 1, "lam_top"
        hi_g = [x for x in feas if x["gap1"] >= target]
        lo_g = [x for x in feas if x["gap1"] < target]
        a_l, b_l = math.log(max(x["lam_top"] for x in hi_g)), math.log(min(x["lam_top"] for x in lo_g))
        mk = lambda v: (math.exp(v), np.inf)  # noqa: E731
    else:
        stage, which = 2, "lam_reach"
        g2 = [_point(n, K, LAM_TOP_FIXED, lr, ratio, kind, seed, log, tag)
              for lr in (3000.0, 1000.0, 600.0, 400.0, 300.0, 250.0)]
        grid += g2
        f2 = [x for x in g2 if abs(x["ratio"] - ratio) <= 0.01]
        hi_g = [x for x in f2 if x["gap1"] >= target]
        lo_g = [x for x in f2 if x["gap1"] < target]
        if not hi_g:
            raise SystemExit(f"{tag}: gap-1 target {target} not reached")
        a_l = math.log(max(x["lam_reach"] for x in hi_g))
        b_l = math.log(min(x["lam_reach"] for x in lo_g)) if lo_g else math.log(1e5)
        mk = lambda v: (LAM_TOP_FIXED, math.exp(v))  # noqa: E731
    for _ in range(7):
        mid = (a_l + b_l) / 2
        p = _point(n, K, *mk(mid), ratio, kind, seed, log, tag + " bisect")
        grid.append(p)
        if p["gap1"] >= target:
            a_l = mid
        else:
            b_l = mid
    lt, lr = mk((a_l + b_l) / 2)
    a = tune_alpha(n, K, lt, lr, ratio, kind, seed)
    r, g = _draws(n, K, a, lt, lr, kind, seed + 1, 60)
    log(f"  {tag} FINAL stage {stage} lam_top {lt:.2f} lam_reach {lr} alpha {a:.3f}; fresh check (60): "
        f"ratio {r:.3f} gap1 {g:.1f}")
    J = lambda v: None if not np.isfinite(v) else v  # noqa: E731
    return {"shape": shape, "kind": kind, "n": n, "K": K, "stage": stage, "knob": which, "lam_top": J(lt),
            "lam_reach": J(lr), "alpha": a, "check_ratio": r, "check_gap1": g,
            "grid": [{**x, "lam_top": J(x["lam_top"]), "lam_reach": J(x["lam_reach"])} for x in grid]}


def cmd_tune():
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / "tune.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    for shape in SHAPES:
        for kind in ("prose", "names"):
            if f"{shape}_{kind}" in res:
                continue
            res[f"{shape}_{kind}"] = tune_shape(shape, kind, seed=KB._seed(f"adjtune_{shape}_{kind}"))
            f.write_text(json.dumps(res, indent=1))
    return res


def _lam(v):
    return np.inf if v is None else float(v)


# ============================================================================================ controls
def control_id(shape, kind, rep):
    return f"adj_{shape}_{kind}_{rep}"


def make_control(shape, kind, rep, tuned):
    sh = SHAPES[shape]
    n, K = sh["n"], sh["K"]
    par = tuned[f"{shape}_{'prose' if kind == 'names_cribs' else kind}"]  # names_cribs uses prose settings (as M8.9)
    rng = np.random.default_rng(KB._seed(control_id(shape, kind, rep)))
    for draw in range(1, 2001):
        p = KB.plaintext(rng, n, kind)
        c = encode_local(rng, p, K, par["alpha"], _lam(par["lam_top"]), _lam(par["lam_reach"]))
        if abs(len(set(c.tolist())) / n - sh["ratio"]) <= 0.02 and sh["band"][0] <= gap1(c) <= sh["band"][1]:
            break
    else:
        raise SystemExit(f"{shape} {kind} {rep}: no draw inside the band")
    return {"id": control_id(shape, kind, rep), "shape": shape, "kind": kind, "rep": rep, "K": K, "draws": draw,
            "cipher": c.tolist(), "plain": "".join(chr(97 + x) for x in p), "stats": seq_stats(c)}


def m89_controls():
    """M8.9's own power-phase control ciphers, regenerated with keyless_b3's encoder and seeds (read-only use of
    its encoder_cache.json), for the statistics comparison only."""
    cache = json.loads((KB.OUT / "encoder_cache.json").read_text())
    out = []
    for j in KB.jobs("power"):
        if j["conf"] != "base" and j["kind"] != "names_cribs":
            continue
        n, ratio, kind = j["n"], j["ratio"], j["kind"]
        K, alpha = cache[f"{n}_{ratio}_{'prose' if kind == 'names_cribs' else kind}"]
        cseed = KB._seed(f"{j['id'].split('_')[0]}_{kind}_{n}_{ratio}_{j['rep']}")
        rng = np.random.default_rng(cseed)
        for _ in range(200):
            p = KB.plaintext(rng, n, kind)
            c = KB.encode(rng, p, int(K), alpha)
            if abs(len(set(c.tolist())) / n - ratio) <= 0.02:
                break
        out.append({"shape": "B3" if n == 618 else "B1P2", "kind": kind, "stats": seq_stats(c)})
    return out


STAT_KEYS = ["ratio", "uses_per_symbol", "gap1", "gap2", "gap3", "gap4", "gap5", "gap6", "serial_corr",
             "repeated_pairs_R1", "coverage_1_99", "median_value"]


def summarise(rows):
    out = {}
    for k in STAT_KEYS:
        v = np.array([r["stats"][k] for r in rows], float)
        out[k] = {"mean": float(v.mean()), "sd": float(v.std(ddof=1)) if len(v) > 1 else 0.0,
                  "min": float(v.min()), "max": float(v.max())}
    return out


def target_stats():
    C = S.load_ciphers()
    return {"B3": seq_stats(C["B3"]), "B1P2": seq_stats(C["B1"][206:])}


def cmd_freeze():
    if FROZEN.exists():
        raise SystemExit(f"{FROZEN} exists; the encoder is frozen")
    tuned = json.loads((OUT / "tune.json").read_text())
    controls = [make_control(shape, kind, rep, tuned) for (shape, kind), reps in CONTROLS.items()
                for rep in range(reps)]
    groups = {}
    for c in controls:
        groups.setdefault(f"{c['shape']}|{c['kind']}", []).append(c)
    m89 = {}
    for r in m89_controls():
        m89.setdefault(f"{r['shape']}|{r['kind']}", []).append(r)
    out = {
        "frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "note": "frozen before the solver was run on any control; B3 and B1 part 2 are never scored here",
        "encoder": ("keyless_b3.encode (M8.9) + early-word habit: a new homophone x is drawn with weight "
                    "exp(-x/lam_top) over the letter's unused key positions and taken with probability "
                    "alpha/(alpha+uses) * exp(-x/lam_reach), else an old homophone is re-used in proportion to "
                    "past use; null lam = inf (M8.9); names_cribs uses the prose settings"),
        "slip": SLIP, "shapes": SHAPES,
        "settings": {k: {kk: v[kk] for kk in ("n", "K", "stage", "knob", "lam_top", "lam_reach", "alpha",
                                               "check_ratio", "check_gap1")}
                     for k, v in tuned.items()},
        "solver_config": "data/derived/keyless_b3/frozen_config.json (read only)",
        "thresholds": "data/derived/keyless_b3/thresholds.json (read only)",
        "targets": target_stats(),
        "control_summary": {g: summarise(v) for g, v in groups.items()},
        "m89_control_summary": {g: summarise(v) for g, v in m89.items()},
        "controls": controls,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    FROZEN.write_text(json.dumps(out, indent=1))
    return out


def frozen_controls():
    if not FROZEN.exists():
        raise SystemExit("encoder_frozen.json missing: tune and freeze first")
    return {c["id"]: c for c in json.loads(FROZEN.read_text())["controls"]}


# ============================================================================================ solver runs
def jobs(phase):
    J = []
    if phase == "smoke":
        for kind in ("prose", "names"):
            J.append({"id": f"smoke_base_{kind}", "control": control_id("B3", kind, 0), "conf": "base",
                      "test": "base|B3", "kind": kind})
    elif phase == "power":  # as M8.9's power phase: per configuration 10 prose + 10 name lists; B1P2 8 + 8
        for conf in KB.CONFIGS:
            for kind in (("prose", "names_cribs") if conf == "cribs" else ("prose", "names")):
                for rep in range(10):
                    J.append({"id": f"power_{conf}_{kind}_{rep}", "control": control_id("B3", kind, rep),
                              "conf": conf, "test": f"{conf}|B3", "kind": kind})
        for kind in ("prose", "names"):
            for rep in range(8):
                J.append({"id": f"power_b1p2_{kind}_{rep}", "control": control_id("B1P2", kind, rep),
                          "conf": "base", "test": "base|B1P2", "kind": kind})
    return J


def thresholds():
    return json.loads((KB.OUT / "thresholds.json").read_text())


def run_job(job, ctrl, thr):
    cfg = KB.job_cfg({"use_frozen": True, "conf": job["conf"]})
    seed = KB._seed("adj_" + job["id"])
    c = ctrl["cipher"]
    r = KB.solve(c, cfg, seed=seed, truth=ctrl["plain"])
    r.pop("mapping", None)
    t = thr["tests"][job["test"]]["threshold"]
    rec = {"id": job["id"], "job": job, "cfg": cfg, "control_stats": ctrl["stats"], **r,
           "threshold": t, "above_threshold": bool(r[KB.STAT] > t), "truth_text": ctrl["plain"]}
    rec["coverage"] = KB.word_coverage(r["text"])
    return rec


def done_ids(phase):
    ids = set()
    for f in RUNS.glob(f"{phase}.w*.jsonl"):
        for ln in f.read_text().splitlines():
            if ln.strip():
                try:
                    ids.add(json.loads(ln)["id"])
                except ValueError:
                    pass
    return ids


def load_runs(phase):
    out = []
    for f in sorted(RUNS.glob(f"{phase}.w*.jsonl")):
        for ln in f.read_text().splitlines():
            if ln.strip():
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass
    return out


def run_phase(phase, worker, nworkers):
    RUNS.mkdir(parents=True, exist_ok=True)
    ctrls = frozen_controls()
    thr = thresholds()
    J = jobs(phase)
    done = done_ids(phase)
    out = RUNS / f"{phase}.w{worker}.jsonl"
    mine = [j for i, j in enumerate(J) if i % nworkers == worker and j["id"] not in done]
    print(f"[{phase} w{worker}] {len(mine)} jobs to do ({len(J)} in phase, {len(done)} done)", flush=True)
    for j in mine:
        if (OUT / "STOP").exists():
            print("STOP file found", flush=True)
            return
        t0 = time.time()
        rec = run_job(j, ctrls[j["control"]], thr)
        rec["wall"] = round(time.time() - t0, 1)
        rec["t"] = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(out, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"[{phase} w{worker}] {j['id']}: acc {rec['acc']:.3f} S {rec[KB.STAT]:.3f} (thr {rec['threshold']:.3f}) "
              f"{'PASS' if rec['above_threshold'] else '-'} gap1 {rec['control_stats']['gap1']} "
              f"{rec['wall']:.0f}s  {rec['text'][:50]}", flush=True)


def report(phase="power"):
    R = load_runs(phase)
    thr = thresholds()
    rows = {}
    for r in R:
        j = r["job"]
        rows.setdefault((j["test"], j["kind"]), []).append(r)
    out = {"phase": phase, "n_runs": len(R), "cells": {}, "tests": {}}
    for (test, kind), v in sorted(rows.items()):
        acc = np.array([x["acc"] for x in v])
        s = np.array([x[KB.STAT] for x in v])
        out["cells"][f"{test}|{kind}"] = {
            "n": len(v), "power": float(np.mean([x["above_threshold"] for x in v])),
            "n_above": int(sum(x["above_threshold"] for x in v)),
            "acc_mean": float(acc.mean()), "acc_median": float(np.median(acc)), "acc_max": float(acc.max()),
            "acc_ge_0.8": int((acc >= 0.8).sum()), "S_mean": float(s.mean()), "S_max": float(s.max()),
            "threshold": thr["tests"][test]["threshold"],
            "search_ok": int(sum(x.get("search_ok", False) for x in v)),
            "gap1_mean": float(np.mean([x["control_stats"]["gap1"] for x in v]))}
    for test in sorted({t for t, _ in rows}):
        v = [x for (t, _), xs in rows.items() if t == test for x in xs]
        out["tests"][test] = {"n": len(v), "power": float(np.mean([x["above_threshold"] for x in v])),
                              "acc_mean": float(np.mean([x["acc"] for x in v]))}
    (OUT / f"{phase}_summary.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["tune", "freeze", "smoke", "run", "report", "stats"])
    ap.add_argument("phase", nargs="?")
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--nworkers", type=int, default=1)
    a = ap.parse_args()
    if a.cmd == "tune":
        cmd_tune()
    elif a.cmd == "freeze":
        o = cmd_freeze()
        print(json.dumps({k: o[k] for k in ("frozen_at", "settings", "targets", "control_summary",
                                            "m89_control_summary")}, indent=1))
    elif a.cmd == "smoke":
        run_phase("smoke", 0, 1)
        print(json.dumps(report("smoke"), indent=1))
    elif a.cmd == "run":
        run_phase(a.phase, a.worker, a.nworkers)
    elif a.cmd == "report":
        print(json.dumps(report(a.phase or "power"), indent=1))
    elif a.cmd == "stats":
        print(json.dumps(target_stats(), indent=1))
