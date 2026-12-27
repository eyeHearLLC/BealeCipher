"""M8.51 (ledger H269): re-band the other-language solvers, the number rules, the cycles/isomorphs row
(H134) and the transposition row (H121) at the acceptance rule's family-wise alpha = 0.01, with a Wilson
95% interval on every control rate.

Stages (all resumable; each reads data/derived/reband_alpha01/frozen.json, which must be committed first):

    .venv/bin/python -I beale/m851_reband.py freeze --solvetimes <json>   # writes frozen.json only
    .venv/bin/python -I beale/m851_reband.py otherlang                    # from the stored simulations, seconds
    .venv/bin/python -I beale/m851_reband.py h121                         # regenerates the control cell, ~15 min
    .venv/bin/python -I beale/m851_reband.py h134                         # regenerates the control cell, ~25 min
    .venv/bin/python -I beale/m851_reband.py numbermaps                   # the pinned 37 rules, ~1.6 h (see nm_pinned)
    .venv/bin/python -I beale/m851_reband.py aggregate                    # writes results/reband_alpha01.json
    .venv/bin/python -I beale/m851_reband.py run                          # all stages in order

Use NUMBA_NUM_THREADS=2. One process. Touch data/derived/reband_alpha01/STOP to stop after the current unit.
Nothing here writes outside this workstream's own files; shared modules are imported, never edited.
"""
import json
import math
import os
import sys
import time
import zlib
from pathlib import Path
from statistics import NormalDist

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:      # so that `python -I beale/m851_reband.py` finds the beale package
    sys.path.insert(0, str(ROOT))
DER = ROOT / "data/derived/reband_alpha01"
FROZEN = DER / "frozen.json"
NMDIR = DER / "nm"
RES_JSON = ROOT / "results/reband_alpha01.json"
STOP = DER / "STOP"
N01 = NormalDist()
Z95 = 1.959964

ALPHA = 0.01
CTRL_ALL3 = ["B3", "B1", "B1p2"]

# ---------------------------------------------------------------------------------------- the plan
LANG_ROWS = {  # ledger id -> (language, target key in the stored json, label)
    "H152": ("en", "B1p2_B3", "English, B1 part 2 + B3 (reference)"),
    "H154": ("es", "B3", "Spanish, B3"), "H155": ("fr", "B3", "French, B3"), "H156": ("de", "B3", "German, B3"),
    "H157": ("la", "B3", "Latin, B3"), "H158": ("it", "B3", "Italian, B3"), "H159": ("nl", "B3", "Dutch, B3"),
    "H160": ("es", "B1p2_B3", "Spanish, B1 part 2 + B3"), "H161": ("fr", "B1p2_B3", "French, B1 part 2 + B3"),
    "H162": ("de", "B1p2_B3", "German, B1 part 2 + B3"), "H163": ("la", "B1p2_B3", "Latin, B1 part 2 + B3"),
    "H164": ("it", "B1p2_B3", "Italian, B1 part 2 + B3"), "H165": ("nl", "B1p2_B3", "Dutch, B1 part 2 + B3"),
}
BRIEF_LANG_ROWS = ["H152", "H159", "H161", "H164"]
LEDGER_LANG_B1P2 = "H166"   # B1 part 2 alone, six languages ("no power")

D = ["div%d" % k for k in range(2, 11)]
ROWS = {  # ledger id -> (rules, ciphers, old band)
    "H032": (["mod%d" % m for m in range(20, 41)] + ["mod52"], CTRL_ALL3, "closed"),
    "H033": (["affine24", "affine25", "affine26"], CTRL_ALL3, "closed"),
    "H034": (["last1"], ["B3", "B1"], "closed"),
    "H035": (["last1"], ["B1p2"], "evidence against"),
    "H036": (["last2"], ["B3", "B1"], "closed"),
    "H037": (["last2"], ["B1p2"], "too weak to decide"),
    "H038": (["dsum", "droot", "firstlast"], CTRL_ALL3, "closed"),
    "H039": (["stream2o0", "stream2o1"], ["B3", "B1"], "closed"),
    "H040": (["stream2o0", "stream2o1"], ["B1p2"], "evidence against"),
    "H041": (["stream3o0", "stream3o1", "stream3o2"], CTRL_ALL3, "too weak to decide"),
    "H042": (["rev_doi"], CTRL_ALL3, "closed"),
    "H043": (["div%d" % k for k in range(3, 11)], ["B3"], "closed"),
    "H044": (["div2"], ["B3"], "evidence against"),
    "H045": (["div%d" % k for k in range(6, 11)], ["B1"], "closed"),
    "H046": (["div4", "div5"], ["B1"], "evidence against"),
    "H047": (["div2", "div3"], ["B1"], "too weak to decide"),
    "H048": (["div10"], ["B1p2"], "closed"),
    "H049": (["div8", "div9"], ["B1p2"], "evidence against"),
    "H050": (["div%d" % k for k in range(2, 8)], ["B1p2"], "too weak to decide"),
    "H051": (["diff26", "progminus26", "progplus26"], CTRL_ALL3, "closed"),
}
NM_SEED = 12345            # the original run's seed (null permutations and solver seeds are reused)
NM_N_SHUF = 200            # shuffles per (rule, cipher), the first 24 being the stored ones
NM_N_CTRL = 20             # controls per cell, the first 10 being the stored ones
NM_BUDGET_S = 6600         # wall-clock budget for the number-map rerun
NM_COST_FACTOR = 206       # solves per cell added by the rerun: 176 null + 10 controls x 3
NM_RULES = DER / "nm_rules.json"   # the rule list of the registered run (see nm_pinned)

