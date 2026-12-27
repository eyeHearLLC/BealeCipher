"""M8.34 (ledger H250): key scan of the American Stories newspaper articles.

American Stories (Dell et al. 2023, CC-BY-4.0) is a re-OCR of Chronicling America scans with a
layout model that groups text boxes into articles. Tier A is 1815-1825 (11 yearly archives),
tier B 1880-1886 (7 archives; each tier is pre-registered and run on its own).

The design extends M8.8 (results/newspapers.md; beale/newspapers.py, newspapers_ocr.py,
newspapers_scan.py) from the issue to the article:

  ingest     Stream each verified archive (tarfile 'r|gz'; members are only read, never extracted
             by name) and write one row per article to data/derived/american_stories/.
  inventory  Step 0, no scoring: titles, states, scans, articles and words per year; which of the
             20 Virginia LCCNs of M8.8 are present; the scan groups and the family size K.
  measure    OCR error per year and per title from reprints of the M8.8 reference texts
             (newspapers_ocr's reprint finder and word aligner, unchanged).
  null       Synthetic target-shaped ciphers (one per group and replicate) over the real articles.
  natural    Controls keyed on the clean text of a reprint, scanned against the article that
             printed it.
  controls   Controls in clean book text, re-noised at the measured rates, spliced in as an article.
  freeze     Thresholds and control power -> frozen.json (must be committed before `scan`).
  scan       The real ciphers (refuses to run without frozen.json).
  summary    Bands per year and per title-year -> results/american_stories.json.

Unit and statistic. The unit is the article (headline, byline and body in that order; line-end
hyphens joined; m6 v3 tokens with hyphenated words split, as M8.8). The release's article order
within a page is a layout model's, so words are never counted across articles. Every start word of
every article long enough to hold the target's largest number is covered by strided windows of 60,
each refined by the OCR-tolerant matcher of M8.8 (newspapers.ocr_refine_batch, parameters
unchanged). An article is far shorter than an issue, so M8.8's two standardizations are adapted:
  z_ref  the penalized refined score per quadgram, standardized by the mean and sd of the target's
         exact-count sliding score over the article read as a ring (len(W) starts instead of
         len(W) - max + 1, which can be 1);
  rz     z_ref standardized by the median and MAD of all candidates of the same target in the same
         group. A group is a title-year; title-years with fewer than G_MIN windows are pooled by
         year, and years still below G_MIN are pooled over the tier. Groups are fixed from the
         inventory before anything is scored.

Every process that reads the downloaded archives, or text derived from them, runs with -I:

    .venv/bin/python -I beale/m834_american_stories.py ingest --tier A
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m834_american_stories.py null --tier A
"""
import argparse
import gzip
import json
import re
import sys
import tarfile
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

RAW = ROOT / "data/raw/american_stories"
DER = ROOT / "data/derived/american_stories"
RES_JSON = ROOT / "results/american_stories.json"
TIERS = {"A": (1815, 1825), "B": (1880, 1886)}
VA_LCCNS = {"sn83026162", "sn83026170", "sn84038753", "sn85025001", "sn85025006", "sn85025230", "sn85027015",
            "sn84024014", "sn84024710", "sn84024735", "sn84024736", "sn86071520", "sn86071587", "sn85025815",
            "sn84024627", "sn84037834", "sn84025997", "sn84024505", "sn84024513", "sn83045110"}
MEMBER = re.compile(r"^faro_(\d{4})/(\d{4}-\d{2}-\d{2})_p([0-9A-Za-z]{1,6})_([a-z]{0,3}\d{8,10})_[0-9A-Za-z_]+\.json$")
MAX_MEMBER = 50_000_000
SPLIT_HYPHENS = True
STRIDE = 60
G_MIN = 500                  # windows a title-year needs to be its own group
ALPHA = 0.01                 # family-wise, over the three targets and all their windows
TARGET_NAMES = ("B3", "B1_part2", "B1")
CLOSED_MAX_R = 0.0125        # M8.8's rule: a stratum closes only with measured r_total <= 1.25%
MIN_MEASURED = 1000          # aligned true words needed for a measured rate
KEY_ACC = 0.25               # a candidate "is the key" if >= 25% of its decode is the plaintext
REAL_SCALE = {"A": 1.0, "B": 1.13}   # tier B (pre-registered): a control's rz is divided by the mean ratio
#                              of the real B3's group MAD to the synthetic ciphers', as measured in tier A
DECODE_Z = {"A": 5.0, "B": 6.5}      # z_ref from which a scan candidate's decode and profile are stored
CAP_MAX = {"B": 0.50}        # tier B (pre-registered): articles carrying acceptance rule A4's text tags for
#                              lists (cap_density > 0.6, index_like > 0.8, or 0.35 and 0.55 together), or with
#                              more than this share of capitalized words, are set aside before the threshold
#                              is fitted; A4's 0.6 was set on clean text, and this OCR dilutes capitals
HOT_RZ, HOT_REPS = 4.0, 3    # an article whose null rz reaches HOT_RZ under >= HOT_REPS different synthetic
#                              ciphers responds to any cipher (in tier A: alphabetical lists of names); it is
#                              set aside before the threshold is fitted and cannot count as a hit
_HYPH = re.compile(r"(?<=[^\W\d_])-[ \t]*\n\s*(?=[^\W\d_])")


def log(*a):
    msg = time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(x) for x in a)
    print(msg, flush=True)
    DER.mkdir(parents=True, exist_ok=True)
    with (DER / "run.log").open("a") as f:
        f.write(msg + "\n")


def stop_requested():
    return (DER / "STOP").exists()


def years(tier):
    y0, y1 = TIERS[tier]
    return list(range(y0, y1 + 1))


def archive(year):
    return RAW / f"faro_{year}.tar.gz"


def usable(year):
    a = archive(year)
    return a.exists() and Path(str(a) + ".ok").exists()


# ------------------------------------------------------------------------------------- ingest
def _s(x, n=400):
    return x[:n] if isinstance(x, str) else ""


def ingest_year(year):
    """One archive -> articles_<year>.jsonl.gz (one row per article) and scans_<year>.json."""
    out_p = DER / f"articles_{year}.jsonl.gz"
    meta_p = DER / f"scans_{year}.json"
    if out_p.exists() and meta_p.exists():
        return json.loads(meta_p.read_text())
    tmp = DER / f"articles_{year}.jsonl.gz.part"
    seen, st = set(), defaultdict(int)
    box_words = defaultdict(int)
    t0 = time.time()
    with tarfile.open(archive(year), "r|gz") as tf, gzip.open(tmp, "wt", compresslevel=5) as fo:
        for mem in tf:
            if not mem.isfile():
                continue
            st["members"] += 1
            m = MEMBER.match(mem.name)
            if not m or mem.size > MAX_MEMBER:
                st["skipped_name_or_size"] += 1
                continue
            try:
                d = json.loads(tf.extractfile(mem).read())
            except (ValueError, UnicodeDecodeError):
                st["bad_json"] += 1
                continue
            if not isinstance(d, dict):
                st["bad_json"] += 1
                continue
            sid = _s(d.get("id"), 120) or mem.name.rsplit("/", 1)[-1][:120]
            if sid in seen:
                st["duplicate_scans"] += 1
                continue
            seen.add(sid)
            lc = d.get("lccn") if isinstance(d.get("lccn"), dict) else {}
            ed = d.get("edition") if isinstance(d.get("edition"), dict) else {}
            lccn = _s(lc.get("lccn"), 12) or m.group(4)
            date = _s(ed.get("date"), 10) or m.group(2)
            if lccn != m.group(4) or date != m.group(2):
                st["name_json_mismatch"] += 1
            if not date.startswith(str(year)):
                st["date_outside_year"] += 1
            legib, cls = {}, {}
            for b in d.get("bboxes") or []:
                if not isinstance(b, dict):
                    continue
                legib[b.get("id")] = _s(b.get("legibility"), 20)
                cls[b.get("id")] = _s(b.get("class"), 30)
                box_words[_s(b.get("class"), 30)] += len(_s(b.get("raw_text"), 10 ** 7).split())
            st["scans"] += 1
            for a in d.get("full articles") or []:
                if not isinstance(a, dict):
                    continue
                ids = [i for i in (a.get("object_ids") or []) if isinstance(i, int)]
                lg = defaultdict(int)
                for i in ids:
                    lg[legib.get(i, "")] += 1
                row = {"id": f"{sid}#{a.get('full_article_id')}", "lccn": lccn, "title": _s(lc.get("title")),
                       "state": _s(lc.get("state"), 60), "date": date, "ed": _s(ed.get("edition"), 10),
                       "page": m.group(3), "headline": _s(a.get("headline"), 10 ** 6),
                       "byline": _s(a.get("byline"), 10 ** 6), "article": _s(a.get("article"), 10 ** 7),
                       "legib": dict(lg)}
                fo.write(json.dumps(row) + "\n")
                st["articles"] += 1
    tmp.rename(out_p)
    meta = {"year": year, **st, "box_words_by_class": dict(box_words), "secs": round(time.time() - t0)}
    meta_p.write_text(json.dumps(meta, indent=1))
    return meta


def cmd_ingest(args):
    DER.mkdir(parents=True, exist_ok=True)
    for y in years(args.tier):
        if not usable(y):
            log(f"ingest {y}: archive or its .ok marker is missing; skipped")
            continue
        m = ingest_year(y)
        log(f"ingest {y}: {m.get('scans', 0)} scans, {m.get('articles', 0)} articles, "
            f"{m.get('duplicate_scans', 0)} duplicate scans, {m.get('bad_json', 0)} unreadable")
        if stop_requested():
            return


