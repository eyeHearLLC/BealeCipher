"""M8.86 (ledger H304): fetch the tier T2 text layers (US serials and other US items, 1801-1822) of
data/raw/ia_t2.planned_manifest.tsv.

    .venv/bin/python -I beale/m886_fetch.py

Approved 2026-12-13 on the estimate 7.48 GB
(95% interval 6.38-8.59 GB), on the condition that the exact total lies inside 6,380,000,000-8,590,000,000
bytes. This script takes the rows marked REC=fetch, refuses to start if their exact total lies outside that
interval, and fetches nothing else.

Writes data/raw/ia_t2/<identifier>/<file>_djvu.txt   (untracked)
       data/raw/ia_t2.manifest.tsv   (tracked: one row per file and try outcome)
       data/raw/ia_t2.fetch.log      (tracked)
       data/derived/ia_t2/FETCH_COMPLETE when the fetch ends (M8.85 phase 2 waits for it before any
       archive.org request of its own)
One request at a time, at least GAP s between request starts, curl, a generic User-Agent, TLS verification
on, resumable (curl -C -). Redirects only over https and only to hosts under archive.org. Each file is
checked against the manifest's exact size and md5; its sha256 is recorded; a verified file gets a .ok
marker and is skipped on a rerun. Nothing here parses the files. Failures get one more pass at the end.
"""
import csv
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw"
PLANNED = RAW / "ia_t2.planned_manifest.tsv"
MAN = RAW / "ia_t2.manifest.tsv"
LOG = RAW / "ia_t2.fetch.log"
DEST = RAW / "ia_t2"
STOP = RAW / "ia_t2.STOP"
DONE_FLAG = ROOT / "data/derived/ia_t2/FETCH_COMPLETE"
UA = "generic-research-client/0.1"
GAP = 1.1
APPROVED_LOW, APPROVED_HIGH = 6_380_000_000, 8_590_000_000
COLS = ["fetched_at_utc", "id", "ia_identifier", "url", "final_url", "local_path", "size_bytes", "expected_bytes",
        "md5_ok", "sha256", "note"]


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log(msg):
    with LOG.open("a") as f:
        f.write(f"{now()} {msg}\n")
    print(msg, flush=True)


def digests(p):
    m, s = hashlib.md5(), hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            m.update(chunk)
            s.update(chunk)
    return m.hexdigest(), s.hexdigest()


def on_host(url):
    h = (urlsplit(url).hostname or "").lower()
    return urlsplit(url).scheme == "https" and (h == "archive.org" or h.endswith(".archive.org"))


