"""Music and sound effects for the filmed cuts, made from nothing but numpy, and the mix with the narration.

    CUT=short .venv/bin/python reports/video/score.py            -> data/derived/video/<cut>/mix.wav (48 kHz stereo)
    CUT=short MUSIC=0 ... leaves the music out; FX=0 leaves the effects out.
    CUT=long PART=2/6 ... renders only every sixth cue, to stems_2.npz; MIX=6 then adds six such parts up and mixes. film.sh does this.

Nothing here is a recording, so there is nothing to license. The score is in A minor for a reason: its theme is the scale
A B C D E F G, the alphabet as notes, and each letter of the run is plucked on a soft harp, on its own note, as it is read out.
The cues are in cues_<cut>.py and are timed from the narration, like the pictures.
"""
import importlib.util
import json
import os
import subprocess
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CUT = os.environ["CUT"]
WORK = ROOT / "data/derived/video" / CUT
SR = 48000
TAU = 2 * np.pi
T = json.loads((WORK / "timeline.json").read_text())
N = int(T["duration"] * SR) + SR
rng = np.random.default_rng(1885)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731


# ---- small tools ---------------------------------------------------------------------------------------------------
def tt(d):
    return np.arange(int(d * SR)) / SR


def adsr(n, a, r, curve=1.0):
    e = np.ones(n)
    k, m = min(n, max(1, int(a * SR))), min(n, max(1, int(r * SR)))
    e[:k] *= np.linspace(0, 1, k) ** curve
    e[-m:] *= np.linspace(1, 0, m) ** 1.5
    return e


def band(x, lo=0.0, hi=1e9, soft=0.35):
    """Band-pass in the frequency domain with soft shoulders (octaves)."""
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    g = 1 / (1 + (lo / f) ** (2 / soft)) if lo else np.ones_like(f)
    if hi < SR / 2:
        g = g / (1 + (f / hi) ** (2 / soft))
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def noise(d, lo=0.0, hi=1e9):
    x = band(rng.standard_normal(int(d * SR)), lo, hi)
    return x / (np.abs(x).max() + 1e-9)


def glide(f):
    return np.sin(TAU * np.cumsum(f) / SR)


def unit(x):
    return x / (np.abs(x).max() + 1e-9)


def stereo(x, pan=0.0, width=0.0):
    a = (pan + 1) * np.pi / 4
    out = np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.2
    if width:
        k = int(width * SR / 1000)
        out[k:, 1] = out[:-k, 1] if k else out[:, 1]
    return out


# ---- instruments ---------------------------------------------------------------------------------------------------
def piano(m, d=3.2, v=0.6):
    """A felted upright: a few slightly stretched partials that die at their own speeds, and the knock of the hammer."""
    t, f, x = tt(d), hz(m), 0
    for h in range(1, 9):
        fh = f * h * np.sqrt(1 + 0.00035 * h * h)
        if fh > 9000:
            break
        x = x + (0.9 ** h / h ** (1.9 - 0.6 * v)) * np.exp(-t * (0.55 + 0.32 * h) * (f / 220) ** 0.35) * (np.sin(TAU * fh * t) + 0.5 * np.sin(TAU * fh * 1.0012 * t + 1))
    x = x * (1 - np.exp(-t * 260))
    k = int(0.05 * SR)
    x[:k] += 0.10 * v * noise(0.05, 150, 900)[:k] * np.exp(-tt(0.05) * 70)
    return x * v * adsr(len(x), 0.002, 0.25) * 0.5


def pad(m, d, bright=0.4, a=2.0, r=2.5):
    t, f = tt(d + r), hz(m)
    out = np.zeros((len(t), 2))
    for ch in (0, 1):
        for det in (-0.0021, 0.0017):
            p0 = rng.uniform(0, TAU)
            for h in range(1, 8):
                if f * h > 5000:
                    break
                lfo = 0.6 + 0.4 * np.sin(TAU * (0.05 + 0.021 * h) * t + rng.uniform(0, TAU))
                out[:, ch] += lfo * bright ** (h - 1) / h * np.sin(TAU * f * h * (1 + det * (1 if ch else -1)) * t + p0 * h)
    return out * adsr(len(t), a, r)[:, None] * 0.16


