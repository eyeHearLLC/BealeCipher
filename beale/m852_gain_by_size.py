"""M8.52 (H270): the refinement gain threshold stratified by book size.

The pooled gain threshold of `beale/drift_refine.py` (3.71 for B3, 3.59 for B1 part 2) was fitted on shuffled-free
nulls from texts of 20,000 words or more. The methods audit found 48 B3 gains >= 2.5 among the stored K = 0
candidates where the fitted tail expects 11.8, 39 of them in books with under 1,000 starts. This module

  1. reproduces those audit figures (`reproduce`),
  2. fits one threshold per size stratum at family-wise alpha = 0.01 on shuffled-cipher nulls drawn from the
     books of each stratum (`null`, `thresholds`),
  3. re-flags the stored K = 0 candidates against the stratified thresholds (`reflag`),
  4. re-measures the power of planted B3- and B1-part-2-shaped keys per stratum: from the stored edition-drift
     trials for the 20,000-word stratum, and from newly planted keys for the two smaller strata, where no stored
     trial exists (`power`).

The analysis plan (PLAN below, plus the Pre-registration text of results/gain_by_size.md) is FROZEN:
`freeze` writes data/derived/gain_by_size/frozen.json and the report skeleton, and every other command refuses to
run unless frozen.json holds exactly this plan. Commit those two files before the first real computation.

    NUMBA_NUM_THREADS=2 .venv/bin/python -I -m beale.m852_gain_by_size freeze
    NUMBA_NUM_THREADS=2 .venv/bin/python -I -m beale.m852_gain_by_size reproduce
    NUMBA_NUM_THREADS=2 .venv/bin/python -I -m beale.m852_gain_by_size null        # resumable, one npz per shard
    NUMBA_NUM_THREADS=2 .venv/bin/python -I -m beale.m852_gain_by_size thresholds
    NUMBA_NUM_THREADS=2 .venv/bin/python -I -m beale.m852_gain_by_size reflag
    NUMBA_NUM_THREADS=2 .venv/bin/python -I -m beale.m852_gain_by_size power
    NUMBA_NUM_THREADS=2 .venv/bin/python -I -m beale.m852_gain_by_size report

One process. `touch data/derived/gain_by_size/STOP` stops `null` after the current shard.
"""
import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import drift_refine as D  # noqa: E402  (read only)
from beale import edition_drift as ED  # noqa: E402  (read only: stored trials, the detection rule)
from beale import gpu_streams as GS  # noqa: E402  (read only: cached word streams)
from beale.m6_keysearch import P4, slide_scores  # noqa: E402  (read only)

OUT = Path(os.environ.get("M852_OUT", ROOT / "data/derived/gain_by_size"))
FROZEN_F = OUT / "frozen.json"
RESULT_JSON = Path(os.environ.get("M852_RESULT_JSON", ROOT / "results/gain_by_size.json"))
RESULT_MD = Path(os.environ.get("M852_RESULT_MD", ROOT / "results/gain_by_size.md"))
SNAPSHOT = ROOT / "data/derived/scan_final/results_english_baseline.jsonl"
K0_FILE = ROOT / "results/drift_refine_candidates_english_k0.json"
CAL_FILE = ROOT / "results/drift_refine_calibration.json"
TARGETS = ("B3", "B1_part2")
STATS = ("quad", "quad_hs")           # quad: hyphenated word = 1 word (stream "w"); quad_hs: = 2 words (stream "wh")
STREAM = {"quad": "w", "quad_hs": "wh"}
STRATA = ("short", "mid", "large")
POOLED_FLAG = {"B3": 3.709, "B1_part2": 3.59}    # the stored K = 0 summary's alpha = 0.01 thresholds (the flags it printed)
POOLED_POWER = dict(ED.THR_GAIN)                 # 3.71 / 3.59, the thresholds edition_drift's power used
SEED = 20261206

