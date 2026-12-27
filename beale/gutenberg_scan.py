"""Polite, resumable, streaming key-text search over all English Project Gutenberg plain texts.

For every English ebook id in GUTINDEX.ALL (ascending), fetch the plain text from the xmission
mirror ONLY (one request at a time, >= 1 s + 0-0.5 s jitter between request starts), strip the PG
header/footer, score it against the Beale ciphers with two sliding-start statistics, and discard
the text (nothing from the corpus is kept on disk):

  quad  : m6_keysearch.slide_scores (mean quadgram log10-prob of the decode)
          -> B3, B1, B1_in_key (B1 numbers <= 1312), B1_part2 (B1[206:])
  alpha : alpha_keysearch.alpha_scan (alphabet-step excess of the true cipher order over 8
          shuffled orders, prose-like windows only)                        -> B3, B1_part2, B1_part1

For each target, z = (best - mean over starts) / sd over starts; any z >= 7 (either statistic)
also goes to hits.jsonl.

    .venv/bin/python -m beale.gutenberg_scan [--limit N] [--start-id K] [--retry-failed] [--dry-run]

--limit N restricts the run to the first N English ids (at/after --start-id); ids already recorded
in results.jsonl are skipped, so re-running the same command resumes. Outputs, in
data/derived/gutenberg_scan/: results.jsonl, hits.jsonl, progress.json, run.log.
Graceful stop: `touch data/derived/gutenberg_scan/STOP` (the current id finishes, the STOP file is
removed, the process exits 0). SIGTERM does the same.
"""
import argparse
import fcntl
import http.client
import json
import os
import random
import re
import signal
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.alpha_keysearch import alpha_scan  # noqa: E402
from beale.m6_keysearch import P4, TOKENIZER, WORD_RE, slide_scores, tokenize, word_initials  # noqa: E402,F401
from beale.ngram import strip_gutenberg  # noqa: E402

MIRROR = "https://mirrors.xmission.com/gutenberg/"
UA = "BealeCipherResearch/0.1 (personal research; slow single-connection text fetch)"
INDEX_PATH = ROOT / "data/raw/gutenberg_index/GUTINDEX.ALL"
OUT_DIR = ROOT / "data/derived/gutenberg_scan"

MIN_GAP = 1.0            # s between the starts of consecutive requests ... (3.0 until 2026-12-04;
JITTER = 0.5             # ... plus U(0, JITTER)   lowered once only ~5k books were left for the mirror)
BACKOFF_START = 60.0     # s; doubles per transient failure, persists across ids until a success
BACKOFF_CAP = 1800.0
RETRY_AFTER_CAP = 7200.0
MAX_TRIES = 5            # transient failures per id before giving up on it
CONSEC_FAIL_LIMIT = 20   # consecutive failed ids -> long sleep
CONSEC_FAIL_SLEEP = 3600.0
SOCKET_TIMEOUT = 60.0
MAX_DOWNLOAD_SECS = 600.0
MAX_BYTES = 64 * 2 ** 20  # larger files are skipped (status too_large), not downloaded
SUFFIXES = ("-0.txt", ".txt", "-8.txt")
OLD_FIRST = (".txt", "-0.txt", "-8.txt")
OLD_ID_MAX = 71000  # books the local copies lack below this id are mostly old ASCII "<id>.txt" files
                    # (921 of 930 in the v1 run): try that name first and save a 404 per book


def suffix_order(book_id):
    return OLD_FIRST if book_id < OLD_ID_MAX else SUFFIXES
Z_HIT = 7.0
N_DECODE = 120
N_KEYWORDS = 20
RETRYABLE = {"failed", "error"}
ALPHA_SEGMENT = 2_000_000  # alpha_scan's prose mask needs ~3 x 26 x 8 bytes per word: books
                           # longer than 2 segments are scanned in overlapping segments



def _targets():
    C = S.load_ciphers()
    b1 = C["B1"]
    quad = {"B3": C["B3"], "B1": b1, "B1_in_key": [x for x in b1 if x <= 1312], "B1_part2": b1[206:]}
    alpha = {"B3": C["B3"], "B1_part2": b1[206:], "B1_part1": b1[:206]}
    as_arr = lambda d: {k: np.asarray(v, np.int64) for k, v in d.items()}  # noqa: E731
    return {"quad": as_arr(quad), "alpha": as_arr(alpha)}


