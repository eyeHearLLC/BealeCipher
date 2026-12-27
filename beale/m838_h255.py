"""M8.38, ledger H255 (and H254 conclusion iii): Hammer's twelve Magna Carta keytexts (Table 1, p. 16 of NSA
DOCID 656733), the copies the project holds, and their scans.

Hammer's twelve versions come from three sources: the Encyclopaedia Britannica (Latin and English preamble;  us-english: ok
edition not given), Stubbs's Select Charters (Latin John 1215 and Henry 1225; edition not given; pp. 284, 292,
350) and Swindler, Magna Carta: Legend and Legacy (1965; seven English versions of John 1215 and Henry 1225 with
and without the preamble, brackets, italics, bold). None of the three is held. Held: other editions of the same
documents, taken from two Project Gutenberg texts the full-Gutenberg scan already read (local parquet copies):
  L1215   Latin, John 1215, preamble + cc. 1-63 (McKechnie 1914, PG 65363, British Museum text, Cotton No. 2)
  L1217   Latin, Henry III's second reissue of 6 Nov 1217 (McKechnie App. VII, from Statutes of the Realm I):
          the nearest held text to Hammer's Henry 1225 (the 1225 reissue differs from 1217 in a few clauses)
  E1215a  English, John 1215 (PG 10000, first version: the modern British Library translation)
  E1215b  English, John 1215 (PG 10000, second version: the older translation McKechnie also prints; PG 10000's
          third version is a near-duplicate of this one and is left out)
Henry 1225 in English (Hammer's runs 6, 8, 9) and Hammer's own essay (run 14) are not held.

Scans (all with nulls and planted keys; thresholds frozen before B1, B1 part 2 or B3 is ranked):
  (a) Hammer's protocol: the keytext numbered from its first word, cut to Hammer's word count for that row
      (Table 1), Methods I-IV with his lags; each decode scored by mean quadgram log-prob (English; Latin as
      well for Latin keytexts) as z against shuffles of the target; family = keytexts x methods x lags x models.
  (b) the project's sliding scans on the full held texts: word initials (m6_keysearch.slide_scores, every start)
      and the letter stream (letter_scan convention), z over starts (gutenberg_scan._stats), English and (Latin
      texts) Latin models; family = texts x conventions x models.
  (c) H254 (iii): Hammer's "not Latin" rule, D = mean chi2 over the Latin keytexts minus mean chi2 over the English
      keytexts (Methods I and III), against plants encoded with a Latin key and with an English key.
Reading rules (page and line units) need a printed layout; none of the held copies keeps one, so they are not run.
"""
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m838_stats as M  # noqa: E402
from beale.m838_hammer import (ALPHA, ERR, OUT, doi_words, log, seed, targets)  # noqa: E402

TEXTS = OUT / "texts"
H255_TARGETS = ["B1", "B1p2", "B3"]
N_REF = 100      # shuffles per decode cell for the z reference (protocol a)
N_NULL = 200     # shuffles for the family-maximum null (a, b)
N_PLANT = 20     # plants per cell (a: keytext x method; b: text x convention)
MIN_LET = 20     # a decode needs >= 20 letters to be scored


# =============================================================================== versions
def _strip(s):
    return re.sub(r"\[\d+\]", " ", s)


