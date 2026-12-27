"""M8.60 (ledger H278): one-shuffle check of the matcher thresholds of M8.36b (period_targets_ocr) and
M8.37 (period_web), post hoc. Each pass froze an rz threshold (generalized Pareto fit on a share of its
scan units, bootstrap upper 95%). M8.44's `posthoc` found that its B1 threshold sat below its own null
maximum and that five crossings were the threshold, not signal. Here one order-shuffled copy of each
cipher (no key can fit it) is scanned through each frozen pass exactly as the pass scanned the real
cipher, and the units at or above the frozen threshold are counted.

Nothing here changes a setting of either pass: the scan functions, the units and the streams are imported
(`m836b_ocr_tolerant.units`, `.unit_slice`, `.stream`; `m837_period_web.ostream`, `.items`;
`newspapers.issue_scan`). Nothing is written outside this workstream's own files.

Commands (run as  NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m860_shuffle_check.py <command>):
  reproduce   frozen thresholds refit from the stored nulls, settings, real maxima and crossings, units,
              compute estimate -> data/derived/shuffle_check/reproduce.json
  freeze      write frozen.json (analysis plan, seeds, decision rule) and the report's Pre-registration
  scan        the shuffled scans (refuses to run before the freeze commit exists); resumable
  report      results/shuffle_check.{md,json}
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DER = ROOT / "data/derived/shuffle_check"
RES_MD = ROOT / "results/shuffle_check.md"
RES_JSON = ROOT / "results/shuffle_check.json"
FROZEN = DER / "frozen.json"
FREEZE_MARK = DER / "FREEZE_COMMIT"
STOP = DER / "STOP"
LOG = DER / "run.log"
PROGRESS = DER / "progress.json"
M836B = ROOT / "data/derived/period_targets_ocr"
M837 = ROOT / "data/derived/period_web_scan"
SEED = 860
# (cipher, seed index). One shuffled copy per cipher, scanned through both passes.
CIPHERS = {"B3": 0, "B1": 1, "B1_part2": 2}
MAIN = ("B3", "B1")             # the brief's ciphers
SUPPLEMENT = ("B1_part2",)      # cheap extra: both passes froze a B1 part 2 threshold too
PASSES = ("m836b", "m837")
# (pass, cipher) -> hyphen conventions the pass scanned
CONVS = {("m836b", "B3"): ("hs1", "hs2"), ("m836b", "B1"): ("hs1",), ("m836b", "B1_part2"): ("hs1",),
         ("m837", "B3"): ("hs1",), ("m837", "B1"): ("hs1",), ("m837", "B1_part2"): ("hs1",)}
PNAME = {"m836b": "M8.36b (period_targets_ocr)", "m837": "M8.37 (period_web)"}
TNAME = {"B3": "B3", "B1": "B1 (whole)", "B1_part2": "B1 part 2"}
RUN_ORDER = [("m836b", "B3"), ("m836b", "B1"), ("m837", "B3"), ("m837", "B1"), ("m836b", "B1_part2"), ("m837", "B1_part2")]
HALF_HOURS = 12.0


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    DER.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{now()} {msg}\n")
    print(msg, flush=True)


def jdump(obj, p, **kw):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, default=lambda o: o.item() if hasattr(o, "item") else str(o), **kw))
    tmp.replace(p)


def jload(p):
    return json.loads(Path(p).read_text())


def jl(p):
    p = Path(p)
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# =========================================================================== the passes' own data
def targets():
    from beale import m836b_ocr_tolerant as M2
    from beale import m837_period_web as M3
    a, b = M2.targets(), M3.targets_quad()
    for t in CIPHERS:
        assert np.array_equal(a[t], b[t]), t
    return a


def shuffled(t):
    """The one seeded shuffle of cipher t: the same copy goes through both passes."""
    T = targets()
    return np.random.default_rng([SEED, CIPHERS[t]]).permutation(T[t])


def items_of(p):
    if p == "m836b":
        from beale import m836b_ocr_tolerant as M2
        return M2.items()
    from beale import m837_period_web as M3
    return M3.items()


def stream_of(p, it, conv):
    if p == "m836b":
        from beale import m836b_ocr_tolerant as M2
        return M2.stream(it, conv)
    from beale import m837_period_web as M3
    return M3.ostream(it, conv)


def frozen_threshold(p, t):
    if p == "m836b":
        return jload(M836B / "frozen.json")["thresholds"][t]["rz_T_up95"]
    return jload(M837 / "frozen.json")["thresholds"]["rz"][t]["rz_T_up95"]


def real_rows(p, t, conv):
    """The real pass's stored scan records for cipher t and convention conv."""
    if p == "m836b":
        d, pat = M836B / "scan", f"{t}.{conv}.part*.jsonl"
    else:
        d, pat = M837 / "oscan", f"{t}.{conv}.part*.jsonl"
    return [r for f in sorted(d.glob(pat)) for r in jl(f)]