PLAN = {
    "workstream": "M8.52",
    "hypothesis": "H270",
    "question": ("The gain threshold of the slip refinement was calibrated on texts of 20,000 words or more. In short books "
                 "it misfires. Fit a threshold per book-size stratum at family-wise alpha = 0.01, re-flag the stored K = 0 "
                 "candidates against it, re-measure planted-key power per stratum, and decide whether the pooled 3.71 / 3.59 "
                 "should be replaced."),
    "strata": {
        "unit": "one candidate (book, stat, target), classified by that candidate's own n_starts and n_words: n_starts is the "
                "scan's count of starts for that stat and target (n_words - max cipher number + 1), n_words is the book's word count "
                "under that stat's hyphen convention",
        "untestable": "n_starts < 30: the z of such a book is built from fewer than 30 values, is bounded by sqrt(n_starts - 1) "
                      "and is numerically unstable; such candidates are set aside, never flagged by refinement, counted and listed",
        "short": "30 <= n_starts < 1000",
        "mid": "n_starts >= 1000 and n_words < 20000",
        "large": "n_words >= 20000 (and n_starts >= 1000)",
        "checked_in_diagnostics_only": "the short stratum split at 300 starts (30-299, 300-999)",
    },
    "families": {
        "K_s_t": "the number of scan candidates of target t in stratum s: every book's top-3 starts under each of the two hyphen "
                 "conventions, counted from the snapshot data/derived/scan_final/results_english_baseline.jsonl (latest record per id; "
                 "this is the K = 0 shortlist, all sources including the mirror books the stored refinement did not reach)",
        "K_t": "sum over the three strata of K_s_t (untestable candidates excluded)",
    },
    "null": {
        "kind": "shuffled-cipher null: each draw is a random permutation of the real target's number sequence (same multiset, same "
                "decades, order destroyed), run through the production candidate procedure on a book that holds no key: scan "
                "slide_scores, take the three best raw starts (as gutenberg_scan._stats does), refine each (pen 30, window 12, "
                "drift_refine.refine_batch), gain = z_ref - z_const with the book's own mean and sd of slide_scores",
        "null_candidate": "one refined top-3 start of one shuffled draw on one (book, stat) pair",
        "short_stratum": "every (book, stat) pair of the stratum, 40 shuffles each",
        "mid_stratum": "500 books drawn at random (seed fixed) per stat, 12 shuffles each",
        "large_stratum": "500 books drawn at random (seed fixed) per stat, 12 shuffles each",
        "books_source": "cached word streams of data/derived/gpu_streams (the scan's own streams); books absent from the cache are counted and skipped",
        "seed": SEED,
        "rng": "numpy default_rng([seed, book id, target code, stat code]) per (book, target, stat), so the draws do not depend on processing order",
        "pen": 30.0, "window": 12, "top_starts": 3,
    },
    "threshold": {
        "tail_models": "two tail models fitted to the stratum's null gains above their 95th percentile u: "
                       "(a) exponential, P(G > x) = p_u exp(-(x - u) / beta), beta the mean excess (the pooled calibration's model); "
                       "(b) generalized Pareto, P(G > x) = p_u (1 + xi (x - u) / sigma)^(-1/xi), fitted by probability-weighted moments "
                       "(Hosking and Wallis 1987; xi = 0 is the exponential; needs at least 20 exceedances, else (a) only). A shape xi above 0.5 "
                       "means the tail is too heavy to extrapolate: the threshold is still reported and used, and the stratum is marked so",
        "threshold_rule": "t = max(t_exponential, t_pareto), each solving P(G > t) = q for the per-candidate level q",
        "primary_level": "q = 0.01 / K_t: family-wise alpha = 0.01 over the whole K = 0 family, the same per-candidate level in every stratum "
                         "(Bonferroni split across strata in proportion to their candidates); used for every flag and decision",
        "secondary_level": "q = 0.01 / K_s_t: alpha = 0.01 over the stratum's own family (what 'a threshold per stratum at alpha 0.01' reads as "
                           "literally); reported beside the primary and used only to list candidates that pass it but not the primary",
        "intervals": "200 bootstrap resamples of the stratum's null books (all their draws kept together); 2.5th and 97.5th percentile of t",
        "validity": "a stratum's fit is reported 'fit supported' if it has at least 100 null books and at least 200 candidates above u; the "
                    "model's predicted exceedance counts at the empirical 99th and 99.9th percentiles are compared with the observed counts",
        "pooled_comparison": "E_pool_t = sum over strata of K_s_t * P_s(G >= pooled threshold), P from the stratum's tail model (the larger of the two models), "
                             "pooled thresholds 3.709 (B3) and 3.59 (B1 part 2) as the stored K = 0 summary used them; also reported with the exponential tail alone",
    },
    "reflag": {
        "inputs": "results/drift_refine_candidates_english_k0.json (every refined candidate: id, stat, target, start, z_scan, z_ref, gain; full "
                  "records for gain >= 1.5)",
        "rule": "a candidate is flagged if it is testable and its gain >= the primary threshold of its (stratum, target); also tabulated: "
                "flagged at the secondary threshold, at the exponential-only primary threshold, at the pooled threshold, gain >= 2.5; candidates that pass "
                "the secondary or the exponential-only threshold but not the primary are listed as near misses",
        "survivors": "a candidate flagged at the primary threshold is a survivor: listed with book, start, gain and decode, reported to the "
                     "coordinator unscored. It is not a find; it goes through A1-A7 of results/acceptance_rule.md in full before anyone calls it anything.",
        "coverage": "candidates of the K = 0 shortlist that the stored run did not refine (mirror-source books, not in the stored file) are counted per stratum",
    },
    "reproduction": {
        "audit_figures": "48 B3 gains >= 2.5 among the stored K = 0 candidates; fitted tail expects 11.8; 39 of the 48 in books with under 1,000 starts",
        "stored_flags": "the stored K = 0 summary: 0 flagged for B3 at 3.709, 5 for B1 part 2 at 3.59",
        "stored_power": "the edition_drift detection rate of its 2 x 2 x 2 cells (keyed pairs pooled, 460 trials per cell) recomputed from the stored "
                        "trials at the pooled thresholds (0.75 / 0.36 for same-copy prose slips 0.062; 0.44 / 0.07 for period-edition names slips 0.062)",
        "tolerance": "counts equal; expected count to 0.1; power to 0.005. If a figure is not reproduced, the report gives my number and the definition "
                     "that reproduces the audit's, and everything downstream uses my number",
    },
    "power": {
        "stored": "the stored edition_drift trials (756 per target, 460 keyed trials per cell, all hosts 20,000 words or more) re-scored with the "
                  "stratified threshold of the large stratum in place of the pooled one; the same detection rule (z >= 7, or rank <= 3 and gain >= "
                  "threshold, under either hyphen convention, and under the encoder's convention only)",
        "generated": "no stored trial has a host under 20,000 words, so the short and mid strata cannot be measured from stored trials. For those, and "
                     "for the large stratum as a check, planted keys are generated with the calibration's own functions: 500 trials per (target, stratum, "
                     "slip rate in {0, 0.062}); host drawn at random from the stratum's books (hyphen-as-one stream), key span at a random start inside "
                     "the host, plaintext = a random stretch of another large book's letters, numbers by drift_refine.encode with the target's own number "
                     "weights, slips by drift_refine.slipped_numbering; candidate = best raw start within 12 of the true start (what the scan lists); "
                     "detected if z >= 7 at that start, or its rank among the host's starts is <= 3 and its refined gain >= the threshold. "
                     "Scored at the pooled threshold, at the stratified (primary) threshold, at the stratum's exponential-only threshold, and with the scan alone.",
        "intervals": "Wilson 95%",
        "seed": SEED,
        "limits": "prose plaintext only, one hyphen convention, numbering on the scanned copy (no edition drift): this is the same-copy prose cell. "
                  "The stored trials give the drift and name-list cells for the large stratum only.",
    },
    "decisions": {
        "D1_replace_pooled": "replace the pooled threshold by the stratified ones iff E_pool_t > 0.02 (twice the nominal 0.01 family-wise rate) for either target; "
                             "otherwise keep it and report the stratified values as a cross-check",
        "D2_refinement_value": "in a stratum where the refinement adds less than 0.05 to the scan-alone power at the stratified threshold, say that the "
                               "refinement is not worth its false-flag cost there",
        "D3_survivor": "any survivor is reported to the coordinator and the work stops at listing it",
        "D4_reproduction": "per the tolerance above",
        "bands": "power per stratum is labeled with the acceptance rule's C bands (closed >= 0.80, evidence against 0.50-0.80, too weak < 0.50) as a "
                 "description only; the verdict's bands are re-assigned by the coordinator",
    },
    "budget": "one process, NUMBA_NUM_THREADS=2; null about 1-2 h, planted trials about 10 minutes; stop and report if the null needs more than 4 h",
    "not_done": ["no download", "no edit of the ledger, the verdict, the page or any shared module",
                 "data/derived/bulk_books/ not touched"],
}
PLAN_HASH = hashlib.sha256(json.dumps(PLAN, sort_keys=True).encode()).hexdigest()

N_SHUF = {"short": 40, "mid": 12, "large": 12}
N_BOOKS = {"mid": 500, "large": 500}
MIN_STARTS, SHORT_STARTS, LARGE_WORDS = 30, 1000, 20_000
PEN, WINDOW, ALPHA, U_Q, N_BOOT = 30.0, 12, 0.01, 0.95, 200
N_TRIALS, SLIPS = 500, (0.0, D.DOI_SLIP_RATE)
Z_HIT = 7.0
TCODE = {"B3": 0, "B1_part2": 1}
SCODE = {"quad": 0, "quad_hs": 1}
STCODE = {"untestable": -1, "short": 0, "mid": 1, "large": 2}


# ------------------------------------------------------------------------------------------------ helpers
def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(*a):
    print(now(), *a, flush=True)


def sha256(path, block=1 << 22):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(block)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def wilson(k, n, z=1.959964):
    if n == 0:
        return [None, None]
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(float(c - h), 4), round(float(c + h), 4)]


def prop(k, n):
    return {"k": int(k), "n": int(n), "p": round(k / n, 4) if n else None, "wilson95": wilson(k, n)}


def stratum(n_starts, n_words):
    if n_starts is None:
        return None
    if n_starts < MIN_STARTS:
        return "untestable"
    if n_starts < SHORT_STARTS:
        return "short"
    return "large" if n_words >= LARGE_WORDS else "mid"


def need_frozen():
    if not FROZEN_F.exists():
        sys.exit("freeze first: python -m beale.m852_gain_by_size freeze (then commit frozen.json)")
    fz = json.loads(FROZEN_F.read_text())
    if fz.get("plan_hash") != PLAN_HASH:
        sys.exit("frozen.json holds a different plan than this module's PLAN: record a dated deviation instead of editing the plan")
    return fz


def read_books():
    """Latest ok record per id from the scan snapshot: n_words per stat, n_starts per (stat, target), top-3 counts."""
    latest = {}
    for ln in open(SNAPSHOT, encoding="utf-8", errors="replace"):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("status") == "ok":
            latest[int(r["id"])] = r
    books = {}
    for i, r in latest.items():
        b = {"source": r.get("source", ""), "title": r.get("title", ""), "nw": {"quad": r.get("n_words"), "quad_hs": r.get("n_words_hs")},
             "ns": {}, "n3": {}}
        for st in STATS:
            for t in TARGETS:
                e = (r.get(st) or {}).get(t)
                if e:
                    b["ns"][(st, t)] = int(e["n_starts"])
                    b["n3"][(st, t)] = len(e["top3"])
        books[i] = b
    return books


def book_stratum(b, st, t):
    ns = b["ns"].get((st, t))
    nw = b["nw"][st]
    return stratum(ns, nw) if ns is not None and nw is not None else None


def family_sizes(books):
    K = {(t, s): 0 for t in TARGETS for s in STRATA + ("untestable",)}
    for b in books.values():
        for st in STATS:
            for t in TARGETS:
                s = book_stratum(b, st, t)
                if s is not None:
                    K[(t, s)] += b["n3"][(st, t)]
    return K