def approved_rows():
    rows = [r for r in csv.DictReader(PLANNED.open(encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)
            if r["tier"] == "T2" and "REC=fetch" in r["notes"] and r["exact_size_bytes"]]
    if any("REC=pending" in r["notes"] for r in csv.DictReader(PLANNED.open(encoding="utf-8"), delimiter="\t",
                                                               quoting=csv.QUOTE_NONE)):
        sys.exit("the manifest still has unsized rows; finish m886_manifest.py size and write first")
    b = sum(int(r["exact_size_bytes"]) for r in rows)
    if not APPROVED_LOW <= b <= APPROVED_HIGH:
        sys.exit(f"exact total {b} bytes lies outside the approved interval {APPROVED_LOW}-{APPROVED_HIGH}: not fetching")
    for r in rows:
        if not on_host(r["url"]) or ".." in r["filename"] or r["filename"].startswith("/"):
            sys.exit(f"refusing row {r['id']}: {r['url']} {r['filename']}")
    return rows, b


def done_ids():
    if not MAN.exists():
        return set()
    return {r["id"] for r in csv.DictReader(MAN.open(), delimiter="\t") if r["note"] == "verified"}


_last = [0.0]


def fetch_one(r):
    out = DEST / r["filename"]
    out.parent.mkdir(parents=True, exist_ok=True)
    size, want = int(r["exact_size_bytes"]), r["md5"]
    good, note, final, have, sha, md5ok = False, "", "", 0, "", ""
    for attempt in range(1, 5):
        wait = GAP - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        p = subprocess.run(["curl", "-sS", "-L", "--max-redirs", "5", "--proto", "=https", "--proto-redir", "=https",
                            "-C", "-", "--connect-timeout", "30", "--max-time", "1800",
                            "-A", UA, "-o", str(out), "-w", "%{url_effective}\t%{http_code}", r["url"]],
                           capture_output=True, text=True)
        final, _, code = p.stdout.strip().partition("\t")
        if code not in ("200", "206", "416") and out.exists():
            out.unlink()   # an error page must not stay in the file, or the next try resumes after it
        have = out.stat().st_size if out.exists() else 0
        if final and not on_host(final):
            note = f"SKIPPED: off-host redirect to {urlsplit(final).hostname}"
            log(f"{r['id']} {r['ia_identifier']}: {note}")
            if out.exists():
                out.unlink()
            have = 0
            break
        if have == size:
            got, sha = digests(out)
            md5ok = "yes" if got == want else "no"
            if got == want:
                good, note = True, "verified"
                break
            note = f"SKIPPED: md5 mismatch at full size ({got} vs {want})"
            log(f"{r['id']} try {attempt}: {note}")
            out.unlink()
            have, sha = 0, ""
        elif have > size:
            note = f"SKIPPED: size {have} larger than manifest {size}"
            log(f"{r['id']} try {attempt}: {note} (curl {p.returncode}, http {code})")
            out.unlink()
            have = 0
        else:
            note = f"SKIPPED: size {have} vs manifest {size} after 4 tries (curl {p.returncode}, http {code})"
            log(f"{r['id']} try {attempt}: size {have} vs {size} (curl {p.returncode}, http {code}: {p.stderr.strip()[:200]})")
            if code in ("404", "403", "410"):
                note = f"SKIPPED: http {code}"
                if out.exists():
                    out.unlink()
                have = 0
                break
        time.sleep(min(60, 10 * attempt))
    with MAN.open("a") as f:
        f.write("\t".join(str(x) for x in [now(), r["id"], r["ia_identifier"], r["url"], final,
                                           out.relative_to(ROOT), have, size, md5ok, sha, note]) + "\n")
    if good:
        out.with_name(out.name + ".ok").touch()
    return good


def main():
    rows, total = approved_rows()
    if not MAN.exists():
        MAN.write_text("\t".join(COLS) + "\n")
    have_rows = done_ids()
    ok = skipped = 0
    bad = []
    log(f"FETCH START: {len(rows)} approved T2 files, {total} bytes")
    for n, r in enumerate(rows, 1):
        if STOP.exists():
            log("stopped by STOP file")
            sys.exit(3)
        out = DEST / r["filename"]
        if out.with_name(out.name + ".ok").exists() and r["id"] in have_rows:
            skipped += 1
            continue
        if fetch_one(r):
            ok += 1
        else:
            bad.append(r)
        if n % 100 == 0:
            log(f"{n}/{len(rows)}: {ok} fetched, {skipped} already verified, {len(bad)} skipped or failed")
    if bad:
        log(f"retry pass for {len(bad)} files")
        bad = [r for r in bad if not fetch_one(r)]
    ver = done_ids()
    vbytes = sum(int(r["exact_size_bytes"]) for r in rows if r["id"] in ver)
    log(f"FETCH COMPLETE: {ok} fetched this run, {skipped} already verified, {len(bad)} failed; "
        f"{len(ver)} of {len(rows)} verified, {vbytes} of {total} bytes")
    DONE_FLAG.parent.mkdir(parents=True, exist_ok=True)
    DONE_FLAG.write_text(json.dumps({"at": now(), "approved_files": len(rows), "approved_bytes": total,
                                     "verified_files": len(ver), "verified_bytes": vbytes,
                                     "failed": [r["id"] for r in bad]}, indent=1) + "\n")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
