"""M8.86 (ledger H304), step 1: exact sizes and md5 of the `_djvu.txt` text layer of every tier T2 item
of the M8.82 manifest of 2026-12-10 (US serials and other US items, 1801-1822). Metadata requests only.

    .venv/bin/python -I beale/m886_manifest.py size     # one /metadata/<id>/files request per item (resumable)
    .venv/bin/python -I beale/m886_manifest.py write    # data/raw/ia_t2.planned_manifest.tsv and the summary

The T2 item list is read from data/raw/ia_1801_1822_rest.items.tsv (tier T2, not held: 6,335 items), the
frozen output of beale/m882_rest_manifest.py, so the list cannot drift with later manifests. The 200
items of M8.82's size sample already have their file list cached under data/raw/ia_1801_1822_rest_meta/files/
(read only); every other answer is cached under data/raw/ia_t2_meta/files/ and never refetched.

Request rules (M8.85 phase 2 and M8.86): one request open at a time, starts at least GAP s
apart, curl with TLS verification on (its default), a generic User-Agent, nothing personal, retries with
back-off. The approval of 2026-12-13 covers the fetch only if the exact total lies in
[APPROVED_LOW, APPROVED_HIGH] bytes; `write` says which and writes data/derived/ia_t2/SIZE_CHECK.json.
"""
import csv
import json
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw"
ITEMS = RAW / "ia_1801_1822_rest.items.tsv"
OLD_CACHE = RAW / "ia_1801_1822_rest_meta" / "files"
CACHE = RAW / "ia_t2_meta"
REQLOG = CACHE / "requests.log"
RUNLOG = RAW / "ia_t2.run.log"
MANIFEST = RAW / "ia_t2.planned_manifest.tsv"
SUMMARY = RAW / "ia_t2.summary.json"
DERIVED = ROOT / "data/derived/ia_t2"
UA = "generic-research-client/0.1"
GAP = 1.1
APPROVED_LOW, APPROVED_HIGH = 6_380_000_000, 8_590_000_000
N_T2 = 6335
TERMS = "Terms: Internet Archive item; dated 1801-1822 by its catalog record; pre-1927, public domain"
COLS = ["id", "tier", "serial", "title", "year", "place_printer", "ia_identifier", "url", "filename", "format",
        "exact_size_bytes", "md5", "size_source", "text_quality", "notes"]


def log(msg):
    RAW.mkdir(parents=True, exist_ok=True)
    with open(RUNLOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}\n")
    print(msg, flush=True)


