"""M8.72 (H290) report writer: results/psalter_pdfs.{md,json} from data/derived/psalter_pdfs/run<year>/ (run with -I).
    .venv/bin/python -I beale/m872_report.py prereg    # before the real pass: texts, noise, thresholds, control power
    .venv/bin/python -I beale/m872_report.py final     # after the scan
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m865_sidenotes as S  # noqa: E402

BASE = ROOT / "data/derived/psalter_pdfs"
MD = ROOT / "results/psalter_pdfs.md"
JS = ROOT / "results/psalter_pdfs.json"
YEARS = ("1795", "1845")
RULES = ("words, sliding", "restart at a psalm", "half-verse initials, sliding", "verse initials, sliding")


def load(y):
    d = {"stats": json.loads((BASE / f"text{y}/text_stats.json").read_text()), "texts": json.loads((BASE / f"run{y}/texts.json").read_text())}
    f = BASE / f"run{y}/frozen.json"
    d["frozen"] = json.loads(f.read_text()) if f.exists() else None
    s = BASE / f"run{y}/scan.json"
    d["scan"] = json.loads(s.read_text()) if s.exists() else None
    m = BASE / f"run{y}/FREEZE_COMMIT"
    d["commit"] = m.read_text().strip() if m.exists() else None
    return d


def text_table(D):
    L = ["| Measure | 1795 PDF | 1845 PDF |", "|---|---|---|"]
    rows = [
        ("PDF pages (Psalter pages used)", lambda d: f"{d['n_pages']} ({d['n_used']})"),
        ("OCR variant kept per page (flattened / raw image)", lambda d: f"{d['stats']['variant_choice_counts'].get('flat', 0)} / {d['stats']['variant_choice_counts'].get('raw', 0)}"),
        ("Psalm headings found (of 150)", lambda d: str(d["stats"]["stats"]["headings"])),
        ("Verses found (1928 text: 2,508)", lambda d: f"{d['stats']['noise']['verses']:,}"),
        ("Words, hyphenated word = 1 (1928 text: 44,625)", lambda d: f"{d['texts']['words_hs1']:,}"),
        ("Words found in the 1928 text, aligned (word match)", lambda d: f"{d['stats']['noise']['word_match_rate'] * 100:.1f}%"),
        ("Word-count events per word (insert + delete)", lambda d: f"{(d['stats']['noise']['ins'] + d['stats']['noise']['del']) / d['stats']['noise']['covered_ref_words']:.4f}"),
        ("Wrong initials among substituted words, per word", lambda d: f"{d['stats']['noise']['sub_wrong_initial'] / d['stats']['noise']['covered_ref_words']:.4f}"),
        ("Words not in the vocabulary (OCR garble)", lambda d: f"{d['stats']['noise']['vocab_miss_rate'] * 100:.1f}%"),
    ]
    for name, fn in rows:
        L.append(f"| {name} | " + " | ".join(fn(D[y]) for y in YEARS) + " |")
    return L


def power_table(D):
    L = ["| PDF | Rule | Target | found / trials | Power (Wilson 95%) | Band if nothing crosses |", "|---|---|---|---|---|---|"]
    arm = {"words, sliding": ("hs1", "noisy"), "restart at a psalm": ("hs1", "restart"), "half-verse initials, sliding": ("half", "slip"), "verse initials, sliding": ("verse", "slip")}
    for y in YEARS:
        fz = D[y]["frozen"]
        for key, bd in fz["bands"].items():
            rname, t = key.split("|")
            st, a = arm[rname]
            c = fz["power"][f"{st}|{a}|{t}"]
            L.append(f"| {y} | {rname} | {t} | {c['k']}/{c['n']} | {c['power']:.2f} ({c['wilson'][0]:.2f}-{c['wilson'][1]:.2f}) | {bd['band_if_nothing_crosses']} |")
    return L


def thr_line(fz):
    T = fz["thresholds"]
    return "; ".join(f"{k} **{v['threshold']}**" for k, v in T["thr"].items()) + f"; refinement gain **{T['gain']['B3']}** (B3), **{T['gain']['B1_part2']}** (B1 part 2)"


def head(D, final):
    t = time.strftime("%Y-%m-%d")
    if not final:
        return [f"Status: pre-registered, real pass not yet run ({t}).", ""]
    nh = sum(len(D[y]["scan"]["hits"]) for y in YEARS)
    return [f"Status: done ({t}). " + ("No candidate at or above a frozen threshold in either PDF." if nh == 0 else f"{nh} cell(s) at or above a frozen threshold: see Result.") +
            " Thresholds frozen in commits " + ", ".join(f"{y} {D[y]['commit']}" for y in YEARS) + ".", ""]


def main(mode):
    final = mode == "final"
    D = {y: load(y) for y in YEARS}
    for y in YEARS:
        d = D[y]
        pages = d["stats"]["pages"]
        d["n_used"] = len(pages)
        d["n_pages"] = len(list((BASE / f"img{y}").glob("p*.jpeg")))
    L = ["# M8.72 (H290): the 1795 and 1845 Psalter PDFs as key texts", ""]
    L += head(D, final)
    L += ["## Bottom line", ""]
    if final:
        for y in YEARS:
            fz, sc = D[y]["frozen"], D[y]["scan"]
            bands = {}
            for key, bd in fz["bands"].items():
                rname, t = key.split("|")
                bands.setdefault(t, []).append(f"{rname}: {bd['band_if_nothing_crosses']}")
            L.append(f"- **{y} PDF**: " + ("no cell reaches a frozen threshold. " if not sc["hits"] else f"{len(sc['hits'])} cell(s) reach a threshold (see Result). ") + "Bands if nothing crosses, per cipher and rule: " +
                     "; ".join(f"{t} ({', '.join(v)})" for t, v in bands.items()) + ".")
    else:
        L.append("- The real pass has not been run. Bands below are what a null would mean, from the planted controls.")
    L += ["", "## Question", "",
          "Are B1, B1 part 2 or B3 numbered on the Psalter of the 1795 or the 1845 American Book of Common Prayer, as scanned (two printings, of the 1789 text, from the scanned PDFs)? M8.65 part B scanned the 1928 wording with the footnotes of earlier wordings dropped; these are real printings of the Psalter, one of them in the long-s type of Beale's day. The pass is M8.65 part B's, unchanged (`beale/m865_psalter.py`): the same four streams (words, verse initials, half-verse initials; words at hyphenated word = 1 and = 2), the same sliding start and psalm restart rules, the same targets, null, thresholds recipe and control design. Only the text and the noise of the planted controls differ.", ""]
    L += ["## The texts", "",
          "Both PDFs are scans (one page image each) with an embedded text layer. The 1795 layer is uncorrected OCR with the long s read as f and two columns read out of order, so it was not used. Each page image was read by tesseract 5.5.5 twice (`--psm 3`): as stored, and after flattening uneven lighting and stretching contrast (`beale/m872_norm.py`); per page the reading with the larger share of words found in a vocabulary was kept (an internal quality measure; no cipher score is involved). The Selections of Psalms and Holy-day portions that precede the Psalter are left out. Furniture (running heads, signatures, catchwords, psalm headings with their Latin titles) is dropped; a numeral at a line start that fits the verse counter starts a verse and is dropped; in the 1795 text the long s read as f (and th read for sh) is repaired from a vocabulary (the 1928 Psalter's words with their counts, and the system word list). The half-verse mark is put after the first `;` or `:` that leaves three words on each side (the printings carry no mark). Code: `beale/m872_extract.py`, `m872_images.py`, `m872_ocr.sh`, `m872_ocr2.sh`, `m872_text.py`.", ""]
    L += text_table(D)
    L += ["", "The match and noise rows come from a global alignment of each text with the 1928 Psalter (difflib). They are upper bounds on the OCR noise: the 1928 wording differs from the 1789 text too. Runs of 30 or more unmatched words are gaps, not noise, and are reported apart.", ""]
    for y in YEARS:
        g = D[y]["stats"]["noise"]["gaps"]
        L.append(f"- {y}: " + (", ".join(f"{x['ocr_words']} OCR words against {x['ref_words']} of the 1928 text at OCR word {x['ocr_from']:,}" for x in g) if g else "no gaps") + f"; headings found {D[y]['stats']['stats']['headings']} of 150 psalms (a psalm whose heading is not read is merged with the one before it, which removes one restart hypothesis).")
    L += ["", "## Design", "",
          "One family per PDF at family-wise alpha 0.01, split over five statistic groups (word, verse, half, restart, gain) as in M8.65 part B. Null: fresh shuffles of each target on each stream (150 per word stream and target, 1,200 for verse initials, 500 for half-verse). Key length: the stream's own length. Targets: B3, B1, B1 numbers <= 1312, B1 part 2 (`B1[206:]`; `B1[207:]` decodes as B1 part 2 less a letter and is not scanned separately).", "",
          "**Planted controls, shaped on the measured noise.** English plaintext, homophones weighted like the target, numbered Beale's way (5 slips in 81 ten-word intervals), planted in the stream itself. The noisy arm then re-noises the word stream with the measured rates of that PDF: word-count events (insert and delete) per word and wrong-initial substitutions per word, from the alignment above. This is conservative: the text is already noisy, so it is noised twice, and the 1928-wording drift is counted as noise. Found: the best start within 12 words (3 units for verse and half-verse) of the true start at or above the threshold, or the top-3 refinement gain; restart: z at the psalm's first word at or above the restart threshold. Bands: closed >= 0.80, evidence against 0.50-0.80, too weak below 0.50.", ""]
    L += ["## Pre-registration", ""]
    for y in YEARS:
        fz = D[y]["frozen"]
        L.append(f"- **{y}** (frozen {fz['frozen_at']}): " + thr_line(fz) + f". Noise used by the controls: {fz['noise']['rate']} sidebar-equivalent events per word (m865's field; the separate event and wrong-initial rates are in `data/derived/psalter_pdfs/run{y}/run.log`). Family starts {fz['thresholds']['family_starts']}.")
    L += ["", "Frozen files: `data/derived/psalter_pdfs/run<year>/frozen.json` (untracked folder; committed with `git add -f`). The real pass refuses to run without the FREEZE_COMMIT mark.", ""]
    L += power_table(D)
    L.append("")
    for y in YEARS:
        fz = D[y]["frozen"]
        L.append(f"Other arms {y} (slip without noise / exact): " + "; ".join(f"{k} {c['k']}/{c['n']}" for k, c in sorted(fz["power"].items()) if k.split('|')[1] in ("slip", "exact") and k.startswith("hs1")))
        L.append("")
    out = {"texts": {y: {"stats": D[y]["stats"]["stats"], "noise": D[y]["stats"]["noise"], "variant_choice": D[y]["stats"]["variant_choice_counts"], "words": D[y]["texts"]} for y in YEARS},
           "frozen": {y: D[y]["frozen"] for y in YEARS}, "freeze_commit": {y: D[y]["commit"] for y in YEARS}}
    if final:
        L += ["## Result", ""]
        for y in YEARS:
            T = D[y]["frozen"]["thresholds"]
            sc = D[y]["scan"]
            L += [f"### {y} PDF", "", "| Stream | Target | Largest z | Threshold | Refinement gain | Restart z (psalm) |", "|---|---|---|---|---|---|"]
            for k, c in sc["cells"].items():
                st, t = k.split("|")
                fam = "word" if st in ("hs1", "hs2") else st
                r = c.get("refine", {})
                rs = c.get("restart")
                L.append(f"| {st} | {t} | {c['z_top']:.2f} | {T['thr'][fam]['threshold']} | {r.get('gain', '-')} | {('%.2f (%d)' % (rs['z_top'], rs['psalm_index'])) if rs else '-'} |")
            L += ["", "Nothing reaches a threshold." if not sc["hits"] else "At or above a threshold: " + json.dumps(sc["hits"]), ""]
        out["scan"] = {y: D[y]["scan"] for y in YEARS}
        L += ["## Limits", "",
              "- The key text is an OCR reading of a scan; the controls carry the measured noise, but a key numbered on a different printing of the 1789 text (other typesetting, other page breaks) is not the same text, and the Selections and Holy-day portions are not scanned.",
              "- The half-verse mark is derived (first `;` or `:` with three words each side), not printed; the verse stream's boundaries are read from the numerals, with the verse counter as guard.",
              "- Verse-line counts restarting at a psalm, and the metrical Psalters (Tate and Brady, Sternhold and Hopkins), are not covered.",
              "- A band here is for these two printings and the rules above only; a null does not close a Psalter key in general.", ""]
    MD.write_text("\n".join(L) + "\n")
    JS.write_text(json.dumps(out, indent=1))
    print("wrote", MD)


if __name__ == "__main__":
    main(sys.argv[1])
