"""Independent recheck of Cipher 1's tie to Beale's numbering. Uses none of the project's analysis code.

Statistic: share of neighboring decoded letters that repeat or step to the next letter of the alphabet.
Null: every other slide (1 to 1311 words, wrapping) of the numbered Declaration. Unlike the shuffles in
beale/m887_numbering_tail.py it keeps both the cipher's order and the Declaration's order.
Also run with the famous 17-letter run removed, so the result cannot rest on that run alone.

    python3 reviews/2026-12/b1_slide_check.py      # needs numpy; about a second
"""
import json
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[2] / "data"
B1 = np.array(json.loads((DATA / "ciphers.json").read_text())["b1"])
LETTER = np.full(1313, -9)
for e in json.loads((DATA / "derived/doi_beale.json").read_text())["words"]:
    LETTER[e["n"]] = ord(e["letter"]) - 97


def rate(x, slide, skip=None):
    ok = x <= 1312
    v = np.where(ok, LETTER[(np.where(ok, x, 1) - 1 + slide) % 1312 + 1], -99)
    d, good = np.diff(v), ok[1:] & ok[:-1]
    if skip:
        good[skip[0]:skip[1]] = False
    return ((d >= 0) & (d <= 1) & good).sum() / good.sum()


RUN = (186, 204)  # the pairs that touch the 17-letter run (numbers 188 to 204)
for name, x, skip in [("whole cipher", B1, None), ("whole, run removed", B1, RUN), ("first 206", B1[:206], None),
                      ("first 206, run removed", B1[:206], RUN), ("207 to 520", B1[206:], None)]:
    r = np.array([rate(x, s, skip) for s in range(1312)])
    n = r[1:]
    print(f"{name:24s} rate {r[0]:.3f}  other slides {n.mean():.3f} +- {n.std():.3f}, max {n.max():.3f}  "
          f"z {(r[0] - n.mean()) / n.std():.1f}  rank {1 + (n >= r[0]).sum()} of 1312")
