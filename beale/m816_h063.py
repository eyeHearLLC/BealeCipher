"""M8.16 / H063: some numbers are nulls or word separators (the inverted hypothesis that broke the Copiale
cipher).

Candidate sets S (defined by value, so an order-shuffled cipher has the same sets):
  top-k     the k most frequent numbers of the cipher, k = 1..12
  hundreds  [100h, 100h + 99], h = 0..12, and everything above 1312
  teens     every number >= 100 whose last two digits are 10..19 (B3's and B1 part 2's crowding)
  m10, ldD  multiples of 10; last digit D (D = 0..9)
  letters   numbers whose DoI word (Beale numbering) starts with a rare letter: each of j, k, v, q, y, x, u,
            n, g, e; and the groups {j,k,v,q,y,x} and {j,k,v,q,y,x,u,n,g}
  singles   (part B only) each number used >= 4 times, on its own
  greedy    (part B only) a local search over the numbers used >= 3 times (add or remove one number per
            move, best improvement, <= 40 moves), started from the empty set and from each top-k set
            (k = 3..15), maximizing the part-B statistic
A set is kept when it covers 2-50% of the cipher.

Part A (on the DoI): remove S, decode the rest on the DoI (Beale's numbering and the plain count) and score
the mean quadgram. Removing a separator set and removing a null set are the same operation. Family: all
sets x 2 numberings; T = max z; null = order shuffles (1000); threshold = 99th percentile of T.
Control A: held-out English words, letters B2-like through the DoI; (i) the word spaces written as numbers
drawn from a planted set, or (ii) nulls from a planted set inserted at random (rate 10-30%); the planted
set is a random member of one of the families above (top-k: k random DoI numbers that then become the
commonest; hundreds; teens; m10 / last digit; rare letters).

Part B (key-free; any key): if S marks word boundaries, the runs between successive members of S are word
lengths. Statistic: log-likelihood ratio of the run lengths under the English word-length distribution
(held-out prose; length 0, two separators in a row, gets 0.5%) against the geometric run lengths of the
same separator rate placed at random. Family: structured sets + singles + greedy; T = max z; null = 1000
shuffles (the greedy set is re-grown on each). Control B: held-out English with its spaces written as
separator numbers, letters encoded with a generic key (a B2-like table on a window of period-prose word
initials, at the target's distinct ratio); separators drawn from (a) a planted structured set, (b) an
arbitrary set of 5-20 numbers.

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h063 run
"""
import sys
import time
from collections import Counter

import numpy as np
from numba import njit

from beale import m816_common as K
from beale import m3_models as M

TGTS = ["B1", "B1p2", "B3"]
RARE1 = list("jkvqyxunge")
RARE_GROUPS = {"rare6": set("jkvqyx"), "rare9": set("jkvqyxung")}
N_NULL, N_CTRL = (20, 6) if K.SMOKE else (1000, 60)
EPS0 = 0.005
GREEDY_MAX = 40
SD_FLOOR_B = 1.0   # nats: part-B statistics of rare numbers are discrete


# ============================================================================ candidate sets
def structured_sets(c):
    c = np.asarray(c)
    vals = np.unique(c)
    cnt = Counter(c.tolist())
    order = sorted(cnt, key=lambda v: (-cnt[v], v))
    L = K.LET["beale"]
    S = {}
    for k in range(1, 13):
        S[f"top{k}"] = set(order[:k])
    for h in range(13):
        S[f"h{h}"] = {v for v in vals if 100 * h <= v <= 100 * h + 99}
    S["above1312"] = {v for v in vals if v > 1312}
    S["teens"] = {v for v in vals if v >= 100 and 10 <= v % 100 <= 19}
    S["m10"] = {v for v in vals if v % 10 == 0}
    for d in range(10):
        S[f"ld{d}"] = {v for v in vals if v % 10 == d}
    for ch in RARE1:
        S[f"L{ch}"] = {v for v in vals if v <= 4096 and L[v] == ord(ch) - 97}
    for g, chs in RARE_GROUPS.items():
        S[g] = {v for v in vals if v <= 4096 and L[v] >= 0 and chr(97 + L[v]) in chs}
    n = len(c)
    keep = {}
    for k, s in S.items():
        f = np.isin(c, list(s)).mean() if s else 0.0
        if 0.02 <= f <= 0.5:
            keep[k] = s
    return keep


def singles(c):
    cnt = Counter(np.asarray(c).tolist())
    return {f"n{v}": {v} for v, k in sorted(cnt.items()) if k >= 4}