H134 = {"cell": "scan_B3fit/names_full", "n_ciphers": 120, "reps": 400, "kinds": ["shuffle", "recency_local50"],
        "statistic": "lr_pfw (Westfall-Young over kappa = 0.05, 0.1, 0.2, 0.3; p < alpha rejects)",
        "fpr_cell": "scan_B3fit/iid_letters", "fpr_n_ciphers": 80, "seed_cipher": 851134, "seed_null": 8510000}
H121 = {"scenario": "scan@B3 case A (drift-encoded with an M3 G_scan posterior draw, then numbers transposed)",
        "n": 618, "n_per_kind": 100, "kinds": ["none", "period", "columnar"],
        "nulls": ["shuffle", "block", "stepwalk"], "families": ["all_R", "acf"], "n_cal": 120, "n_null": 600,
        "band_cells": [["block", "acf"], ["stepwalk", "acf"]], "seed": 851121}


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S %Z")


def wilson(k, n, z=Z95):
    if n <= 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - h) / d), min(1.0, (c + h) / d))


def band(rate):
    if rate >= 0.8 - 1e-12:
        return "closed"
    if rate >= 0.5 - 1e-12:
        return "evidence against"
    return "too weak to decide"


def cutoff(b):
    return {"closed": 0.8, "evidence against": 0.5, "too weak to decide": 0.0}[b]


def rate_pack(k, n):
    lo, hi = wilson(k, n)
    r = k / n if n else float("nan")
    b = band(r) if n else "n/a"
    return {"k": int(k), "n": int(n), "rate": round(r, 4), "wilson95": [round(lo, 3), round(hi, 3)], "band": b,
            "interval_supports_band": bool(lo >= cutoff(b) - 1e-12) if n else False}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def need_frozen():
    if not FROZEN.exists():
        sys.exit("frozen.json is missing: run `freeze` and commit it before any computation")
    return json.loads(FROZEN.read_text())


