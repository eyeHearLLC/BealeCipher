"""Build data/ciphers.json: canonical B1/B2/B3 with provenance and variant notes.

`as_printed` follows the 1885 pamphlet exactly (Wikisource validated transcription, checked
against the scan at every point where witnesses disagree). `emended` applies only the
corrections forced by B2's known plaintext.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S = {n: json.loads((ROOT / f"data/sources/{n}.json").read_text()) for n in ("wikisource", "unmuseum", "myoutbox")}

ws = S["wikisource"]
# Wikisource normalized printed 188 to 138 at B2 index 589 (#590). The print reads 188 (photos of
# Viemeister 1997, two shots; results/viemeister_photo_check.md); the emended list keeps 138 (plaintext 'cov-e-rs').
assert ws["b2"][589] == 138
b2_printed = ws["b2"][:589] + [188] + ws["b2"][590:]
b2_em = ws["b2"][:570] + [10, 8] + ws["b2"][571:]
assert b2_em[666] == 440
b2_em[666] = 40
assert b2_em == S["unmuseum"]["b2"] == S["myoutbox"]["b2"]
assert ws["b1"] == S["unmuseum"]["b1"] == S["myoutbox"]["b1"]
b3_web = list(ws["b3"]); b3_web[91] = 151
assert b3_web == S["unmuseum"]["b3"] == S["myoutbox"]["b3"]

variants = [
    {"cipher": "b2", "index_printed": 570, "printed": "108", "other": "10, 8 (UnMuseum, MyOutbox)",
     "resolution": "Scan shows '108' (no comma). Plaintext 'packed i-n iron' needs 10 (n) + 8 (i). "
                   "Printing or copying error in 1885; emended to 10, 8."},
    {"cipher": "b2", "index_printed": 665, "printed": "440", "other": "40 (UnMuseum, MyOutbox)",
     "resolution": "Scan shows '440'. Plaintext 'covered w-ith' needs 40 (which). Word 440 is 'unusual'. "
                   "Printing/encoding error; emended to 40."},
    {"cipher": "b2", "index_printed": 589, "printed": "188", "other": "138 (Wikisource, UnMuseum, MyOutbox, holarchic); FSU has 188",
     "resolution": "Photos of the Viemeister 1997 facsimile (the scan's parent, ~3x its resolution) clearly read '188'; "
                   "matches Pelling's copying-error list (#590/591 188->138). Plaintext 'cov-e-rs' needs 138 (e). "
                   "Printing/encoding error; as_printed = 188, emended to 138."},
    {"cipher": "b3", "index_printed": 91, "printed": "154", "other": "151 (UnMuseum, MyOutbox; NSA typescript typed 151)",
     "resolution": "Scan shows '154'; NSA typescript annotator independently wrote '(154) from 1885 edition'. "
                   "Keep 154."},
    {"cipher": "b3", "index_printed": 580, "printed": "63", "other": "73 (FSU dataset, holarchic repo; NSA typescript typed 73)",
     "resolution": "Scan shows '63' (the 6 is round, unlike the angular 7 of the adjacent '72'); the NSA "
                   "typescript annotator corrected its typed 73 toward the 1885 reading. Keep 63."},
    {"cipher": "b1", "index_printed": 416, "printed": "39", "other": "36 (NSA typescript, blind transcription)",
     "resolution": "Scan reads '39'; all four digital witnesses read 39; the typescript annotator did not mark "
                   "this entry. Keep 39 (typescript slip or old-style-figure misreading)."},
]
S["nsa_typescript"] = json.loads((ROOT / "data/sources/nsa_typescript.json").read_text())

out = {
    "provenance": {
        "primary": ws["source"],
        "scan": "Wikimedia Commons File:Beale_Papers.djvu (from cryptoclub.org PDF; ~500px-wide photocopy of the 1885 Lynchburg printing)",
        "witnesses": [S["unmuseum"]["source"], S["myoutbox"]["source"],
                      "people.sc.fsu.edu Burkardt dataset (data/sources/fsu.json)",
                      "github.com/holarchic/beale-ciphers (data/sources/holarchic.json)",
                      S["nsa_typescript"]["source"]],
        "agreement": ("Wikisource / web lineage / FSU lineage disagree at 4 positions in B1+B3 (B3[91], B3[580]) and "
                      "2 in B2, all resolved by the scan (see `variants`). The independent NSA typescript (blind "
                      "transcription) agrees with canonical on 514/520 B1 and 598/606 B3 typed numbers; every "
                      "correction its annotator made 'from the 1885 edition' (3 in B1, 5 in B3) lands on the "
                      "canonical value, and each remaining difference was checked against the scan."),
    },
    "b1": ws["b1"],
    "b2": {"as_printed": b2_printed, "emended": b2_em},
    "b3": ws["b3"],
    "variants": variants,
}
(ROOT / "data/ciphers.json").write_text(json.dumps(out, indent=1))
print("lengths: B1", len(out["b1"]), "B2 printed", len(ws["b2"]), "B2 emended", len(b2_em), "B3", len(out["b3"]))