def real_stats(p, t):
    thr = frozen_threshold(p, t)
    per = {}
    for conv in CONVS[(p, t)]:
        rows = real_rows(p, t, conv)
        us = [(u["rz_max"], r["id"], u["unit"]) for r in rows for u in r["units"]]
        per[conv] = {"items": len(rows), "units": len(us), "max": max(x[0] for x in us),
                     "max_where": [max(us)[1], max(us)[2]],
                     "units_at_or_above": sum(1 for x in us if x[0] >= thr),
                     "top5": sorted((x[0] for x in us), reverse=True)[:5],
                     "unit_counts": {r["id"]: len(r["units"]) for r in rows}}
    return per


# =========================================================================== reproduce
def refit(p, t):
    """The frozen threshold refitted from the pass's stored null (same call, same seed)."""
    from beale import newspapers_scan as NS
    if p == "m836b":
        z = np.load(M836B / f"null_{t}.npz")
        K = jload(M836B / "inventory.json")["K"][t]
        g = NS.gpd_threshold(z["rz"], K)
        return g, None
    inv = jload(M837 / "oinv.json")
    rows = [r for f in sorted(M837.glob(f"onull_{t}.*jsonl")) for r in jl(f)]
    rz = np.concatenate([np.asarray(r["rz"], float) for r in rows])
    g = NS.gpd_threshold(rz, inv["K"][t], alpha=0.01 / 6 / 3)
    return g, len(rows)


def cmd_reproduce(args):
    out = {"t": now(), "passes": {}}
    for p in PASSES:
        for t in CIPHERS:
            g, nu = refit(p, t)
            fr = frozen_threshold(p, t)
            rs = real_stats(p, t)
            ok = abs(g["T_up95"] - fr) < 1e-6
            out["passes"][f"{p}|{t}"] = {
                "frozen_threshold": fr, "refit_threshold": g["T_up95"], "refit_matches": ok,
                "null_max": g["max"], "gpd_point": g["T_point"], "null_candidates": g["n"], "K": g["K"],
                "real": {c: {k: v for k, v in d.items() if k != "unit_counts"} for c, d in rs.items()}}
            print(p, t, "frozen", round(fr, 4), "refit", round(g["T_up95"], 4), "match", ok,
                  {c: (d["units"], d["max"], d["units_at_or_above"]) for c, d in rs.items()}, flush=True)
    # compute: the real pass's own timings, per convention
    est = {}
    for p in PASSES:
        for t in CIPHERS:
            for conv in CONVS[(p, t)]:
                secs = sum(r["secs"] for r in real_rows(p, t, conv))
                est[f"{p}|{t}|{conv}"] = {"real_pass_seconds_summed": round(secs), "units": sum(len(r["units"]) for r in real_rows(p, t, conv))}
    out["compute_real_pass_seconds"] = est
    main = sum(v["real_pass_seconds_summed"] for k, v in est.items() if k.split("|")[1] in MAIN)
    allc = sum(v["real_pass_seconds_summed"] for v in est.values())
    out["estimate_hours_main"] = round(main / 3600, 2)
    out["estimate_hours_with_supplement"] = round(allc / 3600, 2)
    jdump(out, DER / "reproduce.json", indent=1)
    log(f"reproduce: estimated one shuffled scan per pass and cipher: main (B3, B1) {main / 3600:.2f} h, "
        f"with B1 part 2 {allc / 3600:.2f} h (real passes' own summed times, one process)")


