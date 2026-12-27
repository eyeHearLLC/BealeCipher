"""M8.72 (ledger H290): the 1795 and 1845 Psalter PDFs as key texts.  Runs beale/m865_psalter.py's pass unchanged on the
OCR text of each PDF (beale/m872_text.py builds it): only the input text, the output folder and the noise of the planted
controls differ.  The scans are untrusted data: run with python -I.

    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m872_psalter_pdfs.py <year> <stage>
stages: texts | null | nullfit | controls | freeze | scan   (m865's own stages)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m865_psalter as P  # noqa: E402
from beale import newspapers as NP  # noqa: E402

BASE = ROOT / "data/derived/psalter_pdfs"


def setup(year):
    P.DER = BASE / f"run{year}"
    P.LOG = P.DER / "run.log"
    P.FROZEN = P.DER / "frozen.json"
    P.MARK = P.DER / "FREEZE_COMMIT"
    P.SEED = 8720 + int(year[-2:])
    P._B.clear()
    P.DER.mkdir(parents=True, exist_ok=True)
    d = BASE / f"text{year}"
    verses = json.loads((d / "verses.json").read_text())
    nz = json.loads((d / "text_stats.json").read_text())["noise"]
    rate = (nz["ins"] + nz["del"]) / nz["covered_ref_words"]            # word-count events per word
    garble = nz["sub_wrong_initial"] / nz["covered_ref_words"]          # wrong-initial substitutions per word
    P.parse = lambda: (verses, round(rate * sum(len(v[2].split()) for v in verses)), {})
    orig = NP.ocr_noise

    def noise(arrs, r, garble=None, seed=0, **k):
        # m865's noisy arm passes one rate for both; here events and wrong initials are the measured, separate rates
        return orig(arrs, r, garble=G, seed=seed, **k)

    G = garble
    NP.ocr_noise = noise
    return {"event_rate": rate, "garble_rate": garble}


def main():
    year, stage = sys.argv[1], sys.argv[2]
    info = setup(year)
    P.log(f"M8.72 {year} {stage}: noise {json.dumps({k: round(v, 5) for k, v in info.items()})}")
    {"texts": P.cmd_texts, "null": P.cmd_null, "nullfit": P.cmd_nullfit, "controls": P.cmd_controls, "freeze": P.cmd_freeze,
     "scan": P.cmd_scan}[stage](None)


if __name__ == "__main__":
    main()