def iter_scan_articles(year, st, box_words):
    """Stream one archive; yield one row per article (the parsing of ingest_year, as a generator)."""
    seen = set()
    with tarfile.open(archive(year), "r|gz") as tf:
        for mem in tf:
            if not mem.isfile():
                continue
            st["members"] += 1
            m = MEMBER.match(mem.name)
            if not m or mem.size > MAX_MEMBER:
                st["skipped_name_or_size"] += 1
                continue
            try:
                d = json.loads(tf.extractfile(mem).read())
            except (ValueError, UnicodeDecodeError):
                st["bad_json"] += 1
                continue
            if not isinstance(d, dict):
                st["bad_json"] += 1
                continue
            sid = _s(d.get("id"), 120) or mem.name.rsplit("/", 1)[-1][:120]
            if sid in seen:
                st["duplicate_scans"] += 1
                continue
            seen.add(sid)
            lc = d.get("lccn") if isinstance(d.get("lccn"), dict) else {}
            ed = d.get("edition") if isinstance(d.get("edition"), dict) else {}
            lccn = _s(lc.get("lccn"), 12) or m.group(4)
            date = _s(ed.get("date"), 10) or m.group(2)
            if lccn != m.group(4) or date != m.group(2):
                st["name_json_mismatch"] += 1
            if not date.startswith(str(year)):
                st["date_outside_year"] += 1
            for b_ in d.get("bboxes") or []:
                if isinstance(b_, dict):
                    box_words[_s(b_.get("class"), 30)] += len(_s(b_.get("raw_text"), 10 ** 7).split())
            st["scans"] += 1
            first = True
            for a_ in d.get("full articles") or []:
                if not isinstance(a_, dict):
                    continue
                st["articles"] += 1
                yield {"id": f"{sid}#{a_.get('full_article_id')}", "lccn": lccn, "title": _s(lc.get("title")),
                       "state": _s(lc.get("state"), 60), "date": date, "ed": _s(ed.get("edition"), 10),
                       "page": m.group(3), "headline": _s(a_.get("headline"), 10 ** 6),
                       "byline": _s(a_.get("byline"), 10 ** 6), "article": _s(a_.get("article"), 10 ** 7),
                       "first_of_scan": first}
                first = False