# =========================================================================== freeze
def plan_text():
    return [
        "**Post hoc check on two frozen passes.** M8.36b and M8.37 froze their matcher thresholds and scanned the real "
        "ciphers; M8.44's `posthoc` then found its own B1 threshold too low. This check was registered afterwards (H278, "
        "M8.60, 2026-12-07) and is not part of either pass's pre-registration. It makes no claim beyond what it states: "
        "a crossing is reported and changes no band by itself.",
        "**What is scanned.** For each cipher in {B3, B1 (whole)}, one seeded order-shuffled copy of its numbers (a "
        "permutation of the stored sequence; no key can fit it) is scanned through each of the two frozen passes, over the "
        "same texts, hyphen conventions and 24,000-start units as the pass scanned the real cipher: M8.36b (76 texts; B3 "
        "under hs1 and hs2, B1 under hs1) and M8.37 (1,471 texts; hs1). Supplementary, after the main scans and "
        "decided by the same rule: one shuffle of B1 part 2 (`B1[206:]`) through both passes. The same shuffled copy of a "
        "cipher goes through both passes.",
        f"**Seeds.** `numpy.random.default_rng([{SEED}, k]).permutation(cipher)` with k = 0 for B3, 1 for B1 (whole), "
        "2 for B1 part 2. The shuffle is drawn once, before any scan; it is not redrawn or selected.",
        "**Scan, unchanged.** Per unit: `newspapers.issue_scan(m836b.unit_slice(W, a, n, cp.maxc), "
        "newspapers.OCRCipher(shuffled cipher))` with `W` the pass's own stream (`m836b.stream`, `m837.ostream`) and the "
        "units from `m836b.units(len(W), cp.maxc)`, as `cmd_scan` (M8.36b) and `cmd_oscan` (M8.37) do. The unit's score is "
        "the highest rz of its candidates (the real pass's `rz_max`; its hit test is `rz_max >= threshold`). "
        "The unit count of every text must equal the real pass's; a mismatch stops the run. No setting is changed.",
        "**Threshold.** The frozen `rz_T_up95` of the pass and cipher, read from its `frozen.json` and refitted from its "
        "stored null for the check (the refit must reproduce it).",
        "**Decision rule (frozen).** A pass's threshold is called **too low** for a cipher if its shuffled copy has at "
        "least one unit at or above the threshold; **consistent** if it has none. Counts, the shuffled maximum, the real "
        "pass's maximum and the shuffled 99.9% quantile are reported beside it. A crossing is reported to the "
        "coordinator with the real pass's crossings reconsidered under it (the real passes had none), and changes no "
        "band by itself. A consistent verdict from one shuffle is one draw of the family's chance maximum, not a "
        "proof that the threshold is right; it says the threshold is not visibly too low.",
        "**What would change the verdict.** A different shuffle (a second seed) could cross where this one did not; a "
        "larger null for the threshold, or a floor above the null's own maximum, is the remedy M8.44 recorded for a "
        "crossing.",
        "**Compute.** If the total estimated from the real passes' own timings exceeded about 12 hours, the same random "
        "half of the units would be used for the shuffled scan and for a re-run of the real cipher. The estimate in the "
        "table below is below that; the full units are scanned.",
        "**Process.** One process, NUMBA_NUM_THREADS=2, resumable per text (progress in `data/derived/shuffle_check/`, "
        "`run.log`), run order M8.36b B3, M8.36b B1, M8.37 B3, M8.37 B1, then the B1 part 2 supplement. "
        "`touch data/derived/shuffle_check/STOP` stops it after the current text.",
    ]