class Streams:
    """Random access to the cached word / letter streams of data/derived/gpu_streams (read only, memory mapped)."""

    def __init__(self):
        self.loc, self.offs, self.mm = {}, {}, {}
        for d in GS.iter_shards():
            m = json.loads((d / "index.json").read_text())
            rows = m["books"]
            self.offs[d] = {v: np.concatenate([[0], np.cumsum([r[f"len_{v}"] for r in rows], dtype=np.int64)]) for v in ("w", "wh", "L")}
            for k, r in enumerate(rows):
                self.loc.setdefault((m["source"], int(r["id"])), (d, k))

    def has(self, source, i):
        return (source, i) in self.loc

    def dir_of(self, source, i):
        return self.loc[(source, i)][0]

    def get(self, source, i, variant):
        d, k = self.loc[(source, i)]
        a = self.mm.get((d, variant))
        if a is None:
            a = self.mm[(d, variant)] = np.load(d / f"{variant}.npy", mmap_mode="r")
        o = self.offs[d][variant]
        return np.ascontiguousarray(a[o[k]:o[k + 1]], np.int64)


def top3(sc):
    n = len(sc)
    k = min(3, n)
    top = np.argpartition(sc, n - k)[n - k:]
    return top[np.argsort(sc[top])[::-1]]


# ------------------------------------------------------------------------------------------------ tail model
def gpd_pwm(y):
    """Generalized Pareto fit to exceedances y > 0 by probability-weighted moments (Hosking and Wallis 1987):
    P(Y > y) = (1 + xi y / sigma)^(-1/xi), xi = 0 the exponential. -> (xi, sigma)."""
    ys = np.sort(np.asarray(y, float))
    n = len(ys)
    a0 = float(ys.mean())
    a1 = float(np.mean((1 - (np.arange(1, n + 1) - 0.35) / n) * ys))
    den = a0 - 2 * a1
    if n < 20 or den <= 0:
        return 0.0, a0
    return float(2 - a0 / den), float(2 * a0 * a1 / den)


def tail_fit(g, q=U_Q):
    g = np.asarray(g, float)
    u = float(np.quantile(g, q))
    ex = g[g > u] - u
    tm = {"u": u, "p_u": float(len(ex) / len(g)), "n": int(len(g)), "n_tail": int(len(ex)),
          "beta": float(ex.mean()) if len(ex) else 0.0, "xi": 0.0, "sigma": float(ex.mean()) if len(ex) else 0.0}
    if len(ex) >= 20:
        tm["xi"], tm["sigma"] = gpd_pwm(ex)
    return tm


def thr_at(tm, q):
    """-> (threshold, exponential-tail threshold, GPD-tail threshold) for the per-candidate level q; the threshold is the larger."""
    te = tm["u"] + tm["beta"] * np.log(tm["p_u"] / q)
    r = tm["p_u"] / q
    tg = tm["u"] + tm["sigma"] * np.log(r) if abs(tm["xi"]) < 1e-6 else tm["u"] + tm["sigma"] / tm["xi"] * (r ** tm["xi"] - 1)
    return float(max(te, tg)), float(te), float(tg)


def p_above(tm, x):
    """Model P(G >= x) for x >= u: the larger of the exponential and GPD tails."""
    pe = tm["p_u"] * np.exp(-(x - tm["u"]) / max(tm["beta"], 1e-9))
    z = 1 + tm["xi"] * (x - tm["u"]) / max(tm["sigma"], 1e-9)
    pg = tm["p_u"] * (z ** (-1.0 / tm["xi"]) if abs(tm["xi"]) >= 1e-6 and z > 0 else (np.exp(-(x - tm["u"]) / max(tm["sigma"], 1e-9)) if abs(tm["xi"]) < 1e-6 else 0.0))
    return float(max(pe, pg))


# ------------------------------------------------------------------------------------------------ null
def selection(books, streams, T):
    """Which (book, stat) pairs are null-drawn, per (target, stratum): short = all, mid / large = a seeded random sample."""
    sel, absent = {}, {}
    for t in TARGETS:
        for st in STATS:
            pools = {s: [] for s in STRATA}
            for i in sorted(books):
                b = books[i]
                s = book_stratum(b, st, t)
                if s in pools:
                    if streams.has(b["source"], i):
                        pools[s].append(i)
                    else:
                        absent[(t, st, s)] = absent.get((t, st, s), 0) + 1
            rng = np.random.default_rng([SEED, 11, TCODE[t], SCODE[st]])
            for s in STRATA:
                ids = pools[s]
                if s != "short" and len(ids) > N_BOOKS[s]:
                    ids = sorted(rng.choice(ids, N_BOOKS[s], replace=False).tolist())
                sel[(t, st, s)] = ids
    return sel, absent


def null_draws(W, cp, c, mu_sd_cache, rng, m):
    """m shuffled ciphers on book W. -> list of (shuffle, rank, start0, gain, z_const, z_ref, z_raw, n_starts)."""
    rows = []
    for j in range(m):
        cs = rng.permutation(c)
        cpj = D.Cipher(cs)
        sc = slide_scores(W, cs, P4)
        mu, sd = float(sc.mean()), float(sc.std())
        top = top3(sc)
        out, _ = D.refine_batch(W, cpj, top, pen=PEN, window=WINDOW)
        nq = cpj.nq
        for k in range(len(top)):
            zf = lambda v: (v / nq - mu) / (sd + 1e-12)  # noqa: E731
            zr, zc, z0 = zf(out[k, 0] - PEN * out[k, 1]), zf(out[k, 5]), zf(out[k, 3])
            rows.append((j, k + 1, int(top[k]), zr - zc, zc, zr, z0, len(sc)))
    return rows


def cmd_null(args):
    need_frozen()
    (OUT / "null").mkdir(parents=True, exist_ok=True)
    books, streams, T = read_books(), Streams(), D.targets()
    sel, absent = selection(books, streams, T)
    (OUT / "null_selection.json").write_text(json.dumps(
        {"selected": {f"{t}|{st}|{s}": ids for (t, st, s), ids in sel.items()},
         "not_in_stream_cache": {f"{t}|{st}|{s}": v for (t, st, s), v in absent.items()}}))
    todo = {}
    for (t, st, s), ids in sel.items():
        for i in ids:
            b = books[i]
            todo.setdefault((b["source"], i), []).append((t, st, s))
    order = sorted(todo, key=lambda k: (str(streams.dir_of(*k)), streams.loc[k][1]))
    by_dir = {}
    for k in order:
        by_dir.setdefault(streams.dir_of(*k), []).append(k)
    cps = {t: D.Cipher(T[t]) for t in TARGETS}
    D.refine_batch(np.zeros(4000, np.int64), cps["B3"], [0], pen=PEN)        # JIT / cache load
    t0, n_done = time.time(), 0
    dirs = sorted(by_dir, key=str)
    if args.limit_shards:
        dirs = dirs[:args.limit_shards]
    for di, d in enumerate(dirs):
        f = OUT / "null" / f"{d.parent.name}__{d.name}.npz"
        if f.exists():
            continue
        if (OUT / "STOP").exists():
            log("STOP file seen; stopping after", n_done, "shards")
            return
        rows = []
        for key in by_dir[d]:
            src, i = key
            Wc = {}
            for (t, st, s) in todo[key]:
                if st not in Wc:
                    Wc[st] = streams.get(src, i, STREAM[st])
                W = Wc[st]
                rng = np.random.default_rng([SEED, i, TCODE[t], SCODE[st]])
                m = args.shuffles or N_SHUF[s]
                for (j, rk, s0, gain, zc, zr, z0, ns) in null_draws(W, cps[t], T[t], None, rng, m):
                    rows.append((TCODE[t], SCODE[st], STCODE[s], i, j, rk, s0, ns, gain, zc, zr, z0))
        np.savez_compressed(f, rows=np.array(rows, float))
        n_done += 1
        log(f"null shard {di + 1}/{len(dirs)} {d.parent.name}/{d.name}: {len(by_dir[d])} books, {len(rows)} candidates, "
            f"{time.time() - t0:.0f} s since start")
    log("null done")


def load_null():
    fs = sorted((OUT / "null").glob("*.npz"))
    if not fs:
        sys.exit("run `null` first")
    return np.concatenate([np.load(f)["rows"] for f in fs])


