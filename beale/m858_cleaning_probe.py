"""M8.58 cleaning design: a READ-ONLY probe of how bad the raw (uncleaned) period side of the held 1800-1830
candidate pairs is, before any cleaner exists. Writes nothing under the project; the result goes to stdout and,
with --out, to a file the caller names (use the scratchpad).

    .venv/bin/python -I beale/m858_cleaning_probe.py [--out FILE] [--limit N]

For a small fixed sample (3 held keyed pairs, 4 Internet Archive OCR pairs, 6 Library of Congress OCR pairs)
it aligns the period text to its held Gutenberg copy with edition_drift's matcher (hyphenated word = one word)
and reports, per pair: aligned body words, share of words in runs, events per 10 words, event-size mix, and
two Gutenberg-free OCR signals of the period text (out-of-lexicon rate; single-letter token rate).
It is a feasibility reading of the RAW rate only. Nothing here cleans a text, tunes anything, or is a trial of
the design; the sample is fixed by name so that it cannot be picked after looking.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import edition_drift as ed  # noqa: E402
from beale import m858_pairs_1800_1830 as m  # noqa: E402

DER = ROOT / "data/derived/pairs_1800_1830"
# fixed by name: (class, id substring in the candidate key, Gutenberg ids)
KEYED = [("evans:N27804", [8223]), ("ecco:K104624", [36289, 36290, 36291]), ("evans:N28090", [75559, 75590])]
IA = ["V0042", None, None, None]          # the four held IA candidates, taken in candidate order
LOC_TITLES = ["The temple of nature", "Letters from Spain", "Memoirs of General Lafayette", "Confessions of an English opium",
              "Rasselas, prince of Abyssinia", "Table talk"]


def lexicon():
    return frozenset((ROOT / "data/derived/doi_printings/lexicon.txt").read_text().split())


def signals(text, lex):
    toks = re.findall(r"[A-Za-zÀ-ſ']+", text)
    n = len(toks) or 1
    low = [t.lower().strip("'") for t in toks]
    oov = sum(1 for t in low if t and t not in lex)
    single = sum(1 for t in low if len(t) == 1 and t not in ("a", "i"))
    return {"tokens": len(toks), "oov_rate": round(oov / n, 4), "single_letter_rate": round(single / n, 4)}


LONG_S = re.compile(r"\b(fome|fuch|faid|moft|moſt|ſome|ſuch|ſaid|fhall|fhould|thofe|thefe|fhe|fee|feen)\b", re.I)


def long_s_rate(text):
    toks = re.findall(r"[A-Za-z\u00c0-\u017f']+", text)
    return round(len(LONG_S.findall(text)) / (len(toks) or 1), 5)


def gut_text(ids):
    cat = {g["id"]: g for g in ed.gut_catalog()}
    bodies = ed.load_gut([cat[i] for i in ids])
    return "\n".join(bodies[i] for i in ids)


def align(period, gut):
    ta, tb, ma = ed.align_texts(period, gut, False)
    Wa, Wb = ed.word_initials(period, False), ed.word_initials(gut, False)
    st, ev = ed.drift_stats(ma, Wa, Wb)
    if st is None:
        return None
    mix = st.get("size_mix", {})
    tot = sum(mix.values()) or 1
    return {"body_words": st["n_body_words"], "share_in_runs": round(st["share_words_in_runs"], 3),
            "events_per_10": round(st["events_per_10_words"], 4), "n_events": st["n_events"],
            "pm1_share": round((mix.get("+1", 0) + mix.get("-1", 0)) / tot, 3),
            "big_share": round((mix.get("13..42", 0) + mix.get(">42", 0)) / tot, 3)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--limit", type=int, default=99)
    ap.add_argument("--all", action="store_true", help="every held OCR candidate (86), raw rates only")
    a = ap.parse_args(argv)
    lex = lexicon()
    cand = json.loads((DER / "candidates.json").read_text())
    held = {x["key"]: x for x in cand["held_pairs"]}
    held_period = json.loads((DER / "held_period.json").read_text())
    ia_recs = {r["id"]: r for r in held_period["ia"]}
    rows = []
    jobs = []
    for key, gids in KEYED:
        rec = next(r for r in held_period["keyed"] if f"{r['src']}:{r['id']}" == key)
        jobs.append(("keyed", rec["title"][:50], rec, gids, rec["year"]))
    ia_c = [x for x in cand["held_pairs"] if x["class"] == "ocr" and x["src"].startswith("ia:")][:4]
    for x in ia_c:
        rec = ia_recs[x["id"]]
        jobs.append(("ia_ocr", x["title"][:50], rec, [x["gut_id"]], x["year"]))
    loc = {r["doc"]: r for r in m.loc_held()}
    for t in ([] if a.all else LOC_TITLES):
        x = next((y for y in cand["held_pairs"] if y["class"] == "ocr" and y["src"] == "loc_pd_books"
                  and y["title"].lower().startswith(t.lower())), None)
        if x:
            jobs.append(("loc_ocr", x["title"][:50], loc[x["id"]], [x["gut_id"]], x["year"]))
    if a.all:
        jobs = []
        for x in cand["held_pairs"]:
            if x["class"] != "ocr" or not x.get("date_ok", True):
                continue
            rec = ia_recs.get(x["id"]) if x["src"].startswith("ia:") else loc.get(x["id"])
            if rec:
                jobs.append((x["src"], x["title"][:50], rec, [x["gut_id"]], x["year"]))
    for cls, title, rec, gids, year in jobs[:a.limit]:
        t0 = time.time()
        period = m.period_text(rec)
        gut = gut_text(gids)
        r = {"class": cls, "title": title, "year": year, "gutenberg": gids}
        r.update(signals(period, lex))
        r["long_s_rate"] = long_s_rate(period)
        r["gut_oov_rate"] = signals(gut, lex)["oov_rate"]
        r["align"] = align(period, gut)
        r["seconds"] = round(time.time() - t0)
        rows.append(r)
        print(json.dumps(r), flush=True)
    if a.out:
        Path(a.out).write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
