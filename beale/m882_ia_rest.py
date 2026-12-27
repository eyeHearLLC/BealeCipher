"""M8.82 (ledger H300), phase 2: key scan of the Internet Archive's American books and pamphlets of
1801-1822 beyond the Virginia subset (tier T1 of data/raw/ia_1801_1822_rest.planned_manifest.tsv):
uncorrected OCR text layers under data/raw/ia_1801_1822_rest/<identifier>/<file>_djvu.txt.

M8.44's two pipelines, imported unchanged from beale/m844_virginia_imprints.py, which this module
points at its own inputs and outputs (paths, seed, groups) before calling it:
  exact    the exact-count scan (gutenberg_scan.score_body, letter_scan.score_letters, slip refinement)
  matcher  M8.8's OCR-tolerant matcher (beale.newspapers), statistic rz per scan unit of 24,000 starts

What differs from M8.44 (all fixed before any real cipher is scored; the report's Deviations):
  groups   by who scanned the book, which drives OCR quality: Google Books scans, National Library of
           Medicine scans, other library scans (Internet Archive scanning centers). No newspapers.
  ocr      books only, against clean Gutenberg copies matched by author and title, and against other
           scans of the same title in this set, on a seeded sample (the family is 45 times M8.44's books)
  nulls    the matcher's null scans 3% of the scan units (M8.44: 10%), and a second null is added:
           seeded shuffles of the target's own numbers over another 3% of the units. M8.44's post hoc
           check showed the synthetic null alone set B1's threshold too low. The frozen threshold is
           the largest of: the synthetic null's GPD upper 95% over the family's windows, the shuffle
           null's GPD upper 95% over the windows, and the highest rz either null reached. (A fit to the
           shuffle null's per-unit maxima was planned as a fourth term and dropped before the freeze:
           its extrapolation was unstable; its values are reported.)
  xnull    1 round of shuffled ciphers through every item and stream (M8.44: 6); one round of this
           family has more starts than M8.44's six rounds together, so the tail fit has more data
  posthoc  pre-registered here: if a unit crosses a frozen matcher threshold, one seeded shuffle of
           that target is scanned over every unit, as M8.44 did after the fact

Order of work (nothing before `xscan`/`mscan` scores a real cipher; both refuse to run before the
freeze commit is recorded):
  step0 refs ocr xnull mnull snull controls freeze  [commit]  mark  xscan mscan a2 [posthoc] report

Run as  .venv/bin/python -I beale/m882_ia_rest.py <command>  (-I: the inputs are downloads).
Writes only data/derived/ia_rest/ and results/ia_rest.{md,json}.
"""
import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from beale import m844_virginia_imprints as V   # noqa: E402

DER = Path(__import__("os").environ.get("M882_TEST_DER") or ROOT / "data/derived/ia_rest")   # test runs only: a scratch folder
TEST_LIMIT = int(__import__("os").environ.get("M882_TEST_LIMIT") or 0)                          # test runs only: first n items
PLANNED = ROOT / "data/raw/ia_1801_1822_rest.planned_manifest.tsv"
FETCHED = ROOT / "data/raw/ia_1801_1822_rest.manifest.tsv"
RES_MD = ROOT / "results/ia_rest.md"
RES_JSON = ROOT / "results/ia_rest.json"
FREEZE_SUBJECT = "M8.82: threshold and control power frozen before the real IA 1801-1822 T1 pass"

SEED = 882
NULL_SHARE = 0.03
XNULL_ROUNDS = 1
N_BOOK = 60
OCR_SAMPLE = 2000          # items with a second scan of the same title measured (seeded sample)
OCR_GUT_MAX = 800          # items with a Gutenberg clean copy measured (all, up to this many)
PARTNERS = 2              # other scans of the same title aligned per item
GROUPS = ("goog", "nlm", "lib")
GNAME = {"goog": "Google Books scans", "nlm": "National Library of Medicine scans",
         "lib": "Other library scans (Internet Archive scanning centers)", "all": "All items"}
TARGETS = V.TARGETS
TNAME = V.TNAME
CONVS = V.CONVS

# ---------------------------------------------------------------- point M8.44's module at this workstream
V.DER = DER
V.RAW = ROOT / "data/raw/ia_1801_1822_rest"
V.MANIFEST = PLANNED
V.FETCHED = FETCHED
V.RES_MD, V.RES_JSON = RES_MD, RES_JSON          # V.write_report is never called from here
V.FROZEN = DER / "frozen.json"
V.FREEZE_MARK = DER / "FREEZE_COMMIT"
V.STOP = DER / "STOP"
V.LOG = DER / "run.log"
V.STREAMS = DER / "streams"
V.REF_DIR = DER / "refs"
V.ALIGN = DER / "align"
V.SEED = SEED
V.NULL_SHARE = NULL_SHARE
V.XNULL_ROUNDS = XNULL_ROUNDS
V.N_BOOK = N_BOOK
V.NEWS_TITLES = ()
V.BOOK_GROUPS = GROUPS
V.GNAME = GNAME
V.IMPRINT_EYE = {}
V.POSTHOC_T = (7.5, 8.0)        # post hoc power table (report only; after the real pass)
log, jdump, jload, jl, wilson, now = V.log, V.jdump, V.jload, V.jl, V.wilson, V.now


def group_of(ident):
    if ident.endswith("goog"):
        return "goog"
    if ident.endswith(".nlm.nih.gov"):
        return "nlm"
    return "lib"


def manifest_items():
    """The approved T1 rows that the fetch manifest marks verified (with their .ok marker)."""
    ok = {}
    if FETCHED.exists():
        for r in csv.DictReader(FETCHED.open(encoding="utf-8"), delimiter="\t"):
            if r["note"].strip() == "verified":
                ok[r["id"]] = ROOT / r["local_path"]
    out = []
    for r in csv.DictReader(PLANNED.open(encoding="utf-8"), delimiter="\t"):
        if r["id"] not in ok or r["tier"] != "T1":
            continue
        p = ok[r["id"]]
        if not p.exists() or not Path(str(p) + ".ok").exists():
            continue
        out.append({"id": r["id"], "ident": r["ia_identifier"], "title": r["title"], "year": r["year"], "author": r["author"],
                    "printer": r["place_printer"], "cls": "T1", "path": p, "bytes": p.stat().st_size,
                    "kind": "book", "group": group_of(r["ia_identifier"])})
    return out[:TEST_LIMIT] if TEST_LIMIT else out


