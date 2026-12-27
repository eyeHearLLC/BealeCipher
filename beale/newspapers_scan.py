"""M8.8 phase 2: null calibration, positive controls and the B3 scan on the real Virginia pages.

Order (pre-registered in results/newspapers.md sections 3 and 8, coordinator decisions 2026-12-04):
  1. OCR error rates per title-year are measured first (beale/newspapers_ocr.py measure).
  2. null      synthetic B3-shaped ciphers (B3's number distribution, English plaintext, keyed to a
               book that is not a newspaper) scanned over a random 20% of the real issues; rz per
               candidate; GPD above q99, bootstrap upper 95%, alpha = 0.01 over the scan's K.
  3. controls  (a) natural: a B3-shaped cipher keyed to the clean text of a reprint found by
               `measure` (e.g. Monroe's annual message), with Beale-style slips, scanned over the
               real issue that printed it, so the key's OCR noise is the paper's own;
               (b) synthetic: a clean 24k-word book slice re-noised at the issue's measured rates
               and spliced into the real issue in place of the same number of its tokens.
  4. scan      B3 over every issue (threshold fixed in 2 before this runs).
Word count convention: m6 v3 tokens with hyphenated words split (Beale's numbering of the
Declaration); digit runs are not words. One process, NUMBA_NUM_THREADS=2.

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.newspapers_scan null
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.newspapers_scan controls
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.newspapers_scan scan
"""
import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import newspapers as NP  # noqa: E402
from beale.drift_refine import DOI_SLIP_RATE, encode, number_weights, slipped_numbering  # noqa: E402
from beale.m6_keysearch import word_initials  # noqa: E402

DER = ROOT / "data/derived/newspapers"
TEXT_DIR = DER / "text"
PERIOD = "1815"             # set by --period: "1815" (1815-1825) or "1880" (1880-1886, H098)
OUT = DER / "phase2" / PERIOD
SPLIT_HYPHENS = True
MIN_WORDS = 3_000           # issues shorter than this (in tokens) are scanned but noted
NULL_FRACTION = 0.20
ALPHA = 0.01


def issue_files():
    y0, y1 = (1815, 1825) if PERIOD == "1815" else (1880, 1886)
    return [f for f in sorted(TEXT_DIR.glob("*/*.txt")) if y0 <= int(f.stem[:4]) <= y1]


def issue_W(f):
    return word_initials(f.read_text(), split_hyphens=SPLIT_HYPHENS)


def inventory():
    """Tokens and windows per issue (for K)."""
    p = OUT / "inventory.json"
    if p.exists():
        return json.loads(p.read_text())
    rows = []
    for f in issue_files():
        n = int(len(issue_W(f)))
        rows.append({"issue": f"{f.parent.name}/{f.stem}", "lccn": f.parent.name, "year": int(f.stem[:4]), "tokens": n})
    OUT.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rows))
    return rows


