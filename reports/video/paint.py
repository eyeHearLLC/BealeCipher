"""Turns a photograph of the set into an oil painting: strokes that follow the forms, a canvas weave, old varnish and fine cracks.
Run: python paint.py <folder with p00.png .. p31.png> <out.jpg>   (eight overlapping pictures, two across and four down)"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

d, out = Path(sys.argv[1]), sys.argv[2]
W, H, CW, CH = 2700, 3452, 1350, 863
im = Image.new("RGB", (W, H))
for r in range(4):
    for c in range(2):
        t = Image.open(d / f"p{r}{c}.png").convert("RGB")
        x0, y0 = (t.width - CW) // 2, (t.height - CH) // 2
        im.paste(t.crop((x0, y0, x0 + CW, y0 + CH)), (c * CW, r * CH))


def strokes(a, R, q=8, sectors=8):
    """Each point takes the color of the smoothest wedge around it (generalized Kuwahara filter)."""
    h, w = a.shape[:2]
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
    rad, ang = np.hypot(xx, yy), np.arctan2(yy, xx)
    P = (h + 2 * R, w + 2 * R)
    A = np.pad(a, ((R, R), (R, R), (0, 0)), mode="edge")
    F1, F2 = [np.fft.rfft2(A[..., k]) for k in range(3)], np.fft.rfft2((A ** 2).sum(2))
    num, den = np.zeros_like(a), np.zeros((h, w))
    for s in range(sectors):
        g = np.exp(-rad ** 2 / (2 * (R / 2) ** 2)) * np.exp(-((ang - 2 * np.pi * s / sectors + np.pi) % (2 * np.pi) - np.pi) ** 2 / (2 * .32 ** 2)) * (rad <= R)
        g /= g.sum()
        K = np.zeros(P)
        K[:2 * R + 1, :2 * R + 1] = g[::-1, ::-1]
        FK = np.fft.rfft2(np.roll(K, (-R, -R), (0, 1)))
        m = [np.fft.irfft2(f * FK, P)[R:-R, R:-R] for f in F1]
        v = np.maximum(np.fft.irfft2(F2 * FK, P)[R:-R, R:-R] - sum(x * x for x in m), 0)
        k = 1 / (1 + (np.sqrt(v) * 255 / 3) ** (q / 2))
        den += k
        for i in range(3):
            num[..., i] += m[i] * k
    return num / den[..., None]


rng = np.random.default_rng(1822)
a = fine = np.asarray(im.filter(ImageFilter.GaussianBlur(2)), float) / 255
a = strokes(a + rng.normal(0, .03, a.shape[:2])[..., None], 16)
a = .55 * strokes(a + .05 * np.asarray(Image.fromarray((rng.random((H // 9, W // 26)) * 255).astype("u1")).resize((W, H), Image.BICUBIC), float)[..., None] / 255 - .025, 9) + .45 * a
# the face and the hand are painted with a small brush
y, x = np.mgrid[0:H, 0:W]
small = np.zeros((H, W))
for cx, cy, r in ((1350, 900, 330), (1500, 2440, 250)):
    small = np.maximum(small, np.clip(1.6 - np.hypot(x - cx, y - cy) / r, 0, 1))
a = a * (1 - small[..., None]) + strokes(fine, 5) * small[..., None]
dial = np.clip(3 - np.hypot(x - 1612, y - 2437) / 42, 0, 1)[..., None]          # the watch, with one hair
a = a * (1 - dial) + fine * dial
# varnish, weave, light catching the ridges of the paint
L = a.mean(2)
gy, gx = np.gradient(np.asarray(Image.fromarray((np.clip(L, 0, 1) * 255).astype("u1")).filter(ImageFilter.GaussianBlur(1.2)), float) / 255)
a = a + np.clip((-gx - gy) * 1.6, -.05, .06)[..., None]
a *= (1 + .020 * np.sin(x * 2 * np.pi / 7) * np.sin(y * 2 * np.pi / 7))[..., None]
a *= np.array([1.03, .97, .80]) * (1 - .34 * (((x / W - .48) / .75) ** 2 + ((y / H - .40) / .85) ** 2))[..., None]
cr = np.zeros((H, W))
for _ in range(330):
    px, py, an = rng.random() * W, rng.random() * H, rng.random() * 6.28
    for _ in range(int(rng.integers(20, 120))):
        an += rng.normal(0, .35)
        px, py = px + np.cos(an) * 3, py + np.sin(an) * 3
        if 1 <= px < W - 2 and 1 <= py < H - 2:
            cr[int(py):int(py) + 2, int(px):int(px) + 2] = 1
cr = np.asarray(Image.fromarray((cr * 255).astype("u1")).filter(ImageFilter.GaussianBlur(.8)), float) / 255
a *= (1 - .30 * cr)[..., None]
Image.fromarray((np.clip(a, 0, 1) * 255).astype("u1")).save(out, quality=86)
print(out, Path(out).stat().st_size)