# ---------------------------------------------------------------------------------------- freeze
def plan_dict(solvetimes):
    sums = {}
    for key, (mode, k, s) in solvetimes.items():
        r, tg = key.split("__")
        sums.setdefault(r, {})[tg] = {"mode": mode, "k": k, "t1_s": s}
    order = sorted(sums, key=lambda r: (sum(v["t1_s"] for v in sums[r].values()), r))
    return {
        "workstream": "M8.51 (H269)", "frozen_at": now(), "alpha_family_wise": ALPHA,
        "wilson": "95%, z = 1.959964, on every control rate",
        "band_rule": {"closed": "rate >= 0.80", "evidence against": "0.50 <= rate < 0.80",
                      "too weak to decide": "rate < 0.50",
                      "supported": "a band is 'supported' when the Wilson lower bound is at or above the band's lower cutoff; "
                                   "the band itself is the band of the point estimate",
                      "row": "a ledger row takes the band of its lowest-rate cell (a row is as strong as its weakest cell)"},
        "other_languages": {
            "source": "results/other_languages.json, homophonic.<lang>.<target> (20 genuine simulations, "
                      "20 shuffles of the real cipher, one shuffled copy per simulation); no recomputation of solves",
            "rows": {k: list(v) for k, v in LANG_ROWS.items()}, "brief_rows": BRIEF_LANG_ROWS,
            "family": "primary: one language per row, so family size 1 and z_0.01 = 2.3263 (one-sided); "
                      "sensitivity: Bonferroni over the 6 languages tested per cipher, alpha = 0.01/6, z = 2.9352",
            "statistic": "other_languages.summarize: d = real - mean(20 shuffles), null sd sd_d = sd0*sqrt(1+1/20), "
                         "threshold = z*sd_d",
            "primary_rate": "parametric power as the original defined it (Gaussian genuine side with the shuffle noise "
                            "deconvolved); the band is the band of this number",
            "interval": "Wilson 95% on the empirical count of the 20 simulations whose lift (genuine - one shuffle) "
                        "exceeds the threshold (model-free, conservative because a single-shuffle lift is noisier "
                        "than the 20-shuffle test); and a 5,000-draw bootstrap percentile interval on the parametric power",
            "bootstrap_seed": 851, "check": "at z = 1.645 the module must reproduce the stored power_at_5pct and "
                                            "power_at_5pct_empirical"},
        "number_maps": {
            "family": "50 rules per cipher; family-wise null = max over rules of the leave-one-out z of each shuffle",
            "rows": {k: [v[0], v[1], v[2]] for k, v in ROWS.items()},
            "n_shuffles": NM_N_SHUF, "n_controls": NM_N_CTRL, "ctrl_shuffles_each": 2, "seed": NM_SEED,
            "reuse": "the first 24 shuffles and first 10 controls are the stored ones; shuffles 24..199 use the original "
                     "permutations rng([12345, 7, cipher index, j]) and solver seed base + 17*(j+1); new controls 10..19 use "
                     "rng([12345, 851, cipher index, crc32(rule)]) and solver seeds base + 1000 + i, base + 5000 + 10*i + j",
            "ciphers": CTRL_ALL3 + [], "b2_negative_control": "not rerun (no control band depends on it)",
            "t99_full": "the smallest t on a 0.005 grid with (1 + #{shuffle maxima >= t})/(N+1) + R*(1 - Phi(t)) <= 0.01, "
                        "where N = 200 and R = number of rules of that cipher not rerun (union bound, Gaussian tail)",
            "t99_quantile": "np.quantile of the 200 maxima over the rerun rules at 0.99 (a lower bound for the full family)",
            "primary_threshold": "t99_full",
            "control_z": "z of a control's score against the pooled shuffles of all that cell's controls (2 each), ddof = 1",
            "control_rate": "share of the cell's controls with z > threshold",
            "unrerun_cells": "banded from the stored 10 controls (pooled 20 shuffles) against the same t99_full, Wilson n = 10",
            "real_cells": "the real ciphers are not re-solved; stored real scores are compared with the new 200-shuffle nulls",
            "floor_claim_test": "report 1/(N+1) = 0.00498 against the claimed 0.04, the smallest real corrected p over rerun "
                                "cells, and how many real cells fall below 0.04; corrected p = (1 + #{max >= z_real})/(N+1), "
                                "plus the union-bound addition for rules not rerun as an upper figure",
            "budget_s": NM_BUDGET_S, "order": "rules ascending by the summed single-solve time over the three ciphers "
                                              "(table below), all three ciphers of a rule together; before each rule the run "
                                              "projects elapsed + rule_cost*206*max(1, observed/estimated slowdown) and stops "
                                              "if it exceeds the budget; rules after the stop are 'not rerun'",
            "rule_order": order, "solve_time_s": sums,
            "determinism_check": "recompute stored shuffle j = 0 and j = 23 for mod24, mod26 and affine26 on B3, B1 and B1p2; "
                                 "report whether they match to 1e-9"},
        "h134": {**H134, "alpha": ALPHA, "reject": "p < 0.01 (strict, as the original used p < alpha)",
                 "also_reported": "rejection at p < 0.05 for continuity with the stored 0.925 / 0.900",
                 "band_cells": "the two null kinds; the row band is that of the lower rate",
                 "per_cipher_rng": "default_rng([seed_cipher, i]), resumable",
                 "why_regenerated": "the stored json keeps only rates at 0.05 from 40 ciphers and 100 null samples, not per-cipher p-values"},
        "h121": {**H121, "alpha": ALPHA, "reject": "corrected p < 0.01 and the family maximum at the true period or route "
                                                   "(transposition_test.correct_hit)",
                 "band_cells": "acf family under the block and stepwalk nulls, period and columnar transpositions; the row band is "
                               "that of the lowest of the four rates",
                 "real_cipher": "stored real B3 max z compared with the stored null_max_q99 for each null; no rescoring",
                 "why_regenerated": "the stored json keeps only rates at 0.05 and mean max z of 25 sims, not per-sim p-values"},
        "predevelopment_note": "Before this freeze one solve per number-map cell was timed (for the order and budget), one cell of "
                               "each of H134 and H121 was run once to time it, and the stored files were opened to learn their "
                               "structure. No number from those runs is reported.",
    }


def cmd_freeze(argv):
    if FROZEN.exists():
        sys.exit("frozen.json already exists; refusing to overwrite")
    i = argv.index("--solvetimes")
    st = json.loads(Path(argv[i + 1]).read_text())
    DER.mkdir(parents=True, exist_ok=True)
    FROZEN.write_text(json.dumps(plan_dict(st), indent=1))
    log("wrote", FROZEN)


# ---------------------------------------------------------------------------------------- other languages
def ol_stats(r, z, boot=None):
    """Reproduces other_languages.summarize for threshold multiplier z (one-sided)."""
    sims = r["sims"]
    lift = np.array([s["score"] - s["shuffled_score"] for s in sims])
    shs = np.array([s["shuffled_score"] for s in sims])
    rsh = np.array(r["real_shuffled_scores"])
    return _ol_core(lift, shs, rsh, r["real"]["score"], z)


def _ol_core(lift, shs, rsh, real, z):
    sd0 = float(np.sqrt((rsh.var(ddof=1) + shs.var(ddof=1)) / 2))
    sd_d = sd0 * math.sqrt(1 + 1 / len(rsh))
    mu_g, sd_g = float(lift.mean()), float(lift.std(ddof=1))
    sd_gd = float(math.sqrt(max(sd_g ** 2 - 2 * sd0 ** 2, 0) + sd_d ** 2))
    thr = z * sd_d
    power = float(1 - N01.cdf((thr - mu_g) / max(sd_gd, 1e-9)))
    k = int((lift > thr).sum())
    return {"thr": thr, "sd_d": sd_d, "sd0": sd0, "mu_g": mu_g, "sd_g": sd_g, "sd_gd": sd_gd,
            "power_parametric": power, "k_empirical": k, "n_sims": int(len(lift)),
            "real_minus_shuffled": float(real - rsh.mean()), "real_z": float((real - rsh.mean()) / sd_d)}


