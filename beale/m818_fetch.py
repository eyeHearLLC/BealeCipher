"""M8.18 polite fetcher: one file at a time, >= 1 s apart per host, generic User-Agent.

Every downloaded file is logged in data/raw/m818/fetched.tsv with its URL, local
path, size and sha256. Fetched content is data only; read it with `python -I`.

Usage:
    .venv/bin/python -I -m beale.m818_fetch URL NAME [--sub DIR]
    .venv/bin/python -I beale/m818_fetch.py URL NAME [--sub DIR]

Approved 2026-12-04 (what the plan needs
to be complete); public-domain texts and freely
available documents only. Nothing behind a sign-in, license or paywall.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "m818")
LOG = os.path.join(RAW, "fetched.tsv")
STAMP = os.path.join(RAW, ".last_request.json")
UA = "Mozilla/5.0 (compatible; research-fetcher/1.0)"
MIN_GAP = 1.5  # seconds between requests to one host


def _wait(host: str) -> None:
    last = {}
    if os.path.exists(STAMP):
        try:
            last = json.load(open(STAMP))
        except Exception:
            last = {}
    t = last.get(host, 0.0)
    gap = time.time() - t
    if gap < MIN_GAP:
        time.sleep(MIN_GAP - gap)
    last[host] = time.time()
    json.dump(last, open(STAMP, "w"))


def fetch(url: str, name: str, sub: str = "", max_bytes: int = 200_000_000, log: bool = True) -> str:
    host = urllib.parse.urlparse(url).netloc
    _wait(host)
    d = os.path.join(RAW, sub) if sub else RAW
    os.makedirs(d, exist_ok=True)
    out = os.path.join(d, name)
    tmp = out + ".part"
    # curl, not urllib: urllib truncated chunked loc.gov responses through the sandbox proxy
    r = subprocess.run(["curl", "-s", "-S", "-L", "--fail", "-m", "300", "--max-filesize", str(max_bytes),
                        "-A", UA, "-o", tmp, "-w", "%{url_effective}", url], capture_output=True, text=True)
    if r.returncode != 0:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise RuntimeError(f"curl failed ({r.returncode}): {r.stderr.strip()} {url}")
    final_url = r.stdout.strip()
    h = hashlib.sha256()
    n = 0
    with open(tmp, "rb") as f:
        for b in iter(lambda: f.read(1 << 16), b""):
            h.update(b); n += len(b)
    os.replace(tmp, out)
    if log:
        new = not os.path.exists(LOG)
        with open(LOG, "a") as f:
            if new:
                f.write("utc\turl\tfinal_url\tlocal_path\tbytes\tsha256\n")
            f.write("\t".join([
                dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                url, final_url, os.path.relpath(out, ROOT), str(n), h.hexdigest(),
            ]) + "\n")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("name")
    ap.add_argument("--sub", default="")
    ap.add_argument("--max-bytes", type=int, default=200_000_000)
    a = ap.parse_args(argv)
    p = fetch(a.url, a.name, a.sub, a.max_bytes)
    print(p, os.path.getsize(p))


if __name__ == "__main__":
    sys.exit(main())


def log_file(path: str, url: str) -> None:
    """Log a file fetched by another route (e.g. an earlier curl call) in fetched.tsv."""
    h = hashlib.sha256(open(path, "rb").read()).hexdigest()
    new = not os.path.exists(LOG)
    with open(LOG, "a") as f:
        if new:
            f.write("utc\turl\tfinal_url\tlocal_path\tbytes\tsha256\n")
        f.write("\t".join([dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), url, url,
                           os.path.relpath(path, ROOT), str(os.path.getsize(path)), h]) + "\n")
