"""M8.23 F0: would perfectly placed cribs give control power? Synthetic names_cribs controls only.

Re-runs the oracle-crib completions of keyless_next_proto.exp_crib (same seeds) and records the order-7
log-likelihood per letter S (M8.9's statistic) of each completion and of the planted map, against M8.9's
frozen cribs|B3 threshold (read from data/derived/keyless_b3/thresholds.json; B3 itself is not touched).
Also records S for the random-anchor completions at 10% and 30% (seed curve) for reference.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import keyless_b3 as K  # noqa: E402
from beale import keyless_next_proto as X  # noqa: E402


def S(P, mp):
    return float(X._J(np.asarray(mp, np.int64), *P.st(), 7, X.NOFLOOR, 1.0, 0.0, 0.0) / max(1, P.n - 6))


def main():
    thr = json.loads((K.OUT / "thresholds.json").read_text())["tests"]
    t_cribs = thr["cribs|B3"]["threshold"]
    t_base = thr["base|B3"]["threshold"]
    out = X.OUT / "f0.jsonl"
    done = X._done("f0")
    for rep in (0, 1, 2):
        for mode in ("one", "all"):
            jid = f"crib_{rep}_{mode}"
            if "f0_" + jid in done:
                continue
            c, p = X.control("names_cribs", rep)
            P = X.Prob(c, p)
            txt = "".join(chr(97 + x) for x in P.truth)
            words = ["bedfordcountyvirginia"] if mode == "one" else list(K.CRIBS)
            pos = np.zeros(P.n, bool)
            for w in words:
                st = 0
                while True:
                    j = txt.find(w, st)
                    if j < 0:
                        break
                    pos[j:j + len(w)] = True
                    st = j + 1
                    if mode == "one":
                        break
            clamp = np.unique(P.sym[pos])
            letters = np.array([np.bincount(P.truth[pos & (P.sym == s)], minlength=26).argmax() for s in clamp],
                               np.int64)
            mp, J, _, _ = X.complete(P, clamp, letters, K._seed(jid))
            rec = {"id": "f0_" + jid, "acc": P.acc(mp), "S": S(P, mp), "S_planted": S(P, P.tmap),
                   "thr_cribs": t_cribs, "thr_base": t_base, "clears_cribs_thr": S(P, mp) > t_cribs}
            X._write("f0", rec)
            print(rec, flush=True)
    for kind in ("prose", "names"):
        for rep in (0, 1, 2):
            for f in (0.1, 0.3):
                jid = f"seed_{kind}_{rep}_{f}_random"
                if "f0_" + jid in done:
                    continue
                c, p = X.control(kind, rep)
                P = X.Prob(c, p)
                rng = np.random.default_rng(K._seed(jid))
                clamp = rng.permutation(P.k)[:int(round(f * P.k))]
                mp, J, _, _ = X.complete(P, clamp, P.tmap[clamp], K._seed(jid + "c"))
                rec = {"id": "f0_" + jid, "acc": P.acc(mp), "S": S(P, mp), "S_planted": S(P, P.tmap),
                       "thr_base": t_base, "clears_base_thr": S(P, mp) > t_base}
                X._write("f0", rec)
                print(rec, flush=True)


if __name__ == "__main__":
    main()
