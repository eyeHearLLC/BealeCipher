"""M8.15 step 2: a cache of per-book token streams, so GPU corpus passes are not held up by CPU tokenization.

For every book of the local Hugging Face copies that the main word scan scored (the exact copy it used: source
label + raw id, from data/derived/gutenberg_scan/results.jsonl), one shard directory holds the streams of all
books of one parquet file, concatenated, plus an index:

  data/derived/gpu_streams/<source key>/<parquet stem>/
      index.json   [{id, raw_id, title?, n_numerals, max_numerals_in_3000, len_<variant>...}], offsets per variant
      w.npy        uint8  word initials, hyphenated word = 1 word   (m6_keysearch.word_initials(body))
      wh.npy       uint8  word initials, hyphenated word = 2 words  (word_initials(body, split_hyphens=True))
      n.npy        uint8  numeral-tokenizer initials, hyphens joined (reading_rules.numeral_initials)
      nh.npy       uint8  numeral-tokenizer initials, hyphens split
      L.npy        uint8  letter stream (letter_scan.letter_stream(text))
      nv.npy       int64  numeral values (reading_rules.numeral_values(body)) for H231

body = ngram.strip_gutenberg(text), text as hf_scan.Source.iter_books yields it (the preprocessing of the main
scan, the numeral rescan and the letter scan). The streams are produced by those modules' own functions, so they
are identical by construction; `verify` re-tokenizes a sample and compares.

Build with shell-launched workers (Python process pools fail in this sandbox), at most 2 while other jobs run:
    nice -n 10 .venv/bin/python -m beale.gpu_streams build --claim     (start as many as the CPU allows; each
                                                                       claims shards atomically, resumable)
    nice -n 10 .venv/bin/python -m beale.gpu_streams build --worker 0 --nworkers 2   (static split, the older way)
    nice -n 10 .venv/bin/python -m beale.gpu_streams build-mirror      # data/raw/gutenberg_mirror/<id>.txt (M8.17)
    nice -n 10 .venv/bin/python -m beale.gpu_streams add-variant --name w2 --builder mymod:second_letters
                                                    [--worker k --nworkers n]   # any new stream, from source text
    .venv/bin/python -m beale.gpu_streams status
    .venv/bin/python -m beale.gpu_streams verify [--n 50]
Stop: touch data/derived/gpu_streams/STOP (the current shard is abandoned; finished shards are kept).
Readers: iter_shards(), load_shard(path, variants) -> per-book arrays.
"""
import argparse
import json
import os
import shutil
import signal
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
CACHE = ROOT / "data/derived/gpu_streams"
VARIANTS = ("w", "wh", "n", "nh", "L", "nv")
VERSION = "gpu-streams-v1 (tok v3; v3+numerals; letters-v1)"


def main_scan_copies():
    """id -> (source label, raw_id) of the main word scan's latest ok record (local HF copies only)."""
    out = {}
    with open(ROOT / "data/derived/gutenberg_scan/results.jsonl", errors="replace") as f:
        for ln in f:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            i = int(r.get("id", -1))
            if r.get("status") == "ok":
                out[i] = (r.get("source", "mirror"), r.get("raw_id"))
            elif i in out and r.get("status") == "too_short":
                out.pop(i)
    return {i: v for i, v in out.items() if v[0].startswith("hf:")}


def book_streams(text):
    """All cached variants of one book (text as Source.iter_books yields it)."""
    from beale.letter_scan import letter_stream
    from beale.m6_keysearch import tokenize, word_initials
    from beale.ngram import strip_gutenberg
    from beale.reading_rules import numeral_density, numeral_initials, numeral_tokenize, numeral_values
    body = strip_gutenberg(text)
    toks = numeral_tokenize(body)
    n_num, wmax, _ = numeral_density(toks)
    toks_h = numeral_tokenize(body, split_hyphens=True)
    s = {"w": word_initials(body), "wh": word_initials(body, split_hyphens=True),
         "n": numeral_initials(body, tokens=toks), "nh": numeral_initials(body, tokens=toks_h),
         "L": letter_stream(text), "nv": numeral_values(body)}
    meta = {"n_numerals": int(n_num), "max_numerals_in_3000": int(wmax), "n_words_v3": int(len(s["w"]))}
    return s, meta


