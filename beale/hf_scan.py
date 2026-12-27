"""Key-text search over local copies of Project Gutenberg from Hugging Face, downloaded by
./hf_download.sh into data/raw/<name>/. No network access. Sources (--source):

  manu    manu/project_gutenberg, English split (Sept 2023): 61,340 rows, 38,022 distinct books.
          id column = PG file stem ("41496-8"); text keeps the PG header/footer.
  pgen    AdhyanshVerma/pg-en (2026 snapshot): ~50,600 books. id column = a UUID, mapped to the PG id
          through pg_manifest.json ("3/30/30-0.txt" -> uuid); header removed.
  sedthh  sedthh/gutenberg_english (2023): 48,284 books. METADATA (JSON) holds text_id; header,
          footer and transcriber's notes removed.

Run the sources one after another: each skips ids already recorded, so later sources only fill gaps.

Uses exactly the scoring of beale.gutenberg_scan (same targets, statistics, hit threshold) and
writes into the SAME output directory (data/derived/gutenberg_scan/): results.jsonl, hits.jsonl,
progress.json, run.log. Records from this scan carry "source": "hf:manu/project_gutenberg@<rev>".
Ids already recorded there as "ok" or "too_short" (e.g. by the mirror scan) are skipped, so after
this run, rerunning `python -m beale.gutenberg_scan` fetches only the English ids the dataset lacks.

    .venv/bin/python -m beale.hf_scan validate --source S [--max N]  # rescore ids already recorded
                                         # from another source; compare -> results/hf_validation_S.json
    .venv/bin/python -m beale.hf_scan scan --source S [--wait-max SECS] [--wait-lock]

`scan` takes the same lock as gutenberg_scan (the two never run at once; --wait-lock queues behind
a running scan), processes the files in manifest order, and waits for files still downloading (a
file counts once its .ok marker exists, i.e. its checksum has been verified).
Stop: `touch data/derived/gutenberg_scan/STOP` (exit code 3, so a chained script stops too).
"""
import argparse
import fcntl
import json
import os
import re
import signal
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.gutenberg_scan import (INDEX_PATH, OUT_DIR, Outputs, _fmt_line,  # noqa: E402
                                  now_iso, parse_index, score_body, strip_gutenberg)

BATCH = 8
DONE = {"ok", "too_short"}  # statuses that need no rescan; others (not_found, too_large, failed, error) are redone
STOPPED = 3
_PGID = re.compile(r"(\d+)(?:-\d+)?")
_PGPATH = re.compile(r"/(\d+)(?:-\d+)?\.txt$")
_PGMARK = re.compile(r"\[Pg[ .]?\s*[0-9ivxlcdmIVXLCDM]*\]?")  # sedthh keeps HTML page anchors "[Pg 12]"

SOURCES = {
    "manu": {"name": "hf_manu_gutenberg", "repo": "manu/project_gutenberg", "cols": ["id", "text"]},
    "pgen": {"name": "hf_pgen", "repo": "AdhyanshVerma/pg-en", "cols": ["id", "text"]},
    "sedthh": {"name": "hf_sedthh", "repo": "sedthh/gutenberg_english", "cols": ["METADATA", "TEXT"]},
}


class Source:
    def __init__(self, key):
        c = SOURCES[key]
        self.key, self.cols = key, c["cols"]
        self.dir = ROOT / "data/raw" / c["name"]
        self.manifest = ROOT / "data/raw" / f"{c['name']}.manifest.tsv"
        self.rev = (ROOT / "data/raw" / f"{c['name']}.rev").read_text().strip()
        self.label = f"hf:{c['repo']}@{self.rev[:12]}"
        self._uuid = None

    def files(self):
        names = [ln.split()[0].rsplit("/", 1)[-1] for ln in self.manifest.read_text().splitlines() if ln.strip()]
        return [self.dir / n for n in names if n.endswith(".parquet")]

    def _uuid_map(self):
        if self._uuid is None:
            man = json.loads((self.dir / "pg_manifest.json").read_text())
            self._uuid = {}
            for path, v in man.items():
                m = _PGPATH.search(path)
                if m and isinstance(v, dict) and v.get("uuid"):
                    self._uuid[v["uuid"]] = int(m.group(1))
        return self._uuid

    def pg_id(self, raw):
        """-> int PG id, or None if the row cannot be tied to one ebook number."""
        if self.key == "manu":
            m = _PGID.fullmatch(str(raw))  # strict: "89-AnnexI-8", "phys-0" are not ebook files
            return int(m.group(1)) if m else None
        if self.key == "pgen":
            return self._uuid_map().get(str(raw))
        try:  # sedthh
            return int(json.loads(raw)["text_id"])
        except (ValueError, KeyError, TypeError):
            return None

    def iter_books(self, path):
        """-> (pg_id, raw_id, text) for each row of one parquet file."""
        pf = pq.ParquetFile(path)
        for b in pf.iter_batches(batch_size=BATCH, columns=self.cols):
            for i, t in zip(b.column(0).to_pylist(), b.column(1).to_pylist()):
                t = t or ""
                if self.key == "sedthh" and "[Pg" in t:
                    t = _PGMARK.sub(" ", t)
                yield self.pg_id(i), i, t


