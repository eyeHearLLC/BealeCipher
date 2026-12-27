"""M8.79 (H297), H150: power of the frozen M8.9 key-free solver on name-list controls built from real names.

The controls are M8.24's (beale/keyless_adj.py): M8.9's genuine book-cipher encoder with B3's early-word
habit, tuned so each control matches B3's distinct-symbol ratio (0.426) and gap-1 count (168; B1 part 2:
0.685, 81). Only the name-list plaintext changes: keyless_b3.plaintext(..., "names") draws from the arm's
4,000 x 1,000 pool (keyless_b3._NAMES is set in this process), and the names_cribs controls of the cribs
configuration use the same template as keyless_b3.names_with_cribs with the arm's vocabulary.

The encoder's two knobs (alpha, lam) are re-tuned for the arm's names with keyless_adj.tune_shape (the
tuning procedure is unchanged; the names change the letter mix). names_cribs uses the prose settings of
M8.24's tune.json (read only), as M8.9 and M8.24 did. Solver configuration and thresholds:
data/derived/keyless_b3/frozen_config.json and thresholds.json (read only, frozen 2026-12-05). The nulls
(shuffled and fabrication-model B3) do not depend on the plaintext generator, so the thresholds stand
unchanged, and so does B3's own score (same solver, same cipher, same seeds): this module never touches
B3 or B1 part 2.
"""
from __future__ import annotations

import json
import time

import numpy as np

from beale import keyless_adj as KA
from beale import keyless_b3 as KB
from beale import m879_run as R

OUT = R.D / "keyless"


