"""M8.9: long letter n-gram model (order 7) and key-side word-initial statistics for the keyless solver.

Training text: the local Hugging Face copy of Project Gutenberg sedthh/gutenberg_english (header,
footer and transcriber's notes already removed; page anchors stripped by hf_scan.Source). A book is
used when every year in its author field lies in 1720..1935 and the earliest lies in 1720..1850, i.e.
authors born 1720-1850 (writing roughly 1740-1900). Weighting toward the period: a book counts twice
when the earliest author year is 1760-1830, or when it is cataloged as American history or literature
(LoC class E, F or PS). Books whose letters contain B2's plaintext are excluded (gate hygiene).
A fixed 2% of qualifying books (text_id % 50 == 17) is held out: they supply the plaintexts and keys of
the synthetic ciphers and the held-out cross-entropy; they are never counted.

Model: interpolated Witten-Bell letter model, orders 1..7, letters a-z only (no spaces).
  * order <= 6: dense tables;
  * order 7: a context index (26^6 int32) for 6-letter contexts seen >= MINC times, each with 26 bytes of
    quantized -ln P(next | context); rarer contexts back off to the dense order-6 table (exact for unseen
    contexts under Witten-Bell). Quantization step 0.08 nat.
Key side: word-initial unigram p_init and skip-bigram transitions T_d[a, b] = P(initial of word i+d = b |
initial of word i = a), d = 1..DMAX, from training books (words as in beale.m3_models: hyphen and
apostrophe joined).

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.keyless_lm extract --worker 0 --nworkers 2   (and 1)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.keyless_lm count
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.keyless_lm check

Outputs in data/derived/keyless_b3/lm/ (chunks/ holds the extracted letter streams; resumable per
parquet file).
"""
import argparse
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

LMDIR = ROOT / "data/derived/keyless_b3/lm"
CHUNKS = LMDIR / "chunks"
DMAX = 6
STEP = 0.08          # nat per quantization level
QMAX = 255
B2_MARKERS = (b"countyofbedfordaboutfourmiles", b"fourmilesfrombufords", b"excavationorvaultsixfeet",
              b"depositedinthecountyofbedford")
_DEL = bytes(sorted(set(range(256)) - set(range(97, 123))))
_YEAR = re.compile(r"(?<!\d)(1[0-9]{3})(?!\d)")
_WORD = re.compile(rb"[a-z]+(?:['\-][a-z]+)*")


def _ascii_lower(text):
    t = unicodedata.normalize("NFKD", text.replace("’", "'").replace("ſ", "s"))
    return t.encode("ascii", "ignore").lower()


def book_class(meta):
    """-> (qualifies, weight, heldout, earliest_year)."""
    years = [int(y) for y in _YEAR.findall(meta.get("authors", "") or "")]
    if not years:
        return False, 0, False, None
    lo, hi = min(years), max(years)
    if not (1720 <= lo <= 1850 and hi <= 1935):
        return False, 0, False, lo
    locc = [x.strip() for x in (meta.get("locc", "") or "").split(";")]
    american = any(c[:1] in ("E", "F") or c[:2] == "PS" for c in locc if c)
    w = 2 if (1760 <= lo <= 1830 or american) else 1
    held = int(meta.get("text_id", 0)) % 50 == 17
    return True, w, held, lo


