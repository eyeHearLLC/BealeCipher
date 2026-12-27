"""M7 quick solving checks (no key text needed):

  coords   Are the numbers compound coordinates (page*100 + word, line*100 + word, ...)? Then their
           last two digits would be bounded (a line or page holds few words), leaving an empty band
           of residues mod 100. Largest empty circular arc and tens-digit spread vs uniform residues.
  words    Whole-word reading: number n stands for DoI word n itself (not its first letter). Word-
           bigram log-likelihood of the sequence in cipher order vs the same words shuffled.
           Positive control: DoI excerpts in their own order.
  length   Could B3 (618 letters) hold names, next of kin and residences of ~30 people? Simulated
           lists in several formats, from full to telegraphic.
  shared   Do B1 part 2 and B3 share a key? Overlap of their distinct numbers vs the same numbers
           shifted by +-1..20 (keeps each cipher's distribution); positive control B1 part 1 vs B2.

  joint    Stage 2 of 'shared': key-free solve of B1 part 2 + B3 as one cipher, with M4's calibration.

    .venv/bin/python -m beale.m7_quick [coords|words|length|shared|joint|all]  -> results/M7_quick.json
    ('all' skips joint, which takes ~10-20 minutes)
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
from beale.ngram import strip_gutenberg  # noqa: E402

OUT = ROOT / "results/M7_quick.json"
C = S.load_ciphers()
TARGETS = {"B1": C["B1"], "B1_part1": C["B1"][:206], "B1_part2": C["B1"][206:], "B2": C["B2"], "B3": C["B3"]}


# ------------------------------------------------------------------------------------- coords
def max_empty_arc(res, m):
    r = np.sort(np.unique(np.asarray(res) % m))
    gaps = np.diff(np.concatenate([r, [r[0] + m]])) - 1
    return int(gaps.max())


def coords(n_sim=20000, seed=0):
    rng = np.random.default_rng(seed)
    out = {}
    for name, c in TARGETS.items():
        d = np.array(sorted(set(c)))
        d100 = d[d >= 100]  # a 'page/line' part exists only from 100 up
        res = d100 % 100
        k = len(np.unique(res))
        obs_arc = max_empty_arc(res, 100)
        # null: the same number of draws, residues uniform over 0..99
        sims = np.array([max_empty_arc(rng.integers(0, 100, len(res)), 100) for _ in range(n_sim)])
        tens = np.bincount(res // 10, minlength=10)
        exp = len(res) / 10
        out[name] = {
            "distinct_ge_100": int(len(d100)), "distinct_residues_mod100": int(k),
            "max_empty_arc_mod100": obs_arc, "null_arc_mean": float(sims.mean()),
            "null_arc_p95": float(np.quantile(sims, 0.95)),
            "p_arc_ge_obs": float((sims >= obs_arc).mean()),
            "share_residue_ge_50": float((res >= 50).mean()),
            "tens_digit_counts": tens.tolist(),
            "tens_digit_chi2_9df": float(((tens - exp) ** 2 / exp).sum()),
        }
    return out


# ------------------------------------------------------------------------------------- words
def _clean(w):
    return re.sub(r"[^a-z']", "", w.lower())


def word_bigram_model(n_books=12):
    files = sorted(glob.glob(str(ROOT / "data/corpus/gutenberg/*.txt")))[:n_books]
    uni, bi = collections.Counter(), collections.Counter()
    for f in files:
        toks = [t for t in (_clean(x) for x in strip_gutenberg(open(f, encoding="utf-8", errors="replace").read()).split()) if t]
        uni.update(toks)
        bi.update(zip(toks, toks[1:]))
    N, V = sum(uni.values()), len(uni) + 1
    lam = 0.7

    def logp(w1, w2):
        pu = (uni[w2] + 1) / (N + V)
        c1 = uni[w1]
        pb = bi[(w1, w2)] / c1 if c1 else 0.0
        return np.log(lam * pb + (1 - lam) * pu) if c1 else np.log(pu)

    return logp


def seq_score(ws, logp):
    return float(np.mean([logp(a, b) for a, b in zip(ws, ws[1:])]))


def words(n_shuffle=300, seed=0):
    rng = np.random.default_rng(seed)
    _, ent = S.load_doi()
    doi_words = {n: _clean(e["word"]) for n, e in ent.items()}
    logp = word_bigram_model()
    out = {}

    def test(ws):
        obs = seq_score(ws, logp)
        null = np.array([seq_score(list(rng.permutation(ws)), logp) for _ in range(n_shuffle)])
        return {"n_words": len(ws), "score": obs, "null_mean": float(null.mean()), "null_sd": float(null.std()),
                "z": float((obs - null.mean()) / (null.std() + 1e-12))}

    for name, c in TARGETS.items():
        ws = [doi_words[n] for n in c if n in doi_words and doi_words[n]]
        r = test(ws)
        r["dropped_numbers_gt_1312"] = int(sum(1 for n in c if n not in doi_words))
        r["first_words"] = " ".join(ws[:25])
        out[name] = r
    seq = [doi_words[n] for n in sorted(doi_words) if doi_words[n]]
    out["control_DoI_in_order_314"] = test(seq[400:714])
    out["control_DoI_in_order_618"] = test(seq[300:918])
    return out


# ------------------------------------------------------------------------------------- length
GIVEN = ("John William James George Thomas Charles Joseph Samuel Henry David Robert Richard Edward "
         "Benjamin Daniel Andrew Peter Isaac Jacob Nathaniel Jesse Abraham Elijah Stephen Michael "
         "Patrick Lewis Alexander Matthew Moses Francis Hugh Archibald Littleberry Pleasant Wilson").split()
SUR = ("Smith Johnson Brown Jones Davis Miller Wilson Taylor Anderson Thomas Moore White Harris Martin "
       "Thompson Robinson Walker Allen Wright Clark Hall Lewis Young Turner Scott Morris Baker Carter "
       "Mitchell Campbell Hunter Graham Buford Hancock Morriss Saunders Wade Hatcher Leftwich Otey "
       "Mitchell Dickinson Lowry Burton Callaway Haden Goode Ewing Preston Breckinridge").split()
PLACES = ("Bedford Botetourt Campbell Franklin Amherst Albemarle Augusta Rockbridge Pittsylvania Halifax "
          "Lynchburg Richmond Fincastle Buckingham Nelson Henry Patrick Montgomery Fluvanna Goochland "
          "Kentucky Tennessee Missouri StLouis Baltimore Philadelphia NorthCarolina Maryland").split()
KIN = ("wife mother father brother sister son").split()


def length(n_people=30, n_sim=20000, seed=0, budget=618):
    rng = np.random.default_rng(seed)
    g = np.array([len(x) for x in GIVEN]); s = np.array([len(x) for x in SUR])
    p = np.array([len(x) for x in PLACES]); k = np.array([len(x) for x in KIN])
    pick = lambda a, n: a[rng.integers(0, len(a), n)]  # noqa: E731
    fmts = {
        "full: name, kin's full name + relation, residence (county + VA)":
            lambda n: pick(g, n) + pick(s, n) + pick(g, n) + pick(s, n) + pick(k, n) + pick(p, n) + 2,
        "name, kin's first name (same surname), residence":
            lambda n: pick(g, n) + pick(s, n) + pick(g, n) + pick(p, n),
        "surname only, kin's first name, residence":
            lambda n: pick(s, n) + pick(g, n) + pick(p, n),
        "name + residence only (no kin)":
            lambda n: pick(g, n) + pick(s, n) + pick(p, n),
        "telegraphic: surname + residence only":
            lambda n: pick(s, n) + pick(p, n),
    }
    out = {"budget_letters": budget, "n_people": n_people, "formats": {}}
    for name, f in fmts.items():
        per = f(n_sim * n_people).reshape(n_sim, n_people)
        tot = per.sum(1)
        per_mean = float(per.mean())
        out["formats"][name] = {"letters_per_person_mean": round(per_mean, 1), "total_mean": float(tot.mean()),
                                "p_fits_in_618": float((tot <= budget).mean()),
                                "people_that_fit_on_average": round(budget / per_mean, 1)}
    return out


# ------------------------------------------------------------------------------------- shared
def overlap(a, b, k=0):
    sa = {x + k for x in set(a)}
    return len(sa & set(b))


def shared(max_shift=20):
    pairs = {"B1_part2~B3": ("B1_part2", "B3"), "B1_part1~B3": ("B1_part1", "B3"),
             "B2~B3": ("B2", "B3"), "B2~B1_part2": ("B2", "B1_part2"),
             "control B2~B1_part1 (same worksheet)": ("B2", "B1_part1")}
    out = {}
    for lab, (x, y) in pairs.items():
        a, b = TARGETS[x], TARGETS[y]
        obs = overlap(a, b)
        sh = np.array([overlap(a, b, k) for k in range(-max_shift, max_shift + 1) if k != 0])
        out[lab] = {"overlap_distinct": obs, "shift_null_mean": float(sh.mean()), "shift_null_sd": float(sh.std()),
                    "z": float((obs - sh.mean()) / (sh.std() + 1e-12)),
                    "n_distinct": [len(set(a)), len(set(b))]}
    return out


def main(which="all"):
    new = {}
    for name, fn in (("coords", coords), ("words", words), ("length", length), ("shared", shared), ("joint", joint)):
        if which == name or (which == "all" and name != "joint"):
            new[name] = fn()
            print(f"== {name}")
            print(json.dumps(new[name], indent=1)[:3500])
    res = json.loads(OUT.read_text()) if OUT.exists() else {}  # re-read: other analyses may have written meanwhile
    res.update(new)
    OUT.write_text(json.dumps(res, indent=1))
    print(f"-> {OUT.relative_to(ROOT)}")




# ------------------------------------------------------------------------------------- joint
def joint(n_sim=8):
    """Method 8, stage 2: key-free solve of B1 part 2 + B3 as ONE cipher (valid only if they share a
    key). M4's calibration at the combined size: genuine simulations (n, k matched) vs order-shuffled
    controls, then the real pair vs shuffled copies of itself."""
    from beale import homophonic as H
    from beale.m4_calibrate import SOLVE, genuine, tune_L
    rng = np.random.default_rng(8)
    real = list(TARGETS["B1_part2"]) + list(TARGETS["B3"])
    n, k = len(real), len(set(real))
    L = tune_L(rng, n, k)
    out = {"n": n, "k": k, "key_length_for_matching_k": L, "solver": SOLVE, "genuine_sims": []}
    for i in range(n_sim):
        c, pt = genuine(rng, n, L)
        r = H.solve(c, seed=i, **SOLVE)
        rs = H.solve(list(rng.permutation(c)), seed=100 + i, **SOLVE)
        out["genuine_sims"].append({"k": len(set(c)), "acc": float(np.mean([a == b for a, b in zip(r["text"], pt)])),
                                    "score": r["score"], "shuffled_score": rs["score"], "text": r["text"][:80]})
        print("sim", i, out["genuine_sims"][-1], flush=True)
    r = H.solve(real, seed=7, **SOLVE)
    out["real"] = {"score": r["score"], "quadgram": r["quadgram"], "text": r["text"]}
    out["real_shuffled_scores"] = [H.solve(list(rng.permutation(real)), seed=200 + i, **SOLVE)["score"] for i in range(n_sim)]
    g = np.array([s["score"] - s["shuffled_score"] for s in out["genuine_sims"]])
    sh = np.array(out["real_shuffled_scores"])
    out["summary"] = {"genuine_acc_mean": float(np.mean([s["acc"] for s in out["genuine_sims"]])),
                      "genuine_lift_mean": float(g.mean()), "genuine_lift_sd": float(g.std()),
                      "real_minus_shuffled_mean": float(out["real"]["score"] - sh.mean()),
                      "real_z_vs_own_shuffles": float((out["real"]["score"] - sh.mean()) / (sh.std() + 1e-12))}
    print("summary", out["summary"], flush=True)
    return out


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
