"""M7b item: could each number stand for a whole WORD (a codebook / nomenclator, or a whole-word
book cipher with an unknown key)? Then the numbers' frequency profile mirrors the plaintext's word
frequencies. Compare B3 and B1 part 2 with word-token samples of the same length:
  * English prose passages (Gutenberg corpus),
  * simulated names-and-residences lists (M7 section 6 generator, with connecting words),
each encoded with k codes per word chosen at random (k = 1: one code per word; k > 1: homophonic code).
Statistics: distinct ratio, share of the most frequent symbol, top-10 share, singleton share,
and repeated consecutive pairs.

    .venv/bin/python -m beale.m7_codebook  -> results/M7_codebook.json
"""
import collections
import glob
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.m7_quick import GIVEN, KIN, PLACES, SUR  # noqa: E402
from beale.ngram import strip_gutenberg  # noqa: E402

OUT = ROOT / "results/M7_codebook.json"


def profile(tokens):
    cnt = collections.Counter(tokens)
    n = len(tokens)
    f = sorted(cnt.values(), reverse=True)
    pairs = collections.Counter(zip(tokens, tokens[1:]))
    return {"distinct_ratio": len(cnt) / n, "top1_share": f[0] / n, "top10_share": sum(f[:10]) / n,
            "singleton_share": sum(1 for v in f if v == 1) / len(cnt),
            "repeated_pairs": sum(v - 1 for v in pairs.values() if v >= 2)}


def encode(words, k, rng):
    """one code per (word, j), j uniform in 0..k-1 (k codes per word type)."""
    return [(w, int(rng.integers(0, k))) for w in words]


def prose_samples(n, n_samples, rng):
    files = sorted(glob.glob(str(ROOT / "data/corpus/gutenberg/*.txt")))
    toks = []
    for f in files[:20]:
        toks.append([w.lower() for w in re.findall(r"[A-Za-z']+", strip_gutenberg(open(f, errors="ignore").read()))])
    out = []
    for _ in range(n_samples):
        t = toks[rng.integers(0, len(toks))]
        s = rng.integers(0, len(t) - n)
        out.append(t[s:s + n])
    return out


def list_samples(n, n_samples, rng):
    out = []
    for _ in range(n_samples):
        w = []
        while len(w) < n:
            pick = lambda a: a[rng.integers(0, len(a))].lower()  # noqa: E731
            sur = pick(SUR)
            entry = [pick(GIVEN), sur, "of", pick(PLACES), "county", "virginia", pick(KIN), pick(GIVEN), sur, "of", pick(PLACES)]
            w += entry
        out.append(w[:n])
    return out


def main(n_samples=400, seed=0):
    rng = np.random.default_rng(seed)
    C = S.load_ciphers()
    obs = {"B3": profile(C["B3"]), "B1_part2": profile(C["B1"][206:]), "B2 (letter cipher, reference)": profile(C["B2"])}
    res = {"observed": obs, "models": {}}
    stats = list(obs["B3"].keys())
    for name, gen in (("English prose", prose_samples), ("names-and-residences list", list_samples)):
        for k in (1, 2, 3, 5, 8):
            for tgt, n in (("B3", 618), ("B1_part2", 314)):
                sims = [profile(encode(ws, k, rng)) for ws in gen(n, n_samples, rng)]
                row = {}
                for st in stats:
                    v = np.array([s[st] for s in sims])
                    o = obs[tgt][st]
                    row[st] = {"mean": round(float(v.mean()), 4), "sd": round(float(v.std()), 4),
                               "p_le_obs": round(float((v <= o).mean()), 4), "p_ge_obs": round(float((v >= o).mean()), 4)}
                res["models"][f"{name} | k={k} | {tgt}"] = row
    OUT.write_text(json.dumps(res, indent=1))
    print("observed:", json.dumps(obs, indent=0))
    for key, row in res["models"].items():
        if key.endswith("B3"):
            print(f"{key:44s} " + " | ".join(f"{st} {row[st]['mean']:.3f}" for st in stats))
    print(f"-> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