def build_versions():
    """-> {name: {"text", "ch1_char": char offset of chapter 1, "source"}} written to texts/versions.json"""
    f = TEXTS / "versions.json"
    if f.exists():
        return json.loads(f.read_text())
    mk = (TEXTS / "pg65363.txt").read_text().splitlines()
    pg = (TEXTS / "pg10000.txt").read_text().splitlines()
    # --- McKechnie Latin 1215: body headings PREAMBLE + CHAPTER ...; Latin = lines after the heading up to '-----'
    start = next(i for i, ln in enumerate(mk) if ln.startswith("Johannes Dei gratia rex Anglie"))
    heads = [start - 2] + [i for i, ln in enumerate(mk) if i > start and re.fullmatch(r"\s*CHAPTER [A-Z-]+\.", ln)]
    parts = []
    for h in heads:
        j = h + 1
        buf = []
        # the Latin is unindented; it ends at '-----' (footnotes) or at the indented translation that follows it
        while j < len(mk) and mk[j].strip() != "-----" and not (mk[j].startswith("  ") and mk[j].strip()
                                                                and not re.fullmatch(r"\s*PREAMBLE\.\[\d+\]", mk[j])):
            if not re.fullmatch(r"\s*(PREAMBLE\.\[\d+\])?\s*", mk[j]):
                buf.append(mk[j])
            j += 1
        parts.append(_strip(" ".join(buf)))
    assert len(parts) == 64, len(parts)
    l1215 = "\n".join(parts)
    ch1 = len(parts[0]) + 1
    # --- McKechnie App. VII, Henry III 1217
    s7 = next(i for i, ln in enumerate(mk) if ln.startswith("Henricus Dei gratia rex Anglie, dominus Hibernie, dux "
                                                             "Normannie,"))
    e7 = next(i for i in range(s7, len(mk)) if "VIII. CARTA DE FORESTA" in mk[i])
    l1217 = _strip(" ".join(ln for ln in mk[s7:e7] if ln.strip() != "-----" and not ln.startswith("Footnote")))
    ch1_17 = l1217.index("In primis")
    # --- PG 10000 versions 1 and 2
    a0 = next(i for i, ln in enumerate(pg) if ln.startswith("JOHN, by the grace of God"))
    b0 = next(i for i, ln in enumerate(pg) if i > a0 and ln.strip() == "Magna Carta 1215")
    c0 = next(i for i, ln in enumerate(pg) if ln.strip() == "The text of THE MAGNA CARTA" and i > b0)
    ea = "\n".join(pg[a0:b0])
    eb = "\n".join(pg[b0 + 1:c0])
    out = {"L1215": {"text": l1215, "ch1_char": ch1, "language": "la",
                     "source": "McKechnie, Magna Carta (2nd ed. 1914), PG 65363: Latin text, preamble and cc. 1-63"},
           "L1217": {"text": l1217, "ch1_char": ch1_17, "language": "la",
                     "source": "McKechnie App. VII, Great Charter of Henry III, 2nd reissue 1217 (Statutes of the Realm I)"},
           "E1215a": {"text": ea, "ch1_char": ea.index("(1) FIRST"), "language": "en",
                      "source": "PG 10000, first version (modern translation)"},
           "E1215b": {"text": eb, "ch1_char": eb.index("1. In the first place"), "language": "en",
                      "source": "PG 10000, second version (older translation, as McKechnie's)"}}
    TEXTS.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out, indent=1))
    return out


def words_of(text):
    from beale.m6_keysearch import tokenize
    return tokenize(text)


def streams_of(text):
    return M.key_streams(words_of(text))


def hammer_keytexts():
    """Hammer's Table 1 rows rebuilt from the held substitutes, cut to his word counts. -> list of dicts."""
    V = build_versions()
    rows = [  # (line, language, part, words, held substitutes)
        (1, "la", "preamble only", 180, ["L1215"]), (2, "la", "preamble and text", 363, ["L1215"]),
        (3, "la", "preamble and text", 284, ["L1217"]), (4, "la", "preamble omitted", 344, ["L1215"]),
        (5, "en", "preamble only", 228, ["E1215a", "E1215b"]), (7, "en", "preamble and text", 692, ["E1215a", "E1215b"]),
        (10, "en", "preamble omitted", 576, ["E1215a", "E1215b"]), (11, "en", "preamble omitted", 355, ["E1215a", "E1215b"]),
        (12, "en", "preamble omitted", 269, ["E1215a", "E1215b"])]
    out = []
    for line, lang, part, nw, subs in rows:
        for v in subs:
            t = V[v]["text"]
            pre, body = t[:V[v]["ch1_char"]], t[V[v]["ch1_char"]:]
            src = pre if part == "preamble only" else (body if part == "preamble omitted" else t)
            w = words_of(src)[:nw]
            out.append({"id": f"{line}:{v}", "line": line, "language": lang, "part": part, "hammer_words": nw,
                        "held": v, "words": len(w), "streams": M.key_streams(w)})
    w = doi_words()
    out.append({"id": "13:DoI", "line": 13, "language": "en", "part": "Beale's numbering (1312)", "hammer_words": 1322,
                "held": "doi_beale", "words": len(w), "streams": M.key_streams(w)})
    return out


