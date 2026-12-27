"""Buried treasure joined to a cipher in American newspapers of 1870-1879 (background for the Beale pamphlet).

Extends pamphlet_context_news.py, unchanged, to the American Stories archives of the 1870s. Nothing is
scored against the ciphers. The ten files were approved on 2026-12-23
(24,262,763,309 bytes).

  manifest TREE.json   write data/raw/pamphlet_context_1870s.planned_manifest.tsv from the Hugging Face tree
  run [1876,1877]      for each year (or only those named, so two workers can share the ten files): fetch (resumable), verify size and sha256, scan, delete the archive
  show CAT ...         the reading tools of pamphlet_context_news.py over the 1870s

Run with -I. The archives are read as streams and never unpacked.
"""
import csv
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import pamphlet_context_news as N  # noqa: E402

REV = "77e27fa69c4788dfaad1c9efd8a226d5a32d3e9a"
URL = "https://huggingface.co/datasets/dell-research-harvard/AmericanStories/resolve/" + REV + "/"
MAN = ROOT / "data/raw/pamphlet_context_1870s.planned_manifest.tsv"
GOT = ROOT / "data/raw/pamphlet_context_1870s.fetched.tsv"
N.RAW = ROOT / "data/raw/pamphlet_context_1870s"
N.OUT = ROOT / "data/derived/pamphlet_context_1870s"
N.YEARS = range(1870, 1880)


def manifest(tree):
    d = {x["path"]: x for x in json.loads(Path(tree).read_text())}
    with MAN.open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["filename", "url", "exact_size_bytes", "sha256", "license"])
        for y in N.YEARS:
            x = d[f"faro_{y}.tar.gz"]
            w.writerow([x["path"], URL + x["path"], x["size"], x["lfs"]["oid"], "CC BY 4.0"])


def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    return h.hexdigest()


def run(years=None):
    N.RAW.mkdir(parents=True, exist_ok=True)
    N.OUT.mkdir(parents=True, exist_ok=True)
    for r in csv.DictReader(MAN.open(), delimiter="\t"):
        year, p = int(r["filename"][5:9]), N.RAW / r["filename"]
        if (N.OUT / f"meta_{year}.json").exists():
            N.log(year, "already done")
            continue
        if years and year not in years:
            continue
        size = int(r["exact_size_bytes"])
        for k in range(20):
            if p.exists() and p.stat().st_size >= size:
                break
            c = subprocess.run(["curl", "-sSfL", "-C", "-", "--connect-timeout", "30", "--speed-limit", "1000",
                                "--speed-time", "60", "-A", "Mozilla/5.0", "-o", str(p), r["url"]])
            N.log(f"fetch {year}: curl exit {c.returncode}, {p.stat().st_size if p.exists() else 0} of {size} bytes")
            time.sleep(2 + 5 * k)
        if not p.exists() or p.stat().st_size != size or sha(p) != r["sha256"]:
            N.log(f"{year}: size or sha256 does not match; stopped")
            sys.exit(1)
        new = not GOT.exists()
        with GOT.open("a") as f:
            if new:
                f.write("filename\turl\tbytes\tsha256\tverified_at\tnote\n")
            f.write(f"{p.name}\t{r['url']}\t{size}\t{r['sha256']}\t{time.strftime('%Y-%m-%d %H:%M:%S')}\tdeleted after the scan\n")
        m = N.scan_year(year)
        N.log(f"scan {year}: {m['stats']} in {m['secs']} s")
        p.unlink()
    N.log("all years done")


if __name__ == "__main__":
    if sys.argv[1:2] == ["manifest"]:
        manifest(sys.argv[2])
    elif sys.argv[1:2] == ["run"]:
        run({int(y) for y in sys.argv[2].split(",")} if len(sys.argv) > 2 else None)
    else:
        N.main()
