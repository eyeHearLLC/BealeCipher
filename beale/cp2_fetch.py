"""M8.17 (H099, H100): fetch better copies of the Gutenberg books the local scans saw only through the mirror
(text never kept) or only through the sedthh copy (the least faithful local copy), from the xmission mirror.

Id lists come from the frozen main-scan snapshot data/derived/scan_final/results_final.jsonl:
  mirror_only  records with no "source" (fetched from the mirror by gutenberg_scan) and status ok / too_short;
               the file the scan used ("file") is requested first, then the other suffixes.
               (The 1,300 records with status not_found 404'd on all three names: audio books, reserved
               numbers and other non-text items. They are not requested again.)
  sedthh_only  records whose source is the sedthh copy (status ok / too_short); suffixes in
               gutenberg_scan.suffix_order (old ids try <id>.txt first, saving a 404 each).
GUTINDEX (data/raw/gutenberg_index) supplies nothing extra: every English id is in the snapshot.

Politeness: gutenberg_scan.Fetcher's pacing and backoff (one connection, >= 1 s + U(0, 0.5) s between request
starts, so <= 1 request per second; exponential backoff from 60 s on errors, Retry-After honored; redirects followed
only within the mirror; 64 MB cap), with a generic User-Agent and no personal details. Resumable: ids already logged
as verified ok, or not_found, are skipped. Stop: touch data/raw/gutenberg_mirror/STOP (the current id finishes).

Completeness (fixed 2026-12-04 22:50). gutenberg_scan.Fetcher accepts a response that ends early: http.client's
read(amt) returns b'' when the connection closes before Content-Length bytes have arrived ("we would raise
IncompleteRead ... but it might break compatibility"), and ~15% of responses through this sandbox's proxy were cut
at a 4,096-byte boundary. VerifyingFetcher asks for identity encoding and accepts a body only if its length equals
Content-Length; an incomplete body is fetched again at the normal pace (up to 4 more times, no backoff). Rows
logged before the fix have verified = '' and are fetched again.

Files are saved as data/raw/gutenberg_mirror/<id>.txt (bytes exactly as served) and logged with size, Content-Length
and sha256 in data/raw/gutenberg_mirror.fetched.tsv. The files are untrusted data: never executed, only read by
`.venv/bin/python -I` programs.

    .venv/bin/python -I beale/cp2_fetch.py plan            # counts only, no network
    .venv/bin/python -I beale/cp2_fetch.py run [--limit N]
    .venv/bin/python -I beale/cp2_fetch.py status
"""
import argparse
import hashlib
import json
import os
import signal
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import beale.gutenberg_scan as gs  # noqa: E402

SNAP = ROOT / "data/derived/scan_final/results_final.jsonl"
OUT = ROOT / "data/raw/gutenberg_mirror"
TSV = ROOT / "data/raw/gutenberg_mirror.fetched.tsv"
COLS = ["id", "group", "status", "file", "bytes", "sha256", "http", "n_requests", "t", "clen", "verified"]
UA = "research-text-fetch/0.1 (single connection, about 1 request per second)"
FINAL = {"ok", "not_found", "too_large"}
INCOMPLETE_RETRIES = 4


