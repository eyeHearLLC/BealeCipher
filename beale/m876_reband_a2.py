"""M8.76 (H294): re-band the earlier slipped-key pipelines (M8.57, M8.67, M8.69, M8.73) under Amendment 3's slip-tolerant A2.

Each pipeline's frozen flag rule is applied, through its own module, to its own stored planted rows (M8.57's 7,200 trials,
replanted draw for draw by every pipeline). Claim = flagged and A2 met by
    frozen  the frozen A2 by the flagged route, as the pipeline stored it (must reproduce the stored claim counts);
    check   the M8.75 check (data/derived/slip_a2/frozen.json: lat_slide|ext, mark 3.0) on the encoder's stream;
    either  frozen or check;
    either_refonly (secondary) frozen, or the check on a refined-route flag only.
The check fits on every start of the stream, so its result depends only on the encoder's stream and the planted cipher: M8.75's
stored check rows (data/derived/slip_a2/plant_w*.jsonl) are used after three gates: plant identity (p0, encoder window z, document
z), a 200-trial recomputation of the check, and each pipeline's stored flags and claims reproduced with 0 mismatches.

    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m876_reband_a2.py verify     # recompute the check on 200 sampled trials
    .venv/bin/python -I beale/m876_reband_a2.py reband                         # gates, cells, bands -> results/reband_a2.json

Imports (never edits) beale.m857_period_planted, m867_longer_shortlist, m869_start_rule, m873_all_streams, m874_slip_scan,
m875_slip_a2. Writes only data/derived/reband_a2/ and results/reband_a2.json.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from beale import m857_period_planted as M57  # noqa: E402
from beale import m867_longer_shortlist as M67  # noqa: E402
from beale import m869_start_rule as M69  # noqa: E402
from beale import m873_all_streams as M73  # noqa: E402
from beale import m874_slip_scan as M74  # noqa: E402
from beale import m875_slip_a2 as M75  # noqa: E402

OUT = Path(os.environ.get("M876_OUT", ROOT / "data/derived/reband_a2"))
VERIFY = OUT / "verify.json"
RESULT = ROOT / "results/reband_a2.json"
CORPORA, TARGETS, SLIPS = M57.CORPORA, M57.TARGETS, M57.SLIPS
SAMPLE_SEED = 2026120976
N_SAMPLE_PER_TARGET = 100
ROUTES = ("frozen", "check", "either", "either_refonly")
jl_read, prop, band, now = M57.jl_read, M57.prop, M57.band, M69.now


def key(r):
    return (r["corpus"], r["target"], r["hi"], r["slip"])


# ------------------------------------------------------------------------------------------------ the check, from M8.75's rows
def check_rows():
    fz = json.loads(M75.FROZEN.read_text())
    rows = {key(r): r for r in M75.plant_rows()}
    assert len(rows) == 7200, len(rows)
    return fz["chosen"], fz["marks"], rows


def cmd_verify(args):
    """Recompute the M8.75 check (all six variants) on a seeded sample of trials, exactly as M8.75's plant stage did, and compare."""
    from beale import drift_refine as DR
    OUT.mkdir(parents=True, exist_ok=True)
    log = open(OUT / "run.log", "a")
    v, marks, R = check_rows()
    T = DR.targets()
    letters_of, n_pairs = M74._letters_loader()
    fz57 = json.loads((M57.OUT / "frozen.json").read_text())
    man = {(m["corpus"], m["target"], m["hi"]): m for m in fz57["manifest"]}
    rates = {"0": 0.0, "0.03": 0.03, "doi": DR.DOI_SLIP_RATE}
    rng = np.random.default_rng(SAMPLE_SEED)
    keys = sorted(R)
    sample = []
    for t in TARGETS:
        kt = [k for k in keys if k[1] == t]
        sample += [kt[i] for i in sorted(rng.choice(len(kt), N_SAMPLE_PER_TARGET, replace=False))]
    log.write(f"{now()} verify: {len(sample)} trials\n")
    log.flush()
    bad, bad_chosen, t0 = [], 0, time.time()
    for j, k in enumerate(sample):
        corpus, t, hi, sk = k
        m = man[(corpus, t, hi)]
        ci, ti = CORPORA.index(corpus), TARGETS.index(t)
        si = [s for s, _ in SLIPS].index(sk)
        S = M69.doc_streams(corpus, m["doc"])
        base = [M57.SEED, ci, ti, hi]
        pl = M74.make_plant(S, m["conv"], t, rates[sk], (base, base + [si, 1], base + [si, 2]), T, letters_of, n_pairs, m["plain"])
        assert pl["p0"] == R[k]["p0"]
        var = M75.check(pl["W"], pl["cs"], [M75.A2_SEED, 3, ci, ti, hi, si], near_p0=pl["p0"])
        if var != R[k]["var"]:
            bad.append(list(k))
            bad_chosen += var[v] != R[k]["var"][v]
        if (j + 1) % 20 == 0:
            log.write(f"{now()} verify: {j + 1} trials, {len(bad)} mismatches, {time.time() - t0:.0f}s\n")
            log.flush()
    res = {"run_at": now(), "sample_seed": SAMPLE_SEED, "n": len(sample), "mismatched_trials": bad, "mismatches_any_variant": len(bad),
           "mismatches_chosen": bad_chosen, "ok": not bad, "secs": round(time.time() - t0, 1)}
    VERIFY.write_text(json.dumps(res, indent=1))
    log.write(f"{now()} verify done: {res['mismatches_any_variant']} mismatches in {res['secs']}s\n")
    print(res)
    return 0 if res["ok"] else 1


