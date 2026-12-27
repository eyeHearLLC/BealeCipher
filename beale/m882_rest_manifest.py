"""M8.82 (ledger H300), phase 1: manifest of the Internet Archive English text layers dated 1801-1822
beyond what the project already holds. Metadata requests only; nothing is downloaded here.

    .venv/bin/python -I beale/m882_rest_manifest.py list       # scraping API, ~13 requests
    .venv/bin/python -I beale/m882_rest_manifest.py classify   # tiers, held items removed (no requests)
    .venv/bin/python -I beale/m882_rest_manifest.py size T1 [k n]  # one /files request per item (resumable; worker k of n)
    .venv/bin/python -I beale/m882_rest_manifest.py sample     # size sample of the other tiers
    .venv/bin/python -I beale/m882_rest_manifest.py write      # the manifest and summary

Tiers (from the catalog's publisher, title, collection and language fields only):
  T1  American imprint (the publisher field names a US place before any foreign one), book or pamphlet
  T2  other US items: serials, newspapers and almanacs of US imprint, and US items in collections of
      US state or local material with no place in the publisher field
  T3  British and other foreign imprints (serials flagged)
  T4  no place in the publisher field and no other sign of the country (serials flagged)
  X   not English running text by the catalog (handwritten, music, maps) or dated outside 1801-1822 by
      the title or identifier: listed in the item list, not proposed
Every answer is cached under data/raw/ia_1801_1822_rest_meta/ (requests.log there); see beale/m882_ia.py
for the request rules.
"""
import collections
import csv
import json
import math
import random
import re
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # runs under -I as a plain script
from beale import m882_ia as ia  # noqa: E402
from beale.period_targets_manifest import V_FOREIGN, V_US_ELSE, V_QUERY_PLACES, V_OTHER_VA, V_LATER_YEAR, V_IN_RANGE_YEAR

ROOT = ia.ROOT
RAW = ROOT / "data/raw"
CACHE = RAW / "ia_1801_1822_rest_meta"
REQLOG = CACHE / "requests.log"
RUNLOG = RAW / "ia_1801_1822_rest.run.log"
MANIFEST = RAW / "ia_1801_1822_rest.planned_manifest.tsv"
ITEMS = RAW / "ia_1801_1822_rest.items.tsv"
SUMMARY = RAW / "ia_1801_1822_rest.summary.tsv"
SUMMARY_JSON = CACHE / "summary.json"
QUERY = "mediatype:texts AND language:(eng OR English) AND year:[1801 TO 1822]"
FIELDS = ("identifier", "title", "creator", "publisher", "date", "year", "language", "collection", "imagecount",
          "volume", "access-restricted-item", "subject")
SAMPLE_PER_TIER = 200
SEED = 882

US_PLACE = (V_US_ELSE + "|" + V_QUERY_PLACES + "|" + V_OTHER_VA +
            r"|United States|U\.? ?S\.? ?A?\b|America\b|Amer\.|Georgia|Carolina|Virginia|Delaware|New[- ]Jersey|"
            r"Connecticut|Massachusetts|Pennsylvania|Mississippi|Louisiana|Missouri|Illinois|Michigan|Detroit|"
            r"St\.? Louis|Cooperstown|Canandaigua|Catskill|Troy\b|Ballston|Sag[- ]Harbou?r|Lansingburgh?|"
            r"Exeter,? N|Keene|Haverhill|Amherst|Springfield|Pittsfield|Stockbridge|Plymouth|Nantucket|"
            r"Charlestown|Cambridge,? ?\[?Mass|Bennington|Rutland|Montpelier|Burlington|Hallowell|Augusta|"
            r"Dover|Elizabeth-?[Tt]own|Morristown|New[- ]Brunswick|Germantown|Chambersburgh?|York,? ?\[?Pa|"
            r"Harrisburgh?|Wilkes-?barre|Washington,? ?\[?Pa|Wheeling|Marietta|Zanesville|Dayton|Lebanon|Gettysburgh?|"
            r"Middletown|Brookfield|Leominster|Hanover,? ?N|Peacham|Danbury|Litchfield|Bridgeport|Stonington|"
            r"New[- ]London|Goshen|Ithaca|Auburn|Geneva,? ?N|Cooperstown|Johnstown|Hudson|Catskill|Elizabethtown")
