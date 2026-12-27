import sys, json, numpy as np; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from beale.drift_refine import refine_batch, Cipher, text_stats, summarise, tail_threshold, _params
from beale.m6_keysearch import word_initials
from beale.ngram import strip_gutenberg
from beale import stats as S
ROOT = str(Path(__file__).resolve().parent.parent)
C = S.load_ciphers()
cal = json.load(open(f"{ROOT}/results/drift_refine_calibration.json"))["null"]["targets"]
doi_txt = " ".join(t[0] for t in json.load(open(f"{ROOT}/data/sources/wikisource.json"))["doi_tokens"])
bl, _ = S.load_doi()
variants = {"beale_printed": np.array([ord(bl[n]) - 97 for n in range(1, 1313)], np.int64),
            "plain": word_initials(doi_txt), "plain_hyphen_split": word_initials(doi_txt, split_hyphens=True)}
host = word_initials(strip_gutenberg(open(f"{ROOT}/data/corpus/gutenberg/pg1404.txt", errors="ignore").read()))
targets = {"B3": np.array(C["B3"]), "B1_part2_le1312": np.array([x for x in C["B1"][206:] if x <= 1312])}
# positive control: B2 against the plain DoI, same pipeline
targets_ctrl = {"B2 (control)": np.array(C["B2"])}
out = {}
for tname, c in {**targets_ctrl, **targets}.items():
    cp = Cipher(c); calkey = "B1_part2" if tname.startswith("B1") else "B3"
    K = 3 * (1312 - int(c.max()) + 1 + 60)
    tm = cal[calkey]["tail_all"]; thr = float(tail_threshold(tm, K, 0.01))
    for vname, D in variants.items():
        W = np.concatenate([host[:50_000], D, host[50_000:]])
        sc, mu, sd = text_stats(W, c)
        starts = np.arange(50_000 - 30, 50_000 + len(D) - int(c.max()) + 30)
        res, profs = refine_batch(W, cp, starts)
        p = _params({})
        best = None
        for k, s in enumerate(starts):
            r = summarise(W, cp, int(s), res[k], profs[k], p["pen"], mu, sd)
            if best is None or r["gain"] > best["gain"]: best = r
        # also: best refined z overall (any start)
        zbest = max(summarise(W, cp, int(s), res[k], profs[k], p["pen"], mu, sd)["z_ref"] for k, s in enumerate(starts))
        key = f"{tname} | {vname}"
        out[key] = {"K": K, "threshold_a0.01": round(thr, 3), "best_gain": round(best["gain"], 3), "z_raw": round(best["z_raw"], 2),
                    "z_const": round(best["z_const"], 2), "z_ref": round(best["z_ref"], 2), "max_z_ref_any_start": round(zbest, 2),
                    "start_in_doi": best["start"] - 50_000, "slips": best["slips"], "decode": best["decode"][:70]}
        flag = "FLAG" if best["gain"] > thr else "-"
        print(f"{key:40s} best gain {best['gain']:5.2f} (thr {thr:.2f}) {flag} | z_raw {best['z_raw']:5.2f} z_ref {best['z_ref']:5.2f} | max z_ref {zbest:5.2f} | slips {best['slips']} | {best['decode'][:50]}")
json.dump(out, open(f"{ROOT}/results/M7_doi_slips.json", "w"), indent=1)
