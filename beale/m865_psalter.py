"""M8.65 part B (ledger H283): the Psalter of the U.S. Book of Common Prayer as a key text (source S80).

Input (downloads, untrusted: run with python -I): data/raw/psalter/Psalms1-3.htm (Justus pages: the 1928 text with the
footnotes of earlier wordings in sidebar cells; the sidebar cells are dropped here and their count gives the drift
between the 1928 wording and the 1789 wording).  beale/m865_psalter_text.py parses it into 150 psalms and their verses.

Streams: words (hyphenated word = 1: hs1; = 2: hs2), verse initials (one unit per numbered verse), half-verse initials
(one unit per half-verse, split at the breath mark *).  Rules: sliding start; count restarting at each psalm's first word.
Verse counts restarting at a psalm are not run (no psalm has 975 verses).  B1[207:] decodes as B1 part 2 less a letter.

Stages: texts | null | nullfit | controls | freeze | scan | report (appends Part B to results/sidenotes.md/json)
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m865_psalter.py <stage>
"""
import argparse
import json
import re
import sys
import time
import zlib
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m837_period_web as M37  # noqa: E402
from beale import m865_sidenotes as S  # noqa: E402
from beale.m865_psalter_text import parse  # noqa: E402

DER = ROOT / "data/derived/sidenotes/psalter"
LOG = DER / "run.log"
FROZEN = DER / "frozen.json"
MARK = DER / "FREEZE_COMMIT"
RES_MD = ROOT / "results/sidenotes.md"
RES_JSON = ROOT / "results/sidenotes.json"
SEED = 8651
ALPHA_FW = 0.01
FAMS = ("word", "verse", "half", "restart", "gain")
ALPHA_G = ALPHA_FW / len(FAMS)
TARGETS = ("B3", "B1", "B1_part2", "B1_in_key")
CTL = ("B3", "B1", "B1_part2")
N_SHUF = {"word": 150, "verse": 1200, "half": 500}
N_TR = {"slip": 40, "noisy": 40, "exact": 8}
UNIT_WIN = 3


def log(m):
    DER.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{S.now()} {m}\n")
    print(m, flush=True)


def jl(p):
    return S.jl(p)


def build():
    from beale.m6_keysearch import word_initials
    from beale import newspapers as NP
    verses, sidebars, st = parse()
    vt = [re.sub(r"\s+", " ", v[2].replace("*", " ")).strip() for v in verses]
    text = "\n".join(vt)
    out = {"verses": verses, "sidebars": sidebars, "text": text}
    out["hs1"] = np.ascontiguousarray(word_initials(text), np.int64)
    out["hs2"] = np.ascontiguousarray(word_initials(text, True), np.int64)
    ini = lambda s: (re.search(r"[A-Za-z]", s).group(0).lower())  # noqa: E731
    out["verse"] = np.array([ord(ini(s)) - 97 for s in vt], np.int64)
    halves = [h.strip() for v in verses for h in v[2].split("*") if re.search(r"[A-Za-z]", h)]
    out["half"] = np.array([ord(ini(h)) - 97 for h in halves], np.int64)
    # offsets (hs1, hs2) of each psalm's first word
    off1, off2, c1, c2, prev = [], [], 0, 0, None
    for v, s in zip(verses, vt):
        if v[0] != prev:
            off1.append(c1)
            off2.append(c2)
            prev = v[0]
        c1 += len(word_initials(s))
        c2 += len(word_initials(s, True))
    out["psalm_off"] = {"hs1": off1, "hs2": off2}
    out["tok"] = NP.token_arrays(text)
    return out


_B = {}


def B():
    if not _B:
        _B.update(build())
    return _B


def streams():
    b = B()
    return {"hs1": b["hs1"], "hs2": b["hs2"], "verse": b["verse"], "half": b["half"]}


def fam_of(s):
    return "word" if s in ("hs1", "hs2") else s


def ok_targets(q, W):
    return [t for t in TARGETS if len(W) >= int(q[t].max()) + 10]