SERIAL = (r"magazine|review\b|register\b|journal\b|gazette|intelligencer|advertiser|chronicle|herald|repository|"
          r"museum\b|miscellany|almanac|almanack|calendar|annual report|proceedings|transactions|memoirs of the|"
          r"\bvol(?:ume)?s?\.? ?\d|no\.? ?\d+|newspaper|weekly|monthly|quarterly|daily|messenger|mercury|courier|"
          r"recorder|observer|telegraph|enquirer|spectator|evening post|times\b|serial set|congressional")
SERIAL_COLL = r"^(?:sim_|pub_|per_|newspapers|serials|microfilm|pulpmagazinearchive|magazine_rack|periodicals)"
US_COLL = (r"americana|library_of_congress|bostonpubliclibrary|lincolncollection|dukelibraries|unclibraries|"
           r"university_of_illinois|ncstatelibrary|statelibraryofmassachusetts|sloan|brandeis|allen_county|"
           r"newyorkpubliclibrary|princeton|cdl|ucla|emory|smithsonian|nationalagriculturallibrary|"
           r"medicalheritagelibrary|mblwhoilibrary|harvard|yale|fedlink|blc|state_library|historical_society")
NOT_TEXT_LANG = r"handwritten|manuscript"
NOT_TEXT_TITLE = r"\bmap\b|\bchart of\b|\bmusic\b|sonata|quadrille|waltz|songs? with|for the piano|ledger|account book|daybook|minutes\b"


def log(msg):
    RAW.mkdir(parents=True, exist_ok=True)
    with open(RUNLOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}\n")


# ------------------------------------------------------------------------------------- step 1: list
def listing():
    p = CACHE / "listing.json"
    if p.exists():
        return json.loads(p.read_text())
    items, total = ia.scrape_all(QUERY, FIELDS, CACHE, REQLOG, count=1000, tag="scrape")
    seen, out = set(), []
    for d in items:
        if d["identifier"] not in seen:
            seen.add(d["identifier"])
            out.append(d)
    res = {"query": QUERY, "total": total, "listed": len(out), "date": time.strftime("%Y-%m-%d", time.gmtime()),
           "items": out}
    p.write_text(json.dumps(res))
    log(f"list: total {total}, {len(out)} distinct identifiers")
    return res


# ------------------------------------------------------------------------------------- step 2: held
def held_ids():
    """identifier -> where the project holds or lists it. Fetch logs and manifests under data/raw
    (tokens split on tab, slash and space), plus every Library of Congress book of the held
    LoC-PD-Books set (its ids are Internet Archive identifiers)."""
    out = {}
    for p in sorted(RAW.glob("*.tsv")):
        if p.name.startswith("ia_1801_1822") or p.name.startswith(("news_reocr", "clean_bulk")):
            continue
        kind = "fetched" if p.name.endswith("fetched.tsv") else "listed"
        for tok in set(re.split(r"[\t\n /;,]+", p.read_text(encoding="utf-8", errors="replace"))):
            if tok and (tok not in out or kind == "fetched"):
                out[tok] = f"{kind}: {p.name}"
    inv = ROOT / "data/derived/bulk_books/inventory"
    for p in sorted(inv.glob("loc_*.jsonl")):
        for line in open(p, encoding="utf-8"):
            i = json.loads(line)["id"]
            out.setdefault(i, "fetched: loc_pd_books (LoC-PD-Books)")
    return out


# ------------------------------------------------------------------------------------- step 3: tiers
def _first(pattern, text):
    m = re.search(pattern, text)
    return (m.start(), m.group(0)) if m else None


