"""The period pictures (S91), made ready for the set: the scan's edges trimmed off, two turned upright, sized down. Nothing else is changed.
Run: .venv/bin/python -I reports/video/make_prints.py   -> data/derived/video/photos/<name>.jpg   (from data/raw/period_photos/)"""
import os
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."); OUT = f"{R}/data/derived/video/photos"; os.makedirs(OUT, exist_ok=True)
# name: (file, box to keep in the scan's pixels, quarter turns to the left, longest side)
P = {
    "friedman_steps": ("P01", (95, 130, 1860, 2490), 0, 1700), "friedman_desk": ("P02", (34, 20, 1004, 720), 0, 1024),
    "peaks": ("P03", (330, 300, 2580, 1950), 0, 2200), "peakview": ("P04", (314, 290, 2675, 1950), 0, 2200),
    "mainstreet": ("P05", (312, 682, 1755, 2664), 1, 1980), "whiterock": ("P07", (170, 616, 1752, 2612), 1, 1990),
    "canal": ("P08", (50, 26, 1484, 1194), 0, 1434), "bedford": ("P09", (40, 40, 2262, 1556), 0, 2200),
    "map1864": ("P10", (0, 1800, 2200, 3450), 0, 2200), "santafe1846": ("P14", (10, 34, 1690, 850), 0, 1680),
    "santafe1873b": ("P15", (75, 150, 2925, 2340), 0, 1900), "santafe1873a": ("P16", (75, 210, 2925, 2330), 0, 1900),
    "bust": ("P17", (0, 60, 1894, 3100), 0, 2200), "sun": ("P22", (165, 420, 2200, 2500), 0, 1800),
    "corning": ("P23", (70, 70, 2330, 1700), 0, 2200), "univac": ("P25", (60, 130, 3600, 3160), 0, 2000),
}
for name, (f, box, turn, side) in P.items():
    im = Image.open(f"{R}/data/raw/period_photos/{f}.jpg").convert("RGB").crop(box)
    if turn: im = im.transpose(Image.Transpose.ROTATE_90)
    im.thumbnail((side, side), Image.LANCZOS); im.save(f"{OUT}/{name}.jpg", quality=93, subsampling=0); print(name, im.size)
