"""M7b item: keys taken from inside the story itself.

Candidate key texts that whoever made B1/B3 certainly had at hand: the whole pamphlet prose, the
narrator's text, Morriss's statement, each "Beale" letter, and B2's plaintext (letter rules only).
Reading rules: word initial (hyphenated = 1 word / = 2 words), letter count, last letter of the word,
second letter, word initials counted backwards. Each key stream is buried at position 50,001 of a host
stream built by the SAME rule from the Federalist (pg1404), so z is computed over ~250k starts and
has a stable scale; the statistic is the max z over starts whose whole span lies inside the buried
text. Positive control: B2 against the DoI (Beale's numbering) through the same pipeline.
Slip-tolerant follow-up (beale.drift_refine) on the top 20 starts of each word-initial test.

    .venv/bin/python -m beale.m7_internal_keys  -> results/M7_internal_keys.json
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.drift_refine import Cipher, _params, refine_batch, summarise  # noqa: E402
from beale.letter_scan import letter_stream  # noqa: E402
from beale.m6_keysearch import P4, _FOLD, slide_scores, tokenize, word_initials  # noqa: E402
from beale.ngram import strip_gutenberg  # noqa: E402

OUT = ROOT / "results/M7_internal_keys.json"
INSERT = 50_000
C = S.load_ciphers()
CAL = json.loads((ROOT / "results/drift_refine_calibration.json").read_text())["null"]["targets"]


def _fold_letters(s):
    s = s.translate(_FOLD) if not s.isascii() else s.lower()
    return s.lower()


def stream(text, rule):
    if rule == "initial":
        return word_initials(text)
    if rule == "initial_hsplit":
        return word_initials(text, split_hyphens=True)
    if rule == "initial_reversed":
        return word_initials(text)[::-1].copy()
    if rule == "letters":
        return letter_stream(text)
    words = tokenize(text)
    if rule == "last_letter":
        s = "".join(w.replace("'", "").replace("-", "")[-1:] for w in words)
    elif rule == "second_letter":
        s = "".join((w.replace("'", "").replace("-", "") + w[0])[1:2] for w in words)  # 1-letter words: own letter
    else:
        raise ValueError(rule)
    s = _fold_letters(s)
    return np.frombuffer(s.encode("ascii", "replace"), np.uint8).astype(np.int64) - 97


RULES = ("initial", "initial_hsplit", "initial_reversed", "letters", "last_letter", "second_letter")


def texts():
    d = json.loads((ROOT / "data/sources/beale_papers_text.json").read_text())
    seg = d["segments"]
    get = lambda k: seg[k] if isinstance(seg[k], str) else seg[k].get("text", "")  # noqa: E731
    out = {"pamphlet_full": d["text_clean"]}
    for k in ("narrator", "morriss", "beale_jan4", "beale_may9", "beale_all"):
        out[k] = get(k)
    out["b2_plaintext"] = json.loads((ROOT / "data/sources/wikisource.json").read_text())["b2_plaintext"]
    return out


def targets():
    b1 = np.array(C["B1"], np.int64)
    return {"B3": np.array(C["B3"], np.int64), "B1_part2": b1[206:], "B1": b1}


def region_max(H, K, c):
    """Bury key stream K in host H at INSERT; z over all starts; max z over starts inside K."""
    W = np.concatenate([H[:INSERT], K, H[INSERT:]]).astype(np.int64)
    sc = slide_scores(W, c, P4)
    mu, sd = sc.mean(), sc.std()
    lo, hi = INSERT, INSERT + len(K) - int(c.max())  # 0-based starts fully inside K
    if hi < lo:
        return None
    reg = sc[lo:hi + 1]
    k = int(np.argmax(reg))
    return {"z_max": float((reg[k] - mu) / sd), "start_in_text": k + 1, "n_starts": int(hi - lo + 1),
            "W": W, "mu": float(mu), "sd": float(sd), "top": (np.argsort(reg)[::-1][:20] + lo)}


def main():
    host_text = strip_gutenberg((ROOT / "data/corpus/gutenberg/pg1404.txt").read_text(errors="ignore"))
    hosts = {r: stream(host_text, r) for r in RULES}
    res = {"control": {}, "tests": [], "slips": []}
    # positive control: B2 against the DoI (Beale's numbering), word-initial rule
    L, _ = S.load_doi()
    doi = np.array([ord(L[n]) - 97 for n in range(1, 1313)], np.int64)
    r = region_max(hosts["initial"], doi, np.array(C["B2"], np.int64))
    res["control"] = {"B2_vs_DoI": {"z_max": r["z_max"], "start_in_text": r["start_in_text"]}}
    print(f"control B2 vs DoI: z {r['z_max']:.2f} at start {r['start_in_text']}")
    tg = targets()
    pen = _params({})["pen"]
    for tname, ttext in texts().items():
        for rule in RULES:
            if tname == "b2_plaintext" and rule.startswith("initial"):
                continue  # 154 words: too short for word rules
            K = stream(ttext, rule)
            for cname, c in tg.items():
                cc = c[c <= len(K)]
                if len(cc) < 200:
                    continue
                r = region_max(hosts[rule], K, cc)
                if r is None:
                    continue
                row = {"text": tname, "rule": rule, "cipher": cname, "n_numbers_used": int(len(cc)),
                       "key_len": int(len(K)), "n_starts": r["n_starts"], "z_max": round(r["z_max"], 3),
                       "start_in_text": r["start_in_text"]}
                res["tests"].append(row)
                flag = " <-- CHECK" if r["z_max"] >= 6.0 else ""
                print(f"{tname:14s} {rule:16s} {cname:9s} n={len(cc):3d} starts={r['n_starts']:5d} z_max {r['z_max']:5.2f}{flag}")
                if rule in ("initial", "initial_hsplit") and cname in ("B3", "B1_part2"):
                    cp = Cipher(cc)
                    out, profs = refine_batch(r["W"], cp, r["top"])
                    best = max((summarise(r["W"], cp, int(s), out[k], profs[k], pen, r["mu"], r["sd"])
                                for k, s in enumerate(r["top"])), key=lambda x: x["gain"])
                    res["slips"].append({"text": tname, "rule": rule, "cipher": cname, "best_gain": round(best["gain"], 3),
                                         "z_ref": round(best["z_ref"], 2), "slips": best["slips"]})
    # thresholds for the slip gains: K = 20 starts x number of slip tests
    nslip = len(res["slips"])
    for row in res["slips"]:
        tm = CAL["B3" if row["cipher"] == "B3" else "B1_part2"]["tail_all"]
        thr = tm["u"] + tm["beta"] * np.log(tm["p_u"] * 20 * nslip / 0.01)
        row["threshold_a0.01"] = round(float(thr), 3)
        row["flag"] = bool(row["best_gain"] > thr)
    zs = np.array([t["z_max"] for t in res["tests"]])
    res["summary"] = {"n_tests": int(len(zs)), "max_z": float(zs.max()), "n_z_ge_6": int((zs >= 6).sum()),
                      "max_slip_gain": max(r["best_gain"] for r in res["slips"]),
                      "any_slip_flag": any(r["flag"] for r in res["slips"])}
    print("summary", res["summary"])
    OUT.write_text(json.dumps(res, indent=1))
    print(f"-> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
