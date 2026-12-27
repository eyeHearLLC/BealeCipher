"""M8.16 / H219: audit closer, a Callimahos-style reporting form for B1, B1 part 1, B1 part 2, B2 and B3.

For each cipher: counts, number range, distinct ratio, reuse profile, index of coincidence (of the numbers
and of the DoI decode), repeat structure (repeated n-grams of numbers, doubled numbers), digit profile, and
a periodicity test. NCID (Leierzopf et al.'s neural cipher-type identifier) is NOT installed in this
environment and no cipher data were sent to any web tool, so no NCID or dCode classification was run.

Periodicity test (the one test on the form with a decision): for period p = 2..30, the mean index of
coincidence of the numbers within the p residue classes, minus the overall IoC (a periodic system, e.g. a
periodic additive on the numbers, raises it). Statistic per p standardized against 1000 order shuffles;
T = max over p; threshold = 99th percentile of T. Control: the cipher's own reuse level is kept by taking a
genuine-like sequence (B2 itself; and an English table cipher at the target's distinct ratio) and adding a
periodic key (period 2..30, offsets 0..99) -> power at the target's threshold.
"""
from collections import Counter

import numpy as np
from numba import njit

from beale import m816_common as K
from beale import transposition_test as TT

ORDER = ["B1", "B1p1", "B1p2", "B2", "B3"]
PMAX = 30
N_NULL = 30 if K.SMOKE else 1000


@njit(cache=True)
def ioc_int(c):
    n = len(c)
    if n < 2:
        return 0.0
    mx = 0
    for x in c:
        if x > mx:
            mx = x
    cnt = np.zeros(mx + 1)
    for x in c:
        cnt[x] += 1
    s = 0.0
    for v in cnt:
        s += v * (v - 1)
    return s / (n * (n - 1))


@njit(cache=True)
def period_profile(c, pmax):
    base = ioc_int(c)
    out = np.zeros(pmax - 1)
    for p in range(2, pmax + 1):
        s = 0.0
        for r in range(p):
            s += ioc_int(c[r::p])
        out[p - 2] = s / p - base
    return out


def repeats(c, kmax=6):
    c = list(map(int, c))
    out = {}
    for k in range(2, kmax + 1):
        grams = Counter(tuple(c[i:i + k]) for i in range(len(c) - k + 1))
        rep = {g: v for g, v in grams.items() if v > 1}
        out[k] = {"repeated_kgrams": len(rep), "excess": sum(v - 1 for v in rep.values()),
                  "examples": [list(g) for g in list(rep)[:4]]}
    longest, where = 1, None
    for k in range(2, 12):
        seen = {}
        hit = False
        for i in range(len(c) - k + 1):
            g = tuple(c[i:i + k])
            if g in seen and i - seen[g] >= k:
                longest, where, hit = k, (seen[g], i, list(g)), True
                break
            seen.setdefault(g, i)
        if not hit:
            break
    return out, longest, where


def form(tgt):
    c = K.TARGETS[tgt]
    cl = c.tolist()
    n = len(c)
    cnt = Counter(cl)
    dec = K.decode(c, "beale")
    rep, longest, where = repeats(c)
    dl = Counter(len(str(x)) for x in cl)
    ld = np.bincount(c % 10, minlength=10)
    return {
        "n": n, "distinct": len(cnt), "distinct_ratio": len(cnt) / n, "min": int(c.min()), "max": int(c.max()),
        "above_975": int((c > 975).sum()), "above_1312": int((c > 1312).sum()), "above_1321": int((c > 1321).sum()),
        "singletons": sum(1 for v in cnt.values() if v == 1), "max_uses": max(cnt.values()),
        "top10_share": sum(v for _, v in cnt.most_common(10)) / n,
        "top5": cnt.most_common(5),
        "ioc_numbers": ioc_int(c), "ioc_numbers_x_distinct": ioc_int(c) * len(cnt),
        "ioc_doi_decode_beale": K.S.ioc(K.to_str(dec)), "doi_decode_quad": K.quad(dec),
        "doi_decode_head": K.to_str(dec, 60),
        "repeats": rep, "longest_repeat_nonoverlapping": longest, "longest_repeat_where": where,
        "doubled_numbers": int((c[1:] == c[:-1]).sum()),
        "serial_corr": K.S.serial_correlation(cl), "frac_up": float((np.diff(c) > 0).mean()),
        "digit_lengths": {int(k): v for k, v in sorted(dl.items())},
        "last_digit_counts": ld.tolist(), "last_digit_chi2": float(((ld - n / 10) ** 2 / (n / 10)).sum()),
        "mult10_share": float((c % 10 == 0).mean()),
    }


def periodicity(tgt, rng):
    c = K.TARGETS[tgt]
    X = np.array([period_profile(rng.permutation(c), PMAX) for _ in range(N_NULL)])
    Tn, mu, sd = K.family_null(X, K.seed_of("h219", tgt))
    thr = K.threshold(Tn)
    # controls: a periodic additive on (a) B2's numbers cut to the target's length, (b) an English table cipher
    # at the target's distinct ratio
    n = len(c)
    L = TT.tune_L(rng, n, K.S.distinct_ratio(c.tolist()) * n, 0.1)
    pw = {}
    for nm in ("B2_based", "table_at_target_ratio"):
        hits = []
        for i in range(5 if K.SMOKE else 100):
            if nm == "B2_based":
                s = int(rng.integers(0, len(K.TARGETS["B2"]) - n + 1)) if n < 763 else 0
                x = K.TARGETS["B2"][s:s + n]
            else:
                x = TT.table_encode(rng, TT.plaintext(rng, n), L, 0.1)
            p = int(rng.integers(2, PMAX + 1))
            key = rng.integers(0, 100, p)
            y = x + key[np.arange(len(x)) % p]
            T, _ = K.fam_T(period_profile(y, PMAX), mu, sd)
            hits.append(T >= thr)
        pw[nm] = float(np.mean(hits))
    res = {"T99": thr, "n_null": N_NULL, "power": pw, "band": K.band(min(pw.values())),
           "prereg_written": K.now()}
    T, j = K.fam_T(period_profile(c, PMAX), mu, sd)
    res.update({"scored": K.now(), "T": T, "best_period": j + 2, "pass": bool(T >= thr), "p_familywise": K.emp_p(Tn, T)})
    return res


def run():
    rng = np.random.default_rng(K.seed_of("h219"))
    out = {"row": "H219", "written": K.now(), "ncid": (
        "not run: NCID is not installed in this environment (no offline package), and the brief forbids "
        "sending cipher data to web tools (NCID / dCode web classifiers); not attempted"), "forms": {}}
    for tgt in ORDER:
        f = form(tgt)
        if tgt != "B2":
            f["periodicity"] = periodicity(tgt, rng)
        out["forms"][tgt] = f
        print(tgt, {k: f[k] for k in ("n", "distinct", "distinct_ratio", "max", "ioc_numbers", "ioc_doi_decode_beale")},
              f.get("periodicity", {}).get("T"), f.get("periodicity", {}).get("T99"), f.get("periodicity", {}).get("power"),
              flush=True)
    K.save("h219", out)


if __name__ == "__main__":
    run()
