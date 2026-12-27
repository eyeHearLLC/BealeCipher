"""M8.64 (H282): the Alexandria and Petersburg newspapers with word repair and a matcher that re-syncs
at column breaks; stage A's gate (natural B3 power of at least 0.50 on the held-out half) is rerun
BEFORE any real cipher is scored.

Builds on M8.53 (beale/m853_news_columns.py, imported and never edited): the column reader, the
development / held-out split, M8.44's natural-control design, the provisional-null design. New here:

  1. Word repair (`repair_tokens`): the rebuilt text is tokenized; two neighboring tokens that are
     not both words but run together into a dictionary word are merged; a token that is not a word
     but is a function word plus a word is split; a first letter the OCR misread is restored where
     exactly one confusion makes a dictionary word. Column breaks are kept as positions.
  2. A matcher that re-syncs (`refine_j` ...): M8.8's offset-profile matcher (beale/newspapers.py)
     plus one move: the offset may JUMP by any amount within +-R at a fixed cost J, but only where the
     text position of the key lies within BRK_WINDOW words of a column break (a passage lost at the
     foot of one column and the head of the next costs the key its count for good in the old matcher).

Run as `.venv/bin/python -I beale/m864_news_repair.py <command> [--part i/n]` (the hOCR files are
untrusted input). Commands: streams, tune, freeze, null, natural, events, report. Resumable; a STOP
file in data/derived/news_repair/ ends a job after its current unit.
"""
import argparse
import hashlib
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from beale import m853_news_columns as C            # noqa: E402
from beale import newspapers as NP                  # noqa: E402
from beale.drift_refine import _letter, _qv         # noqa: E402
from beale.m6_keysearch import P4, slide_scores, tokenize, _FOLD   # noqa: E402

DER = ROOT / "data/derived/news_repair"
STREAMS = DER / "streams"
LOG = DER / "run.log"
STOP = DER / "STOP"
FROZEN = DER / "frozen.json"
RES_MD = ROOT / "results/news_repair.md"
RES_JSON = ROOT / "results/news_repair.json"

SEED = 864
SENT = "Zzcolbrkzz"           # a column break, written as a line of its own between columns
GATE = C.GATE


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    DER.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{now()} {msg}\n")
    print(msg, flush=True)


def jdump(obj, p, **kw):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, **kw), encoding="utf-8")


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


jl = C.jl

# =========================================================================== word repair
SHORT = frozenset("""a i an as at be by do go he if in is it me my no of on or so to up us we am ox
the and for but not you all any can had her was one our out day get has him his how man new now old see two way who
boy did its let put say she too use age ago air art bad bed big bit box car cut end eye far few fit fly got gun hat
hot job key law led leg lie lot low map may men met mix net nor odd off oil pay per raw red row run sea set sit six
sky son sum sun tax tea ten tie top try war win yes yet""".split())
FUNC = frozenset("of the and to in a is be by for that with on at as or his her it he which this all was are from an".split())
# first-letter confusions of the OCR (M8.8's table, plus the long s); a token's first letter is restored
# only where exactly one of them makes a dictionary word
CONF1 = {"a": "oes", "b": "hlk", "c": "eog", "d": "cl", "e": "co", "f": "tlsi", "g": "qy", "h": "blk", "i": "ljt", "j": "i",
         "k": "h", "l": "it", "m": "nr", "n": "ur", "o": "ce", "p": "q", "q": "g", "r": "nt", "s": "afi", "t": "lfi",
         "u": "nv", "v": "yw", "w": "v", "x": "k", "y": "vg", "z": "s"}
_lex = []


def lex():
    if not _lex:
        _lex.append(C.lexicon())
    return _lex[0]


def real(w):
    """w (lower-case letters) is a word: a short word of the hand list, or a lexicon word of four letters or
    more (the lexicon holds every two-letter string, so short ones are not taken from it); the long s is read as f."""
    if len(w) <= 3:
        return w in SHORT
    L = lex()
    return w in L or w.replace("f", "s") in L


def _norm(t):
    w = t.lower()
    if not w.isascii():
        w = w.translate(_FOLD)
    return re.sub(r"[^a-z]", "", w)


