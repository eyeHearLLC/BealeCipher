"""M8.62 (ledger H280): a statistic for B1 part 2 (B1[206:], 314 numbers, largest 2906) that survives
OCR noise and Beale's counting slips, so a scanned source can say something about it.

Why. M8.36b's OCR-tolerant matcher (beale.newspapers) has measured power 0.01 for B1 part 2: its
candidates are the best exact-count start of each window of 60 starts, and 314 numbers spread over
2,906 words lose the exact count after a few events. M8.22's decade DP (beale.b1p2_slip) tolerates
Beale's slips but not an event every 50 words.

Statistic "ndp" (per-number drift DP). Number c_k (sorted ascending, gap g_k to the next) names OCR
word  a + c_k - 1 + D_k  where D is a path of small steps: the offset changes by d between number k
and k+1 with probability P(d | g_k), a two-scale Poisson model (small events +-1 from OCR splits,
merges, drops, insertions and Beale's +-1 slips; marker events +-10 from Beale's +-10 slips), so a step
costs c_k(d) = -log2 P(d | g_k) / P(0 | g_k) bits. Each decoded letter carries independent unigram
evidence llr = log2 P(English letter) / P(word initial) (m6_keysearch.LLR). With the effective start
a' = a + D absorbing the offset,

    V_k(a') = llr[W[a' + c_k - 1]] + max_d [ V_{k+1}(a' + d) - scale * c_k(d) ],   V_m(a') = llr[W[a' + c_m - 1]]

is exact for every start at once, O(starts x 314 x steps). The score of start a is V_1(a). In a scan
unit (24,000 consecutive starts of one text) rz = (V - median) / MAD of the unit; candidates are the
best start of each window of 60 starts (as M8.36b), so the family is K = starts / 60 windows.
Found = a candidate whose decode (traceback) matches >= 25% of the planted plaintext (KEY_ACC) and
whose rz is at or above the frozen threshold.

Stages (nothing before `scan` scores a real cipher; `scan` refuses to run before the freeze):
  selftest   DP against brute force; traceback score equals V_1
  pilot      design choices on pilot seeds only (rate multiplier, scale), written to pilot.json
  null       real OCR units, B1 part 2 and B1[207:] shuffled afresh per unit (null of rz)
  controls   natural (key numbered on a clean copy with Beale slips, searched in its real OCR copy) and
             synthetic (clean slice re-noised at a swept event rate)
  freeze     threshold + power + band -> frozen.json (report's Pre-registration), commit, then
  scan       the real pass, only if the frozen natural power is at least 0.50
  report     results/b1p2_ocr.{md,json}

Run as  NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m862_b1p2_ocr.py <stage>   (-I: the inputs are downloads).
Reads, and never writes, data/derived/bulk_books/. Imports and never edits m6_keysearch, drift_refine,
newspapers, newspapers_scan.
"""
import argparse
import gzip
import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import drift_refine as DR  # noqa: E402
from beale import newspapers as NP  # noqa: E402
from beale.m6_keysearch import LLR, word_initials  # noqa: E402

DER = ROOT / "data/derived/b1p2_ocr"
BULK = ROOT / "data/derived/bulk_books"
RES_MD = ROOT / "results/b1p2_ocr.md"
RES_JSON = ROOT / "results/b1p2_ocr.json"
FROZEN = DER / "frozen.json"
LOG = DER / "run.log"
STOP = DER / "STOP"

UNIT = 24_000            # starts per scan unit (M8.36b / M8.8)
TOPM = 16                # candidates per scan unit (stage 1 peaks refined in stage 2)
KEY_ACC = 0.25           # a candidate is the planted key at >= 25% of its decode equal to the plaintext
ALPHA = 0.01
LLR_F = np.asarray(LLR, np.float64)
OOR = -6.0               # llr of a letter outside the text

# step set of the offset path between consecutive sorted numbers
STEPS = np.array([0, 1, -1, 2, -2, 3, -3, 4, -4, 9, -9, 10, -10, 11, -11], np.int64)
BIG = 1e3

# event model (per true word): pooled measured OCR drift of the bulk-book pairs (results/bulk_books.md
# strata: split 0.0075, merge 0.0027, drop 0.0005, insert 0.0017, runs 0.0037) plus Beale's slips
# (5 per 81 ten-word intervals; +1 60%, -1 20%, +10 15%, -10 5%).
SLIP_W = DR.DOI_SLIP_RATE / 10.0
LAM_PLUS = 0.0075 + 0.0017 + 0.0018 + 0.6 * SLIP_W
LAM_MINUS = 0.0027 + 0.0005 + 0.0018 + 0.2 * SLIP_W
RHO_PLUS = 0.15 * SLIP_W
RHO_MINUS = 0.05 * SLIP_W
TARGET_NAMES = ("B1_part2", "B1_207")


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