V.manifest_items = manifest_items


# =========================================================================== clean copies and pairs
def _gut_index():
    from beale import edition_drift as ED
    by_name = defaultdict(list)
    for g in ED.gut_catalog():
        t = g["title"] or ""
        m = re.search(r",\s+by\s+(.*)$", t)
        if not m or (g.get("n_words") or 0) < 5000:
            continue
        g["_tt"] = set(ED._title_words(t[:m.start()]))
        for w in set(ED._norm(m.group(1)).split()):
            if len(w) > 3:
                by_name[w].append(g)
    return by_name


def cmd_refs(args):
    """Clean copies the project holds (no download): for every item, Gutenberg books (local copies of
    the full Gutenberg scan) whose author shares a name word of 4+ letters with the catalog author and
    whose title shares at least 2 content words and 60% of the shorter title's (edition_drift's
    matching, stricter on shared words). Also the other scans of the same title in this set. The
    alignment in `ocr` decides whether a pair is really the same text."""
    from beale import edition_drift as ED
    its = V.items()
    by_name = _gut_index()
    gut = {}
    for r in its:
        au = r["author"] or ""
        names = ED._norm(au.split(",")[0] if "," in au else au).split()
        tt = set(ED._title_words(r["title"], 8))
        if not tt:
            continue
        cands, seen = [], set()
        for w in set(x for x in names if len(x) > 3):
            for g in by_name.get(w, []):
                if g["id"] in seen or not g["_tt"]:
                    continue
                seen.add(g["id"])
                k = len(g["_tt"] & tt)
                if k >= 2 and k / min(len(g["_tt"]), len(tt)) >= 0.6:
                    cands.append((k / min(len(g["_tt"]), len(tt)), k, g["id"]))
        if cands:
            gut[r["id"]] = [c[2] for c in sorted(cands, reverse=True)[:2]]
    keys = defaultdict(list)
    for r in its:
        keys[V._title_key(r["title"])].append(r["id"])
    pairs = {r["id"]: [x for x in keys[V._title_key(r["title"])] if x != r["id"]] for r in its}
    pairs = {k: v for k, v in pairs.items() if v}
    rng = np.random.default_rng([SEED, 7])
    gut_ids = sorted(gut)
    if len(gut_ids) > OCR_GUT_MAX:
        gut_ids = sorted(rng.choice(gut_ids, OCR_GUT_MAX, replace=False).tolist())
    pair_ids = sorted(set(pairs) - set(gut_ids))
    pick = sorted(rng.choice(pair_ids, min(OCR_SAMPLE, len(pair_ids)), replace=False).tolist()) if pair_ids else []
    plan = {}
    for tid in sorted(set(gut_ids) | set(pick)):
        ps = pairs.get(tid, [])
        if len(ps) > PARTNERS:
            ps = sorted(rng.choice(ps, PARTNERS, replace=False).tolist())
        plan[tid] = {"gut": gut.get(tid, []), "items": ps}
    need = sorted({g for v in plan.values() for g in v["gut"]})
    V.REF_DIR.mkdir(parents=True, exist_ok=True)
    G = {g["id"]: g for g in ED.gut_catalog()}
    todo = [i for i in need if not (V.REF_DIR / f"pg_{i}.txt").exists()]
    for k in range(0, len(todo), 50):
        for i, body in ED.load_gut([G[i] for i in todo[k:k + 50]]).items():
            (V.REF_DIR / f"pg_{i}.txt").write_text(body, encoding="utf-8")
    have = {int(f.stem[3:]) for f in V.REF_DIR.glob("pg_*.txt")}
    for v in plan.values():
        v["gut"] = [g for g in v["gut"] if g in have]
    jdump({"t": now(), "items_with_gutenberg_match": len(gut), "items_with_same_title_scan": len(pairs),
           "measured_gutenberg_items": len(gut_ids), "measured_pair_items": len(pick), "plan": plan,
           "gut_titles": {str(i): G[i]["title"] for i in need if i in G}}, DER / "refs.json", indent=1)
    log(f"refs: {len(gut)} items with a Gutenberg match, {len(pairs)} with another scan of the title; plan {len(plan)} items, "
        f"{len(need)} Gutenberg copies")


def book_ref_names(it, its):
    p = jload(DER / "refs.json")["plan"].get(it["id"])
    if not p:
        return []
    return [f"pg_{g}" for g in p["gut"]] + [f"item:{x}" for x in p["items"]]


V.book_ref_names = book_ref_names