# ============================================================================ part A
def partA_vec(c, names, sets):
    c = np.asarray(c)
    out = np.full(len(names), np.nan)
    for i, (nm, nb) in enumerate(names):
        rest = c[~np.isin(c, list(sets[nm]))]
        out[i] = K.quad(K.decode(rest, nb))
    return out


# ============================================================================ part B
def english_wordlen():
    lens = Counter()
    for w in K.heldout_words():
        lens.update(len(x) for x in w[:200_000])
    m = max(lens)
    p = np.array([lens.get(L, 0) for L in range(m + 1)], float) + 0.5
    p[0] = 0.0
    p = p / p.sum() * (1 - EPS0)
    p[0] = EPS0
    return np.log(p)


LOGW = english_wordlen()


@njit(cache=True)
def llr_runs(mask, logw):
    """mask[i] = 1 if position i is a separator. Runs between separators (and before the first / after
    the last) are word lengths. LLR vs geometric runs at the same separator rate."""
    n = len(mask)
    k = 0
    for i in range(n):
        k += mask[i]
    if k < 3 or k > n // 2:
        return -1e9
    r = k / n
    lq = np.log(1 - r)
    lr = np.log(r)
    s = 0.0
    run = 0
    first = True
    for i in range(n):
        if mask[i] == 1:
            if not first:   # interior runs only (the edges are cut words)
                L = run if run < len(logw) else len(logw) - 1
                s += logw[L] - (L * lq + lr)
            first = False
            run = 0
        else:
            run += 1
    return s


@njit(cache=True)
def _toggle(c, mask, v, val):
    for i in range(len(c)):
        if c[i] == v:
            mask[i] = val


@njit(cache=True)
def local_search(c, vals, starts_k, logw, maxmoves):
    """Best-improvement add / remove moves over the candidate numbers `vals` (sorted by frequency, most
    frequent first), started from the empty set and from each top-k prefix in starts_k. Returns the best
    LLR reached (the 'greedy' statistic)."""
    n = len(c)
    best_all = -1e9
    for s in range(len(starts_k) + 1):
        k0 = 0 if s == 0 else starts_k[s - 1]
        mask = np.zeros(n, np.int64)
        inset = np.zeros(len(vals), np.int64)
        for j in range(min(k0, len(vals))):
            inset[j] = 1
            _toggle(c, mask, vals[j], 1)
        cur = llr_runs(mask, logw)
        for mv in range(maxmoves):
            best, bj = cur, -1
            for j in range(len(vals)):
                nv = 1 - inset[j]
                _toggle(c, mask, vals[j], nv)
                sc = llr_runs(mask, logw)
                _toggle(c, mask, vals[j], 1 - nv)
                if sc > best:
                    best, bj = sc, j
            if bj < 0:
                break
            inset[bj] = 1 - inset[bj]
            _toggle(c, mask, vals[bj], inset[bj])
            cur = best
        if cur > best_all:
            best_all = cur
    return best_all


STARTS_K = np.arange(3, 16, dtype=np.int64)


def partB_vec(c, names, sets):
    c = np.asarray(c, np.int64)
    out = np.full(len(names), np.nan)
    for i, nm in enumerate(names):
        if nm == "greedy":
            cnt = Counter(c.tolist())
            vals = np.array([v for v, k in sorted(cnt.items(), key=lambda t: (-t[1], t[0])) if k >= 3], np.int64)
            out[i] = local_search(c, vals, STARTS_K, LOGW, GREEDY_MAX)
        else:
            out[i] = llr_runs(np.isin(c, list(sets[nm])).astype(np.int64), LOGW)
    return out


# ============================================================================ controls
def words_tokens(rng, n, sep_draw, letter_enc):
    """English words -> number tokens: letters via letter_enc, a separator token between words."""
    ws = K.english_words(rng, n)
    toks, kinds = [], []
    letters = []
    for w in ws:
        letters.append(np.frombuffer(w.encode(), np.uint8).astype(np.int64) - 97)
    allL = np.concatenate(letters)
    enc = letter_enc(allL)
    p = 0
    for w in letters:
        toks.extend(enc[p:p + len(w)].tolist())
        kinds.extend([0] * len(w))
        p += len(w)
        toks.append(sep_draw())
        kinds.append(1)
        if len(toks) >= n:
            break
    return np.array(toks[:n], np.int64)


