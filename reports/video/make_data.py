"""Everything the video's scenes draw, computed from the project's own data -> data/derived/video/data.js.

    .venv/bin/python reports/video/make_data.py

Nothing here is a new result. The figures that are recomputed are checked against the published numbers: Cipher 2
under a plain word count (448 of 763, results/M1_report.md section 3) and the 363 numberings of Cipher 1's first 206
numbers (z 10.0 at Beale's numbering, next best 3.2, results/b1_numbering_tail.json). The search trace repeats the
calibration of beale/m6_keysearch.py: the Declaration hidden at word 50,001 of the Federalist (z 13.57, results/M6_calibration.json).
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
from beale.b1_structure import NUMS  # noqa: E402
from beale.b2_plaintext import LETTERS  # noqa: E402
from beale.doi import load_tokens  # noqa: E402
from beale.m6_keysearch import P4, slide_scores, strip_gutenberg, word_initials  # noqa: E402
from beale.m887_numbering_tail import rates, tables  # noqa: E402

page = json.loads((ROOT / "reports/artifact/beale_data.json").read_text())
B1, B2, B3 = (page[c] for c in ("B1", "B2", "B3"))

truth = "".join(LETTERS).lower()
beale = "".join(NUMS["beale_printed"].get(n, "?") for n in B2)
plain = "".join(NUMS["plain_count"].get(n, "?") for n in B2)
ok_beale, ok_plain = (sum(a == b for a, b in zip(x, truth)) for x in (beale, plain))
print("Cipher 2 right: Beale's numbering", ok_beale, "plain count", ok_plain, "of", len(truth))
assert (len(truth), ok_beale, ok_plain) == (763, 759, 448)

combos, lut = tables()
seq, rng = np.array(B1[:206]), np.random.default_rng(887)
R = np.array([rates(lut, rng.permutation(seq)) for _ in range(2000)])
z = (rates(lut, seq) - R.mean(0)) / R.std(0, ddof=1)
grid = {lab: [round(float(z[combos.index((lab, k))]), 2) for k in range(-60, 61)]
        for lab in ("beale_printed", "plain_count", "plain_count_hyphen_split")}
top = np.sort(z)[::-1]
print("363 numberings: best z", top[0].round(2), "at", combos[int(z.argmax())], "next", top[1].round(2))
assert combos[int(z.argmax())] == ("beale_printed", 0) and abs(top[0] - 10.01) < 0.4 and abs(top[1] - 3.15) < 0.4


def pairs(c):
    seen = {}
    for p in zip(c, c[1:]):
        seen[p] = seen.get(p, 0) + 1
    return sum(v - 1 for v in seen.values()), [i for i, p in enumerate(zip(c, c[1:])) if seen[p] > 1]


(p2, at2), (p3, at3) = pairs(B2), pairs(B3)
print("repeated pairs: Cipher 2", p2, "Cipher 3", p3)
assert p3 == 2

ledger = json.loads((ROOT / "results/hypothesis_ledger.json").read_text())
rows = ledger if isinstance(ledger, list) else ledger.get("rows") or ledger["hypotheses"]
n = {s: sum(r["status"] == s for r in rows) for s in ("closed", "evidence against", "too weak to decide")}
led = [len(rows), n["closed"], n["evidence against"], n["too weak to decide"]]
print("ledger", led)
assert led == [296, 95, 58, 113]

# the search, on a book with the Declaration hidden in it: every starting word scored, kept as the best z per bin
host = word_initials(strip_gutenberg((ROOT / "data/corpus/gutenberg/pg1404.txt").read_text(errors="ignore")))
doc = json.loads((ROOT / "data/derived/doi_beale.json").read_text())["words"]
doi = np.array([ord(e["word"][0].lower()) - 97 if e["word"][0].isalpha() else 0 for e in doc])
W = np.concatenate([host[:50_000], doi, host[50_000:]]).astype(host.dtype)
trace = {}
for name, c in (("b2", B2), ("b3", B3)):
    q = slide_scores(W, np.asarray(c, np.int64), P4)
    zq = (q - q.mean()) / q.std()
    edges = np.linspace(0, len(zq), 701).astype(int)
    trace[name] = [round(float(zq[a:b].max()), 2) for a, b in zip(edges, edges[1:])]
    trace[name + "_at"], trace["n"] = int(zq.argmax()) + 1, len(zq)
    print("search trace", name, "best z", zq.max().round(2), "at word", int(zq.argmax()) + 1, "of", len(zq))
assert trace["b2_at"] == 50_001 and abs(max(trace["b2"]) - 13.57) < 0.02 and max(trace["b3"]) < 7

tokens = [[re.sub(r"\s+", " ", w), m] for w, m in load_tokens()][:240]
dig = json.loads((ROOT / "reports/artifact/digmap_layers.json").read_text())
out = {"B1": B1, "B2": B2, "B3": B3, "letters": page["letters"], "words": page["words"], "truth": truth, "beale": beale,
       "plain": plain, "plain1": "".join(NUMS["plain_count"].get(n, "?") for n in B1), "z363": grid, "pairs": {"b2": p2, "b3": p3, "at2": at2, "at3": at3}, "ledger": led, "trace": trace, "doi": tokens, "dig": dig}
dst = ROOT / "data/derived/video/data.js"
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text("window.DATA=" + json.dumps(out, separators=(",", ":")) + ";\n")
print("wrote", dst.relative_to(ROOT), dst.stat().st_size, "bytes")
