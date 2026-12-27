"""Normalize the blind transcriptions of the NSA typescript (doc656779) into a source file.

The typescript is an independent copy (1930s-era?) whose annotator collated it against an
1885 copy ("Three differences ... 1885 version" beside B1, "Nine differences from 1885
edition(s)" beside B3). `annotated_1885` applies the annotator's corrections where the
annotation is a clean alternative reading of that entry.
"""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
# annotations that are corrections of the typed entry to the 1885 reading (by typescript index)
CORRECTIONS = {"b1": {259: 324, 262: 64, 461: 868}, "b3": {91: 154, 400: 1, 528: 134, 553: 28}}
out = {"source": "NSA FOIA doc656779 typescript, pp.33-35 (B1) and pp.37-39 (B3); blind transcription by an agent that never saw the other witnesses. B3 typescript omits one typed line (12 numbers).", }
for c in ("b1", "b3"):
    raw = json.loads((ROOT / f"data/sources/nsa_typescript_{c}.raw.json").read_text())
    typed = [e["typed"] for e in raw["entries"]]
    out[c] = typed
    ann = list(typed)
    for i, v in CORRECTIONS[c].items():
        ann[i] = v
    out[c + "_annotated_1885"] = ann
    out[c + "_uncertain_indices"] = [i for i, e in enumerate(raw["entries"]) if e.get("uncertain")]
out["b2"] = []
(ROOT / "data/sources/nsa_typescript.json").write_text(json.dumps(out))
print({k: len(v) for k, v in out.items() if isinstance(v, list)})