# ------------------------------------------------------------------------------------------------ thresholds
def fit_stratum(rows, K_t, K_s, rng_boot):
    """rows: null rows (one target, one stratum). -> fit, thresholds, bootstrap intervals, checks."""
    g = rows[:, 8]
    ids = rows[:, 3]
    tm = tail_fit(g)
    q1, q2 = ALPHA / K_t, ALPHA / K_s if K_s else None
    t1, t1e, t1p = thr_at(tm, q1)
    t2, t2e, t2p = thr_at(tm, q2) if q2 else (None, None, None)
    # bootstrap over books
    order = np.argsort(ids, kind="stable")
    gs, idss = g[order], ids[order]
    cuts = np.flatnonzero(np.diff(idss)) + 1
    groups = np.split(gs, cuts)
    nb = len(groups)
    bt1, bt2, bxi = [], [], []
    for _ in range(N_BOOT):
        pick = rng_boot.integers(0, nb, nb)
        gb = np.concatenate([groups[k] for k in pick])
        tb = tail_fit(gb)
        bxi.append(tb["xi"])
        bt1.append(thr_at(tb, q1)[0])
        if q2:
            bt2.append(thr_at(tb, q2)[0])
    qs = lambda a: [round(float(np.quantile(a, .025)), 3), round(float(np.quantile(a, .975)), 3)] if a else None  # noqa: E731
    chk = {}
    for lab, qq in (("q99", 0.99), ("q999", 0.999)):
        x = float(np.quantile(g, qq))
        chk[lab] = {"x": round(x, 3), "observed": int((g >= x).sum()), "model": round(p_above(tm, x) * len(g), 1) if x >= tm["u"] else None}
    return {"n_candidates": int(len(g)), "n_books": int(nb), "tail": {k: (round(v, 5) if isinstance(v, float) else v) for k, v in tm.items()},
            "gain": {"mean": round(float(g.mean()), 3), "q50": round(float(np.quantile(g, .5)), 3), "q99": round(float(np.quantile(g, .99)), 3),
                     "q999": round(float(np.quantile(g, .999)), 3), "max": round(float(g.max()), 3)},
            "primary": {"level": q1, "threshold": round(t1, 3), "exp": round(t1e, 3), "gpd": round(t1p, 3) if np.isfinite(t1p) else None,
                        "ci95": qs(bt1)},
            "secondary": {"level": q2, "threshold": round(t2, 3) if t2 is not None else None, "ci95": qs(bt2)},
            "fit_supported": bool(nb >= 100 and tm["n_tail"] >= 200), "tail_too_heavy_to_extrapolate": bool(tm["xi"] > 0.5),
            "xi_ci95": qs(bxi), "model_vs_observed": chk,
            "_tm": tm}


def cmd_thresholds(args):
    need_frozen()
    books = read_books()
    K = family_sizes(books)
    rows = load_null()
    rng = np.random.default_rng([SEED, 21])
    res = {"family_sizes": {f"{t}|{s}": K[(t, s)] for t in TARGETS for s in STRATA + ("untestable",)}, "targets": {}}
    for t in TARGETS:
        K_t = sum(K[(t, s)] for s in STRATA)
        tt = {"K_t": K_t, "pooled_flag_threshold": POOLED_FLAG[t], "pooled_power_threshold": POOLED_POWER[t], "strata": {}}
        e_pool = e_pool_exp = 0.0
        for s in STRATA:
            m = (rows[:, 0] == TCODE[t]) & (rows[:, 2] == STCODE[s])
            if m.sum() < 500:
                tt["strata"][s] = {"error": "too few null candidates", "n": int(m.sum())}
                continue
            fit = fit_stratum(rows[m], K_t, K[(t, s)], rng)
            tm = fit.pop("_tm")
            fit["K_s"] = K[(t, s)]
            p_exp = tm["p_u"] * float(np.exp(-(POOLED_FLAG[t] - tm["u"]) / max(tm["beta"], 1e-9)))
            fit["pooled_threshold_exceedance"] = {
                "model_p_per_candidate": p_above(tm, POOLED_FLAG[t]) if POOLED_FLAG[t] >= tm["u"] else None,
                "exponential_only_p_per_candidate": p_exp, "exponential_only_expected_false_flags_in_family": p_exp * K[(t, s)],
                "empirical_n_above": int((rows[m][:, 8] >= POOLED_FLAG[t]).sum()),
                "empirical_fraction": float((rows[m][:, 8] >= POOLED_FLAG[t]).mean()),
                "expected_false_flags_in_family": (p_above(tm, POOLED_FLAG[t]) * K[(t, s)]) if POOLED_FLAG[t] >= tm["u"] else None}
            if fit["pooled_threshold_exceedance"]["expected_false_flags_in_family"] is not None:
                e_pool += fit["pooled_threshold_exceedance"]["expected_false_flags_in_family"]
            e_pool_exp += fit["pooled_threshold_exceedance"]["exponential_only_expected_false_flags_in_family"]
            # diagnostic: the short stratum split at 300 starts
            if s == "short":
                dg = {}
                for lab, lo, hi in (("30-299", 30, 300), ("300-999", 300, 1000)):
                    mm = m & (rows[:, 7] >= lo) & (rows[:, 7] < hi)
                    if mm.sum() >= 500:
                        gg = rows[mm][:, 8]
                        tmm = tail_fit(gg)
                        dg[lab] = {"n": int(mm.sum()), "q99": round(float(np.quantile(gg, .99)), 3), "max": round(float(gg.max()), 3),
                                   "threshold_primary": round(thr_at(tmm, ALPHA / K_t)[0], 3)}
                fit["diagnostic_split_at_300_starts"] = dg
            tt["strata"][s] = fit
        tt["E_pool_expected_false_flags_pooled_threshold"] = round(e_pool, 4)
        tt["E_pool_exponential_only"] = round(e_pool_exp, 4)
        tt["D1_replace_pooled"] = bool(e_pool > 0.02)
        res["targets"][t] = tt
        log(t, "E_pool", round(e_pool, 4), {s: tt["strata"][s].get("primary", {}).get("threshold") for s in STRATA})
    (OUT / "thresholds.json").write_text(json.dumps(res, indent=1, default=float))
    return res


