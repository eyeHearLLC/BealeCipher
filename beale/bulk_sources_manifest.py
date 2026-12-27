"""Planned-download manifests for the bulk period collections (phase 1: metadata only, nothing fetched).

    .venv/bin/python -m beale.bulk_sources_manifest probe      # metadata requests, cached
    .venv/bin/python -m beale.bulk_sources_manifest manifest   # -> data/raw/<name>.planned_manifest.tsv

Sources:
  loc_pd_books      Library of Congress Selected Digitized Books (Hugging Face storytracer/LoC-PD-Books)
  american_stories  Chronicling America re-OCR by article (Hugging Face dell-research-harvard/AmericanStories)
  bl_books          British Library digitized books (Hugging Face biglam/blbooks-parquet)
  wikisource_en     English Wikisource XML dump (dumps.wikimedia.org)

probe() reads only the Hugging Face dataset and tree APIs (file sizes and Git LFS sha256), each dataset
card and license file's size, and the Wikimedia dump status JSON (sizes, sha1, md5). Responses are cached
in data/derived/bulk_sources/probe/ and never refetched; >= 2 s between requests, a generic User-Agent,
nothing personal in any request.
"""
import http.client
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "data/derived/bulk_sources/probe"
RAW = ROOT / "data/raw"
UA = "research-metadata-check"
GAP = 2.0
COLUMNS = ["source", "tier", "item_or_bundle", "url", "filename", "format", "exact_size_bytes", "checksum",
           "size_source", "text_quality", "words_est", "date_range", "terms_notes"]

HF = {
    "loc_pd_books": "storytracer/LoC-PD-Books",
    "american_stories": "dell-research-harvard/AmericanStories",
    "bl_books": "biglam/blbooks-parquet",
}
WIKI = "enwikisource"
_last = [0.0]


def _fetch(url):
    """One polite GET (GAP seconds after the last one), retried on a broken transfer. Returns (body, Link header)."""
    err = None
    for attempt in range(4):
        wait = GAP * (attempt + 1) - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                body, link = r.read(), r.headers.get("Link", "") or ""
            _last[0] = time.time()
            return body, link
        except (http.client.IncompleteRead, urllib.error.URLError, TimeoutError) as e:
            _last[0] = time.time()
            err = e
    # urllib kept losing the tail of some Wikimedia responses behind the sandbox proxy; curl does not.
    out = subprocess.run(["curl", "-sS", "-m", "120", "--retry", "3", "--retry-delay", "3", "-A", UA, "-D", "-", url],
                         capture_output=True, check=True).stdout
    head, _, body = out.rpartition(b"\r\n\r\n")
    link = next((ln.split(b":", 1)[1].strip().decode() for ln in head.split(b"\r\n") if ln.lower().startswith(b"link:")), "")
    _last[0] = time.time()
    return body, link


def _get(url, cache_name):
    """GET with an on-disk cache."""
    PROBE.mkdir(parents=True, exist_ok=True)
    out = PROBE / cache_name
    if out.exists():
        return out.read_bytes()
    body, _ = _fetch(url)
    out.write_bytes(body)
    return body


def hf_info(repo):
    return json.loads(_get(f"https://huggingface.co/api/datasets/{repo}", repo.replace("/", "__") + ".info.json"))


def hf_tree(repo, sha):
    """Every file of the repository at one revision: path, size, LFS sha256."""
    files, page, cursor = [], 0, None
    base = f"https://huggingface.co/api/datasets/{repo}/tree/{sha}?recursive=true&limit=1000"
    while True:
        url = base + (f"&cursor={cursor}" if cursor else "")
        name = f"{repo.replace('/', '__')}.tree.{sha[:12]}.{page}.json"
        PROBE.mkdir(parents=True, exist_ok=True)
        out, link = PROBE / name, PROBE / (name + ".link")
        if out.exists():
            body, nxt = out.read_bytes(), (link.read_text() if link.exists() else "")
        else:
            body, nxt = _fetch(url)
            out.write_bytes(body)
            link.write_text(nxt)
        rows = json.loads(body)
        files += [x for x in rows if x.get("type") == "file"]
        cursor = None
        if 'rel="next"' in nxt and "cursor=" in nxt:
            cursor = nxt.split("cursor=")[1].split("&")[0].split(">")[0]
        if not cursor:
            return files
        page += 1


def wiki_status():
    """The newest complete dump's status JSON (sizes, sha1, md5 of every file)."""
    idx = _get(f"https://dumps.wikimedia.org/{WIKI}/", f"{WIKI}.index.html").decode("utf-8", "replace")
    dates = sorted({p[:8] for p in idx.split('href="')[1:] if p[:8].isdigit()}, reverse=True)
    for d in dates:
        try:
            st = json.loads(_get(f"https://dumps.wikimedia.org/{WIKI}/{d}/dumpstatus.json", f"{WIKI}.{d}.dumpstatus.json"))
        except Exception as e:  # a pruned or unfinished dump directory
            print(f"  {d}: {e}")
            continue
        job = st.get("jobs", {}).get("articlesdump", {})
        if job.get("status") == "done":
            return d, st
    raise SystemExit("no complete enwikisource dump found")


def probe():
    for name, repo in HF.items():
        info = hf_info(repo)
        files = hf_tree(repo, info["sha"])
        print(f"{name}: {repo}@{info['sha'][:12]} gated={info.get('gated')} files={len(files)} "
              f"bytes={sum(f['size'] for f in files):,}")
    d, st = wiki_status()
    for job in ("articlesdumprecombine",):
        for fn, meta in st["jobs"].get(job, {}).get("files", {}).items():
            print(f"wikisource {d} {job}: {fn} {meta.get('size'):,}")