def classify(d):
    """-> (tier, serial flag, reason) from one scraping-API row."""
    ident = d["identifier"]
    pub, title = ia.s(d.get("publisher")), ia.s(d.get("title"))
    lang, coll = ia.s(d.get("language")).lower(), ia.s(d.get("collection")).lower()
    colls = [c.strip() for c in coll.split(";")]
    late = re.findall(V_LATER_YEAR, title)
    if late and not re.search(V_IN_RANGE_YEAR, title):
        return "X", False, f"dated outside 1801-1822: title names {late[0]}"
    idate = re.search(r"(18(?:2[3-9]|[3-9]\d)|19\d\d|20[0-2]\d)[-_]?(0[1-9]|1[0-2])[-_]?([0-3]\d)", ident)
    if idate:
        return "X", False, f"dated outside 1801-1822: identifier carries {idate.group(1)}-{idate.group(2)}"
    if re.search(NOT_TEXT_LANG, lang):
        return "X", False, f"not printed text: language field '{lang[:30]}'"
    if re.search(NOT_TEXT_TITLE, title, re.I) and not re.search(r"\bnotes\b|history|treatise", title, re.I):
        return "X", False, "not running text by its title (map, music, ledger or minutes)"
    serial = bool(re.search(SERIAL, title, re.I) or any(re.match(SERIAL_COLL, c) for c in colls))
    pub_clean = re.sub(r"\b(?:Duke|Earl|Lord|Bishop|Mr|Rev|Dr)\.? of \w+", " ", pub)
    us = _first(US_PLACE, pub_clean)
    foreign = _first(V_FOREIGN, pub_clean)
    if us and (not foreign or us[0] < foreign[0]):
        if serial:
            return "T2", True, f"US imprint ({us[1]}), serial"
        return "T1", False, f"US imprint ({us[1]})"
    if foreign:
        return "T3", serial, f"foreign imprint ({foreign[1]})"
    if any(re.search(US_COLL, c) for c in colls) and re.search(
            r"America|United States|Virginia|Carolina|Massachusetts|Pennsylvania|New[- ]York|Kentucky|Ohio|Congress",
            title + " " + ia.s(d.get("subject"))):
        return "T2", serial, "no place in the publisher field; a US library's item with a US subject"
    return "T4", serial, "no place in the publisher field"


def classified():
    lst = listing()
    held = held_ids()
    rows = []
    for d in lst["items"]:
        t, ser, why = classify(d)
        rows.append({"d": d, "tier": t, "serial": ser, "why": why, "held": held.get(d["identifier"], "")})
    return lst, rows


def cmd_classify():
    lst, rows = classified()
    c = collections.Counter((r["tier"], r["serial"], bool(r["held"])) for r in rows)
    print("listed", lst["listed"], "of total", lst["total"])
    for k in sorted(c):
        print(k, c[k])
    hk = collections.Counter(r["held"].split(":")[0] + ":" + r["held"].split(": ")[-1] for r in rows if r["held"])
    print(hk.most_common())
    return 0


# ------------------------------------------------------------------------------------- step 4: sizes
def size_items(idents, label):
    failed = []
    n0 = sum(1 for i in idents if (CACHE / "files" / (i + ".json")).exists())
    log(f"size {label}: {len(idents)} items, {n0} already cached")
    for n, i in enumerate(idents, 1):
        try:
            ia.files(i, CACHE, REQLOG)
        except Exception as ex:  # noqa: BLE001  logged; retried on rerun
            failed.append(i)
            log(f"FAILED {i}: {repr(ex)[:120]}")
        if n % 250 == 0 or n == len(idents):
            log(f"size {label}: {n}/{len(idents)} done, {len(failed)} failed")
        if (CACHE / "STOP").exists():
            log("STOP file seen; stopping")
            break
    return failed


def todo(rows, tier):
    return [r["d"]["identifier"] for r in rows if r["tier"] == tier and not r["held"]]


def sample_ids(rows):
    rng = random.Random(SEED)
    out = {}
    for t in ("T2", "T3", "T4", "T1"):
        ids = sorted(todo(rows, t))
        out[t] = sorted(rng.sample(ids, min(SAMPLE_PER_TIER, len(ids))))
    return out


def info(i):
    p = CACHE / "files" / (i + ".json")
    if not p.exists():
        return None
    fl = json.loads(p.read_bytes()).get("result", [])
    return {"text": ia.djvu_txt(fl), "n_files": len(fl), "date": time.strftime("%Y-%m-%d", time.gmtime(p.stat().st_mtime))}


def t975(df):
    tab = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 10: 2.23, 20: 2.09, 30: 2.04, 60: 2.00, 120: 1.98}
    for k in sorted(tab):
        if df <= k:
            return tab[k]
    return 1.96


def estimate(sizes, n_total):
    """sizes of sampled items (0 for no usable text layer) -> point, 95% interval of the tier total."""
    n = len(sizes)
    m = sum(sizes) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in sizes) / (n - 1)) if n > 1 else 0.0
    fpc = math.sqrt(max(0.0, (n_total - n) / max(1, n_total - 1)))
    half = t975(n - 1) * sd / math.sqrt(n) * fpc * n_total
    with_text = sum(1 for x in sizes if x > 0)
    return {"n_sample": n, "with_text": with_text, "mean": m, "point": m * n_total,
            "low95": max(0.0, m * n_total - half), "high95": m * n_total + half,
            "files_est": with_text / n * n_total}