# ------------------------------------------------------------------------------------------------ reproduce
def cmd_reproduce(args):
    need_frozen()
    books = read_books()
    cal = json.loads(CAL_FILE.read_text())
    k0 = json.loads(K0_FILE.read_text())
    out = {"inputs": {"k0_candidates": str(K0_FILE.relative_to(ROOT)), "calibration": str(CAL_FILE.relative_to(ROOT))}}
    cands = k0["candidates"]
    tm = cal["null"]["targets"]["B3"]["tail_zconst_ge_3.5"]
    summ = k0["summary"]
    K_stored = {t: summ[t]["shortlist_size"] for t in TARGETS}
    K_snap = {t: sum(b["n3"].get((st, t), 0) for b in books.values() for st in STATS) for t in TARGETS}
    n_ref = {t: sum(1 for x in cands if x["target"] == t) for t in TARGETS}
    p25 = tm["p_u"] * np.exp(-(2.5 - tm["u"]) / tm["beta"])
    out["family"] = {"shortlist_size_stored": K_stored, "shortlist_size_snapshot_count": K_snap, "n_refined_stored": n_ref,
                     "stored_thresholds": {t: summ[t]["gain_thresholds"] for t in TARGETS}}
    out["audit_b3"] = {"expected_above_2.5": round(float(p25 * n_ref["B3"]), 2), "tail_model": tm}
    cnt = {}
    for t in TARGETS:
        c25 = [x for x in cands if x["target"] == t and x["gain"] >= 2.5]
        short_own = sum(1 for x in c25 if book_stratum(books[x["id"]], x["stat"], t) in ("short", "untestable")
                        and books[x["id"]]["ns"].get((x["stat"], t), 10**9) < SHORT_STARTS)
        short_quad = sum(1 for x in c25 if books[x["id"]]["ns"].get(("quad", t), 10**9) < SHORT_STARTS)
        flagged_stored = sum(1 for x in cands if x["target"] == t and x["gain"] >= summ[t]["gain_thresholds"]["a0.01"])
        cnt[t] = {"n_ge_2.5": len(c25), "of_which_under_1000_starts_own_stat": short_own, "of_which_under_1000_starts_quad_count": short_quad,
                  "n_flagged_at_stored_threshold": flagged_stored,
                  "stored_summary_n_flagged": summ[t]["n_flagged_a0.01"]}
    out["counts"] = cnt
    ok = (cnt["B3"]["n_ge_2.5"] == 48 and cnt["B3"]["of_which_under_1000_starts_own_stat"] == 39
          and abs(out["audit_b3"]["expected_above_2.5"] - 11.8) <= 0.1 and cnt["B3"]["n_flagged_at_stored_threshold"] == 0
          and cnt["B1_part2"]["n_flagged_at_stored_threshold"] == 5)
    out["audit_reproduced"] = bool(ok)
    # stored power at the pooled thresholds
    rows = ED.read_trials()
    pw = {}
    for t in TARGETS:
        base = [r for r in rows if r["target"] == t and r["unit"] < ED.UNITS_PER_PAIR and r["stratum"] == "keyed"]
        pw[t] = {}
        for copy, pt, slip in ED.CELLS:
            ck = "/".join((copy, pt, slip))
            k = sum(ED.detected(r["cells"][ck], t) for r in base)
            pw[t][ck] = prop(k, len(base))
    out["stored_power_pooled_thresholds"] = pw
    p = pw
    out["power_reproduced"] = bool(
        abs(p["B3"]["same/prose/doi"]["p"] - 0.75) <= 0.005 and abs(p["B1_part2"]["same/prose/doi"]["p"] - 0.36) <= 0.005
        and abs(p["B3"]["period/names/doi"]["p"] - 0.44) <= 0.005 and abs(p["B1_part2"]["period/names/doi"]["p"] - 0.07) <= 0.005)
    (OUT / "reproduce.json").write_text(json.dumps(out, indent=1, default=float))
    log("audit reproduced:", out["audit_reproduced"], "power reproduced:", out["power_reproduced"])
    log(json.dumps({"family": out["family"], "audit_b3": out["audit_b3"]["expected_above_2.5"], "counts": cnt}, default=float))
    return out


# ------------------------------------------------------------------------------------------------ reflag
def cmd_reflag(args):
    need_frozen()
    th = json.loads((OUT / "thresholds.json").read_text())
    books = read_books()
    k0 = json.loads(K0_FILE.read_text())
    cands = k0["candidates"]
    if args.limit:
        cands = cands[:args.limit]
    K = family_sizes(books)
    tab = {t: {s: {"n_refined": 0, "ge_2.5": 0, "pooled": 0, "primary": 0, "primary_exp_only": 0, "secondary": 0, "gain_q99": None, "gain_q999": None,
                   "max_gain": None} for s in STRATA + ("untestable", "unknown")} for t in TARGETS}
    gains = {t: {s: [] for s in STRATA + ("untestable", "unknown")} for t in TARGETS}
    surv, near = [], []
    for x in cands:
        t = x["target"]
        b = books.get(x["id"])
        s = book_stratum(b, x["stat"], t) if b else None
        s = s or "unknown"
        r = tab[t][s]
        r["n_refined"] += 1
        g = x["gain"]
        gains[t][s].append(g)
        if g >= 2.5:
            r["ge_2.5"] += 1
        if g >= POOLED_FLAG[t]:
            r["pooled"] += 1
        if s in STRATA:
            ts = th["targets"][t]["strata"][s]
            p1, p2 = ts["primary"]["threshold"], ts["secondary"]["threshold"]
            p1e = ts["primary"]["exp"]
            if g >= p1e:
                r["primary_exp_only"] += 1
            if g >= p1:
                r["primary"] += 1
                surv.append(x)
            elif g >= min(p2, p1e):
                near.append(x)
            if g >= p2:
                r["secondary"] += 1
    for t in TARGETS:
        for s in tab[t]:
            gg = np.array(gains[t][s]) if gains[t][s] else None
            if gg is not None and len(gg):
                tab[t][s]["gain_q99"] = round(float(np.quantile(gg, .99)), 3)
                tab[t][s]["gain_q999"] = round(float(np.quantile(gg, .999)), 4)
                tab[t][s]["max_gain"] = float(gg.max())
            tab[t][s]["K_s_family"] = K.get((t, s))
            if s in STRATA:
                ts = th["targets"][t]["strata"][s]
                tm = ts["tail"]
                tab[t][s]["expected_primary"] = round(ALPHA / th["targets"][t]["K_t"] * tab[t][s]["n_refined"], 5)
                pe = ts["pooled_threshold_exceedance"]["model_p_per_candidate"]
                tab[t][s]["expected_pooled_by_null_model"] = round(pe * tab[t][s]["n_refined"], 3) if pe is not None else None
                tab[t][s]["expected_ge_2.5_by_null_model"] = round(p_above(tm, 2.5) * tab[t][s]["n_refined"], 2) if 2.5 >= tm["u"] else None
    # decodes of survivors (recompute any compact record)
    def full(x):
        if "decode" in x:
            return x
        return x
    out = {"thresholds_used": {t: {s: th["targets"][t]["strata"][s]["primary"]["threshold"] for s in STRATA} for t in TARGETS},
           "table": tab, "n_survivors": len(surv),
           "survivors": [{k: v for k, v in full(x).items()} for x in surv[:50]],
           "n_pass_secondary_only": len(near), "pass_secondary_only": near[:50]}
    for x in out["survivors"] + out["pass_secondary_only"]:
        b = books.get(x["id"])
        x["title"] = x.get("title") or (b["title"] if b else None)
        x["stratum"] = book_stratum(b, x["stat"], x["target"]) if b else None
        x["n_starts"] = b["ns"].get((x["stat"], x["target"])) if b else None
        x["n_words"] = b["nw"][x["stat"]] if b else None
    (OUT / "reflag.json").write_text(json.dumps(out, indent=1, default=float))
    log("survivors:", len(surv), "secondary-only:", len(near))
    return out


