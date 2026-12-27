"""M8.82 (ledger H300), phase 2: fetch the approved T1 text layers of the IA 1801-1822 rest manifest.

    .venv/bin/python -I beale/m882_fetch.py

Approved 2026-12-10: exactly the tier T1 rows
of data/raw/ia_1801_1822_rest.planned_manifest.tsv marked REC=fetch that have a text layer: 8,195
`_djvu.txt` files, 5,904,994,301 bytes. Not T2, T3, T4 or X; the script refuses any other row.

Reads  data/raw/ia_1801_1822_rest.planned_manifest.tsv
Writes data/raw/ia_1801_1822_rest/<identifier>/<file>_djvu.txt   (untracked)
       data/raw/ia_1801_1822_rest.manifest.tsv   (tracked: one row per file, failures included)
       data/raw/ia_1801_1822_rest.fetch.log      (tracked: progress, mismatches, redirects)
One request at a time, at least GAP s between request starts, curl (urllib drops connections through the
sandbox proxy), a generic User-Agent, TLS verification on, resumable (curl -C -). Redirects are followed
only over https and only to hosts under archive.org; a file whose final URL is on another host is deleted
and skipped. Each file is checked against the manifest's exact size and md5 and its sha256 is recorded;
a verified file gets a .ok marker and is skipped on a rerun. Nothing here parses the files.
"""
import csv
import hashlib
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw"
PLANNED = RAW / "ia_1801_1822_rest.planned_manifest.tsv"
MAN = RAW / "ia_1801_1822_rest.manifest.tsv"
LOG = RAW / "ia_1801_1822_rest.fetch.log"
DEST = RAW / "ia_1801_1822_rest"
STOP = RAW / "ia_1801_1822_rest.STOP"
UA = "generic-research-client/0.1"
GAP = 1.1
APPROVED_N, APPROVED_BYTES = 8195, 5_904_994_301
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
    rows = [r for r in csv.DictReader(PLANNED.open(), delimiter="\t")
            if r["tier"] == "T1" and "REC=fetch" in r["notes"] and r["exact_size_bytes"]]
    n, b = len(rows), sum(int(r["exact_size_bytes"]) for r in rows)
    if (n, b) != (APPROVED_N, APPROVED_BYTES):
        sys.exit(f"approved set changed: {n} rows, {b} bytes; expected {APPROVED_N}, {APPROVED_BYTES}")
    for r in rows:
        if not on_host(r["url"]) or ".." in r["filename"] or r["filename"].startswith("/"):
            sys.exit(f"refusing row {r['id']}: {r['url']} {r['filename']}")
    return rows


def done_ids():
    if not MAN.exists():
        return set()
    return {r["id"] for r in csv.DictReader(MAN.open(), delimiter="\t") if r["note"] == "verified"}


def main():
    rows = approved_rows()
    if not MAN.exists():
        MAN.write_text("\t".join(COLS) + "\n")
    have_rows = done_ids()
    ok = bad = skipped = 0
    t_last = 0.0
    log(f"FETCH START: {len(rows)} approved T1 files, {APPROVED_BYTES} bytes")
    for n, r in enumerate(rows, 1):
        if STOP.exists():
            log("stopped by STOP file")
            sys.exit(3)
        out = DEST / r["filename"]
        mark = out.with_name(out.name + ".ok")
        if mark.exists() and r["id"] in have_rows:
            skipped += 1
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        size, want = int(r["exact_size_bytes"]), r["md5"]
        good, note, final, have, sha, md5ok = False, "", "", 0, "", ""
        for attempt in range(1, 5):
            wait = GAP - (time.time() - t_last)
            if wait > 0:
                time.sleep(wait)
            t_last = time.time()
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
            mark.touch()
            ok += 1
        else:
            bad += 1
        if n % 100 == 0 or not good:
            log(f"{n}/{len(rows)}: {ok} fetched, {skipped} already verified, {bad} skipped or failed")
    log(f"FETCH COMPLETE: {ok} fetched this run, {skipped} already verified, {bad} skipped or failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
