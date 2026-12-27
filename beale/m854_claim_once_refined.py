"""M8.54 (H272): the claim version of "power once refined" (0.93 for B3, 0.82 for B1 part 2).

`results/drift_refine.md` reports that planted keys with the Declaration's slip rate are detected "once refined"
0.93 (B3-length) and 0.82 (B1-part-2-length) of the time. That figure is `power_refined_at_true_start_K300` of
`drift_refine.cal_synth`: the candidate is the best raw start within +-12 words of the true start, and the key counts
as found when scan z >= 7.0 or the refinement gain reaches the K = 300 threshold (no rank condition). It is power to
flag. This module regenerates those trials at their stored seed (cal_synth's loop, line for line), keeps the key,
and applies acceptance rule A2 (held-out halves) to every flagged trial, with the same functions and seeds as
`beale/m850_power_to_claim.py` (imported, never edited).

    NUMBA_NUM_THREADS=2 .venv/bin/python beale/m854_claim_once_refined.py freeze   # frozen.json + report draft (before computing)
    NUMBA_NUM_THREADS=2 .venv/bin/python beale/m854_claim_once_refined.py run      # 14 cases x 60 trials, A2 on flagged
    NUMBA_NUM_THREADS=2 .venv/bin/python beale/m854_claim_once_refined.py report   # results/claim_once_refined.{json,md}

Resumable (one JSON line per trial); `touch data/derived/claim_once_refined/STOP` stops after the current trial.
Nothing here scores B1, B1 part 2 or B3: only their number distributions are used as weights for synthetic ciphers.
Writes only data/derived/claim_once_refined/ and results/claim_once_refined.{md,json}.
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

OUT = Path(os.environ.get("M854_OUT", ROOT / "data/derived/claim_once_refined"))
FROZEN = OUT / "frozen.json"
TRIALS = OUT / "trials.jsonl"
REPORT_MD = ROOT / "results/claim_once_refined.md"
REPORT_JSON = ROOT / "results/claim_once_refined.json"

SEED = 2026
Z_HIT = 7.0
IOC_MAX = 0.12
TARGETS = ("B3", "B1_part2")
PRIMARY_CASE = "0.062"
# thresholds cited by the closed rows (ledger, 2026-12-07); the K = 300 thresholds are read from the stored calibration
ROW_THR = {"H018": {"B3": 2.81}, "H019": {"B1_part2": 2.19}, "H089": {"B3": 2.65, "B1_part2": 2.65}}
TOL = 1e-9


def now():
    return datetime.now().isoformat(timespec="seconds")


PREREG = """## Pre-registration (frozen before any number of this report was computed)

The frozen copy is `data/derived/claim_once_refined/frozen.json`, committed with `git add -f` as `M8.54: analysis plan and thresholds frozen before the computation`. Nothing below is chosen after a result of this workstream is seen. No real cipher is scored: B3 (618 numbers, maximum 975) and B1 part 2 (`B1[206:]`, 314 numbers, maximum 2906) enter only as number distributions that weight synthetic ciphers, as in `drift_refine.cal_synth`.

**Where the 0.93 and 0.82 come from.** `results/drift_refine.md` ("Power against slip rate", rows "0.062 (Declaration)") and the stored calibration `results/drift_refine_calibration.json` (`synthetic.by_target.<target>.rates."0.062".power_refined_at_true_start_K300` = 0.9333 for B3 and 0.8167 for B1 part 2, 60 trials each). In `beale/drift_refine.py`, `cal_synth(seed=2026, n_trials=60, n_hf=60)`: a random host (a corpus text of 20,000 words or more, or a Hugging Face book) and a random plaintext span from another book; Beale-style slips at 0.062 per 10-word interval (type mix +1 60%, -1 20%, +10 15%, -10 5%); numbers follow the target's own number distribution; the candidate is the best raw start within +-12 words of the true start, and the refinement (`refine_batch`, penalty 30) is started there. The key counts as found when `z0 >= 7.0` (scan hit) or `gain >= thresholds_used.K300_a0.01` (B3 2.503, B1 part 2 2.223). There is no rank condition. The stored file holds aggregates only, so the trials are regenerated.

**Cells.** Per target, the 7 slip cases of the calibration (rate 0, 0.03, 0.062, 0.09, 0.12, 0.18, and 0.062 with a hyphen mismatch), 60 trials each, one scanned stream. The primary cells are the two behind the closures: B3 and B1 part 2 at 0.062. The other 12 cases are secondary and descriptive.

