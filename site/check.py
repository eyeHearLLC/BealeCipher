"""Check a running copy of the website: files, headers, byte ranges, caching, errors, and the forwarding domain.

    .venv/bin/python -I site/check.py                              the live site
    .venv/bin/python -I site/check.py http://127.0.0.1:8787        a local copy (wrangler dev)
    .venv/bin/python -I site/check.py --forward <other domain>     also check that the other domain forwards here
    .venv/bin/python -I site/check.py --wait                       just after a deploy: give each new file up to 90 s to appear, and the videos up to 2 minutes
"""
import argparse
import hashlib
import http.client
import json
import random
import re
import ssl
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "data/derived/site/assets"
DOMAIN = "bealecipher.com"  # also in build.py

ap = argparse.ArgumentParser()
ap.add_argument("base", nargs="?", default=f"https://{DOMAIN}")
ap.add_argument("--forward", help="the domain that should forward to the site")
ap.add_argument("--wait", action="store_true", help="wait for the new page and the new videos to appear")
args = ap.parse_args()
LIVE = args.base.startswith("https://")
fails = 0


def ask(url, method="GET", **headers):
    """One request, redirects not followed. Returns status, headers, body; status 0 and an "error" header if there was no answer."""
    u = urlsplit(url)
    if u.scheme == "https":
        c = http.client.HTTPSConnection(u.netloc, timeout=60, context=ssl.create_default_context())
    else:
        c = http.client.HTTPConnection(u.netloc, timeout=60)
    try:
        c.request(method, (u.path or "/") + (f"?{u.query}" if u.query else ""), headers={"user-agent": "site-check/1", **{k.replace("_", "-"): v for k, v in headers.items()}})
        r = c.getresponse()
        body = r.read()
    except (OSError, http.client.HTTPException) as e:  # no such name, refused, timed out, bad certificate
        return 0, {"error": f"{type(e).__name__}: {e}"}, b""
    finally:
        c.close()
    if LIVE:
        time.sleep(0.4)  # the site allows 100 video requests in 10 s; three run side by side
    return r.status, {k.lower(): v for k, v in r.getheaders()}, body


def digest(url):
    """Read a whole file without keeping it: status, headers, size, checksum."""
    u, h, n = urlsplit(url), hashlib.sha256(), 0
    c = http.client.HTTPSConnection(u.netloc, timeout=60, context=ssl.create_default_context()) if u.scheme == "https" else http.client.HTTPConnection(u.netloc, timeout=60)
    try:
        c.request("GET", f"{u.path}?{u.query}", headers={"user-agent": "site-check/1"})
        r = c.getresponse()
        while part := r.read(1 << 20):
            h.update(part)
            n += len(part)
        return r.status, {k.lower(): v for k, v in r.getheaders()}, n, h.hexdigest()
    except (OSError, http.client.HTTPException) as e:
        return 0, {"error": f"{type(e).__name__}: {e}"}, n, ""
    finally:
        c.close()


def ask_for(url, body):
    """ask(), but just after an upload an old copy may still come for a while: with --wait, ask again for up to 90 s until it is the new one."""
    got, end = ask(url), time.time() + 90 * args.wait
    while got[2] != body and time.time() < end:
        time.sleep(5)
        got = ask(url)
    return got


def check(name, ok, note=""):
    global fails
    fails += not ok
    print(("ok    " if ok else "FAIL  ") + name + (f"  ({note})" if note and not ok else ""))


s, h, b = ask_for(args.base + "/", (ASSETS / "index.html").read_bytes())
check("page: 200 and the built bytes", s == 200 and b == (ASSETS / "index.html").read_bytes(), f"{s}, {len(b)} bytes")
want = dict(re.findall(r"^  ([A-Z][\w-]+): (.*)$", (ASSETS / "_headers").read_text().split("\n\n")[0], re.M))
for k, v in want.items():
    check(f"page header {k}", h.get(k.lower()) == v, h.get(k.lower(), "missing"))
for path in ("thumb.jpg", "favicon.svg", "robots.txt", "sitemap.xml", *(f"video/{p.name}" for p in (ASSETS / "video").iterdir()), *(f"fonts/{p.name}" for p in (ASSETS / "fonts").iterdir())):
    s, h, b = ask_for(f"{args.base}/{path}", (ASSETS / path).read_bytes())
    check(path, s == 200 and b == (ASSETS / path).read_bytes(), str(s))
sitemap = re.findall(rf"<loc>https://{DOMAIN}(/[^<]*)</loc>", (ASSETS / "sitemap.xml").read_text())
for path in sitemap[1:]:
    want_page = (ASSETS / path.strip("/") / "index.html").read_bytes()
    s, h, b = ask_for(args.base + path, want_page)
    check(f"{path}: the built page, with its finished text", s == 200 and b == want_page and b"<!--FINISHED-->" not in b, f"{s}, {len(b)} bytes")
