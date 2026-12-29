"""Two accessibility checks on a finished film: flashing, and pictures against the spoken descriptions.

    python3 reports/video/access_check.py short beale_short.mp4 <folder for the sheets>
    python3 reports/video/access_check.py long beale_long.mp4 <folder for the sheets>

Flashing (WCAG 2.3.1): no part of the picture may flash more than three times in a second. The film is read at 24 frames a second and
48 x 27 pixels. For every block of 8 x 5 of these (about a quarter of a 10-degree field) it follows the mean relative luminance and
counts changes of 0.1 or more whose darker side is under 0.8; two changes make a flash. The same for saturated red. This is a careful
stand-in for a certified tool such as PEAT, not one. Fast camera moves can be counted too: look at each time it prints.

Sheets: three frames from each description's stretch of film over its words, to compare by eye. Needs numpy and ffmpeg, and Pillow for the sheets.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

FPS, W, H = 24, 48, 27
cues = json.loads((Path(__file__).resolve().parents[1] / "artifact/descriptions.json").read_text())


def blocks(x):
    """Mean of every 8 x 5 block of one frame."""
    c = np.pad(x.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return (c[5:, 8:] - c[:-5, 8:] - c[5:, :-8] + c[:-5, :-8]) / 40


class Turns:
    def __init__(self, step, dark):
        self.step, self.dark, self.e, self.last = step, dark, None, []

    def add(self, x):
        """One frame; returns the most changes any block has made in the last second."""
        if self.e is None:
            self.e, self.d = x.copy(), np.zeros_like(x)
        up, dim = x - self.e, np.minimum(x, self.e) < self.dark
        turn = dim & (((self.d >= 0) & (up <= -self.step)) | ((self.d <= 0) & (up >= self.step)))
        self.e = np.where(turn | ((self.d > 0) & (x > self.e)) | ((self.d < 0) & (x < self.e)), x, self.e)
        self.d = np.where(turn, np.sign(up), self.d)
        self.last = self.last[-(FPS - 1):] + [turn]
        return int(np.sum(self.last, 0).max())


def flashing(film):
    v = np.arange(256) / 255
    lin = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", film, "-an", "-vf", f"fps={FPS},scale={W}:{H}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    lum, red, n, spans, most = Turns(.1, .8), Turns(20, 1e9), 0, {"light": [], "red": []}, {"light": 0, "red": 0}
    while len(raw := p.stdout.read(W * H * 3)) == W * H * 3:
        a = lin[np.frombuffer(raw, np.uint8).reshape(H, W, 3)]
        r = np.maximum(a[..., 0] - a[..., 1] - a[..., 2], 0) * 320 * (a[..., 0] / (a.sum(2) + 1e-6) >= .8)
        for k, c in (("light", lum.add(blocks(a @ [.2126, .7152, .0722]))), ("red", red.add(blocks(r)))):
            most[k] = max(most[k], c)
            if c >= 7:  # more than three flashes
                t, s = n / FPS, spans[k]
                if s and t - s[-1][1] < .6:
                    s[-1][1] = t
                else:
                    s.append([max(0, t - 1), t])
        n += 1
    assert p.wait() == 0 and n, "ffmpeg could not read the film"
    print(f"{film}: {n / FPS:.1f} s")
    for k in spans:
        print(f"  {k}: at most {most[k] / 2:g} flashes in a second" + "".join(f"\n    over three: {a:.1f} to {b:.1f} s" for a, b in spans[k]))


def sheets(name, film, out):
    from PIL import Image, ImageDraw, ImageFont
    import io, textwrap
    out.mkdir(parents=True, exist_ok=True)
    c, end = cues[name]["cues"], cues[name]["length"]
    font = ImageFont.load_default(size=17)
    for s in range(0, len(c), 10):
        sheet = Image.new("RGB", (1460, 10 * 290), "white")
        d = ImageDraw.Draw(sheet)
        for row, i in enumerate(range(s, min(s + 10, len(c)))):
            t, text = c[i]
            b = c[i + 1][0] if i + 1 < len(c) else end
            for k, f in enumerate((.1, .5, .9)):
                png = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t + (b - t) * f:.2f}", "-i", film, "-frames:v", "1", "-vf", "scale=480:270", "-f", "image2", "-c:v", "png", "-"], capture_output=True).stdout
                sheet.paste(Image.open(io.BytesIO(png)), (k * 485, row * 290))
            d.rectangle((0, row * 290, 8 + 9 * 160, row * 290 + 42), fill="white")
            d.multiline_text((4, row * 290 + 1), "\n".join(textwrap.wrap(f"{i} ({t:.0f} s) {text}", 165)[:2]), fill="black", font=font)
        sheet.save(out / f"{name}_{s // 10:02d}.jpg", quality=80)


flashing(sys.argv[2])
if len(sys.argv) > 3:
    sheets(sys.argv[1], sys.argv[2], Path(sys.argv[3]))
