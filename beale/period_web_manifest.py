"""Phase 1 probe helper for the period web sources (Founders Online, loc.gov law collections, Perseus,
Hening, devotional texts, Cornell Making of America).

This module downloads no content. It reads description pages, robots.txt, directory listings and metadata
APIs, and sends HEAD requests, so that a planned-download manifest can be written with exact sizes:

    data/raw/period_web.planned_manifest.tsv

Every response is cached under data/derived/period_web/ (body, plus a JSON sidecar with the status and
headers), so a probe is never repeated. Requests to one host are at least MIN_GAP seconds apart
(SLOW_HOSTS get a longer gap), the User-Agent is generic, TLS verification stays on, and three hosts
that other workstreams are using are refused outright.

Usage:
    .venv/bin/python -m beale.period_web_manifest get URL [URL ...]     # cached GET; prints status, size, cache path
    .venv/bin/python -m beale.period_web_manifest head URL [URL ...]    # cached HEAD; prints status and headers
    .venv/bin/python -m beale.period_web_manifest range1 URL [URL ...]  # one-byte ranged GET where HEAD is refused
    .venv/bin/python -m beale.period_web_manifest log                   # the request log so far
    .venv/bin/python -m beale.period_web_manifest probe loc|govinfo|hening|dispatch|justus
                                                                        # HEAD every file of one bundle (resumable)
    .venv/bin/python -m beale.period_web_manifest build                 # write the manifest from the cache; no requests

The description pages behind each row (listings, rights pages, robots.txt) were read with `get` and are in the
cache; requests.log.tsv in the cache folder lists every request made, with its status.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "derived" / "period_web"
LOG = CACHE / "requests.log.tsv"

UA = "Mozilla/5.0 (compatible; research-metadata-probe/1.0)"
MIN_GAP = 2.5                      # seconds between requests to one host
SLOW_HOSTS = {"loc.gov": 7.0, "www.loc.gov": 7.0, "tile.loc.gov": 7.0, "memory.loc.gov": 7.0,
              "api.govinfo.gov": 4.0, "www.govinfo.gov": 4.0,
              "www.ccel.org": 11.0, "ccel.org": 11.0,                       # robots.txt: Crawl-delay 10
              "collections.library.cornell.edu": 11.0}                      # robots.txt: Crawl-delay 10
FORBIDDEN = ("archive.org", "huggingface.co", "dumps.wikimedia.org")   # in use by other workstreams
MAX_BODY = 8 * 1024 * 1024         # a description page or API answer is never larger; refuse to read more


def _key(method: str, url: str) -> str:
    return hashlib.sha256(f"{method} {url}".encode()).hexdigest()[:20]


def _wait(host: str) -> None:
    """Hold the per-host gap. One stamp file per host, locked while waiting, so that several probe
    processes running at once can never send two requests to the same host closer than the gap."""
    stamps = CACHE / "stamps"
    stamps.mkdir(parents=True, exist_ok=True)
    gap = SLOW_HOSTS.get(host, MIN_GAP)
    with open(stamps / f"{host}.stamp", "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        raw = f.read().strip()
        left = (float(raw) if raw else 0.0) + gap - time.time()
        if left > 0:
            time.sleep(left)
        f.seek(0)
        f.truncate()
        f.write(repr(time.time()))
        f.flush()


def _parse_headers(raw: str) -> tuple[int, dict]:
    """Status and headers of the last response block in a curl header dump (skips the proxy's CONNECT reply)."""
    blocks = [b for b in raw.replace("\r\n", "\n").split("\n\n") if b.strip().startswith("HTTP/")]
    blocks = [b for b in blocks if "Connection Established" not in b.split("\n")[0]]
    if not blocks:
        return 0, {}
    lines = blocks[-1].strip().split("\n")
    status = int(lines[0].split()[1])
    headers = {}
    for ln in lines[1:]:
        if ":" in ln:
            k, v = ln.split(":", 1)
            headers[k.strip().title()] = v.strip()
    return status, headers


def fetch(url: str, method: str = "GET", accept: str | None = None) -> dict:
    """Cached, rate-limited request through curl (TLS verification on). Returns the sidecar dict
    (status, headers, body_path, bytes). Redirects are not followed: the Location header is reported."""
    host = urllib.parse.urlsplit(url).hostname or ""
    if any(host == f or host.endswith("." + f) for f in FORBIDDEN):
        raise SystemExit(f"refused: {host} is reserved for other workstreams")
    key = _key(method, url)
    side = CACHE / f"{key}.json"
    body = CACHE / f"{key}.body"
    hdr = CACHE / f"{key}.hdr"
    if side.exists():
        return json.loads(side.read_text())
    _wait(host)
    cmd = ["curl", "-sS", "--max-time", "90", "-A", UA, "-D", str(hdr), "-o", str(body)]
    if method == "HEAD":
        cmd.append("-I")
    else:
        cmd += ["--max-filesize", str(MAX_BODY)]   # a body larger than a description page is refused
    if method == "RANGE1":   # one-byte ranged GET: a HEAD substitute where a server answers HEAD with 404/405;
        cmd += ["-r", "0-0"]  # the Content-Range header then carries the full size
    if accept:
        cmd += ["-H", f"Accept: {accept}"]
    cmd.append(url)
    rec = {"url": url, "method": method, "when": time.strftime("%Y-%m-%d %H:%M:%S")}
    p = subprocess.run(cmd, capture_output=True, text=True)
    raw = hdr.read_text(errors="replace") if hdr.exists() else ""
    rec["status"], rec["headers"] = _parse_headers(raw)
    if p.returncode != 0:  # network refusal, TLS failure, timeout, oversize body: record it, do not retry
        rec["error"] = f"curl exit {p.returncode}: {p.stderr.strip()}"
    if hdr.exists():
        hdr.unlink()
    if not body.exists():
        body.write_bytes(b"")
    rec["bytes"] = body.stat().st_size
    rec["body_path"] = str(body.relative_to(ROOT))
    side.write_text(json.dumps(rec, indent=1))
    with LOG.open("a") as f:
        f.write(f"{rec['when']}\t{method}\t{rec['status']}\t{rec['bytes']}\t{url}\n")
    return rec


# ------------------------------------------------------------------------------------------ URL lists
LOC_LAW_LISTING = ("https://www.loc.gov/collections/century-of-lawmaking/"
                   "?fo=json&c=150&fa=online-format:online+text&at=results,pagination")
LOC_SERIES = {  # prefix of the volume file name -> series label
    "llmj": "Maclay's Journal (1890 edition)",
    "76002592": "Letters of Delegates to Congress (1976-2000 edition)",
    "llsp": "American State Papers (1832-1861 printing)",
    "lled": "Elliot's Debates (1836 edition)",
    "lljc": "Journals of the Continental Congress (1904-1937 edition)",
    "llfr": "Farrand's Records of the Federal Convention (1911 edition)",
    "llcc": "Journal of the Confederate Congress (1904-1905 printing)",
}
HENING = "https://usgenwebsites.org/vagenweb/hening/"
DISPATCH_JS = "https://dispatch.richmond.edu/static/js/main.7c38eae7.js"
JUSTUS_1789 = "https://justus.anglican.org/resources/bcp/1789/"


def _body(url: str) -> str:
    return (ROOT / fetch(url)["body_path"]).read_text(encoding="latin-1")


def loc_text_urls() -> dict[str, list[str]]:
    """Volume-level OCR text files of the Century of Lawmaking collection, by series."""
    data = json.loads(_body(LOC_LAW_LISTING))
    urls = [(x.get("resources") or [{}])[0].get("text_file") for x in data["results"]]
    urls = [u for u in urls if u]
    urls += [f"https://tile.loc.gov/storage-services/public/law/llfr00{i}/llfr00{i}.text.txt" for i in (2, 3)]
    out: dict[str, list[str]] = {}
    for u in dict.fromkeys(urls):
        name = u.rsplit("/", 1)[1]
        for prefix, label in LOC_SERIES.items():
            if name.startswith(prefix):
                out.setdefault(label, []).append(u)
    return out


def statutes_urls() -> dict[str, list[str]]:
    """Statutes at Large volumes 1-3: per-Congress PDFs at the Library of Congress, volume PDFs at GovInfo."""
    return {
        "loc_per_congress_pdf": [f"https://tile.loc.gov/storage-services/service/ll/llsl//llsl-c{i}/llsl-c{i}.pdf"
                                 for i in range(1, 18)],   # the 18th Congress is in volume 4
        "govinfo_volume_pdf": [f"https://www.govinfo.gov/content/pkg/STATUTE-{i}/pdf/STATUTE-{i}.pdf"
                               for i in (1, 2, 3)],
    }


def statutes_alto() -> list[tuple[str, int]]:
    """(URL, size) of every page-level ALTO file of Statutes at Large volumes 1-3, from the cached item records."""
    out = []
    for v in (1, 2, 3):
        data = json.loads(_body(f"https://www.loc.gov/item/llsl-v{v}/?fo=json&at=resources"))
        for page in data["resources"][0]["files"]:
            for f in page:
                if f.get("url", "").endswith(".alto.xml"):
                    out.append((f["url"], int(f["size"])))
    return out


def hening_urls() -> list[str]:
    urls = [HENING, HENING + "hen_ndx.htm"]
    for v in range(1, 14):
        page = f"{HENING}vol{v:02d}.htm"
        urls.append(page)
        found = re.findall(r'href="?(vol\d\d-\d+\.htm)', _body(page), flags=re.I)
        urls += [HENING + f for f in sorted(set(found))]
    return urls


def dispatch_urls() -> list[str]:
    """The issue list is a JSON literal inside the site's application bundle."""
    issues = json.loads(re.search(r"ui=JSON\.parse\('(\[.*?\])'\)", _body(DISPATCH_JS)).group(1))
    return ["https://dispatch.richmond.edu/static/DispatchXML/" + x["filename"] for x in issues]


def justus_urls() -> list[str]:
    links = {l.split("#")[0] for l in re.findall(r'href="?([^" >]+)', _body(JUSTUS_1789 + "BCP_1789.htm"), flags=re.I)}
    pages = sorted(l for l in links if re.fullmatch(r"[A-Za-z0-9_&]+\.htm", l))
    return [JUSTUS_1789 + urllib.parse.quote(l) for l in pages]


def sizes(urls: list[str], probe: bool = False) -> tuple[int, int, int]:
    """(files with a size, total bytes, files without a size) from HEAD responses.
    With probe=False only the cache is read, so building the manifest sends no request."""
    n = total = missing = 0
    for u in urls:
        side = CACHE / f"{_key('HEAD', u)}.json"
        if not side.exists() and not probe:
            missing += 1
            continue
        rec = fetch(u, "HEAD")
        cl = rec["headers"].get("Content-Length")
        html_expected = u.endswith((".htm", ".html", "/"))   # a file that answers as HTML is the site's error shell
        if rec["status"] == 200 and cl and (html_expected or "html" not in rec["headers"].get("Content-Type", "")):
            n += 1
            total += int(cl)
        else:
            missing += 1
        if probe and rec["status"] in (403, 429, 503):
            raise SystemExit(f"server pushed back ({rec['status']}) at {u}; stopping")
    return n, total, missing


def probe(which: str) -> None:
    groups = {"loc": [u for us in loc_text_urls().values() for u in us] + statutes_urls()["loc_per_congress_pdf"],
              "govinfo": statutes_urls()["govinfo_volume_pdf"],
              "hening": hening_urls(), "dispatch": dispatch_urls(), "justus": justus_urls()}
    urls = groups[which]
    print(f"{which}: {len(urls)} URLs", flush=True)
    print("files %d, bytes %d, without size %d" % sizes(urls, probe=True))


# ------------------------------------------------------------------------------------------ the manifest
MANIFEST = ROOT / "data" / "raw" / "period_web.planned_manifest.tsv"
FILES = CACHE / "period_web_files.tsv"      # per-file URL and size behind every bundle row
COLUMNS = ["id", "source", "item_or_bundle", "url", "filename", "format", "exact_size_bytes", "size_source",
           "requests_needed", "text_quality", "words_est", "date_range", "license_status", "redistributable",
           "terms_notes", "recommendation"]
DAY = "2026-12-05"

LOC_TERMS = ("'The contents of this collection are in the public domain and are free to use and reuse.' "
             "https://www.loc.gov/collections/century-of-lawmaking/about-this-collection/rights-and-access/ ; "
             "rate limit: 'Requests per minute 150 ... Time blocked, if rate is exceeded 1 hour' for /storage-services/ "
             "(https://www.loc.gov/apis/json-and-yaml/working-within-limits/); robots.txt Crawl-Delay 5; "
             "plan 1 request per 7 s")
LOC_OCR = ("uncorrected OCR (volume-level text derived from page ALTO, 'use': 'ocr'); line-end hyphens, running "
           "heads and footnotes left in; ")
FO = "Founders Online (National Archives / University of Virginia Press)"
FO_BLOCK = ("every request from this workstream to founders.archives.gov (robots.txt, /about/API, /content/terms, "
            "/API/docdata/, HEAD of the metadata file) was answered HTTP 202 with 'x-amzn-waf-action: challenge' "
            f"and an empty body ({DAY})")
PERSEUS_TERMS = ("'Texts are licensed under the Creative Commons ShareAlike 3.0 License' (link: by-sa/3.0/us) "
                 "https://www.perseus.tufts.edu/hopper/opensource/download ; robots.txt lists 'anthropic-ai', "
                 "'ClaudeBot', 'claude-web' with 'Disallow: /' and allows them only /hopper/grants, /research, "
                 "/about, /collections, /index.html")
CCEL_TERMS = ("'These books may be used for personal, educational, or non-profit purposes. Contact us for permission "
              "to republish CCEL works or to use them commercially.' https://www.ccel.org/about/copyright.html ; "
              "robots.txt 'Crawl-delay: 10'")


def _words(total: int, per_word: float) -> str:
    return f"~{total / per_word / 1e6:.1f}M (est. from bytes)" if total else ""


def _bundle(urls: list[str], bundle_id: str, files: list) -> tuple[str, str, int]:
    """Exact total for a bundle (blank unless every file answered with a size) and its size_source text."""
    n, total, missing = sizes(urls)
    for u in urls:
        side = CACHE / f"{_key('HEAD', u)}.json"
        cl = json.loads(side.read_text())["headers"].get("Content-Length", "") if side.exists() else ""
        files.append((bundle_id, u, cl))
    if missing:
        return "", f"HEAD of each file {DAY}: {n} of {len(urls)} sized so far ({total} bytes); total left blank", total
    return str(total), f"sum of Content-Length over HEAD of all {n} files, {DAY}", total


def build() -> None:
    files: list = []
    rows: list[dict] = []

    def add(**kw):
        kw["id"] = f"W{len(rows) + 1:03d}"
        rows.append({c: str(kw.get(c, "")) for c in COLUMNS})
        return kw["id"]

    # ---- 1. Founders Online
    add(source=FO, item_or_bundle="Bulk metadata file (one record per document: title, authors, recipients, dates, link)",
        url="https://founders.archives.gov/Metadata/founders-online-metadata.json",
        filename="founders_online/founders-online-metadata.json", format="json",
        size_source=f"not learnable: {FO_BLOCK}. The National Archives page gives 'Founders Online Metadata (50.8 MB)' "
                    "(page last reviewed 2019-06-03); a search-engine copy of the /Metadata/ listing gives 53,993,316 "
                    "bytes dated 2025-09-26 (not verified)",
        requests_needed=1, text_quality="metadata only, no document text", date_range="1706-1836",
        license_status="open license", redistributable="yes, non-commercial and with attribution (CC BY-NC 4.0)",
        terms_notes="'As the work of the University of Virginia Press, this data is released for non-commerical use and "
                    "by attribution.' (spelling as on the page; links to CC BY-NC 4.0) "
                    "https://www.archives.gov/open/nhprc/dataset-founders-online",
        recommendation="needs a person: the host challenges scripted clients; one browser download gives the exact "
                       "document count for 1801-1826 and for each series")
    add(source=FO, item_or_bundle="Document texts dated 1801-1826, all six founders (one API call per document)",
        url="https://founders.archives.gov/API/docdata/{document id} (form as recalled from /about/API; the page "
            "could not be read)",
        filename="founders_online/docs/{document id}.json", format="json (transcription with editorial notes)",
        size_source="not learnable (host challenge)",
        requests_needed="one per document; count not verified. An undated older copy of the site's period filter, "
                        "quoted in a court filing found by web search, gives Jefferson Presidency 1801-1809 28,783 + "
                        "Madison Presidency 1809-1817 15,112 + post-Madison Presidency 1817-1836 14,637 = 58,532; "
                        "at 2 s each about 33 hours. Site total: 'more than 180,00 documents' (National Archives page, "
                        "figure as printed there), 185,000 per Wikipedia",
        text_quality="hand-keyed (letterpress scholarly editions; not sampled)", date_range="1801-1826",
        license_status="unknown",
        redistributable="no (assume not): modern transcriptions and annotations of the university-press editions",
        terms_notes=f"terms page not readable: {FO_BLOCK}. The National Archives calls even the metadata 'the work of the "
                    "University of Virginia Press', released CC BY-NC "
                    "(https://www.archives.gov/open/nhprc/dataset-founders-online); treat the texts as copyrighted",
        recommendation="needs a person: ask foundersonline@nara.gov for a bulk text export or for leave to fetch by script; "
                       "scripted access is challenged. Low priority as key texts: private letters were not in print in 1817-1822")
    add(source=FO, item_or_bundle="Subset: Papers of Thomas Jefferson, Retirement Series (4 March 1809 to 1824)",
        url="https://founders.archives.gov/volumes/Jefferson/03-01 (first of 20 volumes listed)",
        filename="founders_online/docs/Jefferson/03-*", format="json", size_source="not learnable (host challenge)",
        requests_needed="more than 10,000 (Monticello: 18 volumes through 2022 held 'more than 10,000' documents; via "
                        "web search, not verified); exact count comes from the metadata file",
        text_quality="hand-keyed (not sampled)", date_range="1809-1824", license_status="unknown",
        redistributable="no (assume not)", terms_notes="as the row above",
        recommendation="needs a person: same block; the first subset to ask for if any")
    add(source=FO, item_or_bundle="Subset: Papers of James Madison, Presidential Series (03) and Retirement Series (04)",
        url="https://founders.archives.gov/volumes/Madison/03-01 and /Madison/04-01",
        filename="founders_online/docs/Madison/03-* and 04-*", format="json",
        size_source="not learnable (host challenge)",
        requests_needed="not verified; exact count comes from the metadata file",
        text_quality="hand-keyed (not sampled)", date_range="1809-1836 (Retirement Series from 4 March 1817)",
        license_status="unknown", redistributable="no (assume not)", terms_notes="as the row above",
        recommendation="needs a person: same block")

    # ---- 2. Library of Congress, A Century of Lawmaking
    loc = loc_text_urls()
    plan = [
        ("American State Papers (1832-1861 printing)", "documents 1789-1838; printed 1832-1861",
         "noisy on these two-column folio pages (sampled Military Affairs vol. 1)",
         "fetch: a period printing an 1885 Lynchburg writer could have counted in; small"),
        ("Elliot's Debates (1836 edition)", "debates 1787-1788; printed 1836", "not sampled",
         "fetch: period printing of 1836; small"),
        ("Journals of the Continental Congress (1904-1937 edition)", "documents 1774-1789; edition printed 1904-1937",
         "clean (sampled vol. 5, drafts of the Declaration, with the editors' footnotes interleaved)",
         "fetch part: cheap, but the edition is later than 1885, so use it only as a text of the documents"),
        ("Letters of Delegates to Congress (1976-2000 edition)", "letters 1774-1789; edition printed 1976-2000",
         "clean (sampled vol. 5)", "skip: modern edition of manuscript letters, never a period printed text"),
        ("Farrand's Records of the Federal Convention (1911 edition)", "records 1787; edition printed 1911",
         "not sampled", "skip: edition later than 1885"),
        ("Maclay's Journal (1890 edition)", "journal 1789-1791; printed 1890", "not sampled",
         "skip: printed after 1885"),
        ("Journal of the Confederate Congress (1904-1905 printing)", "1861-1865; printed 1904-1905", "not sampled",
         "skip: printed after 1885"),
    ]
    for label, dates, sampled, rec in plan:
        urls = loc.get(label, [])
        stem = urls[0].rsplit("/", 2)[1][:4].replace("7600", "letters_of_delegates") if urls else ""
        exact, src, total = _bundle(urls, label, files)
        add(source="Library of Congress, A Century of Lawmaking for a New Nation (loc.gov)",
            item_or_bundle=f"{label}: {len(urls)} volume text files",
            url="https://tile.loc.gov/storage-services/public/law/{volume}/{volume}.text.txt (list from "
                "https://www.loc.gov/collections/century-of-lawmaking/?fo=json&fa=online-format:online+text ; per-file "
                "URLs in data/derived/period_web/period_web_files.tsv)",
            filename=f"loc_lawmaking/{stem}/{{volume}}.text.txt", format="plain text, one file per volume",
            exact_size_bytes=exact, size_source=src, requests_needed=len(urls), text_quality=LOC_OCR + sampled,
            words_est=_words(total, 6.1), date_range=dates, license_status="public domain", redistributable="yes",
            terms_notes=LOC_TERMS, recommendation=rec)

    st = statutes_urls()
    exact, src, total = _bundle(st["loc_per_congress_pdf"], "Statutes at Large, LoC per-Congress PDF", files)
    sal_terms = ("'The vast majority of the U.S. Statutes at Large is in the public domain as a work of the U.S. "
                 "Government.' https://www.loc.gov/collections/united-states-statutes-at-large/about-this-collection/"
                 "rights-and-access/")
    add(source="Library of Congress, United States Statutes at Large (loc.gov)",
        item_or_bundle="Statutes at Large vols 1-3 (1789-1823): 17 PDFs, one per Congress (1st-17th)",
        url="https://tile.loc.gov/storage-services/service/ll/llsl//llsl-c{1..17}/llsl-c{n}.pdf",
        filename="statutes_at_large/loc/llsl-c{n}.pdf", format="PDF (page images; text layer not verified)",
        exact_size_bytes=exact, size_source=src, requests_needed=17,
        text_quality="uncorrected OCR at best (the collection is tagged 'online text'; the PDF text layer was not opened)",
        date_range="laws 1789-1823; Little, Brown edition printed 1845-1846", license_status="public domain",
        redistributable="yes", terms_notes=sal_terms + " ; rate limits as for the collection above",
        recommendation="skip: the ALTO pages below carry the text; take these only if page images are wanted")
    for i, u in zip((1, 2, 3), st["govinfo_volume_pdf"]):
        exact, src, total = _bundle([u], f"Statutes at Large vol. {i}, GovInfo PDF", files)
        add(source="GovInfo (U.S. Government Publishing Office), collection STATUTE",
            item_or_bundle=f"Statutes at Large vol. {i}, whole-volume PDF", url=u,
            filename=f"statutes_at_large/govinfo/STATUTE-{i}.pdf", format="PDF (page images; text layer not verified)",
            exact_size_bytes=exact, size_source=f"HEAD Content-Length {DAY}", requests_needed=1,
            text_quality="uncorrected OCR at best (no HTML or text rendition: the /html/ address redirects to /error)",
            date_range={1: "1789-1799", 2: "1799-1813", 3: "1813-1823"}[i] + "; printed 1845-1846",
            license_status="public domain", redistributable="yes",
            terms_notes="'Copyright protection under this title is not available for any work of the United States "
                        "Government' (17 U.S.C. 105, quoted at https://www.govinfo.gov/about/policies); the package zip "
                        "for vol. 1 is 483,975,019 bytes (HEAD), so take the PDF only",
            recommendation="skip: large for the text it yields; the ALTO pages at the Library of Congress carry the text")
    alto = statutes_alto()
    for u, size in alto:
        files.append(("Statutes at Large vols 1-3, LoC page ALTO", u, size))
    add(source="Library of Congress, United States Statutes at Large (loc.gov)",
        item_or_bundle="Statutes at Large vols 1-3: page-level OCR as ALTO XML (879 + 870 + 840 pages)",
        url="https://tile.loc.gov/storage-services/service/ll/llsalvol/llsal_00{v}/{page}.alto.xml (page names and "
            "sizes in https://www.loc.gov/item/llsl-v{v}/?fo=json&at=resources ; per-file URLs in "
            "data/derived/period_web/period_web_files.tsv)",
        filename="statutes_at_large/loc_alto/llsal_00{v}/{page}.alto.xml", format="ALTO XML, one file per page",
        exact_size_bytes=sum(size for _, size in alto),
        size_source=f"sum of the 'size' fields of the {len(alto)} ALTO files in the three loc.gov item records (JSON API), "
                    f"{DAY}; no volume-level text file exists (HEAD of llsal_001.text.txt: 404)",
        requests_needed=f"{len(alto)}; about 5 hours at 1 request per 7 s",
        text_quality="uncorrected OCR, good on this clean type (one page sampled through the full-text service); ALTO "
                     "keeps page, line and word positions",
        words_est="~1.8M (est. at 700 words a page)", date_range="laws 1789-1823; printed 1845-1846",
        license_status="public domain", redistributable="yes",
        terms_notes=sal_terms + " ; storage and text services limit 'Requests per minute 150' "
                    "(https://www.loc.gov/apis/json-and-yaml/working-within-limits/)",
        recommendation="fetch: the one route found to a text layer for the federal laws of 1789-1823; each item record "
                       "also gives a 'fulltext_service' address per page if plain text is preferred to XML")
    for name, span, lccn, browse in (
            ("Annals of Congress", "debates 1789-1824; printed 1834-1856", "12036435", "1st-congress to /18th-congress"),
            ("Register of Debates", "debates 1824-1837; printed 1825-1837", "12036436", "18th-congress to /25th-congress")):
        add(source="Library of Congress, A Century of Lawmaking (now on Congress.gov)",
            item_or_bundle=f"{name}: volume PDFs under Congress.gov 'Browse', heading 'Debates of Congress'",
            url=f"https://www.congress.gov/browse/{browse}; catalog record https://lccn.loc.gov/{lccn}",
            format="PDF page images", size_source="not learnable: not requested (robots.txt bars this client)",
            requests_needed="unknown", text_quality="unknown; the old American Memory pages were images only",
            date_range=span, license_status="public domain", redistributable="yes",
            terms_notes="Library of Congress essay: 'This collection is available in PDF Congress.gov.' (as printed) "
                        "https://www.loc.gov/collections/century-of-lawmaking/articles-and-essays/debates-of-congress/ ; "
                        "https://www.congress.gov/robots.txt names 'anthropic-ai', 'Claude-User', 'ClaudeBot' and "
                        "others under 'Disallow: /'; no item of either series is in the loc.gov collection (its 118 "
                        f"online-text records were listed) and https://www.loc.gov/item/{lccn}/?fo=json has no resources",
            recommendation="needs a person: no text layer in bulk and Congress.gov bars AI agents; a scan with OCR "
                           "from a book archive is the practical route")

    # ---- 3. Perseus and the Richmond Daily Dispatch
    add(source="Perseus Digital Library, 19th-Century American collection (Tufts)",
        item_or_bundle="'American History collection texts' archive: 334 works, among them Southern Historical Society "
                       "Papers vols 1-37, Confederate Military History, Civil War memoirs and histories",
        url="https://www.perseus.tufts.edu/hopper/opensource/downloads/texts/hopper-texts-AmericanHistory.tar.gz",
        filename="perseus/hopper-texts-AmericanHistory.tar.gz", format="tar.gz of TEI XML",
        size_source=f"not learnable: HEAD and a one-byte range request both answered HTTP 404 ({DAY}); the download "
                    "page says '(220 MB)'",
        requests_needed=1, text_quality="hand-keyed by the project's account (TEI XML; not sampled)",
        words_est="58.3M (collection page: 'English (58,324,669 words)')",
        date_range="imprints about 1860-1910; Southern Historical Society Papers 1876-1909, vols 1-13 by 1885",
        license_status="open license", redistributable="yes, with attribution and share-alike (CC BY-SA 3.0 US)",
        terms_notes=PERSEUS_TERMS + ". Note: the download page and the collection page were read before robots.txt "
                    "was; nothing further was requested from /hopper/",
        recommendation="needs a person: the archive link is dead and robots.txt bars Claude agents from the per-text "
                       "XML; ask Perseus for the archive or fetch it by hand. No GitHub copy exists (all 46 public "
                       "PerseusDL repositories listed through the GitHub API)")
    add(source="Perseus Digital Library (GitHub: PerseusDL/canonical-pdlrefwk)",
        item_or_bundle="Six TEI reference works (Smith's three classical dictionaries, Liddell and Scott Intermediate, "
                       "Allen and Greenough, Zoega): not the American collection",
        url="https://github.com/PerseusDL/canonical-pdlrefwk", filename="", format="TEI XML",
        exact_size_bytes=10588415 + 3565857 + 20190148 + 24375971 + 30544537 + 36481106,
        size_source=f"GitHub git trees API, blob sizes of the six data files, {DAY}", requests_needed=6,
        text_quality="hand-keyed (TEI XML; not sampled)", date_range="works of 1854-1910",
        license_status="open license", redistributable="yes (CC BY-SA 4.0)",
        terms_notes="'these texts may be freely distributed under a CC BY-SA 4.0 license' "
                    "https://github.com/PerseusDL/canonical-pdlrefwk/blob/master/data/readme.md",
        recommendation="skip: classical reference works, no American text; listed only because the brief named it")
    d_all = list(dict.fromkeys(dispatch_urls()))
    d_bad = [u for u in d_all if sizes([u])[0] == 0]          # listed, but the server answers with its HTML shell
    d_ok = [u for u in d_all if u not in d_bad]
    exact, src, total = _bundle(d_ok, "Richmond Daily Dispatch TEI", files)
    gone = ", ".join(u.rsplit("/", 1)[1].split(".")[0] for u in d_bad if "undefined" not in u)
    src += (f"; the site's list has 1,382 entries: {len(d_ok)} files exist, 4 listed issues are missing on the server "
            f"({gone}) and 3 entries carry no file name")
    add(source="University of Richmond, Richmond Daily Dispatch 1860-1865 (dispatch.richmond.edu)",
        item_or_bundle=f"{len(d_ok):,} issues, one TEI P5 XML file each (1 Nov 1860 to 30 Dec 1865)",
        url="https://dispatch.richmond.edu/static/DispatchXML/{issue}.pers.ie.xml (issue list is inside the site's "
            "script /static/js/main.7c38eae7.js; per-file URLs in data/derived/period_web/period_web_files.tsv)",
        filename="richmond_dispatch/{issue}.pers.ie.xml", format="TEI P5 XML", exact_size_bytes=exact, size_source=src,
        requests_needed=len(d_ok),
        text_quality="hand-keyed ('scanned, hand-keyed, and encoded as XML' by Digital Divide Data; not sampled)",
        words_est="23M (site: 'the 23 million words digitized from the newspaper')", date_range="1860-1865",
        license_status="public domain",
        redistributable="text yes (newspaper of 1860-1865); the TEI markup carries no stated license",
        terms_notes="no rights statement found in the site's pages; history page: 'The project team secured permission "
                    "from ProQuest to digitize their microfilm edition' https://dispatch.richmond.edu/background ; "
                    "the offered 'Download All Dispatch TEI Files (~92MB)' link (/static/DispatchTEI.zip) answers with "
                    "the site's HTML shell (1,623 bytes), so the single archive is not there; robots.txt is absent",
        recommendation="fetch: the same text as the Perseus 'Richmond Times' archive, from the open host; about an "
                       "hour at 2.5 s per request")
    add(source="Perseus Digital Library, Richmond Times Dispatch collection (Tufts)",
        item_or_bundle="'Richmond Times collection texts' archive",
        url="https://www.perseus.tufts.edu/hopper/opensource/downloads/texts/hopper-texts-RichmondTimes.tar.gz",
        filename="", format="tar.gz of TEI XML",
        size_source=f"not learnable: HEAD answered HTTP 404 ({DAY}); the download page says '(89 MB)'",
        requests_needed=1, text_quality="hand-keyed TEI (same keying as the University of Richmond files)",
        date_range="1860-1865", license_status="open license", redistributable="yes (CC BY-SA 3.0 US)",
        terms_notes=PERSEUS_TERMS, recommendation="skip: dead link, and the University of Richmond row covers it")

    # ---- 4. Hening
    exact, src, total = _bundle(hening_urls(), "Hening's Statutes at Large", files)
    add(source="Hening's Statutes at Large, transcription by Freddie L. Spradlin (VAGenWeb)",
        item_or_bundle="13 volumes, laws of Virginia 1619-1792: 425 text pages, 13 volume maps, home page, name index",
        url="https://usgenwebsites.org/vagenweb/hening/vol{01..13}-{nn}.htm (the address in the brief, "
            "vagenweb.org/hening, now shows a hosting placeholder over http and fails over https)",
        filename="hening/vol{vv}-{nn}.htm", format="HTML", exact_size_bytes=exact, size_source=src,
        requests_needed=len(hening_urls()),
        text_quality="hand-keyed (sampled vol. 12: clean; original spelling kept, line-end hyphens removed, marginal "
                     "notes and page heads set inline)",
        words_est=_words(total, 8.2), date_range="laws 1619-1792; the volumes transcribed are dated 1819-1823 (Richmond, Philadelphia, New York); "
                   "first editions from 1809",
        license_status="public domain",
        redistributable="text yes; the transcriber's HTML, comments and name index carry no stated terms",
        terms_notes="no terms or copyright statement on the pages read; home page: 'This transcription is made from a "
                    "1969 facsimile reprint. I've not included any text added in 1969.' "
                    "https://usgenwebsites.org/vagenweb/hening/ ; the host has no robots.txt (404)",
        recommendation="fetch: hand-keyed text of a set printed mostly in Richmond, 1819-1823; about 20 minutes")

    # ---- 5. Devotional texts
    add(source="Society of Archbishop Justus, Book of Common Prayer pages (justus.anglican.org)",
        item_or_bundle="1789 American Book of Common Prayer, first edition (Philadelphia: Hall and Sellers, 1790), "
                       "re-typeset page for page and line for line, single PDF",
        url="https://justus.anglican.org/resources/bcp/1789/1790/bcp.pdf", filename="devotional/bcp_1790.pdf",
        format="PDF with text (typeset, not a scan); long s as in the original",
        exact_size_bytes=json.loads((CACHE / f"{_key('HEAD', 'https://justus.anglican.org/resources/bcp/1789/1790/bcp.pdf')}.json")
                                    .read_text())["headers"].get("Content-Length", ""),
        size_source=f"HEAD Content-Length {DAY}", requests_needed=1,
        text_quality="hand-keyed (page: 'intended to be an exact reproduction of the original in every way ... the same "
                     "dimensions, line and page breaks'; not opened)",
        words_est="", date_range="1790", license_status="public domain",
        redistributable="text yes; the typeset PDF is the web author's work with no stated license",
        terms_notes="site note on copyright: 'Usually the reason it is not is because it is under copyright ... I do not "
                    "have any such texts here' https://justus.anglican.org/resources/bcp/copyrights.html ; robots.txt "
                    "does not bar /resources/",
        recommendation="fetch: one small file that keeps the 1790 page and line breaks")
    exact, src, total = _bundle(justus_urls(), "BCP 1789, Justus HTML edition", files)
    add(source="Society of Archbishop Justus, Book of Common Prayer pages (justus.anglican.org)",
        item_or_bundle=f"1789 American Book of Common Prayer, HTML edition: {len(justus_urls())} pages (collated from "
                       "printings certified 1810-1876, later changes noted in the text)",
        url="https://justus.anglican.org/resources/bcp/1789/{section}.htm (index: BCP_1789.htm)",
        filename="devotional/bcp_1789_html/{section}.htm", format="HTML", exact_size_bytes=exact, size_source=src,
        requests_needed=len(justus_urls()),
        text_quality="hand-keyed, modern s; a composite text, not one printing (not sampled)", words_est="",
        date_range="text of 1789 as printed 1810-1876", license_status="public domain",
        redistributable="text yes; the HTML is the web author's work with no stated license",
        terms_notes="as the row above; the Psalter and Collects pages are short indexes to files shared with the 1928 "
                    "book (not counted here)",
        recommendation="fetch: small; the reading text to pair with the 1790 PDF")
    watts_txt = "https://www.ccel.org/ccel/w/watts/psalmshymns/cache/psalmshymns.txt"
    add(source="Christian Classics Ethereal Library (ccel.org)",
        item_or_bundle="Isaac Watts, Psalms and Hymns (Psalms of David Imitated; Hymns and Spiritual Songs), plain text",
        url=watts_txt, filename="devotional/watts_psalmshymns.txt", format="plain text (UTF-8)",
        exact_size_bytes=json.loads((CACHE / f"{_key('HEAD', watts_txt)}.json").read_text())["headers"]
        .get("Content-Length", ""),
        size_source=f"HEAD Content-Length {DAY}", requests_needed=1, text_quality="hand-keyed (not sampled)",
        words_est="~0.25M (est. from bytes)", date_range="texts of 1707-1719; edition not stated",
        license_status="public domain",
        redistributable="text yes in the US; republishing CCEL's edition needs CCEL's permission",
        terms_notes=CCEL_TERMS,
        recommendation="fetch: one file. Held already: only Barlow's 1785 revision of the Psalms (Evans-TCP N14926)")
    add(source="Christian Classics Ethereal Library (ccel.org)",
        item_or_bundle="Isaac Watts, Psalms and Hymns, ThML (XML) source",
        url="https://www.ccel.org/ccel/w/watts/psalmshymns.xml", filename="devotional/watts_psalmshymns.xml",
        format="ThML XML",
        size_source="not learnable: HEAD and a one-byte range request return no Content-Length or Content-Range",
        requests_needed=1, text_quality="hand-keyed, with hymn and stanza structure", date_range="as above",
        license_status="public domain", redistributable="as above", terms_notes=CCEL_TERMS,
        recommendation="skip unless stanza structure is wanted; the text file is enough")
    add(source="Christian Classics Ethereal Library (ccel.org)",
        item_or_bundle="Westminster Shorter Catechism, plain text",
        url="https://www.ccel.org/ccel/a/anonymous/westminster1/cache/westminster1.txt",
        filename="devotional/westminster_shorter_catechism.txt", format="plain text (UTF-8)",
        size_source="not learnable: HEAD answers 200 without Content-Length", requests_needed=1,
        text_quality="hand-keyed (not sampled)", date_range="text of 1647; edition not stated",
        license_status="public domain", redistributable="text yes in the US; CCEL's edition by permission",
        terms_notes=CCEL_TERMS,
        recommendation="skip: three hand-keyed American printings are held in Evans-TCP (N29455 of 1682, N00456 of "
                       "1693, N00709 of 1698); fetch only if a modern-spelling copy is wanted")
    add(source="Methodist Discipline (no hand-keyed period copy found)",
        item_or_bundle="Doctrines and Discipline of the Methodist Episcopal Church, editions of 1808-1820",
        url="none found: a CCEL site search for the title returned no such work; web search found only page scans "
            "(Emory 1801, Wellcome 1792 and 1798) and a 1918 text of another church",
        format="", size_source="not applicable", requests_needed=0, text_quality="uncorrected OCR only, elsewhere",
        date_range="1808-1820", license_status="public domain", redistributable="yes",
        terms_notes="held already: 'A form of discipline, for the ministers, preachers, and members of the Methodist "
                    "Episcopal Church in America' (1787), hand-keyed, Evans-TCP N16033",
        recommendation="skip here: pass an 1808-1820 edition to the workstream that handles scanned books")

    # ---- 6. Cornell Making of America
    add(source="Making of America (Cornell University Library)",
        item_or_bundle="267 monograph volumes and 955 journal volumes (over 100,000 articles), OCR text",
        url="https://collections.library.cornell.edu/moa_new/", format="OCR text, served only through HathiTrust",
        size_source="not learnable: no file or listing is offered",
        requests_needed="none possible from this host",
        text_quality="uncorrected OCR ('OCR quality of the collection was improved' before the 2018 move)",
        date_range="imprints mostly 1840-1900", license_status="public domain",
        redistributable="yes under Cornell's public-domain guidelines; HathiTrust's own terms govern its copies",
        terms_notes="'As of March, 2018, Cornell University Library's Making of America collection has been moved to "
                    "Hathi Trust.' https://collections.library.cornell.edu/moa_new/ ; the page's only links out are a "
                    "HathiTrust collection (babel.hathitrust.org/cgi/mb?a=listis&c=1930843488), Michigan's site and "
                    "Cornell's public-domain guidelines; robots.txt 'Crawl-delay: 10'",
        recommendation="skip: no public bulk route (answer: no). Bulk text would need a HathiTrust dataset request by "
                       "hand, as already recorded for the Michigan side")

    MANIFEST.write_text("\t".join(COLUMNS) + "\n" + "".join("\t".join(r[c] for c in COLUMNS) + "\n" for r in rows))
    FILES.write_text("bundle\turl\tcontent_length\n" + "".join(f"{b}\t{u}\t{cl}\n" for b, u, cl in files))
    for r in rows:
        assert all("\t" not in v and "\n" not in v for v in r.values())
        assert r["license_status"] in ("open license", "public domain", "copyrighted", "unknown")
        print(r["id"], r["exact_size_bytes"] or "-", r["requests_needed"][:12], r["recommendation"][:60], sep=" | ")
    print(f"{len(rows)} rows -> {MANIFEST.relative_to(ROOT)}; {len(files)} file sizes -> {FILES.relative_to(ROOT)}")


def main(argv: list[str]) -> int:
    if argv and argv[0] == "probe" and len(argv) == 2:
        probe(argv[1])
        return 0
    if argv and argv[0] == "build":
        build()
        return 0
    if not argv or argv[0] not in ("get", "head", "range1", "log"):
        print(__doc__)
        return 2
    if argv[0] == "log":
        print(LOG.read_text() if LOG.exists() else "(no requests yet)")
        return 0
    method = {"get": "GET", "head": "HEAD", "range1": "RANGE1"}[argv[0]]
    for url in argv[1:]:
        rec = fetch(url, method)
        h = rec.get("headers", {})
        print(f"{rec['status']}\t{method}\t{url}")
        if rec.get("error"):
            print(f"  error: {rec['error']}")
        for k in ("Location", "Content-Type", "Content-Length", "Content-Range", "Last-Modified", "Accept-Ranges", "Etag", "Server"):
            v = h.get(k)
            if v:
                print(f"  {k}: {v}")
        if method == "GET":
            print(f"  body: {rec['bytes']} bytes -> {rec['body_path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