def extract(worker, nworkers):
    from beale.hf_scan import Source
    src = Source("sedthh")
    CHUNKS.mkdir(parents=True, exist_ok=True)
    files = src.files()
    for fi, path in enumerate(files):
        if fi % nworkers != worker:
            continue
        tag = f"{fi:02d}"
        done = CHUNKS / f"{tag}.json"
        if done.exists():
            continue
        t0 = time.time()
        bufs = {"train1": [], "train2": [], "init": [], "ho_letters": [], "ho_init": []}
        books, excluded = [], []
        off = {k: 0 for k in bufs}
        for k_book, (pg, raw, text) in enumerate(src.iter_books(path)):
            try:
                meta = json.loads(raw)
            except (ValueError, TypeError):
                continue
            ok, w, held, lo = book_class(meta)
            if not ok or not text:
                continue
            tb = _ascii_lower(text)
            let = tb.translate(None, _DEL)
            if len(let) < 2000:
                continue
            if any(m in let for m in B2_MARKERS):
                excluded.append({"id": pg, "title": meta.get("title", "")[:120]})
                continue
            arr = np.frombuffer(let, np.uint8) - 97
            rec = {"id": pg, "title": (meta.get("title", "") or "")[:120], "authors": (meta.get("authors", "") or "")[:120],
                   "year": lo, "weight": w, "heldout": held, "n_letters": int(len(arr))}
            if held:
                ini = np.frombuffer(bytes(m.group(0)[0] for m in _WORD.finditer(tb)), np.uint8) - 97
                rec.update(off_letters=off["ho_letters"], off_init=off["ho_init"], n_init=int(len(ini)))
                bufs["ho_letters"].append(arr)
                bufs["ho_init"].append(ini)
                off["ho_letters"] += len(arr)
                off["ho_init"] += len(ini)
            else:
                key = "train2" if w == 2 else "train1"
                bufs[key].append(arr)
                off[key] += len(arr)
                if k_book % 3 == 0:  # key-side statistics from a third of the training books
                    ini = np.frombuffer(bytes(m.group(0)[0] for m in _WORD.finditer(tb)), np.uint8) - 97
                    bufs["init"].append(ini)
                    off["init"] += len(ini)
            books.append(rec)
        for k, v in bufs.items():
            a = np.concatenate(v).astype(np.uint8) if v else np.zeros(0, np.uint8)
            a.tofile(CHUNKS / f"{tag}.{k}.u8")
        done.write_text(json.dumps({"file": path.name, "books": books, "excluded_b2": excluded,
                                    "sizes": off, "secs": round(time.time() - t0, 1)}))
        print(f"[w{worker}] {tag} {path.name}: {len(books)} books, {sum(off.values()) / 1e6:.0f}M symbols, "
              f"{len(excluded)} excluded, {time.time() - t0:.0f}s", flush=True)


def chunk_files(kind):
    return sorted(CHUNKS.glob(f"*.{kind}.u8"))


def load_stream(kind):
    """All chunks of one kind concatenated (memory: 1 byte per symbol)."""
    parts = [np.fromfile(f, np.uint8) for f in chunk_files(kind)]
    return np.concatenate(parts) if parts else np.zeros(0, np.uint8)


# ------------------------------------------------------------------------------------------- counting
@njit(cache=True)
def _count6(a, cnt, w):
    M5 = 26 ** 5
    code = 0
    for i in range(len(a)):
        code = (code % M5) * 26 + a[i]
        if i >= 5:
            cnt[code] += w


@njit(cache=True)
def _count7p(a, first, cnt, w):
    M6 = 26 ** 6
    code = 0
    for i in range(len(a)):
        code = (code % M6) * 26 + a[i]
        if i >= 6 and code // M6 == first:
            cnt[code - first * M6] += w


