"""M8.4a: two closures.

(a) ALPHABETICAL KEYS IN SECTIONS. `beale/m7_alpha_bands.py` tests a key that sweeps A..Z once (letter =
    number of 25 cut points <= n). A key made of S consecutive alphabetical sections (an index in parts, a
    directory sorted by town then by name, a gazetteer whose sections each run A..Z) escapes it. Here the
    section boundaries are free parameters and each section has its own 25 cut points; the fit is by
    simulated annealing with M7's objective (mean quadgram log10-prob - 1.0 * L1 letter-frequency penalty).
    Null: the same search on order-shuffled copies, per S. Positive controls: English encoded with keys made
    of S sorted word lists end to end. Negative control: B2.

(b) NOMENCLATOR / SYLLABARY CLOSURE. Random code tables of 1,000-1,700 codes mixing letters, syllables and
    whole words; 30-person registers (B3's claimed content) or English prose (B1 part 2) encoded through
    them under several designs; each design's best parameter setting is compared with B3's / B1 part 2's
    fingerprint (`beale/b3_fabrication_model.py` statistics).

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.closure_extra alpha-time          # timing / convergence
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.closure_extra alpha-null          # nulls (resumable)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.closure_extra alpha-ctrl          # positive controls (resumable)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.closure_extra alpha-real          # score B3, B1, B1 part 2, B2
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.closure_extra nomen-cal           # calibration gates
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.closure_extra nomen-search [job]  # design search (resumable); no job
                                                                # = plant, plant2, bench, target, in that order
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.closure_extra summary             # -> results/closure_extra.json

Intermediate rows: data/derived/closure_extra/*.jsonl (append-only; reruns skip finished keys).
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
from numba import njit, prange  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.m7_alpha_bands import ENG, _score, encode as alpha_encode, english  # noqa: E402
from beale.m6_keysearch import P4  # noqa: E402

DER = ROOT / "data/derived/closure_extra"
OUT_JSON = ROOT / "results/closure_extra.json"
C = S.load_ciphers()
TARGETS = {"B3": np.array(C["B3"], np.int64), "B1": np.array(C["B1"], np.int64),
           "B1_part2": np.array(C["B1"][206:], np.int64), "B2": np.array(C["B2"], np.int64)}
FAMILY = ["B3", "B1", "B1_part2"]          # B2 is the negative control, outside the family
S_LIST = (2, 3, 4)
Z_THR = 5.0                                 # pre-registered (Gumbel 1 - 0.01/9 quantile = 4.86 sd)
N_NULL = 60
N_CTRL_SHUF = 4
LAM = 1.0


def _rows(path):
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out


def _stable_seed(*parts):
    import zlib
    return zlib.crc32("|".join(map(str, parts)).encode())


def _append(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(row) + "\n")


# =================================================================================== (a) multi-section bands
@njit(cache=True)
def _letter_at(v, B, cuts, S):
    s = 0
    while s + 1 < S and B[s + 1] <= v:
        s += 1
    k = 0
    while k < 25 and cuts[s, k] <= v:
        k += 1
    return k


@njit(cache=True)
def _template_row(lo, hi, F, row):
    """Cut points that spread A..Z over [lo, hi) in proportion to a dictionary's initial-letter distribution."""
    for k in range(25):
        row[k] = lo + int(F[k] * (hi - lo) + 0.5)


@njit(cache=True)
def _fill_T(T, lo, hi, B, cuts, S):
    for v in range(lo, hi):
        T[v] = _letter_at(v, B, cuts, S)


@njit(cache=True)
def _score_T(c, T, dec, p4, eng, lam):
    for i in range(len(c)):
        dec[i] = T[c[i]]
    return _score(dec, p4, eng, lam)