def setup(arm):
    KB._NAMES = (R.name_pool(arm).astype(np.int64), 1000, 4000)
    v = R.vocab(arm, "fab")

    def names_with_cribs(rng, n):
        """keyless_b3.names_with_cribs with the arm's (weighted) vocabulary."""
        entries = []
        while sum(map(len, entries)) < n + 200:
            first, last = v.given_m.pick(rng), v.surnames.pick(rng)
            rel = v.rels.pick(rng)
            rf = v.given_f.pick(rng) if rel in ("wife", "mother", "sister", "daughter") else v.given_m.pick(rng)
            place = v.counties.pick(rng)
            style = int(rng.integers(3))
            if style == 0:
                e = first + last + rel + rf + last + place + "county" + v.states.pick(rng)
            elif style == 1:
                e = first + last + "of" + place + "county"
            else:
                e = first + last + rel + rf + place
            entries.append(NM_letters(e))
        i, j = rng.choice(min(len(entries), max(2, (n // 40))), 2, replace=False)
        entries[i] = NM_letters(v.given_m.pick(rng) + v.surnames.pick(rng) + "ofbedfordcountyvirginia")
        entries[j] = NM_letters(v.given_m.pick(rng) + "buford" + v.rels.pick(rng) + v.given_f.pick(rng) + "buford"
                                + v.counties.pick(rng))
        t = "".join(entries)[:n]
        return np.frombuffer(t.encode(), np.uint8).astype(np.int64) - 97

    KB.names_with_cribs = names_with_cribs
    return KB


def NM_letters(s):
    from beale.m879_names import letters
    return letters(s)


def tuned(arm):
    f = OUT / f"tune_{arm}.json"
    return json.loads(f.read_text()) if f.exists() else {}


def task_kl_tune(arm):
    setup(arm)
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / f"tune_{arm}.json"
    res = tuned(arm)
    m824 = json.loads((KA.OUT / "tune.json").read_text())
    for shape in ("B3", "B1P2"):
        res.setdefault(f"{shape}_prose", m824[f"{shape}_prose"])
        k = f"{shape}_names"
        if k in res:
            continue
        t0 = time.time()
        res[k] = KA.tune_shape(shape, "names", seed=KB._seed(f"adjtune_{shape}_names"), log=R.log)
        R.log(f"kl_tune {arm} {k}: alpha {res[k]['alpha']:.3f} lam_top {res[k]['lam_top']} lam_reach "
              f"{res[k]['lam_reach']} check ratio {res[k]['check_ratio']:.3f} gap1 {res[k]['check_gap1']:.1f} "
              f"({time.time() - t0:.0f}s)")
        f.write_text(json.dumps(res, indent=1))


def jobs():
    J = []
    for conf in KB.CONFIGS:
        kind = "names_cribs" if conf == "cribs" else "names"
        for rep in range(10):
            J.append({"id": f"power_{conf}_{kind}_{rep}", "control": KA.control_id("B3", kind, rep), "conf": conf,
                      "test": f"{conf}|B3", "kind": kind, "shape": "B3", "rep": rep})
    for rep in range(8):
        J.append({"id": f"power_b1p2_names_{rep}", "control": KA.control_id("B1P2", "names", rep), "conf": "base",
                  "test": "base|B1P2", "kind": "names", "shape": "B1P2", "rep": rep})
    return J


def task_kl_power(arm, worker="0", nworkers="1"):
    worker, nworkers = int(worker), int(nworkers)
    setup(arm)
    tn = {k: {**v, "lam_top": v["lam_top"], "lam_reach": v["lam_reach"]} for k, v in tuned(arm).items()}
    thr = KA.thresholds()
    runs = OUT / f"power_{arm}.w{worker}.jsonl"
    done = set()
    for g in OUT.glob(f"power_{arm}.w*.jsonl"):
        done |= {json.loads(x)["id"] for x in g.read_text().splitlines() if x.strip()}
    J = [j for i, j in enumerate(jobs()) if i % nworkers == worker and j["id"] not in done]
    R.log(f"kl_power {arm} w{worker}: {len(J)} jobs to do")
    ctrl_cache = {}
    for j in J:
        if (R.D / "STOP").exists():
            R.log("STOP file found")
            return
        if j["control"] not in ctrl_cache:
            ctrl_cache[j["control"]] = KA.make_control(j["shape"], j["kind"], j["rep"], tn)
        t0 = time.time()
        rec = KA.run_job(j, ctrl_cache[j["control"]], thr)
        rec["wall"] = round(time.time() - t0, 1)
        rec["arm"] = arm
        with open(runs, "a") as f:
            f.write(json.dumps(rec) + "\n")
        R.log(f"kl_power {arm} {j['id']}: acc {rec['acc']:.3f} S {rec[KB.STAT]:.3f} thr {rec['threshold']:.3f} "
              f"{'PASS' if rec['above_threshold'] else '-'} gap1 {rec['control_stats']['gap1']} {rec['wall']:.0f}s")


def summary(arm):
    rows = []
    for g in OUT.glob(f"power_{arm}.w*.jsonl"):
        rows += [json.loads(x) for x in g.read_text().splitlines() if x.strip()]
    out = {}
    for test in sorted({r["job"]["test"] for r in rows}):
        v = [r for r in rows if r["job"]["test"] == test]
        k = sum(r["above_threshold"] for r in v)
        out[test] = {"n": len(v), "n_above": int(k), "power": k / len(v),
                     "wilson95": wilson(k, len(v)), "acc_mean": float(np.mean([r["acc"] for r in v])),
                     "acc_max": float(np.max([r["acc"] for r in v])),
                     "S_max": float(np.max([r[KB.STAT] for r in v])), "threshold": v[0]["threshold"],
                     "kind": v[0]["job"]["kind"]}
    return out


def wilson(k, n, z=1.96):
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [float(max(0, c - h)), float(min(1, c + h))]


def task_kl_report(arm):
    R.save(f"kl_power_{arm}", summary(arm))


# ============================================================================ H153: B1 part 2 + B3, one shared key
# A new configuration of the frozen M8.9 solver (base config) on the 932-number concatenation B1[206:] + B3
# (also B1[207:] + B3, 931 numbers). M8.9 never tested the pair, so its nulls are built here, before any real
# score: 30 order-shuffled copies of B1[206:] + B3 and 30 concatenations of M8.9's fabrication-model sequences
# (fab_B1P2[i] + fab_B3[i], keyless_b3's cache, read only). Threshold rule as M8.9: max over the two nulls of
# (mean + z* sd) and of every null run, z* = 2.576 (family-wise alpha 0.01 over the 2 variants). Controls:
# M8.24's encoder tuned to the pair's shape (ratio 0.379, gap-1 count 213; key length 1.6 n = 1491, M8.9's
# rule), arm name lists, 10 per arm.
SHAPE153 = {"n": 932, "ratio": 0.379, "gap1": 213, "band": [190, 236], "K": 1491}
Z153 = 2.576


def _pair(start=206):
    from beale import stats as S
    C = S.load_ciphers()
    return np.asarray(list(C["B1"][start:]) + list(C["B3"]), np.int64)


def _run153(cipher, job_id, truth=None):
    cfg = KB.job_cfg({"use_frozen": True, "conf": "base"})
    seed = KB._seed("m879_153_" + job_id)
    r = KB.solve(list(map(int, cipher)), cfg, seed=seed, truth=truth)
    r.pop("mapping", None)
    return r


def _append(name, rec):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "a") as f:
        f.write(json.dumps(rec) + "\n")


def _done(name):
    f = OUT / name
    return {json.loads(x)["id"] for x in f.read_text().splitlines() if x.strip()} if f.exists() else set()


def _rows(name):
    f = OUT / name
    return [json.loads(x) for x in f.read_text().splitlines() if x.strip()] if f.exists() else []


def task_kl153_null(worker="0", nworkers="1"):
    worker, nworkers = int(worker), int(nworkers)
    KA.SHAPES["B1P2B3"] = SHAPE153
    fabB3, fabP2 = np.load(KB.OUT / "fab_B3.npy"), np.load(KB.OUT / "fab_B1P2.npy")
    pair = _pair(206)
    J = [("shuf", i) for i in range(30)] + [("fab", i) for i in range(30)]
    name = f"h153_null.w{worker}.jsonl"
    done = set().union(*[_done(f.name) for f in OUT.glob("h153_null.w*.jsonl")]) if OUT.exists() else set()
    for k, (kind, i) in enumerate(J):
        jid = f"h153_null_{kind}_{i}"
        if k % nworkers != worker or jid in done:
            continue
        if kind == "shuf":
            c = np.random.default_rng(KB._seed(jid)).permutation(pair)
        else:
            c = np.concatenate([fabP2[i], fabB3[i]]).astype(np.int64)
        t0 = time.time()
        r = _run153(c, jid)
        _append(name, {"id": jid, "kind": kind, "rep": i, "S": r[KB.STAT], "text": r["text"][:200],
                       "k": int(len(set(c.tolist()))), "wall": round(time.time() - t0, 1)})
        R.log(f"h153 null {jid}: S {r[KB.STAT]:.3f} ({time.time() - t0:.0f}s)")


def h153_threshold():
    rows = [r for f in OUT.glob("h153_null.w*.jsonl") for r in _rows(f.name)]
    parts, thr = {}, -1e9
    for kind in ("shuf", "fab"):
        v = np.array([r["S"] for r in rows if r["kind"] == kind])
        parts[kind] = {"n": int(len(v)), "mean": float(v.mean()), "sd": float(v.std(ddof=1)), "max": float(v.max()),
                       "mean_plus_zstar_sd": float(v.mean() + Z153 * v.std(ddof=1))}
        thr = max(thr, parts[kind]["mean_plus_zstar_sd"], parts[kind]["max"])
    return {"threshold": thr, "z_star": Z153, "nulls": parts}


def task_kl153_tune(arm):
    setup(arm)
    KA.SHAPES["B1P2B3"] = SHAPE153
    f = OUT / f"tune153_{arm}.json"
    if f.exists():
        return
    t0 = time.time()
    res = KA.tune_shape("B1P2B3", "names", seed=KB._seed("m879_adjtune_B1P2B3_names"), log=R.log)
    OUT.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"B1P2B3_names": res}, indent=1))
    R.log(f"kl153_tune {arm}: alpha {res['alpha']:.3f} lam_top {res['lam_top']} lam_reach {res['lam_reach']} "
          f"ratio {res['check_ratio']:.3f} gap1 {res['check_gap1']:.1f} ({time.time() - t0:.0f}s)")


