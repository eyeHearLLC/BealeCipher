"""Build the published Beale page: insert pages.json (titles and descriptions), beale_data.json and test_details.json into beale_template.html.

    .venv/bin/python reports/artifact/build.py   -> reports/artifact/beale_ciphers.html (+ copy at reports/beale_ciphers_page.html)
                                                 -> data/derived/page_preview/index.html, the complete document: preview it, publish it

test_details.json holds what a section VII card shows when it is opened: one object per card (matched to the
template's TESTS array by title `t`) with `how`, `steps`, `blocks`, `limits`, `src`, `hyp`, and `check`.
`check` records where every number came from; it stays in the repo and is not published.

test_methods.json names the methods: `registry` (id -> name `n`, who devised it `by`, year `y`, `kind`, what it is `d`,
an optional `credit` matching a `who` in credits.json, and `basis`, which is not published) and `cards` (card title ->
list of {id, use}).

The page is live at https://bealecipher.com; a push to GitHub publishes it (site/README.md).
The page also needs the files in reports/artifact/video/, served as video/<name>: the videos and posters named in videos.json
(made by reports/video/web_copy_films.sh), each in AV1 and, for devices that cannot play that, in H.264. Keep them when republishing.
claude.ai holds 256 MB for the whole page, so there a film marked av1_website_only in videos.json has its H.264 copies alone.
"""
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
tpl = (HERE / "beale_template.html").read_text()
data = json.loads((HERE / "beale_data.json").read_text())
assert "/*DATA*/null" in tpl, "template is missing the /*DATA*/null placeholder"
out = tpl.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")), 1)
# dig map basemap (beale/digmap_build.py)
assert "/*DIGMAP*/null" in out, "template is missing the /*DIGMAP*/null placeholder"
out = out.replace("/*DIGMAP*/null", (HERE / "digmap_layers.json").read_text().strip(), 1)

# ---- the ciphers in full: the page's numbers and the decoded message must be the project's own ----------------------------
ciphers = json.loads((HERE.parents[1] / "data/ciphers.json").read_text())
assert (data["B1"], data["B2"], data["B3"]) == (ciphers["b1"], ciphers["b2"]["emended"], ciphers["b3"]), "beale_data.json is not data/ciphers.json; run make_data.py"
printed = ciphers["b2"]["as_printed"]
assert data["B2"] == printed[:570] + [10, 8] + printed[571:589] + [138] + printed[590:665] + [40] + printed[666:] and (printed[570], printed[589], printed[665]) == (108, 188, 440), "the page names other misprints in Cipher 2"
message = re.sub(r"[^a-z]", "", re.search(r'id="b2-message">(.*?)</blockquote>', tpl, re.S).group(1).lower())
wrong = [(i, n) for i, n in enumerate(data["B2"], 1) if data["letters"][n - 1] != message[i - 1]]
assert len(message) == len(data["B2"]) and wrong == [(223, 84), (531, 53), (702, 84), (723, 96)], f"the decoded message does not fit Cipher 2: {wrong}"

# ---- each page's title and description for search engines (pages.json), by route ------------------------------------------
pages = json.loads((HERE / "pages.json").read_text())
routes = [""]
for view, body in re.findall(r'<section class="view[^>]*data-view="([^"]+)"(.*?)</section>\n', tpl, re.S):
    routes += [view if p == "main" else f"{view}/{p}" for p in re.findall(r'<div class="page(?: sub)?" data-page="([^"]+)"', body)]
assert list(pages) == routes, f"pages.json and the template name different pages, or in another order: {set(pages) ^ set(routes)}"
for what in (0, 1):
    assert len({p[what] for p in pages.values()}) == len(pages), "two pages share a title or a description in pages.json"