# =============================================================================== scoring helpers
_P4 = {}


def p4(code):
    if code not in _P4:
        if code == "en":
            from beale.m6_keysearch import P4
            _P4[code] = np.asarray(P4, np.float64)
        else:
            from beale.other_languages import lang
            _P4[code] = np.asarray(lang(code).p4, np.float64)
    return _P4[code]


def quad_rows(D, table):
    """mean quadgram log10-prob per row of D (B x n, -1 = blank); NaN if fewer than MIN_LET letters."""
    D = np.atleast_2d(D)
    a, b, c, d = D[:, :-3], D[:, 1:-2], D[:, 2:-1], D[:, 3:]
    ok = (a >= 0) & (b >= 0) & (c >= 0) & (d >= 0)
    code = ((np.maximum(a, 0) * 26 + np.maximum(b, 0)) * 26 + np.maximum(c, 0)) * 26 + np.maximum(d, 0)
    v = np.where(ok, table[code], 0.0)
    cnt = ok.sum(1)
    out = np.where(cnt > 0, v.sum(1) / np.maximum(cnt, 1), np.nan)
    out[(D >= 0).sum(1) < MIN_LET] = np.nan
    return out


def decode(X, stream, lag):
    """X (B x n) numbers -> letters of stream at n + lag (1-based), -1 outside or blank."""
    P = X + lag - 1
    ok = (P >= 0) & (P < len(stream))
    out = np.full(X.shape, -1, np.int64)
    out[ok] = stream[P[ok]]
    return out


def cells(keytexts):
    """protocol (a) cells: (keytext index, method, lag, model)."""
    out = []
    for i, k in enumerate(keytexts):
        models = ["en"] + (["la"] if k["language"] == "la" else [])
        for m, lags in M.METHOD_LAGS.items():
            for lag in lags:
                for md in models:
                    out.append((i, m, lag, md))
    return out


def protocol_scores(X, keytexts, cl):
    """(B x n_cells) quad scores of every cell for each row of X."""
    S_ = np.full((len(X), len(cl)), np.nan)
    for j, (i, m, lag, md) in enumerate(cl):
        S_[:, j] = quad_rows(decode(X, keytexts[i]["streams"][m], lag), p4(md))
    return S_


# =============================================================================== B2-like plants
def b2like(plain, key, limit, rng, gamma=0.17):
    """English plaintext keyed to `key` units 1..limit (letters of key, -1 blank), first occurrences weighted
    exp(-gamma r), 1% slips (as M8.3, M8.31)."""
    k = key[:limit]
    tabs = {}
    for L in range(26):
        nums = np.nonzero(k == L)[0] + 1
        if len(nums):
            cw = np.cumsum(np.exp(-gamma * np.arange(len(nums))))
            tabs[L] = (nums, cw / cw[-1])
    keys = np.array(sorted(tabs))
    out = np.empty(len(plain), np.int64)
    u = rng.random(len(plain))
    for i, L in enumerate(plain):
        LL = int(L) if int(L) in tabs else int(keys[np.argmin(np.abs(keys - L))])
        nums, cw = tabs[LL]
        out[i] = nums[min(int(np.searchsorted(cw, u[i])), len(nums) - 1)]
    flip = rng.random(len(out)) < ERR
    out[flip] = np.clip(out[flip] + rng.choice([-1, 1], int(flip.sum())), 1, limit)
    return out


