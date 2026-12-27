"""Extract cipher lists from the holarchic repo (parsed as text, never executed) and the FSU dataset."""
import ast, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
W = ROOT / "data/raw/web"

src = (W / "holarchic/beale.py").read_text()
out = {"source": "github.com/holarchic/beale-ciphers beale.py (states: 'FSU datasets / Cipher Foundation transcription, cross-verified')"}
for name in ("B1", "B2", "B3"):
    m = re.search(rf"^{name}\s*:[^=]*=\s*(\([^)]*\))", src, re.M)
    out[name.lower()] = list(ast.literal_eval(m.group(1)))
(ROOT / "data/sources/holarchic.json").write_text(json.dumps(out))
print("holarchic", {k: len(v) for k, v in out.items() if k != "source"})

out = {"source": "people.sc.fsu.edu/~jburkardt/datasets/beale_cipher (John Burkardt)"}
for k in ("1", "2", "3"):
    t = (W / f"fsu/beale_cipher{k}.txt").read_text()
    t = "\n".join(l for l in t.splitlines() if not l.lstrip().startswith("#"))
    out["b" + k] = [int(x) for x in re.findall(r"\d+", t)]
(ROOT / "data/sources/fsu.json").write_text(json.dumps(out))
print("fsu", {k: len(v) for k, v in out.items() if k != "source"})