@njit(cache=True)
def _grid_starts(c, S, F, p4, eng, lam, maxv, minspan, npos):
    """Score every boundary set on a grid of ~npos positions with template cuts in each section; returns
    (scores, boundary sets) for all combinations (S <= 4)."""
    step = max(1, (maxv + 1 - 2 * minspan) // npos)
    P = np.arange(1 + minspan, maxv + 2 - minspan, step)
    m = len(P)
    nmax = 1
    for j in range(S - 1):
        nmax *= m
    sc = np.full(nmax, -1e9)
    BB = np.zeros((nmax, S + 1), np.int64)
    B = np.empty(S + 1, np.int64)
    B[0] = 1
    B[S] = maxv + 1
    cuts = np.empty((S, 25), np.int64)
    dec = np.empty(len(c), np.int64)
    idx = np.zeros(max(1, S - 1), np.int64)
    t = 0
    while True:
        ok = True
        for j in range(S - 1):
            B[j + 1] = P[idx[j]]
        for j in range(S):
            if B[j + 1] - B[j] < minspan:
                ok = False
        if ok:
            for s_ in range(S):
                _template_row(B[s_], B[s_ + 1], F, cuts[s_])
            for i in range(len(c)):
                dec[i] = _letter_at(c[i], B, cuts, S)
            sc[t] = _score(dec, p4, eng, lam)
            BB[t] = B
        t += 1
        # odometer over increasing index tuples
        if S == 1:
            break
        j = S - 2
        while j >= 0:
            idx[j] += 1
            if idx[j] < m:
                break
            idx[j] = 0
            j -= 1
        if j < 0:
            break
    return sc[:t], BB[:t]


@njit(cache=True)
def _anneal_ms(c, S, p4, eng, lam, iters, t0, seed, maxv, minspan, pbound, ptemp, B0, F):
    """One annealing run from boundaries B0 (template cuts). Sections: [B[s], B[s+1]), B[0] = 1,
    B[S] = maxv + 1. Section s's letter at v = number of cuts[s, :] <= v; cuts sorted, inside [B[s], B[s+1]]."""
    np.random.seed(seed)
    n = len(c)
    B = B0.copy()
    cuts = np.empty((S, 25), np.int64)
    for s_ in range(S):
        _template_row(B[s_], B[s_ + 1], F, cuts[s_])
    T = np.zeros(maxv + 2, np.int64)
    _fill_T(T, 1, maxv + 1, B, cuts, S)
    dec = np.empty(n, np.int64)
    cur = _score_T(c, T, dec, p4, eng, lam)
    best = cur
    bB = B.copy()
    bcuts = cuts.copy()
    oldT = np.empty(maxv + 2, np.int64)
    oc1 = np.empty(25, np.int64)
    oc2 = np.empty(25, np.int64)
    for it in range(iters):
        t = t0 * (1.0 - it / iters) + 1e-4
        u = np.random.random()
        if S > 1 and u < pbound:
            j = np.random.randint(1, S)  # boundary between sections j-1 and j
            old = B[j]
            reset = u < ptemp
            if reset or np.random.random() < 0.1:   # long jump anywhere between the neighbors
                nb = np.random.randint(B[j - 1] + minspan, B[j + 1] - minspan + 1)
            else:
                step = np.random.randint(1, 60) * (1 if np.random.random() < 0.5 else -1)
                nb = min(max(old + step, B[j - 1] + minspan), B[j + 1] - minspan)
            if nb == old and not reset:
                continue
            oc1[:] = cuts[j - 1]
            oc2[:] = cuts[j]
            B[j] = nb
            if reset:   # both neighboring sections get fresh dictionary-shaped cuts
                lo = B[j - 1]
                hi = B[j + 1]
                _template_row(B[j - 1], B[j], F, cuts[j - 1])
                _template_row(B[j], B[j + 1], F, cuts[j])
            else:
                lo = min(old, nb)
                hi = max(old, nb)
                # Edge rule: a cut on the old boundary ("beyond the end" of section j-1, "at the start" of
                # section j) moves with the boundary, so the growing section extends its edge letter over
                # the transferred range; cuts inside the shrinking section's lost range are clamped to the
                # new boundary, which is letter-preserving for what remains of that section.
                for k in range(25):
                    if cuts[j - 1, k] >= old or cuts[j - 1, k] > nb:
                        cuts[j - 1, k] = nb
                    if cuts[j, k] <= old or cuts[j, k] < nb:
                        cuts[j, k] = nb
            for v in range(lo, hi):
                oldT[v] = T[v]
            _fill_T(T, lo, hi, B, cuts, S)
            sc = _score_T(c, T, dec, p4, eng, lam)
            if sc >= cur or np.random.random() < np.exp((sc - cur) / t):
                cur = sc
                if sc > best:
                    best = sc
                    bB[:] = B
                    bcuts[:] = cuts
            else:
                B[j] = old
                cuts[j - 1] = oc1
                cuts[j] = oc2
                for v in range(lo, hi):
                    T[v] = oldT[v]
        else:
            s_ = np.random.randint(0, S)
            k = np.random.randint(0, 25)
            old = cuts[s_, k]
            step = np.random.randint(1, 60) * (1 if np.random.random() < 0.5 else -1)
            lo = cuts[s_, k - 1] if k > 0 else B[s_]
            hi = cuts[s_, k + 1] if k < 24 else B[s_ + 1]
            nv = min(max(old + step, lo), hi)
            if nv == old:
                continue
            cuts[s_, k] = nv
            d = -1 if nv > old else 1   # values in [min, max) lose / gain this cut
            a = min(old, nv)
            b = max(old, nv)
            for v in range(a, b):
                T[v] += d
            sc = _score_T(c, T, dec, p4, eng, lam)
            if sc >= cur or np.random.random() < np.exp((sc - cur) / t):
                cur = sc
                if sc > best:
                    best = sc
                    bB[:] = B
                    bcuts[:] = cuts
            else:
                cuts[s_, k] = old
                for v in range(a, b):
                    T[v] -= d
    return best, bB, bcuts


@njit(parallel=True, cache=True)
def _anneal_many(c, S, p4, eng, lam, iters, t0, seeds, maxv, minspan, pbound, ptemp, B0s, F):
    R = len(seeds)
    scores = np.empty(R)
    Bs = np.empty((R, S + 1), np.int64)
    Cs = np.empty((R, S, 25), np.int64)
    for r in prange(R):
        s_, b, cc = _anneal_ms(c, S, p4, eng, lam, iters, t0, seeds[r], maxv, minspan, pbound, ptemp, B0s[r], F)
        scores[r] = s_
        Bs[r] = b
        Cs[r] = cc
    return scores, Bs, Cs


@njit(cache=True)
def decode_ms(c, B, cuts, S):
    out = np.empty(len(c), np.int64)
    for i in range(len(c)):
        out[i] = _letter_at(c[i], B, cuts, S)
    return out


ITERS_PER_SECTION = 300_000   # M7 used 150k for one section; doubled and scaled with S (tuned on controls only)
RESTARTS = 8
MINSPAN = 20
_F = None


def dict_template():
    """Cumulative initial-letter distribution of the M7 control word pool (a dictionary's band shape)."""
    global _F
    if _F is None:
        w = word_pool()
        cnt = np.bincount([ord(x[0]) - 97 for x in w], minlength=26).astype(float)
        _F = np.cumsum(cnt / cnt.sum())[:25].copy()
    return _F


def _random_bounds(S, maxv, rng, minspan=MINSPAN):
    while True:
        inner = np.sort(rng.integers(1 + minspan, maxv + 2 - minspan, S - 1))
        B = np.concatenate([[1], inner, [maxv + 1]]).astype(np.int64)
        if np.all(np.diff(B) >= minspan):
            return B


def solve_ms(c, S, seed=0, restarts=RESTARTS, iters=None, t0=0.01, minspan=MINSPAN, pbound=0.1, ptemp=0.02,
             npos=40):
    """Best of `restarts` anneals: half start from the best grid boundary sets (template cuts), half from
    random boundaries. Identical effort for real ciphers, shuffles and controls."""
    c = np.ascontiguousarray(c, np.int64)
    iters = iters or ITERS_PER_SECTION * S
    maxv = int(c.max())
    F = dict_template()
    rng = np.random.default_rng(seed)
    gs, gB = _grid_starts(c, S, F, P4, ENG, LAM, maxv, minspan, npos)
    order = np.argsort(-gs)
    starts = []
    for i in order:
        if gs[i] <= -1e8 or len(starts) >= restarts // 2:
            break
        starts.append(gB[i])
    while len(starts) < restarts:
        starts.append(_random_bounds(S, maxv, rng, minspan))
    B0s = np.ascontiguousarray(np.array(starts, np.int64))
    seeds = np.array([seed * 1000 + r for r in range(restarts)], np.int64)
    sc, Bs, Cs = _anneal_many(c, S, P4, ENG, LAM, iters, t0, seeds, maxv, minspan, pbound, ptemp, B0s, F)
    r = int(np.argmax(sc))
    dec = decode_ms(c, Bs[r], Cs[r], S)
    return float(sc[r]), Bs[r], Cs[r], "".join(chr(97 + int(x)) for x in dec)


_WORDS = None


def word_pool():
    """The M7 §23 control word pool (alpha_key in m7_alpha_bands: distinct words of the first 10 corpus
    books), built once and cached."""
    global _WORDS
    if _WORDS is None:
        f = DER / "alpha_word_pool.json"
        if f.exists():
            _WORDS = json.loads(f.read_text())
        else:
            import glob
            import re
            from beale.ngram import strip_gutenberg
            files = sorted(glob.glob(str(ROOT / "data/corpus/gutenberg/*.txt")))
            words = set()
            for fn in files[:10]:
                words.update(w.lower() for w in re.findall(r"[A-Za-z]{2,}",
                                                           strip_gutenberg(open(fn, errors="ignore").read())))
            _WORDS = sorted(words)
            DER.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(_WORDS))
    return _WORDS


def sectioned_key(span, S, rng, min_share=0.10):
    """S independently sorted word lists laid end to end (each restarts the alphabet)."""
    words = word_pool()
    while True:
        p = rng.dirichlet(np.ones(S))
        if p.min() >= min_share:
            break
    sizes = np.maximum(1, np.round(p * span).astype(int))
    sizes[-1] = span - sizes[:-1].sum()
    parts = []
    for sz in sizes:
        idx = np.sort(rng.choice(len(words), int(sz), replace=False))
        parts.append(np.array([ord(words[i][0]) - 97 for i in idx], np.int64))
    return np.concatenate(parts), np.cumsum(sizes)[:-1].tolist()


def register_letters(n, rng):
    """Letters of a register in the pamphlet's described format (M7 §6 row 1), for a secondary control."""
    toks = []
    while sum(len(t) for t in toks) < n:
        toks += register_entry(rng, fmt=0)
    t = "".join(toks)[:n]
    return np.frombuffer(t.encode(), np.uint8).astype(np.int64) - 97


def alpha_null(job=None):
    """60 shuffles x S in {2,3,4} x {B3, B1, B1_part2, B2}; resumable."""
    path = DER / "alpha_null.jsonl"
    done = {(r["target"], r["S"], r["j"]) for r in _rows(path)}
    for S_ in S_LIST:
        for tgt in ["B3", "B1_part2", "B1", "B2"]:
            c = TARGETS[tgt]
            for j in range(N_NULL):
                if (tgt, S_, j) in done:
                    continue
                rng = np.random.default_rng(10_000 + 97 * j + 7 * S_ + len(tgt))
                t = time.time()
                sc, B, cuts, dec = solve_ms(rng.permutation(c), S_, seed=50_000 + j)
                _append(path, {"target": tgt, "S": S_, "j": j, "score": sc, "sec": round(time.time() - t, 1)})
                print(f"null {tgt} S={S_} j={j}: {sc:.4f} ({time.time() - t:.1f}s)", flush=True)


CTRL_CELLS = [(S_, L) for S_ in S_LIST for L in (618, 520, 314)]
SPAN = {618: 975, 520: 2906, 314: 2906}
N_CTRL = 20


def alpha_ctrl(n_ctrl=N_CTRL, extra=True):
    """Positive controls: English (and, secondary, a register) encoded with an S-section alphabetical key.
    Each control is scored against N_CTRL_SHUF shuffles of itself. Resumable."""
    path = DER / "alpha_ctrl.jsonl"
    done = {(r["kind"], r["S_true"], r["S_fit"], r["n"], r["i"]) for r in _rows(path)}
    jobs = [("english", S_, S_, L, i) for i in range(n_ctrl) for (S_, L) in CTRL_CELLS]
    if extra:  # secondary: register plaintext at B3 length; a 2-section key fitted with S = 4
        jobs += [("register", S_, S_, 618, i) for i in range(6) for S_ in S_LIST]
        jobs += [("english", 2, 4, 618, i) for i in range(6)]
    for kind, S_true, S_fit, L, i in jobs:
        if (kind, S_true, S_fit, L, i) in done:
            continue
        rng = np.random.default_rng(_stable_seed(kind, S_true, S_fit, L, i))
        key, bounds = sectioned_key(SPAN[L], S_true, rng)
        pt = english(L, rng) if kind == "english" else register_letters(L, rng)
        c = alpha_encode(pt, key, rng)
        t = time.time()
        seed0 = 1 + i + 100 * S_true + 10_000 * S_fit + (0 if kind == "english" else 777)
        sc, B, cuts, dec = solve_ms(c, S_fit, seed=seed0)
        acc = float(np.mean(np.frombuffer(dec.encode(), np.uint8).astype(np.int64) - 97 == pt))
        sh = [solve_ms(rng.permutation(c), S_fit, seed=seed0 * 7 + 3 + j)[0] for j in range(N_CTRL_SHUF)]
        row = {"kind": kind, "S_true": S_true, "S_fit": S_fit, "n": L, "i": i, "span": SPAN[L],
               "true_bounds": bounds, "fit_bounds": [int(x) for x in B[1:-1]], "acc": acc, "score": sc,
               "shuf": sh, "sec": round(time.time() - t, 1)}
        _append(path, row)
        print(f"ctrl {kind} S{S_true}->{S_fit} n={L} i={i}: acc {acc:.2f} score {sc:.3f} "
              f"shuf {np.mean(sh):.3f}±{np.std(sh):.3f} ({time.time() - t:.0f}s)", flush=True)


