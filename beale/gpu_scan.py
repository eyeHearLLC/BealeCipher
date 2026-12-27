"""M8.15: GPU (Apple MLX / Metal) backend for the sliding-start key scans.

Ports, with CPU parity, the per-start kernels that dominate the corpus passes:

  quad    m6_keysearch.slide_scores: mean quadgram log10-prob of the decode W[s + c_i - 1] at every start s
  alpha   alpha_keysearch.alpha_scan: alphabet-step rate of the true order minus the mean of 8 shuffled
          orders, restricted to prose-like windows (nonprose_mask + _bad_fraction)
and the per-book wrappers built on them:
  score_words_gpu   = gutenberg_scan.scan_words (quad + alpha targets) on word-initial streams
  score_body_gpu    = gutenberg_scan.score_body fields (both hyphen conventions) from cached streams
  score_letters_gpu = letter_scan.score_letters on letter streams

Batching: many books are concatenated into one flat uint8 stream; one GPU thread per start of the flat
stream; each book keeps only its own valid starts [off, off + len - maxc + 1). The offsets vector is
arbitrary (c - 1 for the plain book cipher; e.g. cumsum(c) - 1 for relative addressing, H232 b).

Exactness:
  quad   P4 is turned into int32 fixed point (scale 2^24, per-entry error <= 3e-8) and summed in int64 on
         the GPU, so the per-start mean differs from the float64 CPU value by < 3e-8 regardless of order.
  alpha  all GPU outputs are integer counts; the float64 statistics are then formed on the CPU with the
         same numpy expressions as alpha_keysearch.scan, so alpha results are bit-identical.
  z, start, top3 are computed by the same numpy code as gutenberg_scan._stats.

Metal is not visible inside the Claude Code command sandbox: run GPU jobs outside it.

    .venv/bin/python -m beale.gpu_scan parity [--n-books 200]     # parity gate -> data/derived/gpu_backend/
    .venv/bin/python -m beale.gpu_scan speed                       # GPU vs numba timing
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT_DIR = ROOT / "data/derived/gpu_backend"

_mx = None
_K = {}
FIX_SCALE = 2.0 ** 24
MAX_FLAT = 1 << 23          # positions per GPU call (8.4 M): keeps each Metal command well under the macOS watchdog


def mx():
    global _mx
    if _mx is None:
        import mlx.core as m
        _mx = m
    return _mx


# ============================================================================================ kernels
_QUAD_SRC = """
    uint s = thread_position_in_grid.x;
    int N = params[0];
    int n = params[1];
    if ((int)s >= N) return;
    const device uint8_t* w = W + s;
    int a = w[off[0]];
    int b = w[off[1]];
    int cc = w[off[2]];
    long tot = 0;
    for (int i = 3; i < n; ++i) {
        int d = w[off[i]];
        tot += (long)p4[((a * 26 + b) * 26 + cc) * 26 + d];
        a = b; b = cc; cc = d;
    }
    out[s] = tot;
    tok[s] = (uint8_t)params[2];   // completion token (checked on the host)
"""

# K orders of the cipher at once (row j of offs = order j); counts of steps 0 or +1 between consecutive
# decoded letters, as alpha_keysearch.slide_alpha; plus the count of 'bad' (non-prose) positions hit by
# order 0 (_bad_fraction).
_ALPHA_SRC = """
    uint s = thread_position_in_grid.x;
    int N = params[0];
    int n = params[1];
    int K = params[2];
    if ((int)s >= N) return;
    const device uint8_t* w = W + s;
    for (int j = 0; j < K; ++j) {
        const device int* o = offs + j * n;
        int prev = w[o[0]];
        int k = 0;
        for (int i = 1; i < n; ++i) {
            int x = w[o[i]];
            int d = x - prev;
            if (d == 0 || d == 1) k += 1;
            prev = x;
        }
        cnt[j * N + s] = k;
    }
    const device uint8_t* bb = bad + s;
    int kb = 0;
    for (int i = 0; i < n; ++i) kb += bb[offs[i]];
    nbad[s] = kb;
    tok[s] = (uint8_t)params[3];   // completion token