def t2_items():
    rows = [r for r in csv.DictReader(ITEMS.open(encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)
            if r["tier"] == "T2" and not r["held"]]
    if len(rows) != N_T2:
        sys.exit(f"T2 list changed: {len(rows)} items, expected {N_T2}")
    return rows


_last = [0.0]


def get(url, tries=6):
    assert urllib.parse.urlsplit(url).netloc == "archive.org", url
    for k in range(tries):
        wait = GAP - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        p = subprocess.run(["curl", "-sS", "--fail", "--proto", "=https", "--max-time", "240", "-A", UA, url],
                           capture_output=True)
        status = "ok" if p.returncode == 0 else f"curl exit {p.returncode}: {p.stderr.decode(errors='replace')[:80].strip()}"
        with open(REQLOG, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\tGET\t{url}\t{status}\n")
        if p.returncode == 0:
            try:
                json.loads(p.stdout)
                return p.stdout
            except ValueError:
                status = "not JSON"
        if "error: 4" in status and "429" not in status:
            raise OSError(status)
        time.sleep(10 * (k + 1))
    raise OSError(status)


def cache_path(i):
    old = OLD_CACHE / (i + ".json")
    return old if old.exists() else CACHE / "files" / (i + ".json")


def files(i):
    p = cache_path(i)
    if not p.exists():
        data = get("https://archive.org/metadata/" + urllib.parse.quote(i) + "/files")
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.rename(p)
    d = json.loads(p.read_bytes())
    return d.get("result", []) if isinstance(d, dict) else []


def djvu_txt(file_list):
    """(name, size, md5, private) of the largest _djvu.txt, as beale/m882_ia.djvu_txt (the T1 rule)."""
    best = None
    for f in file_list:
        if f.get("name", "").endswith("_djvu.txt"):
            cand = (f["name"], int(f.get("size", 0) or 0), f.get("md5", ""), str(f.get("private", "")).lower() == "true")
            if best is None or cand[1] > best[1]:
                best = cand
    return best


def cmd_size():
    CACHE.mkdir(parents=True, exist_ok=True)
    ids = [r["ia_identifier"] for r in t2_items()]
    have = sum(1 for i in ids if cache_path(i).exists())
    log(f"size T2: {len(ids)} items, {have} already cached")
    failed = []
    for n, i in enumerate(ids, 1):
        if (CACHE / "STOP").exists():
            log("STOP file seen; stopping")
            return 3
        if not cache_path(i).exists():
            try:
                files(i)
            except Exception as ex:  # noqa: BLE001  logged; retried below and on rerun
                failed.append(i)
                log(f"FAILED {i}: {repr(ex)[:160]}")
        if n % 250 == 0 or n == len(ids):
            log(f"size T2: {n}/{len(ids)} done, {len(failed)} failed")
    for i in list(failed):
        try:
            files(i)
            failed.remove(i)
        except Exception as ex:  # noqa: BLE001
            log(f"FAILED again {i}: {repr(ex)[:160]}")
    log(f"SIZE DONE: {len(failed)} failed")
    return 2 if failed else 0


def clean(v, n):
    return str(v or "").replace("\t", " ").replace("\n", " ").replace("\r", " ").replace('"', "'")[:n]


def cmd_write():
    rows = t2_items()
    out, missing = [], []
    files_n = bytes_n = no_text = private = empty = 0
    for n, r in enumerate(sorted(rows, key=lambda r: r["ia_identifier"]), 1):
        i = r["ia_identifier"]
        p = cache_path(i)
        row = dict.fromkeys(COLS, "")
        row.update(id=f"T{n:05d}", tier="T2", serial=r["serial"], title=clean(r["title"], 200), year=r["year"],
                   place_printer=clean(r["place_printer"], 120), ia_identifier=i, format="DjVuTXT (OCR text layer)",
                   text_quality="uncorrected OCR")
        if not p.exists():
            missing.append(i)
            rec = "REC=pending: metadata call not yet made"
        else:
            tx = djvu_txt(files(i))
            if tx is None:
                no_text += 1
                rec = "REC=skip: no _djvu.txt text layer"
            else:
                name, size, md5, priv = tx
                date = time.strftime("%Y-%m-%d", time.gmtime(p.stat().st_mtime))
                row.update(url=f"https://archive.org/download/{urllib.parse.quote(i)}/{urllib.parse.quote(name)}",
                           filename=f"{i}/{name}", exact_size_bytes=size, md5=md5,
                           size_source=f"archive.org metadata API {date}")
                if priv:
                    private += 1
                    rec = "REC=skip: text layer marked private"
                elif size == 0:
                    empty += 1
                    rec = "REC=skip: empty text layer"
                else:
                    rec = "REC=fetch"
                    files_n += 1
                    bytes_n += size
        row["notes"] = f"{clean(r['reason'], 120)}. {rec}. {TERMS}."
        out.append(row)
    with open(MANIFEST, "w", encoding="utf-8") as f:
        f.write("\t".join(COLS) + "\n")
        for row in out:
            f.write("\t".join(str(row[k]) for k in COLS) + "\n")
    inside = APPROVED_LOW <= bytes_n <= APPROVED_HIGH
    summ = {"date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "items": len(rows),
            "metadata_missing": len(missing), "files_to_fetch": files_n, "exact_bytes": bytes_n,
            "no_text_layer": no_text, "private": private, "empty": empty,
            "approved_interval": [APPROVED_LOW, APPROVED_HIGH],
            "inside_approved_interval": inside if not missing else None,
            "m882_estimate": {"point": 7481493318, "low95": 6376339113, "high95": 8586647522}}
    SUMMARY.write_text(json.dumps(summ, indent=1))
    DERIVED.mkdir(parents=True, exist_ok=True)
    (DERIVED / "SIZE_CHECK.json").write_text(json.dumps(summ, indent=1))
    if not missing and not inside:
        # the yes does not cover this total: no fetch; M8.85 phase 2 may start its own archive.org requests
        (DERIVED / "FETCH_SKIPPED").write_text(json.dumps(dict(summ, reason="exact total outside the approved interval"),
                                                          indent=1) + "\n")
        log(f"exact total {bytes_n} outside {APPROVED_LOW}-{APPROVED_HIGH}: FETCH_SKIPPED written")
    print(json.dumps(summ, indent=1))
    return 0 if not missing else 2


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "write"
    sys.exit({"size": cmd_size, "write": cmd_write}[cmd]())
