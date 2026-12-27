"""Polite, cached Internet Archive metadata client shared by the M8.82-M8.84 manifest builders.

Only metadata is requested: the scraping API (services/search/v1/scrape), advancedsearch.php and
/metadata/<id>[/files]. No content file is downloaded. Rules (the work plan, ground rules):
- request starts at least GAP seconds apart across all three builders' processes (stamp file under a
  lock), so the host never sees more than one new request per 1.1 s, and at most MAX_INFLIGHT open at once;
- curl, no gzip (urllib answers were cut off in transit), a generic User-Agent, nothing personal in any request, TLS verification on (urllib's default);
- every answer is cached on disk under the caller's data/raw/<name>_meta/ folder and never refetched,
  so a restart repeats no request.
"""
import gzip
import hashlib
import http.client
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw"
UA = "generic-research-client/0.1"
GAP = 1.1
MAX_INFLIGHT = 5
STAMP = RAW / "ia_1801_1822_rest_meta" / "last_request.stamp"   # shared by m882, m883, m884
LOCK = RAW / "ia_1801_1822_rest_meta" / "request.lock"


def _wait_turn():
    STAMP.parent.mkdir(parents=True, exist_ok=True)
    if STAMP.exists():
        wait = GAP - (time.time() - STAMP.stat().st_mtime)
        if wait > 0:
            time.sleep(wait)


def _start_slot():
    """Block until this process may start a request: starts are at least GAP seconds apart across
    every process of the three builders (stamp file under an exclusive lock), and at most MAX_INFLIGHT
    requests are open at once (one lock file per slot, held for the whole request)."""
    import fcntl
    STAMP.parent.mkdir(parents=True, exist_ok=True)
    while True:
        for k in range(MAX_INFLIGHT):
            slot = open(STAMP.parent / f"slot{k}.lock", "w")
            try:
                fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                slot.close()
                continue
            with open(LOCK, "w") as lk:
                fcntl.flock(lk, fcntl.LOCK_EX)
                _wait_turn()
                STAMP.write_text(str(time.time()))
            return slot                                   # closing it frees the slot
        time.sleep(0.5)


def get(url, logfile, tries=6):
    """GET through curl (TLS verification on, its default; urllib's answers were cut off or dropped
    through the sandbox proxy). Starts spaced by GAP across processes, at most MAX_INFLIGHT open
    (the metadata API took 3-7 s to answer on 2026-12-10, so strictly one-at-a-time would have run
    at a fifth of the permitted rate). Retries failures with back-off; raises after `tries`."""
    import subprocess
    assert urllib.parse.urlparse(url).netloc == "archive.org", url
    for k in range(tries):
        slot = _start_slot()
        status = "ok"
        try:
            p = subprocess.run(["curl", "-sS", "--fail", "--max-time", "240", "-A", UA, url], capture_output=True)
            if p.returncode == 0:
                return p.stdout
            status = f"curl exit {p.returncode}: {p.stderr.decode(errors='replace')[:80].strip()}"
            if "error: 4" in status and "429" not in status:
                raise urllib.error.HTTPError(url, 400, status, None, None)
            if k == tries - 1:
                raise OSError(status)
        finally:
            slot.close()
            with open(logfile, "a", encoding="utf-8") as f:
                f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\tGET\t{url}\t{status}\n")
        time.sleep(10 * (k + 1))


def cached_json(url, cache_file, logfile):
    cache_file = Path(cache_file)
    if not cache_file.exists():
        data = get(url, logfile)
        json.loads(data)                                  # never cache a non-JSON answer
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache_file.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.rename(cache_file)
    return json.loads(cache_file.read_bytes())


def files(identifier, cache_dir, logfile):
    """/metadata/<id>/files -> list of file dicts (name, size, md5, format, ...); cached per identifier."""
    p = Path(cache_dir) / "files" / (identifier + ".json")
    d = cached_json("https://archive.org/metadata/" + urllib.parse.quote(identifier) + "/files", p, logfile)
    return d.get("result", []) if isinstance(d, dict) else []


def metadata(identifier, cache_dir, logfile):
    """/metadata/<id> (full: metadata plus files); cached per identifier."""
    p = Path(cache_dir) / "meta" / (identifier + ".json")
    return cached_json("https://archive.org/metadata/" + urllib.parse.quote(identifier), p, logfile)


def advancedsearch(q, fields, cache_dir, logfile, rows=50, page=1, sort=None):
    p = [("q", q)] + [("fl[]", f) for f in fields] + [("rows", str(rows)), ("page", str(page)), ("output", "json")]
    if sort:
        p.append(("sort[]", sort))
    url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(p)
    cf = Path(cache_dir) / "search" / (hashlib.sha1(url.encode()).hexdigest() + ".json")
    return cached_json(url, cf, logfile)["response"]


def scrape_all(q, fields, cache_dir, logfile, count=10000, tag="scrape"):
    """Every item of a query through the scraping API (cursor paging); each page cached in order."""
    out, cursor, page, total = [], None, 0, None
    while True:
        p = [("q", q), ("fields", ",".join(fields)), ("count", str(count))]
        if cursor:
            p.append(("cursor", cursor))
        url = "https://archive.org/services/search/v1/scrape?" + urllib.parse.urlencode(p)
        cf = Path(cache_dir) / tag / f"page{page:04d}.json"
        d = cached_json(url, cf, logfile)
        out += d.get("items", [])
        if total is None:
            total = d.get("total")                        # later pages report only what is left
        cursor = d.get("cursor")
        page += 1
        if not cursor or not d.get("items"):
            return out, total


def djvu_txt(file_list):
    """-> (name, size, md5, private) of the largest _djvu.txt in a file list, or None."""
    best = None
    for f in file_list:
        if f.get("name", "").endswith("_djvu.txt"):
            cand = (f["name"], int(f.get("size", 0) or 0), f.get("md5", ""), str(f.get("private", "")).lower() == "true")
            if best is None or cand[1] > best[1]:
                best = cand
    return best


def s(v):
    return "; ".join(map(str, v)) if isinstance(v, list) else ("" if v is None else str(v))