# ------------------------------------------------------------------------------------- step 5: write
COLS = ["id", "tier", "serial", "title", "author", "year", "place_printer", "ia_identifier", "url", "filename",
        "format", "exact_size_bytes", "md5", "size_source", "text_quality", "notes"]
ITEM_COLS = ["ia_identifier", "tier", "serial", "year", "imagecount", "title", "place_printer", "reason", "held"]
TERMS = "Terms: Internet Archive item; imprint dated 1801-1822 by its catalog record; pre-1927, public domain"


def clean(v, n):
    return ia.s(v).replace("\t", " ").replace("\n", " ").replace("\r", " ").replace('"', "'")[:n]  # csv-safe


def write():
    lst, rows = classified()
    smp = sample_ids(rows)
    smp_set = {i for v in smp.values() for i in v}
    t1 = set(todo(rows, "T1"))
    out, n = [], 0
    per = collections.defaultdict(lambda: collections.Counter())
    for r in sorted(rows, key=lambda r: (r["tier"], r["d"]["identifier"])):
        d, i = r["d"], r["d"]["identifier"]
        key = r["tier"] + ("s" if r["serial"] else "")
        if r["held"]:
            per[key]["held"] += 1
            continue
        per[key]["items"] += 1
        if r["tier"] == "X":
            continue
        inf = info(i)
        if r["tier"] != "T1" and i not in smp_set:
            continue                                         # unsized: in the item list only
        n += 1
        row = dict.fromkeys(COLS, "")
        row.update(id=f"R{n:05d}", tier=r["tier"], serial="serial" if r["serial"] else "", title=clean(d.get("title"), 200),
                   author=clean(d.get("creator"), 80), year=clean(d.get("year"), 8), place_printer=clean(d.get("publisher"), 120),
                   ia_identifier=i, format="DjVuTXT (OCR text layer)", text_quality="uncorrected OCR")
        smp_note = "" if i in t1 else " Size-sample item for the tier ESTIMATE (not a proposal on its own)."
        if inf is None:
            rec = "REC=pending: metadata call not yet made (rerun size)"
        elif inf["text"] is None:
            rec = "REC=skip: no _djvu.txt text layer"
            per[key]["no_text"] += 1
        else:
            name, size, md5, private = inf["text"]
            row.update(url=f"https://archive.org/download/{urllib.parse.quote(i)}/{urllib.parse.quote(name)}",
                       filename=f"{i}/{name}", exact_size_bytes=size, md5=md5,
                       size_source=f"archive.org metadata API {inf['date']}")
            if private:
                rec = "REC=skip: text layer marked private"
            elif size == 0:
                rec = "REC=skip: empty text layer"
            else:
                rec = "REC=fetch" if i in t1 else "REC=sample"
                if i in t1:
                    per[key]["fetch_files"] += 1
                    per[key]["fetch_bytes"] += size
        row["notes"] = f"{r['why']}.{smp_note} {rec}. {TERMS}."
        out.append(row)
    with open(MANIFEST, "w", encoding="utf-8") as f:
        f.write("\t".join(COLS) + "\n")
        for row in out:
            f.write("\t".join(str(row[k]) for k in COLS) + "\n")
    with open(ITEMS, "w", encoding="utf-8") as f:
        f.write("\t".join(ITEM_COLS) + "\n")
        for r in sorted(rows, key=lambda r: (r["tier"], r["d"]["identifier"])):
            d = r["d"]
            f.write("\t".join([d["identifier"], r["tier"], "serial" if r["serial"] else "", clean(d.get("year"), 8),
                               clean(d.get("imagecount"), 6), clean(d.get("title"), 90), clean(d.get("publisher"), 60),
                               clean(r["why"], 80), clean(r["held"], 60)]) + "\n")
    # ---- summary per tier
    summ = {"date": time.strftime("%Y-%m-%d", time.gmtime()), "query": QUERY, "total": lst["total"],
            "listed": lst["listed"], "gap_s": ia.GAP, "tiers": {}}
    for t in ("T1", "T2", "T3", "T4", "X"):
        for ser in (False, True):
            key = t + ("s" if ser else "")
            items = [r for r in rows if r["tier"] == t and r["serial"] == ser]
            if not items:
                continue
            new = [r for r in items if not r["held"]]
            e = {"items_listed": len(items), "held_or_listed_elsewhere": len(items) - len(new), "new_items": len(new)}
            if t == "T1":
                sized = [info(r["d"]["identifier"]) for r in new]
                e["sized"] = sum(1 for x in sized if x is not None)
                good = [x["text"] for x in sized if x and x["text"] and x["text"][1] > 0 and not x["text"][3]]
                e["exact_files"] = len(good)
                e["exact_bytes"] = sum(x[1] for x in good)
                e["no_text_layer"] = sum(1 for x in sized if x and not x["text"])
            elif t != "X":
                e["size"] = "see the tier's ESTIMATE row (the sample is drawn per tier, serial and not together)"
            e["requests_exact"] = len(new)
            e["hours_exact_sizing_at_gap"] = round(len(new) * ia.GAP / 3600, 2)
            e["hours_fetch_at_1rps"] = round(len(new) / 3600, 2)
            summ["tiers"][key] = e
    # sample-based estimate per tier (serial and not together), since the sample is per tier
    for t in ("T2", "T3", "T4"):
        new = [r["d"]["identifier"] for r in rows if r["tier"] == t and not r["held"]]
        sz = []
        for i in smp[t]:
            x = info(i)
            if x is not None:
                tx = x["text"]
                sz.append(tx[1] if tx and not tx[3] else 0)
        if len(sz) >= 2:
            summ["tiers"][t + "_all_ESTIMATE"] = dict(estimate(sz, len(new)), new_items=len(new),
                                                      hours_fetch_at_1rps=round(len(new) / 3600, 2),
                                                      hours_exact_sizing_at_gap=round(len(new) * ia.GAP / 3600, 2))
    SUMMARY_JSON.write_text(json.dumps(summ, indent=1))
    with open(SUMMARY, "w", encoding="utf-8") as f:
        f.write("tier\tnew_items\theld_or_listed\texact_files\texact_bytes\test_bytes\test_low95\test_high95\t"
                "fetch_hours_1rps\tsizing_hours\tnote\n")
        for k, e in summ["tiers"].items():
            est = e.get("ESTIMATE") if "ESTIMATE" in e else (e if k.endswith("_ESTIMATE") else None)
            f.write("\t".join(str(x) for x in [
                k, e.get("new_items", ""), e.get("held_or_listed_elsewhere", ""), e.get("exact_files", ""),
                e.get("exact_bytes", ""), round(est["point"]) if est else "", round(est["low95"]) if est else "",
                round(est["high95"]) if est else "", e.get("hours_fetch_at_1rps", ""),
                e.get("hours_exact_sizing_at_gap", ""),
                "exact (metadata API)" if k.startswith("T1") else ("ESTIMATE from sample" if est else "")]) + "\n")
    print(json.dumps(summ, indent=1))
    return 0