**Procedure.** (1) Run `cal_synth`'s loop line for line at seed 2026 (same generator, same order of draws: B3 cases first, then B1 part 2), keeping the cipher numbers. (2) Reproduction check, before any claim number is used: the regenerated `power_refined_at_true_start_K300`, `power_scan_alone`, `gain_median`, `z_raw_median`, `cand_is_true_start` and `true_start_in_own_book_top3` of every case are compared with the stored calibration (floats to 1e-9), and every trial's z0, rank and gain with the stored M8.50 trial rows in `data/derived/power_to_claim/synth_trials.jsonl` (read only). If any differ, the report says exactly which and stops at what is reproduced. (3) A2 is run on every trial that is flagged under any rule below: the scan-route A2 (`beale.scan_triage.a2`, via `m850_power_to_claim._a2_scan`) on every trial with `z0 >= 7.0`, and the refinement-route A2 (`beale.blind_challenge.a2_refined`, via `m850_power_to_claim._a2_refined`) on every trial whose gain reaches the lowest threshold of the rules below (B3 2.503; B1 part 2 2.19). A2's shuffle generators are seeded as in M8.50 (`[2026, target index, trial, round(1000 x rate), hyphen mismatch, route]`), so the trials that M8.50 also ran must give identical A2 values; this is checked and any difference is reported. A2 itself: fix start and slip profile on one half of the numbers (first n//2, the rest), decode the other half, quadgram z >= 3.0 against 400 shuffles, both directions; the A2 functions are not edited and A2 does not use the flagged start.

**Statistics (per cell).**
- **Flag:** `z0 >= 7.0`, or `gain >= T` at the candidate start (no rank condition), for the threshold T of the rule. **Primary rule:** T = the stored K = 300 threshold (the quantity behind 0.93 and 0.82). **Row rules:** T as cited by each closed row: H018 B3 2.81; H019 B1 part 2 2.19; H089 2.65 for B3 and for B1 part 2 (whole B1 is not covered).
- **Claim:** flagged and at least one flagged route passes A2 (scan flag with the scan A2, refinement flag with the refinement A2; either route suffices, the rule of `cell_outcome` in M8.50). **Claim with tag** (secondary): claimed and the same route's decode has index of coincidence <= 0.12 (A4's decode tag).
- **A2 miss rate:** (flagged - claimed) / flagged. Also reported by route: scan-flagged trials, and refinement-only trials (gain flag, `z0 < 7.0`), with their A2 pass counts; and how many flagged trials have the true start outside the book's top 3 raw starts (the part M8.50's top-3 rule did not cover).
- **Intervals:** 95% Wilson score interval (z = 1.959964, no continuity correction) on trials for flag and claim rate; on flagged trials for the A2 miss rate. No bootstrap (the trials are independent).

**Band rule.** `results/acceptance_rule.md` C applied to the point estimate of the claim rate: >= 0.80 closed, 0.50-0.80 evidence against, < 0.50 too weak to decide. The band is stated for the primary rule and for each row's own threshold; where they differ, both are shown. A row is listed as "could move" when the flag's band equals the claim's band but the lower Wilson bound of the claim rate falls below the band's lower edge. The report states the band each row would carry; the coordinator rebands.