# ------------------------------------------------------------------------------------------------ power
def cmd_power(args):
    need_frozen()
    th = json.loads((OUT / "thresholds.json").read_text())
    res = {"stored": {}, "generated": {}}
    # -- stored trials, re-scored at the large stratum's threshold
    rows = ED.read_trials()
    for t in TARGETS:
        thr_l = th["targets"][t]["strata"]["large"]["primary"]["threshold"]
        base = [r for r in rows if r["target"] == t and r["unit"] < ED.UNITS_PER_PAIR and r["stratum"] == "keyed"]
        cells = {}
        for copy, pt, slip in ED.CELLS:
            ck = "/".join((copy, pt, slip))
            e = {}
            for lab, thr in (("pooled", POOLED_POWER[t]), ("stratified_large", thr_l)):
                T_ = {t: thr}
                e[lab] = prop(sum(ED.detected(r["cells"][ck], t, T_) for r in base), len(base))
                e[lab + "_encoder_convention_only"] = prop(sum(ED.detected(r["cells"][ck], t, T_, convs=(r["enc_conv"],)) for r in base), len(base))
            e["scan_alone_z7"] = prop(sum(any((r["cells"][ck][k]["z"] or -9) >= Z_HIT for k in r["cells"][ck]) for r in base), len(base))
            cells[ck] = e
        res["stored"][t] = {"threshold_large": thr_l, "threshold_pooled": POOLED_POWER[t], "n_trials_per_cell": len(base), "cells": cells}
    # -- generated trials for the three strata
    books, streams, T = read_books(), Streams(), D.targets()
    sel, _ = selection(books, streams, T)
    big = [i for i in sorted(books) if book_stratum(books[i], "quad", "B3") == "large" and streams.has(books[i]["source"], i)]
    for t in TARGETS:
        c = T[t]
        n, nmax = len(c), int(c.max())
        wts = D.number_weights(c, nmax)
        res["generated"][t] = {}
        for s in STRATA:
            pool = [i for i in sel[(t, "quad", s)]]
            if s != "short":
                allp = [i for i in sorted(books) if book_stratum(books[i], "quad", t) == s and streams.has(books[i]["source"], i)]
                pool = allp
            thr_s = th["targets"][t]["strata"][s]["primary"]["threshold"]
            thr_e = th["targets"][t]["strata"][s]["primary"]["exp"]
            for sl in SLIPS:
                rng = np.random.default_rng([SEED, 31, TCODE[t], STCODE[s], int(sl * 1000)])
                recs = []
                tries = 0
                while len(recs) < N_TRIALS and tries < 20 * N_TRIALS:
                    tries += 1
                    ih = int(pool[rng.integers(0, len(pool))])
                    ip = int(big[rng.integers(0, len(big))])
                    if ip == ih:
                        continue
                    W = streams.get(books[ih]["source"], ih, "w")
                    P = streams.get(books[ip]["source"], ip, "L")
                    nums, words, ev = D.slipped_numbering(nmax, sl, rng)
                    hi = len(W) - int(words.max()) - 1
                    if hi < 0 or len(P) <= n:
                        continue
                    p0 = int(rng.integers(0, hi + 1))
                    a = int(rng.integers(0, len(P) - n))
                    pl = P[a:a + n]
                    cs = D.encode(pl, W[p0:], nums, words, wts, rng)
                    cp = D.Cipher(cs)
                    sc = slide_scores(W, cs, P4)
                    mu, sd = float(sc.mean()), float(sc.std())
                    lo = max(0, p0 - WINDOW)
                    s0 = lo + int(np.argmax(sc[lo:p0 + WINDOW + 1]))
                    rank = int((sc > sc[s0]).sum()) + 1
                    out, _ = D.refine_batch(W, cp, [s0], pen=PEN, window=WINDOW)
                    o = out[0]
                    zf = lambda v: (v / cp.nq - mu) / (sd + 1e-12)  # noqa: E731
                    zr, zc, z0 = zf(o[0] - PEN * o[1]), zf(o[5]), zf(o[3])
                    recs.append({"host": ih, "n_starts": int(len(sc)), "z": float(z0), "rank": rank, "gain": float(zr - zc),
                                 "z_best_anywhere": float((sc.max() - mu) / (sd + 1e-12)), "cand_offset": int(s0 - p0)})
                g = np.array([r["gain"] for r in recs])
                z0 = np.array([r["z"] for r in recs])
                rk = np.array([r["rank"] for r in recs])
                hit = z0 >= Z_HIT
                N = len(recs)
                cellres = {
                    "n_trials": N, "host_n_starts_median": float(np.median([r["n_starts"] for r in recs])),
                    "threshold_stratified": thr_s, "threshold_pooled": POOLED_POWER[t],
                    "scan_alone_z7": prop(int(hit.sum()), N),
                    "pooled": prop(int((hit | ((rk <= 3) & (g >= POOLED_POWER[t]))).sum()), N),
                    "stratified": prop(int((hit | ((rk <= 3) & (g >= thr_s))).sum()), N),
                    "stratified_exponential_only": prop(int((hit | ((rk <= 3) & (g >= thr_e))).sum()), N), "threshold_exponential_only": thr_e,
                    "true_start_in_book_top3": prop(int((rk <= 3).sum()), N),
                    "gain_median": round(float(np.median(g)), 3), "gain_q10": round(float(np.quantile(g, .1)), 3),
                    "z_at_candidate_median": round(float(np.median(z0)), 3),
                    "max_possible_z": round(float(np.sqrt(np.median([r["n_starts"] for r in recs]) - 1)), 2)}
                res["generated"][t][f"{s}|{sl:.3f}"] = cellres
                log(t, s, sl, "scan", cellres["scan_alone_z7"]["p"], "pooled", cellres["pooled"]["p"], "strat", cellres["stratified"]["p"])
    (OUT / "power.json").write_text(json.dumps(res, indent=1, default=float))
    return res


# ------------------------------------------------------------------------------------------------ freeze
def cmd_freeze(args):
    if FROZEN_F.exists() and not args.force:
        sys.exit("already frozen")
    OUT.mkdir(parents=True, exist_ok=True)
    inputs = {}
    for p in (SNAPSHOT, K0_FILE, CAL_FILE):
        inputs[str(p.relative_to(ROOT))] = {"bytes": p.stat().st_size, "sha256": sha256(p)}
    for p in sorted((ROOT / "data/derived/edition_drift/power").glob("trials_part*.jsonl")):
        inputs[str(p.relative_to(ROOT))] = {"bytes": p.stat().st_size, "sha256": sha256(p)}
    fz = {"written": now(), "plan_hash": PLAN_HASH, "plan": PLAN,
          "constants": {"seed": SEED, "n_shuffles": N_SHUF, "n_books": N_BOOKS, "min_starts": MIN_STARTS, "short_starts": SHORT_STARTS,
                        "large_words": LARGE_WORDS, "pen": PEN, "window": WINDOW, "alpha": ALPHA, "tail_quantile": U_Q, "n_boot": N_BOOT,
                        "n_trials_per_power_cell": N_TRIALS, "power_slips": list(SLIPS), "z_hit": Z_HIT,
                        "pooled_flag_thresholds": POOLED_FLAG, "pooled_power_thresholds": POOLED_POWER},
          "inputs": inputs,
          "stored_files_read": {
              "results/drift_refine_candidates_english_k0.json": "689,202 refined K = 0 candidates (B3 and B1 part 2): id, stat, target, start, z_scan, "
                                                                 "z_ref, gain, slips; decode and profile for gain >= 1.5; summary with the stored thresholds",
              "results/drift_refine_calibration.json": "the pooled null (226 texts of >= 20,000 words) and its tail fits; the synthetic power rows (summaries only, no trial rows)",
              "data/derived/scan_final/results_english_baseline.jsonl": "per book: n_words, n_words_hs, n_starts and top-3 per stat and target (strata, family sizes)",
              "data/derived/edition_drift/power/trials_part*.jsonl": "1,512 planted-key trial units with z, rank and gain per cell (hosts all >= 20,000 words)",
              "data/derived/blind_challenge/": "not used for power: 10 challenges, hosts >= 20,000 words (its calibration fault is the motivation)"},
          "seen_before_freeze": ("the structure and sizes of the stored files; the counts of books by start-count bin (descriptive); the stored K = 0 "
                                 "summary as printed in results/drift_refine.md and the head of its top-by-gain list; the audit's figures. "
                                 "A smoke test of this code ran in a scratch directory before the freeze (null on 12 shards with 6 shuffles, thresholds, re-flag of 30,000 candidates, "
                                 "power with 300 trials per cell, and the stored-figure reproduction step once); it showed that a Pareto tail with the Hill estimator overshoots a "
                                 "light-tailed null, so the plan uses the generalized Pareto tail. Its numbers are not used; every reported number is rerun after the freeze.")}
    FROZEN_F.write_text(json.dumps(fz, indent=1))
    log("wrote", FROZEN_F)
    if not RESULT_MD.exists() or args.force:
        RESULT_MD.write_text(prereg_md(fz["written"]))
        log("wrote", RESULT_MD)


