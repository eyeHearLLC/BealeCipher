"""Tiles a folder of stills into sheets: tile.py <folder name under stills> [per row] [rows] [first] [last]."""
import sys
from pathlib import Path

from PIL import Image

d = Path(__file__).resolve().parents[2] / "data/derived/video/stills" / sys.argv[1]
nx, ny = (int(x) for x in (sys.argv[2:4] or (5, 5)))
lo, hi = (float(x) for x in (sys.argv[4:6] or (0, 1e9)))
pics = [p for p in sorted(d.glob("t*.png")) if lo <= float(p.stem[1:]) <= hi]
w = 2500 // nx
h = w * 9 // 16
for k in range(0, len(pics), nx * ny):
    s = Image.new("RGB", (nx * w, -(-min(nx * ny, len(pics) - k) // nx) * h), (50, 50, 50))
    for i, p in enumerate(pics[k:k + nx * ny]):
        s.paste(Image.open(p).convert("RGB").resize((w - 4, h - 4), Image.LANCZOS), (i % nx * w + 2, i // nx * h + 2))
    out = d / f"big_{k // (nx * ny) + 1}.jpg"
    s.save(out, quality=88)
    print(out.name, pics[k].stem, "to", pics[min(k + nx * ny, len(pics)) - 1].stem)
