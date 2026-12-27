"""Letter-count key search: number n = the n-th LETTER of the key text (a-z only, counted
continuously from some start letter, ignoring spaces, punctuation and digits), instead of the
initial of the n-th word as in the usual book cipher (beale.m6_keysearch, beale.gutenberg_scan).

Per book: letter_stream(text) -> int array L (0..25); for each target cipher c and every start s,
the decode L[s + c_i - 1] is scored by its mean quadgram log10-prob (m6_keysearch.slide_scores);
z = (best - mean over starts) / sd over starts (gutenberg_scan._stats). Targets: B3 (618 numbers,
max 975) and B1_part2 (= B1[206:], 314 numbers, max 2906). Optional (--alpha): the alphabet-walk
detector alpha_keysearch.alpha_scan on the same letter stream.

    .venv/bin/python -m beale.letter_scan calibrate [--part noise|bury|alpha|speed|summary|all]
    .venv/bin/python -m beale.letter_scan run [--source all|manu|pgen|sedthh] [--wait-for-word-scan]
                                              [--alpha] [--limit N]

`run` walks the local Hugging Face copies of Project Gutenberg (beale.hf_scan.Source) in the order
manu -> pgen -> sedthh; an id recorded as ok/too_short (from any source) is never scanned again,
so rerunning resumes and later sources only fill gaps (with --alpha, "ok" records that lack alpha
results are rescanned, so an --alpha run can follow a quad-only one; the latest record wins).
Outputs in data/derived/letter_scan/: results.jsonl (one record per book), hits.jsonl (z >= Z_HIT,
with decode, key text and the gutenberg_scan.triage tags), progress.json, run.log.
Own lock: data/derived/letter_scan/.lock.

The letter scan never runs at the same time as the word scan (data/derived/gutenberg_scan/.lock,
which is only ever opened read-only here, with a shared flock that is dropped at once):
  - without --wait-for-word-scan it refuses to start while the word scan holds that lock;
  - with --wait-for-word-scan it blocks (LOCK_SH) until the lock is free, then also until the word
    scan's run.log has been idle for --quiet-secs (default 600 s): fill_gaps.sh releases the lock
    for a few seconds between its steps, and every step logs to run.log;
  - during the run it re-checks every 60 s and pauses (same wait) if a word scan has started.
Stop: `touch data/derived/letter_scan/STOP` (exit code 3) or SIGTERM; rerun the command to resume.
"""
import argparse
import fcntl
import json
import os
import re
import signal
import sys
import threading
import time
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.alpha_keysearch import alpha_scan  # noqa: E402
from beale.gutenberg_scan import (INDEX_PATH, TARGETS, Outputs, _stats, now_iso, parse_index,  # noqa: E402
                                  triage)
from beale.hf_scan import DONE, STOPPED, Source  # noqa: E402
from beale.m6_keysearch import P4, clean_markup, slide_scores, tokenize, word_initials  # noqa: E402
from beale.ngram import strip_gutenberg  # noqa: E402

OUT_DIR = ROOT / "data/derived/letter_scan"
WORD_SCAN_LOCK = ROOT / "data/derived/gutenberg_scan/.lock"
WORD_SCAN_RESULTS = ROOT / "data/derived/gutenberg_scan/results.jsonl"
WORD_SCAN_LOG = ROOT / "data/derived/gutenberg_scan/run.log"
CAL_PATH = ROOT / "results/letter_scan_calibration.json"
SOURCE_ORDER = ("manu", "pgen", "sedthh")
TARGETS_L = {"B3": TARGETS["quad"]["B3"], "B1_part2": TARGETS["quad"]["B1_part2"]}
MIN_LETTERS = min(int(c.max()) for c in TARGETS_L.values())  # 975: below this, status too_short
# Hit threshold, from the calibration (results/letter_scan.md, results/letter_scan_calibration.json):
# over the ~2.2e10 starts per target of the whole run, the noise maximum in running prose projects
# to z 6.2-6.4 (B3) and 6.3-6.6 (B1_part2) (Gaussian / exponential tail fits to 1.25e8 sampled
# starts); expected noise exceedances of 7.0 in the whole run <= 0.04 (B3) and <= 0.14 (B1_part2).
# A correctly counted key gives z 14.3-17.6 (B3) / 12.6-15.0 (B1_part2); z >= 7 still catches a B3
# key with ~70% of its letters right and a B1_part2 key with ~80%. Hits are a review queue: indexes,
# tables etc. can still exceed 7 (see the triage tags), and every book's z is in results.jsonl.
Z_HIT = 7.0
Z_HIT_ALPHA = 7.0
N_DECODE = 120
KEY_TEXT_CHARS = 600
WORD_CHECK_SECS = 60.0
VERSION = "letters-v1"


# ------------------------------------------------------------------------------- letter stream
# Letters without a one-letter ASCII base. NFKD already handles accents (é -> e), the long s
# (ſ -> s) and the ligature code points (ﬁ -> fi); æ/œ are printed ligatures of two letters.
_LIG = {"æ": "ae", "œ": "oe", "ß": "ss", "ø": "o", "ł": "l", "đ": "d", "ð": "d", "þ": "th",
        "ı": "i", "ħ": "h", "ŧ": "t", "ŋ": "n", "ĸ": "k"}


class _LetterFold(dict):
    """str.translate table for non-ASCII characters: a letter -> its ASCII base letter(s), lower
    case ('É' -> 'e', 'Æ' -> 'ae'); letters without an ASCII base (Greek, Cyrillic, ...) and all
    non-letters -> '' (dropped). Unlike m6_keysearch._Fold (which keeps a placeholder 'x' so that
    a Greek word still counts as a word), nothing outside a-z is counted as a letter here."""
    def __missing__(self, o):
        ch = chr(o)
        if not ch.isalpha():
            v = ""
        else:
            low = ch.lower()
            v = _LIG.get(low[:1])
            if v is None:
                v = "".join(x for x in unicodedata.normalize("NFKD", low) if "a" <= x <= "z")
        self[o] = v
        return v