def cmd_ocr(args):
    """M8.44's book measurement (m836's segment aligner) on the items of refs.json's plan."""
    from beale import edition_drift as ED
    from beale import m836_period_targets as M1
    from beale.m6_keysearch import tokenize, word_initials
    its = V.items()
    by_id = {r["id"]: r for r in its}
    plan = jload(DER / "refs.json")["plan"]
    part, nparts = (int(x) for x in args.part.split("/"))
    V.ALIGN.mkdir(parents=True, exist_ok=True)
    outp = DER / f"ocr_books.part{part}.jsonl"
    done = {r["id"] for f in DER.glob("ocr_books.part*.jsonl") for r in jl(f)}
    cache = {}

    def ref_arrays(name):
        if name not in cache:
            if len(cache) > 6:
                cache.clear()
            t = V.text_of(by_id[name.split(":")[1]]) if name.startswith("item:") else (V.REF_DIR / f"{name}.txt").read_text(encoding="utf-8")
            cache[name] = (ED.match_keys(tokenize(t)), word_initials(t))
        return cache[name]
    ids = [i for k, i in enumerate(sorted(plan)) if k % nparts == part and i in by_id and i not in done]
    t00 = time.time()
    with outp.open("a") as fo:
        for n, tid in enumerate(ids):
            if V.STOP.exists():
                log("ocr: STOP")
                return
            r = by_id[tid]
            t0 = time.time()
            names = [x for x in book_ref_names(r, its) if not x.startswith("item:") or x.split(":")[1] in by_id]
            rec = {"id": tid, "group": r["group"], "refs": {}, "n_words": r["n1"]}
            if names:
                text = V.text_of(r)
                ka, Wa = ED.match_keys(tokenize(text)), word_initials(text)
                segs = []
                for name in names:
                    ra = ref_arrays(name)
                    ss = M1.measure_seq(ka, Wa, ra[0], ra[1])
                    for s in ss:
                        s["ref"] = name
                    rec["refs"][name] = M1._rate(ss) or {"status": "no aligned segment"}
                    segs += ss
                clean = M1._dedupe([s for s in segs if not s["ref"].startswith("item:")])
                pair = M1._dedupe([s for s in segs if s["ref"].startswith("item:")])
                rec["clean"], rec["pair"] = M1._rate(clean), M1._rate(pair)
                use = clean if (rec["clean"] and rec["clean"]["words"] >= V.MIN_MEASURED) else pair
                refn = sorted({s["ref"] for s in use})
                np.savez_compressed(V.ALIGN / f"{tid}.npz",
                                    seg=np.array([[s["i0"], s["i1"], s["j0"], s["j1"], refn.index(s["ref"]), s["words"],
                                                   s["events"]] for s in use], np.int64).reshape(-1, 7),
                                    ma=np.concatenate([s["ma"] for s in use]) if use else np.zeros(0, np.int64),
                                    refs=np.array(refn))
            rec["secs"] = round(time.time() - t0, 1)
            fo.write(json.dumps(rec) + "\n")
            fo.flush()
            if n % 20 == 0:
                log(f"ocr part {part} {n}/{len(ids)} {tid} clean={rec.get('clean', {}) and rec['clean'] and rec['clean']['r']} "
                    f"pair={rec.get('pair') and rec['pair']['r']} {rec['secs']}s total {time.time() - t00:.0f}s")
    log(f"ocr part {part} done")


