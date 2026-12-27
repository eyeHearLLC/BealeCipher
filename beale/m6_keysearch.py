"""M6: key-text search with sliding start position (robust to an unknown starting word and to
moderate miscounting, since a partly-correct decode still scores far above noise).

For a candidate text with word initials W and a cipher c, every start s gives the decode
W[s + c_i - 1]; its mean quadgram log10-prob is computed for all s (numba). Each text gets
z = (best - mean over starts) / sd over starts; for noise, z ~ sqrt(2 ln N_starts) ~ 4.5-5.5.

    .venv/bin/python -m beale.m6_keysearch calibrate
    .venv/bin/python -m beale.m6_keysearch search B3 [B1 ...]
"""
import json
import re
import unicodedata
import sys
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.ngram import NGram, strip_gutenberg  # noqa: E402

P4 = NGram.load().p4.astype(np.float64)
CORPUS_DIRS = [ROOT / "data/corpus/gutenberg", ROOT / "data/corpus/keys"]


# Tokenizer (v3, 2026-12-04). A word is a run of letters joined by single apostrophes and, by
# default, hyphens ("don't", "o'clock", "self-evident" = one word each). With split_hyphens=True a
# hyphenated word counts as two, which is how Beale numbered the Declaration for B2.
#   v1 used [A-Za-z] and the ASCII apostrophe only: typographic apostrophes ("don’t") and accented
#      letters ("naïve") split one word into two, shifting the numbering of every later word.
#   v2 fixed that (any letter; ’ ‘ ʼ are apostrophes).
#   v3 also maps the cp1252 apostrophes \x91/\x92 (mis-decoded files) and removes transcription
#      markup that was never part of the printed text: page anchors "[Pg 12]", "[Page 12]", "{12}",
#      "[iv]", and the labels "[Footnote", "[Illustration", "[Sidenote", "[Transcriber's Note".
TOKENIZER = "v3"
WORD_RE = re.compile(r"[^\W\d_]+(?:['\-][^\W\d_]+)*")
WORD_RE_HSPLIT = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)*")
_ANCHOR = re.compile(r"[\[{]\s*(?:(?:pg|page|p)\s*[.:]?\s*)?(?:\d+|[ivxlcdm]+)\s*[\]}]", re.I)
_LABEL = re.compile(r"\[\s*(?:Footnote|Illustration|Sidenote|Transcriber['\u2019]?s?\s+Notes?)\b", re.I)


def clean_markup(text: str) -> str:
    for a in ("\u2019", "\u2018", "\u02bc", "\x92", "\x91"):
        if a in text:
            text = text.replace(a, "'")
    if "[" in text or "{" in text:
        text = _LABEL.sub("[", _ANCHOR.sub(" ", text))
    return text


def tokenize(text: str, split_hyphens: bool = False) -> list:
    return (WORD_RE_HSPLIT if split_hyphens else WORD_RE).findall(clean_markup(text))


class _Fold(dict):
    """str.translate table: a letter -> its unaccented lower-case ASCII base ('É' -> 'e');
    letters with no ASCII base (Greek, Cyrillic, ...) -> 'x' so the word still counts."""
    def __missing__(self, o):
        c = unicodedata.normalize("NFKD", chr(o))[:1].lower()
        v = c if "a" <= c <= "z" else "x"
        self[o] = v
        return v


_FOLD = _Fold()


def word_initials(text: str, split_hyphens: bool = False) -> np.ndarray:
    s = "".join(w[0] for w in tokenize(text, split_hyphens))
    if not s.isascii():
        s = s.translate(_FOLD)
    return np.frombuffer(s.lower().encode("ascii"), np.uint8).astype(np.int64) - 97


@njit(parallel=True, cache=True)
def slide_scores(W, c, p4):
    n = len(c)
    maxc = 0
    for x in c:
        if x > maxc:
            maxc = x
    N = len(W) - maxc + 1
    out = np.full(max(N, 1), -9.0)
    if N <= 0:
        return out
    for s in prange(N):
        tot = 0.0
        m = 0
        for i in range(n - 3):
            a = W[s + c[i] - 1]
            b = W[s + c[i + 1] - 1]
            cc = W[s + c[i + 2] - 1]
            d = W[s + c[i + 3] - 1]
            tot += p4[((a * 26 + b) * 26 + cc) * 26 + d]
            m += 1
        out[s] = tot / m
    return out


def _llr_table():
    """log2 P(letter in English text) / P(letter as a word initial): per-letter evidence that a
    decoded letter is plaintext rather than an arbitrary word initial. Robust to scattered errors."""
    from beale.m3_models import INIT
    from beale.homophonic import ENG
    pinit = np.bincount(INIT[:3_000_000], minlength=26).astype(float) + 1
    pinit /= pinit.sum()
    return np.log2(ENG / pinit)


LLR = _llr_table()


@njit(parallel=True, cache=True)
def slide_llr(W, c, llr):
    n = len(c)
    maxc = 0
    for x in c:
        if x > maxc:
            maxc = x
    N = len(W) - maxc + 1
    out = np.full(max(N, 1), -9.0)
    if N <= 0:
        return out
    for s in prange(N):
        tot = 0.0
        for i in range(n):
            tot += llr[W[s + c[i] - 1]]
        out[s] = tot / n
    return out


