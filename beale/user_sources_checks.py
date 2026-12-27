"""Quick checks of claims found in saved Beale sources (workstream M8.11).

Checks (all thresholds fixed here before any real cipher was scored):

1. simpson_stennos  (J. W. Simpson, "Solving the Beale Papers", worksheet of 8 Mar 2023)
   Claim: B1's numbers become letters by "a series of alphabets stacked in ascending order"
   (A=1 ... Z=26, A=27 ... up to 3000, i.e. letter = ALPH[(n-1) mod 26]); "stennos" (consonant
   skeletons such as CIPHER BLOCK, FRM JMS RVIS) are then read from boxes of nearby letters on the
   worksheet. The deterministic layer (n mod 26 + any substitution) is already closed by
   results/number_maps.md (rule `mod26`, power 1.0). What is left to test is the reading itself:
   are the claimed stennos *more compactly available* in the real B1 letter stream than in the same
   letters shuffled? If the readings were put there, they must be.
   Statistics (two, Bonferroni alpha = 0.005 each, one-sided, family-wise 0.01):
     S_ord  = sum over claimed phrases of log(shortest window containing the phrase's letters
              in order as a subsequence);
     S_bag  = sum over claimed phrases of log(shortest window containing the phrase's letters as
              a multiset, any order) -- the "box" reading, order free.
   Null: NNULL random permutations of B1's numbers (same letters, new order). p = share of nulls
   with S <= real. Positive control: the claimed phrases planted, letters in order, inside windows
   of 2x and 4x the phrase length at random places of a null stream; power = share of plants with
   p <= 0.005. Negative control: B2 (a DoI cipher) read through the same stacked alphabets.

2. tjbeale_consistency  ("TJ Beale"/willsmith, bealetreasurecodes.com, 2008-09)
   Claim: B1 (and B3) read through the Declaration as a chart, letters assembled into English and
   French "code words". The pages name specific number -> letter values. A book cipher on the DoI
   fixes every value; we compare each stated value with Beale's own numbering
   (data/derived/doi_beale.json, which decodes B2 759/763) and with the plain sequential count.
   Decision rule: a stated value that matches neither numbering (first letter of word n, n-1 or
   n+1) is a contradiction; any contradiction means the reading has no fixed DoI key.

3. grambihler_reuse  (R. Grambihler, "The Beale Papers Hoax", 2002)
   Data check of the reuse counts he quotes (most-reused numbers of B2, B1, B3).

Run:  NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.user_sources_checks
Writes data/derived/user_sources/checks.json (the report copies the numbers).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/derived/user_sources/checks.json"
SEED = 20261204
NNULL = 2000
NPLANT = 200
ALPHA_EACH = 0.005  # two statistics, family-wise 0.01
ALPH = "abcdefghijklmnopqrstuvwxyz"

# Simpson's "derived stennos", transcribed from his worksheet image (upper and lower sections).
SIMPSON_PHRASES = [
    "FRM JMS RVIS", "SLK KKK KLAN MN", "TO A SPY KGC RZVR", "CIPHER BLOCK", "UZ WTC CRUZ RQ MAP",
    "PS DHRRQT FM PYKK", "JW DN KLR FORD", "ROB MR DIKH LIDDIL BLQ LS IN VIRGINIA",
    "OH SHIT I C TWO XL SHPS WRECK", "OLYPHX", "I C TWO BOX CIPHERS", "FHOLOW THXT IOZIST FM BX",
    "PTC WY MEN",
    "I C VT EHZ BRKS", "STUDY ART", "USE OVER LAND", "KRYPTC BARD", "HDN N BOHTES SIR",
    "BRKS QOORDS", "FOR WARS MAD OVER LAND", "SBZ HDN BOHTE SIR", "CUT EXCHANE LMBS", "THHTENQ",
]

# Number -> letter values stated on bealetreasurecodes.com pages 2-3 (archived March 2009).
TJBEALE_STATED = [
    (44, "n", "p2: '# 44 is already an N'"),
    (19, "t", "p2: 'Then 19 is a T'"),
    (440, "i", "p2: '440 becomes the I in the code word AID'"),
    (17, "e", "p2: '17 ... is an E in the code word THE'"),
    (829, "u", "p3: 'the U or 829 I didn't solve! I made it a U'"),
    (118, "o", "p3: '118 in rotund helps to make the \"O\" in bedford'"),
]


def load():
    c = json.loads((ROOT / "data/ciphers.json").read_text())
    words = json.loads((ROOT / "data/derived/doi_beale.json").read_text())["words"]
    beale = {e["n"]: e["letter"] for e in words}
    beale_word = {e["n"]: e["word"] for e in words}
    return c, beale, beale_word


def stacked(nums):
    return np.array([(n - 1) % 26 for n in nums], dtype=np.int64)


def letters_of(phrase):
    return np.array([ALPH.index(ch) for ch in phrase.lower() if ch.isalpha()], dtype=np.int64)


@njit(cache=False)
def min_window_ordered(s, t):
    n, m = len(s), len(t)
    best = n + 1
    for i in range(n):
        if s[i] != t[0]:
            continue
        k = 1
        j = i + 1
        while k < m and j < n:
            if s[j] == t[k]:
                k += 1
            j += 1
        if k == m:
            w = j - i
            if w < best:
                best = w
    return best


@njit(cache=False)
def min_window_bag(s, need):
    # need: counts per letter (26); shortest window whose letter counts cover need
    n = len(s)
    total = 0
    for a in range(26):
        total += need[a]
    have = np.zeros(26, dtype=np.int64)
    covered = 0
    best = n + 1
    lo = 0
    for hi in range(n):
        a = s[hi]
        have[a] += 1
        if have[a] <= need[a]:
            covered += 1
        while covered == total and lo <= hi:
            w = hi - lo + 1
            if w < best:
                best = w
            b = s[lo]
            have[b] -= 1
            if have[b] < need[b]:
                covered -= 1
            lo += 1
    return best


def stats(stream, phrases):
    so = sb = 0.0
    for t in phrases:
        need = np.bincount(t, minlength=26).astype(np.int64)
        so += math.log(min_window_ordered(stream, t))
        sb += math.log(min_window_bag(stream, need))
    return so, sb


def plant(stream, phrases, factor, rng):
    s = stream.copy()
    n = len(s)
    for t in phrases:
        w = min(n, factor * len(t))
        start = rng.integers(0, n - w + 1)
        pos = np.sort(rng.choice(np.arange(start, start + w), size=len(t), replace=False))
        s[pos] = t
    return s


def simpson_check(c):
    rng = np.random.default_rng(SEED)
    phrases = [letters_of(p) for p in SIMPSON_PHRASES]
    b1 = stacked(c["b1"])
    b2 = stacked(c["b2"]["emended"])
    real = stats(b1, phrases)
    nulls = np.array([stats(rng.permutation(b1), phrases) for _ in range(NNULL)])
    b2_real = stats(b2, phrases)
    b2_nulls = np.array([stats(rng.permutation(b2), phrases) for _ in range(500)])

    def p_of(val, arr):
        return float((1 + np.sum(arr <= val)) / (1 + len(arr)))

    res = {
        "stream_B1_first60": "".join(ALPH[i] for i in b1[:60]),
        "n_phrases": len(phrases),
        "n_letters_claimed": int(sum(len(t) for t in phrases)),
        "null": f"{NNULL} permutations of B1's numbers",
        "alpha_each": ALPHA_EACH,
        "S_ord": {"real": real[0], "null_mean": float(nulls[:, 0].mean()), "null_sd": float(nulls[:, 0].std()),
                  "z": float((real[0] - nulls[:, 0].mean()) / nulls[:, 0].std()), "p_low": p_of(real[0], nulls[:, 0])},
        "S_bag": {"real": real[1], "null_mean": float(nulls[:, 1].mean()), "null_sd": float(nulls[:, 1].std()),
                  "z": float((real[1] - nulls[:, 1].mean()) / nulls[:, 1].std()), "p_low": p_of(real[1], nulls[:, 1])},
        "negative_control_B2": {
            "S_ord_z": float((b2_real[0] - b2_nulls[:, 0].mean()) / b2_nulls[:, 0].std()),
            "S_ord_p_low": p_of(b2_real[0], b2_nulls[:, 0]),
            "S_bag_z": float((b2_real[1] - b2_nulls[:, 1].mean()) / b2_nulls[:, 1].std()),
            "S_bag_p_low": p_of(b2_real[1], b2_nulls[:, 1]),
        },
        "per_phrase_B1": [],
    }
    # per-phrase windows, real vs null median
    for p, t in zip(SIMPSON_PHRASES, phrases):
        need = np.bincount(t, minlength=26).astype(np.int64)
        wo = min_window_ordered(b1, t)
        wb = min_window_bag(b1, need)
        nn = [rng.permutation(b1) for _ in range(200)]
        res["per_phrase_B1"].append({
            "phrase": p, "letters": len(t),
            "win_ordered": int(wo), "win_ordered_null_median": float(np.median([min_window_ordered(x, t) for x in nn])),
            "win_bag": int(wb), "win_bag_null_median": float(np.median([min_window_bag(x, need) for x in nn])),
            "contiguous_in_B1": bool(wo == len(t)),
        })
    # positive controls
    power = {}
    for factor in (2, 4):
        hits_o = hits_b = hits_any = 0
        for _ in range(NPLANT):
            s = plant(rng.permutation(b1), phrases, factor, rng)
            so, sb = stats(s, phrases)
            po, pb = p_of(so, nulls[:, 0]), p_of(sb, nulls[:, 1])
            hits_o += po <= ALPHA_EACH
            hits_b += pb <= ALPHA_EACH
            hits_any += (po <= ALPHA_EACH) or (pb <= ALPHA_EACH)
        power[f"window_{factor}x"] = {"S_ord": hits_o / NPLANT, "S_bag": hits_b / NPLANT, "either": hits_any / NPLANT}
    res["positive_control_power"] = power

    # Secondary (added after the primary result, to explain the B1 = B2 lift in S_bag): a
    # drift-preserving null that shuffles blocks of 10 consecutive numbers, keeping the local runs
    # of nearby numbers (which give nearby letters under n mod 26) intact.
    def block_shuffle(x, k=10):
        blocks = [x[i:i + k] for i in range(0, len(x), k)]
        order = rng.permutation(len(blocks))
        return np.concatenate([blocks[i] for i in order])

    sec = {}
    for name, stream in (("B1", b1), ("B2", b2)):
        r = stats(stream, phrases)
        bn = np.array([stats(block_shuffle(stream), phrases) for _ in range(1000)])
        sec[name] = {k: {"z": float((r[i] - bn[:, i].mean()) / bn[:, i].std()), "p_low": p_of(r[i], bn[:, i])}
                     for i, k in enumerate(("S_ord", "S_bag"))}
    res["secondary_block10_null"] = sec
    sig = (res["S_ord"]["p_low"] <= ALPHA_EACH) or (res["S_bag"]["p_low"] <= ALPHA_EACH)
    res["verdict"] = ("readings more compact than chance" if sig else
                      "readings no more compact than in shuffled B1 (not supported)")
    return res


def tjbeale_check(c, beale, beale_word):
    from beale import doi
    seq = doi.numbering("sequential")
    rows = []
    for n, stated, src in TJBEALE_STATED:
        cand_beale = {beale.get(k) for k in (n - 1, n, n + 1) if k in beale}
        cand_seq = {doi.first_letter(seq[k]) for k in (n - 1, n, n + 1) if k in seq}
        rows.append({
            "n": n, "stated": stated, "source": src,
            "in_B1": n in c["b1"], "in_B3": n in c["b3"], "used_in_B2": n in c["b2"]["emended"],
            "beale_word": beale_word.get(n), "beale_letter": beale.get(n),
            "matches_beale_n": beale.get(n) == stated,
            "matches_beale_n_pm1": stated in cand_beale,
            "matches_sequential_n_pm1": stated in cand_seq,
            "letter_in_beale_word": stated in (beale_word.get(n) or "").lower(),
        })
    contradictions = [r for r in rows if not (r["matches_beale_n_pm1"] or r["matches_sequential_n_pm1"])]
    b3_first3 = "".join(beale.get(n, "?") for n in c["b3"][:3])
    return {
        "stated_values": rows,
        "n_stated": len(rows),
        "n_contradict_DoI": len(contradictions),
        "B3_first3_under_Beale_DoI": b3_first3,
        "claimed_B3_first3": "luc",
        "verdict": ("no fixed DoI key: stated letter values contradict the DoI"
                    if contradictions else "stated values consistent with the DoI"),
    }


def grambihler_check(c):
    from collections import Counter
    out = {}
    for name, nums in (("B2_as_printed", c["b2"]["as_printed"]), ("B1", c["b1"]), ("B3", c["b3"])):
        nums = [int(x) for x in nums]
        cnt = Counter(nums)
        top = cnt.most_common(15)
        out[name] = {"top15": top, "max_top15": max(n for n, _ in top),
                     "share_of_numbers_in_top15": round(sum(k for _, k in top) / len(nums), 3)}
    out["claimed"] = {"B2_top": [807, 18], "B1_top": [18, 8], "B3_top": [96, 13]}
    return out


ABBREV = r"(?:Mr|Mrs|Messrs|Dr|St|Mo|Va|Co|Jan|Feb|Robt|Thos|Wm|Jas|No|viz|i\.e|e\.g|etc)"


def nickell_style():
    """Descriptive re-computation of the features in Nickell 1982 as summarized by Kruh 1988
    (Figs. 3-4: share of sentences opening with 'the'/'of'/'and'; commas and semicolons per
    sentence) on the project's segmentation of the Wikisource text (data/sources/beale_papers_text.json).
    Punctuation is the 1885 compositor's; this is a replication check, not evidence."""
    import re
    d = json.loads((ROOT / "data/sources/beale_papers_text.json").read_text())
    seg = {k: v["text"] for k, v in d["segments"].items()}
    b2p = " ".join(p["text"] for p in d["paragraphs"] if p["label"] == "b2_plaintext")
    texts = {
        "letters (beale_all)": seg["beale_all"],
        "letters + B2 plaintext (Kruh's 'Beale')": seg["beale_all"] + " " + b2p,
        "narrator": seg["narrator"],
        "narrator + Morriss (Kruh's 'Ward')": seg["narrator"] + " " + seg["morriss"],
        "morriss": seg["morriss"],
    }
    neg = re.compile(r"\b(not|no|never|nor|none|nothing|neither|nobody|cannot)\b", re.I)
    out = {}
    for name, t in texts.items():
        t = re.sub(r"\s+", " ", t.replace("—", " — "))
        protected = re.sub(r"\b(" + ABBREV + r")\.", lambda m: m.group(1) + "<DOT>", t)
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[\"“‘'(]?[A-Z])", protected) if s.strip()]
        words = re.findall(r"[A-Za-z]+", t)
        first = [re.findall(r"[A-Za-z]+", s)[0].lower() for s in sents if re.findall(r"[A-Za-z]+", s)]
        n = len(first)
        out[name] = {
            "words": len(words), "sentences": n,
            "mean_sentence_len": round(len(words) / n, 2),
            "pct_first_the": round(100 * first.count("the") / n, 2),
            "pct_first_of": round(100 * first.count("of") / n, 2),
            "pct_first_and": round(100 * first.count("and") / n, 2),
            "commas_per_sentence": round(t.count(",") / n, 2),
            "semicolons_per_sentence": round(t.count(";") / n, 3),
            "negatives_per_1000w": round(1000 * len(neg.findall(t)) / len(words), 2),
        }
    out["nickell_kruh_published"] = {
        "Beale": {"pct_first_the": 6.80, "pct_first_of": 0.00, "pct_first_and": 0.00,
                  "commas_per_sentence": 2.60, "semicolons_per_sentence": 0.06, "negatives_raw": 24},
        "Ward": {"pct_first_the": 6.12, "pct_first_of": 0.00, "pct_first_and": 0.00,
                 "commas_per_sentence": 2.40, "semicolons_per_sentence": 0.06, "negatives_raw": 36},
        "source": "Kruh 1988, Cryptologia 12(4), Figs. 3-5, pp. 245-246 (NSA doc656729), summarizing Nickell 1982",
    }
    return out


def main():
    c, beale, beale_word = load()
    res = {
        "seed": SEED,
        "simpson_stennos": simpson_check(c),
        "tjbeale_consistency": tjbeale_check(c, beale, beale_word),
        "grambihler_reuse": grambihler_check(c),
        "nickell_style_replication": nickell_style(),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    s = res["simpson_stennos"]
    print("Simpson S_ord z=%.2f p=%.3f | S_bag z=%.2f p=%.3f | power %s" % (
        s["S_ord"]["z"], s["S_ord"]["p_low"], s["S_bag"]["z"], s["S_bag"]["p_low"], s["positive_control_power"]))
    print("B2 neg control:", s["negative_control_B2"])
    print("TJ Beale:", res["tjbeale_consistency"]["n_contradict_DoI"], "of", res["tjbeale_consistency"]["n_stated"],
          "contradict;", res["tjbeale_consistency"]["B3_first3_under_Beale_DoI"])
    print("Grambihler:", {k: v.get("top15", v)[:3] if isinstance(v, dict) and "top15" in v else v
                          for k, v in res["grambihler_reuse"].items()})


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    main()