def english(rng, n):
    from beale.m3_models import LETTERS
    s = int(rng.integers(0, len(LETTERS) - n - 1))
    return np.asarray(LETTERS[s:s + n], np.int64)


def latin(rng, n):
    from beale.other_languages import lang
    t = lang("la").test
    s = int(rng.integers(0, len(t) - n - 1))
    return np.asarray(t[s:s + n], np.int64)


# =============================================================================== (a) Hammer's protocol: calibration
def calib_protocol(T, t, keytexts, cl, rng):
    x = T[t]
    n = len(x)
    ref = np.array([rng.permutation(x) for _ in range(N_REF)])
    R = protocol_scores(ref, keytexts, cl)
    mu, sd = np.nanmean(R, 0), np.nanstd(R, 0) + 1e-9
    nul = np.array([rng.permutation(x) for _ in range(N_NULL)])
    Zn = (protocol_scores(nul, keytexts, cl) - mu) / sd
    fam = np.nanmax(Zn, 1)
    thr = float(np.quantile(fam, 1 - ALPHA))
    # plants: for each keytext and method I / III, English plaintext keyed at word/letter 1 of the keytext, numbers
    # limited to the keytext's length (and the target's largest number); detected if the planted cell (lag 0, en)
    # reaches the family threshold
    power = {}
    for i, k in enumerate(keytexts):
        for m in ("I", "III"):
            st = k["streams"][m]
            lim = min(len(st), int(x.max()))
            j = cl.index((i, m, 0, "en"))
            P = np.array([b2like(english(rng, n), st, lim, rng) for _ in range(N_PLANT)])
            z = (quad_rows(decode(P, st, 0), p4("en")) - mu[j]) / sd[j]
            power[f"{k['id']}|{m}"] = float(np.mean(z >= thr))
    return {"mu": mu, "sd": sd, "thr": thr, "null_q50": float(np.median(fam)), "power": power,
            "power_mean": float(np.mean(list(power.values()))), "power_min": float(np.min(list(power.values())))}


# =============================================================================== (b) sliding scans
def full_streams():
    V = build_versions()
    out = {}
    for v, d in V.items():
        st = streams_of(d["text"])
        out[v] = {"word": np.ascontiguousarray(st["I"]), "letter": np.ascontiguousarray(st["III"]),
                  "language": d["language"]}
    return out


def slide_cells(FS, x):
    cl = []
    for v, d in FS.items():
        for conv in ("word", "letter"):
            if len(d[conv]) < int(x.max()) + 50:
                continue
            for md in ["en"] + (["la"] if d["language"] == "la" else []):
                cl.append((v, conv, md))
    return cl


def slide_z(W, c, md):
    from beale.gutenberg_scan import _stats
    from beale.m6_keysearch import slide_scores
    W = np.ascontiguousarray(np.where(W < 0, 23, W), np.int64)   # no blanks in these streams; guard only
    return _stats(slide_scores(W, np.ascontiguousarray(c, np.int64), p4(md)))


def calib_slide(T, t, FS, rng):
    x = T[t]
    cl = slide_cells(FS, x)
    fam = []
    for _ in range(N_NULL):
        p = rng.permutation(x)
        fam.append(max(slide_z(FS[v][conv], p, md)["z"] for v, conv, md in cl))
    fam = np.array(fam)
    thr = float(np.quantile(fam, 1 - ALPHA))
    power = {}
    for v, conv in sorted({(v, conv) for v, conv, _ in cl}):
        W = FS[v][conv]
        det = []
        for _ in range(N_PLANT):
            s0 = int(rng.integers(0, len(W) - int(x.max()) - 1))
            key = W[s0:]
            P = b2like(english(rng, len(x)), key, int(x.max()), rng)
            r = slide_z(W, P, "en")
            det.append(r["z"] >= thr and abs(r["start"] - (s0 + 1)) <= 1)
        power[f"{v}|{conv}"] = float(np.mean(det))
    return {"cells": [list(c) for c in cl], "thr": thr, "null_q50": float(np.median(fam)), "power": power,
            "power_mean": float(np.mean(list(power.values()))) if power else None,
            "power_min": float(np.min(list(power.values()))) if power else None}


