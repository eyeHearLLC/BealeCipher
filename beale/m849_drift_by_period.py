"""M8.49 (H267): edition-drift power by imprint period, with pair-clustered intervals.

A re-tabulation of the stored trials of `beale/edition_drift.py` (data/derived/edition_drift/power/trials_*.jsonl).
No trial is rerun. The analysis plan below (FROZEN) is written to data/derived/drift_by_period/frozen.json and
committed before `run` is allowed to compute anything: `run` refuses to start unless frozen.json holds this exact plan.

    .venv/bin/python -m beale.m849_drift_by_period freeze    # writes frozen.json (then commit it)
    .venv/bin/python -m beale.m849_drift_by_period run       # computes results/drift_by_period.json
    .venv/bin/python -m beale.m849_drift_by_period report    # injects the tables into results/drift_by_period.md

One process, no heavy work (10,000 bootstrap draws over at most 115 pairs).
"""
import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import beale.edition_drift as ed  # noqa: E402  (read only: the detection rule, the stored trials, the cell list)

OUT = ROOT / "data/derived/drift_by_period"
FROZEN_F = OUT / "frozen.json"
RESULT_JSON = ROOT / "results/drift_by_period.json"
RESULT_MD = ROOT / "results/drift_by_period.md"
TABLES_MD = OUT / "tables.md"

BINS = ["to1749", "1750-1799", "1800-1849", "1850-1885"]
BIN_YEARS = {"to1749": (0, 1749), "1750-1799": (1750, 1799), "1800-1849": (1800, 1849), "1850-1885": (1850, 1885)}
STORED_BIN = {"to1749": "1640-1749", "1750-1799": "1750-1799", "1800-1849": "1800-1849", "1850-1885": "1850-1885"}
AGGREGATES = {"to1799": ["to1749", "1750-1799"], "from1800": ["1800-1849", "1850-1885"],
              "to1849": ["to1749", "1750-1799", "1800-1849"], "pooled_keyed": list(BINS)}
GROUPS = BINS + list(AGGREGATES)
TARGETS = list(ed.TARGETS)  # B3, B1_part2
CELLS = ["/".join(c) for c in ed.CELLS]  # same|period / prose|names / 0|doi ("doi" = Beale's own slip rate 0.062)
HEADLINE = "period/names/doi"

