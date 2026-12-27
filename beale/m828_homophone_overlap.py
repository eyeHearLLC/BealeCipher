"""M8.28 (ledger H119): holarchic's homophone-independence claim against M7's shared-number overlap,
run on identical splits, with planted positive and negative controls.

Cipher splits (B1 part 1 = B1[:206], part 2 = B1[206:], also B1[207:]); key length 1312 (Beale's printed numbering,
data/derived/doi_beale.json). A cipher enters every statistic only as its set of distinct numbers.

Statistics (z = (observed - null mean) / null sd, one-sided upper tail is the 'shared' direction):
  S1   shared distinct numbers in 30-1000 against the shift null +-1..20 (the M7 report's numbers; each cipher is
       restricted to 30-1000 before shifting). Copy of the logic of m7_quick.shared/overlap; m7_quick is not edited.
  S1u  the same, no range restriction (what the m7_quick code, results/M7_quick.json, actually computes).
  S1p  diagnostic: A unrestricted before the shift, B and the shifted A restricted to 30-1000 afterwards.
  S2   mean over letters present in both of the per-letter Jaccard |A_L & B_L| / |A_L | B_L|, where A_L is the set of
       distinct numbers of cipher A whose DoI word (Beale's printed numbering) starts with L; numbers 1..1312 only;
       null: A shifted by +-1..20 and re-decoded (numbers that leave 1..1312 are dropped).
  S2r  S2 restricted to 30-1000 (the range of S1), as a diagnostic.
  S3   the same per-letter Jaccard against a letter-label permutation null: the number sets of B are reassigned to
       other letters (A_L against B_pi(L)); 1,000 permutations. Because one number has one letter, the sets of
       different letters are disjoint, so this null is degenerate (see the report).
  S3b  the same per-letter Jaccard against a null that shuffles the letters over the DoI word positions (number->letter
       map permuted, class sizes kept); 300 shuffles. This is the non-degenerate version of a letter-permutation null.

holarchic's exact Jaccard code is not in data/raw/web/holarchic/; the definitions above are the plausible readings.

Controls
  negative  both ciphers rebuilt from the real ones by moving every distinct number by an independent uniform jitter
            in [-w, w] (w = 3, 10, 25; multiplicity profile and local density kept, exact identity destroyed).
  positive  a negative pair plus a shared homophone pool: m ~ Poisson(E) numbers of A (30-1000, not in B) are copied
            into B, each by moving the nearest number of B that is not in A onto it. Excess shared numbers = m.
  threshold per statistic and pair = max over w of the 99th percentile of z over the negatives (alpha = 0.01).

    .venv/bin/python -m beale.m828_homophone_overlap controls   # nulls and controls only (resumable)
    .venv/bin/python -m beale.m828_homophone_overlap freeze     # write frozen.json and the pre-registration report
    .venv/bin/python -m beale.m828_homophone_overlap real       # refuses unless frozen.json is committed unchanged
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402

OUTD = ROOT / "data/derived/homophone_overlap"
FROZEN = OUTD / "frozen.json"
REPORT_JSON = ROOT / "results/homophone_overlap.json"

KEYLEN = 1312
M = 3200  # array size: B1's largest number is 2906, plus the shifts
SHIFTS = np.array([k for k in range(-20, 21) if k != 0])
ALL_SHIFTS = np.concatenate([[0], SHIFTS])
STATS = ["S1", "S1u", "S1p", "S2", "S2r", "S3", "S3b"]
WS = (3, 10, 25)
EXCESS = (6.5, 13.0, 26.0)
R_CAL, R_FP, R_POW = 1000, 1000, 500
N_PERM_S3, N_PERM_S3B = 1000, 300

_C = S.load_ciphers()
CIPHERS = {"B1": _C["B1"], "B1_part1": _C["B1"][:206], "B1_part2": _C["B1"][206:], "B1_207": _C["B1"][207:],
           "B2": _C["B2"], "B3": _C["B3"]}
PAIRS = {  # name: (A, B); A is the cipher that is shifted
    "B1~B3": ("B1", "B3"), "B1_part1~B3": ("B1_part1", "B3"), "B1_part2~B3": ("B1_part2", "B3"),
    "B1_207~B3": ("B1_207", "B3"), "B2~B3": ("B2", "B3"), "B2~B1": ("B2", "B1"),
    "B2~B1_part1": ("B2", "B1_part1"), "B2~B1_part2": ("B2", "B1_part2"),
}
LETTER = np.full(M, -1, dtype=np.int64)
for _n, _l in S.load_doi()[0].items():
    LETTER[_n] = ord(_l) - 97
assert (LETTER >= 0).sum() == KEYLEN and LETTER[1] >= 0 and LETTER[KEYLEN] >= 0

_rng0 = np.random.default_rng(828)
PERM_S3 = np.array([_rng0.permutation(26) for _ in range(N_PERM_S3)])
_pos = np.arange(1, KEYLEN + 1)
PERM_S3B = np.full((N_PERM_S3B, M), -1, dtype=np.int64)
for _i in range(N_PERM_S3B):
    PERM_S3B[_i, 1:KEYLEN + 1] = _rng0.permutation(LETTER[1:KEYLEN + 1])


def distinct(c):
    return np.array(sorted(set(int(x) for x in c)), dtype=np.int64)


def window(a, lo, hi):
    return a[(a >= lo) & (a <= hi)]


# ------------------------------------------------------------------------------------- statistics
def _zs(obs, null):
    null = np.asarray(null, float)
    return float((obs - null.mean()) / (null.std() + 1e-12)), float(obs), float(null.mean()), float(null.std())


def _overlaps(A, B, ks, lo=None, hi=None):
    """|{a + k} & B| for each shift k (B is an indicator array; the shifted set is cut to lo..hi when given)."""
    idx = A[None, :] + ks[:, None]
    ok = (idx >= 0) & (idx < M)
    if lo is not None:
        ok &= (idx >= lo) & (idx <= hi)
    return (B[np.where(ok, idx, 0)] & ok).sum(1)


def s1(a, b, mode):
    if mode == "pre":
        A, Bs = window(a, 30, 1000), window(b, 30, 1000)
    elif mode == "none":
        A, Bs = a, b
    else:  # "post"
        A, Bs = a, window(b, 30, 1000)
    Bi = np.zeros(M, bool)
    Bi[Bs] = True
    ov = _overlaps(A, Bi, ALL_SHIFTS, 30 if mode == "post" else None, 1000 if mode == "post" else None)
    return _zs(ov[0], ov[1:])


def _mean_jaccard(inter, sa, sb):
    """Rows are alternatives; columns are the 26 letters. Mean over letters present in both."""
    union = sa + sb - inter
    pres = (sa > 0) & (sb > 0)
    j = np.where(pres, inter / np.maximum(union, 1), 0.0)
    n = pres.sum(-1)
    return np.where(n > 0, j.sum(-1) / np.maximum(n, 1), 0.0)


def s2(a, b, lo, hi):
    A, Bw = window(a, lo, hi), window(b, lo, hi)
    Bi = np.zeros(M, bool)
    Bi[Bw] = True
    nk = len(ALL_SHIFTS)
    idx = A[None, :] + ALL_SHIFTS[:, None]
    ok = (idx >= lo) & (idx <= hi) & (idx < M)
    idx = np.where(ok, idx, 0)
    let = LETTER[idx]
    ok &= let >= 0
    off = (np.arange(nk) * 26)[:, None]
    sa = np.bincount((let + off)[ok], minlength=nk * 26).reshape(nk, 26)
    both = ok & Bi[idx]
    inter = np.bincount((let + off)[both], minlength=nk * 26).reshape(nk, 26)
    lb = LETTER[Bw]
    lb = lb[lb >= 0]
    sb = np.bincount(lb, minlength=26)[None, :]
    j = _mean_jaccard(inter, sa, sb)
    return _zs(j[0], j[1:])


def _letter_sets(a, b):
    A, Bw = window(a, 1, KEYLEN), window(b, 1, KEYLEN)
    Bi = np.zeros(M, bool)
    Bi[Bw] = True
    AB = A[Bi[A]]
    return A, Bw, AB


def s3(a, b):
    A, Bw, AB = _letter_sets(a, b)
    sa = np.bincount(LETTER[A], minlength=26).astype(float)
    sb = np.bincount(LETTER[Bw], minlength=26).astype(float)
    inter = np.bincount(LETTER[AB], minlength=26).astype(float)
    obs = _mean_jaccard(inter[None, :], sa[None, :], sb[None, :])[0]
    P = PERM_S3  # B'_L = B_pi(L)
    ar = np.arange(26)[None, :]
    same = P == ar
    interp = np.where(same, inter[None, :], 0.0)
    null = _mean_jaccard(interp, np.broadcast_to(sa, P.shape), sb[P])
    return _zs(obs, null)


def s3b(a, b):
    A, Bw, AB = _letter_sets(a, b)

    def counts(idx, let_rows):
        n = let_rows.shape[0]
        off = (np.arange(n) * 26)[:, None]
        return np.bincount((let_rows[:, idx] + off).ravel(), minlength=n * 26).reshape(n, 26)
    real = LETTER[None, :]
    allrows = np.concatenate([real, PERM_S3B])
    sa, sb, inter = counts(A, allrows), counts(Bw, allrows), counts(AB, allrows)
    j = _mean_jaccard(inter, sa, sb)
    return _zs(j[0], j[1:])


def all_stats(a, b, detail=False):
    r = {"S1": s1(a, b, "pre"), "S1u": s1(a, b, "none"), "S1p": s1(a, b, "post"),
         "S2": s2(a, b, 1, KEYLEN), "S2r": s2(a, b, 30, 1000), "S3": s3(a, b), "S3b": s3b(a, b)}
    return r if detail else {k: v[0] for k, v in r.items()}


# ------------------------------------------------------------------------------------- generators
def relocate(a, w, rng):
    """Move every distinct number by an independent uniform jitter in [-w, w] (reflected at 1 and 1312, no merges)."""
    taken = set(int(x) for x in a if x > KEYLEN)
    out = [int(x) for x in a if x > KEYLEN]
    for n in rng.permutation(a[a <= KEYLEN]):
        n = int(n)
        for _ in range(40):
            m = n + int(rng.integers(-w, w + 1))
            if m < 1:
                m = 2 - m
            if m > KEYLEN:
                m = 2 * KEYLEN - m
            if m not in taken:
                break
        else:
            m = next(x for x in range(1, KEYLEN + 1) if x not in taken)
        taken.add(m)
        out.append(m)
    return np.array(sorted(out), dtype=np.int64)


def plant(a, b, e, rng):
    """Copy m ~ Poisson(e) numbers of A (30-1000, not in B) into B, by moving B's nearest non-A number onto each."""
    m = int(rng.poisson(e))
    bs, aset = set(int(x) for x in b), set(int(x) for x in a)
    cand = [int(x) for x in a if 30 <= x <= 1000 and int(x) not in bs]
    rng.shuffle(cand)
    done = 0
    for p in cand:
        if done >= m:
            break
        free = [q for q in bs if q not in aset and 30 <= q <= 1000]
        if not free:
            break
        q = min(free, key=lambda x: (abs(x - p), x))
        bs.remove(q)
        bs.add(p)
        done += 1
    return np.array(sorted(bs), dtype=np.int64), done