class VerifyingFetcher(gs.Fetcher):
    """gutenberg_scan.Fetcher (same pacing, backoff, redirect and size rules) with identity encoding and a
    Content-Length check: a short body comes back as kind 'incomplete'."""

    def _once(self, url):
        import http.client
        import urllib.error
        import urllib.request
        if not url.startswith(gs.MIRROR):
            raise ValueError(f"refusing non-mirror URL {url}")
        self._pace()
        self.n_requests += 1
        t = time.time()
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
        try:
            r = self.opener.open(req, timeout=gs.SOCKET_TIMEOUT)
        except urllib.error.HTTPError as e:
            code, h = e.code, e.headers
            e.close()
            if code in (404, 410):
                return gs.Resp("missing", code, t=t)
            if code in (301, 302, 303, 307, 308):
                return gs.Resp("redirect", code, location=h.get("Location"), t=t)
            return gs.Resp("transient", code, retry_after=gs._retry_after(h), err=f"HTTP {code}", t=t)
        except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as e:
            return gs.Resp("transient", err=repr(e)[:200], t=t)
        try:
            with r:
                code = r.status
                clen = r.headers.get("Content-Length")
                if clen and clen.isdigit() and int(clen) > gs.MAX_BYTES:
                    return gs.Resp("too_large", code, err=f"Content-Length {clen}", t=t)
                ctype = (r.headers.get("Content-Type") or "").lower()
                enc = (r.headers.get("Content-Encoding") or "identity").lower()
                chunks, n, t_end = [], 0, time.monotonic() + gs.MAX_DOWNLOAD_SECS
                while True:
                    ch = r.read(1 << 16)
                    if not ch:
                        break
                    chunks.append(ch)
                    n += len(ch)
                    if n > gs.MAX_BYTES:
                        return gs.Resp("too_large", code, err=f">{gs.MAX_BYTES} bytes", t=t)
                    if time.monotonic() > t_end:
                        return gs.Resp("transient", code, err="download too slow", t=t)
        except (http.client.HTTPException, OSError, ValueError) as e:
            return gs.Resp("transient", err=repr(e)[:200], t=t)
        data = b"".join(chunks)
        if enc != "identity":
            return gs.Resp("transient", code, err=f"unexpected Content-Encoding {enc}", t=t)
        if "text/html" in ctype:
            return gs.Resp("missing", code, err="text/html response", t=t)
        if not (clen and clen.isdigit()):
            return gs.Resp("incomplete", code, err="no Content-Length", t=t)
        if int(clen) != len(data):
            return gs.Resp("incomplete", code, err=f"{len(data)} of {clen} bytes", t=t, location=clen)
        return gs.Resp("ok", code, data=data, t=t, location=clen)


def plan():
    """-> list of (id, group, preferred filename or None) in fetch order (mirror_only first, then sedthh_only)."""
    mirror, sed = {}, {}
    with open(SNAP, encoding="utf-8", errors="replace") as f:
        for ln in f:
            r = json.loads(ln)
            if r.get("status") not in ("ok", "too_short"):
                continue
            src = r.get("source")
            if src is None:
                mirror[int(r["id"])] = r.get("file")
            elif "sedthh" in src:
                sed[int(r["id"])] = None
    out = [(i, "mirror_only", mirror[i]) for i in sorted(mirror)]
    out += [(i, "sedthh_only", None) for i in sorted(sed) if i not in mirror]
    return out


def logged():
    """id -> latest status; an 'ok' row counts as done only if verified (Content-Length matched)."""
    st = {}
    if TSV.exists():
        for ln in TSV.read_text().splitlines()[1:]:
            p = ln.split("\t")
            if len(p) >= 3 and p[0].isdigit():
                ver = p[10] if len(p) > 10 else ""
                st[int(p[0])] = p[2] if (p[2] != "ok" or ver == "1") else "ok_unverified"
    return st


def upgrade_tsv():
    """Rewrite the TSV header with the clen / verified columns (rows before the fix keep them empty)."""
    if not TSV.exists():
        return
    lines = TSV.read_text().splitlines()
    if lines and lines[0].split("\t") != COLS:
        tmp = TSV.with_suffix(".tsv.tmp")
        tmp.write_text("\n".join(["\t".join(COLS)] + lines[1:]) + "\n")
        os.replace(tmp, TSV)


def log_row(row):
    new = not TSV.exists()
    with open(TSV, "a", encoding="utf-8") as f:
        if new:
            f.write("\t".join(COLS) + "\n")
        f.write("\t".join(str(row.get(c, "")) for c in COLS) + "\n")
        f.flush()
        os.fsync(f.fileno())


def fetch_one(fetcher, book_id, preferred):
    order = list(gs.suffix_order(book_id))
    if preferred:
        suf = preferred[len(str(book_id)):]
        if suf in order:
            order.remove(suf)
            order.insert(0, suf)
    n, tries, last = 0, 0, None
    for suf in order:
        fname = f"{book_id}{suf}"
        url = gs.MIRROR + gs.book_path(book_id) + fname
        short = 0
        while True:
            r = fetcher.get(url)
            n += 1
            last = r
            if r.kind in ("ok", "too_large", "missing", "incomplete"):
                fetcher._ok()
            if r.kind == "ok":
                return "ok", fname, r.data, r.code, n, r.location
            if r.kind == "incomplete":
                short += 1
                if short <= INCOMPLETE_RETRIES:
                    continue
                return "incomplete", fname, None, r.code, n, r.err
            if r.kind == "too_large":
                return "too_large", fname, None, r.code, n, ""
            if r.kind == "missing":
                break
            tries += 1
            fetcher._failed(f"id={book_id} GET {fname}", r, tries)
            if tries >= gs.MAX_TRIES:
                return "failed", fname, None, r.code, n, ""
    return "not_found", "", None, (last.code if last else ""), n, ""