_LFOLD = _LetterFold()
_NONASCII = re.compile(r"[^\x00-\x7f]+")
_DEL = bytes(i for i in range(256) if not (65 <= i <= 90 or 97 <= i <= 122))
_LOWER = bytes.maketrans(bytes(range(65, 91)), bytes(range(97, 123)))


def _clean(text: str) -> str:
    return clean_markup(strip_gutenberg(text))


def _fold(t: str) -> str:
    return t if t.isascii() else _NONASCII.sub(lambda m: m.group().translate(_LFOLD), t)


def letter_stream(text: str) -> np.ndarray:
    """Text -> int64 array of its letters (a=0 .. z=25), in order. Applies strip_gutenberg (PG
    header/footer) and m6_keysearch.clean_markup (page anchors "[Pg 12]", "{12}", "[iv]"; the
    labels "[Footnote", "[Illustration", ...), folds accented letters to their base letter and
    keeps a-z only (spaces, punctuation, digits and non-Latin letters are not counted)."""
    b = _fold(_clean(text)).encode("ascii", "ignore").translate(_LOWER, _DEL)
    return np.frombuffer(b, np.uint8).astype(np.int64) - 97


def letter_offsets(text: str):
    """-> (cleaned text, int array: index in the cleaned text of the character that produced each
    letter of letter_stream(text)). For locating hits (an æ yields two letters, same offset)."""
    t = _clean(text)
    cp = np.frombuffer(t.encode("utf-32-le"), np.uint32)
    cnt = (((cp >= 65) & (cp <= 90)) | ((cp >= 97) & (cp <= 122))).astype(np.int64)
    hi = np.flatnonzero(cp >= 128)
    if len(hi):
        u, inv = np.unique(cp[hi], return_inverse=True)
        cnt[hi] = np.array([len(_LFOLD[int(x)]) for x in u], np.int64)[inv]
    return t, np.repeat(np.arange(len(t)), cnt)


# ------------------------------------------------------------------------------- scoring
ALPHA_SEGMENT = 1_000_000  # letters; alpha_scan's prose mask needs ~3 x 26 x 8 bytes per position


def _alpha(L, c, seg=ALPHA_SEGMENT):
    """gutenberg_scan._alpha with a letter-sized segment: alpha_scan on overlapping segments for
    long streams; starts mapped back, the best-z segment reported."""
    maxc = int(c.max())
    if len(L) <= 2 * seg:
        return alpha_scan(L, c)
    best, n_ok, n_ex, k = None, 0, 0, 0
    for off in range(0, len(L) - maxc + 1, seg):
        r = alpha_scan(L[off: off + seg + maxc - 1], c)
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


def score_letters(L, targets=TARGETS_L, alpha=False):
    """-> {"quad": {target: _stats dict | None}, ["alpha": {target: alpha_scan dict | None}]}.
    None = fewer letters than the cipher's largest number."""
    L = np.ascontiguousarray(L, np.int64)
    out = {"quad": {k: (_stats(slide_scores(L, c, P4)) if len(L) >= int(c.max()) else None)
                    for k, c in targets.items()}}
    if alpha:
        out["alpha"] = {k: (_alpha(L, c) if len(L) >= int(c.max()) else None) for k, c in targets.items()}
    return out


def find_letter_hits(book_id, title, text, L, scan, targets=TARGETS_L):
    hits, loc = [], None
    for stat, res in scan.items():
        zmin = Z_HIT if stat == "quad" else Z_HIT_ALPHA
        for name, r in res.items():
            if r is None or r["z"] < zmin:
                continue
            if loc is None:
                loc = letter_offsets(text)
                if len(loc[1]) != len(L):  # should never happen; keep the hit without key text
                    loc = (None, None)
            c, s0 = targets[name], r["start"] - 1
            dec = L[s0 + c - 1]
            h = {"id": book_id, "title": title, "stat": stat, "target": name, "z": r["z"],
                 "start_letter": r["start"], "stats": r,
                 "decoded": "".join(chr(97 + int(x)) for x in dec[:N_DECODE]), "t": now_iso()}
            span_words = None
            if loc[0] is not None:
                t, offs = loc
                a, b = int(offs[s0]), int(offs[min(s0 + int(c.max()) - 1, len(offs) - 1)]) + 1
                span = t[a:b]
                h["key_char_offset"] = a
                h["key_text"] = re.sub(r"\s+", " ", span[:KEY_TEXT_CHARS])
                span_words = tokenize(span)
            if stat == "alpha":
                d = np.diff(dec)
                h["frac_step0"], h["frac_step1"] = float((d == 0).mean()), float((d == 1).mean())
            h.update(triage(dec, span_words))
            hits.append(h)
    return hits


def process_book(book_id, title, text, shard, label, raw_id=None, alpha=False):
    t0 = time.time()
    rec = {"id": book_id, "title": title, "status": "ok", "file": shard, "source": label, "v": VERSION}
    if raw_id is not None and len(str(raw_id)) <= 64:
        rec["raw_id"] = str(raw_id)
    rec["bytes"] = len(text.encode("utf-8", "replace"))
    L = letter_stream(text)
    rec["n_letters"] = int(len(L))
    hits = []
    if len(L) < MIN_LETTERS:
        rec["status"] = "too_short"
    else:
        scan = score_letters(L, alpha=alpha)
        rec.update(scan)
        hits = find_letter_hits(book_id, title, text, L, scan)
        rec["n_hits"] = len(hits)
    rec["secs"] = round(time.time() - t0, 2)
    rec["t"] = now_iso()
    return rec, hits