def ol_boot(r, z, n_boot=5000, seed=851):
    sims = r["sims"]
    lift = np.array([s["score"] - s["shuffled_score"] for s in sims])
    shs = np.array([s["shuffled_score"] for s in sims])
    rsh = np.array(r["real_shuffled_scores"])
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n_boot):
        i = rng.integers(0, len(lift), len(lift))
        j = rng.integers(0, len(rsh), len(rsh))
        out.append(_ol_core(lift[i], shs[i], rsh[j], r["real"]["score"], z)["power_parametric"])
    return [float(np.quantile(out, 0.025)), float(np.quantile(out, 0.975))]


def cmd_otherlang(fr):
    src = json.loads((ROOT / "results/other_languages.json").read_text())
    hom = src["homophonic"]
    z01 = N01.inv_cdf(1 - ALPHA)
    z01b = N01.inv_cdf(1 - ALPHA / 6)
    rows = {}
    chk = []
    for hid, (lg, tk, label) in LANG_ROWS.items():
        r = hom[lg][tk]
        st = r["summary"]
        c5 = ol_stats(r, 1.645)
        chk.append({"row": hid, "stored_power_at_5pct": st["power_at_5pct"], "recomputed": round(c5["power_parametric"], 3),
                    "stored_empirical": st["power_at_5pct_empirical"],
                    "recomputed_empirical": round(c5["k_empirical"] / c5["n_sims"], 3),
                    "match": abs(st["power_at_5pct"] - c5["power_parametric"]) < 1.5e-3 and
                    abs(st["power_at_5pct_empirical"] - c5["k_empirical"] / c5["n_sims"]) < 1.5e-3})
        a = ol_stats(r, z01)
        b = ol_stats(r, z01b)
        rows[hid] = {
            "label": label, "language": lg, "target": tk, "n": r["n"], "k_symbols": r["k"],
            "old": {"status_power_at_5pct": st["power_at_5pct"], "empirical_at_5pct": st["power_at_5pct_empirical"],
                    "separation_sigma": st["separation_sigma"], "real_z": st["real_z"],
                    "rank_among_genuine": st["real_rank_among_genuine_lifts"]},
            "alpha01_family1": {"z": z01, "power_parametric": round(a["power_parametric"], 4),
                                "power_parametric_boot95": [round(x, 3) for x in ol_boot(r, z01)],
                                "band_parametric": band(a["power_parametric"]),
                                "empirical": rate_pack(a["k_empirical"], a["n_sims"])},
            "alpha01_bonferroni6": {"z": z01b, "power_parametric": round(b["power_parametric"], 4),
                                    "band_parametric": band(b["power_parametric"]),
                                    "empirical": rate_pack(b["k_empirical"], b["n_sims"])},
            "real_cipher_unchanged": {"real_z": round(a["real_z"], 3),
                                      "p_one_sided": round(float(1 - N01.cdf(a["real_z"])), 4),
                                      "exceeds_alpha01_threshold": bool(a["real_z"] > z01)},
        }
    out = {"created": now(), "reproduction_check_at_5pct": chk, "all_checks_match": all(c["match"] for c in chk),
           "rows": rows}
    (DER / "otherlang.json").write_text(json.dumps(out, indent=1))
    log("otherlang done; checks match:", out["all_checks_match"])


# ---------------------------------------------------------------------------------------- H134
def cmd_h134(fr):
    from beale import cycles_isomorphs as CI
    path = DER / "h134.jsonl"
    done = set()
    if path.exists():
        for ln in path.read_text().splitlines():
            if ln.strip():
                j = json.loads(ln)
                done.add((j["cell"], j["i"]))
    sp = CI.b3_scan_params()
    kinds = tuple(H134["kinds"])
    jobs = [(H134["cell"], i) for i in range(H134["n_ciphers"])] + \
           [(H134["fpr_cell"], i) for i in range(H134["fpr_n_ciphers"])]
    t0 = time.time()
    with open(path, "a") as fh:
        for cell, i in jobs:
            if (cell, i) in done:
                continue
            if STOP.exists():
                log("STOP file seen; h134 paused")
                return
            rng = np.random.default_rng([H134["seed_cipher"], i, 0 if cell == H134["cell"] else 1])
            n = 618
            if cell == H134["cell"]:
                pl = CI.b3_like_plaintext(rng, n, "full")
            else:
                pl = rng.choice(26, size=n, p=CI.ENG)
            p = sp[int(rng.integers(len(sp)))]
            c = CI.enc_scan(rng, pl, CI.key_positions(rng, p["L"]), p, p["L"])
            e = CI.power_eval(np.asarray(c), kinds, H134["reps"], H134["seed_null"] + i, False, True)
            fh.write(json.dumps({"cell": cell, "i": i, "distinct": len(set(np.asarray(c).tolist())),
                                 **{kd: {"lr_pfw": e[kd]["lr_pfw"], "xy_pfw": e[kd]["xy_pfw"], "lru_pfw": e[kd]["lru_pfw"]}
                                    for kd in kinds}}) + "\n")
            fh.flush()
            if i % 10 == 0:
                log(f"h134 {cell} {i}  elapsed {time.time() - t0:.0f}s")
    log("h134 done")


