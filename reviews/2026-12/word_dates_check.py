"""Does the dating test treat the letters and the comparison passages alike?

The published count set aside two of the letters' five late words because dictionaries have them in print
before 1822, but no comparison passage was corrected that way. This applies one rule to both sides: is the
base word in print by 1822 according to Merriam-Webster's "First Known Use" (any sense, same part of speech)?
Late side: 40 late words drawn at random (seed 1822) from the 247 in the 1879-89 passages. Early side: 12 of
the late words in the genuine passages. Dates were read by hand on 2026-12-28 and are listed below.

    python3 reviews/2026-12/word_dates_check.py      # standard library only
"""
import json
import random
from math import exp, lgamma
from pathlib import Path

D = json.loads((Path(__file__).resolve().parents[2] / "results/anachronism.json").read_text())["primary"]
CONTROLS, FIT = D["controls"], D["targets"]["beale_all"]["vs_1822"]["0"]
N = 797

# None: no usable entry (dialect or rare form), left out of the share. Centuries are entered as their last year.
LATE = {"subsoiling": 1818, "playground": 1768, "industrial": 1600, "persistently": 1826, "embodiment": 1828,
        "towboat": 1815, "betterment": 1594, "overcoat": 1802, "cullud": None, "urbanely": 1623, "indoors": 1832,
        "tearfulness": 1586, "hardtack": 1830, "engineering": 1697, "abnormally": 1817, "doggeries": 1821,
        "cottonwood": 1802, "loppy": None, "shipload": 1556, "canvased": None, "baseball": 1845,
        "zigzagging": 1777, "anyone": 1400, "fjelds": None, "nationalities": 1691, "oilcloth": 1796,
        "noteworthy": 1552, "suggestive": 1631, "outsider": 1800, "bummer": 1855, "fjords": 1674, "anyhow": 1678,
        "scholarly": 1583, "travelers": 1400, "reposeful": 1594, "truthful": 1567, "civilizations": 1760,
        "railroad": 1757, "picnics": 1815, "weeklies": 1825}
EARLY = {"oilstones": 1585, "mantelpiece": 1660, "headquarters": 1622, "flatfish": 1710, "peddler": 1400,
         "readjusting": 1678, "stairway": 1767, "firearm": 1643, "teamster": 1758, "killdeer": 1731,
         "haymow": 1500, "artistic": 1753}
# stampede: verb 1823 (current OED, reported by Etymonline). grizzlies: Pike 1810 (first OED).
LETTERS = {"stampeding": 1823, "grizzlies": 1810, "reliable": 1569, "financially": 1795, "improvised": 1788}


def betabinom(k, a, b):
    def lbeta(x, y):
        return lgamma(x) + lgamma(y) - lgamma(x + y)
    return exp(lgamma(N + 1) - lgamma(k + 1) - lgamma(N - k + 1) + lbeta(k + a, N - k + b) - lbeta(a, b))


def main():
    pool = sorted({(w, y) for c in CONTROLS if c["period"] == "late" for w, y in c["late_words"]})
    drawn = [w for w, _ in random.Random(1822).sample(pool, 40)]
    assert sorted(drawn) == sorted(LATE), "word list does not match the random draw"
    early_pool = {w for c in CONTROLS if c["period"] == "early" for w, _ in c["late_words"]}
    assert set(EARLY) <= early_pool

    print("late words in print by 1822 (base word, any sense)")
    for name, d in (("letters", LETTERS), ("1879-89 sample", LATE), ("genuine passages", EARLY)):
        got = [y for y in d.values() if y]
        print(f"  {name:17s} {sum(y <= 1822 for y in got)} of {len(got)}")

    print("letters' late words counted | odds for the 1880s | genuine passages with as large a share")
    for k in range(6):
        odds = betabinom(k, FIT["fit_late"]["a"], FIT["fit_late"]["b"]) / \
            betabinom(k, FIT["fit_early"]["a"], FIT["fit_early"]["b"])
        ge = sum(c["S"]["0"] >= k / N for c in CONTROLS if c["period"] == "early")
        print(f"  {k}   {odds:8.2f}   {ge} of 51")


if __name__ == "__main__":
    main()
