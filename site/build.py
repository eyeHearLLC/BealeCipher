"""Build the public website from the built page: data/derived/site/assets/ and site/src/videos.json.

    .venv/bin/python reports/artifact/build.py && .venv/bin/python site/build.py

The page itself is reports/artifact/beale_ciphers.html, unchanged except for its head: the website has its own title,
description, link preview and typefaces (served from here, so a visitor's browser contacts no other company).
Each video is cut into pieces that site/src/worker.js joins again; see README.md.
"""
import base64
import hashlib
import html
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ART = ROOT / "reports/artifact"
FONTS = HERE / "fonts"
OUT = ROOT / "data/derived/site/assets"
FILMS = HERE / "video"  # made by reports/video/web_copy_films.sh, or fetched by get_videos.py
PIECE = 2 * 1024 * 1024
MAX_FILE = 25 * 1024 * 1024  # Cloudflare's limit for one static file

DOMAIN = "bealecipher.com"  # also in check.py
SITE = f"https://{DOMAIN}"
TITLE = "The Beale Ciphers"
DESC = ("The Beale ciphers are three pages of numbers from an 1885 Virginia treasure pamphlet. Only one has been read. "
        "I tested the other two against tens of thousands of books. Here is what I found, in two films and one long read.")

FACES = [("Special Elite", 400, "normal", "SpecialElite-Regular"),
         ("Courier Prime", 400, "normal", "CourierPrime-Regular"), ("Courier Prime", 700, "normal", "CourierPrime-Bold"),
         ("Courier Prime", 400, "italic", "CourierPrime-Italic"),
         ("Libre Caslon Text", 400, "normal", "LibreCaslonText-Regular"), ("Libre Caslon Text", 700, "normal", "LibreCaslonText-Bold"),
         ("Libre Caslon Text", 400, "italic", "LibreCaslonText-Italic")]

sha = lambda b: hashlib.sha256(b).hexdigest()


def once(text, old, new):
    assert text.count(old) == 1, f"expected exactly one {old[:60]!r}, found {text.count(old)}"
    return text.replace(old, new)


shutil.rmtree(OUT, ignore_errors=True)
for d in ("fonts", "video", "pieces", "ad"):
    (OUT / d).mkdir(parents=True)

# ---- videos ------------------------------------------------------------------------------------------------------------
videos = {}
for spec in json.loads((ART / "videos.json").read_text()):
    shutil.copy(ART / spec["poster"], OUT / spec["poster"])
    for src in (part[k] for part in spec["parts"] for k in ("av1", "src")):
        data = (FILMS / Path(src).name).read_bytes()
        digest = sha(data)
        folder = OUT / "pieces" / digest[:16]
        folder.mkdir()
        n = 0
        for n, at in enumerate(range(0, len(data), PIECE), 1):
            (folder / f"{n - 1:03d}.bin").write_bytes(data[at:at + PIECE])
        assert n <= 1000, f"{src}: {n} pieces, and a Worker on the paid plan may read at most 10,000 per request; raise PIECE"
        videos["/" + src] = {"size": len(data), "sha256": digest}
(HERE / "src/videos.json").write_text(json.dumps({"pieceSize": PIECE, "videos": videos}, indent=1) + "\n")

# ---- the page ----------------------------------------------------------------------------------------------------------
page = (ART / "beale_ciphers.html").read_text()
start = page.index("<style>")
for tag in re.findall(r"<[^>]+>", page[:start]):  # everything above the page's own <style> is replaced by the head below
    assert re.match(r"</?title|<meta name=\"claude:|<link rel=\"(artifact-thumbnail|preconnect|stylesheet)\"", tag), f"unexpected head tag: {tag}"
page = page[start:]
for f in sorted((ART / "ad").glob("*.mp3")):  # the spoken picture descriptions
    shutil.copy(f, OUT / "ad" / f.name)
    page = once(page, f'"ad/{f.name}"', f'"ad/{f.name}?v={sha(f.read_bytes())[:12]}"')
for name, v in videos.items():
    page = once(page, f'"{name[1:]}"', f'"{name[1:]}?v={v["sha256"][:12]}"')

shell = re.search(r"SHELL = \((.*?)\)\nfull", (ART / "build.py").read_text(), re.S).group(1)
shell_css = re.search(r"<style>(.*?)</style>", "".join(re.findall(r"^\s*[\"'](.*)[\"']$", shell, re.M)), re.S).group(1)