def _fmt(rec):
    p = [f"id={rec['id']}", rec["status"], f"{rec.get('n_letters', 0):,}L", rec.get("file") or ""]
    ab = {"B1_part2": "B1p2"}
    for stat in ("quad", "alpha"):
        if stat in rec:
            p.append(f"| {stat} " + " ".join(f"{ab.get(k, k)} {v['z']:.2f}" if v else f"{ab.get(k, k)} -"
                                             for k, v in rec[stat].items()))
    p.append(f"| {rec['secs']:.1f}s | {(rec.get('title') or '')[:70]}")
    if rec.get("n_hits"):
        p.append(f"*** {rec['n_hits']} HIT(S) ***")
    return " ".join(p)


# ------------------------------------------------------------------------------- word-scan lock
def word_scan_running(path=WORD_SCAN_LOCK):
    """True while another process holds the word scan's exclusive lock. The lock file is opened
    read-only (never created or written) and a shared flock is tried and dropped at once."""
    try:
        fd = os.open(path, os.O_RDONLY)
    except FileNotFoundError:
        return False
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        return False
    except BlockingIOError:
        return True
    finally:
        os.close(fd)  # closing drops the shared lock


def _block_shared(path):
    try:
        fd = os.open(path, os.O_RDONLY)
    except FileNotFoundError:
        return
    try:
        fcntl.flock(fd, fcntl.LOCK_SH)  # blocks while the word scan holds LOCK_EX
    finally:
        os.close(fd)


def _idle_secs(path):
    """Seconds since `path` was last modified (stat only; inf if it does not exist)."""
    try:
        return time.time() - os.stat(path).st_mtime
    except OSError:
        return float("inf")


def wait_for_word_scan(log, should_stop, path=WORD_SCAN_LOCK, quiet_secs=600.0, poll=10.0,
                       activity=WORD_SCAN_LOG):
    """Block until the word-scan lock is free, then until the word scan has shown no activity for
    quiet_secs: its run.log unmodified that long (every book and every fill_gaps.sh step logs
    there; between chained steps the lock is free for only a few seconds), or, if there is no
    run.log, the lock free that long. The blocking flock runs in a helper thread so that a STOP
    file / SIGTERM still ends the wait. -> True when clear, False if stopped."""
    while True:
        if word_scan_running(path):
            log(f"word scan holds {path}; waiting for it to finish (shared flock, read-only)")
            th = threading.Thread(target=_block_shared, args=(path,), daemon=True)
            th.start()
            while th.is_alive():
                if should_stop():
                    return False
                th.join(poll)
        t_free, logged = time.time(), False
        while True:
            idle = _idle_secs(activity)
            if (idle if idle != float("inf") else time.time() - t_free) >= quiet_secs:
                return True
            if not logged:
                log(f"word-scan lock is free; waiting until {activity.name} has been idle for {quiet_secs:.0f} s")
                logged = True
            if should_stop():
                return False
            time.sleep(poll)
            if word_scan_running(path):
                break


# ------------------------------------------------------------------------------- runner
def _load_titles():
    try:
        entries, _ = parse_index(INDEX_PATH)
    except OSError:
        return {}, set()
    return {e.id: e.title for e in entries}, {e.id for e in entries if e.english}


def _load_done(out, need_alpha):
    """-> (id -> latest status, set of ids that need no (re)scan). With need_alpha, an "ok" record
    without alpha results is not done, so a later --alpha run upgrades a quad-only scan."""
    status, done = {}, set()
    if out.results.exists():
        with open(out.results, encoding="utf-8", errors="replace") as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                    i, st = int(r["id"]), r["status"]
                except (ValueError, KeyError, TypeError):
                    continue  # a torn last line from a crash
                status[i] = st
                if _is_done(r, need_alpha):
                    done.add(i)
                else:
                    done.discard(i)
    return status, done


def _is_done(rec, need_alpha):
    return rec.get("status") in DONE and (not need_alpha or rec["status"] == "too_short" or "alpha" in rec)


def _todo_counts(sources, done):
    """Distinct ids each source will scan (not done, not in an earlier source): read the id
    columns only (~1 s for all three copies)."""
    import pyarrow.parquet as pq
    claimed = set(done)
    out = {}
    for src in sources:
        ids = set()
        for p in src.files():
            if Path(str(p) + ".ok").exists():
                for raw in pq.read_table(p, columns=[src.cols[0]]).column(0).to_pylist():
                    b = src.pg_id(raw)
                    if b is not None and b not in claimed:
                        ids.add(b)
        out[src.key] = len(ids)
        claimed |= ids
    return out


