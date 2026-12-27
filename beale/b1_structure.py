"""B1's ties to Beale's numbered Declaration and to B2's homophone choices.

1. Alphabetical runs (Gillogly strings) in B1/B3 decoded under three numberings:
   plain word count, plain count with hyphenated words split, and Beale's printed numbering
   (data/derived/doi_beale.json, derived from B2 alone). Null: same numbers, shuffled order.
2. Probability of a >=17-letter non-decreasing run with >=15 distinct letters among 520
   random DoI initials (exact DP).
3. Overlap of B1/B3 numbers with the numbers B2 actually used for the same letter, against the
   same numbers shifted by +-1..10 words (controls for B2's concentration on small numbers).

    .venv/bin/python -m beale.b1_structure     -> results/B1_structure.json
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.b2_plaintext import LETTERS  # noqa: E402
from beale.doi import first_letter, numbering  # noqa: E402

D = {e["n"]: e for e in json.loads((ROOT / "data/derived/doi_beale.json").read_text())["words"]}
NUMS = {
    "plain_count": {n: first_letter(w) for n, w in numbering("sequential").items()},
    "plain_count_hyphen_split": {n: first_letter(w) for n, w in numbering("sequential_hyph2").items()},
    "beale_printed": {n: e["letter"] for n, e in D.items()},
}


def runs(text, minlen=6):
    out, i = [], 0
    while i < len(text):
        j = i
        while j + 1 < len(text) and text[j].isalpha() and text[j + 1].isalpha() and text[j + 1] >= text[j]:
            j += 1
        if j - i + 1 >= minlen:
            out.append((i, text[i:j + 1]))
        i = j + 1
    return out


def p_run(L=17, dmin=15, n=520):
    L_ = NUMS["beale_printed"]
    init = Counter(L_[k] for k in L_ if k not in (811, 1005))
    p = np.array([init.get(chr(97 + i), 0) for i in range(26)], float)
    p /= p.sum()
    f = np.zeros((26, L + 1))
    f[:, 1] = p
    for _ in range(L - 1):
        g = np.zeros_like(f)
        for j in range(26):
            g[j, :] += f[j, :] * p[j]
            for i in range(j):
                g[j, 1:] += f[i, :-1] * p[j]
        f = g
    return float((n - L + 1) * f[:, dmin:].sum())


def b2_overlap(c, L):
    b2set = set(zip(S.load_ciphers()["B2"], LETTERS))

    def rate(nums, shift):
        v = [((x + shift), L[x + shift]) in b2set for x in nums if (x + shift) in L and (x + shift) not in (811, 1005)]
        return float(np.mean(v))
    d = sorted(set(c))
    obs = rate(d, 0)
    null = np.array([rate(d, s) for s in range(-10, 11) if s])
    return {"distinct_on_B2_homophones": obs, "shifted_null_mean": float(null.mean()),
            "shifted_null_sd": float(null.std()), "z": float((obs - null.mean()) / null.std())}


def main():
    C = S.load_ciphers()
    rng = np.random.default_rng(0)
    out = {"p_gillogly_like_run_in_520_random_doi_initials": p_run()}
    for name in ("B1", "B3"):
        c = C[name]
        r = {}
        for lab, L in NUMS.items():
            t = "".join(L.get(n, "?") for n in c)
            rr = runs(t)
            null = [len(runs("".join(L.get(n, "?") for n in rng.permutation(c)))) for _ in range(500)]
            nl = [sum(len(x) for _, x in runs("".join(L.get(n, "?") for n in rng.permutation(c)))) for _ in range(200)]
            r[lab] = {"runs_ge6": rr, "n_runs": len(rr), "letters_in_runs": sum(len(x) for _, x in rr),
                      "null_n_runs": [float(np.mean(null)), float(np.std(null))],
                      "null_letters_in_runs": [float(np.mean(nl)), float(np.std(nl))],
                      "p_n_runs_ge_observed": float(np.mean(np.array(null) >= len(rr)))}
        r["b2_homophone_overlap"] = b2_overlap(c, NUMS["beale_printed"])
        out[name] = r
        print(name)
        for lab in NUMS:
            x = r[lab]
            print(f"  {lab:26s} runs>=6: {x['n_runs']} ({x['letters_in_runs']} letters); shuffled "
                  f"{x['null_n_runs'][0]:.2f}±{x['null_n_runs'][1]:.2f} runs, {x['null_letters_in_runs'][0]:.1f}±"
                  f"{x['null_letters_in_runs'][1]:.1f} letters; P(shuffled >= obs) = {x['p_n_runs_ge_observed']:.3f}")
            print("     ", x["runs_ge6"])
        print("  overlap with B2's homophones:", {k: round(v, 3) for k, v in r["b2_homophone_overlap"].items()})
    print("P(Gillogly-like run in 520 random DoI initials) <=", out["p_gillogly_like_run_in_520_random_doi_initials"])
    (ROOT / "results/B1_structure.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