def _merge_ocr():
    """V.rates reads ocr_books.jsonl: the parts, merged."""
    rows = {}
    for f in sorted(DER.glob("ocr_books.part*.jsonl")):
        for r in jl(f):
            rows[r["id"]] = r
    (DER / "ocr_books.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows.values()))


# =========================================================================== shuffle null of the matcher
def gpd_unit_max(g, N, alpha=V.ALPHA, q=0.90, boot=400, seed=0):
    """newspapers_scan.gpd_threshold's method on the per-unit maxima, with the tail taken above their
    0.90 quantile (a null of about a thousand units leaves too few points above 0.99): the rz that one
    of the family's N units exceeds with probability alpha / N."""
    from beale import newspapers as NP
    rng = np.random.default_rng(seed)
    g = np.asarray(g, float)
    u = float(np.quantile(g, q))
    y = g[g > u] - u
    pu = float((g > u).mean())
    p = alpha / N

    def T(yy):
        xi, sig = NP.gpd_pwm(yy)
        return u + (sig / xi) * ((p / pu) ** (-xi) - 1) if abs(xi) > 1e-6 else u + sig * np.log(pu / p)
    Ts = [T(rng.choice(y, len(y))) for _ in range(boot)]
    xi, sig = NP.gpd_pwm(y)
    return {"n": int(len(g)), "u": u, "q": q, "xi": float(xi), "sigma": float(sig), "T_point": float(T(y)),
            "T_up95": float(np.quantile(Ts, 0.95)), "N": int(N), "max": float(g.max())}


def cmd_snull(args):
    """Per target: a seeded shuffle of the target's own numbers (a new one per unit; no key can fit a
    shuffled cipher) scanned over a random NULL_SHARE of the (item, convention, unit) triples, drawn
    independently of mnull's. rz of every deduplicated candidate and each unit's maximum."""
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    from beale import newspapers_scan as NS
    T = V.targets()
    its = V.items()
    for t in args.targets.split(","):
        outp = DER / f"snull_{t}.json"
        if outp.exists():
            continue
        ti = TARGETS.index(t)
        rng = np.random.default_rng([SEED, 4, ti])
        maxc = int(T[t].max())
        tr, K = V.triples(t)
        pick = sorted(tr[j] for j in rng.choice(len(tr), int(round(NULL_SHARE * len(tr))), replace=False))
        rz_all, per = [], []
        t0 = time.time()
        for c, (i, conv, k) in enumerate(pick):
            if V.STOP.exists():
                log("snull: STOP")
                return
            W = V.W_of(its[i]["id"], conv)
            a, n = V.munits(len(W), maxc)[k]
            cp = NP.OCRCipher(rng.permutation(T[t]))
            r = NP.issue_scan(M2.unit_slice(W, a, n, cp.maxc), cp)
            kk = NP._dedupe(r)
            rz_all.append(r["rz"][kk])
            per.append({"id": its[i]["id"], "conv": conv, "unit": k, "n": int(len(kk)), "rz_max": float(r["rz"][kk].max())})
            if c % 100 == 0:
                log(f"snull {t} {c}/{len(pick)} units, {time.time() - t0:.0f} s")
        rz = np.concatenate(rz_all)
        umax = np.array([x["rz_max"] for x in per])
        np.savez_compressed(DER / f"snull_{t}.npz", rz=rz, umax=umax)
        res = {"target": t, "share": NULL_SHARE, "n_units_all": len(tr), "n_units": len(per), "n_candidates": int(len(rz)),
               "K": K, "secs": round(time.time() - t0), "rz": NS.gpd_threshold(rz, K),
               "unit_max": gpd_unit_max(umax, len(tr)),
               "rz_quantiles": {str(q_): float(np.quantile(rz, q_)) for q_ in (0.5, 0.9, 0.99, 0.999)}, "per_unit": per}
        jdump(res, outp, indent=1)
        log(f"snull {t} done: {len(rz)} candidates in {len(per)} units; T_up95 candidates {res['rz']['T_up95']:.3f}, "
            f"unit maxima {res['unit_max']['T_up95']:.3f}, max {res['rz']['max']:.3f}")


def threshold_parts(t):
    m = jload(DER / f"mnull_{t}.json")
    s = jload(DER / f"snull_{t}.json")
    parts = {"synthetic_T_up95": round(float(m["rz"]["T_up95"]), 3), "shuffle_T_up95": round(float(s["rz"]["T_up95"]), 3),
             "null_max": round(max(float(m["rz"]["max"]), float(s["rz"]["max"])), 3)}
    T_ = max(parts.values())
    parts["shuffle_unit_max_T_up95_not_used"] = round(float(s["unit_max"]["T_up95"]), 3)
    parts["shuffle_unit_max_T_point_not_used"] = round(float(s["unit_max"]["T_point"]), 3)
    return parts, T_


def mthreshold(t):
    return float(threshold_parts(t)[1])


V.mthreshold = mthreshold


# =========================================================================== freeze
SEEN = ("No real cipher was scored on these texts before this freeze. The design is M8.44's; what was seen first is "
        "the texts themselves (step 0), the OCR measurement, the nulls (synthetic and shuffled ciphers) and the planted "
        "controls.")


def cmd_freeze(args):
    if V.FREEZE_MARK.exists():
        raise SystemExit("the freeze commit is already recorded; the frozen file cannot be rewritten")
    if V.FROZEN.exists() and not args.force:
        raise SystemExit("already frozen (use --force before the freeze commit only)")
    _merge_ocr()
    its = V.items()
    xn = jload(DER / "xnull.json")
    R = V.rates()
    inv = {t: {"units": len(V.triples(t)[0]), "K": V.triples(t)[1]} for t in TARGETS}
    th = {}
    for t in TARGETS:
        m = jload(DER / f"mnull_{t}.json")
        s = jload(DER / f"snull_{t}.json")
        parts, T_ = threshold_parts(t)
        th[t] = {"rz_T_up95": T_, "parts": parts, "K": inv[t]["K"], "units": inv[t]["units"],
                 "synthetic": {k: v for k, v in m.items() if k not in ("per_unit", "pool")},
                 "shuffle": {k: v for k, v in s.items() if k != "per_unit"}}
    out = {"frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "workstream": "M8.82 (H300)",
           "family": {"items": len(its), "words_hs1": int(sum(r["n1"] for r in its)), "words_hs2": int(sum(r["n2"] for r in its)),
                      "letters": int(sum(r["nl"] for r in its)), "by_group": {g: {"items": sum(1 for r in its if r["group"] == g),
                                                                                  "words": int(sum(r["n1"] for r in its if r["group"] == g))}
                                                                              for g in GROUPS}},
           "targets": {"B3": "618 numbers, largest 975", "B1_part2": "B1[206:], 314 numbers, largest 2906; B1[207:] is the same "
                       "less its first number: a key for B1[207:] is a key for B1[206:] with one wrong number, which both "
                       "pipelines tolerate, so it is not scanned separately (as M8.44)", "B1": "520 numbers, largest 2906"},
           "exact": {"statistics": "as M8.44 (gutenberg_scan.score_body, letter_scan.score_letters, slip refinement of the top "
                                   f"{V.REFINE_TOP} raw starts of items of >= {V.REFINE_MIN_WORDS:,} words)",
                     "null": xn, "z_threshold": V.word_threshold(), "alpha_walk_threshold": V.Z_WORD,
                     "refine": {"K": V.refine_K(), "gain_threshold_a0.01": V.gain_threshold(),
                                "rule": "drift_refine's null tail (zconst >= 3.5) at this K, alpha = 0.01"},
                     "found_rule": "the best start within 12 words of the true start has z >= the z threshold, or (B3, B1 "
                                   "part 2; items of >= 20,000 words) it is among the item's top 3 raw starts and its slip "
                                   "refinement gains >= the gain threshold (m836_period_targets.detect)"},
           "matcher": {"unit": "a text is cut into units of 24,000 starts, a last piece under 8,000 joined to the unit before "
                               f"it (one unit for a text of up to 32,000 starts); a text is scanned for a target only if it has "
                               f"the target's largest number + {V.MATCH_SLACK} words",
                       "conventions": CONVS, "inventory": inv, "thresholds": th,
                       "threshold_rule": "the largest of: the synthetic null's GPD upper 95% (alpha = 0.01 over the family's "
                                         "K windows), the shuffle null's GPD upper 95% over K, and the highest rz either null "
                                         "reached. The fit to the shuffle null's per-unit maxima is reported and not used (see "
                                         "Deviations)",
                       "null": {"share": NULL_SHARE, "pool": jload(DER / "mnull_B3.json")["pool"],
                                "dropped_from_pool": sorted(V.DROP_POOL),
                                "synthetic": "newspapers_scan.synth_cipher (the target's length and number distribution, "
                                             "English plaintext, Beale-style slips, keyed on a pool book) over a random "
                                             f"{NULL_SHARE:.0%} of the (item, convention, unit) triples",
                                "shuffle": "a seeded shuffle of the target's own numbers, new for each unit, over another "
                                           f"random {NULL_SHARE:.0%} of the triples"},
                       "found_rule": "a candidate whose decode matches at least 25% of the planted plaintext "
                                     "(newspapers.KEY_ACC) has rz >= the target's threshold, in the unit that holds the key"},
           "rates": {k: v for k, v in R.items() if k != "items"},
           "rates_per_book_measured": {k: v for k, v in R["items"].items() if v["measured"]},
           "power": V.power_tables(),
           "controls": {"n_per_group": N_BOOK, "slips": "drift_refine.DOI_SLIP_RATE, 5 in 81 ten-word intervals",
                        "hyphen_convention": "hyphenated word = 1"},
           "band_rule": "Per group and cipher (acceptance rule C with M8.8's rule), from the OCR-tolerant matcher's control "
                        "power: closed needs power >= 0.80 and the group's measured event rate <= 1.25%; power >= 0.80 with "
                        "a higher rate, or power 0.50-0.80: evidence against; below 0.50: too weak to decide. The power is the "
                        f"lower of the synthetic and the natural arm (a group with fewer than {V.NAT_MIN} natural trials uses "
                        f"the synthetic arm alone). A group is closed only if at least {int(100 * V.CLOSE_SHARE)}% of its "
                        "words lie in items whose own measured rate is at most 1.25%; otherwise it is evidence against at "
                        "best, and the closed band is given for those items alone from the natural trials placed in them. "
                        "The exact pipeline's power is reported beside it. Bands are given per group; no band is pooled over "
                        "the groups.",
           "after_the_pass": "Any candidate at or above a frozen threshold goes through the acceptance rule: A2 (held-out "
                             "halves, z >= 3 in both directions, m836b's method), then A3-A7. If a matcher threshold is "
                             "crossed, one seeded shuffle of that target is scanned over every unit (as M8.44's post hoc "
                             "check) and reported beside it; it changes no threshold and no band.",
           "seen_before_design": SEEN,
           "module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "m844_module_sha256": hashlib.sha256(Path(V.__file__).read_bytes()).hexdigest()}
    jdump(out, V.FROZEN, indent=1)
    write_report()
    log("frozen at " + out["frozen_at"] + ": matcher " + json.dumps({t: round(v["rz_T_up95"], 3) for t, v in th.items()})
        + f"; exact z {out['exact']['z_threshold']}, gain {out['exact']['refine']['gain_threshold_a0.01']}")


def cmd_mark(args):
    h = subprocess.run(["git", "log", "-1", "--format=%H %cI", "--grep", FREEZE_SUBJECT, "--fixed-strings"],
                       cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if not h:
        raise SystemExit("no freeze commit found")
    V.FREEZE_MARK.write_text(h + "\n")
    print(h)


# =========================================================================== report
def _pw(v):
    if not v or not v.get("trials"):
        return "-"
    return f"{v['found']}/{v['trials']} = {v['power']:.2f} ({v['ci95'][0]:.2f}-{v['ci95'][1]:.2f})"


def _p(x, d=2):
    return "-" if x is None else f"{100 * x:.{d}f}%"


def _f(p):
    return "-" if p is None else f"{p:.2f}"


# A4 read by eye from each exact-pipeline crossing's key span (2026-12-12, after the real pass): the rule excludes
# a key span that is an index, catalog, word list, table, directory or other list.
A4_READ = {
    "R02624": "fails: the key span is a list of plant names in alphabetical order (a catalog of plants)",
    "R01329": "fails: the key span is a library catalog, authors' names in alphabetical order",
    "R02310": "fails: the key span is a list of subscribers' names and towns in the front matter of a book of poems",
}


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
    pw, R = fz["power"]["per_group"], fz["rates"]
    mth, ex = fz["matcher"]["thresholds"], fz["exact"]
    Tz, Tg = ex["z_threshold"], ex["refine"]["gain_threshold_a0.01"]
    n_hits = (len(M_["hits"]) + len(X_["hits"])) if summ else 0
    fetched = [r for r in csv.DictReader(FETCHED.open(), delimiter="\t")] if FETCHED.exists() else []
    ver = {r["id"]: r for r in fetched if r["note"] == "verified"}
    failed = {r["id"]: r for r in fetched if r["note"] != "verified" and r["id"] not in ver}
    L = []
    if scanned:
        L.append(f"Status: done ({time.strftime('%Y-%m-%d %H:%M')}). {len(its):,} texts ({sum(r['n1'] for r in its):,} words) scanned "
                 "with M8.44's exact-count pipeline and OCR-tolerant matcher for B3, B1 part 2 and B1; "
                 + ("no candidate at or above a frozen threshold." if not n_hits else
                    f"{n_hits} candidate(s) at or above a frozen threshold, recorded below; none is called a find here.")
                 + f" Thresholds frozen in commit {commit[0][:7]} ({commit[1]}).")
    else:
        L.append(f"Status: pre-registered ({time.strftime('%Y-%m-%d %H:%M')}); thresholds and control power frozen "
                 f"{fz['frozen_at']}; the real pass has not been run"
                 + (f" in full (exact pipeline {X_['done']}/{X_['need']} items; matcher {M_['done']})." if summ else "."))
    L += ["", "# M8.82 (H300): key scan of the Internet Archive's American books and pamphlets of 1801-1822 beyond the Virginia subset", ""]
    if scanned:
        L += ["## Bottom line", ""]
        if not n_hits:
            L.append(f"- **No find.** Nothing in the {len(its):,} texts reaches a frozen threshold in either pipeline.")
        else:
            ab_ = {(x["id"], x["target"], x["conv"], x["window_start"]): x for x in a2}
            n_pass = sum(1 for h in M_["hits"] if ab_.get((h["id"], h["target"], h["conv"], h["window_start"]), {}).get("a2_pass"))
            byc = Counter(TNAME[h["target"]] for h in M_["hits"])
            L.append(f"- **No find. {len(M_['hits'])} matcher unit candidate(s) and {len(X_['hits'])} exact-pipeline candidate(s) "
                     "are at or above a frozen threshold** (" + ", ".join(f"{v} for {k}" for k, v in byc.items())
                     + f"); {n_pass} of {len(M_['hits'])} matcher candidates pass the held-out-halves check (A2). Details under Result.")
            if X_["hits"]:
                L.append(f"- The {len(X_['hits'])} exact-pipeline crossings are alphabet walks (the construction-source detector) "
                         f"in {len({h['id'] for h in X_['hits']})} texts, each a list (catalog, subscribers' names); they fail A4.")
            ph = V.posthoc_summary() or {}
            for t, v in ph.items():
                L.append(f"- Shuffle check (pre-registered for a crossing): one shuffle of {TNAME[t]}'s numbers over the same "
                         f"{v['units']:,} units gives {v['units_at_or_above_threshold']} unit(s) at or above {v['threshold']:.2f} "
                         f"(highest {v['max']}); the real cipher gives {v['real_units_at_or_above_threshold']} (highest "
                         f"{v['real_top5'][0]}).")
        for t in TARGETS:
            b = max((M_["best"][f"{t}|{c}"] for c in CONVS[t] if M_["best"].get(f"{t}|{c}")), key=lambda c: c["rz"])
            L.append(f"- **{TNAME[t]}** (highest matcher rz {b['rz']} against {mth[t]['rz_T_up95']:.2f}; frozen bands): " + "; ".join(
                f"{GNAME[g]} {pw[g]['targets'][t]['band_if_no_hit']} ({_f(pw[g]['targets'][t]['band_power'])})" for g in GROUPS) + ".")
        if V.posthoc_summary():
            L.append("- **Read with the shuffle check.** The frozen thresholds let chance through (Result), so the bands are read "
                     "at rz 8.0 as well: B3 stays evidence against in all three groups and closed for the low-error items of the "
                     "National Library of Medicine and other library scans; B1 part 2 is too weak to decide everywhere; B1 is too "
                     "weak to decide in all three groups (the frozen 'evidence against' for the National Library of Medicine "
                     "group, power 0.53, does not survive rz 7.5). Even at 8.0 chance can still cross in the units of very short texts, where the shuffled B3 reached 15.1; those units hold little of the family's text.")
        L.append(f"- The exact pipeline's frozen word and letter threshold is z {Tz} (the tail fit of its null over "
                 f"{ex['null']['family_starts_per_round']:,} starts), so its own power on synthetic keys is at most 0.28; the bands "
                 "rest on the matcher.")
        L.append("")
    L += ["## Question", "",
          "Is B3, B1 part 2 or B1 a book cipher keyed on an American book or pamphlet of 1801-1822 that the Internet Archive "
          "holds as a scan with an OCR text layer, beyond the Virginia subset that M8.44 scanned? The texts are uncorrected OCR, "
          "so the second question is how much such a scan can see, group by group.", "",
          "## Design", "",
          "M8.44's pipelines, imported unchanged (`beale/m844_virginia_imprints.py`; this workstream's module "
          "`beale/m882_ia_rest.py` points it at its own inputs, seed and groups):", "",
          "- **Texts.** The `_djvu.txt` layer of each verified item; Google's preface page and page stamps removed, lines of "
          "numerals dropped, line-end hyphens joined. Everything else stays as the OCR gives it.",
          f"- **Exact-count pipeline**: {ex['statistics']}.",
          "- **OCR-tolerant matcher** (M8.8, M8.36b, M8.44): in every window of 60 starts the best exact-count start is refined "
          "against word splits, merges, drops and insertions and Beale's marker slips; `rz` is the refined z standardized "
          "within its scan unit. " + fz["matcher"]["unit"][0].upper() + fz["matcher"]["unit"][1:] + ". B3 is scanned with "
          "a hyphenated word counted as one word and as two; B1 part 2 and B1 as one.",
          "- **Targets**: B3; B1 part 2 = `B1[206:]`; B1 whole. " + fz["targets"]["B1_part2"].split("; ", 1)[1][0].upper()
          + fz["targets"]["B1_part2"].split("; ", 1)[1][1:] + ". B1's numbers <= 1312 (Beale's Declaration numbering ends at "
          "1312) are also scored by the exact pipeline.",
          "- **Groups**: by who scanned the book, since that sets the OCR quality: " + "; ".join(
              f"{GNAME[g]} ({fz['family']['by_group'][g]['items']:,} items, {fz['family']['by_group'][g]['words']:,} words)" for g in GROUPS) + ".", ""]
    dropped = [r for r in allrows if not r["keep"]]
    L += ["## Step 0: the texts", "",
          f"Approved: 8,195 T1 text layers, 5,904,994,301 bytes. **Fetched and verified: {len(ver):,}** "
          f"({sum(int(r['size_bytes']) for r in ver.values()):,} bytes); not fetched: {len(failed)}"
          + (" (" + "; ".join(f"{k}: {v['note']}" for k, v in list(failed.items())[:12]) + (" ..." if len(failed) > 12 else "") + ")" if failed else "")
          + f". **{len(its):,} kept** of {len(allrows):,}, **{sum(r['n1'] for r in its):,} words** (hyphenated = 1; "
          f"{sum(r['n2'] for r in its):,} as two), {sum(r['nl'] for r in its):,} letters.", "",
          "| Group | Items | Words | Long enough for B3 (975) | Long enough for B1 (2,906) | Scanned by the matcher: B3 / B1 |", "|---|---|---|---|---|---|"]
    for g in GROUPS + ("all",):
        mem = [r for r in its if g == "all" or r["group"] == g]
        L.append(f"| {GNAME[g]} | {len(mem):,} | {sum(r['n1'] for r in mem):,} | {sum(1 for r in mem if r['long']['B3']):,} | "
                 f"{sum(1 for r in mem if r['long']['B1']):,} | {sum(1 for r in mem if r['matcher']['B3|hs1']):,} / "
                 f"{sum(1 for r in mem if r['matcher']['B1|hs1']):,} |")
    dc = Counter(("too short" if r["dropped_why"].startswith("too short") else "not English or unreadable OCR") for r in dropped)
    L += ["", f"**Dropped ({len(dropped)}):** " + (", ".join(f"{v} {k}" for k, v in dc.items()) or "none")
          + " (M8.44's rules: fewer than 975 words; under 10% of tokens common English function words). The list is in the JSON.", ""]
    L += ["## Measured OCR error (before any scoring)", "",
          "Each measured book is aligned (m836's segment aligner) to Gutenberg copies the project holds whose author and title "
          "match the catalog record, and to up to two other scans of the same title in this set (a seeded sample; the family "
          "is too large to align every pair). An event is a change of the running word offset; edition differences count. A "
          "rate from two scans is halved. A book with fewer than 1,000 aligned words takes its group's pooled rate and is "
          "unmeasured.", "",
          "| Group | Items | Measured items | Share of the group's words in measured items | Event rate per word | Wrong first letter |",
          "|---|---|---|---|---|---|"]
    for g in GROUPS:
        v = R["groups"][g]
        L.append(f"| {GNAME[g]} | {v['items']:,} | {v['items_measured']} | {_p(v['share_of_words_in_measured_items'], 0)} | "
                 f"{_p(v['r'])}{'' if v['measured'] else ' (unmeasured)'} | {_p(v['g'])} |")
    rb = fz["rates_per_book_measured"]
    nc = sum(1 for v in rb.values() if v["basis"] == "clean copy")
    L += ["", f"Measured items: {len(rb)} ({nc} against a clean copy, {len(rb) - nc} from two scans).", ""]
    xn = ex["null"]
    L += [f"## Pre-registration (frozen {fz['frozen_at']}, before any real cipher was scored on these texts)", "",
          "Frozen file: `data/derived/ia_rest/frozen.json` (untracked folder; its content is in `results/ia_rest.json` under "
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
          f"**Threshold rule**: {fz['matcher']['threshold_rule']}.", "",
          "| Cipher | Units in the scan | K (windows) | Null units, synthetic / shuffled | Synthetic GPD upper 95% | Shuffled GPD upper 95% | "
          "Highest null rz | Shuffled unit maxima GPD, point / upper 95% (not used) | **Threshold** |", "|---|---|---|---|---|---|---|---|---|"]
    for t in TARGETS:
        v = mth[t]
        p = v["parts"]
        L.append(f"| {TNAME[t]} | {v['units']:,} | {v['K']:,} | {v['synthetic']['n_units']:,} / {v['shuffle']['n_units']:,} | "
                 f"{p['synthetic_T_up95']:.2f} | {p['shuffle_T_up95']:.2f} | {p['null_max']:.2f} | "
                 f"{p['shuffle_unit_max_T_point_not_used']:.2f} / {p['shuffle_unit_max_T_up95_not_used']:.2f} | "
                 f"**{v['rz_T_up95']:.2f}** |")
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
            ab = {(x["id"], x["target"], x["conv"], x["window_start"]): x for x in a2}
            for h in M_["hits"]:
                x = ab.get((h["id"], h["target"], h["conv"], h["window_start"]))
                L.append(f"- Matcher: {h['id']} `{byid[h['id']]['ident']}` ({GNAME[h['group']]}), {TNAME[h['target']]}, {h['conv']}, "
                         f"unit {h['unit']}: rz {h['rz']} against {h['threshold']:.2f} (z_ref {h['z_ref']}, slips {h['slips']}), start "
                         f"word {h['start']}; decode `{h['decode'][:90]}` (index of coincidence {V._ioc(h['decode']):.3f}); held-out "
                         "halves (A2, z >= 3 needed in both): " + (f"{x['a2_z']} -> {'pass' if x['a2_pass'] else 'fail'}" if x else "not run") + ".")
            for h in X_["hits"]:
                val = f"gain {h['gain']}" if h["stat"] == "refine" else f"z {h['z']}"
                L.append(f"- Exact pipeline: {h['id']} `{byid[h['id']]['ident']}` ({GNAME[h['group']]}), {h['stat']}"
                         f"{' (' + h['hyphens'] + ')' if h.get('hyphens') else ''}, {TNAME.get(h['target'], h['target'])}: {val} "
                         f"against {h['threshold']}, start {h['start']}; decode `{(h.get('decoded') or '')[:90]}`; tags: decode_ioc "
                         f"{h.get('decode_ioc')}, index_like {h.get('index_like')}, cap_density {h.get('cap_density')}; key span begins "
                         f"\"{(h.get('key_words') or '')[:110]}\"; A4: " + A4_READ.get(h["id"], "not read") + ".")
            ncand = {}
            for t in TARGETS:
                for conv in CONVS[t]:
                    for r in V.scan_rows(f"{t}.{conv}."):
                        for u in r["units"]:
                            if u["hit"]:
                                ncand[(r["id"], t, conv, u["unit"])] = (u["n_cand"], u["n_starts"])
            nc = [ncand.get((h["id"], h["target"], h["conv"], h["unit"])) for h in M_["hits"]]
            L += ["", "**Where the matcher's crossings fall** (an observation after the pass; it changes no threshold and no band): "
                  + "; ".join(f"{h['id']} ({TNAME[h['target']]}): {c[1]:,} starts, {c[0]} candidates in the unit"
                              for h, c in zip(M_["hits"], nc) if c)
                  + ". The median unit has about 400 candidates. rz standardizes a candidate by the median and MAD of its own "
                  "unit, so in a unit of a short text, with 10 to 20 candidates, the scale is poorly estimated and a chance "
                  "value can reach a high rz. Every crossing fails A2.", ""]
            L.append("")
        ph = V.posthoc_summary()
        if ph:
            L += ["### Shuffle check over every unit (pre-registered for a crossing)", "",
                  "| Cipher | Units | Frozen threshold | Shuffled: units at or above | Shuffled: five highest | Real: units at or above | Real: five highest |",
                  "|---|---|---|---|---|---|---|"]
            for t, v in ph.items():
                L.append(f"| {TNAME[t]} | {v['units']:,} | {v['threshold']:.2f} | {v['units_at_or_above_threshold']} | {v['top5']} | "
                         f"{v['real_units_at_or_above_threshold']} | {v['real_top5']} |")
            L += ["", "**Every frozen matcher threshold lets chance through over this family.** The shuffled ciphers, which no "
                  "key can fit, reach each threshold in as many units as the real ciphers do or more, and their highest values "
                  "lie in short texts (one or two units with few candidates). The real crossings are what chance gives at these "
                  "thresholds, and the frozen bands overstate what the scan shows by the margin the table below measures.", "",
                  "**Control power at higher thresholds** (post hoc, from the stored control trials, same arms and band rule; 7.5 "
                  "and 8.0 are round values above the shuffled maxima in units of long texts, not calibrated thresholds). In "
                  "brackets: the items measured at 1.25% or less.", "",
                  "| Cipher | rz threshold | " + " | ".join(GNAME[g] for g in GROUPS) + " |", "|---|---|---|---|---|"]
            pp = V.posthoc_power()
            for t in TARGETS:
                d0 = {g: pw[g]["targets"][t] for g in GROUPS}
                L.append(f"| {TNAME[t]} | {mth[t]['rz_T_up95']:.2f} (frozen) | " + " | ".join(
                    f"{_f(d0[g]['band_power'])} {d0[g]['band_if_no_hit']} [{_f(d0[g]['closure_subset']['power'])} "
                    f"{d0[g]['closure_subset']['band_if_no_hit']}]" for g in GROUPS) + " |")
                for T_ in pp:
                    if t in pp[T_]["goog"]:
                        L.append(f"| {TNAME[t]} | {float(T_):.2f} | " + " | ".join(
                            f"{_f(pp[T_][g][t]['power'])} {pp[T_][g][t]['band']} [{_f(pp[T_][g][t]['subset_power'])} "
                            f"{pp[T_][g][t]['subset_band']}]" for g in GROUPS) + " |")
            L += ["", "B3's bands do not move between 7.17 and 8.0. B1's do: at 7.5 the National Library of Medicine group falls "
                  "from 'evidence against' to 'too weak to decide'. B1 part 2 is too weak to decide at every threshold.", ""]
        L += ["### Best candidate per cipher (matcher)", ""]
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
            tg = pw[g]["targets"]
            rate = pw[g]["rate"]
            L.append(f"| {GNAME[g]} | {_p(rate.get('r'))}{'' if rate.get('measured') else ' (unmeasured)'} | "
                     + " | ".join(f"{tg[t]['band_if_no_hit']} ({_f(tg[t]['band_power'])})" for t in TARGETS) + " |")
        L += ["", "Within each group, the items measured at 1.25% or less:", "", "| Group | Items (words) | B3 | B1 part 2 | B1 (whole) |",
              "|---|---|---|---|---|"]
        for g in GROUPS:
            cs = {t: pw[g]["targets"][t]["closure_subset"] for t in TARGETS}
            L.append(f"| {GNAME[g]} | {cs['B3']['items']} ({cs['B3']['words']:,}) | "
                     + " | ".join(f"{cs[t]['band_if_no_hit']} ({_f(cs[t]['power'])})" for t in TARGETS) + " |")
        L += ["", "The bands apply to a cipher and group in which no candidate survives the acceptance rule.", ""]
    L += ["## Coverage", "",
          f"- **Files**: {len(ver):,} of 8,195 approved T1 text layers verified; {len(its):,} in the family; {len(dropped)} dropped (Step 0).",
          f"- **Words**: {sum(r['n1'] for r in its):,} (hyphenated = 1), {sum(r['n2'] for r in its):,} (hyphenated = 2).",
          f"- **Too short**: {sum(1 for r in its if not r['matcher']['B3|hs1'])} kept items are left out of the matcher's B3 pass and "
          f"{sum(1 for r in its if not r['matcher']['B1|hs1'])} of its B1 passes (fewer words than the largest number + {V.MATCH_SLACK}).",
          "- **Frame**: tier T1 of the manifest of 2026-12-10 (American imprint by the catalog's publisher field, book or "
          "pamphlet, English, dated 1801-1822 by the catalog; held items removed). The classification reads catalog fields, "
          "not title pages; in a look at 25 rows one was an English tract.",
          "- **Not covered**: T2 (US serials), T3 (British and other imprints), T4 (no place); the 64 T1 items with no text "
          "layer; reading rules on units (printed lines, sections); key texts in other languages.", ""]
    dev = DER / "deviations.md"
    L += ["## Deviations from M8.44", "", dev.read_text().strip() if dev.exists() else "-", "",
          "## Files", "",
          "- Code: `beale/m882_ia_rest.py` (stages `step0 refs ocr xnull mnull snull controls freeze mark xscan mscan a2 posthoc "
          "report`), driving `beale/m844_virginia_imprints.py` unchanged; runners `beale/m882_prefreeze.sh`, `beale/m882_run.sh`; "
          "fetch `beale/m882_fetch.py`.",
          "- `data/raw/ia_1801_1822_rest.manifest.tsv` (per file: size, md5 check, sha256), `data/raw/ia_1801_1822_rest.fetch.log`.",
          "- `results/ia_rest.json`; `data/derived/ia_rest/` (untracked): `step0.json`, `streams/`, `refs/`, `refs.json`, "
          "`ocr_books*.jsonl`, `align/`, `xnull.json`, `mnull_*`, `snull_*`, `controls.part*.jsonl`, `frozen.json`, `scan/`, `run.log`.", ""]
    RES_MD.write_text("\n".join(L), encoding="utf-8")
    slim = [{k: v for k, v in r.items() if k not in ("head", "title", "author", "printer")} for r in allrows]
    jdump({"status": L[0], "frozen": fz, "freeze_commit": commit, "real": summ, "a2": a2, "posthoc": V.posthoc_summary(),
           "fetch": {"verified": len(ver), "verified_bytes": sum(int(r["size_bytes"]) for r in ver.values()),
                     "not_fetched": {k: v["note"] for k, v in failed.items()}},
           "step0": {"items": slim}, "deviations": dev.read_text().strip() if dev.exists() else None}, RES_JSON, indent=1)


def cmd_report(args):
    write_report()
    print(RES_MD.read_text()[:1500])


def cmd_rates(args):
    """Merge the OCR parts and print the groups' rates (no scoring)."""
    _merge_ocr()
    R = V.rates()
    print(json.dumps(R["groups"], indent=1))


# =========================================================================== dispatch
PASS = {"step0", "xnull", "mnull", "controls", "xscan", "mscan", "a2", "posthoc"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in sorted(PASS | {"refs", "ocr", "snull", "freeze", "mark", "report", "rates"}):
        p = sp.add_parser(name)
        if name in ("mnull", "snull", "mscan", "controls", "posthoc"):
            p.add_argument("--targets", default=",".join(TARGETS))
        if name in ("controls", "xscan", "mscan", "ocr", "posthoc"):
            p.add_argument("--part", default="0/1")
        if name == "freeze":
            p.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    DER.mkdir(parents=True, exist_ok=True)
    if args.cmd in ("xscan", "mscan", "a2", "posthoc") and not V.FREEZE_MARK.exists():
        raise SystemExit("freeze, commit and mark first")
    if args.cmd in PASS:
        return getattr(V, "cmd_" + args.cmd)(args)
    return globals()["cmd_" + args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
