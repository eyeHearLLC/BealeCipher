"""M8.39: Peter Pilgrim's claim worked backwards from its one checkable detail (H256, H257).

bealedeciphered.com (read 2026-12-06) says "the cipher begins with the phrase 'noe sooner sed than
done' (sic)". The crib `noesoonersedthandone` has 20 letters; the first 20 numbers of B1 and of B3
are each 20 distinct numbers, so no crib can be refuted by the ciphertext alone. Only a key can.

Stages (run in this order; the real crib is scored only in `real`, after `freeze` is committed):

    .venv/bin/python -I beale/m839_pilgrim.py build      # word streams of every held text (cache)
    .venv/bin/python -I beale/m839_pilgrim.py null       # DoI shuffled-crib null, corpus decoys,
                                                         # planted controls, spelling-detector control
    .venv/bin/python -I beale/m839_pilgrim.py freeze     # writes data/derived/pilgrim_crib/frozen.json
    .venv/bin/python -I beale/m839_pilgrim.py real       # the real crib, the real spelling counts

Declaration sub-family (H256a): Beale's numbering (1312 words) and the plain sequential text
(1322), rules first / second / third / last letter, "any letter of the word", reversed count, and
letter count; constant offsets +-100 words (+-500 letters). Statistic per configuration: the most
crib letters matched at any offset. Null: shuffles of the crib's own letters (same letters, new
positions), family-wise min-p threshold at alpha = 0.01.

Corpus sub-family (H256b): first and last letters of every held text at every start (constant
offset). Threshold: the smallest match count k whose expected number of chance hits over every
(text, start, rule, cipher), from each text's own letter frequencies (Poisson-binomial), is <= 0.01;
checked against shuffled-crib decoys on a sample of texts (an inflation factor is applied if the
model under-predicts). Planted control: the crib planted in random hosts, cleanly numbered and with
Beale's Declaration slip rate (drift_refine.slipped_numbering).

Spelling (H257): rates of `noe` used as "no" and `sed` used as "said" in hand-keyed period corpora
(Evans-TCP by date, ECCO-TCP by date, DocSouth), by context patterns frozen here.
"""
import json
import math
import re
import sys
import time
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from numba import njit  # noqa: E402

from beale.m6_keysearch import tokenize  # noqa: E402
from beale.ngram import strip_gutenberg  # noqa: E402

OUT = ROOT / "data/derived/pilgrim_crib"
CRIB = "noesoonersedthandone"
ALPHA = 0.01
SEED = 839
N_SHUF = 2000


def log(msg):
    OUT.mkdir(parents=True, exist_ok=True)
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(OUT / "run.log", "a") as f:
        f.write(line + "\n")


def ciphers():
    c = json.loads((ROOT / "data/ciphers.json").read_text())
    return {"B1": np.array(c["b1"][:20], np.int64), "B3": np.array(c["b3"][:20], np.int64)}


def crib_codes(s=CRIB):
    return np.frombuffer(s.encode(), np.uint8).astype(np.int64) - 97


# ---------------------------------------------------------------- word and letter streams

def _letters(word):
    w = "".join(ch for ch in word.lower() if "a" <= ch <= "z")
    return w


def word_rule_streams(words):
    """words -> dict rule -> int8 array (letter code per word, -1 where the word lacks it)."""
    ws = [_letters(w) for w in words]
    def col(f):
        return np.array([ord(f(w)) - 97 if f(w) else -1 for w in ws], np.int8)
    return {
        "first": col(lambda w: w[:1]),
        "second": col(lambda w: w[1:2]),
        "third": col(lambda w: w[2:3]),
        "last": col(lambda w: w[-1:]),
    }, ws


def doi_keys():
    """-> {numbering: list of words}; Beale's 1312 and the plain sequential 1322."""
    from beale import doi
    beale = [w["word"] for w in json.loads((ROOT / "data/derived/doi_beale.json").read_text())["words"]]
    num = doi.numbering("sequential")
    plain = [num[i] for i in sorted(num)]
    return {"beale": beale, "plain": plain}


# ---------------------------------------------------------------- Declaration sub-family

DOI_RULES = ["first", "second", "third", "last", "any", "reversed", "letters"]
DOI_OFF_WORDS = 100
DOI_OFF_LETTERS = 500