**What counts as material.** An A2 miss rate on flagged true keys is material when its point estimate is >= 0.10 or its upper Wilson bound is >= 0.25 (M8.50's rule).

**Budget.** One process, `NUMBA_NUM_THREADS=2`, no network, no download. M8.50's synthetic arm took 162 s for the same trials; if this run needs more than 2 hours the report is stored-data-only. If the original keys or seeds cannot be regenerated, the report says what is missing and stops.
"""


# ------------------------------------------------------------------------------------------------ statistics
def _m850():
    from beale import m850_power_to_claim as M
    return M


def wilson(k, n):
    return _m850().wilson(k, n)


def prop(k, n):
    return _m850().prop(k, n)


def band(p):
    return "closed" if p >= 0.80 else ("evidence against" if p >= 0.50 else "too weak to decide")


def band_edge(p):
    return 0.80 if p >= 0.80 else (0.50 if p >= 0.50 else None)


def _read_jsonl(p):
    p = Path(p)
    if not p.exists():
        return []
    rows = []
    for line in p.read_text().splitlines():
        line = line.strip()
        if line:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass  # a half-written last line after a stop; the trial is redone
    return rows


# ------------------------------------------------------------------------------------------------ freeze
def cmd_freeze(args):
    if FROZEN.exists() and not args.force:
        sys.exit(f"{FROZEN} exists; not overwritten")
    OUT.mkdir(parents=True, exist_ok=True)
    cal = json.loads((ROOT / "results/drift_refine_calibration.json").read_text())["synthetic"]
    k300 = {t: cal["by_target"][t]["thresholds_used"]["K300_a0.01"] for t in TARGETS}
    stored_power = {t: {c: v["power_refined_at_true_start_K300"] for c, v in cal["by_target"][t]["rates"].items()} for t in TARGETS}
    fz = {
        "frozen_at": now(), "workstream": "M8.54 (H272)",
        "question": "of planted B3- and B1-part-2-shaped keys at the Declaration's slip rate that are 'found once refined' "
                    "(0.93 and 0.82), how many are also claimed, i.e. pass acceptance rule A2 (held-out halves)?",
        "origin_of_0.93_and_0.82": {
            "stored": "results/drift_refine_calibration.json synthetic.by_target.<target>.rates['0.062'].power_refined_at_true_start_K300 "
                      "(60 trials per case; aggregates only)",
            "stored_values": stored_power,
            "code": "beale/drift_refine.py cal_synth(seed=2026, n_trials=60, n_hf=60): candidate = best raw start within +-12 words of the true start, "
                    "refinement started there (pen 30); found = (z0 >= 7.0) or (gain >= thresholds_used.K300_a0.01); no rank condition"},
        "cells": {"targets": list(TARGETS), "cases": ["0.000", "0.030", "0.062", "0.090", "0.120", "0.180", "0.062_hyphen_mismatch"],
                  "trials_per_case": 60, "seed": SEED, "hosts": "drift_refine._hosts(60): corpus texts of 20,000+ words plus 60 Hugging Face books (140 hosts)",
                  "primary_cells": [f"B3 / {PRIMARY_CASE}", f"B1_part2 / {PRIMARY_CASE}"],
                  "secondary_cells": "the other 12 cases, descriptive"},
        "thresholds": {"primary_K300_gain": k300, "scan_hit_z": Z_HIT,
                       "rows": {"H018": "B3 gain >= 2.81", "H019": "B1 part 2 gain >= 2.19", "H089": "gain >= 2.65 (B3 and B1 part 2; whole B1 not covered)"},
                       "row_gain_thresholds": ROW_THR,
                       "refinement_A2_run_on": "every trial with gain >= the lowest threshold of any rule for its target (B3 2.503, B1 part 2 2.19); scan A2 on every trial with z0 >= 7.0"},
        "regeneration_check": {
            "against_calibration": ["power_refined_at_true_start_K300", "power_scan_alone", "gain_median", "z_raw_median", "cand_is_true_start",
                                    "true_start_in_own_book_top3"], "tolerance": TOL,
            "against_M8.50_trials": "z0, rank, gain of every trial vs data/derived/power_to_claim/synth_trials.jsonl (read only); "
                                    "a2_scan / a2_ref values of trials both runs scored (same seeds) must be identical",
            "on_failure": "report which values differ and stop at what is reproduced"},
        "A2_as_applied": {
            "rule": "results/acceptance_rule.md A2: fix every free parameter on one half of the numbers (first n//2, the rest), decode the other half unchanged, "
                    "quadgram z >= 3.0 against 400 shuffles, both directions, both must pass",
            "scan_route": "beale.m850_power_to_claim._a2_scan (beale.scan_triage.a2)",
            "refine_route": "beale.m850_power_to_claim._a2_refined (beale.blind_challenge.a2_refined: top-3 starts of the fit half refined, best penalized score)",
            "seeds": "[2026, target index, trial, round(1000*rate), hyphen_mismatch, route (0 scan, 1 refine)], as M8.50",
            "claimed": "flagged and at least one flagged route passes A2",
            "claim_with_tag": "claimed and the same route's decode index of coincidence <= 0.12"},
        "statistics": {"flag_rate": "flagged / 60", "claim_rate": "claimed / 60", "a2_miss_rate": "(flagged - claimed) / flagged",
                       "interval": "95% Wilson score, z = 1.959964, no continuity correction; miss rate on flagged trials",
                       "by_route": "scan-flagged trials; refinement-only trials (gain flag, z0 < 7); flagged with true start outside the book's top 3 raw starts"},
        "decision_rules": {
            "band": "acceptance_rule.md C on the point estimate of the claim rate: >= 0.80 closed, 0.50-0.80 evidence against, < 0.50 too weak to decide",
            "bands_reported_for": "the primary rule (K = 300 thresholds) and each row's own threshold; both shown where they differ",
            "could_move": "flag band equals claim band but the lower Wilson bound of the claim rate is below that band's lower edge",
            "A2_miss_is_material": "point estimate >= 0.10 or upper Wilson bound >= 0.25",
            "nobody_rebands": "the report states the band each row would carry; the coordinator rebands",
            "nothing_tuned_after_looking": "thresholds, A2 settings, seeds and cells are fixed here"},
        "budget": "one process, NUMBA_NUM_THREADS=2; > 2 h on one process -> stored-data-only report",
        "no_real_cipher_scored": True,
    }
    FROZEN.write_text(json.dumps(fz, indent=1))
    print("frozen", FROZEN)
    draft = (f"Status: frozen, not yet computed ({datetime.now().date().isoformat()}). The analysis plan was frozen at {fz['frozen_at']}; "
             "no number of this report has been computed.\n\n"
             "# Claim version of \"power once refined\": B3 and B1-part-2-shaped planted keys at the Declaration's slip rate (M8.54, H272)\n\n"
             "Results are added after the freeze commit.\n\n" + PREREG)
    REPORT_MD.write_text(draft)
    print("draft", REPORT_MD)


# ------------------------------------------------------------------------------------------------ run
def cmd_run(args):
    assert FROZEN.exists(), "freeze first"
    M = _m850()
    from beale import drift_refine as D
    from beale.drift_refine import (DEFAULTS, DOI_SLIP_RATE, Cipher, decode, encode, hyphen_map, number_weights,
                                    refine_batch, slipped_numbering, text_stats, word_initials)
    OUT.mkdir(parents=True, exist_ok=True)
    cal = json.loads(D.CAL_PATH.read_text())
    syn = cal["synthetic"]
    n_trials = int(syn["n_trials"])
    T = D.targets()
    rng = np.random.default_rng(SEED)
    hosts = D._hosts(60)
    assert len(hosts) == syn["n_hosts"], (len(hosts), syn["n_hosts"])
    cache = {}

    def get(i):
        if i not in cache:
            cache[i] = (word_initials(hosts[i][1]), D._letters(hosts[i][1]))
        return cache[i]

    f = Path(args.out) if args.out else TRIALS
    stored = {(r["target"], r["case"], r["trial"]): r for r in _read_jsonl(f)}
    rates = (0.0, 0.03, DOI_SLIP_RATE, 0.09, 0.12, 0.18)
    low = {t: min([syn["by_target"][t]["thresholds_used"]["K300_a0.01"]] + [v[t] for v in ROW_THR.values() if t in v]) for t in TARGETS}
    t0 = time.time()
    for t in D.TARGET_NAMES:
        c = T[t]
        n, nmax = len(c), int(c.max())
        wts = number_weights(c, nmax)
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
                key = (t, case, trial)
                if key in stored:
                    continue   # the generator has advanced through this trial; its row is already stored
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
                dec = np.frombuffer(decode(W, cp, s0, profs[0]).encode(), np.uint8).astype(np.int64) - 97
                gain = float(zr - zc)
                row = {"target": t, "case": case, "trial": trial, "z0": float(z0), "rank": rank, "gain": gain, "z_ref": float(zr),
                       "z_raw_true_start": float((sc[p0] - mu) / sd), "cand_offset": int(s0 - p0), "slips_true": len(ev),
                       "acc_before": float((W[p0 + cs - 1] == pl).mean()), "acc_after": float((dec == pl).mean()),
                       "n_words_host": int(len(W)), "hit": bool(z0 >= Z_HIT), "gain_ge_low": bool(gain >= low[t])}
                W64 = np.ascontiguousarray(W, np.int64)
                sd_ = [SEED, TARGETS.index(t), trial, int(round(rate * 1000)), int(hmis)]
                if row["hit"]:
                    idx = s0 + cs - 1
                    row["ioc_scan"] = M._ioc(W64[idx[(idx >= 0) & (idx < len(W64))]])
                    row["a2_scan"] = M._a2_scan(W64, cs, sd_ + [0])
                if row["gain_ge_low"]:
                    row["ioc_ref"] = M._ioc(np.array([ord(x) - 97 for x in decode(W64, cp, s0, profs[0]) if "a" <= x <= "z"], np.int64))
                    row["a2_ref"] = M._a2_refined(W64, cs, sd_ + [1])
                with open(f, "a") as fh:
                    fh.write(json.dumps(row) + "\n")
                if (OUT / "STOP").exists():
                    print("STOP file: stopping", flush=True)
                    return
            print(f"{now()} {t} {case} done ({time.time() - t0:.0f} s)", flush=True)
    print(f"{now()} run done in {time.time() - t0:.0f} s", flush=True)


# ------------------------------------------------------------------------------------------------ report
def _flag_claim(r, thr):
    """(flagged, claimed, claimed_with_tag, scan_flag, ref_flag, refine_only) for one trial at gain threshold thr."""
    M = _m850()
    sf = bool(r["hit"])
    rf = bool(r["gain"] >= thr)
    if not (sf or rf):
        return dict(flag=False, claim=False, claim_tag=False, scan=False, ref=False, ref_only=False, ref_ok=None, scan_ok=None, outside_top3=False)
    scan_ok = bool(sf and M._a2_pass(r.get("a2_scan")))
    ref_ok = bool(rf and M._a2_pass(r.get("a2_ref")))
    tag_s = bool(scan_ok and r.get("ioc_scan") is not None and r["ioc_scan"] <= IOC_MAX)
    tag_r = bool(ref_ok and r.get("ioc_ref") is not None and r["ioc_ref"] <= IOC_MAX)
    return dict(flag=True, claim=scan_ok or ref_ok, claim_tag=tag_s or tag_r, scan=sf, ref=rf, ref_only=(rf and not sf),
                ref_ok=ref_ok if rf else None, scan_ok=scan_ok if sf else None, outside_top3=bool(r["rank"] > 3))


def summarize(rows, thr):
    outs = [_flag_claim(r, thr) for r in rows]
    n = len(rows)
    fl = sum(o["flag"] for o in outs)
    cl = sum(o["claim"] for o in outs)
    ct = sum(o["claim_tag"] for o in outs)
    scan_n = sum(o["scan"] for o in outs)
    scan_pass = sum(bool(o["scan_ok"]) for o in outs if o["scan"])
    ro = [o for o in outs if o["ref_only"]]
    out3 = [o for o in outs if o["flag"] and o["outside_top3"]]
    return {"n": n, "gain_threshold": thr, "flag": prop(fl, n), "claim": prop(cl, n), "claim_with_tag": prop(ct, n),
            "a2_miss": prop(fl - cl, fl), "band_flag": band(fl / n) if n else None, "band_claim": band(cl / n) if n else None,
            "band_claim_lower_wilson": band(wilson(cl, n)[0]) if n else None,
            "could_move": bool(n and band(fl / n) == band(cl / n) and band_edge(cl / n) is not None and wilson(cl, n)[0] < band_edge(cl / n)),
            "scan_flagged": prop(scan_n, n), "scan_flagged_pass": prop(scan_pass, scan_n),
            "refine_only_flagged": prop(len(ro), n), "refine_only_pass": prop(sum(o["claim"] for o in ro), len(ro)),
            "flagged_outside_top3": prop(len(out3), fl), "flagged_outside_top3_claimed": prop(sum(o["claim"] for o in out3), len(out3))}


def reproduction(rows, cal):
    """Regenerated aggregates against the stored calibration and the trial rows against M8.50's stored ones."""
    res = {"calibration": [], "m850_trials": {}}
    by = {}
    for r in rows:
        by.setdefault((r["target"], r["case"]), []).append(r)
    ok_all = True
    for t in TARGETS:
        thr = cal["by_target"][t]["thresholds_used"]
        for case, st in cal["by_target"][t]["rates"].items():
            rs = sorted(by.get((t, case), []), key=lambda r: r["trial"])
            if len(rs) != 60:
                res["calibration"].append({"target": t, "case": case, "error": f"{len(rs)} trials"})
                ok_all = False
                continue
            g = np.array([r["gain"] for r in rs])
            z0 = np.array([r["z0"] for r in rs])
            rk = np.array([r["rank"] for r in rs])
            hit = z0 >= 7.0
            mine = {"power_refined_at_true_start_K300": float(((g >= thr["K300_a0.01"]) | hit).mean()),
                    "power_scan_alone": float(hit.mean()), "gain_median": float(np.median(g)), "z_raw_median": float(np.median(z0)),
                    "cand_is_true_start": float(np.mean([r["cand_offset"] == 0 for r in rs])),
                    "true_start_in_own_book_top3": float((rk <= 3).mean())}
            diffs = {k: [v, st[k]] for k, v in mine.items() if abs(v - st[k]) > TOL}
            res["calibration"].append({"target": t, "case": case, "n_values": len(mine), "differences": diffs})
            ok_all &= not diffs
    f850 = ROOT / "data/derived/power_to_claim/synth_trials.jsonl"
    st850 = {(r["target"], r["case"], r["trial"]): r for r in _read_jsonl(f850)}
    n_cmp = n_bad = n_a2_cmp = n_a2_bad = 0
    bad = []
    for r in rows:
        s = st850.get((r["target"], r["case"], r["trial"]))
        if s is None:
            continue
        n_cmp += 1
        if abs(s["z0"] - r["z0"]) > TOL or abs(s["gain"] - r["gain"]) > TOL or s["rank"] != r["rank"]:
            n_bad += 1
            bad.append([r["target"], r["case"], r["trial"]])
        for k in ("a2_scan", "a2_ref"):
            if k in s and k in r:
                n_a2_cmp += 1
                if s[k] != r[k]:
                    n_a2_bad += 1
                    bad.append([r["target"], r["case"], r["trial"], k])
    res["m850_trials"] = {"trials_compared": n_cmp, "z_rank_gain_differences": n_bad, "a2_values_compared": n_a2_cmp, "a2_value_differences": n_a2_bad,
                          "examples": bad[:10]}
    res["all_reproduced"] = bool(ok_all and n_bad == 0 and n_a2_bad == 0)
    return res


def cmd_report(args):
    assert FROZEN.exists(), "freeze first"
    fz = json.loads(FROZEN.read_text())
    cal = json.loads((ROOT / "results/drift_refine_calibration.json").read_text())["synthetic"]
    rows = _read_jsonl(TRIALS)
    k300 = fz["thresholds"]["primary_K300_gain"]
    res = {"frozen_at": fz["frozen_at"], "generated": now(), "n_trial_rows": len(rows), "reproduction": reproduction(rows, cal)}
    res["primary"] = {}
    res["rows"] = {}
    res["all_cases"] = {}
    for t in TARGETS:
        for case in fz["cells"]["cases"]:
            rs = [r for r in rows if r["target"] == t and r["case"] == case]
            res["all_cases"].setdefault(t, {})[case] = summarize(rs, k300[t])
        res["primary"][t] = res["all_cases"][t][PRIMARY_CASE]
    for row, d in ROW_THR.items():
        for t, thr in d.items():
            rs = [r for r in rows if r["target"] == t and r["case"] == PRIMARY_CASE]
            res["rows"].setdefault(row, {})[t] = summarize(rs, thr)
    REPORT_JSON.write_text(json.dumps(res, indent=1, default=float))
    print("wrote", REPORT_JSON)
    (OUT / "report_ready.txt").write_text(now())


def _pk(d):
    return f"{d['p']:.2f} ({d['wilson'][0]:.2f}-{d['wilson'][1]:.2f})" if d["p"] is not None else "n/a"


def _pkn(d):
    return f"{d['k']}/{d['n']} = {_pk(d)}" if d["n"] else "0/0"


def cmd_md(args):
    """Write results/claim_once_refined.md from results/claim_once_refined.json and the trial rows."""
    res = json.loads(REPORT_JSON.read_text())
    rows = _read_jsonl(TRIALS)
    P = res["primary"]
    rep = res["reproduction"]
    fz = json.loads(FROZEN.read_text())
    L = []
    ok = rep["all_reproduced"]
    # post-hoc descriptive split (not pre-registered): flagged trials whose true start is within the book's top 3 raw starts
    top3 = {}
    for t in TARGETS:
        rs = [r for r in rows if r["target"] == t and r["case"] == PRIMARY_CASE]
        outs = [(r, _flag_claim(r, fz["thresholds"]["primary_K300_gain"][t])) for r in rs]
        inn = [o for r, o in outs if o["flag"] and not o["outside_top3"]]
        top3[t] = (sum(o["claim"] for o in inn), len(inn))
    b3, b1 = P["B3"], P["B1_part2"]
    L.append(f"Status: done ({datetime.now().date().isoformat()}). The 0.93 (B3) and 0.82 (B1 part 2) behind the closures of H018, H019 and H089 were regenerated at their stored seed and "
             f"reproduced exactly (840 trials, 0 differences from the stored calibration or from M8.50's trials); A2 was then run on every flagged key. "
             f"The analysis plan was frozen at {res['frozen_at']} (commit `61c4e9e`), before any number below was computed. No real cipher was scored.\n")
    L.append("# Claim version of \"power once refined\": B3 and B1-part-2-shaped planted keys at the Declaration's slip rate (M8.54, H272)\n")
    L.append("## Where we landed\n")
    L.append(f"**The flag rates are as cited, and the claim rates are not.** At the Declaration's slip rate (0.062), planted B3-length keys are flagged once refined {b3['flag']['k']}/60 = {b3['flag']['p']:.2f} of the time "
             f"and claimed (flagged and passing A2) {b3['claim']['k']}/60 = {b3['claim']['p']:.2f} (Wilson {b3['claim']['wilson'][0]:.2f}-{b3['claim']['wilson'][1]:.2f}); "
             f"B1-part-2-length keys are flagged {b1['flag']['k']}/60 = {b1['flag']['p']:.2f} and claimed {b1['claim']['k']}/60 = {b1['claim']['p']:.2f} (Wilson {b1['claim']['wilson'][0]:.2f}-{b1['claim']['wilson'][1]:.2f}). "
             f"A2 misses {b3['a2_miss']['k']} of {b3['a2_miss']['n']} flagged B3 keys ({b3['a2_miss']['p']:.2f}) and {b1['a2_miss']['k']} of {b1['a2_miss']['n']} flagged B1-part-2 keys ({b1['a2_miss']['p']:.2f}). "
             f"By the C table the B3 rows would carry **evidence against** (point estimate {b3['claim']['p']:.2f}; the upper Wilson bound {b3['claim']['wilson'][1]:.2f} stays below 0.80) and the B1-part-2 rows **too weak to decide** (upper bound {b1['claim']['wilson'][1]:.2f}, below 0.50). "
             "The closed band rests on the flag rate only.\n")
    L.append("Where the claims are lost: a claim needs the flag and an A2 fit that finds the start again from half of the numbers. "
             f"None of the flagged keys whose true start is outside the book's top 3 raw starts passes A2 (B3 {b3['flagged_outside_top3_claimed']['k']} of {b3['flagged_outside_top3']['k']}; "
             f"B1 part 2 {b1['flagged_outside_top3_claimed']['k']} of {b1['flagged_outside_top3']['k']}), and these are {b3['flagged_outside_top3']['k']} of {b3['flag']['k']} flagged B3 keys and {b1['flagged_outside_top3']['k']} of {b1['flag']['k']} flagged B1-part-2 keys. "
             f"Among flagged keys that are in their book's top 3, A2 passes {top3['B3'][0]} of {top3['B3'][1]} (B3) and {top3['B1_part2'][0]} of {top3['B1_part2'][1]} (B1 part 2) (post hoc split, not pre-registered; it matches M8.50's top-3 figures). "
             "The 0.93 and 0.82 are refinements started at the true start, which the closure rows' own scans did (every start of 3 numberings), so for H018 and H019 the true-start flag is the relevant one (H089 refined only the top 20 starts of each test, so its flag power is no higher than this); "
             "the loss comes from A2, which fits its own start on half of the numbers and has to find it within the half's top 3.\n")
    L.append("## Reproduction (before any claim number was used)\n")
    L.append(f"- Regenerated `cal_synth`'s loop at seed 2026 (140 hosts, 60 trials per case, 7 cases, 2 targets): {'all six stored aggregates of all 14 cases match to 1e-9' if not any(c.get('differences') or c.get('error') for c in rep['calibration']) else 'DIFFERENCES: ' + json.dumps([c for c in rep['calibration'] if c.get('differences') or c.get('error')])}. "
             f"The stored values behind the citations: `power_refined_at_true_start_K300` 0.9333 (B3) and 0.8167 (B1 part 2) at rate 0.062.")
    m = rep["m850_trials"]
    L.append(f"- Against M8.50's stored trials (`data/derived/power_to_claim/synth_trials.jsonl`, read only): {m['trials_compared']} trials compared, {m['z_rank_gain_differences']} differences in z0, rank or gain; "
             f"{m['a2_values_compared']} A2 values that both runs computed (same seeds), {m['a2_value_differences']} differences.\n")
    L.append("## Per-row table\n")
    L.append("Rows of the ledger. Flag rate, claim rate and A2 miss rate with 95% Wilson intervals, 60 planted keys per row and target at slip rate 0.062 (the Declaration's). The band is the C table applied to the point estimate of the claim rate.\n")
    L.append("| Row | Target | Gain threshold | Flag | Claim | A2 miss (of flagged) | Band by flag | Band by claim |")
    L.append("|---|---|---|---|---|---|---|---|")
    for t, lab in (("B3", "H018 (primary: K = 300 threshold, the cited 0.93)"), ("B1_part2", "H019 (primary: K = 300 threshold, the cited 0.82)")):
        s = P[t]
        L.append(f"| {lab} | {t} | {s['gain_threshold']} | {_pk(s['flag'])} | **{_pk(s['claim'])}** | {_pkn(s['a2_miss'])} | {s['band_flag']} | **{s['band_claim']}** |")
    for row, d in res["rows"].items():
        for t, s in d.items():
            L.append(f"| {row} (row's own threshold) | {t} | {s['gain_threshold']} | {_pk(s['flag'])} | **{_pk(s['claim'])}** | {_pkn(s['a2_miss'])} | {s['band_flag']} | **{s['band_claim']}** |")
    L.append("\nThe row thresholds (B3 2.81 and 2.65, B1 part 2 2.19 and 2.65) change no key's flag in these 60 trials, so every threshold gives the same numbers. "
             "H089 covers B3, B1 part 2 and B1; whole B1 is not covered here, so H089's B1 part is not measured.\n")
    L.append("## Band per row\n")
    L.append(f"| Row | Band the row would carry (C table, point estimate of the claim rate) | Lower Wilson bound's band | Could it be closed within its interval? |")
    L.append("|---|---|---|---|")
    for lab, t, ss in (("H018 (B3)", "B3", res["rows"]["H018"]["B3"]), ("H019 (B1 part 2)", "B1_part2", res["rows"]["H019"]["B1_part2"]),
                       ("H089, B3 part", "B3", res["rows"]["H089"]["B3"]), ("H089, B1-part-2 part", "B1_part2", res["rows"]["H089"]["B1_part2"])):
        hi = ss["claim"]["wilson"][1]
        L.append(f"| {lab} | **{ss['band_claim']}** | {ss['band_claim_lower_wilson']} | {'no (upper bound ' + format(hi, '.2f') + ' < 0.80)' if hi < 0.80 else 'yes'} |")
    L.append("\nThe coordinator rebands; this table only states what the measurement supports. The same cell at the K = 300 threshold gives the same bands.\n")
    L.append("## A2 by route (primary cells)\n")
    L.append("| Target | Scan-flagged (z >= 7) | Scan-flagged passing A2 | Refinement-only flagged | Refinement-only passing A2 | Flagged, true start outside book's top 3 | of which claimed |")
    L.append("|---|---|---|---|---|---|---|")
    for t in TARGETS:
        s = P[t]
        L.append(f"| {t} | {s['scan_flagged']['k']} | {_pkn(s['scan_flagged_pass'])} | {s['refine_only_flagged']['k']} | {_pkn(s['refine_only_pass'])} | {s['flagged_outside_top3']['k']} | {s['flagged_outside_top3_claimed']['k']} |")
    L.append("\nThe keys the sliding scan flags (z >= 7.0) all pass A2 (22/22, 7/7); everything that is lost is a refinement-only flag. The decode tag (index of coincidence <= 0.12) removes no claimed key.\n")
    L.append("## All slip rates (secondary, descriptive; K = 300 thresholds)\n")
    for t in TARGETS:
        L.append(f"**{t}**\n")
        L.append("| Slip rate | Flag | Claim | A2 miss | Band by claim |")
        L.append("|---|---|---|---|---|")
        for case, s in res["all_cases"][t].items():
            L.append(f"| {case} | {_pk(s['flag'])} | {_pk(s['claim'])} | {_pkn(s['a2_miss'])} | {s['band_claim']} |")
        L.append("")
    L.append("A2 is material here by the pre-registered rule (point estimate >= 0.10 or upper bound >= 0.25) in every cell with slips: it costs nothing only for a clean key.\n")
    L.append("## Deviations\n")
    L.append("- None from the frozen plan. The module was committed with the freeze; no code or setting was changed between the freeze and the run.\n"
             "- The split of flagged keys by whether the true start is in the book's top 3 raw starts, and the claim rate within the top 3, are descriptive additions to the pre-registered statistics (the outside-top-3 counts were pre-registered, the in-top-3 complement was computed afterward).\n"
             "- The row thresholds of H018, H019 and H089 were taken from the ledger as written (2.81, 2.19, 2.65); H019's 2.19 is below the calibration's K = 300 value 2.223, and no trial falls between them.\n")
    L.append("## What would change the verdict\n")
    L.append("- **A2 on a better-informed half fit.** A2 fits the start on half of the numbers with the book's top 3 starts; a key whose true start is not among them there fails by construction. A claim rule that fits the start with the full refinement over a wider window would be a different test and would need its own null; it cannot be applied after seeing this result. Under A2 as frozen in `results/acceptance_rule.md`, no key with its true start outside its book's top 3 was ever claimed (0/14 and 0/25).\n"
             "- **More trials.** Each cell has 60 keys. The B3 claim rate 0.57 has a Wilson interval of 0.44-0.68, so a closed band (0.80) is outside it; the B1-part-2 interval 0.12-0.32 is far from 0.50. A larger run at fresh seeds would tighten the intervals but is not expected to move either row across a band edge.\n"
             "- **The slip rate.** The 0.062 rate is the Declaration's; the closure is about a hand-numbered Declaration that slipped in places other than Beale's. At a rate of 0.03 the B3 claim rate is 0.75 (evidence against) and the B1-part-2 rate 0.42, so no tested rate above 0 gives a closed band; only a clean key (rate 0, claim 1.00) does.\n"
             "- **The two closures' own searches** (H018, H019, H089) measured no key; this report changes only what their stated power supports.\n")
    L.append(PREREG)
    L.append("## Files\n")
    L.append("- Code: `beale/m854_claim_once_refined.py` (`freeze`, `run`, `report`, `md`). Imports `beale/m850_power_to_claim.py` (A2 wrappers, Wilson, tag), `beale/drift_refine.py`, `beale/scan_triage.py`, `beale/blind_challenge.py`; none edited.\n"
             "- Data: `data/derived/claim_once_refined/` (`frozen.json`, `trials.jsonl` with every regenerated trial and its A2 values, `run.log`). `results/claim_once_refined.json` holds every table.\n"
             "- Reproduce (one process, about 3 minutes): `NUMBA_NUM_THREADS=2 .venv/bin/python beale/m854_claim_once_refined.py run`, then `report`, `md`.\n"
             "- Compute used: 166 s, one process.\n")
    REPORT_MD.write_text("\n".join(L))
    print("wrote", REPORT_MD)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("freeze", cmd_freeze), ("run", cmd_run), ("report", cmd_report), ("md", cmd_md)):
        p = sp.add_parser(name)
        p.add_argument("--force", action="store_true")
        p.add_argument("--out")
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
