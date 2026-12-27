"""M8.72 (H290) step 0: probe and extract the text layer of the 1795 and 1845 Psalter PDFs (untrusted: run with -I)."""
import json, sys
from pathlib import Path
import fitz
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw/psalter"
DER = ROOT / "data/derived/psalter_pdfs"
def main():
    DER.mkdir(parents=True, exist_ok=True)
    out = {}
    for y in ("1795", "1845"):
        d = fitz.open(RAW / f"{y}_psalms.pdf")
        pages = [p.get_text() for p in d]
        (DER / f"{y}_layer.txt").write_text("\f".join(pages))
        out[y] = {"pages": len(pages), "chars": sum(map(len, pages)), "empty_pages": sum(1 for p in pages if len(p.strip()) < 20)}
        print(y, out[y], flush=True)
    (DER / "layer_probe.json").write_text(json.dumps(out, indent=1))
main()
