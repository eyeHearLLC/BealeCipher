"""Dating score of the Beale letters with the two words the dated dictionaries moved before 1822 left out.

`results/anachronism.md` counts 5 word types of the letters as first in persistent use after 1822. The dictionary
check of M8.18 (H206, `results/provenance_m818.md`) found two of them in print earlier: the noun *grizzly* in Pike
(1810) and *financially* in Burke (1795). This module recomputes the calibrated score without those two words. It
reads the stored control scores in `results/anachronism.json` and uses the calibration of `beale/anachronism.py`
unchanged; nothing is fetched and no control passage is rescored.

    .venv/bin/python -m beale.anachronism_sensitivity      # -> results/anachronism_sensitivity.{json,md}

This is a sensitivity check made after the result was known (2026-12-09), not a pre-registered test. The control
passages are not corrected in the same way: their own late words were not checked against the dictionaries.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import anachronism as A  # noqa: E402

SRC = ROOT / "results" / "anachronism.json"
OUT_J = ROOT / "results" / "anachronism_sensitivity.json"
OUT_M = ROOT / "results" / "anachronism_sensitivity.md"
EARLIER = {"grizzlies": "the noun for the bear is in Pike (1810)",
           "financially": "in Burke (1795) and in Webster (1828)"}
KEEP = ("k", "n", "S", "pct_among_early", "pct_among_late", "n_early_ge", "n_late_le", "log10_LR_betabinom",
        "log10_tail_ratio")


def _controls(res):
    def fix(c):
        return {"k": {int(m): v for m, v in c["k"].items()}, "S": {int(m): v for m, v in c["S"].items()}, "n": c["n"]}
    cs = res["primary"]["controls"]
    return ([fix(c) for c in cs if c["period"] == A.EARLY], [fix(c) for c in cs if c["period"] != A.EARLY])


def run():
    res = json.loads(SRC.read_text())
    early, late = _controls(res)
    tgt = res["primary"]["targets"]["beale_all"]
    stored = tgt["vs_1822"]["0"]
    words = [w for w, _ in tgt["late_words"]]
    assert all(w in words for w in EARLIER), "a word to drop is not among the scored late words"
    k, n = stored["k"], stored["n"]
    base = A.calibrate((k, n), early, late, 0)
    # the module must reproduce the stored figure before anything new is reported
    assert abs(base["log10_LR_betabinom"] - stored["log10_LR_betabinom"]) < 1e-9, "stored score not reproduced"
    assert base["pct_among_late"] == stored["pct_among_late"] and base["n_early_ge"] == stored["n_early_ge"]
    k2 = k - len(EARLIER)
    rows = {
        "as_published": base,
        "dropped_still_counted_as_types": A.calibrate((k2, n), early, late, 0),
        "dropped_removed_from_types": A.calibrate((k2, n - len(EARLIER)), early, late, 0),
    }
    out = {
        "source": "results/anachronism.json (control scores as stored; margin 0; primary rule)",
        "dropped": EARLIER,
        "remaining_late_words": [w for w in words if w not in EARLIER],
        "n_early_controls": len(early), "n_late_controls": len(late),
        "max_k_early_controls": max(c["k"][0] for c in early),
        "max_S_early_controls": max(c["S"][0] for c in early),
        "rows": {lab: {f: r[f] for f in KEEP} | {"LR_betabinom": 10 ** r["log10_LR_betabinom"],
                                                  "tail_ratio": 10 ** r["log10_tail_ratio"]}
                 for lab, r in rows.items()},
        "note": "Post hoc sensitivity check (2026-12-09). The control passages were not corrected in the same way.",
    }
    OUT_J.write_text(json.dumps(out, indent=1) + "\n")
    write_md(out)
    return out


def write_md(o):
    r = o["rows"]
    a, b, c = r["as_published"], r["dropped_still_counted_as_types"], r["dropped_removed_from_types"]

    def line(lab, x):
        return (f"| {lab} | {x['k']} of {x['n']} | {x['n_early_ge']} of {o['n_early_controls']} | "
                f"{x['pct_among_late']:.0f} | {x['LR_betabinom']:,.0f} : 1 | {x['tail_ratio']:.0f} : 1 |")
    md = f"""Status: done (2026-12-09). Post hoc sensitivity check of the dating score (H202, H203, H206). No new data.