assert "/*PAGES*/null" in out, "template is missing the /*PAGES*/null placeholder"
out = out.replace("/*PAGES*/null", json.dumps(pages, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/"), 1)

# ---- card details -------------------------------------------------------------------------------
ALLOWED = ("em", "strong", "code", "sub", "sup")
BLOCKS = {"power", "scale", "bars", "table", "sample", "facts"}


def clean(s):
    """Escape text for innerHTML, keeping a few inline tags and existing entities."""
    s = re.sub(r"&(?!(?:[a-zA-Z]+|#\d+);)", "&amp;", s).replace("<", "&lt;").replace(">", "&gt;")
    for t in ALLOWED:
        s = s.replace(f"&lt;{t}&gt;", f"<{t}>").replace(f"&lt;/{t}&gt;", f"</{t}>")
    return s.replace("—", ", ")  # house style: no em dashes


def walk(x):
    if isinstance(x, str):
        return clean(x)
    if isinstance(x, list):
        return [walk(v) for v in x]
    if isinstance(x, dict):
        return {k: walk(v) for k, v in x.items()}
    return x


def check_block(title, b):
    kind = b.get("type")
    assert kind in BLOCKS, f"{title}: unknown block type {kind!r}"
    rows = b.get("rows")
    assert isinstance(rows, list) and rows, f"{title}: {kind} block has no rows"
    num = (int, float)
    if kind == "power":
        for r in rows:
            vals = [r["v"]] if "v" in r else [r["lo"], r["hi"]]
            assert all(isinstance(v, num) and 0 <= v <= 100 for v in vals), f"{title}: power row out of 0-100: {r}"
    elif kind == "scale":
        lo, hi = b["min"], b["max"]
        assert lo < hi, f"{title}: scale min/max"
        for r in rows:
            vals = [m["v"] for m in r.get("marks", [])] + list(r.get("null", [])) + ([r["thr"]] if "thr" in r else [])
            assert vals, f"{title}: scale row with nothing on it: {r.get('label')}"
            assert all(isinstance(v, num) and lo <= v <= hi for v in vals), f"{title}: scale value outside {lo}..{hi}: {r}"
    elif kind == "bars":
        for r in rows:
            vals = [r["v"]] if "v" in r else [r["lo"], r["hi"]]
            assert all(isinstance(v, num) and v >= 0 for v in vals), f"{title}: bars row: {r}"
    elif kind == "table":
        width = len(b["head"]) if b.get("head") else len(rows[0])
        assert all(isinstance(r, list) and len(r) == width for r in rows), f"{title}: ragged table {b.get('title')!r}"
    elif kind == "sample":
        assert all(r.get("text") for r in rows), f"{title}: empty sample"
    elif kind == "facts":
        assert all("v" in r and "k" in r for r in rows), f"{title}: facts rows need v and k"


details = {}
dpath = HERE / "test_details.json"
if dpath.exists():
    m = re.search(r"const TESTS = \[\n(.*?)\n\];", tpl, re.S)
    titles = re.findall(r'^\s*\{ g: "[^"]*", t: "((?:[^"\\]|\\.)*)"', m.group(1), re.M)
    for card in json.loads(dpath.read_text()):
        t = card["t"]
        assert t in titles, f"test_details.json: no card titled {t!r} in the template"
        assert t not in details, f"test_details.json: {t!r} appears twice"
        for b in card.get("blocks", []):
            check_block(t, b)
        details[t] = walk({k: v for k, v in card.items() if k not in ("t", "check")})
    missing = [t for t in titles if t not in details]
    if missing:
        print(f"note: {len(missing)} card(s) have no details yet: " + "; ".join(missing))
assert "/*DETAILS*/null" in out, "template is missing the /*DETAILS*/null placeholder"
out = out.replace("/*DETAILS*/null", json.dumps(details, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/"), 1)

# ---- methods: who devised what, and which card uses it -----------------------------------------
methods = {"registry": {}, "cards": {}}
mpath = HERE / "test_methods.json"
if mpath.exists():
    raw = json.loads(mpath.read_text())
    reg, cards = raw["registry"], raw["cards"]
    kinds = {"cipher", "method", "prior", "ours", "data"}
    for k, v in reg.items():
        assert v.get("n") and v.get("kind") in kinds, f"test_methods.json: registry entry {k!r} needs n and a known kind"
    for title, uses in cards.items():
        assert title in titles, f"test_methods.json: no card titled {title!r}"
        for u in uses:
            assert u["id"] in reg, f"test_methods.json: {title!r} uses unknown method {u['id']!r}"
    used = {u["id"] for uses in cards.values() for u in uses}
    methods = {"registry": {k: walk({f: x for f, x in v.items() if f != "basis"}) for k, v in reg.items() if k in used}, "cards": walk(cards)}
    for k, v in methods["registry"].items():   # credit must stay the exact credits.json string
        if "credit" in reg[k]:
            v["credit"] = reg[k]["credit"]
    nom = [t for t in titles if t not in cards]
    if nom:
        print(f"note: {len(nom)} card(s) list no methods: " + "; ".join(nom))
assert "/*METHODS*/null" in out, "template is missing the /*METHODS*/null placeholder"
out = out.replace("/*METHODS*/null", json.dumps(methods, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/"), 1)

# ---- the videos (videos.json) and their captions, [start, end, text] per cue, counted from the start of each part --------
sec = lambda t: round(sum(float(x) * m for x, m in zip(t.replace(",", ".").split(":"), (3600, 60, 1))), 3)


def read_srt(name):
    cues = []
    for block in re.split(r"\n\s*\n", (HERE.parent / "video" / name).read_text().strip()):
        _, when, *text = block.split("\n")
        cues.append([*map(sec, when.split(" --> ")), "\n".join(text)])
    return cues


# Picture descriptions (descriptions.json): `cues` are spoken while the film waits, `sounds` join the captions. Their times are
# seconds in the whole film and belong to one cut of it, so none may fall inside a spoken line. reports/video/describe.py makes the audio.
descriptions = json.loads((HERE / "descriptions.json").read_text())
videos, ncues, website_only = json.loads((HERE / "videos.json").read_text()), 0, []
for v in videos:
    cues, said = read_srt(v.pop("srt")), descriptions.get(v["id"], {"cues": [], "sounds": []})  # a film may have none yet
    for t, text in said["cues"]:
        assert not any(a + .2 < t < b - .45 for a, b, _ in cues), f"{v['id']}: the description at {t} falls inside a spoken line: {text[:50]!r}"
    for a, b, text in said["sounds"]:
        assert not any(a < d - .3 and b > c + .3 for c, d, _ in cues), f"{v['id']}: the sound at {a} falls on a spoken line: {text!r}"
    cues = sorted(cues + said["sounds"])
    clips = json.loads((HERE / "ad" / f"{v['id']}.json").read_text()) if said["cues"] else []
    assert [c[3] for c in clips] == [t for _, t in said["cues"]], f"{v['id']}: descriptions.json changed; run reports/video/describe.py"
    if clips:
        v["adFile"], v["adMinutes"] = f"ad/{v['id']}.mp3", round(sum(c[2] for c in clips) / 60, 1)
    ncues += len(cues)
    if v.pop("av1_website_only", False):
        website_only += [p["av1"] for p in v["parts"]]
    ends = [p["at"] for p in v["parts"][1:]] + [1e9]
    for p, end in zip(v["parts"], ends):
        p["cues"] = [[round(a - p["at"], 3), round(b - p["at"], 3), t] for a, b, t in cues if p["at"] <= a < end]
        p["ad"] = [[round(t - p["at"], 3), c[0], c[1], text] for (t, text), c in zip(said["cues"], clips) if p["at"] <= t < end]
        p.pop("scene", None)
        for f in (p["src"], p["av1"]):
            if f not in website_only and not (HERE / f).exists():
                print(f"note: {f} is missing")
    assert sum(len(p["cues"]) for p in v["parts"]) == len(cues), f"{v['id']}: a caption fell between two parts"
    assert sum(len(p["ad"]) for p in v["parts"]) == len(clips), f"{v['id']}: a description fell between two parts"
assert "/*VIDEOS*/null" in out, "template is missing the /*VIDEOS*/null placeholder"
out = out.replace("/*VIDEOS*/null", json.dumps(videos, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/"), 1)

(HERE / "beale_ciphers.html").write_text(out)
shutil.copy(HERE / "beale_ciphers.html", HERE.parent / "beale_ciphers_page.html")

# The complete document, for the local preview and for publishing from files (the host serves an uploaded index.html as it is).
SHELL = ('<!doctype html><html lang=en><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover">'
         "<style>:root{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}"
         "html{scroll-padding-top:env(safe-area-inset-top,0px)}body{margin:0;padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#fff;color:#000}"
         "img{max-width:100%}[hidden]:not([hidden=until-found i]){display:none!important}</style></head><body>\n")
full = HERE.parents[1] / "data/derived/page_preview"
full.mkdir(parents=True, exist_ok=True)
shutil.copytree(HERE / "ad", full / "ad", dirs_exist_ok=True)
for f in website_only:
    assert out.count(f'"av1":"{f}",') == 1, f
    out = out.replace(f'"av1":"{f}",', "")
(full / "index.html").write_text(SHELL + out)
print(f"built {len(out):,} bytes; details for {len(details)} cards; {len(methods['registry'])} methods; {ncues} captions")