"""

# nonprose_mask numerators, per position i of the flat stream, with the window clipped to i's own unit
# (book or segment): X = sum_l c_l (c_l - 1) over the win-word window, STEP = number of adjacent pairs
# (inside the window) whose step is 0 or +1.
_MASK_SRC = """
    uint i = thread_position_in_grid.x;
    int N = params[0];
    int win = params[1];
    if ((int)i >= N) return;
    int u0 = ustart[i];
    int ul = ulen[i];
    if (ul < win) { X[i] = 0; STEP[i] = 0; return; }
    int r = (int)i - u0 - win / 2;
    if (r < 0) r = 0;
    if (r > ul - win) r = ul - win;
    int lo = u0 + r;
    int c[26];
    for (int l = 0; l < 26; ++l) c[l] = 0;
    int st = 0;
    int prev = W[lo];
    c[prev] += 1;
    for (int j = 1; j < win; ++j) {
        int x = W[lo + j];
        c[x] += 1;
        int d = x - prev;
        if (d == 0 || d == 1) st += 1;
        prev = x;
    }
    int xx = 0;
    for (int l = 0; l < 26; ++l) xx += c[l] * (c[l] - 1);
    X[i] = xx;
    STEP[i] = st;
"""


def _kernel(name):
    if name not in _K:
        m = mx()
        if name == "quad":
            _K[name] = m.fast.metal_kernel(name="beale_quad", input_names=["W", "off", "p4", "params"],
                                           output_names=["out", "tok"], source=_QUAD_SRC)
        elif name == "alpha":
            _K[name] = m.fast.metal_kernel(name="beale_alpha", input_names=["W", "bad", "offs", "params"],
                                           output_names=["cnt", "nbad", "tok"], source=_ALPHA_SRC)
        elif name == "mask":
            _K[name] = m.fast.metal_kernel(name="beale_mask", input_names=["W", "ustart", "ulen", "params"],
                                           output_names=["X", "STEP"], source=_MASK_SRC)
    return _K[name]


_P4FIX = None


def p4_fixed():
    global _P4FIX
    if _P4FIX is None:
        from beale.m6_keysearch import P4
        _P4FIX = mx().array(np.round(np.asarray(P4, np.float64) * FIX_SCALE).astype(np.int32))
    return _P4FIX


# ============================================================================================ batching
class Flat:
    """Several int streams (values 0..25) concatenated into one uint8 GPU array, padded by `pad` zeros."""

    def __init__(self, streams, pad):
        self.lens = np.array([len(x) for x in streams], np.int64)
        self.offs = np.concatenate([[0], np.cumsum(self.lens)])[:-1]
        total = int(self.lens.sum())
        host = np.zeros(total + pad, np.uint8)
        for o, x in zip(self.offs, streams):
            host[o: o + len(x)] = x
        self.host = host
        self.n = total
        self.arr = mx().array(host)


_TABLES = {}


def fixed_table(table=None):
    """A 26^4 log-probability table (default: the English P4) as int32 fixed point (scale 2^24) on the GPU.
    Exact for float32 tables with 0.5 <= |x| < 128 (every entry of P4); otherwise error <= 3e-8 per entry."""
    if table is None:
        return p4_fixed()
    t = np.asarray(table, np.float64).ravel()
    if t.size != 26 ** 4:
        raise ValueError("table must have 26^4 entries (quadgram code ((a*26+b)*26+c)*26+d)")
    if np.abs(t).max() >= 127.0:
        raise ValueError("table entries must lie in (-127, 127) for the int32 fixed point")
    key = hash(t.tobytes())
    if key not in _TABLES:
        _TABLES[key] = mx().array(np.round(t * FIX_SCALE).astype(np.int32))
    return _TABLES[key]


def _quad_flat(F, offsets, table=None):
    m = mx()
    off = np.ascontiguousarray(offsets, np.int32)
    N = F.n  # one thread per real position; invalid (book-crossing) starts are discarded later
    k = _kernel("quad")
    nonce = _nonce()
    out, tok = k(inputs=[F.arr, m.array(off), fixed_table(table), m.array(np.array([N, len(off), nonce], np.int32))],
                 grid=(N, 1, 1), threadgroup=(256, 1, 1), output_shapes=[(N,), (N,)],
                 output_dtypes=[m.int64, m.uint8])
    m.eval(out, tok)
    _check_tok(tok, nonce)
    return np.asarray(out)


_CAP = [MAX_FLAT]
_NONCE = [0]


def _nonce():
    """Per-call token 1..255, written by every thread last."""
    _NONCE[0] = _NONCE[0] % 255 + 1
    return _NONCE[0]


def _check_tok(tok, nonce):
    """An aborted command buffer does not always raise; then some threads never wrote their outputs."""
    bad = int((np.asarray(tok) != nonce).sum())
    if bad:
        raise RuntimeError(f"Command buffer incomplete: {bad} threads without token (silent abort)")


def _watchdog_retry(fn):
    """macOS aborts Metal command buffers that run too long while the GPU is shared ('Impacting Interactivity').
    The scan functions are pure, so on that error the batch size is halved and the call repeated."""
    import functools

    @functools.wraps(fn)
    def wrap(*a, **k):
        while True:
            try:
                return fn(*a, **k)
            except RuntimeError as e:
                if ("Interactivity" not in str(e) and "Command buffer" not in str(e)) or _CAP[0] <= (1 << 18):
                    raise
                _CAP[0] //= 2
                print(f"gpu_scan: GPU watchdog abort; batch cap now {_CAP[0]:,} positions", flush=True)
    return wrap


def chunk_by_size(lens, cap=None):
    """Index groups whose total length stays <= cap (a single longer stream gets a group of its own)."""
    cap = cap or _CAP[0]
    groups, cur, tot = [], [], 0
    for i, L in enumerate(lens):
        if cur and tot + L > cap:
            groups.append(cur)
            cur, tot = [], 0
        cur.append(i)
        tot += int(L)
    if cur:
        groups.append(cur)
    return groups


@_watchdog_retry
def slide_quad_batch(streams, offsets, table=None):
    """-> list of float64 arrays: per stream, the m6_keysearch.slide_scores value at every valid start
    (None for a stream shorter than max(offsets) + 1). offsets = c - 1 for the plain book cipher; any
    non-negative offsets work (e.g. cumsum(c) - 1 for relative addressing). table: a 26^4 log-prob table
    (default English P4), e.g. a per-language quadgram table."""
    offsets = np.asarray(offsets, np.int64)
    maxo = int(offsets.max())
    m = len(offsets) - 3
    res = [None] * len(streams)
    for g in chunk_by_size([len(streams[i]) for i in range(len(streams))]):
        F = Flat([streams[i] for i in g], maxo + 1)
        tot = _quad_flat(F, offsets, table)
        for j, i in enumerate(g):
            N = int(F.lens[j]) - maxo
            if N <= 0:
                continue
            o = int(F.offs[j])
            res[i] = tot[o: o + N].astype(np.float64) / FIX_SCALE / m
    return res


# ============================================================================================ stats (== CPU)
def quad_stats(sc):
    """gutenberg_scan._stats, verbatim."""
    n = len(sc)
    mean, sd = float(sc.mean()), float(sc.std())
    k = min(3, n)
    top = np.argpartition(sc, n - k)[n - k:]
    top = top[np.argsort(sc[top])[::-1]]
    zf = lambda v: (float(v) - mean) / (sd + 1e-12)  # noqa: E731
    b = int(top[0])
    return {"best": float(sc[b]), "start": b + 1, "z": round(zf(sc[b]), 4), "mean": mean, "sd": sd,
            "n_starts": n, "top3": [[int(s) + 1, round(zf(sc[s]), 3)] for s in top]}


_PERM = {}


def shuffles(c, n_shuffle=8, seed=0):
    """The shuffled orders alpha_keysearch.scan draws (default_rng(seed), sequential permutations)."""
    key = (np.asarray(c).tobytes(), n_shuffle, seed)
    if key not in _PERM:
        rng = np.random.default_rng(seed)
        _PERM[key] = [rng.permutation(np.asarray(c, np.int64)) for _ in range(n_shuffle)]
    return _PERM[key]


def _alpha_units(streams, c, seg):
    """Alpha units, following gutenberg_scan._alpha / letter_scan._alpha: a stream <= 2*seg is one unit;
    a longer one is cut into overlapping segments [off, off + seg + maxc - 1)."""
    maxc = int(np.max(c))
    units = []  # (stream index, segment offset, array)
    for i, W in enumerate(streams):
        if W is None or len(W) < maxc:
            continue
        if len(W) <= 2 * seg:
            units.append((i, 0, W))
        else:
            for off in range(0, len(W) - maxc + 1, seg):
                units.append((i, off, W[off: off + seg + maxc - 1]))
    return units


def _alpha_unit_result(cnt, nbad, n, n_unit, max_bad):
    """alpha_keysearch.scan's statistics from the integer counts (same numpy expressions)."""
    N = n_unit
    if N < 2:
        return None
    sc = cnt[0] / (n - 1)
    base = np.mean([cnt[j] / (n - 1) for j in range(1, cnt.shape[0])], axis=0)
    ex = sc - base
    ok = nbad / n <= max_bad
    if ok.sum() < 100:
        return None
    v = np.where(ok, ex, -9.0)
    b = int(np.argmax(v))
    mm, sd = ex[ok].mean(), ex[ok].std()
    return {"best_rate": float(sc[b]), "best_excess": float(ex[b]), "start": b + 1,
            "z": float((ex[b] - mm) / (sd + 1e-12)), "n_starts": int(ok.sum()), "excluded_starts": int((~ok).sum())}


