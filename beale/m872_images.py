"""M8.72 step 0b: write each PDF page's embedded scan to data/derived/psalter_pdfs/img<year>/p###.<ext> (untrusted: run with -I)."""
import sys
from pathlib import Path
import fitz
ROOT = Path(__file__).resolve().parent.parent
for y in ("1795", "1845"):
    out = ROOT / f"data/derived/psalter_pdfs/img{y}"
    out.mkdir(parents=True, exist_ok=True)
    d = fitz.open(ROOT / f"data/raw/psalter/{y}_psalms.pdf")
    for i, p in enumerate(d):
        ims = p.get_images(full=True)
        if not ims:
            print(y, i, "no image"); continue
        big = max(ims, key=lambda im: im[2] * im[3])
        x = d.extract_image(big[0])
        (out / f"p{i:03d}.{x['ext']}").write_bytes(x["image"])
    print(y, len(d), "pages written", flush=True)
