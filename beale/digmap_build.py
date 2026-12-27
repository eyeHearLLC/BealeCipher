"""Basemap for the page's dig map: shaded relief, streams, roads and rail around Montvale (Buford's).

Inputs (data/raw/digmap/, see MANIFEST.tsv): USGS 3DEP elevation (elev_3dep.tif, public domain)
and OpenStreetMap ways (osm_ways.json, ODbL). Output: reports/artifact/digmap_layers.json, which
build.py puts into the page at /*DIGMAP*/null.

Frame: miles from Montvale (37.38833 N, 79.72833 W), x -6..10 east, y -5.5..6 north,
drawn at 45 px a mile (720 x 518 SVG units). Run: .venv/bin/python -m beale.digmap_build
"""
import base64
import io
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw/digmap"
OUT = ROOT / "reports/artifact/digmap_layers.json"

L0, B0 = -79.72833, 37.38833          # Montvale, once Buford's
MX, MY = 54.97, 69.0                  # miles per degree of longitude (at 37.39 N) and latitude
K, W, H = 45, 720, 518                # px a mile, SVG size
X0, Y0 = -6.0, 6.0                    # frame's top-left corner in miles
BBOX = (-79.87, 37.25, -79.45, 37.52) # elevation request box (W, S, E, N)


def to_px(lon, lat):
    return ((lon - L0) * MX - X0) * K, (Y0 - (lat - B0) * MY) * K