def _q99(z):
    z = np.sort(np.asarray(z))
    return float(z[int(np.ceil(0.99 * len(z))) - 1])


def controls_for_pair(pair, seed):
    an, bn = PAIRS[pair]
    a, b = distinct(CIPHERS[an]), distinct(CIPHERS[bn])
    rng = np.random.default_rng(seed)
    res = {"pair": pair, "n_distinct": [int(len(a)), int(len(b))], "cal": {}, "fp": {}, "power": {}, "placebo": {}}

    def draws(n, w):
        return [(relocate(a, w, rng), relocate(b, w, rng)) for _ in range(n)]
    for w in WS:  # calibration negatives
        z = {s: [] for s in STATS}
        for a2, b2 in draws(R_CAL, w):
            r = all_stats(a2, b2)
            for s in STATS:
                z[s].append(r[s])
        res["cal"][str(w)] = {s: {"q99": _q99(z[s]), "mean": float(np.mean(z[s])), "sd": float(np.std(z[s]))} for s in STATS}
        res["cal"][str(w)]["z"] = z  # kept for the record; trimmed on freeze
    res["thr_max"] = {s: max(res["cal"][str(w)][s]["q99"] for w in WS) for s in STATS}
    res["thr_w10"] = {s: res["cal"]["10"][s]["q99"] for s in STATS}
    for w in WS:  # fresh negatives: false-positive rate at the frozen threshold
        hit = {s: 0 for s in STATS}
        hit10 = {s: 0 for s in STATS}
        for a2, b2 in draws(R_FP, w):
            r = all_stats(a2, b2)
            for s in STATS:
                hit[s] += r[s] > res["thr_max"][s]
                hit10[s] += r[s] > res["thr_w10"][s]
        res["fp"][str(w)] = {"thr_max": {s: hit[s] / R_FP for s in STATS}, "thr_w10": {s: hit10[s] / R_FP for s in STATS}}
    for w in WS:  # planted positives
        for e in EXCESS:
            hit = {s: 0 for s in STATS}
            hit10 = {s: 0 for s in STATS}
            zs = {s: [] for s in STATS}
            real_excess = []
            for a2, b2 in draws(R_POW, w):
                b3, m = plant(a2, b2, e, rng)
                real_excess.append(m)
                r = all_stats(a2, b3)
                for s in STATS:
                    hit[s] += r[s] > res["thr_max"][s]
                    hit10[s] += r[s] > res["thr_w10"][s]
                    zs[s].append(r[s])
            res["power"][f"w{w}_E{e}"] = {
                "mean_excess_planted": float(np.mean(real_excess)),
                "power_thr_max": {s: hit[s] / R_POW for s in STATS},
                "power_thr_w10": {s: hit10[s] / R_POW for s in STATS},
                "median_z": {s: float(np.median(zs[s])) for s in STATS}}
    # placebo: the real A displaced by d (25..80, both signs) against the real B; no sharing at those offsets
    ds = [d for d in range(-80, 81) if abs(d) >= 25]
    z = {s: [] for s in STATS}
    for d in ds:
        a2 = a + d
        a2 = a2[(a2 >= 1)]
        r = all_stats(a2, b)
        for s in STATS:
            z[s].append(r[s])
    res["placebo"] = {"n_shifts": len(ds),
                      "fp_at_thr_max": {s: float(np.mean(np.array(z[s]) > res["thr_max"][s])) for s in STATS},
                      "fp_at_thr_w10": {s: float(np.mean(np.array(z[s]) > res["thr_w10"][s])) for s in STATS},
                      "z_mean": {s: float(np.mean(z[s])) for s in STATS}, "z_sd": {s: float(np.std(z[s])) for s in STATS}}
    return res