def process(book_id, title, text, shard, label, raw_id=None):
    t0 = time.time()
    rec = {"id": book_id, "title": title, "status": "ok", "file": shard, "source": label, "requests": []}
    if raw_id is not None and len(str(raw_id)) <= 64:
        rec["raw_id"] = str(raw_id)
    hits = []
    rec["bytes"] = len(text.encode("utf-8", "replace"))
    fields, hits = score_body(book_id, title, strip_gutenberg(text))
    rec.update(fields)
    for h in hits:
        h["source"] = label
    if rec["status"] == "ok":
        rec["n_hits"] = len(hits)
    rec["secs"] = round(time.time() - t0, 2)
    rec["t"] = now_iso()
    return rec, hits


# ------------------------------------------------------------------------------------- validate
def validate(src, max_n=None):
    """Rescore books already recorded from another source, using this source's copy; compare word
    counts and z (a check that the copy is the same text, not a garbled or abridged one)."""
    out = Outputs(OUT_DIR)
    mirror = {}
    for ln in out.results.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("status") == "ok" and r.get("source") != src.label:
            mirror[int(r["id"])] = r
    rows = []
    for p in src.files():
        if not Path(str(p) + ".ok").exists():
            continue
        for bid, raw, text in src.iter_books(p):
            if bid not in mirror:
                continue
            rec, _ = process(bid, mirror[bid].get("title", ""), text, p.name, src.label, raw)
            m = mirror[bid]
            row = {"id": bid, "other_source": m.get("source", "mirror"), "n_words_mirror": m["n_words"],
                   "n_words_hf": rec["n_words"], "dz": {}}
            for stat in ("quad", "alpha"):
                for k, v in (m.get(stat) or {}).items():
                    w = (rec.get(stat) or {}).get(k)
                    if v and w:
                        row["dz"][f"{stat}:{k}"] = round(w["z"] - v["z"], 4)
            rows.append(row)
            if max_n and len(rows) >= max_n:
                break
        if max_n and len(rows) >= max_n:
            break
    if not rows:
        print("no overlap yet between verified files and ids recorded from other sources")
        return 1
    rel = np.array([abs(r["n_words_hf"] - r["n_words_mirror"]) / max(r["n_words_mirror"], 1) for r in rows])
    dzs = np.array([max((abs(x) for x in r["dz"].values()), default=0.0) for r in rows])
    summ = {
        "n_compared": len(rows), "n_mirror_ok": len(mirror),
        "word_count_identical": float(np.mean(rel == 0)), "word_count_within_1pct": float(np.mean(rel <= 0.01)),
        "word_count_rel_diff_median": float(np.median(rel)), "word_count_rel_diff_p95": float(np.quantile(rel, 0.95)),
        "max_abs_dz_identical(<0.01)": float(np.mean(dzs < 0.01)), "max_abs_dz_lt_0.5": float(np.mean(dzs < 0.5)),
        "max_abs_dz_median": float(np.median(dzs)), "max_abs_dz_p95": float(np.quantile(dzs, 0.95)),
        "worst": sorted(rows, key=lambda r: -max(abs(x) for x in r["dz"].values()) if r["dz"] else 0)[:10],
    }
    res = ROOT / f"results/hf_validation_{src.key}.json"
    res.write_text(json.dumps({"summary": summ, "rows": rows}, indent=1))
    print(json.dumps({k: v for k, v in summ.items() if k != "worst"}, indent=1))
    print(f"-> {res.relative_to(ROOT)}")
    return 0