def run(sources, out_dir=OUT_DIR, wait_word=False, quiet_secs=600.0, alpha=False, limit=None,
        word_lock=WORD_SCAN_LOCK, word_log=WORD_SCAN_LOG):
    out = Outputs(out_dir)
    term = {"flag": False}
    signal.signal(signal.SIGTERM, lambda *_: term.update(flag=True))
    should_stop = lambda: term["flag"] or out.stop.exists()  # noqa: E731
    lock = open(out.dir / ".lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(f"another letter scan holds {out.dir / '.lock'}; exiting", file=sys.stderr)
        return 1
    if word_scan_running(word_lock):
        if not wait_word:
            print(f"the word scan is running ({word_lock} is locked); not starting. Use "
                  "--wait-for-word-scan to queue behind it.", file=sys.stderr)
            return 1
    if wait_word and not wait_for_word_scan(out.log, should_stop, word_lock, quiet_secs, activity=word_log):
        out.stop.unlink(missing_ok=True)
        out.log("letter scan: stopped while waiting for the word scan")
        return STOPPED
    if should_stop():
        out.stop.unlink(missing_ok=True)
        return STOPPED

    titles, eng_ids = _load_titles()
    status, done = _load_done(out, alpha)
    srcs = [Source(k) for k in sources]
    todo = _todo_counts(srcs, done)
    n_todo = sum(todo.values()) if limit is None else min(limit, sum(todo.values()))
    out.log(f"letter_scan start (pid {os.getpid()}, {VERSION}, numba threads "
            f"{os.environ.get('NUMBA_NUM_THREADS', 'default')}): sources {list(sources)}, alpha={alpha}, "
            f"z_hit={Z_HIT}; {len(done)} ids already done; to do: {todo}"
            + (f"; limit {limit}" if limit else ""))
    run_t0, started = time.time(), now_iso()
    n_run = n_skip = n_hits = n_letters = 0
    why, cur = "all sources scanned", {"src": None, "shard": "", "shards_done": 0, "shards_total": 0}
    last_word_check, paused = time.time(), [0.0]

    def progress():
        el = time.time() - run_t0 - paused[0]
        rate = n_run / el if el > 0 and n_run else None
        eta = (n_todo - n_run) / rate if rate else None
        out.write_progress({
            "version": VERSION, "source": cur["src"], "current_shard": cur["shard"],
            "shards_done_this_source": cur["shards_done"], "shards_total_this_source": cur["shards_total"],
            "ids_done_total": len(done), "todo_at_start": todo,
            "books_this_run": n_run, "skipped_already_done": n_skip, "hits_this_run": n_hits,
            "letters_this_run": n_letters, "letters_per_sec": round(n_letters / el) if el > 0 else None,
            "run_started_at": started, "last_update": now_iso(),
            "eta_at": (datetime.now() + timedelta(seconds=eta)).isoformat(timespec="seconds") if eta else None,
            "pid": os.getpid()})

    try:
        for src in srcs:
            shards = src.files()
            cur.update(src=src.label, shards_done=0, shards_total=len(shards))
            seen = set()
            for p in shards:
                if should_stop() or (limit is not None and n_run >= limit):
                    break
                if not Path(str(p) + ".ok").exists():
                    out.log(f"WARN {p.name}: no .ok marker (download not verified); skipped")
                    continue
                cur["shard"] = p.name
                for bid, raw, text in src.iter_books(p):
                    if should_stop() or (limit is not None and n_run >= limit):
                        break
                    if time.time() - last_word_check > WORD_CHECK_SECS:
                        last_word_check = time.time()
                        if word_scan_running(word_lock):
                            out.log("word scan started; pausing the letter scan")
                            progress()
                            tp = time.time()
                            ok = wait_for_word_scan(out.log, should_stop, word_lock, quiet_secs, activity=word_log)
                            paused[0] += time.time() - tp
                            last_word_check = time.time()
                            if not ok:
                                break
                            out.log("resuming the letter scan")
                    if bid is None or bid in seen or bid in done:
                        n_skip += 1
                        continue
                    seen.add(bid)
                    try:
                        rec, hits = process_book(bid, titles.get(bid, ""), text, p.name, src.label, raw, alpha)
                    except Exception as ex:
                        rec, hits = {"id": bid, "title": titles.get(bid, ""), "status": "error", "file": p.name,
                                     "source": src.label, "v": VERSION, "error": repr(ex)[:300], "secs": 0.0,
                                     "t": now_iso()}, []
                        out.log(f"ERROR id={bid}: {ex!r}")
                    if eng_ids and bid not in eng_ids:
                        rec["not_english_in_index"] = True
                    out.append_json(out.results, rec)
                    for h in hits:
                        h["source"] = src.label
                        out.append_json(out.hits, h)
                    status[bid] = rec["status"]
                    if _is_done(rec, alpha):
                        done.add(bid)
                    n_run += 1
                    n_hits += len(hits)
                    n_letters += rec.get("n_letters", 0)
                    out.log(_fmt(rec))
                    if n_run % 20 == 0:
                        progress()
                else:
                    cur["shards_done"] += 1
                    out.log(f"{src.key}: shard {cur['shards_done']}/{len(shards)} done: {p.name}")
                    progress()
            if should_stop() or (limit is not None and n_run >= limit):
                break
    except KeyboardInterrupt:
        why = "KeyboardInterrupt"
    code = 0
    if should_stop():
        why, code = ("STOP file" if out.stop.exists() else "SIGTERM"), STOPPED
        out.stop.unlink(missing_ok=True)
    elif limit is not None and n_run >= limit:
        why = f"limit {limit} reached"
    progress()
    out.log(f"letter_scan end: {why}; {n_run} books scanned, {n_skip} skipped, {n_letters:,} letters, "
            f"{n_hits} hits")
    return code


# ------------------------------------------------------------------------------- calibration
def _cal_load():
    try:
        return json.loads(CAL_PATH.read_text())
    except (OSError, ValueError):
        return {}


def _cal_save(key, val):
    d = _cal_load()
    d[key] = val
    d["_meta"] = {"version": VERSION, "updated": now_iso(), "numba_threads": os.environ.get("NUMBA_NUM_THREADS"),
                  "module": "beale/letter_scan.py"}
    CAL_PATH.write_text(json.dumps(d, indent=1))


def _sample_books(plan, min_letters=MIN_LETTERS):
    """plan: [(source key, file index, n books)] -> yields (src key, pg id, text): the first n
    distinct books (>= min_letters letters) of each chosen file."""
    seen = set()
    for key, fi, n in plan:
        src = Source(key)
        files = src.files()
        p = files[fi % len(files)]
        k = 0
        for bid, raw, text in src.iter_books(p):
            if bid is None or bid in seen:
                continue
            seen.add(bid)
            if len(letter_stream(text)) < min_letters:
                continue
            yield key, bid, text
            k += 1
            if k >= n:
                break


NOISE_PLAN = ([("manu", i, 36) for i in (1, 9, 17, 25, 33, 41, 49)]
              + [("pgen", i, 30) for i in (7, 31, 55, 70)] + [("sedthh", i, 20) for i in (5, 25)])
ZBINS = np.arange(-12.0, 16.0 + 1e-9, 0.01)


def cal_noise(n_alpha=60):
    """Real B3 / B1_part2 against ~400 real books (no key buried): per-book max z, and the pooled
    histogram of per-start z for a tail fit. alpha_scan on the first n_alpha books."""
    t0 = time.time()
    books = _sample_books(NOISE_PLAN)
    n_plan = sum(n for _, _, n in NOISE_PLAN)
    _, eng_ids = _load_titles()
    rows, hist = [], {k: np.zeros(len(ZBINS) - 1, np.int64) for k in TARGETS_L}
    for j, (key, bid, text) in enumerate(books):
        L = letter_stream(text)
        row = {"src": key, "id": bid, "n_letters": int(len(L)), "english": bid in eng_ids,
               "n_words": int(len(word_initials(strip_gutenberg(text))))}
        for name, c in TARGETS_L.items():
            if len(L) < int(c.max()):
                continue
            sc = slide_scores(L, c, P4)
            st = _stats(sc)
            z = (sc - st["mean"]) / (st["sd"] + 1e-12)
            hist[name] += np.histogram(np.clip(z, ZBINS[0], ZBINS[-1] - 1e-6), ZBINS)[0]
            # local baseline: the best start against the starts within +-20,000 letters of it
            b = st["start"] - 1
            w = sc[max(0, b - 20000): b + 20000]
            row[name] = {"z": st["z"], "start": st["start"], "n_starts": st["n_starts"], "mean": round(st["mean"], 4),
                         "sd": round(st["sd"], 5), "z_local": round((sc[b] - w.mean()) / (w.std() + 1e-12), 3),
                         "top3": st["top3"]}
            if st["z"] >= 6.5:
                dec = L[b + c - 1]
                row[name]["decoded"] = "".join(chr(97 + int(x)) for x in dec[:80])
                row[name]["triage"] = triage(dec, None)
        if j < n_alpha:
            al = score_letters(L, alpha=True)["alpha"]
            row["alpha"] = {k: ({"z": round(v["z"], 3), "start": v["start"], "n_starts": v["n_starts"],
                                 "excluded": v["excluded_starts"]} if v else None) for k, v in al.items()}
        rows.append(row)
        if j % 25 == 0:
            print(f"noise {j}/{n_plan} {time.time() - t0:.0f}s", flush=True)
    res = {"n_books": len(rows), "plan": NOISE_PLAN, "secs": round(time.time() - t0, 1),
           "zbins": [float(ZBINS[0]), float(ZBINS[-1]), 0.01],
           "hist": {k: v.tolist() for k, v in hist.items()}, "books": rows}
    _cal_save("noise", res)
    print(f"noise sample: {len(rows)} books, {time.time() - t0:.0f} s")
    return res


def _tail_fit(hist, n_total_starts, lo=3.0, min_count=20):
    """Fit the pooled per-start survival S(t) = P(z > t) on [lo, t where >= min_count starts remain]
    with (a) a Gaussian tail of free scale, log S = log Phi_c((t - m) / s), and (b) an exponential
    tail, log S = a + b t (heavier; conservative). -> fits, and the z at which S = 1 / n_total."""
    from math import erfc, sqrt, log
    edges = np.arange(ZBINS[0], ZBINS[-1] + 1e-9, 0.01)
    h = np.asarray(hist, float)
    surv = h[::-1].cumsum()[::-1]  # surv[i] = count with z >= edges[i]
    n = surv[0]
    ok = (edges[:-1] >= lo) & (surv >= min_count)
    t, ls = edges[:-1][ok], np.log(surv[ok] / n)
    res = {"n_starts_pooled": int(n), "fit_range": [float(t.min()), float(t.max())],
           "empirical": {f"{x:.1f}": float(surv[np.argmin(np.abs(edges[:-1] - x))] / n) for x in (3, 3.5, 4, 4.5, 5, 5.5, 6)},
           "gaussian_ref": {f"{x:.1f}": 0.5 * erfc(x / sqrt(2)) for x in (3, 3.5, 4, 4.5, 5, 5.5, 6)}}
    # (b) exponential tail on the upper half of the fitted range
    up = t >= (t.min() + t.max()) / 2
    b, a = np.polyfit(t[up], ls[up], 1)
    # (a) Gaussian tail with free location/scale: grid search
    best = None
    for m in np.arange(-0.5, 0.51, 0.01):
        for s in np.arange(0.8, 1.31, 0.005):
            pred = np.array([log(max(0.5 * erfc((x - m) / s / sqrt(2)), 1e-300)) for x in t[::10]])
            e = float(((pred - ls[::10]) ** 2).mean())
            if best is None or e < best[0]:
                best = (e, m, s)
    _, m, s = best
    target = log(1.0 / n_total_starts)
    zs = np.arange(4, 12, 0.001)
    g = np.array([log(max(0.5 * erfc((x - m) / s / sqrt(2)), 1e-300)) for x in zs])
    res["gauss_fit"] = {"m": round(float(m), 3), "s": round(float(s), 3),
                        "z_at_1_over_N": round(float(zs[np.argmin(np.abs(g - target))]), 3)}
    res["exp_fit"] = {"a": round(float(a), 4), "b": round(float(b), 4),
                      "z_at_1_over_N": round(float((target - a) / b), 3)}

    def expected_exceed(z):
        ge = 0.5 * erfc((z - m) / s / sqrt(2)) * n_total_starts
        ex = float(np.exp(a + b * z)) * n_total_starts
        return {"gauss": round(ge, 5), "exp": round(ex, 5)}
    res["expected_noise_exceedances_in_run"] = {f"{z:.1f}": expected_exceed(z) for z in (6.5, 7.0, 7.5, 8.0, 8.5)}
    return res


def corpus_size():
    """Books and letters the full run will cover: distinct ids per source (in scan order) x mean
    letters per book (mean words per book from the word scan's results, read-only, x the
    letters/word ratio of the noise sample)."""
    import pyarrow.parquet as pq
    claimed, books = set(), {}
    for key in SOURCE_ORDER:
        src = Source(key)
        ids = set()
        for p in src.files():
            for raw in pq.read_table(p, columns=[src.cols[0]]).column(0).to_pylist():
                b = src.pg_id(raw)
                if b is not None and b not in claimed:
                    ids.add(b)
        books[key] = len(ids)
        claimed |= ids
    nw, nb = 0, 0
    with open(WORD_SCAN_RESULTS, encoding="utf-8", errors="replace") as f:  # read-only
        for ln in f:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if r.get("status") == "ok" and "n_words" in r:
                nw += r["n_words"]
                nb += 1
    noise = _cal_load().get("noise", {}).get("books", [])
    lpw = sum(r["n_letters"] for r in noise) / max(1, sum(r["n_words"] for r in noise))
    total_books = sum(books.values())
    mean_words = nw / max(nb, 1)
    return {"books_by_source": books, "total_books": total_books, "word_scan_books_seen": nb,
            "mean_words_per_book": round(mean_words), "letters_per_word": round(lpw, 3),
            "est_total_letters": float(total_books * mean_words * lpw),
            "est_total_words": float(total_books * mean_words)}


# ---- burying a key
def encode_letters(key, plain, ref, rng):
    """Letter-count encoding of `plain` (int array) with key letters `key` (key[0] = letter 1):
    for each letter draw a target number from the reference cipher `ref` (so the numbers follow
    its distribution) and use the occurrence of that letter in key[:max(ref)] nearest to it.
    -> (numbers 1-based, number of letters absent from the span, given a random number)."""
    maxc = int(np.max(ref))
    span = key[:maxc]
    pos = [np.flatnonzero(span == k) + 1 for k in range(26)]
    out, miss = np.empty(len(plain), np.int64), 0
    for i, ch in enumerate(plain):
        p = pos[int(ch)]
        if len(p) == 0:
            out[i] = rng.integers(1, maxc + 1)
            miss += 1
            continue
        t = int(rng.choice(ref))
        j = np.searchsorted(p, t)
        cand = p[max(j - 1, 0): j + 1]
        out[i] = cand[np.argmin(np.abs(cand - t))]
    return out, miss


def miscount(c, rate_per_1000, rng, maxc):
    """The encoder's letter count slips: at each key letter, with probability rate/1000, his count
    gains or loses one letter (equally likely; an edition with an added or missing letter acts the
    same way). Every number after the slip is off by the accumulated drift."""
    steps = rng.random(maxc + 1) < rate_per_1000 / 1000.0
    steps[0] = False
    d = np.where(steps, rng.choice([-1, 1], maxc + 1), 0).cumsum()
    return np.maximum(c + d[c], 1), int(steps[1:].sum())


def replace_random(c, frac, rng, maxc):
    c = c.copy()
    k = rng.random(len(c)) < frac
    c[k] = rng.integers(1, maxc + 1, k.sum())
    return c


ENGLISH_MIN = -4.6  # contiguous quadgram mean of a passage accepted as English prose (B2's: -4.22)


def _quad_mean(a):
    return float(P4[((a[:-3] * 26 + a[1:-2]) * 26 + a[2:-1]) * 26 + a[3:]].mean())


BURY_HOSTS = [("manu", 3), ("manu", 12), ("manu", 21), ("manu", 30), ("pgen", 20), ("manu", 44)]


def cal_bury(n_starts_per_host=5, window=100_000, seed=1):
    """Bury letter-count keys at random starts of real host books (the key IS a passage of the
    host), scan a +-window around it with the synthetic cipher, and record z and whether the best
    start is the true one. Plaintexts: B2's (decoded with Beale's DoI) and English passages of
    other books, cut to the target's length. Error models: none, letter-count drift
    (miscount), random replacement of numbers."""
    t0 = time.time()
    rng = np.random.default_rng(seed)
    C = S.load_ciphers()
    b2 = np.array([ord(x) - 97 for x in S.decode(C["B2"], S.load_doi()[0]) if "a" <= x <= "z"])
    hosts = [letter_stream(t) for _, _, t in _sample_books([(k, i, 1) for k, i in BURY_HOSTS], 4 * window)]
    _, eng_ids = _load_titles()
    others = [letter_stream(t) for _, bid, t in _sample_books([("manu", 6, 4), ("manu", 38, 4)], 50_000)
              if bid in eng_ids]
    drift_rates = [0, 0.25, 0.5, 1, 2, 3, 5, 10]
    repl_fracs = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
    trials = []
    for name, ref in TARGETS_L.items():
        maxc, n = int(ref.max()), len(ref)
        for hi, H in enumerate(hosts):
            for _ in range(n_starts_per_host):
                s0 = int(rng.integers(window, len(H) - window - maxc))
                lo = s0 - window
                W = H[lo: s0 + window + maxc]
                for ptype in ("B2", "english"):
                    if ptype == "B2":
                        plain = b2[:n]
                    else:  # a running-prose passage of another English book (as English as B2's)
                        while True:
                            o = others[int(rng.integers(len(others)))]
                            a = int(rng.integers(10_000, len(o) - n))
                            plain = o[a: a + n]
                            if _quad_mean(plain) >= ENGLISH_MIN:
                                break
                    c0, miss = encode_letters(H[s0:], plain, ref, rng)
                    variants = [("drift", r) + miscount(c0, r, rng, maxc) for r in drift_rates]
                    variants += [("replace", f, replace_random(c0, f, rng, maxc), None) for f in repl_fracs]
                    for kind, level, c, n_slips in variants:
                        sc = slide_scores(W, c, P4)
                        st = _stats(sc)
                        true = s0 - lo
                        trials.append({"target": name, "host": hi, "plain": ptype, "kind": kind, "level": level,
                                       "slips_in_span": n_slips, "absent_letters": miss,
                                       "frac_correct": float(np.mean(H[s0 + c - 1] == plain)),
                                       "z_best": st["z"], "start_off": st["start"] - 1 - true,
                                       "z_true": round(float((sc[true] - st["mean"]) / (st["sd"] + 1e-12)), 3)})
        print(f"bury {name} done {time.time() - t0:.0f}s", flush=True)
    res = {"trials": trials, "secs": round(time.time() - t0, 1), "window": window, "drift_rates_per_1000": drift_rates,
           "replace_fracs": repl_fracs, "hosts": BURY_HOSTS}
    _cal_save("bury", res)
    return res


def cal_alpha(n_trials=6, window=100_000, seed=2):
    """--alpha detector: bury an alphabet walk (B1 part 1's decode under Beale's DoI, which runs
    through the alphabet, tiled to the target's length) as a letter-count cipher."""
    rng = np.random.default_rng(seed)
    C = S.load_ciphers()
    walk = np.array([ord(x) - 97 for x in S.decode(C["B1"][:206], S.load_doi()[0]) if "a" <= x <= "z"])
    hosts = [letter_stream(t) for _, _, t in _sample_books([(k, i, 1) for k, i in BURY_HOSTS[:3]], 4 * window)]
    out = []
    for name, ref in TARGETS_L.items():
        maxc, n = int(ref.max()), len(ref)
        plain = np.resize(walk, n)
        for k in range(n_trials):
            H = hosts[k % len(hosts)]
            s0 = int(rng.integers(window, len(H) - window - maxc))
            W = H[s0 - window: s0 + window + maxc]
            c, _ = encode_letters(H[s0:], plain, ref, rng)
            r = _alpha(W, c)
            q = _stats(slide_scores(W, c, P4))
            out.append({"target": name, "z_alpha": round(r["z"], 3) if r else None,
                        "alpha_start_ok": bool(r and r["start"] - 1 == window), "z_quad": q["z"],
                        "quad_start_ok": q["start"] - 1 == window})
    res = {"trials": out}
    _cal_save("alpha_bury", res)
    print(json.dumps(out))
    return res


def cal_speed(n_books=30):
    """Throughput at the current NUMBA_NUM_THREADS (the word scan may be using the other cores):
    per-book letter pipeline (stream + B3 + B1_part2), with --alpha, and the word scan's own
    per-book scoring (gutenberg_scan.score_body) on the same books for scaling to full threads."""
    from beale.gutenberg_scan import score_body
    src = Source("manu")
    p = src.files()[15]
    t0 = time.time()
    books = []
    for bid, raw, text in src.iter_books(p):
        books.append((bid, text))
        if len(books) >= n_books:
            break
    t_read = time.time() - t0
    slide_scores(np.zeros(5000, np.int64), TARGETS_L["B3"], P4)  # warm-up / JIT load
    tl = tq = ta = tw = 0.0
    nl = nw = 0
    for bid, text in books:
        a = time.time()
        L = letter_stream(text)
        b = time.time()
        score_letters(L)
        c = time.time()
        score_letters(L, alpha=True)["alpha"]
        d = time.time()
        fields, _ = score_body(bid, "", strip_gutenberg(text))
        e = time.time()
        tl, tq, ta, tw = tl + b - a, tq + c - b, ta + (d - c) - (c - b), tw + e - d
        nl += len(L)
        nw += fields.get("n_words", 0)
    prog = {}
    try:
        prog = json.loads((ROOT / "data/derived/gutenberg_scan/progress.json").read_text())
    except (OSError, ValueError):
        pass
    res = {"numba_threads": os.environ.get("NUMBA_NUM_THREADS"), "n_books": len(books), "letters": nl, "words": nw,
           "read_secs": round(t_read, 2), "stream_secs": round(tl, 2), "quad_secs": round(tq, 2),
           "alpha_extra_secs": round(ta, 2), "word_scan_secs": round(tw, 2),
           "letters_per_sec_quad": round(nl / (tl + tq + t_read)),
           "letters_per_sec_quad_alpha": round(nl / (tl + tq + ta + t_read)),
           "word_scan_words_per_sec_here": round(nw / (tw + t_read)),
           "word_scan_words_per_sec_full_run": prog.get("words_per_sec"),
           "letters_per_word": round(nl / max(nw, 1), 3)}
    _cal_save("speed", res)
    print(json.dumps(res, indent=1))
    return res


def _rate(rows, zt, near=20):
    if not rows:
        return None
    return round(float(np.mean([(r["z_best"] >= zt) and abs(r["start_off"]) <= near for r in rows])), 3)


def cal_summary():
    d = _cal_load()
    summ = {}
    cs = corpus_size()
    summ["corpus"] = cs
    N = cs["est_total_letters"]
    noise = d["noise"]
    summ["noise"] = {}
    for name in TARGETS_L:
        zs = np.array([r[name]["z"] for r in noise["books"] if name in r])
        zl = np.array([r[name]["z_local"] for r in noise["books"] if name in r])
        ns = np.array([r[name]["n_starts"] for r in noise["books"] if name in r])
        top = sorted((r for r in noise["books"] if name in r), key=lambda r: -r[name]["z"])[:8]
        fit = _tail_fit(noise["hist"][name], N)
        summ["noise"][name] = {
            "n_books": int(len(zs)), "per_book_max_z": {"median": round(float(np.median(zs)), 3),
                                                       "p90": round(float(np.quantile(zs, 0.9)), 3),
                                                       "p99": round(float(np.quantile(zs, 0.99)), 3),
                                                       "max": round(float(zs.max()), 3)},
            "per_book_max_z_local_median": round(float(np.median(zl)), 3),
            "median_starts_per_book": int(np.median(ns)), "sqrt_2lnN_at_median": round(float(np.sqrt(2 * np.log(np.median(ns)))), 3),
            "top_books": [{"src": r["src"], "id": r["id"], "english": r["english"], "z": r[name]["z"],
                           "z_local": r[name]["z_local"], "decoded": r[name].get("decoded"),
                           "triage": r[name].get("triage")} for r in top],
            "tail": fit, "projected_noise_max_whole_run": max(fit["gauss_fit"]["z_at_1_over_N"], fit["exp_fit"]["z_at_1_over_N"])}
    al = [r["alpha"] for r in noise["books"] if "alpha" in r]
    summ["noise_alpha"] = {k: {"n_books": len([a for a in al if a.get(k)]),
                               "median": round(float(np.median([a[k]["z"] for a in al if a.get(k)])), 3),
                               "max": round(float(np.max([a[k]["z"] for a in al if a.get(k)])), 3)} for k in TARGETS_L}
    summ["z_hit"] = Z_HIT
    tr = d.get("bury", {}).get("trials", [])
    bury = {}
    for name in TARGETS_L:
        for kind in ("drift", "replace"):
            for lev in sorted({r["level"] for r in tr if r["kind"] == kind}):
                rows = [r for r in tr if r["target"] == name and r["kind"] == kind and r["level"] == lev]
                bury[f"{name}|{kind}|{lev}"] = {
                    "n": len(rows), "median_z_best": round(float(np.median([r["z_best"] for r in rows])), 2),
                    "median_z_true": round(float(np.median([r["z_true"] for r in rows])), 2),
                    "min_z_true": round(float(np.min([r["z_true"] for r in rows])), 2),
                    "exact_start": round(float(np.mean([r["start_off"] == 0 for r in rows])), 3),
                    "detected_at_z_hit": _rate(rows, Z_HIT),
                    "median_frac_correct": round(float(np.median([r["frac_correct"] for r in rows])), 3),
                    "mean_slips_in_span": (round(float(np.mean([r["slips_in_span"] for r in rows])), 2)
                                           if kind == "drift" else None),
                    "by_plain": {p: round(float(np.median([r["z_true"] for r in rows if r["plain"] == p])), 2)
                                 for p in ("B2", "english")}}
    summ["bury"] = bury
    sp = d.get("speed")
    if sp:
        f_word = (sp["word_scan_words_per_sec_full_run"] or 0) / max(sp["word_scan_words_per_sec_here"], 1)
        n_thr = os.cpu_count() or 10
        thr = float(sp["numba_threads"] or 2)
        rt = {"measured_threads": sp["numba_threads"], "letters_per_sec_measured": sp["letters_per_sec_quad"],
              "letters_per_sec_measured_with_alpha": sp["letters_per_sec_quad_alpha"],
              "scale_factor_from_word_scan": round(f_word, 2), "scale_factor_ideal": round(n_thr / thr, 2)}
        for lab, f in (("conservative", f_word), ("ideal", n_thr / thr)):
            lps = sp["letters_per_sec_quad"] * f
            lpa = sp["letters_per_sec_quad_alpha"] * f
            rt[lab] = {"letters_per_sec": round(lps), "hours_quad": round(N / lps / 3600, 1),
                       "hours_with_alpha": round(N / lpa / 3600, 1)}
        summ["runtime"] = rt
    _cal_save("summary", summ)
    print(json.dumps({k: v for k, v in summ.items() if k != "bury"}, indent=1))
    for k, v in bury.items():
        print(k, v)
    return summ


def calibrate(part):
    if part in ("noise", "all"):
        cal_noise()
    if part in ("bury", "all"):
        cal_bury()
    if part in ("alpha", "all"):
        cal_alpha()
    if part in ("speed", "all"):
        cal_speed()
    if part in ("summary", "all"):
        cal_summary()
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["calibrate", "run"])
    ap.add_argument("--part", default="all", choices=["noise", "bury", "alpha", "speed", "summary", "all"])
    ap.add_argument("--source", default="all", choices=["all", *SOURCE_ORDER],
                    help="run: one source, or all three in order manu -> pgen -> sedthh")
    ap.add_argument("--wait-for-word-scan", action="store_true",
                    help="run: block until the word scan's lock is free and its run.log idle --quiet-secs")
    ap.add_argument("--quiet-secs", type=float, default=600.0)
    ap.add_argument("--alpha", action="store_true", help="run: also the alphabet-walk detector (~4x slower)")
    ap.add_argument("--limit", type=int, default=None, help="run: stop after N books (testing)")
    ap.add_argument("--out", type=Path, default=OUT_DIR, help="run: output directory (testing)")
    ap.add_argument("--word-lock", type=Path, default=WORD_SCAN_LOCK, help="run: word-scan lock file (testing)")
    ap.add_argument("--word-log", type=Path, default=WORD_SCAN_LOG, help="run: word-scan run.log (testing)")
    a = ap.parse_args(argv)
    if a.mode == "calibrate":
        return calibrate(a.part)
    sources = SOURCE_ORDER if a.source == "all" else (a.source,)
    return run(sources, a.out, a.wait_for_word_scan, a.quiet_secs, a.alpha, a.limit, a.word_lock, a.word_log)


if __name__ == "__main__":
    sys.exit(main())