# ------------------------------------------------------------------------------------- commands
def cmd_controls():
    OUTD.mkdir(parents=True, exist_ok=True)
    log = OUTD / "run.log"
    for i, pair in enumerate(PAIRS):
        f = OUTD / f"controls_{pair}.json"
        if f.exists():
            continue
        t = time.time()
        res = controls_for_pair(pair, seed=8280 + i)
        f.write_text(json.dumps(res))
        with open(log, "a") as fh:
            fh.write(f"{time.strftime('%F %T')} {pair} done in {time.time() - t:.0f}s thr_max={json.dumps(res['thr_max'])}\n")
        print(pair, f"{time.time() - t:.0f}s", flush=True)


def load_controls():
    return {p: json.loads((OUTD / f"controls_{p}.json").read_text()) for p in PAIRS}


def cmd_freeze():
    ctl = load_controls()
    fr = {"frozen_at": time.strftime("%F %T %z"), "alpha": 0.01, "key_length": KEYLEN, "statistics": STATS,
          "jitter_widths": list(WS), "excess_levels": list(EXCESS), "draws": {"cal": R_CAL, "fp": R_FP, "power": R_POW},
          "perms": {"S3": N_PERM_S3, "S3b": N_PERM_S3B}, "threshold_rule": "max over w of the 99th percentile of z over negatives",
          "pairs": {}}
    for p, r in ctl.items():
        fr["pairs"][p] = {"n_distinct": r["n_distinct"], "thr_max": r["thr_max"], "thr_w10": r["thr_w10"],
                          "q99_by_w": {w: {s: r["cal"][w][s]["q99"] for s in STATS} for w in r["cal"]},
                          "null_z_mean_sd_w10": {s: [r["cal"]["10"][s]["mean"], r["cal"]["10"][s]["sd"]] for s in STATS},
                          "fp": r["fp"], "placebo": r["placebo"], "power": r["power"]}
    FROZEN.write_text(json.dumps(fr, indent=1))
    print("wrote", FROZEN)