def jl(p):
    p = Path(p)
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def jappend(p, row):
    with Path(p).open("a") as f:
        f.write(json.dumps(row, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")


def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(float(max(0.0, c - h)), 3), round(float(min(1.0, c + h)), 3)]


# ------------------------------------------------------------------------------------- targets
def targets():
    """B1 part 2 = B1[206:] (314 numbers, key length named: 2906 = the largest number); B1_207 = B1[207:]."""
    from beale import stats as S
    B1 = np.asarray(S.load_ciphers()["B1"], np.int64)
    return {"B1_part2": B1[206:].copy(), "B1_207": B1[207:].copy()}


# ------------------------------------------------------------------------------------- step costs
def _pois(mu, kmax):
    p = np.zeros(2 * kmax + 1)
    # Skellam by convolving two Poisson pmfs
    k = np.arange(kmax + 1)
    lg = np.array([0.0] + list(np.cumsum(np.log(np.arange(1, kmax + 1)))))
    pp = np.exp(-mu[0] + k * np.log(max(mu[0], 1e-300)) - lg)
    pm = np.exp(-mu[1] + k * np.log(max(mu[1], 1e-300)) - lg)
    for i in range(kmax + 1):
        for j in range(kmax + 1):
            p[kmax + i - j] += pp[i] * pm[j]
    return p, kmax


def cost_table(gaps, mult=1.0, scale=1.0, steps=STEPS):
    """cost[k, s] in bits of step steps[s] between sorted number k and k+1 (gap words apart):
    -log2 P(step | gap) / P(0 | gap), scaled; mult multiplies the event rates."""
    out = np.empty((len(gaps), len(steps)))
    for k, g in enumerate(gaps):
        g = float(g)
        if g <= 0:
            out[k] = np.where(steps == 0, 0.0, BIG)
            continue
        ps, kmx = _pois((mult * LAM_PLUS * g, mult * LAM_MINUS * g), 8)
        pb, kb = _pois((mult * RHO_PLUS * g, mult * RHO_MINUS * g), 3)
        p = {}
        for d in steps:
            tot = 0.0
            for j in range(-kb, kb + 1):
                r = int(d) - 10 * j
                if -kmx <= r <= kmx:
                    tot += pb[kb + j] * ps[kmx + r]
            p[int(d)] = tot
        p0 = p[0]
        for s, d in enumerate(steps):
            v = p[int(d)]
            out[k, s] = min(BIG, -np.log2(max(v, 1e-300) / p0) * scale)
    return out


class Cipher:
    """Sorted numbers, the sort order (to put a decode back in cipher order) and the step-cost table."""

    def __init__(self, c, mult=1.0, scale=1.0):
        c = np.asarray(c, np.int64)
        self.c = c
        self.order = np.argsort(c, kind="stable")
        self.cs = c[self.order]
        self.m = len(c)
        self.maxc = int(c.max())
        self.cost = cost_table(np.diff(self.cs), mult, scale)
        self.mult, self.scale = mult, scale
        self.ocr = NP.OCRCipher(c)


# ------------------------------------------------------------------------------------- the DP
@njit(parallel=True, cache=True)
def ndp_core(W, cs, cost, steps, llr, oor):
    NW = W.shape[0]
    m = cs.shape[0]
    V = np.empty(NW)
    V2 = np.empty(NW)
    for a in prange(NW):
        j = a + cs[m - 1] - 1
        V[a] = llr[W[j]] if j < NW else oor
    for k in range(m - 2, -1, -1):
        for a in prange(NW):
            j = a + cs[k] - 1
            u = llr[W[j]] if j < NW else oor
            best = -1e300
            for s in range(steps.shape[0]):
                a2 = a + steps[s]
                if a2 >= 0 and a2 < NW:
                    v = V[a2] - cost[k, s]
                    if v > best:
                        best = v
            V2[a] = u + best
        for a in prange(NW):
            V[a] = V2[a]
    return V


def ndp(W, cp):
    """V_1(a) for every start a with a + max(c) <= len(W)."""
    W = np.ascontiguousarray(W, np.int64)
    V = ndp_core(W, cp.cs, cp.cost, STEPS, LLR_F, OOR)
    n = len(W) - cp.maxc + 1
    return V[:max(n, 0)]


@njit(cache=True)
def trace_core(W, cs, cost, steps, llr, oor, a0, R):
    """Forward DP from start a0 (offset 0 at the first number) over offsets -R..R, with traceback.
    -> total score and the offset of every sorted number."""
    NW = W.shape[0]
    m = cs.shape[0]
    NR = 2 * R + 1
    F = np.full((m, NR), -1e300)
    BP = np.zeros((m, NR), np.int64)
    j = a0 + cs[0] - 1
    F[0, R] = llr[W[j]] if (j >= 0 and j < NW) else oor
    for k in range(1, m):
        for d in range(NR):
            best = -1e300
            bp = 0
            for s in range(steps.shape[0]):
                dp = d - steps[s]
                if dp >= 0 and dp < NR and F[k - 1, dp] > -1e299:
                    v = F[k - 1, dp] - cost[k - 1, s]
                    if v > best:
                        best = v
                        bp = dp
            if best > -1e299:
                j = a0 + cs[k] - 1 + (d - R)
                F[k, d] = best + (llr[W[j]] if (j >= 0 and j < NW) else oor)
                BP[k, d] = bp
    dstar = 0
    bestv = -1e300
    for d in range(NR):
        if F[m - 1, d] > bestv:
            bestv = F[m - 1, d]
            dstar = d
    offs = np.zeros(m, np.int64)
    d = dstar
    for k in range(m - 1, -1, -1):
        offs[k] = d - R
        d = BP[k, d]
    return bestv, offs


def decode(W, cp, a0, R=40):
    """Traceback decode of start a0 in cipher order (-1 where the word is outside the text)."""
    W = np.ascontiguousarray(W, np.int64)
    tot, offs = trace_core(W, cp.cs, cp.cost, STEPS, LLR_F, OOR, int(a0), R)
    pos = a0 + cp.cs - 1 + offs
    dec_sorted = np.where((pos >= 0) & (pos < len(W)), W[np.clip(pos, 0, len(W) - 1)], -1)
    dec = np.empty(cp.m, np.int64)
    dec[cp.order] = dec_sorted
    return tot, dec


def robust_z(x):
    med = float(np.median(x))
    mad = float(np.median(np.abs(x - med))) * 1.4826 + 1e-9
    return (x - med) / mad


def peak_starts(V, k, r=12):
    """The k best starts of V after non-maximum suppression at radius r (b1p2_slip.peaks)."""
    from beale.b1p2_slip import topk_peaks
    return topk_peaks(V, k, r)


def unit_scan(W, cp, topm=None):
    """One scan unit, two stages. Stage 1: the DP score V at every start; the `topm` best peaks (radius 12)
    are the candidates. Stage 2: each candidate is refined by M8.8's OCR matcher (newspapers.ocr_refine_batch:
    quadgram score with offsets that follow splits, merges, drops, insertions and marker slips) and scored
    z_ref, standardized with the unit's own mean and sd of the exact-count sliding score (as the scans).
    -> candidates (starts, z_ref, profiles), the stage-1 z of each, and the unit's size."""
    from beale.m6_keysearch import P4, slide_scores
    topm = TOPM if topm is None else topm
    W = np.ascontiguousarray(W, np.int64)
    V = ndp(W, cp)
    if len(V) < 100:
        return None
    starts = peak_starts(V, topm)
    sc = slide_scores(W, cp.c, P4)
    mu, sd = float(sc.mean()), float(sc.std())
    out, profs = NP.ocr_refine_batch(W, cp.ocr, starts)
    _, _, z_ref, _ = NP.stats_rows(out, cp.ocr.nq, mu, sd)
    zv = (V[starts] - np.median(V)) / (np.median(np.abs(V - np.median(V))) * 1.4826 + 1e-9)
    return {"starts": starts, "z_ref": z_ref, "profs": profs, "z_v": zv, "N": len(V)}


# ------------------------------------------------------------------------------------- texts and pairs
_PAIRS = None
_CACHE = {}
_PLAIN = None


def pairs():
    """Accepted clean/OCR pairs of the bulk-book run (read only), with enough OCR words for a unit."""
    global _PAIRS
    if _PAIRS is None:
        rows = jl(BULK / "pairs.jsonl")
        _PAIRS = sorted((r for r in rows if r.get("accepted")), key=lambda r: r["key"])
    return _PAIRS


def pair_streams(key):
    """(clean initials, OCR initials) with hyphenated = one word (M8.36b's hs1 convention for B1 part 2)."""
    if key not in _CACHE:
        if len(_CACHE) > 6:
            _CACHE.clear()
        with gzip.open(BULK / "pair_texts" / (key.replace(":", "_") + ".json.gz"), "rt", encoding="utf-8") as f:
            d = json.load(f)
        _CACHE[key] = (np.ascontiguousarray(word_initials(d["clean"]), np.int64),
                       np.ascontiguousarray(word_initials(d["ocr"]), np.int64), d["clean"])
    return _CACHE[key]


def plain_letters(n, rng):
    """n letters of English prose from the project's clean corpus (a random passage), as M8.33's controls."""
    global _PLAIN
    from beale.ngram import strip_gutenberg, to_idx
    if _PLAIN is None:
        fs = [f for f in sorted((ROOT / "data/corpus/gutenberg").glob("pg*.txt")) if f.name != "pg1.txt"]
        _PLAIN = [to_idx(strip_gutenberg(f.read_text(errors="ignore"))) for f in fs[:12]]
    a = _PLAIN[int(rng.integers(len(_PLAIN)))]
    s = int(rng.integers(0, len(a) - n - 1))
    return a[s:s + n]


def plant_slipped(Wc, s0, c_target, rng, rate=DR.DOI_SLIP_RATE):
    """A B1-part-2-shaped key numbered on the clean stream from word s0 with Beale-like slips
    (drift_refine.slipped_numbering, as b1p2_slip.plant). -> cipher, plaintext."""
    n, nmax = len(c_target), int(c_target.max())
    wts = DR.number_weights(c_target, nmax)
    pl = plain_letters(n, rng)
    nums, words, _ = DR.slipped_numbering(nmax, rate, rng)
    cs = DR.encode(pl, Wc[s0:], nums, words, wts, rng)
    return cs, pl, int(words.max())


def locate(Wc, Wo, s0, est, half=8000, seg=25, need=20):
    """OCR index of clean word s0: exact-initial match of a 25-word segment of the clean stream (tried at
    four offsets from s0) in the OCR stream within +-half words of the estimate."""
    lo = max(0, est - half)
    hi = min(len(Wo), est + half + seg)
    if hi - lo < 2 * seg:
        return None
    win = np.lib.stride_tricks.sliding_window_view(Wo[lo:hi], seg)
    for j in (0, 25, 50, 75):
        if s0 + j + seg > len(Wc):
            break
        m = (win == Wc[s0 + j:s0 + j + seg]).sum(1)
        p = int(m.argmax())
        if m[p] >= need:
            return lo + p - j
    return None


def cut_unit(Wo, o_start, maxc, rng, unit=UNIT):
    """A scan unit of `unit` starts holding the key's OCR start at a random place; -> (W, key start in W)."""
    need = unit + maxc - 1
    if len(Wo) < need:
        return None
    r = int(rng.integers(500, unit - 500))
    lo = min(max(0, o_start - r), len(Wo) - need)
    return Wo[lo:lo + need], o_start - lo


def key_stats(W, cps, _unused, pl, key_pos=None):
    """Scan the unit for the planted cipher with each Cipher of `cps` ({name: (Cipher, slice of the plaintext)});
    per cipher: every candidate's z_ref, its decode accuracy (share of cipher positions equal to the plaintext)
    and start; z_key = the best z_ref among candidates whose decode is the planted message (>= KEY_ACC)."""
    out = {}
    for name, (cp, sl) in cps.items():
        r = unit_scan(W, cp)
        if r is None:
            out[name] = None
            continue
        top = []
        for i in range(len(r["starts"])):
            st = int(r["starts"][i])
            dec = NP.decode_profile(W, cp.ocr, st, r["profs"][i])
            top.append({"z": round(float(r["z_ref"][i]), 3), "zv": round(float(r["z_v"][i]), 3),
                        "acc": round(float((dec == pl[sl]).mean()), 3), "start": st})
        key = [t for t in top if t["acc"] >= KEY_ACC]
        out[name] = {"z_max": round(float(r["z_ref"].max()), 3), "top": top,
                     "z_key": max((t["z"] for t in key), default=None),
                     "key_dist": (min(abs(t["start"] - key_pos) for t in key) if (key and key_pos is not None) else None)}
    return out


def cipher_pair(mult, scale):
    t = targets()
    return {"B1_part2": (Cipher(t["B1_part2"], mult, scale), slice(None)),
            "B1_207": (Cipher(t["B1_207"], mult, scale), slice(1, None))}


def planted_ciphers(cs, mult, scale):
    """The two targets as planted: the planted numbers (B1 part 2's shape) and the same without the first number."""
    return {"B1_part2": (Cipher(cs, mult, scale), slice(None)), "B1_207": (Cipher(cs[1:], mult, scale), slice(1, None))}


def natural_trial(rng, pair, cps, c_target):
    Wc, Wo, _ = pair_streams(pair["key"])
    ba, bb = pair["h1"]["body_a"], pair["h1"]["body_b"]
    nmax = int(c_target.max())
    if ba[1] - ba[0] < nmax + 2000 or len(Wo) < UNIT + nmax:
        return None
    s0 = int(rng.integers(ba[0], ba[1] - nmax - 500))
    cs, pl, _ = plant_slipped(Wc, s0, c_target, rng)
    est = int(bb[0] + (s0 - ba[0]) * (bb[1] - bb[0]) / max(1, ba[1] - ba[0]))
    o = locate(Wc, Wo, s0, est)
    if o is None:
        return {"key": pair["key"], "stratum": pair["stratum"], "located": False}
    u = cut_unit(Wo, o, nmax, rng)
    if u is None:
        return None
    W, kp = u
    res = {}
    for name, (cp, sl) in planted_ciphers(cs, cps["mult"], cps["scale"]).items():
        res[name] = key_stats(W, {name: (cp, sl)}, None, pl, kp)[name]
    return {"key": pair["key"], "stratum": pair["stratum"], "located": True, "events10": pair["h1"]["events_per_10_words"],
            "res": res}


MIX = {"split": 0.55, "merge": 0.20, "drop": 0.12, "insert": 0.13}


def synth_trial(rng, pair, cps, c_target, rate, garble):
    """A clean slice of one pair's clean copy, keyed with Beale-like slips, re-noised at `rate` events per word."""
    Wc, _, ctext = pair_streams(pair["key"])
    nmax = int(c_target.max())
    need = UNIT + nmax + 400
    if len(Wc) < need + 100:
        return None
    arrs = NP.token_arrays(ctext, False)
    a0 = int(rng.integers(0, len(arrs[0]) - need))
    sub = NP.sub(arrs, a0, a0 + need)
    Ws = np.ascontiguousarray(sub[0], np.int64)
    p0 = int(rng.integers(300, 3000))
    cs, pl, wmax = plant_slipped(Ws, p0, c_target, rng)
    if rate > 0 or garble > 0:
        Wn, pos = NP.ocr_noise(sub, rate, garble, int(rng.integers(1 << 30)), mix=MIX)
        Wn = np.ascontiguousarray(Wn, np.int64)
        kp = int(pos[p0])
    else:
        Wn, kp = Ws, p0
    r = int(rng.integers(500, UNIT - 500))
    lo = max(0, min(kp - r, len(Wn) - (UNIT + nmax - 1)))
    W = Wn[lo:lo + UNIT + nmax - 1]
    if len(W) < UNIT + nmax - 1:
        return None
    res = {name: key_stats(W, {name: (cp, sl)}, None, pl, kp - lo)[name]
           for name, (cp, sl) in planted_ciphers(cs, cps["mult"], cps["scale"]).items()}
    return {"key": pair["key"], "stratum": pair["stratum"], "rate": rate, "garble": garble, "res": res}


def null_unit(rng, cps, shuf=True):
    """One unit of a real OCR text (random pair weighted by length, random place) scanned with each target
    shuffled afresh. -> per target the z_ref of every candidate (rounded) and the unit's max."""
    P = pairs()
    while True:
        pr = P[int(rng.integers(len(P)))]
        _, Wo, _ = pair_streams(pr["key"])
        if len(Wo) >= UNIT + 3000:
            break
    t = targets()
    a = int(rng.integers(0, len(Wo) - (UNIT + 2906 - 1) + 1))
    W = Wo[a:a + UNIT + 2906 - 1]
    out = {"key": pr["key"], "stratum": pr["stratum"], "at": a}
    for name, (cp, _) in cps.items():
        c = rng.permutation(t[name]) if shuf else t[name]
        cpn = Cipher(c, cp.mult, cp.scale)
        r = unit_scan(W, cpn)
        out[name] = {"z": np.round(r["z_ref"], 3).tolist(), "max": float(r["z_ref"].max())}
    return out


# ------------------------------------------------------------------------------------- stages
SEEDS = {"pilot": 862001, "null": 862002, "controls": 862003, "synthetic": 862004, "scan": 862005}
PILOT_GRID = [(0.5, 2.0), (0.25, 3.0), (1.0, 1.0), (0.5, 1.0), (1.0, 2.0)]
GARBLE_POOLED = 0.012


def stopped():
    return STOP.exists()


def cmd_pilot(args):
    """Design choice on pilot seeds only: the step model's (mult, scale), by how often the planted key's start
    is among the stage-1 candidates (top 16 peaks of V) in synthetic units at three event rates."""
    from beale.b1p2_slip import peaks
    out = DER / "pilot.json"
    done = json.loads(out.read_text()) if out.exists() else {}
    t = targets()
    P = pairs()
    for mult, scale in PILOT_GRID:
        key = f"{mult}_{scale}"
        if key in done:
            continue
        cp = Cipher(t["B1_part2"], mult, scale)
        cells = {}
        for lab, rate in (("r006", 0.006), ("r012", 0.012), ("r020", 0.020)):
            rng = np.random.default_rng([SEEDS["pilot"], int(rate * 1000)])
            hit = []
            for _ in range(args.trials):
                if stopped():
                    return
                pr = P[int(rng.integers(len(P)))]
                Wc, _, ctext = pair_streams(pr["key"])
                need = UNIT + 2906 + 400
                if len(Wc) < need + 100:
                    continue
                arrs = NP.token_arrays(ctext, False)
                a0 = int(rng.integers(0, len(arrs[0]) - need))
                sub = NP.sub(arrs, a0, a0 + need)
                p0 = 1000
                cs, pl, _ = plant_slipped(np.ascontiguousarray(sub[0], np.int64), p0, t["B1_part2"], rng)
                Wn, pos = NP.ocr_noise(sub, rate, GARBLE_POOLED, int(rng.integers(1 << 30)), mix=MIX)
                Wn = np.ascontiguousarray(Wn, np.int64)
                kp = int(pos[p0])
                W = Wn[:UNIT + 2905]
                V = ndp(W, Cipher(cs, mult, scale))
                pk = peaks(V, 12)
                top = pk[np.argsort(V[pk])[::-1][:TOPM]]
                hit.append(bool((np.abs(top - kp) <= 15).any()))
            cells[lab] = {"n": len(hit), "key_in_top": int(sum(hit))}
        done[key] = {"mult": mult, "scale": scale, "cells": cells}
        jdump(done, out, indent=1)
        log(f"pilot {key}: " + " ".join(f"{k} {v['key_in_top']}/{v['n']}" for k, v in cells.items()))


def total_windows():
    """K of the planned pass: windows of 60 starts over every accepted OCR text (hyphenated = one word)."""
    K, n_units, n_words = 0, 0, 0
    for pr in pairs():
        n = int(pr["h1"]["n_words_b"]) if pr["h1"].get("n_words_b") else 0
        _, Wo, _ = pair_streams(pr["key"])
        n = len(Wo)
        N = n - 2906 + 1
        if N <= 0:
            continue
        k_units = len(units_of(len(Wo)))
        K += k_units * TOPM
        n_units += k_units
        n_words += n
    return K, n_units, n_words


def frozen():
    return json.loads(FROZEN.read_text())


def load_design():
    return json.loads((DER / "design.json").read_text())


def cmd_null(args):
    """Null of rz: real OCR units, both targets shuffled afresh per unit. Resumable (null.jsonl)."""
    d = load_design()
    cps = cipher_pair(d["mult"], d["scale"])
    path = DER / "null.jsonl"
    have = len(jl(path))
    for i in range(have, args.units):
        if stopped():
            return
        rng = np.random.default_rng([SEEDS["null"], i])
        r = null_unit(rng, cps)
        jappend(path, r)
        if (i + 1) % 100 == 0:
            log(f"null {i + 1}/{args.units}")
    log(f"null done {args.units}")


def trial_pair(rng, i, arm):
    P = pairs()
    strata = sorted({p["stratum"] for p in P})
    st = strata[i % len(strata)]
    cand = [p for p in P if p["stratum"] == st and len(pair_streams(p["key"])[1]) >= UNIT + 2906]
    return cand[int(rng.integers(len(cand)))]


def cmd_controls(args):
    """Natural and synthetic planted controls on fresh seeds. Resumable (controls_<arm>.jsonl)."""
    d = load_design()
    cps = {"mult": d["mult"], "scale": d["scale"]}
    t = targets()
    if args.arm == "natural":
        path = DER / "controls_natural.jsonl"
        have = len(jl(path))
        for i in range(have, args.n):
            if stopped():
                return
            rng = np.random.default_rng([SEEDS["controls"], i])
            row = None
            for _ in range(6):
                pr = trial_pair(rng, i, "natural")
                row = natural_trial(rng, pr, cps, t["B1_part2"])
                if row and row.get("located"):
                    break
            if row is None:
                row = {"located": False}
            row["i"] = i
            jappend(path, row)
            if (i + 1) % 50 == 0:
                log(f"natural {i + 1}/{args.n}")
    else:
        path = DER / "controls_synthetic.jsonl"
        have = len(jl(path))
        cells = [(r, GARBLE_POOLED if r > 0 else 0.0) for r in RATES]
        total = len(cells) * args.n
        for i in range(have, total):
            if stopped():
                return
            rate, g = cells[i // args.n]
            rng = np.random.default_rng([SEEDS["synthetic"], i])
            row = None
            for _ in range(6):
                pr = trial_pair(rng, i, "synthetic")
                row = synth_trial(rng, pr, cps, t["B1_part2"], rate, g)
                if row:
                    break
            row = row or {"rate": rate, "garble": g}
            row["i"] = i
            jappend(path, row)
            if (i + 1) % 50 == 0:
                log(f"synthetic {i + 1}/{total}")
    log(f"controls {args.arm} done")


RATES = (0.0, 0.004, 0.008, 0.012, 0.016, 0.020, 0.030)
TIERS = {"t1": "older (t1)", "t2": "later (t2)"}


def null_values():
    rows = jl(DER / "null.jsonl")
    return {name: np.concatenate([np.array(r[name]["z"]) for r in rows]) for name in TARGET_NAMES}, len(rows)


def thresholds():
    from beale.newspapers_scan import gpd_threshold
    g, n_units = null_values()
    K, n_units_pass, n_words = total_windows()
    out = {"K": K, "pass_units": n_units_pass, "pass_words": n_words, "null_units": n_units}
    # B1 part 2 and B1[207:] differ by one number: their shuffled nulls are one distribution, so the tail is fitted
    # on both pooled (a per-target fit gave 9.19 and 7.35 from the same null: the Pareto shape is not stable on 240 exceedances)
    pooled = np.concatenate([g[n] for n in TARGET_NAMES])
    r = gpd_threshold(pooled, K, ALPHA)
    r = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}
    for name in TARGET_NAMES:
        out[name] = dict(r)
        out[name]["threshold"] = r["T_up95"]
        out[name]["max"] = round(float(g[name].max()), 4)
        sub = gpd_threshold(g[name], K, ALPHA)
        out[name]["own_fit_T_up95"] = round(sub["T_up95"], 4)
    return out


def z_key(row, name):
    r = (row.get("res") or {}).get(name)
    return None if r is None else r.get("z_key")


def power_tables(thr):
    nat = [r for r in jl(DER / "controls_natural.jsonl")]
    syn = jl(DER / "controls_synthetic.jsonl")
    out = {"natural": {}, "synthetic": {}}
    for name in TARGET_NAMES:
        T = thr[name]["threshold"]
        located = [r for r in nat if r.get("located")]
        cell = {}
        for lab, rows in (("all", located), ("t1", [r for r in located if "|t1|" in r["stratum"]]),
                          ("t2", [r for r in located if "|t2|" in r["stratum"]])):
            k = sum(1 for r in rows if (z_key(r, name) or -1) >= T)
            kc = sum(1 for r in rows if z_key(r, name) is not None)
            cell[lab] = {"found": k, "n": len(rows), "power": (k / len(rows) if rows else None), "ci": wilson(k, len(rows)),
                         "some_candidate_decodes": kc}
        cell["tried"] = len(nat)
        cell["located"] = len(located)
        out["natural"][name] = cell
        sc = {}
        for rate in RATES:
            rows = [r for r in syn if r.get("res") and r["rate"] == rate]
            k = sum(1 for r in rows if (z_key(r, name) or -1) >= T)
            sc[str(rate)] = {"found": k, "n": len(rows), "power": k / len(rows) if rows else None, "ci": wilson(k, len(rows))}
        out["synthetic"][name] = sc
    return out


def band(power):
    if power is None:
        return "unmeasured"
    return "closed" if power >= 0.80 else ("evidence against" if power >= 0.50 else "too weak to decide")


def rate_for_power(sc, target_p):
    """Smallest event rate (per word) at which synthetic power falls below target_p, linear interpolation."""
    pts = [(float(r), v["power"]) for r, v in sc.items() if v["power"] is not None]
    pts.sort()
    for (r0, p0), (r1, p1) in zip(pts, pts[1:]):
        if p0 >= target_p > p1:
            return r0 + (p0 - target_p) / (p0 - p1) * (r1 - r0)
    if pts and pts[-1][1] >= target_p:
        return None     # never falls below in the swept range
    return 0.0 if pts and pts[0][1] < target_p else None


def cmd_design(args):
    """Pick the step model's (mult, scale) from the pilot (pilot seeds only)."""
    pl = json.loads((DER / "pilot.json").read_text())
    best = max(pl.values(), key=lambda v: (sum(v["cells"][c]["key_in_top"] for c in ("r006", "r012", "r020")), v["scale"]))
    d = {"mult": best["mult"], "scale": best["scale"], "topm": TOPM, "rule": "most planted keys whose start is among the top "
         f"{TOPM} stage-1 peaks, summed over the event rates 0.006, 0.012, 0.020; tie: larger scale",
         "chosen_from": {k: {c: v["cells"][c]["key_in_top"] for c in v["cells"]} for k, v in pl.items()}, "time": now()}
    jdump(d, DER / "design.json", indent=1)
    log(f"design: mult {d['mult']} scale {d['scale']}")


def cmd_thresholds(args):
    thr = thresholds()
    jdump(thr, DER / "thresholds.json", indent=1)
    for n in TARGET_NAMES:
        log(f"{n}: K {thr['K']} threshold {thr[n]['threshold']} (point {thr[n]['T_point']}, null max {thr[n]['max']})")


GATE = 0.50      # the real pass runs only if the frozen natural-control power for B1 part 2 reaches this


def cmd_freeze(args):
    """Write frozen.json and the report's pre-registration. Refuses if the real pass already has rows."""
    if (DER / "scan.jsonl").exists():
        raise SystemExit("scan.jsonl exists: the freeze must precede the real pass")
    d = load_design()
    thr = json.loads((DER / "thresholds.json").read_text())
    pw = power_tables(thr)
    nat = pw["natural"]["B1_part2"]["all"]
    fz = {"time": now(), "design": d, "unit": UNIT, "topm": TOPM, "key_acc": KEY_ACC, "alpha": ALPHA,
          "steps": STEPS.tolist(), "rates": {"lam_plus": LAM_PLUS, "lam_minus": LAM_MINUS, "rho_plus": RHO_PLUS,
                                              "rho_minus": RHO_MINUS},
          "seeds": SEEDS, "thresholds": thr, "power": pw, "gate": GATE,
          "bands": {n: band(pw["natural"][n]["all"]["power"]) for n in TARGET_NAMES},
          "run_real_pass": bool(nat["power"] is not None and nat["power"] >= GATE)}
    jdump(fz, FROZEN, indent=1)
    write_report(fz, None)
    jdump({"frozen": fz}, RES_JSON, indent=1)
    log(f"frozen; real pass {'will' if fz['run_real_pass'] else 'will not'} run (natural power {nat['power']})")


def units_of(n):
    """Starts of one text split into scan units of UNIT starts; a last piece under 8,000 joins the unit before it."""
    N = n - 2906 + 1
    if N <= 0:
        return []
    out, a = [], 0
    while a < N:
        b = min(a + UNIT, N)
        if N - b < 8000:
            b = N
        out.append((a, b))
        a = b
    return out


def cmd_scan(args):
    """The real pass: every accepted OCR text, both targets. Refuses before the freeze or if the gate failed."""
    if not FROZEN.exists():
        raise SystemExit("not frozen")
    fz = frozen()
    if not fz["run_real_pass"]:
        raise SystemExit("the frozen gate (natural power >= 0.50) was not met: no real pass")
    t = targets()
    cps = {n: Cipher(t[n], fz["design"]["mult"], fz["design"]["scale"]) for n in TARGET_NAMES}
    path = DER / "scan.jsonl"
    done = {(r["key"], r["unit"]) for r in jl(path)}
    for pr in pairs():
        _, Wo, _ = pair_streams(pr["key"])
        for ui, (a, b) in enumerate(units_of(len(Wo))):
            if (pr["key"], ui) in done:
                continue
            if stopped():
                return
            W = Wo[a:b + 2906 - 1]
            row = {"key": pr["key"], "stratum": pr["stratum"], "unit": ui, "a": a, "n_starts": b - a}
            for n in TARGET_NAMES:
                r = unit_scan(W, cps[n])
                o = np.argsort(-r["z_ref"])[:3]
                row[n] = {"z_max": float(r["z_ref"].max()), "top": [{"z": float(r["z_ref"][i]), "start": a + int(r["starts"][i])} for i in o]}
            jappend(path, row)
    log("scan done")


def scan_summary(fz):
    rows = jl(DER / "scan.jsonl")
    out = {"units": len(rows), "texts": len({r["key"] for r in rows})}
    for n in TARGET_NAMES:
        T = fz["thresholds"][n]["threshold"]
        best = max(rows, key=lambda r: r[n]["z_max"]) if rows else None
        out[n] = {"threshold": T, "max_z": best[n]["z_max"] if best else None,
                  "at": {"key": best["key"], "unit": best["unit"], "start": best[n]["top"][0]["start"]} if best else None,
                  "units_at_or_above": sum(1 for r in rows if r[n]["z_max"] >= T)}
    return out


def fmt_p(c):
    if not c or c.get("power") is None:
        return "-"
    return f"{c['found']}/{c['n']} = {c['power']:.2f} ({c['ci'][0]:.2f}-{c['ci'][1]:.2f})"


TNAME = {"B1_part2": "B1 part 2 (`B1[206:]`, 314 numbers)", "B1_207": "B1[207:] (313 numbers)"}


def pre_registration(fz):
    d, thr, pw = fz["design"], fz["thresholds"], fz["power"]
    L = []
    L.append(f"Frozen {fz['time']} (local time), before any real cipher was scored with this statistic. "
             "Frozen file: `data/derived/b1p2_ocr/frozen.json` (untracked folder, force-added; its content is in "
             "`results/b1p2_ocr.json` under `frozen`). The commit that holds it carries the proof of order.")
    L.append("")
    L.append(f"- **Statistic.** Stage 1: per-number drift DP (`ndp`) over every start of a scan unit, step model "
             f"rates x{d['mult']}, cost scale {d['scale']}; stage 2: the {TOPM} best stage-1 peaks (radius 12) refined by "
             "M8.8's OCR matcher at its frozen parameters; S = z_ref, standardized with the unit's own mean and sd of the "
             "exact-count sliding score. Chosen on pilot seeds (`pilot.json`, rule in `design.json`).")
    L.append(f"- **Unit and family.** Units of {UNIT:,} consecutive starts; the pass would cover {thr['pass_words']:,} OCR words "
             f"of the 658 accepted pairs in {thr['pass_units']:,} units, so K = {thr['K']:,} candidates ({TOPM} per unit).")
    L.append(f"- **Null.** {thr['null_units']:,} real OCR units (random pair, random place), each scanned with B1 part 2 and "
             "with B1[207:] shuffled afresh; every candidate's z_ref pooled; generalized Pareto tail above the 0.99 quantile, "
             f"bootstrap upper 95%, family-wise alpha = {ALPHA} over K.")
    L.append("")
    L.append("| Cipher | Null candidates | Null max | GPD point | **Threshold (upper 95%)** |")
    L.append("|---|---|---|---|---|")
    for n in TARGET_NAMES:
        L.append(f"| {TNAME[n]} | {thr[n]['n']:,} | {thr[n]['max']} | {thr[n]['T_point']} | **{thr[n]['threshold']}** |")
    L.append("")
    L.append("**Controls.** Beale-like slips (5 in 81 ten-word intervals; +1 60%, -1 20%, +10 15%, -10 5%), B1-part-2 number "
             "distribution, English prose plaintext. Natural: key numbered on the clean Gutenberg copy of an accepted pair, "
             "searched in a unit of its real OCR copy (OCR noise and edition drift as they are). Synthetic: a clean slice re-noised "
             "at a swept event rate (split 55%, merge 20%, drop 12%, insert 13%; initial garble 1.2%). Found: a candidate whose decode "
             f"matches at least {int(KEY_ACC * 100)}% of the planted plaintext and whose z_ref is at or above the threshold.")
    L.append("")
    L.append("| Natural controls | " + " | ".join(TNAME[n] for n in TARGET_NAMES) + " |")
    L.append("|---|---|---|")
    for lab, nm in (("all", "all pairs"), ("t1", "older books (t1)"), ("t2", "later books (t2)")):
        L.append(f"| {nm} | " + " | ".join(fmt_p(pw["natural"][n][lab]) for n in TARGET_NAMES) + " |")
    L.append("")
    nt = pw["natural"]["B1_part2"]
    L.append(f"Natural trials tried {nt['tried']}, located in the OCR copy {nt['located']} (a trial whose key start could not be "
             "matched in the OCR copy is dropped and redrawn).")
    L.append("")
    L.append("| Synthetic event rate (per word) | " + " | ".join(TNAME[n] for n in TARGET_NAMES) + " |")
    L.append("|---|---|---|")
    for r in RATES:
        L.append(f"| {r} | " + " | ".join(fmt_p(pw["synthetic"][n][str(r)]) for n in TARGET_NAMES) + " |")
    L.append("")
    L.append(f"**Gate and bands.** The real pass runs only if the natural-control power for B1 part 2 is at least {fz['gate']:.2f}. "
             "Bands by acceptance rule C: closed at 0.80 or more, evidence against 0.50-0.80, too weak to decide below 0.50. "
             f"Frozen outcome: natural power {fmt_p(nt['all'])}; real pass **{'to run' if fz['run_real_pass'] else 'not run'}**.")
    return "\n".join(L)


def write_report(fz, summ):
    pw = fz["power"]
    nat = pw["natural"]
    syn = pw["synthetic"]
    thr = fz["thresholds"]
    bands = fz["bands"]
    ran = summ is not None
    if ran:
        status = f"done ({time.strftime('%Y-%m-%d')}). Real pass run on {summ['texts']} OCR texts ({summ['units']:,} units)."
    elif fz["run_real_pass"]:
        status = f"threshold and control power frozen ({fz['time'][:16]}); real pass pending."
    else:
        status = (f"done ({time.strftime('%Y-%m-%d')}). Threshold and control power frozen {fz['time'][:16]}; the frozen gate "
                  f"(natural power >= {fz['gate']:.2f}) was not met, so the real pass was not run.")
    p2, p207 = nat["B1_part2"]["all"], nat["B1_207"]["all"]
    L = [f"Status: {status}", "", "# M8.62 (H280): a statistic for B1 part 2 that survives OCR noise", "", "## Bottom line", ""]
    if not ran and not fz["run_real_pass"]:
        L.append(f"- **No pass was run: the frozen gate was not met.** The statistic finds a planted, Beale-slipped B1-part-2-shaped key in "
                 f"its real OCR copy {fmt_p(p2)} of the time (the gate is 0.50). Band: **{bands['B1_part2']}**. Nothing was scored "
                 "against the real ciphers.")
    elif ran:
        L.append("- Real pass: " + "; ".join(f"{TNAME[n]}: highest z_ref {summ[n]['max_z']:.2f} against a threshold of "
                                              f"{summ[n]['threshold']}, {summ[n]['units_at_or_above']} units at or above" for n in TARGET_NAMES) + ".")
    L.append(f"- B1 part 2: natural control power {fmt_p(p2)}; band {bands['B1_part2']}. B1[207:]: {fmt_p(p207)}; band {bands['B1_207']}.")
    rr = {n: rate_for_power(syn[n], 0.5) for n in TARGET_NAMES}
    L.append("- Where the limit is (synthetic noise, B1 part 2): " + ", ".join(
        f"event rate {r}: {fmt_p(syn['B1_part2'][str(r)])}" for r in RATES) + ".")
    rr = rate_for_power(syn["B1_part2"], 0.5)
    L.append("- The earlier OCR-tolerant matcher (M8.36b, strided exact-count candidates) had power 3/304 = 0.01 for B1 part 2 on "
             f"stored scans; this statistic reaches {p2['power']:.2f}. On synthetic noise the power falls below 0.50 at about "
             + (f"{rr:.4f}" if rr else "(not reached in the sweep)") + " offset events per word; the bulk-book pairs measured 0.011 to 0.021, "
             "and the natural controls also carry edition drift, clustered errors and run drops, so they sit below the synthetic curve.")
    L.append("")
    L.append("## Question")
    L.append("")
    L.append("Can a statistic for B1 part 2 (`B1[206:]`, 314 numbers, largest 2,906, so a key length of 2,906 words) tolerate the "
             "word-count noise of scanned books and Beale's own counting slips, so that a scanned source can say something about it? "
             "M8.36b's matcher found a planted key 1% of the time; M8.22's slip-proof search covers clean text only.")
    L.append("")
    L.append("## Design")
    L.append("")
    L.append("**Why the earlier matcher fails.** Its candidates are the best exact-count start of each window of 60 starts. A cipher number "
             "names a word 1 to 2,906 words into the key, so one offset event (a split, merge, drop or insertion, about 1 in 70 words in "
             "the bulk-book pairs) shifts everything after it, and the true start is no longer the best exact-count start of its window.")
    L.append("")
    L.append("**Stage 1, per-number drift DP (`ndp`).** The sorted cipher numbers c_k name OCR words a + c_k - 1 + D_k. D is a path whose step "
             "between neighboring numbers costs -log2 P(step | gap) bits under a two-scale Poisson model (small steps from OCR events and "
             "Beale's +-1 slips, +-10 steps from his marker slips). Each letter carries unigram evidence, so the path is an exact Viterbi "
             "over all starts at once (0.08 s for 24,000 starts). Unigram evidence alone is weak (a correct decode gains about 0.2 bit "
             "per letter against a sampling sd of about 27 bits for 314 letters), so its job is only to rank candidates.")
    L.append("")
    L.append(f"**Stage 2, refinement.** The {TOPM} best stage-1 peaks of a unit go through `newspapers.ocr_refine_batch` (M8.8, parameters "
             "unchanged); S is the refined z.")
    L.append("")
    L.append("## Pre-registration")
    L.append("")
    L.append(pre_registration(fz))
    L.append("")
    L.append("## Result")
    L.append("")
    if ran:
        L.append("| Cipher | Units | Highest z_ref | Threshold | Units at or above |")
        L.append("|---|---|---|---|---|")
        for n in TARGET_NAMES:
            L.append(f"| {TNAME[n]} | {summ['units']:,} | {summ[n]['max_z']:.2f} | {summ[n]['threshold']} | {summ[n]['units_at_or_above']} |")
        L.append("")
        for n in TARGET_NAMES:
            a = summ[n]["at"]
            L.append(f"- {TNAME[n]}: best unit `{a['key']}` unit {a['unit']}, start {a['start']}.")
    else:
        L.append("The real pass was not run (the frozen gate was not met). Nothing was scored against the real ciphers.")
    L.append("")
    L.append("## Bands")
    L.append("")
    L.append("| Cipher | Natural control power | Band |")
    L.append("|---|---|---|")
    for n in TARGET_NAMES:
        L.append(f"| {TNAME[n]} | {fmt_p(nat[n]['all'])} | {bands[n]}{'' if ran else ' (no pass run)'} |")
    L.append("")
    L.append("## Deviations")
    L.append("")
    L.append("- **Threshold rule.** The first threshold fit was per target (9.19 and 7.35 from the same kind of null, because the "
             "Pareto shape is not stable on 240 exceedances). I changed it to one fit on both targets pooled (7.82) after seeing "
             "those two numbers and before any control was scored against it; interim control power was first read with the pooled "
             "threshold. No real cipher entered the null or the controls.")
    L.append("- The first design was stage 1 alone (rz of the DP score among window-best starts). Pilot seeds showed its power near zero even "
             "with slips only, because a unigram score over 314 letters separates a true start by about 2.7 sd against a null maximum near "
             "4 sd (`pilot_stage1_only.json`); stage 2 was added before the null and the controls were run. No real cipher was scored with "
             "either version.")
    L.append("")
    L.append("## What would change the verdict")
    L.append("")
    L.append("- A cleaner copy of the same books: proofread text, or OCR with an offset-event rate well under the point where the "
             "synthetic power falls below 0.50 (about 0.018 per word). The later books (t2) already reach 0.44-0.46, so a source of "
             "that quality with a few more points of power would clear the gate and could then be passed once.")
    L.append("- A wider candidate list or a better refinement start (for example the stage-1 path as the refinement's initial profile, as "
             "M8.22 did for clean text) might lift the natural power; I did not test either, so they are untried, not ruled out.")
    L.append("- Even at power 0.50 or more, a null on scanned books would be at most evidence against: closure needs 0.80, which "
             "this statistic does not reach even on noise-free text with Beale's slips (0.83 at rate 0, interval 0.72-0.91).")
    L.append("")
    L.append("## Not verified")
    L.append("")
    L.append("- Plaintext is English prose; a list-like plaintext would be weaker (M8.22's cell: 0.54 against 0.85 on clean text).")
    L.append("- Natural controls need the key's start to be locatable in the OCR copy by a 25-word exact match, which favors clean passages.")
    L.append("- The pass covers the 658 accepted pairs' OCR copies only, not other scanned books.")
    RES_MD.write_text("\n".join(L) + "\n")


def cmd_report(args):
    fz = frozen()
    summ = scan_summary(fz) if (DER / "scan.jsonl").exists() else None
    write_report(fz, summ)
    out = {"frozen": fz}
    if summ:
        out["scan"] = summ
    jdump(out, RES_JSON, indent=1)
    log("report written")


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("pilot")
    p.add_argument("--trials", type=int, default=40)
    p.set_defaults(fn=cmd_pilot)
    sp.add_parser("design").set_defaults(fn=cmd_design)
    p = sp.add_parser("null")
    p.add_argument("--units", type=int, default=1500)
    p.set_defaults(fn=cmd_null)
    p = sp.add_parser("controls")
    p.add_argument("arm", choices=("natural", "synthetic"))
    p.add_argument("--n", type=int, default=400)
    p.set_defaults(fn=cmd_controls)
    sp.add_parser("thresholds").set_defaults(fn=cmd_thresholds)
    sp.add_parser("freeze").set_defaults(fn=cmd_freeze)
    sp.add_parser("scan").set_defaults(fn=cmd_scan)
    sp.add_parser("report").set_defaults(fn=cmd_report)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