def k_windows(rows, cmax, stride=NP.DEFAULTS["stride"]):
    return int(sum(max(0, -(-(r["tokens"] - cmax + 1) // stride)) for r in rows if r["tokens"] > cmax))


def gpd_threshold(g, K, alpha=ALPHA, boot=400, seed=0):
    rng = np.random.default_rng(seed)
    g = np.asarray(g, float)
    u = float(np.quantile(g, 0.99))
    y = g[g > u] - u
    pu = float((g > u).mean())
    p = alpha / K

    def T(yy):
        xi, sig = NP.gpd_pwm(yy)
        return u + (sig / xi) * ((p / pu) ** (-xi) - 1) if abs(xi) > 1e-6 else u + sig * np.log(pu / p)
    Ts = [T(rng.choice(y, len(y))) for _ in range(boot)]
    xi, sig = NP.gpd_pwm(y)
    return {"n": int(len(g)), "u": u, "xi": float(xi), "sigma": float(sig), "T_point": float(T(y)),
            "T_up95": float(np.quantile(Ts, 0.95)), "K": int(K), "q999": float(np.quantile(g, 0.999)),
            "max": float(g.max())}


def synth_cipher(target, pool, rng):
    """A B3-shaped cipher keyed to a random book slice (not a newspaper): English plaintext from
    another book, B3's number distribution, Beale-style slips."""
    nmax, n = int(target.max()), len(target)
    wts = number_weights(target, nmax)
    while True:
        ih, ip = (int(x) for x in rng.choice(len(pool), 2, replace=False))
        A = pool.arrays(ih)
        if len(A[0]) > nmax + 3000:
            break
    P = pool.letters(ip)
    b = int(rng.integers(0, len(P) - n))
    nums, words, _ = slipped_numbering(nmax, DOI_SLIP_RATE, rng)
    p0 = int(rng.integers(0, len(A[0]) - int(words.max()) - 10))
    return encode(P[b:b + n], A[0][p0:], nums, words, wts, rng)


def cmd_null(args):
    B3 = NP._targets()["B3"]
    rows = inventory()
    rng = np.random.default_rng(args.seed)
    files = issue_files()
    idx = rng.choice(len(files), int(round(NULL_FRACTION * len(files))), replace=False)
    pool = NP.Pool(n_hf=40, hf_shard=-5)
    rz_all, zr_all, per = [], [], []
    t0 = time.time()
    for c, i in enumerate(sorted(idx)):
        W = issue_W(files[i])
        cs = synth_cipher(B3, pool, rng)
        cp = NP.OCRCipher(cs)
        if len(W) < cp.maxc + 500:
            continue
        r = NP.issue_scan(W, cp)
        k = NP._dedupe(r)
        rz_all.append(r["rz"][k])
        zr_all.append(r["z_ref"][k])
        per.append({"issue": f"{files[i].parent.name}/{files[i].stem}", "n": int(len(k)),
                    "rz_max": float(r["rz"][k].max()), "z_ref_med": float(np.median(r["z_ref"]))})
        if c % 50 == 0:
            print(f"null {c}/{len(idx)} issues, {sum(len(x) for x in rz_all)} candidates, {time.time() - t0:.0f} s",
                  flush=True)
    rz, zr = np.concatenate(rz_all), np.concatenate(zr_all)
    K = k_windows(rows, int(B3.max()))
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / "null_real.npz", rz=rz, z_ref=zr)
    res = {"n_issues": len(per), "n_candidates": int(len(rz)), "K_B3": K, "secs": round(time.time() - t0),
           "rz": gpd_threshold(rz, K), "z_ref": gpd_threshold(zr, K),
           "rz_quantiles": {str(q): float(np.quantile(rz, q)) for q in (0.5, 0.9, 0.99, 0.999)},
           "per_issue": per}
    (OUT / "null_real.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "per_issue"}, indent=1), flush=True)


def load_threshold():
    return json.loads((OUT / "null_real.json").read_text())["rz"]["T_up95"]


def cmd_scan(args):
    """B3 over every issue; keeps every candidate with rz >= 4 or among each issue's top 3."""
    B3 = NP._targets()["B3"]
    cp = NP.OCRCipher(B3)
    T = load_threshold()
    out_p = OUT / "scan_B3.jsonl"
    done = set()
    if out_p.exists():
        done = {json.loads(ln)["issue"] for ln in out_p.read_text().splitlines()}
    t0 = time.time()
    files = issue_files()
    with out_p.open("a") as fo:
        for c, f in enumerate(files):
            name = f"{f.parent.name}/{f.stem}"
            if name in done:
                continue
            W = issue_W(f)
            if len(W) < cp.maxc + 500:
                fo.write(json.dumps({"issue": name, "tokens": int(len(W)), "skipped": "too short"}) + "\n")
                continue
            r = NP.issue_scan(W, cp)
            order = np.argsort(r["rz"])[::-1]
            keep = [int(j) for j in order[:3]] + [int(j) for j in order[3:] if r["rz"][j] >= 4.0]
            cands = []
            for j in keep:
                dec = NP.decode_profile(W, cp, int(r["starts"][j]), r["profs"][j])
                cands.append({"rz": round(float(r["rz"][j]), 3), "z_ref": round(float(r["z_ref"][j]), 3),
                              "z_const": round(float(r["z_const"][j]), 3), "start": int(r["implied"][j]) + 1,
                              "window_start": int(r["starts"][j]) + 1, "slips": float(r["out"][j, 1]),
                              "decode": "".join(chr(97 + x) if x >= 0 else "?" for x in dec)})
            fo.write(json.dumps({"issue": name, "tokens": int(len(W)), "n_cand": int(len(r["rz"])),
                                 "rz_max": cands[0]["rz"], "hit": bool(cands[0]["rz"] >= T), "top": cands}) + "\n")
            fo.flush()
            if c % 100 == 0:
                print(f"scan {c}/{len(files)}, {time.time() - t0:.0f} s", flush=True)
    print("scan done", flush=True)


# ------------------------------------------------------------------------------------- controls
CLOSED_MAX_R = 0.0125        # "about 1% or less" (coordinator, 2026-12-04): measured r_total <= 1.25%
MIN_MEASURED = 1000          # aligned true words needed for a title-year rate (else the title's pooled rate)


def measured_rates():
    from beale.newspapers_ocr import rates
    R = rates(min_words=MIN_MEASURED, period=PERIOD)
    # pooled per title, for title-years with too few aligned words
    pooled = defaultdict(lambda: defaultdict(float))
    for k, v in R.items():
        if v.get("n_true", 0) > 0:
            P = pooled[k.split("/")[0]]
            for f in ("split", "merge", "drop", "insert", "run_words", "g"):
                P[f] += v[f] * v["n_true"]
            P["n"] += v["n_true"]
    out = {}
    rows = inventory()
    tys = sorted({f"{r['lccn']}/{r['year']}" for r in rows})
    for ty in tys:
        v = R.get(ty, {})
        src = "title-year"
        if not v.get("enough"):
            P = pooled.get(ty.split("/")[0])
            if P and P["n"] >= MIN_MEASURED:
                v = {f: P[f] / P["n"] for f in ("split", "merge", "drop", "insert", "run_words", "g")}
                v["n_true"] = int(P["n"])
                v["r_total"] = v["split"] + v["merge"] + v["drop"] + v["insert"] + v["run_words"]
                src = "title pooled"
            else:
                out[ty] = {"source": "unmeasured", "n_true": int(v.get("n_true", 0))}
                continue
        out[ty] = {"source": src, **{k: v[k] for k in ("split", "merge", "drop", "insert", "run_words", "g",
                                                       "r_total", "n_true")}}
    return out


def _mix(m):
    """Measured event mix -> noise model mix (runs of lost / extra words folded into drop / insert)."""
    tot = m["split"] + m["merge"] + m["drop"] + m["insert"] + m["run_words"]
    if tot <= 0:
        return NP.EVENT_MIX, 0.0
    return ({"split": m["split"] / tot, "merge": m["merge"] / tot, "drop": (m["drop"] + m["run_words"] / 2) / tot,
             "insert": (m["insert"] + m["run_words"] / 2) / tot}, tot)


def cmd_controls(args):
    """(b) Per title-year: synthetic B3-shaped keys in clean book text, re-noised at the title-year's
    measured rates and event mix, spliced into a real issue of that title-year in place of the same
    number of its tokens; the whole real issue is scanned. Power = share found (best key candidate
    rz >= the pre-registered threshold)."""
    B3 = NP._targets()["B3"]
    T = load_threshold()
    rates = measured_rates()
    rows = inventory()
    by_ty = defaultdict(list)
    for r in rows:
        if r["tokens"] >= 4000:
            by_ty[f"{r['lccn']}/{r['year']}"].append(r["issue"])
    pool = NP.Pool(n_hf=40, hf_shard=-6)
    rng = np.random.default_rng(args.seed + 100)
    out_p = OUT / "controls_synthetic.json"
    res = json.loads(out_p.read_text()) if out_p.exists() else {}
    wts = number_weights(B3, int(B3.max()))
    for ty, m in sorted(rates.items()):
        if ty in res or m["source"] == "unmeasured" or not by_ty.get(ty):
            continue
        mix, r_tot = _mix(m)
        t0 = time.time()
        found, accs, rzs = [], [], []
        for trial in range(args.n_trials):
            iss = by_ty[ty][int(rng.integers(len(by_ty[ty])))]
            Wreal = issue_W(TEXT_DIR / (iss + ".txt"))
            # clean key text: a 2,000-word slice of a book, numbered Beale's way, encoded B3-shaped
            while True:
                ih, ip = (int(x) for x in rng.choice(len(pool), 2, replace=False))
                A = pool.arrays(ih)
                if len(A[0]) > 5000:
                    break
            a0 = int(rng.integers(0, len(A[0]) - 2100))
            key = NP.sub(A, a0, a0 + 2000)
            P = pool.letters(ip)
            b = int(rng.integers(0, len(P) - len(B3)))
            pl = P[b:b + len(B3)]
            nums, words, _ = slipped_numbering(int(B3.max()), DOI_SLIP_RATE, rng)
            cs = encode(pl, key[0], nums, words, wts, rng)
            Wk, pos = NP.ocr_noise(key, r_tot, garble=m["g"], seed=int(rng.integers(2 ** 31)), mix=mix)
            # splice into the real issue
            if len(Wreal) < len(Wk) + 2000:
                continue
            at = int(rng.integers(500, len(Wreal) - len(Wk) - 500))
            W = np.concatenate([Wreal[:at], Wk, Wreal[at + len(Wk):]])
            cp = NP.OCRCipher(cs)
            r = NP.issue_scan(W, cp)
            acc = np.array([(NP.decode_profile(W, cp, int(s_), pr) == pl).mean() for s_, pr in zip(r["starts"], r["profs"])])
            k = acc >= NP.KEY_ACC
            kv = float(r["rz"][k].max()) if k.any() else float("-inf")
            found.append(kv >= T)
            rzs.append(kv)
            accs.append(float(acc[k].max()) if k.any() else 0.0)
        res[ty] = {"source": m["source"], "r_total": r_tot, "g": m["g"], "mix": mix, "n": len(found),
                   "power": float(np.mean(found)) if found else None,
                   "rz_key_median": float(np.median(rzs)) if rzs else None,
                   "acc_after_mean": float(np.mean(accs)) if accs else None, "secs": round(time.time() - t0)}
        out_p.write_text(json.dumps(res, indent=1, default=float))
        print(ty, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in res[ty].items() if k != "mix"}),
              flush=True)


def cmd_natural(args):
    """(a) Natural controls: B3-shaped keys numbered on the clean text of a reprint that the paper
    really printed (found by newspapers_ocr.measure), scanned over that real issue; the key's OCR
    noise is the paper's own. Found = a key candidate (>= 25% of letters right) reaches the threshold."""
    from beale.newspapers_ocr import REF_DIR, norm_tokens, _codes, _align_kernels
    B3 = NP._targets()["B3"]
    T = load_threshold()
    nmax = int(B3.max())
    wts = number_weights(B3, nmax)
    lev, align = _align_kernels()
    segs = defaultdict(lambda: {"good": 0, "n": 0})
    for ln in (DER / f"ocr_windows_{PERIOD}.jsonl").open():
        r = json.loads(ln)
        units = r.get("pair", 0) + r.get("split", 0) + r.get("merge", 0) + r.get("split_bad", 0) + r.get("merge_bad", 0)
        good = units >= 10 and (r.get("near", 0) + r.get("split", 0) + r.get("merge", 0)) / units >= 0.6
        key = (r["lccn"], r["issue"], r["ref"], r["ref_start"], r["ocr_start"])
        segs[key]["n"] += r["n_true"]
        segs[key]["good"] += r["n_true"] if good else 0
    cand = [k for k, v in segs.items() if v["n"] >= nmax + 150 and v["good"] >= 0.9 * v["n"]]
    rng = np.random.default_rng(args.seed + 200)
    rng.shuffle(cand)
    cand = cand[:args.n_natural]
    rt = {f.stem: norm_tokens(f.read_text(errors="ignore")) for f in REF_DIR.glob("*.txt")}
    pool = NP.Pool(n_hf=0)
    res = []
    for lccn, iss, ref, j0, i0 in cand:
        text = (TEXT_DIR / lccn / (iss + ".txt")).read_text()
        W = word_initials(text, split_hyphens=SPLIT_HYPHENS)
        otoks = norm_tokens(text)
        # the true OCR position of the reference's first word, from a fresh alignment of the opening
        Rc, lR = _codes(rt[ref][j0:j0 + 200])
        Oc, lO = _codes(otoks[i0:i0 + 220])
        ops, ri, oi = align(Rc, lR, Oc, lO)
        s_true = i0 + int(oi[0]) if ops[0] == 0 else i0
        kinit = np.array([ord(w[0]) - 97 if w else 23 for w in rt[ref][j0:j0 + nmax + 400]], np.int64)
        P = pool.letters(int(rng.integers(len(pool))))
        b = int(rng.integers(0, len(P) - len(B3)))
        pl = P[b:b + len(B3)]
        nums, words, _ = slipped_numbering(nmax, DOI_SLIP_RATE, rng)
        if words.max() >= len(kinit):
            continue
        cs = encode(pl, kinit, nums, words, wts, rng)
        cp = NP.OCRCipher(cs)
        r = NP.issue_scan(W, cp)
        acc = np.array([(NP.decode_profile(W, cp, int(s_), pr) == pl).mean() for s_, pr in zip(r["starts"], r["profs"])])
        k = acc >= NP.KEY_ACC
        kv = float(r["rz"][k].max()) if k.any() else float("-inf")
        top = int(np.argmax(r["rz"]))
        sc = NP.slide_scores(W, cp.c, NP.P4)
        lo = max(0, s_true - 12)
        res.append({"issue": f"{lccn}/{iss}", "ref": ref, "ref_start": int(j0), "s_true": s_true,
                    "acc_exact_true": float((W[np.clip(s_true + cs - 1, 0, len(W) - 1)] == pl).mean()),
                    "z_exact_best_near_true": float((sc[lo:s_true + 13].max() - sc.mean()) / sc.std()),
                    "rz_key": kv, "acc_after": float(acc[k].max()) if k.any() else float(acc.max()),
                    "top_is_key": bool(k[top]), "found": bool(kv >= T)})
        print(json.dumps(res[-1]), flush=True)
        (OUT / "controls_natural.json").write_text(json.dumps(res, indent=1))


# ------------------------------------------------------------------------------------- summary
TITLES = {"sn83026162": "Herald of the Valley (Fincastle)", "sn83026170": "Alexandria Gazette & Daily Advertiser",
          "sn84038753": "The Alexandrian", "sn85025001": "Alexandria Gazette & Advertiser",
          "sn85025006": "Phenix Gazette (Alexandria)", "sn85025230": "Central Gazette (Charlottesville)",
          "sn85027015": "The Virginian (Lynchburg)", "sn84024014": "Alexandria Gazette, Commercial and Political",
          "sn84024710": "Virginia Argus (Richmond)", "sn84024735": "Richmond Enquirer", "sn84024736": "The Enquirer (Richmond)",
          "sn86071520": "The Alexandria Gazette (1822)", "sn86071587": "Fincastle Mirror",
          "sn85025815": "Norfolk Gazette and Publick Ledger", "sn84024627": "Winchester Republican",
          "sn84037834": "Harpers-Ferry Free Press", "sn84025997": "Winchester Gazette",
          "sn84024505": "Intelligencer & Petersburg Commercial Advertiser", "sn84024513": "The Alexandria Herald",
          "sn83045110": "Constitutional Whig (Richmond)"}


def title_name(lccn):
    if lccn in TITLES:
        return TITLES[lccn]
    p = DER / "meta/manifest_1880_summary.json"
    if p.exists():
        for x in json.loads(p.read_text())["titles"]:
            if x["lccn"] == lccn:
                return x["title"]
    return lccn


def status(power, r):
    if power is None or r is None:
        return "too weak to decide (unmeasured)"
    if power >= 0.80 and r <= CLOSED_MAX_R:
        return "closed"
    if power >= 0.50:
        return "evidence against"
    return "too weak to decide"


def cmd_summary(args):
    rows = inventory()
    rates = measured_rates()
    ctl = json.loads((OUT / "controls_synthetic.json").read_text()) if (OUT / "controls_synthetic.json").exists() else {}
    scan = {}
    if (OUT / "scan_B3.jsonl").exists():
        for ln in (OUT / "scan_B3.jsonl").open():
            r = json.loads(ln)
            scan[r["issue"]] = r
    T = load_threshold()
    ty = defaultdict(lambda: {"issues": 0, "pages": 0, "tokens": 0, "scanned": 0, "hits": 0, "rz_max": None})
    for r in rows:
        k = f"{r['lccn']}/{r['year']}"
        d = ty[k]
        d["issues"] += 1
        d["tokens"] += r["tokens"]
        s_ = scan.get(r["issue"])
        if s_ and not s_.get("skipped"):
            d["scanned"] += 1
            d["hits"] += int(s_["rz_max"] >= T)
            d["rz_max"] = s_["rz_max"] if d["rz_max"] is None else max(d["rz_max"], s_["rz_max"])
    out = {}
    for k in sorted(ty):
        m = rates.get(k, {"source": "unmeasured"})
        c = ctl.get(k, {})
        pw = c.get("power")
        r_ = m.get("r_total")
        out[k] = {"title": title_name(k.split("/")[0]), **ty[k], "rate_source": m["source"], "r_total": r_,
                  "g": m.get("g"), "aligned_words": m.get("n_true"), "power": pw, "control_n": c.get("n"),
                  "status": status(pw, r_)}
    (OUT / "summary.json").write_text(json.dumps({"threshold_rz": T, "by_title_year": out}, indent=1, default=float))
    for k, v in out.items():
        print(k, json.dumps({a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()}))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--seed", type=int, default=8)
    ap.add_argument("--n-trials", type=int, default=20)
    ap.add_argument("--n-natural", type=int, default=40)
    ap.add_argument("--period", default="1815", choices=("1815", "1880"))
    a = ap.parse_args(argv)
    global PERIOD, OUT
    PERIOD = a.period
    OUT = DER / "phase2" / PERIOD
    OUT.mkdir(parents=True, exist_ok=True)
    {"null": cmd_null, "scan": cmd_scan, "controls": cmd_controls, "natural": cmd_natural,
     "summary": cmd_summary}[a.cmd](a)


if __name__ == "__main__":
    main()
