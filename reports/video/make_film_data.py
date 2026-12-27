"""What the filmed cuts need beyond data.js -> data/derived/video/film_data.js.

    .venv/bin/python reports/video/make_film_data.py

The country around Montvale comes from the page's dig map: USGS 3DEP elevation (public domain) and the streams, roads and
rail of reports/artifact/digmap_layers.json (OpenStreetMap, ODbL). The small demonstrations are worked out here and
checked, so that the script's figures cannot drift from the ciphers.
"""
import base64
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
L0, B0, MX, MY, K, X0, Y0 = -79.72833, 37.38833, 54.97, 69.0, 45, -6.0, 6.0   # as in beale/digmap_build.py
W, S, E, N = -79.87, 37.25, -79.45, 37.52

z = np.array(Image.open(ROOT / "data/raw/digmap/elev_3dep.tif"), dtype=np.float64)
rows, cols = z.shape
nx, ny = 561, 421
mx, my = np.linspace(-7, 11, nx), np.linspace(8, -8, ny)      # miles from Montvale, north at the top
C = ((L0 + mx / MX) - W) / (E - W) * cols - 0.5
R = (N - (B0 + my / MY)) / (N - S) * rows - 0.5
C, R = np.meshgrid(np.clip(C, 0, cols - 1.001), np.clip(R, 0, rows - 1.001))
c, r = C.astype(int), R.astype(int)
f, g = C - c, R - r
h = z[r, c] * (1 - f) * (1 - g) + z[r, c + 1] * f * (1 - g) + z[r + 1, c] * (1 - f) * g + z[r + 1, c + 1] * f * g
lo, hi = float(h.min()), float(h.max())
print(f"elevation {lo:.0f} to {hi:.0f} m on a {nx} x {ny} grid")
dig = json.loads((ROOT / "reports/artifact/digmap_layers.json").read_text())
lines = {k: [[[round(float(a) / K + X0, 3), round(Y0 - float(b) / K, 3)] for a, b in re.findall(r"([-\d.]+),([-\d.]+)", seg)]
             for seg in dig["paths"][k].split("M") if seg] for k in ("river", "creek", "major", "rail")}

page = json.loads((ROOT / "reports/artifact/beale_data.json").read_text())
B1, B2, B3, LET = page["B1"], page["B2"], page["B3"], page["letters"]
dec = "".join(LET[n - 1] if n <= len(LET) else "." for n in B1)
runs = {s: dec.index(s) + 1 for s in ("abcdefghiijklmmno", "aaabbcdeffi", "abbbccccdde")}
print("alphabet runs in Cipher 1 start at numbers", runs)
same = {k: sum(a % 10 == b % 10 for a, b in zip(q, q[1:])) for k, q in (("B2", B2), ("B3", B3))}
print("neighbors ending in the same digit", same)
assert same == {"B2": 58, "B3": 28}
msg = "THETREASUREWASINTHECAVEWITHTHESWEETPOTATOES"
first = next(i for i, n in enumerate(B3) if n in B3[:i])
assert first == len(msg) == 43
lock = dict(zip(B3[:43], msg))
forced = "".join(lock.get(n, ".") for n in B3)
print("Cipher 3's first repeat is its number", first + 1, "; the message then fixes", sum(ch != "." for ch in forced), "of", len(B3))
print("20 digits without a double:", round(0.9 ** 19, 4), "; gold in troy ounces:", round(2921 * 14.5833))
sys.path.insert(0, str(ROOT))
from beale import m7_quick as M7  # noqa: E402

# the 20,000 simulated lists of the full description (the same draws as M7.length), as a histogram of their lengths
rng = np.random.default_rng(0)
g, s, p, k = (np.array([len(x) for x in q]) for q in (M7.GIVEN, M7.SUR, M7.PLACES, M7.KIN))
pick = lambda a, n: a[rng.integers(0, len(a), n)]  # noqa: E731
tot = (pick(g, 600000) + pick(s, 600000) + pick(g, 600000) + pick(s, 600000) + pick(k, 600000) + pick(p, 600000) + 2).reshape(20000, 30).sum(1)
assert round(tot.mean()) == 1231 and tot.min() > 618, (tot.mean(), tot.min())
hist = [np.bincount((tot - 600) // 20, minlength=45).tolist(), 600, 20]
print("20,000 lists: mean", round(tot.mean()), "letters, from", tot.min(), "to", tot.max())
out = {"terr": {"nx": nx, "ny": ny, "x": [-7, 11], "y": [8, -8], "lo": lo, "hi": hi, "miles_per_m": 1 / 1609.344,
                "h": base64.b64encode(((h - lo) / (hi - lo) * 65535).astype("<u2").tobytes()).decode(), "lines": lines, "places": dig["places"]},
       "dec1": dec, "runs": runs, "forced": forced, "same": same, "lists": hist}
dst = ROOT / "data/derived/video/film_data.js"
dst.write_text("Object.assign(window.DATA," + json.dumps(out, separators=(",", ":")) + ");\n")
print("wrote", dst.relative_to(ROOT), dst.stat().st_size, "bytes")