def repair_tokens(toks, breaks, merge=True, split=True, first=True):
    """toks: tokens in reading order (v3 tokens); breaks: sorted token indices at which a column break lies
    (before that token). -> (new tokens, new breaks, counts). A repair never crosses a column break; a
    hyphenated token is left as it is."""
    brk = set(breaks)
    out, nb, n = [], [], Counter()
    i, N = 0, len(toks)
    while i < N:
        if i in brk:
            nb.append(len(out))
        t = toks[i]
        w = _norm(t)
        plain = t.isalpha()
        # merge with the next token: not both words, but the two together are
        if merge and plain and i + 1 < N and (i + 1) not in brk and toks[i + 1].isalpha():
            u = _norm(toks[i + 1])
            if w and u and not (real(w) and real(u)) and len(w) + len(u) >= 5 and real(w + u):
                out.append(t + toks[i + 1])
                n["merge"] += 1
                i += 2
                continue
        if plain and w and not real(w):
            done = False
            if split and len(w) >= 5:
                best = None
                for k in range(2, len(w) - 1):
                    a, b = w[:k], w[k:]
                    if real(a) and real(b) and (a in FUNC or b in FUNC) and max(len(a), len(b)) >= 3:
                        sc = (len(a) in (2, 3)) * 2 + (a in FUNC)
                        if best is None or sc > best[0]:
                            best = (sc, a, b)
                if best:
                    out += [best[1], best[2]]
                    n["split"] += 1
                    done = True
            if not done and first and len(w) >= 3:
                cand = {c for c in CONF1.get(w[0], "") if real(c + w[1:])}
                if len(cand) == 1:
                    c = cand.pop()
                    out.append(c + w[1:])
                    n["first_letter"] += 1
                    done = True
            if done:
                i += 1
                continue
        out.append(t)
        i += 1
    return out, nb, dict(n)


def init_array(toks):
    """Word initials of a token list, as newspapers.token_arrays makes them (non-letters: x)."""
    if not toks:
        return np.zeros(0, np.int64)
    s = "".join(t[0] for t in toks)
    if not s.isascii():
        s = s.translate(_FOLD)
    b = np.frombuffer(s.lower().encode("ascii", "replace"), np.uint8).astype(np.int64) - 97
    b[(b < 0) | (b > 25)] = 23
    return np.ascontiguousarray(b)


def issue_lines(tid):
    """The M8.53 reader's lines (columns_fix, line-end repairs included) with a break line between columns
    and at the end of every page."""
    pages = C.load_pages(tid)
    S = C.column_spacing([C.page_chains(p) for p in pages])
    lines = []
    for p in pages:
        ls, info = C.page_columns_text(p, S)
        prev = None
        for ln, c in zip(ls, info["_line_col"]):
            if prev is not None and c != prev:
                lines.append(SENT)
            lines.append(ln)
            prev = c
        lines.append(SENT)
    return C.repair_line_ends(lines)[0]


def build_stream(tid):
    """-> dict of arrays: for each hyphen convention (hs1: a hyphenated word is one word; hs2: two) the word
    initials of the raw rebuilt text and of the repaired text, and the column breaks (token indices)."""
    from beale import period_units as PU
    text = PU.ocr_running_text("\n".join(issue_lines(tid)))
    out, cnt = {}, {}
    for conv, hs in (("hs1", False), ("hs2", True)):
        toks = tokenize(text, hs)
        idx = [i for i, t in enumerate(toks) if t == SENT]
        raw = [t for t in toks if t != SENT]
        brk = sorted({i - k for k, i in enumerate(idx)})          # indices in the sentinel-free list
        rep, nb, n = repair_tokens(raw, brk)
        out[f"{conv}_raw"] = init_array(raw)
        out[f"{conv}_raw_brk"] = np.array(brk, np.int64)
        out[f"{conv}_rep"] = init_array(rep)
        out[f"{conv}_rep_brk"] = np.array(sorted(set(nb)), np.int64)
        cnt[conv] = {"tokens": len(raw), "repaired_tokens": len(rep), "breaks": len(brk), **n}
        if conv == "hs1":
            out["_text_raw"] = " ".join(_norm(t) or "x" for t in raw)
            out["_text_rep"] = " ".join(_norm(t) or "x" for t in rep)
    return out, cnt


def cmd_streams(args):
    STREAMS.mkdir(parents=True, exist_ok=True)
    part, nparts = (int(x) for x in args.part.split("/"))
    for k, tid in enumerate(C.half_ids("all")):
        if k % nparts != part or (STREAMS / f"{tid}.npz").exists():
            continue
        arrs, cnt = build_stream(tid)
        txt = {k_: arrs.pop(k_) for k_ in ("_text_raw", "_text_rep")}
        (STREAMS / f"{tid}.raw.txt").write_text(txt["_text_raw"], encoding="utf-8")
        (STREAMS / f"{tid}.rep.txt").write_text(txt["_text_rep"], encoding="utf-8")
        np.savez_compressed(STREAMS / f"{tid}.tmp.npz", **arrs)
        (STREAMS / f"{tid}.tmp.npz").replace(STREAMS / f"{tid}.npz")
        with (DER / f"streams.part{part}.jsonl").open("a") as fo:
            fo.write(json.dumps({"id": tid, **cnt}) + "\n")
        log(f"streams {tid} part {part}: {cnt['hs1']}")