s, h, b = ask(args.base + "/no/such/page")
check("unknown address: 404 page", s == 404 and b"No key found here" in b, str(s))
for f in sorted((ASSETS / "ad").glob("*.mp3")):
    s, h, b = ask_for(f"{args.base}/ad/{f.name}?v={hashlib.sha256(f.read_bytes()).hexdigest()[:12]}", f.read_bytes())
    check(f"/ad/{f.name}: whole file, long cache", s == 200 and b == f.read_bytes() and "immutable" in h.get("cache-control", ""), str(s))
s, h, b = ask(args.base + "/_headers")
check("_headers is not served", s == 404, str(s))

manifest = json.loads((HERE / "src/videos.json").read_text())


def check_video(i, path, v):
    """Every check on one video, as (name, ok, note); the videos run side by side."""
    out, rnd = [], random.Random(71 + i)
    add = lambda name, ok, note="": out.append((name, ok, note))
    url, n = args.base + path, v["size"]
    s, h, size, got = digest(f"{url}?v={v['sha256'][:12]}")
    add(f"{path}: whole file, right checksum", s == 200 and got == v["sha256"], f"{s}, {size} of {n} {h.get('error', '')}")
    add(f"{path}: type, ranges, long cache", h.get("content-type") == "video/mp4" and h.get("accept-ranges") == "bytes" and "immutable" in h.get("cache-control", ""), str(h))
    P = manifest["pieceSize"]
    cut = lambda lo, hi: b"".join((ASSETS / "pieces" / v["sha256"][:16] / f"{k:03d}.bin").read_bytes() for k in range(lo // P, (hi - 1) // P + 1))[lo % P:lo % P + hi - lo]
    a = rnd.randrange(n - 3 * P)
    spans = [("bytes=0-1", 0, 2), (f"bytes={n - 1}-", n - 1, n), ("bytes=-500", n - 500, n), (f"bytes={P - 1}-{P}", P - 1, P + 1),
             (f"bytes={P}-{2 * P - 1}", P, 2 * P), (f"bytes={a}-{a + 2 * P + 5}", a, a + 2 * P + 6), (f"bytes={n - 100}-{n + 100}", n - 100, n)]
    bad = []
    for spec, lo, hi in spans:
        s, h, b = ask(url, range=spec)
        if not (s == 206 and b == cut(lo, hi) and h.get("content-range") == f"bytes {lo}-{hi - 1}/{n}"):
            bad.append(f"{spec}: {s} {h.get('content-range')} {len(b)}")
    add(f"{path}: {len(spans)} byte ranges", not bad, "; ".join(bad))
    if i == 0:
        s, h, b = ask(url, "HEAD")
        tag = h.get("etag", "")
        add("HEAD: size, no body", s == 200 and h.get("content-length") == str(n) and not b, f"{s} {h.get('content-length')}")
        add("unchanged video: 304", bool(tag) and ask(url, if_none_match=tag)[0] == 304)
        add("range after a change: whole file", ask(url, range="bytes=0-1", if_range='"old"')[0] == 200)
        s, h, b = ask(url, range=f"bytes={n}-")
        add("range past the end: 416", s == 416 and h.get("content-range") == f"bytes */{n}", str(s))
        add("POST: 405", ask(url, "POST", content_length="0")[0] == 405)
        add("video headers", h.get("x-content-type-options") == "nosniff" and h.get("cross-origin-resource-policy") == "same-origin" and "max-age=31536000" in h.get("strict-transport-security", ""))
    return out


def videos_settled(limit=120, rounds=3):
    """Just after an upload some of Cloudflare's servers still run the version before. Wait until every video gives its new
    size, several rounds in a row. Running out of time is no failure here: the checks below decide."""
    end, good = time.time() + limit, 0
    while good < rounds and time.time() < end:
        old = [p for p, v in manifest["videos"].items() if not ask(args.base + p, range="bytes=0-1")[1].get("content-range", "").endswith(f"/{v['size']}")]
        good = 0 if old else good + 1
        if old:
            time.sleep(5)
    return good >= rounds


if args.wait and not videos_settled():
    print("note: after 2 minutes some videos still came from the version before")

with ThreadPoolExecutor(3) as pool:  # three at a time: quick, and light on the server and this computer
    for results in pool.map(lambda t: check_video(t[0], *t[1]), enumerate(manifest["videos"].items())):
        for r in results:
            check(*r)

if LIVE:
    here = f"https://{DOMAIN}"
    froms = [f"http://{DOMAIN}", f"http://www.{DOMAIN}", f"https://www.{DOMAIN}"]
    if args.forward:
        froms += [f"{p}://{w}{args.forward}" for p in ("http", "https") for w in ("", "www.")]
    for f in froms:
        url, hops, h = f + "/x?y=1", 0, {}
        while hops < 4 and not url.startswith(here + "/"):
            s, h, _ = ask(url)
            if s not in (301, 308) or "location" not in h:
                break
            url, hops = h["location"], hops + 1
        check(f"{f} forwards here, path kept", url == here + "/x?y=1", f"ended at {url} after {hops} {h.get('error', '')}".strip())

print("all checks passed" if not fails else f"{fails} check(s) failed")
raise SystemExit(bool(fails))