def doi_tables(words):
    """Precompute, per rule, a function (positions -> letters matrix over offsets) as arrays.
    Returns dict rule -> (letter array L, offsets array) where the letter at 1-based number n under
    offset o is L[n - 1 + o] (rules on words) or the letter-stream letter (rule 'letters')."""
    st, ws = word_rule_streams(words)
    n = len(ws)
    anyset = np.zeros((n, 26), bool)
    for i, w in enumerate(ws):
        for ch in set(w):
            anyset[i, ord(ch) - 97] = True
    lets = np.frombuffer("".join(ws).encode(), np.uint8).astype(np.int64) - 97
    return {"words": st, "any": anyset, "letters": lets, "n": n}


def doi_score(tab, rule, nums, crib):
    """Max over offsets of the number of crib letters matched; returns (best, offset)."""
    best, arg = -1, 0
    if rule == "letters":
        L = tab["letters"]
        rng = range(-DOI_OFF_LETTERS, DOI_OFF_LETTERS + 1)
        for o in rng:
            idx = nums - 1 + o
            ok = (idx >= 0) & (idx < len(L))
            m = int(np.sum(L[idx[ok]] == crib[ok]))
            if m > best:
                best, arg = m, o
        return best, arg
    n = tab["n"]
    for o in range(-DOI_OFF_WORDS, DOI_OFF_WORDS + 1):
        if rule == "reversed":
            idx = n - nums + o          # word n+1-k (1-based) -> index n-k, shifted
        else:
            idx = nums - 1 + o
        ok = (idx >= 0) & (idx < n)
        if rule == "any":
            m = int(np.sum(tab["any"][idx[ok], crib[ok]]))
        else:
            src = tab["words"]["first" if rule == "reversed" else rule]
            m = int(np.sum(src[idx[ok]] == crib[ok]))
        if m > best:
            best, arg = m, o
    return best, arg


def doi_configs():
    return [(nb, r, c) for nb in ("beale", "plain") for r in DOI_RULES for c in ("B1", "B3")]


def doi_stat_matrix(cribs):
    """cribs: (K, 20) -> (K, n_configs) best-match matrix."""
    keys = doi_keys()
    tabs = {nb: doi_tables(w) for nb, w in keys.items()}
    C = ciphers()
    cfg = doi_configs()
    M = np.zeros((len(cribs), len(cfg)), np.int64)
    for j, (nb, r, c) in enumerate(cfg):
        for k, cr in enumerate(cribs):
            M[k, j] = doi_score(tabs[nb], r, C[c], cr)[0]
    return M, cfg


def shuffled_cribs(n, seed=SEED):
    rng = np.random.default_rng(seed)
    base = crib_codes()
    return np.array([rng.permutation(base) for _ in range(n)])


def doi_null():
    cribs = shuffled_cribs(N_SHUF)
    M, cfg = doi_stat_matrix(cribs)
    # per-config p of each decoy against the other decoys (leave-one-out), then min over configs
    K = len(M)
    P = np.empty_like(M, dtype=float)
    for j in range(M.shape[1]):
        col = M[:, j]
        srt = np.sort(col)
        ge = K - np.searchsorted(srt, col, side="left")      # includes itself
        P[:, j] = ge / K                                       # (#others >= x + 1) / K
    minp = P.min(axis=1)
    thr = float(np.quantile(minp, ALPHA))
    return {"configs": [list(c) for c in cfg], "null_matrix": M.tolist(), "minp_threshold": thr,
            "n_shuffles": int(K)}