@_watchdog_retry
def alpha_batch(streams, c, seg=2_000_000, max_bad=0.05, n_shuffle=8, seed=0, win=100, ioc_max=0.20,
                step_max=0.40):
    """-> list (per stream) of the dict gutenberg_scan._alpha returns (letter_scan._alpha with seg=1e6), or None."""
    m = mx()
    c = np.asarray(c, np.int64)
    n = len(c)
    maxc = int(c.max())
    orders = [c] + shuffles(c, n_shuffle, seed)
    offs = np.ascontiguousarray(np.stack(orders) - 1, np.int32)
    units = _alpha_units(streams, c, seg)
    per_unit = [None] * len(units)
    for g in chunk_by_size([len(u[2]) for u in units]):
        arrs = [units[i][2] for i in g]
        F = Flat(arrs, maxc + 1)
        # prose mask, per unit (window clipped to the unit)
        ustart = np.repeat(F.offs, F.lens).astype(np.int32)
        ulen = np.repeat(F.lens, F.lens).astype(np.int32)
        X, STEP = _kernel("mask")(inputs=[F.arr, m.array(ustart), m.array(ulen),
                                          m.array(np.array([F.n, win], np.int32))],
                                  grid=(F.n, 1, 1), threadgroup=(256, 1, 1), output_shapes=[(F.n,), (F.n,)],
                                  output_dtypes=[m.int32, m.int32])
        m.eval(X, STEP)
        X = np.asarray(X).astype(np.float64)
        STEP = np.asarray(STEP).astype(np.float64)
        bad = (X / (win * (win - 1)) > ioc_max) | (STEP / (win - 1) > step_max)
        for j in range(len(g)):  # nonprose_mask: all False for a unit shorter than win
            if F.lens[j] < win:
                bad[F.offs[j]: F.offs[j] + F.lens[j]] = False
        badh = np.zeros(F.n + maxc + 1, np.uint8)
        badh[:F.n] = bad
        K = offs.shape[0]
        nonce = _nonce()
        cnt, nbad, tok = _kernel("alpha")(inputs=[F.arr, m.array(badh), m.array(offs.ravel()),
                                                  m.array(np.array([F.n, n, K, nonce], np.int32))],
                                          grid=(F.n, 1, 1), threadgroup=(256, 1, 1),
                                          output_shapes=[(K * F.n,), (F.n,), (F.n,)],
                                          output_dtypes=[m.int32, m.int32, m.uint8])
        m.eval(cnt, nbad, tok)
        _check_tok(tok, nonce)
        cnt = np.asarray(cnt).reshape(K, F.n)
        nbad = np.asarray(nbad)
        for j, ui in enumerate(g):
            N = int(F.lens[j]) - maxc + 1
            o = int(F.offs[j])
            per_unit[ui] = _alpha_unit_result(cnt[:, o: o + N].astype(np.float64), nbad[o: o + N], n, N, max_bad)
    # combine segments as gutenberg_scan._alpha does
    out = [None] * len(streams)
    seen = {}
    for (i, off, W), r in zip(units, per_unit):
        long_ = len(streams[i]) > 2 * seg
        if not long_:
            out[i] = r
            continue
        st = seen.setdefault(i, {"best": None, "n_ok": 0, "n_ex": 0, "k": 0})
        st["k"] += 1
        if r is None:
            continue
        st["n_ok"] += r["n_starts"]
        st["n_ex"] += r["excluded_starts"]
        r = dict(r)
        r["start"] += off
        if st["best"] is None or r["z"] > st["best"]["z"]:
            st["best"] = r
    for i, st in seen.items():
        b = st["best"]
        if b is not None:
            b.update(n_starts=st["n_ok"], excluded_starts=st["n_ex"], segments=st["k"])
        out[i] = b
    return out


