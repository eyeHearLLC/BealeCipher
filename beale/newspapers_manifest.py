"""M8.8 phase 1: planned-download manifest for Virginia newspapers 1815-1825 (no downloads).

Metadata only: the loc.gov JSON API (search facets, <= 10 requests per minute), HEAD requests for
sizes, the Chronicling America datasets listing (batch OCR archives with exact sizes and sha256) and
the Hugging Face tree API (American Stories per-year files with exact sizes). Every response is
cached under data/derived/newspapers/meta/ so the manifest can be rebuilt offline.

    .venv/bin/python -m beale.newspapers_manifest query      # loc.gov per-title page counts (~4 min)
    .venv/bin/python -m beale.newspapers_manifest heads      # HEAD one sample page per title
    .venv/bin/python -m beale.newspapers_manifest write      # -> data/raw/newspapers.planned_manifest.tsv
"""
import json
import subprocess
from collections import defaultdict
import sys
import time
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
META = ROOT / "data/derived/newspapers/meta"
OUT_TSV = ROOT / "data/raw/newspapers.planned_manifest.tsv"
UA = "Mozilla/5.0 (research script)"
YEARS = "1815/1825"
LOC_GAP = 8.0          # seconds between loc.gov JSON API requests (7.5/min; published limit 20/min)
TILE_GAP = 1.5         # seconds between tile.loc.gov HEAD requests (published limit 150/min)
POLITE_PAGE_SECS = 1.0  # planned per-page fetch spacing for the per-page route (>= 1 s per host)
ASSUMED_MBPS = 5.0     # MB/s assumed for single-file downloads (time estimates only)

_last = {}


