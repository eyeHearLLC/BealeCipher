"""M8.17: GPU (MLX / Metal) adapter for the corpus_passes2 tests, built on the M8.15 backend (beale/gpu_scan.py).

gpu_scan's quad kernel is fixed to the 26-letter English table and to non-wrapping offsets. The passes here need
  * any scoring table over A = 26 or 27 symbols (27 = a counted unit without a letter; language tables for H102),
  * wrap-round positions within each book (relative addressing, H232 b).
One kernel covers both. Tables go to the GPU in int32 fixed point (scale 2^24, as gpu_scan) and are summed in
int64, so a per-start mean differs from corpus_passes2.slide / slide_tab_wrap (float64) by < 3e-8.

Batching follows gpu_scan (batches of <= 8.4 M positions; on a macOS GPU-watchdog abort the batch cap is halved
and the call repeated, gpu_scan._watchdog_retry): many books concatenated into one flat uint8 array (gpu_scan.Flat, chunk_by_size); one
thread per position; for non-wrapping tests a book keeps its starts [off, off + len - max(off)); for wrapping tests
every position is a start and reads (r + off_i) mod len inside its own book (per-position book start and length).

Completion token (2026-12-05, after M8.15 found that macOS can abort a Metal call on a shared GPU without raising):
every thread writes a per-call nonce last; gpu_scan._check_tok raises if any thread lacks it, and
gpu_scan._watchdog_retry repeats the call with a smaller batch.

Metal is not visible inside the Claude Code command sandbox: run outside it.
    .venv/bin/python -I beale/cp2_gpu.py parity [--n-books 40]
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.gpu_scan import FIX_SCALE, Flat, _check_tok, _nonce, _watchdog_retry, chunk_by_size, mx  # noqa: E402

OUT = ROOT / "data/derived/corpus_passes2"

_SRC = """
    uint s = thread_position_in_grid.x;
    int N = params[0];
    int n = params[1];
    int A = params[2];
    int wrap = params[3];
    if ((int)s >= N) return;
    long tot = 0;
    if (wrap == 0) {
        const device uint8_t* w = W + s;
        int a = w[off[0]];
        int b = w[off[1]];
        int c = w[off[2]];
        for (int i = 3; i < n; ++i) {
            int d = w[off[i]];
            tot += (long)T[((a * A + b) * A + c) * A + d];
            a = b; b = c; c = d;
        }
    } else {
        int u0 = ustart[s];
        int ul = ulen[s];
        int r = (int)s - u0;
        int a = W[u0 + (r + off[0]) % ul];
        int b = W[u0 + (r + off[1]) % ul];
        int c = W[u0 + (r + off[2]) % ul];
        for (int i = 3; i < n; ++i) {
            int d = W[u0 + (r + off[i]) % ul];
            tot += (long)T[((a * A + b) * A + c) * A + d];
            a = b; b = c; c = d;
        }
    }
    out[s] = tot;
    tok[s] = (uint8_t)params[4];   // completion token, checked on the host (gpu_scan._check_tok)