# ============================================================================================ per-book wrappers
def scan_words_gpu(streams, targets, alpha_seg=2_000_000):
    """gutenberg_scan.scan_words for many word-initial streams at once.
    -> list of {"quad": {name: stats|None}, "alpha": {name: dict|None}} (as scan_words)."""
    out = [{stat: {} for stat in targets} for _ in streams]
    for stat, tg in targets.items():
        for name, c in tg.items():
            c = np.asarray(c, np.int64)
            maxc = int(c.max())
            idx = [i for i, W in enumerate(streams) if W is not None and len(W) >= maxc]
            sub = [streams[i] for i in idx]
            if stat == "quad":
                res = slide_quad_batch(sub, c - 1)
                res = [quad_stats(r) if r is not None and len(r) >= 1 else None for r in res]
            else:
                res = alpha_batch(sub, c, seg=alpha_seg)
            for i in range(len(streams)):
                out[i][stat][name] = None
            for i, r in zip(idx, res):
                out[i][stat][name] = r
    return out


def score_letters_gpu(streams, targets=None, alpha=False):
    """letter_scan.score_letters for many letter streams at once."""
    if targets is None:
        from beale.letter_scan import TARGETS_L as targets
    tg = {"quad": targets}
    if alpha:
        tg["alpha"] = targets
    return scan_words_gpu(streams, tg, alpha_seg=1_000_000)