TARGETS = _targets()
# Second pass with hyphenated words counted as two (Beale's convention for B2's key), for the two
# targets that could be genuine messages under an unknown key: B3 and B1's second part.
TARGETS_HS = {"quad": {k: TARGETS["quad"][k] for k in ("B3", "B1_part2")},
              "alpha": {k: TARGETS["alpha"][k] for k in ("B3", "B1_part2")}}


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


# ------------------------------------------------------------------------------------- index
@dataclass
class Entry:
    id: int
    title: str
    langs: list = field(default_factory=list)
    copyright: bool = False

    @property
    def english(self):
        # untagged = English; a tag that mentions English (bilingual etc.) is kept
        return not self.langs or any(re.search(r"\bengl", s, re.I) for s in self.langs)


_HDR = re.compile(r"^(?P<title>\S.*?)\s+(?P<id>\d{1,6})(?P<c>[A-Z]?)\s*$")
_HDR_WIDE = re.compile(r"^\S.*?\s{2,}\d{1,6}[A-Z]?\s*$")
_STRUCT = re.compile(r"^\s*(TITLE and AUTHOR|=+\s*$|GUTINDEX\.\d+|\*+|~ ~|<===|\[NOTE)")
_LANG = re.compile(r"(?:^|\[)\s*Languages?\s*:\s*([^\]\[]*)", re.I)


def parse_index(path=INDEX_PATH):
    """GUTINDEX.ALL -> (entries sorted by id, diagnostics).

    Listing entries are blocks separated by blank lines. The first line is unindented and ends in
    the ebook number (optionally followed by 'C' = copyrighted); the title may wrap onto further
    lines (indented or not); metadata lines are indented and bracketed, e.g. ' [Language: French]'
    (sometimes several on a line, sometimes wrapped, occasionally missing a bracket)."""
    text = path.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
    a = text.find("<===LISTINGS===>")
    b = text.find("<==End of GUTINDEX.ALL==>")
    lines = text[a if a >= 0 else 0: b if b >= 0 else len(text)].split("\n")
    entries, cur, in_meta, pending = {}, None, False, []
    diag = {"duplicates": 0, "orphan_lines": 0}

    def close(e):
        if e is None:
            return
        if e.id in entries:  # a few ids are listed twice (sometimes for two different books):
            diag["duplicates"] += 1  # keep the first listing unless only the later one is English
            if e.english and not entries[e.id].english:
                entries[e.id] = e
        else:
            entries[e.id] = e

    for ln in lines:
        if not ln.strip():
            close(cur)
            cur, in_meta, pending = None, False, []
            continue
        m = _HDR.match(ln.lstrip())
        if m and cur is not None:
            # a new entry without a separating blank line: only an unindented line whose number
            # is right-aligned after a wide gap (title wraps never look like that)
            m = m if (not ln[0].isspace() and _HDR_WIDE.match(ln) and len(ln.rstrip()) >= 60) else None
        if m:
            close(cur)
            # title lines before the numbered line (number printed on the 2nd line of the entry)
            title = " ".join([p.strip() for p in pending if not _STRUCT.match(p)] + [m["title"]])
            cur = Entry(int(m["id"]), re.sub(r"\s+", " ", title).strip(), copyright=m["c"] == "C")
            in_meta, pending = False, []
            continue
        if cur is None:
            diag["orphan_lines"] += 1  # section headers, notes, '~ ~ ~' lines
            pending.append(ln)
            continue
        s = ln.strip()
        for lm in _LANG.finditer(s):
            cur.langs.append(lm.group(1).strip())
        if s.startswith("[") or in_meta or _LANG.search(s):
            in_meta = s.count("[") > s.count("]") or (in_meta and "]" not in s)
        else:
            cur.title += " " + re.sub(r"\s+", " ", s)
    close(cur)
    out = sorted(entries.values(), key=lambda e: e.id)
    diag.update(n_entries=len(out), n_english=sum(e.english for e in out),
                n_tagged_with_english=sum(bool(e.langs) and e.english for e in out),
                max_id=out[-1].id if out else 0)
    return out, diag