def task_kl153_power(arm, worker="0", nworkers="1"):
    worker, nworkers = int(worker), int(nworkers)
    setup(arm)
    KA.SHAPES["B1P2B3"] = SHAPE153
    tn = json.loads((OUT / f"tune153_{arm}.json").read_text())
    name = f"h153_power_{arm}.w{worker}.jsonl"
    done = set().union(*[_done(f.name) for f in OUT.glob(f"h153_power_{arm}.w*.jsonl")])
    for rep in range(10):
        jid = f"h153_power_{arm}_{rep}"
        if rep % nworkers != worker or jid in done:
            continue
        ctrl = KA.make_control("B1P2B3", "names", rep, tn)
        t0 = time.time()
        r = _run153(ctrl["cipher"], jid, truth=ctrl["plain"])
        _append(name, {"id": jid, "arm": arm, "rep": rep, "S": r[KB.STAT], "acc": r.get("acc"),
                       "text": r["text"][:200], "truth": ctrl["plain"][:200], "stats": ctrl["stats"],
                       "wall": round(time.time() - t0, 1)})
        R.log(f"h153 power {arm} {rep}: acc {r.get('acc', 0):.3f} S {r[KB.STAT]:.3f} ({time.time() - t0:.0f}s)")


def h153_power(arm, thr):
    rows = list({r["id"]: r for f in sorted(OUT.glob(f"h153_power_{arm}.w*.jsonl")) for r in _rows(f.name)}.values())
    k = sum(r["S"] > thr for r in rows)
    return {"n": len(rows), "n_above": int(k), "power": k / max(1, len(rows)), "wilson95": wilson(k, len(rows)),
            "acc_mean": float(np.mean([r["acc"] for r in rows])) if rows else None,
            "acc_max": float(np.max([r["acc"] for r in rows])) if rows else None,
            "S_max": float(np.max([r["S"] for r in rows])) if rows else None}


def task_kl153_report():
    t = h153_threshold()
    out = {"threshold": t, "power": {arm: h153_power(arm, t["threshold"]) for arm in ("A1", "A2")}}
    R.save("h153_pre", out)


def task_kl153_target():
    R.require_frozen()
    fz = json.loads(R.FROZEN.read_text())["H153"]
    thr = fz["threshold"]["threshold"]
    out = {}
    for start in (206, 207):
        for rep in range(2):
            jid = f"h153_target_B1_{start}_B3_{rep}"
            r = _run153(_pair(start), jid)
            out[jid] = {"S": r[KB.STAT], "threshold": thr, "above": bool(r[KB.STAT] > thr), "text": r["text"][:300]}
            R.log(f"h153 target {jid}: S {r[KB.STAT]:.3f} thr {thr:.3f}")
    R.save("h153_target", out)