FROZEN = {
    "workstream": "M8.49",
    "hypothesis": "H267",
    "question": ("Do the end-to-end detection rates of the edition-drift power test (B3- and B1-part-2-shaped keys, "
                 "2 x 2 x 2 cells) change with the imprint period of the period edition, and how wide are the "
                 "intervals once the four trials of a matched pair are treated as one cluster?"),
    "inputs": {
        "trials": "data/derived/edition_drift/power/trials_part0of2.jsonl and trials_part1of2.jsonl (1,512 trial units; read through edition_drift.read_trials)",
        "pairs": "data/derived/edition_drift/pairs.json (imprint year of the period edition per pair)",
        "published": "results/edition_drift.json (power tables, used only for the reproduction check)",
        "detection_rule": ("edition_drift.detected(cell, target): z >= 7.0 on either hyphen convention, or rank <= 3 "
                           "and refinement gain >= 3.71 (B3) / 3.59 (B1 part 2), at the best start within +-12 of the true start; "
                           "unchanged, imported"),
    },
    "strata": {
        "unit": "matched pair (period edition + Gutenberg copy); the pair is the cluster",
        "imprint_period_of_the_period_edition": {"to1749": "year <= 1749 (stored bin 1640-1749)", "1750-1799": "1750-1799",
                                                 "1800-1849": "1800-1849", "1850-1885": "1850-1885"},
        "year_source": "pairs.json period.year; must equal the stored period_bin or the run stops",
        "aggregates": {"to1799": "to1749 + 1750-1799", "from1800": "1800-1849 + 1850-1885",
                       "to1849": "to1749 + 1750-1799 + 1800-1849", "pooled_keyed": "all four = the published headline pool"},
        "stratum": "keyed pairs only (Evans-TCP, ECCO-TCP, DocSouth, Wright edited); the 137 uncorrected-OCR pairs are not an imprint-period stratum and are left out",
        "trials_primary_arm_A": "units 0-3 of every pair and target (4 per pair; 256 per target for editions to 1799, 460 for the pool, 44 for 1800-1849). Same trials as the published pooled table",
        "trials_sensitivity_arm_B": "1800-1849 only: all 12 units of its 11 pairs (132 per target), as the published by-period row",
    },
    "cells": {"copy": ["same", "period"], "plaintext": ["prose", "names"], "slips": {"0": 0.0, "doi": 0.062},
              "headline_cell": HEADLINE, "targets": TARGETS},
    "statistics": {
        "rate": "k/n pooled over the trials of the pairs in the group (aggregates weight pairs by their trials, as the published pool does)",
        "interval_wilson": "Wilson score 95% interval on trials (the published treatment's intervals were exact binomial; the brief asks for Wilson), z = 1.959964",
        "interval_clustered": {
            "method": "pair-clustered percentile bootstrap, 95% = 2.5 and 97.5 percentiles of the resampled rates",
            "draws": 10000, "seed": 2026120649,
            "resampling": "pairs with replacement within each of the four imprint strata (the design drew its pairs per stratum), all of a pair's trials kept together; one set of draws is shared by all cells and both targets (common random numbers), so differences between cells and strata are paired; an aggregate is recomputed from the same draws",
            "rng": "numpy.random.default_rng(seed); for each draw set the strata are drawn in the order to1749, 1750-1799, 1800-1849, 1850-1885 as integers(0, n_pairs, size=(draws, n_pairs))",
        },
        "interval_conservative": "[min(clustered lower, Wilson lower), max(clustered upper, Wilson upper)]: stops a bootstrap that is degenerate near 0 or 1 from being narrower than the trial-level interval; every decision rule below uses this one",
        "design_effect": "DEFF = bootstrap variance of the rate / (p(1-p)/n), reported where 0 < p < 1",
        "pair_profile": "for the headline cell, pairs with 0 / 1-3 / all 4 of their trials detected",
        "leave_one_pair_out": "headline cell, 1800-1849 and every other stratum: min and max rate when each pair in turn is dropped (descriptive)",
        "differences": "paired clustered bootstrap (same draws) of rate(first) - rate(second) for 1800-1849 minus to1799, 1850-1885 minus to1799, 1850-1885 minus 1800-1849, per target and cell; 'differs' if the 95% percentile interval excludes 0; no multiplicity adjustment, descriptive",
    },
    "too_thin_rule": "a group with fewer than 10 pairs is 'too thin': its numbers are printed with the flag and are not used by any decision rule",
    "bands": ("acceptance_rule.md C on the rate: >= 0.80 closed, 0.50-0.80 evidence against, < 0.50 too weak to decide. "
              "A cell's band is 'determined' when the whole conservative interval sits inside one band; otherwise it is reported as 'straddles' with the bands it touches. The point-estimate band is shown beside it"),
    "decision_rules": {
        "D1_headline_moves_materially": {
            "reference": "the pooled_keyed headline cell rate for the target (published 0.443 for B3, about 0.07 for B1 part 2)",
            "groups_tested": ["to1749", "1750-1799", "1800-1849", "1850-1885", "to1799", "from1800", "to1849"],
            "material_for_a_group": ("not too thin AND |rate(group) - rate(pooled)| >= delta AND the pooled rate lies outside the group's conservative interval; "
                                     "delta = 0.10 for B3 and 0.04 for B1 part 2 (4 points is more than the half width of the published B1-part-2 interval, 0.025, and over half of that rate; chosen knowing the audit's 0.30 and 0.03, so it is not blind to them)"),
            "headline_moves_materially": "true for a target if at least one tested group is material; the answer is given per target and names the groups",
            "band_change": "also reported: whether a group's point-estimate band, and its determined band, differ from the pooled headline cell's",
        },
        "D2_which_strata_the_claim_may_use": {
            "figure_usable": "a group's headline-cell rate may be quoted as 'power for a key numbered on an edition of that period' iff the group is not too thin and its band is determined",
            "pooled_sentence": "the pooled 0.44 / 0.07 sentence of the verdict and page may stay as written iff D1 is false for that target; if D1 is true it has to be restated by period, naming the groups above, and may say 'pooled over printings up to 1885' only with that qualification",
            "key_printed_before_1822": "the figure to quote for a key numbered on a book printed before 1822 is the to1849 aggregate (to1799 and 1800-1849 are shown beside it); 1850-1885 is not relevant to a 1822 key",
        },
    },
    "reproduction_check": {
        "R1": "to1799, cell period/names/doi, arm A: 77/256 for B3 and 7/256 for B1 part 2 (the audit's figures, results/methods_audit.md section 3)",
        "R2": "pooled_keyed, all 8 cells, both targets, arm A: k and n equal results/edition_drift.json power[target]['keyed']['cells'][cell]['detected']",
        "R3": "each stored period row (keyed_1640-1749, 1750-1799, 1850-1885 with arm A; keyed_1800-1849 with arm B): all 8 cells, both targets, k and n equal the published ones",
        "if_it_fails": "say so, list every cell that differs, and do not quote an audit figure",
    },
    "not_done": ["no trial is rerun", "no real cipher is scored", "thresholds of the detection rule are not re-estimated (M8.52 does the gain threshold by book size)"],
}