def cmd_texts(a):
    b = B()
    S_ = streams()
    info = {"psalms": len({v[0] for v in b["verses"]}), "verses": len(b["verses"]), "sidebars": b["sidebars"],
            "words_hs1": len(b["hs1"]), "words_hs2": len(b["hs2"]), "verse_units": len(b["verse"]), "half_units": len(b["half"]),
            "sidebar_per_word": round(b["sidebars"] / len(b["hs1"]), 5)}
    q = M37.targets_quad()
    info["targets_by_stream"] = {k: ok_targets(q, W) for k, W in S_.items()}
    (DER / "texts.json").write_text(json.dumps(info, indent=1))
    (DER / "sample.txt").write_text("\n".join(f"{v[0]}:{v[1]} {v[2]}" for v in b["verses"][:12] + b["verses"][-3:]))
    log(json.dumps(info))


def cmd_null(a):
    from beale.letter_scan import ZBINS
    from beale.m6_keysearch import P4, slide_scores
    q = M37.targets_quad()
    sf = DER / "null.npz"
    nb = len(ZBINS) - 1
    H, meta = {}, {"done": [], "n": {}, "max": {}}
    if sf.exists():
        z = np.load(sf, allow_pickle=False)
        meta = json.loads(str(z["meta"]))
        H = {k: z[k] for k in z.files if k != "meta"}
    for sname, W in streams().items():
        for t in ok_targets(q, W):
            key = f"{sname}|{t}"
            if key in meta["done"]:
                continue
            rng = np.random.default_rng([SEED, 1, zlib.crc32(key.encode())])
            hh, mx, nn = np.zeros(nb, np.int64), -9.0, 0
            for _ in range(N_SHUF[fam_of(sname)]):
                h, m, n = M37._zhist(slide_scores(W, rng.permutation(q[t]), P4))
                hh += h
                mx, nn = max(mx, m), nn + n
            H[key], meta["n"][key], meta["max"][key] = hh, nn, mx
            meta["done"].append(key)
            np.savez_compressed(sf.with_suffix(".tmp.npz"), meta=np.array(json.dumps(meta)), **H)
            sf.with_suffix(".tmp.npz").replace(sf)
            log(f"null {key}: {nn:,} starts, max z {mx:.2f}")


def family_sizes():
    q = M37.targets_quad()
    N = defaultdict(int)
    for sname, W in streams().items():
        for t in ok_targets(q, W):
            N[fam_of(sname)] += len(W) - int(q[t].max()) + 1
            if fam_of(sname) == "word":
                N["restart"] += len(B()["psalm_off"][sname])
    return dict(N)


def cmd_nullfit(a):
    from beale import period_corpora as PC
    z = np.load(DER / "null.npz", allow_pickle=False)
    N = family_sizes()
    sc = ALPHA_FW / ALPHA_G
    out = {"t": S.now(), "alpha_fw": ALPHA_FW, "families": FAMS, "alpha_group": ALPHA_G, "family_starts": N,
           "null_starts": json.loads(str(z["meta"]))["n"], "null_max": json.loads(str(z["meta"]))["max"], "thr": {}}
    for fam in ("word", "verse", "half"):
        fit = {}
        for k in z.files:
            if k != "meta" and fam_of(k.split("|")[0]) == fam:
                fit[k] = PC._thr_from({"x": z[k]}, N[fam] * sc)
        fl = 7.0 if fam == "word" else 4.0
        out["thr"][fam] = {"fit": fit, "threshold": round(max(fl, max(fit.values())), 3), "floor": fl}
    # restart: the sliding word null's tail, at the restart hypotheses
    fit = {k: PC._thr_from({"x": z[k]}, N["restart"] * sc) for k in z.files if k != "meta" and k.startswith("hs")}
    out["thr"]["restart"] = {"fit": fit, "threshold": round(max(4.0, max(fit.values())), 3), "floor": 4.0}
    K = {"B3": 3 * 2, "B1_part2": 3 * 2}
    out["gain"] = M37.gain_threshold(K, alpha=ALPHA_G / 2)
    out["refine_candidates"] = K
    (DER / "thresholds.json").write_text(json.dumps(out, indent=1))
    log("nullfit: " + json.dumps({k: out["thr"][k]["threshold"] for k in out["thr"]}) + f" gain {out['gain']} N {N}")


