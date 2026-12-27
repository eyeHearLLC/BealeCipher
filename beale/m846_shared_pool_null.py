"""M8.46 (ledger H264): shared numbers between B1 part 2 and B3 against nulls of independent encoders.

M7 section 8 found that B1 part 2 and B3 share 104 distinct numbers (30-1000) against 86.4 +- 5.3 under a +-1..20
shift null (z +3.34); M8.28 (beale/m828_homophone_overlap.py) showed the excess is borderline. A shift null decouples
letters, so it may be too lenient for two ciphers that both use the Declaration. This module replaces the shift null
by simulated pairs of independent encoders, each fitted to its own cipher, and reads the real pair against them.

Nulls
  N1  two independent fabricators: the F model of b3_fabrication_model, one with its posterior fitted to B3 (n = 618),
      one with its b1p2 posterior fitted to B1[206:] (n = 314). No key, no letters.
  N2  two independent genuine table encoders (G_table) on ONE shared key, Beale's Declaration numbering (1312 words),
      one fitted to B3, one to B1[206:]. English and names-list plaintexts are mixed 50:50 per encoder. The primary N2
      uses G_table posteriors refitted with the key length pinned to 1312 (rejection ABC on the b3 FIT statistics,
      the same priors for every other parameter, 1,000,000 prior draws, the 500 nearest); N2o (sensitivity) uses
      the original IS posteriors of b3_fabrication_model with L overridden to 1312; N2E and N2N are N2 with English
      only / names only.
Statistics (computed by the functions of m828_homophone_overlap; A = the B1-part-2-like cipher, B = the B3-like one)
  S1  distinct numbers 30-1000 shared (raw count) and z against the +-1..20 shift null (M7 / M8.28 definition);
  S2  per-letter Jaccard under Beale's numbering, raw and z against the shift null.
  Primary variant per statistic (raw or z) is chosen on the planted controls only, by the rule in freeze().
Controls
  planted shared pool: m ~ Poisson(E) numbers of A copied into B (m828.plant), E = 6.5, 13, 26;
  reference positive: B2 simulated as a genuine table encoder with B2's habits (ABC-fitted) against a fabricator-like
  part 1 (b1_fabrication_model's generator) that takes the simulated B2's homophones w.p. q = 0.6; its null is q = 0.

    .venv/bin/python -m beale.m846_shared_pool_null prep                # posteriors, pinned refits, B2 habits
    .venv/bin/python -m beale.m846_shared_pool_null controls [i n]      # nulls, plants, references (resumable; part i of n)
    .venv/bin/python -m beale.m846_shared_pool_null freeze              # frozen.json + pre-registration section
    .venv/bin/python -m beale.m846_shared_pool_null real                # refuses unless frozen.json is committed unchanged
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import hashlib  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
from numba import njit, prange  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import b1_fabrication_model as BF  # noqa: E402
from beale import b3_fabrication_model as B  # noqa: E402
from beale import m828_homophone_overlap as M  # noqa: E402
from beale import stats as S  # noqa: E402

OUTD = ROOT / "data/derived/shared_pool_null"
CH = OUTD / "chunks"
FROZEN = OUTD / "frozen.json"
RUNLOG = OUTD / "run.log"
REPORT_JSON = ROOT / "results/shared_pool_null.json"
REPORT_MD = ROOT / "results/shared_pool_null.md"
KEYLEN = 1312
ALPHA_FAMILY, N_TESTS = 0.01, 4
ALPHA_TEST = ALPHA_FAMILY / N_TESTS
EXCESS = (6.5, 13.0, 26.0)
CHUNK = 5000
LET, _ = S.load_doi()
DOIKEY = np.array([ord(LET[n]) - 97 for n in range(1, KEYLEN + 1)], np.int8)
COLS = ["S1_z", "S1", "S1_null_mean", "S1_null_sd", "S2_z", "S2", "S2_null_mean", "S2_null_sd", "nA", "nB", "planted",
        "S1L_z", "S1L_null_mean", "S1L_null_sd"]
CI = {c: i for i, c in enumerate(COLS)}
STATV = ["S1_raw", "S1_z", "S2_raw", "S2_z", "S1L_z"]  # S1L_z is secondary: not in the family of four tests, no band
STATCOL = {"S1_raw": "S1", "S1_z": "S1_z", "S2_raw": "S2", "S2_z": "S2_z", "S1L_z": "S1L_z"}
W_L, N_L = 25, 60

TAGS = {"B3": dict(c=B.B3, n=618, n_ref=300_000, n_is=300_000, lmax=2000, json="B3"),
        "B1P2": dict(c=B.B1P2, n=314, n_ref=150_000, n_is=150_000, lmax=3500, json="B1_part2")}
PIN_N, PIN_K = 1_000_000, 500
B2_N, B2_K = 400_000, 1_000


def log(msg):
    OUTD.mkdir(parents=True, exist_ok=True)
    with open(RUNLOG, "a") as fh:
        fh.write(f"{time.strftime('%F %T')} {msg}\n")
    print(msg, flush=True)


# ------------------------------------------------------------------------------------- posteriors
def is_posterior(tag, models=("F", "G_table_E", "G_table_N"), eps_primary=2.5):
    """The posterior of b3_fabrication_model.analyze_target, rebuilt from its cached importance-sampling draws:
    draws within eps_primary (widened by 0.25 while ESS < 100, as in the original) with their IS weights."""
    t = TAGS[tag]
    obs = B.stat_vec(np.asarray(t["c"], np.int64))
    tables = {m: B.build_table(m, t["n_ref"], t["n"], seed=1000 + 17 * list(B.MODELS).index(m), Lmax=t["lmax"], tag=tag)
              for m in B.MAIN}
    abc = B.Abc(tables, obs, B.FIT_IDX)
    out = {}
    for m in models:
        U, TH, X, w = B.is_draws(m, tables[m][0][:10], t["n_is"], t["n"], t["lmax"], tag,
                                 seed=5000 + 17 * list(B.MODELS).index(m), abc=abc, obs=obs)
        D = abc.dist_X(X, obs)
        eps = eps_primary
        acc = np.where(D < eps)[0]
        while (len(acc) == 0 or B.is_evidence(D, w, eps)[3] < 100) and eps < 6:
            eps += 0.25
            acc = np.where(D < eps)[0]
        out[m] = dict(TH=TH[acc], w=w[acc] / w[acc].sum(), eps=eps, n_acc=len(acc), ess=B.is_evidence(D, w, eps)[3])
    return out


def sim_table_doi(TH, n, rng, pl):
    """G_table sequences on the Declaration key (L = 1312), plaintext 'E' (English windows) or 'N' (names lists)."""
    k = len(TH)
    TH = np.ascontiguousarray(TH, np.float64).copy()
    TH[:, 0] = KEYLEN
    seeds = rng.integers(1, 2**31 - 1, k).astype(np.int64)
    if pl == "E":
        plain, p0 = B.ENG, rng.integers(0, len(B.ENG) - n - 1, k)
    else:
        plain, p0 = B.NAMES, rng.integers(0, B.N_LISTS, k) * B.NMAX
    return B.run_seqs(2, n, TH, seeds, DOIKEY, np.zeros(k, np.int64), plain, p0.astype(np.int64))


def pinned_refit(tag, pl, N=PIN_N, k=PIN_K, seed=0):
    """Rejection ABC for G_table with L pinned to 1312 on the Declaration key: same priors for the other parameters,
    same FIT statistics and local scaling as b3_fabrication_model.Abc; the k nearest draws are the posterior."""
    f = OUTD / f"pinned_{tag}_{pl}.npz"
    if f.exists():
        d = np.load(f)
        return d["TH"], d["d"]
    t = TAGS[tag]
    n = t["n"]
    rng = np.random.default_rng(seed)
    U = rng.random((N, 8))
    TH = B.from_unit("table", U, 2000)
    TH[:, 0] = KEYLEN
    X = np.empty((N, B.NST), np.float32)
    for b in range(0, N, 50_000):
        sl = slice(b, min(b + 50_000, N))
        kk = len(TH[sl])
        seeds = rng.integers(1, 2**31 - 1, kk).astype(np.int64)
        if pl == "E":
            plain, p0 = B.ENG, rng.integers(0, len(B.ENG) - n - 1, kk)
        else:
            plain, p0 = B.NAMES, rng.integers(0, B.N_LISTS, kk) * B.NMAX
        X[sl] = np.nan_to_num(B.run_stats(2, n, np.ascontiguousarray(TH[sl]), seeds, DOIKEY, np.zeros(kk, np.int64),
                                          plain, p0.astype(np.int64)), nan=0.0, posinf=0.0, neginf=0.0)
    obs = B.stat_vec(np.asarray(t["c"], np.int64))
    abc = B.Abc({"T": (U, TH, X)}, obs, B.FIT_IDX)
    d = abc.dist(obs)
    idx = np.argsort(d)[:k]
    np.savez_compressed(f, TH=TH[idx], d=d[idx])
    return TH[idx], d[idx]


@njit(cache=True)
def sim_table_mu(n, th, key, k0, plain, p0, seed, out):
    """b3_fabrication_model.sim_table with one added habit, B2's marker preference (M3's G_table): positions that are
    multiples of 10 get weight mu in the rank-weighted choice. th = [L, gamma, p_s1, p_s2, tau, dmin, a_rec, a10, mu]."""
    L = int(th[0])
    gam = th[1]
    ps1 = th[2]
    ps2 = th[3]
    ich = int(th[4] * n)
    dmin = int(th[5])
    arec = th[6]
    a10 = th[7]
    mu = th[8]
    np.random.seed(seed)
    cnt = np.zeros(26, np.int64)
    for p in range(L):
        cnt[key[k0 + p]] += 1
    sub = B._subst(cnt)
    off = np.zeros(27, np.int64)
    for c in range(26):
        off[c + 1] = off[c] + cnt[c]
    P = np.empty(L, np.int64)
    idx = off[:26].copy()
    for p in range(1, L + 1):
        c = key[k0 + p - 1]
        P[idx[c]] = p
        idx[c] += 1
    CW = np.empty(L)
    for c in range(26):
        acc = 0.0
        for r in range(cnt[c]):
            acc += np.exp(-gam * r) * (mu if P[off[c] + r] % 10 == 0 else 1.0)
            CW[off[c] + r] = acc
    pos = 0
    for i in range(n):
        ch = sub[plain[p0 + i]]
        a = off[ch]
        b = off[ch + 1]
        ps = ps1 if i < ich else ps2
        y = -1
        if i > 0 and np.random.random() < ps:
            j = B._bsearch_right(P, a, b, pos + dmin)
            while j < b:
                if B._habits_ok(out, i, P[j], a10, arec):
                    y = P[j]
                    break
                j += 1
        if y < 0:
            tot = CW[b - 1]
            cand = P[a]
            for _ in range(30):
                u = np.random.random() * tot
                j = B._bsearch_left(CW, a, b, u)
                if j >= b:
                    j = b - 1
                cand = P[j]
                if cand != pos and B._habits_ok(out, i, cand, a10, arec):
                    y = cand
                    break
            if y < 0:
                y = cand
        out[i] = y
        pos = y


@njit(parallel=True, cache=True)
def run_seqs_mu(n, TH, seeds, key, k0s, plain, p0s):
    Bn = TH.shape[0]
    X = np.zeros((Bn, n), np.int64)
    for b in prange(Bn):
        out = np.zeros(n, np.int64)
        sim_table_mu(n, TH[b], key, k0s[b], plain, p0s[b], seeds[b], out)
        X[b] = out
    return X


@njit(parallel=True, cache=True)
def run_stats_mu(n, TH, seeds, key, k0s, plain, p0s):
    Bn = TH.shape[0]
    Sx = np.empty((Bn, B.NST))
    for b in prange(Bn):
        out = np.zeros(n, np.int64)
        sim_table_mu(n, TH[b], key, k0s[b], plain, p0s[b], seeds[b], out)
        Sx[b] = B.stat_vec(out)
    return Sx


def b2_habits(seed=2):
    """B2's own habits as a genuine table encoder on the Declaration key: the rank-weighted choice of G_table with M3's
    marker weight mu (B2 favors words 10, 20, 30...), no sequential habit (p_s = 0), recency, round-number and minimum-step
    habits. Rejection ABC on gamma (log-U 0.005..1), mu (log-U 1..10), dmin (U{0..10}), a_rec and a10 (U 0..1) with the
    b3 FIT statistics at n = 763; the 1,000 nearest of 400,000 draws."""
    f = OUTD / "b2_habits.npz"
    if f.exists():
        d = np.load(f)
        return d["TH"], d["d"]
    c2 = np.array(S.load_ciphers()["B2"], np.int64)
    n = len(c2)
    rng = np.random.default_rng(seed)
    U = rng.random((B2_N, 5))
    TH = np.zeros((B2_N, 9))
    TH[:, 0] = KEYLEN
    TH[:, 1] = np.exp(np.log(0.005) + U[:, 0] * (np.log(1.0) - np.log(0.005)))
    TH[:, 4] = 0.5
    TH[:, 5] = np.floor(U[:, 1] * 11)
    TH[:, 6] = U[:, 2]
    TH[:, 7] = U[:, 3]
    TH[:, 8] = np.exp(U[:, 4] * np.log(10.0))
    X = np.empty((B2_N, B.NST), np.float32)
    for b in range(0, B2_N, 50_000):
        sl = slice(b, b + 50_000)
        kk = len(TH[sl])
        seeds = rng.integers(1, 2**31 - 1, kk).astype(np.int64)
        X[sl] = np.nan_to_num(run_stats_mu(n, np.ascontiguousarray(TH[sl]), seeds, DOIKEY, np.zeros(kk, np.int64), B.ENG,
                                           rng.integers(0, len(B.ENG) - n - 1, kk).astype(np.int64)),
                              nan=0.0, posinf=0.0, neginf=0.0)
    obs = B.stat_vec(c2)
    abc = B.Abc({"T": (U, TH, X)}, obs, B.FIT_IDX)
    d = abc.dist(obs)
    idx = np.argsort(d)[:B2_K]
    np.savez_compressed(f, TH=TH[idx], d=d[idx])
    return TH[idx], d[idx]


_POST = {}


def post(tag):
    if tag not in _POST:
        f = OUTD / f"is_post_{tag}.npz"
        if f.exists():
            d = np.load(f)
            _POST[tag] = {m: dict(TH=d[f"{m}__TH"], w=d[f"{m}__w"], eps=float(d[f"{m}__eps"]), n_acc=int(d[f"{m}__n"]),
                                  ess=float(d[f"{m}__ess"])) for m in ("F", "G_table_E", "G_table_N")}
        else:
            p = is_posterior(tag)
            arrs = {}
            for m, dd in p.items():
                arrs.update({f"{m}__TH": dd["TH"], f"{m}__w": dd["w"], f"{m}__eps": np.array(dd["eps"]),
                             f"{m}__n": np.array(dd["n_acc"]), f"{m}__ess": np.array(dd["ess"])})
            np.savez_compressed(f, **arrs)
            _POST[tag] = p
    return _POST[tag]


# ------------------------------------------------------------------------------------- simulators of one cipher
def _pick(p, k, rng):
    return p["TH"][rng.choice(len(p["w"]), k, p=p["w"])].copy()


def sim_F(tag, n):
    def f(rng, k):
        return B.simulate_stats("F", _pick(post(tag)["F"], k, rng), rng, n, seqs=True)
    return f


def sim_Gt(tag, n, mode):
    """mode: pin_mix / pin_E / pin_N (pinned refits) or ov_mix (original IS posteriors, L overridden)."""
    def f(rng, k):
        out = np.zeros((k, n), np.int64)
        if mode.endswith("E"):
            isn = np.zeros(k, bool)
        elif mode.endswith("N"):
            isn = np.ones(k, bool)
        else:
            isn = rng.random(k) < 0.5
        for pl, mask in (("E", ~isn), ("N", isn)):
            kk = int(mask.sum())
            if kk == 0:
                continue
            if mode.startswith("pin"):
                TH0, _d = pinned_refit(tag, pl)
                TH = TH0[rng.integers(0, len(TH0), kk)]
            else:
                TH = _pick(post(tag)["G_table_" + pl], kk, rng)
            out[mask] = sim_table_doi(TH, n, rng, pl)
        return out
    return f


def sim_B2(n=763):
    def f(rng, k):
        TH0, _d = b2_habits()
        TH = np.ascontiguousarray(TH0[rng.integers(0, len(TH0), k)], np.float64)
        seeds = rng.integers(1, 2**31 - 1, k).astype(np.int64)
        return run_seqs_mu(n, TH, seeds, DOIKEY, np.zeros(k, np.int64), B.ENG,
                           rng.integers(0, len(B.ENG) - n - 1, k).astype(np.int64))
    return f


# the fabricator-like part 1 of b1_fabrication_model (alphabet walk; B2 homophones w.p. q), B2 side simulated
_FITTED = json.loads((ROOT / "results/B1_fabrication_model.json").read_text())["fitted"]
_LETS = list(BF.LET)
_PCUM = np.cumsum(BF.PINIT)
_POS = {c: np.array(v, np.int64) for c, v in BF.POS.items()}
_BIG = np.array(BF.BIG, np.int64)
LETTER_OF = M.LETTER


def _pickletter(u):
    return _LETS[min(int(np.searchsorted(_PCUM, u)), len(_LETS) - 1)]


def part1_one(rng, n, b2_numbers, q):
    """Same generator as b1_fabrication_model.simulate (a, s, r fitted there); the B2 homophones are those of the
    simulated B2 (its distinct numbers by Declaration letter) instead of the real B2's."""
    a, s, r = _FITTED["a_next_letter"], _FITTED["s_same_letter"], _FITTED["r_big_number"]
    b2h = {}
    lets = LETTER_OF[b2_numbers]
    for c in range(26):
        sel = b2_numbers[lets == c]
        if len(sel):
            b2h[chr(97 + c)] = sel
    U = rng.random((n, 6))
    out = np.empty(n, np.int64)
    cur = _pickletter(rng.random())
    for i in range(n):
        u = U[i, 0]
        if u < a:
            nxt = chr(ord(cur) + 1)
            cur = nxt if nxt in _POS else _pickletter(U[i, 1])
        elif u >= a + s:
            cur = _pickletter(U[i, 1])
        if U[i, 2] < r:
            out[i] = _BIG[int(U[i, 3] * len(_BIG))]
            continue
        h = b2h.get(cur)
        if h is not None and U[i, 4] < q:
            out[i] = h[int(U[i, 5] * len(h))]
        else:
            p = _POS[cur]
            out[i] = p[int(U[i, 5] * len(p))]
    return out


