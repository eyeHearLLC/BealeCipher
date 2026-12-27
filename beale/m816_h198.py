"""M8.16 / H198: Pelling's 2018 observation. In B1 part 1's Gillogly run (positions 187-203, 'abcdefghiijklmmno'
under Beale's numbering), the 'jklm' numbers 120, 305, 42, 58 are each letter's FIRST DoI homophone (the
lowest-numbered DoI word with that initial). Does a table walk explain it, or is it what the part-1
fabrication model's own homophone choice gives by chance?

Model (beale/b1_fabrication_model.py, fitted a = 0.15, s = 0.12, q = 0.6): each letter becomes one of B2's
own homophones for it (uniform) w.p. q, otherwise any DoI word (<= 1312) with that initial (uniform). So
P(first homophone | letter L) = q [first(L) in B2's set for L] / |B2's set for L| + (1 - q) / |DoI words with L|.
A second null uses B2's own usage (the share of B2's uses of L that are first(L)).

Tests (Poisson-binomial upper tails, exact): (1) the 4 letters j, k, l, m (post hoc: chosen because it
looked striking); (2) the whole 17-letter run; (3) all 51 letters of part 1's five alphabetical runs (>= 6).
Family-wise threshold: Bonferroni over the 3 tests, p < 0.01 / 3. Positive control: a table walker who takes
the first homophone w.p. f inside the runs (otherwise the model's choice); power = P(count >= the alpha/3
critical count), exact, for f = 0.5, 0.8, 1.
"""
from collections import Counter

import numpy as np

from beale import m816_common as K
from beale import b1_fabrication_model as F
from beale.b1_structure import runs

Q = 0.6
RUN_POS = list(range(187, 204))
JKLM_POS = [197, 198, 199, 200]


def poibin_sf(p, k):
    """P(sum of independent Bernoulli(p_i) >= k)."""
    dist = np.zeros(len(p) + 1)
    dist[0] = 1.0
    for pi in p:
        dist[1:] = dist[1:] * (1 - pi) + dist[:-1] * pi
        dist[0] *= (1 - pi)
    return float(dist[k:].sum()), dist


def crit(dist, alpha):
    sf = np.cumsum(dist[::-1])[::-1]
    for k in range(len(dist)):
        if sf[k] <= alpha:
            return k
    return len(dist)


def run():
    B1 = K.TARGETS["B1"]
    L = F.L
    first = {ch: min(F.POS[ch]) for ch in F.POS}
    b2c = Counter(zip(K.C["B2"], F.LETTERS))
    b2tot = Counter(F.LETTERS)
    dec = "".join(L.get(int(x), "?") for x in B1[:206])
    allruns = [(i, s) for i, s in runs(dec) if i + len(s) <= 206]
    run_positions = [i + j for i, s in allruns for j in range(len(s))]
    tests = {"jklm (post hoc)": JKLM_POS, "Gillogly run (17)": RUN_POS, "all part-1 runs >= 6": run_positions}
    out = {"row": "H198", "written": K.now(), "alpha_familywise": K.ALPHA, "bonferroni_m": 3,
           "first_homophone": {ch: int(first[ch]) for ch in sorted(first)}, "tests": {}}
    for name, pos in tests.items():
        lets = [dec[i] for i in pos]
        nums = [int(B1[i]) for i in pos]
        hit = [int(n == first.get(ch, -1)) for n, ch in zip(nums, lets)]
        pm = []
        pb2 = []
        for ch in lets:
            b2set = F.B2H.get(ch, [])
            pm.append(Q * (first[ch] in b2set) / max(1, len(b2set)) + (1 - Q) / len(F.POS[ch]) if b2set
                      else 1 / len(F.POS[ch]))
            pb2.append(b2c[(first[ch], ch)] / b2tot[ch] if b2tot[ch] else 1 / len(F.POS[ch]))
        k = sum(hit)
        p_model, dist = poibin_sf(np.array(pm), k)
        p_b2, _ = poibin_sf(np.array(pb2), k)
        c = crit(dist, K.ALPHA / 3)
        power = {}
        for f in (0.5, 0.8, 1.0):
            palt = f + (1 - f) * np.array(pm)
            power[str(f)] = poibin_sf(palt, c)[0] if c <= len(pm) else 0.0
        out["tests"][name] = {"positions": pos, "letters": "".join(lets), "numbers": nums, "first_hits": hit,
                              "count": k, "n": len(pos), "expected_under_model": float(sum(pm)),
                              "p_model": p_model, "p_B2_usage_null": p_b2,
                              "critical_count_at_alpha_over_3": c, "power_table_walk": power,
                              "band_at_f_0.8": K.band(power["0.8"]),
                              "pass_familywise": bool(p_model < K.ALPHA / 3),
                              "per_letter_P_first_model": dict(zip([f"{i}:{ch}" for i, ch in zip(pos, lets)],
                                                                   map(float, pm)))}
        print(name, "".join(lets), "hits", k, "/", len(pos), "E", round(sum(pm), 2), "p", f"{p_model:.2e}",
              "p_B2", f"{p_b2:.2e}", "crit", c, "power", {a: round(b, 2) for a, b in power.items()}, flush=True)
    # POST HOC (seen before testing): ranks <= 1 (first or second homophone) along the run
    ranks, p_le1 = [], []
    for i in RUN_POS:
        ch = dec[i]
        P = sorted(F.POS[ch])
        ranks.append(P.index(int(B1[i])) if int(B1[i]) in P else 99)
        b2set = F.B2H.get(ch, [])
        p_le1.append(sum(Q * (x in b2set) / max(1, len(b2set)) + (1 - Q) / len(P) for x in P[:2]) if b2set
                     else 2 / len(P))
    k1 = sum(r <= 1 for r in ranks)
    out["post_hoc_rank_le1_in_run"] = {"count": int(k1), "n": len(ranks), "expected": float(sum(p_le1)),
                                       "p_model": poibin_sf(np.array(p_le1), k1)[0],
                                       "note": "statistic chosen after seeing the ranks; descriptive only"}
    print("post hoc rank<=1:", out["post_hoc_rank_le1_in_run"], flush=True)
    # rank of each run number among its letter's DoI homophones (0 = first)
    out["run_ranks"] = {f"{i}:{dec[i]}": int(sorted(F.POS[dec[i]]).index(int(B1[i])))
                        if int(B1[i]) in F.POS[dec[i]] else None for i in RUN_POS}
    K.save("h198", out)


if __name__ == "__main__":
    run()