def prereg_md(when):
    p = PLAN
    return f"""Status: in progress ({when[:10]}). Analysis plan frozen at {when}; nothing has been computed yet.

# M8.52 (H270): the refinement gain threshold by book size

## Pre-registration (frozen {when}, before any number below the plan was computed)

Written by `beale/m852_gain_by_size.py freeze` to `data/derived/gain_by_size/frozen.json` (plan hash {PLAN_HASH[:16]}) and committed
before the first computation. A change of design after this point is a dated deviation in this report.

**Question.** {p['question']}

**What I had seen before freezing.** The structure and sizes of the stored files, the counts of books by start-count bin, the stored K = 0
summary as printed in `results/drift_refine.md` and the head of its top-by-gain list, and the audit's figures. No stratified count, null gain or threshold was used in the design. A smoke test of this code ran in a scratch directory before the freeze (the null on 12 shards
with 6 shuffles, thresholds, a re-flag of 30,000 candidates, power with 300 trials per cell, and the stored-figure reproduction step once). It showed that a Pareto tail
with the Hill estimator overshoots a light-tailed null, so the plan uses the generalized Pareto tail (probability-weighted moments); it also showed that the code runs. Its
numbers are discarded and every reported number is rerun after the freeze. The reproduction step therefore ran once before the freeze; it fixes nothing in the plan.

**Stored files read.** `results/drift_refine_candidates_english_k0.json` (689,202 refined K = 0 candidates for B3 and B1 part 2: id, stat, target, start,
z_scan, z_ref, gain; decode and profile only where gain is at least 1.5); `results/drift_refine_calibration.json` (the pooled null, 226 texts of at least
20,000 words; its synthetic power rows are summaries, with no trial rows); `data/derived/scan_final/results_english_baseline.jsonl` (per book: words,
starts and top-3 per stat and target); `data/derived/edition_drift/power/trials_part*.jsonl` (1,512 planted-key trial units, hosts all 20,000 words or
more, so no stored trial can measure a short or mid host); `data/derived/gpu_streams/` (the scan's own word streams, for the nulls). The blind challenge
is not used for power (10 challenges, long hosts); its calibration fault is the motivation.

**Strata** (by each candidate's own start count and word count):
- untestable: fewer than 30 starts. The z of such a book is built from fewer than 30 values, is bounded by the square root of (starts - 1) and is numerically
  unstable. These candidates are set aside, never flagged by refinement, counted and listed.
- short: 30 to 999 starts. mid: 1,000 starts or more and under 20,000 words. large: 20,000 words or more.
- Diagnostic only: the short stratum split at 300 starts.

**Family.** K for a target and stratum is the number of scan candidates (every book's top-3 starts under both hyphen conventions) counted from the scan snapshot,
all sources. The family of a target is the sum over the three strata.

**Null.** Shuffled-cipher draws on books that hold no key: each draw permutes the real target's number sequence (same numbers, order destroyed) and runs the
production procedure (scan, three best raw starts, refinement at penalty 30 and window 12, gain = z_ref - z_const with the book's own mean and sd).
Short stratum: every (book, hyphen convention) pair, 40 shuffles each. Mid and large strata: 500 books at random per convention, 12 shuffles each.
Seeds: numpy `default_rng([{SEED}, book id, target, convention])`.

**Threshold.** For each target and stratum, two tail models are fitted to the null gains above their 95th percentile u: an exponential tail (the pooled calibration's
model) and a generalized Pareto tail (probability-weighted moments). The threshold is the larger of the two solutions of P(G > t) = q.
- **Primary level** q = 0.01 / K (K the target's whole family), so the family-wise rate over the whole K = 0 family is 0.01 and every stratum has the same
  per-candidate level. Every flag and decision uses it.
- **Secondary level** q = 0.01 / (the stratum's own K): the literal "alpha 0.01 per stratum". Tabulated; used only to list candidates that pass it but not the primary.
- Intervals: 200 bootstrap resamples of the null books. A stratum is "fit supported" with at least 100 null books and 200 candidates above u.

**Re-flag.** A stored candidate is flagged if it is testable and its gain is at least the primary threshold of its stratum and target. Also tabulated: the secondary
threshold, the exponential-only threshold (the pooled calibration's tail model applied per stratum), the pooled threshold, and gain of at least 2.5; candidates that pass the secondary or the exponential-only
threshold but not the primary are listed as near misses. Any candidate flagged at the primary threshold is a **survivor**: listed with book, start, gain and decode,
reported to the coordinator unscored, and sent through A1-A7 of `results/acceptance_rule.md` in full before anyone calls it anything.
Candidates of the K = 0 shortlist that the stored run did not refine are counted per stratum.

**Reproduction first.** The audit's 48 B3 gains at or above 2.5, the fitted tail's 11.8, the 39 in books under 1,000 starts, and the stored K = 0 flags (0 for B3 at
3.709, 5 for B1 part 2 at 3.59), and the edition-drift detection rates from the stored trials (0.75 / 0.36 same-copy prose slips 0.062; 0.44 / 0.07 period-edition
names slips 0.062) at the pooled thresholds. Counts must be equal, the expected count within 0.1, power within 0.005; if not, I report my numbers and the definition
that reproduces the audit's, and use mine.

**Power.** Stored trials (20,000-word hosts) re-scored at the large stratum's threshold with the edition-drift detection rule. For the short and mid strata no stored
trial exists, so planted keys are generated with the calibration's own functions: 500 trials per target, stratum and slip rate (0 and 0.062), host drawn from the stratum,
prose plaintext from another book, one hyphen convention, numbering on the scanned copy. Detected if z is at least 7 at the candidate, or its rank is at most 3 and its gain
reaches the threshold. Scored at the pooled threshold, the stratified threshold and the scan alone. Wilson 95% intervals. This is the same-copy prose cell; the stored trials
give the drift and name-list cells for the large stratum only.

**Decision rules.**
- D1: replace the pooled thresholds iff the expected number of false flags over the stored family at the pooled threshold, from the stratified null, exceeds 0.02 (twice
  the nominal 0.01) for either target.
- D2: where refinement adds less than 0.05 to the scan-alone power at the stratified threshold, say that refinement is not worth its false-flag cost.
- D3: any survivor is reported at once and the work stops at listing it.
- Bands (closed at 0.80 or more, evidence against 0.50 to 0.80, too weak below 0.50) are descriptive here; the coordinator re-assigns the verdict's bands.

**Budget and limits.** One process, `NUMBA_NUM_THREADS=2`. No download; no edit of the ledger, the verdict, the page or a shared module;
`data/derived/bulk_books/` untouched.
"""


# ------------------------------------------------------------------------------------------------ report
def band(p):
    return "closed" if p >= 0.8 else ("evidence against" if p >= 0.5 else "too weak to decide")


def fmt_p(e):
    lo, hi = e["wilson95"]
    return f"{e['p']:.2f} ({lo:.2f}-{hi:.2f})"


