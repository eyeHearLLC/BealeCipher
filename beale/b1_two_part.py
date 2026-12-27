"""B1 as two regimes: positions 0..205 (DoI-table work with alphabet walks) and 206..519.

1. change point in the 'alphabet step' indicator (next letter or same letter, under Beale's
   numbering) and per-part statistics;
2. the 'part 1 is a key alphabet, part 2 the message' hypothesis: keyword-style alphabets
   derived from part 1's decoded letters applied to part 2 as a substitution (both directions,
   all 26 shifts), against random alphabets;
3. M5's full extraction x second-layer battery on part 2 alone, with shuffled nulls.

    .venv/bin/python -m beale.b1_two_part [n_null]   -> results/B1_two_part.json
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m5_doi_variants as V  # noqa: E402
from beale import stats as S  # noqa: E402
from beale.b1_structure import NUMS, b2_overlap  # noqa: E402

L = NUMS["beale_printed"]
B1 = S.load_ciphers()["B1"]


def dec(c):
    return "".join(L.get(n, "?") for n in c)


def change_point(d):
    ind = np.array([1.0 if (d[i].isalpha() and d[i + 1].isalpha() and 0 <= ord(d[i + 1]) - ord(d[i]) <= 1) else 0.0
                    for i in range(len(d) - 1)])
    best = None
    for k in range(50, len(ind) - 50):
        ll = 0.0
        for x in (ind[:k], ind[k:]):
            p = x.mean()
            ll += len(x) * (p * np.log(p + 1e-12) + (1 - p) * np.log(1 - p + 1e-12))
        if best is None or ll > best[0]:
            best = (ll, k)
    return best[1] + 1, float(ind[:best[1]].mean()), float(ind[best[1]:].mean())


def part_stats(c, rng):
    d = dec(c)
    pairs = [(d[i], d[i + 1]) for i in range(len(d) - 1) if d[i].isalpha() and d[i + 1].isalpha()]

    def f(dd):
        pp = [(dd[i], dd[i + 1]) for i in range(len(dd) - 1) if dd[i].isalpha() and dd[i + 1].isalpha()]
        return (np.mean([ord(b) - ord(a) == 1 for a, b in pp]), np.mean([a == b for a, b in pp]))
    obs = f(d)
    null = np.array([f(dec(list(rng.permutation(c)))) for _ in range(500)])
    t = [ch for ch in d if ch.isalpha()]
    ioc = sum(v * (v - 1) for v in Counter(t).values()) / (len(t) * (len(t) - 1))
    return {"n": len(c), "next_letter_steps": float(obs[0]),
            "next_letter_z": float((obs[0] - null[:, 0].mean()) / null[:, 0].std()),
            "same_letter_steps": float(obs[1]),
            "same_letter_z": float((obs[1] - null[:, 1].mean()) / null[:, 1].std()),
            "serial_corr": S.serial_correlation(c), "distinct_ratio": S.distinct_ratio(c),
            "ioc_doi_decode": ioc, "b2_overlap": b2_overlap(c, L), "n_pairs": len(pairs)}


def key_alphabet_test(part1, part2, rng, n_random=10000):
    d1 = [ch for ch in dec(part1) if ch.isalpha()]
    order = list(dict.fromkeys(d1))
    alph_fwd = order + [chr(97 + i) for i in range(26) if chr(97 + i) not in order]
    alph_rev = list(dict.fromkeys(d1[::-1]))
    alph_rev += [chr(97 + i) for i in range(26) if chr(97 + i) not in alph_rev]
    t = np.array([ord(ch) - 97 for ch in dec(part2) if ch.isalpha()], np.int64)

    def best_with(alph):
        a = np.array([ord(x) - 97 for x in alph])
        inv = np.argsort(a)
        best = -99.0
        for m in (a, inv):
            for s in range(26):
                best = max(best, V._q(((m[t] + s) % 26).astype(np.int64), V.P4))
        return best
    obs = {"first_appearance": best_with(alph_fwd), "first_appearance_reversed": best_with(alph_rev)}
    null = np.array([best_with([chr(97 + i) for i in rng.permutation(26)]) for _ in range(n_random)])
    return {"alphabet_first_appearance": "".join(alph_fwd), "observed": obs,
            "random_alphabets": {"mean": float(null.mean()), "sd": float(null.std()), "max": float(null.max())},
            "p_values": {k: float((null >= v).mean()) for k, v in obs.items()}}


def main(n_null=10):
    rng = np.random.default_rng(2026)
    d = dec(B1)
    k, r1, r2 = change_point(d)
    p1, p2 = B1[:k], B1[k:]
    out = {"change_point": k, "alphabet_step_rate": [r1, r2],
           "part1": part_stats(p1, rng), "part2": part_stats(p2, rng)}
    print("change point", k, "rates", round(r1, 3), round(r2, 3))
    for p in ("part1", "part2"):
        print(p, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in out[p].items() if a != "b2_overlap"},
              "B2-overlap z", round(out[p]["b2_overlap"]["z"], 2))
    out["key_alphabet_test"] = key_alphabet_test(p1, p2, rng)
    print("key-alphabet test:", out["key_alphabet_test"])
    real = V.summarize(V.sweep(p2))
    nulls = [{kk: vv[0] for kk, vv in V.summarize(V.sweep(list(rng.permutation(p2)), seed=i)).items()} for i in range(n_null)]
    battery = {}
    for layer, (s, ext, info) in real.items():
        ns = np.array([nl[layer] for nl in nulls])
        battery[layer] = {"best_real": s, "extraction": ext, "detail": str(info)[:80], "null_mean": float(ns.mean()),
                          "null_sd": float(ns.std()), "z": float((s - ns.mean()) / (ns.std() + 1e-9))}
        print(f"  part2 {layer:18s} real {s:.3f} null {ns.mean():.3f}±{ns.std():.3f} z={battery[layer]['z']:+.2f} [{ext}]")
    out["part2_layer_battery"] = battery
    (ROOT / "results/B1_two_part.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