def _write(name, rows):
    out = RAW / f"{name}.planned_manifest.tsv"
    with out.open("w") as f:
        f.write("\t".join(COLUMNS) + "\n")
        for r in rows:
            f.write("\t".join(str(r.get(c, "")).replace("\t", " ").replace("\n", " ") for c in COLUMNS) + "\n")
    total = sum(int(r["exact_size_bytes"]) for r in rows)
    print(f"{out.relative_to(ROOT)}: {len(rows)} files, {total:,} bytes")
    by = {}
    for r in rows:
        by.setdefault(r["tier"], [0, 0])
        by[r["tier"]][0] += 1
        by[r["tier"]][1] += int(r["exact_size_bytes"])
    for t, (n, b) in sorted(by.items()):
        print(f"    tier {t}: {n} files, {b:,} bytes")


def _hf_rows(name, tier_of, quality, words, dates, terms):
    repo = HF[name]
    info = hf_info(repo)
    sha = info["sha"]
    today = time.strftime("%Y-%m-%d")
    rows = []
    for f in sorted(hf_tree(repo, sha), key=lambda x: x["path"]):
        tier = tier_of(f["path"])
        if tier is None:
            continue
        lfs = f.get("lfs") or {}
        rows.append({
            "source": f"Hugging Face {repo} (revision {sha})", "tier": tier, "item_or_bundle": f["path"],
            "url": f"https://huggingface.co/datasets/{repo}/resolve/{sha}/{f['path']}",
            "filename": f"{name}/{f['path']}", "format": f["path"].rsplit(".", 1)[-1],
            "exact_size_bytes": f["size"],
            "checksum": ("sha256:" + lfs["oid"]) if lfs.get("oid") else ("git-blob:" + f.get("oid", "")),
            "size_source": f"Hugging Face tree API {today}", "text_quality": quality, "words_est": words,
            "date_range": dates, "terms_notes": terms,
        })
    return rows


def manifest():
    # 1. Library of Congress Selected Digitized Books.
    _write("loc_pd_books", _hf_rows(
        "loc_pd_books",
        lambda p: "A" if p.startswith("data/") or p == "README.md" else None,
        "uncorrected OCR by the Library of Congress; one plain-text file per book",
        "~8 billion in all (dataset card)", "all years; the year field filters to <= 1822 and <= 1885 after the fetch",
        "License cc0-1.0 (dataset card). LoC rights statement for the collection: 'The books in this collection are in "
        "the public domain and are free to use and reuse.' Ungated. One file at a time, >= 2 s apart."))

    # 2. American Stories: per-year archives. Tier A = 1815-1825, tier B = 1880-1886.
    def as_tier(p):
        if p in ("README.md", "LICENSE"):
            return "A"
        if p.startswith("faro_") and p.endswith(".tar.gz"):
            y = int(p[5:9])
            return "A" if 1815 <= y <= 1825 else ("B" if 1880 <= y <= 1886 else None)
        return None
    _write("american_stories", _hf_rows(
        "american_stories", as_tier,
        "re-OCR (EffOCR) of Chronicling America scans, by article; Dell et al. report a character error of about 9% "
        "for the 1850s, and nothing earlier was tested",
        "", "tier A 1815-1825; tier B 1880-1886; all U.S. titles",
        "License cc-by-4.0 (dataset card); cite Dell et al. 2023, arXiv:2308.12477. Ungated. results/newspapers.md: the "
        "release holds no articles from the 20 Virginia titles already scanned, so this adds other states only."))

    # 3. British Library books. TheBritishLibrary/blbooks holds only 50 of its 61 parquet shards (2026-12-05) and
    # its loader's bl.iro.bl.uk links answer 404; biglam/blbooks-parquet is the complete parquet copy (61 of 61).
    _write("bl_books", _hf_rows(
        "bl_books",
        lambda p: "A" if p.startswith("data/") or p == "README.md" else None,
        "uncorrected OCR, one row per page (14,011,953 pages), with a per-page OCR confidence field",
        "", "1510-1899, mostly 1800-1899; British Library holdings; date and place fields filter after the fetch",
        "License cc0-1.0 (dataset card). Ungated. One file at a time, >= 2 s apart."))

    # 4. English Wikisource: current text of every content page, including the Page: namespace.
    d, st = wiki_status()
    today = time.strftime("%Y-%m-%d")
    rows = []
    for fn, meta in sorted(st["jobs"]["articlesdumprecombine"]["files"].items()):
        rows.append({
            "source": f"Wikimedia dumps, {WIKI} {d}", "tier": "A",
            "item_or_bundle": "pages-articles, recombined (current text, content namespaces)",
            "url": "https://dumps.wikimedia.org" + meta["url"], "filename": f"wikisource_en/{fn}", "format": "xml.bz2",
            "exact_size_bytes": meta["size"], "checksum": "sha1:" + meta.get("sha1", "") + " md5:" + meta.get("md5", ""),
            "size_source": f"dumpstatus.json {today}", "text_quality": "hand-proofread wikitext; Page: namespace keeps page and line breaks",
            "words_est": "", "date_range": "all periods; filter by work after the fetch",
            "terms_notes": "Text under CC BY-SA 4.0 (and GFDL); many works public domain. Wikimedia asks for at most 2 "
                           "connections and prefers mirrors for heavy use; one file, resumable.",
        })
    _write("wikisource_en", rows)


if __name__ == "__main__":
    {"probe": probe, "manifest": manifest}[sys.argv[1] if len(sys.argv) > 1 else "probe"]()