def _shards():
    from beale.reading_rules import all_shards
    return all_shards()


def shard_dir(src, path):
    return CACHE / src.key / path.stem


def _claim(key):
    """Atomically claim a shard for this process (claims/<key>.lock holding the pid). A claim whose process is
    gone is taken over. -> True if this process now owns the shard."""
    d = CACHE / "claims"
    d.mkdir(parents=True, exist_ok=True)
    f = d / (key.replace("/", "__") + ".lock")
    for _ in range(2):
        try:
            fd = os.open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return True
        except FileExistsError:
            try:
                pid = int(f.read_text().strip() or 0)
                os.kill(pid, 0)
                return pid == os.getpid()
            except (ValueError, ProcessLookupError):
                f.unlink(missing_ok=True)   # stale claim: its worker died
            except PermissionError:
                return False
    return False


def build(worker, nworkers, claim=False):
    """Build missing shards. Static split (shard index % nworkers == worker), or with claim=True every shard is
    claimed atomically, so any number of claim-mode workers can be started or stopped at any time."""
    from beale.gutenberg_scan import INDEX_PATH, parse_index
    CACHE.mkdir(parents=True, exist_ok=True)
    stop = CACHE / "STOP"
    term = {"flag": False}
    signal.signal(signal.SIGTERM, lambda *_: term.update(flag=True))
    should_stop = lambda: term["flag"] or stop.exists()  # noqa: E731
    copies = main_scan_copies()
    titles = {e.id: e.title for e in parse_index(INDEX_PATH)[0]}
    shards = [(i, s, p) for i, (s, p) in enumerate(_shards()) if claim or i % nworkers == worker]
    log = open(CACHE / f"build_w{worker}.log", "a")

    def say(msg):
        line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}"
        log.write(line + "\n")
        log.flush()
        print(line, flush=True)

    say(f"worker {worker}/{nworkers} (pid {os.getpid()}): {len(shards)} shards, {len(copies)} books in the map")
    for i, src, p in shards:
        if should_stop():
            say("stop requested")
            break
        d = shard_dir(src, p)
        if (d / "index.json").exists():
            continue
        if claim and not _claim(f"{src.key}/{p.stem}"):
            continue
        if (d / "index.json").exists():
            continue
        t0 = time.time()
        parts = {v: [] for v in VARIANTS}
        rows = []
        seen = set()
        aborted = False
        for bid, raw, text in src.iter_books(p):
            if should_stop():
                aborted = True
                break
            if bid is None or bid in seen:
                continue
            cp = copies.get(bid)
            if cp is None or cp[0] != src.label or (cp[1] is not None and str(raw) != str(cp[1])):
                continue
            seen.add(bid)
            s, meta = book_streams(text)
            row = {"id": bid, "raw_id": str(raw)[:64], "title": titles.get(bid, ""), **meta}
            for v in VARIANTS:
                row[f"len_{v}"] = int(len(s[v]))
                parts[v].append(s[v].astype(np.int64 if v == "nv" else np.uint8))
            rows.append(row)
        if aborted:
            say(f"abandoned {src.key}/{p.name} (stop)")
            break
        tmp = d.with_name(d.name + ".tmp")
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir(parents=True)
        for v in VARIANTS:
            arr = np.concatenate(parts[v]) if parts[v] else np.zeros(0, np.int64 if v == "nv" else np.uint8)
            np.save(tmp / f"{v}.npy", arr)
        (tmp / "index.json").write_text(json.dumps({"version": VERSION, "source": src.label, "file": p.name,
                                                    "built": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                                    "secs": round(time.time() - t0, 1), "books": rows}))
        if d.exists():
            shutil.rmtree(d)
        os.replace(tmp, d)
        say(f"{src.key}/{p.name}: {len(rows)} books, {sum(r['len_w'] for r in rows):,} words, "
            f"{time.time() - t0:.0f}s")
    if stop.exists() and worker == 0:
        pass
    say("worker end")


# ----------------------------------------------------------------------------------- extra variants
def _resolve(spec):
    """'package.module:function' -> the function (a stream builder: text -> int array)."""
    import importlib
    mod, fn = spec.split(":")
    return getattr(importlib.import_module(mod), fn)