# ------------------------------------------------------------------------------------- fetch
class StopRequested(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):  # surface 3xx as HTTPError; we follow (paced) ourselves
        return None


@dataclass
class Resp:
    kind: str                # ok | missing | redirect | transient | too_large
    code: int = None
    data: bytes = None
    location: str = None
    retry_after: float = None
    err: str = None
    t: float = 0.0


def book_path(book_id: int) -> str:
    d = str(book_id)
    return (f"0/{d}/" if len(d) == 1 else "/".join(d[:-1]) + f"/{d}/")


def _retry_after(h):
    try:
        return min(float(h.get("Retry-After")), RETRY_AFTER_CAP)
    except (TypeError, ValueError):
        return None


def decode_text(data: bytes) -> str:
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")


class Fetcher:
    """Strictly sequential, paced GETs against the mirror (nothing else is ever contacted)."""

    def __init__(self, log, should_stop):
        self.log, self.should_stop = log, should_stop
        self.opener = urllib.request.build_opener(_NoRedirect())
        self.last_start = time.monotonic()  # pace even the first request (e.g. after a restart)
        self.backoff = BACKOFF_START
        self.hold_until = 0.0
        self.n_requests = 0

    def sleep(self, seconds, interruptible=True):
        end = time.monotonic() + seconds
        while (left := end - time.monotonic()) > 0:
            if interruptible and self.should_stop():
                raise StopRequested
            time.sleep(min(1.0, left))

    def _pace(self):
        if self.hold_until > time.monotonic():
            self.sleep(self.hold_until - time.monotonic())
        if self.last_start is not None:
            wait = self.last_start + MIN_GAP + random.uniform(0, JITTER) - time.monotonic()
            if wait > 0:
                self.sleep(wait, interruptible=False)
        self.last_start = time.monotonic()

    def _once(self, url) -> Resp:
        if not url.startswith(MIRROR):
            raise ValueError(f"refusing non-mirror URL {url}")
        self._pace()
        self.n_requests += 1
        t = time.time()
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
        try:
            r = self.opener.open(req, timeout=SOCKET_TIMEOUT)
        except urllib.error.HTTPError as e:
            code, h = e.code, e.headers
            e.close()
            if code in (404, 410):
                return Resp("missing", code, t=t)
            if code in (301, 302, 303, 307, 308):
                return Resp("redirect", code, location=h.get("Location"), t=t)
            return Resp("transient", code, retry_after=_retry_after(h), err=f"HTTP {code}", t=t)
        except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as e:
            return Resp("transient", err=repr(e)[:200], t=t)
        try:
            with r:
                code = r.status
                clen = r.headers.get("Content-Length")
                if clen and clen.isdigit() and int(clen) > MAX_BYTES:
                    return Resp("too_large", code, err=f"Content-Length {clen}", t=t)
                ctype = (r.headers.get("Content-Type") or "").lower()
                gz = (r.headers.get("Content-Encoding") or "").lower() == "gzip"
                chunks, n, t_end = [], 0, time.monotonic() + MAX_DOWNLOAD_SECS
                while True:
                    ch = r.read(1 << 16)
                    if not ch:
                        break
                    chunks.append(ch)
                    n += len(ch)
                    if n > MAX_BYTES:
                        return Resp("too_large", code, err=f">{MAX_BYTES} bytes", t=t)
                    if time.monotonic() > t_end:
                        return Resp("transient", code, err="download too slow", t=t)
        except (http.client.HTTPException, OSError, ValueError) as e:
            return Resp("transient", err=repr(e)[:200], t=t)
        data = b"".join(chunks)
        if gz:
            try:
                d = zlib.decompressobj(16 + zlib.MAX_WBITS)
                data = d.decompress(data, MAX_BYTES + 1)
            except zlib.error as e:
                return Resp("transient", code, err=f"gzip: {e}", t=t)
            if len(data) > MAX_BYTES or d.unconsumed_tail:
                return Resp("too_large", code, err="decompressed too large", t=t)
        if "text/html" in ctype:  # a soft error page, not a book
            return Resp("missing", code, err="text/html response", t=t)
        return Resp("ok", code, data=data, t=t)

    def get(self, url) -> Resp:
        for _ in range(4):  # follow up to 3 same-mirror redirects, each paced like any request
            r = self._once(url)
            if r.kind != "redirect":
                return r
            loc = urllib.parse.urljoin(url, r.location or "")
            if not loc.startswith(MIRROR):
                self.log(f"WARN {url} redirects off-mirror to {loc!r}; not followed")
                return Resp("missing", r.code, err="off-mirror redirect", t=r.t)
            url = loc
        return Resp("missing", r.code, err="too many redirects", t=r.t)

    def _ok(self):
        self.backoff, self.hold_until = BACKOFF_START, 0.0

    def _failed(self, what, r, tries):
        wait = max(self.backoff, r.retry_after or 0.0)
        self.hold_until = time.monotonic() + wait
        self.backoff = min(self.backoff * 2, BACKOFF_CAP)
        self.log(f"ERROR {what}: {r.err or r.code} (try {tries}/{MAX_TRIES}); backing off {wait:.0f} s")

    def fetch_book(self, book_id):
        """-> (status, text|None, filename|None, request log). status: ok|not_found|failed|too_large."""
        reqs, tries = [], 0
        for suf in suffix_order(book_id):
            fname = f"{book_id}{suf}"
            url = MIRROR + book_path(book_id) + fname
            while True:
                r = self.get(url)
                reqs.append({"f": suf, "t": round(r.t, 3), "code": r.code, "kind": r.kind})
                if r.kind in ("ok", "too_large", "missing"):
                    self._ok()
                if r.kind == "ok":
                    return "ok", decode_text(r.data), fname, reqs
                if r.kind == "too_large":
                    return "too_large", None, fname, reqs
                if r.kind == "missing":
                    break
                tries += 1
                self._failed(f"id={book_id} GET {fname}", r, tries)
                if tries >= MAX_TRIES:
                    return "failed", None, fname, reqs
        return "not_found", None, None, reqs

    def fetch_index(self, path):
        r = self.get(MIRROR + "GUTINDEX.ALL")
        if r.kind != "ok":
            raise RuntimeError(f"could not download GUTINDEX.ALL: {r.kind} {r.code} {r.err}")
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        tmp.write_bytes(r.data)
        os.replace(tmp, path)