def jdump(obj, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, sort_keys=False) + "\n")


def plan_hash():
    return hashlib.sha256(json.dumps(FROZEN, sort_keys=True).encode()).hexdigest()


def git_head():
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              timeout=20).stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


def cmd_freeze(_args):
    if FROZEN_F.exists():
        old = json.loads(FROZEN_F.read_text())
        if old.get("plan_sha256") == plan_hash():
            print("frozen.json already holds this plan:", old["frozen_at"])
            return
        print("frozen.json holds a different plan; refusing to overwrite (record a dated deviation instead)")
        sys.exit(2)
    rec = {"frozen_at": datetime.now().isoformat(timespec="seconds"), "git_head_at_freeze": git_head(),
           "plan_sha256": plan_hash(), "plan": FROZEN}
    jdump(rec, FROZEN_F)
    print("wrote", FROZEN_F, rec["frozen_at"])


# ------------------------------------------------------------------------------------------------- statistics
def wilson(k, n, z=1.959964):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [float(c - h), float(c + h)]


def band(p):
    return "closed" if p >= 0.80 else "evidence against" if p >= 0.50 else "too weak to decide"


def interval_band(lo, hi):
    """The band when the whole interval sits inside one band, else 'straddles ...'."""
    b_lo, b_hi = band(lo), band(hi)
    if b_lo == b_hi:
        return b_lo, True
    order = ["too weak to decide", "evidence against", "closed"]
    return "straddles " + " / ".join(order[order.index(b_lo):order.index(b_hi) + 1]), False


# ------------------------------------------------------------------------------------------------- data
def load_pairs():
    P = json.loads((ed.OUT / "pairs.json").read_text())["pairs"]
    by = {}
    for p in P:
        by.setdefault((p["period"]["doc"], p["gutenberg"]["id"]), []).append(p)
    return by


def bin_of_year(y):
    for b, (lo, hi) in BIN_YEARS.items():
        if lo <= y <= hi:
            return b
    return None


