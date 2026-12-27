"""Letters-only English n-gram model (orders 1-4) trained on 18th/19th-century prose.

Usage:
    from beale.ngram import NGram
    ng = NGram.load()
    ng.score(text)            # mean log10 P per quadgram (higher = more English)
    ng.score_arr(idx_array)   # same, on an int array of letter indices 0..25
"""
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "data/corpus/gutenberg"
OUT = ROOT / "data/derived/ngrams.npz"
EXCLUDE = {"pg4300.txt"}  # Ulysses (1922): too late / too idiosyncratic


def strip_gutenberg(t: str) -> str:
    s = re.search(r"\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG.*?\*\*\*", t)
    e = re.search(r"\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG", t)
    return t[s.end() if s else 0: e.start() if e else len(t)]


def to_idx(text: str) -> np.ndarray:
    b = np.frombuffer(re.sub(r"[^a-z]", "", text.lower()).encode(), dtype=np.uint8)
    return (b - 97).astype(np.int64)


def train():
    idx = []
    for f in sorted(CORPUS.glob("pg*.txt")):
        if f.name in EXCLUDE:
            continue
        idx.append(to_idx(strip_gutenberg(f.read_text(errors="ignore"))))
    a = np.concatenate(idx)
    tables = {}
    for n in (1, 2, 3, 4):
        code = np.zeros(len(a) - n + 1, dtype=np.int64)
        for k in range(n):
            code = code * 26 + a[k: len(a) - n + 1 + k]
        cnt = np.bincount(code, minlength=26 ** n).astype(np.float64)
        tables[f"p{n}"] = np.log10((cnt + 0.01) / (cnt.sum() + 0.01 * 26 ** n)).astype(np.float32)
    # conditional quadgram log P(d | abc) for use in generative scoring
    q = np.exp(tables["p4"].astype(np.float64) * np.log(10)).reshape(26 ** 3, 26)
    tables["cond4"] = np.log10(q / q.sum(1, keepdims=True)).astype(np.float32).ravel()
    np.savez_compressed(OUT, n_letters=len(a), **tables)
    print(f"trained on {len(a):,} letters -> {OUT}")


class NGram:
    def __init__(self, d):
        self.p1, self.p2, self.p3, self.p4 = d["p1"], d["p2"], d["p3"], d["p4"]
        self.cond4 = d["cond4"]

    @classmethod
    def load(cls):
        if not OUT.exists():
            train()
        return cls(np.load(OUT))

    def score_arr(self, a: np.ndarray) -> float:
        a = np.asarray(a)
        a = a[(a >= 0) & (a < 26)]
        if len(a) < 4:
            return -9.0
        code = ((a[:-3] * 26 + a[1:-2]) * 26 + a[2:-1]) * 26 + a[3:]
        return float(self.p4[code].mean())

    def score(self, text: str) -> float:
        return self.score_arr(to_idx(text))


if __name__ == "__main__":
    train()
    ng = NGram.load()
    from beale.b2_plaintext import LETTERS
    rng = np.random.default_rng(0)
    print("B2 plaintext:", round(ng.score(LETTERS), 3))
    print("B2 plaintext shuffled:", round(ng.score("".join(rng.permutation(list(LETTERS)))), 3))