def main(argv):
    cmd = argv[0] if argv else "classify"
    if cmd == "list":
        r = listing()
        print(r["total"], r["listed"])
        return 0
    if cmd == "classify":
        return cmd_classify()
    if cmd == "size":
        _, rows = classified()
        tier = argv[1]
        if tier == "sample":
            ids = [i for t, v in sample_ids(rows).items() if t != "T1" for i in v]
        else:
            ids = todo(rows, tier)
        if len(argv) > 3 and argv[3] != "rev":             # worker k of n
            k, n = int(argv[2]), int(argv[3])
            ids, tier = ids[k::n], f"{tier} worker {k}/{n}"
        if argv[-1] == "rev":                              # an extra worker from the other end of the list
            ids, tier = ids[::-1], f"{tier} reversed"
        failed = size_items(ids, tier)
        if failed:
            failed = size_items(failed, tier + " retry")
        return 2 if failed else 0
    if cmd == "write":
        return write()
    if cmd == "show":
        _, rows = classified()
        t = argv[1]
        rng = random.Random(int(argv[2]) if len(argv) > 2 else 1)
        sel = [r for r in rows if r["tier"] == t and not r["held"]]
        for r in rng.sample(sel, min(40, len(sel))):
            d = r["d"]
            print(f"{d['identifier'][:28]:28} {ia.s(d.get('year')):4} {ia.s(d.get('publisher'))[:40]:40} | {ia.s(d.get('title'))[:60]:60} | {r['why'][:40]} | {ia.s(d.get('collection'))[:40]}")
        return 0
    raise SystemExit(cmd)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