def collect(rows, units):
    """-> {target: {bin: {"pairs": [pair ids], "k": {cell: array}, "n": array, "years": [...], "docs": [...]}}} (keyed only)."""
    pairs_meta = load_pairs()
    data = {}
    for t in TARGETS:
        data[t] = {}
        by_pair = {}
        for r in rows:
            if r["target"] != t or r["stratum"] != "keyed" or not units(r):
                continue
            by_pair.setdefault(r["pair"], []).append(r)
        for b in BINS:
            ids, ks, ns, years, docs, works = [], {c: [] for c in CELLS}, [], [], [], []
            for pid in sorted(by_pair):
                rs = by_pair[pid]
                cand = pairs_meta[(rs[0]["doc"], rs[0]["pg"])]
                assert len(cand) == 1, ("pair is not unique", rs[0]["doc"], rs[0]["pg"])
                y = cand[0]["period"]["year"]
                yb = bin_of_year(y)
                assert STORED_BIN[yb] == rs[0]["period_bin"], ("imprint year and stored period_bin disagree", rs[0]["doc"], y, rs[0]["period_bin"])
                if yb != b:
                    continue
                ids.append(pid)
                ns.append(len(rs))
                years.append(y)
                docs.append(rs[0]["doc"])
                works.append(cand[0]["work"])
                for c in CELLS:
                    ks[c].append(sum(ed.detected(r["cells"][c], t) for r in rs))
            data[t][b] = {"pairs": ids, "years": years, "docs": docs, "works": works,
                          "n": np.array(ns, int), "k": {c: np.array(v, int) for c, v in ks.items()}}
    return data


def group_members(g):
    return [g] if g in BINS else AGGREGATES[g]


def group_counts(data_t, g, cell):
    ms = group_members(g)
    k = sum(int(data_t[b]["k"][cell].sum()) for b in ms)
    n = sum(int(data_t[b]["n"].sum()) for b in ms)
    pairs = sum(len(data_t[b]["pairs"]) for b in ms)
    return k, n, pairs


def bootstrap(data_t, draws, seed):
    """Per-draw (K, N) sums for every bin and cell, pairs resampled within bin. Same draws for every cell."""
    rng = np.random.default_rng(seed)
    res = {}
    for b in BINS:
        m = len(data_t[b]["pairs"])
        idx = rng.integers(0, m, size=(draws, m))
        N = data_t[b]["n"][idx].sum(axis=1).astype(float)
        res[b] = {"N": N, "K": {c: data_t[b]["k"][c][idx].sum(axis=1).astype(float) for c in CELLS}}
    return res


def boot_rate(bs, g, cell):
    ms = group_members(g)
    K = sum(bs[b]["K"][cell] for b in ms)
    N = sum(bs[b]["N"] for b in ms)
    return K / N


def pct(x):
    return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]


def loo_range(data_t, g, cell):
    ms = group_members(g)
    ks, ns = [], []
    for b in ms:
        ks += list(data_t[b]["k"][cell])
        ns += list(data_t[b]["n"])
    ks, ns = np.array(ks), np.array(ns)
    if len(ks) < 2:
        return [None, None]
    r = [(ks.sum() - ks[i]) / (ns.sum() - ns[i]) for i in range(len(ks))]
    return [round(float(min(r)), 3), round(float(max(r)), 3)]


