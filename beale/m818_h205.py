"""M8.18 / H205: named suspects (James B. Ward, Ferdinand C. Hutter, John W. Sherman) by stylometry.

Only one suspect text of usable length could be found in public-domain sources:
John W. Sherman, "New Market; or, The Boy Heroes of 1864. A Drama in Four Acts" (Staunton, Va.:
Caldwell & Holt, 1893; first produced at the Opera House, Lynchburg, 23 Feb 1893), Internet
Archive item newmarketorboyhe00sher (Library of Congress copy). Nothing of length by Ward or
Hutter was found (see results/provenance_m818.md, H205).

The play is dialogue, the Beale texts are first-person narrative and letters. A genre mismatch
of this kind is exactly where the M8 stylometry calibration showed the method to be weakest, so
the test is calibrated here on the same mismatch:

  same author   : questioned = narrative (quotations removed) from a pool author's fiction,
                  known      = quoted dialogue from that author's fiction (another work if possible)
  diff. author  : the same, known dialogue from a different pool author

Method, features, sizes and GI parameters are those of beale/stylometry.py (Burrows' and cosine
Delta on the 100 most frequent non-pronoun function words, General Impostors with 100
iterations, 20 impostors, half the features). Known texts are dialogue blocks of 3,960 tokens
(the narrator's size); questioned texts are the letters (2,702) and the narrator (3,960).

Thresholds fixed before scoring the Beale texts: Sherman is "supported" as author only if his GI
exceeds the 95th percentile of the different-author dialogue~narrative calibration AND ranks
first in more than half of the draws. Anything else is "not supported"; if the same-author
calibration shows that GI or rank-1 cannot separate same from different authors (AUC < 0.7),
the result is "too weak to decide".

Run:  NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m818_h205.py
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from beale import stylometry as S  # noqa: E402

SHERMAN = os.path.join(ROOT, "data", "raw", "m818", "h205", "sherman1893_newmarket.txt")
OUT = os.path.join(ROOT, "data", "derived", "m818", "h205_stylometry.json")
SEED = 20261205
NK = 3960            # known-text size (narrator size in the M8 analysis)
R = 100              # repetitions of each real comparison
T = 150              # calibration trials per condition


def clean_sherman(path=SHERMAN):
    t = open(path, errors="replace").read()
    t = t[t.find("ACT  I."):]                                   # skip title page, cast, epigraph
    t = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", t)                # rejoin words hyphenated at line ends
    t = re.sub(r"\[[^\]]{0,400}\]", " ", t, flags=re.S)         # stage directions
    t = re.sub(r"(?m)^\s*—\s*\d+\s*—\s*$", " ", t)              # page numbers
    t = re.sub(r"(?m)^\s*(ACT|Scene|SCENE|CURTAIN|TABLEAU|NEW\s+MARKET).*$", " ", t)
    speeches = re.split(r"(?m)^\s*([A-Z][A-Za-z.' ]{1,30}?)\s*:\s*—\s*", t)
    keep, n_martha = [], 0
    for i in range(1, len(speeches) - 1, 2):
        who, line = speeches[i].strip(), speeches[i + 1]
        if "Martha" in who:                                      # written in dialect spelling
            n_martha += 1
            continue
        keep.append(line)
    return "\n".join(keep), {"speeches": len(speeches) // 2, "dropped_dialect_speeches": n_martha}


_Q = [re.compile(r'"([^"\n]{2,3000}?)"', re.S), re.compile(r"“([^”]{2,3000}?)”", re.S)]


def split_dialogue(text):
    """Quoted speech vs the rest (narrative), paragraph by paragraph."""
    dia, nar = [], []
    for p in text.split("\n\n"):
        q = []
        rest = p
        for rx in _Q:
            q += rx.findall(rest)
            rest = rx.sub(" ", rest)
        dia += q
        nar.append(rest)
    return "\n".join(dia), "\n\n".join(nar)


def main():
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    src = S.load_source()
    seg = {k: v["text"] for k, v in src["segments"].items()}
    works = S.load_pool()
    sher_text, sher_meta = clean_sherman()
    # dialogue / narrative splits of the pool's fiction
    dsplit = {}
    for w in works:
        if w.genre == "fiction":
            d, n = split_dialogue(w.text)
            dsplit[(w.author, w.pid)] = (d, n)
    sp = S.Space(works, list(seg.values()) + [sher_text] + [x for v in dsplit.values() for x in v])
    sp.block = lambda w, s, n: {"tok": w.tok[s:s + n], "n": n}   # word features only (no char 4-grams)
    smp = S.Sampler(sp, works, rng)
    sets = ("fw100", "fw100+pron")
    scalers = {fs: S.Scaler(sp, smp.by_author, fs, rng) for fs in sets}
    print(f"pool ready {time.time() - t0:.0f}s", flush=True)

    def mk(text):
        tok = sp.ids(S.tokens(text))
        return tok

    sher_tok = mk(sher_text)
    docs = {k: {"tok": mk(v), "n": len(mk(v))} for k, v in seg.items() if k in ("beale_all", "narrator")}
    dia = {}
    for (a, pid), (d, n) in dsplit.items():
        dt, nt = mk(d), mk(n)
        dia.setdefault(a, []).append({"pid": pid, "dia": dt, "nar": nt})
    eligible = sorted(a for a, L in dia.items()
                      if sum(len(x["dia"]) for x in L) >= NK + 200 and sum(len(x["nar"]) for x in L) >= 4200)
    print("sherman dialogue tokens", len(sher_tok), sher_meta, "eligible calibration authors", len(eligible), eligible,
          flush=True)

    def rand_block(tok, n):
        s = int(rng.integers(0, len(tok) - n + 1))
        return {"tok": tok[s:s + n], "n": n}

    def pick(a, kind, n, avoid_pid=None):
        L = [x for x in dia[a] if len(x[kind]) >= n and x["pid"] != avoid_pid] or \
            [x for x in dia[a] if len(x[kind]) >= n]
        if not L:
            return None, None
        x = L[int(rng.integers(len(L)))]
        return rand_block(x[kind], n), x["pid"]

    A = smp.authors

    def run_pair(q, k, exclude):
        others = [a for a in rng.permutation(A) if a not in exclude][: len(A) - 2]
        return S.compare(sp, scalers, smp, q, k, others, rng, sets=sets)

    def summar(rows):
        out = {}
        for fs in sets:
            rc = np.array([r[fs]["rank_cos"] for r in rows])
            o = {"p_rank1_cos": float(np.mean(rc == 1)), "median_rank_cos": float(np.median(rc)),
                 "n_cand": rows[0][fs]["n_cand"], "d_cos_mean": float(np.mean([r[fs]["d_cos"] for r in rows])),
                 "rank_all": [int(x) for x in rc], "d_cos_all": [float(r[fs]["d_cos"]) for r in rows]}
            if "gi" in rows[0][fs]:
                g = np.array([r[fs]["gi"] for r in rows])
                o.update(gi_mean=float(g.mean()), gi_sd=float(g.std()), gi_all=[float(x) for x in g])
            out[fs] = o
        return out

    res = {"params": {"seed": SEED, "NK": NK, "R": R, "T": T, "sets": sets, "gi_iter": 100},
           "sherman": {"tokens": int(len(sher_tok)), **sher_meta,
                       "source": "https://archive.org/details/newmarketorboyhe00sher"},
           "real": {}, "calibration": {}}
    # ---- real comparisons: questioned Beale text vs known Sherman dialogue -----------------
    for qk in ("beale_all", "narrator"):
        rows = [run_pair(docs[qk], rand_block(sher_tok, NK), exclude=()) for _ in range(R)]
        res["real"][f"{qk}~sherman"] = summar(rows)
        r = res["real"][f"{qk}~sherman"]["fw100"]
        print(f"{qk}~sherman: GI {r['gi_mean']:.3f} rank1 {r['p_rank1_cos']:.2f} medrank {r['median_rank_cos']}"
              f" ({time.time() - t0:.0f}s)", flush=True)
    # ---- calibration on the same genre mismatch -------------------------------------------
    for qk in ("beale_all", "narrator"):
        nq = docs[qk]["n"]
        for cond in ("same", "diff"):
            rows, tries = [], 0
            while len(rows) < T and tries < 10 * T:
                tries += 1
                a = eligible[int(rng.integers(len(eligible)))]
                q, qpid = pick(a, "nar", nq)
                if q is None:
                    continue
                if cond == "same":
                    k, _ = pick(a, "dia", NK, avoid_pid=qpid)
                    excl = (a,)
                else:
                    b = eligible[int(rng.integers(len(eligible)))]
                    if b == a:
                        continue
                    k, _ = pick(b, "dia", NK)
                    excl = (a, b)
                if k is None:
                    continue
                rows.append(run_pair(q, k, exclude=excl))
            res["calibration"][f"{qk}:{cond}"] = summar(rows)
            c = res["calibration"][f"{qk}:{cond}"]["fw100"]
            print(f"calib {qk}:{cond} n={len(rows)} GI {c['gi_mean']:.3f} rank1 {c['p_rank1_cos']:.2f}"
                  f" ({time.time() - t0:.0f}s)", flush=True)
    # ---- decision ---------------------------------------------------------------------------
    for qk in ("beale_all", "narrator"):
        same = np.array(res["calibration"][f"{qk}:same"]["fw100"]["gi_all"])
        diff = np.array(res["calibration"][f"{qk}:diff"]["fw100"]["gi_all"])
        obs = res["real"][f"{qk}~sherman"]["fw100"]["gi_mean"]
        auc = float(np.mean(same[:, None] > diff[None, :]) + 0.5 * np.mean(same[:, None] == diff[None, :]))
        thr = float(np.quantile(diff, 0.95))
        rank1 = res["real"][f"{qk}~sherman"]["fw100"]["p_rank1_cos"]
        verdict = ("too weak to decide" if auc < 0.7 else
                   "supported" if (obs > thr and rank1 > 0.5) else "not supported")
        res.setdefault("decision", {})[qk] = {
            "gi_obs": obs, "gi_diff_p95": thr, "auc_same_vs_diff": auc,
            "share_same_ge_obs": float(np.mean(same >= obs)), "share_diff_ge_obs": float(np.mean(diff >= obs)),
            "same_rank1": res["calibration"][f"{qk}:same"]["fw100"]["p_rank1_cos"],
            "diff_rank1": res["calibration"][f"{qk}:diff"]["fw100"]["p_rank1_cos"],
            "sherman_rank1": rank1, "verdict": verdict}
        # secondary, descriptive (not part of the pre-set rule): median rank and cosine Delta
        rs = np.array(res["calibration"][f"{qk}:same"]["fw100"]["rank_all"])
        rd = np.array(res["calibration"][f"{qk}:diff"]["fw100"]["rank_all"])
        mr = float(np.median(res["real"][f"{qk}~sherman"]["fw100"]["rank_all"]))
        ds = np.array(res["calibration"][f"{qk}:same"]["fw100"]["d_cos_all"])
        dd = np.array(res["calibration"][f"{qk}:diff"]["fw100"]["d_cos_all"])
        dobs = res["real"][f"{qk}~sherman"]["fw100"]["d_cos_mean"]
        res["decision"][qk].update(
            rank_auc_same_vs_diff=float(np.mean(rs[:, None] < rd[None, :]) + 0.5 * np.mean(rs[:, None] == rd[None, :])),
            sherman_median_rank=mr, share_same_rank_le_obs=float(np.mean(rs <= mr)),
            share_diff_rank_le_obs=float(np.mean(rd <= mr)),
            dcos_auc_same_vs_diff=float(np.mean(ds[:, None] < dd[None, :])),
            sherman_dcos=dobs, share_same_dcos_le_obs=float(np.mean(ds <= dobs)),
            share_diff_dcos_le_obs=float(np.mean(dd <= dobs)))
        print(qk, res["decision"][qk], flush=True)
    json.dump(res, open(OUT, "w"), indent=1)
    print("wrote", OUT, f"{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
