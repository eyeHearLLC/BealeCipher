# H229, Amendment 2 (2026-12-28): the cyphersolver specimens

Written and committed before any Z was computed on a cyphersolver specimen. The statistic, both windows (618, 300), 2,000 shuffles, the homophony band [2/3, 3/2] x B3's distinct ratio, N >= 8, alpha 0.01, the 10% "within" share and the decision table of `results/genuine_benchmarks.md` §3 (PREREG hash ccb1e3c0bc513cfa) are unchanged. B3's own Z is the stored value from that module.

**Source.** https://github.com/dbourdeau/cyphersolver at commit f798bde92efb4d44289889c2d40dd465583ed1c9 (the commit the candidate list was drawn from). Code MIT, text CC BY 4.0; many transcriptions derive from DECODE images. Only derived numbers (Z, counts, ids) are committed here, never transcription files.

**Disclosure.** The researcher thread that found the source printed raw repeated-pair counts (first 300 numbers) for about 90 files while searching. It computed no Z and made no comparison with B3. Selection below uses metadata only.

**Which documents count (decided before parsing).**
1. Document level, from each `targets/*/profile.json`: `read` = "read" is the **primary** reference set ("plaintext known"). "read in part" enters only a **secondary** set, reported, never decisive.
2. `system.symbol_kind` = "digits" and `digit_groups.separation` not "contiguous" (contiguous digit runs cannot be split without the key).
3. Class, mapped to the frozen primary classes: `system.types` contains "homophonic" or "nomenclator" (frozen classes homophonic, nomenclator). A pure "code" without either is not a frozen class and is excluded. Types containing "transposition", "superencipherment", "polyalphabetic" or "not a cipher" are excluded.
4. The document's `length.file` must exist with `length.tokens` >= 300.

**One specimen per key.** Documents of one target share a key. Targets whose `system.sibling_key` names another target's folder (`../name`) are joined into one key group, transitively. Within a group the specimen is the qualifying document with the most tokens (by `length.tokens`, ties by id); never chosen by any pair statistic.

**Parsing.** Tokens are digit runs split on space, dot, comma, slash, hyphen and line breaks. Dropped: lines starting with `#`; text in `[...]` brackets after its first reading (as Amendment 1); tokens with no digit; a trailing letter mark on a number (`449o`) is stripped to the number, as the source's own measure counts variants. Words in clear (alphabetic tokens) are dropped, which removes cleartext. Every specimen's first 618 (or 300) tokens are printed with the raw file head and checked by eye before scoring; a parse that does not match the profile's `length.tokens` within 10%, or shows non-cipher numbers (dates, folio or line numbers), is fixed with a per-specimen note or excluded, and the list of checked specimens is committed before `score`.

**Reported apart.** Specimens that spell by letter or syllable (types include "homophonic" or "syllabic", or nomenclator kinds include "syllables") versus word codes (the rest). The primary call uses all primary-class specimens, as frozen; each subgroup's call is reported too, and the headline says if they disagree, because Cipher 3 as a book cipher works letter by letter.

**Outcome text.** outside = real encoders do not produce B3's shortage of repeated pairs; within = they do, and the pair count and the reuse argument built on it must be dropped; intermediate = no claim.

## Amendment 2b (2026-12-28), after parsing and before any Z

- **One per key, tightened.** The `sibling_key` links missed shared keys that are plain from the files (vaudreuil1760 and vaudreuil1760b open with the same groups). So targets that share a name stem (letters before the year: deboli, montcalm, rakoczi, vaudreuil, paets ...) count as one key. The specimen is the one with the most parsed tokens that passes the parse check.
- **Parse checks done.** Line labels (k.147r.01:, p347.01, f153r.1, 121.01), clear lines, `{...}` clear words, `[del:...]`, struck groups (`~`, `{struck}`) and marked fillers (gravenreuth's `Z` runs) are removed. Alternatives take the first reading. Each in-band specimen's parse now matches its profile count within 10%, except rakoczi1704, whose file is page 1 of the document. That page is used as the document's start, with a note. Exclusions and reasons are in `specimens_checked.json`.
- **Window.** The primary set has 13 matched specimens at L = 618 (at least 8), so the frozen rule tests at 618. Only the 618 specimens were checked by eye, so L = 300 is not reported.
- **Subgroups.** All 13 spell by letter or syllable under the amendment's definition. The word-code subgroup is empty, so no separate call is possible.
- Only ids, ratios and first-window hashes are committed. The number sequences stay out of this repository.