def tables_md(rep, th, rf, pw, nullmeta):
    L = []
    A = L.append
    A("### Reproduction of the audit's figures (my module, stored data)\n")
    c = rep["counts"]
    A("| Figure | Audit | Mine |\n|---|---|---|")
    A(f"| B3 stored K = 0 candidates with gain >= 2.5 | 48 | {c['B3']['n_ge_2.5']} |")
    A(f"| expected by the pooled fitted tail | 11.8 | {rep['audit_b3']['expected_above_2.5']} |")
    A(f"| of the 48, in books under 1,000 starts | 39 | {c['B3']['of_which_under_1000_starts_own_stat']} (own stat's start count; {c['B3']['of_which_under_1000_starts_quad_count']} by the hyphen-as-one count) |")
    A(f"| stored flags at the pooled threshold, B3 / B1 part 2 | 0 / 5 | {c['B3']['n_flagged_at_stored_threshold']} / {c['B1_part2']['n_flagged_at_stored_threshold']} |")
    pwp = rep["stored_power_pooled_thresholds"]
    A(f"| edition-drift power, same copy / prose / slips 0.062, B3 / B1 part 2 | 0.75 / 0.36 | {pwp['B3']['same/prose/doi']['p']:.3f} / {pwp['B1_part2']['same/prose/doi']['p']:.3f} |")
    A(f"| edition-drift power, period edition / names / slips 0.062 | 0.44 / 0.07 | {pwp['B3']['period/names/doi']['p']:.3f} / {pwp['B1_part2']['period/names/doi']['p']:.3f} |")
    A(f"\nFamily sizes: scan shortlist {rep['family']['shortlist_size_snapshot_count']} (stored {rep['family']['shortlist_size_stored']}); refined in the stored file {rep['family']['n_refined_stored']}.")
    A("\n### Strata, family sizes and null draws\n")
    A("| Target | Stratum | K (scan candidates) | refined in the stored file | not refined (mirror books) | null books | null candidates |\n|---|---|---|---|---|---|---|")
    for t in TARGETS:
        for s in STRATA + ("untestable",):
            r = rf["table"][t][s]
            fs = th["targets"][t]["strata"].get(s, {})
            nb = fs.get("n_books", "-")
            nc = fs.get("n_candidates", "-")
            K = th["family_sizes"][f"{t}|{s}"]
            A(f"| {t} | {s} | {K:,} | {r['n_refined']:,} | {K - r['n_refined']:,} | {nb} | {nc:,} |" if isinstance(nc, int) else f"| {t} | {s} | {K:,} | {r['n_refined']:,} | {K - r['n_refined']:,} | {nb} | {nc} |")
    A("\n### Thresholds per stratum (gain, family-wise alpha = 0.01)\n")
    A("| Target | Stratum | null gain q99 / q99.9 / max | tail u, xi (95% CI) | **primary threshold** (95% CI) | exponential only | GPD only | secondary (own family) | pooled | fit supported | model / observed above null q99.9 |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for t in TARGETS:
        for s in STRATA:
            f = th["targets"][t]["strata"][s]
            g = f["gain"]
            tl = f["tail"]
            ci = f["primary"]["ci95"]
            xi = f["xi_ci95"]
            m = f["model_vs_observed"]["q999"]
            A(f"| {t} | {s} | {g['q99']} / {g['q999']} / {g['max']} | {tl['u']:.2f}, {tl['xi']:+.3f} ({xi[0]:+.2f} to {xi[1]:+.2f}) | **{f['primary']['threshold']}** ({ci[0]}-{ci[1]}) | "
              f"{f['primary']['exp']} | {f['primary']['gpd']} | {f['secondary']['threshold']} ({f['secondary']['ci95'][0]}-{f['secondary']['ci95'][1]}) | "
              f"{th['targets'][t]['pooled_flag_threshold']} | {'yes' if f['fit_supported'] else 'NO'}{', tail too heavy' if f['tail_too_heavy_to_extrapolate'] else ''} | {m['model']} / {m['observed']} |")
    A("\n### False flags on the stored K = 0 candidates (real ciphers against books with no key)\n")
    A("Observed = stored candidates at or above the threshold; expected = the null's model rate times the stored candidates in the stratum (for the primary level, 0.01 x n / K).\n")
    A("| Target | Stratum | stored candidates | gain >= 2.5: obs / exp | >= pooled: obs / exp | >= primary (exp. only): obs | >= primary: obs / exp | >= secondary: obs | max gain |\n|---|---|---|---|---|---|---|---|---|")
    for t in TARGETS:
        for s in STRATA + ("untestable",):
            r = rf["table"][t][s]
            mg = r["max_gain"]
            mgs = f"{mg:.3g}" if mg is not None else "-"
            if s in STRATA:
                A(f"| {t} | {s} | {r['n_refined']:,} | {r['ge_2.5']} / {r['expected_ge_2.5_by_null_model']} | {r['pooled']} / {r['expected_pooled_by_null_model']} | "
                  f"{r['primary_exp_only']} | {r['primary']} / {r['expected_primary']} | {r['secondary']} | {mgs} |")
            else:
                A(f"| {t} | {s} (set aside) | {r['n_refined']:,} | {r['ge_2.5']} / - | {r['pooled']} / - | - | - | - | {mgs} |")
    A("\nExpected false flags over the whole family at the **pooled** threshold, from the stratified null (D1 asks for at most 0.02):\n")
    A("| Target | E_pool (larger tail model) | E_pool (exponential only) | D1: replace the pooled threshold? |\n|---|---|---|---|")
    for t in TARGETS:
        x = th["targets"][t]
        A(f"| {t} | {x['E_pool_expected_false_flags_pooled_threshold']} | {x['E_pool_exponential_only']} | {'yes' if x['D1_replace_pooled'] else 'no'} |")
    A(f"\n### Re-flagged candidates\n")
    A(f"Survivors at the primary thresholds: **{rf['n_survivors']}**. Near misses (pass the secondary or the exponential-only threshold, not the primary): {rf['n_pass_secondary_only']}.\n")
    for x in rf["survivors"]:
        A(f"- SURVIVOR (unscored, not a find): {x['target']} {x.get('title')} (id {x['id']}, {x['stat']}), start {x['start']}, stratum {x.get('stratum')}, "
          f"{x.get('n_starts')} starts, gain {x['gain']:.3f}, z_scan {x['z_scan']}, slips {x.get('slips')}, decode `{(x.get('decode') or '')[:120]}`")
    for x in rf["pass_secondary_only"][:20]:
        A(f"- near miss: {x['target']} {x.get('title')} (id {x['id']}, {x['stat']}), start {x['start']}, stratum {x.get('stratum')}, gain {x['gain']:.3f}, z_scan {x['z_scan']}")
    A("\n### Power of planted keys\n")
    A("**Stored edition-drift trials (hosts of 20,000 words or more), keyed pairs pooled, 460 trials per cell.** Detection as the pipeline's own rule, either hyphen convention.\n")
    A("| Target | Cell (copy / plaintext / slips) | pooled threshold | large-stratum threshold | scan alone (z >= 7) |\n|---|---|---|---|---|")
    for t in TARGETS:
        st = pw["stored"][t]
        for ck, e in st["cells"].items():
            A(f"| {t} | {ck.replace('/doi', '/0.062')} | {fmt_p(e['pooled'])} | {fmt_p(e['stratified_large'])} | {fmt_p(e['scan_alone_z7'])} |")
    A("\n**Generated planted keys, same copy, prose plaintext, one hyphen convention.** 500 trials per cell; the band is the acceptance rule's C band of the stratified power, descriptive only.\n")
    A("| Target | Stratum | Slips | scan alone | at the pooled threshold | at the stratified threshold (value) | at exponential-only | band (stratified) |\n|---|---|---|---|---|---|---|---|")
    for t in TARGETS:
        for s in STRATA:
            for sl in SLIPS:
                e = pw["generated"][t][f"{s}|{sl:.3f}"]
                A(f"| {t} | {s} | {sl:.3f} | {fmt_p(e['scan_alone_z7'])} | {fmt_p(e['pooled'])} | {fmt_p(e['stratified'])} ({e['threshold_stratified']}) | {fmt_p(e['stratified_exponential_only'])} ({e['threshold_exponential_only']}) | {band(e['stratified']['p'])} |")
    return "\n".join(L) + "\n"


def cmd_report(args):
    need_frozen()
    rep = json.loads((OUT / "reproduce.json").read_text())
    th = json.loads((OUT / "thresholds.json").read_text())
    rf = json.loads((OUT / "reflag.json").read_text())
    pw = json.loads((OUT / "power.json").read_text())
    fz = json.loads(FROZEN_F.read_text())
    nullmeta = json.loads((OUT / "null_selection.json").read_text()) if (OUT / "null_selection.json").exists() else {}
    md = tables_md(rep, th, rf, pw, nullmeta)
    (OUT / "tables.md").write_text(md)
    txt = RESULT_MD.read_text() if RESULT_MD.exists() else ""
    a, b = "<!-- tables:start -->", "<!-- tables:end -->"
    block = f"{a}\n{md}{b}"
    if a in txt and b in txt:
        txt = txt[:txt.index(a)] + block + txt[txt.index(b) + len(b):]
    else:
        txt = txt.rstrip() + "\n\n## Result tables\n\n" + block + "\n"
    RESULT_MD.write_text(txt)
    out = {"status": "done (2026-12-06); narrative in results/gain_by_size.md", "written": now(), "frozen_at": fz["written"], "plan_hash": fz["plan_hash"],
           "constants": fz["constants"], "reproduction": rep, "thresholds": th, "reflag": rf, "power": pw}
    RESULT_JSON.write_text(json.dumps(out, indent=1, default=float))
    log("wrote", RESULT_MD, RESULT_JSON)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("freeze")
    f.add_argument("--force", action="store_true")
    sub.add_parser("reproduce")
    n = sub.add_parser("null")
    n.add_argument("--limit-shards", type=int)
    n.add_argument("--shuffles", type=int, help="testing only: override the shuffles per book")
    sub.add_parser("thresholds")
    r = sub.add_parser("reflag")
    r.add_argument("--limit", type=int)
    sub.add_parser("power")
    sub.add_parser("report")
    args = ap.parse_args(argv)
    {"freeze": cmd_freeze, "reproduce": cmd_reproduce, "null": cmd_null, "thresholds": cmd_thresholds, "reflag": cmd_reflag,
     "power": cmd_power, "report": lambda a: cmd_report(a)}[args.cmd](args)


if __name__ == "__main__":
    main()