# ------------------------------------------------------------------------------------------------ per pipeline: (flag_scan, flag_ref, flagged, claimed) per trial
def outcomes_m857_m867():
    """M8.57 (K = 300) and M8.67 (K = 1,000, 3,000, all) through m867_longer_shortlist.derive on M8.57's stored trials."""
    fz = json.loads(M67.FROZEN.read_text())
    cut, thr = fz["shortlist_cutoff_z_by_K"], fz["gain_threshold_by_K"]
    trials = [r for r in jl_read(M57.TRIALS) if "flagged" in r]
    assert len(trials) == 7200
    out = {}
    for K in ("300", "1000", "3000", "all"):
        o = {}
        for t in TARGETS:
            rows_t = [r for r in trials if r["target"] == t]
            for r, d in zip(rows_t, M67.derive(rows_t, t, cut[t][K], thr[t][K])):
                o[key(r)] = d
        out[K] = o
    return trials, out, fz


def outcomes_m869():
    thr = M69.load_thr()
    cutf = json.loads(M67.FROZEN.read_text())["shortlist_cutoff_z_by_K"]
    cut = {t: cutf[t]["3000"] for t in TARGETS}
    rows = M69.plant_rows()
    assert len(rows) == 7200
    out = {}
    for K in M69.KS:
        for m in M69.MS:
            for a2v in ("base", "refit"):
                out[f"{K}|{m}|{a2v}"] = {key(r): M69.outcome(r, r["target"], K, m, a2v, thr, cut[r["target"]]) for r in rows}
    return rows, out, thr, cut


def outcomes_m873():
    thr = json.loads(M73.THR_F.read_text())
    cutf = json.loads(M67.FROZEN.read_text())["shortlist_cutoff_z_by_K"]
    cut = {t: cutf[t]["3000"] for t in TARGETS}
    rows = M73.plant_rows()
    assert len(rows) == 7200
    out = {K: {key(r): M73.outcome(r, r["target"], K, thr, cut[r["target"]]) for r in rows} for K in M73.KS}
    return rows, out, cut