@njit(cache=True)
def drift_dp(W, c, s, llr, block, dmax, penalty):
    """Best total LLR when the offset may change between key blocks of `block` words
    (offset in [-dmax, dmax], each change costs `penalty` bits). Returns (total bits, n changes)."""
    n = len(c)
    maxc = 0
    for x in c:
        if x > maxc:
            maxc = x
    nb = maxc // block + 1
    nd = 2 * dmax + 1
    B = np.zeros((nb, nd))
    for i in range(n):
        b = (c[i] - 1) // block
        for k in range(nd):
            j = s + c[i] - 1 + (k - dmax)
            if 0 <= j < len(W):
                B[b, k] += llr[W[j]]
    best = B[0].copy()
    for b in range(1, nb):
        m = best.max()
        new = np.empty(nd)
        for k in range(nd):
            stay = best[k]
            move = m - penalty
            new[k] = B[b, k] + (stay if stay >= move else move)
        best = new
    return best.max()


def scan_text(W, c, top_k=20):
    c = np.asarray(c, np.int64)
    q = slide_scores(W, c, P4)
    u = slide_llr(W, c, LLR)
    if len(u) < 2:
        return None
    bq, bu = int(np.argmax(q)), int(np.argmax(u))
    # stage 2: drift-tolerant refinement of the top-k unigram starts; null = same refinement on
    # random starts
    rng = np.random.default_rng(0)
    cand = np.argsort(u)[::-1][:top_k]
    drift = np.array([drift_dp(W, c, int(s), LLR, 50, 15, 8.0) for s in cand])
    rnd = rng.choice(len(u), size=min(200, len(u)), replace=False)
    drift_null = np.array([drift_dp(W, c, int(s), LLR, 50, 15, 8.0) for s in rnd])
    bd = int(np.argmax(drift))
    return {"quad_best": float(q[bq]), "quad_start": bq + 1, "quad_z": float((q[bq] - q.mean()) / (q.std() + 1e-12)),
            "llr_best": float(u[bu]), "llr_start": bu + 1, "llr_z": float((u[bu] - u.mean()) / (u.std() + 1e-12)),
            "drift_best_bits": float(drift[bd]), "drift_start": int(cand[bd]) + 1,
            "drift_z_vs_random_starts": float((drift[bd] - drift_null.mean()) / (drift_null.std() + 1e-12)),
            "n_starts": int(len(u))}


def load_texts():
    for d in CORPUS_DIRS:
        for f in sorted(d.glob("*.txt")):
            yield f.name, strip_gutenberg(f.read_text(errors="ignore"))


def calibrate():
    """Bury the DoI inside a long text; can B2 find it (Beale numbering and plain count)?"""
    d = json.loads((ROOT / "data/derived/doi_beale.json").read_text())
    beale_init = np.array([ord(e["word"][0].lower()) - 97 if e["word"][0].isalpha() else 0 for e in d["words"]])
    plain = word_initials(" ".join(t[0] for t in json.loads((ROOT / "data/sources/wikisource.json").read_text())["doi_tokens"]))
    host = word_initials(strip_gutenberg((ROOT / "data/corpus/gutenberg/pg1404.txt").read_text(errors="ignore")))
    b2 = [x for x in S.load_ciphers()["B2"]]
    res = {}
    for lab, doi in (("beale_numbering", beale_init), ("plain_word_count", plain)):
        W = np.concatenate([host[:50_000], doi, host[50_000:]])
        r = scan_text(W, b2)
        r["true_start"] = 50_001
        res[lab] = r
        print("B2 vs DoI buried in Federalist,", lab, r)
    # how B3/B1 sized subsets of B2 fare (power at shorter length)
    for n in (520, 618):
        W = np.concatenate([host[:50_000], plain, host[50_000:]])
        r = scan_text(W, b2[:n])
        print(f"first {n} numbers of B2, plain-count DoI:", r)
        res[f"B2_first_{n}_plain"] = r
    # noise: B3 against the host alone
    r = scan_text(host, S.load_ciphers()["B3"])
    print("B3 vs Federalist (noise reference):", r)
    res["noise_B3_federalist"] = r
    (ROOT / "results/M6_calibration.json").write_text(json.dumps(res, indent=1))


def search(targets):
    C = S.load_ciphers()
    rows = []
    for name, txt in load_texts():
        W = word_initials(txt)
        row = {"text": name, "words": int(len(W))}
        for t in targets:
            c = C[t] if t != "B1_in_key" else [x for x in C["B1"] if x <= 1312]
            r = scan_text(W, c)
            row[t] = r
        rows.append(row)
        print(name, len(W), {t: (round(row[t]["quad_z"], 1), round(row[t]["llr_z"], 1),
                                 round(row[t]["drift_z_vs_random_starts"], 1), row[t]["llr_start"]) if row[t] else None
                             for t in targets}, flush=True)
    (ROOT / f"results/M6_search_{'_'.join(targets)}.json").write_text(json.dumps(rows, indent=1))
    return rows


if __name__ == "__main__":
    if sys.argv[1] == "calibrate":
        calibrate()
    else:
        search(sys.argv[2:])


@njit(parallel=True, cache=True)
def slide_drift(W, c, llr, block, dmax, penalty):
    """drift_dp for every start s (parallel)."""
    maxc = 0
    for x in c:
        if x > maxc:
            maxc = x
    N = len(W) - maxc - dmax
    out = np.full(max(N, 1), -1e9)
    for s in prange(dmax, max(N, dmax)):
        out[s] = drift_dp(W, c, s, llr, block, dmax, penalty)
    return out