def alpha_real():
    """Score the targets (only after nulls and controls are complete)."""
    path = DER / "alpha_real.jsonl"
    done = {(r["target"], r["S"]) for r in _rows(path)}
    for S_ in S_LIST:
        for tgt in ["B3", "B1", "B1_part2", "B2"]:
            if (tgt, S_) in done:
                continue
            c = TARGETS[tgt]
            t = time.time()
            sc, B, cuts, dec = solve_ms(c, S_, seed=7)
            _append(path, {"target": tgt, "S": S_, "score": sc, "bounds": [int(x) for x in B[1:-1]],
                           "cuts": cuts.tolist(), "decode": dec, "sec": round(time.time() - t, 1)})
            print(f"REAL {tgt} S={S_}: {sc:.4f} | {dec[:70]}", flush=True)


def alpha_time():
    """Convergence check: control accuracy / score vs iterations, and seconds per solve."""
    rng = np.random.default_rng(123)
    for S_ in S_LIST:
        for L in (618, 314):
            key, bounds = sectioned_key(SPAN[L], S_, rng)
            pt = english(L, rng)
            c = alpha_encode(pt, key, rng)
            for mult in (0.5, 1.0, 2.0):
                t = time.time()
                it = int(ITERS_PER_SECTION * S_ * mult)
                sc, B, cuts, dec = solve_ms(c, S_, seed=1, iters=it)
                acc = float(np.mean(np.frombuffer(dec.encode(), np.uint8).astype(np.int64) - 97 == pt))
                print(f"S={S_} n={L} iters={it}: score {sc:.3f} acc {acc:.2f} bounds {bounds} fit "
                      f"{B[1:-1].tolist()} ({time.time() - t:.1f}s)", flush=True)


# =================================================================================== register plaintext
from beale.m7_quick import GIVEN, KIN, PLACES, SUR  # noqa: E402
from beale.b3_fabrication_model import GIVEN_F  # noqa: E402

_G = [w.lower() for w in GIVEN]
_SU = [w.lower() for w in SUR]
_PL = [w.lower() for w in PLACES]
_KI = [w.lower() for w in KIN]
_GF = list(GIVEN_F)
_STATES = ["virginia", "kentucky", "tennessee", "missouri", "maryland"]


def register_entry(rng, fmt=0, verbose=None):
    """One party in a register, as word tokens. Formats follow M7 §6:
    0 name, relative's relation + full name, residence (the pamphlet's description);
    1 name, relation + relative's first name (same surname), residence;
    2 surname, relation + relative's first name, residence;
    3 name and residence;  4 telegraphic: surname and residence.
    verbose adds connecting words ('of', 'county', a state)."""
    ch = lambda xs: xs[int(rng.integers(len(xs)))]  # noqa: E731
    if verbose is None:
        verbose = rng.random() < 0.5
    first, last = ch(_G), ch(_SU)
    rel = ch(_KI)
    rfirst = ch(_GF) if rel in ("wife", "mother", "sister") else ch(_G)
    rlast = last if rng.random() < 0.8 else ch(_SU)
    place = ch(_PL)
    res = (["of"] if verbose else []) + [place] + (["county", ch(_STATES)] if verbose and rng.random() < 0.6 else [])
    if fmt == 0:
        return [first, last, rel, rfirst, rlast] + res
    if fmt == 1:
        return [first, last, rel, rfirst] + res
    if fmt == 2:
        return [last, rel, rfirst] + res
    if fmt == 3:
        return [first, last] + res
    return [last, place]


# =================================================================================== (b) nomenclator
from beale.b3_fabrication_model import NST, SI, STAT_NAMES, stat_vec  # noqa: E402

INV_PATH = DER / "nomen_inventory.json"
_INV = None


def nomen_inventory():
    """Word and syllable frequencies from the first 20 corpus books (the M7 §18 prose source): the top 4,000
    words, and the 2- and 3-letter strings inside words ranked by token frequency (a syllabary's raw stock)."""
    global _INV
    if _INV is not None:
        return _INV
    if INV_PATH.exists():
        _INV = json.loads(INV_PATH.read_text())
        return _INV
    import collections
    import glob
    import re
    from beale.ngram import strip_gutenberg
    files = sorted(glob.glob(str(ROOT / "data/corpus/gutenberg/*.txt")))[:20]
    wc = collections.Counter()
    for fn in files:
        wc.update(w.lower() for w in re.findall(r"[A-Za-z]+", strip_gutenberg(open(fn, errors="ignore").read())))
    sc = collections.Counter()
    for w, k in wc.items():
        for L in (2, 3):
            for i in range(len(w) - L + 1):
                sc[w[i:i + L]] += k
    words = [w for w, _ in wc.most_common(6000) if len(w) >= 2][:4000]
    sylls = [s_ for s_, _ in sc.most_common(1500)]
    _INV = {"words": words, "word_counts": [wc[w] for w in words], "sylls": sylls,
            "prose_files": [Path(f).name for f in files]}
    DER.mkdir(parents=True, exist_ok=True)
    INV_PATH.write_text(json.dumps(_INV))
    return _INV


_PROSE = None


def prose_tokens():
    """Letter-only lower-case word tokens of the M7 §18 prose books, for English plaintext."""
    global _PROSE
    if _PROSE is None:
        import glob
        import re
        from beale.ngram import strip_gutenberg
        files = sorted(glob.glob(str(ROOT / "data/corpus/gutenberg/*.txt")))[:20]
        _PROSE = [[w.lower() for w in re.findall(r"[A-Za-z]+", strip_gutenberg(open(fn, errors="ignore").read()))]
                  for fn in files]
    return _PROSE


REG_VOCAB = sorted(set(_G + _SU + _PL + _KI + _GF + _STATES + ["county", "of"]))

# ---- designs: table order x homophone choice
ORDERS = ("alpha", "random", "blocked")
ENCODERS = ("random", "rotate", "walk")
DESIGNS = [f"{o}/{e}" for o in ORDERS for e in ENCODERS]
U_DIM = 18
U_NAMES = ["N", "hL", "hL_weighted", "s_syl", "f_h", "h_extra", "f_vocab", "n_null", "p_null", "scattered",
           "round_to", "offset", "fmt", "verbose", "p_restart", "q_any", "p_free", "dmin"]


def theta_from_u(design, u):
    """Unit-cube vector -> design parameters (the prior is uniform on the cube)."""
    order, enc = design.split("/")
    u = np.clip(np.asarray(u, float), 0, 1 - 1e-9)
    th = {"order": order, "enc": enc,
          "N": int(1000 + 701 * u[0]),                 # table size 1,000-1,700 codes
          "hL": 1.0 + 9.0 * u[1],                      # homophones per letter (mean, 1-10)
          "hL_weighted": bool(u[2] < 0.5),             # letter homophones in proportion to letter frequency
          "s_syl": 0.8 * u[3],                         # share of the non-letter codes given to syllables
          "f_h": float(u[4]),                          # share of syllables / words (most frequent) with homophones
          "h_extra": int(2 + 5 * u[5]),                # their number of codes (2-6)
          "f_vocab": float(u[6]),                      # share of the register's names / places in the table as words
          "n_null": int(31 * u[7]),                    # null codes
          "p_null": 0.08 * u[8],                       # rate of nulls in the message
          "scattered": bool(u[9] >= 0.5),              # extra homophones scattered (else adjacent); one-part/blocked
          "round_to": (10, 50, 100)[int(3 * u[10])],   # blocked: each letter's block starts on a multiple of this
          "offset": int(16 * u[11]),                   # ... plus this offset (0-15)
          "fmt": int(6 * u[12]),                       # register format 0-4 (M7 §6), 5 = mixed per entry
          "verbose": float(u[13]),                     # P(connecting words) per entry
          "p_restart": 0.5 * u[14],                    # walk: P(restart before a unit)
          "q_any": float(u[15]),                       # walk: restart anywhere (else at the top)
          "p_free": float(u[16]),                      # walk: P(free choice among word / syllable / letter units)
          "dmin": int(11 * u[17])}                     # walk: never step forward by <= dmin (B3 fit: 4-8)
    if th["n_null"] == 0:
        th["p_null"] = 0.0
    return th


