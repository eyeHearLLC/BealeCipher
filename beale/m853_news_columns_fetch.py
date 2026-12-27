"""M8.53 (ledger H271): fetch the word-coordinate files listed in the planned manifest.

    .venv/bin/python -I beale/m853_news_columns_fetch.py [pilot|rest ...]   # default: pilot, then rest

Approved 2026-12-06: all 2,213 files of
data/raw/ia_va_news_chocr.planned_manifest.tsv, 2,385,145,685 bytes. Anything else needs a new approval.

Reads  data/raw/ia_va_news_chocr.planned_manifest.tsv
Writes data/raw/ia_va_news_chocr/<identifier>/<identifier>_chocr.html.gz
       data/raw/ia_va_news_chocr.fetched.tsv   (one row per file, failures included; note `verified` on success)
       data/raw/ia_va_news_chocr.download.log  (progress)
One file at a time, resumable (curl -C -), at least 1.5 s between requests, a generic User-Agent, TLS
verification on. Each file is checked against the manifest's exact size and md5; a verified file gets a
.ok marker and is skipped on a rerun. The files are untrusted input: nothing here parses them.
"""
import csv
import hashlib
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw"
MAN = RAW / "ia_va_news_chocr.planned_manifest.tsv"
FETCHED = RAW / "ia_va_news_chocr.fetched.tsv"
LOG = RAW / "ia_va_news_chocr.download.log"
DEST = RAW / "ia_va_news_chocr"
UA = "generic-research-client/0.1"
GAP = 1.5
COLS = ["fetched_at_utc", "id", "tier", "url", "local_path", "size_bytes", "expected_bytes", "md5", "note"]


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log(msg):
    with LOG.open("a") as f:
        f.write(f"{now()} {msg}\n")


def md5(p):
    h = hashlib.md5()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    tiers = sys.argv[1:] or ["pilot", "rest"]
    rows = [r for r in csv.DictReader(open(MAN), delimiter="\t") if r["exact_size_bytes"]]
    if not FETCHED.exists():
        FETCHED.write_text("\t".join(COLS) + "\n")
    ok = bad = skipped = 0
    for tier in tiers:
        todo = [r for r in rows if r["tier"] == tier]
        log(f"start tier {tier}: {len(todo)} files")
        for n, r in enumerate(todo, 1):
            out = DEST / r["filename"]
            mark = out.with_name(out.name + ".ok")
            if mark.exists():
                skipped += 1
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            want, size = r["md5"], int(r["exact_size_bytes"])
            good, have, got = False, 0, ""
            for attempt in range(1, 5):
                p = subprocess.run(["curl", "-sS", "-L", "-C", "-", "--retry", "5", "--retry-delay", "30",
                                    "-A", UA, "-o", str(out), r["url"]], capture_output=True, text=True)
                have = out.stat().st_size if out.exists() else 0
                got = md5(out) if have == size else ""
                if got == want:
                    good = True
                    break
                log(f"{r['id']} try {attempt}: check failed (curl {p.returncode}, size {have} vs {size})")
                if have >= size and out.exists():
                    out.unlink()  # full size with a wrong checksum cannot be resumed
                time.sleep(60)
            note = "verified" if good else "NOT FETCHED: check failed after 4 tries"
            with FETCHED.open("a") as f:
                f.write("\t".join(str(x) for x in [now(), r["id"], tier, r["url"], out.relative_to(ROOT), have,
                                                   size, got, note]) + "\n")
            if good:
                mark.touch()
                ok += 1
            else:
                bad += 1
            if n % 50 == 0 or not good:
                log(f"tier {tier} {n}/{len(todo)}: {ok} fetched, {skipped} already verified, {bad} failed")
            time.sleep(GAP)
        log(f"done tier {tier}: {ok} fetched, {skipped} already verified, {bad} failed (running totals)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