def bass(m, d=0.42, v=0.7):
    t, f = tt(d), hz(m)
    x = np.sin(TAU * f * t) + 0.45 * np.sin(TAU * 2 * f * t) * np.exp(-t * 9) + 0.2 * np.sin(TAU * 3 * f * t) * np.exp(-t * 16)
    return x * np.exp(-t * 5.5) * adsr(len(t), 0.006, 0.05) * v * 0.5


def bell(m, d=3.0, v=0.4):
    t, f = tt(d), hz(m)
    return sum(a * np.sin(TAU * f * r * t) * np.exp(-t * k) for r, a, k in ((1, 1, 1.3), (2.0, .5, 2.0), (2.76, .35, 3.1), (5.4, .16, 6))) * v * 0.4 * adsr(len(t), 0.002, 0.3)


def harp(m, d=3.0, v=0.5):
    """A gut string plucked with the pad of a finger: round, mostly its own pitch, no click at the front."""
    t, f, x = tt(d), hz(m), 0
    for h in range(1, 7):
        if f * h > 3600:
            break
        x = x + np.sin(np.pi * h * 0.42) / h ** (2.3 - 0.5 * v) * np.exp(-t * (0.75 + 0.62 * h) * (f / 220) ** 0.45) * np.sin(TAU * f * h * np.sqrt(1 + 0.00012 * h * h) * t)
    k = int(0.014 * SR)
    x[:k] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(k) / k)
    return x * v * adsr(len(x), 0.001, 0.4) * 0.62


CHORDS = {
    "Am": (45, [57, 60, 64, 71]), "F": (41, [57, 60, 65, 72]), "C": (48, [55, 60, 64, 71]), "G": (43, [55, 59, 62, 69]),
    "Dm": (38, [57, 62, 65, 72]), "E": (40, [56, 59, 64, 71]), "Em": (40, [55, 59, 64, 71]), "Bdim": (47, [53, 59, 62, 69]), "Fm": (41, [56, 60, 65, 72]),
}
THEME = [57, 59, 60, 62, 64, 65, 67]  # A B C D E F G


class Mix:
    def __init__(self):
        self.music, self.fx, self.wet = (np.zeros((N, 2), np.float32) for _ in range(3))

    def add(self, bus, x, t, g=1.0, pan=0.0, wet=0.0):
        if x.ndim == 1:
            x = stereo(x, pan)
        i = int(t * SR)
        if i < 0:
            x, i = x[-i:], 0
        k = min(len(x), N - i)
        if k <= 0:
            return
        bus[i:i + k] += (x[:k] * g).astype(np.float32)
        if wet:
            self.wet[i:i + k] += (x[:k] * g * wet).astype(np.float32)


M = Mix()


# ---- music by mood -------------------------------------------------------------------------------------------------
MOODS = {
    #          chords                                     seconds a chord, pad brightness, layers
    "dread": (["Am", "Am", "F", "Am", "Dm", "Am"], 7.0, 0.30, {"drone", "drops"}),
    "quest": (["Am", "F", "C", "G", "Am", "Dm", "F", "E"], 4.8, 0.36, {"pulse", "arp"}),
    "wonder": (["F", "C", "G", "Am"], 5.6, 0.50, {"arp", "bells"}),
    "warm": (["F", "C", "Dm", "Am", "F", "C", "G", "G"], 5.2, 0.34, {"keys"}),
    "tension": (["Am", "Fm", "Am", "Bdim"], 5.2, 0.42, {"drone", "pulse", "tick"}),
    "dark": (["Am", "Fm", "Dm", "E"], 6.4, 0.34, {"drone", "keys"}),
    "theme": (["Am", "F", "C", "G"], 6.0, 0.44, {"keys", "theme"}),
}