def analyse_arm(data, draws, seed, groups):
    """Everything per target x group x cell for one trial arm."""
    out = {}
    for t in TARGETS:
        dt = data[t]
        bs = bootstrap(dt, draws, seed)
        out[t] = {"groups": {}, "differences": {}}
        for g in groups:
            ent = {"pairs": group_counts(dt, g, CELLS[0])[2], "members": group_members(g), "cells": {}}
            ent["too_thin"] = ent["pairs"] < 10
            for c in CELLS:
                k, n, _ = group_counts(dt, g, c)
                p = k / n
                w = wilson(k, n)
                br = boot_rate(bs, g, c)
                cl = pct(br)
                cons = [min(cl[0], w[0]), max(cl[1], w[1])]
                var_boot = float(np.var(br, ddof=1))
                var_bin = p * (1 - p) / n if 0 < p < 1 else None
                bnd, det = interval_band(cons[0], cons[1])
                ent["cells"][c] = {
                    "k": k, "n": n, "p": round(p, 4), "wilson95": [round(x, 4) for x in w],
                    "clustered95": [round(x, 4) for x in cl], "conservative95": [round(x, 4) for x in cons],
                    "deff": round(var_boot / var_bin, 2) if var_bin else None,
                    "band_point": band(p), "band_interval": bnd, "band_determined": det}
            hk = ent["cells"][HEADLINE]
            prof = {"zero": 0, "some": 0, "all": 0}
            for b in group_members(g):
                for kk, nn in zip(dt[b]["k"][HEADLINE], dt[b]["n"]):
                    prof["zero" if kk == 0 else "all" if kk == nn else "some"] += 1
            hk["pair_profile_zero_some_all"] = [prof["zero"], prof["some"], prof["all"]]
            hk["leave_one_pair_out_range"] = loo_range(dt, g, HEADLINE)
            out[t]["groups"][g] = ent
        # paired differences between strata and aggregates
        for first, second in (("1800-1849", "to1799"), ("1850-1885", "to1799"), ("1850-1885", "1800-1849")):
            if first not in out[t]["groups"] or second not in out[t]["groups"]:
                continue  # arm B holds the four strata only
            dd = {}
            for c in CELLS:
                d = boot_rate(bs, first, c) - boot_rate(bs, second, c)
                pt = out[t]["groups"][first]["cells"][c]["p"] - out[t]["groups"][second]["cells"][c]["p"]
                ci = pct(d)
                dd[c] = {"diff": round(pt, 4), "clustered95": [round(x, 4) for x in ci], "differs": bool(ci[0] > 0 or ci[1] < 0)}
            out[t]["differences"][f"{first} minus {second}"] = dd
    return out


def decisions(armA):
    out = {}
    delta = {"B3": 0.10, "B1_part2": 0.04}
    for t in TARGETS:
        G = armA[t]["groups"]
        ref = G["pooled_keyed"]["cells"][HEADLINE]
        rows, material = {}, []
        for g in ["to1749", "1750-1799", "1800-1849", "1850-1885", "to1799", "from1800", "to1849"]:
            e = G[g]
            c = e["cells"][HEADLINE]
            if e["too_thin"]:
                rows[g] = {"too_thin": True}
                continue
            diff = c["p"] - ref["p"]
            outside = bool(ref["p"] < c["conservative95"][0] or ref["p"] > c["conservative95"][1])
            mat = bool(abs(diff) >= delta[t] and outside)
            if mat:
                material.append(g)
            rows[g] = {"p": c["p"], "diff_from_pooled": round(diff, 4), "pooled_outside_conservative_interval": outside,
                       "material": mat, "band_point": c["band_point"], "band_interval": c["band_interval"],
                       "band_determined": c["band_determined"],
                       "band_point_differs_from_pooled": c["band_point"] != ref["band_point"],
                       "figure_usable": bool(c["band_determined"]), "n_pairs": e["pairs"]}
        out[t] = {"delta": delta[t], "pooled_rate": ref["p"], "pooled_band_point": ref["band_point"],
                  "pooled_band_interval": ref["band_interval"], "groups": rows,
                  "headline_moves_materially": bool(material), "material_groups": material,
                  "pooled_sentence_may_stay": not material}
    return out


