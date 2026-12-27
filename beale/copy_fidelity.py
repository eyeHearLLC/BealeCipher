"""How faithful is one local Gutenberg copy to another, for a key search?

A book-cipher key search only survives where the word sequence is unchanged over a whole key span:
one inserted or deleted word shifts the numbering of everything after it. So for books present in
both copies, this measures the share of L-word windows of copy A (default L = 1000, about B3's key
span) whose sequence of word initials (what the search sees; case and accents don't matter) occurs
unchanged somewhere in copy B (rolling hash, O(n)).

    .venv/bin/python -m beale.copy_fidelity <source_a> <source_b> [n_books] [L]
    -> results/copy_fidelity_<a>_<b>.json
"""
import json
import sys
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.hf_scan import Source  # noqa: E402
from beale.m6_keysearch import word_initials  # noqa: E402
from beale.ngram import strip_gutenberg  # noqa: E402

BASE = np.uint64(1_000_003)


@njit(cache=True)
def window_hashes(x, L):
    n = len(x)
    if n < L:
        return np.zeros(0, np.uint64)
    B = np.uint64(1_000_003)
    P = np.zeros(n + 1, np.uint64)
    for i in range(n):
        P[i + 1] = P[i] * B + np.uint64(x[i] + 1)
    BL = np.uint64(1)
    for _ in range(L):
        BL = BL * B
    out = np.empty(n - L + 1, np.uint64)
    for i in range(n - L + 1):
        out[i] = P[i + L] - P[i] * BL
    return out


def clean_fraction(a, b, L):
    ha, hb = window_hashes(a, L), window_hashes(b, L)
    if len(ha) == 0:
        return None
    return float(np.isin(ha, hb).mean())


def books(src, want=None, limit=None):
    got = {}
    for f in src.files():
        for bid, raw, t in src.iter_books(f):
            if bid is None or bid in got or (want is not None and bid not in want):
                continue
            got[bid] = t
            if limit and len(got) >= limit:
                return got
    return got


def main(a_key, b_key, n=200, L=1000):
    A, B = Source(a_key), Source(b_key)
    b_ids = set()
    import pyarrow.parquet as pq
    for f in B.files():
        for raw in pq.ParquetFile(f).read(columns=[B.cols[0]]).column(0).to_pylist():
            i = B.pg_id(raw)
            if i is not None:
                b_ids.add(i)
    a_txt = books(A, want=b_ids, limit=n)
    b_txt = books(B, want=set(a_txt))
    rows = []
    for bid, t in a_txt.items():
        if bid not in b_txt:
            continue
        wa, wb = word_initials(strip_gutenberg(t)), word_initials(strip_gutenberg(b_txt[bid]))
        c = clean_fraction(wa, wb, L)
        if c is not None:
            rows.append({"id": bid, "n_a": len(wa), "n_b": len(wb), "clean": round(c, 4)})
    fr = np.array([r["clean"] for r in rows])
    summ = {"a": A.label, "b": B.label, "L": L, "n_books": len(rows),
            "clean_median": float(np.median(fr)), "clean_mean": float(fr.mean()),
            "share_books_clean_ge_0.95": float((fr >= 0.95).mean()),
            "share_books_clean_ge_0.80": float((fr >= 0.80).mean()),
            "share_books_clean_lt_0.50": float((fr < 0.50).mean()),
            "worst": sorted(rows, key=lambda r: r["clean"])[:8]}
    out = ROOT / f"results/copy_fidelity_{a_key}_{b_key}.json"
    out.write_text(json.dumps({"summary": summ, "rows": rows}, indent=1))
    print(json.dumps({k: v for k, v in summ.items() if k != "worst"}, indent=1))
    print("worst:", [(r["id"], r["clean"]) for r in summ["worst"]])
    print(f"-> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], int(a[2]) if len(a) > 2 else 200, int(a[3]) if len(a) > 3 else 1000)