# ------------------------------------------------------------------------------------- scan
def _stats(sc):
    n = len(sc)
    mean, sd = float(sc.mean()), float(sc.std())
    k = min(3, n)
    top = np.argpartition(sc, n - k)[n - k:]
    top = top[np.argsort(sc[top])[::-1]]
    zf = lambda v: (float(v) - mean) / (sd + 1e-12)  # noqa: E731
    b = int(top[0])
    return {"best": float(sc[b]), "start": b + 1, "z": round(zf(sc[b]), 4), "mean": mean, "sd": sd,
            "n_starts": n, "top3": [[int(s) + 1, round(zf(sc[s]), 3)] for s in top]}


def _quad(W, c):
    return _stats(slide_scores(W, c, P4))


def _alpha(W, c):
    """alpha_keysearch.alpha_scan, run on overlapping segments for very long books (its prose mask
    is O(26 n) floats); segment starts are mapped back, and the best-z segment is reported."""
    maxc = int(c.max())
    if len(W) <= 2 * ALPHA_SEGMENT:
        return alpha_scan(W, c)
    best, n_ok, n_ex, k = None, 0, 0, 0
    for off in range(0, len(W) - maxc + 1, ALPHA_SEGMENT):
        r = alpha_scan(W[off: off + ALPHA_SEGMENT + maxc - 1], c)
        k += 1
        if r is None:
            continue
        n_ok, n_ex = n_ok + r["n_starts"], n_ex + r["excluded_starts"]
        r["start"] += off
        if best is None or r["z"] > best["z"]:
            best = r
    if best is not None:
        best.update(n_starts=n_ok, excluded_starts=n_ex, segments=k)
    return best


STAT_FUNCS = {"quad": _quad, "alpha": _alpha}