def joint_worksheet(q, n_b2=763, n1=206):
    sb2 = sim_B2(n_b2)

    def g(rng, k):
        A = sb2(rng, k)
        Bm = np.empty((k, n1), np.int64)
        for i in range(k):
            Bm[i] = part1_one(rng, n1, M.distinct(A[i]), q)
        return A, Bm
    return g


def indep(simA, simB):
    return lambda rng, k: (simA(rng, k), simB(rng, k))


# ------------------------------------------------------------------------------------- designs
def designs():
    D = {}
    F = sim_F
    D["N1"] = (indep(F("B1P2", 314), F("B3", 618)), 200_000, None)
    for nm, mode in (("N2", "pin_mix"), ("N2E", "pin_E"), ("N2N", "pin_N"), ("N2o", "ov_mix")):
        D[nm] = (indep(sim_Gt("B1P2", 314, mode), sim_Gt("B3", 618, mode)), 200_000 if nm == "N2" else 50_000, None)
    for nm in ("N1", "N2"):
        for e in EXCESS:
            D[f"{nm}_E{e:g}"] = (D[nm][0], 50_000, e)
    for nm in ("N2E", "N2N", "N2o"):
        D[f"{nm}_E13"] = (D[nm][0], 20_000, 13.0)
    # references: the nulls of the other pairs (A = the first cipher of the pair name)
    D["R207_N1"] = (indep(F("B1P2", 313), F("B3", 618)), 50_000, None)
    D["R207_N2"] = (indep(sim_Gt("B1P2", 313, "pin_mix"), sim_Gt("B3", 618, "pin_mix")), 50_000, None)
    D["Rp1B3_N1"] = (indep(F("B1P2", 206), F("B3", 618)), 50_000, None)
    D["Rp1B3_N2"] = (indep(sim_Gt("B1P2", 206, "pin_mix"), sim_Gt("B3", 618, "pin_mix")), 50_000, None)
    D["RB2B3_N1"] = (indep(sim_B2(), F("B3", 618)), 50_000, None)
    D["RB2B3_N2"] = (indep(sim_B2(), sim_Gt("B3", 618, "pin_mix")), 50_000, None)
    D["RB2p1_N1"] = (indep(sim_B2(), F("B1P2", 206)), 50_000, None)
    D["RB2p1_N2"] = (indep(sim_B2(), sim_Gt("B1P2", 206, "pin_mix")), 50_000, None)
    D["W0"] = (joint_worksheet(0.0), 50_000, None)
    D["W"] = (joint_worksheet(0.6), 50_000, None)
    return D