def h134_summary():
    path = DER / "h134.jsonl"
    rows = [json.loads(ln) for ln in path.read_text().splitlines() if ln.strip()]
    out = {}
    for cell in (H134["cell"], H134["fpr_cell"]):
        rs = [r for r in rows if r["cell"] == cell]
        d = {"n_ciphers": len(rs)}
        for kd in H134["kinds"]:
            ps = np.array([r[kd]["lr_pfw"] for r in rs])
            d[kd] = {"reject_p<0.01": rate_pack(int((ps < 0.01).sum()), len(ps)),
                     "reject_p<0.05": rate_pack(int((ps < 0.05).sum()), len(ps)),
                     "min_possible_p": round(1 / (H134["reps"] + 1), 5)}
        out[cell] = d
    return out


# ---------------------------------------------------------------------------------------- H121
def cmd_h121(fr):
    from beale import transposition_test as T
    from beale import stats as S
    path = DER / "h121.jsonl"
    done = set()
    if path.exists():
        for ln in path.read_text().splitlines():
            if ln.strip():
                j = json.loads(ln)
                done.add((j["kind"], j["i"]))
    C = S.load_ciphers()
    b3 = np.asarray(C["B3"], np.int64)
    acc, _, _ = T.abc_accepted("B3", b3)
    gscan = [p for m, p in acc if m == "G_scan"]
    n = H121["n"]
    routes = T.make_routes(n)
    nulls = {"shuffle": T.null_shuffle, "block": T.null_block, "stepwalk": T.null_stepwalk_fast}
    fams = tuple(H121["families"])
    t0 = time.time()
    with open(path, "a") as fh:
        for ki, kind in enumerate(H121["kinds"]):
            for i in range(H121["n_per_kind"]):
                if (kind, i) in done:
                    continue
                if STOP.exists():
                    log("STOP file seen; h121 paused")
                    return
                rng = np.random.default_rng([H121["seed"], ki, i])
                if kind == "none":
                    param = None
                else:
                    while True:
                        k2, param = T.random_transposition(rng, n)
                        if k2 == kind:
                            break
                x = T.scan_encode(rng, T.plaintext(rng, n), gscan[int(rng.integers(len(gscan)))])
                if kind != "none":
                    x = T.apply_transposition(x, kind, param)
                tset = T.truth_pairs(n, kind, param)
                r = T.analyse(x, routes, nulls, rng, fams=fams, n_cal=H121["n_cal"], n_null=H121["n_null"])["tests"]
                rec = {"kind": kind, "i": i, "param": param}
                for nn in nulls:
                    for f in fams:
                        t = r[nn][f]
                        rec[f"{nn}/{f}"] = {"p": t["p_corrected"], "max_z": t["max_z"],
                                            "loc": bool(T.correct_hit(t, n, routes, tset)) if kind != "none" else False}
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
                if i % 10 == 0:
                    log(f"h121 {kind} {i}  elapsed {time.time() - t0:.0f}s")
    log("h121 done")


def h121_summary():
    rows = [json.loads(ln) for ln in (DER / "h121.jsonl").read_text().splitlines() if ln.strip()]
    out = {"cells": {}}
    for kind in H121["kinds"]:
        rs = [r for r in rows if r["kind"] == kind]
        out["cells"][kind] = {"n": len(rs)}
        for nn in H121["nulls"]:
            for f in H121["families"]:
                key = f"{nn}/{f}"
                ps = np.array([r[key]["p"] for r in rs])
                loc = np.array([r[key]["loc"] for r in rs])
                d = {"sig_p<0.01": rate_pack(int((ps < 0.01).sum()), len(ps)),
                     "sig_p<0.05": rate_pack(int((ps < 0.05).sum()), len(ps))}
                if kind != "none":
                    d["found_p<0.01_correct_location"] = rate_pack(int(((ps < 0.01) & loc).sum()), len(ps))
                    d["found_p<0.05_correct_location"] = rate_pack(int(((ps < 0.05) & loc).sum()), len(ps))
                out["cells"][kind][key] = d
    # band over the four registered cells
    bc = []
    for kind in ("period", "columnar"):
        for nn, f in H121["band_cells"]:
            bc.append((kind, f"{nn}/{f}", out["cells"][kind][f"{nn}/{f}"]["found_p<0.01_correct_location"]))
    worst = min(bc, key=lambda t: t[2]["rate"])
    out["row_band_cells"] = [{"kind": k, "cell": c, **v} for k, c, v in bc]
    out["row_worst_cell"] = {"kind": worst[0], "cell": worst[1], **worst[2]}
    # the stored real-cipher results against the stored q99 (no rescoring)
    src = json.loads((ROOT / "results/transposition_test.json").read_text())
    real = {}
    for lab in ("B3", "B1_part2", "B1"):
        real[lab] = {}
        for nn, t in src["real"][lab]["tests"].items():
            real[lab][nn] = {f: {"max_z": t[f]["max_z"], "null_max_q99": t[f]["null_max_q99"],
                                 "p_corrected_stored": t[f]["p_corrected"],
                                 "exceeds_q99": bool(t[f]["max_z"] > t[f]["null_max_q99"])}
                             for f in ("all_R", "acf") if f in t}
    out["real_vs_stored_q99"] = real
    return out