def thr():
    return json.loads((DER / "thresholds.json").read_text())


def detect_unit(U, cs, s_true, Tz):
    from beale.m6_keysearch import P4, slide_scores
    sc = slide_scores(U, cs, P4)
    mu, sd = float(sc.mean()), float(sc.std()) + 1e-12
    lo, hi = max(0, s_true - UNIT_WIN), min(len(sc) - 1, s_true + UNIT_WIN)
    z = (float(sc[lo:hi + 1].max()) - mu) / sd
    return {"z": round(z, 3), "found": bool(z >= Tz)}


def cmd_controls(a):
    from beale import drift_refine as D
    from beale import m836_period_targets as M1
    from beale import newspapers as NP
    from beale.m6_keysearch import P4, slide_scores
    q = M37.targets_quad()
    PL = M1.plain_pool()
    T = thr()
    Tw, Tg, Tr = T["thr"]["word"]["threshold"], {"B3": 0.0, "B1_part2": 0.0}, T["thr"]["restart"]["threshold"]
    b = B()
    r_noise = b["sidebars"] / len(b["hs1"])
    outp = DER / "controls.jsonl"
    done = {(r["stream"], r["arm"], r["target"]) for r in jl(outp)}
    rng = np.random.default_rng([SEED, 2])
    with outp.open("a") as fo:
        def emit(stream, arm, t, rows, **kw):
            fo.write(json.dumps({"stream": stream, "arm": arm, "target": t, "n": len(rows), "trials": rows, **kw}) + "\n")
            fo.flush()
        for sname, W0 in streams().items():
            for t in CTL if sname in ("hs1", "half") else ():
                c = q[t]
                nmax, n = int(c.max()), len(c)
                if len(W0) < nmax + 700:
                    continue
                wts = D.number_weights(c, nmax)
                arms = ("slip", "noisy", "exact") if sname == "hs1" else ("slip", "exact")
                for arm in arms + (("restart",) if sname == "hs1" else ()):
                    if (sname, arm, t) in done:
                        continue
                    rows = []
                    for _ in range(N_TR.get(arm, N_TR["noisy"])):
                        nums, words, _ = D.slipped_numbering(nmax, 0.0 if arm == "exact" else D.DOI_SLIP_RATE, rng)
                        need = int(words.max()) + 1
                        if arm == "restart":
                            cand = [s for s in b["psalm_off"]["hs1"] if s + need + 50 < len(W0)]
                            if not cand:
                                break
                            p0 = int(cand[int(rng.integers(len(cand)))])
                        else:
                            p0 = int(rng.integers(0, len(W0) - need - 300))
                        cs = D.encode(M1.draw_plain(PL, n, rng), W0[p0:], nums, words, wts, rng)
                        if arm in ("noisy", "restart"):
                            W, pos = NP.ocr_noise(b["tok"], r_noise, garble=r_noise, seed=int(rng.integers(2 ** 31)))
                            W = np.ascontiguousarray(W, np.int64)
                            if arm == "noisy":
                                rows.append(M1.detect(W, cs, int(pos[p0]), t, Tg, Tw))
                            else:
                                sc = slide_scores(W, cs, P4)
                                zz = (float(sc[int(pos[p0])]) - float(sc.mean())) / (float(sc.std()) + 1e-12)
                                rows.append({"z": round(zz, 3), "found": bool(zz >= Tr)})
                        elif sname == "hs1":
                            rows.append(M1.detect(W0, cs, p0, t, Tg, Tw))
                        else:
                            rows.append(detect_unit(W0, cs, p0, T["thr"]["half"]["threshold"]))
                    emit(sname, arm, t, rows)
                    log(f"controls {sname} {arm} {t}: {sum(bool(r.get('found')) for r in rows)}/{len(rows)}")
        # verse stream: B3 and B1 numbers <= 1312
        W0 = streams()["verse"]
        for t in ("B3", "B1_in_key"):
            c = q[t]
            nmax, n = int(c.max()), len(c)
            wts = D.number_weights(c, nmax)
            for arm in ("slip", "exact"):
                if ("verse", arm, t) in done:
                    continue
                rows = []
                for _ in range(N_TR[arm]):
                    nums, words, _ = D.slipped_numbering(nmax, 0.0 if arm == "exact" else D.DOI_SLIP_RATE, rng)
                    need = int(words.max()) + 1
                    p0 = int(rng.integers(0, len(W0) - need - 20))
                    cs = D.encode(M1.draw_plain(PL, n, rng), W0[p0:], nums, words, wts, rng)
                    rows.append(detect_unit(W0, cs, p0, T["thr"]["verse"]["threshold"]))
                emit("verse", arm, t, rows)
                log(f"controls verse {arm} {t}: {sum(r['found'] for r in rows)}/{len(rows)}")


