"""M8.57 (H275): B3- and B1-part-2-shaped keys planted in the period corpora, run through the real pass's own rule.

The period-corpora pass (results/period_corpora.md) closed word-count keys on a control that was B2 on the
Declaration (763 numbers). This module plants word-count keys shaped like B3 (618 numbers, max 975) and like
B1 part 2 (314 numbers, max 2906) in hosts drawn at random from the four keyed corpora (Evans-TCP, ECCO-TCP,
DocSouth, Wright American Fiction), numbered on the very copy that is scanned, at slip rates 0, 0.03 and the
Declaration's 5/81, with a name-list or an English-prose plaintext (as beale/edition_drift.py builds them), under
each hyphen convention the real pass scanned. Each plant goes through the real pass's scan statistic, threshold
and slip refinement, imported and unchanged, and flagged plants go through acceptance rule A2.

    NUMBA_NUM_THREADS=2 .venv/bin/python beale/m857_period_planted.py verify   # the real pass's settings are reproducible
    NUMBA_NUM_THREADS=2 .venv/bin/python beale/m857_period_planted.py freeze   # frozen.json + report draft (before computing)
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m857_period_planted.py run   # resumable; touch data/derived/period_planted/STOP
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m857_period_planted.py report

Nothing here scores B1, B1 part 2 or B3: only their number distributions are used as weights for synthetic ciphers.
Writes only data/derived/period_planted/ and results/period_planted.{md,json}. Shared modules are imported, never edited.
"""
import argparse
import json
import math
import os
import sys
import time
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

OUT = Path(os.environ.get("M857_OUT", ROOT / "data/derived/period_planted"))
PC = ROOT / "data/derived/period_corpora"          # read-only: the real pass's stored results
FROZEN = OUT / "frozen.json"
TRIALS = OUT / "trials.jsonl"
VERIFY = OUT / "verify.json"
HOSTS = OUT / "hosts"
REPORT_MD = ROOT / "results/period_planted.md"
REPORT_JSON = ROOT / "results/period_planted.json"

SEED = 2026120701
CORPORA = ("evans", "ecco", "docsouth", "wright")
TARGETS = ("B3", "B1_part2")
SLIPS = (("0", 0.0), ("0.03", 0.03), ("doi", None))   # None = drift_refine.DOI_SLIP_RATE (5/81 = 0.0617)
CONVS = ("h1", "hs", "eol")
N_HOSTS = 300            # per corpus x target; half name-list, half prose plaintexts; the same hosts at all three slip rates
EXTRA_SPAN = 250         # a host needs at least max number + this many words (slips lengthen the span)
Z_HIT = 7.0              # the pass's scan threshold (acceptance rule A1)
WINDOW = 12              # drift_refine.DEFAULTS["window"]
K_SHORT = 300
LONG_HOST = 20_000
A2_MIN = 3.0
IOC_MAX = 0.12


def now():
    return datetime.now().isoformat(timespec="seconds")


def jl_read(p):
    out = []
    if Path(p).exists():
        for ln in Path(p).read_text().splitlines():
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


# ------------------------------------------------------------------------------------------------ stored pass
def stored_records(src):
    return {r["id"]: r for r in jl_read(PC / src / "results.jsonl")}


def doc_group(rec):
    """Language group exactly as beale.period_corpora._group (B3 quadgram baseline)."""
    m = ((rec.get("quad") or {}).get("B3") or {}).get("mean")
    if m is None:
        return None
    return "english" if m > -7.8 else "other_latin" if m > -9.0 else "non_latin"


def conv_streams(rec):
    """Distinct streams the real pass scanned for this document, in its order: quad (h1), quad_hs, quad_eol."""
    out = ["h1"]
    if rec.get("n_words_hs"):
        out.append("hs")
    if rec.get("n_words_eol"):
        out.append("eol")
    return out


POOL = ("evans", "ecco", "docsouth", "wright", "h097_avalon", "h097_ia", "ia_txt", "ia_xml", "kjv_pg", "kjv_vpl")   # the sources refine() was given


