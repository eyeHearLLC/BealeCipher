"""Align transcriptions of each cipher and list every disagreement."""
import json, difflib, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
names = sys.argv[1:] or ["wikisource", "unmuseum", "myoutbox"]
S = {n: json.loads((ROOT / f"data/sources/{n}.json").read_text()) for n in names}
ref = names[0]
for c in ("b1", "b2", "b3"):
    print(f"=== {c.upper()}  lengths:", {n: len(S[n][c]) for n in names})
    for other in names[1:]:
        a, b = S[ref][c], S[other][c]
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag != "equal":
                print(f"  {ref} vs {other}: {tag:7s} {ref}[{i1}:{i2}]={a[i1:i2]}  {other}[{j1}:{j2}]={b[j1:j2]}   context {a[max(0,i1-3):i1]} ... {a[i2:i2+3]}")