def music(t0, t1, mood, g=1.0, a=1.5, r=2.5, start=0):
    """One stretch of music. It is written to its own track first, then faded in over a and out over r seconds."""
    seq, bar, bright, layers = MOODS[mood]
    d = t1 - t0
    own = np.zeros((int((d + r + 1) * SR), 2), np.float32)
    wet = np.zeros_like(own)

    def put(x, t, k=1.0, pan=0.0, w=0.35):
        x = stereo(x, pan) if x.ndim == 1 else x
        i = int(max(0, t) * SR)
        n = min(len(x), len(own) - i)
        if n > 0:
            own[i:i + n] += (x[:n] * k).astype(np.float32)
            wet[i:i + n] += (x[:n] * k * w).astype(np.float32)
    n = int(np.ceil((d + r) / bar))
    beat = bar / 8
    for i in range(n):
        root, notes = CHORDS[seq[(i + start) % len(seq)]]
        t = i * bar
        for m in notes[:3]:
            put(pad(m, bar, bright), t - 0.6 if i else 0, 0.62)
        put(pad(root, bar, 0.42, 0.6, 1.4), t, 0.75, w=0.1)
        if "drone" in layers and i % 2 == 0:
            put(pad(33, bar * 2, 0.5, 2.5, 3), t, 0.75, w=0.1)
        if "drops" in layers:
            for k in range(2):
                put(piano(int(rng.choice([69, 72, 76, 77, 81])), 4.5, 0.42), t + rng.uniform(0.3, bar - 0.6), 0.8, rng.uniform(-.5, .5), 0.9)
        if "pulse" in layers:
            for k in range(16):
                put(bass(root + (12 if k % 8 in (3, 6) else 0), 0.4, 0.62 + 0.25 * (k % 4 == 0)), t + k * beat / 2, 0.55, w=0.06)
        if "tick" in layers:
            for k in range(8):
                put(noise(0.03, 2600, 7000) * np.exp(-tt(0.03) * 190), t + k * beat, 0.10 + 0.05 * (k % 2), 0.3, 0.2)
        if "arp" in layers:
            pat = [0, 2, 1, 3, 2, 1, 3, 2]
            for k in range(8):
                put(piano(notes[pat[k]] + 12, 2.4, 0.40 + 0.1 * (k == 0)), t + k * beat + rng.uniform(-.008, .008), 0.62, -0.35 + 0.1 * k, 0.55)
        if "bells" in layers:
            put(bell(notes[3] + 12, 4, 0.3), t + beat * 3, 0.6, 0.4, 0.9)
        if "keys" in layers:
            for j, m in enumerate(notes):
                put(piano(m, bar + 1, 0.46 - 0.04 * j), t + 0.03 * j, 0.85, -0.2 + 0.13 * j, 0.5)
            put(piano(root, bar + 1, 0.5), t, 0.7, -0.3, 0.3)
            put(piano(notes[2] + 12, 3, 0.36), t + bar * 0.5, 0.7, 0.3, 0.7)
        if "theme" in layers:
            for k in range(4):
                put(piano(THEME[(i * 4 + k) % 7] + 12, 3.2, 0.62), t + k * bar / 4, 0.95, 0.1, 0.7)
    e = np.ones(len(own))
    ka, kr = int(a * SR), int(r * SR)
    e[:ka] = np.linspace(0, 1, ka) ** 1.3
    end = int(d * SR)
    e[end:] = 0
    e[max(0, end - 1):end + kr] = np.linspace(1, 0, len(e[max(0, end - 1):end + kr])) ** 1.6
    ref = np.sqrt((own[: max(1, end)] ** 2).mean()) + 1e-9
    k = 0.085 / ref * g   # every mood at the same loudness before its own gain
    M.add(M.music, own * e[:, None] * k, t0)
    M.add(M.wet, wet * e[:, None] * k * 0.8, t0)


