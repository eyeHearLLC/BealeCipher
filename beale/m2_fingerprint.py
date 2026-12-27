"""M2: encoder fingerprint from B2 and matching statistics for B1 and B3.

Writes results/M2_stats.json and prints a summary.
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.b2_plaintext import LETTERS as B2PT  # noqa: E402

RNG = np.random.default_rng(1885)
C = S.load_ciphers()
LET, ENTRIES = S.load_doi()
KEYLEN = max(LET)
CONV = {811, 1005}


def plain_free(c):
    lp, ld = S.last_digit_chi2(c)
    sc_obs, sc_p = S.permutation_p(S.serial_correlation, c, n=2000)
    return {
        "length": len(c),
        "distinct": len(set(c)),
        "distinct_ratio": S.distinct_ratio(c),
        "max": max(c),
        "over_key_length": sum(x > KEYLEN for x in c),
        "reuse": S.reuse_profile(c),
        "serial_corr": sc_obs,
        "serial_corr_perm_p": sc_p,
        "spearman_serial": S.spearman_serial(c),
        "quarter_serial_corr": S.quarter_sc(c),
        "steps": S.step_profile(c),
        "longest_increasing_run": S.longest_increasing_run(c),
        "last_digit_chi2": lp,
        "last_digit_counts": ld,
    }


def sim_random_homophones(plain, limit, n=300):
    """Encode `plain` choosing a uniformly random homophone among key words <= limit."""
    pos = S.positions_by_letter({k: v for k, v in LET.items() if k not in CONV}, limit)
    out = []
    for _ in range(n):
        c = []
        for L in plain:
            P = pos.get(L)
            c.append(int(RNG.choice(P)) if P else (811 if L == "y" else 1005))
        out.append(c)
    return out


def sim_scan_forward(plain, limit, reset=0.0, n=300):
    """Encode `plain` by scanning forward from the previous number to the next word with
    the right initial, wrapping to the start at `limit`; with prob `reset` restart at a
    random position (losing one's place)."""
    pos = S.positions_by_letter({k: v for k, v in LET.items() if k not in CONV}, limit)
    from bisect import bisect_right
    out = []
    for _ in range(n):
        cur = int(RNG.integers(1, limit))
        c = []
        for L in plain:
            P = pos.get(L)
            if not P:
                c.append(811 if L == "y" else 1005)
                continue
            if RNG.random() < reset:
                cur = int(RNG.integers(1, limit))
            k = bisect_right(P, cur)
            cur = P[k] if k < len(P) else P[0]
            c.append(cur)
        out.append(c)
    return out


def summarize(sims, fn):
    v = np.array([fn(s) for s in sims], float)
    return {"mean": float(v.mean()), "sd": float(v.std())}


def run_up_steps(c, min_run=4):
    """Steps inside strictly increasing runs of length >= min_run."""
    runs, cur = [], [c[0]]
    for a, b in zip(c, c[1:]):
        if b > a:
            cur.append(b)
        else:
            if len(cur) >= min_run:
                runs.append(cur)
            cur = [b]
    if len(cur) >= min_run:
        runs.append(cur)
    steps = np.array([y - x for r in runs for x, y in zip(r, r[1:])])
    return steps, len(runs)


def gap_summary(steps):
    s = np.asarray(steps)
    return {"n": int(len(s)), "median": float(np.median(s)),
            **{f"P_le_{k}": float(np.mean(s <= k)) for k in (3, 10, 25, 50, 100)}}


def scan_gap_model():
    """Gap distribution of nearest-forward scanning: English plaintext (B2's letters) through
    a key whose word initials follow the DoI's. P(g) = sum_L q_L p_L (1-p_L)^(g-1)."""
    init = Counter(LET[n] for n in LET if n not in CONV)
    N = sum(init.values())
    p = {k: v / N for k, v in init.items()}
    pt = Counter(B2PT)
    q = {k: v / len(B2PT) for k, v in pt.items()}
    G = np.arange(1, 2000)
    P = np.array([sum(q[L] * p.get(L, 1e-4) * (1 - p.get(L, 1e-4)) ** (g - 1) for L in q) for g in G])
    P /= P.sum()
    cdf = np.cumsum(P)
    return {"median": float(G[np.searchsorted(cdf, 0.5)]),
            **{f"P_le_{k}": float(cdf[k - 1]) for k in (3, 10, 25, 50, 100)}}


def marker_share(c):
    a = np.array([x for x in c if x not in CONV])
    k = int((a % 10 == 0).sum())
    n = len(a)
    return {"share": k / n, "count": k, "n": n, "z_vs_10pct": (k - 0.1 * n) / np.sqrt(n * 0.09)}


def holarchic_scan_model(n, limit, reset, sims=200):
    """holarchic's fitted hoax model: uniform gibberish letters, nearest-forward homophone,
    reset to a random position with prob `reset`, key truncated at `limit` words."""
    from bisect import bisect_right
    pos = S.positions_by_letter({k: v for k, v in LET.items() if k not in CONV}, limit)
    avail = sorted(L for L in pos if L.isalpha())
    out = []
    for _ in range(sims):
        cur, c = int(RNG.integers(1, limit)), []
        for _ in range(n):
            P = pos[RNG.choice(avail)]
            if RNG.random() < reset:
                cur = int(RNG.integers(1, limit))
            k = bisect_right(P, cur)
            cur = P[k] if k < len(P) else P[0]
            c.append(cur)
        out.append(c)
    return out


def main():
    res = {"key_length": KEYLEN}

    # ---------------- B2 fingerprint (genuine encoder) ----------------
    b2 = C["B2"]
    fp = plain_free(b2)
    fp["max_excluding_conventions"] = max(x for x in b2 if x not in CONV)
    fp["homophones_per_letter"] = {L: {"distinct": a, "uses": u} for L, (a, u) in S.homophones_per_letter(b2, B2PT).items()}
    fp["homophone_rank"] = S.homophone_rank_profile(b2, B2PT, LET)
    hit, near, tot = S.next_occurrence_rate(b2, B2PT, LET)
    fp["next_occurrence_rate"] = hit
    fp["next3_occurrence_rate"] = near
    # doubled letters: same or different homophone?
    dbl = [(b2[i], b2[i + 1]) for i in range(len(b2) - 1) if B2PT[i] == B2PT[i + 1]]
    fp["doubled_letters"] = {"count": len(dbl), "same_number": sum(a == b for a, b in dbl)}
    # nulls for B2's own plaintext
    lim = fp["max_excluding_conventions"]
    rnd = sim_random_homophones(B2PT, lim)
    scan = sim_scan_forward(B2PT, lim)
    fp["null_random_homophone"] = {
        "distinct_ratio": summarize(rnd, S.distinct_ratio),
        "serial_corr": summarize(rnd, S.serial_correlation),
        "next_occurrence_rate": summarize(rnd, lambda c: S.next_occurrence_rate(c, B2PT, LET)[0]),
    }
    fp["null_scan_forward"] = {
        "distinct_ratio": summarize(scan, S.distinct_ratio),
        "serial_corr": summarize(scan, S.serial_correlation),
        "next_occurrence_rate": summarize(scan, lambda c: S.next_occurrence_rate(c, B2PT, LET)[0]),
    }
    res["B2"] = fp

    # ---------------- B1 / B3 ----------------
    initials = [LET[n] for n in sorted(LET) if n not in CONV]
    for name in ("B1", "B3"):
        c = C[name]
        r = plain_free(c)
        dec = S.decode(c, LET)
        r["decoded_doi"] = dec
        r["decoded_ioc"] = S.ioc(dec)
        r["decoded_letter_counts"] = dict(Counter(ch for ch in dec if ch != "?").most_common())
        r["longest_alpha_run"], span = S.longest_alpha_run(dec)
        r["longest_alpha_run_span"] = span
        r["longest_alpha_run_text"] = dec[span[0]:span[1]]
        hit, near, _ = S.next_occurrence_rate(c, dec, LET)
        r["next_occurrence_rate"] = hit
        r["next3_occurrence_rate"] = near
        amb = [i for i, n in enumerate(c) if ENTRIES.get(n, {}).get("ambiguous")]
        r["positions_on_ambiguous_numbers"] = amb
        # null: same numbers, random order (keeps distinct ratio & digits, kills order)
        perm = [RNG.permutation(c).tolist() for _ in range(300)]
        r["null_shuffled_order"] = {
            "next_occurrence_rate": summarize(perm, lambda x: S.next_occurrence_rate(x, S.decode(x, LET), LET)[0]),
            "longest_alpha_run": summarize(perm, lambda x: S.longest_alpha_run(S.decode(x, LET))[0]),
        }
        # null: uniformly random key positions within this cipher's in-key range
        top = min(max(c), KEYLEN)
        uni = [RNG.integers(1, top + 1, len(c)).tolist() for _ in range(300)]
        r["null_uniform_positions"] = {
            "ioc": summarize(uni, lambda x: S.ioc(S.decode(x, LET))),
            "distinct_ratio": summarize(uni, S.distinct_ratio),
        }
        res[name] = r
    res["doi_initial_ioc"] = S.ioc("".join(initials))

    # ---------------- run structure, marker words, holarchic model check ----------------
    res["scan_gap_model"] = scan_gap_model()
    for name in ("B1", "B2", "B3"):
        steps, nruns = run_up_steps(C[name])
        res[name]["run_up_steps"] = {**gap_summary(steps), "runs": nruns}
        res[name]["marker_words"] = marker_share(C[name])
    stat_fns = {
        "serial_corr": S.serial_correlation,
        "distinct_ratio": S.distinct_ratio,
        "frac_up": lambda s: S.step_profile(s)["frac_up"],
        "frac_small_up": lambda s: S.step_profile(s)["frac_small_up"],
        "next_occurrence_rate": lambda s: S.next_occurrence_rate(s, S.decode(s, LET), LET)[0],
    }
    res["holarchic_model_check"] = {}
    for name, n, limit, reset in (("B3", 618, 975, 0.01), ("B1", 520, 1300, 0.65)):
        sims = holarchic_scan_model(n, limit, reset)
        chk = {}
        for k, fn in stat_fns.items():
            s = summarize(sims, fn)
            obs = res[name][k] if k in res[name] else fn(C[name])
            if k in ("frac_up", "frac_small_up"):
                obs = res[name]["steps"][k]
            chk[k] = {"observed": obs, **s, "z": (obs - s["mean"]) / s["sd"]}
        res["holarchic_model_check"][f"{name} (limit {limit}, reset {reset})"] = chk

    out = ROOT / "results/M2_stats.json"
    out.write_text(json.dumps(res, indent=1))

    # ---------------- printout ----------------
    def row(k, f=lambda d: d):
        print(f"{k:34s}" + "".join(f"{str(f(res[n]))[:22]:>24s}" for n in ("B1", "B2", "B3")))
    print(f"{'':34s}{'B1':>24s}{'B2':>24s}{'B3':>24s}")
    row("length", lambda d: d["length"])
    row("distinct", lambda d: d["distinct"])
    row("distinct ratio", lambda d: round(d["distinct_ratio"], 3))
    row("max", lambda d: d["max"])
    row("numbers > key length", lambda d: d["over_key_length"])
    row("serial corr (lag-1 Pearson)", lambda d: round(d["serial_corr"], 3))
    row("  permutation p", lambda d: round(d["serial_corr_perm_p"], 4))
    row("spearman serial", lambda d: round(d["spearman_serial"], 3))
    row("quarter SC", lambda d: [round(x, 2) for x in d["quarter_serial_corr"]])
    row("frac steps up", lambda d: round(d["steps"]["frac_up"], 3))
    row("frac small up-steps (<=30)", lambda d: round(d["steps"]["frac_small_up"], 3))
    row("longest increasing run", lambda d: d["longest_increasing_run"])
    row("next-occurrence rate", lambda d: round(d["next_occurrence_rate"], 3))
    row("within next 3 occurrences", lambda d: round(d["next3_occurrence_rate"], 3))
    row("last-digit chi2 (9 dof)", lambda d: round(d["last_digit_chi2"], 1))
    row("top-10 numbers' share", lambda d: round(d["reuse"]["top10_share"], 3))
    print()
    b = res["B2"]
    print("B2 nulls (encoding B2's own plaintext, key words 1..%d):" % lim)
    for k in ("null_random_homophone", "null_scan_forward"):
        print("  ", k, {m: f"{v['mean']:.3f}±{v['sd']:.3f}" for m, v in b[k].items()})
    print("B2 homophone rank:", b["homophone_rank"], " doubled letters:", b["doubled_letters"])
    for n in ("B1", "B3"):
        r = res[n]
        print(f"{n}: DoI-decode IoC {r['decoded_ioc']:.4f} (uniform-position null {r['null_uniform_positions']['ioc']['mean']:.4f}±{r['null_uniform_positions']['ioc']['sd']:.4f});"
              f" longest alpha run {r['longest_alpha_run']} '{r['longest_alpha_run_text']}' at {r['longest_alpha_run_span']}"
              f" (shuffled null {r['null_shuffled_order']['longest_alpha_run']['mean']:.1f}±{r['null_shuffled_order']['longest_alpha_run']['sd']:.1f});"
              f" next-occ null {r['null_shuffled_order']['next_occurrence_rate']['mean']:.3f}±{r['null_shuffled_order']['next_occurrence_rate']['sd']:.3f};"
              f" on ambiguous numbers: {len(r['positions_on_ambiguous_numbers'])}")
    print()
    print("Up-steps inside increasing runs (>=4):")
    print("  scan model (English text, English-like key):", {k: round(v, 2) for k, v in res["scan_gap_model"].items()})
    for n in ("B1", "B2", "B3"):
        print(f"  {n}:", {k: round(v, 2) for k, v in res[n]["run_up_steps"].items()})
    print("Marker words (multiples of 10):")
    for n in ("B1", "B2", "B3"):
        m = res[n]["marker_words"]
        print(f"  {n}: {m['share']:.3f} ({m['count']}/{m['n']}), z vs 10% = {m['z_vs_10pct']:+.1f}")
    print("holarchic fitted scan models vs observed:")
    for lab, chk in res["holarchic_model_check"].items():
        print("  ", lab, {k: f"obs {v['observed']:.3f} sim {v['mean']:.3f}±{v['sd']:.3f} z={v['z']:+.1f}" for k, v in chk.items()})


if __name__ == "__main__":
    main()