# ------------------------------------------------------------------------------------------------ gates
def identity(rows, R):
    bad = {"missing": 0, "p0": 0, "z_enc_window": 0, "z_scan_doc": 0}
    for r in rows:
        c = R.get(key(r))
        if c is None:
            bad["missing"] += 1
            continue
        bad["p0"] += r["p0"] != c["p0"]
        bad["z_enc_window"] += abs(r["z_enc_window"] - c["z_enc_window"]) > 1e-3
        bad["z_scan_doc"] += abs(r["z_scan_doc"] - c["z_scan_doc"]) > 1e-3
    return {"n_rows": len(rows), "mismatches": bad, "ok": sum(bad.values()) == 0}


def cell_counts_gate(o, stored, groups):
    """Compare flag and frozen-claim counts with a stored power table: stored[t][slip][group]['flag'|'claim']['k']."""
    bad, n = 0, 0
    for t in TARGETS:
        for sk, _ in SLIPS:
            for g in groups:
                sel = [x for k, x in o.items() if k[1] == t and k[3] == sk and (g == "all" or k[0] == g)]
                s = stored[t][sk][g]
                n += 1
                bad += (sum(x["flagged"] for x in sel) != s["flag"]["k"]) + (sum(x["claimed"] for x in sel) != s["claim"]["k"]) + (len(sel) != s["n"])
    return {"cells_compared": n, "mismatches": int(bad)}


# ------------------------------------------------------------------------------------------------ cells
def claims(x, chk):
    """x: the pipeline's outcome for one trial; chk: the M8.75 check passes on the encoder's stream."""
    fl = bool(x["flagged"])
    return {"frozen": bool(x["claimed"]), "check": fl and chk, "either": bool(x["claimed"]) or (fl and chk),
            "either_refonly": bool(x["claimed"]) or (bool(x["flag_ref"]) and chk)}


def cell(o, keys, chk):
    n = len(keys)
    nf = sum(o[k]["flagged"] for k in keys)
    cl = {rt: 0 for rt in ROUTES}
    for k in keys:
        for rt, b in claims(o[k], chk[k]).items():
            cl[rt] += b
    c = {"n": n, "flag": prop(nf, n), "claim": {rt: prop(cl[rt], n) for rt in ROUTES},
         "check_miss": prop(nf - cl["check"], nf) if nf else prop(0, 0),
         "flag_ref": prop(sum(o[k]["flag_ref"] for k in keys), n), "flag_scan": prop(sum(o[k]["flag_scan"] for k in keys), n)}
    c["band"] = {rt: band(c["claim"][rt]["p"]) for rt in ROUTES}
    c["band_lower"] = {rt: band(c["claim"][rt]["wilson"][0]) for rt in ROUTES}
    return c


BAND_ORDER = ("too weak to decide", "evidence against", "closed")


def lowest(bands):
    return min(bands, key=BAND_ORDER.index)


def table(o, chk):
    tab = {}
    for t in TARGETS:
        tab[t] = {}
        for sk, _ in SLIPS:
            ks = [k for k in o if k[1] == t and k[3] == sk]
            tab[t][sk] = {"all": cell(o, ks, chk), **{c: cell(o, [k for k in ks if k[0] == c], chk) for c in CORPORA}}
        tab[t]["row_band"] = {rt: lowest([tab[t][sk]["all"]["band"][rt] for sk, _ in SLIPS]) for rt in ROUTES}
        tab[t]["row_band_lower"] = {rt: lowest([tab[t][sk]["all"]["band_lower"][rt] for sk, _ in SLIPS]) for rt in ROUTES}
    return tab