def plant_set(kind, rng, lo=1, hi=1312, k=None):
    L = K.LET["beale"]
    if kind == "topk":
        k = k or int(rng.integers(3, 13))
        return set(rng.choice(np.arange(lo, hi + 1), k, replace=False).tolist()), f"top{k} (random numbers)"
    if kind == "hundred":
        h = int(rng.integers(lo // 100, min(12, hi // 100) + 1))
        return set(range(max(lo, 100 * h), min(hi, 100 * h + 99) + 1)), f"h{h}"
    if kind == "teens":
        return {v for v in range(max(100, lo), hi + 1) if 10 <= v % 100 <= 19}, "teens"
    if kind == "lastdigit":
        d = int(rng.integers(10))
        return {v for v in range(lo, hi + 1) if v % 10 == d}, f"ld{d}"
    if kind == "rare":
        g = rng.choice(["Lj", "Lk", "Lv", "Lu", "Ln", "Lg", "rare6", "rare9"])
        chs = set(g[1:]) if g.startswith("L") else RARE_GROUPS[g]
        return {v for v in range(lo, min(hi, 1312) + 1) if L[v] >= 0 and chr(97 + L[v]) in chs}, g
    if kind == "arbitrary":
        k = int(rng.integers(5, 21))
        return set(rng.choice(np.arange(lo, hi + 1), k, replace=False).tolist()), f"arbitrary {k}"
    raise ValueError(kind)


PLANT_KINDS_A = ["topk", "hundred", "teens", "lastdigit", "rare"]


def control_A(n, rng, i):
    kind = PLANT_KINDS_A[i % len(PLANT_KINDS_A)]
    S, desc = plant_set(kind, rng)
    Sl = np.array(sorted(S))
    mode = "separator" if (i // len(PLANT_KINDS_A)) % 2 == 0 else "null"
    if mode == "separator":
        c = words_tokens(rng, n, lambda: int(rng.choice(Sl)), lambda a: K.b2like(a, rng))
    else:
        rate = rng.uniform(0.1, 0.3)
        let = K.b2like(K.english(rng, n), rng)
        out = []
        j = 0
        while len(out) < n:
            if rng.random() < rate:
                out.append(int(rng.choice(Sl)))
            else:
                out.append(int(let[j]))
                j += 1
        c = np.array(out, np.int64)
    return c, f"{mode}: {desc}"


def generic_encoder(rng, Lkey):
    s = int(rng.integers(0, len(M.INIT) - Lkey))
    key = M.INIT[s:s + Lkey]
    pos = [np.nonzero(key == ch)[0] + 1 for ch in range(26)]
    big = int(np.argmax([len(p) for p in pos]))

    def enc(a):
        out = np.empty(len(a), np.int64)
        for i, ch in enumerate(a):
            P = pos[ch] if len(pos[ch]) else pos[big]
            w = np.exp(-0.17 * np.arange(len(P)))
            out[i] = P[rng.choice(len(P), p=w / w.sum())]
        return out
    return enc


PLANT_KINDS_B = ["topk", "hundred", "teens", "lastdigit", "arbitrary", "arbitrary"]


def control_B(n, rng, i, Lkey):
    kind = PLANT_KINDS_B[i % len(PLANT_KINDS_B)]
    S, desc = plant_set(kind, rng, 1, Lkey)
    Sl = np.array(sorted(S))
    enc = generic_encoder(rng, Lkey)
    return words_tokens(rng, n, lambda: int(rng.choice(Sl)), enc), desc


def tune_key(n, target_ratio, rng):
    lo, hi = 50, 6000
    for _ in range(12):
        mid = (lo + hi) // 2
        r = np.mean([len(set(control_B(n, rng, 4, mid)[0].tolist())) / n for _ in range(3)])
        lo, hi = (mid, hi) if r < target_ratio else (lo, mid)
    return (lo + hi) // 2


# ============================================================================ driver
def run():
    res = K.load("h063") or {"row": "H063", "targets": {}}
    for tgt in TGTS:
        if tgt in res["targets"] and "T_A" in res["targets"][tgt]:
            continue
        c = K.TARGETS[tgt]
        n = len(c)
        sets = structured_sets(c)
        namesA = [(nm, nb) for nm in sets for nb in K.NUMBERINGS]
        setsB = {**sets, **singles(c)}
        namesB = list(setsB) + ["greedy"]
        rng = np.random.default_rng(K.seed_of("h063", tgt))
        t0 = time.time()
        XA, XB = [], []
        for s in range(N_NULL):
            sh = rng.permutation(c)
            XA.append(partA_vec(sh, namesA, sets))
            XB.append(partB_vec(sh, namesB, setsB))
            if (s + 1) % 200 == 0:
                print(f"[h063 null] {tgt} {s + 1} ({time.time() - t0:.0f}s)", flush=True)
        XA, XB = np.array(XA), np.array(XB)
        np.savez(K.OUT / f"h063_null_{tgt}.npz", XA=XA, XB=XB)
        TnA, muA, sdA = K.family_null(XA, K.seed_of("h063a", tgt), floor=1e-3)
        TnB, muB, sdB = K.family_null(XB, K.seed_of("h063b", tgt), floor=SD_FLOOR_B)
        thrA, thrB = K.threshold(TnA), K.threshold(TnB)
        # controls A: the control's own sets are recomputed (top-k depends on the cipher)
        crng = np.random.default_rng(K.seed_of("h063cA", tgt))
        TA, descA = [], []
        for i in range(N_CTRL):
            cc, d = control_A(n, crng, i)
            sc = structured_sets(cc)
            v = np.array([K.quad(K.decode(cc[~np.isin(cc, list(sc[nm]))], nb)) if nm in sc else np.nan
                          for nm, nb in namesA])
            z = (v - muA) / sdA
            TA.append(float(np.nanmax(z)))
            descA.append(d)
        TA = np.array(TA)
        # controls B: generic key tuned to the target's distinct ratio
        Lkey = tune_key(n, K.S.distinct_ratio(c.tolist()), np.random.default_rng(1))
        crng = np.random.default_rng(K.seed_of("h063cB", tgt))
        TB, descB, TBs = [], [], []
        for i in range(N_CTRL):
            cc, d = control_B(n, crng, i, Lkey)
            sc = structured_sets(cc)
            scB = {**sc, **singles(cc)}
            v = np.full(len(namesB), np.nan)
            for j, nm in enumerate(namesB):
                if nm == "greedy":
                    v[j] = partB_vec(cc, ["greedy"], {})[0]
                elif nm in scB:
                    v[j] = llr_runs(np.isin(cc, list(scB[nm])).astype(np.int64), LOGW)
            z = (v - muB) / sdB
            TB.append(float(np.nanmax(z)))
            descB.append(d)
        TB = np.array(TB)
        arb = np.array(["arbitrary" in d for d in descB])
        res["targets"][tgt] = {
            "n": n, "prereg_written": K.now(), "n_null": N_NULL, "n_ctrl": N_CTRL,
            "partA": {"n_sets": len(sets), "n_variants": len(namesA), "T99": thrA, "T95": float(np.quantile(TnA, .95)),
                      "power": float((TA >= thrA).mean()), "band": K.band(float((TA >= thrA).mean())),
                      "power_separator": float((TA[[d.startswith("separator") for d in descA]] >= thrA).mean()),
                      "power_null": float((TA[[d.startswith("null") for d in descA]] >= thrA).mean()),
                      "sets": {k: len(v) for k, v in sets.items()}},
            "partB": {"n_variants": len(namesB), "T99": thrB, "T95": float(np.quantile(TnB, .95)),
                      "power": float((TB >= thrB).mean()), "band": K.band(float((TB >= thrB).mean())),
                      "power_structured": float((TB[~arb] >= thrB).mean()),
                      "power_arbitrary": float((TB[arb] >= thrB).mean()), "generic_key_length": int(Lkey)},
        }
        K.save("h063", res)
        print(tgt, "A thr", round(thrA, 2), "power", res["targets"][tgt]["partA"]["power"],
              "| B thr", round(thrB, 2), "power", res["targets"][tgt]["partB"]["power"],
              res["targets"][tgt]["partB"]["power_structured"], res["targets"][tgt]["partB"]["power_arbitrary"], flush=True)
        # ---- real cipher, scored after the thresholds above were saved
        xa = partA_vec(c, namesA, sets)
        xb = partB_vec(c, namesB, setsB)
        TA_, ja = K.fam_T(xa, muA, sdA)
        TB_, jb = K.fam_T(xb, muB, sdB)
        r = res["targets"][tgt]
        r["scored"] = K.now()
        r["partA"].update({"T": TA_, "best": f"{namesA[ja][0]}/{namesA[ja][1]}", "best_quad": float(xa[ja]),
                           "pass": bool(TA_ >= thrA), "p_familywise": K.emp_p(TnA, TA_),
                           "best_decode": K.to_str(K.decode(c[~np.isin(c, list(sets[namesA[ja][0]]))], namesA[ja][1]), 80)})
        r["partB"].update({"T": TB_, "best": namesB[jb], "best_llr": float(xb[jb]), "pass": bool(TB_ >= thrB),
                           "p_familywise": K.emp_p(TnB, TB_), "greedy_llr": float(xb[-1])})
        r["T_A"] = TA_
        K.save("h063", res)
        print(tgt, f"A: T {TA_:.2f} @ {r['partA']['best']} (thr {thrA:.2f})  B: T {TB_:.2f} @ {namesB[jb]} (thr {thrB:.2f})",
              flush=True)


if __name__ == "__main__":
    run()
