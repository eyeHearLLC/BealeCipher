"""M8.71 (H289) phase 1: planned manifest of second scans of 12 American State Papers volumes.

Reads data/raw/asp_ocr.identification.json (written from Internet Archive metadata, HEAD requests and a
40 kB range-limited look at the start of each djvu text; >= 1 s between requests, TLS on, generic
User-Agent) and writes data/raw/asp_ocr.planned_manifest.tsv and results/asp_ocr.json.
Nothing is downloaded here. Run: .venv/bin/python -I -m beale.m871_manifest
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABEL = {"llsp011": "Class III Finance vol. III", "llsp012": "Class III Finance vol. IV", "llsp013": "Class III Finance vol. V",
         "llsp015": "Class IV Commerce and Navigation vol. II", "llsp019": "Class V Military Affairs vol. IV",
         "llsp020": "Class V Military Affairs vol. V", "llsp021": "Class V Military Affairs vol. VI",
         "llsp025": "Class VI Naval Affairs vol. III", "llsp026": "Class VI Naval Affairs vol. IV",
         "llsp027": "Class VII Post Office Department", "llsp031": "Class VIII Public Lands vol. IV",
         "llsp034": "Class VIII Public Lands vol. VII"}


def main():
    ident = json.load(open(os.path.join(ROOT, "data/raw/asp_ocr.identification.json")))
    rows, total = [], 0
    for v, label in LABEL.items():
        x = ident[v]
        name = x["id"] + "_djvu.txt"
        size = int(x["meta_size"])
        assert size == int(x["head_size"])
        total += size
        rows.append({"volume": v, "label": label, "identifier": x["id"], "file": name,
                     "url": f"https://archive.org/download/{x['id']}/{name}", "bytes": size, "sha1": x["sha1"],
                     "loc_bytes": x["loc_size"], "toc_4gram_overlap": x["overlap"], "imagecount": x["imagecount"],
                     "license": "public domain (Gales and Seaton, 1832-1834); no licenseurl on the item; scan by University of Pittsburgh Library System"})
    cols = ["volume", "identifier", "file", "url", "bytes", "sha1", "license"]
    with open(os.path.join(ROOT, "data/raw/asp_ocr.planned_manifest.tsv"), "w") as f:
        f.write("\t".join(cols) + "\n")
        for r in rows:
            f.write("\t".join(str(r[c]) for c in cols) + "\n")
    json.dump({"status": "phase 1, manifest awaiting approval", "total_bytes": total, "files": len(rows), "rows": rows},
              open(os.path.join(ROOT, "results/asp_ocr.json"), "w"), indent=1)
    print(total, len(rows))


if __name__ == "__main__":
    main()
