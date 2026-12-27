"""M8.86 (ledger H304): key scan of tier T2 of the Internet Archive's English texts of 1801-1822 (US serials
and other US items; data/raw/ia_t2.planned_manifest.tsv, fetched to data/raw/ia_t2/<identifier>/<file>_djvu.txt).

M8.82's pipeline (beale/m882_ia_rest.py, which drives M8.44's beale/m844_virginia_imprints.py), imported
unchanged and pointed at this workstream's inputs and outputs:
  exact    the exact-count scan (gutenberg_scan.score_body, letter_scan.score_letters, slip refinement)
  matcher  M8.8's OCR-tolerant matcher, statistic rz per scan unit
  groups   by who scanned the item (Google Books, National Library of Medicine, other library scans)

What differs from M8.82 (fixed before any real cipher is scored; the report's Deviations). M8.82's lesson:
four of its five matcher crossings and the shuffled B3's 15.1 came from units of very short texts, where rz
(standardized by the median and MAD of the unit's own 10-20 candidates) is badly scaled. So:
  short    units with fewer than S_MIN = 2,000 starts are not scanned (a text is scanned for a target only
           if it has the target's largest number + 2,000 words; M8.82: + 500). The cut was chosen from M8.82's
           shuffled-cipher scan over every unit (null data only): units under 2,000 starts gave the
           shuffled maxima 15.1, 13.8 and 8.2; units of 2,000 or more none above 7.9.
  ushuf    a shuffled-cipher scan over every hs1 unit of each target before the freeze (a new seeded shuffle
           per unit). Its per-unit maxima are fitted with a generalized Pareto tail above their 0.99 quantile,
           taken to alpha = 0.01 over all the family's units (both conventions for B3); the bootstrap upper
           95% is a fourth threshold term, and the highest shuffled unit maximum joins the null maximum term.
           Held-out check: the fit on the units of even-numbered items is tested on the odd ones, and back.
  threshold the largest of: synthetic null GPD upper 95% over K windows; shuffle null (3% of units) GPD upper
           95% over K; the highest rz any null reached (ushuf included); the ushuf per-unit-maximum GPD upper 95%.
  posthoc  as M8.82: if a real unit crosses a frozen threshold, a second shuffle (another seed) of that target
           over every hs1 unit is scanned and reported beside it; it changes no threshold and no band.

Order (nothing before `xscan`/`mscan` scores a real cipher; both refuse to run before the freeze commit is marked):
  step0 refs ocr xnull mnull snull rates controls ushuf freeze [commit] mark xscan mscan a2 [posthoc] report
Run as  .venv/bin/python -I beale/m886_ia_t2.py <command>  (-I: the inputs are downloads).
Writes only data/derived/ia_t2/ and results/ia_t2.{md,json}.
"""
import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from beale import m882_ia_rest as R   # noqa: E402  (sets M8.44's module to M8.82's paths; reset below)

V = R.V
TEST = bool(os.environ.get("M886_TEST_DER"))                 # test runs only: a scratch folder, M8.82's T1 items
DER = Path(os.environ.get("M886_TEST_DER") or ROOT / "data/derived/ia_t2")
TEST_LIMIT = int(os.environ.get("M886_TEST_LIMIT") or 0)
PLANNED = ROOT / ("data/raw/ia_1801_1822_rest.planned_manifest.tsv" if TEST else "data/raw/ia_t2.planned_manifest.tsv")
FETCHED = ROOT / ("data/raw/ia_1801_1822_rest.manifest.tsv" if TEST else "data/raw/ia_t2.manifest.tsv")
RES_MD = DER / "test_report.md" if TEST else ROOT / "results/ia_t2.md"
RES_JSON = DER / "test_report.json" if TEST else ROOT / "results/ia_t2.json"
FREEZE_SUBJECT = "M8.86: threshold and control power frozen before the real T2 pass"
APPROVED_FILES_BYTES = None        # filled from data/derived/ia_t2/FETCH_COMPLETE in the report

SEED = 886
S_MIN = 2000
USHUF_Q = 0.99
TARGETS, TNAME, CONVS, GROUPS, GNAME = R.TARGETS, R.TNAME, R.CONVS, R.GROUPS, dict(R.GNAME)
log, jdump, jload, jl, now = V.log, V.jdump, V.jload, V.jl, V.now

# ---------------------------------------------------------------- point both modules at this workstream
R.DER, R.PLANNED, R.FETCHED, R.RES_MD, R.RES_JSON = DER, PLANNED, FETCHED, RES_MD, RES_JSON
R.SEED, R.FREEZE_SUBJECT = SEED, FREEZE_SUBJECT
V.DER = DER
V.RAW = ROOT / ("data/raw/ia_1801_1822_rest" if TEST else "data/raw/ia_t2")
V.MANIFEST, V.FETCHED = PLANNED, FETCHED
V.RES_MD, V.RES_JSON = RES_MD, RES_JSON
V.FROZEN = DER / "frozen.json"
V.FREEZE_MARK = DER / "FREEZE_COMMIT"
V.STOP = DER / "STOP"
V.LOG = DER / "run.log"
V.STREAMS = DER / "streams"
V.REF_DIR = DER / "refs"
V.ALIGN = DER / "align"
V.SEED = SEED
V.MATCH_SLACK = S_MIN           # a text is scanned only if it has the target's largest number + S_MIN words
V.POSTHOC_T = ()
if TEST:                        # a small run that exercises every stage
    R.NULL_SHARE = V.NULL_SHARE = 0.5
    USHUF_Q = 0.6
    V.N_BOOK = 6


