"""M8.23: summarize the prototype runs in data/derived/keyless_next/*.jsonl (synthetic controls only).

    .venv/bin/python -m beale.keyless_next_report          markdown tables to stdout, summary.json
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data/derived/keyless_next"


def load(name):
    f = D / f"{name}.jsonl"
    if not f.exists():
        return []
    return [json.loads(x) for x in f.read_text().splitlines() if x.strip()]


def m(v):
    v = [x for x in v if x is not None]
    return float(np.mean(v)) if v else float("nan")


def basin():
    rows = load("basin")
    out = ["| fraction randomized | kinds × reps | accuracy at start | greedy | low T (0.3→0.02, 300k) | M8.9 order-7 stage (1→0.05, 1M) |",
           "|---|---|---|---|---|---|"]
    S = {}
    for x in sorted({r["x"] for r in rows}):
        R = [r for r in rows if r["x"] == x]
        a0 = m([r["acc_start"] for r in R])
        g = m([r["greedy"]["acc"] for r in R])
        lt = m([max(r["lowT"]["acc"]) for r in R])
        m8 = m([max(r["m89"]["acc"]) for r in R])
        S[x] = dict(n=len(R), start=a0, greedy=g, lowT=lt, m89=m8)
        out.append(f"| {x} | {len(R)} | {a0:.2f} | {g:.2f} | {lt:.2f} | {m8:.2f} |")
    return "\n".join(out), S


def seed():
    rows = load("seed") + [dict(r, how="random") for r in load("seed2") if r["q"] == 1.0]
    out = ["| symbols clamped (share of k) | chosen | positions covered | accuracy, prose | accuracy, names | accuracy on unclamped positions (all) | runs |",
           "|---|---|---|---|---|---|---|"]
    S = {}
    for how in ("random", "freq"):
        for f in sorted({r["f"] for r in rows if r["how"] == how}):
            R = [r for r in rows if r["how"] == how and r["f"] == f]
            pr = m([r["acc"] for r in R if r["kind"] == "prose"])
            nm = m([r["acc"] for r in R if r["kind"] == "names"])
            S[f"{how}_{f}"] = dict(n=len(R), cov=m([r["pos_covered"] for r in R]), prose=pr, names=nm,
                                   free=m([r["acc_free_pos"] for r in R]))
            out.append(f"| {f} | {how} | {S[f'{how}_{f}']['cov']:.2f} | {pr:.2f} | {nm:.2f} | "
                       f"{S[f'{how}_{f}']['free']:.2f} | {len(R)} |")
    return "\n".join(out), S


def noisy():
    rows = [r for r in load("seed2") if r["f"] == 0.1]
    rows += [dict(r, q=1.0) for r in load("seed") if r["f"] == 0.1 and r["how"] == "random"]
    out = ["| share of the 10% clamps correct | accuracy, prose | accuracy, names | J − J(truth), mean | runs |",
           "|---|---|---|---|---|"]
    S = {}
    for q in sorted({r["q"] for r in rows}, reverse=True):
        R = [r for r in rows if r["q"] == q]
        S[q] = dict(prose=m([r["acc"] for r in R if r["kind"] == "prose"]),
                    names=m([r["acc"] for r in R if r["kind"] == "names"]),
                    dJ=m([r["J"] - r["J_truth"] for r in R]), n=len(R))
        out.append(f"| {q} | {S[q]['prose']:.2f} | {S[q]['names']:.2f} | {S[q]['dJ']:+.0f} | {len(R)} |")
    return "\n".join(out), S


def melt():
    rows = load("melt")
    if not rows:
        return "", {}
    T = rows[0]["T"]
    out = ["| T | " + " | ".join(str(t) for t in T) + " |", "|---" * (len(T) + 1) + "|"]
    at = np.mean([r["truth"]["acc_final"] for r in rows], 0)
    ar = np.mean([r["random"]["acc_final"] for r in rows], 0)
    jt = np.mean([np.array(r["truth"]["J_final"]) - r["J_truth"] for r in rows], 0)
    jr = np.mean([np.array(r["random"]["J_final"]) - r["J_truth"] for r in rows], 0)
    out.append("| from the planted map: accuracy | " + " | ".join(f"{x:.2f}" for x in at) + " |")
    out.append("| from the planted map: J − J(truth) | " + " | ".join(f"{x:+.0f}" for x in jt) + " |")
    out.append("| from random: accuracy | " + " | ".join(f"{x:.2f}" for x in ar) + " |")
    out.append("| from random: J − J(truth) | " + " | ".join(f"{x:+.0f}" for x in jr) + " |")
    return "\n".join(out), {"T": T, "acc_truth": at.tolist(), "acc_random": ar.tolist()}


def consensus():
    rows = load("consensus")
    out = ["| cipher | best-J run accuracy | modal-letter precision, all symbols | precision, top 5% / 10% / 20% by agreement | anchor bootstrap accuracy | J − J(truth) after bootstrap |",
           "|---|---|---|---|---|---|"]
    for r in rows:
        p = r["precision_top"]
        out.append(f"| {r['kind']} {r['rep']} | {r['acc_bestJ']:.2f} | {r['modal_precision_all']:.2f} | "
                   f"{p['0.05']:.2f} / {p['0.1']:.2f} / {p['0.2']:.2f} | {r['boot_acc']:.2f} | "
                   f"{r['boot_J'] - r['J_truth']:+.0f} |")
    return "\n".join(out), rows


def solvers():
    S = defaultdict(list)
    for f in sorted(D.glob("solver_*.jsonl")):
        for r in load(f.stem):
            S[r["solver"]].append(r)
    out = ["| prototype | prose: accuracy (M8.9 on the same ciphers) | names: accuracy (M8.9) | runs reaching the truth's J | mean s per solve (M8.9) |",
           "|---|---|---|---|---|"]
    summ = {}
    for tag, R in S.items():
        pr = [r for r in R if r["kind"] == "prose"]
        nm = [r for r in R if r["kind"] == "names"]
        summ[tag] = dict(prose=m([r["acc"] for r in pr]), prose_m89=m([r["m89_acc"] for r in pr]),
                         names=m([r["acc"] for r in nm]), names_m89=m([r["m89_acc"] for r in nm]),
                         ok=sum(r["search_ok"] for r in R), n=len(R), secs=m([r["secs"] for r in R]),
                         secs_m89=m([r["m89_secs"] for r in R]), reps=sorted({(r["kind"], r["rep"]) for r in R}))
        s = summ[tag]
        out.append(f"| {tag} | {s['prose']:.2f} ({s['prose_m89']:.2f}), n={len(pr)} | {s['names']:.2f} "
                   f"({s['names_m89']:.2f}), n={len(nm)} | {s['ok']}/{s['n']} | {s['secs']:.0f} ({s['secs_m89']:.0f}) |")
    return "\n".join(out), summ


def crib():
    rows = load("crib")
    out = ["| control (names_cribs) | crib placements clamped | symbols clamped (share of k) | accuracy | J − J(planted) |",
           "|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (r["mode"] != "one", r["rep"])):
        lab = "single 'bedfordcountyvirginia'" if r["mode"] == "one" else "every occurrence of the 4 cribs"
        out.append(f"| rep {r['rep']}, {lab} | {r['occurrences']} | {r['n_clamped']} ({r['share_symbols']:.2f}) | "
                   f"{r['acc']:.2f} | {r['J'] - r['J_truth']:+.0f} |")
    return "\n".join(out), rows


def freqsub():
    rows = load("freqsub")
    out = ["| control | most frequent symbols annealed | positions covered | precision on them | JW found − JW planted | accuracy after clamp + completion |",
           "|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['kind']} {r['rep']} | {r['n_sub']} ({r['f']}) | {r['pos_covered']:.2f} | {r['precision_best']:.2f} | "
                   f"{r['JW_found'] - r['JW_truth_on_sub']:+.0f} | {r['acc_after_completion']:.2f} |")
    return "\n".join(out), rows


def small():
    rows = load("small")
    out = ["| n | ratio | symbols | accuracy per cipher | mean |", "|---|---|---|---|---|"]
    for n in sorted({r["n"] for r in rows}):
        R = [r for r in rows if r["n"] == n]
        out.append(f"| {n} | {R[0]['ratio']} | {m([r['k'] for r in R]):.0f} | "
                   f"{', '.join(f'{r['acc']:.2f}' for r in R)} | {m([r['acc'] for r in R]):.2f} |")
    return "\n".join(out), rows


if __name__ == "__main__":
    allS = {}
    for name, fn in (("basin", basin), ("melt", melt), ("seed", seed), ("noisy", noisy),
                     ("consensus", consensus), ("small", small), ("crib", crib), ("freqsub", freqsub), ("solvers", solvers)):
        txt, S = fn()
        allS[name] = S
        print(f"\n### {name}\n\n{txt}")
    (D / "summary.json").write_text(json.dumps(allS, indent=1, default=str))
    sys.exit(0)
