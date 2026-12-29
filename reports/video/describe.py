"""The spoken picture descriptions for the films: reports/artifact/descriptions.json -> reports/artifact/ad/<film>.mp3 and <film>.json

    python3 reports/video/describe.py <folder with kokoro-v1.0.onnx and voices-v1.0.bin> [film ...]

descriptions.json holds, for each film, `cues` ([second in the film, what to say]) and `sounds` ([from, to, caption]) for the
captions. The page pauses the film at a cue, plays that clip and goes on. All the clips of a film are one mp3 file, end to end;
<film>.json says where each clip starts and ends in it (bytes), and what it says, so that build.py can tell when a clip is out of date.
The voice is Kokoro's af_heart, a different one from the narrator's (am_michael). Needs kokoro-onnx, numpy and ffmpeg.
"""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from kokoro_onnx import Kokoro

ART = Path(__file__).resolve().parents[1] / "artifact"
OUT = ART / "ad"
VOICE, SPEED, RATE = "af_heart", 1.12, 24000
SAY = [(r"\bSt\. Louis", "Saint Louis"), (r"\bGervais\b", "Jervay"), (r"\bGillogly\b", "Gillohgly"), (r"\b2026\b", "twenty twenty-six"), (r"\bNoe sooner sed\b", "No sooner said"), (r"\bNoe, never\b", "N, O, E, never"), (r"\bno, 145 times", "the word no, 145 times"), (r"10,000,000", "ten million"), (r"\b50 cents", "fifty cents"),
       (r"\bUSGS 3DEP\b", "U S G S, three D E P"), (r"\bNumber 2\b", "Number Two"), (r"\bbealecipher\.com\b", "beale cipher dot com")]


TENS = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()
LOW = "hundred one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()


def year(m):
    """1884 -> eighteen eighty-four, 1920s -> nineteen twenties; the voice would say one thousand eight hundred"""
    n = int(m[2])
    w = LOW[n] if n < 20 else TENS[n // 10] + ("-" + LOW[n % 10] if n % 10 else "")
    return LOW[int(m[1])] + " " + (w[:-1] + "ies" if m[3] else w)


def spoken(t):
    for a, b in SAY:
        t = re.sub(a, b, t)
    return re.sub(r"\b(1[89])(\d\d)(s?)\b(?! pounds)", year, t)


def mp3(x):
    x = x[np.flatnonzero(np.abs(x) > .01)[0]:np.flatnonzero(np.abs(x) > .01)[-1] + 1]            # no silence at the ends
    x = np.concatenate([np.zeros(int(.06 * RATE)), x * (.09 / np.sqrt(np.mean(x[np.abs(x) > .02] ** 2))), np.zeros(int(.12 * RATE))]).clip(-.97, .97)
    return subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-af", "volume=8dB,alimiter=limit=0.8:level=0:attack=2:release=60", "-c:a", "libmp3lame", "-b:a", "40k",
                           "-write_xing", "0", "-id3v2_version", "0", "-f", "mp3", "-"], input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout, len(x) / RATE


def main():
    models, films = Path(sys.argv[1]), json.loads((ART / "descriptions.json").read_text())
    k = Kokoro(str(models / "kokoro-v1.0.onnx"), str(models / "voices-v1.0.bin"))
    OUT.mkdir(exist_ok=True)
    for film in sys.argv[2:] or films:
        said = [t for _, t in films[film]["cues"]]
        old, index = OUT / f"{film}.json", {}
        if old.exists():                                                                       # keep the clips whose words did not change
            data = (OUT / f"{film}.mp3").read_bytes()
            index = {t: (data[a:b], s) for a, b, s, t in json.loads(old.read_text())}
        with ThreadPoolExecutor(4) as pool:
            clips = list(pool.map(lambda t: index.get(t) or mp3(k.create(spoken(t), voice=VOICE, speed=SPEED, lang="en-us")[0]), said))
        rows, at = [], 0
        for t, (b, s) in zip(said, clips):
            rows.append([at, at + len(b), round(s, 2), t])
            at += len(b)
        (OUT / f"{film}.mp3").write_bytes(b"".join(b for b, _ in clips))
        old.write_text("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n")
        print(f"{film}: {len(rows)} descriptions, {sum(s for _, s in clips) / 60:.1f} minutes, {at:,} bytes")


main()