_S = {}


def stream(tid, conv, kind):
    """(W, breaks) of one issue: kind raw or rep."""
    if tid not in _S:
        if len(_S) > 6:
            _S.clear()
        _S[tid] = dict(np.load(STREAMS / f"{tid}.npz"))
    z = _S[tid]
    return z[f"{conv}_{kind}"], z[f"{conv}_{kind}_brk"]


def brk_mask(n, brk, win):
    """Boolean mask over word positions 0..n-1: within `win` words of a column break."""
    m = np.zeros(n + 1, np.bool_)
    for b in brk:
        m[max(0, int(b) - win): min(n + 1, int(b) + win + 1)] = True
    return m


# =========================================================================== the matcher that re-syncs
@njit(cache=True)
def _okp(mask, p):
    return p >= 0 and p < mask.shape[0] and mask[p]


@njit(cache=True)
def _cost_j(dl, cross, pen, pen_m, J, jmp):
    a = abs(dl) * pen
    if cross:
        b = pen_m + abs(dl - 10) * pen
        if b < a:
            a = b
        b = pen_m + abs(dl + 10) * pen
        if b < a:
            a = b
    if jmp and dl != 0 and J < a:
        a = J
    return a


@njit(cache=True)
def _prof_cost_j(prof, cross, pen, pen_m, J, mask, s, kpos):
    c = 0.0
    for k in range(1, prof.shape[0]):
        c += _cost_j(prof[k] - prof[k - 1], cross[k], pen, pen_m, J, _okp(mask, s + kpos[k] + prof[k - 1]))
    return c


@njit(cache=True)
def _total(W, base, bpos, prof, L, qv, p4, floor):
    n = base.shape[0]
    for i in range(n):
        L[i] = _letter(W, base[i] + prof[bpos[i]])
    t = 0.0
    for j in range(n - 3):
        qv[j] = _qv(p4, L, j, floor)
        t += qv[j]
    return t


@njit(cache=True)
def _viterbi_j(E, cross, R, pen, pen_m, J, mask, s, kpos, newp, V, V1, src, af, BP):
    """As newspapers._viterbi, plus the jump: from a source offset d' whose text position (s + key position +
    d' - R) lies near a column break, any offset can be reached for the fixed cost J."""
    nbk, S_ = E.shape
    for d in range(S_):
        V[d] = E[0, d]
    for k in range(1, nbk):
        for d in range(S_):
            V1[d] = V[d]
            src[d] = d
        if cross[k]:
            for d in range(S_):
                d2 = d - 10
                if d2 >= 0 and V[d2] - pen_m > V1[d]:
                    V1[d] = V[d2] - pen_m
                    src[d] = d2
                d2 = d + 10
                if d2 < S_ and V[d2] - pen_m > V1[d]:
                    V1[d] = V[d2] - pen_m
                    src[d] = d2
        for d in range(S_):
            af[d] = d
        for d in range(1, S_):
            if V1[d - 1] - pen > V1[d]:
                V1[d] = V1[d - 1] - pen
                af[d] = af[d - 1]
        for d in range(S_ - 2, -1, -1):
            if V1[d + 1] - pen > V1[d]:
                V1[d] = V1[d + 1] - pen
                af[d] = af[d + 1]
        gm = -1e300
        gs = -1
        for d in range(S_):
            if V[d] > gm and _okp(mask, s + kpos[k] + d - R):
                gm = V[d]
                gs = d
        for d in range(S_):
            if gs >= 0 and gm - J > V1[d]:
                V1[d] = gm - J
                BP[k, d] = gs
            else:
                BP[k, d] = src[af[d]]
            V[d] = V1[d] + E[k, d]
    d = 0
    for x in range(1, S_):
        if V[x] > V[d]:
            d = x
    for k in range(nbk - 1, -1, -1):
        newp[k] = d - R
        if k > 0:
            d = BP[k, d]