def manifest_items():
    """The approved rows that the fetch manifest marks verified (with their .ok marker)."""
    ok = {}
    if FETCHED.exists():
        for r in csv.DictReader(FETCHED.open(encoding="utf-8"), delimiter="\t"):
            if r["note"].strip() == "verified":
                ok[r["id"]] = ROOT / r["local_path"]
    out = []
    tier = "T1" if TEST else "T2"
    for r in csv.DictReader(PLANNED.open(encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
        if r["id"] not in ok or r["tier"] != tier:
            continue
        p = ok[r["id"]]
        if not p.exists() or not Path(str(p) + ".ok").exists():
            continue
        out.append({"id": r["id"], "ident": r["ia_identifier"], "title": r["title"], "year": r["year"],
                    "author": r.get("author", ""), "printer": r["place_printer"], "cls": tier, "path": p,
                    "bytes": p.stat().st_size, "kind": "book", "group": R.group_of(r["ia_identifier"]),
                    "serial": r.get("serial", "")})
    return out[:TEST_LIMIT] if TEST_LIMIT else out


V.manifest_items = manifest_items


# =========================================================================== shuffle over every unit (before the freeze)
def cmd_ushuf(args):
    """Per target: every hs1 unit of every item scanned with a seeded shuffle of the target's own numbers,
    a new shuffle per unit (no key fits a shuffled cipher). Stores each unit's number of starts,
    candidates and highest rz. Resumable per item; --part i/n."""
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    T = V.targets()
    part, nparts = (int(x) for x in args.part.split("/"))
    its = V.items()
    for t in args.targets.split(","):
        ti = TARGETS.index(t)
        maxc = int(T[t].max())
        outp = DER / "ushuf" / f"{t}.part{part}.jsonl"
        outp.parent.mkdir(parents=True, exist_ok=True)
        done = {r["id"] for r in jl(outp)}
        t0 = time.time()
        for n_it, it in enumerate(its):
            if n_it % nparts != part or it["id"] in done:
                continue
            if V.STOP.exists():
                log("ushuf: STOP")
                return
            W = V.W_of(it["id"], "hs1")
            us = []
            for k, (a, n) in enumerate(V.munits(len(W), maxc)):
                rng = np.random.default_rng([SEED, 11, ti, n_it, k])
                cp = NP.OCRCipher(rng.permutation(T[t]))
                r = NP.issue_scan(M2.unit_slice(W, a, n, cp.maxc), cp)
                us.append([int(n), int(len(r["rz"])), round(float(r["rz"].max()), 3)])
            with outp.open("a") as f:
                f.write(json.dumps({"id": it["id"], "n_it": n_it, "group": it["group"], "units": us}) + "\n")
            if n_it % 200 == part:
                log(f"ushuf {t} part {part} item {n_it} {time.time() - t0:.0f}s")
        log(f"ushuf {t} part {part} done")


def ushuf_rows(t):
    d = DER / "ushuf"
    rows = {}
    for p in sorted(d.glob(f"{t}.part*.jsonl")) if d.exists() else []:
        for r in jl(p):
            rows[r["id"]] = r
    return list(rows.values())


def ushuf_fit(t):
    """GPD on the shuffled per-unit maxima, taken to alpha = 0.01 over all the family's units of t; and the
    held-out check (fit on even-numbered items, count exceedances among the odd ones, and back)."""
    rows = ushuf_rows(t)
    need = len(V.items())
    N = len(V.triples(t)[0])
    um = np.array([u[2] for r in rows for u in r["units"]])
    par = np.array([r["n_it"] % 2 for r in rows for _ in r["units"]])
    ns = np.array([u[0] for r in rows for u in r["units"]])
    if len(um) < (20 if TEST else 200):
        return None
    fit = R.gpd_unit_max(um, N, q=USHUF_Q, seed=SEED)
    halves = []
    for a in (0, 1):
        fa = R.gpd_unit_max(um[par == a], N, q=USHUF_Q, seed=SEED + a)
        halves.append({"fit_on": "even items" if a == 0 else "odd items", "T_up95": round(fa["T_up95"], 3),
                       "T_point": round(fa["T_point"], 3), "test_units": int((par != a).sum()),
                       "test_exceed_T_up95": int((um[par != a] >= fa["T_up95"]).sum()),
                       "test_exceed_T_point": int((um[par != a] >= fa["T_point"]).sum())})
    bands = {}
    for lo, hi in ((S_MIN, 4000), (4000, 8000), (8000, 16000), (16000, 10 ** 9)):
        m = (ns >= lo) & (ns < hi)
        if m.sum():
            bands[f"{lo}-{hi if hi < 10 ** 9 else 'up'}"] = {"units": int(m.sum()), "max": float(um[m].max()),
                                                              "q99": round(float(np.quantile(um[m], 0.99)), 3)}
    return {"items_done": len(rows), "items_needed": need, "units": int(len(um)), "N_family_units": N, "fit": fit,
            "halves": halves, "by_unit_starts": bands, "top5": sorted(um.tolist(), reverse=True)[:5],
            "min_starts_seen": int(ns.min())}


def threshold_parts(t):
    m = jload(DER / f"mnull_{t}.json")
    s = jload(DER / f"snull_{t}.json")
    u = ushuf_fit(t)
    parts = {"synthetic_T_up95": round(float(m["rz"]["T_up95"]), 3), "shuffle_T_up95": round(float(s["rz"]["T_up95"]), 3),
             "null_max": round(max(float(m["rz"]["max"]), float(s["rz"]["max"]), u["fit"]["max"] if u else -9), 3),
             "ushuf_unit_max_T_up95": round(float(u["fit"]["T_up95"]), 3) if u else None}
    T_ = max(v for v in parts.values() if v is not None)
    return parts, T_


def mthreshold(t):
    return float(threshold_parts(t)[1])


R.threshold_parts = threshold_parts
R.mthreshold = mthreshold
V.mthreshold = mthreshold


# =========================================================================== freeze
SEEN = ("No real cipher was scored on these texts before this freeze. What was seen first: the texts themselves (step 0), "
        "the OCR measurement, the nulls (synthetic and shuffled ciphers, including the shuffled scan over every unit) and the "
        "planted controls; and, from M8.82, its shuffled-cipher scan over every unit of the T1 family (null data), from which "
        "the cut at 2,000 starts was chosen, and M8.82's report.")
THRESHOLD_RULE = ("the largest of: the synthetic null's GPD upper 95% (alpha = 0.01 over the family's K windows), the shuffle "
                  "null's GPD upper 95% over K, the highest rz any null reached (the scan of every unit included), and the "
                  "GPD upper 95% of the shuffled per-unit maxima of the scan of every unit (tail above their 0.99 quantile), "
                  "taken to alpha = 0.01 over all the family's units")


def cmd_freeze(args):
    if V.FREEZE_MARK.exists():
        raise SystemExit("the freeze commit is already recorded; the frozen file cannot be rewritten")
    if V.FROZEN.exists() and not args.force:
        raise SystemExit("already frozen (use --force before the freeze commit only)")
    R._merge_ocr()
    its = V.items()
    for t in TARGETS:
        u = ushuf_fit(t)
        if not u or u["items_done"] < u["items_needed"]:
            raise SystemExit(f"ushuf {t} incomplete")
    xn = jload(DER / "xnull.json")
    Rt = V.rates()
    inv = {t: {"units": len(V.triples(t)[0]), "K": V.triples(t)[1]} for t in TARGETS}
    th = {}
    for t in TARGETS:
        m = jload(DER / f"mnull_{t}.json")
        s = jload(DER / f"snull_{t}.json")
        parts, T_ = threshold_parts(t)
        th[t] = {"rz_T_up95": T_, "parts": parts, "K": inv[t]["K"], "units": inv[t]["units"],
                 "synthetic": {k: v for k, v in m.items() if k not in ("per_unit", "pool")},
                 "shuffle": {k: v for k, v in s.items() if k != "per_unit"}, "ushuf": ushuf_fit(t)}
    out = {"frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "workstream": "M8.86 (H304)",
           "family": {"items": len(its), "words_hs1": int(sum(r["n1"] for r in its)), "words_hs2": int(sum(r["n2"] for r in its)),
                      "letters": int(sum(r["nl"] for r in its)),
                      "by_group": {g: {"items": sum(1 for r in its if r["group"] == g),
                                       "words": int(sum(r["n1"] for r in its if r["group"] == g))} for g in GROUPS}},
           "targets": {"B3": "618 numbers, largest 975", "B1_part2": "B1[206:], 314 numbers, largest 2906; B1[207:] is the same "
                       "less its first number: a key for B1[207:] is a key for B1[206:] with one wrong number, which both "
                       "pipelines tolerate, so it is not scanned separately (as M8.44 and M8.82)", "B1": "520 numbers, largest 2906",
                       "key_length": "the scans slide the ciphers' own numbers over each text; the exact pipeline also scores "
                                     "B1's numbers <= 1312 (Beale's Declaration numbering ends at 1312)"},
           "exact": {"statistics": "as M8.44 and M8.82 (gutenberg_scan.score_body, letter_scan.score_letters, slip refinement of "
                                   f"the top {V.REFINE_TOP} raw starts of items of >= {V.REFINE_MIN_WORDS:,} words)",
                     "null": xn, "z_threshold": V.word_threshold(), "alpha_walk_threshold": V.Z_WORD,
                     "refine": {"K": V.refine_K(), "gain_threshold_a0.01": V.gain_threshold(),
                                "rule": "drift_refine's null tail (zconst >= 3.5) at this K, alpha = 0.01"},
                     "found_rule": "the best start within 12 words of the true start has z >= the z threshold, or (B3, B1 "
                                   "part 2; items of >= 20,000 words) it is among the item's top 3 raw starts and its slip "
                                   "refinement gains >= the gain threshold (m836_period_targets.detect)"},
           "matcher": {"unit": "a text is cut into units of 24,000 starts, a last piece under 8,000 joined to the unit before "
                               "it (one unit for a text of up to 32,000 starts); a text is scanned for a target only if it has "
                               f"the target's largest number + {S_MIN:,} words, so no unit has fewer than {S_MIN:,} starts "
                               "(M8.82: + 500)",
                       "conventions": CONVS, "inventory": inv, "thresholds": th, "threshold_rule": THRESHOLD_RULE,
                       "null": {"share": R.NULL_SHARE, "pool": jload(DER / "mnull_B3.json")["pool"],
                                "dropped_from_pool": sorted(V.DROP_POOL),
                                "synthetic": "newspapers_scan.synth_cipher (the target's length and number distribution, "
                                             "English plaintext, Beale-style slips, keyed on a pool book) over a random "
                                             f"{R.NULL_SHARE:.0%} of the (item, convention, unit) triples",
                                "shuffle": "a seeded shuffle of the target's own numbers, new for each unit, over another "
                                           f"random {R.NULL_SHARE:.0%} of the triples",
                                "ushuf": "a seeded shuffle of the target's own numbers, new for each unit, over every hs1 unit "
                                         "of every item"},
                       "found_rule": "a candidate whose decode matches at least 25% of the planted plaintext "
                                     "(newspapers.KEY_ACC) has rz >= the target's threshold, in the unit that holds the key"},
           "sensitivity": sensitivity(th),
           "rates": {k: v for k, v in Rt.items() if k != "items"},
           "rates_per_book_measured": {k: v for k, v in Rt["items"].items() if v["measured"]},
           "power": V.power_tables(),
           "controls": {"n_per_group": V.N_BOOK, "slips": "drift_refine.DOI_SLIP_RATE, 5 in 81 ten-word intervals",
                        "hyphen_convention": "hyphenated word = 1"},
           "band_rule": "Per group and cipher (acceptance rule C with M8.8's rule), from the OCR-tolerant matcher's control "
                        "power: closed needs power >= 0.80 and the group's measured event rate <= 1.25%; power >= 0.80 with "
                        "a higher rate, or power 0.50-0.80: evidence against; below 0.50: too weak to decide; a group whose "
                        "rate is unmeasured is too weak to decide. The power is the lower of the synthetic and the natural "
                        f"arm (a group with fewer than {V.NAT_MIN} natural trials uses the synthetic arm alone). A group is "
                        f"closed only if at least {int(100 * V.CLOSE_SHARE)}% of its words lie in items whose own measured "
                        "rate is at most 1.25%; otherwise it is evidence against at best, and the closed band is given for "
                        "those items alone from the natural trials placed in them. The exact pipeline's power is reported "
                        "beside it. Bands are given per group; no band is pooled over the groups.",
           "after_the_pass": "Any candidate at or above a frozen threshold goes through the acceptance rule: A2 (held-out "
                             "halves, z >= 3 in both directions, m836b's method), A4 (the key span is not a list, index, "
                             "catalog or table, read by eye), then A3-A7. If a matcher threshold is crossed, a second "
                             "seeded shuffle of that target (another seed than the scan of every unit) is scanned over every "
                             "hs1 unit and reported beside it; it changes no threshold and no band.",
           "seen_before_design": SEEN,
           "module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "m882_module_sha256": hashlib.sha256(Path(R.__file__).read_bytes()).hexdigest(),
           "m844_module_sha256": hashlib.sha256(Path(V.__file__).read_bytes()).hexdigest()}
    jdump(out, V.FROZEN, indent=1)
    write_report()
    log("frozen at " + out["frozen_at"] + ": matcher " + json.dumps({t: round(v["rz_T_up95"], 3) for t, v in th.items()})
        + f"; exact z {out['exact']['z_threshold']}, gain {out['exact']['refine']['gain_threshold_a0.01']}")


def sensitivity(th):
    """Pre-registered before the real pass, informational only: control power at the highest rz any null
    reached (for each target, the shuffled scan of every unit's maximum). One family's null maximum is about
    the median of the family maximum, not its 1% point, so this is not a threshold at alpha = 0.01 and gives
    no band; it shows how much power the frozen rule's unstable fourth term costs."""
    ov = {t: th[t]["parts"]["null_max"] for t in TARGETS}
    pt = V.power_tables(ov)["per_group"]
    return {"rz": ov, "rule": SENS_RULE,
            "power": {g: {t: {"band_power": pt[g]["targets"][t]["band_power"], "arm": pt[g]["targets"][t]["band_arm"],
                              "m_syn": pt[g]["targets"][t]["m_syn"]["power"], "m_nat": pt[g]["targets"][t]["m_nat"]["power"]}
                          for t in TARGETS} for g in GROUPS}}


SENS_RULE = ("informational, not at alpha = 0.01: the matcher's control power at the highest rz any null reached (one "
             "realization of the family's null maximum, about its median); real units at or above it are counted and "
             "go through A2 and A4 like a crossing, but no band is drawn from this read")


def cmd_mark(args):
    h = subprocess.run(["git", "log", "-1", "--format=%H %cI", "--grep", FREEZE_SUBJECT, "--fixed-strings"],
                       cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if not h:
        raise SystemExit("no freeze commit found")
    V.FREEZE_MARK.write_text(h + "\n")
    print(h)


# =========================================================================== post hoc (only if a real unit crosses)
def cmd_posthoc(args):
    """A second shuffle (seed differs from ushuf's) of a target over every hs1 unit, as the real pass scans."""
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    V.frozen_or_exit()
    T = V.targets()
    part, nparts = (int(x) for x in args.part.split("/"))
    its = V.items()
    for t in args.targets.split(","):
        ti = TARGETS.index(t)
        maxc = int(T[t].max())
        outp = DER / "posthoc" / f"{t}.part{part}.jsonl"
        outp.parent.mkdir(parents=True, exist_ok=True)
        done = {r["id"] for r in jl(outp)}
        for n_it, it in enumerate(its):
            if n_it % nparts != part or it["id"] in done:
                continue
            if V.STOP.exists():
                log("posthoc: STOP")
                return
            W = V.W_of(it["id"], "hs1")
            us = []
            for k, (a, n) in enumerate(V.munits(len(W), maxc)):
                rng = np.random.default_rng([SEED, 13, ti, n_it, k])
                cp = NP.OCRCipher(rng.permutation(T[t]))
                r = NP.issue_scan(M2.unit_slice(W, a, n, cp.maxc), cp)
                us.append([int(n), int(len(r["rz"])), round(float(r["rz"].max()), 3)])
            with outp.open("a") as f:
                f.write(json.dumps({"id": it["id"], "n_it": n_it, "group": it["group"], "units": us}) + "\n")
        log(f"posthoc {t} part {part} done")


def shuffle_vs_real(t, folder):
    d = DER / folder
    rows = {r["id"]: r for p in sorted(d.glob(f"{t}.part*.jsonl")) for r in jl(p)} if d.exists() else {}
    sh = [u[2] for r in rows.values() for u in r["units"]]
    if not sh:
        return None
    thr = jload(V.FROZEN)["matcher"]["thresholds"][t]["rz_T_up95"]
    real = [u["rz_max"] for r in V.scan_rows(f"{t}.hs1.") for u in r["units"]]
    return {"units": len(sh), "threshold": thr, "shuffled_at_or_above": sum(1 for x in sh if x >= thr),
            "shuffled_top5": sorted(sh, reverse=True)[:5], "real_units": len(real),
            "real_at_or_above": sum(1 for x in real if x >= thr), "real_top5": sorted(real, reverse=True)[:5],
            "q_shuffled": {str(q): round(float(np.quantile(sh, q)), 3) for q in (0.5, 0.9, 0.99, 0.999)},
            "q_real": {str(q): round(float(np.quantile(real, q)), 3) for q in (0.5, 0.9, 0.99, 0.999)} if real else None}


def sens_hits():
    """Real unit candidates at or above the sensitivity value (and below the frozen threshold)."""
    fz = jload(V.FROZEN)
    out = {}
    for t in TARGETS:
        st, thr = fz["sensitivity"]["rz"][t], fz["matcher"]["thresholds"][t]["rz_T_up95"]
        for conv in CONVS[t]:
            for r in V.scan_rows(f"{t}.{conv}."):
                for u in r["units"]:
                    for c in u["top"]:
                        if st <= c["rz"] < thr:
                            k = (r["id"], t, conv, u["unit"], c["start"])
                            if k not in out or c["rz"] > out[k]["rz"]:
                                out[k] = dict(c, id=r["id"], group=r["group"], unit=u["unit"], first_start=u["first_start"],
                                              n_starts=u["n_starts"], conv=conv, target=t, threshold=st)
    return sorted(out.values(), key=lambda h: -h["rz"])


def cmd_a2sens(args):
    """A2 (held-out halves) for the sensitivity read's candidates, by V.cmd_a2's method."""
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    from beale.scan_triage import zshuf
    V.frozen_or_exit()
    T = V.targets()
    rng = np.random.default_rng(2)
    res = []
    for h in sens_hits():
        c = T[h["target"]]
        W = V.W_of(h["id"], h["conv"])
        U = M2.unit_slice(W, h["first_start"] - 1, h["n_starts"], int(c.max()))
        s = h["window_start"] - h["first_start"]
        half, zs = len(c) // 2, []
        for fit, test in ((c[:half], c[half:]), (c[half:], c[:half])):
            cpf = NP.OCRCipher(fit)
            out, profs = NP.ocr_refine_batch(U, cpf, [s])
            near = np.abs(test[:, None] - cpf.unum[None, :]).argmin(1)
            idx = s + test - 1 + profs[0][near]
            idx = idx[(idx >= 0) & (idx < len(U))]
            zs.append(round(float(zshuf(U[idx], rng)), 2))
        res.append(dict(h, a2_z=zs, a2_pass=all(z >= 3.0 for z in zs)))
        log(f"a2sens {h['id']} {h['target']} {h['conv']} rz {h['rz']}: held-out z {zs}")
    jdump(res, DER / "a2_sens.json", indent=1)


# =========================================================================== report
_pw, _p, _f = R._pw, R._p, R._f
# A4 read by eye from each exact-pipeline crossing's key span (2026-12-24, after the real pass): the rule excludes
# a key span that is an index, catalog, word list, table, directory or other list.
A4_READ = {
    "T00106": "fails: the key span is a list of plant common names in alphabetical order (the index of Compendium Florae Philadelphicae, 1818)",
    "T05596": "fails: the key span is a materia medica list, drug names with Latin names, in alphabetical order (Congressional Serial Set)",
    "T00181": "fails: the key span is the index of volume 2 of The Elements of Chemical Science (1819), substances in alphabetical order",
    "T06098": "fails: the key span is an index of lighthouses in the British Isles, places in alphabetical order (Congressional Serial Set)",
}


def fetch_info():
    fetched = [r for r in csv.DictReader(FETCHED.open(), delimiter="\t")] if FETCHED.exists() else []
    ver = {r["id"]: r for r in fetched if r["note"] == "verified"}
    failed = {r["id"]: r["note"] for r in fetched if r["note"] != "verified" and r["id"] not in ver}
    fc = DER / "FETCH_COMPLETE"
    return ver, failed, (json.loads(fc.read_text()) if fc.exists() else None)


def write_report():
    fz = jload(V.FROZEN)
    st = V.step0()
    allrows = st["items"]
    its = [r for r in allrows if r["keep"]]
    commit = V.FREEZE_MARK.read_text().split() if V.FREEZE_MARK.exists() else None
    summ = V.real_summary() if (DER / "scan").exists() and commit else None
    M_, X_ = (summ["matcher"], summ["exact"]) if summ else (None, None)
    scanned = bool(summ) and X_["done"] >= X_["need"] and all(M_["done"].get(k, 0) >= n for k, n in M_["need"].items())
    a2 = jload(DER / "a2.json") if (DER / "a2.json").exists() else []
    pw, Rt = fz["power"]["per_group"], fz["rates"]
    mth, ex = fz["matcher"]["thresholds"], fz["exact"]
    Tz, Tg = ex["z_threshold"], ex["refine"]["gain_threshold_a0.01"]
    n_hits = (len(M_["hits"]) + len(X_["hits"])) if summ else 0
    ver, failed, fc = fetch_info()
    ab = {(x["id"], x["target"], x["conv"], x["window_start"]): x for x in a2}
    L = []
    if scanned:
        L.append(f"Status: done ({time.strftime('%Y-%m-%d %H:%M')}). {len(its):,} texts ({sum(r['n1'] for r in its):,} words) of tier "
                 "T2 scanned with M8.82's pipelines for B3, B1 part 2 and B1; "
                 + ("no candidate at or above a frozen threshold." if not n_hits else
                    f"{n_hits} candidate(s) at or above a frozen threshold, recorded below; none is called a find here.")
                 + f" Thresholds frozen in commit {commit[0][:7]} ({commit[1]}).")
    else:
        L.append(f"Status: pre-registered ({time.strftime('%Y-%m-%d %H:%M')}); thresholds and control power frozen "
                 f"{fz['frozen_at']}; the real pass has not been run"
                 + (f" in full (exact pipeline {X_['done']}/{X_['need']} items; matcher {M_['done']})." if summ else "."))
    L += ["", "# M8.86 (H304): key scan of the Internet Archive's US serials and other US items of 1801-1822 (tier T2)", ""]
    if scanned:
        L += ["## Bottom line", ""]
        if not n_hits:
            L.append(f"- **No find.** Nothing in the {len(its):,} texts reaches a frozen threshold in either pipeline.")
        else:
            n_pass = sum(1 for h in M_["hits"] if ab.get((h["id"], h["target"], h["conv"], h["window_start"]), {}).get("a2_pass"))
            L.append(f"- **{len(M_['hits'])} matcher unit candidate(s) and {len(X_['hits'])} exact-pipeline candidate(s) are at or "
                     f"above a frozen threshold**; {n_pass} of {len(M_['hits'])} matcher candidates pass the held-out-halves check "
                     "(A2). Details under Result.")
            if X_["hits"] and all(A4_READ.get(h["id"], "").startswith("fails") for h in X_["hits"]):
                L.append(f"- **No find.** The {len(X_['hits'])} exact-pipeline crossings are alphabet walks (the construction-source "
                         f"detector) in {len({h['id'] for h in X_['hits']})} texts, each an index or alphabetical list (plants, "
                         "drugs, chemical substances, lighthouses); they fail A4. The matcher's only candidates are the "
                         "sensitivity read's, below the frozen threshold, and they fail A2.")
        for t in TARGETS:
            b = max((M_["best"][f"{t}|{c}"] for c in CONVS[t] if M_["best"].get(f"{t}|{c}")), key=lambda c: c["rz"])
            L.append(f"- **{TNAME[t]}** (highest matcher rz {b['rz']} against {mth[t]['rz_T_up95']:.2f}): " + "; ".join(
                f"{GNAME[g]} {pw[g]['targets'][t]['band_if_no_hit']} ({_f(pw[g]['targets'][t]['band_power'])})"
                for g in GROUPS if pw[g]["items"]) + ".")
        L.append("")
    L += ["## Question", "",
          "Is B3, B1 part 2 or B1 a book cipher keyed on a US serial (periodical, almanac, register, government series) or "
          "another US item of 1801-1822 that the Internet Archive holds as a scan with an OCR text layer, outside the "
          "books and pamphlets M8.82 scanned? The texts are uncorrected OCR, so the second question is how much such a "
          "scan can see, group by group.", "",
          "## Design", "",
          "M8.82's pipelines, imported unchanged (`beale/m882_ia_rest.py`, which drives `beale/m844_virginia_imprints.py`); "
          "this workstream's module `beale/m886_ia_t2.py` points them at its own inputs, seed (886) and folder.", "",
          "- **Texts.** The `_djvu.txt` layer of each verified item; Google's preface page and page stamps removed, lines of "
          "numerals dropped, line-end hyphens joined.",
          f"- **Exact-count pipeline**: {ex['statistics']}.",
          "- **OCR-tolerant matcher** (M8.8, M8.36b, M8.44, M8.82): in every window of 60 starts the best exact-count start "
          "is refined against word splits, merges, drops and insertions and Beale's marker slips; `rz` is the refined z "
          "standardized within its scan unit. " + fz["matcher"]["unit"][0].upper() + fz["matcher"]["unit"][1:] + ". B3 is "
          "scanned with a hyphenated word counted as one word and as two; B1 part 2 and B1 as one.",
          "- **Targets**: B3; B1 part 2 = `B1[206:]`; B1 whole. " + fz["targets"]["B1_part2"].split("; ", 1)[1][0].upper()
          + fz["targets"]["B1_part2"].split("; ", 1)[1][1:] + ". " + fz["targets"]["key_length"][0].upper()
          + fz["targets"]["key_length"][1:] + ".",
          "- **Groups**: by who scanned the item, since that sets the OCR quality: " + "; ".join(
              f"{GNAME[g]} ({fz['family']['by_group'][g]['items']:,} items, {fz['family']['by_group'][g]['words']:,} words)"
              for g in GROUPS) + ".", ""]
    dropped = [r for r in allrows if not r["keep"]]
    L += ["## Step 0: the texts", ""]
    if fc:
        L.append(f"Approved: {fc['approved_files']:,} T2 text layers, {fc['approved_bytes']:,} bytes (exact; inside the approved "
                 f"interval 6,380,000,000-8,590,000,000). **Fetched and verified: {len(ver):,}** "
                 f"({sum(int(r['size_bytes']) for r in ver.values()):,} bytes); not fetched: {len(failed)}"
                 + (" (" + "; ".join(f"{k}: {v}" for k, v in list(failed.items())[:12]) + ")" if failed else "") + ".")
    L.append(f"**{len(its):,} kept** of {len(allrows):,}, **{sum(r['n1'] for r in its):,} words** (hyphenated = 1; "
             f"{sum(r['n2'] for r in its):,} as two), {sum(r['nl'] for r in its):,} letters.")
    L += ["", f"| Group | Items | Words | Long enough for B3 (975) | Long enough for B1 (2,906) | Scanned by the matcher (>= {S_MIN:,} starts): B3 / B1 |",
          "|---|---|---|---|---|---|"]
    for g in GROUPS + ("all",):
        mem = [r for r in its if g == "all" or r["group"] == g]
        L.append(f"| {GNAME[g]} | {len(mem):,} | {sum(r['n1'] for r in mem):,} | {sum(1 for r in mem if r['long']['B3']):,} | "
                 f"{sum(1 for r in mem if r['long']['B1']):,} | {sum(1 for r in mem if r['matcher']['B3|hs1']):,} / "
                 f"{sum(1 for r in mem if r['matcher']['B1|hs1']):,} |")
    dc = Counter(("too short" if r["dropped_why"].startswith("too short") else "not English or unreadable OCR") for r in dropped)
    L += ["", f"**Dropped ({len(dropped)}):** " + (", ".join(f"{v} {k}" for k, v in dc.items()) or "none")
          + " (M8.44's rules: fewer than 975 words; under 10% of tokens common English function words). The list is in the JSON.", ""]
    L += ["## Measured OCR error (before any scoring)", "",
          "As M8.82: each measured item is aligned (m836's segment aligner) to Gutenberg copies the project holds whose author "
          "and title match, and to up to two other scans of the same title in this set (seeded sample). An event is a change "
          "of the running word offset; a rate from two scans is halved; fewer than 1,000 aligned words leaves an item "
          "unmeasured (it takes its group's pooled rate).", "",
          "| Group | Items | Measured items | Share of the group's words in measured items | Event rate per word | Wrong first letter |",
          "|---|---|---|---|---|---|"]
    for g in GROUPS:
        v = Rt["groups"].get(g)
        if not v:
            continue
        L.append(f"| {GNAME[g]} | {v['items']:,} | {v['items_measured']} | {_p(v['share_of_words_in_measured_items'], 0)} | "
                 f"{_p(v['r'])}{'' if v['measured'] else ' (unmeasured)'} | {_p(v['g'])} |")
    rb = fz["rates_per_book_measured"]
    nc = sum(1 for v in rb.values() if v["basis"] == "clean copy")
    L += ["", f"Measured items: {len(rb)} ({nc} against a clean copy, {len(rb) - nc} from two scans).", ""]
    xn = ex["null"]
    L += [f"## Pre-registration (frozen {fz['frozen_at']}, before any real cipher was scored on these texts)", "",
          "Frozen file: `data/derived/ia_t2/frozen.json` (untracked folder; its content is in `results/ia_t2.json` under "
          "`frozen`). The freeze commit's subject is \"" + FREEZE_SUBJECT + "\".", "",
          "**Seen before the freeze.** " + fz["seen_before_design"], "",
          "### Exact-count pipeline", "",
          f"- **Null**: {xn['rounds']} round(s) of shuffled B3, B1, B1 <= 1312 and B1 part 2 through every item and stream: "
          f"{xn['family_starts_per_round']:,} starts per round; family maximum per round {xn['family_max_per_round']}; z expected "
          f"0.01 times in a family of this size, from the tail fit: {xn['fitted_family_threshold']}.",
          f"- **Threshold, word and letter z: {Tz}** (the larger of 7.0 and the fitted value). Alphabet walk: z >= {ex['alpha_walk_threshold']}.",
          f"- **Slip refinement**: K = {ex['refine']['K']}; gain threshold {Tg} ({ex['refine']['rule']}).",
          f"- **Found**: {ex['found_rule']}.", "",
          "### OCR-tolerant matcher", "",
          f"**Nulls.** Synthetic: {fz['matcher']['null']['synthetic']}. Shuffled: {fz['matcher']['null']['shuffle']}. "
          f"Scan of every unit: {fz['matcher']['null']['ushuf']}. **Threshold rule**: {fz['matcher']['threshold_rule']}.", "",
          "| Cipher | Units in the scan | K (windows) | Null units, synthetic / shuffled / every unit | Synthetic GPD upper 95% | "
          "Shuffled GPD upper 95% | Highest null rz | Per-unit maxima GPD upper 95% (point) | **Threshold** |",
          "|---|---|---|---|---|---|---|---|---|"]
    for t in TARGETS:
        v = mth[t]
        p = v["parts"]
        u = v["ushuf"]
        L.append(f"| {TNAME[t]} | {v['units']:,} | {v['K']:,} | {v['synthetic']['n_units']:,} / {v['shuffle']['n_units']:,} / "
                 f"{u['units']:,} | {p['synthetic_T_up95']:.2f} | {p['shuffle_T_up95']:.2f} | {p['null_max']:.2f} | "
                 f"{p['ushuf_unit_max_T_up95']:.2f} ({u['fit']['T_point']:.2f}) | **{v['rz_T_up95']:.2f}** |")
    L += ["", "**Held-out check of the per-unit-maxima fit** (fit on the units of half the items, count the other half's "
          "shuffled unit maxima at or above it; at alpha = 0.01 over the family about 0.005 are expected per half):", "",
          "| Cipher | Fit on | Upper 95% (point) | Test units | Test units at or above upper 95% / point |", "|---|---|---|---|---|"]
    for t in TARGETS:
        for h in mth[t]["ushuf"]["halves"]:
            L.append(f"| {TNAME[t]} | {h['fit_on']} | {h['T_up95']:.2f} ({h['T_point']:.2f}) | {h['test_units']:,} | "
                     f"{h['test_exceed_T_up95']} / {h['test_exceed_T_point']} |")
    L += ["", "Shuffled per-unit maxima by unit size (scan of every unit):", "",
          "| Cipher | " + " | ".join(f"{k} starts: units, max" for k in mth["B3"]["ushuf"]["by_unit_starts"]) + " |",
          "|---|" + "---|" * len(mth["B3"]["ushuf"]["by_unit_starts"])]
    for t in TARGETS:
        bs = mth[t]["ushuf"]["by_unit_starts"]
        L.append(f"| {TNAME[t]} | " + " | ".join(f"{bs[k]['units']:,}, {bs[k]['max']:.2f}" if k in bs else "-"
                                                 for k in mth["B3"]["ushuf"]["by_unit_starts"]) + " |")
    se = fz.get("sensitivity")
    if se:
        L += ["", "**Sensitivity read** (" + se["rule"] + "). Matcher power for the band at these values:", "",
              "| Group | " + " | ".join(f"{TNAME[t]} at rz {se['rz'][t]:.2f}" for t in TARGETS) + " |", "|---|---|---|---|"]
        for g in GROUPS:
            if pw[g]["items"]:
                L.append(f"| {GNAME[g]} | " + " | ".join(f"{_f(se['power'][g][t]['band_power'])}" for t in TARGETS) + " |")
    L += ["", f"**Found.** {fz['matcher']['found_rule']}.", "",
          "### Controls", "",
          f"{fz['controls']['n_per_group']} trials per group, target and arm (15 for the no-slip exact arm). Every planted key "
          "has Beale-style slips (5 in 81 ten-word intervals), homophones weighted like the target's numbers and an English "
          "plaintext; a hyphenated word counts as one.", "",
          "- **Synthetic, matcher**: a clean book slice is numbered, re-noised at the item's measured rate (its group's pooled "
          "rate if unmeasured) and spliced into one scan unit of an item of the group, drawn in proportion to its starts.",
          "- **Synthetic, exact pipeline**: the key is numbered on the item's own stream, which is then re-noised at the item's "
          "rate. `exact` is the same with no slips and no noise.",
          "- **Natural (reprints), both pipelines on one cipher**: the key is numbered on a clean copy or a second scan, from a "
          "word the OCR measurement aligned, and searched in the item's own OCR text.", "",
          "Power with Wilson 95% intervals:", "",
          "| Group | Event rate | Cipher | Matcher, synthetic | Matcher, natural | Exact, synthetic | Exact, natural | Exact, no slips "
          "or noise | **Matcher power for the band** | Band if nothing crosses |", "|---|---|---|---|---|---|---|---|---|---|"]
    for g in GROUPS:
        d = pw[g]
        if not d["items"]:
            continue
        rate = d["rate"]
        rs = _p(rate.get("r")) + ("" if rate.get("measured") else " (unmeasured)")
        for t in TARGETS:
            v = d["targets"][t]
            L.append(f"| {GNAME[g]} | {rs} | {TNAME[t]} | {_pw(v['m_syn'])} | {_pw(v['m_nat'])} | {_pw(v['x_syn'])} | {_pw(v['x_nat'])} | "
                     f"{_pw(v['x_exact'])} | **{_f(v['band_power'])}** ({v['band_arm']}) | {v.get('band_if_no_hit', '-')} |")
    L += ["", "Items with their own measured rate at or below 1.25% (the only ones a closed band can cover):", "",
          "| Group | Items | Words (share of the group) | Cipher | Matcher, natural trials in these items | Band for these items |",
          "|---|---|---|---|---|---|"]
    for g in GROUPS:
        if not pw[g]["items"]:
            continue
        for t in TARGETS:
            c = pw[g]["targets"][t]["closure_subset"]
            L.append(f"| {GNAME[g]} | {c['items']} | {c['words']:,} ({_p(c['share_of_group_words'], 0)}) | {TNAME[t]} | {_pw(c)} | "
                     f"{c['band_if_no_hit']} |")
    L += ["", "**Band rule.** " + fz["band_rule"], "", "**After the pass.** " + fz["after_the_pass"], ""]
    if scanned:
        byid = {r["id"]: r for r in its}
        L += ["## Result", "", "### OCR-tolerant matcher", "",
              "| Cipher | Convention | Items scanned | Units scanned | Highest rz | Threshold | Item, unit |", "|---|---|---|---|---|---|---|"]
        for t in TARGETS:
            for conv in CONVS[t]:
                b = M_["best"][f"{t}|{conv}"]
                L.append(f"| {TNAME[t]} | {conv} | {M_['done'][f'{t}|{conv}']:,} | {M_['n_units'][f'{t}|{conv}']:,} | {b['rz']} | "
                         f"{mth[t]['rz_T_up95']:.2f} | {b['id']} `{byid[b['id']]['ident'][:60]}` ({GNAME[b['group']]}), unit {b['unit']} |")
        L += ["", "### Exact-count pipeline", "", f"Items scanned: {X_['done']:,}.", "",
              "| Statistic | Cipher | Highest value | Threshold | Item |", "|---|---|---|---|---|"]
        for k in sorted(X_["best"]):
            fam, t = k.rsplit("|", 1)
            b = X_["best"][k]
            L.append(f"| {fam} | {TNAME.get(t, t)} | {b['value']} | {b['threshold']} | {b['id']} `{byid[b['id']]['ident'][:50]}` |")
        L += ["", "### Candidates at or above a threshold", ""]
        if not n_hits:
            L += ["None.", ""]
        else:
            for h in M_["hits"]:
                x = ab.get((h["id"], h["target"], h["conv"], h["window_start"]))
                L.append(f"- Matcher: {h['id']} `{byid[h['id']]['ident']}` ({GNAME[h['group']]}), {TNAME[h['target']]}, {h['conv']}, "
                         f"unit {h['unit']} ({h['n_starts']:,} starts): rz {h['rz']} against {h['threshold']:.2f} (z_ref {h['z_ref']}, "
                         f"slips {h['slips']}), start word {h['start']}; decode `{h['decode'][:90]}` (index of coincidence "
                         f"{V._ioc(h['decode']):.3f}); held-out halves (A2, z >= 3 needed in both): "
                         + (f"{x['a2_z']} -> {'pass' if x['a2_pass'] else 'fail'}" if x else "not run") + ".")
            for h in X_["hits"]:
                val = f"gain {h['gain']}" if h["stat"] == "refine" else f"z {h['z']}"
                L.append(f"- Exact pipeline: {h['id']} `{byid[h['id']]['ident']}` ({GNAME[h['group']]}), {h['stat']}"
                         f"{' (' + h['hyphens'] + ')' if h.get('hyphens') else ''}, {TNAME.get(h['target'], h['target'])}: {val} "
                         f"against {h['threshold']}, start {h['start']}; decode `{(h.get('decoded') or '')[:90]}`; tags: decode_ioc "
                         f"{h.get('decode_ioc')}, index_like {h.get('index_like')}, cap_density {h.get('cap_density')}; key span begins "
                         f"\"{(h.get('key_words') or '')[:110]}\"; A4: " + A4_READ.get(h["id"], "not read") + ".")
            L.append("")
        L += ["### Shuffled ciphers against the real ones, every unit", "",
              "| Cipher | Scan | Units | Frozen threshold | Shuffled: units at or above | Shuffled: five highest | Real: units at or above | Real: five highest |",
              "|---|---|---|---|---|---|---|---|"]
        for t in TARGETS:
            for folder, name in (("ushuf", "before the freeze"), ("posthoc", "after the pass")):
                v = shuffle_vs_real(t, folder)
                if v:
                    L.append(f"| {TNAME[t]} | {name} | {v['units']:,} | {v['threshold']:.2f} | {v['shuffled_at_or_above']} | "
                             f"{v['shuffled_top5']} | {v['real_at_or_above']} | {v['real_top5']} |")
        sa = jload(DER / "a2_sens.json") if (DER / "a2_sens.json").exists() else None
        se = fz["sensitivity"]
        L += ["", "### Sensitivity read (informational; not at alpha = 0.01)", "",
              "Real unit candidates at or above the highest null rz (" + ", ".join(f"{TNAME[t]} {se['rz'][t]:.2f}" for t in TARGETS)
              + ") and below the frozen threshold:", ""]
        sh = sa if sa is not None else [dict(h, a2_z=None, a2_pass=None) for h in sens_hits()]
        if not sh:
            L.append("None.")
        for h in sh:
            L.append(f"- {h['id']} `{byid[h['id']]['ident']}` ({GNAME[h['group']]}), {TNAME[h['target']]}, {h['conv']}, unit {h['unit']} "
                     f"({h['n_starts']:,} starts): rz {h['rz']}; decode `{h['decode'][:80]}`; A2: "
                     + (f"{h['a2_z']} -> {'pass' if h['a2_pass'] else 'fail'}" if h.get("a2_z") else "not run") + ".")
        L += ["", "### Best candidate per cipher (matcher)", ""]
        for t in TARGETS:
            b = max((M_["best"][f"{t}|{c}"] for c in CONVS[t]), key=lambda c: c["rz"])
            L.append(f"- {TNAME[t]}: rz {b['rz']} (z_ref {b['z_ref']}, {b['slips']:.0f} slips) at word {b['start']} of {b['id']} "
                     f"`{byid[b['id']]['ident'][:60]}`, {b['conv']}; decode `{b['decode'][:80]}`.")
        L += ["", "### Highest value per group", "",
              "| Group | " + " | ".join(f"{TNAME[t]}: rz (threshold {mth[t]['rz_T_up95']:.2f})" for t in TARGETS) + " | "
              + " | ".join(f"{TNAME[t]}: exact z (threshold {Tz})" for t in TARGETS) + " |", "|---|" + "---|" * 6]
        for g in GROUPS + ("all",):
            L.append(f"| {GNAME[g]} | " + " | ".join(str(M_["group_max"].get(f"{t}|{g}", {}).get("rz", "-")) for t in TARGETS) + " | "
                     + " | ".join(str(X_["group_max"].get(f"{t}|{g}", {}).get("z", "-")) for t in TARGETS) + " |")
        L += ["", "## Bands", "", "From the matcher's control power (in brackets), by the frozen rule.", "",
              "| Group | Event rate | B3 | B1 part 2 | B1 (whole) |", "|---|---|---|---|---|"]
        for g in GROUPS:
            if not pw[g]["items"]:
                continue
            tg = pw[g]["targets"]
            rate = pw[g]["rate"]
            L.append(f"| {GNAME[g]} | {_p(rate.get('r'))}{'' if rate.get('measured') else ' (unmeasured)'} | "
                     + " | ".join(f"{tg[t]['band_if_no_hit']} ({_f(tg[t]['band_power'])})" for t in TARGETS) + " |")
        L += ["", "Within each group, the items measured at 1.25% or less:", "", "| Group | Items (words) | B3 | B1 part 2 | B1 (whole) |",
              "|---|---|---|---|---|"]
        for g in GROUPS:
            if not pw[g]["items"]:
                continue
            cs = {t: pw[g]["targets"][t]["closure_subset"] for t in TARGETS}
            L.append(f"| {GNAME[g]} | {cs['B3']['items']} ({cs['B3']['words']:,}) | "
                     + " | ".join(f"{cs[t]['band_if_no_hit']} ({_f(cs[t]['power'])})" for t in TARGETS) + " |")
        L += ["", "The bands apply to a cipher and group in which no candidate survives the acceptance rule.", ""]
    n_ser = sum(1 for r in its if r.get("serial"))
    L += ["## Coverage", "",
          f"- **Files**: {len(ver):,} T2 text layers verified; {len(its):,} in the family ({n_ser:,} flagged serial by the "
          f"catalog title or collection); {len(dropped)} dropped (Step 0).",
          f"- **Words**: {sum(r['n1'] for r in its):,} (hyphenated = 1), {sum(r['n2'] for r in its):,} (hyphenated = 2).",
          f"- **Not scanned by the matcher** (fewer words than the largest number + {S_MIN:,}, i.e. a unit under {S_MIN:,} "
          f"starts): {sum(1 for r in its if not r['matcher']['B3|hs1'])} kept items for B3, "
          f"{sum(1 for r in its if not r['matcher']['B1|hs1'])} for B1 and B1 part 2 "
          f"({sum(r['n1'] for r in its if not r['matcher']['B3|hs1']):,} and {sum(r['n1'] for r in its if not r['matcher']['B1|hs1']):,} "
          "words). The exact pipeline scans them all.",
          "- **Frame**: tier T2 of the manifest of 2026-12-10 (US-imprint serials by the catalog's publisher and title fields, "
          "and US libraries' items with a US subject and no place; English; dated 1801-1822 by the catalog; held items "
          "removed). The classification reads catalog fields, not title pages; the archive's year field is unreliable for some "
          "serials (M8.82's manifest notes about a thousand Congressional Serial Set volumes misdated into 1801-1822).",
          "- **Not covered**: T3 (British and other imprints), T4 (no place); T2 items with no text layer; reading rules on "
          "units (printed lines, sections); key texts in other languages.", ""]
    dev = DER / "deviations.md"
    L += ["## Deviations from M8.82", "", dev.read_text().strip() if dev.exists() else "-", "",
          "## Files", "",
          "- Code: `beale/m886_ia_t2.py` (stages `step0 refs ocr xnull mnull snull rates controls ushuf freeze mark xscan mscan a2 "
          "posthoc report`), driving `beale/m882_ia_rest.py` and `beale/m844_virginia_imprints.py` unchanged; runners "
          "`beale/m886_prefreeze.sh`, `beale/m886_run.sh`; manifest `beale/m886_manifest.py`; fetch `beale/m886_fetch.py`.",
          "- `data/raw/ia_t2.planned_manifest.tsv`, `data/raw/ia_t2.summary.json`, `data/raw/ia_t2.manifest.tsv` (per file: size, "
          "md5 check, sha256), `data/raw/ia_t2.fetch.log`, `data/raw/ia_t2.run.log`, `data/raw/ia_t2_meta/requests.log`.",
          "- `results/ia_t2.json`; `data/derived/ia_t2/` (untracked): `step0.json`, `streams/`, `refs/`, `refs.json`, "
          "`ocr_books*.jsonl`, `align/`, `xnull.json`, `mnull_*`, `snull_*`, `ushuf/`, `controls.part*.jsonl`, `frozen.json`, "
          "`scan/`, `run.log`.", ""]
    RES_MD.write_text("\n".join(L), encoding="utf-8")
    slim = [{k: v for k, v in r.items() if k not in ("head", "title", "author", "printer")} for r in allrows]
    jdump({"status": L[0], "frozen": fz, "freeze_commit": commit, "real": summ, "a2": a2,
           "shuffle_vs_real": {t: {f: shuffle_vs_real(t, f) for f in ("ushuf", "posthoc")} for t in TARGETS} if summ else None,
           "fetch": {"verified": len(ver), "verified_bytes": sum(int(r["size_bytes"]) for r in ver.values()),
                     "not_fetched": failed, "fetch_complete": fc},
           "step0": {"items": slim}, "deviations": dev.read_text().strip() if dev.exists() else None}, RES_JSON, indent=1)


def cmd_report(args):
    write_report()
    print(RES_MD.read_text()[:2000])


def cmd_rates(args):
    R._merge_ocr()
    print(json.dumps(V.rates()["groups"], indent=1))


def cmd_ushufstat(args):
    for t in TARGETS:
        u = ushuf_fit(t)
        if u:
            print(t, json.dumps({k: v for k, v in u.items() if k != "fit"}), json.dumps({k: u["fit"][k] for k in ("T_point", "T_up95", "xi", "u", "max", "N")}))
    for t in TARGETS:
        if (DER / f"snull_{t}.json").exists() and (DER / f"mnull_{t}.json").exists():
            print(t, threshold_parts(t))


# =========================================================================== dispatch
V_STAGES = {"step0", "xnull", "mnull", "controls", "xscan", "mscan", "a2"}
R_STAGES = {"refs", "ocr", "snull"}
OWN = {"ushuf", "freeze", "mark", "report", "rates", "posthoc", "ushufstat", "a2sens"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in sorted(V_STAGES | R_STAGES | OWN):
        p = sp.add_parser(name)
        if name in ("mnull", "snull", "mscan", "controls", "posthoc", "ushuf"):
            p.add_argument("--targets", default=",".join(TARGETS))
        if name in ("controls", "xscan", "mscan", "ocr", "posthoc", "ushuf"):
            p.add_argument("--part", default="0/1")
        if name == "freeze":
            p.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    DER.mkdir(parents=True, exist_ok=True)
    if args.cmd in ("xscan", "mscan", "a2", "a2sens", "posthoc") and not V.FREEZE_MARK.exists():
        raise SystemExit("freeze, commit and mark first")
    if args.cmd in V_STAGES:
        return getattr(V, "cmd_" + args.cmd)(args)
    if args.cmd in R_STAGES:
        return getattr(R, "cmd_" + args.cmd)(args)
    return globals()["cmd_" + args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
