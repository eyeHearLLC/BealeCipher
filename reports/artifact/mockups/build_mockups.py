"""Build the style-mockup page: insert the three ciphers' numbers into mockups_template.html.

    .venv/bin/python reports/artifact/mockups/build_mockups.py  -> reports/artifact/mockups/beale_mockups.html
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
data = json.loads((HERE.parent / "beale_data.json").read_text())
tpl = (HERE / "mockups_template.html").read_text()
nums = {k: data[k] for k in ("B1", "B2", "B3")}
out = tpl.replace("/*NUMS*/null", json.dumps(nums, separators=(",", ":")), 1)
(HERE / "beale_mockups.html").write_text(out)
print(f"built {len(out):,} bytes")