def doi_control(null, n_trials=200, seed=SEED + 1):
    """Plant a shuffled crib into the key stream itself under a random config and offset 0
    (clean) or with Beale's slip rate, and ask whether min-p clears the threshold."""
    from beale.drift_refine import DOI_SLIP_RATE, slipped_numbering
    rng = np.random.default_rng(seed)
    M = np.array(null["null_matrix"])
    K = len(M)
    cfg = [tuple(c) for c in null["configs"]]
    keys = doi_keys()
    C = ciphers()
    res = {"clean": 0, "slipped": 0, "n": n_trials}
    for t in range(n_trials):
        nb, r, c = cfg[rng.integers(len(cfg))]
        crib = rng.permutation(crib_codes())
        for mode in ("clean", "slipped"):
            words = list(keys[nb])
            nums = C[c]
            if mode == "slipped":
                numz, offs, _ = slipped_numbering(4000, DOI_SLIP_RATE, rng)
                tgt = []
                for v in nums:
                    hit = np.flatnonzero(numz == v)
                    tgt.append(int(offs[hit[0]]) if len(hit) else int(v) - 1)
                tgt = np.array(tgt)
            else:
                tgt = nums - 1
            tab = doi_tables(words)
            n = tab["n"]
            # write the crib into the stream the rule reads
            if r == "letters":
                L = tab["letters"].copy()
                for p, ch in zip(tgt, crib):
                    if 0 <= p < len(L):
                        L[p] = ch
                tab["letters"] = L
            elif r == "any":
                A = tab["any"].copy()
                for p, ch in zip(tgt, crib):
                    if 0 <= p < n:
                        A[p, ch] = True
                tab["any"] = A
            else:
                src = "first" if r == "reversed" else r
                W = tab["words"][src].copy()
                for p, ch in zip(tgt, crib):
                    q = (n - 1 - p) if r == "reversed" else p
                    if 0 <= q < n:
                        W[q] = ch
                tab["words"] = dict(tab["words"], **{src: W})
            # score all configs on this (only the planted numbering's table is altered)
            tabs = {k: doi_tables(v) for k, v in keys.items()}
            tabs[nb] = tab
            ps = []
            for j, (nb2, r2, c2) in enumerate(cfg):
                s = doi_score(tabs[nb2], r2, C[c2], crib)[0]
                ps.append((np.sum(M[:, j] >= s) + 1) / (K + 1))
            if min(ps) <= null["minp_threshold"]:
                res[mode] += 1
    res["power_clean"] = res["clean"] / n_trials
    res["power_slipped"] = res["slipped"] / n_trials
    return res


# ---------------------------------------------------------------- corpus streams

def corpus_files():
    files = []
    for p in sorted((ROOT / "data/raw/gutenberg_mirror").glob("*.txt")):
        files.append(("gutenberg_mirror", p))
    for p in sorted((ROOT / "data/corpus").rglob("*.txt")):
        files.append(("corpus", p))
    for p in sorted((ROOT / "data/raw/period_targets_ia").glob("*/*_djvu.txt")):
        files.append(("period_targets_ia", p))
    return files


def build():
    """Cache first- and last-letter streams of every held text (data/derived/pilgrim_crib/)."""
    OUT.mkdir(parents=True, exist_ok=True)
    files = corpus_files()
    F, L, names, lens = [], [], [], []
    t0 = time.time()
    for i, (src, p) in enumerate(files):
        try:
            t = p.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            log(f"skip {p}: {e}")
            continue
        if src != "period_targets_ia":
            t = strip_gutenberg(t)
        ws = [_letters(w) for w in tokenize(t)]
        ws = [w for w in ws if w]
        if len(ws) < 200:
            continue
        f = np.frombuffer("".join(w[0] for w in ws).encode(), np.uint8) - 97
        la = np.frombuffer("".join(w[-1] for w in ws).encode(), np.uint8) - 97
        F.append(f.astype(np.int8))
        L.append(la.astype(np.int8))
        names.append(f"{src}/{p.relative_to(ROOT)}")
        lens.append(len(ws))
        if i % 500 == 0:
            log(f"build {i}/{len(files)} texts, {sum(lens):,} words, {time.time() - t0:.0f} s")
    off = np.concatenate([[0], np.cumsum(lens)]).astype(np.int64)
    np.save(OUT / "first.npy", np.concatenate(F))
    np.save(OUT / "last.npy", np.concatenate(L))
    np.save(OUT / "offsets.npy", off)
    (OUT / "names.json").write_text(json.dumps(names))
    log(f"build done: {len(names)} texts, {off[-1]:,} words")


def load_streams():
    return (np.load(OUT / "first.npy"), np.load(OUT / "last.npy"), np.load(OUT / "offsets.npy"),
            json.loads((OUT / "names.json").read_text()))


@njit(cache=True)
def scan_text(S, a, b, pos, crib, hist):
    """S[a:b] one text's stream; pos 0-based numbers; -> (best, best_start); adds every start's
    match count to hist (len 21)."""
    n = b - a
    pmax = 0
    for p in pos:
        if p > pmax:
            pmax = p
    best, arg = -1, -1
    for s in range(0, n - pmax):
        m = 0
        for i in range(len(pos)):
            if S[a + s + pos[i]] == crib[i]:
                m += 1
        hist[m] += 1
        if m > best:
            best, arg = m, s
    return best, arg