def relief(scale=2):
    """Hypsometric tint times hillshade, resampled to the frame, as a WebP data URI."""
    z = np.array(Image.open(RAW / "elev_3dep.tif"), dtype=np.float64)
    rows, cols = z.shape
    w, s, e, n = BBOX
    dx = (e - w) / cols * 111320 * math.cos(math.radians(37.39))
    dy = (n - s) / rows * 110950
    gy, gx = np.gradient(z, dy, dx)
    slope = np.arctan(1.6 * np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)          # gy is southward (rows increase south)
    az, alt = math.radians(315), math.radians(45)
    shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    shade = np.clip(shade, 0, 1)
    # output grid: pixel centers of the frame at `scale` px per SVG unit
    ow, oh = W * scale, H * scale
    px = (np.arange(ow) + 0.5) / scale
    py = (np.arange(oh) + 0.5) / scale
    lon = L0 + (px / K + X0) / MX
    lat = B0 + (Y0 - py / K) / MY
    ci = (lon - w) / (e - w) * cols - 0.5
    ri = (n - lat) / (n - s) * rows - 0.5
    C, R = np.meshgrid(ci, ri)

    def bilinear(a):
        c0 = np.clip(np.floor(C).astype(int), 0, cols - 2); r0 = np.clip(np.floor(R).astype(int), 0, rows - 2)
        fc = np.clip(C - c0, 0, 1); fr = np.clip(R - r0, 0, 1)
        return (a[r0, c0] * (1 - fc) * (1 - fr) + a[r0, c0 + 1] * fc * (1 - fr)
                + a[r0 + 1, c0] * (1 - fc) * fr + a[r0 + 1, c0 + 1] * fc * fr)

    zz, ss = bilinear(z), bilinear(shade)
    # tint: low valleys pale sage, ridges warm tan (meters)
    stops = [(200, (222, 228, 205)), (350, (232, 230, 204)), (550, (233, 222, 190)),
             (800, (222, 204, 170)), (1300, (205, 184, 150))]
    tint = np.zeros(zz.shape + (3,))
    for ch in range(3):
        tint[..., ch] = np.interp(zz, [p for p, _ in stops], [c[ch] for _, c in stops])
    light = 0.55 + 0.6 * ss               # hillshade multiplier, about 0.55 to 1.15
    rgb = np.clip(tint * light[..., None], 0, 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(rgb, "RGB").save(buf, "WEBP", quality=72, method=6)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode(), int(zz.min()), int(zz.max())


def simplify(pts, tol):
    """Douglas-Peucker on a list of (x, y)."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        L = math.hypot(x2 - x1, y2 - y1) or 1e-9
        best, bi = 0, None
        for i in range(a + 1, b):
            x, y = pts[i]
            d = abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / L
            if d > best:
                best, bi = d, i
        if bi is not None and best > tol:
            keep[bi] = True; stack += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]


def inside(p, m=20):
    return -m <= p[0] <= W + m and -m <= p[1] <= H + m


def path_d(lines, tol):
    out = []
    for pts in lines:
        # split at long runs outside the frame
        seg = []
        for p in pts:
            if inside(p):
                seg.append(p)
            elif seg:
                seg.append(p); out.append(seg); seg = []
        if seg:
            out.append(seg)
    d = []
    for seg in out:
        seg = simplify(seg, tol)
        if len(seg) < 2:
            continue
        d.append("M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in seg))
    return "".join(d)


def main():
    img, zmin, zmax = relief()
    ways = json.load(open(RAW / "osm_ways.json"))["elements"]
    layers = {"river": [], "creek": [], "stream": [], "major": [], "minor": [], "parkway": [], "rail": []}
    named = {}
    for e in ways:
        t = e["tags"]
        pts = [to_px(g["lon"], g["lat"]) for g in e["geometry"]]
        if not any(inside(p, 0) for p in pts):
            continue
        nm = t.get("name", "")
        if "waterway" in t:
            if t["waterway"] == "river":
                layers["river"].append(pts)
            elif nm:
                layers["creek"].append(pts)
            else:
                layers["stream"].append(pts)
            if nm:
                named.setdefault(nm, []).extend(pts)
        elif "railway" in t:
            layers["rail"].append(pts)
        else:
            hw = t["highway"].replace("_link", "")
            if nm == "Blue Ridge Parkway":
                layers["parkway"].append(pts)
            elif hw in ("motorway", "trunk", "primary"):
                layers["major"].append(pts)
            else:
                layers["minor"].append(pts)
    tol = {"stream": 1.2, "creek": 0.8, "river": 0.6}
    d = {k: path_d(v, tol.get(k, 0.7)) for k, v in layers.items()}

    # Places on Goose Creek, in miles from Montvale. "Up Goose Creek" from Montvale: the accounts
    # name no fork; the North Fork is the branch that runs north, as Thayer's "north on Goose Creek" says.
    def mi(p):
        return p[0] / K + X0, Y0 - p[1] / K
    north = [mi(p) for p in named["North Fork Goose Creek"]]
    south = [mi(p) for p in named["South Fork Goose Creek"]]

    def at_radius(pts, r):
        return min(pts, key=lambda q: abs(math.hypot(*q) - r) + (0 if q[1] > 0 else 99))
    places = {
        "harts": at_radius(north, 4.0),
        "thayer": at_radius(north, 4.5),
        "fisher": min(south, key=lambda q: math.hypot(*q)),
    }
    places = {k: [round(v[0], 3), round(v[1], 3)] for k, v in places.items()}
    # where to write the creek labels: a point on each named creek inside the frame
    lab = {}
    for nm in ("North Fork Goose Creek", "South Fork Goose Creek", "Goose Creek"):
        pts = [mi(p) for p in named[nm] if inside(p, -40)]
        pts.sort(key=lambda q: q[1])
        lab[nm] = [round(c, 3) for c in pts[len(pts) // 2]]
    res = {"img": img, "w": W, "h": H, "paths": d, "places": places, "labels": lab,
           "elev_m": [zmin, zmax],
           "credit": "Relief: USGS 3DEP. Streams, roads, rail: © OpenStreetMap contributors (ODbL)."}
    OUT.write_text(json.dumps(res, separators=(",", ":")))
    print(f"wrote {OUT.relative_to(ROOT)}: {OUT.stat().st_size:,} bytes; image {len(img):,} chars; "
          + ", ".join(f"{k} {len(v):,}" for k, v in d.items()))
    print("places (mi from Montvale):", places, "labels:", lab, "elev m:", zmin, zmax)


if __name__ == "__main__":
    main()
