"""M8.13 (a), ledger H229: benchmark B3's reuse fingerprint against REAL genuine ciphers with known plaintext.

Phase 1 (no downloads): a metadata survey, the pre-registered test (PREREG below), parsers for the planned
sources, and controls on B2 and on simulated genuine / fabricated sequences. The test runs unchanged on real
specimens once the manifest is approved (data/raw/genuine_benchmarks.planned_manifest.tsv) and the files
are fetched into data/raw/genuine_benchmarks/.

    .venv/bin/python -m beale.genuine_benchmarks decode-meta   # DECODE metadata crawl (record pages only, >=1.5 s/req)
    .venv/bin/python -m beale.genuine_benchmarks selftest      # controls; writes results/genuine_benchmarks.json
    .venv/bin/python -m beale.genuine_benchmarks manifest      # writes data/raw/genuine_benchmarks.planned_manifest.tsv
    .venv/bin/python -m beale.genuine_benchmarks fetch         # phase 2, after approval: public rows only
    .venv/bin/python -I beale/genuine_benchmarks.py ingest     # raw files -> data/derived/m8_13/specimens/*.json
    .venv/bin/python -I beale/genuine_benchmarks.py score      # the pre-registered test on every specimen

Why a new statistic (see results/genuine_benchmarks.md §3)
---------------------------------------------------------
The fabrication model's decisive check is R1, the number of repeated consecutive pairs (B3: 2; genuine simulators
fitted to B2: about 30). Raw R1 cannot be compared across real ciphers, because it depends on how many distinct
symbols a cipher has and how skewed their use is. The primary statistic is therefore the PAIR EXCESS

    Z = (R1 - mean R1 over shuffles) / sd R1 over shuffles,

where the shuffles permute the window's own tokens (2,000 permutations). Z needs no plaintext and no key, so it
is computed the same way for B3, B1 part 2 and every real specimen. It is positive when the same pairs recur
more than the token frequencies alone imply (a genuine encoder repeating plaintext bigrams from the same part of
his key or table), about 0 for letter-free invention, and negative for an encoder who avoids repeating a pair.
B3: R1 = 2 against 4.1 +- 2.0 in shuffles (Z about -1); genuine B2: 47 against 19 +- 4 (Z about +7).

Value-based statistics (steps, drift, coverage of 1-99, digit crowding) are meaningful only when the numbers are
positions in a text (book ciphers). Real table ciphers assign numbers to letters arbitrarily, so those statistics
are computed and reported, flagged "not comparable", and never enter the decision.
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import ast  # noqa: E402
import hashlib  # noqa: E402
import html  # noqa: E402
import http.client  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import urllib.request  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT_DIR = ROOT / "data/derived/m8_13"
SPEC_DIR = OUT_DIR / "specimens"
RAW_DIR = ROOT / "data/raw/genuine_benchmarks"
MANIFEST = ROOT / "data/raw/genuine_benchmarks.planned_manifest.tsv"
OUT_JSON = ROOT / "results/genuine_benchmarks.json"
HR_CACHE = ROOT / "data/derived/human_random"  # read only: posterior-predictive sequences of M8.5
UA = "Mozilla/5.0 (compatible; research-metadata-check)"
DECODE = "https://de-crypt.org"

# ============================================================================ pre-registration
# Written 2026-12-04, before any real specimen was obtained or scored. Changes go in a dated list below.
L_LONG, L_SHORT = 618, 300          # window lengths: B3 whole; the common short length (messages >= 300 symbols)
NPERM = 2000                         # shuffles per window
BAND = (2 / 3, 3 / 2)                # homophony match: specimen distinct ratio within [2/3, 3/2] x the target's
MIN_SHUFFLE_MEAN = 1.0               # a window whose shuffle mean R1 < 1 carries no pair information -> excluded
N_MIN = 8                            # fewer matched real specimens -> "too few"
ALPHA = 0.01                         # acceptance rule's family-wise level
P_WITHIN = 0.10                      # >= 10% of matched real specimens at or below the target -> "within"
PRIMARY_CLASSES = ("homophonic", "nomenclator", "book_letter")   # letter-level genuine encodings
SECONDARY_CLASSES = ("word_code",)   # dictionary / book codes at word level: reported, never in the decision
PREREG = {
    "written": "2026-12-04",
    "before_any_real_specimen_scored": True,
    "primary_statistic": "pair excess Z = (R1 - shuffle mean) / shuffle sd on the FIRST window of length L "
                         "(L = 618 and L = 300) of every sequence, targets and specimens alike, 2,000 shuffles of "
                         "the window's own tokens. A first window with shuffle mean R1 < 1 is uninformative and "
                         "gives no value. (B3 at L = 300 is B3[0:300]; its second window is a sensitivity.)",
    "reference_set": "real specimens of class homophonic, nomenclator or book_letter, plaintext known, an "
                     "informative first window at L, distinct ratio of that window within [2/3, 3/2] x the "
                     "target's at the same L; one value per specimen",
    "primary_test": "B3 at L = 618 if >= 8 matched specimens, else B3 at L = 300. One-sided: is B3's Z below the "
                    "real genuine distribution?",
    "decision": {
        "outside": "N >= 8, no matched specimen has Z <= Z_B3, and the t prediction-interval p < 0.01 -> B3's "
                   "pair deficit is not reproduced by real genuine encoders; R1 stays diagnostic (H229 closed "
                   "against the 'not diagnostic' reading)",
        "within": "N >= 8 and >= 10% of matched specimens have Z <= Z_B3 -> real genuine encoders do produce "
                  "B3's pair deficit; the fabrication case must drop R1 and the reuse argument built on it",
        "intermediate": "anything else with N >= 8 (report both p values; no claim)",
        "too_few": "N < 8 matched specimens (report descriptively; no claim)",
    },
    "secondary": ["B1 part 2 (B1[206:], and B1[207:]) at L = 300 the same way; declared uninformative if its "
                  "shuffle mean R1 < 1",
                  "the same test with no homophony band (all primary-class specimens)",
                  "homophony-adjusted: OLS of Z on log distinct ratio over all primary-class specimens, B3's "
                  "one-sided t prediction p at its own ratio; only if N >= 15 and B3's ratio is inside the "
                  "specimens' range (no extrapolation); 'outside' if p < 0.01, 'within' if p >= 0.10",
                  "simulator calibration: real Z distribution vs the fitted genuine simulators' Z at matched L "
                  "(median and share below Z_B3), descriptive",
                  "fabrication-model held-out reuse statistics per specimen (top-10 share, singleton share, max "
                  "uses, reuse within 5, log median reuse gap) as percentiles, descriptive",
                  "value-based statistics (steps, serial correlation, coverage of 1-99, tens and last-digit chi2) "
                  "only for positional (book_letter) specimens; flagged not comparable otherwise"],
    "changes_after_registration": [
        "2026-12-05 (Amendment 1, parsers only; written and committed before any Z was computed on the corrected "
        "specimens): the parse reports failed the pre-registered by-eye check. (a) DECODE transcriptions write "
        "numbers dot-separated with '_' word marks, '[a/b]' alternative readings and untagged cleartext lines: "
        "parse_decode_v2 splits on '.', '_' and white space, takes the FIRST alternative of every '[a/b/...]', "
        "keeps uncertain '[x]' readings, strips marks (’ ‘ ' * ¬ ?), drops '#' lines, tagged and untagged "
        "cleartext, and keeps digit tokens only. (b) Z408's gist stores the cipher and plaintext as tuples: "
        "parse_z408_v2 reads tuple constants (ast, never executed). (c) Borg is transcribed one character per "
        "symbol: parse_borg reads every alphanumeric character outside '[...]' cleartext, '<...>' tags and '#' "
        "lines. (d) COP_master's su.se 'transcription' file is the decoded German text, not cipher: excluded. "
        "Statistic, windows, band, N_MIN, ALPHA, P_WITHIN and the decision rule are unchanged."],
}


def prereg_hash():
    blob = json.dumps({"PREREG": PREREG, "L": [L_LONG, L_SHORT], "NPERM": NPERM, "BAND": BAND,
                       "MIN_SHUFFLE_MEAN": MIN_SHUFFLE_MEAN, "N_MIN": N_MIN, "ALPHA": ALPHA,
                       "P_WITHIN": P_WITHIN, "classes": [PRIMARY_CLASSES, SECONDARY_CLASSES]}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


# ============================================================================ polite HTTP (metadata only)
_LAST = {}


def _get(url, method="GET", min_gap=1.5, timeout=60, tries=3):
    """One request, at least `min_gap` s after the previous request to the same host. Pages and HEAD only."""
    host = url.split("/")[2]
    for attempt in range(tries):
        wait = _LAST.get(host, 0) + min_gap * (1 + 2 * attempt) - time.time()
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read() if method == "GET" else b""
                return r.status, dict(r.headers), body
        except http.client.IncompleteRead:
            if attempt == tries - 1:
                raise
        finally:
            _LAST[host] = time.time()


def _txt(x):
    s = html.unescape(re.sub(r"<[^>]+>", " ", x))
    return re.sub(r"\s+", " ", s).strip()


# ============================================================================ DECODE metadata survey
def decode_list(query):
    """All rows of a DECODE RecordsList search (the 'export' flag returns every row on one page)."""
    st, _, body = _get(f"{DECODE}/decrypt-web/RecordsList?cmd=search&{query}&export=csv", timeout=120)
    t = body.decode("utf-8", "replace")
    rows = []
    for r in re.findall(r"<tr (?:class=\"ew-table-alt-row\"|)\s*[^>]*>(.*?)</tr>", t, flags=re.S):
        cells = [_txt(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)]
        if len(cells) >= 8 and cells[0].isdigit():
            rows.append({"id": int(cells[0]), "location_name": cells[1], "dates": cells[2], "authors": cells[3],
                         "languages": cells[4], "record_type": cells[5], "status": cells[6], "pages": cells[7]})
    return rows


_VIEW_FIELDS = ["Name", "Status", "Symbol Set", "Cipher Type", "Cipher Type (notes)", "Symbol Sets (notes)",
                "No. of Pages", "Inline Cleartext", "Inline Plaintext", "Cleartext Language", "Plaintext Language",
                "Available Documents", "Access Mode", "Start Year"]


def decode_view(rid):
    """Metadata of one DECODE record (the public view page; no files are fetched)."""
    st, _, body = _get(f"{DECODE}/decrypt-web/RecordsView/{rid}?showdetail=")
    t = body.decode("utf-8", "replace")
    docs = [{"file": f, "label": _txt(lbl)} for f, lbl in
            re.findall(r"<a href='/decrypt-custom/filesrv/\?file=(DOC_[^']+)'>.*?<p>(.*?)</p>", t, flags=re.S)]
    s = re.sub(r"<script.*?</script>", "", t, flags=re.S)
    lines = [x.strip() for x in html.unescape(re.sub(r"<[^>]+>", "\n", s)).split("\n") if x.strip()]
    meta = {}
    for i, x in enumerate(lines[:-1]):   # "Field\nValue" pairs; the detail block comes last and wins
        key = x
        if key == "Language" and i > 0 and lines[i - 1] in ("Cleartext", "Plaintext"):
            key = lines[i - 1] + " Language"
        if key in _VIEW_FIELDS:
            nxt = lines[i + 1]
            meta[key] = "" if nxt in _VIEW_FIELDS else nxt
    meta["documents"] = docs
    meta["id"] = rid
    meta["additional_information"] = ""
    m = re.search(r"Additional Information\s*</[^>]+>\s*(.*?)(?:Created by:|</main>)", t, flags=re.S)
    if m:
        meta["additional_information"] = _txt(m.group(1))[:600]
    return meta


def decode_meta(statuses=("Decrypted", "Partially decrypted")):
    """Survey: every DECODE cipher record with a transcription document, then the view page of each decrypted or
    partially decrypted one. Writes data/derived/m8_13/decode_meta.json (resumable)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_p = OUT_DIR / "decode_meta.json"
    state = json.loads(out_p.read_text()) if out_p.exists() else {}
    if "list_with_transcription" not in state:
        q = "x_record_type=1&z_record_type=%3D&x_document_types%5B%5D=7&z_document_types=LIKE"
        state["list_query"] = q
        state["list_with_transcription"] = decode_list(q)
        state["retrieved"] = time.strftime("%Y-%m-%d")
        out_p.write_text(json.dumps(state, indent=1))
    views = state.setdefault("views", {})
    todo = [r["id"] for r in state["list_with_transcription"] if r["status"] in statuses and
            (str(r["id"]) not in views or "error" in views[str(r["id"])])]
    print(f"{len(todo)} record views to fetch", flush=True)
    for j, rid in enumerate(todo):
        try:
            views[str(rid)] = decode_view(rid)
        except Exception as e:  # keep going; record the failure
            views[str(rid)] = {"id": rid, "error": repr(e)}
        if j % 20 == 19 or j == len(todo) - 1:
            out_p.write_text(json.dumps(state, indent=1))
            print(f"  {j + 1}/{len(todo)}", flush=True)
    return state


