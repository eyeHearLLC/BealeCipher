"""A small fixed balance for every shot, so that shots in the same kind of place match: writes grade_trims.js.

    .venv/bin/python -I reports/video/balance.py <name>      (<name>: the folder color.sh measured, for both cuts, drawn with TRIMS=0)

Shots are grouped by place (a page filling the picture is a group of its own). Each shot moves part of the way from its own
brightness and highlight color to the middle of its group, within limits, so a scene that is meant to be dark stays dark.
"""
import json, sys
import numpy as np

NAME = sys.argv[1]; R = {}
for cut in ("short", "long"):
    L = [l.rstrip("\n").split("\t") for l in open(f"data/derived/video/{cut}/color/{NAME}.tsv")]
    for r in L[1:]:
        q = dict(zip(L[0], r)); R[cut, f"{q['scene']} {q['shot']}"] = {k: v if k in ("scene", "place") else float(v) for k, v in q.items()}
GROUP = {"title": "desk", "three": "desk", "plain": "desk", "night": "hollow", "down": "hollow", "seventeen": "dusk", "santafe": "dusk", "peak": "dusk", "town": "hotel", "own": "desk", "odds": "void", "ravine": "cave", "shaft": "cave"}
TINTED = {"paper", "prints", "room", "stage"}                  # elsewhere the color is the scene's own: a green screen, water, dusk
AS_IS = {("long", k) for k in ("library 4", "library 5", "dig 14", "dig 18")}
Y = lambda L: ((L + 16) / 116) ** 3


def group(q):
    if q["place"] == "prints": return "prints"
    if q["L50"] > 44 and q["hi_b"] > 16: return "paper"
    return GROUP.get(q["place"], q["place"])


def linear(L, a, b):
    f = (L + 16) / 116; g = np.array([f + a / 500, f, f - b / 200]); x = np.where(g > 6 / 29, g ** 3, (g - 16 / 116) / 7.787) * [.95047, 1, 1.08883]
    return np.maximum(np.array([[3.2406, -1.5372, -.4986], [-.9689, 1.8758, .0415], [.0557, -.2040, 1.0570]]) @ x, 1e-3)


for q in R.values(): q["group"] = group(q)
mid = {g: {k: float(np.median([q[k] for q in R.values() if q["group"] == g])) for k in ("L90", "hi_a", "hi_b")} for g in {q["group"] for q in R.values()}}
mid["prints"].update(hi_a=1.5, hi_b=11.0)                       # the prints lie in the same warm room as everything else
out = {"short": {}, "long": {}}
for (cut, key), q in R.items():
    g = q["group"]; m = mid[g]
    if (cut, key) in AS_IS: continue
    dL = m["L90"] - q["L90"]; ex = float(np.clip((Y(max(q["L90"], 4) + dL) / Y(max(q["L90"], 4))) ** (.60 / 1.35), .80, 1.45)); t = np.ones(3)
    if g in TINTED: t = (linear(q["L90"], m["hi_a"], m["hi_b"]) / linear(q["L90"], q["hi_a"], q["hi_b"])) ** (.55 / 1.35); t = np.clip(t / (t @ [.2126, .7152, .0722]), .93, 1.08)
    v = [round(ex, 3), *(round(float(x), 3) for x in t)]
    if max(abs(x - 1) for x in v) > .015: out[cut][key] = v
with open("reports/video/grade_trims.js", "w") as f:
    print("// written by balance.py: exposure, red, green, blue for each shot", file=f)
    for cut in out: print(f"LOOK.trims.{cut} = {json.dumps(out[cut], separators=(',', ':'))};", file=f)
for g in sorted(mid, key=lambda g: -sum(q["group"] == g for q in R.values())):
    v = [q for q in R.values() if q["group"] == g]; print(f"{g:9s} {len(v):4d} shots   L90 {np.std([q['L90'] for q in v]):5.1f} spread   a {np.std([q['hi_a'] for q in v]):5.1f}   b {np.std([q['hi_b'] for q in v]):5.1f}   middle {m_ if (m_ := ' '.join(f'{x:.0f}' for x in mid[g].values())) else ''}")
print({c: len(v) for c, v in out.items()}, "shots balanced")
