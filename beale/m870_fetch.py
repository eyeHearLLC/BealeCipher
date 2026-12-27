"""M8.70 phase 2 fetch (approved 2026-12-08, all 26 rows of
data/raw/pairs_phase3.planned_manifest.tsv). The Page: wikitext of each scan, by the MediaWiki API on en.wikisource.org:
generator=allpages over the Index page's Page: prefix with prop=revisions&rvprop=content, 50 pages per request (the API's
limit for content), so no separate title-list request is needed. At least GAP seconds between requests, curl with a
generic User-Agent and TLS verification on (no -k), no personal details. Resumable: every batch is saved as its own file
and carries the continuation token for the next one; a saved batch is never fetched again. Stops cleanly if
data/derived/pairs_phase3/STOP exists (checked before every request).

  .venv/bin/python -I beale/m870_fetch.py fetch [R01 R02 ...]      the real fetch (network); no ids = all 26
  .venv/bin/python -I beale/m870_fetch.py fetch --dry-run [--index "<Index title>"] [R01 ...]   no network: prints the plan
  .venv/bin/python -I beale/m870_fetch.py status                   what is saved so far (no network)

Output: data/raw/pairs_phase3/<id>/<scan slug>/bNNN.json (the raw API response of batch NNN, 50 pages), a done marker
data/raw/pairs_phase3/<id>/<scan slug>/DONE.json, and one row per request in data/raw/pairs_phase3.fetched.tsv
(date_utc, id, url, local_path, bytes, expected_bytes, sha256, note). expected_bytes is the scan's total of the API page
lengths (the manifest figure, the same for every batch row of that scan); the received bytes run about 1.4 times larger.
"""
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import edition_drift as ed  # noqa: E402
from beale.m870_pairs_phase3 import PAIRS  # noqa: E402

WS_API = "https://en.wikisource.org/w/api.php"
UA = "beale-research-bot/1.0 (polite bulk fetch of approved Wikisource pages; resumable)"
GAP = 6.0
RAWDIR = ROOT / "data/raw/pairs_phase3"
LOGF = ROOT / "data/raw/pairs_phase3.fetched.tsv"
STOP = ROOT / "data/derived/pairs_phase3/STOP"
PAGES = ROOT / "data/derived/pairs_phase3/ws_pages.json"
_last = [0.0]


def slug(index_title):
    return re.sub(r"[^A-Za-z0-9]+", "_", index_title).strip("_")[:70]


def params_for(index_title, cont):
    name = index_title
    p = {"action": "query", "generator": "allpages", "gapprefix": name + "/", "gapnamespace": 104, "gaplimit": 50,
         "prop": "revisions", "rvprop": "content", "rvslots": "main", "format": "json", "formatversion": 2}
    p.update(cont or {})
    return p


def url_of(p):
    return f"{WS_API}?{urllib.parse.urlencode(p)}"


def log_row(row):
    new = not LOGF.exists()
    with open(LOGF, "a") as f:
        if new:
            f.write("date_utc\tid\turl\tlocal_path\tbytes\texpected_bytes\tsha256\tnote\n")
        f.write("\t".join(str(x) for x in row) + "\n")


def say(msg):
    print(f"{ed.now()} {msg}", flush=True)


def get(url, tries=6):
    """curl, TLS verification on. Returns (bytes, sha256) or (None, None). 6 s minimum between requests, back-off on failure."""
    for k in range(tries):
        wait = GAP - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        r = subprocess.run(["curl", "-sS", "--compressed", "--max-time", "120", "-A", UA, url], capture_output=True)
        data = r.stdout
        if r.returncode == 0 and data[:1] == b"{" and data.rstrip()[-1:] == b"}":
            try:
                j = json.loads(data)
                if "error" not in j:
                    return data, hashlib.sha256(data).hexdigest()
            except ValueError:
                pass
        say(f"retry {k + 1} rc={r.returncode} {len(data)} bytes {r.stderr[:80]!r}")
        if STOP.exists():
            return None, None
        time.sleep(15 * (k + 1))
    return None, None