def _texts_of_shard(d, meta):
    """(row index, text) for every cached book of shard d, as the builders' input (text as iter_books yields
    it for HF shards; the decoded file for mirror shards)."""
    if d.parent.name == "mirror":
        from beale.gutenberg_scan import decode_text
        for k, row in enumerate(meta["books"]):
            yield k, decode_text((MIRROR_DIR / row["file"]).read_bytes())
        return
    from beale.hf_scan import Source
    src = Source(d.parent.name)
    want = {r["raw_id"]: k for k, r in enumerate(meta["books"])}
    for bid, raw, text in src.iter_books(src.dir / meta["file"]):
        k = want.pop(str(raw)[:64], None)
        if k is not None:
            yield k, text
        if not want:
            break


def add_variant(name, spec, worker=0, nworkers=1, dtype="uint8"):
    """Add stream variant `name` to every cached shard: builder(text) -> 1-d int array (letters 0..25 for the
    scan kernels). Writes <shard>/<name>.npy and len_<name> per book in index.json (atomic replace);
    resumable per shard; shards with index % nworkers == worker."""
    if name in VARIANTS:
        raise SystemExit(f"{name} is a built-in variant")
    fn = _resolve(spec)
    dirs = list(iter_shards())
    for j, d in enumerate(dirs):
        if j % nworkers != worker or (d / f"{name}.npy").exists() or (CACHE / "STOP").exists():
            continue
        t0 = time.time()
        meta = json.loads((d / "index.json").read_text())
        arrs = [None] * len(meta["books"])
        for k, text in _texts_of_shard(d, meta):
            arrs[k] = np.asarray(fn(text)).astype(dtype)
        arrs = [a if a is not None else np.zeros(0, dtype) for a in arrs]
        np.save(d / f"{name}.tmp.npy", np.concatenate(arrs) if arrs else np.zeros(0, dtype))
        for row, a in zip(meta["books"], arrs):
            row[f"len_{name}"] = int(len(a))
        meta.setdefault("extra_variants", {})[name] = spec
        tmp = d / "index.json.tmp"
        tmp.write_text(json.dumps(meta))
        os.replace(d / f"{name}.tmp.npy", d / f"{name}.npy")
        os.replace(tmp, d / "index.json")
        print(f"{d.parent.name}/{d.name}: variant {name} for {len(arrs)} books, {time.time() - t0:.0f}s", flush=True)


# ----------------------------------------------------------------------------------- mirror books (M8.17)
MIRROR_DIR = ROOT / "data/raw/gutenberg_mirror"
MIRROR_SHARD = 1000   # ids per mirror shard: shard ids_<k> holds ids [k*1000, (k+1)*1000)
MIRROR_MIN_AGE = 600  # s since last modification before a downloaded file is used