# ---------------------------------------------------------------------------------------- number maps
def _nm():
    os.environ.pop("NM_OUTDIR", None)
    from beale import number_maps as nm
    return nm


def nm_cell(nm, ciphers, rule_name, tgt):
    path = NMDIR / f"{rule_name}__{tgt}.json"
    if path.exists():
        return json.loads(path.read_text())
    t_start = time.time()
    stored = json.loads((nm.OUTDIR / f"{rule_name}__{tgt}.json").read_text())
    rule = nm.RULE[rule_name]
    c = ciphers[tgt]
    ti = nm.TARGETS.index(tgt)
    ctx = nm.make_ctx(rule, c)
    mode = ctx["mode"]
    homo = nm.HOMO_SMALL if ctx["k"] <= nm.HOMO_SMALL_MAXK else nm.HOMO
    crc = zlib.crc32(rule_name.encode())
    base = (crc % 10_000) * 1000 + ti
    nulls = list(stored["null"])
    assert len(nulls) == 24
    for j in range(24, NM_N_SHUF):
        cs = list(np.random.default_rng([NM_SEED, 7, ti, j]).permutation(c))
        nulls.append(nm.score_rule(rule, cs, mode, seed=base + 17 * (j + 1), homo=homo)["score"])
    ctrls = [{"score": x["score"], "acc": x["acc"], "null": x["null"], "new": False} for x in stored["controls"]]
    rng = np.random.default_rng([NM_SEED, 851, ti, crc])
    for i in range(len(ctrls), NM_N_CTRL):
        nums, rep = nm.control_cipher(rule, tgt, ctx, rng)
        r = nm.score_rule(rule, nums, mode, seed=base + 1000 + i, homo=homo)
        acc = float(np.mean(np.array([ord(ch) - 97 for ch in r["text"]]) == rep)) if r["text"] else float("nan")
        cn = []
        for j in range(2):
            ns = list(rng.permutation(nums))
            cn.append(nm.score_rule(rule, ns, mode, seed=base + 5000 + 10 * i + j, homo=homo)["score"])
        ctrls.append({"score": r["score"], "acc": acc, "null": cn, "new": True})
    out = {"rule": rule_name, "target": tgt, "mode": mode if rule.kind == "sub" else rule.kind, "k": ctx["k"],
           "L": ctx["L"], "real_score": stored["real"]["score"], "null": nulls, "controls": ctrls,
           "seconds": round(time.time() - t_start, 1)}
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(out))
    tmp.replace(path)
    return out


def determinism_check(nm, ciphers):
    res = []
    for rn in ("mod24", "mod26", "affine26"):
        for tgt in CTRL_ALL3:
            stored = json.loads((nm.OUTDIR / f"{rn}__{tgt}.json").read_text())
            rule = nm.RULE[rn]
            c = ciphers[tgt]
            ti = nm.TARGETS.index(tgt)
            ctx = nm.make_ctx(rule, c)
            mode = ctx["mode"]
            homo = nm.HOMO_SMALL if ctx["k"] <= nm.HOMO_SMALL_MAXK else nm.HOMO
            base = (zlib.crc32(rn.encode()) % 10_000) * 1000 + ti
            for j in (0, 23):
                cs = list(np.random.default_rng([NM_SEED, 7, ti, j]).permutation(c))
                v = nm.score_rule(rule, cs, mode, seed=base + 17 * (j + 1), homo=homo)["score"]
                res.append({"rule": rn, "target": tgt, "j": j, "stored": stored["null"][j], "recomputed": v,
                            "match": abs(v - stored["null"][j]) < 1e-9})
    return res


def nm_pinned(fr):
    """The rule list of the number-map rerun, when data/derived/reband_alpha01/nm_rules.json is present.

    The frozen plan stops the rerun on a wall-clock budget, so how many rules it reaches depends on the
    machine and its load: the registered run of 2026-12-06 reached 37 rules, a rerun on 2026-12-10 reached 38.
    nm_rules.json records the registered run's 37 rules (a prefix of the frozen order) and its stop record.
    With the file present, `numbermaps` reruns exactly those rules without consulting the clock and
    `aggregate` counts exactly those rules as rerun, so every machine reproduces one result. What a rule's
    rerun computes (nm_cell) is the same either way. M8.66 (beale/m866_gaps.py) reran the other 13 rules.
    Without the file the stage behaves as the frozen plan describes (budgeted).
    """
    if not NM_RULES.exists():
        return None
    d = json.loads(NM_RULES.read_text())
    order = fr["number_maps"]["rule_order"]
    if d["rules"] != order[:len(d["rules"])]:
        sys.exit("nm_rules.json: the pinned rules are not a prefix of the frozen rule order")
    return d