def shortlist_cutoffs(srcs=POOL):
    """The pass's shortlist boundary: the K-th largest per-document best scan z (over the stored quad, quad_hs, quad_eol streams)
    among English-group documents of all the pass's sources (POOL; the counts reproduce refine.json's n_docs, 10,750 and 10,004), per target. This is how beale.period_corpora.refine built its list."""
    zs = {t: [] for t in TARGETS}
    for s in srcs:
        for r in jl_read(PC / s / "results.jsonl"):
            if doc_group(r) != "english":
                continue
            for t in TARGETS:
                b = [v["z"] for st in ("quad", "quad_hs", "quad_eol") if (v := (r.get(st) or {}).get(t))]
                if b:
                    zs[t].append(max(b))
    ref = json.loads((PC / "refine.json").read_text())
    for t in TARGETS:
        assert len(zs[t]) == ref["lists"][f"english|{t}"]["n_docs"], "shortlist pool differs from refine.json"
    return {t: {"K": K_SHORT, "n_english_docs": len(v), "cutoff_z": sorted(v, reverse=True)[K_SHORT - 1]} for t, v in zs.items()}


# ------------------------------------------------------------------------------------------------ host access
_INDEX = {}


def source_index(src):
    """doc id -> (zip path, member name), with beale.period_corpora.iter_docs' naming (read in place, never extracted)."""
    if src in _INDEX:
        return _INDEX[src]
    p = ROOT / (PC / src / "path.txt").read_text().strip()
    files = [p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file())
    idx, count = {}, Counter()
    for f in files:
        if f.name.endswith(".part"):
            continue
        if f.suffix == ".zip":
            with zipfile.ZipFile(f) as z:
                for nm in sorted(z.namelist()):
                    if nm.lower().endswith(".xml") and not nm.endswith("/"):
                        k = Path(nm).name.split(".")[0]
                        idx[k] = (str(f), nm)
                        count[k] += 1
        elif f.suffix.lower() == ".xml":
            k = f.stem.split(".")[0]
            idx[k] = (str(f), None)
            count[k] += 1
    _INDEX[src] = idx
    _DUP[src] = {k for k, v in count.items() if v > 1}
    return idx


_DUP = {}


def dup_ids(src):
    """Ids that name more than one member of the source (multi-part ECCO and DocSouth works). The real pass stored one result row
    per member under the shared id, so a row cannot be tied to its member by id: such documents are not used as hosts."""
    source_index(src)
    return _DUP[src]

def read_raw(src, doc_id):
    f, nm = source_index(src)[doc_id]
    if nm is None:
        return Path(f).read_text(encoding="utf-8", errors="replace")
    with zipfile.ZipFile(f) as z:
        return z.read(nm).decode("utf-8", errors="replace")


def host_streams(src, doc_id):
    """The three word-initial streams of a host, as the real pass built them (period_corpora.scan_doc): h1 = hyphenated word
    counted once, hs = twice, eol = every encoded line-end break separates the pieces (and hyphenated words count twice)."""
    HOSTS.mkdir(parents=True, exist_ok=True)
    f = HOSTS / f"{src}_{doc_id}.npz"
    if f.exists():
        z = np.load(f)
        return {k: z[k] for k in z.files}
    from beale import period_corpora as PCm
    from beale.m6_keysearch import word_initials
    raw = read_raw(src, doc_id)
    text = PCm.prepare(raw, "tei", "join", units=False)[0]
    out = {"h1": word_initials(text), "hs": word_initials(text, True)}
    t3 = PCm.prepare(raw, "tei", "split", units=False)[0]
    out["eol"] = word_initials(t3, split_hyphens=True)
    np.savez_compressed(f, **out)
    return out


# ------------------------------------------------------------------------------------------------ statistics
def wilson(k, n, z=1.959964):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def prop(k, n):
    return {"k": int(k), "n": int(n), "p": (round(k / n, 4) if n else None), "wilson": wilson(k, n)}


def band(p):
    return "closed" if p >= 0.80 else ("evidence against" if p >= 0.50 else "too weak to decide")