def reproduction(armA, armB, rows):
    pub = json.loads((ROOT / "results/edition_drift.json").read_text())["power"]
    rep = {"R1": {}, "R2": {"cells_checked": 0, "mismatches": []}, "R3": {"cells_checked": 0, "mismatches": []}}
    for t, want in (("B3", 77), ("B1_part2", 7)):
        c = armA[t]["groups"]["to1799"]["cells"][HEADLINE]
        rep["R1"][t] = {"k": c["k"], "n": c["n"], "expected": f"{want}/256", "ok": bool(c["k"] == want and c["n"] == 256)}
    for t in TARGETS:
        for cell in CELLS:
            c = armA[t]["groups"]["pooled_keyed"]["cells"][cell]
            d = pub[t]["keyed"]["cells"][cell]["detected"]
            rep["R2"]["cells_checked"] += 1
            if (c["k"], c["n"]) != (d["k"], d["n"]):
                rep["R2"]["mismatches"].append({"target": t, "cell": cell, "mine": [c["k"], c["n"]], "published": [d["k"], d["n"]]})
        for b in BINS:
            src = armB if b == "1800-1849" else armA
            for cell in CELLS:
                c = src[t]["groups"][b]["cells"][cell]
                d = pub[t]["keyed_" + STORED_BIN[b]]["cells"][cell]["detected"]
                rep["R3"]["cells_checked"] += 1
                if (c["k"], c["n"]) != (d["k"], d["n"]):
                    rep["R3"]["mismatches"].append({"target": t, "stratum": b, "cell": cell, "mine": [c["k"], c["n"]], "published": [d["k"], d["n"]]})
    rep["all_ok"] = bool(all(v["ok"] for v in rep["R1"].values()) and not rep["R2"]["mismatches"] and not rep["R3"]["mismatches"])
    return rep


def cmd_run(_args):
    if not FROZEN_F.exists():
        print("frozen.json is missing: run `freeze` and commit it first")
        sys.exit(2)
    fz = json.loads(FROZEN_F.read_text())
    if fz.get("plan_sha256") != plan_hash():
        print("the plan in this module differs from frozen.json; record a dated deviation instead of editing the plan")
        sys.exit(2)
    st = FROZEN["statistics"]["interval_clustered"]
    draws, seed = st["draws"], st["seed"]
    rows = ed.read_trials()
    assert len(rows) == 1512, len(rows)
    dataA = collect(rows, lambda r: r["unit"] < ed.UNITS_PER_PAIR)
    dataB = collect(rows, lambda r: True)
    armA = analyse_arm(dataA, draws, seed, GROUPS)
    armB = analyse_arm(dataB, draws, seed, ["1800-1849"] + [b for b in BINS if b != "1800-1849"])
    # arm B keeps the three other strata at 4 units (stored rows have 4 only), so only 1800-1849 differs from arm A
    rep = reproduction(armA, armB, rows)
    dec = decisions(armA)
    pairs_table = {b: {"pairs": len(dataA["B3"][b]["pairs"]), "years": [min(dataA["B3"][b]["years"]), max(dataA["B3"][b]["years"])],
                       "trials_per_target_arm_A": int(dataA["B3"][b]["n"].sum()),
                       "trials_per_target_arm_B": int(dataB["B3"][b]["n"].sum()),
                       "distinct_works": len(set(dataA["B3"][b]["works"])),
                       "years_of_pairs": sorted(dataA["B3"][b]["years"])} for b in BINS}
    res = {"status": "done", "written": datetime.now().isoformat(timespec="seconds"), "frozen_at": fz["frozen_at"],
           "plan_sha256": fz["plan_sha256"], "git_head_at_freeze": fz["git_head_at_freeze"],
           "bootstrap": {"draws": draws, "seed": seed}, "strata_pairs": pairs_table, "cells": CELLS, "headline_cell": HEADLINE,
           "reproduction": rep, "arm_A": armA, "arm_B_1800_1849_all_12_units": {t: armB[t]["groups"]["1800-1849"] for t in TARGETS}, "decisions": dec}
    jdump(res, RESULT_JSON)
    jdump(res, OUT / "run_result_copy.json")
    print("wrote", RESULT_JSON)
    print(json.dumps(rep, indent=1))