def cmd_numbermaps(fr):
    nm = _nm()
    NMDIR.mkdir(parents=True, exist_ok=True)
    ciphers = nm.load_targets()
    chk_path = DER / "nm_determinism.json"
    if not chk_path.exists():
        res = determinism_check(nm, ciphers)
        chk_path.write_text(json.dumps({"checks": res, "all_match": all(r["match"] for r in res)}, indent=1))
        log("determinism check:", all(r["match"] for r in res))
    order = fr["number_maps"]["rule_order"]
    pinned = nm_pinned(fr)
    run_order = pinned["rules"] if pinned else order
    t1 = fr["number_maps"]["solve_time_s"]
    t_begin = time.time()
    est_done = act_done = 0.0
    prog = DER / "nm_progress.json"
    stopped = None
    for rn in run_order:
        cells = [(rn, tg) for tg in CTRL_ALL3]
        todo = [c for c in cells if not (NMDIR / f"{c[0]}__{c[1]}.json").exists()]
        if not todo:
            continue
        est = sum(t1[rn][tg]["t1_s"] for _, tg in todo) * NM_COST_FACTOR
        factor = max(1.0, act_done / est_done) if est_done > 0 else 1.15
        elapsed = time.time() - t_begin
        if not pinned and elapsed + est * factor > NM_BUDGET_S:
            stopped = f"budget: next rule {rn} projected {est * factor:.0f}s with {elapsed:.0f}s used of {NM_BUDGET_S}s"
            break
        if STOP.exists():
            stopped = "STOP file"
            break
        t0 = time.time()
        for _, tg in todo:
            nm_cell(nm, ciphers, rn, tg)
        act_done += time.time() - t0
        est_done += est
        log(f"numbermaps rule {rn} done in {time.time() - t0:.0f}s (est {est:.0f}s); elapsed {time.time() - t_begin:.0f}s")
        prog.write_text(json.dumps({"rules_done": [r for r in order if all((NMDIR / f"{r}__{t}.json").exists() for t in CTRL_ALL3)],
                                    "elapsed_s": time.time() - t_begin, "updated": now()}))
    if stopped:
        log("numbermaps stopped:", stopped)
    if pinned and not stopped:
        # the registered run's stop record, so that the aggregate is the same on every machine
        log(f"numbermaps: the {len(run_order)} pinned rules are done (nm_rules.json); the budget was not consulted")
        (DER / "nm_stop_reason.json").write_text(json.dumps(pinned["registered_stop"]))
        return
    (DER / "nm_stop_reason.json").write_text(json.dumps({"reason": stopped or "all rules done", "at": now()}))


def _z_loo_matrix(arrs):
    """arrs: list of 1-D null score arrays (same length N); returns (N, R) leave-one-out z."""
    N = len(arrs[0])
    out = np.zeros((N, len(arrs)))
    for a, x in enumerate(arrs):
        x = np.asarray(x, float)
        s = x.sum()
        s2 = (x ** 2).sum()
        m = (s - x) / (N - 1)
        v = ((s2 - x ** 2) - (N - 1) * m ** 2) / (N - 2)
        out[:, a] = (x - m) / np.sqrt(np.maximum(v, 1e-300))
    return out


