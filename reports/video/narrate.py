"""Narration for the films: script_<cut>.md -> one WAV per line -> narration.wav, timeline.json and captions.srt (film.sh copies the captions
to captions_<cut>.srt, which the page uses, once the film itself is made).

CUT=long or CUT=short in the environment says which film. Outputs go to data/derived/video/<cut>/.

    .venv/bin/python -I reports/video/narrate.py speak [part/parts]   # synthesize the missing lines
    .venv/bin/python -I reports/video/narrate.py assemble             # join them, time every line, write captions

The voice is Kokoro-82M (Apache-2.0) run locally with onnxruntime; espeak-ng turns text into phonemes. Files and
checksums: data/raw/video_tts/MANIFEST.tsv. Lines are cached by content, so only changed lines are spoken again.

Another voice: put one recording per scene in reports/video/voice/, named by scene id (open.wav, legend.m4a, ...).
A scene with a recording uses it instead of the synthetic voice; the pauses in it decide where each line starts and ends.
Leave a clear pause between lines. The pictures then follow the recording.
"""
import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RAW = ROOT / "data/raw/video_tts"
CUT = os.environ["CUT"]
TAG = f"_{CUT}"
OUT = ROOT / "data/derived/video" / CUT
LINES = ROOT / "data/derived/video/lines"
SR = 24000
VOICE, SPEED = "am_michael", {"long": 0.98, "short": 1.02}.get(CUT, 1.0)
LEAD, TAIL = 0.45, 0.25   # silence at the start and end of a scene
# Spacing, in seconds. A mark inside a line gets the pause the voice gave it, kept between these limits.
PAUSE = {",": (0.13, 0.26), ";": (0.28, 0.42), ":": (0.34, 0.48), "—": (0.28, 0.42), ".": (0.50, 0.68), "!": (0.50, 0.68), "?": (0.66, 0.85), "…": (0.42, 0.60)}
GAP = {"short": 0.62}.get(CUT, 0.74)    # after a line: a little more than after a sentence inside it, more still after a long one
HOLD = {"short": 0.36}.get(CUT, 0.45)   # what a [pause] at the end of a line is added to
# [run 0.72]: letters said the way a person runs down the alphabet, in groups, at that speed. The script writes a group without commas.
LETTER = dict(A="ˈA", B="bˈi", C="sˈi", D="dˈi", E="ˈi", F="ˈɛf", G="ʤˈi", H="ˈAʧ", I="ˈI", J="ʤˈA", K="kˈA", L="ˈɛl", M="ˈɛm", N="ˈɛn", O="ˈO", P="pˈi")


# ---------- script ----------
def load_script():
    scenes = []
    for block in re.split(r"^## ", (HERE / f"script{TAG}.md").read_text(), flags=re.M)[1:]:
        head, body = block.split("\n", 1)
        sid, title = head.split(" ", 1)
        lines = []
        for para in re.split(r"\n\s*\n", body.strip()):
            raw = " ".join(para.split())
            opt = {"pause": 0.0, "lead": 0.0, "speed": SPEED, "beat": 0.0, "run": 0.0}
            for k, x in re.findall(r"\[(pause|speed|lead|beat|run) ([\d.]+)\]", raw):
                opt[k] = float(x) * (SPEED if k == "speed" else 1)
            if opt["run"]:
                opt["speed"] = opt["run"]
            raw = re.sub(r"\s*\[(pause|speed|lead|beat|run) [\d.]+\]", "", raw)
            text, say, pair, at = "", "", [(0, 0)], 0       # pair: where a place in the captions is in the spoken text
            for m in re.finditer(r"\{([^|}]*)\|([^}]*)\}", raw):
                text, say = text + raw[at: m.start()], say + raw[at: m.start()]
                pair.append((len(text), len(say)))
                text, say, at = text + m[1], say + m[2], m.end()
                pair.append((len(text), len(say)))
            text, say = text + raw[at:], say + raw[at:]
            lines.append({"text": text, "say": say, "pair": pair + [(len(text), len(say))], **opt})
        plan(lines)
        scenes.append({"id": sid, "title": title.strip(), "lines": lines})
    return scenes


