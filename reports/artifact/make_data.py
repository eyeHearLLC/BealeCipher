"""Build reports/artifact/beale_data.json (the page's cipher numbers and Beale's Declaration numbering)
from data/ciphers.json and data/derived/doi_beale.json, so the page always matches the project's data.

    python3 reports/artifact/make_data.py && python3 reports/artifact/build.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
c = json.loads((ROOT / "data/ciphers.json").read_text())
doi = json.loads((ROOT / "data/derived/doi_beale.json").read_text())
words = sorted(doi["words"], key=lambda w: w["n"])
assert [w["n"] for w in words] == list(range(1, len(words) + 1))
out = {"B1": c["b1"], "B2": c["b2"]["emended"], "B3": c["b3"],
       "letters": "".join(w["letter"] for w in words),
       "words": [re.sub(r"^[^\w]+|[^\w]+$", "", w["word"]) for w in words]}
dst = Path(__file__).with_name("beale_data.json")
dst.write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
print("wrote", dst, {k: len(v) for k, v in out.items()})
