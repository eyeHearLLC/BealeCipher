"""M6 addendum: English key search on B1 part 2 alone over the 97-text corpus.

`m6_keysearch search` has no B1 part 2 target (its targets are the keys of `stats.load_ciphers()`
plus `B1_in_key`), so `results/M6_search_B1_part2.json` was first written by an inline snippet
(2026-12-04, tokenizer v1). This module is that snippet as code, on the current tokenizer. It
imports `m6_keysearch` unchanged.

Targets: `B1_part2` = `B1[206:]` (314 numbers) and `B1_part2_in_key` = its numbers <= 1312 (the
end of Beale's Declaration numbering). For each text and target the quadgram score is computed at
every start (`m6_keysearch.slide_scores`), z = (best - mean) / sd over the starts. A text too short
for a target is left out. Output: a list of [z, target, text, start (1-based)], largest z first.

    .venv/bin/python -m beale.m6_part2_search            # results/M6_search_B1_part2.json
    .venv/bin/python -m beale.m6_part2_search --out FILE
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from beale import stats as S  # noqa: E402
from beale.m6_keysearch import P4, ROOT, load_texts, slide_scores, word_initials  # noqa: E402

PART2_START = 206      # B1 part 2 is B1[206:]
KEY_END = 1312         # Beale's Declaration numbering ends here


def targets():
    part2 = S.load_ciphers()["B1"][PART2_START:]
    return {"B1_part2": part2, "B1_part2_in_key": [x for x in part2 if x <= KEY_END]}


def search(out=None):
    T = {t: np.asarray(c, np.int64) for t, c in targets().items()}
    rows = []
    for name, txt in load_texts():
        W = word_initials(txt)
        for t, c in T.items():
            if len(W) - int(c.max()) + 1 < 2:
                continue
            q = slide_scores(W, c, P4)
            b = int(np.argmax(q))
            rows.append([float((q[b] - q.mean()) / q.std()), t, name, b + 1])
        print(name, len(W), flush=True)
    rows.sort(reverse=True)
    out = Path(out) if out else ROOT / "results/M6_search_B1_part2.json"
    out.write_text(json.dumps(rows))
    for t in T:
        z, _, name, start = next(r for r in rows if r[1] == t)
        print(f"{t}: best z {z:.3f} ({name}, start {start}); {sum(r[1] == t for r in rows)} texts")
    return rows


if __name__ == "__main__":
    search(sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None)