def plan(lines):
    """Lines read letter by letter run on into each other; a very short line is spoken along with its neighbor and cut out,
    because the voice reads three words by themselves in a different, flatter tone."""
    only = [bool(l["beat"] or l["run"]) and bool(re.fullmatch(r"([A-Z][,.]?\s*)+", l["say"])) for l in lines]       # nothing but letters
    for i, l in enumerate(lines):
        l["with"] = [i]
        if only[i]:
            while l["with"][0] > 0 and only[l["with"][0] - 1]:
                l["with"].insert(0, l["with"][0] - 1)
            while l["with"][-1] + 1 < len(lines) and only[l["with"][-1] + 1]:
                l["with"].append(l["with"][-1] + 1)
        elif len(l["say"]) < 70 and len(lines) > 1 and not l["beat"] and not l["run"]:
            l["with"] = [i, i + 1] if i == 0 or only[i - 1] else [i - 1, i]
        l["take"], l["part"] = [lines[k]["say"] for k in l["with"]], l["with"].index(i)
        l["only"], l["run_on"] = only[i], only[i] and i + 1 < len(lines) and only[i + 1]
        l["tail"] = bool((l["beat"] or l["run"]) and re.search(r"\b[A-Z][,.]$", l["take"][-1]))


# ---------- text to phonemes ----------
class Espeak:
    PUNCT = re.compile(r'([;:,.!?—…"“”()]+)')
    # espeak's symbols -> the ones Kokoro v1.0 was trained on
    E2M = sorted({"ʔˌn̩": "tᵊn", "ʔn̩": "tᵊn", "ʔn": "tᵊn", "ʔ": "t", "a^ɪ": "I", "a^ʊ": "W", "d^ʒ": "ʤ", "e^ɪ": "A",
                  "e": "A", "t^ʃ": "ʧ", "ɔ^ɪ": "Y", "ə^l": "ᵊl", "ʲo": "jo", "ʲə": "jə", "ʲ": "", "ɚ": "əɹ", "r": "ɹ",
                  "x": "k", "ç": "k", "ɐ": "ə", "ɬ": "l", "̃": ""}.items(), key=lambda kv: -len(kv[0]))

    def __init__(self):
        pkg = RAW / "espeakng_loader/pkg/espeakng_loader"
        self.lib = ctypes.CDLL(str(pkg / "libespeak-ng.dylib"))
        assert self.lib.espeak_Initialize(2, 0, str(pkg / "espeak-ng-data").encode(), 0) > 0, "espeak-ng did not start"
        assert self.lib.espeak_SetVoiceByName(b"en-us") == 0
        self.lib.espeak_TextToPhonemes.restype = ctypes.c_char_p

    def chunk(self, text):
        ptr = ctypes.c_char_p(text.encode())
        out = []
        while ptr.value:
            r = self.lib.espeak_TextToPhonemes(ctypes.byref(ptr), 1, (ord("^") << 8) | 0x80 | 0x02)
            if r:
                out.append(r.decode())
        return " ".join(out).strip()

    # the voice expects one sound group per word; espeak runs small words together ("ɪnðə"), so they are taken apart again
    SMALL = {"in": "ɪn", "the": "ð[əɪi]", "of": "[ʌə]v", "with": "wɪð", "on": "ɔn", "for": "f[əɔ]ɹ", "a": "əɹ?", "an": "[æə]n", "to": "t[əʊu]",
             "be": "bi", "been": "b[ɪi]n", "that": "ðæt", "from": "fɹʌm", "was": "wʌz", "were": "w[ɜə]ɹ", "at": "[æə]t", "had": "h[æə]d",
             "have": "(?:h[æə]v|[əɐ]v|hæf|hæv)", "has": "h[æə]z", "there": "ð[ɛə]ɹ", "are": "[ɑə]ɹ", "could": "kʊd", "would": "wʊd", "should": "ʃʊd",
             "than": "ð[æə]n", "out": "Wt", "this": "ðɪs", "one": "wʌn", "as": "[æə]z", "it": "ɪt", "is": "ɪz", "once": "wʌns", "made": "mAd",
             "up": "ʌp", "not": "nɑt", "couldn't": "kʊdənt", "i": "I", "and": "[æə]nd", "all": "ɔl", "or": "ɔɹ", "his": "hɪz", "he": "hi", "by": "bI", "many": "mɛni", "how": "hW"}
    SAY = {("santa", "fe"): ("sˌæntə", "fˈA"), ("saint", "louis"): ("sˌAnt", "lˈuəs"), ("period",): ("pˈɪɹiəd",),
           ("they're",): ("ðˌɛɹ",), ("didn't",): ("dˈɪdᵊnt",)}      # words espeak gets wrong
    TENS = {"twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"}
    ONES = {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine"}

    def __call__(self, text):
        return self.line(text)[0]

    def line(self, text, run=False):
        """Phonemes for a line, and its words and marks: [kind, start in text, end in text, start in phonemes, end in phonemes].
        A piece written /like this/ is already in Kokoro's phonemes. run: three or more capitals in a row are names of letters."""
        names = {k for m in re.finditer(r"\b[A-Z]\b(?:[,\s]+[A-Z]\b){2,}", text) for k in range(m.start(), m.end())} if run else ()
        items, out = [], ""
        for m in re.finditer(r"/([^/]+)/|[^/]+", text):
            if m[1]:
                items.append(["w", m.start(), m.end(), m[1].strip()])
                continue
            at = m.start()
            for part in self.PUNCT.split(m[0]):
                if part.strip() and self.PUNCT.fullmatch(part):
                    items.append(["p", at, at + len(part), part])
                elif part.strip():
                    items += [["w", at + i, at + j, LETTER[text[at + i]] if j == i + 1 and at + i in names else ph] for i, j, ph in self.apart(part)]
                at += len(part)
        for it in items:
            out += " " if it[0] == "w" and out else ""
            it[3:] = [len(out), len(out) + len(it[3]), out := out + it[3]][:2]
        return out, items

    def apart(self, chunk):
        """One [start, end, phonemes] for each word between two marks. Words joined by a hyphen count as two."""
        spans = [(m.start(), m.end()) for m in re.finditer(r"[^\s-]+", chunk)]
        words = [chunk[i:j].lower().strip("'\"") for i, j in spans]
        toks, ph, k = self.words(" ".join(chunk[i:j] for i, j in spans)).split(), [], 0
        for tok in toks:
            bare = [(c, n) for n, c in enumerate(tok) if c not in "ˈˌ"]
            plain, cuts = "".join(c for c, _ in bare).replace("T", "t"), None
            for n in (3, 2):
                w = words[k: k + n]
                if len(w) == n and all(x in self.SMALL for x in w):
                    hit = re.fullmatch("".join(f"({self.SMALL[x]})" for x in w), plain)
                    if hit:
                        cuts = [bare[hit.start(g + 1)][1] for g in range(n)] + [len(tok)]
                        break
            if cuts:
                cuts = [0] + [c - 1 if tok[c - 1] in "ˈˌ" else c for c in cuts[1:-1]] + [len(tok)]
                ph += [re.sub("T$", "t", tok[a:b]) if x != "a" else "ə" for a, b, x in zip(cuts, cuts[1:], w)]
                k += n
            else:
                ph.append(tok)
                k += 1
        if len(ph) != len(words):
            raise ValueError(f"{len(words)} words, {len(ph)} sound groups: {chunk!r} -> {' '.join(ph)}")
        for i, w in enumerate(words):
            for want, say in self.SAY.items():
                if tuple(words[i: i + len(want)]) == want:
                    ph[i: i + len(want)] = say
            if w == "i" and ph[i] == "I":                 # unstressed, the voice swallows it
                ph[i] = "ˌI"
            nxt = words[i + 1] if i + 1 < len(words) else ""
            joined = i + 1 < len(words) and chunk[spans[i][1]: spans[i + 1][0]] == "-"
            if (w in self.TENS and nxt in self.ONES) or (w in ("eighteen", "nineteen") and (nxt in self.TENS or nxt.endswith("teen") or nxt.endswith("ties"))) or joined:
                ph[i] = ph[i].replace("ˈ", "ˌ")           # eighty-FIVE, self-EVIDENT
        return [(i, j, x) for (i, j), x in zip(spans, ph)]

    def words(self, text):
        out = self.chunk(text.strip())
        for a, b in self.E2M:
            out = out.replace(a, b)
        out = re.sub("(\\S)\u0329", r"ᵊ\1", out)          # the n of "wasn't"
        out = out.replace("o^ʊ", "O").replace("ɜːɹ", "ɜɹ").replace("ɜː", "ɜɹ").replace("ɪə", "iə").replace("ː", "")
        return out.replace("o", "ɔ").replace("ɾ", "T").replace("^", "").replace("ɹɹ", "ɹ")


G2P = None
TAKE_END = " ðæts ðɪ ˈɛnd."
FRAME = 0.025                        # the voice counts in steps of 25 ms
DUR, SET = b"/encoder/Clip_output_0", b"/encoder/Clip_output_X"


def phones(line):
    """The whole take a line is spoken in, and for each line in it the words and marks (see Espeak.line)."""
    global G2P
    G2P = G2P or Espeak()
    out, parts = "", []
    for t in line["take"]:
        ph, items = G2P.line(t, bool(line["run"]))
        out += " " if out else ""
        parts.append([[k, a, b, c + len(out), d + len(out)] for k, a, b, c, d in items])
        out += ph
    if line["tail"]:
        out += TAKE_END       # said after the last letter, then cut off: a last word on its own is swallowed
    return out, parts


def key(line):
    """A take is named by all that shapes it, so an unchanged line is never spoken again."""
    ph, _ = phones(line)
    return hashlib.sha256(f"3|{VOICE}|{line['speed']:.3f}|{line['beat']}|{line['part']}|{sorted(PAUSE.items())}|{'rings' if line['beat'] else 'runs' if line['run'] else ''}|{ph}".encode()).hexdigest()[:16]


def voice_model(threads):
    """Kokoro with its timing opened up: how long each sound lasts can be read (DUR) and set (SET).
    The change is made to the bytes in memory; the model file stays as downloaded."""
    import onnxruntime as ort
    ort.disable_telemetry_events()

    def vi(x):
        o = b""
        while True:
            c, x = x & 127, x >> 7
            o += bytes([c | (128 if x else 0)])
            if not x:
                return o

    def field(f, b):
        return vi(f << 3 | 2) + vi(len(b)) + b
    raw = bytearray((RAW / "model/kokoro-v1.0.onnx").read_bytes())
    at = raw.find(b"\n\x16" + DUR + b"\x12\x16/encoder/Cast_output_0")
    assert at > 0, "not the voice model this was written for"
    raw[at + 2: at + 2 + len(SET)] = SET
    shape = b"".join(field(1, field(2, d)) for d in (b"one", b"sounds"))
    typ = field(1, vi(1 << 3) + vi(1) + field(2, shape))
    opts = ort.SessionOptions()
    opts.intra_op_num_threads, opts.log_severity_level = threads, 3
    return ort.InferenceSession(bytes(raw) + field(7, field(11, field(1, SET) + field(2, typ)) + field(12, field(1, DUR))), opts, providers=["CPUExecutionProvider"])


def silence(x, a, b, thr=0.008, win=0.005):
    """The longest quiet stretch of x around the seconds a to b, as (start, end)."""
    r, w = loud(x[max(0, int(a * SR)): int(b * SR)], win)
    best, i, a = (0, 0), 0, max(0, int(a * SR)) / SR
    while i < len(r):
        j = i
        while j < len(r) and r[j] < thr:
            j += 1
        if j - i > best[1] - best[0]:
            best = (i, j)
        i = max(j, i + 1)
    return a + best[0] * w, a + best[1] * w


def speak(part, parts):
    LINES.mkdir(parents=True, exist_ok=True)
    todo = [l for s in load_script() for l in s["lines"] if not (LINES / f"{key(l)}.json").exists()][part::parts]
    if not todo:
        return print("nothing to speak")
    vocab = json.loads((RAW / "kokoro_onnx/pkg/kokoro_onnx/config.json").read_text())["vocab"]
    sess, style = voice_model(max(1, 6 // parts)), np.load(RAW / "model/voices-v1.0.bin")[VOICE]
    for l in todo:
        ph, takes = phones(l)
        assert not {c for c in ph if c not in vocab}, f"sounds the voice does not have: {ph}"
        assert len(ph) <= 508, f"line too long: {l['say'][:60]}"
        feed = {"tokens": np.array([[0, *[vocab[c] for c in ph], 0]], dtype=np.int64), "style": style[len(ph)].astype(np.float32).reshape(1, -1),
                "speed": np.array([l["speed"]], dtype=np.float32), SET.decode(): np.ones((1, len(ph) + 2), np.float32)}
        d = sess.run([DUR.decode()], feed)[0].reshape(-1).copy()            # d[i + 1] is how long ph[i] lasts, in frames
        items = [it for t in takes for it in t]
        run = on_the_beat(d, items, l["beat"]) if l["beat"] else run_on(d, items, ph) if l["run"] else set()       # the marks inside a run of letters keep its rhythm

        def render():
            feed[SET.decode()] = d.reshape(1, -1)
            x = sess.run(["audio"], feed)[0].reshape(-1)
            t = np.concatenate([[0], np.cumsum(d)]) * FRAME
            assert abs(len(x) / SR - t[-1]) < 0.03, "the timing no longer adds up"
            return x, t
        x, t = render()
        for turn in range(0 if l["only"] else 2):                # measure each pause in the sound, then lengthen or shorten the mark's own time
            off = 0
            for i, it in enumerate(items):
                if it[0] != "p" or i + 1 == len(items) or items[i + 1][0] == "p" or i in run:
                    continue
                k = i
                while k and items[k - 1][0] == "p":
                    k -= 1
                marks = "".join(ph[q[3]: q[4]] for q in items[k: i + 1]).replace("...", "…")
                lim = [PAUSE[c] for c in marks if c in PAUSE]
                if not lim or k == 0:
                    continue
                lo, hi = max(lim)
                a, b = silence(x, t[items[k][3] + 1] - 0.3, t[items[i + 1][3] + 1] + 0.12)
                add = int(round((min(max(b - a, lo), hi) - (b - a)) / FRAME))
                if add:
                    span = list(range(items[k][3] + 1, items[i + 1][3] + 1))         # the mark and the space after it
                    for n in range(abs(add)):
                        q = span[n % len(span)] if add > 0 else max(span, key=lambda z: d[z])
                        if add < 0 and d[q] <= 1:                                     # nothing left in the mark: take it from the sound before
                            q = span[0] - 1
                            if d[q] <= 5:
                                break
                        d[q] += 1 if add > 0 else -1
                    off = max(off, abs(add))
            if off < (1 if turn == 0 else 4):              # a tenth of a second off is worth one more go
                break
            x, t = render()
        mine = takes[l["part"]]
        words = [[a, b, t[c + 1], t[e + 1]] for k, a, b, c, e in mine if k == "w"]
        lo = 0 if l["part"] == 0 else (t[mine[0][3] + 1] - 0.05 if l["only"] else np.mean(silence(x, t[takes[l["part"] - 1][-1][3] + 1] - 0.3, words[0][2] + 0.12)))
        if l["part"] + 1 < len(takes):
            nxt = t[takes[l["part"] + 1][0][3] + 1]
            hi = nxt - 0.05 if l["only"] else np.mean(silence(x, t[mine[-1][3] + 1] - 0.3, nxt + 0.12))
        else:
            hi = np.mean(silence(x, words[-1][3] - 0.1, t[len(ph) - len(TAKE_END) + 2])) if l["tail"] else t[-1]
        x = x[int(lo * SR): int(hi * SR)].copy()
        cut0, x = (0.0, x) if l["run_on"] else trim(x)
        fade = np.linspace(0, 1, 96, dtype=np.float32)
        x[:96] *= fade
        x[-96:] *= fade[::-1]
        words = [[a, b, round(float(np.clip(p - lo - cut0, 0, len(x) / SR)), 4), round(float(np.clip(q - lo - cut0, 0, len(x) / SR)), 4)] for a, b, p, q in words]
        write_wav(LINES / f"{key(l)}.wav", x)
        (LINES / f"{key(l)}.json").write_text(json.dumps({"say": l["say"], "sounds": ph, "words": words}, ensure_ascii=False) + "\n")
        print(f"{len(x) / SR:5.1f}s {ph[:150]}", flush=True)


def on_the_beat(d, items, beat):
    """Give the letters of a run (three or more in a row) the same step, about six tenths of it sound. Returns the marks inside the run."""
    runs, inside = [[]], set()
    for i, it in enumerate(items):
        if it[0] == "w" and it[2] - it[1] == 1:
            runs[-1].append(i)
        elif it[0] == "w":
            runs.append([])
    for run in (r for r in runs if len(r) > 2):
        for i, nxt in zip(run, run[1:] + [None]):
            a, b = items[i][3] + 1, items[i][4] + 1
            want = min(0.6 * beat, 0.34) / FRAME if nxt else 20 if i > len(items) - 3 else 14       # the last letter rings out
            w = np.array([0.3 if x < b - a - 1 else 1.0 for x in range(b - a)])      # the vowel or hum at the end takes most of it
            if d[a:b].sum() < want:
                d[a:b] = np.maximum(1, np.round(d[a:b] + (want - d[a:b].sum()) * w / w.sum()))
            if nxt:
                c = items[nxt][3] + 1
                left = int(max(c - b, round(beat / FRAME) - d[a:b].sum()))
                d[b:c] = left // (c - b)
                d[b: b + left % (c - b)] += 1
                inside |= set(range(i + 1, nxt))
    return inside


def run_on(d, items, ph):
    """A run of letters keeps the voice's own flow. Only two things are set: the same letter twice (I, I) gets a small catch between the
    two, so that both are heard, and the rest between two groups stays short. Returns the marks inside the run."""
    letter = [it[0] == "w" and it[2] - it[1] == 1 for it in items]
    inside = {i for i in range(1, len(items) - 1) if items[i][0] == "p" and letter[i - 1] and letter[i + 1]}
    for a, b, x, y in zip(items, items[1:], letter, letter[1:]):
        if x and y and ph[a[3]: a[4]] == ph[b[3]: b[4]]:
            d[a[4] + 1] = max(d[a[4] + 1], 2)
    for i in inside:
        d[items[i][3] + 1], d[items[i][4] + 1] = min(d[items[i][3] + 1], 5), min(d[items[i][4] + 1], 3)
    return inside


# ---------- audio ----------
def write_wav(p, x):
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def read_wav(p):
    with wave.open(str(p)) as w:
        assert w.getframerate() == SR and w.getnchannels() == 1
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32767


def loud(x, win=0.02):
    n = int(SR * win)
    k = len(x) // n
    return np.sqrt((x[: k * n].reshape(k, n) ** 2).mean(axis=1) + 1e-12), win


def trim(x, thr=0.006, keep=0.04):
    r, win = loud(x)
    on = np.flatnonzero(r > thr)
    if not len(on):
        return 0.0, x
    a = max(0, int((on[0] * win - keep) * SR))
    return a / SR, x[a: int(((on[-1] + 1) * win + keep) * SR)]


def level(x, to=0.078, keep=0.35):
    """Bring a line to the common loudness, leaving about a third of its own difference."""
    r, _ = loud(x)
    r = np.sqrt((r[r > 0.01] ** 2).mean())
    return x * (to / r) ** (1 - keep)


def recording(sid):
    hits = [p for p in sorted((HERE / "voice" / CUT).glob(f"{sid}.*")) if p.suffix.lower() in (".wav", ".m4a", ".mp3", ".aiff", ".aif", ".flac")]
    if not hits:
        return None
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(hits[0]), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = trim(np.frombuffer(raw, dtype="<f4").copy(), thr=0.01)[1]
    return x / max(1e-6, np.abs(x).max()) * 0.8


def fit_lines(x, synth):
    """Start and end of every line in a scene recording. The pauses that end the lines are chosen all together: each line
    should last about as long as the synthetic one (at this speaker's own pace), and long pauses are likelier line ends."""
    total, n = len(x) / SR, len(synth)
    r, win = loud(x)
    quiet = r < max(0.012, np.percentile(r, 60) * 0.12)
    gaps, i = [(0.0, 0.0)], 0
    while i < len(quiet):
        j = i
        while j < len(quiet) and quiet[j]:
            j += 1
        if (j - i) * win >= 0.15 and i > 0 and j < len(quiet):
            gaps.append((i * win, j * win))
        i = max(j, i + 1)
    gaps.append((total, total))
    if len(gaps) < n + 1:                       # hardly any pauses: fall back to proportional times
        e = np.concatenate([[0], np.cumsum(synth) / sum(synth) * total])
        return list(zip(e[:-1], e[1:]))
    m = len(gaps)
    typical = np.median(sorted((b - a for a, b in gaps[1:-1]), reverse=True)[: n - 1]) if n > 1 else 0
    pace = (total - typical * (n - 1)) / sum(synth)
    cost, back = np.full((n + 1, m), np.inf), np.zeros((n + 1, m), int)
    cost[0][0] = 0
    for k in range(1, n + 1):
        want = synth[k - 1] * pace
        for b in range(k, m):
            if (k == n) != (b == m - 1):
                continue
            for a in range(k - 1, b):
                dur = gaps[b][0] - gaps[a][1]
                if dur <= 0 or cost[k - 1][a] == np.inf:
                    continue
                c = cost[k - 1][a] + ((dur - want) / (0.12 * want + 0.25)) ** 2 - 3 * min(1.0, (gaps[b][1] - gaps[b][0]) / max(typical, 0.2))
                if c < cost[k][b]:
                    cost[k][b], back[k][b] = c, a
    ends, b = [], m - 1
    for k in range(n, 0, -1):
        ends.append(b)
        b = back[k][b]
    ends = [0] + ends[::-1]
    return [(gaps[ends[k]][1], gaps[ends[k + 1]][0]) for k in range(n)]


def stamp(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def caption_chunks(text, limit=84):
    """Split a line into captions of at most two 42-character rows, at sentence or phrase ends where possible: (start, end) in text."""
    out, cur = [], None
    for m in re.finditer(r"by luck are less than one in ten million\.|\S+", text):   # the number stays in one piece
        n = cur[1] - cur[0] if cur else 0
        if cur and (m.end() - cur[0] > limit or (n > 34 and text[cur[1] - 1] in ".?!:") or (n > 56 and text[cur[1] - 1] in ",;")):
            out.append(cur)
            cur = None
        cur = (cur[0], m.end()) if cur else (m.start(), m.end())
    out.append(cur)
    if len(out) > 1 and out[-1][1] - out[-1][0] < 14 and out[-1][1] - out[-2][0] < limit:
        out[-2:] = [(out[-2][0], out[-1][1])]
    return out


def when(at, k):
    """The time place k of the spoken text is heard: between the starts and ends of its words, in proportion."""
    return float(np.interp(k, [a for a, _ in at], [b for _, b in at]))


def spoken(line, k):
    """The place in the spoken text that place k of the caption text stands for."""
    for (a, p), (b, q) in zip(line["pair"], line["pair"][1:]):
        if a <= k <= b and b > a:
            return p + (q - p) * (k - a) / (b - a)
    return len(line["say"])


def readable(l, at):
    """The spoken text for the pictures and sounds to look words up in: where the script gives a word's sounds, the word itself."""
    say, cuts, p = "", [], 0                                      # cuts: a stretch of the spoken text and where it now is
    for (ti, si), (tj, sj) in zip(l["pair"], l["pair"][1:]):
        n, new = len(say), l["text"][ti:tj] if "/" in l["say"][si:sj] else l["say"][si:sj]
        say += new
        if sj > si:
            cuts.append((si, sj, n, len(say)))

    def move(i):
        for si, sj, a, b in cuts:
            if i <= sj:
                return a + (i - si if b - a == sj - si else round((i - si) * (b - a) / (sj - si)))
        return len(say)
    return {"say": say, "at": [[move(i), round(z, 3)] for i, z in at]}


def assemble():
    OUT.mkdir(parents=True, exist_ok=True)
    audio, scenes, t, caps = [], [], 0.0, []

    def push(x):
        nonlocal t
        audio.append(x)
        t += len(x) / SR

    def rest(sec):
        push(np.zeros(int(SR * sec), np.float32))

    def after(l, x):
        """The silence after a line."""
        if l["run_on"]:
            return 0.0
        return HOLD + l["pause"] if l["pause"] else GAP + min(0.22, 0.016 * len(x) / SR) + (0.12 if l["say"].rstrip('"')[-1] == "?" else 0)

    for s in load_script():
        t0, lines, ats = t, [], []
        synth = [level(read_wav(LINES / f"{key(l)}.wav")) for l in s["lines"]]
        rec = recording(s["id"])
        rest(LEAD + s["lines"][0]["lead"])
        if rec is not None:
            base = t
            spans = fit_lines(rec, [len(x) / SR for x in synth])
            lines = [(base + a, base + b) for a, b in spans]
            push(rec)
            rest(after(s["lines"][-1], rec[-SR:]))
        else:
            for x, l in zip(synth, s["lines"]):
                lines.append((t, t + len(x) / SR))
                push(x)
                rest(after(l, x))
        rest(TAIL)
        for l, (a, b), x in zip(s["lines"], lines, synth):          # a recording is stretched over the synthetic words
            k, at = (b - a) / (len(x) / SR), []
            for i, j, p, q in json.loads((LINES / f"{key(l)}.json").read_text())["words"]:
                at += [(i, a - t0 + p * k), (j, a - t0 + q * k)]
            ats.append(at)
        scenes.append({"id": s["id"], "title": s["title"], "start": round(t0, 4), "end": round(t, 4), "recorded": rec is not None,
                       "lines": [{"text": l["text"], **readable(l, at), "start": round(a - t0, 4), "end": round(b - t0, 4)}
                                 for l, (a, b), at in zip(s["lines"], lines, ats)]})
        for l, (a, b), at in zip(s["lines"], lines, ats):
            for i, j in caption_chunks(l["text"]):
                caps.append((max(a, t0 + when(at, spoken(l, i)) - 0.05), min(b, t0 + when(at, spoken(l, j)) + 0.1), l["text"][i:j]))
    x = np.concatenate(audio)
    write_wav(OUT / "narration.wav", x)
    line = json.dumps({"duration": round(t, 4), "scenes": scenes}, ensure_ascii=False)
    (OUT / "timeline.json").write_text(line + "\n")
    (OUT / "timeline.js").write_text(f"window.TIMELINE={line};\n")
    srt = []
    for i, (a, b, p) in enumerate(caps):
        nxt = caps[i + 1][0] if i + 1 < len(caps) else b + 1
        srt.append(f"{i + 1}\n{stamp(a)} --> {stamp(min(max(b + 0.25, a + 1.0), nxt - 0.01))}\n{p}\n")
    (OUT / "captions.srt").write_text("\n".join(srt))
    words = sum(len(l["text"].split()) for s in scenes for l in s["lines"])
    print(f"{t / 60:.2f} minutes, {words} words, {len(caps)} captions")
    for s in scenes:
        print(f"  {s['id']:9s} {s['start']:7.1f}  {s['end'] - s['start']:5.1f}s{'  (your recording)' if s['recorded'] else ''}")


if __name__ == "__main__":
    if sys.argv[1] == "speak":
        a, b = (sys.argv[2] if len(sys.argv) > 2 else "0/1").split("/")
        speak(int(a), int(b))
    else:
        assemble()