def scan_words(W, targets=TARGETS):
    """W: int array of word initials. -> {"quad": {target: stats|None}, "alpha": {target: dict|None}}
    quad dicts: best, start (1-based), z, mean, sd, n_starts, top3 [[start, z], ...];
    alpha dicts: as returned by alpha_keysearch.alpha_scan (best_rate, best_excess, start, z,
    n_starts, excluded_starts). None = text shorter than the cipher's largest number (or, for alpha,
    too few prose-like starts)."""
    W = np.ascontiguousarray(W, np.int64)
    out = {}
    for stat, tg in targets.items():
        f = STAT_FUNCS[stat]
        out[stat] = {name: (f(W, c) if len(W) >= int(c.max()) else None) for name, c in tg.items()}
    return out


def find_hits(book_id, title, W, scan, get_words, targets=TARGETS, z_hit=Z_HIT):
    hits, words = [], None
    for stat, res in scan.items():
        for name, r in res.items():
            if r is None or r["z"] < z_hit:
                continue
            if words is None:
                words = get_words()
            c, s0 = targets[stat][name], r["start"] - 1
            dec = W[s0 + c - 1]
            h = {"id": book_id, "title": title, "stat": stat, "target": name, "z": r["z"],
                 "start": r["start"], "stats": r,
                 "decoded": "".join(chr(97 + int(x)) for x in dec[:N_DECODE]),
                 "key_words": " ".join(words[s0: s0 + N_KEYWORDS]) if len(words) == len(W) else None,
                 "t": now_iso()}
            if stat == "alpha":  # separates real alphabet walks (mostly +1) from same-letter lists
                d = np.diff(dec)
                h["frac_step0"], h["frac_step1"] = float((d == 0).mean()), float((d == 1).mean())
            h.update(triage(dec, words[s0: s0 + int(c.max())] if len(words) == len(W) else None))
            hits.append(h)
    return hits


def triage(dec, span_words):
    """Tags for checking hits by eye (nothing is filtered on them):
    decode_ioc  index of coincidence of the decoded letters (English ~0.066; 'iiii...' ~1)
    index_like  share of consecutive capitalized words in the key span whose initials do not go
                down alphabetically (prose ~0.5; a back-of-book index or sorted list ~0.9+)
    cap_density share of capitalized words in the key span (prose ~0.1-0.15, 95th percentile 0.19;
                indexes, name lists, catalogs, tables of contents ~0.5+; > 0.6 alone is tagged)"""
    n = np.bincount(dec, minlength=26).astype(float)
    t = {"decode_ioc": round(float((n * (n - 1)).sum() / max(1.0, len(dec) * (len(dec) - 1))), 4)}
    if span_words:
        caps = [w[0].lower() for w in span_words if w[:1].isupper()]
        t["cap_density"] = round(len(caps) / len(span_words), 3)
        if len(caps) > 20:
            t["index_like"] = round(sum(b >= a for a, b in zip(caps, caps[1:])) / (len(caps) - 1), 3)
    if (t["decode_ioc"] > 0.12 or t.get("index_like", 0) > 0.8 or t.get("cap_density", 0) > 0.6
            or (t.get("cap_density", 0) > 0.35 and t.get("index_like", 0) > 0.55)):
        t["likely_artifact"] = True
    return t


def min_words(targets=TARGETS):
    return min(int(c.max()) for tg in targets.values() for c in tg.values())


def score_body(book_id, title, body):
    """Score one book body (PG header/footer already stripped) under both hyphen conventions.
    -> (fields for the results record, hits). Fields: n_words, quad, alpha (hyphenated = 1 word),
    n_words_hs, quad_hs, alpha_hs (hyphenated = 2 words; omitted when the book has no hyphenated
    words, since the result would be identical), tok; status "too_short" if below every target."""
    W = word_initials(body)
    fields = {"tok": TOKENIZER, "n_words": int(len(W))}
    if len(W) < min_words():
        fields["status"] = "too_short"
        return fields, []
    scan = scan_words(W)
    fields.update(scan)
    hits = find_hits(book_id, title, W, scan, lambda: tokenize(body))
    Wh = word_initials(body, split_hyphens=True)
    if len(Wh) != len(W):
        fields["n_words_hs"] = int(len(Wh))
        sh = scan_words(Wh, TARGETS_HS)
        fields["quad_hs"], fields["alpha_hs"] = sh["quad"], sh["alpha"]
        hh = find_hits(book_id, title, Wh, sh, lambda: tokenize(body, split_hyphens=True), targets=TARGETS_HS)
        for h in hh:
            h["hyphens"] = "split"
        hits += hh
    return fields, hits