def score_bodies_gpu(books):
    """gutenberg_scan.score_body's fields (no hits) for many books given their cached streams:
    books = [{"W": word initials (hyphens joined), "Wh": word initials (hyphens split)}, ...].
    Hits (z >= 7) are re-derived on the CPU from the source text with gutenberg_scan.find_hits."""
    from beale.gutenberg_scan import TARGETS, TARGETS_HS, TOKENIZER, min_words
    mw = min_words()
    fields = []
    for b in books:
        f = {"tok": TOKENIZER, "n_words": int(len(b["W"]))}
        if len(b["W"]) < mw:
            f["status"] = "too_short"
        fields.append(f)
    ok = [i for i, f in enumerate(fields) if "status" not in f]
    r1 = scan_words_gpu([books[i]["W"] for i in ok], TARGETS)
    for i, r in zip(ok, r1):
        fields[i].update(r)
    hs = [i for i in ok if len(books[i]["Wh"]) != len(books[i]["W"])]
    r2 = scan_words_gpu([books[i]["Wh"] for i in hs], TARGETS_HS)
    for i, r in zip(hs, r2):
        fields[i]["n_words_hs"] = int(len(books[i]["Wh"]))
        fields[i]["quad_hs"], fields[i]["alpha_hs"] = r["quad"], r["alpha"]
    return fields


# ============================================================================================ parity / speed
def _sample_books(n_books, seed=0):
    """Local books for the parity gate: the 32 + 65 local corpus texts, then rows of the first manu shard."""
    from beale.ngram import strip_gutenberg
    out = []
    for d in (ROOT / "data/corpus/gutenberg", ROOT / "data/corpus/keys"):
        for f in sorted(d.glob("*.txt")):
            out.append((f"{d.name}/{f.name}", strip_gutenberg(f.read_text(errors="ignore"))))
    from beale.hf_scan import Source
    src = Source("manu")
    for p in src.files():
        for pid, raw, t in src.iter_books(p):
            if len(out) >= n_books:
                return out
            if pid is None:
                continue
            out.append((f"manu/{raw}", strip_gutenberg(t)))
    return out