@njit(cache=True)
def _icm_j(W, base, p4, floor, bpos, bptr, bidx, cross, R, pen, pen_m, J, mask, s, kpos, escale, max_iter, prof):
    """ICM with exact Viterbi steps, unbanded (a jump may land anywhere within +-R)."""
    n = base.shape[0]
    nq = n - 3
    nbk = prof.shape[0]
    S_ = 2 * R + 1
    L = np.empty(n, np.int64)
    qv = np.empty(nq)
    tot = _total(W, base, bpos, prof, L, qv, p4, floor)
    cost = _prof_cost_j(prof, cross, pen, pen_m, J, mask, s, kpos)
    obj = tot - cost
    E = np.empty((nbk, S_))
    V = np.empty(S_)
    V1 = np.empty(S_)
    src = np.empty(S_, np.int64)
    af = np.empty(S_, np.int64)
    BP = np.empty((nbk, S_), np.int64)
    newp = np.empty(nbk, np.int64)
    L2 = np.empty(n, np.int64)
    qv2 = np.empty(nq)
    it = 0
    for it in range(max_iter):
        for k in range(nbk):
            for d in range(S_):
                o = d - R
                e = 0.0
                for q in range(bptr[k], bptr[k + 1]):
                    i = bidx[q]
                    old = L[i]
                    L[i] = _letter(W, base[i] + o)
                    j0 = i - 3 if i >= 3 else 0
                    j1 = i if i <= nq - 1 else nq - 1
                    for j in range(j0, j1 + 1):
                        e += _qv(p4, L, j, floor)
                    L[i] = old
                E[k, d] = e * escale
        _viterbi_j(E, cross, R, pen, pen_m, J, mask, s, kpos, newp, V, V1, src, af, BP)
        t2 = _total(W, base, bpos, newp, L2, qv2, p4, floor)
        c2 = _prof_cost_j(newp, cross, pen, pen_m, J, mask, s, kpos)
        if t2 - c2 > obj + 1e-9:
            for k in range(nbk):
                prof[k] = newp[k]
            for i in range(n):
                L[i] = L2[i]
            for j in range(nq):
                qv[j] = qv2[j]
            tot, cost, obj = t2, c2, t2 - c2
        else:
            break
    return tot, cost, it


@njit(cache=True)
def refine_core_j(W, c, s, p4, floor, llr, bpos, bptr, bidx, nbk, cross, kpos, w, R, pen, pen_m, J, escale, pen_us,
                  max_iter, mask, prof):
    """newspapers.ocr_refine_core with the jump move; the two chains (best constant offset; context-free
    Viterbi bootstraps at each step cost in pen_us) as there."""
    n = c.shape[0]
    nq = n - 3
    S_ = 2 * R + 1
    base = np.empty(n, np.int64)
    for i in range(n):
        base[i] = s + c[i] - 1
    L = np.empty(n, np.int64)
    raw0 = 0.0
    best_t = -1e300
    best_o = 0
    for o in range(-w, w + 1):
        t = 0.0
        for i in range(n):
            L[i] = _letter(W, base[i] + o)
        for j in range(nq):
            t += _qv(p4, L, j, floor)
        if o == 0:
            raw0 = t
        if t > best_t:
            best_t = t
            best_o = o
    for b in range(nbk):
        prof[b] = best_o
    tot, cost, it = _icm_j(W, base, p4, floor, bpos, bptr, bidx, cross, R, pen, pen_m, J, mask, s, kpos, escale,
                           max_iter, prof)
    if pen_us.shape[0] > 0:
        E = np.zeros((nbk, S_))
        for k in range(nbk):
            for d in range(S_):
                e = 0.0
                for q in range(bptr[k], bptr[k + 1]):
                    x = _letter(W, base[bidx[q]] + d - R)
                    e += llr[x] if x >= 0 else -1.0
                E[k, d] = e
        prof2 = np.empty(nbk, np.int64)
        V = np.empty(S_)
        V1 = np.empty(S_)
        src = np.empty(S_, np.int64)
        af = np.empty(S_, np.int64)
        BP = np.empty((nbk, S_), np.int64)
        for ui in range(pen_us.shape[0]):
            pu = pen_us[ui]
            _viterbi_j(E, cross, R, pu, pu * pen_m / pen, J * pu / pen, mask, s, kpos, prof2, V, V1, src, af, BP)
            tot2, cost2, it2 = _icm_j(W, base, p4, floor, bpos, bptr, bidx, cross, R, pen, pen_m, J, mask, s, kpos,
                                      escale, max_iter, prof2)
            if tot2 - cost2 > tot - cost:
                for k in range(nbk):
                    prof[k] = prof2[k]
                tot, cost, it = tot2, cost2, it2 + 1000 * (ui + 1)
    return tot, cost, it, raw0, best_o, best_t


@njit(parallel=True, cache=True)
def refine_batch_j(W, c, starts, p4, floor, llr, bpos, bptr, bidx, nbk, cross, kpos, w, R, pen, pen_m, J, escale,
                   pen_us, max_iter, mask):
    m = starts.shape[0]
    out = np.empty((m, 6))
    profs = np.empty((m, nbk), np.int64)
    for k in prange(m):
        prof = np.zeros(nbk, np.int64)
        tot, cost, it, raw0, b0, bt = refine_core_j(W, c, starts[k], p4, floor, llr, bpos, bptr, bidx, nbk, cross,
                                                    kpos, w, R, pen, pen_m, J, escale, pen_us, max_iter, mask, prof)
        out[k, 0] = tot
        out[k, 1] = cost
        out[k, 2] = it
        out[k, 3] = raw0
        out[k, 4] = b0
        out[k, 5] = bt
        profs[k] = prof
    return out, profs