def build_mirror(worker=0, nworkers=1):
    """Cache the books of data/raw/gutenberg_mirror/<id>.txt (M8.17's mirror fetch) as source 'mirror'.
    text = gutenberg_scan.decode_text(bytes), then the same streams as book_streams. A shard is (re)built when
    the set of eligible files of its id range differs from the one it was built from, so rerunning after more
    files land picks them up."""
    import re as _re
    from beale.gutenberg_scan import INDEX_PATH, decode_text, parse_index
    if not MIRROR_DIR.exists():
        print("no mirror folder yet")
        return
    titles = {e.id: e.title for e in parse_index(INDEX_PATH)[0]}
    now = time.time()
    files = {}
    for f in MIRROR_DIR.iterdir():
        m = _re.fullmatch(r"(\d+)(?:-\d+)?\.txt", f.name)
        if m and now - f.stat().st_mtime >= MIRROR_MIN_AGE:
            files.setdefault(int(m.group(1)), f.name)
    groups = {}
    for i, fn in files.items():
        groups.setdefault(i // MIRROR_SHARD, {})[i] = fn
    for g, members in sorted(groups.items()):
        if g % nworkers != worker:
            continue
        d = CACHE / "mirror" / f"ids_{g:06d}"
        if (d / "index.json").exists():
            old = {r["file"] for r in json.loads((d / "index.json").read_text())["books"]}
            if old == set(members.values()):
                continue
        t0 = time.time()
        parts = {v: [] for v in VARIANTS}
        rows = []
        for i, fn in sorted(members.items()):
            text = decode_text((MIRROR_DIR / fn).read_bytes())
            s, meta = book_streams(text)
            row = {"id": i, "raw_id": fn, "file": fn, "title": titles.get(i, ""), **meta}
            for v in VARIANTS:
                row[f"len_{v}"] = int(len(s[v]))
                parts[v].append(s[v].astype(np.int64 if v == "nv" else np.uint8))
            rows.append(row)
        tmp = d.with_name(d.name + ".tmp")
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir(parents=True)
        for v in VARIANTS:
            np.save(tmp / f"{v}.npy", np.concatenate(parts[v]))
        (tmp / "index.json").write_text(json.dumps({"version": VERSION, "source": "mirror", "file": d.name,
                                                    "built": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                                    "secs": round(time.time() - t0, 1), "books": rows}))
        if d.exists():
            shutil.rmtree(d)
        os.replace(tmp, d)
        print(f"mirror/{d.name}: {len(rows)} books, {time.time() - t0:.0f}s", flush=True)


def iter_shards():
    for idx in sorted(CACHE.glob("*/*/index.json")):
        if not idx.parent.name.endswith(".tmp"):
            yield idx.parent


def load_shard(d, variants=("w", "wh")):
    """-> (rows, {variant: [per-book array]}) ; arrays are views into memory-mapped files."""
    meta = json.loads((Path(d) / "index.json").read_text())
    rows = meta["books"]
    out = {}
    for v in variants:
        a = np.load(Path(d) / f"{v}.npy", mmap_mode="r")
        lens = np.array([r[f"len_{v}"] for r in rows], np.int64)
        offs = np.concatenate([[0], np.cumsum(lens)])
        out[v] = [a[offs[k]: offs[k + 1]] for k in range(len(rows))]
    return rows, out


def status():
    shards = _shards()
    done = [d for d in iter_shards()]
    n_books = n_words = 0
    for d in done:
        rows = json.loads((d / "index.json").read_text())["books"]
        n_books += len(rows)
        n_words += sum(r["len_w"] for r in rows)
    size = sum(f.stat().st_size for d in done for f in d.iterdir())
    r = {"shards_done": len(done), "shards_total": len(shards), "books": n_books, "words": n_words,
         "bytes": size}
    print(json.dumps(r, indent=1))
    return r


def verify(n=50, seed=0):
    """Re-tokenize n random cached books from source and compare every variant exactly."""
    from beale.hf_scan import Source
    rng = np.random.default_rng(seed)
    dirs = [d for d in iter_shards() if d.parent.name != "mirror"]
    bad, checked = [], 0
    for d in rng.permutation(len(dirs))[: max(1, n // 5)]:
        d = dirs[d]
        rows, arrs = load_shard(d, VARIANTS)
        meta = json.loads((d / "index.json").read_text())
        src = Source(d.parent.name)
        pick = set(rng.choice(len(rows), size=min(5, len(rows)), replace=False).tolist()) if rows else set()
        want = {rows[k]["raw_id"]: k for k in pick}
        for bid, raw, text in src.iter_books(src.dir / meta["file"]):
            k = want.get(str(raw)[:64])
            if k is None:
                continue
            s, _ = book_streams(text)
            checked += 1
            for v in VARIANTS:
                if not np.array_equal(np.asarray(arrs[v][k], np.int64), np.asarray(s[v], np.int64)):
                    bad.append([d.name, rows[k]["id"], v])
            del want[str(raw)[:64]]
            if not want:
                break
    r = {"checked_books": checked, "mismatches": bad}
    print(json.dumps(r))
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "build-mirror", "add-variant", "status", "verify"])
    ap.add_argument("--name", default=None)
    ap.add_argument("--builder", default=None, help="module:function, text -> int array")
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--nworkers", type=int, default=1)
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--claim", action="store_true", help="claim shards atomically (any number of workers)")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        build(a.worker, a.nworkers, claim=a.claim)
    elif a.cmd == "build-mirror":
        build_mirror(a.worker, a.nworkers)
    elif a.cmd == "add-variant":
        add_variant(a.name, a.builder, a.worker, a.nworkers)
    elif a.cmd == "status":
        status()
    else:
        verify(a.n)


if __name__ == "__main__":
    main()