# ------------------------------------------------------------------------------------- statistics
# S1L (secondary, a pre-registered version of M8.28's post hoc D1): z of the shared count (30-1000) against a
# letter-preserving null in which every number of A moves to a uniformly chosen other Declaration position with the same
# initial within +-25 (60 draws; numbers with no such position stay)
_START = np.zeros(KEYLEN + 2, np.int64)
_CNT = np.zeros(KEYLEN + 2, np.int64)
_FLAT = []
for _p in range(1, KEYLEN + 1):
    _c = [q for q in range(max(1, _p - W_L), min(KEYLEN, _p + W_L) + 1) if q != _p and LETTER_OF[q] == LETTER_OF[_p]]
    _START[_p], _CNT[_p] = len(_FLAT), len(_c)
    _FLAT.extend(_c)
_FLAT = np.array(_FLAT, np.int64)


def s1l(a, b, rng):
    A, Bw = M.window(a, 30, 1000), M.window(b, 30, 1000)
    Bi = np.zeros(M.M, bool)
    Bi[Bw] = True
    obs = int(Bi[A].sum())
    cnt = _CNT[A]
    pick = _START[A][None, :] + np.floor(rng.random((N_L, len(A))) * cnt[None, :]).astype(np.int64)
    newp = np.where(cnt[None, :] > 0, _FLAT[np.minimum(pick, len(_FLAT) - 1)], A[None, :])
    inw = (newp >= 30) & (newp <= 1000)
    sh = (Bi[np.where(inw, newp, 0)] & inw).sum(1)
    return (obs - sh.mean()) / max(sh.std(), 0.5), float(sh.mean()), float(sh.std())