def power():
    T = thr()
    Tw, Tg = T["thr"]["word"]["threshold"], T["gain"]
    P = {}
    for r in jl(DER / "controls.jsonl"):
        k = f = 0
        for tr in r["trials"]:
            if r["stream"] == "hs1" and r["arm"] in ("slip", "noisy", "exact"):
                ok = tr.get("z") is not None and tr["z"] >= Tw
                g = tr.get("gain")
                if not ok and g is not None and r["target"] in Tg and tr.get("rank", 99) <= 3:
                    ok = g >= Tg[r["target"]]
            else:
                ok = bool(tr.get("found"))
            f += int(ok)
        P[f"{r['stream']}|{r['arm']}|{r['target']}"] = (f, len(r["trials"]))
    return P


def cmd_freeze(a):
    T, P = thr(), power()
    cells = {k: {"k": f, "n": n, "power": round(f / n, 3) if n else None, "wilson": [round(x, 3) for x in S.wilson(f, n)]} for k, (f, n) in P.items()}
    # the band of each rule: words sliding on the noisy arm, half-verse and verse on slip, restart on its own arm
    rule = {"words, sliding": ("hs1", "noisy"), "restart at a psalm": ("hs1", "restart"), "half-verse initials, sliding": ("half", "slip"),
            "verse initials, sliding": ("verse", "slip")}
    bands = {}
    for rname, (st, arm) in rule.items():
        for t in (CTL if st != "verse" else ("B3", "B1_in_key")):
            c = cells.get(f"{st}|{arm}|{t}")
            if c and c["n"]:
                bands[f"{rname}|{t}"] = {"power": c["power"], "band_if_nothing_crosses": S.band(c["power"])}
    out = {"frozen_at": S.now(), "thresholds": T, "power": cells, "bands": bands,
           "noise": {"sidebars": B()["sidebars"], "words": len(B()["hs1"]), "rate": round(B()["sidebars"] / len(B()["hs1"]), 5),
                     "use": "events per word and wrong-initial rate in the noisy arm: every sidebar footnote taken as one event and one wrong initial (an upper bound on the 1928-to-1789 drift)"}}
    FROZEN.write_text(json.dumps(out, indent=1))
    log(f"freeze: thresholds { {k: v['threshold'] for k, v in T['thr'].items()} } gain {T['gain']}")
    for k, v in bands.items():
        log(f"  {k}: {v}")