class Table:
    """A nomenclator: elements (letters, syllables, words) with one or more code numbers each."""

    def __init__(self, th, rng):
        inv = nomen_inventory()
        N = th["N"]
        if th["hL_weighted"]:
            raw = th["hL"] * 26 * ENG / ENG.sum()
        else:
            raw = np.full(26, th["hL"])
        hl = np.maximum(1, np.floor(raw + rng.random(26)).astype(int))     # stochastic rounding
        rest = max(100, N - int(hl.sum()) - th["n_null"])
        n_syl_codes = int(th["s_syl"] * rest)
        n_word_codes = rest - n_syl_codes
        mult = 1.0 + th["f_h"] * (th["h_extra"] - 1)
        k_s = min(len(inv["sylls"]), int(n_syl_codes / mult))
        sylls = inv["sylls"][:k_s]
        ss = set(sylls)
        voc = [w for w in REG_VOCAB if w not in ss and rng.random() < th["f_vocab"]]
        k_w = max(0, int(n_word_codes / mult))
        vs = set(voc)
        common = [w for w in inv["words"] if w not in vs and w not in ss][:max(0, k_w - len(voc))]
        words = common + voc            # homophones go to the most frequent common words
        elems = [chr(97 + i) for i in range(26)] + sylls + words
        h = list(hl) + [1] * len(sylls) + [1] * len(words)
        nh_s = int(th["f_h"] * len(sylls))
        nh_w = int(th["f_h"] * len(common))
        for i in range(nh_s):
            h[26 + i] = th["h_extra"]
        for i in range(nh_w):
            h[26 + len(sylls) + i] = th["h_extra"]
        self.elems = elems
        self.index = {e: i for i, e in enumerate(elems)}
        self.kind = np.array([0] * 26 + [1] * len(sylls) + [2] * len(words))
        self.syl3 = {s_ for s_ in sylls if len(s_) == 3}
        self.syl2 = {s_ for s_ in sylls if len(s_) == 2}
        self.words = set(words)
        self._layout(th, rng, h)
        self._memo = {}

    def _layout(self, th, rng, h):
        E = len(self.elems)
        order = th["order"]
        if order == "random":
            seq = np.repeat(np.arange(E), h)
            seq = np.concatenate([seq, np.full(th["n_null"], -1)])
            rng.shuffle(seq)
            pos = np.arange(1, len(seq) + 1)
        else:
            if order == "alpha":
                groups = [sorted(range(E), key=lambda i: self.elems[i])]
            else:   # blocked syllabary: per initial letter, the letter, its 2-, then 3-letter syllables, then words
                byl = [[] for _ in range(26)]
                for i in range(E):
                    byl[ord(self.elems[i][0]) - 97].append(i)
                groups = [sorted(g, key=lambda i: (len(self.elems[i]) if self.kind[i] < 2 else 9, self.elems[i]))
                          for g in byl]
            seq_parts = []
            starts = []
            nxt = 1
            for g in groups:
                if not g:
                    continue
                part = list(g)
                extra = []
                for i in g:
                    extra += [i] * (h[i] - 1)
                if th["scattered"]:
                    for i in extra:
                        part.insert(int(rng.integers(0, len(part) + 1)), i)
                else:
                    part = [i for i in g for _ in range(h[i])]
                if order == "blocked" and nxt > 1:   # next round number (+ offset) at or after nxt
                    R = th["round_to"]
                    st = -(-(nxt - th["offset"]) // R) * R + th["offset"]
                else:
                    st = nxt
                starts.append(st)
                seq_parts.append(part)
                nxt = st + len(part)
            seq = np.concatenate([np.array(p_, int) for p_ in seq_parts] + [np.full(th["n_null"], -1)])
            pos = np.concatenate([np.arange(st, st + len(p_)) for st, p_ in zip(starts, seq_parts)] +
                                 [np.arange(nxt, nxt + th["n_null"])])
        self.maxcode = int(pos.max())
        self.nulls = np.sort(pos[seq < 0])
        codes = [[] for _ in range(E)]
        for e, p_ in zip(seq, pos):
            if e >= 0:
                codes[e].append(int(p_))
        self.codes = [np.array(sorted(c_), np.int64) for c_ in codes]
        self.n_codes = int((seq >= 0).sum()) + th["n_null"]

    def parse(self, w):
        """Greedy longest match: whole word if in the table, else 3- and 2-letter syllables, else letters."""
        r = self._memo.get(w)
        if r is not None:
            return r
        if w in self.words:
            r = [self.index[w]]
        else:
            r = []
            i = 0
            while i < len(w):
                if w[i:i + 3] in self.syl3:
                    r.append(self.index[w[i:i + 3]])
                    i += 3
                elif w[i:i + 2] in self.syl2:
                    r.append(self.index[w[i:i + 2]])
                    i += 2
                else:
                    r.append(self.index[w[i]])
                    i += 1
        self._memo[w] = r
        return r

    def options(self, w, i):
        """Every unit that could encode w from character i: (element, characters consumed)."""
        out = []
        if i == 0 and w in self.words:
            out.append((self.index[w], len(w)))
        if w[i:i + 3] in self.syl3:
            out.append((self.index[w[i:i + 3]], 3))
        if w[i:i + 2] in self.syl2:
            out.append((self.index[w[i:i + 2]], 2))
        out.append((self.index[w[i]], 1))
        return out


def word_stream(th, rng, kind):
    """Plaintext words: a register (B3's claimed content) or English prose (B1's claimed content)."""
    if kind == "register":
        while True:
            fmt = th["fmt"] if th["fmt"] < 5 else int(rng.integers(5))
            yield None   # marks the start of a party
            for w in register_entry(rng, fmt=fmt, verbose=bool(rng.random() < th["verbose"])):
                yield w
    else:
        books = prose_tokens()
        b = books[int(rng.integers(len(books)))]
        s0 = int(rng.integers(0, len(b) - 5000))
        for w in b[s0:]:
            yield w


class Encoder:
    def __init__(self, tab, th, rng):
        self.tab, self.th, self.rng = tab, th, rng
        self.used = np.zeros(tab.maxcode + 2, bool)
        self.pos = 0
        self.ptr = {}

    def _walk_pick(self, cands):
        """Nearest unused code moving down the table from the current position; wrap to the top; if all
        candidates are used, the nearest one moving down (wrapping)."""
        fwd = cands[cands > self.pos + self.th["dmin"]]
        un = fwd[~self.used[fwd]]
        if len(un):
            return int(un[0])
        un = cands[~self.used[cands]]
        if len(un):
            return int(un[0])
        return int(fwd[0]) if len(fwd) else int(cands[0])

    def code(self, e):
        cs = self.tab.codes[e]
        enc = self.th["enc"]
        if len(cs) == 1:
            y = int(cs[0])
        elif enc == "random":
            y = int(cs[self.rng.integers(len(cs))])
        elif enc == "rotate":   # homophones used in turn, from a random first one
            k = self.ptr.get(e)
            if k is None:
                k = int(self.rng.integers(len(cs)))
            y = int(cs[k % len(cs)])
            self.ptr[e] = k + 1
        else:
            y = self._walk_pick(cs)
        return y

    def null(self):
        nl = self.tab.nulls
        if self.th["enc"] == "walk":
            return self._walk_pick(nl)
        return int(nl[self.rng.integers(len(nl))])

    def emit(self, y, out):
        out.append(y)
        self.used[y] = True
        self.pos = y

    def maybe_restart(self):
        if self.th["enc"] == "walk" and self.rng.random() < self.th["p_restart"]:
            self.pos = 0 if self.rng.random() >= self.th["q_any"] else int(self.rng.integers(1, self.tab.maxcode + 1))


def simulate_nomen(th, n, kind, rng, return_info=False):
    tab = Table(th, rng)
    enc = Encoder(tab, th, rng)
    out = []
    parties = 0
    walk_free = th["enc"] == "walk"
    for w in word_stream(th, rng, kind):
        if w is None:
            parties += 1
            continue
        if walk_free and rng.random() < th["p_free"]:
            i = 0
            while i < len(w) and len(out) < n:
                if th["p_null"] > 0 and rng.random() < th["p_null"]:
                    enc.emit(enc.null(), out)
                enc.maybe_restart()
                opts = tab.options(w, i)
                cand = np.concatenate([tab.codes[e] for e, _ in opts])
                own = np.concatenate([np.full(len(tab.codes[e]), k) for k, (e, _) in enumerate(opts)])
                o = np.argsort(cand)
                y = enc._walk_pick(cand[o])
                k = int(own[o][np.searchsorted(cand[o], y)])
                enc.emit(y, out)
                i += opts[k][1]
        else:
            for e in tab.parse(w):
                if len(out) >= n:
                    break
                if th["p_null"] > 0 and rng.random() < th["p_null"]:
                    enc.emit(enc.null(), out)
                    if len(out) >= n:
                        break
                enc.maybe_restart()
                enc.emit(enc.code(e), out)
        if len(out) >= n:
            break
    c = np.array(out[:n], np.int64)
    if not return_info:
        return c
    return c, {"parties_begun": parties, "table_codes": tab.n_codes, "maxcode": tab.maxcode,
               "distinct_over_table": len(set(out[:n])) / tab.n_codes}


# ---- fingerprint
TIERS = {
    "reuse": ["repeated_pairs_R1", "distinct_ratio", "top1_share", "top10_share", "singleton_share",
              "reuse_gap_median_log"],
    "step": ["sc_lag1", "frac_up", "frac_small_up", "run_median_log", "run_P_le3"],
}
TIERS["reuse_step"] = TIERS["reuse"] + TIERS["step"]
TIERS["reuse_strict"] = TIERS["reuse"]      # secondary: as reuse, but R1 <= observed (B3 report's key fact)
# Amendment 2 (2026-12-05, before any target search): where on the table the numbers lie. The genuine-encoder
# benchmark reached the reuse tiers by moving its numbers up the page; B3_fabrication_model pinned it with these.
TIERS["value"] = ["value_median_log", "value_q90_log", "coverage_1_99"]
TIERS["reuse_value"] = TIERS["reuse"] + TIERS["value"]
TIERS["reuse_step_value"] = TIERS["reuse_step"] + TIERS["value"]
TIERS["crowding"] = ["tens_chi2_distinct"]
TIERS["all"] = TIERS["reuse_step"] + ["tens_chi2_distinct"]
TIER_ORDER = ["reuse", "reuse_strict", "step", "reuse_step", "crowding", "all", "reuse_value", "reuse_step_value"]
WIN_STATS = TIERS["reuse_step"] + TIERS["value"] + ["tens_chi2_distinct"]
EXTRA = ["top1_share", "tens_top_bin"]   # appended to stat_vec's 33 statistics
ALLSTATS = list(STAT_NAMES) + EXTRA
AI = {s_: j for j, s_ in enumerate(ALLSTATS)}


def fingerprint(c):
    v = stat_vec(np.asarray(c, np.int64))
    cnt = np.bincount(c)
    top1 = cnt.max() / len(c)
    d = np.flatnonzero(cnt)
    d = d[d >= 100]
    tens = np.bincount((d % 100) // 10, minlength=10)
    return np.concatenate([v, [top1, float(np.argmax(tens)) if len(d) else -1.0]])


def windows(target):
    """Pre-registered: obs +- 2 sd_F (posterior-predictive sd of the fitted fabrication model F)."""
    d = json.loads((ROOT / "results/B3_fabrication_model.json").read_text())
    blk = d["B3" if target == "B3" else "B1_part2"]
    ppc = blk["per_model"]["F"]["ppc"]
    n = blk["n"]
    W = {}
    for s_ in TIERS["reuse_step"] + TIERS["value"]:
        if s_ == "top1_share":
            o, sd = ppc["max_uses"]["observed"] / n, ppc["max_uses"]["pred_sd"] / n
        else:
            o, sd = ppc[s_]["observed"], ppc[s_]["pred_sd"]
        W[s_] = (o, sd, o - 2 * sd, o + 2 * sd)
    o, sd = ppc["tens_chi2_distinct"]["observed"], ppc["tens_chi2_distinct"]["pred_sd"]
    W["tens_chi2_distinct"] = (o, sd, o - 2 * sd, np.inf)
    fo = fingerprint(TARGETS[target])
    W["tens_top_bin"] = fo[AI["tens_top_bin"]]
    W["_obs"] = {s_: float(fo[AI[s_]]) for s_ in INFO_STATS}
    return W


def tier_hits(X, W):
    """Boolean matrix (replicates x tiers): all statistics of the tier inside their windows."""
    def inside(names):
        ok = np.ones(len(X), bool)
        for s_ in names:
            lo, hi = W[s_][2], W[s_][3]
            ok &= (X[:, AI[s_]] >= lo) & (X[:, AI[s_]] <= hi)
        return ok
    r = inside(TIERS["reuse"])
    rs = r & (X[:, AI["repeated_pairs_R1"]] <= W["repeated_pairs_R1"][0])
    s_ = inside(TIERS["step"])
    cr = inside(["tens_chi2_distinct"]) & (X[:, AI["tens_top_bin"]] == W["tens_top_bin"])
    cols = [r, rs, s_, r & s_, cr, r & s_ & cr]
    if "value_median_log" in W:
        v = inside(TIERS["value"])
        cols += [r & v, r & s_ & v]
    else:   # windows without the value tier (rows run before amendment 2)
        cols += [np.zeros(len(X), bool)] * 2
    return np.column_stack(cols)


def tier_dist(X, W, names):
    return np.sqrt(np.mean([((X[:, AI[s_]] - W[s_][0]) / W[s_][1]) ** 2 for s_ in names], axis=0))


# ---- simulators behind one interface: sims(us (k x d), reps, rng) -> X (k x reps x stats)
class NomenSim:
    def __init__(self, design, n, kind):
        self.design, self.n, self.kind, self.dim = design, n, kind, U_DIM

    def __call__(self, us, reps, rng):
        X = np.empty((len(us), reps, len(ALLSTATS)))
        for a, u in enumerate(us):
            th = theta_from_u(self.design, u)
            for r in range(reps):
                X[a, r] = fingerprint(simulate_nomen(th, self.n, self.kind, rng))
        return X


class B3FabSim:
    """The fitted-model benchmarks of results/B3_fabrication_model.md (F: fabrication; G_table_N: genuine
    B2-style table encoder on a names list), simulated by beale/b3_fabrication_model.py over their priors."""

    def __init__(self, model, n, Lmax):
        from beale import b3_fabrication_model as BF
        self.BF, self.model, self.n, self.Lmax = BF, model, n, Lmax
        self.kind = BF.MODELS[model][1]
        self.dim = BF.npar(model)

    def __call__(self, us, reps, rng):
        U = np.repeat(np.asarray(us, float), reps, axis=0)
        TH = self.BF.from_unit(self.kind, U, self.Lmax)
        seqs = self.BF.simulate_stats(self.model, TH, rng, self.n, seqs=True)
        X = np.array([fingerprint(s_) for s_ in seqs])
        return X.reshape(len(us), reps, len(ALLSTATS))


def _rank_key(hits, dist):
    return np.lexsort((dist, -hits))   # most hits first, then smallest mean distance


def search(sim, W, rng, N1=4000, reps2=100, n_loc=10, top=5, reps_final=2000, sig=0.05, log=None):
    """Two-stage search for the parameter setting that best reaches each tier of the fingerprint."""
    t0 = time.time()
    U1 = rng.random((N1, sim.dim))
    X1 = sim(U1, 1, rng)[:, 0]
    dists = {k: tier_dist(X1, W, TIERS[k]) for k in ("reuse", "reuse_step", "step", "crowding", "reuse_step_value")}
    cand = []
    for k, m in (("reuse", 15), ("reuse_step", 15), ("step", 10), ("crowding", 10), ("reuse_step_value", 10)):
        for i in np.argsort(dists[k])[:m]:
            if i not in cand:
                cand.append(int(i))
    Uc = U1[cand]
    X2 = sim(Uc, reps2, rng)
    H2 = np.array([tier_hits(x, W).sum(0) for x in X2])           # (k, tiers)
    D2 = {k: np.array([tier_dist(x, W, TIERS[k]).mean() for x in X2]) for k in TIER_ORDER}
    out = {"stage1_draws": N1, "stage2_candidates": len(cand), "reps_stage2": reps2}
    for ti, tier in enumerate(TIER_ORDER):
        o = _rank_key(H2[:, ti], D2[tier])[:top]
        pool_U = [Uc[i] for i in o]
        pool_h = [H2[i, ti] for i in o]
        pool_d = [D2[tier][i] for i in o]
        Ul = np.clip(np.repeat(Uc[o], n_loc, axis=0) + rng.normal(0, sig, (len(o) * n_loc, sim.dim)), 0, 1 - 1e-9)
        Xl = sim(Ul, reps2, rng)
        for a, x in enumerate(Xl):
            pool_U.append(Ul[a])
            pool_h.append(tier_hits(x, W)[:, ti].sum())
            names = TIERS[tier]
            pool_d.append(tier_dist(x, W, names).mean())
        b = _rank_key(np.array(pool_h), np.array(pool_d))[0]
        ub = pool_U[b]
        Xf = sim(ub[None, :], reps_final, rng)[0]
        hits = tier_hits(Xf, W)
        r = float(hits[:, ti].mean())
        k = int(hits[:, ti].sum())
        out[tier] = {"rate": r, "hits": k, "reps": reps_final, "ci95": _cp(k, reps_final),
                     "best_stage2_hits": int(pool_h[b]), "u": [float(x) for x in ub],
                     "all_tier_rates_at_this_theta": dict(zip(TIER_ORDER, map(float, hits.mean(0)))),
                     "P_R1_le_obs": float((Xf[:, AI["repeated_pairs_R1"]] <= W["repeated_pairs_R1"][0]).mean()),
                     "predictive": _pred(Xf, W)}
        if log:
            log(f"   {tier:10s} r={r:.4f} ({k}/{reps_final})  stage2 best {pool_h[b]}/{reps2}")
    out["sec"] = round(time.time() - t0, 1)
    return out


def _binom_cdf(k, n, p):
    from math import exp, lgamma, log
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0 if k < n else 1.0
    return sum(exp(lgamma(n + 1) - lgamma(i + 1) - lgamma(n - i + 1) + i * log(p) + (n - i) * log(1 - p))
               for i in range(k + 1))


def _cp(k, n, a=0.05):
    """Clopper-Pearson interval by bisection on the binomial cdf."""
    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            m = 0.5 * (lo + hi)
            lo, hi = (m, hi) if f(m) else (lo, m)
        return 0.5 * (lo + hi)
    lo = 0.0 if k == 0 else solve(lambda p: 1 - _binom_cdf(k - 1, n, p) < a / 2)
    hi = 1.0 if k == n else solve(lambda p: _binom_cdf(k, n, p) > a / 2)
    return [lo, hi]


INFO_STATS = ["value_median_log", "value_max_log", "coverage_1_99", "max_uses", "acf_lag2"]


def _pred(X, W):
    out = {}
    for s_ in [x for x in WIN_STATS if x in W]:
        v = X[:, AI[s_]]
        o = W[s_][0]
        out[s_] = {"obs": float(o), "mean": float(v.mean()), "sd": float(v.std()),
                   "p_two_sided": float(min(1.0, 2 * min((v <= o).mean(), (v >= o).mean())))}
    for s_ in [x for x in INFO_STATS if x not in W]:   # not in any tier; reported for information (observed value from W["_obs"])
        v = X[:, AI[s_]]
        o = W.get("_obs", {}).get(s_)
        out[s_] = {"obs": o, "mean": float(v.mean()), "sd": float(v.std())}
        if o is not None:
            out[s_]["p_two_sided"] = float(min(1.0, 2 * min((v <= o).mean(), (v >= o).mean())))
    return out


def _pred_unused(X, W):
    out = {}
    for s_ in TIERS["reuse_step"] + ["tens_chi2_distinct"]:
        v = X[:, AI[s_]]
        o = W[s_][0]
        out[s_] = {"obs": float(o), "mean": float(v.mean()), "sd": float(v.std()),
                   "p_two_sided": float(min(1.0, 2 * min((v <= o).mean(), (v >= o).mean())))}
    return out


# ---- calibration gates (run before any comparison with B3)
def _trace(th, words, rng, tab=None):
    """Encode a word list without the free-parse option, returning the code list per word."""
    tab = tab or Table(th, rng)
    enc = Encoder(tab, th, rng)
    out, per = [], []
    for w in words:
        cs = []
        for e in tab.parse(w):
            enc.maybe_restart()
            y = enc.code(e)
            enc.emit(y, out)
            cs.append(y)
        per.append(cs)
    return tab, out, per


def _base_theta(**kw):
    th = theta_from_u("random/random", np.full(U_DIM, 0.5))
    th.update({"N": 1400, "hL": 1.0, "hL_weighted": False, "s_syl": 0.3, "f_h": 0.0, "h_extra": 2, "f_vocab": 0.0,
               "n_null": 0, "p_null": 0.0, "scattered": False, "fmt": 0, "verbose": 0.5, "p_restart": 0.0,
               "q_any": 0.0, "p_free": 0.0, "dmin": 0})
    th.update(kw)
    return th


def _zipf_slope(words, per, tab, ranks=30):
    """Rank-frequency slope (log-log) of the codes that stand for a whole plaintext word."""
    cnt = {}
    for w, cs in zip(words, per):
        if len(cs) == 1 and tab.elems[tab.index.get(w, -1)] == w if w in tab.index else False:
            cnt[cs[0]] = cnt.get(cs[0], 0) + 1
    f = np.sort(list(cnt.values()))[::-1][:ranks]
    r = np.arange(1, len(f) + 1)
    return float(np.polyfit(np.log(r), np.log(f), 1)[0])


def nomen_cal(n_sim=200, seed=11):
    rng = np.random.default_rng(seed)
    res = {}
    # T1 Zipf on English prose through a word-heavy single-homophone table
    sl = {2000: [], 618: []}
    for n in sl:
        for _ in range(n_sim):
            th = _base_theta(s_syl=0.1)
            ws = []
            for w in word_stream(th, rng, "prose"):
                ws.append(w)
                if len(ws) >= n:
                    break
            tab, out, per = _trace(th, ws, rng)
            sl[n].append(_zipf_slope(ws, per, tab))
    res["T1_zipf"] = {"slope_mean_n2000": float(np.mean(sl[2000])), "slope_sd_n2000": float(np.std(sl[2000])),
                      "slope_mean_n618": float(np.mean(sl[618])), "gate": [-1.3, -0.7],
                      "pass": bool(-1.3 <= np.mean(sl[2000]) <= -0.7)}
    # T2 repeated names: identical code sequences for a recurring spelled-out surname
    def rep_rate(th, n_reg=n_sim):
        same = tot = 0
        rep3 = []
        for _ in range(n_reg):
            ws = []
            for w in word_stream(th, rng, "register"):
                if w is not None:
                    ws.append(w)
                if len(ws) >= 240:
                    break
            tab, out, per = _trace(th, ws, rng)
            seen = {}
            for w, cs in zip(ws, per):
                if w in _SU and len(cs) >= 2:
                    if w in seen:
                        tot += 1
                        same += int(seen[w] == cs)
                    seen[w] = cs
            c_ = np.array(out[:618])
            grams = {}
            for i in range(len(c_) - 2):
                k = tuple(c_[i:i + 3])
                grams[k] = grams.get(k, 0) + 1
            rep3.append(sum(v - 1 for v in grams.values() if v > 1))
        return {"identical_rate": same / max(1, tot), "pairs": tot, "repeated_code_trigrams_mean": float(np.mean(rep3))}
    res["T2_repeats"] = {
        "single_homophone_random": rep_rate(_base_theta()),
        "letters_4_homophones_random": rep_rate(_base_theta(hL=4.0)),
        "all_elements_3_homophones_random": rep_rate(_base_theta(hL=3.0, f_h=1.0, h_extra=3)),
        "all_elements_3_homophones_rotate": rep_rate(_base_theta(hL=3.0, f_h=1.0, h_extra=3, enc="rotate")),
        "all_elements_3_homophones_walk": rep_rate(_base_theta(hL=3.0, f_h=1.0, h_extra=3, enc="walk")),
    }
    res["T2_repeats"]["pass"] = bool(res["T2_repeats"]["single_homophone_random"]["identical_rate"] >= 0.95 and
                                     res["T2_repeats"]["all_elements_3_homophones_random"]["identical_rate"] <
                                     res["T2_repeats"]["single_homophone_random"]["identical_rate"])
    # T3 sparse use over the prior of every design
    fr = {}
    for d in DESIGNS:
        v = []
        for _ in range(60):
            th = theta_from_u(d, rng.random(U_DIM))
            c_, info = simulate_nomen(th, 618, "register", rng, return_info=True)
            v.append(info["distinct_over_table"])
        fr[d] = float(np.median(v))
    res["T3_sparse"] = {"median_distinct_over_table": fr, "gate": "< 0.40", "pass": bool(max(fr.values()) < 0.4)}
    # T4 M7 §18 cross-check: pure-word table, one code per word type, English prose of B3's length
    from beale.m7_codebook import prose_samples
    m7 = json.loads((ROOT / "results/M7_codebook.json").read_text())["models"]["English prose | k=1 | B3"]
    P = []
    for ws in prose_samples(618, 400, rng):
        tab = Table.__new__(Table)
        el = sorted(set(ws))
        tab.elems, tab.index = el, {e: i for i, e in enumerate(el)}
        tab.kind = np.full(len(el), 2)
        tab.syl2, tab.syl3, tab.words, tab._memo = set(), set(), set(el), {}
        perm = rng.permutation(len(el)) + 1
        tab.codes = [np.array([perm[i]], np.int64) for i in range(len(el))]
        tab.nulls, tab.maxcode, tab.n_codes = np.zeros(0, np.int64), len(el), len(el)
        _, out, _ = _trace(_base_theta(), ws, rng, tab=tab)
        f = fingerprint(np.array(out))
        P.append([f[AI["distinct_ratio"]], f[AI["top10_share"]], f[AI["singleton_share"]], f[AI["repeated_pairs_R1"]]])
    P = np.array(P)
    t4 = {}
    ok = True
    for j, (mine, theirs) in enumerate((("distinct_ratio", "distinct_ratio"), ("top10_share", "top10_share"),
                                         ("singleton_share", "singleton_share"), ("repeated_pairs_R1", "repeated_pairs"))):
        se = np.sqrt(P[:, j].var() / len(P) + theirs_sd(m7, theirs) ** 2 / 400)
        z = (P[:, j].mean() - m7[theirs]["mean"]) / se
        t4[mine] = {"here": float(P[:, j].mean()), "M7": m7[theirs]["mean"], "z": float(z)}
        ok &= abs(z) <= 3
    t4["pass"] = bool(ok)
    res["T4_M7_crosscheck"] = t4
    return res


def theirs_sd(m7, k):
    return m7[k]["sd"]


# ---- jobs (resumable): plants (power), benchmarks, targets
NOMEN_PATH = DER / "nomen_search.jsonl"
CAL_PATH = DER / "nomen_cal.json"
BUDGET_MAIN = dict(N1=3000, reps2=60, n_loc=8, top=4, reps_final=2000)
BUDGET_PLANT = dict(N1=800, reps2=25, n_loc=4, top=3, reps_final=400)
N_PLANTS = {"B3": 6, "B1_part2": 3}
N_PLANTS2 = {"B3": 3, "B1_part2": 2}
PLAIN = {"B3": ("register", 618), "B1_part2": ("prose", 314)}
BENCH = [("F", "B3"), ("G_table_N", "B3"), ("F", "B1_part2"), ("G_table_E", "B1_part2")]


def nomen_jobs():
    jobs = [("plant", d, tgt, i) for tgt in ("B3", "B1_part2") for i in range(N_PLANTS[tgt]) for d in DESIGNS]
    # amendment 2: fresh plants scored on every tier including the value tiers (power before any target search).
    # The first batch ("plant") was originally run before the amendment, without the value tiers; a rerun from
    # this code scores it on every tier too, with the amended search (results/closure_extra.md, 2026-12-10).
    jobs += [("plant2", d, tgt, i) for tgt in ("B3", "B1_part2") for i in range(N_PLANTS2[tgt]) for d in DESIGNS]
    jobs += [("bench", m, tgt, 0) for m, tgt in BENCH]
    jobs += [("target", d, tgt, 0) for tgt in ("B3", "B1_part2") for d in DESIGNS]
    return jobs


def plant_windows(design, tgt, rng, n_sd=200):
    """A pseudo-cipher from `design` at a random theta*, with windows obs +- 2 sd(theta*) (the analogue of
    B3's obs +- 2 sd_F: the predictive spread of a model that generates it). sd floored at sd_F / 4."""
    kind, n = PLAIN[tgt]
    sim = NomenSim(design, n, kind)
    u = rng.random(U_DIM)
    obs = sim(u[None, :], 1, rng)[0, 0]
    X = sim(u[None, :], n_sd, rng)[0]
    WB = windows(tgt)
    W = {}
    for s_ in WIN_STATS:
        sd = max(float(X[:, AI[s_]].std()), WB[s_][1] / 4)
        o = float(obs[AI[s_]])
        W[s_] = (o, sd, o - 2 * sd, o + 2 * sd if s_ != "tens_chi2_distinct" else np.inf)
    W["tens_top_bin"] = float(obs[AI["tens_top_bin"]])
    return u, obs, W


def nomen_search(only=None, log=print):
    done = {tuple(r["job"]) for r in _rows(NOMEN_PATH)}
    for job in nomen_jobs():
        jt = list(job)
        if tuple(jt) in done or (only and job[0] != only):
            continue
        what, d, tgt, i = job
        rng = np.random.default_rng(_stable_seed("nomen", *job))
        kind, n = PLAIN[tgt]
        t = time.time()
        log(f"{job}")
        row = {"job": jt}
        if what in ("plant", "plant2"):
            u, obs, W = plant_windows(d, tgt, rng)
            row["u_true"] = [float(x) for x in u]
            row["pseudo_obs"] = {s_: float(obs[AI[s_]]) for s_ in WIN_STATS}
            row["result"] = search(NomenSim(d, n, kind), W, rng, log=log, **BUDGET_PLANT)
        elif what == "bench":
            row["result"] = search(B3FabSim(d, n, 2000 if tgt == "B3" else 3500), windows(tgt), rng, log=log,
                                   **BUDGET_MAIN)
        else:
            sim = NomenSim(d, n, kind)
            res = search(sim, windows(tgt), rng, log=log, **BUDGET_MAIN)
            th = theta_from_u(d, res["reuse"]["u"])   # what the best reuse-tier setting looks like
            info = [simulate_nomen(th, n, kind, rng, return_info=True)[1] for _ in range(100)]
            res["best_reuse_theta"] = {k: (v if not isinstance(v, (np.floating, np.integer)) else float(v))
                                       for k, v in th.items()}
            res["best_reuse_info"] = {k: float(np.mean([x[k] for x in info])) for k in info[0]}
            row["result"] = res
        row["sec"] = round(time.time() - t, 1)
        _append(NOMEN_PATH, row)


# =================================================================================== extra target + summary
Z_THR_05 = 3.6     # family-wise alpha = 0.05 over the same 9 tests (Gumbel quantile 3.59 sd), for comparability
N_NULL_EXTRA = 30


def alpha_extra():
    """Boundary sensitivity (coordinator convention): B1[207:] with its own 30-shuffle null per S."""
    c = np.array(C["B1"][207:], np.int64)
    path = DER / "alpha_extra.jsonl"
    done = {(r["kind"], r["S"], r.get("j", -1)) for r in _rows(path)}
    for S_ in S_LIST:
        for j in range(N_NULL_EXTRA):
            if ("null", S_, j) in done:
                continue
            rng = np.random.default_rng(20_000 + 97 * j + 7 * S_)
            sc = solve_ms(rng.permutation(c), S_, seed=60_000 + j)[0]
            _append(path, {"kind": "null", "target": "B1_from207", "S": S_, "j": j, "score": sc})
        if ("real", S_, -1) not in done:
            sc, B, cuts, dec = solve_ms(c, S_, seed=7)
            _append(path, {"kind": "real", "target": "B1_from207", "S": S_, "score": sc,
                           "bounds": [int(x) for x in B[1:-1]], "decode": dec})
            print(f"REAL B1[207:] S={S_}: {sc:.4f}", flush=True)


def _alpha_summary():
    out = {"threshold_z_fw01": Z_THR, "threshold_z_fw05": Z_THR_05, "n_null": N_NULL,
           "family": [f"{t} S={s_}" for t in FAMILY for s_ in S_LIST], "null": {}, "controls": {}, "real": {}}
    nulls = {}
    for r in _rows(DER / "alpha_null.jsonl"):
        nulls.setdefault((r["target"], r["S"]), []).append(r["score"])
    for (t, s_), v in sorted(nulls.items()):
        v = np.array(v)
        out["null"][f"{t} S={s_}"] = {"n": len(v), "mean": float(v.mean()), "sd": float(v.std(ddof=1)),
                                      "max": float(v.max()),
                                      "skew": float(((v - v.mean()) ** 3).mean() / v.std() ** 3)}
    cells = {}
    for r in _rows(DER / "alpha_ctrl.jsonl"):
        cells.setdefault((r["kind"], r["S_true"], r["S_fit"], r["n"]), []).append(r)
    for k, rows in sorted(cells.items()):
        sdp = float(np.sqrt(np.mean([np.var(r["shuf"], ddof=1) for r in rows])))
        z = np.array([(r["score"] - np.mean(r["shuf"])) / sdp for r in rows])
        above = np.array([r["score"] > max(r["shuf"]) for r in rows])
        d01 = (z >= Z_THR) & above
        d05 = (z >= Z_THR_05) & above
        # conservative variant: the lift measured in units of the matching real cipher's null sd when larger
        tgt = {618: "B3", 520: "B1", 314: "B1_part2"}[k[3]]
        sdt = out["null"].get(f"{tgt} S={k[2]}", {}).get("sd", sdp)
        zc = z * sdp / max(sdp, sdt)
        out["controls"][f"{k[0]} S_true={k[1]} S_fit={k[2]} n={k[3]}"] = {
            "n_controls": len(rows), "null_sd_pooled": sdp, "acc_mean": float(np.mean([r["acc"] for r in rows])),
            "acc_min": float(np.min([r["acc"] for r in rows])), "z_median": float(np.median(z)),
            "z_min": float(z.min()), "power_fw01": float(d01.mean()), "power_fw05": float(d05.mean()),
            "target_null_sd": float(sdt), "z_conservative_min": float(zc.min()),
            "power_fw01_conservative": float(((zc >= Z_THR) & above).mean())}
    for r in _rows(DER / "alpha_real.jsonl"):
        nk = f"{r['target']} S={r['S']}"
        nl = out["null"].get(nk)
        if not nl:
            continue
        z = (r["score"] - nl["mean"]) / nl["sd"]
        out["real"][nk] = {"score": r["score"], "z": float(z), "above_all_nulls": bool(r["score"] > nl["max"]),
                           "pass_fw01": bool(z >= Z_THR and r["score"] > nl["max"]),
                           "pass_fw05": bool(z >= Z_THR_05 and r["score"] > nl["max"]),
                           "bounds": r["bounds"], "decode_head": r["decode"][:120]}
    ex = _rows(DER / "alpha_extra.jsonl")
    for s_ in S_LIST:
        v = np.array([r["score"] for r in ex if r["kind"] == "null" and r["S"] == s_])
        rr = [r for r in ex if r["kind"] == "real" and r["S"] == s_]
        if len(v) > 2 and rr:
            z = (rr[0]["score"] - v.mean()) / v.std(ddof=1)
            out["real"][f"B1[207:] S={s_} (sensitivity)"] = {"score": rr[0]["score"], "z": float(z),
                                                            "null_n": len(v), "above_all_nulls": bool(rr[0]["score"] > v.max())}
    return out


def _decision(r):
    return "reaches" if r >= 0.01 else ("excluded" if r < 0.001 else "marginal")


def _nomen_summary():
    out = {"designs": DESIGNS, "tiers": TIER_ORDER, "tier_stats": TIERS, "budget_main": BUDGET_MAIN,
           "budget_plant": BUDGET_PLANT, "decision": "reaches r >= 0.01; excluded r < 0.001; else marginal",
           "windows": {t: {k: (list(v) if isinstance(v, tuple) else v) for k, v in windows(t).items()}
                       for t in ("B3", "B1_part2")}}
    if CAL_PATH.exists():
        out["calibration"] = json.loads(CAL_PATH.read_text())
    rows = _rows(NOMEN_PATH)
    pl = {}
    for r in rows:
        what, d, tgt, i = r["job"]
        res = r["result"]
        if what in ("plant", "plant2"):
            pl.setdefault((d, tgt), []).append({t: res[t]["rate"] for t in TIER_ORDER if t in res})
        elif what == "bench":
            out.setdefault("benchmarks", {})[f"{d} | {tgt}"] = {t: {"rate": res[t]["rate"], "ci95": res[t]["ci95"],
                                                                     "P_R1_le_obs": res[t]["P_R1_le_obs"]}
                                                                 for t in TIER_ORDER}
        else:
            e = {t: {"rate": res[t]["rate"], "hits": res[t]["hits"], "reps": res[t]["reps"], "ci95": res[t]["ci95"],
                     "decision": _decision(res[t]["rate"]), "P_R1_le_obs": res[t]["P_R1_le_obs"],
                     "u": res[t]["u"]} for t in TIER_ORDER}
            e["predictive_at_best_reuse_step"] = res["reuse_step"]["predictive"]
            e["predictive_at_best_reuse"] = res["reuse"]["predictive"]
            e["best_reuse_theta"] = res["best_reuse_theta"]
            e["best_reuse_info"] = res["best_reuse_info"]
            out.setdefault("targets", {})[f"{d} | {tgt}"] = e
    for (d, tgt), v in sorted(pl.items()):
        out.setdefault("plants", {})[f"{d} | {tgt}"] = {
            "n": len(v),
            "n_by_tier": {t: sum(t in x for x in v) for t in TIER_ORDER},
            "power_not_excluded": {t: float(np.mean([x[t] >= 0.001 for x in v if t in x])) for t in TIER_ORDER
                                   if any(t in x for x in v)},
            "power_reaches": {t: float(np.mean([x[t] >= 0.01 for x in v if t in x])) for t in TIER_ORDER
                              if any(t in x for x in v)}}
    for tgt in ("B3", "B1_part2"):
        agg = {}
        for t in TIER_ORDER:
            v = [x for (d, tg), xs in pl.items() if tg == tgt for x in xs if t in x]
            if v:
                agg[t] = {"power_not_excluded": float(np.mean([x[t] >= 0.001 for x in v])),
                          "power_reaches": float(np.mean([x[t] >= 0.01 for x in v])), "n": len(v)}
        out.setdefault("plants_pooled", {})[tgt] = agg
    return out


def summary():
    res = {"status_date": time.strftime("%Y-%m-%d"), "a_alpha_sections": _alpha_summary(),
           "b_nomenclator": _nomen_summary()}
    OUT_JSON.write_text(json.dumps(res, indent=1, default=float))
    a = res["a_alpha_sections"]
    print("NULLS"); [print(f"  {k}: {v}") for k, v in a["null"].items()]
    print("CONTROLS"); [print(f"  {k}: power01 {v['power_fw01']:.2f} cons {v['power_fw01_conservative']:.2f} power05 {v['power_fw05']:.2f} z_med {v['z_median']:.1f} "
                              f"acc {v['acc_mean']:.2f} (n={v['n_controls']})") for k, v in a["controls"].items()]
    print("REAL"); [print(f"  {k}: z {v['z']:+.2f} pass01 {v.get('pass_fw01')}") for k, v in a["real"].items()]
    b = res["b_nomenclator"]
    for sec in ("plants", "benchmarks", "targets"):
        print(sec.upper())
        for k, v in b.get(sec, {}).items():
            if sec == "plants":
                print(f"  {k}: not-excl {v['power_not_excluded']} reach {v['power_reaches']}")
            else:
                print(f"  {k}: " + " ".join(f"{t}={v[t]['rate']:.4f}" for t in TIER_ORDER))
    print(f"-> {OUT_JSON.relative_to(ROOT)}")


# =================================================================================== CLI
def main(argv):
    cmd = argv[1] if len(argv) > 1 else "help"
    if cmd == "alpha-time":
        alpha_time()
    elif cmd == "alpha-null":
        alpha_null()
    elif cmd == "alpha-ctrl":
        alpha_ctrl()
    elif cmd == "alpha-real":
        alpha_real()
    elif cmd == "nomen-cal":
        r = nomen_cal()
        CAL_PATH.write_text(json.dumps(r, indent=1))
        print(json.dumps(r, indent=1))
    elif cmd == "nomen-search":
        nomen_search(only=argv[2] if len(argv) > 2 else None)
    elif cmd == "alpha-extra":
        alpha_extra()
    elif cmd == "summary":
        summary()
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