def _doi_controls():
    """The M6 v3 controls: DoI (Beale numbering) buried at word 50,001 of the Federalist / Moby-Dick (B2),
    and the hyphen control (a 618-letter message keyed to Moby-Dick from word 60,000, numbered with
    hyphenated words as two)."""
    from beale import stats as S
    from beale.m6_keysearch import word_initials, tokenize
    from beale.ngram import strip_gutenberg
    d = json.loads((ROOT / "data/derived/doi_beale.json").read_text())
    doi = np.array([ord(e["word"][0].lower()) - 97 if e["word"][0].isalpha() else 0 for e in d["words"]])
    b2 = np.asarray(S.load_ciphers()["B2"], np.int64)
    ctl = {}
    for lab, f in (("federalist", "pg1404.txt"), ("moby_dick", "pg2701.txt")):
        host = word_initials(strip_gutenberg((ROOT / "data/corpus/gutenberg" / f).read_text(errors="ignore")))
        ctl[f"doi_in_{lab}"] = (np.concatenate([host[:50_000], doi, host[50_000:]]), b2, 50_001)
    # hyphen control
    body = strip_gutenberg((ROOT / "data/corpus/gutenberg/pg2701.txt").read_text(errors="ignore"))
    Wh = word_initials(body, split_hyphens=True)
    W1 = word_initials(body)
    rng = np.random.default_rng(17)
    from beale.m7_alpha_bands import english
    plain = english(618, rng)
    s0, span = 60_000, 975
    key = Wh[s0: s0 + span]
    pos = {L: np.flatnonzero(key == L) + 1 for L in range(26)}
    c = np.array([rng.choice(pos[L]) if len(pos[L]) else rng.integers(1, span + 1) for L in plain], np.int64)
    ctl["hyphen_key_scan_split"] = (Wh, c, s0 + 1)
    ctl["hyphen_key_scan_joined"] = (W1, c, None)
    return ctl


def parity(n_books=200):
    """Parity gate: GPU vs CPU (numba) on n_books local books (all score_body statistics, both hyphen
    conventions), the letter-stream quad, and the DoI / hyphen controls."""
    os.environ.setdefault("NUMBA_NUM_THREADS", "2")
    from beale.gutenberg_scan import TARGETS, TARGETS_HS, scan_words
    from beale.m6_keysearch import P4, slide_scores, word_initials
    from beale.letter_scan import TARGETS_L, letter_stream
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rep = {"n_books": 0, "max_abs_quad_diff": 0.0, "quad_checks": 0, "quad_mismatch": [], "alpha_checks": 0,
           "alpha_mismatch": [], "letter_checks": 0, "letter_mismatch": [], "controls": {}}

    def cmp_quad(tag, W, c, gpu_sc):
        cpu = slide_scores(np.ascontiguousarray(W, np.int64), np.asarray(c, np.int64), P4)
        diff = float(np.abs(cpu - gpu_sc).max())
        rep["max_abs_quad_diff"] = max(rep["max_abs_quad_diff"], diff)
        return cpu, diff

    books = _sample_books(n_books)
    t0 = time.time()
    streams = [(name, word_initials(body), word_initials(body, split_hyphens=True), letter_stream(body))
               for name, body in books]
    rep["tokenise_secs"] = round(time.time() - t0, 1)
    # --- per-start quad parity (every start, every quad target, both conventions) + stats
    for conv, tg, si in (("joined", TARGETS, 1), ("split", TARGETS_HS, 2)):
        Ws = [s[si] for s in streams]
        for name, c in tg["quad"].items():
            g = slide_quad_batch(Ws, c - 1)
            for (bname, *_), W, gs in zip(streams, Ws, g):
                if gs is None:
                    continue
                cpu, diff = cmp_quad(bname, W, c, gs)
                a, b = quad_stats(cpu), quad_stats(gs)
                rep["quad_checks"] += 1
                if diff > 1e-4 or a["start"] != b["start"] or round(a["z"], 3) != round(b["z"], 3):
                    rep["quad_mismatch"].append([bname, conv, name, diff, a["start"], b["start"], a["z"], b["z"]])
        # alpha parity: full scan_words alpha dict equality
        ga = scan_words_gpu(Ws, {"alpha": tg["alpha"]})
        for (bname, *_), W, r in zip(streams, Ws, ga):
            ca = scan_words(np.ascontiguousarray(W, np.int64), {"alpha": tg["alpha"]})
            for name in tg["alpha"]:
                rep["alpha_checks"] += 1
                x, y = ca["alpha"][name], r["alpha"][name]
                if x != y:
                    rep["alpha_mismatch"].append([bname, conv, name, x, y])
        print(f"{conv}: quad checks {rep['quad_checks']} (max |diff| {rep['max_abs_quad_diff']:.2e}, "
              f"{len(rep['quad_mismatch'])} mismatches), alpha checks {rep['alpha_checks']} "
              f"({len(rep['alpha_mismatch'])} mismatches)", flush=True)
    # --- letter streams (quad, as letter_scan)
    Ls = [s[3] for s in streams]
    for name, c in TARGETS_L.items():
        g = slide_quad_batch(Ls, c - 1)
        for (bname, *_), L, gs in zip(streams, Ls, g):
            if gs is None:
                continue
            cpu, diff = cmp_quad(bname, L, c, gs)
            a, b = quad_stats(cpu), quad_stats(gs)
            rep["letter_checks"] += 1
            if diff > 1e-4 or a["start"] != b["start"] or round(a["z"], 3) != round(b["z"], 3):
                rep["letter_mismatch"].append([bname, name, diff, a["start"], b["start"], a["z"], b["z"]])
    print(f"letters: {rep['letter_checks']} checks, {len(rep['letter_mismatch'])} mismatches", flush=True)
    rep["n_books"] = len(streams)
    rep["n_words_total"] = int(sum(len(s[1]) for s in streams))
    # --- controls
    for lab, (W, c, true) in _doi_controls().items():
        g = slide_quad_batch([W], c - 1)[0]
        cpu, diff = cmp_quad(lab, W, c, g)
        a, b = quad_stats(cpu), quad_stats(g)
        row = {"cpu_start": a["start"], "gpu_start": b["start"], "cpu_z": round(a["z"], 3), "gpu_z": round(b["z"], 3),
               "max_abs_diff": diff, "true_start": true}
        if lab.startswith("doi"):
            from beale.alpha_keysearch import alpha_scan
            ca = alpha_scan(np.ascontiguousarray(W, np.int64), c)
            ga = alpha_batch([W], c)[0]
            row["alpha_cpu_z"], row["alpha_gpu_z"] = round(ca["z"], 3), round(ga["z"], 3)
            row["alpha_identical"] = ca == ga
        rep["controls"][lab] = row
        print(lab, row, flush=True)
    rep["pass"] = (not rep["quad_mismatch"] and not rep["alpha_mismatch"] and not rep["letter_mismatch"]
                   and rep["max_abs_quad_diff"] <= 1e-4
                   and all(r["cpu_start"] == r["gpu_start"] and r["cpu_z"] == r["gpu_z"]
                           for r in rep["controls"].values()))
    (OUT_DIR / "parity.json").write_text(json.dumps(rep, indent=1, default=str))
    print("PASS" if rep["pass"] else "FAIL", flush=True)
    return rep


