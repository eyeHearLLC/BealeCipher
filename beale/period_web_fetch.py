"""Fetch the approved web-hosted period texts, politely and resumably, one process per host.

    .venv/bin/python -I beale/period_web_fetch.py list                 # write data/raw/period_web.files.tsv (no requests)
    .venv/bin/python -I beale/period_web_fetch.py fetch <host>         # resumable: rerun the same command

Approved 2026-12-05: manifest rows W005, W006, W007,
W016, W021, W023, W024, W025 and W026 of data/raw/period_web.planned_manifest.tsv, 4,510 files, 910,715,584
bytes. `list` expands those rows into one line per file from the manifest builder's per-file table
(data/derived/period_web/period_web_files.tsv) and refuses to write unless the totals match the approval.

`fetch` takes the files of one host in order: curl -C - (resumable), one request at a time with that host's
gap (loc.gov 7 s, CCEL 10 s as its robots.txt asks, others 2 s), a generic User-Agent, TLS verification on.
No host publishes checksums, so a file is `verified` when its size equals the size in the list; its sha256 is
recorded for later comparison. Rows go to data/raw/period_web.fetched.tsv, progress to
data/raw/period_web.<host>.download.log, files to data/raw/period_web/<row id>/.
"""
import csv
import hashlib
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw"
FILES = RAW / "period_web.files.tsv"
FETCHED = RAW / "period_web.fetched.tsv"
UA = "generic-research-client/0.1"
GAPS = {"tile.loc.gov": 7.0, "www.ccel.org": 10.0}
DEFAULT_GAP = 2.0
APPROVED_FILES, APPROVED_BYTES = 4510, 910715584
BUNDLES = {  # manifest row id -> bundle name in the builder's per-file table
    "W005": "American State Papers (1832-1861 printing)",
    "W006": "Elliot's Debates (1836 edition)",
    "W007": "Journals of the Continental Congress (1904-1937 edition)",
    "W016": "Statutes at Large vols 1-3, LoC page ALTO",
    "W021": "Richmond Daily Dispatch TEI",
    "W023": "Hening's Statutes at Large",
    "W025": "BCP 1789, Justus HTML edition",
}
SINGLE = ("W024", "W026")  # one file each; URL and size are in the manifest row itself


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def local_name(wid, url):
    parts = [unquote(p) for p in urlparse(url).path.split("/") if p]
    if url.endswith("/"):
        return f"{wid}/index.html"
    if wid == "W016":  # page files repeat their names across volumes
        return f"{wid}/{parts[-2]}/{parts[-1]}"
    return f"{wid}/{parts[-1]}"


def cmd_list():
    per = {}
    for r in csv.DictReader((ROOT / "data/derived/period_web/period_web_files.tsv").open(), delimiter="\t"):
        per.setdefault(r["bundle"], []).append(r)
    man = {r["id"]: r for r in csv.DictReader((RAW / "period_web.planned_manifest.tsv").open(), delimiter="\t")}
    out = []
    for wid, bundle in BUNDLES.items():
        rows = per[bundle]
        assert sum(int(r["content_length"]) for r in rows) == int(man[wid]["exact_size_bytes"]), wid
        out += [(wid, r["url"], local_name(wid, r["url"]), int(r["content_length"])) for r in rows]
    for wid in SINGLE:
        out.append((wid, man[wid]["url"], local_name(wid, man[wid]["url"]), int(man[wid]["exact_size_bytes"])))
    assert len({o[2] for o in out}) == len(out), "local names collide"
    assert (len(out), sum(o[3] for o in out)) == (APPROVED_FILES, APPROVED_BYTES), (len(out), sum(o[3] for o in out))
    with FILES.open("w") as f:
        f.write("row_id\thost\turl\tlocal_path\texpected_bytes\n")
        for wid, url, name, size in out:
            f.write(f"{wid}\t{urlparse(url).netloc}\t{url}\tdata/raw/period_web/{name}\t{size}\n")
    hosts = {}
    for wid, url, name, size in out:
        h = hosts.setdefault(urlparse(url).netloc, [0, 0])
        h[0] += 1
        h[1] += size
    print(f"{FILES.relative_to(ROOT)}: {len(out)} files, {sum(o[3] for o in out):,} bytes")
    for h, (n, b) in sorted(hosts.items()):
        print(f"  {h}: {n} files, {b:,} bytes")


def sha256_of(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def cmd_fetch(host):
    rows = [r for r in csv.DictReader(FILES.open(), delimiter="\t") if r["host"] == host]
    if not rows:
        raise SystemExit(f"no approved files on host {host}")
    gap = GAPS.get(host, DEFAULT_GAP)
    log = (RAW / f"period_web.{host}.download.log").open("a")
    if not FETCHED.exists():
        FETCHED.write_text("fetched_at_utc\trow_id\turl\tlocal_path\tsize_bytes\texpected_bytes\tsha256\tnote\n")

    def say(msg):
        log.write(f"{now()} {msg}\n")
        log.flush()

    say(f"start {host}: {len(rows)} files, {sum(int(r['expected_bytes']) for r in rows):,} bytes, gap {gap} s")
    ok = bad = skipped = 0
    for n, r in enumerate(rows, 1):
        out = ROOT / r["local_path"]
        marker = out.with_name(out.name + ".ok")
        if marker.exists():
            skipped += 1
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        want = int(r["expected_bytes"])
        good, have, code = False, 0, ""
        for attempt in range(1, 4):
            res = subprocess.run(["curl", "-sS", "-L", "-C", "-", "--retry", "3", "--retry-delay", "20", "-A", UA,
                                  "-w", "%{http_code}", "-o", str(out), r["url"]], capture_output=True, text=True)
            code = res.stdout.strip()[-3:]
            have = out.stat().st_size if out.exists() else 0
            if have == want and code in ("200", "206", "416"):
                good = True
                break
            say(f"{r['row_id']} {out.name} try {attempt}: HTTP {code}, size {have} vs {want}")
            if out.exists() and (have > want or code not in ("200", "206")):
                out.unlink()  # an error page or an over-long file cannot be resumed
            time.sleep(max(gap, 20))
        digest = sha256_of(out) if good else ""
        note = "verified (size)" if good else f"NOT FETCHED: HTTP {code}, size {have} vs {want} after 3 tries"
        with FETCHED.open("a") as f:
            f.write("\t".join([now(), r["row_id"], r["url"], r["local_path"], str(have), str(want), digest, note]) + "\n")
        if good:
            marker.touch()
            ok += 1
            if n % 25 == 0 or n == len(rows):
                say(f"{n}/{len(rows)} ok through {out.name}")
        else:
            bad += 1
            say(f"{n}/{len(rows)} FAILED {r['row_id']} {r['url']}")
        time.sleep(gap)
    say(f"done {host}: {ok} fetched, {skipped} already verified, {bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1] == "list":
        cmd_list()
    else:
        sys.exit(cmd_fetch(sys.argv[2]))