def cmd_scan(a):
    from beale.m6_keysearch import P4, slide_scores
    if not MARK.exists():
        raise SystemExit("refusing: FREEZE_COMMIT not marked")
    fz = json.loads(FROZEN.read_text())
    T = fz["thresholds"]
    q = M37.targets_quad()
    b = B()
    res = {"cells": {}, "hits": []}
    for sname, W in streams().items():
        fam = fam_of(sname)
        for t in ok_targets(q, W):
            sc = slide_scores(W, q[t], P4)
            mu, sd = float(sc.mean()), float(sc.std()) + 1e-12
            s0 = int(np.argmax(sc))
            cell = {"n": len(sc), "z_top": round((float(sc[s0]) - mu) / sd, 3), "start": s0}
            if fam == "word":
                if t in T["gain"]:
                    cell["refine"] = M37.refine_top(W, q[t], T["gain"][t])
                    if cell["refine"]["gain"] >= T["gain"][t]:
                        res["hits"].append({"stream": sname, "target": t, "stat": "gain", "gain": cell["refine"]["gain"]})
                offs = [o for o in b["psalm_off"][sname] if o < len(sc)]
                zr = [(float(sc[o]) - mu) / sd for o in offs]
                j = int(np.argmax(zr))
                cell["restart"] = {"z_top": round(zr[j], 3), "psalm_index": j + 1, "n": len(offs)}
                if zr[j] >= T["thr"]["restart"]["threshold"]:
                    res["hits"].append({"stream": sname, "target": t, "stat": "restart", "z": round(zr[j], 3), "psalm": j + 1})
            if cell["z_top"] >= T["thr"][fam]["threshold"]:
                res["hits"].append({"stream": sname, "target": t, "stat": "z", "z": cell["z_top"], "start": s0})
            res["cells"][f"{sname}|{t}"] = cell
            log(f"scan {sname} {t}: z {cell['z_top']} (threshold {T['thr'][fam]['threshold']})")
    (DER / "scan.json").write_text(json.dumps(res, indent=1))
    log(f"scan done: {len(res['hits'])} hits")