def decode_file_head(fname):
    """HEAD of one DECODE document. Without an account the server answers 200 with 'forbidden.png' (17,947 bytes)
    instead of the file, so this only tells whether a file is public."""
    st, h, _ = _get(f"{DECODE}/decrypt-custom/filesrv/?file={fname}", method="HEAD")
    cd = h.get("Content-Disposition", "")
    return {"status": st, "public": "forbidden.png" not in cd, "length": int(h.get("Content-Length", -1)),
            "content_disposition": cd}


# ============================================================================ manifest (phase 1)
MANIFEST_COLS = ["specimen_id", "source", "item", "url", "filename", "format", "exact_size_bytes", "size_source",
                 "class", "parser", "symbol_set", "plaintext", "messages_ge300", "symbols_est", "licence_terms", "rec",
                 "notes"]
SU = "https://www.su.se/download/"
STATIC_ROWS = [
    # Copiale (Knight, Megyesi & Schaefer 2011), Stockholm University project page
    ["COP_main", "Copiale cipher (Stockholm Univ.)", "main manuscript, transcription", SU +
     "18.4347052c19c47d1ff802df4/1771944422949/copiale-transcription%20(1).txt", "copiale/copiale-transcription.txt",
     "text", 242736, "HEAD 2026-12-04", "homophonic", "copiale", "graphic+alpha (~90 symbols)", "yes (whole)", 1,
     "~75,000", "none stated on the project page (academic release)", "fetch-1",
     "German plaintext; homophonic letters + a few logograms; one specimen, windows of 618/300"],
    ["COP_main_pt", "Copiale cipher (Stockholm Univ.)", "main manuscript, deciphered German", SU +
     "18.4347052c19c47d1ff802df0/1771943955387/copiale-deciphered.txt", "copiale/copiale-deciphered.txt", "text",
     89504, "HEAD 2026-12-04", "homophonic", "none (plaintext)", "", "is the plaintext", 0, "", "as above",
     "fetch-1", "confirms genuineness and class; not aligned symbol-by-symbol"],
    ["COP_master", "Copiale cipher (Stockholm Univ.)", "Wolfenbuettel masters' documents, transliteration", SU +
     "18.4347052c19c47d1ff802df6/1771944938612/copiale-master-transcription.txt",
     "copiale/copiale-master-transcription.txt", "text", 10927, "HEAD 2026-12-04", "homophonic", "copiale",
     "graphic+alpha", "yes", 1, "~3,000 (est.)", "as above", "fetch-1", "same cipher family, separate document"],
    ["COP_master_pt", "Copiale cipher (Stockholm Univ.)", "masters' documents, deciphered", SU +
     "18.4347052c19c47d1ff802df8/1771944998723/copiale-master-deciphered.txt",
     "copiale/copiale-master-deciphered.txt", "text", 9013, "HEAD 2026-12-04", "homophonic", "none (plaintext)", "",
     "is the plaintext", 0, "", "as above", "fetch-1", ""],
    ["COP_extra", "Copiale cipher (Stockholm Univ.)", "Oculists' rituals (uncorrected), transcription", SU +
     "18.4347052c19c47d1ff802dfa/1771945053759/copiale-extra-transcription.txt",
     "copiale/copiale-extra-transcription.txt", "text", 10116, "HEAD 2026-12-04", "homophonic", "copiale",
     "graphic+alpha", "yes", 1, "~3,000 (est.)", "as above", "fetch-1", "uncorrected transcription"],
    ["COP_extra_pt", "Copiale cipher (Stockholm Univ.)", "Oculists' rituals, deciphered", SU +
     "18.4347052c19c47d1ff802dfc/1771945102563/copiale-extra-deciphered.txt",
     "copiale/copiale-extra-deciphered.txt", "text", 4298, "HEAD 2026-12-04", "homophonic", "none (plaintext)", "",
     "is the plaintext", 0, "", "as above", "fetch-1", ""],
    ["Z408", "Zodiac 408 (1969), gist by K. Gorman", "ciphertext + plaintext as string constants in z408.py",
     "https://gist.githubusercontent.com/kylebgorman/5d1ca713b7e288f89db8ef174347b7be/raw/"
     "74b446ace9fa883756fa14deac8051f2e292918c/z408.py", "z408/z408.py", "python source (parsed with ast, never run)",
     11656, "HEAD 2026-12-04 (gist API size agrees)", "homophonic", "z408", "graphic (54 symbols)",
     "yes (aligned)", 1, "408", "no license stated (gist); the cipher itself is a public record", "fetch-1",
     "the only aligned specimen: allows the letter-conditional null"],
    ["BORG", "Borg cipher (Vatican, MSS Borg.lat.898)", "transcription ff. 1r-204v", SU +
     "18.6856063019d24ef3ecb1117/1774944956220/transcription-0001r-0204v.txt", "borg/transcription-0001r-0204v.txt",
     "text", 166508, "HEAD 2026-12-04", "homophonic", "decode", "graphic+alpha (34 symbols)", "yes", 1, "~150,000",
     "none stated", "fetch-2",
     "near-simple substitution (34 symbols): expected to fall outside the homophony band; descriptive only"],
    ["BORG_pt", "Borg cipher", "corrected Latin text with translation", SU +
     "18.6856063019d24ef3ecb111e/1774945344171/corrected-Latin-translation.txt",
     "borg/corrected-Latin-translation.txt", "text", 381943, "HEAD 2026-12-04", "homophonic", "none (plaintext)", "",
     "is the plaintext", 0, "", "none stated", "fetch-2", ""],
    ["WILK_eval", "Wilkinson dictionary code (Chu, Valenti & Knight 2020)", "held-out deciphered letter, ciphertext",
     "https://raw.githubusercontent.com/c2huc2hu/wilkinson/master/data/eval/ciphertext.txt",
     "wilkinson/eval-ciphertext.txt", "text", 4067, "HEAD 2026-12-04 (GitHub tree API agrees)", "word_code",
     "wilkinson", "page.[row]col and [n]^ code groups", "yes", 1, "483 tokens", "no license file in the repository",
     "fetch-1", "word-level code: secondary class, never in the decision"],
    ["WILK_eval_pt", "Wilkinson dictionary code", "held-out letter, plaintext",
     "https://raw.githubusercontent.com/c2huc2hu/wilkinson/master/data/eval/plaintext.txt",
     "wilkinson/eval-plaintext.txt", "text", 2522, "HEAD 2026-12-04", "word_code", "none (plaintext)", "",
     "is the plaintext", 0, "", "as above", "fetch-1", ""],
    ["B2", "Beale cipher 2 (local)", "already in data/ciphers.json", "", "", "", 0, "local", "book_letter", "local",
     "numbers", "yes (DoI)", 1, "763", "", "local", "the genuine reference used so far; scored as a specimen too"],
    ["ARNOLD", "Arnold-Andre letters 1780 (Clements Library; Wikipedia transcription)", "July 12, 1780 letter",
     "https://en.wikipedia.org/wiki/Arnold_Cipher", "", "", 0, "page read 2026-12-04", "word_code", "", "page.line.word",
     "yes", 0, "~74 code groups", "", "skip", "below 300 symbols; clements.umich.edu answers 403 to scripts"],
    ["FOUNDERS", "Founders Online (Jefferson, Madison, Jay; Entick dictionary codes)", "", "https://founders.archives.gov",
     "", "", 0, "", "word_code", "", "", "decoded text only", 0, "", "", "skip",
     "the editions print the decoded words, not the code numbers"],
]