def cmd_freeze(args):
    rp = DER / "reproduce.json"
    if not rp.exists():
        raise SystemExit("run reproduce first")
    rep = jload(rp)
    if FROZEN.exists():
        raise SystemExit("already frozen")
    est_main = rep["estimate_hours_main"]
    est_all = rep["estimate_hours_with_supplement"]
    fz = {"frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "workstream": "M8.60 (H278), post hoc",
          "plan": plan_text(), "seed": SEED, "seed_index": CIPHERS, "main_ciphers": list(MAIN), "supplement": list(SUPPLEMENT),
          "passes": list(PASSES), "conventions": {f"{p}|{t}": c for (p, t), c in CONVS.items()},
          "run_order": RUN_ORDER,
          "thresholds": {f"{p}|{t}": rep["passes"][f"{p}|{t}"]["frozen_threshold"] for p in PASSES for t in CIPHERS},
          "refit_matches": {k: v["refit_matches"] for k, v in rep["passes"].items()},
          "real_max": {k: {c: d["max"] for c, d in v["real"].items()} for k, v in rep["passes"].items()},
          "real_crossings": {k: {c: d["units_at_or_above"] for c, d in v["real"].items()} for k, v in rep["passes"].items()},
          "decision_rule": "too low if the shuffled copy has >= 1 unit with rz_max >= the frozen threshold; consistent if none",
          "estimate_hours": {"main": est_main, "with_supplement": est_all, "half_of_units_fallback_above": HALF_HOURS},
          "shuffle_sha256": {t: hashlib.sha256(shuffled(t).tobytes()).hexdigest() for t in CIPHERS},
          "module_sha256": sha(__file__)}
    jdump(fz, FROZEN, indent=1)
    write_prereg_report(fz, rep)
    log(f"freeze written {fz['frozen_at']}")