"""
_K = {}
_TFIX = {}


def _kernel():
    if "k" not in _K:
        _K["k"] = mx().fast.metal_kernel(name="cp2_slide_tok", input_names=["W", "off", "T", "params", "ustart", "ulen"],
                                         output_names=["out", "tok"], source=_SRC)
    return _K["k"]


def table_fixed(tkey):
    if tkey not in _TFIX:
        from beale.corpus_passes2 import table
        T, A = table(tkey)
        _TFIX[tkey] = (mx().array(np.round(np.asarray(T, np.float64) * FIX_SCALE).astype(np.int32)), A)
    return _TFIX[tkey]


@_watchdog_retry
def slide_table_batch(streams, offsets, tkey, wrap=False):
    """-> per stream: float64 array of the per-start mean table score (as corpus_passes2.slide), or None."""
    m = mx()
    off = np.ascontiguousarray(offsets, np.int64)
    maxo = int(off.max())
    n = len(off)
    T, A = table_fixed(tkey)
    res = [None] * len(streams)
    lens = [len(x) for x in streams]
    for g in chunk_by_size(lens):
        g = [i for i in g if (lens[i] > 0 if wrap else lens[i] > maxo)]
        if not g:
            continue
        F = Flat([np.asarray(streams[i], np.uint8) for i in g], 0 if wrap else maxo + 1)
        N = F.n
        if wrap:
            us = m.array(np.repeat(F.offs, F.lens).astype(np.int32))
            ul = m.array(np.repeat(F.lens, F.lens).astype(np.int32))
        else:
            us = ul = m.array(np.zeros(1, np.int32))
        nonce = _nonce()
        out, tok = _kernel()(inputs=[F.arr, m.array(off.astype(np.int32)), T,
                                     m.array(np.array([N, n, A, int(wrap), nonce], np.int32)), us, ul],
                             grid=(N, 1, 1), threadgroup=(256, 1, 1), output_shapes=[(N,), (N,)],
                             output_dtypes=[m.int64, m.uint8])
        m.eval(out, tok)
        _check_tok(tok, nonce)  # a silently aborted command buffer leaves threads without the token -> retry
        tot = np.asarray(out)
        for j, i in enumerate(g):
            o, L = int(F.offs[j]), int(F.lens[j])
            k = L if wrap else L - maxo
            res[i] = tot[o: o + k].astype(np.float64) / FIX_SCALE / (n - 3)
    return res


def parity(n_books=40):
    """GPU vs CPU (corpus_passes2.slide) for one test of every stream kind and table, incl. wrap and 27 symbols."""
    from beale.corpus_passes2 import ROWS, row_tests, sample_books, slide, target_offsets
    from beale.gpu_scan import quad_stats
    books = [b for _, b in sample_books(n_books, shard_index=-4)]
    tests = []
    for row in ("H103", "H104", "H105", "H106", "H107", "H108", "H109", "H232b"):
        tests += row_tests(row)[:2]
    tests.append(("w", "B3", "fr26", False))
    rep = {"n_books": len(books), "tests": [], "max_abs_diff": 0.0, "mismatch": []}
    for st, tg, tkey, wrap in tests:
        off, _ = target_offsets(tg)
        S_ = [b.stream(st) for b in books]
        t0 = time.time()
        g = slide_table_batch(S_, off, tkey, wrap)
        tg_s = time.time() - t0
        n_ok = 0
        for b, x, y in zip(books, S_, g):
            c = slide(x, off, tkey, wrap) if len(x) > 3 else None
            if c is None or y is None:
                if (c is None) != (y is None) and not (c is not None and len(c) < 1):
                    rep["mismatch"].append([st, tg, "none"])
                continue
            d = float(np.abs(c - y).max())
            rep["max_abs_diff"] = max(rep["max_abs_diff"], d)
            a_, b_ = quad_stats(c), quad_stats(y)
            if d > 1e-6 or a_["start"] != b_["start"] or round(a_["z"], 3) != round(b_["z"], 3):
                rep["mismatch"].append([st, tg, d, a_["start"], b_["start"]])
            n_ok += 1
        rep["tests"].append({"stream": st, "target": tg, "table": tkey, "wrap": wrap, "books": n_ok,
                             "gpu_secs": round(tg_s, 2), "units": int(sum(len(x) for x in S_))})
        print(rep["tests"][-1], flush=True)
    rep["pass"] = not rep["mismatch"] and rep["max_abs_diff"] < 1e-6
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "gpu_parity.json").write_text(json.dumps(rep, indent=1))
    print("PASS" if rep["pass"] else "FAIL", rep["max_abs_diff"], flush=True)
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["parity"])
    ap.add_argument("--n-books", type=int, default=40)
    a = ap.parse_args()
    parity(a.n_books)