# =============================================================================== (c) "not Latin" (H254 iii)
def d_stat(X, keytexts, method):
    la = [k for k in keytexts if k["language"] == "la"]
    en = [k for k in keytexts if k["language"] == "en" and k["line"] != 13]
    def mean_chi(ks):
        vals = []
        for k in ks:
            st = k["streams"][method]
            v = np.array([[M._decode_chi2(x, st, lag, M.ENG_HAMMER)[0] for lag in M.METHOD_LAGS[method]] for x in X])
            vals.append(np.nanmean(v, 1))
        return np.nanmean(np.array(vals), 0)
    return mean_chi(la) - mean_chi(en)


def calib_latin(T, t, keytexts, FS, rng, n_pl=200):
    """plants of target t's shape encoded with a Latin key (L1217 full text, word initials for Method I, letters for
    Method III) and with an English key (period corpus), English plaintext, numbers <= the target's largest. Hammer's
    rule calls the key 'not Latin' when D > 0. Threshold: the 1% quantile of D under English-key plants; power: the
    share of Latin-key plants below it (i.e. called Latin)."""
    from beale.m3_models import INIT, LETTERS
    x = T[t]
    n, mx = len(x), int(x.max())
    out = {}
    for method, conv in (("I", "word"), ("III", "letter")):
        Lk = FS["L1217"][conv]
        lim_la = min(len(Lk), mx)
        src = np.asarray(INIT if conv == "word" else LETTERS, np.int64)
        XL, XE = [], []
        for _ in range(n_pl):
            XL.append(b2like(english(rng, n), Lk, lim_la, rng))
            s0 = int(rng.integers(0, len(src) - mx - 1))
            XE.append(b2like(english(rng, n), src[s0:s0 + mx], mx, rng))
        DL, DE = d_stat(np.array(XL), keytexts, method), d_stat(np.array(XE), keytexts, method)
        thr = float(np.quantile(DE, ALPHA))
        out[method] = {"thr_call_latin": thr, "D_english_key_median": float(np.median(DE)),
                       "D_latin_key_median": float(np.median(DL)),
                       "share_latin_key_D_positive": float(np.mean(DL > 0)),
                       "share_english_key_D_positive": float(np.mean(DE > 0)),
                       "power_call_latin": float(np.mean(DL < thr))}
    return out


# =============================================================================== calibration driver
def calib():
    T = targets()
    keytexts = hammer_keytexts()
    cl = cells(keytexts)
    FS = full_streams()
    res = {"keytexts": [{k_: v for k_, v in k.items() if k_ != "streams"} for k in keytexts],
           "versions": {v: {"words": int(len(d["word"])), "letters": int(len(d["letter"])),
                            "source": build_versions()[v]["source"]} for v, d in FS.items()},
           "n_protocol_cells": len(cl), "targets": {}}
    ref = {}
    for t in H255_TARGETS:
        t0 = time.time()
        rng = np.random.default_rng(seed("h255", t))
        a = calib_protocol(T, t, keytexts, cl, rng)
        ref[t] = (a.pop("mu"), a.pop("sd"))
        b = calib_slide(T, t, FS, rng)
        c = calib_latin(T, t, keytexts, FS, rng)
        res["targets"][t] = {"protocol": a, "slide": b, "latin": c}
        log(f"h255 calib {t}: protocol thr {a['thr']:.2f} power {a['power_mean']:.2f} (min {a['power_min']:.2f}); "
            f"slide thr {b['thr']:.2f} power {b['power_mean']}; latin power I {c['I']['power_call_latin']:.2f} "
            f"III {c['III']['power_call_latin']:.2f} ({time.time() - t0:.0f}s)")
    np.savez_compressed(OUT / "h255_ref.npz", **{f"{t}_{k}": v for t, (mu, sd) in ref.items()
                                                 for k, v in (("mu", mu), ("sd", sd))})
    (OUT / "h255_calib.json").write_text(json.dumps(res, indent=1))
    return res