def _get(url, out, gap, head=False):
    """curl with a generic User-Agent, spacing requests per host; cached in META/out."""
    p = META / out
    if p.exists() and p.stat().st_size > 0:
        return p
    host = urllib.parse.urlparse(url).netloc
    wait = gap - (time.time() - _last.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    args = ["curl", "-sS", "-L", "-A", UA, "--max-time", "120"] + (["-I"] if head else []) + [url, "-o", str(p)]
    subprocess.run(args, check=True)
    _last[host] = time.time()
    if not head:
        t = p.read_text(errors="ignore")[:200]
        if "Just a moment" in t or t.lstrip().startswith("<"):
            p.unlink()
            raise RuntimeError(f"non-JSON answer (rate limit or challenge?) for {url}")
    return p


def titles():
    d = json.loads((META / "loc_va_titles.json").read_text())
    out = []
    for r in d["results"]:
        out.append({"lccn": r["number_lccn"][0], "title": r["title"], "city": ", ".join(r.get("location_city", []))})
    return out


def query():
    """Per title: pages, issues, pages per year and batches for 1815-1825 (one loc.gov request each)."""
    META.mkdir(parents=True, exist_ok=True)
    for t in titles():
        url = (f"https://www.loc.gov/collections/chronicling-america/?c=1&dates={YEARS}&dl=page"
               f"&fa=number_lccn:{t['lccn']}&fo=json&at=results,pagination,facets")
        _get(url, f"loc_pages_{t['lccn']}.json", LOC_GAP)
        print(t["lccn"], t["title"], flush=True)


def title_summary(lccn):
    p = META / f"loc_pages_{lccn}.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text())
    fac = {f["type"]: {x["title"]: x["count"] for x in f["filters"]} for f in d.get("facets", [])}
    years = {k: v for k, v in fac.get("dates", {}).items() if "/" not in k}
    sample = None
    if d.get("results"):
        r = d["results"][0]
        alto = [u for u in r.get("image_url", []) if "word-coordinates-service" in u]
        if alto:
            seg = urllib.parse.parse_qs(urllib.parse.urlparse(alto[0]).query)["segment"][0]
            sample = {"id": r["id"], "segment": seg,
                      "alto_url": "https://tile.loc.gov/storage-services" + seg,
                      "fulltext_url": alto[0].split("&")[0] + "&format=alto_xml&full_text=1"}
    return {"pages": d["pagination"]["total"], "issues": fac.get("object-type", {}).get("Issues"),
            "years": dict(sorted(years.items())), "batches": fac.get("batch", {}), "sample": sample}


def heads():
    for t in titles():
        s = title_summary(t["lccn"])
        if not s or not s["sample"]:
            continue
        _get(s["sample"]["alto_url"], f"head_alto_{t['lccn']}.txt", TILE_GAP, head=True)
        _get(s["sample"]["fulltext_url"], f"head_fulltext_{t['lccn']}.txt", TILE_GAP, head=True)


def _clen(p):
    if not p.exists():
        return None
    v = None
    for line in p.read_text(errors="ignore").splitlines():
        if line.lower().startswith("content-length:"):
            v = int(line.split(":")[1])
    return v


def _hf_sizes():
    t = json.loads((META / "hf_americanstories_tree.json").read_text())
    return {e["path"]: (e["size"], e.get("lfs", {}).get("oid")) for e in t}


def write():
    tl = titles()
    S = {t["lccn"]: title_summary(t["lccn"]) for t in tl}
    ds = {x["batch"]: x for x in json.loads((META / "loc_datasets_page.json").read_text())["datasets"]}
    hf = _hf_sizes()
    hdr = ["route", "title", "years", "url_or_file", "n_pages_or_items", "exact_size_bytes", "size_source",
           "requests_needed", "est_hours_at_polite_rate", "terms_notes"]
    rows = []
    loc_terms = ("LoC: newspapers >95 years old are public domain; no known restrictions on OCR text. "
                 "loc.gov JSON API 20 req/min, text/storage services 150 req/min (1 h block if exceeded)")
    # --- route A: per-page OCR via tile.loc.gov (ALTO not needed: plain full_text JSON)
    per_page_ft, per_page_alto, n_pages_tot = [], [], 0
    for t in tl:
        s = S[t["lccn"]]
        if not s or not s["years"]:
            continue
        ft = _clen(META / f"head_fulltext_{t['lccn']}.txt")
        al = _clen(META / f"head_alto_{t['lccn']}.txt")
        if ft:
            per_page_ft.append(ft)
        if al:
            per_page_alto.append(al)
        n_pages_tot += s["pages"]
    mft = sum(per_page_ft) / max(1, len(per_page_ft))
    mal = sum(per_page_alto) / max(1, len(per_page_alto))
    for t in tl:
        s = S[t["lccn"]]
        if not s or not s["years"]:
            continue
        yrs = ",".join(f"{y}:{n}" for y, n in s["years"].items())
        ft = _clen(META / f"head_fulltext_{t['lccn']}.txt")
        n = s["pages"]
        rows.append(["A_chronam_per_page_fulltext", f"{t['title']} [{t['lccn']}]", yrs,
                     "https://tile.loc.gov/text-services/word-coordinates-service?segment=<page ALTO path>&format=alto_xml&full_text=1",
                     n, round(n * (ft or mft)), f"estimate: pages x HEAD of 1 sample page ({ft or round(mft)} B)",
                     n + -(-n // 1000), round((n * POLITE_PAGE_SECS + -(-n // 1000) * LOC_GAP) / 3600, 2),
                     loc_terms + "; batches " + ",".join(s["batches"])])
    # --- route B: Chronicling America batch OCR archives (whole batches; exact size + sha256)
    need = {}
    for t in tl:
        s = S[t["lccn"]]
        if s:
            for b, n in s["batches"].items():
                need[b] = need.get(b, 0) + n
    for b, n in sorted(need.items(), key=lambda x: -x[1]):
        x = ds.get(b)
        if not x:
            rows.append(["B_chronam_batch_ocr", b, YEARS, "(not in datasets listing)", n, "", "", "", "", loc_terms])
            continue
        rows.append(["B_chronam_batch_ocr", f"batch {b} (lccns {' '.join(x['lccns'])})", YEARS, x["url"],
                     f"{n} of {x['page_count']} pages in range", x["size"],
                     f"loc.gov datasets listing + HEAD content-length (match); sha256 {x['sha256']}", 1,
                     round(x["size"] / (ASSUMED_MBPS * 1e6) / 3600, 2),
                     "RECOMMENDED ROUTE. " + loc_terms + "; archive holds ocr.txt + ocr.xml (ALTO) per page for "
                     "the whole batch; only in-range pages are extracted"])
    # --- route C: American Stories (Dell et al. 2023), per-year scan-level JSON archives on HF
    for y in range(1815, 1826):
        f = f"faro_{y}.tar.gz"
        sz, oid = hf[f]
        rows.append(["C_american_stories_hf", "all U.S. titles in Chronicling America (filter VA lccns locally)", y,
                     f"https://huggingface.co/datasets/dell-research-harvard/AmericanStories/resolve/main/{f}",
                     "per-scan JSON (all titles)", sz, f"HF tree API; lfs sha256 {oid}", 1,
                     round(sz / (30e6) / 3600, 3),
                     "CC-BY-4.0 (Dell et al. 2023, arXiv:2308.12477); repo dell-research-harvard/AmericanStories "
                     "rev 77e27fa; ads/tables not transcribed, illegible regions not OCR'd. Coverage risk: the "
                     "article-level release (biglam/AmericanStories-parquet) has 0 rows from the 20 Virginia LCCNs "
                     "in each of 1815, 1816, 1818, 1819, 1821-1825 (HF datasets-server filter; 1817 and 1820 not "
                     "answered); scan-level coverage of Virginia unverified"])
    OUT_TSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_TSV.open("w") as fh:
        fh.write("\t".join(hdr) + "\n")
        for r in rows:
            fh.write("\t".join(str(v).replace("\t", " ") for v in r) + "\n")
    summ = {"titles": {t["lccn"]: {"title": t["title"], **(S[t["lccn"]] or {})} for t in tl},
            "n_pages_total": n_pages_tot, "mean_fulltext_bytes": mft, "mean_alto_bytes": mal,
            "batches_needed": {b: {"pages_in_range": n, "page_count": ds.get(b, {}).get("page_count"),
                                   "size": ds.get(b, {}).get("size"), "sha256": ds.get(b, {}).get("sha256"),
                                   "url": ds.get(b, {}).get("url")} for b, n in need.items()},
            "american_stories": {y: hf[f"faro_{y}.tar.gz"][0] for y in range(1815, 1826)}}
    (META / "manifest_summary.json").write_text(json.dumps(summ, indent=1))
    print(f"-> {OUT_TSV.relative_to(ROOT)} ({len(rows)} rows); pages {n_pages_tot}; "
          f"fulltext ~{mft:.0f} B/page, ALTO ~{mal:.0f} B/page")


# ------------------------------------------------------------------------------------- 1880-1886 (H098)
Y1880 = "1880/1886"


def titles_1880():
    d = json.loads((META / "loc_va_titles_1880_1886.json").read_text())
    return [{"lccn": r["number_lccn"][0], "title": r["title"], "city": ", ".join(r.get("location_city", []))}
            for r in d["results"]]


def query_1880():
    for t in titles_1880():
        url = (f"https://www.loc.gov/collections/chronicling-america/?c=1&dates={Y1880}&dl=page"
               f"&fa=number_lccn:{t['lccn']}&fo=json&at=results,pagination,facets")
        _get(url, f"loc_pages1880_{t['lccn']}.json", LOC_GAP)
        print(t["lccn"], t["title"], flush=True)


def summary_1880():
    ds = {x["batch"]: x for x in json.loads((META / "loc_datasets_page.json").read_text())["datasets"]}
    out, need = [], defaultdict(int)
    for t in titles_1880():
        p = META / f"loc_pages1880_{t['lccn']}.json"
        d = json.loads(p.read_text())
        fac = {f["type"]: {x["title"]: x["count"] for x in f["filters"]} for f in d.get("facets", [])}
        years = {k: v for k, v in fac.get("dates", {}).items() if "/" not in k}
        if not years:
            continue
        for b, n in fac.get("batch", {}).items():
            need[b] += n
        out.append({**t, "pages": d["pagination"]["total"], "years": dict(sorted(years.items())),
                    "batches": fac.get("batch", {})})
    batches = {b: {"pages_in_range": n, **{k: ds.get(b, {}).get(k) for k in ("url", "size", "sha256", "page_count", "lccns")}}
               for b, n in need.items()}
    return out, batches


SKIP_1880 = {"vi_klepper_ver02": "1,582,583,420 bytes for 4 in-range pages (German-language Virginia "
                                    "Staats-Gazette, 1880); not fetched"}


def write_1880():
    """Append the 1880-1886 batch rows (H098) to the planned manifest."""
    titles, batches = summary_1880()
    rows = [r for r in OUT_TSV.read_text().splitlines() if not r.startswith("B_chronam_batch_ocr_1880s")]
    loc_terms = ("LoC: newspapers >95 years old are public domain; archive holds ocr.txt + ocr.xml (ALTO) per page "
                 "for the whole batch; only 1880-1886 Virginia pages are extracted")
    for b, v in sorted(batches.items(), key=lambda kv: -kv[1]["pages_in_range"]):
        note = SKIP_1880.get(b, "H098 (approved 2026-12-04)")
        have = (ROOT / "data/raw/newspapers/batches" / f"{b}.sha256_ok").exists()
        rows.append("\t".join(str(x) for x in [
            "B_chronam_batch_ocr_1880s", f"batch {b} (lccns {' '.join(v['lccns'])})", Y1880, v["url"],
            f"{v['pages_in_range']} of {v['page_count']} pages in range", v["size"],
            f"loc.gov datasets listing; sha256 {v['sha256']}", 0 if have else 1,
            round(v["size"] / (ASSUMED_MBPS * 1e6) / 3600, 2),
            ("already fetched for 1815-1825; " if have else "") + note + "; " + loc_terms]))
    OUT_TSV.write_text("\n".join(rows) + "\n")
    (META / "manifest_1880_summary.json").write_text(json.dumps({"titles": titles, "batches": batches}, indent=1))
    print(f"{len(batches)} batches, {sum(v['size'] for v in batches.values())} bytes listed")


if __name__ == "__main__":
    {"query": query, "heads": heads, "write": write, "query_1880": query_1880, "write_1880": write_1880}[sys.argv[1]]()