# ------------------------------------------------------------------------------------- scan
def scan(src, wait_max=3 * 3600, wait_lock=False):
    out = Outputs(OUT_DIR)
    term = {"flag": False}
    signal.signal(signal.SIGTERM, lambda *_: term.update(flag=True))
    should_stop = lambda: term["flag"] or out.stop.exists()  # noqa: E731
    lock = open(out.dir / ".lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | (0 if wait_lock else fcntl.LOCK_NB))
    except BlockingIOError:
        print("gutenberg_scan (or another hf_scan) holds the lock; stop it first", file=sys.stderr)
        return 1
    if should_stop():
        out.stop.unlink(missing_ok=True)
        return STOPPED
    entries, _ = parse_index(INDEX_PATH)
    titles = {e.id: e.title for e in entries}
    eng_ids = {e.id for e in entries if e.english}
    status = out.load_status()
    shards = src.files()
    SOURCE = src.label
    out.log(f"hf_scan start (pid {os.getpid()}): {SOURCE}, {len(shards)} files; "
            f"{sum(1 for i, s in status.items() if s in DONE)} ids already done")
    run_t0, started = time.time(), now_iso()
    n_run = n_skip = n_hits = n_words = 0
    shards_done, why = 0, "all shards scanned"
    seen = set()

    def progress(cur=""):
        counts = {}
        for i, s in status.items():
            if i in eng_ids:
                counts[s] = counts.get(s, 0) + 1
        el = time.time() - run_t0
        per_shard = el / shards_done if shards_done else None
        eta = per_shard * (len(shards) - shards_done) if per_shard else None
        out.write_progress({
            "source": SOURCE, "ids_done": sum(counts.values()), "ids_total": len(eng_ids),
            "ok": counts.get("ok", 0), "status_counts": counts, "shards_done": shards_done,
            "shards_total": len(shards), "current_shard": cur, "books_this_run": n_run,
            "skipped_already_done": n_skip, "hits_this_run": n_hits, "words_this_run": n_words,
            "words_per_sec": round(n_words / el) if el > 0 else None, "run_started_at": started,
            "last_update": now_iso(), "eta_at": (datetime.now() + timedelta(seconds=eta)).isoformat(
                timespec="seconds") if eta else None, "pid": os.getpid()})

    try:
        for p in shards:
            ok, waited = Path(str(p) + ".ok"), 0.0
            while not ok.exists() and not should_stop() and waited < wait_max:
                if waited == 0:
                    out.log(f"waiting for {p.name} to finish downloading")
                    progress(p.name + " (waiting)")
                time.sleep(30)
                waited += 30
            if should_stop():
                break
            if not ok.exists():
                why = f"gave up waiting {wait_max} s for {p.name}"
                break
            for bid, raw, text in src.iter_books(p):
                if should_stop():
                    break
                if bid is None or bid in seen or status.get(bid) in DONE:
                    n_skip += 1
                    continue
                seen.add(bid)
                try:
                    rec, hits = process(bid, titles.get(bid, ""), text, p.name, SOURCE, raw)
                except Exception as ex:
                    rec, hits = {"id": bid, "title": titles.get(bid, ""), "status": "error", "file": p.name,
                                 "source": SOURCE, "error": repr(ex)[:300], "secs": 0.0, "t": now_iso()}, []
                    out.log(f"ERROR id={bid}: {ex!r}")
                if bid not in eng_ids:
                    rec["not_english_in_index"] = True
                out.append_json(out.results, rec)
                for h in hits:
                    out.append_json(out.hits, h)
                status[bid] = rec["status"]
                n_run += 1
                n_hits += len(hits)
                n_words += rec.get("n_words", 0)
                out.log(_fmt_line(rec))
                if n_run % 20 == 0:
                    progress(p.name)
            if should_stop():
                break
            shards_done += 1
            out.log(f"shard {shards_done}/{len(shards)} done: {p.name}")
            progress(p.name)
    except KeyboardInterrupt:
        why = "KeyboardInterrupt"
    code = 0
    if should_stop():
        why, code = ("STOP file" if out.stop.exists() else "SIGTERM"), STOPPED
        if out.stop.exists():
            out.stop.unlink()
    progress()
    out.log(f"hf_scan end ({src.key}): {why}; {n_run} books scanned, {n_skip} skipped, {n_words:,} words, "
            f"{n_hits} hits")
    return code


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["validate", "scan"])
    ap.add_argument("--source", choices=sorted(SOURCES), default="manu")
    ap.add_argument("--max", type=int, default=None, help="validate: compare at most N books")
    ap.add_argument("--wait-max", type=float, default=3 * 3600, help="scan: max wait for a file to arrive")
    ap.add_argument("--wait-lock", action="store_true", help="scan: queue behind a running scan")
    a = ap.parse_args(argv)
    src = Source(a.source)
    return validate(src, a.max) if a.mode == "validate" else scan(src, a.wait_max, a.wait_lock)


if __name__ == "__main__":
    sys.exit(main())