def pair_rows(A, Bm, rng, plant_E=None):
    out = np.zeros((len(A), len(COLS)))
    for i in range(len(A)):
        a, b = M.distinct(A[i]), M.distinct(Bm[i])
        m = 0
        if plant_E:
            b, m = M.plant(a, b, plant_E, rng)
        z1, o1, m1, s1 = M.s1(a, b, "pre")
        z2, o2, m2, s2 = M.s2(a, b, 1, KEYLEN)
        zl, ml, sl = s1l(a, b, rng)
        out[i] = (z1, o1, m1, s1, z2, o2, m2, s2, len(a), len(b), m, zl, ml, sl)
    return out


def run_design(name, spec, did):
    gen, n_pairs, plant_E = spec
    n_ch = -(-n_pairs // CHUNK)
    CH.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for c in range(n_ch):
        f = CH / f"{name}_{c:04d}.npy"
        if f.exists():
            continue
        k = min(CHUNK, n_pairs - c * CHUNK)
        rng = np.random.default_rng([846, did, c])
        A, Bm = gen(rng, k)
        rows = pair_rows(A, Bm, rng, plant_E)
        np.save(f, rows)
    log(f"design {name}: {n_pairs} pairs done ({time.time() - t0:.0f}s)")


def load_design(name, n_pairs):
    n_ch = -(-n_pairs // CHUNK)
    return np.concatenate([np.load(CH / f"{name}_{c:04d}.npy") for c in range(n_ch)])


def prep():
    OUTD.mkdir(parents=True, exist_ok=True)
    for tag in TAGS:
        p = post(tag)
        log(f"IS posterior {tag}: " + ", ".join(f"{m} eps {v['eps']} n {v['n_acc']} ESS {v['ess']:.0f}" for m, v in p.items()))
        for pl in ("E", "N"):
            TH, d = pinned_refit(tag, pl, seed=int(1e4 * (tag == "B3") + 100 * (pl == "E")) + 7)
            log(f"pinned refit {tag} G_table_{pl}: nearest {PIN_K} of {PIN_N}, distance 0/50/100% = "
                f"{d[0]:.2f} {d[len(d) // 2]:.2f} {d[-1]:.2f}; gamma median {np.median(TH[:, 1]):.3f}")
    TH, d = b2_habits()
    log(f"B2 habits: nearest {B2_K} of {B2_N}; distance {d[0]:.2f} .. {d[-1]:.2f}; gamma median {np.median(TH[:, 1]):.3f}, "
        f"mu {np.median(TH[:, 8]):.2f}, dmin {np.median(TH[:, 5]):.0f}, a_rec {np.median(TH[:, 6]):.2f}, a10 {np.median(TH[:, 7]):.2f}")


def cmd_controls(part=0, nparts=1):
    D = designs()
    for did, (name, spec) in enumerate(D.items()):
        if did % nparts != part:
            continue
        run_design(name, spec, did)


# ------------------------------------------------------------------------------------- adequacy of the nulls
def cmd_adequacy(nrep=1000):
    """How well each simulator reproduces the cipher it was fitted to: two-sided posterior-predictive p for the 10 FIT
    statistics (b3_fabrication_model's definitions) and the share of the 33 statistics with p < 0.05."""
    f = OUTD / "adequacy.json"
    res = {}
    rng = np.random.default_rng(8460)
    sims = {"F": lambda tag, n: sim_F(tag, n), "G_table_pinned_mix": lambda tag, n: sim_Gt(tag, n, "pin_mix"),
            "G_table_override_mix": lambda tag, n: sim_Gt(tag, n, "ov_mix")}
    for tag, t in TAGS.items():
        obs = B.stat_vec(np.asarray(t["c"], np.int64))
        for nm, mk in sims.items():
            seqs = mk(tag, t["n"])(rng, nrep)
            R = np.nan_to_num(np.array([B.stat_vec(x) for x in seqs]))
            pv = B.ppc_pvalues(obs, R)
            res[f"{tag}/{nm}"] = {"fit_p": {s: round(pv[s]["p_two_sided"], 3) for s in B.FIT_STATS},
                                  "n_fit_p_below_0.05": int(sum(pv[s]["p_two_sided"] < 0.05 for s in B.FIT_STATS)),
                                  "n_held_p_below_0.05": int(sum(pv[s]["p_two_sided"] < 0.05 for s in B.HELD_STATS)),
                                  "distinct_mean_sd": [float(np.mean([len(set(map(int, x))) for x in seqs])),
                                                       float(np.std([len(set(map(int, x))) for x in seqs]))],
                                  "distinct_real": len(set(map(int, t["c"])))}
    # B2 habits
    c2 = np.array(S.load_ciphers()["B2"], np.int64)
    seqs = sim_B2()(rng, nrep)
    R = np.nan_to_num(np.array([B.stat_vec(x) for x in seqs]))
    pv = B.ppc_pvalues(B.stat_vec(c2), R)
    res["B2/table_with_marker_weight"] = {"fit_p": {s: round(pv[s]["p_two_sided"], 3) for s in B.FIT_STATS},
                                          "n_fit_p_below_0.05": int(sum(pv[s]["p_two_sided"] < 0.05 for s in B.FIT_STATS)),
                                          "n_held_p_below_0.05": int(sum(pv[s]["p_two_sided"] < 0.05 for s in B.HELD_STATS)),
                                          "distinct_mean_sd": [float(np.mean([len(set(map(int, x))) for x in seqs])),
                                                               float(np.std([len(set(map(int, x))) for x in seqs]))],
                                          "distinct_real": len(set(map(int, c2)))}
    f.write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        log(f"adequacy {k}: FIT p<0.05 {v['n_fit_p_below_0.05']}/10, held p<0.05 {v['n_held_p_below_0.05']}/23, distinct sim {v['distinct_mean_sd'][0]:.0f}+-{v['distinct_mean_sd'][1]:.0f} real {v['distinct_real']}")


# ------------------------------------------------------------------------------------- freeze
def q_hi(x, alpha):
    x = np.sort(np.asarray(x, float))
    return float(x[int(np.ceil((1 - alpha) * len(x))) - 1])


def band_of(p):
    return "closed" if p >= 0.8 else "evidence against" if p >= 0.5 else "too weak to decide"


def collect(D):
    return {n: load_design(n, s[1]) for n, s in D.items()}


def freeze_numbers(R):
    """Thresholds, null summaries, power, primary variants. Everything here is computed from simulated pairs only."""
    thr, summ = {}, {}
    nulls = [n for n in R if not (n.endswith(("_E6.5", "_E13", "_E26")))]
    for n in nulls:
        thr[n] = {v: q_hi(R[n][:, CI[STATCOL[v]]], ALPHA_TEST) for v in STATV}
        summ[n] = {v: [float(R[n][:, CI[STATCOL[v]]].mean()), float(R[n][:, CI[STATCOL[v]]].std())] for v in STATV}
        summ[n]["n_pairs"] = int(len(R[n]))
        summ[n]["distinct_A_mean_sd"] = [float(R[n][:, CI["nA"]].mean()), float(R[n][:, CI["nA"]].std())]
        summ[n]["distinct_B_mean_sd"] = [float(R[n][:, CI["nB"]].mean()), float(R[n][:, CI["nB"]].std())]
    power = {}
    for base in ("N1", "N2", "N2E", "N2N", "N2o"):
        power[base] = {}
        for e in EXCESS:
            key = f"{base}_E{e:g}"
            if key not in R:
                continue
            X = R[key]
            power[base][f"{e:g}"] = {v: float((X[:, CI[STATCOL[v]]] > thr[base][v]).mean()) for v in STATV}
            power[base][f"{e:g}"]["mean_planted"] = float(X[:, CI["planted"]].mean())
    # primary variant per statistic: the one with the larger mean power at E = 13 over N1 and N2 (ties: raw)
    prim = {}
    for s in ("S1", "S2"):
        pr = np.mean([power[b]["13"][f"{s}_raw"] for b in ("N1", "N2")])
        pz = np.mean([power[b]["13"][f"{s}_z"] for b in ("N1", "N2")])
        prim[s] = {"raw_mean_power_E13": float(pr), "z_mean_power_E13": float(pz), "primary": "z" if pz > pr else "raw"}
    # union (either primary statistic above its threshold) power
    for base in power:
        for e, d in power[base].items():
            X = R[f"{base}_E{e}"]
            hit = np.zeros(len(X), bool)
            for s in ("S1", "S2"):
                v = f"{s}_{prim[s]['primary']}"
                hit |= X[:, CI[STATCOL[v]]] > thr[base][v]
            d["union_primary"] = float(hit.mean())
    # size check of the union rule on the nulls themselves (should be <= alpha_family over the 4 tests)
    size = {}
    for n in nulls:
        hit = np.zeros(len(R[n]), bool)
        for s in ("S1", "S2"):
            v = f"{s}_{prim[s]['primary']}"
            hit |= R[n][:, CI[STATCOL[v]]] > thr[n][v]
        size[n] = float(hit.mean())
    # reference positive: worksheet pair, q = 0.6 against q = 0
    ref = {"null_W0_threshold": thr["W0"], "power_q0.6": {v: float((R["W"][:, CI[STATCOL[v]]] > thr["W0"][v]).mean()) for v in STATV},
           "null_W0_mean_sd": summ["W0"], "W_mean_sd": {v: [float(R["W"][:, CI[STATCOL[v]]].mean()), float(R["W"][:, CI[STATCOL[v]]].std())] for v in STATV}}
    hit = np.zeros(len(R["W"]), bool)
    for s in ("S1", "S2"):
        v = f"{s}_{prim[s]['primary']}"
        hit |= R["W"][:, CI[STATCOL[v]]] > thr["W0"][v]
    ref["power_q0.6_union_primary"] = float(hit.mean())
    return thr, summ, power, prim, size, ref


def prereg_text(fr, sha):
    thr, summ, power = fr["thresholds"], fr["null_summary"], fr["power"]
    prim = fr["primary_variant"]

    def row(n, v):
        return f"{summ[n][v][0]:.3f} +- {summ[n][v][1]:.3f}"
    L = []
    L.append(f"## Pre-registration (frozen {fr['frozen_at']}, before the real B1 part 2 ~ B3 pair or any reference pair was scored under these nulls)")
    L.append("")
    L.append(f"`data/derived/shared_pool_null/frozen.json` (git blob sha1 `{sha}`; committed with `git add -f`, because `data/derived/` is untracked). "
             f"The commit that carries it is the freeze commit in `git log`.")
    L.append("")
    L.append("**What was seen before this design.** M7 section 8 and M8.28: the real pair's S1 (104 shared against 86.4 +- 5.3, z +3.34), "
             "S2 (0.333 against 0.300 +- 0.034, z +0.95), the other seven pairs' values, the letter-preserving diagnostic D1 (p = 0.09 / 0.02), "
             "and the fitted posteriors of `results/B3_fabrication_model.md`. No statistic was computed on a real pair under the new nulls until this section was committed; "
             "the copy of the statistics was checked once on the real pair (S1 = 104 against 86.4 +- 5.3; S2 = 0.333 against 0.300 +- 0.034), which are the M8.28 values.")
    L.append("")
    L.append(f"**Family and threshold.** Two nulls (N1, N2) times two statistics (S1, S2) = {N_TESTS} tests at family-wise alpha = {ALPHA_FAMILY}, "
             f"Bonferroni: each test at {ALPHA_TEST}; the threshold of a statistic under a null is its {1 - ALPHA_TEST:.4f} quantile over that null's simulated pairs "
             f"(N1 {summ['N1']['n_pairs']}, N2 {summ['N2']['n_pairs']} pairs). A real pair *exceeds* the threshold when its statistic is strictly larger. "
             f"The raw and the z version of each statistic are both computed; the primary version of each is the one with the larger mean power at E = 13 over N1 and N2 on the planted controls "
             f"(chosen on controls only): S1 {prim['S1']['primary']} (raw {prim['S1']['raw_mean_power_E13']:.3f}, z {prim['S1']['z_mean_power_E13']:.3f}), "
             f"S2 {prim['S2']['primary']} (raw {prim['S2']['raw_mean_power_E13']:.3f}, z {prim['S2']['z_mean_power_E13']:.3f}). "
             f"The union test (either primary statistic above its threshold) has size {fr['union_size']['N1']:.4f} under N1 and {fr['union_size']['N2']:.4f} under N2.")
    L.append("")
    L.append("**Frozen thresholds and null distributions** (mean +- sd over simulated pairs):")
    L.append("")
    L.append("| Null | S1 raw | S1 raw threshold | S1 z | S1 z threshold | S2 raw | S2 raw threshold | S2 z | S2 z threshold | S1L z (secondary) | S1L z threshold |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for n in ("N1", "N2", "N2E", "N2N", "N2o"):
        L.append(f"| {n} | {row(n, 'S1_raw')} | {thr[n]['S1_raw']:.0f} | {row(n, 'S1_z')} | {thr[n]['S1_z']:.2f} | "
                 f"{row(n, 'S2_raw')} | {thr[n]['S2_raw']:.3f} | {row(n, 'S2_z')} | {thr[n]['S2_z']:.2f} | {row(n, 'S1L_z')} | {thr[n]['S1L_z']:.2f} |")
    L.append("")
    L.append("**Power at the frozen thresholds** (planted shared pool of m ~ Poisson(E) numbers copied from the B1-part-2-like cipher into the B3-like one):")
    L.append("")
    L.append("| Null | E | S1 raw | S1 z | S2 raw | S2 z | union of the primary statistics | band (acceptance rule C) | S1L z (secondary) |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for b in ("N1", "N2", "N2E", "N2N", "N2o"):
        for e, d in power[b].items():
            L.append(f"| {b} | {e} | {d['S1_raw']:.3f} | {d['S1_z']:.3f} | {d['S2_raw']:.3f} | {d['S2_z']:.3f} | {d['union_primary']:.3f} | {band_of(d['union_primary'])} | {d['S1L_z']:.3f} |")
    L.append("")
    rf = fr["reference_positive"]
    L.append(f"**Reference positive** (B2 simulated as a genuine table encoder with its ABC-fitted habits against a fabricator-like part 1 of 206 numbers that takes the simulated B2's homophones w.p. q = 0.6; null q = 0). "
             f"Power at the q = 0 thresholds: S1 raw {rf['power_q0.6']['S1_raw']:.3f}, S1 z {rf['power_q0.6']['S1_z']:.3f}, S2 raw {rf['power_q0.6']['S2_raw']:.3f}, S2 z {rf['power_q0.6']['S2_z']:.3f}, S1L z {rf['power_q0.6']['S1L_z']:.3f}; union of the primary statistics {rf['power_q0.6_union_primary']:.3f}.")
    L.append("")
    L.append("**Decision rules (frozen).**")
    for i, r in enumerate(fr["decision_rules"], 1):
        L.append(f"{i}. {r}")
    return "\n".join(L)


DECISION_RULES = [
    "The real B1 part 2 ~ B3 pair (A = B1[206:], B = B3; 215 and 263 distinct numbers) *clears* a null when S1 (primary version) or S2 (primary version) exceeds that null's frozen threshold. p-values are (1 + number of simulated pairs at or above the real value) / (pairs + 1), one-sided upper; the Bonferroni-corrected p is 4 times that, capped at 1.",
    "Band for H264, from N1 and N2 (the primary nulls) only: **supports a common maker** if the pair clears both nulls and the union power at E = 13 is >= 0.80 under both; **supports independence** if it clears neither null and the union power at E = 13 is >= 0.80 under both; otherwise **too weak to decide** (this includes clearing one null only, and any pair whose power at E = 13 is below 0.80 under either null).",
    "Acceptance rule section C wording, reported alongside: for a pair that clears neither null, the closure band of the pool of E = 13 is closed (power >= 0.80), evidence against (0.50-0.80), too weak to decide (< 0.50), using the lower of the two nulls' union powers.",
    "S1L (the z of the shared count against a letter-preserving null: each number of A moved to another Declaration position with the same initial within +-25, 60 draws) is a secondary statistic, a pre-registered version of the post hoc D1 of M8.28. It is not one of the four tests of the family and does not enter the band; its threshold is the same 0.0025 quantile per null and it is reported with its power so that a later session can see what a letter-aware statistic would add.",
    "The sensitivity nulls (N2E, N2N, N2o) and the secondary variants (the non-primary raw or z) are reported with their p-values but do not enter the band. If a sensitivity null changes whether the pair clears, the report says so and the band stays as the rule gives it.",
    "The reference pairs (B1[207:] ~ B3, B1 part 1 ~ B3, B2 ~ B3, B2 ~ B1 part 1) are scored against the nulls built for them (same simulators, their own sizes; B2 as the simulated table encoder; B1 part 1 as the part-2 posterior at 206 numbers) and reported with p, not banded. B2 ~ B1 part 1 is also scored against the worksheet null (q = 0): that is the check that the statistics, read against independent encoders, see a pair that is known to share a worksheet.",
    "Nothing here is a decipherment claim; the acceptance rule's A and B conditions do not apply.",
]


def cmd_freeze():
    D = designs()
    R = collect(D)
    thr, summ, power, prim, size, ref = freeze_numbers(R)
    fr = {"frozen_at": time.strftime("%F %T %z"), "alpha_family": ALPHA_FAMILY, "n_tests": N_TESTS, "alpha_test": ALPHA_TEST,
          "key_length": KEYLEN, "statistics": STATV, "primary_variant": prim, "thresholds": thr, "null_summary": summ,
          "power": power, "union_size": size, "reference_positive": ref, "decision_rules": DECISION_RULES,
          "design": {k: {"n_pairs": v[1], "planted_E": v[2]} for k, v in D.items()},
          "seeds": "numpy default_rng([846, design index, chunk]); posteriors: see posteriors in report",
          "chunk": CHUNK, "excess_levels": list(EXCESS),
          "posteriors": {tag: {m: {"eps": float(v["eps"]), "n_accepted": int(v["n_acc"]), "ess": float(v["ess"])}
                               for m, v in post(tag).items()} for tag in TAGS}}
    FROZEN.write_text(json.dumps(fr, indent=1))
    sha = subprocess.run(["git", "hash-object", str(FROZEN)], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    txt = prereg_text(fr, sha)
    (OUTD / "prereg_section.md").write_text(txt)
    log(f"froze {FROZEN} sha {sha}")
    print(txt)


# ------------------------------------------------------------------------------------- real pair
REAL_PAIRS = {  # name: (A, B, nulls it is read against)
    "B1_part2~B3": ("B1_part2", "B3", ["N1", "N2", "N2E", "N2N", "N2o"]),
    "B1_207~B3": ("B1_207", "B3", ["R207_N1", "R207_N2"]),
    "B1_part1~B3": ("B1_part1", "B3", ["Rp1B3_N1", "Rp1B3_N2"]),
    "B2~B3": ("B2", "B3", ["RB2B3_N1", "RB2B3_N2"]),
    "B2~B1_part1": ("B2", "B1_part1", ["RB2p1_N1", "RB2p1_N2", "W0"]),
}


def git_clean_frozen():
    rel = str(FROZEN.relative_to(ROOT))
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", rel], capture_output=True, cwd=ROOT).returncode == 0
    diff = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", rel], cwd=ROOT).returncode == 0
    return tracked and diff


def cmd_real():
    if not git_clean_frozen():
        sys.exit("frozen.json is not committed unchanged: refusing to score the real pair")
    fr = json.loads(FROZEN.read_text())
    D = designs()
    prim = fr["primary_variant"]
    pv = {"S1": f"S1_{prim['S1']['primary']}", "S2": f"S2_{prim['S2']['primary']}"}
    out = {"frozen_sha": subprocess.run(["git", "hash-object", str(FROZEN)], capture_output=True, text=True, cwd=ROOT).stdout.strip(),
           "primary_variant": prim, "pairs": {}}
    for name, (an, bn, nulls) in REAL_PAIRS.items():
        a, b = M.distinct(M.CIPHERS[an]), M.distinct(M.CIPHERS[bn])
        z1, o1, m1, s1 = M.s1(a, b, "pre")
        z2, o2, m2, s2 = M.s2(a, b, 1, KEYLEN)
        zl, ml, sl = s1l(a, b, np.random.default_rng(8461))
        real = {"S1L_z": zl, "S1L_null_mean": ml, "S1L_null_sd": sl, "S1_raw": o1, "S1_z": z1, "S1_shift_null_mean": m1, "S1_shift_null_sd": s1,
                "S2_raw": o2, "S2_z": z2, "S2_shift_null_mean": m2, "S2_shift_null_sd": s2, "n_distinct": [len(a), len(b)]}
        res = {"real": real, "nulls": {}}
        for nl in nulls:
            X = load_design(nl, D[nl][1])
            r = {}
            for v in STATV:
                col = X[:, CI[STATCOL[v]]]
                x = real[v]
                p = float((1 + (col >= x - 1e-12).sum()) / (len(col) + 1))
                r[v] = {"real": float(x), "null_mean": float(col.mean()), "null_sd": float(col.std()), "excess_over_null_mean": float(x - col.mean()),
                        "p": p, "p_bonferroni": min(1.0, 4 * p), "threshold": float(fr["thresholds"][nl][v]), "exceeds": bool(x > fr["thresholds"][nl][v])}
            hit = any(r[pv[s]]["exceeds"] for s in ("S1", "S2"))
            res["nulls"][nl] = {"stats": r, "clears_union_primary": hit, "n_pairs": int(len(X))}
        out["pairs"][name] = res
    # band for H264
    main = out["pairs"]["B1_part2~B3"]["nulls"]
    clears = {n: main[n]["clears_union_primary"] for n in ("N1", "N2")}
    pw = {n: fr["power"][n]["13"]["union_primary"] for n in ("N1", "N2")}
    if all(clears.values()) and all(p >= 0.8 for p in pw.values()):
        band = "supports a common maker"
    elif not any(clears.values()) and all(p >= 0.8 for p in pw.values()):
        band = "supports independence"
    else:
        band = "too weak to decide"
    out["H264"] = {"clears": clears, "union_power_E13": pw, "band": band,
                   "closure_band_if_no_clear": band_of(min(pw.values())) if not any(clears.values()) else None}
    REPORT_JSON.write_text(json.dumps(out, indent=1))
    log(f"real pass done; H264 band: {band}")
    print(json.dumps(out["H264"], indent=1))


def cmd_post():
    """Post hoc, after the real pass, from simulated pairs and the real values already in results/shared_pool_null.json
    (nothing here enters the band): the lower tail of the real pair under each null, and how often the reference-positive
    worksheet pair (q = 0.6) would clear the thresholds of the two independent-encoder reference nulls."""
    fr = json.loads(FROZEN.read_text())
    rep = json.loads(REPORT_JSON.read_text())
    D = designs()
    prim = {"S1": f"S1_{fr['primary_variant']['S1']['primary']}", "S2": f"S2_{fr['primary_variant']['S2']['primary']}"}
    out = {"note": "post hoc, computed after the real pass; descriptive, not part of the band", "lower_tail": {}, "worksheet_positive": {}}
    real = rep["pairs"]["B1_part2~B3"]["real"]
    for nl in ("N1", "N2", "N2E", "N2N", "N2o"):
        X = load_design(nl, D[nl][1])
        out["lower_tail"][nl] = {}
        for v in STATV:
            col = X[:, CI[STATCOL[v]]]
            x = real[v]
            out["lower_tail"][nl][v] = {"real": float(x), "p_lower": float((1 + (col <= x + 1e-12).sum()) / (len(col) + 1)),
                                        "p_upper": float((1 + (col >= x - 1e-12).sum()) / (len(col) + 1)),
                                        "null_q05_q50_q95": [float(np.quantile(col, q)) for q in (0.05, 0.5, 0.95)]}
    W = load_design("W", D["W"][1])
    for nl in ("RB2p1_N1", "RB2p1_N2", "W0"):
        thr = fr["thresholds"][nl]
        hit = np.zeros(len(W), bool)
        for s_ in ("S1", "S2"):
            hit |= W[:, CI[STATCOL[prim[s_]]]] > thr[prim[s_]]
        out["worksheet_positive"][nl] = {"union_power_q0.6": float(hit.mean()),
                                         **{v: float((W[:, CI[STATCOL[v]]] > thr[v]).mean()) for v in STATV}}
    # interpolated pool size for power 0.8 (linear in E between the planted levels; descriptive)
    out["E_for_power_0.8_interpolated"] = {}
    for nl in ("N1", "N2"):
        pw = [(float(e), fr["power"][nl][e]["union_primary"]) for e in ("6.5", "13", "26")]
        est = None
        for (e0, p0), (e1, p1) in zip(pw, pw[1:]):
            if p0 < 0.8 <= p1:
                est = e0 + (0.8 - p0) * (e1 - e0) / (p1 - p0)
        out["E_for_power_0.8_interpolated"][nl] = est if est is not None else "above 26"
    rep["post_hoc"] = out
    rep["frozen"] = fr
    rep["adequacy"] = json.loads((OUTD / "adequacy.json").read_text())
    rep["freeze_commit"] = subprocess.run(["git", "log", "--format=%H", "--grep=^M8.46: threshold and control power frozen", "-1"],
                                          capture_output=True, text=True, cwd=ROOT).stdout.strip()
    REPORT_JSON.write_text(json.dumps(rep, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "prep"
    if cmd == "prep":
        prep()
    elif cmd == "controls":
        cmd_controls(*(int(x) for x in sys.argv[2:4]))
    elif cmd == "adequacy":
        cmd_adequacy()
    elif cmd == "freeze":
        cmd_freeze()
    elif cmd == "real":
        cmd_real()
    elif cmd == "post":
        cmd_post()
