"""M8.7 phase 1: planned-download manifest for the period corpora (no corpus files are downloaded).

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.period_corpora probe      # metadata only, cached
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.period_corpora manifest   # -> data/raw/period_corpora.planned_manifest.tsv

probe() reads only listings and metadata: Box shared-folder pages (their embedded JSON listing gives
exact byte sizes), Git LFS pointer files (134 bytes, give size + sha256), HEAD requests (DocSouth,
ebible.org) and the Internet Archive metadata API (/metadata/<id>/files: sizes and md5). Responses
are cached in data/derived/period_corpora/probe/ and never refetched; >= 2 s between requests,
generic User-Agent, nothing personal in any request.
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "data/derived/period_corpora/probe"
MANIFEST = ROOT / "data/raw/period_corpora.planned_manifest.tsv"
UA = "research-metadata-check"
GAP = 2.0
COLUMNS = ["source", "item_or_bundle", "url", "filename", "format", "exact_size_bytes", "size_source", "text_quality",
           "words_est", "date_range", "terms_notes"]

BOX = {  # TCP bulk distribution on Box (TCP FAQ, textpartnership.net/pages/faq.html#faq05)
    "evans": ("zj7pzfokxde4glrhebxsavbbxzyr3ogz", {"root": None, "P5_XML_OXF": "230590735011", "P4_XML_TCP": "230593108391"}),
    "ecco": ("6jbuf443i145f97c4t56z3garu3u2j09", {"root": None, "p5": "232032781362"}),
    "eebo": ("jjzmnrx98dkvanipopz3nxkvymnjccht", {"root": None, "eebo_phase1": "142421025353",
                                                   "eebo_phase1_P5": "142420924488"}),
}
LFS = {"wright_tei.zip": "https://raw.githubusercontent.com/iulibdcs/Wright-American-Fiction/master/wright_tei.zip",
       "wright_text.zip": "https://raw.githubusercontent.com/iulibdcs/Wright-American-Fiction/master/wright_text.zip"}
HEADS = {
    "docsouth:church-southern-black-community.zip": "https://docsouth.unc.edu/full-text/church-southern-black-community.zip",
    "docsouth:first-person-narratives-american-south.zip": "https://docsouth.unc.edu/full-text/first-person-narratives-american-south.zip",
    "docsouth:library-southern-literature.zip": "https://docsouth.unc.edu/full-text/library-southern-literature.zip",
    "docsouth:na-slave-narratives.zip": "https://docsouth.unc.edu/full-text/na-slave-narratives.zip",
    "ebible:eng-kjv_vpl.zip": "https://ebible.org/Scriptures/eng-kjv_vpl.zip",
    "ebible:eng-kjv_readaloud.zip": "https://ebible.org/Scriptures/eng-kjv_readaloud.zip",
    "wright:wright_tei.zip(media)": "https://media.githubusercontent.com/media/iulibdcs/Wright-American-Fiction/master/wright_tei.zip",
}
# Internet Archive items, chosen by advancedsearch queries recorded in results/period_corpora.md.
IA = {
    "revised_code": ["the-revised-code-of-the-laws-of-virginia-1819"],
    "webb_monitor": ["the-freemasons-monitor-or-illuistrations-of-masonry-1797",
                     "bim_eighteenth-century_the-freemasons-monitor_royal-arch-mason_1797",
                     "freemasonsmonit00webbgoog", "freemasonsmonit01webbgoog", "freemasonsmonit02webbgoog"],
    "ahiman_rezon": ["ahimanrezonabrid00derm", "Ahiman_Rezon_1794", "trueahimanrezon00dermgoog", "ahimanrezonmason00free",
                     "freemasonslibra00colegoog", "ahimanrezonconta00free"],
    "kjv_ocr": ["holybiblecontai30unkngoog", "holybiblecontain1816newy"],
    "almanacs": ["virginianorthcar00amer", "maddox1819rvadirectory", "confederatealman00lync", "27718926.3844.emory.edu",
                 "almanacannualdia00lync", "warrockrichardso1892unse"],
    "lynchburg": [],  # filled from probe/ia_lynchburg_search.json (publisher contains "Lynchburg", 1820-1890)
}
IA_YEARS = {  # imprint year (from the IA metadata / title page), for the targeted items
    "the-revised-code-of-the-laws-of-virginia-1819": "1819 (Richmond)",
    "the-freemasons-monitor-or-illuistrations-of-masonry-1797": "1797 (first edition; place per scan)",
    "bim_eighteenth-century_the-freemasons-monitor_royal-arch-mason_1797": "1797 (same edition, ECCO-derived image set)",
    "freemasonsmonit00webbgoog": "1808 (IA publisher: Henry Cushing)", "freemasonsmonit01webbgoog": "1818 (IA publisher: Cushing and Appleton)",
    "freemasonsmonit02webbgoog": "1818 (IA publisher: Flagg and Gould, printers)", "ahimanrezonabrid00derm": "1783 (Philadelphia, Hall & Sellers)",
    "Ahiman_Rezon_1794": "1794 (place not in metadata)", "trueahimanrezon00dermgoog": "1805 (IA publisher: Southwick & Hardcastle)",
    "ahimanrezonmason00free": "1805 (Newbern NC)", "freemasonslibra00colegoog": "1817 (IA publisher: Edes)",
    "ahimanrezonconta00free": "1825 (Philadelphia)", "holybiblecontai30unkngoog": "1813 (Philadelphia, Carey)",
    "holybiblecontain1816newy": "1816 (New York, Collins; with Apocrypha)", "virginianorthcar00amer": "1800 (Petersburg: Ross & Douglas; for 1801)",
    "maddox1819rvadirectory": "1819 (Richmond)", "confederatealman00lync": "1862 (Lynchburg)",
    "27718926.3844.emory.edu": "1862 (Lynchburg; for 1863)", "almanacannualdia00lync": "1863 (Lynchburg; for 1864)",
    "warrockrichardso1892unse": "1878- serial (Richmond; bound run, identifier says 1892; years to be read from the scan)",
}
_last = {}


def _get(url, head=False, insecure=False, tries=4):
    """_get_once with retries for dropped connections (this proxy sometimes closes them); HTTP
    errors such as 404 are raised at once."""
    import http.client
    for k in range(tries):
        try:
            return _get_once(url, head, insecure)
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError):
            if k == tries - 1:
                raise
            time.sleep(10 * (k + 1))


def _get_once(url, head=False, insecure=False):
    host = urllib.parse.urlparse(url).netloc
    wait = GAP - (time.time() - _last.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, method="HEAD" if head else "GET", headers={"User-Agent": UA})
    ctx = None
    if insecure:  # DocSouth's certificate chain does not verify from this sandbox; HEAD only
        import ssl
        ctx = ssl._create_unverified_context()
    try:
        with urllib.request.urlopen(req, timeout=60, context=ctx) as r:
            out = (r.status, dict(r.headers), b"" if head else r.read())
    finally:
        _last[host] = time.time()
    return out


def _cache(name, fetch):
    p = PROBE / name
    if p.exists():
        return p.read_bytes()
    data = fetch()
    PROBE.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return data


def box_items(html):
    """Box shared-folder page -> [{"id", "name", "size", "ext", "date"}] from its embedded JSON."""
    m = re.search(r"Box\.postStreamData\s*=\s*(\{.*?\});\s*</script>", html, re.S)
    if not m:
        return []
    d = json.loads(m.group(1))
    out, seen = [], set()

    def walk(o):
        if isinstance(o, dict):
            if "typedID" in o and "name" in o and o["typedID"] not in seen:
                seen.add(o["typedID"])
                out.append({"id": o["typedID"], "name": o["name"], "size": o.get("itemSize"),
                            "ext": o.get("extension"), "date": o.get("date")})
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(d)
    return out


def box_download_url(share, file_id):
    return f"https://app.box.com/index.php?rm=box_download_shared_file&shared_name={share}&file_id={file_id}"


def probe():
    """Fetch (or read from cache) every listing / metadata response the manifest needs."""
    res = {"box": {}, "lfs": {}, "head": {}, "ia": {}}
    for coll, (share, folders) in BOX.items():
        for lab, fid in folders.items():
            url = f"https://app.box.com/s/{share}" + (f"/folder/{fid}" if fid else "")
            html = _cache(f"box_{coll}_{lab}.html", lambda u=url: _get(u)[2]).decode("utf-8", "replace")
            res["box"][f"{coll}/{lab}"] = {"url": url, "share": share, "items": box_items(html)}
    for name, url in LFS.items():
        txt = _cache(f"lfs_{name}.txt", lambda u=url: _get(u)[2]).decode()
        m1, m2 = re.search(r"oid sha256:([0-9a-f]+)", txt), re.search(r"size (\d+)", txt)
        res["lfs"][name] = {"pointer_url": url, "sha256": m1.group(1) if m1 else None, "size": int(m2.group(1)) if m2 else None}
    for key, url in HEADS.items():
        def fetch(u=url, k=key):
            st, h, _ = _get(u, head=True, insecure=k.startswith("docsouth"))
            return json.dumps({"status": st, "content-length": h.get("Content-Length"),
                               "last-modified": h.get("Last-Modified"), "content-type": h.get("Content-Type")}).encode()
        res["head"][key] = dict(json.loads(_cache("head_" + re.sub(r"[^\w.-]", "_", key) + ".json", fetch)), url=url)
    q = ('mediatype:texts AND (publisher:lynchburg) AND year:[1820 TO 1890]')
    surl = ("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(
        [("q", q)] + [("fl[]", f) for f in ("identifier", "title", "date", "year", "publisher", "imagecount")]
        + [("rows", "100"), ("output", "json"), ("sort[]", "year asc")]))
    lyn = json.loads(_cache("ia_lynchburg_search.json", lambda: _get(surl)[2]))
    docs = lyn["response"]["docs"] if "response" in lyn else lyn
    IA["lynchburg"] = [d["identifier"] for d in docs]
    res["ia_search"] = {"lynchburg": {"query": q, "docs": docs}}
    for group, ids in IA.items():
        for i in ids:
            data = _cache(f"ia_{i}.json", lambda i=i: _get(f"https://archive.org/metadata/{i}/files")[2])
            try:
                files = json.loads(data).get("result", [])
            except ValueError:
                files = []
            res["ia"][i] = {"group": group, "files": {f["name"]: {"size": int(f.get("size", 0) or 0), "md5": f.get("md5"),
                                                                   "format": f.get("format")} for f in files}}
    (PROBE / "probe_summary.json").write_text(json.dumps(res, indent=1))
    return res


# ------------------------------------------------------------------------------------- H097 (widened approval)
# Ledger H097: targeted period documents named in prior work that may be missing from Gutenberg
# (2026-12-04, what is needed to complete the plan").
H097_IA = {
    "wirt": [("sketchesoflifechara00wirt", "Wirt, Sketches of the Life and Character of Patrick Henry, Philadelphia 1817"),
             ("sketcheslifeand07wirtgoog", "Wirt, Sketches ... Patrick Henry, 1817 (second scan, A5 copy)"),
             ("sketchesoflifech00wirt3", "Wirt, Sketches ... Patrick Henry, 1818 edition"),
             ("lettersbritishs04wirtgoog", "Wirt, The Letters of the British Spy, Richmond: Samuel Pleasants 1805"),
             ("lettersbritishs00wirtgoog", "Wirt, The Letters of the British Spy, Baltimore: F. Lucas 1813")],
    "jefferson_1822": [("earlyhistoryofun00cabe", "Early History of the University of Virginia (Jefferson-Cabell letters, with the "
                                                   "Rector and Visitors' reports incl. 1822), Richmond 1856")],
    "spellers": [("americanspelling00webs", "Webster, The American Spelling Book, Hartford: Hudson & Goodwin 1809"),
                 ("americanspellin00websgoog", "Webster, The American Spelling Book, Websters and Skinners 1822")],
    "geographies": [("geographymadeeas00mors", "Morse, Geography Made Easy, Boston: Thomas & Andrews 1804"),
                    ("geographymadeeas00morsiala", "Morse, Geography Made Easy, Boston 1813"),
                    ("americanuniversa01mors", "Morse, The American Universal Geography, vol. 1, Boston 1812"),
                    ("americanuniversa02mors", "Morse, The American Universal Geography, vol. 2, Boston 1812")],
    "almanacs": [("farmersalmanackc00thom", "Thomas, The Farmers' Almanack for 1825/26, Boston: Richardson and Lord"),
                 ("newenglandfarme00unkngoog", "The New England Farmer's Almanac (bound run from 1823), Boston: Russell")],
    "masonic": [("asystemspeculat00towngoog", "Town, A System of Speculative Masonry, Salem NY 1818"),
                ("masonicconstitu00kentgoog", "Masonic Constitutions, or Illustrations of Masonry (Kentucky), Worsley & Smith 1818"),
                ("truemasonicchart00cros", "Cross, The True Masonic Chart, New Haven 1826 (first edition 1819)"),
                ("illustrationsofm00morg", "Morgan, Illustrations of Masonry, 1826")],
}


def avalon_urls():
    """The 338 Avalon Project documents searched by ashtonwallen (their data-manifest.csv names each
    as avalon_<century>_<page stem>); -> {url: stem}."""
    import csv as _csv
    out = {}
    with open(PROBE / "ashtonwallen_data-manifest.csv", encoding="utf-8") as f:
        for r in _csv.DictReader(f):
            m = re.match(r"data/corpus/extra/avalon_(\d+th)_(.+)\.txt$", r["path"])
            if m:
                out[f"https://avalon.law.yale.edu/{m.group(1)}_century/{m.group(2)}.asp"] = m.group(0)
    return out


def probe_h097():
    res = {"ia": {}, "avalon": {}}
    for grp, items in H097_IA.items():
        for i, label in items:
            data = _cache(f"ia_{i}.json", lambda i=i: _get(f"https://archive.org/metadata/{i}/files")[2])
            try:
                files = json.loads(data).get("result", [])
            except ValueError:
                files = []
            res["ia"][i] = {"group": grp, "label": label,
                            "files": {f["name"]: {"size": int(f.get("size", 0) or 0), "md5": f.get("md5")} for f in files}}
    for url, stem in avalon_urls().items():
        def fetch(u=url):
            err = None
            for v in (u, u[:-4] + ".htm", u[:-4] + ".html"):
                try:
                    st, h, _ = _get(v, head=True)
                    return json.dumps({"status": st, "url": v, "content-length": h.get("Content-Length"),
                                       "last-modified": h.get("Last-Modified")}).encode()
                except Exception as ex:  # noqa: BLE001
                    err = {"status": getattr(ex, "code", None), "error": repr(ex)[:200]}
                    if err["status"] != 404:
                        break
            return json.dumps(err).encode()
        key = "avalon_" + re.sub(r"[^\w.-]", "_", url.split("yale.edu/")[1])
        res["avalon"][url] = json.loads(_cache(key + ".json", fetch)) | {"stem": stem}
    (PROBE / "probe_h097.json").write_text(json.dumps(res, indent=1))
    return res


def h097_rows(res):
    rows = []
    for i, d in res["ia"].items():
        files = d["files"]
        txt = [n for n in files if n.endswith("_djvu.txt")]
        if not txt:
            continue
        f = files[txt[0]]
        rows.append(_row(source="H097 targeted (Internet Archive)", item_or_bundle=f"{d['group']}: {d['label']} [{i}]",
                         url=f"https://archive.org/download/{i}/{urllib.parse.quote(txt[0])}", filename=f"h097/ia/{i}/{txt[0]}",
                         format="djvu.txt", exact_size_bytes=f["size"], size_source=f"archive.org metadata API (md5 {f['md5']}) 2026-12-04",
                         text_quality=TEXTQ["ia"], words_est=f"~{f['size'] // 6:,}", date_range=re.findall(r"1[78]\d\d", d["label"])[0] if re.findall(r"1[78]\d\d", d["label"]) else "-",
                         terms_notes="REC=H097. " + IA_TERMS + ". Not in GUTINDEX (checked 2026-12-04)."))
    for url0, h in res["avalon"].items():
        if h.get("status") != 200 or not h.get("content-length"):
            continue
        url = h.get("url", url0)
        rows.append(_row(source="H097 targeted (Avalon Project)", item_or_bundle=f"Avalon document {h['stem'].split('/')[-1][:-4]}",
                         url=url, filename="h097/avalon/" + url.split("yale.edu/")[1].replace("/", "__"), format="html",
                         exact_size_bytes=h["content-length"], size_source="HTTP HEAD Content-Length 2026-12-04",
                         text_quality="hand-transcribed HTML (Yale Avalon Project)", words_est="~2-20k each",
                         date_range="17th-19th c. (list: ashtonwallen's 338 documents)",
                         terms_notes="REC=H097. Avalon Project (Yale Law School), no robots.txt restrictions; one page at a time, >= 2 s apart."))
    return rows


# ------------------------------------------------------------------------------------- manifest rows
TCP_TERMS = ("TCP: public domain, no use restrictions, attribution suggested (textpartnership.net FAQ); Box public share, "
             "no stated rate limit; 'substantial transfers should not be undertaken casually' -> one file at a time, resumable (Range ok)")
IA_TERMS = ("Internet Archive item, pre-1927 US imprint (public domain); robots.txt allows /download; one file at a time, >= 2 s apart")
TEXTQ = {
    "evans": "hand-keyed TEI P5 (TCP double-keyed, 99.995% target); soft hyphens marked (char:EOLhyphen); line breaks not recorded in prose; <l> for verse",
    "ecco": "hand-keyed TEI P5 (TCP), same conventions as Evans",
    "eebo": "hand-keyed TEI P5 (TCP), same conventions",
    "wright": "TEI P5 from OCR: ~1/3 proofread and fully encoded, rest unedited OCR (IU catalog: 1,004 edited / 1,883 unedited; another count 424 / 2,463)",
    "docsouth": "transcribed and proofread TEI + plain text (DocSouth editorial practice); page breaks marked",
    "ia": "uncorrected OCR (_djvu.txt = text by line; _djvu.xml = lines and pages with coordinates)",
    "ebible": "exact transcription of the 1769 Oxford KJV text, one verse per line, with Apocrypha",
}


def _row(**kw):
    return {c: str(kw.get(c, "")) for c in COLUMNS}


def build_rows(res):
    rows = []
    # ---- Evans-TCP
    share = BOX["evans"][0]
    p5 = {x["name"]: x for x in res["box"]["evans/P5_XML_OXF"]["items"] if x["ext"] == "zip"}
    root = {x["name"]: x for x in res["box"]["evans/root"]["items"]}
    for nm in ("N0.zip", "N1.zip", "N2.zip", "N3.zip"):
        x = p5[nm]
        rows.append(_row(source="Evans-TCP", item_or_bundle=f"P5 TEI bundle {nm[:-4]} (texts N{nm[1]}xxxx)",
                         url=box_download_url(share, x["id"]), filename=f"evans_P5/{nm}", format="zip of TEI P5 XML",
                         exact_size_bytes=x["size"], size_source="Box folder listing (itemSize) 2026-12-04; HEAD of N3.zip matched",
                         text_quality=TEXTQ["evans"], words_est="~100M for all 4 (4,977 texts)", date_range="1639-1800 (100% pre-1886)",
                         terms_notes="REC=fetch-1. " + TCP_TERMS))
    for nm, why in (("TCP-readme.txt", "TCP distribution readme"), ("TCP_chars.html", "TCP character table (conventions)"),
                    ("evans_pub_dates.txt", "publication dates per text"), ("evnsdat_all.sgm", "bibliographic records (titles, Evans nos.) for de-duplication")):
        x = root[nm]
        rows.append(_row(source="Evans-TCP", item_or_bundle=why, url=box_download_url(share, x["id"]), filename=f"evans_P5/{nm}",
                         format=x["ext"], exact_size_bytes=x["size"], size_source="Box folder listing 2026-12-04",
                         text_quality="metadata", words_est="-", date_range="-", terms_notes="REC=fetch-1 (metadata). " + TCP_TERMS))
    p4 = {x["name"]: x for x in res["box"]["evans/P4_XML_TCP"]["items"] if x["ext"] == "zip"}
    for nm, x in sorted(p4.items()):
        rows.append(_row(source="Evans-TCP", item_or_bundle=f"P4 XML bundle {nm[:-4]} (alternative encoding)",
                         url=box_download_url(share, x["id"]), filename=f"evans_P4/{nm}", format="zip of TCP P4 XML",
                         exact_size_bytes=x["size"], size_source="Box folder listing 2026-12-04",
                         text_quality=TEXTQ["evans"] if nm != "unedited.zip" else "keyed but never proofed (TCP 'unedited')",
                         words_est="same texts as P5" if nm != "unedited.zip" else "~2M (est.)", date_range="1639-1800",
                         terms_notes="REC=skip (P5 holds the same edited texts; unedited.zip only if phase 2 wants unproofed extras). " + TCP_TERMS))
    # ---- ECCO-TCP
    share = BOX["ecco"][0]
    x = [i for i in res["box"]["ecco/p5"]["items"] if i["ext"] == "zip"][0]
    rows.append(_row(source="ECCO-TCP", item_or_bundle="P5 TEI, all released texts (2,473 edited; TCP)", url=box_download_url(share, x["id"]),
                     filename=f"ecco_P5/{x['name']}", format="zip of TEI P5 XML", exact_size_bytes=x["size"],
                     size_source="Box folder listing 2026-12-04", text_quality=TEXTQ["ecco"], words_est="~75M",
                     date_range="1701-1800 (100% pre-1886)",
                     terms_notes="REC=fetch-2. Mostly British imprints; " + TCP_TERMS))
    x = {i["name"]: i for i in res["box"]["ecco/root"]["items"]}["ecco_edited_dat.sgm"]
    rows.append(_row(source="ECCO-TCP", item_or_bundle="bibliographic records of edited texts", url=box_download_url(share, x["id"]),
                     filename="ecco_P5/ecco_edited_dat.sgm", format="sgm", exact_size_bytes=x["size"], size_source="Box folder listing 2026-12-04",
                     text_quality="metadata", words_est="-", date_range="-", terms_notes="REC=fetch-2 (metadata). " + TCP_TERMS))
    # ---- EEBO-TCP phase 1 (low value: pre-1700)
    share = BOX["eebo"][0]
    for x in sorted((i for i in res["box"]["eebo/eebo_phase1_P5"]["items"] if i["ext"] == "zip"), key=lambda i: i["name"]):
        rows.append(_row(source="EEBO-TCP phase 1", item_or_bundle=f"P5 TEI bundle {x['name'][:-4]}", url=box_download_url(share, x["id"]),
                         filename=f"eebo1_P5/{x['name']}", format="zip of TEI P5 XML", exact_size_bytes=x["size"],
                         size_source="Box folder listing 2026-12-04", text_quality=TEXTQ["eebo"], words_est="~700M for phase 1 (25,368 texts)",
                         date_range="1473-1700 (100% pre-1886)",
                         terms_notes="REC=skip: pre-1700 English books are an unlikely key for an 1820s/1880s Virginian; 1.84 GB. " + TCP_TERMS))
    ph2 = {i["name"]: i for i in res["box"]["eebo/root"]["items"]}.get("eebo_phase2")
    if ph2:
        rows.append(_row(source="EEBO-TCP phase 2", item_or_bundle="whole phase 2 folder (~40,000 texts)", url=res["box"]["eebo/root"]["url"],
                         filename="-", format="zips of SGML/P4 (no P5 for phase 2)", exact_size_bytes=ph2["size"],
                         size_source="Box folder listing (folder total) 2026-12-04", text_quality=TEXTQ["eebo"], words_est="~1B",
                         date_range="1473-1700", terms_notes="REC=skip (pre-1700). " + TCP_TERMS))
    # ---- Wright American Fiction
    for nm, rec in (("wright_tei.zip", "REC=fetch-3"), ("wright_text.zip", "REC=skip (same texts; TEI keeps notes/front apart)")):
        x = res["lfs"][nm]
        rows.append(_row(source="Wright American Fiction 1851-1875", item_or_bundle=nm.replace(".zip", "") + " (2,887 volumes)",
                         url=f"https://media.githubusercontent.com/media/iulibdcs/Wright-American-Fiction/master/{nm}",
                         filename=f"wright/{nm}", format="zip of TEI P5" if "tei" in nm else "zip of plain text",
                         exact_size_bytes=x["size"], size_source=f"Git LFS pointer (sha256 {x['sha256']}) 2026-12-04; media HEAD matched",
                         text_quality=TEXTQ["wright"], words_est="~260M (est.)", date_range="1851-1875 (100% pre-1886)",
                         terms_notes=f"{rec}. Public domain per repository README (iulibdcs/Wright-American-Fiction); Git LFS bandwidth counts against the repo owner's quota: fetch once"))
    # ---- DocSouth
    for key, h in res["head"].items():
        if not key.startswith("docsouth:"):
            continue
        nm = key.split(":", 1)[1]
        rows.append(_row(source="Documenting the American South (UNC)", item_or_bundle=nm[:-4].replace("-", " "), url=h["url"],
                         filename=f"docsouth/{nm}", format="zip (BagIt: TEI XML + plain text + TOC csv)",
                         exact_size_bytes=h["content-length"], size_source=f"HTTP HEAD Content-Length 2026-12-04 (Last-Modified {h['last-modified']})",
                         text_quality=TEXTQ["docsouth"], words_est="~5-25M per collection (est.)",
                         date_range="18th c.-1920s; pre-1886 share ~60% (est.; exact from TOC csv)",
                         terms_notes=("REC=fetch-2. 'for use without restriction', credit UNC-Chapel Hill (docsouth.unc.edu/docsouthdata); "
                                      "site archived 3/30/26; TLS chain fails verification from this sandbox (HEAD done unverified): fetch "
                                      "needs a verified route or checksum comparison")))
    # ---- KJV exact text
    h = res["head"]["ebible:eng-kjv_vpl.zip"]
    rows.append(_row(source="KJV (exact, verse-structured)", item_or_bundle="eng-kjv VPL: 1769 KJV + Apocrypha, one verse per line",
                     url=h["url"], filename="kjv/eng-kjv_vpl.zip", format="zip (VPL text + SQL)", exact_size_bytes=h["content-length"],
                     size_source=f"HTTP HEAD 2026-12-04 (Last-Modified {h['last-modified']})", text_quality=TEXTQ["ebible"],
                     words_est="~0.95M", date_range="1769 text (period Bibles reprint it)",
                     terms_notes="REC=fetch-2 (adds the Apocrypha, printed in many 1810-22 American Bibles). Public domain (ebible.org)"))
    rows.append(_row(source="KJV (exact, verse-structured)", item_or_bundle="Project Gutenberg #10 KJV (OT+NT, 31,102 verses)",
                     url="local: data/corpus/gutenberg/pg10.txt", filename="data/corpus/gutenberg/pg10.txt", format="plain text",
                     exact_size_bytes=(ROOT / "data/corpus/gutenberg/pg10.txt").stat().st_size, size_source="local file (no download)",
                     text_quality="exact 1769 text with c:v markers", words_est="0.79M", date_range="1769 text",
                     terms_notes="REC=use-local: verse scans of the canon need no download"))
    # ---- Internet Archive items
    notes = {
        "revised_code": "Revised Code of the Laws of Virginia (1819); sections give entry-initial and restart-per-section rules",
        "webb_monitor": "Webb's Freemason's Monitor",
        "ahiman_rezon": "Ahiman Rezon (Masonic constitutions)",
        "kjv_ocr": "American KJV Bible printing (OCR) - edition check / second copy only",
        "almanacs": "Virginia almanac",
        "lynchburg": "Lynchburg imprint 1828-1889 (publisher field 'Lynchburg')",
    }
    with_xml = {"revised_code", "webb_monitor", "ahiman_rezon", "almanacs"}
    seen_titles = {}
    for d in res["ia_search"]["lynchburg"]["docs"]:
        seen_titles[d["identifier"]] = d
    for group, ids in IA.items():
        if group == "lynchburg" and not ids:
            ids = [d["identifier"] for d in res["ia_search"]["lynchburg"]["docs"]]
        for i in ids:
            files = res["ia"].get(i, {}).get("files", {})
            txt = [n for n in files if n.endswith("_djvu.txt")]
            xml = [n for n in files if n.endswith("_djvu.xml")]
            meta = seen_titles.get(i, {})
            year = meta.get("year") or IA_YEARS.get(i, "")
            if not txt:
                continue
            want = [(txt[0], "_djvu.txt")]
            if group in with_xml and xml:
                want.append((xml[0], "_djvu.xml"))
            for fn, kind in want:
                f = files[fn]
                rec = {"revised_code": "REC=fetch-2", "webb_monitor": "REC=fetch-2", "ahiman_rezon": "REC=fetch-2",
                       "almanacs": "REC=fetch-2", "lynchburg": "REC=fetch-2", "kjv_ocr": "REC=fetch-3"}[group]
                dup = ""
                if group == "lynchburg" and meta:
                    t0 = str(meta.get("title", ""))[:40]
                    same = [k for k, v in seen_titles.items() if k != i and str(v.get("title", ""))[:40] == t0]
                    if same:
                        dup = f" Duplicate scan of the same title ({', '.join(same)}): a second copy for rule A5."
                rows.append(_row(source="Internet Archive (targeted)", item_or_bundle=f"{notes[group]}: {i}" + (f" ({year})" if year else ""),
                                 url=f"https://archive.org/download/{i}/{urllib.parse.quote(fn)}", filename=f"ia/{i}/{fn}",
                                 format=kind[1:], exact_size_bytes=f["size"], size_source=f"archive.org metadata API (md5 {f.get('md5')}) 2026-12-04",
                                 text_quality=TEXTQ["ia"], words_est=(f"~{f['size'] // 6:,}" if kind == "_djvu.txt" else "(layout of the same words)"),
                                 date_range=str(year) or "-", terms_notes=rec + ". " + IA_TERMS + "." + dup))
    # ---- not reachable in bulk
    rows.append(_row(source="Making of America (Michigan)", item_or_bundle="~10,000 books + 50,000 journal articles, 1850-1877",
                     url="https://quod.lib.umich.edu/m/moagrp/ ; bulk only via HathiTrust research datasets (request)",
                     filename="-", format="OCR text (HathiTrust)", exact_size_bytes="unknown", size_source="no listing available",
                     text_quality="uncorrected OCR", words_est="~1B (est.)", date_range="1850-1877 (100% pre-1886)",
                     terms_notes=("REC=blocked: quod.lib.umich.edu sits behind a Cloudflare bot challenge and its robots.txt disallows "
                                  "ClaudeBot/anthropic-ai (Content-Signal ai-train=no); bulk text needs a HathiTrust dataset request "
                                  "(HTRC services end Dec 2026), i.e. something only a person can arrange")))
    rows.append(_row(source="Making of America (Cornell)", item_or_bundle="267 monographs + >100,000 journal articles",
                     url="https://collections.library.cornell.edu/moa_new/ (moved to HathiTrust, March 2018)", filename="-",
                     format="OCR text (HathiTrust)", exact_size_bytes="unknown", size_source="no listing available",
                     text_quality="OCR (improved before the 2018 move)", words_est="~0.5B (est.)", date_range="1815-1900 (mostly pre-1886)",
                     terms_notes="REC=blocked: served only through HathiTrust; bulk needs a dataset request"))
    rows.append(_row(source="VEP SimpleText (TCP derivative)", item_or_bundle="vep_evans_tcp_origspell_v2_txt.zip (and ECCO/EEBO)",
                     url="https://pages.graphics.cs.wisc.edu/VEPHugo/VEPCorporaRelease/zips/vep_evans_tcp_origspell_v2_txt.zip",
                     filename="-", format="zip of plain text", exact_size_bytes="unavailable (HTTP 404 on 2026-12-04; page states 198 MB)",
                     size_source="HEAD 2026-12-04", text_quality="plain text derived from the same TCP XML (notes/front not separable)",
                     words_est="~100M", date_range="1639-1800",
                     terms_notes="REC=skip: link dead; derived from the TCP files (not an independent copy for A5); CC BY-NC-SA 4.0"))
    h = PROBE / "probe_h097.json"
    if h.exists():
        rows += h097_rows(json.loads(h.read_text()))
    return rows


def write_manifest(rows, path=MANIFEST):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\t".join(COLUMNS) + "\n")
        for r in rows:
            f.write("\t".join(r[c].replace("\t", " ").replace("\n", " ") for c in COLUMNS) + "\n")
    return path


def totals(rows):
    out = {}
    for r in rows:
        m = re.match(r"REC=([\w-]+)", r["terms_notes"])
        rec = m.group(1) if m else "?"
        try:
            sz = int(r["exact_size_bytes"])
        except ValueError:
            sz = None
        o = out.setdefault(rec, {"files": 0, "bytes": 0, "unknown_size": 0})
        o["files"] += 1
        if sz is None:
            o["unknown_size"] += 1
        else:
            o["bytes"] += sz
    by_source = {}
    for r in rows:
        m = re.match(r"REC=([\w-]+)", r["terms_notes"])
        k = (r["source"], m.group(1) if m else "?")
        try:
            sz = int(r["exact_size_bytes"])
        except ValueError:
            sz = 0
        b = by_source.setdefault(" | ".join(k), {"files": 0, "bytes": 0})
        b["files"] += 1
        b["bytes"] += sz
    return {"by_rec": out, "by_source": by_source}


def main(cmd):
    if cmd == "probe":
        res = probe()
        print(json.dumps({k: len(v) for k, v in res.items()}))
        return 0
    if cmd == "probe-h097":
        r = probe_h097()
        print(len(r["ia"]), "IA items;", sum(1 for v in r["avalon"].values() if v.get("status") == 200), "of", len(r["avalon"]), "Avalon pages ok")
        return 0
    if cmd == "manifest":
        res = json.loads((PROBE / "probe_summary.json").read_text())
        rows = build_rows(res)
        p = write_manifest(rows)
        t = totals(rows)
        print(p, len(rows), "rows")
        print(json.dumps(t, indent=1))
        (PROBE / "manifest_totals.json").write_text(json.dumps(t, indent=1))
        return 0
    raise SystemExit(cmd)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