# ------------------------------------------------------------------------------------------------ verify
def cmd_verify(args):
    """Reproduce, with the stored code, what the real pass stored: scan z / start / mean / sd for real documents and the
    refinement gain of the top rows of refine.json. Nothing planted. Writes verify.json."""
    from beale import drift_refine as DR
    from beale import period_corpora as PCm
    from beale.gutenberg_scan import TARGETS_HS, scan_words
    from beale.m6_keysearch import word_initials
    OUT.mkdir(parents=True, exist_ok=True)
    rows, bad = [], 0
    T = DR.targets()
    for src in CORPORA:
        recs = [r for r in jl_read(PC / src / "results.jsonl") if r.get("status", "ok") == "ok" and doc_group(r) == "english" and (r.get("n_words") or 0) >= 4000
                and r["id"] not in dup_ids(src)]
        recs.sort(key=lambda r: r["id"])
        pick = [recs[len(recs) // 5], recs[len(recs) // 2], recs[(4 * len(recs)) // 5]]
        for r in pick:
            raw = read_raw(src, r["id"])
            text = PCm.prepare(raw, "tei", "join", units=False)[0]
            W = word_initials(text)
            sc = scan_words(W, TARGETS_HS)["quad"]
            row = {"source": src, "id": r["id"], "n_words": [int(len(W)), r.get("n_words")]}
            for t in TARGETS:
                a, b = sc[t], r["quad"][t]
                ok = (a["start"] == b["start"] and abs(a["z"] - b["z"]) < 1e-3 and abs(a["mean"] - b["mean"]) < 1e-6)
                row[t] = {"z": [a["z"], b["z"]], "start": [a["start"], b["start"]], "ok": bool(ok)}
                bad += not ok
            rows.append(row)
    ref = json.loads((PC / "refine.json").read_text())
    rrows = []
    for key, L in ref["lists"].items():
        g, t = key.split("|")
        if g != "english":
            continue
        for c in [x for x in L["rows"] if x["source"] in CORPORA and x["id"] not in dup_ids(x["source"])][:3]:
            raw = read_raw(c["source"], c["id"])
            eol = "split" if c["stat"] == "quad_eol" else "join"
            text = PCm.prepare(raw, "tei", eol, units=False)[0]
            W = np.ascontiguousarray(word_initials(text, c["stat"] != "quad"), np.int64)
            sc, mu, sd = DR.text_stats(W, T[t])
            cp = DR.Cipher(T[t])
            o, profs = DR.refine_batch(W, cp, [c["start"] - 1], pen=DR.DEFAULTS["pen"])
            sm = DR.summarise(W, cp, c["start"] - 1, o[0], profs[0], DR.DEFAULTS["pen"], mu, sd)
            ok = abs(sm["gain"] - c["gain"]) < 2e-3
            bad += not ok
            rrows.append({"list": key, "id": c["id"], "stat": c["stat"], "gain": [round(sm["gain"], 3), c["gain"]], "ok": bool(ok)})
    out = {"written": now(), "scan_reproduced": rows, "refine_reproduced": rrows, "all_ok": bad == 0,
           "settings_read_from_storage": {"scan": "beale.gutenberg_scan.scan_words on TARGETS_HS (quad, B3 and B1_part2), z >= 7.0",
                                          "refine": "beale.period_corpora.refine: K = 300 shortlist, drift_refine DEFAULTS (pen, window, steps), "
                                                    "gain threshold = tail_threshold(K, 0.01) stored in refine.json"}}
    VERIFY.write_text(json.dumps(out, indent=1))
    print(json.dumps({"all_ok": out["all_ok"], "n_scan": len(rows), "n_refine": len(rrows)}))
    return 0 if bad == 0 else 1


# ------------------------------------------------------------------------------------------------ design and freeze
def design():
    """The frozen design, including the host manifest (every draw is seeded; nothing in it depends on a planted result)."""
    from beale import drift_refine as DR
    ref = json.loads((PC / "refine.json").read_text())
    thr = {t: ref["lists"][f"english|{t}"]["gain_threshold_a0.01"] for t in TARGETS}
    T = DR.targets()
    nmax = {t: int(T[t].max()) for t in TARGETS}
    cut = shortlist_cutoffs()
    rng0 = np.random.default_rng([SEED, 11])
    manifest = []
    elig_counts = {}
    for ci, src in enumerate(CORPORA):
        recs = stored_records(src)
        dups = dup_ids(src)
        for ti, t in enumerate(TARGETS):
            elig = sorted(i for i, r in recs.items() if i not in dups and i in source_index(src)
                          and r.get("status", "ok") == "ok" and doc_group(r) == "english" and (r.get("n_words") or 0) >= nmax[t] + EXTRA_SPAN)
            elig_counts[f"{src}|{t}"] = len(elig)
            rng = np.random.default_rng([SEED, 11, ci, ti])
            pick = [elig[j] for j in rng.choice(len(elig), size=min(N_HOSTS, len(elig)), replace=False)]
            plain = rng.permutation(np.arange(len(pick)) % 2)
            for hi, d in enumerate(pick):
                r = recs[d]
                streams = conv_streams(r)
                manifest.append({"corpus": src, "target": t, "hi": hi, "doc": d, "n_words": r["n_words"],
                                 "plain": ["prose", "names"][int(plain[hi])], "streams": streams,
                                 "conv": streams[int(rng.integers(0, len(streams)))]})
    del rng0
    return {
        "frozen_at": now(), "seed": SEED, "module": "beale/m857_period_planted.py",
        "question": "end-to-end power of the period-corpora pass for keys shaped like B3 (618 numbers, max 975) and B1 part 2 "
                    "(314 numbers, max 2906), planted in the pass's own corpora",
        "corpora": list(CORPORA), "targets": list(TARGETS),
        "target_shapes": {t: {"n_numbers": int(len(T[t])), "max_number": nmax[t]} for t in TARGETS},
        "slip_rates": {"0": 0.0, "0.03": 0.03, "doi": DR.DOI_SLIP_RATE}, "slip_mix": DR.SLIP_MIX,
        "plaintexts": {"prose": "letters of a random Gutenberg body from edition_drift's power-test pairs (cached text), random offset",
                       "names": "beale.b3_fabrication_model.names_list(rng, n), one call per trial"},
        "hosts": {"rule": f"English-group documents (period_corpora._group) of the pass with a unique id (multi-member ids are excluded: "
                          f"{ {s: len(dup_ids(s)) for s in CORPORA} } ids) and at least max number + {EXTRA_SPAN} words, "
                          "uniform at random without replacement within each corpus x target; the same hosts and starts at the three slip rates",
                  "n_per_corpus_target": N_HOSTS, "eligible": elig_counts, "other_latin_hosts": "not sampled (193 documents; stated in the coverage)"},
        "trial_unit": "one trial = (corpus, target, host i, slip rate): 8 corpus-target pairs x up to 300 hosts x 3 slip rates; "
                      "start drawn uniformly in [0, len - span - 100); the encoder's stream is one of the host's distinct streams drawn at random",
        "numbering": "drift_refine.slipped_numbering(max number, rate, rng); encode = drift_refine.encode with number_weights of the target",
        "conventions": {"h1": "hyphenated word = 1 (eol = join)", "hs": "hyphenated word = 2 (eol = join)",
                        "eol": "every encoded line-end break separates the pieces, hyphenated = 2 (the third convention)"},
        "scan_rule": {"statistic": "drift_refine.text_stats (slide_scores with P4, z against the host's own mean and sd over all starts: "
                                   "what gutenberg_scan._quad stores; verify.json reproduces stored z, start, mean, sd)",
                      "threshold": Z_HIT, "scanned_streams": "every distinct stream of the host (h1, hs, eol), as the real pass did",
                      "found": f"z >= {Z_HIT} at the best start within +-{WINDOW} of the true start, in the encoder's own stream"},
        "refine_rule": {"shortlist": f"the document's best stream (max global best z over its streams) must reach the pass's K = {K_SHORT} cutoff "
                                     "(the 300th largest per-document best z among English-group documents, per target), and its global best "
                                     f"start must lie within +-{WINDOW} of the true start",
                        "cutoff_z": {t: cut[t]["cutoff_z"] for t in TARGETS}, "cutoff_from": cut,
                        "refinement": "drift_refine.refine_batch from that start, pen and steps = DEFAULTS; gain = z_ref - z_const against the host's mean and sd",
                        "gain_threshold_a0.01_K300": thr, "gain_threshold_source": "data/derived/period_corpora/refine.json (english lists)",
                        "also_reported_no_shortlist": "gain >= the same threshold at the best start within +-12, with no shortlist condition "
                                                      "(the drift_refine convention of results/drift_refine.md and M8.54)"},
        "flag_rule": "power to flag = scan found OR (shortlisted AND gain >= threshold)",
        "claim_rule": "power to claim = flagged AND acceptance rule A2 passes (both halves z_heldout >= 3.0) by the flagged route "
                      "(scan: m850._a2_scan; refinement: m850._a2_refined, seeds [SEED, corpus, target, host, slip, route]); "
                      "also reported with the decode tag (decode IOC <= 0.12)",
        "a2_miss_rate": "(flagged - claimed) / flagged",
        "intervals": "Wilson 95% (no continuity correction), as m850",
        "band_rule": "by the C table of results/acceptance_rule.md applied to the point estimate of power to claim: closed >= 0.80, "
                     "evidence against 0.50-0.80, too weak < 0.50; the coordinator rebands. Also stated for the lower Wilson bound.",
        "primary_cells": "corpus x target x slip rate, up to 300 trials each, pooled over plaintexts and conventions; plaintext, convention, "
                         "host-length (< 20,000 or >= 20,000 words) breakdowns are secondary",
        "not_covered": ["other-Latin-alphabet documents", "keys numbered on a different edition than the one scanned (M8.58, edition_drift)",
                        "keys that are not word-count keys (verse, line, paragraph, section-restart, item-number families, letter-count and alpha scans)",
                        "plants are not embedded in the document text: the host itself is the key copy (no OCR or transcription drift between copies)",
                        "cross-stream detection: a plant is credited only in the encoder's own stream at the true start"],
        "manifest": manifest,
    }


def cmd_freeze(args):
    if FROZEN.exists() and not args.force:
        sys.exit(f"{FROZEN} exists; not overwritten")
    if TRIALS.exists():
        sys.exit("trials already exist: the design cannot be re-frozen")
    if not VERIFY.exists() or not json.loads(VERIFY.read_text()).get("all_ok"):
        sys.exit("run `verify` first: the real pass's settings must reproduce")
    OUT.mkdir(parents=True, exist_ok=True)
    d = design()
    d["verify"] = json.loads(VERIFY.read_text())
    FROZEN.write_text(json.dumps(d, indent=1))
    print("frozen", FROZEN, "hosts", len(d["manifest"]), "cutoffs", d["refine_rule"]["cutoff_z"], "gain thr", d["refine_rule"]["gain_threshold_a0.01_K300"])


# ------------------------------------------------------------------------------------------------ run
def ioc(dec):
    dec = np.asarray(dec)
    dec = dec[(dec >= 0) & (dec < 26)]
    if len(dec) < 2:
        return None
    n = np.bincount(dec, minlength=26).astype(float)
    return float((n * (n - 1)).sum() / max(1.0, len(dec) * (len(dec) - 1)))


def a2_ok(a2):
    return bool(a2) and all(x["z_heldout"] is not None and np.isfinite(x["z_heldout"]) and x["z_heldout"] >= A2_MIN for x in a2)


def run_trial(fz, m, slip_key, rate, T, letters_of, n_pairs):
    from beale import drift_refine as DR
    from beale.b3_fabrication_model import names_list
    from beale.m850_power_to_claim import _a2_refined, _a2_scan
    t, ci, ti = m["target"], CORPORA.index(m["corpus"]), TARGETS.index(m["target"])
    si = [k for k, _ in SLIPS].index(slip_key)
    c = T[t]
    n, nmax = len(c), int(c.max())
    S = host_streams(m["corpus"], m["doc"])
    lab = m["conv"]
    W = np.ascontiguousarray(S[lab], np.int64)
    rng = np.random.default_rng([SEED, ci, ti, m["hi"]])                 # host-level draws: shared across slip rates
    wts = DR.number_weights(c, nmax)
    nrng = np.random.default_rng([SEED, ci, ti, m["hi"], si, 1])
    nums, words, _ = DR.slipped_numbering(nmax, rate, nrng)
    span = int(max(words)) + 1
    if len(W) < span + 101:
        return {"skipped": "no room for the key span", "n_stream": int(len(W)), "span": span}
    p0 = int(rng.integers(0, len(W) - span - 100))
    q = int(rng.integers(0, n_pairs))
    L = letters_of(q)
    a = int(rng.integers(0, len(L) - n))
    plain = {"prose": L[a:a + n], "names": names_list(rng, n).astype(np.int64)}[m["plain"]]
    erng = np.random.default_rng([SEED, ci, ti, m["hi"], si, 2])
    cs = DR.encode(plain, W[p0:], nums, words, wts, erng)
    cp = DR.Cipher(cs)
    # scan every distinct stream of the host, as the real pass did
    best = {}
    enc = None
    for s in S:
        if s != lab and len(S[s]) == len(S[lab]) and np.array_equal(S[s], S[lab]):
            continue                                                    # identical stream: the pass did not scan it twice
        Ws = np.ascontiguousarray(S[s], np.int64)
        sc, mu, sd = DR.text_stats(Ws, cs)
        g = int(np.argmax(sc))
        best[s] = {"z": float((sc[g] - mu) / (sd + 1e-12)), "start": g}
        if s == lab:
            enc = (sc, mu, sd)
    if enc is None:                                                    # encoder stream equals an earlier-listed stream
        s0 = next(s for s in S if np.array_equal(S[s], S[lab]))
        Ws = np.ascontiguousarray(S[s0], np.int64)
        enc = DR.text_stats(Ws, cs)
        g = int(np.argmax(enc[0]))
        best[lab] = {"z": float((enc[0][g] - enc[1]) / (enc[2] + 1e-12)), "start": g}
    sc, mu, sd = enc
    lo, hi = max(0, p0 - WINDOW), min(len(sc) - 1, p0 + WINDOW)
    s_win = lo + int(np.argmax(sc[lo:hi + 1]))
    z_win = float((sc[s_win] - mu) / (sd + 1e-12))
    cand = max(best, key=lambda k: best[k]["z"])                       # the pass's candidate stream for this document
    z_scan_doc = best[cand]["z"]
    glob_in_win = abs(best[lab]["start"] - p0) <= WINDOW
    short = bool(cand == lab and glob_in_win and z_scan_doc >= fz["refine_rule"]["cutoff_z"][t])
    out_ref, profs = DR.refine_batch(W, cp, [s_win], pen=DR.DEFAULTS["pen"])
    o = out_ref[0]
    zf = lambda v: (v / cp.nq - mu) / (sd + 1e-12)  # noqa: E731
    gain = float(zf(o[0] - DR.DEFAULTS["pen"] * o[1]) - zf(o[5]))
    thr = fz["refine_rule"]["gain_threshold_a0.01_K300"][t]
    r = {"n_stream": int(len(W)), "span": span, "p0": p0, "z_enc_window": round(z_win, 3), "z_enc_global": round(best[lab]["z"], 3),
         "global_start_off": best[lab]["start"] - p0, "cand_stream": cand, "z_scan_doc": round(z_scan_doc, 3), "gain": round(gain, 3),
         "slips_found": int(o[1]), "acc": None}
    idx = p0 + cs - 1
    okm = idx < len(W)
    r["acc"] = round(float((W[idx[okm]] == plain[okm]).sum() / n), 3)
    f_scan = z_win >= Z_HIT
    f_ref_noshort = gain >= thr
    f_ref = bool(short and gain >= thr)
    r.update({"shortlisted": short, "flag_scan": bool(f_scan), "flag_ref": f_ref, "flag_ref_noshort": bool(f_ref_noshort),
              "flagged": bool(f_scan or f_ref), "flagged_noshort": bool(f_scan or f_ref_noshort)})
    sd_ = [SEED, ci, ti, m["hi"], si]
    if f_scan:
        r["ioc_scan"] = ioc(W[idx[okm]])
        r["a2_scan"] = _a2_scan(W, cs, sd_ + [0])
    if f_ref or f_ref_noshort:
        ds = DR.decode(W, cp, s_win, profs[0])
        r["ioc_ref"] = ioc(np.array([ord(x) - 97 for x in ds if "a" <= x <= "z"], np.int64))
        r["a2_ref"] = _a2_refined(W, cs, sd_ + [1])
    r["claimed"] = bool((f_scan and a2_ok(r.get("a2_scan"))) or (f_ref and a2_ok(r.get("a2_ref"))))
    r["claimed_noshort"] = bool((f_scan and a2_ok(r.get("a2_scan"))) or (f_ref_noshort and a2_ok(r.get("a2_ref"))))
    r["claimed_tag"] = bool((f_scan and a2_ok(r.get("a2_scan")) and r.get("ioc_scan") is not None and r["ioc_scan"] <= IOC_MAX) or
                            (f_ref and a2_ok(r.get("a2_ref")) and r.get("ioc_ref") is not None and r["ioc_ref"] <= IOC_MAX))
    return r


def cmd_run(args):
    if not FROZEN.exists():
        sys.exit("freeze first")
    fz = json.loads(FROZEN.read_text())
    from beale import drift_refine as DR
    from beale.ngram import to_idx
    T = DR.targets()
    pairs = [p for p in json.loads((ROOT / "data/derived/edition_drift/pairs.json").read_text())["pairs"] if p["in_power_test"]]
    lc = {}

    def letters_of(q):
        if q not in lc:
            if len(lc) > 40:
                lc.clear()
            lc[q] = to_idx((ROOT / pairs[q]["cached_text"]["gutenberg"]).read_text(encoding="utf-8"))
        return lc[q]

    done = {(r["corpus"], r["target"], r["hi"], r["slip"]) for r in jl_read(TRIALS)}
    rates = {"0": 0.0, "0.03": 0.03, "doi": DR.DOI_SLIP_RATE}
    log = open(OUT / "run.log", "a")
    n_done = 0
    t0 = time.time()
    order = sorted(fz["manifest"], key=lambda m: (m["hi"], CORPORA.index(m["corpus"]), m["target"]))   # interleaved: every cell grows evenly
    for m in order:
        for sk, _ in SLIPS:
            key = (m["corpus"], m["target"], m["hi"], sk)
            if key in done:
                continue
            if (OUT / "STOP").exists():
                (OUT / "STOP").unlink()
                log.write(f"{now()} STOP\n")
                log.flush()
                return 3
            t1 = time.time()
            try:
                r = run_trial(fz, m, sk, rates[sk], T, letters_of, len(pairs))
            except Exception as ex:  # keep going; the row says why
                r = {"error": repr(ex)[:300]}
            row = {"corpus": m["corpus"], "target": m["target"], "hi": m["hi"], "slip": sk, "doc": m["doc"], "n_words": m["n_words"],
                   "plain": m["plain"], "conv": m["conv"], **r, "secs": round(time.time() - t1, 1), "t": now()}
            with open(TRIALS, "a") as f:
                f.write(json.dumps(row) + "\n")
            n_done += 1
            msg = f"{now()} {m['corpus']} {m['target']} h{m['hi']} slip {sk} {m['doc']} conv {m['conv']} flagged={row.get('flagged')} " \
                  f"claimed={row.get('claimed')} z={row.get('z_enc_window')} gain={row.get('gain')} {row['secs']}s"
            log.write(msg + "\n")
            log.flush()
            if args.limit and n_done >= args.limit:
                return 0
    log.write(f"{now()} done, {n_done} trials in {time.time() - t0:.0f} s\n")
    return 0


# ------------------------------------------------------------------------------------------------ report
def cell_stats(rows, claim="claimed", flag="flagged"):
    n = len(rows)
    nf = sum(r[flag] for r in rows)
    nc = sum(r[claim] for r in rows)
    out = {"n": n, "flag": prop(nf, n), "claim": prop(nc, n),
           "a2_miss": prop(nf - nc, nf) if nf else {"k": 0, "n": 0, "p": None, "wilson": [None, None]},
           "claim_tag": prop(sum(r["claimed_tag"] for r in rows), n), "scan_only": prop(sum(r["flag_scan"] for r in rows), n),
           "refine_route": prop(sum(r["flag_ref"] for r in rows), n),
           "median_acc": round(float(np.median([r["acc"] for r in rows])), 3) if rows else None}
    out["band_claim"] = band(out["claim"]["p"]) if n else None
    out["band_claim_lower"] = band(out["claim"]["wilson"][0]) if n else None
    return out


def tables():
    rows = [r for r in jl_read(TRIALS) if "flagged" in r]
    err = [r for r in jl_read(TRIALS) if "flagged" not in r]
    res = {"n_rows": len(rows), "n_skipped_or_error": len(err), "errors": [dict(x, **{}) for x in err[:5]], "cells": {}, "by_plain": {}, "by_conv": {},
           "by_length": {}, "noshort": {}, "noshort_pooled": {}, "pooled_by_target_slip": {}, "pooled_by_corpus_target": {}}
    for ci, c in enumerate(CORPORA):
        for t in TARGETS:
            for sk, _ in SLIPS:
                sel = [r for r in rows if r["corpus"] == c and r["target"] == t and r["slip"] == sk]
                k = f"{c}|{t}|{sk}"
                res["cells"][k] = cell_stats(sel)
                res["noshort"][k] = cell_stats(sel, "claimed_noshort", "flagged_noshort")
                for lab, grp in (("by_plain", lambda r: r["plain"]), ("by_conv", lambda r: r["conv"]),
                                 ("by_length", lambda r: "ge20k" if r["n_words"] >= LONG_HOST else "lt20k")):
                    for v in sorted({grp(r) for r in sel}):
                        res[lab][f"{k}|{v}"] = cell_stats([r for r in sel if grp(r) == v])
    for t in TARGETS:
        for sk, _ in SLIPS:
            res["pooled_by_target_slip"][f"{t}|{sk}"] = cell_stats([r for r in rows if r["target"] == t and r["slip"] == sk])
            res["noshort_pooled"][f"{t}|{sk}"] = cell_stats([r for r in rows if r["target"] == t and r["slip"] == sk], "claimed_noshort", "flagged_noshort")
        for c in CORPORA:
            res["pooled_by_corpus_target"][f"{c}|{t}"] = cell_stats([r for r in rows if r["corpus"] == c and r["target"] == t])
    for lab, grp in (("by_plain_pooled", lambda r: r["plain"]), ("by_conv_pooled", lambda r: r["conv"]),
                     ("by_length_pooled", lambda r: "ge20k" if r["n_words"] >= LONG_HOST else "lt20k")):
        res[lab] = {}
        for t in TARGETS:
            for sk, _ in SLIPS:
                for v in sorted({grp(r) for r in rows}):
                    sel = [r for r in rows if r["target"] == t and r["slip"] == sk and grp(r) == v]
                    if sel:
                        res[lab][f"{t}|{sk}|{v}"] = cell_stats(sel)
    return res


def fmt(d, key="p"):
    return f"{d['p']:.2f} [{d['wilson'][0]:.2f}, {d['wilson'][1]:.2f}]" if d["n"] and d["p"] is not None else "n/a"


def md_table(res, t, key="cells", pooled="pooled_by_target_slip"):
    L = [f"| Corpus | Slip rate | n | Power to flag | Power to claim | A2 miss | Band (claim) | Band (lower bound) |", "|---|---|---|---|---|---|---|---|"]
    for c in CORPORA:
        for sk, _ in SLIPS:
            s = res[key][f"{c}|{t}|{sk}"]
            L.append(f"| {c} | {sk} | {s['n']} | {fmt(s['flag'])} | {fmt(s['claim'])} | {fmt(s['a2_miss'])} | {s['band_claim']} | {s['band_claim_lower']} |")
    for sk, _ in SLIPS:
        s = res[pooled][f"{t}|{sk}"]
        L.append(f"| **all four** | {sk} | {s['n']} | {fmt(s['flag'])} | {fmt(s['claim'])} | {fmt(s['a2_miss'])} | {s['band_claim']} | {s['band_claim_lower']} |")
    return "\n".join(L)


def md_breakdown(res, key):
    L = ["| Target | Slip rate | Group | n | Power to flag | Power to claim |", "|---|---|---|---|---|---|"]
    for k, s in res[key].items():
        t, sk, v = k.split("|")
        L.append(f"| {t} | {sk} | {v} | {s['n']} | {fmt(s['flag'])} | {fmt(s['claim'])} |")
    return "\n".join(L)


def cmd_report(args):
    fz = json.loads(FROZEN.read_text())
    res = tables()
    res.update({"module": "beale/m857_period_planted.py", "written": now(), "frozen": fz["frozen_at"], "seed": SEED})
    REPORT_JSON.write_text(json.dumps(res, indent=1))
    print("rows", res["n_rows"], "skipped/error", res["n_skipped_or_error"])
    old = REPORT_MD.read_text()
    a = old.index("## Pre-registration")
    b = old.index("## Result")
    head, prereg = old[:a], old[a:b]
    head = head.replace(head.split("\n")[0], "Status: done (" + now()[:10] + "). Computation complete; see the Result section. Workstream M8.57 (H275).", 1)
    tail = old[old.index("## Deviations"):] if "## Deviations" in old else ""
    body = ["## Result", "", "RESULT_PLACEHOLDER", "", "### Power by corpus, target and slip rate", "",
            "Each cell is the share of planted keys flagged (power to flag, the pass's own rule) and the share that were flagged and passed A2 "
            "(power to claim), with Wilson 95% intervals; the A2 miss rate is the share of flagged keys that failed A2.", ""]
    for t in TARGETS:
        body += [f"**{t}** ({fz['target_shapes'][t]['n_numbers']} numbers, largest {fz['target_shapes'][t]['max_number']})", "", md_table(res, t), ""]
    body += ["### Without the shortlist condition (secondary)", "",
             "Flag = scan found or gain >= threshold at the best start within +-12 of the true start (no K = 300 shortlist), as in `results/drift_refine.md`.", ""]
    for t in TARGETS:
        body += [f"**{t}**", "", md_table(res, t, "noshort", "noshort_pooled"), ""]
    body += ["### By plaintext, encoder convention and host length (all four corpora pooled)", ""]
    for key, nm in (("by_plain_pooled", "Plaintext"), ("by_conv_pooled", "Encoder convention"), ("by_length_pooled", "Host length")):
        body += [f"**{nm}**", "", md_breakdown(res, key), ""]
    return head, prereg, tail, body, res


def write_md(head, prereg, tail, body, text):
    body = [x.replace("RESULT_PLACEHOLDER", text) for x in body]
    REPORT_MD.write_text(head + prereg + "\n".join(body) + "\n" + tail)


# ------------------------------------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["verify", "freeze", "run", "report"])
    ap.add_argument("--text", default="", help="report: file with the hand-written Result summary and later sections")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    if a.stage == "report":
        head, prereg, tail, body, res = cmd_report(a)
        if a.text:
            write_md(head, prereg, tail, body, Path(a.text).read_text())
        else:
            print("\n".join(body))
        return 0
    return {"verify": cmd_verify, "freeze": cmd_freeze, "run": cmd_run}[a.stage](a)


if __name__ == "__main__":
    sys.exit(main() or 0)
