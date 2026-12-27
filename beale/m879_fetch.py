"""M8.79 phase 2: polite fetch of the approved real-names files RN01-RN07.

Approved 2026-12-10: the 7 real-names
files (RN01-RN07, 5,528,799 bytes). RN08-RN12 are NOT approved and are refused here.

Rules: >= 1.5 s between requests to one host, generic User-Agent, TLS verification on,
resumable (curl -C -), sha256 and size recorded, a file is rejected if its size differs
from the manifest by more than 3% or if a redirect leaves the manifest URL's host.

Writes data/raw/real_names/<id>/<filename>, data/raw/real_names.manifest.tsv (tracked)
and appends to data/raw/real_names.fetch.log.

Usage: .venv/bin/python -I beale/m879_fetch.py
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import os
import subprocess
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
PLANNED = os.path.join(RAW, "real_names.planned_manifest.tsv")
OUTDIR = os.path.join(RAW, "real_names")
MANIFEST = os.path.join(RAW, "real_names.manifest.tsv")
LOG = os.path.join(RAW, "real_names.fetch.log")
UA = "Mozilla/5.0 (compatible; research-fetcher/1.0)"
APPROVED = ["RN01", "RN02", "RN03", "RN04", "RN05", "RN06", "RN07"]
MIN_GAP = 1.5
TOL = 0.03

_last: dict[str, float] = {}


def log(msg: str) -> None:
    line = f"{dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}\t{msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def wait(host: str) -> None:
    gap = time.time() - _last.get(host, 0.0)
    if gap < MIN_GAP:
        time.sleep(MIN_GAP - gap)
    _last[host] = time.time()


def sha256(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 16), b""):
            h.update(b)
    return h.hexdigest()


def main() -> int:
    rows = {r["id"]: r for r in csv.DictReader(open(PLANNED), delimiter="\t")}
    out_rows = []
    ok_all = True
    for rid in APPROVED:
        r = rows[rid]
        url, fn, want = r["url"], r["filename"], int(r["exact_size_bytes"])
        host = urllib.parse.urlparse(url).netloc
        d = os.path.join(OUTDIR, rid)
        os.makedirs(d, exist_ok=True)
        out = os.path.join(d, fn)
        status = "ok"
        if os.path.exists(out) and abs(os.path.getsize(out) - want) <= TOL * want:
            log(f"{rid}\tskip (already present)\t{out}")
            final = url
        else:
            tmp = out + ".part"
            wait(host)
            # -L follows redirects; the final URL's host is checked below. TLS verification is curl's default.
            cmd = ["curl", "-s", "-S", "-L", "--fail", "--proto", "=https", "--proto-redir", "=https",
                   "-m", "600", "--max-filesize", str(int(want * 1.5) + 100000), "-A", UA,
                   "-C", "-", "-o", tmp, "-w", "%{url_effective}", url]
            p = subprocess.run(cmd, capture_output=True, text=True)
            if p.returncode != 0:
                log(f"{rid}\tFAIL curl {p.returncode}: {p.stderr.strip()}\t{url}")
                ok_all = False
                continue
            final = p.stdout.strip()
            fhost = urllib.parse.urlparse(final).netloc
            # archive.org download URLs redirect to its own storage nodes (ia*.us.archive.org)
            same = fhost == host or (host == "archive.org" and fhost.endswith(".archive.org"))
            if not same:
                log(f"{rid}\tREJECT redirect off host {host} -> {fhost}\t{final}")
                os.remove(tmp)
                ok_all = False
                continue
            n = os.path.getsize(tmp)
            if abs(n - want) > TOL * want:
                log(f"{rid}\tREJECT size {n} vs manifest {want}\t{url}")
                os.rename(tmp, tmp + ".rejected")
                ok_all = False
                continue
            os.replace(tmp, out)
        n = os.path.getsize(out)
        h = sha256(out)
        status = "ok" if n == want else f"ok (size differs from manifest by {n - want:+d} bytes)"
        log(f"{rid}\t{status}\t{n}\t{h}\t{final}")
        out_rows.append([rid, url, final, os.path.relpath(out, ROOT), str(want), str(n), h,
                         dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), r["license_terms"]])
    with open(MANIFEST, "w") as f:
        f.write("id\turl\tfinal_url\tlocal_path\tmanifest_bytes\tbytes\tsha256\tfetched_utc\tlicense_terms\n")
        for row in out_rows:
            f.write("\t".join(row) + "\n")
    total = sum(int(r[5]) for r in out_rows)
    log(f"done: {len(out_rows)} of {len(APPROVED)} files, {total} bytes")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