def speed(n_books=60, reps=3):
    """Throughput of the quad kernel (GPU, batched) vs numba slide_scores (NUMBA_NUM_THREADS threads),
    and of the alpha statistic; starts per second per target."""
    os.environ.setdefault("NUMBA_NUM_THREADS", "2")
    import numba
    from beale.gutenberg_scan import TARGETS, scan_words
    from beale.m6_keysearch import P4, slide_scores, word_initials
    books = _sample_books(n_books)
    Ws = [word_initials(b) for _, b in books]
    tot = sum(len(w) for w in Ws)
    c = TARGETS["quad"]["B3"]
    res = {"n_books": len(Ws), "n_words": int(tot), "numba_threads": numba.get_num_threads()}
    slide_quad_batch(Ws[:2], c - 1)  # compile
    t = time.time()
    for _ in range(reps):
        slide_quad_batch(Ws, c - 1)
    res["gpu_quad_starts_per_s"] = tot * reps / (time.time() - t)
    slide_scores(Ws[0], c, P4)
    t = time.time()
    for W in Ws[:20]:
        slide_scores(W, c, P4)
    res["cpu_quad_starts_per_s"] = sum(len(w) for w in Ws[:20]) / (time.time() - t)
    ta = {"alpha": {"B3": TARGETS["alpha"]["B3"]}}
    scan_words_gpu(Ws[:2], ta)
    t = time.time()
    scan_words_gpu(Ws, ta)
    res["gpu_alpha_starts_per_s"] = tot / (time.time() - t)
    t = time.time()
    for W in Ws[:10]:
        scan_words(W, ta)
    res["cpu_alpha_starts_per_s"] = sum(len(w) for w in Ws[:10]) / (time.time() - t)
    res["quad_speedup"] = res["gpu_quad_starts_per_s"] / res["cpu_quad_starts_per_s"]
    res["alpha_speedup"] = res["gpu_alpha_starts_per_s"] / res["cpu_alpha_starts_per_s"]
    print(json.dumps(res, indent=1), flush=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "speed_scan.json").write_text(json.dumps(res, indent=1))
    return res


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["parity", "speed"])
    ap.add_argument("--n-books", type=int, default=None)
    a = ap.parse_args(argv)
    if a.cmd == "parity":
        parity(a.n_books or 200)
    else:
        speed(a.n_books or 60)


if __name__ == "__main__":
    main()