# ------------------------------------------------------------------------------------------------- report tables
def f(x):
    return "n/a" if x is None else f"{x:.2f}"


def fi(iv):
    return f"{iv[0]:.2f}-{iv[1]:.2f}"


def cell_label(c):
    a, b, s = c.split("/")
    return f"{'same Gutenberg copy' if a == 'same' else 'period edition'}, {'prose' if b == 'prose' else 'name list'}, slips {'0' if s == '0' else '0.062'}"


def tables(res):
    A = res["arm_A"]
    L = []
    names = {"to1749": "to 1749", "1750-1799": "1750-1799", "1800-1849": "1800-1849", "1850-1885": "1850-1885",
             "to1799": "editions to 1799", "from1800": "1800-1885", "to1849": "editions to 1849", "pooled_keyed": "pooled (published headline)"}
    L.append("**Pairs and trials per stratum** (arm A: 4 trials per pair and target)\n")
    L.append("| Stratum | Pairs | Distinct works | Imprint years | Trials per target | Too thin (< 10 pairs) |")
    L.append("|---|---|---|---|---|---|")
    for b in BINS:
        s = res["strata_pairs"][b]
        L.append(f"| {names[b]} | {s['pairs']} | {s['distinct_works']} | {s['years'][0]}-{s['years'][1]} | {s['trials_per_target_arm_A']} | {'yes' if s['pairs'] < 10 else 'no'} |")
    for g in AGGREGATES:
        e = A["B3"]["groups"][g]
        L.append(f"| {names[g]} | {e['pairs']} | | | {e['cells'][HEADLINE]['n']} | {'yes' if e['too_thin'] else 'no'} |")
    L.append("")
    for t, tl in (("B3", "B3-shaped cipher (618 numbers), gain threshold 3.71"), ("B1_part2", "B1-part-2-shaped cipher (314 numbers), gain threshold 3.59")):
        L.append(f"**Headline cell (period edition, name list, Beale slips 0.062), {tl}.** Rate k/n, Wilson 95% on trials, pair-clustered 95% (bootstrap), conservative interval used by the rules, design effect, band.\n")
        L.append("| Stratum | Pairs | k/n | Rate | Wilson | Clustered | Conservative | DEFF | Band (point) | Band (interval) | Pairs with 0 / some / all 4 | Leave-one-pair-out |")
        L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for g in GROUPS:
            e = A[t]["groups"][g]
            c = e["cells"][HEADLINE]
            flag = " (too thin)" if e["too_thin"] else ""
            lo = c["leave_one_pair_out_range"]
            L.append(f"| {names[g]}{flag} | {e['pairs']} | {c['k']}/{c['n']} | {f(c['p'])} | {fi(c['wilson95'])} | {fi(c['clustered95'])} | {fi(c['conservative95'])} | "
                     f"{f(c['deff'])} | {c['band_point']} | {c['band_interval']} | {' / '.join(map(str, c['pair_profile_zero_some_all']))} | {f(lo[0])}-{f(lo[1])} |")
        L.append("")
        L.append(f"**All eight cells, {tl}.** Rate (conservative interval); trials as above.\n")
        hdr = "| Cell | " + " | ".join(names[g] for g in GROUPS) + " |"
        L.append(hdr)
        L.append("|---|" + "---|" * len(GROUPS))
        for c in CELLS:
            L.append(f"| {cell_label(c)} | " + " | ".join(
                f"{f(A[t]['groups'][g]['cells'][c]['p'])} ({fi(A[t]['groups'][g]['cells'][c]['conservative95'])})" for g in GROUPS) + " |")
        L.append("")
        L.append("Paired differences in the headline cell (clustered 95%):\n")
        L.append("| Difference | Rate difference | Clustered 95% | Differs from 0 |")
        L.append("|---|---|---|---|")
        for k, v in A[t]["differences"].items():
            d = v[HEADLINE]
            L.append(f"| {k} | {d['diff']:+.2f} | {d['clustered95'][0]:+.2f} to {d['clustered95'][1]:+.2f} | {'yes' if d['differs'] else 'no'} |")
        L.append("")
    L.append("**Sensitivity, arm B (1800-1849 with all 12 units per pair, 132 trials per target; the published by-period row)**\n")
    L.append("| Target | k/n headline cell | Rate | Wilson | Clustered | Conservative | DEFF |")
    L.append("|---|---|---|---|---|---|---|")
    for t in TARGETS:
        c = res["arm_B_1800_1849_all_12_units"][t]["cells"][HEADLINE]
        L.append(f"| {t} | {c['k']}/{c['n']} | {f(c['p'])} | {fi(c['wilson95'])} | {fi(c['clustered95'])} | {fi(c['conservative95'])} | {f(c['deff'])} |")
    L.append("")
    L.append("**Decision rules (D1) applied to the headline cell**\n")
    for t in TARGETS:
        d = res["decisions"][t]
        L.append(f"{t}: pooled rate {d['pooled_rate']:.3f} ({d['pooled_band_point']}); delta {d['delta']:.2f}; headline moves materially: **{'yes' if d['headline_moves_materially'] else 'no'}**"
                 + (f" ({', '.join(d['material_groups'])})" if d["material_groups"] else "") + ".\n")
        L.append("| Group | Pairs | Rate | Difference from pooled | Pooled outside conservative interval | Material | Band (point) | Band (interval) | Figure usable (band determined) |")
        L.append("|---|---|---|---|---|---|---|---|---|")
        for g, r in d["groups"].items():
            if r.get("too_thin"):
                L.append(f"| {names[g]} | too thin | | | | | | | |")
                continue
            L.append(f"| {names[g]} | {r['n_pairs']} | {f(r['p'])} | {r['diff_from_pooled']:+.2f} | {'yes' if r['pooled_outside_conservative_interval'] else 'no'} | "
                     f"{'yes' if r['material'] else 'no'} | {r['band_point']} | {r['band_interval']} | {'yes' if r['figure_usable'] else 'no'} |")
        L.append("")
    rp = res["reproduction"]
    L.append("**Reproduction check**\n")
    L.append(f"- R1 (editions to 1799, period edition / name list / slips 0.062): B3 {rp['R1']['B3']['k']}/{rp['R1']['B3']['n']} (expected 77/256, {'ok' if rp['R1']['B3']['ok'] else 'FAILED'}); "
             f"B1 part 2 {rp['R1']['B1_part2']['k']}/{rp['R1']['B1_part2']['n']} (expected 7/256, {'ok' if rp['R1']['B1_part2']['ok'] else 'FAILED'}).")
    L.append(f"- R2 (pooled keyed table, {rp['R2']['cells_checked']} cells): {len(rp['R2']['mismatches'])} mismatches against `results/edition_drift.json`.")
    L.append(f"- R3 (four stored period rows, {rp['R3']['cells_checked']} cells): {len(rp['R3']['mismatches'])} mismatches.")
    for m in rp["R2"]["mismatches"] + rp["R3"]["mismatches"]:
        L.append(f"  - {m}")
    return "\n".join(L) + "\n"


def cmd_report(_args):
    res = json.loads(RESULT_JSON.read_text())
    tb = tables(res)
    TABLES_MD.write_text(tb)
    md = RESULT_MD.read_text()
    a, b = "<!-- TABLES:start -->", "<!-- TABLES:end -->"
    if a not in md or b not in md:
        print("markers missing in", RESULT_MD, "; tables are in", TABLES_MD)
        return
    i, j = md.index(a) + len(a), md.index(b)
    RESULT_MD.write_text(md[:i] + "\n\n" + tb + "\n" + md[j:])
    print("tables injected")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["freeze", "run", "report"])
    a = ap.parse_args(argv)
    {"freeze": cmd_freeze, "run": cmd_run, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