# matcher settings. The first four are M8.8's (newspapers.DEFAULTS); J, R_J and BRK_WINDOW are this
# workstream's and are set on the development half (see `tune`).
PARAMS = {"w": 12, "pen": 8.0, "pen_marker": 30.0, "escale": 0.5, "pen_us": (6.0, 14.0), "max_iter": 12,
          "stride": 60, "J": 30.0, "R": 150, "brk_window": 40}


def scan_j(W, brk, cp, P=None):
    """M8.8's strided scan of one text with the re-syncing refinement: in every window of `stride` starts the
    best exact-count start is refined. brk: column breaks as word positions of W. -> dict as
    newspapers.scan_text, plus rz."""
    P = {**PARAMS, **(P or {})}
    W = np.ascontiguousarray(W, np.int64)
    sc = slide_scores(W, cp.c, P4)
    mu, sd = float(sc.mean()), float(sc.std())
    N = len(sc)
    stride = int(P["stride"])
    nwin = -(-N // stride)
    pad = np.full(nwin * stride, -1e9)
    pad[:N] = sc
    starts = np.arange(nwin) * stride + pad.reshape(nwin, stride).argmax(1)
    mask = brk_mask(len(W), brk, int(P["brk_window"])) if P["J"] > 0 else np.zeros(len(W) + 1, np.bool_)
    kpos = cp.ublocks.astype(np.int64)
    out, profs = refine_batch_j(W, cp.c, np.asarray(starts, np.int64), P4, NP.FLOOR, NP.LLR10, cp.bpos, cp.bptr, cp.bidx,
                                cp.nbk, cp.cross, kpos, int(P["w"]), int(P["R"]), float(P["pen"]), float(P["pen_marker"]),
                                float(P["J"]), float(P["escale"]), np.asarray(P["pen_us"], np.float64),
                                int(P["max_iter"]), mask)
    z_raw, z_c, z_ref, gain = NP.stats_rows(out, cp.nq, mu, sd)
    r = {"starts": starts, "out": out, "profs": profs, "z_raw": z_raw, "z_const": z_c, "z_ref": z_ref, "gain": gain,
         "mu": mu, "sd": sd, "n_starts": N}
    r["rz"] = NP.robust_z(z_ref)
    r["implied"] = r["starts"] + r["profs"][:, 0]
    return r


def key_stats_j(W, brk, cp, pl, P=None):
    """As m836b_ocr_tolerant._key_stats: rz of the best key candidate (>= 25% of the plaintext right)."""
    r = scan_j(W, brk, cp, P)
    acc = np.array([(NP.decode_profile(W, cp, int(s_), pr) == pl).mean() for s_, pr in zip(r["starts"], r["profs"])])
    k = acc >= NP.KEY_ACC
    kv = float(r["rz"][k].max()) if k.any() else None
    return {"rz_key": None if kv is None else round(kv, 3), "acc": round(float(acc[k].max() if k.any() else acc.max()), 3),
            "top_is_key": bool(k[int(np.argmax(r["rz"]))]), "rz_top": round(float(r["rz"].max()), 3)}


# =========================================================================== variants
def variant(name):
    """'rep_J30_R150_W40' -> (kind, matcher settings). kind: raw (M8.53's text) or rep (repaired). J = 0:
    no jump (the plain matcher, here with the 60-word window and the unbanded step)."""
    kind, *rest = name.split("_")
    P = {}
    for r in rest:
        k, v = r[0], float(r[1:])
        P[{"J": "J", "R": "R", "W": "brk_window"}[k]] = v
    if P.get("J", 1) == 0:
        P.setdefault("R", 60)
        P.update({"pen_us": (4.0, 6.0, 9.0, 14.0), "max_iter": 30})
    P["R"] = int(P.get("R", PARAMS["R"]))
    P["brk_window"] = int(P.get("brk_window", PARAMS["brk_window"]))
    return kind, P


def unit_args(W, brk, a, n, maxc):
    from beale import m836b_ocr_tolerant as M2
    Ws = M2.unit_slice(W, a, n, maxc)
    rel = brk[(brk >= a) & (brk < a + len(Ws))] - a
    return Ws, rel


# =========================================================================== natural control
def cmd_natural(args):
    """M8.53's natural arm (same ciphers: same seeds, same starts) on the streams of this workstream, for each
    variant in --variants. A trial stores the key candidate's rz per variant."""
    from beale import drift_refine as D
    from beale import m836_period_targets as M1
    from beale import newspapers as NP_
    ap = argparse.ArgumentParser()
    ap.add_argument("--half", default="held")
    ap.add_argument("--n", type=int, default=C.N_NATURAL)
    ap.add_argument("--variants", default="rep_J30")
    ap.add_argument("--tag", default="")
    o = ap.parse_args(args.rest)
    if o.half != "dev":
        need_frozen()
    part, nparts = (int(x) for x in args.part.split("/"))
    V = C._v()
    T = C.b3()
    n, nmax = len(T), int(T.max())
    wts = D.number_weights(T, nmax)
    occ, rt = C.natural_candidates(o.half)
    PL = M1.plain_pool()
    outp = DER / f"natural_{o.half}{o.tag}.part{part}.jsonl"
    done = {(r["trial"]) for f in DER.glob(f"natural_{o.half}{o.tag}.part*.jsonl") for r in jl(f)}
    t0 = time.time()
    with outp.open("a") as fo:
        for trial in range(o.n):
            if trial % nparts != part or trial in done or not occ:
                continue
            if STOP.exists():
                log("natural: STOP")
                return
            rng = np.random.default_rng([C.SEED, 2, 0 if o.half == "held" else 1, trial])
            tid, ref, ok = occ[int(rng.integers(len(occ)))]
            j0 = ok[int(rng.integers(len(ok)))]
            kinit = np.array([ord(w[0]) - 97 if w else 23 for w in rt[ref][j0:j0 + nmax + 400]], np.int64)
            nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
            if words.max() >= len(kinit):
                continue
            pl = M1.draw_plain(PL, n, rng)
            cs = D.encode(pl, kinit, nums, words, wts, rng)
            cp = NP_.OCRCipher(cs)
            row = {"trial": trial, "id": tid, "ref": ref, "ref_start": j0}
            for vn in o.variants.split(","):
                kind, P = variant(vn)
                W, brk = stream(tid, "hs1", kind)
                best = None
                for a, nn in V.munits(len(W), nmax):
                    Ws, rel = unit_args(W, brk, a, nn, nmax)
                    m = key_stats_j(Ws, rel, cp, pl, P)
                    if best is None or (m["rz_key"] or -9) > (best["rz_key"] or -9):
                        best = m
                row[vn] = best
            fo.write(json.dumps(row) + "\n")
            fo.flush()
            if trial % 10 == part:
                log(f"natural {o.half}{o.tag} trial {trial} part {part} {time.time() - t0:.0f}s")


# =========================================================================== provisional null
NULL_ROUNDS = 2


def cmd_null(args):
    """Provisional null for B3 (no real cipher), as M8.53's: newspapers_scan.synth_cipher scanned over every
    issue of the half, both hyphen conventions, NULL_ROUNDS ciphers each, with one variant's text and matcher."""
    from beale import newspapers_scan as NS
    ap = argparse.ArgumentParser()
    ap.add_argument("--half", default="all")
    ap.add_argument("--variant", default="rep_J30")
    ap.add_argument("--rounds", type=int, default=NULL_ROUNDS)
    ap.add_argument("--limit", type=int, default=0)
    o = ap.parse_args(args.rest)
    if o.half != "dev":
        need_frozen()
    part, nparts = (int(x) for x in args.part.split("/"))
    V = C._v()
    T = C.b3()
    maxc = int(T.max())
    P0 = V.pool(-5)
    kind, P = variant(o.variant)
    out = DER / f"null_{o.variant}_{o.half}"
    out.mkdir(parents=True, exist_ok=True)
    ids = C.half_ids(o.half)
    if o.limit:
        ids = ids[:o.limit]
    t0 = time.time()
    for k, tid in enumerate(ids):
        if k % nparts != part or (out / f"{tid}.npz").exists():
            continue
        if STOP.exists():
            log("null: STOP")
            return
        rz_all, per = [], []
        for ci, conv in enumerate(("hs1", "hs2")):
            W, brk = stream(tid, conv, kind)
            for (a, nn) in V.munits(len(W), maxc):
                for rnd in range(o.rounds):
                    rng = np.random.default_rng([SEED, 3, k, ci, a, rnd])
                    cp = NP.OCRCipher(NS.synth_cipher(T, P0, rng))
                    Ws, rel = unit_args(W, brk, a, nn, cp.maxc)
                    r = scan_j(Ws, rel, cp, P)
                    kk = NP._dedupe(r)
                    rz_all.append(r["rz"][kk])
                    per.append({"conv": conv, "unit_start": int(a), "round": rnd, "n": int(len(kk)), "rz_max": float(r["rz"][kk].max())})
        np.savez_compressed(out / f"{tid}.tmp.npz", rz=np.concatenate(rz_all) if rz_all else np.zeros(0))
        (out / f"{tid}.tmp.npz").replace(out / f"{tid}.npz")
        with (DER / f"null_{o.variant}_{o.half}.part{part}.jsonl").open("a") as fo:
            fo.write(json.dumps({"id": tid, "scans": per}) + "\n")
        log(f"null {o.variant} {tid} part {part}: {len(per)} unit scans, {time.time() - t0:.0f}s")


def null_summary(variant_name, half="all"):
    from beale import newspapers_scan as NS
    V = C._v()
    fam = C.family_K()
    d = DER / f"null_{variant_name}_{half}"
    rz = [np.load(f)["rz"] for f in sorted(d.glob("V*.npz")) if ".tmp" not in f.name]
    scans = [x for f in sorted(DER.glob(f"null_{variant_name}_{half}.part*.jsonl")) for r in jl(f) for x in r["scans"]]
    rz = np.concatenate(rz)
    g = NS.gpd_threshold(rz, fam["K"])
    maxes = sorted((x["rz_max"] for x in scans), reverse=True)
    thr = max(g["T_up95"], g["max"])
    return {"variant": variant_name, "unit_scans": len(scans), "candidates": int(len(rz)), "family": fam, "gpd": g,
            "null_maximum_rz": g["max"], "five_highest_unit_maxima": [round(x, 3) for x in maxes[:5]],
            "threshold": round(float(thr), 3),
            "threshold_rule": "the larger of the GPD upper 95% value at alpha = 0.01 over K and the null's own maximum",
            "m844_threshold_B3": V.mthreshold("B3")}


# =========================================================================== order and event rate (M8.44's measures)
def cmd_events(args):
    """M8.53's measures on the raw and the repaired text of one half: shared 5-grams, in-order stretches,
    events per aligned word (M8.44's code, imported). Texts are the hs1 token streams."""
    from beale import newspapers_ocr as NO
    ap = argparse.ArgumentParser()
    ap.add_argument("--half", default="held")
    o = ap.parse_args(args.rest)
    V = C._v()
    refs = C.m844_refs()
    ids = C.half_ids(o.half)
    rt, index = V._news_index()
    lev, align = NO._align_kernels()
    res = {}
    for kind in ("raw", "rep"):
        outp = DER / f"events_{kind}.jsonl"
        winp = DER / f"windows_{kind}.jsonl"
        done = {r["id"] for r in jl(outp)}
        with outp.open("a") as fo, winp.open("a") as fw:
            for tid in ids:
                if tid in done:
                    continue
                text = (STREAMS / f"{tid}.{kind}.txt").read_text(encoding="utf-8")
                otoks = NO.norm_tokens(text, False)
                fot = V._fold(otoks)
                hits = V._news_hits(fot, index)
                ref = refs[tid]["ref"]
                hs = hits.get(ref, [])
                for row in V._news_windows({"id": tid, "group": refs[tid]["group"]}, otoks, fot, rt, index, lev, align):
                    fw.write(json.dumps(row) + "\n")
                fo.write(json.dumps({"id": tid, "n_tokens": len(otoks), "stretches": C.stretches(hs), "runs": C.runs(hs)}) + "\n")
                fo.flush()
                fw.flush()
        idset = set(ids)
        rows = [r for r in jl(outp) if r["id"] in idset]
        wins = [r for r in jl(winp) if r["id"] in idset]
        res[kind] = {**C.order_summary(rows), **C.rate_summary(wins)}
    jdump(res, DER / f"events_{o.half}.json", indent=1)
    print(json.dumps(res, indent=1))


# =========================================================================== freeze
FINAL_VARIANT = "rep_J20"
TUNE_VARIANTS = ("raw_J0", "rep_J0", "rep_J20", "rep_J30", "rep_J50", "rep_J30_W120")


def code_sha():
    """Hash of the repair and the matcher (everything between the repair section and the variants) and of PARAMS."""
    src = Path(__file__).read_text(encoding="utf-8")
    a = src.index("# =========================================================================== word repair")
    b = src.index("# =========================================================================== variants")
    return hashlib.sha256((src[a:b] + json.dumps(PARAMS, sort_keys=True, default=str)).encode("utf-8")).hexdigest()


def need_frozen():
    if not FROZEN.exists():
        sys.exit("not frozen: the held-out half is not read before `freeze`")
    if jload(FROZEN)["code_sha256"] != code_sha():
        sys.exit("the repair or the matcher changed after the freeze")


def cmd_freeze(args):
    """Write the design (variant, settings, gate, threshold rule, code hash) and the development figures that chose
    it, before any held-out issue is scored."""
    if FROZEN.exists():
        print("already frozen")
        return
    import glob
    rows = [json.loads(l) for f in glob.glob(str(DER / "natural_dev_tune.part*.jsonl")) for l in open(f)]
    tune = {}
    for v in TUNE_VARIANTS:
        rz = [r[v]["rz_key"] for r in rows]
        e = {"trials": len(rz), "key_recovered_at_any_rz": sum(x is not None for x in rz)}
        for t in (6, 7, 8):
            e[f"rz_ge_{t}"] = sum(1 for x in rz if x is not None and x >= t)
        try:
            ns = null_summary(v, "dev")
            e.update({"null_unit_scans": ns["unit_scans"], "null_threshold": ns["threshold"], "null_maximum": ns["null_maximum_rz"],
                      "natural_found_at_null_threshold": sum(1 for x in rz if x is not None and x >= ns["threshold"])})
        except Exception:
            pass
        tune[v] = e
    kind, P = variant(FINAL_VARIANT)
    jdump({"t": now(), "final_variant": FINAL_VARIANT, "text": kind, "matcher": {**PARAMS, **P}, "gate": GATE,
           "code_sha256": code_sha(), "split": "M8.53's split (data/derived/news_columns/split.json), development and held-out halves unchanged",
           "natural_trials_held": C.N_NATURAL, "natural_design": "M8.53's: same seeds, same ciphers, same starts, hyphen convention hs1",
           "null": {"half": "dev + held (all 135 pilot issues), both hyphen conventions, 3 synthetic ciphers per unit",
                    "threshold_rule": "the larger of the GPD upper 95% value at alpha = 0.01 over K and the null's own maximum (M8.53)",
                    "K_family": C.family_K()},
           "decision_rule": f"held-out natural B3 power (found at the threshold / {C.N_NATURAL}) >= {GATE}: stage B may start; otherwise stop, band too weak to decide",
           "development_tuning": tune,
           "choice": "rep_J20: the variant with the most natural dev trials above its own null threshold and above rz 6, 7 and 8 among those with a jump; "
                     "J30, J50 and the 120-word break window were no better, J0 (no jump) and raw text lower"}, FROZEN, indent=1)
    log(f"frozen {FINAL_VARIANT} {code_sha()[:12]}")


# =========================================================================== report
def null_pooled(variant_name, halves=("dev", "held")):
    """The null of one variant over the halves it was scanned in, pooled."""
    from beale import newspapers_scan as NS
    V = C._v()
    fam = C.family_K()
    rz, scans = [], []
    for h in halves:
        d = DER / f"null_{variant_name}_{h}"
        rz += [np.load(f)["rz"] for f in sorted(d.glob("V*.npz")) if ".tmp" not in f.name]
        scans += [x for f in sorted(DER.glob(f"null_{variant_name}_{h}.part*.jsonl")) for r in jl(f) for x in r["scans"]]
    rz = np.concatenate(rz)
    g = NS.gpd_threshold(rz, fam["K"])
    maxes = sorted((x["rz_max"] for x in scans), reverse=True)
    thr = max(g["T_up95"], g["max"])
    return {"variant": variant_name, "issues": len(rz) and sum(len(list((DER / f"null_{variant_name}_{h}").glob("V*.npz"))) for h in halves),
            "unit_scans": len(scans), "candidates": int(len(rz)), "family": fam, "gpd": g, "null_maximum_rz": g["max"],
            "five_highest_unit_maxima": [round(x, 3) for x in maxes[:5]], "threshold": round(float(thr), 3),
            "threshold_rule": "the larger of the GPD upper 95% value at alpha = 0.01 over K and the null's own maximum",
            "m844_threshold_B3": V.mthreshold("B3")}


def natural_table(half, variants, thr):
    V = C._v()
    rows = sorted((r for f in DER.glob(f"natural_{half}.part*.jsonl") for r in jl(f)), key=lambda r: r["trial"])
    out = {"half": half, "trials": len(rows), "threshold": thr}
    for v in variants:
        rzk = [r[v]["rz_key"] for r in rows]

        def cell(t):
            k = sum(1 for x in rzk if x is not None and x >= t)
            return {"found": k, "trials": len(rzk), "power": round(k / len(rzk), 3), "ci95": V.wilson(k, len(rzk))}
        per = {}
        for r in rows:
            q = per.setdefault(r["id"], [0, 0])
            q[1] += 1
            q[0] += int(r[v]["rz_key"] is not None and r[v]["rz_key"] >= thr)
        rec = [x for x in rzk if x is not None]
        out[v] = {**cell(thr), "at_6.52": cell(6.52), "at_7.0": cell(7.0), "at_8.0": cell(8.0),
                  "key_recovered_at_any_rz": len(rec), "median_rz_of_recovered_keys": round(float(np.median(rec)), 3) if rec else None,
                  "per_issue_found_of_trials": dict(sorted(per.items()))}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--part", default="0/1")
    a, rest = ap.parse_known_args(argv)
    fn = globals().get("cmd_" + a.cmd)
    if fn is None:
        sys.exit("unknown command")
    a.rest = rest
    fn(a)


if __name__ == "__main__":
    main()