# ------------------------------------------------------------------------------------- outputs
class Outputs:
    def __init__(self, d: Path):
        self.dir = Path(d)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.results, self.hits = self.dir / "results.jsonl", self.dir / "hits.jsonl"
        self.progress, self.logf, self.stop = self.dir / "progress.json", self.dir / "run.log", self.dir / "STOP"

    @staticmethod
    def _append(path, line):
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
            f.flush()
            os.fsync(f.fileno())

    def append_json(self, path, obj):
        self._append(path, json.dumps(obj, ensure_ascii=False))

    def log(self, msg):
        line = f"{now_iso()} {msg}"
        self._append(self.logf, line)
        print(line, flush=True)

    def load_status(self):
        """id -> latest recorded status (a torn last line from a crash is ignored)."""
        st = {}
        if self.results.exists():
            for ln in self.results.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    r = json.loads(ln)
                    st[int(r["id"])] = r["status"]
                except (ValueError, KeyError, TypeError):
                    continue
        return st

    def read_progress(self):
        try:
            return json.loads(self.progress.read_text())
        except (OSError, ValueError):
            return {}

    def write_progress(self, obj):
        tmp = self.progress.with_suffix(".tmp")
        tmp.write_text(json.dumps(obj, indent=1))
        os.replace(tmp, self.progress)


def _fmt_line(rec):
    parts = [f"id={rec['id']}", rec["status"]]
    if "n_words" in rec:
        parts.append(f"{rec['n_words']:,}w")
    if rec.get("file"):
        parts.append(rec["file"])
    parts.append(f"req={len(rec.get('requests', []))}")
    ab = {"B1_in_key": "B1k", "B1_part1": "B1p1", "B1_part2": "B1p2"}
    for stat in ("quad", "alpha", "quad_hs", "alpha_hs"):
        if stat in rec:
            zs = " ".join(f"{ab.get(k, k)} {v['z']:.2f}" if v else f"{ab.get(k, k)} -" for k, v in rec[stat].items())
            parts.append(f"| {stat} {zs}")
    parts.append(f"| {rec['secs']:.1f}s | {rec['title'][:70]}")
    if rec.get("n_hits"):
        parts.append(f"*** {rec['n_hits']} HIT(S) ***")
    return " ".join(parts)