@njit(cache=True)
def _wb_level(cnt, lower, out):
    """Interpolated Witten-Bell: out[h, g] = (c(hg) + N(h) P_lower(g | h')) / (C(h) + N(h))."""
    nctx = len(cnt) // 26
    M = max(1, nctx // 26)
    for h in range(nctx):
        C = 0.0
        N = 0.0
        for g in range(26):
            c = cnt[h * 26 + g]
            C += c
            if c > 0:
                N += 1.0
        hl = h % M
        for g in range(26):
            lo = lower[hl * 26 + g]
            out[h * 26 + g] = lo if C == 0 else (cnt[h * 26 + g] + N * lo) / (C + N)


@njit(cache=True)
def _quant(p):
    v = -np.log(max(p, 1e-30)) / 0.08
    q = int(v + 0.5)
    return 255 if q > 255 else q


@njit(cache=True)
def _ctx_hist(cnt, hist):
    nctx = len(cnt) // 26
    for h in range(nctx):
        C = 0
        for g in range(26):
            C += cnt[h * 26 + g]
        hist[min(C, len(hist) - 1)] += 1


@njit(cache=True)
def _wb7_partition(cnt, cond6, minc, ctx_out, base_idx, tab_out):
    """Order-7 Witten-Bell for one first-letter partition. Contexts with count >= minc get the next free
    index (from base_idx) in ctx_out and 26 quantized values in tab_out; returns the number assigned."""
    nctx = len(cnt) // 26
    k = 0
    for h in range(nctx):
        C = 0.0
        N = 0.0
        for g in range(26):
            c = cnt[h * 26 + g]
            C += c
            if c > 0:
                N += 1.0
        if C < minc:
            ctx_out[h] = -1
            continue
        ctx_out[h] = base_idx + k
        for g in range(26):
            p = (cnt[h * 26 + g] + N * cond6[h * 26 + g]) / (C + N)
            tab_out[k * 26 + g] = _quant(p)
        k += 1
    return k


@njit(cache=True)
def _quant_all(cond, out):
    for i in range(len(cond)):
        out[i] = _quant(cond[i])


def _streams():
    return [(f, 1) for f in chunk_files("train1")] + [(f, 2) for f in chunk_files("train2")]


def count(minc=None, budget_bytes=3.0e9):
    t0 = time.time()
    streams = _streams()
    n_let = sum(f.stat().st_size * w for f, w in streams)
    print(f"training stream: {len(streams)} chunk files, {n_let / 1e9:.2f}G weighted letters", flush=True)
    # ---- dense orders 1..6
    c6 = np.zeros(26 ** 6, np.uint32)
    for f, w in streams:
        _count6(np.fromfile(f, np.uint8), c6, w)
    print(f"6-gram counts done ({time.time() - t0:.0f}s)", flush=True)
    cnts = {6: c6}
    for n in range(5, 0, -1):
        cnts[n] = cnts[n + 1].reshape(-1, 26).sum(1, dtype=np.uint64)
    c1 = cnts[1].astype(np.float64)
    cond = {1: ((c1 + 0.5) / (c1 + 0.5).sum())}
    for n in range(2, 7):
        out = np.empty(26 ** n, np.float64 if n < 6 else np.float32)
        _wb_level(cnts[n], cond[n - 1], out)
        cond[n] = out
    del cnts
    q6 = np.empty(26 ** 6, np.uint8)
    _quant_all(cond[6], q6)
    q6.tofile(LMDIR / "lm6.u8")
    np.savez(LMDIR / "lm_low.npz", **{f"cond{n}": cond[n] for n in range(1, 6)})
    print(f"orders 1-6 done ({time.time() - t0:.0f}s)", flush=True)
    # ---- order 7, partition by first letter
    cnt7 = np.zeros(26 ** 6, np.uint32)
    if minc is None:  # sizing pass: context-count histogram
        hist = np.zeros(64, np.int64)
        for a in range(26):
            cnt7[:] = 0
            for f, w in streams:
                _count7p(np.fromfile(f, np.uint8), a, cnt7, w)
            _ctx_hist(cnt7, hist)
        n_ge = np.cumsum(hist[::-1])[::-1]
        minc = next(m for m in range(1, 64) if n_ge[m] * 26 <= budget_bytes)
        print(f"contexts seen >= m times: { {m: int(n_ge[m]) for m in (1, 2, 3, 4, 6, 8)} } -> minc {minc}",
              flush=True)
    ctx = np.lib.format.open_memmap(LMDIR / "lm7_ctx.npy", mode="w+", dtype=np.int32, shape=(26 ** 6,))
    ftab = open(LMDIR / "lm7_tab.u8", "wb")
    base = 0
    tab = np.empty(26 ** 6, np.uint8)  # worst case for one partition: 26^5 contexts x 26
    for a in range(26):
        cnt7[:] = 0
        for f, w in streams:
            _count7p(np.fromfile(f, np.uint8), a, cnt7, w)
        part = np.empty(26 ** 5, np.int32)
        k = _wb7_partition(cnt7, cond[6], minc, part, base, tab)
        ctx[a * 26 ** 5:(a + 1) * 26 ** 5] = part
        ftab.write(tab[:k * 26].tobytes())
        base += k
        print(f"  order 7 partition {chr(97 + a)}: {k} contexts ({time.time() - t0:.0f}s)", flush=True)
    ftab.close()
    ctx.flush()
    del ctx
    # ---- key side
    ini = np.concatenate([np.fromfile(f, np.uint8) for f in chunk_files("init")]).astype(np.int64)
    pinit = np.bincount(ini, minlength=26).astype(float) + 1
    pinit /= pinit.sum()
    T = np.zeros((DMAX + 1, 26, 26))
    for d in range(1, DMAX + 1):
        np.add.at(T[d], (ini[:-d], ini[d:]), 1)
        T[d] = (T[d] + 0.5) / (T[d] + 0.5).sum(1, keepdims=True)
    T[0] = np.eye(26)
    eng = cond[1]
    meta = {"n_weighted_letters": int(n_let), "minc": int(minc), "n_ctx7": int(base), "step": STEP,
            "n_initials": int(len(ini)), "dmax": DMAX, "built": time.strftime("%Y-%m-%d %H:%M"),
            "secs": round(time.time() - t0)}
    np.savez(LMDIR / "keyside.npz", pinit=pinit, T=T, eng=eng)
    (LMDIR / "lm_meta.json").write_text(json.dumps(meta, indent=1))
    print(meta, flush=True)


# ------------------------------------------------------------------------------------------- loading
class LM7:
    """Read-only handle on the order-7 model (memory-mapped)."""

    def __init__(self):
        self.meta = json.loads((LMDIR / "lm_meta.json").read_text())
        self.ctx = np.load(LMDIR / "lm7_ctx.npy", mmap_mode="r")
        self.tab7 = np.memmap(LMDIR / "lm7_tab.u8", dtype=np.uint8, mode="r")
        self.tab6 = np.memmap(LMDIR / "lm6.u8", dtype=np.uint8, mode="r")
        low = np.load(LMDIR / "lm_low.npz")
        self.low = {n: low[f"cond{n}"] for n in range(1, 6)}
        ks = np.load(LMDIR / "keyside.npz")
        self.pinit, self.T, self.eng = ks["pinit"], ks["T"], ks["eng"]

    def arrays(self):
        return np.asarray(self.ctx), np.asarray(self.tab7), np.asarray(self.tab6)


@njit(cache=True)
def lp7(code7, ctx, tab7, tab6):
    """-ln P quantized -> ln P of the 7th letter given the previous 6 (code7 = base-26 7-gram code)."""
    c = code7 // 26
    i = ctx[c]
    if i >= 0:
        return -0.08 * tab7[i * 26 + code7 % 26]
    return -0.08 * tab6[code7 % 308915776]


@njit(cache=True)
def text_logprob(a, ctx, tab7, tab6):
    """Sum of ln P(a[t] | a[t-6..t-1]) for t >= 6, and the number of scored letters."""
    s = 0.0
    code = 0
    for t in range(len(a)):
        code = (code % 308915776) * 26 + a[t]
        if t >= 6:
            s += lp7(code, ctx, tab7, tab6)
    return s, max(0, len(a) - 6)


def heldout_books():
    """[(book record, letters array, initials array)] for the held-out books."""
    out = []
    for js in sorted(CHUNKS.glob("*.json")):
        d = json.loads(js.read_text())
        tag = js.stem
        L = np.fromfile(CHUNKS / f"{tag}.ho_letters.u8", np.uint8)
        I = np.fromfile(CHUNKS / f"{tag}.ho_init.u8", np.uint8)
        for b in d["books"]:
            if b["heldout"]:
                out.append((b, L[b["off_letters"]:b["off_letters"] + b["n_letters"]],
                            I[b["off_init"]:b["off_init"] + b["n_init"]]))
    return out


def check():
    """Held-out cross-entropy (bits per letter) of orders 1-7, and of the project's quadgram model."""
    lm = LM7()
    ctx, tab7, tab6 = lm.arrays()
    ho = heldout_books()
    rng = np.random.default_rng(0)
    pick = rng.choice(len(ho), min(60, len(ho)), replace=False)
    res = {}
    tot7, n7 = 0.0, 0
    lows = {n: np.log(lm.low[n]) for n in range(1, 6)}
    lowt = {n: 0.0 for n in range(1, 6)}
    nlow = 0
    q6sum = 0.0
    for i in pick:
        a = ho[i][1][:20000].astype(np.int64)
        s, m = text_logprob(a, ctx, tab7, tab6)
        tot7 += s
        n7 += m
        code6 = np.zeros(len(a) - 6, np.int64)
        for j in range(6):
            code6 = code6 * 26 + a[1 + j: len(a) - 5 + j]
        q6sum += -STEP * np.asarray(lm.tab6)[code6].astype(float).sum()
        for n in range(1, 6):
            code = np.zeros(len(a) - 6, np.int64)
            for j in range(n):
                code = code * 26 + a[7 - n + j: len(a) - n + 1 + j]
            lowt[n] += lows[n][code].sum()
        nlow += len(a) - 6
    res = {f"order{n}_bits_per_letter": round(-lowt[n] / nlow / np.log(2), 3) for n in range(1, 6)}
    res["order6_bits_per_letter"] = round(-q6sum / nlow / np.log(2), 3)
    res["order7_bits_per_letter"] = round(-tot7 / n7 / np.log(2), 3)
    res["n_heldout_books"] = len(ho)
    res["n_test_letters"] = int(n7)
    print(res)
    (LMDIR / "heldout_xent.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["extract", "count", "check"])
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--nworkers", type=int, default=1)
    ap.add_argument("--minc", type=int, default=None)
    a = ap.parse_args()
    if a.cmd == "extract":
        extract(a.worker, a.nworkers)
    elif a.cmd == "count":
        count(a.minc)
    else:
        check()