def band_of(power):
    return "closed" if power >= 0.8 else "evidence against" if power >= 0.5 else "too weak to decide"


def _tbl(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows])


def prereg_md(fr):
    P = fr["pairs"]
    nm = {"S1": "S1", "S1u": "S1u", "S1p": "S1p", "S2": "S2", "S2r": "S2r", "S3": "S3", "S3b": "S3b"}
    thr = _tbl(["Pair"] + STATS, [[p] + [f"{P[p]['thr_max'][s]:.2f}" for s in STATS] for p in PAIRS])
    pw = lambda key, src="power_thr_max", w="w10": _tbl(  # noqa: E731
        ["Pair"] + STATS, [[p] + [f"{P[p]['power'][f'{w}_E{key}'][src][s]:.2f}" for s in STATS] for p in PAIRS])
    fp = _tbl(["Pair"] + STATS, [[p] + [f"{max(P[p]['fp'][w]['thr_max'][s] for w in P[p]['fp']):.3f}" for s in STATS] for p in PAIRS])
    pl = _tbl(["Pair"] + STATS, [[p] + [f"{P[p]['placebo']['fp_at_thr_max'][s]:.3f}" for s in STATS] for p in PAIRS])
    key = "B1_part2~B3"
    pk = _tbl(["Statistic", "E = 6.5", "E = 13", "E = 26", "band at E = 13"],
              [[s] + [f"{P[key]['power'][f'w10_E{e}']['power_thr_max'][s]:.2f}" for e in EXCESS]
               + [band_of(P[key]['power']['w10_E13.0']['power_thr_max'][s])] for s in STATS])
    return f"""## Pre-registration (frozen {fr['frozen_at']}, before any of the S2, S3 or S3b statistics was computed on a real pair)

What was seen before this design: M7's S1 values for B1 part 2 ~ B3 (z +3.3), B1 part 1 ~ B3, B2 ~ B3 and the same-worksheet control, and the
holarchic claim (Jaccard z -0.4). S1 was recomputed on B1 part 2 ~ B3 alone to check the copy of the code (104 shared, shift null 86.4 +- 5.3, z +3.34).
No other statistic was computed on any real pair until this section was committed.

**Statistics.** S1 (the M7 report's definition: distinct numbers restricted to 30-1000 before the shift), S1u (the same without the range restriction, which is what
`beale/m7_quick.py` and `results/M7_quick.json` actually compute: 125 shared, null 107.3 +- 5.4, z +3.29), S1p (diagnostic: the shifted set is cut to 30-1000 afterwards),
S2 (per-letter Jaccard of the number sets under Beale's printed numbering, 1..1312, mean over letters present in both; shift null +-1..20 with re-decoding), S2r (S2 on 30-1000),
S3 (the same Jaccard against a letter-label permutation null, 1,000 permutations), S3b (against a null that shuffles the letters over the 1,312 DoI positions, 300 shuffles).
holarchic's own Jaccard code is not in `data/raw/web/holarchic/`; its exact definition could not be reproduced, and these are the plausible readings.
Note on S3: a number has one letter, so the number sets of different letters are disjoint, and the permutation null is 0 except at fixed points; S3 is therefore
degenerate as a significance test and only its calibrated version (threshold from the negatives) is meaningful. S3b is the non-degenerate letter-permutation null.

**Splits (8 pairs).** B1 whole, B1 part 1 (`B1[:206]`), B1 part 2 (`B1[206:]`, 314 numbers) and `B1[207:]`, each against B3; B2 against B3 and against B1; the comparisons B2 ~ B1 part 1 (same worksheet, a positive of the real data) and B2 ~ B1 part 2.
Key length 1312. Only the sets of distinct numbers enter any statistic.

**Negatives (no sharing).** Both ciphers rebuilt from the real ones: every distinct number moved by an independent uniform jitter in [-w, w] (w = 3, 10, 25; reflected at 1 and 1312),
so the number of distinct numbers, the local density and the regional similarity are kept and exact identity is destroyed. 1,000 draws per pair and w set the threshold; 1,000 fresh draws per pair and w measure the false-positive rate. A placebo check displaces the real A by 25..80 positions either way against the real B.

**Positives (a shared homophone pool).** A negative pair plus m ~ Poisson(E) numbers of A (30-1000) copied into B, by moving B's nearest number that is not in A onto each, so the excess over chance is m.
E = 6.5, 13 (the observed spike: 104 against 91.5 at shifts 1-3 and 85.5 beyond) and 26. 500 draws per pair, w and E. The headline power is at w = 10.

**Threshold (frozen).** Per statistic and pair: the larger of the three 99th percentiles of z over the negatives at w = 3, 10, 25 (family-wise alpha = 0.01 over the statistic's own null; the 8 pairs are 8 separate tests and are not corrected across pairs, except that B1 part 2 ~ B3 is the named headline pair). Values in `data/derived/homophone_overlap/frozen.json`:

{thr}

**Power at E = 13 (about the observed spike), w = 10, at the frozen threshold:**

{pw('13.0')}

Power at E = 26:

{pw('26.0')}

Power at E = 6.5:

{pw('6.5')}

The headline pair B1 part 2 ~ B3, power by strength (w = 10):

{pk}

**Size.** Highest false-positive rate over w = 3, 10, 25 on fresh negatives at the frozen threshold (nominal 0.01):

{fp}

Placebo displacements of the real A (25..80 either way; nominal 0.01, only about 112 non-independent shifts):

{pl}

**Decision rules (frozen).**
1. A statistic *detects* shared numbers for a pair when its real z exceeds that pair's frozen threshold. Raw z is reported for every statistic and pair, so holarchic's -0.4 can be compared.
2. If the real z does not exceed the threshold, the band for "no sharing of the size E = 13" is the power at E = 13 for that statistic and pair: >= 0.80 closed, 0.50-0.80 evidence against, < 0.50 too weak to decide. A statistic whose band is "too weak to decide" cannot contradict a detection by another.
3. The definition of S2/S3/S3b that comes nearest to holarchic's z = -0.4 is the one whose real z on B1 (whole) ~ B3 has the smallest distance to -0.4, among S2, S2r, S3 and S3b. This is descriptive, not a test.
4. The conclusion "homophone preferences are independent" is supported only if a statistic with power >= 0.80 at E = 13 on the pair does not detect. The conclusion "B1 part 2 and B3 share numbers beyond the regional similarity" is supported by a detection by S1 or S1u at the frozen threshold, reported with its power and its exceedance margin.
5. Nothing here is a decipherment claim; the acceptance rule's A and B conditions do not apply, and the band is the closure band of the acceptance rule's section C.
"""