def band(p):
    return "closed" if p >= 0.8 else ("evidence against" if p >= 0.5 else "too weak to decide")


def frozen_part(h):
    out = {}
    for t, r in h["targets"].items():
        pa, pb = r["protocol"]["power_mean"], r["slide"]["power_mean"]
        out[t] = {"protocol_thr": r["protocol"]["thr"], "protocol_power_mean": pa,
                  "protocol_power_min": r["protocol"]["power_min"],
                  "slide_thr": r["slide"]["thr"], "slide_power_mean": pb, "slide_power_min": r["slide"]["power_min"],
                  "band_if_no_hit": band(min(x for x in (pa, pb) if x is not None)),
                  "latin_rule": {m: {"thr_call_latin": r["latin"][m]["thr_call_latin"],
                                     "power_call_latin": r["latin"][m]["power_call_latin"]} for m in ("I", "III")}}
    return out


# =============================================================================== the real pass
def score():
    T = targets()
    h = json.loads((OUT / "h255_calib.json").read_text())
    fz = json.loads((OUT / "frozen.json").read_text())["h255"]
    keytexts = hammer_keytexts()
    cl = cells(keytexts)
    FS = full_streams()
    R = dict(np.load(OUT / "h255_ref.npz"))
    out = {}
    for t in H255_TARGETS:
        x = T[t]
        z = (protocol_scores(x[None, :], keytexts, cl)[0] - R[f"{t}_mu"]) / R[f"{t}_sd"]
        j = int(np.nanargmax(z))
        i, m, lag, md = cl[j]
        dec = decode(x[None, :], keytexts[i]["streams"][m], lag)[0]
        best_a = {"z": float(z[j]), "cell": [keytexts[i]["id"], m, lag, md],
                  "decode": "".join(chr(97 + v) if v >= 0 else "." for v in dec[:120]),
                  "hit": bool(z[j] >= fz[t]["protocol_thr"])}
        sl = []
        for v, conv, md in slide_cells(FS, x):
            r = slide_z(FS[v][conv], x, md)
            sl.append({"text": v, "conv": conv, "model": md, "z": r["z"], "start": r["start"]})
        best_b = max(sl, key=lambda r: r["z"])
        best_b["hit"] = bool(best_b["z"] >= fz[t]["slide_thr"])
        D = {m: float(d_stat(x[None, :], keytexts, m)[0]) for m in ("I", "III")}
        chi = {}
        for k in keytexts:
            r = M.method_chi2(x, k["streams"])
            chi[k["id"]] = {mm: round(r[mm][0], 1) for mm in r}
        out[t] = {"protocol_best": best_a, "slide_best": best_b, "slide_all": sl,
                  "D": {m: {"value": D[m], "thr_call_latin": fz[t]["latin_rule"][m]["thr_call_latin"],
                            "called_latin": bool(D[m] < fz[t]["latin_rule"][m]["thr_call_latin"])} for m in D},
                  "table3_rebuilt": chi}
        log(f"h255 score {t}: protocol best z {best_a['z']:.2f} (thr {fz[t]['protocol_thr']:.2f}); slide best z "
            f"{best_b['z']:.2f} (thr {fz[t]['slide_thr']:.2f}); D_I {D['I']:.0f} D_III {D['III']:.0f}")
    (OUT / "h255_real.json").write_text(json.dumps(out, indent=1))
    return out


# =============================================================================== manifest (not fetched)
MANIFEST_COLS = ["row", "hammer_runs", "version", "title", "edition", "source_url", "file", "bytes", "md5",
                 "access", "note"]
