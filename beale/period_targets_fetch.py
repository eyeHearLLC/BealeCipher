"""Fetch the approved Internet Archive text layers of a targeted manifest, politely and resumably.

    .venv/bin/python -I beale/period_targets_fetch.py period_targets_ia      # resumable: rerun the same command

Reads  data/raw/<name>.planned_manifest.tsv (made by beale/period_targets_manifest.py); only rows whose notes
       say REC=fetch are fetched.
Writes data/raw/<name>/<filename>, data/raw/<name>.fetched.tsv (one row per file, failures included) and
       data/raw/<name>.download.log.
Each file: curl -C - (resumable), then exact size and md5 checked against the manifest (the archive's own
metadata). One file at a time, at least 3 s between requests (another workstream also uses archive.org), a
generic User-Agent, TLS verification on. Approved 2026-12-05:
period_targets_ia, 76 files, 124,756,916 bytes. Any other manifest needs its own approval first.
"""
import csv
import hashlib
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw"
UA = "generic-research-client/0.1"
GAP = 3.0
# Approved lists (files, bytes). ia_virginia_1801_1822: the recommended
# 2,404 (2026-12-06), which skips the 895 Alexandria Gazette issues of 1816-1819 flagged as probable
# duplicates of Chronicling America pages already scanned in M8.8.
APPROVED = {"period_targets_ia": (76, 124756916), "ia_virginia_1801_1822": (2404, 296350238)}
EXCLUDE_NOTE = {"ia_virginia_1801_1822": "POSSIBLE DUPLICATE"}


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def md5_of(p):
    h = hashlib.md5()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main(name):
    rows = [r for r in csv.DictReader((RAW / f"{name}.planned_manifest.tsv").open(), delimiter="\t") if "REC=fetch" in r["notes"]]
    if name in EXCLUDE_NOTE:  # the approved subset of a manifest
        rows = [r for r in rows if EXCLUDE_NOTE[name] not in r["notes"]]
    if name in APPROVED:
        got = (len(rows), sum(int(r["exact_size_bytes"]) for r in rows))
        if got != APPROVED[name]:
            raise SystemExit(f"{name}: {got} does not match the approved {APPROVED[name]}")
    log = (RAW / f"{name}.download.log").open("a")
    fetched = RAW / f"{name}.fetched.tsv"
    if not fetched.exists():
        fetched.write_text("fetched_at_utc\tid\turl\tlocal_path\tsize_bytes\texpected_bytes\tmd5\tnote\n")

    def say(msg):
        log.write(f"{now()} {msg}\n")
        log.flush()

    say(f"start {name}: {len(rows)} rows to fetch, {sum(int(r['exact_size_bytes']) for r in rows):,} bytes")
    ok = bad = skipped = 0
    for n, r in enumerate(rows, 1):
        out = RAW / name / r["filename"]
        marker = out.with_name(out.name + ".ok")
        if marker.exists():
            skipped += 1
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        want_size, want_md5 = int(r["exact_size_bytes"]), r["md5"]
        good, got, have = False, "", 0
        for attempt in range(1, 5):
            rc = subprocess.run(["curl", "-sS", "-L", "-C", "-", "--retry", "4", "--retry-delay", "20", "-A", UA,
                                 "-o", str(out), r["url"]]).returncode
            have = out.stat().st_size if out.exists() else 0
            got = md5_of(out) if have == want_size else ""
            if got == want_md5:
                good = True
                break
            say(f"{r['id']} try {attempt}: check failed (curl {rc}, size {have} vs {want_size}, md5 {got or '-'})")
            if have >= want_size and out.exists():
                out.unlink()  # full-size file with a wrong checksum cannot be resumed
            time.sleep(30)
        note = "verified" if good else "NOT FETCHED: size or md5 mismatch after 4 tries"
        with fetched.open("a") as f:
            f.write("\t".join([now(), r["id"], r["url"], str(out.relative_to(ROOT)), str(have), str(want_size), got, note]) + "\n")
        if good:
            marker.touch()
            ok += 1
            say(f"{n}/{len(rows)} ok {r['id']} {r['ia_identifier']} {want_size}")
        else:
            bad += 1
            say(f"{n}/{len(rows)} FAILED {r['id']} {r['ia_identifier']}")
        time.sleep(GAP)
    say(f"done {name}: {ok} fetched, {skipped} already verified, {bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
