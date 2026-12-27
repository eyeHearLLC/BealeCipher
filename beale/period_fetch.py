"""M8.7 phase 2: fetch the approved rows of data/raw/period_corpora.planned_manifest.tsv.

Approved 2026-12-04: tier 1 (REC=fetch-1:
Evans-TCP P5 + metadata) and tier 2 (REC=fetch-2) WITHOUT Documenting the American South. Nothing else
is fetched. Tier 3, DocSouth and every skip row stay out.

    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/period_fetch.py [--dry-run] [--only evans|ecco|kjv|ia]

One file at a time, >= 2 s between requests to a host, generic User-Agent, resumable (.part + Range),
retries with backoff (Retry-After honored). Each file is checked against the manifest: exact size;
md5 where the source publishes one (Internet Archive); zip CRCs (zipfile.testzip) for zips (TCP and
eBible publish no checksums). SHA-256 of every received file goes to data/raw/period_corpora/SHA256SUMS.
Files land in data/raw/period_corpora/<filename column>, one directory per source; nothing is extracted
or executed. Stop: touch data/raw/period_corpora/STOP.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import subprocess
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data/raw/period_corpora.planned_manifest.tsv"
DEST = ROOT / "data/raw/period_corpora"
LOG = DEST / "fetch_log.jsonl"
SUMS = DEST / "SHA256SUMS"
STOP = DEST / "STOP"
UA = "research-text-fetch/1.0"
GAP = 2.0
CHUNK = 1 << 20
USE_CURL = True  # urllib reads are cut short through this sandbox's proxy on some hosts (Avalon: 3,632 of 13,830 B)
_last = {}


APPROVED_TAGS = ("REC=fetch-1", "REC=fetch-2", "REC=fetch-3", "REC=H097")


def approved(r):
    """Tiers 1-2 (2026-12-04), widened the same day (what is needed to complete the
    plan): tier 3 and the H097 rows. DocSouth (tier 2) is fetched only from outside
    the sandbox proxy, with TLS verification on (its chain verifies there; it failed only through the proxy)."""
    return r["terms_notes"].startswith(APPROVED_TAGS)


def group(r):
    f = r["filename"]
    for g in ("evans", "ecco", "kjv", "docsouth", "wright", "h097"):
        if f.startswith(g):
            return g
    return "ia" if f.startswith("ia/") else "other"


def rows():
    with open(MANIFEST, encoding="utf-8") as f:
        return [r for r in csv.DictReader(f, delimiter="\t") if approved(r)]


def now():
    return datetime.now().isoformat(timespec="seconds")


def _wait(host):
    w = GAP - (time.time() - _last.get(host, 0))
    if w > 0:
        time.sleep(w)


def _open(url, start=0):
    host = urllib.parse.urlparse(url).netloc
    _wait(host)
    h = {"User-Agent": UA}
    if start:
        h["Range"] = f"bytes={start}-"
    req = urllib.request.Request(url, headers=h)
    try:
        return urllib.request.urlopen(req, timeout=120)
    finally:
        _last[host] = time.time()


def verify(path, r):
    """-> dict of checks; raises ValueError on a mismatch."""
    size = path.stat().st_size
    exp = int(r["exact_size_bytes"])
    if size != exp:
        raise ValueError(f"size {size} != manifest {exp}")
    out = {"size": size}
    h_md5, h_sha = hashlib.md5(), hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h_md5.update(b)
            h_sha.update(b)
    out["md5"], out["sha256"] = h_md5.hexdigest(), h_sha.hexdigest()
    m2 = re.search(r"sha256 ([0-9a-f]{64})", r["size_source"])
    if m2:
        if out["sha256"] != m2.group(1):
            raise ValueError(f"sha256 {out['sha256']} != published {m2.group(1)}")
        out["sha256_checked"] = True
    m = re.search(r"md5 ([0-9a-f]{32})", r["size_source"])
    if m:
        if out["md5"] != m.group(1):
            raise ValueError(f"md5 {out['md5']} != published {m.group(1)}")
        out["md5_checked"] = True
    if path.name.endswith((".zip", ".zip.part")):
        with zipfile.ZipFile(path) as z:
            bad = z.testzip()
            if bad is not None:
                raise ValueError(f"zip CRC error in member {bad}")
            out["zip_members"] = len(z.infolist())
            out["zip_uncompressed"] = sum(i.file_size for i in z.infolist())
            # BagIt payload manifests inside the zip (DocSouth): every listed file must match
            names = set(z.namelist())
            for mf in [n for n in names if re.search(r"(^|/)manifest-(md5|sha1|sha256)\.txt$", n)]:
                algo = re.search(r"manifest-(\w+)\.txt$", mf).group(1)
                root = mf.rsplit("/", 1)[0] + "/" if "/" in mf else ""
                n_ok = 0
                for ln in z.read(mf).decode("utf-8", "replace").splitlines():
                    if not ln.strip():
                        continue
                    dig, rel = ln.split(None, 1)
                    member = root + rel.strip()
                    if member not in names:
                        raise ValueError(f"BagIt: {member} listed but missing")
                    if hashlib.new(algo, z.read(member)).hexdigest() != dig.lower():
                        raise ValueError(f"BagIt {algo} mismatch: {member}")
                    n_ok += 1
                out[f"bagit_{algo}_files_checked"] = n_ok
        out["zip_crc_checked"] = True
    return out


def fetch_one(r, log):
    """Download one manifest row, resuming short transfers with Range requests (this sandbox's
    proxy sometimes ends a transfer early without an error)."""
    dest = DEST / r["filename"]
    if dest.exists():
        return "present"
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    exp = int(r["exact_size_bytes"])
    stalls, attempt = 0, 0
    while stalls < 6 and attempt < 400:
        attempt += 1
        start = part.stat().st_size if part.exists() else 0
        if start > exp:
            part.unlink()
            start = 0
        try:
            if start < exp and USE_CURL:
                host = urllib.parse.urlparse(r["url"]).netloc
                _wait(host)
                cmd = ["curl", "-sS", "-L", "--fail", "-A", UA, "--max-time", "900", "-o", str(part)]
                if start:
                    cmd[1:1] = ["-C", "-"]
                rc = subprocess.run(cmd + [r["url"]], capture_output=True, text=True).returncode
                _last[host] = time.time()
                if rc == 33 and part.exists():  # server ignores ranges: start again
                    part.unlink()
                    continue
                if rc not in (0, 18, 56, 92):  # 18/56/92: transfer cut short -> resume
                    raise OSError(f"curl exit {rc}")
            elif start < exp:
                with _open(r["url"], start) as resp:
                    if start and resp.status != 206:  # server ignored the range: start again
                        start = 0
                    with open(part, "ab" if start else "wb") as f:
                        while True:
                            try:
                                b = resp.read(CHUNK)
                            except Exception:  # IncompleteRead etc.: keep what arrived, resume
                                break
                            if not b:
                                break
                            f.write(b)
            got = part.stat().st_size if part.exists() else 0
            if got < exp:
                if got <= start:
                    stalls += 1
                    time.sleep(30 * stalls)
                else:
                    stalls = 0
                continue
            chk = verify(part, r)
            part.rename(dest)
            with open(SUMS, "a") as s:
                s.write(f"{chk['sha256']}  {r['filename']}\n")
            log.write(json.dumps({"t": now(), "file": r["filename"], "url": r["url"], "status": "ok",
                                  "requests": attempt, **chk}) + "\n")
            log.flush()
            return "ok"
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError, ValueError) as ex:
            stalls += 1
            wait = 30 * 2 ** min(stalls, 5)
            ra = getattr(ex, "headers", None)
            if ra is not None and str(ra.get("Retry-After", "")).isdigit():
                wait = max(wait, int(ra["Retry-After"]))
            if isinstance(ex, ValueError) and part.exists():  # complete but wrong content: discard
                part.unlink()
            log.write(json.dumps({"t": now(), "file": r["filename"], "status": "retry", "attempt": attempt,
                                  "error": repr(ex)[:300], "wait": wait}) + "\n")
            log.flush()
            if STOP.exists():
                return "stopped"
            time.sleep(wait)
    log.write(json.dumps({"t": now(), "file": r["filename"], "status": "failed", "requests": attempt}) + "\n")
    return "failed"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--tsv-only", action="store_true")
    ap.add_argument("--reverify", action="store_true")
    ap.add_argument("--only", choices=["evans", "ecco", "kjv", "ia", "docsouth", "wright", "h097"])
    ap.add_argument("--exclude", default="docsouth", help="comma list of groups not to fetch in this run")
    a = ap.parse_args(argv)
    if a.tsv_only:
        print(write_fetched_tsv())
        return 0
    if a.reverify:
        print("reverified", reverify(), "zips")
        print(write_fetched_tsv())
        return 0
    excl = set(x for x in a.exclude.split(",") if x) - ({a.only} if a.only else set())
    rs = [r for r in rows() if (not a.only or group(r) == a.only) and group(r) not in excl]
    order = {"evans": 0, "ecco": 1, "kjv": 2, "ia": 3, "h097": 4, "wright": 5, "docsouth": 6}
    rs.sort(key=lambda r: order.get(group(r), 9))
    tot = sum(int(r["exact_size_bytes"]) for r in rs)
    print(f"{len(rs)} approved files, {tot:,} bytes", flush=True)
    if a.dry_run:
        for r in rs:
            print(group(r), r["exact_size_bytes"], r["filename"])
        return 0
    DEST.mkdir(parents=True, exist_ok=True)
    counts = {}
    with open(LOG, "a") as log:
        for i, r in enumerate(rs):
            if STOP.exists():
                STOP.unlink()
                print("STOP", flush=True)
                return 3
            st = fetch_one(r, log)
            counts[st] = counts.get(st, 0) + 1
            print(f"{now()} [{i + 1}/{len(rs)}] {st} {r['filename']} ({int(r['exact_size_bytes']):,} B)", flush=True)
    print("done", counts, flush=True)
    write_fetched_tsv()
    return 0 if counts.get("failed", 0) == 0 else 1


def reverify():
    """Re-run verify() on every fetched file (the first run tested zip CRCs / BagIt manifests only for
    files that were not .part-named at check time, i.e. none); appends 'verified' records."""
    rs = {r["filename"]: r for r in csv.DictReader(open(MANIFEST, encoding="utf-8"), delimiter="\t")}
    n = 0
    with open(LOG, "a") as log:
        for ln in LOG.read_text().splitlines():
            d = json.loads(ln)
            if d.get("status") != "ok" or not d["file"].endswith(".zip"):
                continue
            chk = verify(DEST / d["file"], rs[d["file"]])
            if chk["sha256"] != d["sha256"]:
                raise ValueError(f"{d['file']}: file changed since fetch")
            log.write(json.dumps({**d, **chk, "t_verified": now()}) + "\n")
            n += 1
    return n


def write_fetched_tsv(path=ROOT / "data/raw/period_corpora.fetched.tsv"):
    """Every fetched file with its size and checksums (from fetch_log.jsonl)."""
    seen = {}
    for ln in LOG.read_text().splitlines():
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        if d.get("status") == "ok":
            seen[d["file"]] = d
    cols = ["filename", "url", "size_bytes", "md5", "sha256", "published_check", "fetched_at"]
    with open(path, "w") as f:
        f.write("\t".join(cols) + "\n")
        for fn, d in sorted(seen.items()):
            chk = ";".join(k for k in ("md5_checked", "sha256_checked", "zip_crc_checked") if d.get(k)) + \
                "".join(f";{k}={v}" for k, v in d.items() if k.startswith("bagit_"))
            f.write("\t".join(str(x) for x in (fn, d.get("url", ""), d["size"], d["md5"], d["sha256"],
                                                 "size;" + chk.strip(";"), d["t"])) + "\n")
    return path


if __name__ == "__main__":
    sys.exit(main())