def nm_aggregate(fr):
    nm = _nm()
    stored_report = json.loads((ROOT / "results/number_maps.json").read_text())
    names = [r["name"] for r in stored_report["rules"]]
    out = {"targets": {}, "determinism": json.loads((DER / "nm_determinism.json").read_text()) if (DER / "nm_determinism.json").exists() else None,
           "stop": json.loads((DER / "nm_stop_reason.json").read_text()) if (DER / "nm_stop_reason.json").exists() else None}
    cells = {}
    pinned = nm_pinned(fr)
    for tgt in CTRL_ALL3:
        done = {}
        for rn in names:
            p = NMDIR / f"{rn}__{tgt}.json"
            if p.exists() and (not pinned or rn in pinned["rules"]):
                done[rn] = json.loads(p.read_text())
        rerun = [r for r in names if r in done]
        non = [r for r in names if r not in done]
        N = NM_N_SHUF
        zn = _z_loo_matrix([done[r]["null"] for r in rerun])
        M = zn.max(1)
        t_q = float(np.quantile(M, 0.99))
        t95_q = float(np.quantile(M, 0.95))
        grid = np.arange(2.5, 9.0, 0.005)
        R = len(non)
        t_full = None
        for t in grid:
            tail = (1 + int((M >= t).sum())) / (N + 1) + R * (1 - N01.cdf(t))
            if tail <= 0.01:
                t_full = float(t)
                break
        # Gaussian check of the leave-one-out z tails over rerun rules
        flat = zn.ravel()
        gcheck = {f">{t}": {"observed": round(float((flat > t).mean()), 5), "gaussian": round(1 - N01.cdf(t), 5)}
                  for t in (2.0, 2.5, 3.0, 3.5)}
        stored_t95 = stored_report["targets"][tgt]["T95_maxz"]
        zreal = {}
        preal = {}
        for r in rerun:
            x = np.array(done[r]["null"])
            z = float((done[r]["real_score"] - x.mean()) / x.std(ddof=1))
            zreal[r] = z
            p_emp = (1 + int((M >= z).sum())) / (N + 1)
            preal[r] = {"z": round(z, 3), "p_rerun_family": round(p_emp, 5),
                        "p_upper_union": round(min(1.0, p_emp + R * (1 - N01.cdf(z))), 5),
                        "stored_z": round(stored_report["targets"][tgt]["rules"][r]["z"], 3),
                        "stored_p_corrected_24": stored_report["targets"][tgt]["rules"][r]["p_corrected"]}
        best_real = max(zreal, key=zreal.get) if zreal else None
        out["targets"][tgt] = {
            "n_rules_rerun": len(rerun), "rules_rerun": rerun, "rules_not_rerun": non, "N": N,
            "T99_full": t_full, "T99_quantile_rerun_family": t_q, "T95_quantile_rerun_family": t95_q,
            "stored_T95_24": stored_t95, "null_max_sorted_top5": [round(float(x), 3) for x in np.sort(M)[::-1][:5]],
            "gaussian_tail_check": gcheck, "floor_p": round(1 / (N + 1), 5), "best_real_rule": best_real,
            "real": preal}
        for rn in names:
            if rn in ("poly5", "poly6"):
                continue
            if rn in done:
                d = done[rn]
                cn = np.array([x for c in d["controls"] for x in c["null"]], float)
                zc = np.array([(c["score"] - cn.mean()) / cn.std(ddof=1) for c in d["controls"]])
                rerun_flag = True
            else:
                st = json.loads((nm.OUTDIR / f"{rn}__{tgt}.json").read_text())
                cn = np.array([x for c in st["controls"] for x in c["null"]], float)
                zc = np.array([(c["score"] - cn.mean()) / cn.std(ddof=1) for c in st["controls"]])
                rerun_flag = False
            cells[(rn, tgt)] = {
                "rerun": rerun_flag, "n_controls": int(len(zc)), "ctrl_z_min": round(float(zc.min()), 2),
                "ctrl_z_median": round(float(np.median(zc)), 2), "ctrl_z_max": round(float(zc.max()), 2),
                "full": rate_pack(int((zc > t_full).sum()), len(zc)) if t_full else None,
                "quantile": rate_pack(int((zc > t_q).sum()), len(zc)),
                "stored_power": stored_report["targets"][tgt]["rules"][rn].get("power"),
                "stored_T95": stored_t95}
    out["cells"] = {f"{r}__{t}": v for (r, t), v in cells.items()}
    # rows
    rows = {}
    for hid, (rules, tgts, old) in ROWS.items():
        cs = [(r, t) for r in rules for t in tgts]
        packs = [(r, t, cells[(r, t)]) for r, t in cs]
        worst = min(packs, key=lambda x: (x[2]["full"]["rate"], -x[2]["n_controls"]))
        by_band = {}
        for r, t, c in packs:
            by_band[c["full"]["band"]] = by_band.get(c["full"]["band"], 0) + 1
        supported = sum(1 for r, t, c in packs if c["full"]["interval_supports_band"])
        rows[hid] = {"old_band": old, "rules": rules, "ciphers": tgts, "n_cells": len(packs),
                     "n_cells_rerun": sum(1 for _, _, c in packs if c["rerun"]),
                     "new_band_weakest_cell": worst[2]["full"]["band"],
                     "weakest_cell": {"rule": worst[0], "cipher": worst[1], **worst[2]["full"]},
                     "cells_by_band": by_band, "cells_with_interval_supporting_band": supported,
                     "weakest_cell_under_quantile_threshold": min((c["quantile"] for _, _, c in packs), key=lambda p: p["rate"])}
    out["rows"] = rows
    return out


# ---------------------------------------------------------------------------------------- aggregate
def cmd_aggregate(fr):
    out = {"workstream": "M8.51 (H269)", "frozen": fr["frozen_at"], "aggregated_at": now(), "alpha": ALPHA}
    ol = json.loads((DER / "otherlang.json").read_text())
    out["other_languages"] = ol
    if (DER / "h134.jsonl").exists():
        out["h134"] = h134_summary()
    if (DER / "h121.jsonl").exists():
        out["h121"] = h121_summary()
    if NMDIR.exists() and any(NMDIR.glob("*.json")):
        out["number_maps"] = nm_aggregate(fr)
    RES_JSON.write_text(json.dumps(out, indent=1))
    log("wrote", RES_JSON)


def cmd_run(fr):
    cmd_otherlang(fr)
    cmd_h121(fr)
    cmd_h134(fr)
    cmd_numbermaps(fr)
    cmd_aggregate(fr)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    c = sys.argv[1]
    if c == "freeze":
        return cmd_freeze(sys.argv)
    fr = need_frozen()
    DER.mkdir(parents=True, exist_ok=True)
    {"otherlang": cmd_otherlang, "h134": cmd_h134, "h121": cmd_h121, "numbermaps": cmd_numbermaps,
     "aggregate": cmd_aggregate, "run": cmd_run}[c](fr)


if __name__ == "__main__":
    main()