def text_freqs(S, a, b):
    seg = S[a:b]
    seg = seg[seg >= 0]
    cnt = np.bincount(seg.astype(np.int64), minlength=26).astype(float)
    return cnt / max(cnt.sum(), 1)


def pb_tail(ps):
    """Poisson-binomial P(X >= k) for k = 0..len(ps)."""
    dist = np.zeros(len(ps) + 1)
    dist[0] = 1.0
    for p in ps:
        dist[1:] = dist[1:] * (1 - p) + dist[:-1] * p
        dist[0] *= (1 - p)
    return np.cumsum(dist[::-1])[::-1]


def expected_hits(F, Lst, off, crib, C):
    """Sum over texts, rules, ciphers of n_starts * P(X >= k); -> array over k."""
    E = np.zeros(21)
    for S in (F, Lst):
        for c in ("B1", "B3"):
            pos = C[c] - 1
            for t in range(len(off) - 1):
                a, b = off[t], off[t + 1]
                ns = (b - a) - pos.max()
                if ns <= 0:
                    continue
                fr = text_freqs(S, a, b)
                E += ns * pb_tail(fr[crib])
    return E


def corpus_null(F, Lst, off, names, n_texts=300, n_decoys=20, seed=SEED + 2):
    """Decoy check of the Poisson-binomial model: observed vs expected counts of starts with
    >= k matches, for shuffled cribs on a random sample of texts."""
    rng = np.random.default_rng(seed)
    C = ciphers()
    cribs = shuffled_cribs(n_decoys, seed=seed)
    sample = rng.choice(len(off) - 1, size=min(n_texts, len(off) - 1), replace=False)
    obs, exp = np.zeros(21), np.zeros(21)
    for cr in cribs:
        for S in (F, Lst):
            for c in ("B1", "B3"):
                pos = C[c] - 1
                for t in sample:
                    a, b = off[t], off[t + 1]
                    if (b - a) - pos.max() <= 0:
                        continue
                    h = np.zeros(21, np.int64)
                    scan_text(S, a, b, pos, cr, h)
                    obs += np.cumsum(h[::-1])[::-1]
                    exp += ((b - a) - pos.max()) * pb_tail(text_freqs(S, a, b)[cr])
    ratio = [float(obs[k] / exp[k]) if exp[k] > 0 else None for k in range(21)]
    return {"n_texts": int(len(sample)), "n_decoys": n_decoys, "obs_ge_k": obs.tolist(),
            "exp_ge_k": exp.tolist(), "ratio_obs_exp": ratio}


def corpus_control(F, Lst, off, thr_k, n_trials=300, seed=SEED + 3):
    """Plant the crib (a shuffled stand-in, same letters) in random hosts' first-letter streams,
    clean and with Beale's slip rate; power = share whose best start reaches thr_k."""
    from beale.drift_refine import DOI_SLIP_RATE, slipped_numbering
    rng = np.random.default_rng(seed)
    C = ciphers()
    out = {}
    for c in ("B1", "B3"):
        pos = C[c] - 1
        for mode in ("clean", "slipped"):
            hits, done = 0, 0
            while done < n_trials:
                t = int(rng.integers(len(off) - 1))
                a, b = off[t], off[t + 1]
                if (b - a) - pos.max() - 200 <= 0:
                    continue
                cr = rng.permutation(crib_codes())
                s0 = int(rng.integers(0, (b - a) - pos.max() - 100))
                if mode == "slipped":
                    numz, offs, _ = slipped_numbering(3000, DOI_SLIP_RATE, rng)
                    tgt = []
                    for v in pos + 1:
                        h = np.flatnonzero(numz == v)
                        tgt.append(int(offs[h[0]]) if len(h) else int(v) - 1)
                    tgt = np.array(tgt)
                else:
                    tgt = pos
                seg = F[a:b].copy()
                ok = s0 + tgt < len(seg)
                seg[(s0 + tgt)[ok]] = cr[ok]
                h = np.zeros(21, np.int64)
                best, _ = scan_text(seg, 0, len(seg), pos, cr, h)
                hits += best >= thr_k
                done += 1
            out[f"{c}_{mode}"] = hits / n_trials
    return out


# ---------------------------------------------------------------- spelling (H257)

NOE_RE = re.compile(r"\bnoe\s+(sooner|more|man|men|one|other|longer|doubt|such|less|way|further|"
                    r"body|thing|wise|matter|need|time|place|cause)\b", re.I)