def run(limit=None):
    gs.UA = UA  # Fetcher reads the module-level User-Agent at request time
    OUT.mkdir(parents=True, exist_ok=True)
    stop = OUT / "STOP"
    term = {"flag": False}
    signal.signal(signal.SIGTERM, lambda *_: term.update(flag=True))
    should_stop = lambda: term["flag"] or stop.exists()  # noqa: E731
    (ROOT / "data/derived/corpus_passes2").mkdir(parents=True, exist_ok=True)
    logf = open(ROOT / "data/derived/corpus_passes2/fetch_run.log", "a")

    def say(m):
        line = f"{gs.now_iso()} {m}"
        logf.write(line + "\n")
        logf.flush()
        print(line, flush=True)

    import fcntl
    lock = open(OUT / ".lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("another cp2_fetch is running", file=sys.stderr)
        return 1
    upgrade_tsv()
    fetcher = VerifyingFetcher(say, should_stop)
    done = logged()
    todo = [x for x in plan() if done.get(x[0]) not in FINAL]
    if limit:
        todo = todo[:limit]
    say(f"start (pid {os.getpid()}): {len(todo)} ids to fetch, {sum(1 for v in done.values() if v in FINAL)} done")
    n_bytes = n_ok = 0
    t0 = time.time()
    code = 0
    for k, (bid, group, pref) in enumerate(todo):
        if should_stop():
            say("stop requested")
            code = 3
            break
        try:
            status, fname, data, http, nreq, clen = fetch_one(fetcher, bid, pref)
        except gs.StopRequested:
            say(f"stop during backoff; id {bid} not logged")
            code = 3
            break
        row = {"id": bid, "group": group, "status": status, "file": fname, "http": http, "n_requests": nreq,
               "t": gs.now_iso(), "bytes": "", "sha256": "", "clen": clen, "verified": ""}
        if status == "ok":
            row["verified"] = 1
            tmp = OUT / f".{bid}.part"
            tmp.write_bytes(data)
            os.replace(tmp, OUT / f"{bid}.txt")
            row["bytes"] = len(data)
            row["sha256"] = hashlib.sha256(data).hexdigest()
            n_bytes += len(data)
            n_ok += 1
        log_row(row)
        if k % 50 == 0 or status != "ok":
            el = time.time() - t0
            say(f"{k + 1}/{len(todo)} id={bid} {group} {status} {fname} {row['bytes']} | {n_ok} ok, "
                f"{n_bytes / 1e6:.1f} MB, {fetcher.n_requests} requests, {el / 60:.1f} min")
    if stop.exists():
        stop.unlink()
    say(f"end: {n_ok} files, {n_bytes:,} bytes, {fetcher.n_requests} requests, {(time.time() - t0) / 60:.1f} min")
    return code


def status():
    rows = []
    if TSV.exists():
        for ln in TSV.read_text().splitlines()[1:]:
            p = ln.split("\t")
            if len(p) >= 9:
                rows.append(dict(zip(COLS, p + [""] * (len(COLS) - len(p)))))
    latest = {}
    for r in rows:
        latest[int(r["id"])] = r
    pl = plan()
    by = {}
    for bid, group, _ in pl:
        r = latest.get(bid)
        st = (r["status"] if r["status"] != "ok" or r["verified"] == "1" else "ok_unverified") if r else "pending"
        by.setdefault(group, {}).setdefault(st, 0)
        by[group][st] += 1
    tot_bytes = sum(int(r["bytes"]) for r in latest.values() if r["status"] == "ok" and r["verified"] == "1")
    out = {"planned": len(pl), "by_group": by,
           "files_ok": sum(1 for r in latest.values() if r["status"] == "ok" and r["verified"] == "1"),
           "bytes_ok": tot_bytes, "requests": sum(int(r["n_requests"] or 0) for r in rows)}
    print(json.dumps(out, indent=1))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["plan", "run", "status"])
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    if a.cmd == "plan":
        pl = plan()
        print(json.dumps({"total": len(pl), "mirror_only": sum(g == "mirror_only" for _, g, _ in pl),
                          "sedthh_only": sum(g == "sedthh_only" for _, g, _ in pl)}))
        return 0
    if a.cmd == "status":
        status()
        return 0
    return run(a.limit)


if __name__ == "__main__":
    sys.exit(main())