# ------------------------------------------------------------------------------------- run
def process(entry, fetcher):
    t0 = time.time()
    status, text, fname, reqs = fetcher.fetch_book(entry.id)
    rec = {"id": entry.id, "title": entry.title, "status": status, "file": fname, "requests": reqs}
    hits = []
    if status == "ok":
        rec["bytes"] = len(text)
        body = strip_gutenberg(text)
        del text
        fields, hits = score_body(entry.id, entry.title, body)
        rec.update(fields)
        if rec["status"] == "ok":
            rec["n_hits"] = len(hits)
        del body
    rec["secs"] = round(time.time() - t0, 2)
    rec["t"] = now_iso()
    return rec, hits


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, default=None, help="only the first N English ids (at/after --start-id)")
    ap.add_argument("--start-id", type=int, default=0, help="skip ids below K")
    ap.add_argument("--retry-failed", action="store_true", help="re-attempt ids recorded as failed/error")
    ap.add_argument("--dry-run", action="store_true", help="parse the index and report what would run")
    args = ap.parse_args(argv)

    out = Outputs(OUT_DIR)
    term = {"flag": False}
    signal.signal(signal.SIGTERM, lambda *_: term.update(flag=True))
    should_stop = lambda: term["flag"] or out.stop.exists()  # noqa: E731
    fetcher = Fetcher(out.log, should_stop)

    if not INDEX_PATH.exists() or INDEX_PATH.stat().st_size < 1_000_000:
        out.log(f"downloading {MIRROR}GUTINDEX.ALL")
        fetcher.fetch_index(INDEX_PATH)
    entries, diag = parse_index(INDEX_PATH)
    english = [e for e in entries if e.english]
    eng_ids = {e.id for e in english}
    scope = [e for e in english if e.id >= args.start_id]
    if args.limit is not None:
        scope = scope[: args.limit]
    status = out.load_status()
    redo = RETRYABLE if args.retry_failed else set()
    todo = [e for e in scope if e.id not in status or status[e.id] in redo]
    summary = (f"index: {diag['n_entries']} entries (max id {diag['max_id']}), {len(english)} English "
               f"({diag['n_tagged_with_english']} of them tagged with a language that includes English), "
               f"{diag['duplicates']} duplicate listings; scope {len(scope)} ids, "
               f"{len(scope) - len(todo)} already recorded, {len(todo)} to do")
    if args.dry_run:
        print(summary)
        return 0
    # one instance at a time (two would double the request rate); the OS drops the lock on exit
    lock = open(out.dir / ".lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("another gutenberg_scan is already running on this output directory; exiting", file=sys.stderr)
        return 1
    out.log(f"run start (pid {os.getpid()}): {summary}")

    prev = out.read_progress()
    started_at = prev.get("started_at") or now_iso()
    run_t0, run_started = time.time(), now_iso()
    n_run, consec_fail, n_hits_run = 0, 0, 0
    exit_code, why = 0, "scope complete"

    def progress():
        counts = {}
        for i, s in status.items():
            if i in eng_ids:
                counts[s] = counts.get(s, 0) + 1
        done = sum(counts.values())
        avg = (time.time() - run_t0) / n_run if n_run else None
        remaining = len(english) - done
        eta = avg * remaining if avg else None
        out.write_progress({
            "ids_done": done, "ids_total": len(english), "ids_remaining": remaining,
            "ok": counts.get("ok", 0), "failed": counts.get("failed", 0) + counts.get("error", 0),
            "status_counts": counts, "hits_this_run": n_hits_run, "requests_this_run": fetcher.n_requests,
            "ids_this_run": n_run, "started_at": started_at, "run_started_at": run_started,
            "last_update": now_iso(), "avg_seconds_per_id": round(avg, 3) if avg else None,
            "eta_seconds": round(eta) if eta else None,
            "eta_at": (datetime.now() + timedelta(seconds=eta)).isoformat(timespec="seconds") if eta else None,
            "pid": os.getpid()})

    try:
        for e in todo:
            if should_stop():
                why = "STOP file" if out.stop.exists() else "SIGTERM"
                break
            try:
                rec, hits = process(e, fetcher)
            except StopRequested:
                why = "stop requested during a backoff wait; id %d not recorded" % e.id
                break
            except Exception as ex:  # keep going; recorded as retryable 'error'
                rec, hits = {"id": e.id, "title": e.title, "status": "error", "error": repr(ex)[:300],
                             "secs": 0.0, "t": now_iso()}, []
                out.log(f"ERROR id={e.id}: {ex!r}")
            out.append_json(out.results, rec)
            for h in hits:
                out.append_json(out.hits, h)
            status[e.id] = rec["status"]
            n_run += 1
            n_hits_run += len(hits)
            out.log(_fmt_line(rec))
            progress()
            consec_fail = consec_fail + 1 if rec["status"] in RETRYABLE else 0
            if consec_fail >= CONSEC_FAIL_LIMIT:
                out.log(f"ERROR {consec_fail} consecutive ids failed; sleeping {CONSEC_FAIL_SLEEP:.0f} s")
                try:
                    fetcher.sleep(CONSEC_FAIL_SLEEP)
                except StopRequested:
                    why = "stop requested during the long sleep"
                    break
                consec_fail = 0
    except KeyboardInterrupt:
        why, exit_code = "KeyboardInterrupt (current id not recorded)", 130
    if out.stop.exists() and why != "scope complete":
        out.stop.unlink()
        why += " (file removed)"
    progress()
    out.log(f"run end: {why}; {n_run} ids this run, {fetcher.n_requests} requests, {n_hits_run} hits")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