def plan(want_ids, only_index=None):
    exp = json.loads(PAGES.read_text())
    out = []
    for pid, work, yr, cls, idx, gids, note in PAIRS:
        if want_ids and pid not in want_ids:
            continue
        for t in idx:
            if only_index and t != only_index:
                continue
            m = exp["Index:" + t]
            out.append({"id": pid, "index": t, "pages": m["n"], "bytes": m["bytes"], "batches": -(-m["n"] // 50)})
    return out


def cmd_fetch(args):
    dry = "--dry-run" in args
    only = None
    if "--index" in args:
        only = args[args.index("--index") + 1]
    ids = [a for a in args if re.fullmatch(r"R\d\d", a)]
    items = plan(ids, only)
    if not items:
        sys.exit("nothing matches")
    if dry:
        # No network. Prints each request that would be made, using the first batch exactly and the later ones as a
        # continuation of the form the API returns, and writes nothing.
        tot = 0
        for it in items:
            d = RAWDIR / it["id"] / slug(it["index"])
            have = sorted(d.glob("b[0-9][0-9][0-9].json")) if d.exists() else []
            say(f"DRY RUN {it['id']} Index:{it['index']}: {it['pages']} pages, {it['bytes']} API bytes, {it['batches']} requests, "
                f"{len(have)} batch files already saved -> {d.relative_to(ROOT)}/")
            say("  request 1 URL: " + url_of(params_for(it["index"], None)))
            say("  later requests add the 'continue' object of the previous response (gapcontinue, continue)")
            say(f"  at {GAP:.0f} s apart: about {it['batches'] * GAP / 60:.1f} minutes; log rows go to {LOGF.relative_to(ROOT)}; "
                f"STOP file: {STOP.relative_to(ROOT)} (present now: {STOP.exists()})")
            tot += it["batches"]
        say(f"DRY RUN total: {len(items)} scans, {tot} requests, no network used, nothing written")
        return
    for it in items:
        d = RAWDIR / it["id"] / slug(it["index"])
        d.mkdir(parents=True, exist_ok=True)
        if (d / "DONE.json").exists():
            continue
        cont, b, n_new, n_pages = None, 0, 0, 0
        while True:
            bf = d / f"b{b:03d}.json"
            if bf.exists():  # resume: read the saved batch, take its continuation
                j = json.loads(bf.read_bytes())
            else:
                if STOP.exists():
                    say("STOP file found: stopping cleanly (rerun the same command to resume)")
                    return
                p = params_for(it["index"], cont)
                url = url_of(p)
                data, sha = get(url)
                if data is None:
                    say(f"FAILED {it['id']} batch {b}: stopping; rerun to resume")
                    return
                bf.write_bytes(data)
                j = json.loads(data)
                n_new += 1
                log_row([ed.now(), it["id"], url, str(bf.relative_to(ROOT)), len(data), it["bytes"], sha,
                         f"batch {b}, {len(j.get('query', {}).get('pages', []))} pages; expected_bytes is the scan's API length total"])
            n_pages += len(j.get("query", {}).get("pages", []))
            if "continue" in j:
                cont = j["continue"]
                b += 1
            else:
                break
        (d / "DONE.json").write_text(json.dumps({"id": it["id"], "index": it["index"], "batches": b + 1, "pages_received": n_pages,
                                                 "pages_expected": it["pages"], "api_bytes_expected": it["bytes"]}, indent=1))
        say(f"{it['id']} Index:{it['index']} done: {n_pages} pages of {it['pages']} expected, {n_new} new batches")
    say("fetch done")


def cmd_status(args):
    items = plan([], None)
    done = part = 0
    for it in items:
        d = RAWDIR / it["id"] / slug(it["index"])
        nb = len(list(d.glob("b[0-9][0-9][0-9].json"))) if d.exists() else 0
        if (d / "DONE.json").exists():
            done += 1
        elif nb:
            part += 1
        say(f"{it['id']} {it['index'][:60]}: {nb}/{it['batches']} batches" + (" DONE" if (d / 'DONE.json').exists() else ""))
    say(f"{done} scans done, {part} partly, {len(items) - done - part} not started")


if __name__ == "__main__":
    {"fetch": cmd_fetch, "status": cmd_status}[sys.argv[1]](sys.argv[2:])