def prep_year(tier, year, kit):
    """Tier B scale: one pass over one archive does the inventory counts, the reprint alignment and
    the eligible-article cache, and keeps the text of eligible articles only.
    -> prep_<tier>_<year>.json, eligible_<tier>_<year>.npz / .json, articles_<year>.jsonl.gz,
       ocr_windows_<tier>_<year>.jsonl"""
    NO, rt, index, lev, align = kit
    meta_p = DER / f"prep_{tier}_{year}.json"
    if meta_p.exists():
        return json.loads(meta_p.read_text())
    cmax = target_max()
    cmin = min(cmax.values())
    st, box_words = defaultdict(int), defaultdict(int)
    per = defaultdict(lambda: defaultdict(int))
    titles, hist = {}, np.zeros(80, np.int64)
    Ws, meta, n_seg, t0 = [], [], 0, time.time()
    art_tmp, ocr_tmp = DER / f"articles_{year}.jsonl.gz.part", DER / f"ocr_windows_{tier}_{year}.jsonl.part"
    with gzip.open(art_tmp, "wt", compresslevel=5) as fo, ocr_tmp.open("w") as fw:
        for row in iter_scan_articles(year, st, box_words):
            otoks = NO.norm_tokens(unit_text(row), SPLIT_HYPHENS)
            n = len(otoks)
            P = per[row["lccn"]]
            titles[row["lccn"]] = (row["title"], row["state"])
            P["articles"] += 1
            P["words"] += n
            P["scans_with_articles"] += int(row.pop("first_of_scan"))
            hist[min(n // 50, 79)] += 1
            for t, c in cmax.items():
                if n >= c:
                    P[f"eligible_{t}"] += 1
                    P[f"eligible_words_{t}"] += n
                    P[f"windows_{t}"] += n_windows(n, c)
            if n >= 120:
                for w in _align_article(NO, rt, index, lev, align, otoks):
                    n_seg += 1
                    fw.write(json.dumps({"id": row["id"], "lccn": row["lccn"], "date": row["date"], **w}) + "\n")
            if n >= cmin:
                W = initials(row)
                Ws.append(W.astype(np.int8))
                meta.append({"id": row["id"], "lccn": row["lccn"], "year": year, "date": row["date"],
                             "page": row["page"], "n": int(len(W))})
                fo.write(json.dumps(row) + "\n")
            if st["articles"] % 200000 == 0:
                log(f"prep {year}: {st['scans']} scans, {st['articles']} articles, {len(meta)} eligible, "
                    f"{time.time() - t0:.0f} s")
                if stop_requested():
                    log("prep: STOP requested; this year will restart from its beginning")
                    return None
    off = np.zeros(len(Ws) + 1, np.int64)
    np.cumsum([len(w) for w in Ws], out=off[1:])
    np.savez_compressed(DER / f"eligible_{tier}_{year}.npz", W=np.concatenate(Ws) if Ws else np.zeros(0, np.int8),
                        off=off)
    (DER / f"eligible_{tier}_{year}.json").write_text(json.dumps(meta))
    art_tmp.rename(DER / f"articles_{year}.jsonl.gz")
    ocr_tmp.rename(DER / f"ocr_windows_{tier}_{year}.jsonl")
    rows = [{"lccn": l, "year": year, "title": titles[l][0], "state": titles[l][1],
             "virginia_m88": l in VA_LCCNS, **P} for l, P in sorted(per.items())]
    out = {"year": year, "scans": dict(st), "box_words_by_class": dict(box_words), "title_years": rows,
           "length_hist_50": [int(x) for x in hist], "reprint_windows": n_seg, "secs": round(time.time() - t0)}
    meta_p.write_text(json.dumps(out))
    return out


def cmd_prep(args):
    from beale import newspapers_ocr as NO
    rt, index = NO.build_index()
    lev, align = NO._align_kernels()
    ys = [int(y) for y in args.years.split(",")] if args.years else years(args.tier)
    for y in ys:
        if not usable(y):
            log(f"prep {y}: archive or its .ok marker is missing; skipped")
            continue
        m = prep_year(args.tier, y, (NO, rt, index, lev, align))
        if m is None:
            return
        log(f"prep {y}: {m['scans'].get('scans', 0)} scans, {m['scans'].get('articles', 0)} articles, "
            f"{sum(r.get('eligible_B3', 0) for r in m['title_years'])} eligible for B3, {m['secs']} s")


# ------------------------------------------------------------------------------------- text
def unit_text(row):
    """The article as one text: headline, byline, body; a word hyphenated across a line is joined."""
    t = "\n".join(x for x in (row.get("headline"), row.get("byline"), row.get("article")) if x)
    return _HYPH.sub("", t)


def articles(year):
    with gzip.open(DER / f"articles_{year}.jsonl.gz", "rt") as f:
        for ln in f:
            yield json.loads(ln)


def initials(row):
    from beale.m6_keysearch import word_initials
    return word_initials(unit_text(row), split_hyphens=SPLIT_HYPHENS)


def n_windows(n_words, cmax, stride=STRIDE):
    n = n_words - cmax + 1
    return -(-n // stride) if n > 0 else 0


def targets():
    from beale import stats as S
    C = S.load_ciphers()
    return {"B3": np.asarray(C["B3"], np.int64), "B1_part2": np.asarray(C["B1"][206:], np.int64),
            "B1": np.asarray(C["B1"], np.int64)}


def target_max():
    """Largest number of each target (the words an article needs to key it); no scoring."""
    return {k: int(v.max()) for k, v in targets().items()}


# ------------------------------------------------------------------------------------- inventory
def cmd_inventory(args):
    """Step 0 (no scoring): one row per article with its word count -> index_<tier>.jsonl.gz, and
    inventory_<tier>.json with coverage by year, title and state, the groups and K per target."""
    tier = args.tier
    cmax = target_max()
    preps = [DER / f"prep_{tier}_{y}.json" for y in years(tier)]
    if any(p_.exists() for p_ in preps):
        ms = [json.loads(p_.read_text()) for p_ in preps if p_.exists()]
        rows = [r for m in ms for r in m["title_years"]]
        inv = {"tier": tier, "years": [m["year"] for m in ms], "target_max": cmax, "stride": STRIDE, "g_min": G_MIN,
               "title_years": rows, "groups": assign_groups(rows, tier),
               "K": {t: int(sum(r.get(f"windows_{t}", 0) for r in rows)) for t in cmax},
               "scans": {str(m["year"]): m["scans"] for m in ms},
               "box_words_by_class": {str(m["year"]): m["box_words_by_class"] for m in ms},
               "length_hist_50": [int(x) for x in np.sum([m["length_hist_50"] for m in ms], axis=0)]}
        (DER / f"inventory_{tier}.json").write_text(json.dumps(inv, indent=1))
        log(f"inventory {tier} (from prep): {len({r['lccn'] for r in rows})} titles, "
            f"{sum(r['articles'] for r in rows)} articles, {sum(r['words'] for r in rows)} words, K {inv['K']}")
        return
    idx_p = DER / f"index_{tier}.jsonl.gz"
    per = defaultdict(lambda: defaultdict(int))
    titles = {}
    ys = [y for y in years(tier) if (DER / f"articles_{y}.jsonl.gz").exists()]
    with gzip.open(idx_p, "wt", compresslevel=5) as fo:
        for y in ys:
            for row in articles(y):
                n = int(len(initials(row)))
                k = (row["lccn"], y)
                titles[row["lccn"]] = (row["title"], row["state"])
                P = per[k]
                P["articles"] += 1
                P["words"] += n
                P["scans_seen"] += 0
                for t, c in cmax.items():
                    if n >= c:
                        P[f"eligible_{t}"] += 1
                        P[f"eligible_words_{t}"] += n
                        P[f"windows_{t}"] += n_windows(n, c)
                fo.write(json.dumps({"id": row["id"], "lccn": row["lccn"], "year": y, "date": row["date"],
                                     "n": n}) + "\n")
            log(f"inventory {y} done")
    scans = defaultdict(set)
    for y in ys:
        for row in articles(y):
            scans[(row["lccn"], y)].add(row["id"].split("#")[0])
    rows = []
    for (lccn, y), P in sorted(per.items()):
        rows.append({"lccn": lccn, "year": y, "title": titles[lccn][0], "state": titles[lccn][1],
                     "virginia_m88": lccn in VA_LCCNS, "scans_with_articles": len(scans[(lccn, y)]), **P})
    for r in rows:
        r.pop("scans_seen", None)
    groups = assign_groups(rows, tier)
    meta = {y: json.loads((DER / f"scans_{y}.json").read_text()) for y in ys}
    inv = {"tier": tier, "years": ys, "target_max": cmax, "stride": STRIDE, "g_min": G_MIN,
           "title_years": rows, "groups": groups,
           "K": {t: int(sum(r.get(f"windows_{t}", 0) for r in rows)) for t in cmax},
           "scans": {str(y): {k: v for k, v in m.items() if k != "box_words_by_class"} for y, m in meta.items()},
           "box_words_by_class": {str(y): m["box_words_by_class"] for y, m in meta.items()}}
    (DER / f"inventory_{tier}.json").write_text(json.dumps(inv, indent=1))
    tot = defaultdict(int)
    for r in rows:
        for k in ("articles", "words", "eligible_B3", "eligible_B1_part2", "windows_B3", "windows_B1_part2"):
            tot[k] += r.get(k, 0)
    log(f"inventory {tier}: {len({r['lccn'] for r in rows})} titles, {len({r['state'] for r in rows})} states, "
        f"{dict(tot)}; Virginia M8.8 titles present: {sorted({r['lccn'] for r in rows if r['virginia_m88']})}")


def assign_groups(rows, tier):
    """{target: {"lccn/year": group}}. A title-year with >= G_MIN windows is its own group; the
    others pool by year ("year/<y>") if the pool has >= G_MIN windows, else over the tier."""
    out = {}
    for t in TARGET_NAMES:
        g, small = {}, defaultdict(int)
        for r in rows:
            w = r.get(f"windows_{t}", 0)
            if w >= G_MIN:
                g[f"{r['lccn']}/{r['year']}"] = f"{r['lccn']}/{r['year']}"
            elif w > 0:
                small[r["year"]] += w
        for r in rows:
            w = r.get(f"windows_{t}", 0)
            if 0 < w < G_MIN:
                g[f"{r['lccn']}/{r['year']}"] = f"year/{r['year']}" if small[r["year"]] >= G_MIN else f"tier/{tier}"
        out[t] = g
    return out


def load_inventory(tier):
    return json.loads((DER / f"inventory_{tier}.json").read_text())


# ------------------------------------------------------------------------------------- OCR error
def _align_article(NO, rt, index, lev, align, otoks, min_ref_words=150):
    """newspapers_ocr.measure's inner loop for one article: find reprints of the reference texts,
    align each to its clean text, count events per window of NO.WIN reference words."""
    segs = []
    for ref, cl in NO.find_reprints(otoks, index):
        i0, j0 = cl[0]
        i1, j1 = cl[-1][0] + NO.NG, cl[-1][1] + NO.NG
        if j1 - j0 >= min_ref_words:
            segs.append((len(cl), ref, i0, i1, j0, j1))
    segs.sort(reverse=True)
    taken = []
    for hits, ref, i0, i1, j0, j1 in segs:
        if any(not (i1 <= a0 or i0 >= a1) for a0, a1 in taken):
            continue
        taken.append((i0, i1))
        R, lR = NO._codes(rt[ref][j0:j1])
        O, lO = NO._codes(otoks[i0:i1])
        ops, ri, oi = align(R, lR, O, lO)
        wins = defaultdict(lambda: defaultdict(int))
        run = {"op": -1, "len": 0, "w": 0}

        def flush():
            if run["op"] in (1, 2) and run["len"]:
                key = ("drop" if run["op"] == 1 else "insert") + ("_run" if run["len"] >= 3 else "")
                wins[run["w"]][key] += run["len"]

        for op, a_, b_ in zip(ops, ri, oi):
            w = int(max(a_, 0)) // NO.WIN
            if op in (1, 2):
                if op == run["op"]:
                    run["len"] += 1
                else:
                    flush()
                    run.update(op=int(op), len=1, w=w)
                continue
            flush()
            run.update(op=-1, len=0)
            W_ = wins[w]
            if op == 0:
                rw, ow = rt[ref][j0 + a_], otoks[i0 + b_]
                W_["pair"] += 1
                d = lev(R[a_], lR[a_], O[b_], lO[b_], O[b_], 0) / max(lR[a_], lO[b_], 1)
                if d <= NO.NEAR:
                    W_["near"] += 1
                W_["init_ok" if rw[:1] == ow[:1] else "init_bad"] += 1
                W_["exact"] += int(rw == ow)
            elif op == 3:
                L = lO[b_ - 1] + lO[b_]
                d = lev(R[a_], lR[a_], O[b_ - 1], lO[b_ - 1], O[b_], lO[b_]) / max(lR[a_], L, 1)
                W_["split" if d <= NO.SPLIT_NEAR else "split_bad"] += 1
            else:
                L = lR[a_ - 1] + lR[a_]
                d = lev(O[b_], lO[b_], R[a_ - 1], lR[a_ - 1], R[a_], lR[a_]) / max(lO[b_], L, 1)
                W_["merge" if d <= NO.SPLIT_NEAR else "merge_bad"] += 1
        flush()
        n_true = j1 - j0
        for w, c in sorted(wins.items()):
            nt = min(NO.WIN, n_true - w * NO.WIN)
            if nt > 0:
                yield {"ref": ref, "ref_start": int(j0), "ocr_start": int(i0), "win": int(w), "n_true": int(nt),
                       **{q: int(v) for q, v in c.items()}}


def cmd_measure(args):
    """Reprints of the M8.8 reference texts in every article -> ocr_windows_<tier>_<year>.jsonl."""
    from beale import newspapers_ocr as NO
    rt, index = NO.build_index()
    lev, align = NO._align_kernels()
    for y in years(args.tier):
        out_p = DER / f"ocr_windows_{args.tier}_{y}.jsonl"
        if out_p.exists() or not (DER / f"articles_{y}.jsonl.gz").exists():
            continue
        t0, n_seg, n_art = time.time(), set(), 0
        tmp = Path(str(out_p) + ".part")
        with tmp.open("w") as fo:
            for row in articles(y):
                otoks = NO.norm_tokens(unit_text(row), SPLIT_HYPHENS)
                if len(otoks) < 120:
                    continue
                n_art += 1
                for w in _align_article(NO, rt, index, lev, align, otoks):
                    n_seg.add((row["id"], w["ref"], w["ref_start"]))
                    fo.write(json.dumps({"id": row["id"], "lccn": row["lccn"], "date": row["date"], **w}) + "\n")
        tmp.rename(out_p)
        log(f"measure {y}: {n_art} articles searched, {len(n_seg)} reprint segments, {time.time() - t0:.0f} s")
        if stop_requested():
            return


def _window_good(r, min_near=0.6):
    units = r.get("pair", 0) + r.get("split", 0) + r.get("merge", 0) + r.get("split_bad", 0) + r.get("merge_bad", 0)
    return units >= 10 and (r.get("near", 0) + r.get("split", 0) + r.get("merge", 0)) / units >= min_near


def ocr_windows(tier):
    for y in years(tier):
        p = DER / f"ocr_windows_{tier}_{y}.jsonl"
        if p.exists():
            with p.open() as f:
                for ln in f:
                    yield json.loads(ln)


_RATE_FIELDS = ("split", "merge", "drop", "insert", "drop_run", "insert_run", "pair", "near", "exact", "init_ok",
                "init_bad")


def rates_by(tier, keyfn):
    """newspapers_ocr.rates with a free grouping key (year, title, title-year)."""
    agg = defaultdict(lambda: defaultdict(float))
    for r in ocr_windows(tier):
        A = agg[keyfn(r)]
        A["n_true_all"] += r["n_true"]
        if not _window_good(r):
            continue
        A["n_true"] += r["n_true"]
        for f in _RATE_FIELDS:
            A[f] += r.get(f, 0)
    out = {}
    for k, A in sorted(agg.items()):
        n = A["n_true"]
        if n <= 0:
            out[k] = {"n_true": 0, "n_true_all": int(A["n_true_all"]), "enough": False}
            continue
        single = A["split"] + A["merge"] + A["drop"] + A["insert"]
        runs = A["drop_run"] + A["insert_run"]
        out[k] = {"n_true": int(n), "n_true_all": int(A["n_true_all"]),
                  "split": A["split"] / n, "merge": A["merge"] / n, "drop": A["drop"] / n, "insert": A["insert"] / n,
                  "run_words": runs / n, "r_single": single / n, "r_total": (single + runs) / n,
                  "g": A["init_bad"] / max(1.0, A["init_ok"] + A["init_bad"]),
                  "word_acc": A["exact"] / max(1.0, n), "enough": bool(n >= MIN_MEASURED)}
    return out


def measured_rates(tier):
    """{"lccn/year": rate} with the source: the title-year (>= MIN_MEASURED aligned words), else the
    title pooled over the tier, else the year pooled over titles (shown, but counted as unmeasured)."""
    ty = rates_by(tier, lambda r: f"{r['lccn']}/{r['date'][:4]}")
    ti = rates_by(tier, lambda r: r["lccn"])
    yr = rates_by(tier, lambda r: r["date"][:4])
    out = {}
    for r in load_inventory(tier)["title_years"]:
        k = f"{r['lccn']}/{r['year']}"
        for src, v in (("title-year", ty.get(k)), ("title pooled", ti.get(r["lccn"])),
                       ("year pooled", yr.get(str(r["year"])))):
            if v and v.get("enough"):
                out[k] = {"source": src, **v}
                break
        else:
            out[k] = {"source": "unmeasured"}
    return out, {"title_year": ty, "title": ti, "year": yr}


def cmd_rates(args):
    m, raw = measured_rates(args.tier)
    (DER / f"rates_{args.tier}.json").write_text(json.dumps({"by_title_year": m, **raw}, indent=1))
    for lab in ("year", "title"):
        for k, v in raw[lab].items():
            if v["n_true"]:
                log(f"rate {lab} {k}: n {v['n_true']} r_total {v['r_total']:.4f} g {v['g']:.4f} "
                    f"word_acc {v['word_acc']:.3f}")


# ------------------------------------------------------------------------------------- scan core
class Eligible:
    """Word initials of every article long enough for the shortest target, cached on disk."""

    def __init__(self, tier):
        self.tier = tier
        p, pm = DER / f"eligible_{tier}.npz", DER / f"eligible_{tier}.json"
        if not p.exists() and any((DER / f"eligible_{tier}_{y}.npz").exists() for y in years(tier)):
            self._load_years(tier)
            return
        cmin = min(target_max().values())
        if not (p.exists() and pm.exists()):
            Ws, meta = [], []
            for y in years(tier):
                if not (DER / f"articles_{y}.jsonl.gz").exists():
                    continue
                for row in articles(y):
                    if len(row["article"]) + len(row["headline"]) + len(row["byline"]) < 2 * cmin - 4:
                        continue                            # cannot hold cmin words
                    W = initials(row)
                    if len(W) >= cmin:
                        Ws.append(W.astype(np.int8))
                        meta.append({"id": row["id"], "lccn": row["lccn"], "year": y, "date": row["date"],
                                     "page": row["page"], "n": int(len(W))})
            off = np.zeros(len(Ws) + 1, np.int64)
            np.cumsum([len(w) for w in Ws], out=off[1:])
            np.savez_compressed(p, W=np.concatenate(Ws), off=off)
            pm.write_text(json.dumps(meta))
        d = np.load(p)
        self._W, self.off = d["W"].astype(np.int64), d["off"]
        self.meta = json.loads(pm.read_text())
        self.by_id = {m["id"]: i for i, m in enumerate(self.meta)}

    def _load_years(self, tier):
        Ws, offs, meta, tot = [], [np.zeros(1, np.int64)], [], 0
        for y in years(tier):
            p = DER / f"eligible_{tier}_{y}.npz"
            if not p.exists():
                continue
            d = np.load(p)
            Ws.append(d["W"].astype(np.int8))
            offs.append(d["off"][1:] + tot)
            tot += int(d["off"][-1])
            meta += json.loads((DER / f"eligible_{tier}_{y}.json").read_text())
        self._W, self.off, self.meta = np.concatenate(Ws), np.concatenate(offs), meta
        self.by_id = {m["id"]: i for i, m in enumerate(self.meta)}

    def __len__(self):
        return len(self.meta)

    def W(self, i):
        return self._W[self.off[i]:self.off[i + 1]].astype(np.int64)

    def members(self, groups, cmax):
        """{group: [article index]} for a target with largest number cmax."""
        out = defaultdict(list)
        for i, m in enumerate(self.meta):
            if m["n"] >= cmax:
                out[groups[f"{m['lccn']}/{m['year']}"]].append(i)
        return out


def article_scan(W, cp, cmax):
    """Strided scan of one article. Starts 0 .. len(W) - cmax (cmax = the target's largest number);
    in each window of STRIDE starts the best exact-count start is refined by M8.8's matcher. z_ref is
    standardized by the exact-count sliding score over the article read as a ring."""
    from beale import newspapers as NP
    W = np.asarray(W, np.int64)
    ring = np.concatenate([W, W[:max(cp.maxc, cmax) - 1]])
    sc_ring = NP.slide_scores(ring, cp.c, NP.P4)[:len(W)]
    mu, sd = float(sc_ring.mean()), float(sc_ring.std())
    N = len(W) - cmax + 1
    sc = sc_ring[:N]
    nwin = -(-N // STRIDE)
    pad = np.full(nwin * STRIDE, -1e9)
    pad[:N] = sc
    starts = np.arange(nwin) * STRIDE + pad.reshape(nwin, STRIDE).argmax(1)
    out, profs = NP.ocr_refine_batch(W, cp, starts)
    z_raw, z_c, z_ref, gain = NP.stats_rows(out, cp.nq, mu, sd)
    implied = starts + profs[:, 0]
    key = np.round(z_ref, 6) * 1e7 + implied
    _, first = np.unique(key, return_index=True)
    uniq = np.zeros(len(starts), bool)
    uniq[first] = True
    return {"starts": starts, "out": out, "profs": profs, "z_const": z_c, "z_ref": z_ref, "implied": implied,
            "uniq": uniq, "mu": mu, "sd": sd}


def med_mad(x):
    x = np.asarray(x, float)
    med = float(np.median(x))
    return med, float(np.median(np.abs(x - med))) * 1.4826 + 1e-9


def decode_str(dec):
    return "".join(chr(97 + int(x)) if x >= 0 else "?" for x in dec)


# ------------------------------------------------------------------------------------- null
def cmd_null(args):
    """Per replicate and group: one synthetic target-shaped cipher (the target's number distribution,
    English plaintext, keyed to a book, Beale-style slips; newspapers_scan.synth_cipher) scanned
    over every eligible article of the group. No real cipher is scored."""
    from beale import newspapers as NP
    from beale.newspapers_scan import synth_cipher
    tier = args.tier
    T, inv, E = targets(), load_inventory(tier), Eligible(tier)
    out_p = DER / (f"null_{tier}.jsonl" if not args.shard else f"null_{tier}_{args.shard}.jsonl")
    done = {(r["rep"], r["target"], r["group"]) for r in null_rows(tier)}
    pool = NP.Pool(n_hf=40, hf_shard=-5)
    t0, n_c = time.time(), 0
    with out_p.open("a") as fo:
        for rep in range(args.rep0, args.rep0 + args.reps):
            for ti, t in enumerate(TARGET_NAMES):
                if not inv["K"][t]:
                    continue
                cmax = int(T[t].max())
                mem = E.members(inv["groups"][t], cmax)
                for gi, g in enumerate(sorted(mem)):
                    if (rep, t, g) in done:
                        continue
                    rng = np.random.default_rng([args.seed, rep, ti, gi])
                    cp = NP.OCRCipher(synth_cipher(T[t], pool, rng))
                    z, zc, art, uq = [], [], [], []
                    arts = mem[g]
                    if args.frac < 1.0:
                        k_ = min(len(arts), max(30, int(round(args.frac * len(arts)))))
                        arts = sorted(int(x) for x in rng.choice(np.asarray(arts), k_, replace=False))
                    for i in arts:
                        r = article_scan(E.W(i), cp, cmax)
                        z += [round(float(x), 4) for x in r["z_ref"]]
                        zc += [round(float(x), 4) for x in r["z_const"]]
                        uq += [bool(x) for x in r["uniq"]]
                        art += [i] * len(r["z_ref"])
                    fo.write(json.dumps({"rep": rep, "target": t, "group": g, "frac": args.frac, "z_ref": z,
                                         "z_const": zc, "art": art, "uniq": uq}) + "\n")
                    fo.flush()
                    n_c += len(z)
                    if stop_requested():
                        log("null: STOP requested")
                        return
            log(f"null {tier} rep {rep}: {n_c} candidates so far, {time.time() - t0:.0f} s")


def null_rows(tier):
    """Every finished (replicate, target, group) row of the null, from all shard files, once each."""
    seen = set()
    for p in sorted(DER.glob(f"null_{tier}*.jsonl")):
        with p.open() as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                except ValueError:          # a line cut short by a stop
                    continue
                k = (r["rep"], r["target"], r["group"])
                if k not in seen:
                    seen.add(k)
                    yield r


def hot_articles(tier, t="B3", skip=frozenset()):
    """Articles (indices into Eligible) that respond to any cipher: a null candidate with rz >= HOT_RZ
    (rz over all articles of the group) in at least HOT_REPS replicates. -> {index: [max rz per rep]}"""
    best, need = defaultdict(dict), HOT_REPS
    for r in null_rows(tier):
        if r["target"] != t:
            continue
        if r.get("frac", 1.0) < 1.0:
            need = 2
        keep = np.array([a_ not in skip for a_ in r["art"]], bool)
        z = np.array(r["z_ref"])[keep]
        if len(z) < 20:
            continue
        med, mad = med_mad(z)
        for a_, v in zip(np.array(r["art"])[keep], (z - med) / mad):
            if v > best[int(a_)].get(r["rep"], -9.0):
                best[int(a_)][r["rep"]] = float(v)
    return {int(a_): [round(d[k], 3) for k in sorted(d)] for a_, d in best.items()
            if sum(1 for v in d.values() if v >= HOT_RZ) >= need}


def text_tags(tier):
    """gutenberg_scan.triage's two text-only tags for every eligible article, taken over the whole
    article: cap_density (share of capitalized words) and index_like (share of consecutive capitalized
    words whose initials do not go down the alphabet). Cached in tags_<tier>.npz."""
    p = DER / f"tags_{tier}.npz"
    if p.exists():
        d = np.load(p)
        return d["cap"], d["idx"]
    from beale.m6_keysearch import tokenize
    E = Eligible(tier)
    cap, idx = np.zeros(len(E)), np.zeros(len(E))
    for y in years(tier):
        if not (DER / f"articles_{y}.jsonl.gz").exists():
            continue
        for row in articles(y):
            i = E.by_id.get(row["id"])
            if i is None:
                continue
            toks = tokenize(unit_text(row), SPLIT_HYPHENS)
            caps = [w[0].lower() for w in toks if w[:1].isupper()]
            cap[i] = len(caps) / max(1, len(toks))
            if len(caps) > 20:
                idx[i] = sum(b_ >= a_ for a_, b_ in zip(caps, caps[1:])) / (len(caps) - 1)
    np.savez(p, cap=cap, idx=idx)
    return cap, idx


def list_like(tier):
    """Indices of eligible articles set aside as lists by their text (tiers with a CAP_MAX only)."""
    if tier not in CAP_MAX:
        return set()
    cap, idx = text_tags(tier)
    m = (cap > 0.6) | (idx > 0.8) | ((cap > 0.35) & (idx > 0.55)) | (cap > CAP_MAX[tier])
    return {int(i) for i in np.nonzero(m)[0]}


_ASIDE = {}


def aside(tier, t="B3"):
    """Every article outside the family: list-like by its text, or cipher-indifferent in the null
    (the null rule is applied after the list-like articles are removed)."""
    if (tier, t) not in _ASIDE:
        ll = list_like(tier)
        _ASIDE[(tier, t)] = (ll | set(hot_articles(tier, t, skip=ll)), ll)
    return _ASIDE[(tier, t)][0]


def _cool(r, hot):
    """z_ref and uniq of one null row without the cipher-indifferent articles."""
    keep = np.array([a_ not in hot for a_ in r["art"]], bool)
    return np.array(r["z_ref"])[keep], np.array(r["uniq"], bool)[keep]


def null_group_stats(tier, t="B3"):
    """{group: (median, MAD, sd of the median over replicates)} of null z_ref: the mean over the
    replicates' ciphers of the group's median and MAD. Standardizes the controls' key candidates."""
    acc = defaultdict(list)
    hot = aside(tier, t)
    for r in null_rows(tier):
        if r["target"] == t and len(_cool(r, hot)[0]) >= 20:
            acc[r["group"]].append(med_mad(_cool(r, hot)[0]))
    return {g: (float(np.mean([a for a, _ in v])), float(np.mean([b for _, b in v])),
                float(np.std([a for a, _ in v]))) for g, v in acc.items()}


def null_fit(tier):
    """rz of every null candidate (z_ref standardized within its replicate and group), the GPD
    threshold above q99 at its bootstrap upper 95% for alpha / K, K = all windows of all targets."""
    from beale.newspapers_scan import gpd_threshold
    inv = load_inventory(tier)
    E = Eligible(tier)
    ll = list_like(tier)
    hot_null = {t: hot_articles(tier, t, skip=ll) for t in TARGET_NAMES if inv["K"][t]}
    hot = {t: aside(tier, t) for t in TARGET_NAMES if inv["K"][t]}
    cmax = target_max()
    K_hot = int(sum(n_windows(E.meta[a_]["n"], cmax[t]) for t, h in hot.items() for a_ in h))
    K = int(sum(inv["K"].values())) - K_hot
    rz, zr, n_rows, spread = defaultdict(list), defaultdict(list), 0, defaultdict(list)
    rep_max = defaultdict(lambda: defaultdict(lambda: -9.0))
    reps, frac = set(), 1.0
    for r in null_rows(tier):
        frac = min(frac, r.get("frac", 1.0))
        z, u = _cool(r, hot[r["target"]])
        if len(z) < 20:
            continue
        med, mad = med_mad(z)
        rz[r["target"]].append(((z - med) / mad)[u])
        zr[r["target"]].append(z[u])
        spread[(r["target"], r["group"])].append((med, mad, len(z)))
        rep_max[r["target"]][r["rep"]] = max(rep_max[r["target"]][r["rep"]], float(((z - med) / mad).max()))
        reps.add(r["rep"])
        n_rows += 1
    out = {"K_all_targets": K, "K": inv["K"], "K_set_aside": K_hot, "alpha": ALPHA, "reps": len(reps), "frac": frac,
           "hot_rule": {"rz": HOT_RZ, "replicates": HOT_REPS},
           "hot_articles": {t: [{"id": E.meta[a_]["id"], "n": E.meta[a_]["n"], "null_rz_max_per_replicate": v}
                                for a_, v in sorted(h.items())] for t, h in hot_null.items()},
           "list_like": {"rule": None if tier not in CAP_MAX else
                         f"cap_density > 0.6, index_like > 0.8, both > 0.35 and > 0.55, or cap_density > {CAP_MAX[tier]}",
                         "n_articles": len(ll), "ids": sorted(E.meta[a_]["id"] for a_ in ll)},
           "targets": {}}
    for t in rz:
        g, z = np.concatenate(rz[t]), np.concatenate(zr[t])
        fit = gpd_threshold(g, K)
        u_, xi, sig = fit["u"], fit["xi"], fit["sigma"]
        pu = float((g > u_).mean())
        check = {str(x): {"observed": int((g >= x).sum()),
                          "gpd_expected": float(len(g) * pu * max(0.0, 1 + xi * (x - u_) / sig) ** (-1 / xi))}
                 for x in (3.5, 4.0, 4.5, 5.0, 5.5, 6.0)}
        # The frozen threshold is the largest of three: the GPD's bootstrap upper 95% (M8.8's rule),
        # the largest null rz, and the 99th percentile of a Gumbel law fitted (by moments) to the
        # replicates' maxima. Each replicate is one whole scan, so the last one estimates the
        # family-wise level directly; it guards against a far tail heavier than the GPD's.
        m = np.array([rep_max[t][k] for k in sorted(rep_max[t])])
        beta = float(m.std(ddof=1) * np.sqrt(6) / np.pi) if len(m) > 2 else 0.0
        if frac >= 1.0:
            fit["T_gumbel_maxima"] = float(m.mean() - 0.5772 * beta - beta * np.log(-np.log(1 - ALPHA)))
            fit["T_frozen"] = float(max(fit["T_up95"], fit["max"], fit["T_gumbel_maxima"]))
        else:
            # A replicate covers a fraction of the family, so its maximum is not a whole scan's. With
            # >= 5 replicates the Gumbel location is moved by beta * ln(1 / frac); an exponential tail
            # above q99.9 (heavier than the fitted GPD) is the second guard.
            u9 = float(np.quantile(g, 0.999))
            y9 = g[g > u9] - u9
            fit["T_exp_q999"] = float(u9 + y9.mean() * np.log(float((g > u9).mean()) * K / ALPHA))
            guards = [fit["T_up95"], fit["max"], fit["T_exp_q999"]]
            if len(m) >= 5:
                fit["T_gumbel_maxima"] = float(m.mean() - 0.5772 * beta + beta * np.log(1 / frac)
                                               - beta * np.log(-np.log(1 - ALPHA)))
                guards.append(fit["T_gumbel_maxima"])
            fit["T_frozen"] = float(max(guards))
        out["targets"][t] = {
            "n_candidates": int(len(g)), "rz": fit, "z_ref": gpd_threshold(z, K), "tail_check": check,
            "max_rz_per_replicate": [round(rep_max[t][k], 3) for k in sorted(rep_max[t])],
            "rz_quantiles": {str(q): float(np.quantile(g, q)) for q in (0.5, 0.9, 0.99, 0.999, 0.9999)},
            "z_ref_mean_sd": [float(z.mean()), float(z.std())],
            "groups": {gname: {"n_per_rep": int(v[0][2]), "median_z_ref_mean": float(np.mean([a for a, _, _ in v])),
                               "median_z_ref_sd_over_reps": float(np.std([a for a, _, _ in v])),
                               "mad_mean": float(np.mean([b for _, b, _ in v]))}
                       for (tt, gname), v in sorted(spread.items()) if tt == t}}
    (DER / f"null_{tier}.json").write_text(json.dumps(out, indent=1))
    return out


def cmd_null_fit(args):
    out = null_fit(args.tier)
    for t, v in out["targets"].items():
        log(f"null fit {args.tier} {t}: n {v['n_candidates']} K {out['K_all_targets']} rz {json.dumps(v['rz'])}")


# ------------------------------------------------------------------------------------- controls
def key_stat(W, cp, cmax, pl):
    """Scan the article; the best candidate whose decode is >= KEY_ACC plaintext (the key)."""
    from beale import newspapers as NP
    r = article_scan(W, cp, cmax)
    acc = np.array([(NP.decode_profile(W, cp, int(s_), pr) == pl).mean() for s_, pr in zip(r["starts"], r["profs"])])
    k = acc >= KEY_ACC
    return {"z_key": float(r["z_ref"][k].max()) if k.any() else None,
            "acc_after": float(acc[k].max()) if k.any() else float(acc.max()),
            "top_is_key": bool(k[int(np.argmax(r["z_ref"]))]), "n_cand": int(len(acc))}


def cmd_natural(args):
    """Natural controls: a target-shaped cipher numbered on the clean text of a reprint (Beale-style
    slips), scanned against the article that printed it, so the key carries the release's own OCR
    noise. One control per article whose aligned reprint covers the whole key."""
    from beale import newspapers as NP
    from beale import newspapers_ocr as NO
    from beale.drift_refine import DOI_SLIP_RATE, encode, number_weights, slipped_numbering
    tier, t = args.tier, "B3"
    T, inv, E = targets(), load_inventory(tier), Eligible(tier)
    c, nmax = T[t], int(T[t].max())
    wts = number_weights(c, nmax)
    segs = defaultdict(lambda: {"good": 0, "n": 0})
    for r in ocr_windows(tier):
        key = (r["id"], r["ref"], r["ref_start"], r["ocr_start"])
        segs[key]["n"] += r["n_true"]
        segs[key]["good"] += r["n_true"] if _window_good(r) else 0
    out_of_family = aside(tier, t)
    cand = sorted(k for k, v in segs.items() if v["n"] >= nmax + 50 and v["good"] >= 0.9 * v["n"] and k[0] in E.by_id
                  and E.by_id[k[0]] not in out_of_family)
    rng = np.random.default_rng([args.seed, 200])
    rng.shuffle(cand)
    cand = cand[:args.n_natural]
    want = {k[0] for k in cand}
    rows = {}
    for y in years(tier):
        if (DER / f"articles_{y}.jsonl.gz").exists() and any(E.meta[E.by_id[i]]["year"] == y for i in want):
            for row in articles(y):
                if row["id"] in want:
                    rows[row["id"]] = row
    rt = {f.stem: NO.norm_tokens(f.read_text(errors="ignore")) for f in NO.REF_DIR.glob("*.txt")}
    lev, align = NO._align_kernels()
    pool = NP.Pool(n_hf=0)
    out_p = DER / f"controls_natural_{tier}.json"
    res = json.loads(out_p.read_text()) if out_p.exists() else []
    done = {(r["id"], r["ref"], r["ref_start"]) for r in res}
    for aid, ref, j0, i0 in cand:
        if (aid, ref, j0) in done:
            continue
        i = E.by_id[aid]
        W = E.W(i)
        otoks = NO.norm_tokens(unit_text(rows[aid]), SPLIT_HYPHENS)
        Rc, lR = NO._codes(rt[ref][j0:j0 + 200])
        Oc, lO = NO._codes(otoks[i0:i0 + 220])
        ops, ri, oi = align(Rc, lR, Oc, lO)
        s_true = i0 + int(oi[0]) if ops[0] == 0 else i0
        seg_n = segs[(aid, ref, j0, i0)]["n"]
        kinit = np.array([ord(w[0]) - 97 for w in rt[ref][j0:j0 + seg_n]], np.int64)
        P = pool.letters(int(rng.integers(len(pool))))
        b = int(rng.integers(0, len(P) - len(c)))
        pl = P[b:b + len(c)]
        for _ in range(20):
            nums, words, _ev = slipped_numbering(nmax, DOI_SLIP_RATE, rng)
            if words.max() < len(kinit):
                break
        else:
            continue
        cs = encode(pl, kinit, nums, words, wts, rng)
        cp = NP.OCRCipher(cs)
        ks = key_stat(W, cp, nmax, pl)
        g = inv["groups"][t][f"{E.meta[i]['lccn']}/{E.meta[i]['year']}"]
        res.append({"id": aid, "lccn": E.meta[i]["lccn"], "year": E.meta[i]["year"], "ref": ref, "ref_start": int(j0),
                    "s_true": int(s_true), "seg_words": int(seg_n), "group": g,
                    "acc_exact_true": float((W[np.clip(s_true + cs - 1, 0, len(W) - 1)] == pl).mean()), **ks})
        out_p.write_text(json.dumps(res, indent=1))
        log("natural", json.dumps(res[-1]))
        if stop_requested():
            return
    log(f"natural {tier}: {len(res)} controls from {len(cand)} candidate reprints")


def cmd_controls(args):
    """Synthetic controls per title-year: a clean book slice as long as a real eligible article of
    that title-year, numbered Beale's way from a random start word and encoded target-shaped, then
    re-noised at the title-year's measured rates and event mix and scanned as an article. The key
    candidate's z_ref is stored; its rz uses the null's median and MAD for the title-year's group
    (power_tables). The power is conditional on the article holding the whole key."""
    from beale import newspapers as NP
    from beale.drift_refine import DOI_SLIP_RATE, encode, number_weights, slipped_numbering
    from beale.newspapers_scan import _mix
    tier, t = args.tier, "B3"
    T, inv, E = targets(), load_inventory(tier), Eligible(tier)
    c, nmax = T[t], int(T[t].max())
    wts = number_weights(c, nmax)
    rates, _raw = measured_rates(tier)
    by_ty = defaultdict(list)
    for i, m in enumerate(E.meta):
        if m["n"] >= nmax:
            by_ty[f"{m['lccn']}/{m['year']}"].append(i)
    part, nparts = (int(x) for x in args.part.split("/"))
    pool = NP.Pool(n_hf=40, hf_shard=-6)
    out_p = DER / f"controls_synthetic_{tier}_part{part}of{nparts}.json"
    res = json.loads(out_p.read_text()) if out_p.exists() else {}
    for si, ty in enumerate(sorted(by_ty)):
        m = rates.get(ty, {"source": "unmeasured"})
        if si % nparts != part - 1 or ty in res or m["source"] == "unmeasured":
            continue
        mix, r_tot = _mix(m)
        rng = np.random.default_rng([args.seed, 100, si])
        g = inv["groups"][t][ty]
        t0, trials, no_fit = time.time(), [], 0
        while len(trials) < args.n_trials and no_fit < 200:
            n = E.meta[int(rng.choice(by_ty[ty]))]["n"]
            nums, words, _ev = slipped_numbering(nmax, DOI_SLIP_RATE, rng)
            if int(words.max()) + 1 > n:
                no_fit += 1
                continue
            while True:
                ih, ip = (int(x) for x in rng.choice(len(pool), 2, replace=False))
                A = pool.arrays(ih)
                if len(A[0]) > n + 1000:
                    break
            a0 = int(rng.integers(0, len(A[0]) - n - 10))
            key = NP.sub(A, a0, a0 + n)
            P = pool.letters(ip)
            b = int(rng.integers(0, len(P) - len(c)))
            pl = P[b:b + len(c)]
            p0 = int(rng.integers(0, n - int(words.max())))
            cs = encode(pl, key[0][p0:], nums, words, wts, rng)
            Wk, _pos = NP.ocr_noise(key, r_tot, garble=m["g"], seed=int(rng.integers(2 ** 31)), mix=mix)
            cp = NP.OCRCipher(cs)
            if len(Wk) < nmax:
                trials.append({"z_key": None, "acc_after": 0.0})
                continue
            ks = key_stat(Wk, cp, nmax, pl)
            trials.append({"z_key": ks["z_key"], "acc_after": ks["acc_after"]})
        res[ty] = {"source": m["source"], "r_total": r_tot, "g": m["g"], "mix": mix, "group": g,
                   "eligible_articles": len(by_ty[ty]), "n": len(trials), "no_fit_draws": no_fit,
                   "z_key": [x["z_key"] for x in trials], "acc_after": [x["acc_after"] for x in trials],
                   "secs": round(time.time() - t0)}
        out_p.write_text(json.dumps(res, indent=1, default=float))
        rk = [x for x in res[ty]["z_key"] if x is not None]
        log(f"controls {ty} ({m['source']}, r {r_tot:.4f}, g {m['g']:.3f}): n {len(trials)}, key recovered "
            f"{len(rk)}, median z_ref {np.median(rk) if rk else float('nan'):.2f}, {res[ty]['secs']} s")
        if stop_requested():
            return
    log(f"controls {tier} part {part}/{nparts} done")


def load_controls(tier):
    out = {}
    for p in sorted(DER.glob(f"controls_synthetic_{tier}_part*.json")):
        out.update(json.loads(p.read_text()))
    return out


def wilson(k, n, z=1.96):
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return [max(0.0, c - h), min(1.0, c + h)]


def status(power, r, source):
    """Acceptance rule C plus M8.8's rule: closed needs power >= 0.80 and a measured r_total <= 1.25%
    from the title's own reprints; a rate borrowed from other titles of the year counts as unmeasured."""
    if power is None or r is None or source not in ("title-year", "title pooled"):
        return "too weak to decide (unmeasured)"
    if power >= 0.80 and r <= CLOSED_MAX_R:
        return "closed"
    if power >= 0.50:
        return "evidence against"
    return "too weak to decide"


def power_tables(tier, T_rz):
    """Power of the synthetic controls at threshold T_rz: per title-year, per year (weighted by
    eligible articles) and overall; the natural controls."""
    ctl = load_controls(tier)
    inv = load_inventory(tier)
    gs = null_group_stats(tier)

    def rz_of(z, g):
        return None if z is None else (z - gs[g][0]) / (gs[g][1] * REAL_SCALE[tier])

    ty_out, by_year = {}, defaultdict(lambda: [0.0, 0, 0, 0])
    for ty, v in sorted(ctl.items()):
        rzk = [rz_of(z, v["group"]) for z in v["z_key"]]
        k = sum(1 for x in rzk if x is not None and x >= T_rz)
        n = v["n"]
        pw = k / n if n else None
        ty_out[ty] = {"source": v["source"], "r_total": v["r_total"], "g": v["g"], "group": v["group"],
                      "eligible_articles": v["eligible_articles"], "n": n, "found": k, "power": pw,
                      "key_recovered": sum(1 for x in rzk if x is not None),
                      "rz_key_median": float(np.median([x if x is not None else -9.0 for x in rzk])) if n else None,
                      "wilson95": wilson(k, n), "status": status(pw, v["r_total"], v["source"])}
        if n:
            Y = by_year[ty.split("/")[1]]
            Y[0] += pw * v["eligible_articles"]
            Y[1] += v["eligible_articles"]
            Y[2] += k
            Y[3] += n
    years_out = {y: {"power_article_weighted": a / b if b else None, "eligible_articles_with_controls": b,
                     "found": k, "n": n, "wilson95_unweighted": wilson(k, n)}
                 for y, (a, b, k, n) in sorted(by_year.items())}
    tot_a = sum(v[0] for v in by_year.values())
    tot_b = sum(v[1] for v in by_year.values())
    nat_p = DER / f"controls_natural_{tier}.json"
    nat = json.loads(nat_p.read_text()) if nat_p.exists() else []
    nf_p = DER / f"null_{tier}.json"
    if nf_p.exists():       # a control on an article that was set aside is outside the family
        nf_ = json.loads(nf_p.read_text())
        out_ids = set(nf_.get("list_like", {}).get("ids", [])) | {h["id"] for h in nf_["hot_articles"].get("B3", [])}
        nat = [r for r in nat if r["id"] not in out_ids]
    for r in nat:
        r["rz_key"] = rz_of(r["z_key"], r["group"])
    nk = sum(1 for r in nat if r["rz_key"] is not None and r["rz_key"] >= T_rz)
    elig = {f"{r['lccn']}/{r['year']}": r.get("eligible_B3", 0) for r in inv["title_years"]}
    return {"threshold_rz": T_rz, "title_years": ty_out, "years": years_out,
            "overall_power_article_weighted": tot_a / tot_b if tot_b else None,
            "eligible_articles_without_controls": int(sum(v for k, v in elig.items() if k not in ty_out)),
            "null_group_stats": {g: {"median": a, "mad": b, "sd_of_median_over_replicates": c}
                                 for g, (a, b, c) in sorted(gs.items())},
            "natural": {"n": len(nat), "found": nk, "wilson95": wilson(nk, len(nat)),
                        "key_recovered": sum(1 for r in nat if r["rz_key"] is not None),
                        "acc_exact_true_mean": float(np.mean([r["acc_exact_true"] for r in nat])) if nat else None,
                        "rows": [{k: r[k] for k in ("id", "ref", "group", "acc_exact_true", "acc_after", "rz_key")}
                                 for r in nat],
                        "acc_after_mean_found": float(np.mean([r["acc_after"] for r in nat if r["rz_key"] is not None
                                                               and r["rz_key"] >= T_rz])) if nk else None}}


# ------------------------------------------------------------------------------------- freeze, scan
def _sha256(p):
    import hashlib
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def cmd_freeze(args):
    """Write frozen_<tier>.json: the threshold, the null, the control power, the rates, the design.
    It must be committed before `scan` scores a real cipher."""
    tier = args.tier
    p = DER / f"frozen_{tier}.json"
    if p.exists():
        log(f"freeze {tier}: {p.name} already exists; not rewritten")
        return
    nf = null_fit(tier)
    inv = load_inventory(tier)
    T_rz = nf["targets"]["B3"]["rz"]["T_frozen"]
    pw = power_tables(tier, T_rz)
    rates, raw = measured_rates(tier)
    frozen = {
        "workstream": "M8.34", "ledger": "H250", "tier": tier, "years": inv["years"],
        "frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %z"),
        "design": {"unit": "article (headline, byline, body; line-end hyphens joined)",
                   "word_count": "m6 v3 tokens, hyphenated words split", "stride": STRIDE, "g_min": G_MIN,
                   "matcher": "newspapers.ocr_refine_batch, DEFAULTS unchanged",
                   "statistic": "rz = (z_ref - group median) / group MAD; z_ref standardized on the article ring",
                   "alpha_family_wise": ALPHA, "family": "all windows of all targets", "K": inv["K"],
                   "K_family": nf["K_all_targets"], "K_set_aside": nf["K_set_aside"],
                   "hot_rule": nf["hot_rule"], "hot_articles": nf["hot_articles"], "list_like": nf["list_like"],
                   "threshold_rule": "max(GPD above q99 at its bootstrap upper 95%, largest null rz, 99th "
                                     "percentile of a Gumbel law fitted to the replicates' maxima)",
                   "targets_scanned": [t for t in TARGET_NAMES if inv["K"][t] > 0],
                   "targets_with_empty_family": [t for t in TARGET_NAMES if inv["K"][t] == 0],
                   "null_fraction_per_replicate": nf["frac"], "controls_real_scale_factor": REAL_SCALE[tier],
                   "key_acc": KEY_ACC, "closed_max_r": CLOSED_MAX_R,
                   "min_measured_words": MIN_MEASURED, "seed": args.seed},
        "threshold": {"B3": {"statistic": "rz", "value": T_rz, **nf["targets"]["B3"]["rz"]}},
        "null": {"reps": nf["reps"], "n_candidates": nf["targets"]["B3"]["n_candidates"],
                 "rz_quantiles": nf["targets"]["B3"]["rz_quantiles"],
                 "tail_check": nf["targets"]["B3"]["tail_check"],
                 "max_rz_per_replicate": nf["targets"]["B3"]["max_rz_per_replicate"]},
        "power": pw,
        "rates": {"year": raw["year"], "title": raw["title"]},
        "module_sha256": _sha256(__file__),
    }
    p.write_text(json.dumps(frozen, indent=1, default=float))
    log(f"freeze {tier}: rz >= {T_rz:.3f} over K = {nf['K_all_targets']}; overall power "
        f"{pw['overall_power_article_weighted']}; natural {pw['natural']['found']}/{pw['natural']['n']}")


def _frozen_committed(tier):
    import subprocess
    rel = f"data/derived/american_stories/frozen_{tier}.json"
    if not (ROOT / rel).exists():
        return None
    r = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%H %cI", "--", rel], capture_output=True,
                       text=True)
    d = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", rel], capture_output=True, text=True)
    return r.stdout.strip() if r.stdout.strip() and not d.stdout.strip() else None


def cmd_scan(args):
    """The real ciphers over every eligible article. Refuses to run unless frozen_<tier>.json is
    committed and unchanged."""
    from beale import newspapers as NP
    tier = args.tier
    commit = _frozen_committed(tier)
    if not commit:
        log(f"scan {tier}: frozen_{tier}.json is missing, uncommitted or modified; nothing scored")
        sys.exit(2)
    frozen = json.loads((DER / f"frozen_{tier}.json").read_text())
    T, inv, E = targets(), load_inventory(tier), Eligible(tier)
    log(f"scan {tier}: frozen commit {commit}")
    for t in frozen["design"]["targets_scanned"]:
        cmax = int(T[t].max())
        cp = NP.OCRCipher(T[t])
        part, nparts = (int(x) for x in args.part.split("/"))
        out_p = DER / (f"scan_{tier}_{t}.jsonl" if nparts == 1 else f"scan_{tier}_{t}_part{part}of{nparts}.jsonl")
        done = set()
        if out_p.exists():
            for ln in out_p.open():
                try:
                    done.add(json.loads(ln)["id"])
                except ValueError:
                    pass
        t0 = time.time()
        with out_p.open("a") as fo:
            for i, m in enumerate(E.meta):
                if m["n"] < cmax or m["id"] in done or i % nparts != part - 1:
                    continue
                W = E.W(i)
                r = article_scan(W, cp, cmax)
                cands = []
                for j in range(len(r["z_ref"])):
                    c_ = {"z_ref": round(float(r["z_ref"][j]), 4), "z_const": round(float(r["z_const"][j]), 4),
                          "window_start": int(r["starts"][j]) + 1, "start": int(r["implied"][j]) + 1,
                          "cost": float(r["out"][j, 1]), "uniq": bool(r["uniq"][j])}
                    if c_["z_ref"] >= DECODE_Z[tier]:
                        c_["decode"] = decode_str(NP.decode_profile(W, cp, int(r["starts"][j]), r["profs"][j]))
                        c_["profile"] = [int(x) for x in r["profs"][j]]
                    cands.append(c_)
                fo.write(json.dumps({"id": m["id"], "lccn": m["lccn"], "year": m["year"], "date": m["date"],
                                     "page": m["page"], "n": m["n"], "cands": cands}) + "\n")
                if i % 500 < nparts and i % nparts == part - 1:
                    fo.flush()
                    if i % 20000 < 500:
                        log(f"scan {tier} {t} part {part}/{nparts}: article {i}/{len(E)}, {time.time() - t0:.0f} s")
                    if stop_requested():
                        log("scan: STOP requested")
                        return
        log(f"scan {tier} {t} done, {time.time() - t0:.0f} s")


def scan_table(tier, t="B3"):
    """Every real candidate with its rz (z_ref standardized within its group over all candidates)."""
    inv = load_inventory(tier)
    rows, seen = [], set()
    for p_ in sorted(DER.glob(f"scan_{tier}_{t}*.jsonl")):
        for ln in p_.open():
            try:
                a = json.loads(ln)
            except ValueError:
                continue
            if a["id"] in seen:
                continue
            seen.add(a["id"])
            g = inv["groups"][t][f"{a['lccn']}/{a['year']}"]
            for c_ in a["cands"]:
                c_.pop("profile", None)
                rows.append({"id": a["id"], "lccn": a["lccn"], "year": a["year"], "date": a["date"],
                             "page": a["page"], "n": a["n"], "group": g, **c_})
    frozen = json.loads((DER / f"frozen_{tier}.json").read_text())
    hot = {h["id"] for h in frozen["design"]["hot_articles"].get(t, [])}
    hot |= set(frozen["design"].get("list_like", {}).get("ids", []))
    by_g = defaultdict(list)
    for r in rows:
        r["hot"] = r["id"] in hot
        if not r["hot"]:
            by_g[r["group"]].append(r["z_ref"])
    stats = {g: med_mad(z) for g, z in by_g.items()}
    for r in rows:
        med, mad = stats[r["group"]]
        r["rz"] = (r["z_ref"] - med) / mad
    return rows, {g: {"median": a, "mad": b, "n": len(by_g[g])} for g, (a, b) in stats.items()}


def held_out_halves(W, c, start0, n_perm=2000, seed=0):
    """Acceptance rule A2 for one candidate (start0 = its 0-based window start). For each direction:
    fit the offset profile on one half of the cipher only (same matcher, same start), extend it to
    the other half's numbers as a step function of the key position, decode that half with nothing
    refitted, and standardize its mean quadgram score against the same letters in shuffled order."""
    from beale import newspapers as NP
    from beale.drift_refine import FLOOR
    W = np.asarray(W, np.int64)
    c = np.asarray(c, np.int64)
    h = len(c) // 2
    rng = np.random.default_rng(seed)

    def qscore(L):
        tot = 0.0
        for j in range(len(L) - 3):
            a, b, cc, d = L[j:j + 4]
            tot += FLOOR if min(a, b, cc, d) < 0 else NP.P4[((a * 26 + b) * 26 + cc) * 26 + d]
        return tot / (len(L) - 3)

    out = {}
    for name, fit, test in (("fit_first_test_second", c[:h], c[h:]), ("fit_second_test_first", c[h:], c[:h])):
        cp = NP.OCRCipher(fit)
        _o, profs = NP.ocr_refine_batch(W, cp, np.array([start0], np.int64))
        j = np.clip(np.searchsorted(cp.unum, test, side="right") - 1, 0, len(cp.unum) - 1)
        idx = start0 + test - 1 + profs[0][j]
        ok = (idx >= 0) & (idx < len(W))
        L = np.full(len(test), -1, np.int64)
        L[ok] = W[idx[ok]]
        sc = qscore(L)
        perm = np.array([qscore(rng.permutation(L)) for _ in range(n_perm)])
        out[name] = {"z": float((sc - perm.mean()) / (perm.std() + 1e-12)), "score": float(sc),
                     "decode": decode_str(L), "pass": bool((sc - perm.mean()) / (perm.std() + 1e-12) >= 3.0)}
    out["pass_both"] = bool(out["fit_first_test_second"]["pass"] and out["fit_second_test_first"]["pass"])
    return out


def cmd_a2(args):
    """Held-out halves for every candidate at or above the frozen threshold -> a2_<tier>.json."""
    tier = args.tier
    frozen = json.loads((DER / f"frozen_{tier}.json").read_text())
    T_rz = frozen["threshold"]["B3"]["value"]
    rows, _g = scan_table(tier)
    hits = [r for r in rows if r["rz"] >= T_rz and not r["hot"]]
    E, c = Eligible(tier), targets()["B3"]
    res = []
    for r in hits:
        a2 = held_out_halves(E.W(E.by_id[r["id"]]), c, r["window_start"] - 1)
        res.append({k: r[k] for k in ("id", "lccn", "date", "page", "rz", "z_ref", "start")} | {"a2": a2})
        log(f"a2 {r['id']} rz {r['rz']:.2f}: z {a2['fit_first_test_second']['z']:.2f} / "
            f"{a2['fit_second_test_first']['z']:.2f}, pass both: {a2['pass_both']}")
    (DER / f"a2_{tier}.json").write_text(json.dumps(res, indent=1))
    log(f"a2 {tier}: {len(hits)} candidates at rz >= {T_rz:.3f}")


def cmd_recheck(args):
    """Every candidate at or above the frozen threshold is re-scanned with 10 fresh synthetic ciphers;
    an article that answers at least HOT_REPS of them at rz >= HOT_RZ (rz on the null's group median
    and MAD) is cipher-indifferent and cannot count as a hit. -> recheck_<tier>.json"""
    from beale import newspapers as NP
    from beale.newspapers_scan import synth_cipher
    tier = args.tier
    frozen = json.loads((DER / f"frozen_{tier}.json").read_text())
    T_rz = frozen["threshold"]["B3"]["value"]
    rows, _g = scan_table(tier)
    ids = sorted({r["id"] for r in rows if r["rz"] >= T_rz and not r["hot"]})
    res = {}
    if ids:
        E, T = Eligible(tier), targets()
        gs = null_group_stats(tier)
        inv = load_inventory(tier)
        pool = NP.Pool(n_hf=40, hf_shard=-5)
        for k, aid in enumerate(ids):
            i = E.by_id[aid]
            g = inv["groups"]["B3"][f"{E.meta[i]['lccn']}/{E.meta[i]['year']}"]
            mx = []
            for j in range(10):
                rng = np.random.default_rng([args.seed, 777, k, j])
                cp = NP.OCRCipher(synth_cipher(T["B3"], pool, rng))
                z = article_scan(E.W(i), cp, int(T["B3"].max()))["z_ref"]
                mx.append(round(float((z.max() - gs[g][0]) / gs[g][1]), 3))
            res[aid] = {"null_rz_max_per_cipher": mx,
                        "cipher_indifferent": bool(sum(1 for v in mx if v >= HOT_RZ) >= HOT_REPS)}
            log(f"recheck {aid}: {mx} -> cipher-indifferent {res[aid]['cipher_indifferent']}")
    (DER / f"recheck_{tier}.json").write_text(json.dumps(res, indent=1))
    log(f"recheck {tier}: {len(ids)} articles with a candidate at rz >= {T_rz:.3f}")


def cmd_summary(args):
    """Bands and the scan result -> results/american_stories.json (tier section)."""
    tier = args.tier
    inv = load_inventory(tier)
    frozen = json.loads((DER / f"frozen_{tier}.json").read_text())
    T_rz = frozen["threshold"]["B3"]["value"]
    rows, gstats = scan_table(tier)
    rows.sort(key=lambda r: -r["rz"])
    set_aside = [r for r in rows if r["hot"]]
    rows = [r for r in rows if not r["hot"]]
    rk_p = DER / f"recheck_{tier}.json"
    recheck = json.loads(rk_p.read_text()) if rk_p.exists() else {}
    over = [r for r in rows if r["rz"] >= T_rz]
    hits = [r for r in over if not recheck.get(r["id"], {}).get("cipher_indifferent")]
    titles = {r["lccn"]: r["title"] for r in inv["title_years"]}
    scanned = defaultdict(lambda: {"articles": set(), "windows": 0, "rz_max": -9.0})
    for r in rows:
        S_ = scanned[f"{r['lccn']}/{r['year']}"]
        S_["articles"].add(r["id"])
        S_["windows"] += 1
        S_["rz_max"] = max(S_["rz_max"], r["rz"])
    ty = {}
    for r in inv["title_years"]:
        k = f"{r['lccn']}/{r['year']}"
        if not r.get("eligible_B3"):
            continue
        p = frozen["power"]["title_years"].get(k, {})
        S_ = scanned.get(k, {"articles": set(), "windows": 0, "rz_max": None})
        # titles stay in inventory_<tier>.json: real names in them trip the spelling audit
        ty[k] = {"state": r["state"], "virginia_m88": r["virginia_m88"],
                 "eligible_articles": r["eligible_B3"], "eligible_words": r["eligible_words_B3"],
                 "windows": r["windows_B3"], "scanned_articles": len(S_["articles"]),
                 "scanned_windows": S_["windows"], "rz_max": S_["rz_max"], "rate_source": p.get("source", "unmeasured"),
                 "r_total": p.get("r_total"), "g": p.get("g"), "power": p.get("power"), "control_n": p.get("n"),
                 "status": p.get("status", "too weak to decide (unmeasured)")}
    bands = defaultdict(lambda: {"title_years": 0, "articles": 0, "windows": 0})
    for v in ty.values():
        B = bands[v["status"]]
        B["title_years"] += 1
        B["articles"] += v["eligible_articles"]
        B["windows"] += v["windows"]
    top = [{k: r[k] for k in ("id", "lccn", "year", "date", "page", "n", "group", "rz", "z_ref", "z_const", "start",
                              "cost") if k in r} | {"title": titles.get(r["lccn"]), "decode": r.get("decode")}
           for r in rows[:20]]
    out = json.loads(RES_JSON.read_text()) if RES_JSON.exists() else {}
    out[f"tier_{tier}"] = {
        "years": inv["years"], "threshold_rz": T_rz, "K": inv["K"], "n_candidates_scanned": len(rows),
        "n_hits": len(hits), "hits": hits[:50], "top20": top, "rz_max": rows[0]["rz"] if rows else None,
        "n_at_threshold_before_recheck": len(over), "recheck": recheck,
        "set_aside_articles": [{k: r.get(k) for k in ("id", "date", "page", "n", "rz", "z_ref", "start", "decode")}
                               for r in sorted(set_aside, key=lambda r: -r["rz"])[:50]],
        "n_set_aside_candidates": len(set_aside),
        "group_stats": gstats, "bands_B3": dict(bands), "title_years": ty,
        "bands_other_targets": {t: "too weak to decide (not scanned: no article holds the target's largest "
                                   "number; declared before the scan)"
                                for t in frozen["design"]["targets_with_empty_family"]},
        "a2": json.loads((DER / f"a2_{tier}.json").read_text()) if (DER / f"a2_{tier}.json").exists() else [],
        "inventory": {k: inv[k] for k in ("target_max", "stride", "g_min", "scans", "box_words_by_class",
                                           "length_hist_50") if k in inv},
        "frozen": frozen, "frozen_commit": _frozen_committed(tier)}
    RES_JSON.write_text(json.dumps(out, indent=1, default=float))
    log(f"summary {tier}: {len(rows)} candidates, {len(hits)} at rz >= {T_rz:.3f}, max rz "
        f"{rows[0]['rz']:.3f}; bands {json.dumps(dict(bands))}")


def cmd_sensitivity(args):
    """Post hoc (after the scan): the controls' power when their key candidates are standardized by
    the real cipher's own group median and MAD, as a real key's rz would be. Added to the results
    JSON; the frozen power is left as it was."""
    tier = args.tier
    out = json.loads(RES_JSON.read_text())
    d = out[f"tier_{tier}"]
    gs, T_rz = d["group_stats"], d["threshold_rz"]
    ng = d["frozen"]["power"]["null_group_stats"]

    def rz_of(z, g):
        return None if z is None else (z - gs[g]["median"]) / gs[g]["mad"]

    ty, f, n, fw, w = {}, 0, 0, 0.0, 0
    for k, v in sorted(load_controls(tier).items()):
        found = sum(1 for z in v["z_key"] if z is not None and rz_of(z, v["group"]) >= T_rz)
        pw = found / v["n"]
        ty[k] = {"power": pw, "found": found, "n": v["n"], "eligible_articles": v["eligible_articles"],
                 "status": status(pw, v["r_total"], v["source"])}
        f, n, fw, w = f + found, n + v["n"], fw + pw * v["eligible_articles"], w + v["eligible_articles"]
    bands = defaultdict(lambda: {"title_years": 0, "articles": 0})
    for v in ty.values():
        bands[v["status"]]["title_years"] += 1
        bands[v["status"]]["articles"] += v["eligible_articles"]
    nat = json.loads((DER / f"controls_natural_{tier}.json").read_text())
    nk = sum(1 for r in nat if r["z_key"] is not None and rz_of(r["z_key"], r["group"]) >= T_rz)
    ratio = [gs[g]["mad"] / ng[g]["mad"] for g in gs if g in ng]
    d["post_hoc_real_scale"] = {
        "note": "controls standardized by the real cipher's group median and MAD; computed after the scan",
        "mad_ratio_real_over_null": {"min": float(min(ratio)), "mean": float(np.mean(ratio)), "max": float(max(ratio))},
        "power_pooled": f / n, "power_article_weighted": fw / w, "natural": {"found": nk, "n": len(nat),
                                                                              "wilson95": wilson(nk, len(nat))},
        "bands_B3": dict(bands), "title_years": ty}
    RES_JSON.write_text(json.dumps(out, indent=1, default=float))
    log(f"sensitivity {tier}: power {f / n:.3f} pooled, {fw / w:.3f} weighted; natural {nk}/{len(nat)}; "
        f"bands {json.dumps(dict(bands))}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--tier", default="A", choices=tuple(TIERS))
    ap.add_argument("--seed", type=int, default=834)
    ap.add_argument("--reps", type=int, default=10)
    ap.add_argument("--rep0", type=int, default=0)
    ap.add_argument("--n-trials", type=int, default=40)
    ap.add_argument("--shard", default="")
    ap.add_argument("--n-natural", type=int, default=60)
    ap.add_argument("--part", default="1/1")
    ap.add_argument("--frac", type=float, default=1.0)
    ap.add_argument("--years", default="")
    a = ap.parse_args(argv)
    cmds = {"ingest": cmd_ingest, "prep": cmd_prep, "inventory": cmd_inventory, "measure": cmd_measure, "rates": cmd_rates,
            "null": cmd_null, "null-fit": cmd_null_fit, "natural": cmd_natural, "controls": cmd_controls,
            "freeze": cmd_freeze, "scan": cmd_scan, "a2": cmd_a2, "summary": cmd_summary,
            "sensitivity": cmd_sensitivity, "recheck": cmd_recheck}
    cmds[a.cmd](a)


if __name__ == "__main__":
    main()
