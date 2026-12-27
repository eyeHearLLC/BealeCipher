"""The color of a finished film, shot by shot, and a sheet of all its shots to look at.

    CUT=long .venv/bin/python -I reports/video/color.py [film.mp4 or a folder of stills from color.sh]

Needs data/derived/video/<cut>/shots.txt (CUT=long node reports/video/render.mjs shots). Three moments of every shot of a film are
read at 320 x 180, or the one still. Written: color.tsv and color.jpg in data/derived/video/<cut>/, or <folder>.tsv and .jpg. Lab values are CIELAB, D65; a: green to red, b: blue to yellow.
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw

CUT = os.environ.get("CUT", "long"); D = f"data/derived/video/{CUT}"; FILM = sys.argv[1] if len(sys.argv) > 1 else f"reports/video/beale_{CUT}.mp4"
W, H = 320, 180; DIR = FILM.rstrip("/") if os.path.isdir(FILM) else None; OUT = DIR or f"{D}/color"
shots = [(s, int(i), float(a), float(b), p) for s, i, a, b, p in (l.split() for l in open(f"{D}/shots.txt") if l.strip())]
if DIR: shots = [q for q in shots if os.path.exists(f"{DIR}/t{q[2] + (q[3] - q[2]) * .55:06.1f}.png")]


def frame(t):
    if DIR: return np.asarray(Image.open(f"{DIR}/t{t:06.1f}.png").convert("RGB").resize((W, H), Image.LANCZOS))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", FILM, "-frames:v", "1", "-vf", f"scale={W}:{H}:in_color_matrix=bt709", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3) if len(raw) == W * H * 3 else np.zeros((H, W, 3), np.uint8)


def lab(im):
    c = im.reshape(-1, 3) / 255.0; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    x = c @ np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]).T / np.array([.95047, 1, 1.08883])
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def measure(s):
    n, i, a, b, place = s; ims = [frame(a + (b - a) * k) for k in ((.55,) if DIR else (.3, .55, .8))]; q = np.concatenate([lab(m) for m in ims]); L = q[:, 0]
    p = np.percentile(L, [1, 10, 50, 90, 99]); lo, hi = L <= max(p[1], 3), L >= p[3]; ch = np.hypot(q[:, 1], q[:, 2])
    clip = float((np.concatenate([m.reshape(-1, 3) for m in ims]).max(1) >= 254).mean() * 100)
    return dict(scene=n, shot=i, start=a, place=place, L=L.mean(), L01=p[0], L10=p[1], L50=p[2], L90=p[3], L99=p[4], a=q[:, 1].mean(), b=q[:, 2].mean(), chroma=ch.mean(), c99=np.percentile(ch, 99), sh_a=q[lo, 1].mean(), sh_b=q[lo, 2].mean(), hi_a=q[hi, 1].mean(), hi_b=q[hi, 2].mean(), clip=clip), ims[len(ims) // 2]


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex: R = list(ex.map(measure, shots))
    rows = [r for r, _ in R]; keys = list(rows[0])
    with open(f"{OUT}.tsv", "w") as f:
        print(*keys, sep="\t", file=f)
        for r in rows: print(*(f"{r[k]:.2f}" if isinstance(r[k], (float, np.floating)) else r[k] for k in keys), sep="\t", file=f)
    cols, w, h = 12, 200, 126; sheet = Image.new("RGB", (cols * w, -(-len(R) // cols) * h), (60, 60, 60)); d = ImageDraw.Draw(sheet)
    for k, (r, im) in enumerate(R):
        x, y = k % cols * w, k // cols * h; sheet.paste(Image.fromarray(im).resize((w - 2, 112)), (x, y)); d.text((x + 2, y + 113), f"{r['scene']} {r['shot']}  {r['start']:.0f}s", fill=(230, 230, 230))
    sheet.save(f"{OUT}.jpg", quality=88)
    for k in keys[4:]:
        v = np.array([r[k] for r in rows]); print(f"{k:7s} median {np.median(v):7.2f}   10-90% {np.percentile(v, 10):7.2f} to {np.percentile(v, 90):7.2f}   range {v.min():7.2f} to {v.max():7.2f}")