def write_manifest():
    """data/raw/genuine_benchmarks.planned_manifest.tsv from the static rows and the DECODE survey."""
    import csv
    rows = [dict(zip(MANIFEST_COLS, r)) for r in STATIC_ROWS]
    st = json.loads((OUT_DIR / "decode_meta.json").read_text())
    for rid, v in sorted(st.get("views", {}).items(), key=lambda kv: int(kv[0])):
        if "error" in v or v.get("Symbol Set") != "Numerical":
            continue
        docs = v.get("documents", [])
        tr = [d for d in docs if "[transc" in d["label"].lower() or "transcr" in d["label"].lower()]
        ptd = [d for d in docs if d not in tr]
        avail = v.get("Available Documents", "")
        known = v.get("Status") == "Decrypted" or any(k in avail for k in ("Deciphered", "Key", "Cleartext"))
        pages = int(v.get("No. of Pages") or 0) if str(v.get("No. of Pages", "")).isdigit() else 0
        ctype = v.get("Cipher Type", "")
        cls = ("nomenclator" if "omencl" in ctype else "simple" if "imple" in ctype else
               "polyalphabetic" if "olyalph" in ctype else
               "word_code" if re.search(r"\bcode", ctype, re.I) else "homophonic")
        for d in (tr or docs)[:1]:
            pub = v.get("Access Mode") == "Public"
            hd = decode_file_head(d["file"]) if pub else None
            rows.append({"specimen_id": f"DEC{rid}", "source": "DECODE (de-crypt.org)",
                         "item": f"{v.get('Name', '')[:90]} ({v.get('Start Year', '')}; {v.get('Status', '')}; "
                                 f"{ctype or 'type not given'}; plaintext {v.get('Plaintext Language', '')})",
                         "url": f"{DECODE}/decrypt-custom/filesrv/?file={d['file']}",
                         "filename": f"decode/{d['file']}", "format": "DECRYPT transcription (text)",
                         "exact_size_bytes": hd["length"] if hd and hd["public"] else "unknown",
                         "size_source": (f"HEAD {time.strftime('%Y-%m-%d')} (public record)" if hd and hd["public"]
                                         else "HEAD without an account returns forbidden.png (17,947 bytes)"),
                         "class": cls, "parser": "decode", "symbol_set": "Numerical",
                         "plaintext": ("yes" if v.get("Status") == "Decrypted" else "partial") +
                                      (f"; docs: {avail}" if avail else ""),
                         "messages_ge300": "1 if pages>=2 (est.)" if pages >= 2 else "unknown (1 page)",
                         "symbols_est": f"~{150 * pages}-{350 * pages} ({pages} pp.)" if pages else "unknown",
                         "licence_terms": ("DECODE public record; no license for transcriptions stated"
                                           if hd and hd["public"] else
                                           "DECODE: account required to open files; images often under the "
                                           "holding library's permission; no license for transcriptions stated"),
                         "rec": ("fetch-1" if hd and hd["public"] else
                                 "needs-account" if known else "needs-account; plaintext unclear"),
                         "notes": f"{len(ptd)} other document(s): " + "; ".join(x["label"][-40:] for x in ptd)[:200]})
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_COLS, delimiter="\t")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return rows