def cmd_reband(args):
    OUT.mkdir(parents=True, exist_ok=True)
    log = open(OUT / "run.log", "a")
    v, marks, R = check_rows()
    chk = {k: M75.passes(r["var"][v], marks[k[1]]) for k, r in R.items()}
    gates = {}
    # M8.57 and M8.67
    trials, o67, fz67 = outcomes_m857_m867()
    gates["identity_m857"] = identity(trials, R)
    bad = sum((o67["300"][key(r)]["flagged"] != r["flagged"]) + (o67["300"][key(r)]["claimed"] != r["claimed"]) +
              (o67["300"][key(r)]["claimed_tag"] != r["claimed_tag"]) for r in trials)
    gates["m857_rows"] = {"n_rows": len(trials), "mismatches": int(bad)}
    gates["m867_cells"] = {K: cell_counts_gate(o67[K], fz67["power_by_K"][K], ("all",) + CORPORA) for K in o67}
    # M8.69
    rows69, o69, thr69, cut69 = outcomes_m869()
    gates["identity_m869"] = identity(rows69, R)
    fz69 = json.loads(M69.FROZEN.read_text())
    gates["m869_cells"] = {c: cell_counts_gate(o69[c], fz69["power"][c], ("all",) + CORPORA) for c in o69}
    gates["m869_own_reproduction"] = M69.reproduction(rows69, thr69, cut69)
    # M8.73
    rows73, o73, cut73 = outcomes_m873()
    gates["identity_m873"] = identity(rows73, R)
    fz73 = json.loads(M73.FROZEN.read_text())
    gates["m873_cells"] = {K: cell_counts_gate(o73[K], fz73["power"][K], ("all",) + CORPORA) for K in o73}
    gates["m873_own_reproduction"] = M73.reproduction(rows73, cut73)
    vf = json.loads(VERIFY.read_text()) if VERIFY.exists() else None
    gates["check_recomputed_sample"] = vf

    def gate_ok(g):
        if isinstance(g, dict):
            if "mismatches" in g:
                m = g["mismatches"]
                return (sum(m.values()) if isinstance(m, dict) else m) == 0
            return all(gate_ok(x) for x in g.values())
        return False
    ok = {p: gate_ok({k: g for k, g in gates.items() if p in k}) for p in ("m857", "m867", "m869", "m873")}
    ok["check_sample"] = bool(vf and vf["ok"])
    log.write(f"{now()} reband gates: {ok}\n")
    print("gates", ok)
    rowsets = {"M8.57|K=300": o67["300"], "M8.67|K=3000": o67["3000"], "M8.67|K=all": o67["all"], "M8.67|K=1000 (descriptive)": o67["1000"]}
    for K in M69.KS:
        for m in M69.MS:
            rowsets[f"M8.69|K={K}|m={m}"] = o69[f"{K}|{m}|base"]
    for K in M73.KS:
        rowsets[f"M8.73|K={K}"] = o73[K]
    pipe_ok = {name: ok[{"M8.57": "m857", "M8.67": "m867", "M8.69": "m869", "M8.73": "m873"}[name.split("|")[0]]] and ok["check_sample"] for name in rowsets}
    tabs = {name: table(o, chk) for name, o in rowsets.items() if pipe_ok[name]}
    ref69 = {f"M8.69|K={K}|m={m}": {t: {sk: M57.prop(sum(x["claimed"] for k, x in o69[f"{K}|{m}|refit"].items() if k[1] == t and k[3] == sk), 1200)["p"]
                                        for sk, _ in SLIPS} for t in TARGETS} for K in M69.KS for m in M69.MS}
    res = {"written": now(), "module": "beale/m876_reband_a2.py", "check": {"variant": v, "marks": marks, "frozen": str(M75.FROZEN.relative_to(ROOT))},
           "gates": gates, "gates_ok": ok, "pipeline_done": pipe_ok, "tables": tabs, "m869_refit_claim_reference": ref69}
    RESULT.write_text(json.dumps(res, indent=1))
    for name, tb in tabs.items():
        for t in TARGETS:
            print(f"{name:28s} {t:9s}", " | ".join(f"{sk}: fl {tb[t][sk]['all']['flag']['p']:.3f} " +
                                                    " ".join(f"{tb[t][sk]['all']['claim'][rt]['p']:.3f}" for rt in ROUTES) for sk, _ in SLIPS),
                  "| rows:", [tb[t]["row_band"][rt] for rt in ROUTES])
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["verify", "reband"])
    a = ap.parse_args(argv)
    return globals()["cmd_" + a.stage](a)


if __name__ == "__main__":
    sys.exit(main() or 0)
