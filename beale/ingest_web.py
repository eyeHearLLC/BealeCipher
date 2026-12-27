"""Extract B1/B2/B3 from archived web transcriptions (order on both pages: B2, B1, B3)."""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = {
    "unmuseum": ("data/raw/web/wb_www_unmuseum_org_bealepap_htm.html", "web.archive.org copy of http://www.unmuseum.org/bealepap.htm"),
    "myoutbox": ("data/raw/web/wb_www_myoutbox_net_beale_htm.html", "web.archive.org copy of http://www.myoutbox.net/beale.htm"),
}

def runs(html):
    s = re.sub(r"<[^>]+>", " ", html)
    s = s.replace("&nbsp;", " ")
    return [[int(x) for x in re.findall(r"\d+", r)] for r in re.findall(r"(?:\d+\s*[,.]?\s*){100,}\d+", s)]

for name, (path, desc) in SRC.items():
    r = runs((ROOT / path).read_text(errors="ignore"))
    by_len = {len(x): x for x in r}
    out = {"source": desc, "b2": r[0], "b1": r[1], "b3": r[2]}
    (ROOT / f"data/sources/{name}.json").write_text(json.dumps(out))
    print(name, {k: len(v) for k, v in out.items() if k != "source"})
