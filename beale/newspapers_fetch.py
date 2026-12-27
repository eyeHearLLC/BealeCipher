"""M8.8 phase 2: fetch and verify the approved Chronicling America batch OCR archives.

Approved 2026-12-04: the 11 "batch archives" listed as route B in
data/raw/newspapers.planned_manifest.tsv, 10,361,041,427 bytes in total. One file at a time, resumable
(curl -C -), generic User-Agent, >= 2 s between requests, sha256 checked against the value LoC
publishes (loc.gov Datasets listing, cached in data/derived/newspapers/meta/loc_datasets_page.json).
A failed check stops the run.

    .venv/bin/python -I beale/newspapers_fetch.py            # smallest file first
"""
import csv
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data/raw/newspapers.planned_manifest.tsv"
OUT = ROOT / "data/raw/newspapers/batches"
LOG = OUT / "fetch.log"
META = ROOT / "data/derived/newspapers/meta/loc_datasets_page.json"
UA = "Mozilla/5.0 (research script)"


def planned(route="B_chronam_batch_ocr"):
    ds = {x["batch"]: x for x in json.loads(META.read_text())["datasets"]}
    rows = [r for r in csv.DictReader(MANIFEST.open(), delimiter="\t") if r["route"] == route
            and "not fetched" not in r["terms_notes"]]
    out = []
    for r in rows:
        url = r["url_or_file"]
        b = url.rsplit("/", 1)[1].replace(".tar.bz2", "")
        x = ds[b]
        assert x["url"] == url and int(r["exact_size_bytes"]) == x["size"], b
        out.append({"batch": b, "url": url, "size": x["size"], "sha256": x["sha256"]})
    if route == "B_chronam_batch_ocr":
        assert len(out) == 11 and sum(o["size"] for o in out) == 10_361_041_427
    return sorted(out, key=lambda o: o["size"])


def sha256(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 22), b""):
            h.update(blk)
    return h.hexdigest()


def log(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with LOG.open("a") as f:
        f.write(line + "\n")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    route = sys.argv[1] if len(sys.argv) > 1 else "B_chronam_batch_ocr"
    for o in planned(route):
        dst = OUT / f"{o['batch']}.tar.bz2"
        ok = OUT / f"{o['batch']}.sha256_ok"
        if ok.exists():
            log(f"{o['batch']}: already verified")
            continue
        for attempt in range(6):
            if dst.exists() and dst.stat().st_size == o["size"]:
                break
            log(f"{o['batch']}: fetching ({dst.stat().st_size if dst.exists() else 0} / {o['size']} bytes present)")
            subprocess.run(["curl", "-sS", "-L", "--fail", "-C", "-", "-A", UA, "--retry", "3", "--retry-delay", "10",
                            "-o", str(dst), o["url"]], check=False)
            time.sleep(2)
        size = dst.stat().st_size if dst.exists() else 0
        if size != o["size"]:
            log(f"{o['batch']}: SIZE MISMATCH {size} != {o['size']}; stopping")
            sys.exit(2)
        h = sha256(dst)
        if h != o["sha256"]:
            log(f"{o['batch']}: SHA256 MISMATCH {h} != {o['sha256']}; stopping")
            sys.exit(3)
        ok.write_text(h + "\n")
        log(f"{o['batch']}: {size} bytes, sha256 ok")
        time.sleep(2)
    log(f"{route}: all archives present and verified")


if __name__ == "__main__":
    main()