def prereg_tables(fz, rep):
    L = ["| Pass | Cipher | Conventions | Units (real pass) | Texts | Frozen threshold | Refit from stored null | Null maximum | Real pass: maximum rz | Real pass: units at or above |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for p in PASSES:
        for t in (*MAIN, *SUPPLEMENT):
            r = rep["passes"][f"{p}|{t}"]
            for c, d in r["real"].items():
                L.append(f"| {PNAME[p]} | {TNAME[t]} | {c} | {d['units']:,} | {d['items']} | {r['frozen_threshold']:.3f} | "
                         f"{r['refit_threshold']:.3f} ({'reproduced' if r['refit_matches'] else 'NOT reproduced'}) | {r['null_max']:.3f} | "
                         f"{d['max']:.3f} | {d['units_at_or_above']} |")
    est = rep["compute_real_pass_seconds"]
    L += ["", "Compute estimate (the real passes' own summed per-text times, one process; a shuffled scan costs the same): "
          "", "| Pass | Cipher | Convention | Units | Real pass seconds | Hours |", "|---|---|---|---|---|---|"]
    for k, v in est.items():
        p, t, c = k.split("|")
        L.append(f"| {PNAME[p]} | {TNAME[t]} | {c} | {v['units']:,} | {v['real_pass_seconds_summed']:,} | {v['real_pass_seconds_summed'] / 3600:.2f} |")
    L += ["", f"Total for B3 and B1 (whole): **{rep['estimate_hours_main']} h**; with the B1 part 2 supplement: "
          f"**{rep['estimate_hours_with_supplement']} h**. Both are under the 12 h at which the half-of-units fallback would apply, "
          "so every unit is scanned."]
    return L


def write_prereg_report(fz, rep):
    L = [f"Status: running; analysis plan frozen {fz['frozen_at']}, before any shuffled copy was scored (2026-12-07). Post hoc check.", "",
         "# M8.60 (H278): one-shuffle check of the matcher thresholds of M8.36b and M8.37", "",
         "## Question", "",
         "M8.44's frozen B1 matcher threshold came out below its own null maximum, and its post hoc shuffle showed that the five "
         "crossings were the threshold, not signal (`results/virginia_imprints.md`, Deviations 1). M8.36b "
         "(`results/period_targets_ocr.md`) and M8.37 (`results/period_web.md`) used larger B1 nulls, but nobody has scanned a "
         "shuffled cipher through them. Does an order-shuffled copy of B3, and of B1, reach each pass's frozen threshold?", "",
         "## Design", "",
         "The design is the frozen plan below. It is a post hoc check on two frozen passes and says only whether their "
         "thresholds are visibly too low for one chance draw.", "",
         "## Pre-registration (frozen " + fz["frozen_at"] + ", before any shuffled copy was scored)", "",
         "Frozen file: `data/derived/shuffle_check/frozen.json` (force-added to git; the folder is untracked otherwise).", ""]
    L += [f"- {x}" for x in plan_text()]
    L += ["", "### What each pass froze, reproduced from its stored files before the freeze", "",
          "The thresholds are refitted from each pass's stored null with the pass's own call "
          "(`newspapers_scan.gpd_threshold`, seed 0); the real maxima and crossings are read from each pass's stored scan "
          "records (`data/derived/period_targets_ocr/scan/`, `data/derived/period_web_scan/oscan/`).", ""]
    L += prereg_tables(fz, rep)
    L += ["", "Settings of both passes, unchanged here: scan unit 24,000 starts (last piece under 8,000 joins the one before), "
          "slack 100 words, windows of 60 starts refined by `ocr_refine_batch`, statistic rz (the refined z standardized by the "
          "median and MAD of the unit's candidates). M8.36b: B3 hs1 and hs2, B1 and B1 part 2 hs1, texts as the first pass "
          "cleaned them (`m836b.stream`). M8.37: hs1 only, texts as built by `m837.running` (`m837.ostream`), all nine rows.", "",
          "## Result", "", "Not yet run.", ""]
    RES_MD.write_text("\n".join(L) + "\n")


# =========================================================================== scan
def cmd_scan(args):
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    if not FROZEN.exists() or not FREEZE_MARK.exists():
        raise SystemExit("freeze first (frozen.json and the freeze commit mark must exist)")
    fz = jload(FROZEN)
    only = set(args.only.split(",")) if args.only else None
    for p, t in RUN_ORDER:
        if only and f"{p}|{t}" not in only and t not in only:
            continue
        cp = NP.OCRCipher(shuffled(t))
        thr = fz["thresholds"][f"{p}|{t}"]
        its = items_of(p)
        for conv in CONVS[(p, t)]:
            outp = DER / "scan" / f"{p}.{t}.{conv}.jsonl"
            outp.parent.mkdir(parents=True, exist_ok=True)
            done = {r["id"] for r in jl(outp)}
            realu = {r["id"]: len(r["units"]) for r in real_rows(p, t, conv)}
            t0 = time.time()
            nd = len(done)
            for n_it, it in enumerate(its):
                if it["id"] in done:
                    continue
                if STOP.exists():
                    log("scan: STOP")
                    return
                t1 = time.time()
                W = stream_of(p, it, conv)
                us = M2.units(len(W), cp.maxc)
                if realu.get(it["id"], 0) != len(us) and not (it["id"] not in realu and not us):
                    raise SystemExit(f"unit count differs from the real pass for {it['id']}: {len(us)} vs {realu.get(it['id'])}")
                rec = {"id": it["id"], "rz_max": [], "cand": []}
                for k, (a, n) in enumerate(us):
                    U = M2.unit_slice(W, a, n, cp.maxc)
                    r = NP.issue_scan(U, cp)
                    j = int(np.argmax(r["rz"]))
                    rec["rz_max"].append(round(float(r["rz"][j]), 3))
                    if r["rz"][j] >= min(thr, 4.0):
                        dec = NP.decode_profile(U, cp, int(r["starts"][j]), r["profs"][j])
                        rec["cand"].append({"unit": k, "rz": round(float(r["rz"][j]), 3), "z_ref": round(float(r["z_ref"][j]), 3),
                                            "start": a + int(r["implied"][j]) + 1, "first_start": a + 1, "n_starts": n,
                                            "decode": "".join(chr(97 + x) if x >= 0 else "?" for x in dec)})
                rec["secs"] = round(time.time() - t1, 1)
                with outp.open("a") as f:
                    f.write(json.dumps(rec) + "\n")
                nd += 1
                if nd % 25 == 0 or len(its) < 100:
                    log(f"scan {p} {t} {conv} text {nd}/{len(its)} {it['id']} units={len(us)} max={max(rec['rz_max']) if rec['rz_max'] else None} "
                        f"({time.time() - t0:.0f} s this run)")
                    jdump({"t": now(), "pass": p, "cipher": t, "conv": conv, "texts_done": nd, "texts": len(its)}, PROGRESS)
            log(f"scan {p} {t} {conv} complete")


# =========================================================================== report
def scan_summary(p, t, conv):
    thr = frozen_threshold(p, t)
    rows = jl(DER / "scan" / f"{p}.{t}.{conv}.jsonl")
    v = [x for r in rows for x in r["rz_max"]]
    if not v:
        return None
    real = real_stats(p, t)[conv]
    crossings = [dict(c, id=r["id"]) for r in rows for c in r["cand"] if c["rz"] >= thr]
    return {"texts": len(rows), "units": len(v), "real_units": real["units"], "threshold": thr, "max": max(v),
            "units_at_or_above": sum(1 for x in v if x >= thr), "top5": sorted(v, reverse=True)[:5],
            "quantiles": {str(q): round(float(np.quantile(v, q)), 3) for q in (0.5, 0.9, 0.99, 0.999)},
            "real_max": real["max"], "real_units_at_or_above": real["units_at_or_above"], "real_top5": real["top5"],
            "real_quantiles": None, "crossings": crossings}


def cmd_report(args):
    fz = jload(FROZEN)
    rep = jload(DER / "reproduce.json")
    res = {}
    for p, t in RUN_ORDER:
        for conv in CONVS[(p, t)]:
            s = scan_summary(p, t, conv)
            if s:
                res[f"{p}|{t}|{conv}"] = s
    complete = {k: (v["units"] == v["real_units"]) for k, v in res.items()}
    out = {"status_date": time.strftime("%Y-%m-%d"), "frozen": fz, "reproduce": rep, "results": res, "complete": complete}
    jdump(out, RES_JSON, indent=1)
    L = []
    allc = all(complete.get(f"{p}|{t}|{c}") for p, t in RUN_ORDER for c in CONVS[(p, t)])
    low = [k for k, v in res.items() if v["units_at_or_above"] and k.split("|")[1] in MAIN]
    L.append(f"Status: {'done' if allc else 'partial'} ({now()}). Post hoc check on two frozen passes; "
             f"analysis plan frozen {fz['frozen_at']}, before any shuffled copy was scored.")
    L += ["", "# M8.60 (H278): one-shuffle check of the matcher thresholds of M8.36b and M8.37", "", "## Bottom line", ""]
    L += bottom_line(res, complete)
    L += ["", "## Result", "",
          "One seeded shuffle of each cipher, scanned over every unit exactly as the real pass scanned it. Verdict by the frozen rule: "
          "**too low** if the shuffled copy has at least one unit at or above the frozen threshold, **consistent** if it has none.", "",
          "| Pass | Cipher | Conv | Units (shuffled / real) | Frozen threshold | Shuffled: units at or above | Shuffled maximum | Shuffled 99.9% quantile | Real pass: maximum | Real: units at or above | Verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for p, t in RUN_ORDER:
        for conv in CONVS[(p, t)]:
            k = f"{p}|{t}|{conv}"
            v = res.get(k)
            if not v:
                L.append(f"| {PNAME[p]} | {TNAME[t]}{' (supplement)' if t in SUPPLEMENT else ''} | {conv} | not run | | | | | | | |")
                continue
            L.append(f"| {PNAME[p]} | {TNAME[t]}{' (supplement)' if t in SUPPLEMENT else ''} | {conv} | {v['units']:,} / {v['real_units']:,}{'' if complete[k] else ' (partial)'} | "
                     f"{v['threshold']:.3f} | {v['units_at_or_above']} | {v['max']:.3f} | {v['quantiles']['0.999']:.3f} | {v['real_max']:.3f} | "
                     f"{v['real_units_at_or_above']} | {'too low' if v['units_at_or_above'] else 'consistent'} |")
    L += ["", "Five highest unit scores of each shuffled copy (and, in brackets, of the real pass):", ""]
    for p, t in RUN_ORDER:
        for conv in CONVS[(p, t)]:
            v = res.get(f"{p}|{t}|{conv}")
            if v:
                L.append(f"- {PNAME[p]}, {TNAME[t]}, {conv}: {v['top5']} ([{', '.join(str(x) for x in v['real_top5'])}])")
    cr = [(k, c) for k, v in res.items() for c in v["crossings"]]
    L += ["", "### Crossings by shuffled copies", ""]
    if not cr:
        L.append("None.")
    for k, c in cr:
        L.append(f"- {k}: text {c['id']}, unit {c['unit']}, rz {c['rz']} (z_ref {c['z_ref']}), start word {c['start']}; decode `{c['decode']}`.")
    L += ["", "## Bands", "",
          "None moves. This is a post hoc check on frozen passes; it re-bands nothing. If a verdict above is `too low`, the "
          "coordinator reconsiders that pass's frozen bands for that cipher (the real pass had no crossing, so no candidate is "
          "affected; what changes is how far the bands that rest on power at that threshold can be trusted).", "",
          "## Pre-registration (frozen " + fz["frozen_at"] + ")", ""]
    L += [f"- {x}" for x in plan_text()]
    L += ["", "### What each pass froze, reproduced from its stored files", ""] + prereg_tables(fz, rep)
    L += ["", "## Deviations", ""]
    dev = DER / "deviations.md"
    L.append(dev.read_text().strip() if dev.exists() else "None after the freeze.")
    L += ["", "## What would change the verdict", "",
          "A second shuffle of a cipher could cross where the first did not; one shuffle is one draw of the family's chance "
          "maximum. A `consistent` verdict means the threshold is not visibly too low, not that it is calibrated. A `too low` "
          "verdict is firm for what it says (a cipher with no key reached the threshold), and the remedy M8.44 recorded is a "
          "larger null or a floor above the null's own maximum.", "",
          "## Coverage and limits", "",
          "One shuffle per cipher; B3 and B1 (whole) are the brief's ciphers, B1 part 2 a supplement. The same shuffled copy went "
          "through both passes. Only the matcher statistic (rz) of each pass is checked; the exact-count families of M8.37 "
          "(sliding counts, unit rules, restarts, slip refinement, letter counts) are not part of this check.", "",
          "## Files", "",
          "- Code: `beale/m860_shuffle_check.py` (`reproduce`, `freeze`, `scan`, `report`).",
          "- `results/shuffle_check.json`; `data/derived/shuffle_check/` (untracked except `frozen.json`): `reproduce.json`, `frozen.json`, `scan/`, `run.log`."]
    RES_MD.write_text("\n".join(L) + "\n")
    log("report written")


def bottom_line(res, complete):
    L = []
    for p, t in RUN_ORDER:
        for conv in CONVS[(p, t)]:
            v = res.get(f"{p}|{t}|{conv}")
            if not v:
                continue
            L.append(f"- **{PNAME[p]}, {TNAME[t]}, {conv}:** threshold {v['threshold']:.3f}; shuffled maximum {v['max']:.3f}, "
                     f"{v['units_at_or_above']} unit(s) at or above; real pass maximum {v['real_max']:.3f} "
                     f"({v['real_units_at_or_above']} at or above). **{'Too low' if v['units_at_or_above'] else 'Consistent'}.**")
    return L


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("reproduce", "freeze", "scan", "report"):
        p = sp.add_parser(name)
        if name == "scan":
            p.add_argument("--only", default="")
    args = ap.parse_args(argv)
    {"reproduce": cmd_reproduce, "freeze": cmd_freeze, "scan": cmd_scan, "report": cmd_report}[args.cmd](args)


if __name__ == "__main__":
    main()