def cmd_report(a):
    fz = json.loads(FROZEN.read_text())
    T = fz["thresholds"]
    scan = json.loads((DER / "scan.json").read_text())
    tx = json.loads((DER / "texts.json").read_text())
    commit = MARK.read_text().strip()
    L = ["", "<!-- PART B BEGIN -->", "", "# Part B: the Psalter (source S80)", ""]
    nh = len(scan["hits"])
    L.append(f"Status: done ({time.strftime('%Y-%m-%d')}). " + ("No candidate at or above a frozen threshold." if nh == 0 else f"{nh} cell(s) at or above a frozen threshold.") + f" Thresholds frozen in commit {commit}.")
    L.append("")
    L.append("## Text and design")
    L.append("")
    L.append(f"The four Tier A files of S80 (data/raw/psalter/, sizes checked against the manifest by the fetch log) parse into {tx['psalms']} psalms and {tx['verses']:,} verses: {tx['words_hs1']:,} words (hyphenated word = 1; {tx['words_hs2']:,} at = 2), {tx['verse_units']:,} verse initials, {tx['half_units']:,} half-verse initials (split at the breath mark). The page gives the **1928 wording**; {tx['sidebars']} sidebar footnotes give the earlier wordings (1775-1892). The sidebars are dropped, so the scanned text is the 1928 wording, not the 1789 book's. Rules: sliding start on each stream; a word count that restarts at each psalm's first word (150 hypotheses per convention). Verse counts that restart at a psalm are not run (no psalm has 975 verses). Targets: B3, B1, B1 numbers <= 1312, B1 part 2 (`B1[206:]`), on each stream long enough (verse initials: B3 and B1 <= 1312 only). Key length: the stream's own length.")
    L.append("")
    L.append("## Pre-registration (frozen " + fz["frozen_at"] + ")")
    L.append("")
    L.append(f"One family at family-wise alpha {ALPHA_FW}, split over five statistic groups ({', '.join(FAMS)}): {ALPHA_G} each. Null: fresh shuffles of each target on each stream (words 150 per stream and target; verse initials 1,200; half-verse 500). Thresholds (max of the floor and the Gaussian/exponential tail fit at the group's size): " + "; ".join(f"{k} **{v['threshold']}**" for k, v in T["thr"].items()) + f"; refinement gain **{T['gain']['B3']}** (B3), **{T['gain']['B1_part2']}** (B1 part 2). Family starts {T['family_starts']}.")
    L.append("")
    L.append(f"Controls: English plaintext, numbered Beale's way (5 slips in 81 ten-word intervals), homophones weighted like the target. The **noisy** arm re-noises the word stream at {fz['noise']['rate']} events per word and the same wrong-initial rate (every sidebar footnote counted as one event and one wrong initial: an upper bound on the drift from the 1928 wording to a 1789 key). Found: best start within 12 words (3 units) of the true start at or above the threshold, or the top-3 refinement gain; restart: z at the psalm's first word at or above the restart threshold. Bands: closed >= 0.80, evidence against 0.50-0.80, too weak below 0.50.")
    L.append("")
    L.append("| Rule | Target | found / trials | Power (Wilson 95%) | Band if nothing crosses |")
    L.append("|---|---|---|---|---|")
    for key, bd in fz["bands"].items():
        rname, t = key.split("|")
        st, arm = {"words, sliding": ("hs1", "noisy"), "restart at a psalm": ("hs1", "restart"), "half-verse initials, sliding": ("half", "slip"), "verse initials, sliding": ("verse", "slip")}[rname]
        c = fz["power"][f"{st}|{arm}|{t}"]
        L.append(f"| {rname} | {t} | {c['k']}/{c['n']} | {c['power']:.2f} ({c['wilson'][0]:.2f}-{c['wilson'][1]:.2f}) | {bd['band_if_nothing_crosses']} |")
    L.append("")
    L.append("Other arms (slip without noise / exact): " + "; ".join(f"{k} {c['k']}/{c['n']}" for k, c in sorted(fz["power"].items()) if k.split('|')[1] in ("slip", "exact") and k.startswith("hs1")))
    L.append("")
    L.append("## Result")
    L.append("")
    L.append("| Stream | Target | Largest z | Threshold | Refinement gain | Restart z (psalm) |")
    L.append("|---|---|---|---|---|---|")
    for k, c in scan["cells"].items():
        st, t = k.split("|")
        r = c.get("refine", {})
        rs = c.get("restart")
        L.append(f"| {st} | {t} | {c['z_top']:.2f} | {T['thr'][fam_of(st)]['threshold']} | {r.get('gain', '-')} | {('%.2f (%d)' % (rs['z_top'], rs['psalm_index'])) if rs else '-'} |")
    L.append("")
    L.append("Nothing reaches a threshold." if nh == 0 else "At or above a threshold: " + json.dumps(scan["hits"]))
    L.append("")
    L.append("## Limits")
    L.append("")
    L.append("- The text is the 1928 wording with earlier wordings in footnotes, not a printing of 1789 or 1790; a key numbered on a printed Psalter of that period differs by the sidebar words (about " + f"{fz['noise']['rate'] * 100:.2f}% of the words), which the noisy arm simulates. Verse and half-verse initials were not noised.")
    L.append("- Verse-line counts restarting at a psalm, and keys numbered on the Psalter in meter (Tate and Brady, Sternhold and Hopkins, not held), are not covered. The Hudson 1814 and New York 1819 OCR printings (held, M8.36) carry the same Psalter as OCR text; they were not rescanned by verse here.")
    L.append("- Tier B (the 1795 first-folio PDF) was not approved or fetched.")
    L.append("")
    L.append("<!-- PART B END -->")
    md = RES_MD.read_text()
    md = re.sub(r"\n<!-- PART B BEGIN -->.*<!-- PART B END -->\n?", "", md, flags=re.S).rstrip("\n") + "\n" + "\n".join(L) + "\n"
    RES_MD.write_text(md)
    js = json.loads(RES_JSON.read_text())
    js["psalter"] = {"frozen": fz, "scan": scan, "texts": tx, "freeze_commit": commit}
    RES_JSON.write_text(json.dumps(js, indent=1))
    log("report part B written")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["texts", "null", "nullfit", "controls", "freeze", "scan", "report"])
    a = ap.parse_args(argv)
    DER.mkdir(parents=True, exist_ok=True)
    {"texts": cmd_texts, "null": cmd_null, "nullfit": cmd_nullfit, "controls": cmd_controls, "freeze": cmd_freeze,
     "scan": cmd_scan, "report": cmd_report}[a.stage](a)


if __name__ == "__main__":
    main()