MANIFEST = [
    ["1", "1, 5", "Latin and English preamble of John's charter (EB)", "Encyclopaedia Britannica, article 'Magna "  # us-english: ok
     "Carta'", "edition not given (1960s printing likely)", "", "", "", "", "in copyright; no public copy found",
     "to obtain from a library if wanted; the short 'sanitized' preamble only (180 Latin, 228 English words)"],
    ["2", "2, 4", "Latin, John 1215 (Stubbs pp. 284, 292)", "W. Stubbs, Select Charters and Other Illustrations of "
     "English Constitutional History", "9th ed., rev. H. W. C. Davis, Oxford 1913 (reprint 1921)",
     "https://archive.org/download/selectchartersot00stubuoft/selectchartersot00stubuoft_djvu.txt",
     "selectchartersot00stubuoft_djvu.txt", "1424813", "1066d3ff387d82b84f37064f688b0ac2",
     "public domain (IA: NOT_IN_COPYRIGHT)", "Hammer's page numbers (Articles of the Barons p. 284, Magna Carta p. 292, "
     "1225 p. 350) fit the 9th edition's layout; to be confirmed on arrival. Page images: "
     "selectchartersot00stubuoft.pdf, 34021520 bytes, md5 e5f1ddb09363cf3387d79d6c7937da90"],
    ["3", "3", "Latin, Henry III 1225 (Stubbs p. 350)", "as row 2", "as row 2", "as row 2", "", "", "",
     "public domain", "same file as row 2"],
    ["4", "2, 3, 4 (alternative copy)", "Stubbs 9th ed., 1913 printing", "as row 2", "9th ed. 1913",
     "https://archive.org/download/stubbs-select-charters-english-constitutional-history/William%20Stubbs_Select%20"
     "Charters%20and%20other%20Illustrations%20of%20English%20Constitutional%20History(1913)_djvu.txt",
     "William Stubbs_Select Charters ... (1913)_djvu.txt", "1249106", "8e14bbaeefa9dcfae9063f5be537b5c5",
     "public domain (1913)", "second independent copy for acceptance rule A5 if a hit ever needs one"],
    ["5", "6-12", "English, John 1215 and Henry 1225 (Swindler's versions)", "W. F. Swindler, Magna Carta: Legend and "
     "Legacy", "Bobbs-Merrill 1965 (IA copy dated 1966)",
     "https://archive.org/details/magnacartalegend00swin", "magnacartalegend00swin (lending copy)", "", "",
     "in copyright; IA access-restricted (borrow behind sign-in)",
     "to fetch by hand if wanted (sign-in); djvu text listed by IA at 999640 bytes, md5 781f9c58637c03bbc58deedf2237ddc8"],
    ["6", "6, 8, 9 (substitute)", "Latin and English, Henry III 1225", "The Statutes of the Realm, vol. I",
     "London 1810", "https://archive.org/details/pp63095159", "pp63095159_djvu.txt", "4489285",
     "fb1ec6790470e97206b1b68f51e54576", "public domain (1810)",
     "the series pp63095159-pp63095207 does not say which identifier is vol. I; pp63095159 is the first; confirm the "
     "volume before fetching"],
]


def write_manifest():
    p = ROOT / "data/raw/hammer_magna_carta.planned_manifest.tsv"
    lines = ["\t".join(MANIFEST_COLS)] + ["\t".join(r) for r in MANIFEST]
    p.write_text("\n".join(lines) + "\n")
    log(f"h255: manifest written ({len(MANIFEST)} rows), nothing fetched")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "versions":
        v = build_versions()
        for k, d in v.items():
            print(k, len(words_of(d["text"])), "words;", len(words_of(d["text"][:d["ch1_char"]])), "preamble words;",
                  d["source"])
    elif cmd == "calib":
        calib()
    elif cmd == "score":
        score()
    elif cmd == "manifest":
        write_manifest()
    else:
        raise SystemExit(__doc__)