def cmd_prereg_report():
    fr = json.loads(FROZEN.read_text())
    txt = ("Status: pre-registered, real pass not yet run (" + fr["frozen_at"][:10] + ")\n\n# Homophone overlap: holarchic's Jaccard against M7's shared numbers (M8.28, H119)\n\n"
           + prereg_md(fr))
    (ROOT / "results/homophone_overlap.md").write_text(txt)
    print("wrote results/homophone_overlap.md")


def _git_clean(path):
    rel = str(Path(path).relative_to(ROOT))
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", rel], cwd=ROOT, capture_output=True).returncode == 0
    clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", rel], cwd=ROOT).returncode == 0
    return tracked and clean


def real_pairs(fr):
    out = {}
    for p, (an, bn) in PAIRS.items():
        a, b = distinct(CIPHERS[an]), distinct(CIPHERS[bn])
        det = all_stats(a, b, detail=True)
        thr = fr["pairs"][p]["thr_max"]
        out[p] = {"n_distinct": [int(len(a)), int(len(b))],
                  "stats": {s: {"z": det[s][0], "observed": det[s][1], "null_mean": det[s][2], "null_sd": det[s][3],
                                "threshold_z": thr[s], "exceeds": bool(det[s][0] > thr[s])} for s in STATS}}
    return out


def relocate_letter(a, W, rng):
    """Post-hoc diagnostic D1: move every distinct number to a different position with the SAME DoI letter within +-W
    (letter content and regional density kept, exact identity destroyed)."""
    taken = set(int(x) for x in a if x > KEYLEN)
    out = list(taken)
    for n in rng.permutation(a[a <= KEYLEN]):
        n = int(n)
        cand = [c for c in range(max(1, n - W), min(KEYLEN, n + W) + 1) if c != n and LETTER[c] == LETTER[n] and c not in taken]
        m = cand[int(rng.integers(len(cand)))] if cand else next(c for c in range(n, KEYLEN + 1) if c not in taken)
        taken.add(m)
        out.append(m)
    return np.array(sorted(out), dtype=np.int64)


def cmd_diag(R=1000, R_POW_D=300):
    """Post-hoc (not frozen, not used for bands): does the shift null understate the chance overlap of two ciphers that
    both keep the DoI letter structure? Letter-preserving negatives at W = 25, 50: z distribution, the exceedance of
    the real z, a threshold of their own (max over W of the 99th percentile) and the power of plants (E = 13, 26) on
    that base at that threshold."""
    fr = json.loads(FROZEN.read_text())
    real = json.loads((OUTD / "real.json").read_text())["pairs"]
    out = {"note": "post-hoc diagnostic D1, run after the real pass; not part of the frozen design", "R": R, "pairs": {}}
    for i, (pair, (an, bn)) in enumerate(PAIRS.items()):
        a, b = distinct(CIPHERS[an]), distinct(CIPHERS[bn])
        rng = np.random.default_rng(9280 + i)
        z = {W: {s_: [] for s_ in STATS} for W in (25, 50)}
        for W in (25, 50):
            for _ in range(R):
                r = all_stats(relocate_letter(a, W, rng), relocate_letter(b, W, rng))
                for s_ in STATS:
                    z[W][s_].append(r[s_])
        thrD = {s_: max(_q99(z[W][s_]) for W in (25, 50)) for s_ in STATS}
        thr0 = fr["pairs"][pair]["thr_max"]
        o = {"thr_D1": thrD, "by_W": {}, "power": {}}
        for W in (25, 50):
            o["by_W"][str(W)] = {s_: {"z_mean": float(np.mean(z[W][s_])), "z_sd": float(np.std(z[W][s_])),
                                     "rate_above_frozen_threshold": float(np.mean(np.array(z[W][s_]) > thr0[s_])),
                                     "p_real_z_or_more": float(np.mean(np.array(z[W][s_]) >= real[pair]["stats"][s_]["z"]))}
                                 for s_ in STATS}
        for W in (25, 50):
            for e in (13.0, 26.0):
                hit = {s_: 0 for s_ in STATS}
                for _ in range(R_POW_D):
                    a2, b2 = relocate_letter(a, W, rng), relocate_letter(b, W, rng)
                    b3, _m = plant(a2, b2, e, rng)
                    r = all_stats(a2, b3)
                    for s_ in STATS:
                        hit[s_] += r[s_] > thrD[s_]
                o["power"][f"W{W}_E{e}"] = {s_: hit[s_] / R_POW_D for s_ in STATS}
        out["pairs"][pair] = o
        print(pair, {s_: round(o["by_W"]["25"][s_]["p_real_z_or_more"], 3) for s_ in ("S1", "S2", "S3b")}, flush=True)
    (OUTD / "diag_letter_preserving.json").write_text(json.dumps(out, indent=1))