def tone(i):
    """Letter number i of the alphabet as a step of the scale: A is A, B is B, and H starts the next octave."""
    return 45 + 12 * (i // 7) + [0, 2, 3, 5, 7, 8, 10][i % 7]


def pluck(t, i, g):
    M.add(M.fx, harp(tone(i), 3.0, 0.5), t, 0.58 * g, -0.24 + 0.03 * i, 0.55)
    M.add(M.fx, harp(tone(i) + 12, 2.2, 0.36), t + 0.006, 0.38 * g, -0.18 + 0.03 * i, 0.70)


def note(t, i, g=1.0):
    """One letter as its own note, on a soft harp."""
    pluck(t, i, g)


def run(ts, letters, g=1.0, least=0.12):
    """Letters going by as one soft sweep of the harp: it rises a little and falls away, and when they go by faster than a hand would
    play (closer than `least` seconds) some strings are passed over. The last letter always sounds."""
    ids = [ord(c) - 97 if isinstance(c, str) else c for c in letters]
    keep, last = [], -9.0
    for k, t in enumerate(ts):
        if t - last >= least - 1e-6 or k == len(ts) - 1:
            if k == len(ts) - 1 and keep and t - last < least * 0.6:
                keep.pop()
            keep.append(k)
            last = t
    gap = (ts[keep[-1]] - ts[keep[0]]) / max(1, len(keep) - 1)
    dense = min(1.0, 0.55 + 0.45 * gap / 0.45)                     # notes on top of each other add up, so a quick sweep is played more lightly
    for n, k in enumerate(keep):
        u = n / max(1, len(keep) - 1)
        pluck(ts[k] + rng.uniform(-0.006, 0.006), ids[k], g * dense * (0.72 + 0.28 * np.sin(np.pi * min(1, 0.15 + 0.85 * u))))


# ---- effects -------------------------------------------------------------------------------------------------------
def hit(t, g=1.0):
    d = tt(2.6)
    x = glide(34 + 58 * np.exp(-d * 9)) * np.exp(-d * 1.9) + 0.35 * noise(2.6, 40, 420) * np.exp(-d * 9)
    M.add(M.fx, unit(x), t, 0.62 * g, 0, 0.35)


def swell(t, d=2.2, g=1.0):
    """Rises into the moment t."""
    x, k = tt(d), 0
    e = (x / d) ** 2.6
    y = 0.8 * noise(d, 300, 5200) * e
    for m in (57, 64, 69, 76):
        k = k + np.sin(TAU * hz(m) * x + rng.uniform(0, 6)) * e * 0.18
    y = y * 0.5 + k
    y[-int(.03 * SR):] *= np.linspace(1, 0, int(.03 * SR))
    M.add(M.fx, y, t - d, 0.34 * g, 0, 0.5)


def whoosh(t, d=0.6, g=1.0, pan=0.0, hi=2600):
    x = tt(d)
    M.add(M.fx, noise(d, 250, hi) * np.sin(np.pi * x / d) ** 2.2, t, 0.20 * g, pan, 0.3)


def tick(t, g=1.0, pan=0.0):
    d = tt(0.06)
    x = noise(0.06, 1500, 8000) * np.exp(-d * 130) + 0.5 * np.sin(TAU * 1900 * d) * np.exp(-d * 160)
    M.add(M.fx, x, t, 0.20 * g, pan, 0.15)


def key(t, g=1.0, pan=0.0):
    """One stroke of a typewriter."""
    d = tt(0.12)
    x = noise(0.12, 900, 6500) * np.exp(-d * 95) + 0.6 * np.sin(TAU * 320 * d) * np.exp(-d * 60) + 0.25 * np.sin(TAU * 2750 * d) * np.exp(-d * 45)
    M.add(M.fx, x, t, 0.17 * g * rng.uniform(.7, 1), pan, 0.2)


def keys(t0, t1, rate, g=1.0):
    t = t0
    while t < t1:
        key(t, g, rng.uniform(-.4, .4))
        t += rng.exponential(1 / rate) * 0.5 + 0.5 / rate


def clack(t, g=1.0, pan=0.0):
    """A piece of metal type set down."""
    d = tt(0.35)
    x = sum(a * np.sin(TAU * f * d) * np.exp(-d * k) for f, a, k in ((1430, .5, 28), (2310, .5, 34), (3890, .3, 45), (190, .9, 40))) + 0.5 * noise(0.35, 500, 5000) * np.exp(-d * 120)
    M.add(M.fx, x, t, 0.17 * g, pan, 0.3)


def tack(t, g=1.0, pan=0.0):
    """A thumbtack pushed through paper into cork: a short dull press, a small click, a little rustle after."""
    d = tt(0.22)
    x = .8 * np.sin(TAU * 165 * d) * np.exp(-d * 55) + .35 * np.sin(TAU * 1180 * d) * np.exp(-d * 120) + 0.5 * noise(0.22, 300, 2600) * np.exp(-d * 90)
    M.add(M.fx, x, t, 0.20 * g, pan, 0.12)
    paper(t + .05, .35, .35 * g, pan)


def paper(t, d=0.7, g=1.0, pan=0.0):
    x = noise(d, 1200, 9000) * np.clip(np.interp(tt(d), np.linspace(0, d, 14), rng.uniform(0, 1, 14)), 0, 1) ** 2 * adsr(int(d * SR), .05, .3)
    M.add(M.fx, x, t, 0.16 * g, pan, 0.15)


def pen(t0, t1, g=1.0):
    t = t0
    while t < t1:
        d = rng.uniform(.07, .2)
        M.add(M.fx, noise(d, 2400, 7500) * np.sin(np.pi * tt(d) / d), t, 0.05 * g, -0.4, 0.15)
        t += d + rng.uniform(.03, .22)


def shovel(t, g=1.0, pan=0.0):
    """A pick into earth."""
    d = tt(0.5)
    x = noise(0.5, 200, 2600) * np.exp(-d * 24) + 0.9 * np.sin(TAU * 78 * d) * np.exp(-d * 26)
    M.add(M.fx, x, t, 0.30 * g, pan, 0.25)
    for k in range(5):
        M.add(M.fx, noise(.05, 1500, 6000) * np.exp(-tt(.05) * 90), t + .12 + rng.uniform(0, .35), 0.05 * g, pan, 0.1)


def hollow(t, g=1.0):
    """The pick on the rock, and the empty sound under it."""
    d = tt(3.2)
    ring = sum(a * np.sin(TAU * f * d) * np.exp(-d * k) for f, a, k in ((1870, .5, 9), (2960, .35, 13), (4410, .2, 18)))
    x = 0.55 * ring + 1.0 * np.sin(TAU * 112 * d) * np.exp(-d * 3.4) + 0.6 * np.sin(TAU * 167 * d) * np.exp(-d * 4.6) + 0.6 * noise(3.2, 100, 1800) * np.exp(-d * 60)
    M.add(M.fx, x, t, 0.42 * g, 0, 0.9)


def boom(t, g=1.0):
    d = tt(5.5)
    crack = noise(5.5, 60, 9000) * np.exp(-d * 13)
    body = noise(5.5, 25, 260) * np.exp(-d * 1.5)
    roll = noise(5.5, 40, 600) * np.exp(-d * 0.9) * (0.4 + 0.6 * np.interp(d, np.linspace(0, 5.5, 30), rng.uniform(0, 1, 30)))
    x = 0.9 * crack + 1.1 * body + 0.5 * roll + 0.9 * glide(28 + 60 * np.exp(-d * 7)) * np.exp(-d * 2.2)
    M.add(M.fx, np.tanh(unit(x) * 1.8), t, 0.80 * g, 0, 0.25)


def night(t0, t1, g=1.0):
    """Crickets and a little wind."""
    d = t1 - t0
    x = tt(d)
    out = np.zeros((len(x), 2))
    for k in range(5):
        f, rate, ph = rng.uniform(3900, 4900), rng.uniform(1.4, 2.3), rng.uniform(0, 1)
        gate = np.clip(np.sin(TAU * (rate * x + ph)) * 3, 0, 1) * (0.5 + 0.5 * np.sin(TAU * rng.uniform(26, 34) * x))
        p = rng.uniform(-.9, .9)
        out += stereo(np.sin(TAU * f * x) * gate * rng.uniform(.3, 1), p) * 0.05
    wind = band(rng.standard_normal(len(x)), 60, 420) * (0.6 + 0.4 * np.sin(TAU * 0.07 * x + 1))
    out += stereo(wind / (np.abs(wind).max() + 1e-9) * 0.35, 0, 9)
    M.add(M.fx, out * adsr(len(x), min(1.2, d / 4), min(1.5, d / 4))[:, None], t0, 0.20 * g)


def wind(t0, t1, g=1.0, hi=700):
    d = t1 - t0
    x = tt(d)
    w = band(rng.standard_normal(len(x)), 90, hi) * (0.55 + 0.45 * np.interp(x, np.linspace(0, d, max(3, int(d / 1.7))), rng.uniform(0, 1, max(3, int(d / 1.7)))))
    M.add(M.fx, stereo(unit(w), 0, 11) * adsr(len(x), min(1.0, d / 4), min(1.2, d / 4))[:, None], t0, 0.13 * g)


def fire(t0, t1, g=1.0):
    d = t1 - t0
    M.add(M.fx, noise(d, 80, 500) * adsr(int(d * SR), .6, .8), t0, 0.07 * g)
    for _ in range(int(d * 9)):
        M.add(M.fx, noise(.03, 1200, 9000) * np.exp(-tt(.03) * 200), t0 + rng.uniform(0, d), 0.12 * g * rng.uniform(.2, 1), rng.uniform(-.5, .5), 0.1)


def engine(t0, t1, g=1.0, f=23.0, slow=None):
    """slow: when it starts to slow down; the pitch then falls to an idle by the end."""
    d = t1 - t0
    x = tt(d)
    fr = f * (1 + 0.05 * np.sin(TAU * 0.7 * x))
    if slow is not None:
        k = np.clip((x - (slow - t0)) / max(.1, t1 - .4 - slow), 0, 1)
        fr = fr * (1 - .55 * k * k * (3 - 2 * k))
    ph = np.cumsum(fr) / SR
    y = np.exp(-((ph % 1) * 5.5)) * band(rng.standard_normal(len(x)), 40, 900) * 0.6 + np.tanh(3 * np.sin(TAU * ph)) * 0.4 + 0.3 * np.sin(TAU * 2 * ph + 1)
    M.add(M.fx, unit(band(y, 30, 1500)) * adsr(len(x), .12, .2 if slow is None else .5), t0, 0.34 * g)


def hoofs(t0, t1, g=1.0):
    d = t1 - t0
    M.add(M.fx, noise(d, 25, 160) * adsr(int(d * SR), d / 3, d / 3), t0, 0.34 * g)
    for _ in range(int(d * 26)):
        M.add(M.fx, noise(.12, 50, 380) * np.exp(-tt(.12) * 40), t0 + rng.uniform(0, d), 0.12 * g * rng.uniform(.3, 1), rng.uniform(-.9, .9), 0.15)


def alarm(t, g=1.0, m=84):
    M.add(M.fx, bell(m, 1.6, 0.8), t, 0.40 * g, rng.uniform(-.6, .6), 0.7)


def beep(t, g=1.0):
    d = tt(0.22)
    M.add(M.fx, np.sin(TAU * 940 * d) * adsr(len(d), .01, .08) + 0.3 * np.sin(TAU * 1880 * d) * adsr(len(d), .01, .08), t, 0.12 * g, 0, 0.35)


def hum(t0, t1, g=1.0):
    """A metal detector with nothing under it."""
    x = tt(t1 - t0)
    M.add(M.fx, np.sin(TAU * 196 * x + 0.8 * np.sin(TAU * 0.9 * x)) * adsr(len(x), .5, .5), t0, 0.045 * g, 0, 0.2)


def switch(t, g=1.0):
    d = tt(0.9)
    x = noise(.9, 200, 3000) * np.exp(-d * 60) + np.sin(TAU * 70 * d) * np.exp(-d * 9)
    M.add(M.fx, x, t, 0.34 * g, 0, 0.6)


def down(t, d=1.6, g=1.0):
    x = tt(d)
    M.add(M.fx, glide(220 * np.exp(-x * 1.9)) * adsr(len(x), .05, .6) + 0.2 * noise(d, 100, 900) * np.exp(-x * 2), t, 0.20 * g, 0, 0.4)


def clock(t0, t1, g=1.0):
    k, t = 0, t0
    while t < t1:
        d = tt(0.09)
        M.add(M.fx, np.sin(TAU * (1500 if k % 2 else 1900) * d) * np.exp(-d * 95) + 0.6 * noise(.09, 1500, 6000) * np.exp(-d * 160), t, 0.11 * g, 0.2, 0.5)
        t += 0.5
        k += 1


def heart(t, g=1.0):
    d = tt(0.4)
    for o, a in ((0, 1), (0.24, .7)):
        M.add(M.fx, glide(40 + 34 * np.exp(-d * 20)) * np.exp(-d * 11), t + o, 0.46 * g * a, 0, 0.1)


def lock(t, g=1.0):
    clack(t, 1.4 * g)
    d = tt(0.5)
    M.add(M.fx, np.sin(TAU * 140 * d) * np.exp(-d * 14) + 0.4 * noise(.5, 200, 2500) * np.exp(-d * 30), t + 0.05, 0.34 * g, 0, 0.35)


def door(t, d=1.3, g=1.0):
    """An iron lid."""
    x = tt(d)
    M.add(M.fx, glide(300 + 90 * np.sin(TAU * 3.1 * x) + 60 * x) * band(rng.standard_normal(len(x)), 1, 30) * adsr(len(x), .1, .3), t, 0.05 * g, 0, 0.5)


# ---- the mix -------------------------------------------------------------------------------------------------------
def reverb(x, d=2.8):
    """Convolution with a made-up room: noise that dies away, darker as it goes. Done in blocks."""
    n = int(d * SR)
    t = np.arange(n) / SR
    out = np.zeros((len(x) + n, 2), np.float32)
    B = 1 << 18
    L = B + n
    for ch in (0, 1):
        ir = rng.standard_normal(n) * np.exp(-t * 2.4)
        ir = 0.55 * band(ir, 180, 2400) + 0.45 * band(ir, 180, 6500) * np.exp(-t * 3.5)
        ir[: int(.012 * SR)] *= 0.2
        H = np.fft.rfft(ir / np.sqrt((ir ** 2).sum()), L)
        for i in range(0, len(x), B):
            seg = x[i:i + B, ch]
            if not np.abs(seg).max() > 1e-7:
                continue
            y = np.fft.irfft(np.fft.rfft(seg, L) * H, L)
            k = min(L, len(out) - i)
            out[i:i + k, ch] += y[:k].astype(np.float32)
    return out[: len(x)]


def voice():
    """The narration, with the light treatment a studio would give it, at 48 kHz."""
    f = ("highpass=f=70,equalizer=f=170:t=q:w=1.0:g=1.8,equalizer=f=420:t=q:w=1.2:g=-1.2,equalizer=f=3300:t=q:w=1.0:g=1.6,"
         "acompressor=threshold=-22dB:ratio=2.4:attack=6:release=150:makeup=2.2,aresample=48000")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(WORK / "narration.wav"), "-af", f, "-f", "f32le", "-ac", "1", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    return np.pad(x, (0, max(0, N - len(x))))[:N]


def envelope(x, up=0.05, down_=0.55):
    """0 to 1: how much voice there is, quick to rise and slow to fall."""
    h = SR // 100
    e = np.sqrt((x[: len(x) // h * h].reshape(-1, h) ** 2).mean(1))
    e = np.clip(e / (np.percentile(e[e > e.max() * .05], 60) * 0.35), 0, 1)
    out, y = np.zeros_like(e), 0.0
    ku, kd = 1 - np.exp(-0.01 / up), 1 - np.exp(-0.01 / down_)
    for i, v in enumerate(e):
        y += (v - y) * (ku if v > y else kd)
        out[i] = y
    return np.interp(np.arange(len(x)) / h, np.arange(len(out)) + .5, out).astype(np.float32)


def spoken_at(ln, k):
    """When the voice reaches a character of a line; the narration writes down where each word starts and ends."""
    at, i = ln["at"], 0
    while i < len(at) - 2 and at[i + 1][0] <= k:
        i += 1
    (a, s), (b, e) = at[i], at[i + 1]
    return s + (e - s) * min(1, max(0, (k - a) / (b - a))) if b > a else s


class Clock:
    """Times from the narration, the same way the pictures get theirs."""
    def __init__(self, sid):
        s = next(s for s in T["scenes"] if s["id"] == sid)
        self.a, self.b, self.lines = s["start"], s["end"], s["lines"]

    def L(self, i):
        return self.a + self.lines[i]["start"]

    def E(self, i):
        return self.a + self.lines[i]["end"]

    def W(self, i, w, nth=0):
        ln = self.lines[i]
        x, at = ln["say"].lower(), -1
        for _ in range(nth + 1):
            at = x.index(w.lower(), at + 1)
        return self.a + spoken_at(ln, at)


CUES = [music, note, run, hit, swell, whoosh, tick, key, keys, clack, tack, paper, pen, shovel, hollow, boom, night, wind, fire, engine, hoofs, alarm, beep, hum, switch, down, clock, heart, lock, door]


def render(k=0, n=1):
    """Runs the cue sheet. Each cue has its own random numbers, so a cue sounds the same however the work is split."""
    count = [0]

    def wrap(f):
        def g(*a, **kw):
            global rng
            i = count[0]
            count[0] += 1
            if i % n == k:
                rng = np.random.default_rng(1885 + i)
                f(*a, **kw)
        return g
    spec = importlib.util.spec_from_file_location("cues", HERE / f"cues_{CUT}.py")
    cues = importlib.util.module_from_spec(spec)
    cues.__dict__.update({k_: v for k_, v in globals().items() if not k_.startswith("__")})
    cues.__dict__.update({f.__name__: wrap(f) for f in CUES})
    spec.loader.exec_module(cues)
    return count[0]


def main():
    if os.environ.get("DRY"):                                       # only look every cue up, make no sound
        print(f"{render(-1, 1)} cues found")
        return
    if os.environ.get("PART"):
        k, n = map(int, os.environ["PART"].split("/"))
        c = render(k, n)
        np.savez(WORK / f"stems_{k}.npz", music=M.music, fx=M.fx, wet=M.wet)
        print(f"part {k}/{n} of {c} cues")
        return
    if os.environ.get("MIX"):
        for k in range(int(os.environ["MIX"])):
            z = np.load(WORK / f"stems_{k}.npz")
            M.music += z["music"]; M.fx += z["fx"]; M.wet += z["wet"]
    else:
        render()
    v = voice()
    env = envelope(v)
    ref = np.sqrt((v[env > 0.6] ** 2).mean())                       # how loud the voice is while it speaks
    wet = reverb(M.wet)
    use_m, use_f = os.environ.get("MUSIC") != "0", os.environ.get("FX") != "0"
    mus = (M.music + wet * 0.5) * (ref / 0.085) * 10 ** (-8.5 / 20) * (1 - 0.70 * env)[:, None] * use_m
    fx = (M.fx + wet * 0.5) * (ref / 0.11) * 10 ** (-3 / 20) * (1 - 0.42 * env)[:, None] * use_f
    x = v[:, None] + mus + fx
    x *= 0.5 / np.percentile(np.abs(x[::7]), 99.9)
    x = np.where(np.abs(x) > 0.7, np.sign(x) * (0.7 + 0.28 * np.tanh((np.abs(x) - 0.7) / 0.28)), x)
    x = x[: int(T["duration"] * SR)]
    k = int(0.8 * SR)
    x[-k:] *= np.linspace(1, 0, k)[:, None]
    with wave.open(str(WORK / "mix.wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    db = lambda q: 20 * np.log10(np.sqrt((q ** 2).mean()) + 1e-9)    # noqa: E731
    sp, gap = env > 0.6, env < 0.1
    print(f"{CUT}: {T['duration']:.1f} s. While the voice speaks: voice {db(v[sp]):.1f} dB, music {db(mus[sp]):.1f}, effects {db(fx[sp]):.1f}. "
          f"In the gaps: music {db(mus[gap]):.1f}, effects {db(fx[gap]):.1f}. Peak {np.abs(x).max():.2f}")


if __name__ == "__main__":
    main()