> Superseded 2026-12-28 as the headline. The two words were removed from the letters only; the same rule would remove 29 of 36 late words sampled from the 1879-89 passages. Use the five-word count, 5 of 797 and 31 : 1 model-free. See `reviews/claims_register.md`, Word dates.

# The dating score without *grizzlies* and *financially*

## Where we landed

With the two words that dated dictionaries put before 1822 left out, the letters' share of post-1822 word types
({b['k']} of {b['n']}, {100 * b['S']:.2f}%) is still higher than that of every genuine passage of 1816-31 (highest
{100 * o['max_S_early_controls']:.2f}%; {b['n_early_ge']} of {o['n_early_controls']} score as high). The margin is
now narrow: the count of {b['k']} equals the highest count in a genuine passage ({o['max_k_early_controls']}), and
one late word fewer would put the letters inside the genuine range. The odds for an 1880s origin fall from about
{a['LR_betabinom']:,.0f} : 1 to about {b['LR_betabinom']:.0f} : 1 under the fitted model, and the letters move from
the {A._ordinal(a['pct_among_late'])} to the {A._ordinal(b['pct_among_late'])} percentile of the 1879-89 passages. The model-free
ratio is {b['tail_ratio']:.0f} : 1 (it was {a['tail_ratio']:.0f} : 1). The verdict keeps its direction; the headline
ratio of {a['LR_betabinom']:,.0f} : 1 does not survive the dictionary check and should not be quoted without this one.

## Question

`results/anachronism.md` scores 5 of 798 word types as first in persistent use after 1822. M8.18 (H206,
`results/provenance_m818.md`) then found two of the five in earlier print: {'; '.join(f'*{w}*, {v}' for w, v in o['dropped'].items())}.
What does the calibrated score say without them?

## Method

`beale/anachronism_sensitivity.py` reads the stored scores of the {o['n_early_controls']} genuine passages of
1816-31 and the {o['n_late_controls']} passages of 1879-89 from `results/anachronism.json` and calls the
calibration of `beale/anachronism.py` unchanged (primary rule, margin 0). It first reproduces the published figure
to nine decimals, then lowers the letters' count by two. Two readings are given: the two words stay among the 798
dated types but no longer count as late, or they leave the list. Remaining late words:
{', '.join('*' + w + '*' for w in o['remaining_late_words'])}.

## Result

| Reading | Late types | Genuine passages scoring as high | Percentile among 1879-89 passages | Odds, fitted model | Odds, model-free |
|---|---|---|---|---|---|
{line('As published', a)}
{line('Two words not counted as late', b)}
{line('Two words removed from the list', c)}

## Limits

- This check was made after the result was known. It is a sensitivity figure, not a pre-registered test.
- Only the letters were corrected. The late words of the control passages were not checked against dictionaries,
  so the comparison now favors the genuine passages slightly.
- The model-free ratio rises because fewer 1880s passages score below the letters' new value while still no
  genuine passage reaches it; with 51 genuine passages it cannot exceed about 52 : 1.
- *improvised* is late only in the sense the letters use (`results/provenance_m818.md`); the Ngram score cannot
  see senses. The phrase *objective point* (1863) is outside the score.

## Reproduce

```bash
.venv/bin/python -m beale.anachronism_sensitivity
```
"""
    OUT_M.write_text(md)


if __name__ == "__main__":
    res = run()
    for lab, x in res["rows"].items():
        print(f"{lab}: k/n {x['k']}/{x['n']}  genuine as high {x['n_early_ge']}  pct among 1880s "
              f"{x['pct_among_late']:.1f}  LR {x['LR_betabinom']:.1f}  tail {x['tail_ratio']:.1f}")