def cmd_report():
    """Compose results/homophone_overlap.{md,json} from frozen.json, real.json and diag_letter_preserving.json."""
    fr = json.loads(FROZEN.read_text())
    real = json.loads((OUTD / "real.json").read_text())
    dg = json.loads((OUTD / "diag_letter_preserving.json").read_text())
    R, F, D = real["pairs"], fr["pairs"], dg["pairs"]
    pw = lambda p, s_, e="13.0": F[p]["power"][f"w10_E{e}"]["power_thr_max"][s_]  # noqa: E731
    mark = lambda p, s_: "*" if R[p]["stats"][s_]["exceeds"] else ""  # noqa: E731
    zt = _tbl(["Pair (A ~ B)"] + STATS, [[p] + [f"{R[p]['stats'][s_]['z']:+.2f}{mark(p, s_)}" for s_ in STATS] for p in PAIRS])
    ot = _tbl(["Pair", "Distinct (A, B)", "S1 shared", "S1 shift null", "excess", "S1 z", "S1 frozen threshold", "S2 observed", "S2 shift null", "S2 z"],
              [[p, f"{R[p]['n_distinct'][0]}, {R[p]['n_distinct'][1]}", f"{R[p]['stats']['S1']['observed']:.0f}",
                f"{R[p]['stats']['S1']['null_mean']:.1f} +- {R[p]['stats']['S1']['null_sd']:.1f}",
                f"{R[p]['stats']['S1']['observed'] - R[p]['stats']['S1']['null_mean']:+.1f}", f"{R[p]['stats']['S1']['z']:+.2f}",
                f"{R[p]['stats']['S1']['threshold_z']:.2f}", f"{R[p]['stats']['S2']['observed']:.3f}",
                f"{R[p]['stats']['S2']['null_mean']:.3f} +- {R[p]['stats']['S2']['null_sd']:.3f}", f"{R[p]['stats']['S2']['z']:+.2f}"] for p in PAIRS])

    def verdict(p, s_):
        if R[p]["stats"][s_]["exceeds"]:
            return "detects"
        return band_of(pw(p, s_))
    bt = _tbl(["Pair"] + STATS, [[p] + [verdict(p, s_) for s_ in STATS] for p in PAIRS])
    dt = _tbl(["Pair", "S1 z (real)", "S1 threshold, D1", "S1 p(real z or more) under D1, W=25 / 50", "S2 z (real)", "S2 threshold, D1", "S2 p under D1, W=25 / 50",
               "S1 power at E=13 under D1, W=25 / 50"],
              [[p, f"{R[p]['stats']['S1']['z']:+.2f}", f"{D[p]['thr_D1']['S1']:.2f}",
                f"{D[p]['by_W']['25']['S1']['p_real_z_or_more']:.3f} / {D[p]['by_W']['50']['S1']['p_real_z_or_more']:.3f}",
                f"{R[p]['stats']['S2']['z']:+.2f}", f"{D[p]['thr_D1']['S2']:.2f}",
                f"{D[p]['by_W']['25']['S2']['p_real_z_or_more']:.3f} / {D[p]['by_W']['50']['S2']['p_real_z_or_more']:.3f}",
                f"{D[p]['power']['W25_E13.0']['S1']:.2f} / {D[p]['power']['W50_E13.0']['S1']:.2f}"] for p in PAIRS])
    k = "B1_part2~B3"
    B3P = ["B1~B3", "B1_part1~B3", "B1_part2~B3", "B1_207~B3"]
    txt = f"""Status: done ({real['scored_at'][:10]})

# Homophone overlap: holarchic's Jaccard against M7's shared numbers (M8.28, H119)

## Where we landed

**Neither conclusion is established; H119 is *too weak to decide*.** The two reports do not contradict each other, because they measure different things with very different power.

- The statistic that comes nearest to holarchic's z = -0.4 is a per-letter Jaccard against a letter-permutation null (S3b: z = {R['B1~B3']['stats']['S3b']['z']:+.2f} on B1 whole ~ B3). Its power to see shared numbers is {pw('B1~B3','S3b'):.2f} when 13 shared numbers are planted and {pw('B1~B3','S3b','26.0'):.2f} when 26 are planted, and it does not detect the real same-worksheet pair B2 ~ B1 part 1 (z {R['B2~B1_part1']['stats']['S3b']['z']:+.2f}). A z near zero from it says nothing about whether the two ciphers share numbers. holarchic's "independent homophone preferences, no shared lookup table" is therefore not evidence.
- M7's shared-number overlap (S1) holds up only marginally. On B1 part 2 ~ B3 it gives z {R[k]['stats']['S1']['z']:+.2f} ({R[k]['stats']['S1']['observed']:.0f} shared against {R[k]['stats']['S1']['null_mean']:.1f}), which exceeds the frozen threshold {R[k]['stats']['S1']['threshold_z']:.2f} by {R[k]['stats']['S1']['z'] - R[k]['stats']['S1']['threshold_z']:.2f}; the power of S1 at the observed spike size (13 planted shared numbers) is {pw(k,'S1'):.2f}. On B1 whole ~ B3 it does not reach threshold (z {R['B1~B3']['stats']['S1']['z']:+.2f} against {R['B1~B3']['stats']['S1']['threshold_z']:.2f}). The per-letter Jaccard under a shift null (S2) does not detect on any B3 pair (z {R[k]['stats']['S2']['z']:+.2f} on part 2 ~ B3) and has power {pw(k,'S2'):.2f} at 13 planted numbers.
- A post-hoc check (D1, below) shows the S1 signal is not robust to the choice of null: if two independent encoders both keep the Declaration's letter structure and each cipher's regional preferences, a z of {R[k]['stats']['S1']['z']:+.2f} on this pair has p = {D[k]['by_W']['25']['S1']['p_real_z_or_more']:.2f} (W = 25) or {D[k]['by_W']['50']['S1']['p_real_z_or_more']:.3f} (W = 50), and the known same-worksheet pair B2 ~ B1 part 1 (z {R['B2~B1_part1']['stats']['S1']['z']:+.2f}) is not distinguishable from independence either (p = {D['B2~B1_part1']['by_W']['25']['S1']['p_real_z_or_more']:.2f}).
- The gap between the two published z values is explained mostly by **statistic and power**, secondly by the **split** and the **null**: see "Why the two z values differ".

What the data support: B1 part 2 and B3 share about {R[k]['stats']['S1']['observed'] - R[k]['stats']['S1']['null_mean']:.0f} more exact numbers than the shift null predicts, a borderline excess that depends on the null; they do not show independence either. Band for "the two ciphers' homophone choices are independent": **too weak to decide** (the only statistics that stay below threshold on B1 part 2 ~ B3 have power under 0.50 at 13 planted numbers, and the one with power 0.68 does detect). Band for "they share a lookup table or key": no find, a marginal detection at the frozen threshold that disappears under the letter-preserving null.

## Question

holarchic reports that B1's and B3's homophone preferences are independent (Jaccard z = -0.4). M7 §8 reports that B1 part 2 and B3 share more exact numbers than a shift null gives (z = +3.3). Are they different because of the statistic, the null, the split or the power? Nobody had run both on the same split. Coverage: 8 pairs, 7 statistics, key length 1312 (Beale's printed numbering), each cipher as its set of distinct numbers.

{prereg_md(fr)}

## Result (real pairs, scored after the freeze commit)

z by statistic and pair (`*` = above that pair's frozen threshold):

{zt}

S1 and S2 in numbers:

{ot}

Splits of B1 against B3 ({', '.join(f"{p}: excess {R[p]['stats']['S1']['observed'] - R[p]['stats']['S1']['null_mean']:+.1f}" for p in ['B1~B3','B1_part1~B3','B1_part2~B3','B1_207~B3'])}): the excess of B1 whole is about that of part 2 alone, with a larger shift-null sd, so z falls from {R[k]['stats']['S1']['z']:+.2f} to {R['B1~B3']['stats']['S1']['z']:+.2f}. `B1[207:]` gives the same as part 2 (the boundary does not matter).

Band per statistic and pair (a pair that exceeds its threshold is "detects"; otherwise the band is the power at 13 planted shared numbers: >= 0.80 closed, 0.50-0.80 evidence against, < 0.50 too weak to decide):

{bt}

Reading the table:
- S1 and S1u detect on B1 part 2 ~ B3 and `B1[207:]` ~ B3 (margins {R[k]['stats']['S1']['z'] - R[k]['stats']['S1']['threshold_z']:.2f} and {R['B1_207~B3']['stats']['S1']['z'] - R['B1_207~B3']['stats']['S1']['threshold_z']:.2f}, small compared with the noise of a 99th percentile from 1,000 draws), not on B1 whole, B1 part 1 or B2 ~ B3.
- The comparison pairs: B2 ~ B1 part 1 (the same worksheet) is detected by S1, S1u, S1p and S2, S2r; B2 ~ B1 by S1, S1u, S1p, S2, S2r and S3b.
- S3 is degenerate (z about 16-20 for every pair, because its null is 0 except at fixed points); its two exceedances (B2 ~ B3, B2 ~ B1 part 2) are not interpreted. S3b is blind to the number of shared numbers by construction: shuffling letters over positions keeps the overlap count, so it measures only whether the overlap is concentrated in particular letters.
- Size: the highest false-positive rate on fresh negatives is {max(max(F[p]['fp'][w]['thr_max'][s_] for w in F[p]['fp']) for p in PAIRS for s_ in STATS):.3f} (nominal 0.01).

## Why the two z values differ

1. **Statistic (largest part).** holarchic's -0.4 matches S3b (z {R['B1~B3']['stats']['S3b']['z']:+.2f}; S2 gives {R['B1~B3']['stats']['S2']['z']:+.2f}, S2r {R['B1~B3']['stats']['S2r']['z']:+.2f}, S3 {R['B1~B3']['stats']['S3']['z']:+.1f}). S3b is a test of whether the overlap is concentrated in particular letters, and its power to see a pool of 26 shared numbers is {pw('B1~B3','S3b','26.0'):.2f}. holarchic's exact Jaccard code is not in `data/raw/web/holarchic/`; this is the nearest of the readings tried, which does not prove it is the one used (a z within 0.02 of -0.4 on one pair can be a coincidence).
2. **Power.** Even the per-letter Jaccard with a shift null (S2) has power {min(pw(q,'S2') for q in B3P):.2f}-{max(pw(q,'S2') for q in B3P):.2f} at 13 planted shared numbers on the four B1 splits against B3, and S1 has {min(pw(q,'S1') for q in B3P):.2f}-{max(pw(q,'S1') for q in B3P):.2f}. A z of -0.4 or +1 from S2 does not rule out the spike M7 saw.
3. **Split.** B1 whole ~ B3 (holarchic's split, as far as it can be told) gives S1 z {R['B1~B3']['stats']['S1']['z']:+.2f}, below the frozen threshold {R['B1~B3']['stats']['S1']['threshold_z']:.2f}; the excess is in part 2 (B1 part 1 carries a smaller excess, {R['B1_part1~B3']['stats']['S1']['observed'] - R['B1_part1~B3']['stats']['S1']['null_mean']:+.1f}), so M7's z = +3.3 needed the part-2 split. Both are the same data: the whole's excess ({R['B1~B3']['stats']['S1']['observed'] - R['B1~B3']['stats']['S1']['null_mean']:+.1f}) is that of part 2 ({R[k]['stats']['S1']['observed'] - R[k]['stats']['S1']['null_mean']:+.1f}) with a wider null.
4. **Null.** The shift null decouples letters: a shifted number decodes to a different letter. Two independent ciphers that both use the Declaration have letter-constrained choices and so overlap more than the shift null predicts (D1). With letter-preserving independent negatives the S1 z for B1 part 2 ~ B3 averages {D[k]['by_W']['25']['S1']['z_mean']:+.2f} (W = 25), and its own 99% threshold is {D[k]['thr_D1']['S1']:.2f}. M7's z may therefore have been computed against a null that is too lenient for this question. This was found after the real pass (D1), so it is a caveat and not part of the frozen band.

## Post-hoc diagnostic D1 (not frozen; run after the real pass; not used for bands)

Letter-preserving negatives: every distinct number of each cipher is moved to a different position with the same Declaration initial within +-W (W = 25, 50), so letter content and regional density are kept and exact identity is destroyed. 1,000 draws per pair and W; the threshold is the larger 99th percentile over W; power at E = 13 uses 300 plants per W on this base.

{dt}

Under this null no real pair exceeds its own threshold for S1, including the same-worksheet pair B2 ~ B1 part 1. The negatives are a modeling choice, not a measurement of how Beale chose numbers; their message is that the shift-null z of +3.3 is not by itself strong evidence of a common key or table.

## Deviations and caveats

- holarchic's Jaccard could not be reproduced; the S2, S3 and S3b definitions are the plausible readings. The brief's S3 (label permutation of the sets) is degenerate under a one-letter-per-number key; S3b was added at design time, before the freeze commit.
- `beale/m7_quick.py` computes the shift overlap without the 30-1000 restriction (z {R[k]['stats']['S1u']['z']:+.2f}, 125 shared) while the M7 report quotes the restricted values (104, 86.4 +- 5.3, z +3.3). Both are carried (S1u and S1); `m7_quick.py` is untouched. S1p (cut after the shift) gives z {R[k]['stats']['S1p']['z']:+.2f}.
- The frozen negatives keep the number of distinct numbers and local density but not letter content (see D1). The threshold is a statement about that null only.
- Plants are absolute (E = 6.5, 13, 26 shared numbers) for every pair, not scaled to pair size; they copy numbers without regard to letter.
- Only distinct number sets enter any statistic; multiplicities and order are not used.
- M7's values for the five pairs and holarchic's -0.4 were known before the design; thresholds and power come from negatives only.
- `data/derived/` is untracked; `frozen.json` was added with `git add -f` so the freeze commit carries it.
- Real-pass margins over thresholds are small (S1 on part 2: {R[k]['stats']['S1']['z'] - R[k]['stats']['S1']['threshold_z']:.2f}); the threshold is a 99th percentile of 1,000 draws per w and moves by about that much between seeds.

## What would change the verdict

- holarchic's own Jaccard code (to confirm which reading gives -0.4).
- A null built from independent encoders of English plaintext through the Declaration, with homophone-choice habits fitted on B2 (the one cipher whose plaintext is known), to replace both the shift null and D1. With that null, a z of +3.3 on B1 part 2 ~ B3 could be settled one way or the other.
- A statistic with power of 0.80 or more at 13 planted shared numbers on a 314-number split (S1 reaches {pw(k,'S1'):.2f}); more B1-like and B3-like ciphers would be needed, which do not exist.
"""
    (ROOT / "results/homophone_overlap.md").write_text(txt)
    js = {"status": "done", "date": real["scored_at"][:10], "band_H119": "too weak to decide",
          "frozen": fr, "real": R, "post_hoc_D1": dg, "key_length": KEYLEN,
          "nearest_to_holarchic": {s_: R["B1~B3"]["stats"][s_]["z"] for s_ in ("S2", "S2r", "S3", "S3b")}}
    REPORT_JSON.write_text(json.dumps(js, indent=1))
    print("wrote results/homophone_overlap.{md,json}")


def cmd_real():
    if not FROZEN.exists():
        sys.exit("frozen.json missing: run controls and freeze first")
    if not _git_clean(FROZEN):
        sys.exit("frozen.json is not committed (or changed since): commit the freeze before scoring the real ciphers")
    fr = json.loads(FROZEN.read_text())
    out = {"scored_at": time.strftime("%F %T %z"), "frozen_at": fr["frozen_at"], "pairs": real_pairs(fr)}
    (OUTD / "real.json").write_text(json.dumps(out, indent=1))
    print("wrote", OUTD / "real.json")


if __name__ == "__main__":
    {"controls": cmd_controls, "freeze": cmd_freeze, "real": cmd_real, "prereg": cmd_prereg_report, "diag": cmd_diag, "report": cmd_report}[sys.argv[1]]()