FETCHED = ROOT / "data/raw/genuine_benchmarks.fetched.tsv"


def fetch(recs=("fetch-1", "fetch-2")):
    """Phase 2 (only after approval of the manifest): download the manifest rows tagged `recs`, one file
    at a time, >= 1.5 s apart, generic User-Agent, into data/raw/genuine_benchmarks/<source>/. Each file's size must
    equal the manifest's HEAD size; its sha256 is logged in data/raw/genuine_benchmarks.fetched.tsv. Rows that need
    an account are never fetched (they are listed instead). Run the later steps with an isolated interpreter:
    .venv/bin/python -I beale/genuine_benchmarks.py ingest   (the raw files are untrusted data)."""
    import csv
    rows = list(csv.DictReader(MANIFEST.open(), delimiter="\t"))
    done = set()
    if FETCHED.exists():
        done = {r["filename"] for r in csv.DictReader(FETCHED.open(), delimiter="\t") if r["status"] == "ok"}
    log_new = not FETCHED.exists()
    skipped = []
    with FETCHED.open("a", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        if log_new:
            w.writerow(["specimen_id", "url", "filename", "expected_bytes", "bytes", "sha256", "status", "fetched"])
        for r in rows:
            if r["rec"] not in recs:
                if r["rec"].startswith("needs-account"):
                    skipped.append(r["specimen_id"])
                continue
            if not r["url"] or r["filename"] in done:
                continue
            dest = RAW_DIR / r["filename"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            st, h, body = _get(r["url"], min_gap=1.5, timeout=120)
            cd = h.get("Content-Disposition", "")
            exp = int(r["exact_size_bytes"]) if str(r["exact_size_bytes"]).isdigit() else -1
            status = "ok"
            if "forbidden.png" in cd:
                status = "refused (account needed)"
            elif exp >= 0 and len(body) != exp:
                status = f"size mismatch ({len(body)} != {exp})"
            if status == "ok":
                tmp = dest.with_suffix(dest.suffix + ".part")
                tmp.write_bytes(body)
                tmp.replace(dest)
            w.writerow([r["specimen_id"], r["url"], r["filename"], exp, len(body),
                        hashlib.sha256(body).hexdigest(), status, time.strftime("%Y-%m-%dT%H:%M:%S")])
            f.flush()
            print(r["specimen_id"], status, len(body), flush=True)
    return {"skipped_need_account": len(skipped)}


# ============================================================================ small math (no scipy)
def _betacf(a, b, x, itmax=300, eps=3e-14):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, itmax + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1e-300
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1e-300
        de = d * c
        h *= de
        if abs(de - 1.0) < eps:
            break
    return h


def _betai(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lbt) * _betacf(b, a, 1 - x) / b


def t_cdf(t, df):
    x = df / (df + t * t)
    p = 0.5 * _betai(df / 2.0, 0.5, x)
    return p if t < 0 else 1.0 - p


# ============================================================================ statistics
_BF = None


def _bf():
    """b3_fabrication_model, imported lazily (it loads the corpus streams and compiles numba kernels)."""
    global _BF
    if _BF is None:
        from beale import b3_fabrication_model as BF
        _BF = BF
    return _BF


def to_ints(tokens):
    """Tokens -> positive integers. Pure-digit tokens without leading zeros keep their values (numeric=True);
    anything else is coded by first appearance (values then carry no meaning)."""
    toks = [str(t) for t in tokens]
    if toks and all(t.isdigit() for t in toks) and not any(len(t) > 1 and t[0] == "0" for t in toks):
        x = np.array([int(t) for t in toks], np.int64)
        if (x == 0).any():
            x = x + 1
        return x, True
    m = {}
    return np.array([m.setdefault(t, len(m) + 1) for t in toks], np.int64), False


def _r1_rows(M, K):
    codes = M[:, :-1].astype(np.int64) * K + M[:, 1:]
    codes.sort(axis=1)
    return (codes[:, 1:] == codes[:, :-1]).sum(axis=1)


def pair_excess(x, nperm=NPERM, seed=0):
    """R1 (repeated consecutive pairs, as in b3_fabrication_model.stat_vec) against shuffles of the same tokens."""
    _, inv = np.unique(np.asarray(x), return_inverse=True)
    K = int(inv.max()) + 1
    obs = int(_r1_rows(inv[None, :], K)[0])
    rng = np.random.default_rng(seed)
    sh = _r1_rows(rng.permuted(np.tile(inv, (nperm, 1)), axis=1), K)
    mu, sd = float(sh.mean()), float(sh.std(ddof=1))
    return {"R1": obs, "shuffle_mean": mu, "shuffle_sd": sd, "Z": (obs - mu) / sd if sd > 0 else 0.0,
            "p_low": float((1 + (sh <= obs).sum()) / (nperm + 1)), "informative": mu >= MIN_SHUFFLE_MEAN}


def letter_conditional_excess(x, letters, nperm=NPERM, seed=0):
    """Only for specimens whose tokens are aligned one-to-one with plaintext letters: shuffle each letter's
    homophones among that letter's occurrences (keeps the plaintext and each letter's homophone usage; removes
    the encoder's choice habits). Z > 0 = the encoder repeats the same homophone pairs more than chance choice."""
    x = np.asarray(x)
    letters = np.asarray(letters)
    _, inv = np.unique(x, return_inverse=True)
    K = int(inv.max()) + 1
    obs = int(_r1_rows(inv[None, :], K)[0])
    rng = np.random.default_rng(seed)
    M = np.tile(inv, (nperm, 1))
    for L in np.unique(letters):
        idx = np.nonzero(letters == L)[0]
        if len(idx) > 1:
            M[:, idx] = rng.permuted(M[:, idx], axis=1)
    sh = _r1_rows(M, K)
    mu, sd = float(sh.mean()), float(sh.std(ddof=1))
    return {"R1": obs, "cond_mean": mu, "cond_sd": sd, "Z_cond": (obs - mu) / sd if sd > 0 else 0.0}


REUSE_STATS = ["top10_share", "singleton_share", "max_uses", "reuse_le5", "reuse_gap_median_log",
               "repeated_pairs_R1", "distinct_ratio"]
VALUE_STATS = ["sc_lag1", "frac_small_up", "run_P_le3", "run_median_log", "coverage_1_99", "tens_chi2_distinct",
               "lastdigit_chi2_distinct", "mult10_tokens"]


def window_stats(x, seed=0, nperm=NPERM):
    BF = _bf()
    sv = BF.stat_vec(np.ascontiguousarray(x, np.int64))
    out = {k: float(sv[BF.SI[k]]) for k in REUSE_STATS + VALUE_STATS}
    out.update(pair_excess(x, nperm, seed))
    out["n"] = int(len(x))
    out["distinct"] = int(len(np.unique(x)))
    return out


def windows(x, L):
    return [x[i:i + L] for i in range(0, len(x) - L + 1, L)]


def summarize(x, L, seed=0, nperm=NPERM):
    """Per-window statistics at length L. The value of a sequence (target or specimen) is its FIRST window, so
    every value has the same noise level whatever the message length; a first window whose shuffle mean R1 < 1
    is uninformative and gives no value. The median over all informative windows is kept as a sensitivity."""
    W = [window_stats(w, seed + j, nperm) for j, w in enumerate(windows(np.asarray(x), L))]
    inf = [w for w in W if w["informative"]]
    s = {"L": L, "n_windows": len(W), "n_informative": len(inf), "windows": W}
    if W and W[0]["informative"]:
        s["Z"] = W[0]["Z"]
        for k in REUSE_STATS + VALUE_STATS + ["R1", "shuffle_mean", "shuffle_sd"]:
            s[k] = W[0][k]
    if inf:
        s["Z_median_windows"] = float(np.median([w["Z"] for w in inf]))
    return s


def decide(z_t, Z_ref):
    """The pre-registered rule: is the target's Z below the real genuine distribution?"""
    Z = np.asarray(Z_ref, float)
    N = len(Z)
    if N < N_MIN:
        return {"outcome": "too_few", "N": N}
    k = int((Z <= z_t).sum())
    m, s = float(Z.mean()), float(Z.std(ddof=1))
    t = (z_t - m) / (s * math.sqrt(1 + 1 / N)) if s > 0 else (-np.inf if z_t < m else np.inf)
    p_pred = t_cdf(t, N - 1) if np.isfinite(t) else float(t > 0)
    out = {"N": N, "k_at_or_below": k, "share_at_or_below": k / N, "p_rank": (1 + k) / (N + 1),
           "p_pred": p_pred, "ref_mean": m, "ref_sd": s}
    if k == 0 and p_pred < ALPHA:
        out["outcome"] = "outside"
    elif k / N >= P_WITHIN:
        out["outcome"] = "within"
    else:
        out["outcome"] = "intermediate"
    return out


def decide_regression(z_t, r_t, Z_ref, R_ref):
    """Secondary (pre-registered): OLS of Z on log distinct ratio over all primary-class specimens; B3's one-sided
    t prediction p at its own ratio. Only when N >= 15 and B3's ratio lies inside the specimens' ratio range."""
    Z, R = np.asarray(Z_ref, float), np.log(np.asarray(R_ref, float))
    N = len(Z)
    if N < 15 or not (R.min() <= math.log(r_t) <= R.max()):
        return {"outcome": "not_applicable", "N": N,
                "ratio_range": [float(np.exp(R.min())), float(np.exp(R.max()))] if N else None}
    A = np.column_stack([np.ones(N), R])
    beta, *_ = np.linalg.lstsq(A, Z, rcond=None)
    res = Z - A @ beta
    s2 = float(res @ res) / (N - 2)
    a0 = np.array([1.0, math.log(r_t)])
    se = math.sqrt(s2 * (1 + a0 @ np.linalg.inv(A.T @ A) @ a0))
    pred = float(a0 @ beta)
    p = t_cdf((z_t - pred) / se, N - 2)
    return {"N": N, "slope": float(beta[1]), "pred_at_target": pred, "pred_se": se, "p_pred": p,
            "outcome": "outside" if p < ALPHA else ("within" if p >= P_WITHIN else "intermediate")}


def matched(ratio_t, ratio_s):
    return BAND[0] * ratio_t <= ratio_s <= BAND[1] * ratio_t


# ============================================================================ targets and simulated references
def targets():
    from beale import stats as S
    C = S.load_ciphers()
    return {"B3": np.array(C["B3"], np.int64), "B1p2": np.array(C["B1"][206:], np.int64),
            "B1p2_207": np.array(C["B1"][207:], np.int64), "B2": np.array(C["B2"], np.int64)}


def target_summaries(nperm=NPERM):
    T = targets()
    out = {}
    for name, x in T.items():
        out[name] = {}
        for L in (L_LONG, L_SHORT):
            if len(x) >= L:
                out[name][str(L)] = summarize(x, L, seed=7, nperm=nperm)
    return out


SIM_MODELS = ["G_scan_E", "G_scan_N", "G_table_E", "G_table_N", "F"]


def sim_sequences(model, tag="B3", n_take=500):
    """Posterior-predictive sequences of the fitted models (cached by M8.5; read only)."""
    n = 618 if tag == "B3" else 314
    nd = 2000 if model == "F" else 500
    f = HR_CACHE / f"seqs_{tag}_{model}_{nd}_n{n}.npy"
    if not f.exists():
        return None
    return np.load(f)[:n_take]


def naive_table(rng, n, K, mode, gamma=0.29):
    """Synthetic homophonic table cipher: K homophones shared out over 26 letters in proportion to English letter
    frequency (at least 1 each); English plaintext from the period corpus. Homophone choice: 'uniform' (random),
    'rotate' (each letter's homophones used in turn, the classic instruction), 'skew' (B2-like rank preference
    exp(-gamma r))."""
    BF = _bf()
    eng = BF.ENG
    freq = np.bincount(eng[:2_000_000], minlength=26).astype(float)
    freq /= freq.sum()
    h = np.maximum(1, np.floor(freq * K + 0.5)).astype(int)
    while h.sum() > K and (h > 1).any():
        h[np.argmax(h)] -= 1
    while h.sum() < K:
        h[np.argmax(freq * K - h)] += 1
    starts = np.concatenate([[0], np.cumsum(h)[:-1]])
    perm = rng.permutation(K) + 1          # numbers assigned to homophones arbitrarily, as in real tables
    s = int(rng.integers(0, len(eng) - n - 1))
    pt = eng[s:s + n]
    turn = np.zeros(26, int)
    out = np.empty(n, np.int64)
    for i, L in enumerate(pt):
        if mode == "uniform":
            r = int(rng.integers(0, h[L]))
        elif mode == "rotate":
            r = turn[L] % h[L]
            turn[L] += 1
        else:
            w = np.exp(-gamma * np.arange(h[L]))
            r = int(rng.choice(h[L], p=w / w.sum()))
        out[i] = perm[starts[L] + r]
    return out, pt


# ============================================================================ parsers for the planned sources
def parse_decode_transcription(text):
    """DECRYPT/DECODE transcription (guidelines v2): '#' header lines, <...> notes, cleartext passages tagged
    <CLEARTEXT ...> ... </CLEARTEXT> (dropped), symbols separated by white space, sub/superscripts in braces kept
    as part of the symbol. Returns (tokens, report)."""
    t = re.sub(r"<\s*cleartext[^>]*>.*?<\s*/\s*cleartext\s*>", " ", text, flags=re.S | re.I)
    t = re.sub(r"<[^>]*>", " ", t)
    toks = []
    for line in t.splitlines():
        if line.lstrip().startswith("#"):
            continue
        for tok in line.split():
            tok = tok.strip(".,;:")
            if tok and not re.fullmatch(r"[\W_]+", tok):
                toks.append(tok)
    rep = {"n_tokens": len(toks), "share_digit_tokens": float(np.mean([x.isdigit() for x in toks])) if toks else 0,
           "distinct": len(set(toks))}
    return toks, rep


def parse_copiale(text):
    """Copiale transcription (Knight, Megyesi & Schaefer 2011): one manuscript line per text line, symbols named
    by short keyboard strings separated by spaces; page markers and comments start with '#'. Every symbol is
    kept as written (the unaccented Roman letters that act as spaces/nulls are part of the encoder's output)."""
    toks = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        toks.extend(line.split())
    return toks, {"n_tokens": len(toks), "distinct": len(set(toks))}


def parse_python_string_constants(text):
    """Module-level string constants of a Python file, read with ast (never executed)."""
    out = {}
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            for tg in node.targets:
                if isinstance(tg, ast.Name):
                    out[tg.id] = node.value.value
    return out


def parse_z408(text):
    """Kyle Gorman's z408.py gist: ciphertext and plaintext as string constants (one character per symbol)."""
    c = parse_python_string_constants(text)
    ct = next((v for k, v in c.items() if "CIPHER" in k.upper()), None)
    pt = next((v for k, v in c.items() if "PLAIN" in k.upper()), None)
    if ct is None:
        raise ValueError("no ciphertext constant found")
    cts = [ch for ch in ct if not ch.isspace()]
    pts = [ch for ch in (pt or "") if not ch.isspace()]
    return cts, pts, {"n_tokens": len(cts), "n_plain": len(pts), "aligned": len(cts) == len(pts)}


def parse_wilkinson(ct_text):
    """Wilkinson dictionary/table code (Chu, Valenti & Knight 2020): code groups such as 123.[4]= (page, row,
    column) and [123]^ (table code), mixed with plain words; only the code groups are kept."""
    toks = [t for t in ct_text.split() if re.search(r"\d", t) and re.search(r"[\[\].^=-]", t)]
    return toks, {"n_tokens": len(toks), "distinct": len(set(toks))}


# ---------------------------------------------------------------- Amendment 1 (2026-12-05): corrected parsers
_MARKS = "’‘'*¬?"


def _is_cleartext_line(line):
    """An untagged cleartext line: at least 3 alphabetic words of >= 2 letters and no digit."""
    return not re.search(r"\d", line) and len(re.findall(r"[^\W\d_]{2,}", line)) >= 3


def parse_decode_v2(text):
    """DECODE numeric transcription: '161.8.24.41.[_]9.241' -> 161 8 24 41 9 241. First alternative of every
    '[a/b/...]'; uncertain '[x]' kept; marks stripped; '#' lines, <CLEARTEXT> blocks, other tags and untagged
    cleartext lines dropped; digit tokens only."""
    t = re.sub(r"<\s*cleartext[^>]*>.*?<\s*/\s*cleartext\s*>", " ", text, flags=re.S | re.I)
    t = re.sub(r"<[^>]*>", " ", t)
    toks, n_nondigit, n_alt, n_clear = [], 0, 0, 0
    for line in t.splitlines():
        if line.lstrip().startswith("#"):
            continue
        if _is_cleartext_line(line):
            n_clear += 1
            continue
        n_alt += len(re.findall(r"\[[^\]]*/[^\]]*\]", line))
        line = re.sub(r"\[([^\]/]*)(?:/[^\]]*)?\]", r" \1 ", line)    # first alternative; plain [x] -> x
        for ch in _MARKS:
            line = line.replace(ch, "")
        for tok in re.split(r"[.\s_\[\]]+", line):
            if not tok:
                continue
            if tok.isdigit():
                toks.append(tok)
            else:
                n_nondigit += 1
    return toks, {"parser": "decode_v2", "n_tokens": len(toks), "distinct": len(set(toks)),
                  "dropped_nondigit_tokens": n_nondigit, "alternatives_resolved_first": n_alt,
                  "cleartext_lines_dropped": n_clear}


def parse_z408_v2(text):
    """Gorman's z408.py: CIPHERTEXT and PLAINTEXT are tuples of one-character strings (read with ast)."""
    out = {}
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Tuple):
            vals = [e.value for e in node.value.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
            if len(vals) == len(node.value.elts):
                for tg in node.targets:
                    if isinstance(tg, ast.Name):
                        out[tg.id] = vals
    ct, pt = out.get("CIPHERTEXT"), out.get("PLAINTEXT")
    if not ct:
        raise ValueError("no CIPHERTEXT tuple")
    return ct, pt, {"parser": "z408_v2", "n_tokens": len(ct), "n_plain": len(pt or []),
                    "aligned": bool(pt) and len(ct) == len(pt), "distinct": len(set(ct))}


def parse_borg(text):
    """Borg transcription: one character per cipher symbol; '[...]' cleartext (may span lines), '<...>' tags and
    '#' lines dropped; alphanumeric characters kept as symbols (case kept)."""
    t = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
    t = re.sub(r"<[^>]*>", " ", t)
    t = re.sub(r"\[[^\]]*\]", " ", t, flags=re.S)
    toks = [ch for ch in t if ch.isalnum()]
    return toks, {"parser": "borg", "n_tokens": len(toks), "distinct": len(set(toks))}


EXCLUDED_AFTER_PARSE = {"COP_master": "su.se 'master transcription' file is the decoded German text, not cipher"}


# ============================================================================ specimens
def save_specimen(spec):
    SPEC_DIR.mkdir(parents=True, exist_ok=True)
    (SPEC_DIR / f"{spec['id']}.json").write_text(json.dumps(spec, indent=1))


def ingest():
    """Raw files (after approval) -> specimen JSONs. Each source's files are looked for under RAW_DIR with the
    manifest's filename; missing files are skipped and listed."""
    import csv
    rows = list(csv.DictReader(MANIFEST.open(), delimiter="\t"))
    done, missing = [], []
    for r in rows:
        if not r["filename"] or r["parser"] in ("", "local") or r["parser"].startswith("none"):
            continue
        f = RAW_DIR / r["filename"]
        if not f.exists():
            missing.append(r["filename"] + (" (account needed)" if r["rec"].startswith("needs-account") else ""))
            continue
        text = f.read_text(errors="replace")
        cls, sid = r["class"], r["specimen_id"]
        if sid in EXCLUDED_AFTER_PARSE:          # Amendment 1
            (SPEC_DIR / f"{sid}.json").unlink(missing_ok=True)
            continue
        if sid.startswith("BORG"):
            toks, rep = parse_borg(text)         # Amendment 1 (was parse_decode_transcription)
            pt = None
        elif r["parser"] == "decode":
            toks, rep = parse_decode_v2(text)    # Amendment 1 (was parse_decode_transcription)
            pt = None
        elif r["parser"] == "copiale":
            toks, rep = parse_copiale(text)
            pt = None
        elif r["parser"] == "z408":
            toks, pt, rep = parse_z408_v2(text)  # Amendment 1 (was parse_z408)
        elif r["parser"] == "wilkinson":
            toks, rep = parse_wilkinson(text)
            pt = None
        else:
            continue
        if not toks:
            continue
        save_specimen({"id": sid, "source": r["source"], "class": cls, "positional": r["class"] == "book_letter",
                       "tokens": toks, "plaintext_letters": pt, "parse_report": rep, "raw_file": r["filename"]})
        done.append(sid)
    return {"ingested": done, "missing_files": missing}


def load_specimens():
    return [json.loads(f.read_text()) for f in sorted(SPEC_DIR.glob("*.json"))] if SPEC_DIR.exists() else []


def score_specimens(specs, T, nperm=NPERM):
    """Specimen summaries at both lengths, then the pre-registered decisions for B3 and B1 part 2."""
    rows = []
    for sp in specs:
        x, numeric = to_ints(sp["tokens"])
        r = {"id": sp["id"], "class": sp["class"], "n": len(x), "numeric": numeric,
             "value_stats_comparable": bool(sp.get("positional"))}
        for L in (L_LONG, L_SHORT):
            if len(x) >= L:
                s = summarize(x, L, seed=11, nperm=nperm)
                s.pop("windows")
                r[str(L)] = s
        pl = sp.get("plaintext_letters")
        if pl and len(pl) == len(x):
            r["letter_conditional"] = letter_conditional_excess(x, pl, nperm)
        rows.append(r)
    dec = {}
    for tname, L in (("B3", L_LONG), ("B3", L_SHORT), ("B1p2", L_SHORT), ("B1p2_207", L_SHORT), ("B2", L_SHORT)):
        ts = T[tname].get(str(L))
        if not ts or "Z" not in ts:
            dec[f"{tname}@{L}"] = {"outcome": "uninformative (shuffle mean R1 < 1 in the target's window)"}
            continue
        ref_all = [r[str(L)] for r in rows if r["class"] in PRIMARY_CLASSES and str(L) in r and "Z" in r[str(L)]]
        ref_m = [s for s in ref_all if matched(ts["distinct_ratio"], s["distinct_ratio"])]
        d = {"target_Z": ts["Z"], "target_distinct_ratio": ts["distinct_ratio"],
             "target_informative": ts["n_informative"] > 0,
             "matched": decide(ts["Z"], [s["Z"] for s in ref_m]),
             "unmatched_all": decide(ts["Z"], [s["Z"] for s in ref_all]),
             "regression": decide_regression(ts["Z"], ts["distinct_ratio"], [s["Z"] for s in ref_all],
                                             [s["distinct_ratio"] for s in ref_all])}
        dec[f"{tname}@{L}"] = d
    n618 = dec.get(f"B3@{L_LONG}", {}).get("matched", {}).get("N", 0)
    primary = f"B3@{L_LONG}" if n618 >= N_MIN else f"B3@{L_SHORT}"
    return {"specimens": rows, "decisions": dec, "primary": primary,
            "primary_outcome": dec.get(primary, {}).get("matched", {}).get("outcome", "too_few")}


# ============================================================================ controls
def selftest(nperm_sim=1000, n_sim=500, seed=2026):
    """Controls that need no real data:
    1. targets: B3, B1 part 2 (both boundaries), B2 at both lengths;
    2. simulated genuine (the four fitted genuine models) and fabricated (F) sequences: their Z;
    3. the decision rule's size and power with simulated reference sets of N = 8, 15, 30 specimens;
    4. naive table ciphers (uniform / rotating / B2-skewed homophone choice) across homophony: what Z real table
       encoders could produce;
    5. B2 as a 'real' specimen through the specimen path; parser round trips."""
    rng = np.random.default_rng(seed)
    t0 = time.time()
    T = target_summaries()
    res = {"prereg": PREREG, "prereg_hash": prereg_hash(), "targets": {}}
    for k, v in T.items():
        res["targets"][k] = {L: {kk: vv for kk, vv in s.items() if kk != "windows"} | {
            "window_Z": [w["Z"] for w in s["windows"]], "window_R1": [w["R1"] for w in s["windows"]],
            "window_shuffle_mean": [w["shuffle_mean"] for w in s["windows"]]} for L, s in v.items()}
    print(f"targets done {time.time() - t0:.0f}s", flush=True)

    # 2. simulated sequences (posterior predictive, fitted to B3 / to B1 part 2)
    sims = {}
    for tag, L in (("B3", L_LONG), ("B1p2", L_SHORT)):
        for m in SIM_MODELS:
            X = sim_sequences(m, tag, n_sim)
            if X is None:
                continue
            Zs, ratios, R1s = [], [], []
            for b in range(len(X)):
                x = X[b] + (1 if (X[b] == 0).any() else 0)
                s = summarize(x[:L] if tag == "B3" and L == L_LONG else x, L if tag == "B3" else L_SHORT,
                              seed=int(rng.integers(1 << 30)), nperm=nperm_sim)
                if "Z" in s:
                    Zs.append(s["Z"])
                    ratios.append(s["distinct_ratio"])
                    R1s.append(s["repeated_pairs_R1"])
            sims[f"{tag}:{m}"] = {"Z": Zs, "distinct_ratio": ratios, "R1": R1s}
            print(f"sim {tag} {m}: n={len(Zs)} median Z {np.median(Zs):.2f} {time.time() - t0:.0f}s", flush=True)
        # B3 sequences also at L = 300 (two windows, mean), to compare with B3 at 300
        if tag == "B3":
            for m in SIM_MODELS:
                X = sim_sequences(m, tag, n_sim)
                Zs, ratios = [], []
                for b in range(len(X)):
                    x = X[b] + (1 if (X[b] == 0).any() else 0)
                    s = summarize(x, L_SHORT, seed=int(rng.integers(1 << 30)), nperm=nperm_sim)
                    if "Z" in s:
                        Zs.append(s["Z"])
                        ratios.append(s["distinct_ratio"])
                sims[f"B3@300:{m}"] = {"Z": Zs, "distinct_ratio": ratios}
    res["simulated"] = {k: {"n": len(v["Z"]), "Z_median": float(np.median(v["Z"])),
                            "Z_q05_q95": [float(np.quantile(v["Z"], .05)), float(np.quantile(v["Z"], .95))],
                            "share_Z_le_B3": None, "distinct_ratio_median": float(np.median(v["distinct_ratio"])),
                            **({"R1_median": float(np.median(v["R1"]))} if "R1" in v else {})}
                        for k, v in sims.items() if v["Z"]}
    zb3 = {L_LONG: T["B3"][str(L_LONG)]["Z"], L_SHORT: T["B3"][str(L_SHORT)]["Z"]}
    for k, v in sims.items():
        if not v["Z"]:
            continue
        L = L_SHORT if (k.startswith("B3@300") or k.startswith("B1p2")) else L_LONG
        tz = zb3[L] if k.startswith("B3") else T["B1p2"][str(L_SHORT)].get("Z", np.nan)
        res["simulated"][k]["share_Z_le_target"] = float(np.mean(np.array(v["Z"]) <= tz))
        res["simulated"][k].pop("share_Z_le_B3")

    # 3. size and power of the decision rule (reference sets drawn from simulated specimens)
    pc = {}
    G_long = np.concatenate([sims[f"B3:{m}"]["Z"] for m in SIM_MODELS[:4]])
    F_long = np.array(sims["B3:F"]["Z"])
    for N in (8, 15, 30):
        o_power, o_null, o_size = [], [], []
        for _ in range(2000):
            o_power.append(decide(zb3[L_LONG], rng.choice(G_long, N, replace=False))["outcome"])
            o_null.append(decide(zb3[L_LONG], rng.choice(F_long, N, replace=False))["outcome"])
            idx = rng.choice(len(G_long), N + 1, replace=False)
            o_size.append(decide(G_long[idx[0]], G_long[idx[1:]])["outcome"])
        pc[str(N)] = {
            "power_B3_vs_genuine_like_reference": {o: o_power.count(o) / 2000 for o in set(o_power)},
            "B3_vs_fabricator_like_reference": {o: o_null.count(o) / 2000 for o in set(o_null)},
            "size_genuine_target_vs_genuine_reference": {o: o_size.count(o) / 2000 for o in set(o_size)},
        }
    res["decision_rule_controls"] = pc
    print(f"decision controls done {time.time() - t0:.0f}s", flush=True)

    # 4. naive table ciphers across homophony and choice habit, at n = 618
    nt = {}
    for K in (26, 40, 60, 100, 150, 263):
        for mode in ("uniform", "rotate", "skew"):
            Zs, ratios, R1s = [], [], []
            for _ in range(100):
                x, _pt = naive_table(rng, L_LONG, K, mode)
                s = pair_excess(x, nperm_sim, int(rng.integers(1 << 30)))
                Zs.append(s["Z"])
                R1s.append(s["R1"])
                ratios.append(len(np.unique(x)) / L_LONG)
            nt[f"K{K}_{mode}"] = {"Z_median": float(np.median(Zs)),
                                  "Z_q05_q95": [float(np.quantile(Zs, .05)), float(np.quantile(Zs, .95))],
                                  "share_Z_le_B3": float(np.mean(np.array(Zs) <= zb3[L_LONG])),
                                  "R1_median": float(np.median(R1s)),
                                  "distinct_ratio_median": float(np.median(ratios))}
    res["naive_table_ciphers"] = nt
    print(f"naive tables done {time.time() - t0:.0f}s", flush=True)

    # 4b. letter-conditional null on a synthetic aligned specimen (rotation should give Z_cond < 0)
    lc = {}
    for mode in ("uniform", "rotate", "skew"):
        zz = []
        for _ in range(50):
            x, pt = naive_table(rng, L_LONG, 100, mode)
            zz.append(letter_conditional_excess(x, pt, nperm_sim, int(rng.integers(1 << 30)))["Z_cond"])
        lc[mode] = float(np.median(zz))
    res["letter_conditional_control_K100"] = lc

    # 5. B2 through the specimen path, and parser round trips
    b2spec = {"id": "B2_control", "class": "book_letter", "positional": True,
              "tokens": [str(v) for v in targets()["B2"]], "plaintext_letters": None}
    sc = score_specimens([b2spec], T, nperm=nperm_sim)
    res["B2_through_specimen_path"] = {k: {kk: vv for kk, vv in v.items() if kk in ("Z", "distinct_ratio", "R1",
                                                                                     "repeated_pairs_R1", "n_windows")}
                                       for k, v in sc["specimens"][0].items() if k in (str(L_LONG), str(L_SHORT))}
    res["parser_tests"] = parser_tests()
    res["runtime_s"] = round(time.time() - t0)
    return res


def parser_tests():
    out = {}
    dec = ("#CATALOG NAME: test\n#IMAGE NAME: p1.jpg\n<NOTE hard to read>\n12 45 7 . 33 12 45\n"
           "<CLEARTEXT LANG=\"fr\">Monsieur</CLEARTEXT> 88 9{2} 7\n")
    toks, rep = parse_decode_transcription(dec)
    out["decode"] = toks == ["12", "45", "7", "33", "12", "45", "88", "9{2}", "7"]
    cop = "#page 1\nlam ki- c. lam\n\nzzz o. lam\n"
    out["copiale"] = parse_copiale(cop)[0] == ["lam", "ki-", "c.", "lam", "zzz", "o.", "lam"]
    z = 'CIPHERTEXT = "AB\\nCA"\nPLAINTEXT = "il\\nik"\nimport os\nos.system("echo never run")\n'
    ct, pt, rep = parse_z408(z)
    out["z408"] = ct == ["A", "B", "C", "A"] and pt == ["i", "l", "i", "k"] and rep["aligned"]
    wil = "the 123.[4]= of [87]^ and 45.[1]- 123.[4]= +ing"
    out["wilkinson"] = parse_wilkinson(wil)[0] == ["123.[4]=", "[87]^", "45.[1]-", "123.[4]="]
    x, num = to_ints(["5", "05", "7"])
    out["to_ints_leading_zero_is_symbolic"] = (not num) and list(x) == [1, 2, 3]
    out["t_cdf"] = abs(t_cdf(-2.896, 8) - 0.01) < 5e-4
    return out


def score():
    T = target_summaries()
    specs = load_specimens()
    if not specs:
        return {"status": "no specimens yet (phase 2 needs the approved downloads)"}
    return score_specimens(specs, T)


def _save(key, obj):
    d = json.loads(OUT_JSON.read_text()) if OUT_JSON.exists() else {}
    d[key] = obj
    d["updated"] = time.strftime("%Y-%m-%d")
    OUT_JSON.write_text(json.dumps(d, indent=1, default=float))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "decode-meta":
        decode_meta()
    elif cmd == "selftest":
        _save("selftest", selftest())
    elif cmd == "manifest":
        print(len(write_manifest()), "rows")
    elif cmd == "fetch":
        print(json.dumps(fetch(), indent=1))
    elif cmd == "ingest":
        print(json.dumps(ingest(), indent=1))
    elif cmd == "score":
        _save("score", score())
    else:
        raise SystemExit(f"unknown command {cmd}")