faces = []
for family, weight, style, name in FACES:
    data = (FONTS / f"{name}.woff2").read_bytes()
    file = f"fonts/{name}.{sha(data)[:8]}.woff2"
    (OUT / file).write_bytes(data)
    faces.append((file, f'@font-face{{font-family:"{family}";font-weight:{weight};font-style:{style};font-display:swap;src:url("/{file}") format("woff2")}}'))
preload = "".join(f'<link rel="preload" href="/{f}" as="font" type="font/woff2" crossorigin>\n' for f, _ in (faces[0], faces[4]))

shutil.copy(ART / "thumb.jpg", OUT / "thumb.jpg")
card = f"{SITE}/thumb.jpg?v={sha((ART / 'thumb.jpg').read_bytes())[:12]}"
desc = html.escape(DESC, quote=True)
head = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{TITLE}</title>
<meta name="description" content="{desc}">
<meta name="author" content="Nathan Crank">
<link rel="canonical" href="{SITE}/">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{TITLE}">
<meta property="og:title" content="{TITLE}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{SITE}/">
<meta property="og:image" content="{card}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{preload}<style>
{chr(10).join(css for _, css in faces)}
{shell_css}
</style>
</head>
<body>
"""
page = head + page.rstrip() + "\n</body>\n</html>\n"
scripts = re.findall(r"<script>(.*?)</script>", page, re.S)
assert len(scripts) == 1 and page.count("<script") == 1, "the security policy expects exactly one inline script"
assert not re.search(r"<[a-z][^<>]*\son[a-z]+\s*=\s*[\"']", page), "inline event handlers are blocked by the security policy"
assert "fonts.googleapis.com" not in page and "claude:" not in page
script_hash = base64.b64encode(hashlib.sha256(scripts[0].encode()).digest()).decode()
(OUT / "index.html").write_text(page)

SMALL = ":root{color-scheme:light dark}body{margin:0}main{min-height:100vh;box-sizing:border-box;display:grid;place-content:center;gap:1rem;padding:2rem;text-align:center}body{font:18px/1.6 \"Courier Prime\",\"Courier New\",monospace;background:#e8d49e;color:#1f1d18}a{color:#a8231b}@media(prefers-color-scheme:dark){body{background:#2a2619;color:#ece4cf}a{color:#ee6a5c}}h1,p{margin:0}"
(OUT / "404.html").write_text(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>Not found · {TITLE}</title>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<style>{SMALL}</style>
</head>
<body>
<main>
<h1>No key found here</h1>
<p>There is no page at this address.</p>
<p><a href="/">Go to The Beale Ciphers</a></p>
</main>
</body>
</html>
""")
# 71 is the first number of Cipher 1
(OUT / "favicon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="10" fill="#e8d49e"/>'
    '<text x="32" y="45" text-anchor="middle" font-family="Courier New,Courier,monospace" font-weight="700" font-size="40" fill="#a8231b">71</text></svg>\n')
(OUT / "robots.txt").write_text(f"User-agent: *\nDisallow: /pieces/\n\nSitemap: {SITE}/sitemap.xml\n")
(OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{SITE}/</loc></url></urlset>\n')

# ---- security and cache headers for the static files (worker.js sets its own for the videos) --------------------------
CSP = "; ".join(["default-src 'none'", f"script-src 'sha256-{script_hash}'", "style-src 'unsafe-inline'", "font-src 'self'",
                 "img-src 'self' data:", "media-src 'self' blob:", "connect-src 'self'", "base-uri 'none'", "form-action 'none'", "frame-ancestors 'none'",
                 "upgrade-insecure-requests"])
(OUT / "_headers").write_text(f"""/*
  Content-Security-Policy: {CSP}
  Strict-Transport-Security: max-age=31536000; includeSubDomains
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()
  Cross-Origin-Opener-Policy: same-origin
  Cross-Origin-Resource-Policy: same-origin

/thumb.jpg
  ! Cross-Origin-Resource-Policy
  Cross-Origin-Resource-Policy: cross-origin

/fonts/*
  Cache-Control: public, max-age=31536000, immutable

/ad/*
  Cache-Control: public, max-age=31536000, immutable

/pieces/*
  Cache-Control: public, max-age=31536000, immutable
  X-Robots-Tag: noindex
""")

files = [p for p in OUT.rglob("*") if p.is_file()]
big = [p for p in files if p.stat().st_size > MAX_FILE]
assert not big, f"over 25 MiB: {big}"
print(f"built {SITE}: {len(files)} files, {sum(p.stat().st_size for p in files):,} bytes, {len(videos)} videos in "
      f"{len(list((OUT / 'pieces').rglob('*.bin')))} pieces")