SED_RE = re.compile(r"\b(he|she|they|i|we|you|ye|it|who|was|be|been|had|have|has|so|as|is|are)\s+sed\b"
                    r"|\bsed\s+than\b", re.I)
NO_RE = re.compile(r"\bno\s+(sooner|more|man|men|one|other|longer|doubt|such|less|way|further|"
                   r"body|thing|wise|matter|need|time|place|cause)\b", re.I)
SAID_RE = re.compile(r"\b(he|she|they|i|we|you|ye|it|who|was|be|been|had|have|has|so|as|is|are)\s+said\b"
                     r"|\bsaid\s+than\b", re.I)
IDIOM_RE = re.compile(r"\bno+e?\s+sooner\s+s(?:ai|e|ay)d\s+than\s+done\b", re.I)
TAG_RE = re.compile(r"<[^>]+>")
YEAR_RE = re.compile(r"<sourceDesc.*?<date[^>]*>[^<]*?(1[5-9]\d\d)", re.S)
BINS = [(1500, 1640), (1640, 1700), (1700, 1750), (1750, 1776), (1776, 1801), (1801, 1900)]


def _bin(y):
    for a, b in BINS:
        if a <= y < b:
            return f"{a}-{b - 1}"
    return None


def spelling_counts(paths=None):
    """-> {corpus: {bin: counts}} for the frozen patterns, from Evans-TCP, ECCO-TCP and DocSouth."""
    raw = ROOT / "data/raw/period_corpora"
    res = {}

    def add(corpus, b, text, title=""):
        d = res.setdefault(corpus, {}).setdefault(b, {"docs": 0, "words": 0, "noe": 0, "no": 0,
                                                       "sed": 0, "said": 0, "idiom": 0, "examples": []})
        d["docs"] += 1
        d["words"] += len(text.split())
        for k, rx in (("noe", NOE_RE), ("no", NO_RE), ("sed", SED_RE), ("said", SAID_RE), ("idiom", IDIOM_RE)):
            ms = list(rx.finditer(text))
            d[k] += len(ms)
            if k in ("noe", "sed", "idiom") and ms and len(d["examples"]) < 40:
                for m in ms[:2]:
                    d["examples"].append([k, title[:60], text[max(0, m.start() - 40): m.end() + 40].replace("\n", " ")])

    for corpus, zips in (("evans", sorted((raw / "evans_P5").glob("*.zip"))),
                         ("ecco", sorted((raw / "ecco_P5").glob("*.zip")))):
        for zp in zips:
            z = zipfile.ZipFile(zp)
            for nm in z.namelist():
                if not nm.endswith(".xml"):
                    continue
                x = z.read(nm).decode("utf-8", "replace")
                m = YEAR_RE.search(x)
                if not m:
                    continue
                b = _bin(int(m.group(1)))
                if b is None:
                    continue
                i = x.find("<text")
                body = TAG_RE.sub(" ", x[i:] if i >= 0 else x)
                tm = re.search(r"<title>([^<]*)", x)
                add(corpus, b, body, tm.group(1) if tm else nm)
    for zp in sorted((raw / "docsouth").glob("*.zip")):
        z = zipfile.ZipFile(zp)
        for nm in z.namelist():
            if nm.endswith(".txt") and "/texts/" in nm:
                add("docsouth", "19th c. (undated per file)", z.read(nm).decode("utf-8", "replace"), nm)
    return res


def beale_reference():
    """Beale's and the narrator's own spelling of 'no' and 'said' in the 1885 pamphlet."""
    d = json.loads((ROOT / "data/sources/beale_papers_text.json").read_text())
    t = json.dumps(d)
    return {k: len(re.findall(rf"\b{k}\b", t, re.I)) for k in ("no", "noe", "said", "sed")}


# ---------------------------------------------------------------- stages

def stage_null():
    OUT.mkdir(parents=True, exist_ok=True)
    log("DoI null: shuffled cribs")
    dn = doi_null()
    (OUT / "doi_null.json").write_text(json.dumps(dn))
    log(f"DoI null done: min-p threshold {dn['minp_threshold']:.5f}")
    dc = doi_control(dn)
    (OUT / "doi_control.json").write_text(json.dumps(dc))
    log(f"DoI control: {dc}")
    F, Lst, off, names = load_streams()
    log("corpus decoy check")
    cn = corpus_null(F, Lst, off, names)
    (OUT / "corpus_null.json").write_text(json.dumps(cn))
    log(f"corpus decoys: ratio obs/exp at k=5..9 {cn['ratio_obs_exp'][5:10]}")


def stage_freeze():
    F, Lst, off, names = load_streams()
    C = ciphers()
    cn = json.loads((OUT / "corpus_null.json").read_text())
    E = expected_hits(F, Lst, off, crib_codes(), C)
    rs = [r for r in cn["ratio_obs_exp"][5:9] if r is not None]
    infl = max(1.0, max(rs)) if rs else 1.0
    k_star = next(k for k in range(21) if E[k] * infl <= ALPHA)
    log(f"corpus expected chance hits E(k) {[f'{e:.3g}' for e in E[8:16]]} (k=8..15), inflation {infl:.2f}, k* {k_star}")
    pc = corpus_control(F, Lst, off, k_star)
    log(f"corpus control power: {pc}")
    dn = json.loads((OUT / "doi_null.json").read_text())
    dc = json.loads((OUT / "doi_control.json").read_text())
    fr = {"frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %z"), "crib": CRIB,
          "doi": {"minp_threshold": dn["minp_threshold"], "n_shuffles": dn["n_shuffles"],
                  "configs": dn["configs"], "power": dc},
          "corpus": {"k_star": int(k_star), "expected_hits": E.tolist(), "inflation": infl,
                     "n_texts": len(names), "n_words": int(off[-1]), "power": pc,
                     "decoy_check": cn},
          "spelling_rule": ("H257 frozen rule: 'consistent with the era' is refuted (closed) if, in "
                            "Evans-TCP imprints of 1776-1800, the context-pattern rate of 'noe' for "
                            "'no' and of 'sed' for 'said' are each below 1 per 10,000 uses of the "
                            "standard spelling in the same contexts, while the detector finds "
                            "'noe' in imprints of 1640-1699 (positive control); evidence against if "
                            "below 1 per 1,000; otherwise not refuted.")}
    (OUT / "frozen.json").write_text(json.dumps(fr, indent=1))
    log("frozen.json written")


def stage_real():
    fr = json.loads((OUT / "frozen.json").read_text())
    C = ciphers()
    crib = crib_codes()
    # DoI
    dn = json.loads((OUT / "doi_null.json").read_text())
    M0 = np.array(dn["null_matrix"])
    keys = doi_keys()
    tabs = {nb: doi_tables(w) for nb, w in keys.items()}
    doi_rows = []
    for j, (nb, r, c) in enumerate(doi_configs()):
        s, o = doi_score(tabs[nb], r, C[c], crib)
        p = (np.sum(M0[:, j] >= s) + 1) / (len(M0) + 1)
        doi_rows.append({"numbering": nb, "rule": r, "cipher": c, "best": s, "offset": o, "p": p})
    minp = min(r["p"] for r in doi_rows)
    log(f"DoI real: min p {minp:.4f} vs threshold {fr['doi']['minp_threshold']:.5f}")
    # corpus
    F, Lst, off, names = load_streams()
    k_star = fr["corpus"]["k_star"]
    top = []
    hist = {f"{rule}_{c}": np.zeros(21, np.int64) for rule in ("first", "last") for c in C}
    for rule, S in (("first", F), ("last", Lst)):
        for c in ("B1", "B3"):
            pos = C[c] - 1
            for t in range(len(off) - 1):
                a, b = off[t], off[t + 1]
                if (b - a) - pos.max() <= 0:
                    continue
                best, arg = scan_text(S, a, b, pos, crib, hist[f"{rule}_{c}"])
                top.append((int(best), rule, c, names[t], int(arg)))
    top.sort(key=lambda r: -r[0])
    log(f"corpus real: best {top[:5]}; threshold k* {k_star}")
    # spelling
    sp = spelling_counts()
    ref = beale_reference()
    res = {"doi": doi_rows, "doi_minp": minp, "corpus_top": top[:50],
           "corpus_hist": {k: v.tolist() for k, v in hist.items()},
           "corpus_n_over_threshold": sum(1 for r in top if r[0] >= k_star),
           "spelling": sp, "pamphlet_reference": ref, "frozen": fr}
    (OUT / "real.json").write_text(json.dumps(res, indent=1, default=float))
    log("real.json written")


if __name__ == "__main__":
    stage = sys.argv[1]
    {"build": build, "null": stage_null, "freeze": stage_freeze, "real": stage_real}[stage]()
