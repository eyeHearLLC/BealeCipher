"""M8.48 report writer: results/stubbs_1870.{md,json} from data/derived/stubbs_1870/.  us-english: ok

Called by beale/m848_stubbs_1870.py (freeze, score, report). Reads only derived files (its own, and M8.47's and
M8.40's for comparison).
"""
from beale import m840_stubbs as S40
from beale import m848_stubbs_1870 as M

GROUPS, A_FAMS, MATCH_ST, KEYTEXTS = S40.GROUPS, S40.A_FAMS, S40.MATCH_ST, S40.KEYTEXTS
PRIMARY, SECOND, HEADS = M.PRIMARY, M.SECOND, M.HEADS
CN = {"onb": "Vienna", "bsb": "Munich", "onb_heads": "Vienna, running heads kept"}
GNAME = S40.GNAME
FNAME = dict(S40.FNAME)
FNAME["sec"] = ("slides with starts in the Magna Carta sections (1870 pp. 282-298, the Articles and John's charter; "
                "pp. 330-345, Henry III's reissues 1216-1225)")
FNAME["proto"] = "Hammer's protocol on his three Stubbs keytexts as printed in 1870 (Methods I-IV, his lags)"
ARM_NAME = dict(S40.ARM_NAME)
ARM_NAME["sec_word"] = "word count, start in the Magna Carta sections"
ARM_NAME["natural_word"] = "natural: keyed on McKechnie's 1215 text, scanned on the 1870 book (words)"
ARM_NAME["letter_hi"] = "letter count at the Vienna-vs-1881 letter rate (sensitivity, added before any null)"
_pc = S40._pc
DESC = {"2": "John 1215, preamble and text", "4a": "Articles, from 'Ista sunt Capitula'",
        "4b": "Articles, heading sentence omitted, from '1. Post decessum'",
        "3a": "Henry 1225, reconstructed (Stubbs's 1217 preamble, McKechnie's 1217 articles)",
        "3b": "Henry 1225 as printed on pp. 344-345 (abbreviated)"}
M47_DIR = M.ROOT / "data/derived/stubbs_early"


def write_report():
    sec = M.jload(M.OUT / "sections.json") or {}
    ocr = M.jload(M.OUT / "ocr.json") or {}
    fz = M.jload(M.FROZEN)
    real = M.jload(M.OUT / "real.json")
    rh = M.jload(M.OUT / "real_heads.json")
    tx = M.jload(M.TEXTS / "texts.json") or {}
    state = ("done: no key; B3 evidence against, B1 part 2 too weak to decide, B1 evidence against (H266 row: too weak "
             "to decide); Hammer's Stubbs keytexts closed for all three; one alphabet-walk crossing (B1 part 2) fails A5"
             if real else None) or ("thresholds and control power frozen; real pass not yet run" if fz else "design")
    L = ["# Stubbs's *Select Charters*, 1st edition (1870), as a key (M8.48; ledger H266)  <!-- us-english: ok -->\n",
         f"Status: {state} (2026-12-06)\n", "## Where we landed\n"]
    L += landed(sec, ocr, fz, real, rh, tx)
    L += ["\n## 1. Question\n",
          "M8.47 (H265) scanned the 4th edition of Stubbs's *Select Charters* (Oxford 1881): no key; B3 and B1 "
          "evidence against, B1 part 2 too weak to decide; Hammer's pages fit only the 9th edition (1913). The first "
          "edition (Oxford 1870) is the text nearest 1822 in this line and the last Stubbs edition not yet tested "
          "(1874 and 1876 are not obtainable). Two scans of it were fetched (catalog S77): the "
          "Austrian National Library copy (plain-text OCR per page) and the Bavarian State Library copy (hOCR per "
          "page). Questions: is it the first edition; where do the Magna Carta documents fall and how far does their "
          "text differ from 1881; does Hammer's citation fit it; and is any part of the 1870 book (192,800 words, "
          "1,026,000 letters) a key for B1, B1 part 2 or B3, by word count or letter count, in English or Latin? "
          "Key length: each scan counts the book's own words or letters from a start; Beale's DoI numbering (1312) "
          "is not involved.\n"]
    L += section_part(sec, tx)
    L += ocr_part(ocr)
    L += design_part(fz)
    L += prereg_part(fz)
    L += result_part(real, rh)
    L += bands_part(fz, real)
    L += tail_part()
    M.RES_MD.write_text("\n".join(L) + "\n")
    M.jdump({"status": state, "sections": sec, "texts": tx, "ocr": ocr, "frozen": fz, "real": real,
             "real_heads_kept": rh, "ledger": "H266", "workstream": "M8.48"}, M.RES_JSON)


def _short(g):
    return GNAME[g].split(" (")[0]


def _pg(sec, copy, key):
    return (sec.get(copy, {}).get("pages", {}).get(key) or {}).get("page")


def landed(sec, ocr, fz, real, rh, tx):
    out = []
    tp = tx.get(PRIMARY, {}).get("title_page")
    if tp:
        out.append(
            "- **Title page and edition confirmed.** Both copies' title pages read *Select Charters and Other "
            "Illustrations of English Constitutional History from the Earliest Times to the Reign of Edward the "
            "First*, arranged and edited by William Stubbs, Oxford, Clarendon Press, M.DCCC.LXX (Munich adds "
            "'(1870)'), with no edition statement: the first edition. The Munich copy has the Clarendon Press "
            "catalog of January 1871 bound in at the end; it is left out of the text.")
    s1 = sec.get(PRIMARY)
    if s1:
        k = s1["keytexts"]
        out.append(
            f"- **Sections and Hammer's pages.** In 1870 the Articles of the Barons begin on p. "
            f"{_pg(sec, PRIMARY, 'Articles of the Barons: heading')} (Latin on p. "
            f"{_pg(sec, PRIMARY, chr(65) + 'rticles of the Barons: Latin ' + chr(39) + 'Ista sunt Capitula' + chr(39))}"
            f"), John's charter on p. {_pg(sec, PRIMARY, 'Great Charter 1215: heading')}, Henry III's charters of 1216 "
            f"on p. {_pg(sec, PRIMARY, 'First Charter of Henry III 1216: heading')}, 1217 on p. "
            f"{_pg(sec, PRIMARY, 'Second Charter of Henry III 1217: heading')} and 1225 on p. "
            f"{_pg(sec, PRIMARY, 'Third Charter of Henry III 1225: heading')} (both copies agree; 1881: 289, 296, "
            f"339, 344, 353). Hammer's pp. 284, 292 and 350 fall mid-Articles (art. 19-20), mid-charter (c. 26) and "
            f"in the writ of 1231 for assembling the county court before the judges itinerant, so his pages are not this edition's either. His counts fit it exactly: his first 363 "
            f"words of John's charter have {k['2']['letters_in_hammer_words']} letters here (his "
            f"{k['2']['hammer_letters']}; 1881 OCR 2301, 9th 2340 over the same stretch), his 344 words of the "
            f"Articles from '1. Post decessum' {k['4b']['letters_in_hammer_words']} (his {k['4b']['hammer_letters']}). "
            f"That fit says the wording is the same in every edition, not which edition he used.")
    if ocr:
        sv = ocr["sections_vs_1881"]
        out.append(
            "- **The 1870 text of the documents is the 1881 text.** Aligned word by word, the 1870 sections differ "
            "from M8.47's 1881 text by " + ", ".join(
                f"{100 * sv[f'{PRIMARY}|{n}']['h1']['r']:.1f}" for n, _, _ in M.SECS) +
            " offset changes per 100 words (Articles, John 1215, Henry III 1216, 1217, 1225); read word by word, "
            "every difference is an OCR misread (mostly the 1881 copy's: 'nee', 'earn', split words), the reading "
            "order of the two-column list of the twenty-five barons, a clause the two OCR runs place at the end of "
            "art. 45 or of art. 46 of the Articles, or the elision dash of Henry III's abbreviated articles "
            "('Custos-praedictum', read as a hyphen). No edition change in wording was found. Hammer's five keytext "
            "readings match the 1881 words except for OCR misreads ("
            + ", ".join(f"{k}: {v['same_words']}/{v['n']}" for k, v in sec.get("keytexts_vs_1881", {}).items())
            + " words identical).")
        po = ocr["pooled"]
        out.append(
            f"- **OCR error.** Vienna against Munich over the whole book: {100 * ocr['copies']['h1']['r']:.2f} word "
            f"events and {100 * ocr['copies']['letters']['r']:.3f} letter events per 100 (two scans of one edition; "
            f"the sum of both copies' error, which may understate it if both OCR runs share an engine's habits). "
            f"Against McKechnie's Latin (OCR plus edition drift): Vienna {100 * po[f'{PRIMARY}|h1']['r']:.2f} word "
            f"events per 100 words and {100 * po[f'{PRIMARY}|h1']['g']:.2f}% wrong initials, Munich "
            f"{100 * po[f'{SECOND}|h1']['r']:.2f} and {100 * po[f'{SECOND}|h1']['g']:.2f}%. These are the cleanest "
            f"Stubbs scans held (1881: 0.54 and 0.67%).")
    if fz and real:
        rows = []
        for g in GROUPS:
            b = real["copies"][PRIMARY][g]["best"]
            cross = [f for f in A_FAMS if b[f]["crosses"]]
            B = fz["bands_if_no_crossing"][g]
            if cross:
                rows.append(f"{_short(g)}: crossing in {', '.join(cross)} (see section 6)")
            else:
                rows.append(f"{_short(g)}: no family crosses; **{B['H258']}** (word-count keys found "
                            f"{_pc(B['word_key'])} of the time, {B['word_key_band']} for them; letter-count keys "
                            f"{_pc(B['letter_key'])}, {B['letter_key_band']})")
        out.append("- **H266, the 1870 book as a key: " +
                   ("a crossing; see section 6" if any("crossing" in r for r in rows) else "no key") + ".** " +
                   "; ".join(rows) + ". Coverage: the 1st edition's text (1870), title page to the end of the "
                   "glossary, every start, word counts under both hyphen conventions and letter counts, English and "
                   "Latin quadgram models, B2-like keys with Beale's numbering slips at this copy's measured OCR "
                   "error. Keys whose plaintext is Latin: planted Latin-plaintext keys are found " + ", ".join(
                       f"{_pc(fz['power'][g]['latin_word']['any'])} (words) and "
                       f"{_pc(fz['power'][g]['latin_letter']['any'])} (letters) for {g}" for g in GROUPS) +
                   " of the time.")
        BB = fz["bands_if_no_crossing"]
        any_proto = any(real["copies"][PRIMARY][g]["best"]["proto"]["crosses"] for g in GROUPS)
        hp = [f"{_short(g)} {_pc(BB[g]['hammer_protocol'])} ({BB[g]['H255_stubbs']})" for g in GROUPS]
        out.append(f"- **Hammer's three Stubbs keytexts are covered in this edition: "
                   f"{'a crossing (section 6)' if any_proto else 'no key'}.** All three documents are printed in "
                   f"1870 (the 1225 reissue in the same abbreviated form as later, 'as in M. C. 1217'); his Methods "
                   f"I-IV with his lags on his keytexts as printed in 1870, at his word counts (the 1225 text in two "
                   f"readings, the Articles from either opening), find nothing; planted keys, re-noised at this "
                   f"copy's OCR error, are found {', '.join(hp)} of the time (mean over keytexts and Methods I and "
                   f"III).")
        aw = [f"{_short(g)} {_pc(BB[g]['alpha_walk'])}" for g in GROUPS]
        any_a = any(real["copies"][PRIMARY][g]["best"]["alpha"]["crosses"] for g in GROUPS)
        tri = M.jload(M.OUT / "triage.json")
        if any_a and tri:
            cv = tri["copies"]
            out.append(f"- **Alphabet walks (construction source): one crossing, which fails the acceptance rule.** "
                       f"B1 part 2 read as B1[207:] reaches z {cv[PRIMARY]['w1']['z']:.2f} against its threshold "
                       f"{tri['threshold']:.2f} at word {cv[PRIMARY]['w1']['start']:,} of the Vienna text, in the Modus "
                       f"Tenendi Parliamentum (p. {cv[PRIMARY]['page'][1]}), a Latin prose document, tags clean. At the "
                       f"same passage the Munich copy gives {max(cv[SECOND]['w1']['z'], cv[SECOND]['ws']['z']):.2f} and "
                       f"the 1881 text {max(cv['1881']['w1']['z'], cv['1881']['ws']['z']):.2f} (M8.47's best walk start "
                       f"for B1 part 2 was this same passage, below its threshold), so it does not reproduce from a "
                       f"second copy (A5, required by B3); the held-out halves give z "
                       f"{cv[PRIMARY]['w1']['halves'][0]['z']:.1f} and {cv[PRIMARY]['w1']['halves'][1]['z']:.1f}, and "
                       f"the decode shows no alphabetical runs. It is the text's chance maximum for this target, just "
                       f"over the line in one scan: not a construction source. Planted walks found "
                       f"{', '.join(aw)} of the time, so the walk bands stay as frozen.")
        else:
            out.append(f"- **Alphabet walks (construction source): {'a crossing (section 6)' if any_a else 'none'}.** "
                       f"Planted walks found {', '.join(aw)} of the time.")
        if rh:
            hc = [f"{g} {f}" for g, v in rh["groups"].items() for f, x in v.items() if x["crosses"]]
            out.append(f"- **Running heads counted** (supplement, no band): the Vienna text with every page's running "
                       f"head kept, scored against the same thresholds: "
                       f"{'crossing in ' + ', '.join(hc) if hc else 'no family crosses'}.")
        out.append("- **Date (A6).** The first edition is of 1870: earlier than the pamphlet of 1885, not earlier "
                   "than 1822. With 1870 and 1881 both scanned and their Magna Carta text the same, the editions of "
                   "1874 and 1876 are unlikely to add anything there.")
    elif fz:
        out.append("- Thresholds and control power are frozen (section 5); the real pass has not run yet.")
    return out


def section_part(sec, tx):
    out = ["\n## 2. The two copies, the title page, the sections and Hammer's pages (step 1)\n"]
    if tx:
        out += ["| copy | source | page files | bytes | book (files) | running heads dropped | pages in the head "
                "chain | words (h1 / hs) | letters |", "|---|---|---|---|---|---|---|---|---|"]
        for c, v in tx.items():
            src = {"onb": "`data/raw/stubbs_early/row3/*.txt` (plain text)",
                   "bsb": "`data/raw/stubbs_early/row4/*.hocr` (hOCR)",
                   "onb_heads": "the Vienna files, running heads kept (supplement)"}[c]
            role = {"onb": " (primary)", "bsb": " (second copy, A5)", "onb_heads": ""}[c]
            out.append(f"| {CN[c]}{role} | {src} | {v['files']} | {v['bytes']:,} | {v['book_files'][0]}-"
                       f"{v['book_files'][1]} | {v['running_heads_dropped']} | {v['page_chain']} ({v['first_page']}-"
                       f"{v['last_page']}) | {v['words_h1']:,} / {v['words_hs']:,} | {v['letters']:,} |")
        out.append("\nThe clean text keeps the book from the title page to the last page of the glossary (p. 531): "
                   "binding, flyleaves, the libraries' stamp leaves, the end blanks and (Munich) the bound-in "
                   "publisher's catalog are left out; library stamps on kept pages are dropped (the Vienna "
                   "shelfmark '119091- B' on the title page). Each page's running head (its first block: page "
                   "number, part, title) is dropped; words hyphenated at a line end are joined, across pages too; "
                   "everything else is kept (footnotes, side notes, the contents and the glossary). The Vienna export "
                   "puts a space after every in-word hyphen ('well- defined'); a hyphen followed by a space and a "
                   "lower-case letter is read as in-word. Printed pages come from the heads (a chain of rising "
                   "numbers, M8.40's rule), one file per page.\n")
        for c in (PRIMARY, SECOND):
            t = tx[c].get("title_page")
            if t:
                out.append(f"*Title page, {CN[c]} (file {t['file']}):* {t['text']}  <!-- us-english: ok -->\n")
    if not sec:
        return out
    out += ["| document | page (Vienna) | page (Munich) | file (Vienna) | 1881 (M8.47) | 9th ed. (M8.40) | Hammer |",
            "|---|---|---|---|---|---|---|"]
    for k in sec[PRIMARY]["pages"]:
        out.append(f"| {k} | {_pg(sec, PRIMARY, k)} | {_pg(sec, SECOND, k)} | {sec[PRIMARY]['pages'][k]['file']} | "
                   f"{M.P1881.get(k, '')} | {M.P9TH.get(k, '')} | {M.M47.HAMMER_PAGE.get(k, '')} |")
    out.append("\nHammer cites p. 284 for the Articles, p. 292 for John's charter and p. 350 for the 1225 reissue. In "
               "the 1st edition p. 284 holds articles 19-20 of the Articles, p. 292 chapter 26 of John's charter and "
               "p. 350 the writ of 1231 for assembling the county court before the judges itinerant. His pages fit only the 9th edition.\n")
    m47 = (M.jload(M47_DIR / "sections.json") or {}).get("1881", {}).get("keytexts", {})
    out += ["| Hammer's line | reading | first words | Hammer's words | Hammer's letters | letters in his words "
            "(Vienna) | (Munich) | (1881, M8.47) | words to reach his letters (Vienna) | (Munich) |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for k in KEYTEXTS:
        v0, v1 = sec[PRIMARY]["keytexts"][k], sec[SECOND]["keytexts"][k]
        out.append(f"| {v0['line']} | {DESC[k]} | {v0['first_words']} | {v0['hammer_words']} | {v0['hammer_letters']} "
                   f"| {v0['letters_in_hammer_words']} | {v1['letters_in_hammer_words']} | "
                   f"{m47.get(k, {}).get('letters_in_hammer_words', '')} | {v0['words_to_hammer_letters']} | "
                   f"{v1['words_to_hammer_letters']} |")
    out += ["\nOver the same stretch of text as the 9th edition's first N words (the copy's words aligned with the "
            "9th's, M8.47's span fit):\n",
            "| keytext | Hammer's letters | 9th ed., first N words | Vienna, the same stretch | Munich, the same stretch |",
            "|---|---|---|---|---|"]
    for k in ("2", "4a", "4b"):
        f0, f1 = sec[PRIMARY]["span_fit"][k], sec[SECOND]["span_fit"][k]
        out.append(f"| {k} ({DESC[k]}) | {f0['hammer_letters']} | {f0['letters_9th']} | {f0['letters_here']} "
                   f"({f0['words_here_for_9th_words']} words) | {f1['letters_here']} ({f1['words_here_for_9th_words']} "
                   f"words) |")
    kv = sec.get("keytexts_vs_1881", {})
    if kv:
        out.append("\nHammer's keytexts, 1870 (Vienna) against 1881, word by word: " + "; ".join(
            f"{k} {v['same_words']}/{v['n']} identical" for k, v in kv.items()) + ". The differences are OCR "
            "misreads of one copy or the other ('nec'/'nee', 'eam'/'earn', 'venerabilium'/'ven rabilium', "
            "'HENRICUS'/'HENRICTJS', 'Linc R'/'Line K'); in reading 3b the 1881 OCR also reorders a line.\n")
    out.append("The 1225 reissue is printed in 1870 in the same abbreviated form as in 1881 and 1913 (the preamble "
               "cut 'HENRICUS Dei gratia.. et emendationem regni nostri (as in M. C. 1217)', the articles referred to "
               "the 1217 charter), so the reconstruction (3a) and the printed page (3b) are both kept, as in M8.40 "
               "and M8.47.\n")
    return out


def ocr_part(ocr):
    if not ocr:
        return []
    out = ["\n## 3. OCR error and edition drift (steps 1-2)\n",
           "Measured with `edition_drift`'s monotone aligner as in M8.40 and M8.47: an *event* is a change of the "
           "word (or letter) offset between two aligned runs; *g* is the share of words in same-offset gaps whose "
           "initial differs. Against McKechnie's Latin the rate is OCR error plus edition drift. Vienna against "
           "Munich is two scans of one edition, so it is the sum of both copies' OCR error.\n",
           "| comparison | words aligned | word events per 100 words (h1) | wrong initials (g) | letters aligned | "
           "letter events per 100 letters |", "|---|---|---|---|---|---|"]
    for k, v in ocr["charters"].items():
        c, n = k.split("|")
        out.append(f"| {CN[c]}: {n} vs McKechnie | {v['h1']['n']:,} | {100 * v['h1']['r']:.2f} | "
                   f"{100 * v['h1']['g']:.2f}% | {v['letters']['n']:,} | {100 * v['letters']['r']:.2f} |")
    po = ocr["pooled"]
    for c in (PRIMARY, SECOND):
        out.append(f"| {CN[c]}: both documents pooled | {po[f'{c}|h1']['n']:,} | {100 * po[f'{c}|h1']['r']:.2f} | "
                   f"{100 * po[f'{c}|h1']['g']:.2f}% | {po[f'{c}|letters']['n']:,} | "
                   f"{100 * po[f'{c}|letters']['r']:.2f} |")
    v = ocr["copies"]
    out.append(f"| Vienna vs Munich, whole book | {v['h1']['n']:,} | {100 * v['h1']['r']:.2f} | "
               f"{100 * v['h1']['g']:.2f}% | {v['letters']['n']:,} | {100 * v['letters']['r']:.3f} |")
    out.append("\nEvent sizes, Vienna vs Munich (words): " +
               ", ".join(f"{k}: {n}" for k, n in v["h1"]["size_mix"].items()) + ".\n")
    out += ["**Word-level drift from the 1881 text, section by section** (each 1870 section aligned with M8.47's "
            "clean 1881 text; the rates include both scans' OCR error):\n",
            "| section | words (Vienna / Munich / 1881) | Vienna vs 1881: word events per 100 (g) | Munich vs 1881 | "
            "Vienna vs Munich | Vienna vs 9th | Vienna vs 1881: letter events per 100 |",
            "|---|---|---|---|---|---|---|"]
    sv, sc, s9 = ocr["sections_vs_1881"], ocr["sections_copies"], ocr["sections_vs_9th"]
    for n, _, _ in M.SECS:
        a, b, c, d = sv[f"{PRIMARY}|{n}"], sv[f"{SECOND}|{n}"], sc[n], s9[f"{PRIMARY}|{n}"]
        out.append(f"| {n} | {a['words_a']:,} / {b['words_a']:,} / {a['words_b']:,} | {100 * a['h1']['r']:.2f} "
                   f"({100 * a['h1']['g']:.1f}%) | {100 * b['h1']['r']:.2f} | {100 * c['h1']['r']:.2f} | "
                   f"{100 * d['h1']['r']:.2f} | {100 * a['letters']['r']:.2f} |")
    w = ocr["whole_vs_1881"]
    out.append(f"\nWhole book, Vienna 1870 against 1881: {w['words_a']:,} against {w['words_b']:,} words, "
               f"{100 * w['h1']['in_runs']:.1f}% of the 1870 words in aligned runs, {100 * w['h1']['r']:.2f} offset "
               f"changes per 100 words; the 4th edition added about 9,800 words (new documents and notes) to a book "
               f"otherwise kept.\n")
    out.append("Read word by word (`data/derived/stubbs_1870/section_diffs.json`), the section differences are OCR "
               "(the 1881 copy's 'nee', 'tune', 'earn', 'ilium', split words; a few of the 1870 copies' own), and "
               "three things that are not wording: (i) the list of the twenty-five barons after John's charter is "
               "printed in two columns, which the 1881 OCR reads across and the 1870 OCR reads down; (ii) the "
               "clause 'nisi aliter esse debeat per cartas quas rex habet, per judicium archiepiscopi et aliorum "
               "quos secum vocare voluerit' stands at the end of art. 45 of the Articles in the Vienna text and of "
               "art. 46 in the Munich and 1881 texts (it is printed against both articles; the OCR runs place it "
               "differently); (iii) the elision dash of Henry III's abbreviated articles ('4. Custos — praedictum "
               "est.') is read by both 1870 OCR runs as a hyphen, so 'Custos-praedictum' is one word in the h1 "
               "count and two in hs. No change of wording between 1870 and 1881 was found in the five documents.\n")
    out.append(f"**Primary copy.** Vienna, as the brief fixes. Munich is the second copy for acceptance rule A5; its "
               f"word error against McKechnie is a little lower ({100 * po[f'{SECOND}|h1']['r']:.2f} vs "
               f"{100 * po[f'{PRIMARY}|h1']['r']:.2f} events per 100 words), and the two texts differ by "
               f"{100 * v['h1']['r']:.2f} word events per 100 words.\n")
    return out


def design_part(fz):
    out = ["\n## 4. Design (steps 3-4)\n",
           "M8.47's design and code, unchanged (`beale/m847_stubbs_early.py` and through it `beale/m840_stubbs.py`, "
           "imported; their paths and copies rebound to this workstream's files): four decipherment families with "
           "the OCR-tolerant matcher on words and letters, the two word streams pooled for the matcher's null, "
           "keys planted at the primary copy's own rate against McKechnie. New here: the text builder for page "
           "files (section 2), the section finder loosened for three patterns of this OCR (section 8), one "
           "sensitivity control arm and one supplementary scored text.\n",
           "**Targets.** B1 (520 numbers, largest 2,906), B1 part 2 = `B1[206:]` (314), with `B1[207:]` (313) in the "
           "same family as a boundary check, and B3 (618, largest 975); B1 also as its 509 numbers <= 1312, and B1 "
           "part 1 (`B1[:206]`) by the alphabet-walk detector.\n",
           "**Families (per cipher).** Four decipherment families, each at alpha = 0.01 / 4 (family-wise 0.01 per "
           "cipher):\n"]
    for f in A_FAMS:
        out.append(f"- *{f}*: {FNAME[f]}.")
    out.append(f"- and one construction-source family at alpha = 0.01 (claim type B): {FNAME['alpha']}.\n")
    out.append("Statistics, null and controls as M8.47 section 4: slides are `m6_keysearch.slide_scores` z over every "
               "start; the matcher is `newspapers.issue_scan` (M8.8's rz, GPD tail, (alpha/4)/K per candidate); "
               "Hammer's protocol is `m838_h255.protocol_scores` with z against 100 shuffles per cell. Null: 300 "
               "shuffles per cipher through every cell of the slide, section, protocol and alpha families (threshold "
               "= max of the empirical quantile and a Gumbel fit at 1 - alpha) and 8 shuffles per cipher and stream "
               "for the matcher. Planted controls: B2-like keys with Beale's numbering slips (DoI rate), keyed at a "
               "random start of the Vienna text, the stream re-noised at the measured rate; natural controls keyed on "
               "McKechnie's clean 1215 text and scanned on the Vienna text; protocol controls on each keytext "
               "re-noised; walk controls. The shuffles and plants use M8.40's seed strings, so they are the same "
               "draws laid on a different book.\n")
    if fz:
        R = fz["rates"]
        lh = None
        for g in GROUPS:
            for rec in S40.jl(M.OUT / f"controls_{g}.jsonl"):
                if rec["arm"] == "letter_hi":
                    lh = rec.get("rate")
        out.append(f"**Rates used** (M8.40's rule): words h1 r = {100 * R['h1']['r']:.2f} events per 100 words, "
                   f"g = {100 * R['h1']['g']:.2f}% (Vienna against McKechnie); letters r = "
                   f"{100 * R['letters']['r']:.3f}, g = {100 * R['letters']['g']:.3f}% (Vienna vs Munich); the "
                   f"rule's sensitivity arm at the copy-vs-copy word rate is here r = {100 * R['hi']['r']:.2f}, "
                   f"below the main rate, so it is not a stress test. Because the copy-vs-copy letter rate is very "
                   f"low and could understate the error if the two OCR runs share habits, a sensitivity arm "
                   f"'letter_hi' re-noises letter keys at the Vienna text's letter rate against the 1881 text over "
                   f"the five sections" + (f" (r = {100 * lh['r']:.2f}, g = {100 * lh['g']:.2f}%)" if lh else "") +
                   ", an upper bound (it includes the 1881 copy's own error). It is reported, not used for the band.\n")
    out.append("**Supplement: running heads counted.** The Vienna text with each page's running head kept (page "
               "number, part and title words; 194,500 words) is scored in the real pass with every family against "
               "the same thresholds. It has no controls of its own and gets no band; a crossing there would go "
               "through the acceptance rule like any other.\n")
    out.append("**Decision rules.** A *crossing* is any family's best score at or above its frozen threshold on the "
               "Vienna text; it goes through `results/acceptance_rule.md` A1-A7 (the Munich copy serves A5) and is "
               "reported whatever happens. If no decipherment family crosses for a cipher, its H266 band is the "
               "weaker of the word-count power (slide, matcher or section) and the letter-count power (main arms); "
               "Hammer's own keytexts by the protocol's mean power over keytexts x Methods I and III; alphabet walks "
               "by the walk controls. Bands: closed >= 0.80, evidence against 0.50-0.80, too weak to decide < 0.50.\n")
    return out


def _range(fz47, fam):
    try:
        v = [fz47["thresholds"][g][fam]["thr"] for g in GROUPS]
        return f"{min(v):.2f}-{max(v):.2f}"
    except (KeyError, TypeError):
        return "n/a"


def prereg_part(fz):
    if not fz:
        return ["\n## 5. Pre-registration\n", "Not yet frozen.\n"]
    out = ["\n## 5. Pre-registration\n",
           f"Written {fz['frozen_at']} from `data/derived/stubbs_1870/frozen.json`, from nulls and planted controls "
           f"only, before any score of B1, B1 part 2 or B3 against the 1870 text (either copy), and committed before "
           f"the real pass (`M8.48: threshold and control power frozen before the real Stubbs 1870 pass`).\n",
           "**Thresholds** (z for slides, sections, protocol and alpha; rz for the matcher):\n",
           "| family | alpha | " + " | ".join(GNAME[g] for g in GROUPS) + " |", "|---|---|" + "---|" * len(GROUPS)]
    for f in A_FAMS + ("alpha",):
        cells = []
        for g in GROUPS:
            t = fz["thresholds"][g][f]
            if f != "matcher":
                cells.append(f"**{t['thr']:.2f}** (empirical {t['empirical']:.2f}, Gumbel {t['gumbel']:.2f}; "
                             f"null median {t['median']:.2f})")
            else:
                cells.append(" / ".join(f"**{t['by_stream'][st]:.2f}**" for st in MATCH_ST) +
                             " (w1 / ws / letters; GPD point " +
                             " / ".join(f"{t['gpd'][st]['T_point']:.2f}" for st in MATCH_ST) + f"; K = {t['K']:,})")
        a = fz["alpha_per_a_family"] if f != "alpha" else fz["alpha"]
        out.append(f"| {FNAME[f]} | {a:g} | " + " | ".join(cells) + " |")
    f47 = M.jload(M47_DIR / "frozen.json")
    if f47:
        out.append("\nFor comparison, M8.47's frozen thresholds on the 1881 edition were " +
                   ", ".join(f"{_range(f47, f)} ({n})" for f, n in (("slide", "slides"), ("sec", "sections"),
                                                                     ("proto", "protocol"), ("alpha", "alpha"))) +
                   ".\n")
    out += ["**Power** (share of planted keys found; by the pipeline as a whole, then by family: slide / matcher / "
            "section):\n", "| control | " + " | ".join(GNAME[g] for g in GROUPS) + " |",
            "|---|" + "---|" * len(GROUPS)]
    for arm in ARM_NAME:
        cells = []
        for g in GROUPS:
            P = fz["power"][g].get(arm)
            if not P or not P.get("n"):
                cells.append("n/a" + (f" ({P['note']})" if P and P.get("note") else ""))
            elif arm == "walk":
                cells.append(f"**{_pc(P['any'])}** (n = {P['n']}; median z {P['median_z']:.2f})")
            else:
                cells.append(f"**{_pc(P['any'])}** ({_pc(P['slide'])} / {_pc(P['matcher'])} / {_pc(P['sec'])}; "
                             f"n = {P['n']})")
        out.append(f"| {ARM_NAME[arm]} | " + " | ".join(cells) + " |")
    out.append("| Hammer's protocol, mean (min) over keytexts x Methods I, III | " + " | ".join(
        f"**{_pc(fz['power'][g]['proto']['mean'])}** ({_pc(fz['power'][g]['proto']['min'])})" for g in GROUPS) + " |")
    mf = []
    for g in GROUPS:
        rows = fz["power"][g].get("mfull", {}).get("rows", [])
        mf += [f"{g}: full {r['full_zref_near']:.2f} vs {r['m_zref']:.2f}" for r in rows
               if r.get("full_zref_near") is not None and r.get("m_zref") is not None]
    if mf:
        out.append(f"\nThe matcher's power uses the refinement of the candidates a full scan would refine near the "
                   f"true start; full scans of planted keys check it (refined z near the truth, full scan vs "
                   f"shortcut): {'; '.join(mf)}.\n")
    out += ["\n**Bands if no family crosses:**\n",
            "| cipher | word-count keys | letter-count keys | H266 band | Hammer's Stubbs keytexts (1870) | "
            "alphabet walks |", "|---|---|---|---|---|---|"]
    for g in GROUPS:
        B = fz["bands_if_no_crossing"][g]
        out.append(f"| {GNAME[g]} | {_pc(B['word_key'])} | {_pc(B['letter_key'])} | {B['H258']} | "
                   f"{B['H255_stubbs']} ({_pc(B['hammer_protocol'])}) | {B['alpha_band']} ({_pc(B['alpha_walk'])}) |")
    out.append("\n(The column 'H266 band' is computed by M8.40's `bands`, whose key is named for its own ledger "
               "row, H258.)\n")
    return out


def result_part(real, rh):
    if not real:
        return []
    out = ["\n## 6. Result (the real pass)\n", f"Scored {real['scored_at']}, after the freeze commit.\n",
           "| cipher | family | best score | threshold | crosses | where |", "|---|---|---|---|---|---|"]
    for copy in (PRIMARY, SECOND):
        if copy == SECOND:
            out += ["\nSecond copy (Munich; for A5 only, against the same thresholds):\n",
                    "| cipher | family | best score | threshold | crosses | where |", "|---|---|---|---|---|---|"]
        for g in GROUPS:
            for f in A_FAMS + ("alpha",):
                b = real["copies"][copy][g]["best"][f]
                where = b["cell"].replace("|", " ") + (f", start {b['start']}" if "start" in b else "")
                out.append(f"| {_short(g)} | {f} | {b['z']:.2f} | {b['thr']:.2f} | "
                           f"{'**yes**' if b['crosses'] else 'no'} | {where} |")
    if rh:
        out += [f"\nSupplement: the Vienna text with running heads kept (scored {rh['scored_at']}; no band):\n",
                "| cipher | " + " | ".join(A_FAMS + ("alpha",)) + " |", "|---|" + "---|" * (len(A_FAMS) + 1)]
        for g, v in rh["groups"].items():
            out.append(f"| {_short(g)} | " + " | ".join(
                f"{v[f]['z']:.2f} / {v[f]['thr']:.2f}{' **yes**' if v[f]['crosses'] else ''}"
                for f in A_FAMS + ("alpha",)) + " |")
        out.append("\n(best score / threshold; the matcher column gives the stream nearest its threshold.)")
    out.append("\nBest decodes on the Vienna text (first 60 letters; triage tags where the stream is words):\n")
    for g in GROUPS:
        for f in ("slide", "sec", "alpha"):
            b = real["copies"][PRIMARY][g]["best"][f]
            tags = {k: b[k] for k in ("decode_ioc", "cap_density", "index_like", "likely_artifact") if k in b}
            out.append(f"- {g} {f} ({b['cell'].replace('|', ' ')}, z {b['z']:.2f}): `{b['decode'][:60]}` "
                       f"{tags if tags else ''}")
    cross = [(g, f) for g in GROUPS for f in A_FAMS + ("alpha",) if real["copies"][PRIMARY][g]["best"][f]["crosses"]]
    tri = M.jload(M.OUT / "triage.json")
    if cross == [("B1p2", "alpha")] and tri:
        cv = tri["copies"]
        b = real["copies"][PRIMARY]["B1p2"]["best"]["alpha"]
        out += ["\n**Acceptance rule: the one crossing.** The alphabet-walk family for B1 part 2 crosses on the Vienna "
                f"text: {b['cell'].replace('|', ' ')}, start {b['start']:,}, z {b['z']:.3f} against the frozen "
                f"{tri['threshold']:.3f}. It is a construction-source claim (type B), so it is taken through B1-B3 "
                "(`beale/m848_stubbs_1870.py triage`, `data/derived/stubbs_1870/triage.json`):\n",
                f"- *B1 (detection)*: passes, by {b['z'] - tri['threshold']:.3f}; the rule's example level for a walk "
                "(z >= 7.0) is not reached.",
                f"- *Tags (A4)*: decode_ioc {b['decode_ioc']}, index_like {b['index_like']}, cap_density "
                f"{b['cap_density']}: all within limits. *Span (A4)*: the key span starts at 'ipsi diligenter, "
                f"studiose et corditer laborent' in the Modus Tenendi Parliamentum (p. {cv[PRIMARY]['page'][1]}, file "
                f"{cv[PRIMARY]['page'][0]}), Latin prose, not a list: passes.",
                f"- *By eye*: the decode (`{b['decode'][:60]}`) shows no alphabetical runs of the kind B1 part 1 "
                "shows under the DoI.",
                "- *Held-out halves* (the walk statistic at the same start for each half of the 313 numbers, z over "
                "all prose starts): " + "; ".join(
                    f"{CN.get(c, c)} {st} {v['halves'][0]['z']:.2f} / {v['halves'][1]['z']:.2f}"
                    for c, r in cv.items() for st, v in r.items() if st in ("w1", "ws")) + ". Neither half stands out "
                "on its own.",
                "- *A5 (second copy)*, required by B3: at the same passage (best start within 12 words) the Munich copy "
                f"gives z {cv[SECOND]['w1']['z']:.2f} (h1) and {cv[SECOND]['ws']['z']:.2f} (hs), and M8.47's 1881 text "
                f"{cv['1881']['w1']['z']:.2f} and {cv['1881']['ws']['z']:.2f}, all below the threshold. **Fails.**",
                "- *B2 (beats the DoI)*: not run; B3 has already failed, and every condition must hold.\n",
                "The passage is this target's highest walk score in all three scans (M8.47's best B1 part 2 walk start, "
                "5.39, was the same place in the 1881 text): a property of the text against these numbers, which the "
                "family threshold is set to absorb, crossing by 0.03 in one scan only. **Logged as a crossing that "
                "fails B3 (A5); not a construction source.** For the ledger: it reached the triage, so the "
                "coordinator logs it with the row.\n"]
        return out
    out.append("\n**Acceptance rule.** " + (
        "No family crosses its threshold on the Vienna text, so no claim goes to `results/acceptance_rule.md`; the "
        "Munich copy (A5) is reported for completeness and crosses nowhere either." if not cross and not any(
            real["copies"][SECOND][g]["best"][f]["crosses"] for g in GROUPS for f in A_FAMS + ("alpha",))
        else "Crossings: " + ", ".join(f"{g} {f}" for g, f in cross) + "; see the triage below."))
    return out


def bands_part(fz, real):
    if not (fz and real):
        return []
    out = ["\n## 7. Band per cipher\n",
           "| cipher | H266: Stubbs 1st ed. (1870) as a key | word-count keys | letter-count keys | Hammer's Stubbs "
           "keytexts in the 1870 text | alphabet walk (construction source) |", "|---|---|---|---|---|---|"]
    for g in GROUPS:
        B = fz["bands_if_no_crossing"][g]
        b = real["copies"][PRIMARY][g]["best"]
        h = "crossing: see the acceptance-rule triage" if any(b[f]["crosses"] for f in A_FAMS) else \
            f"no key; **{B['H258']}** (word {_pc(B['word_key'])}, letter {_pc(B['letter_key'])})"
        p = "crossing" if b["proto"]["crosses"] else f"no key; **{B['H255_stubbs']}** ({_pc(B['hammer_protocol'])})"
        a = (f"crossing that fails B3 (A5); no walk; **{B['alpha_band']}** ({_pc(B['alpha_walk'])})"
             if b["alpha"]["crosses"] else f"no walk; **{B['alpha_band']}** ({_pc(B['alpha_walk'])})")
        out.append(f"| {GNAME[g]} | {h} | {B['word_key_band']} ({_pc(B['word_key'])}) | {B['letter_key_band']} "
                   f"({_pc(B['letter_key'])}) | {p} | {a} |")
    order = ["too weak to decide", "evidence against", "closed"]
    low = min((fz["bands_if_no_crossing"][g]["H258"] for g in GROUPS), key=order.index)
    out.append(f"\nRow status for H266 (the lowest band over the ciphers): **{low}**.\n")
    out.append("**Coverage.** Text: Stubbs, *Select Charters*, 1st edition (Oxford 1870), title page to the end of the "
               "glossary, in the Austrian National Library copy (Z25954000X; the Bavarian State Library copy "
               "bsb11002020 as second copy): every start, word counts with hyphenated words as one and as two words, "
               "letter counts, English and Latin quadgram models; Hammer's three keytexts in five readings under his "
               "protocol; as a supplement, the same text with running heads counted. Not covered: the 2nd and 3rd "
               "editions (1874, 1876) except where their text is the same; keys counted with side notes or line "
               "numbers dropped, or with the contents and glossary left out; codes other than a book cipher.\n")
    return out


def tail_part():
    out = ["\n## 8. Deviations (from the brief and from M8.47)\n",
           "- *Text builder* (2026-12-06, before any null): the inputs are page files, so M8.40's djvu builder is "
           "replaced by one that reads plain text (Vienna) and hOCR (Munich), keeps the title page to the end of the "
           "glossary, drops stamps and each page's first block when it is a running head, joins line-end hyphens "
           "across lines and pages, and reads 'X- y' (Vienna's export) as an in-word hyphen. The page map comes from "
           "one file per page instead of interpolation in line numbers.",
           "- *Munich copy cut at the publisher's catalog* (2026-12-06, before any null): 32 pages of the Clarendon "
           "Press catalog (January 1871) bound in after the glossary are left out, so both copies cover the same "
           "book.",
           "- *Section finder* (2026-12-06, before any null): M8.47's finder with three patterns loosened for this "
           "OCR ('HENRICUS Dei gratia.. et' or 'Dei gratia et' for the elided 1225 preamble; 'Angliae, in "
           "perpetuum.'; 'nono .-'); the section family's ranges are defined as in M8.40 and M8.47. M8.47's own "
           "texts (1881, 9th) still use M8.47's finder.",
           "- *Sensitivity arm 'letter_hi'* (2026-12-06, before any null): letter keys re-noised at the Vienna "
           "text's letter rate against 1881 (an upper bound), because the copy-vs-copy letter rate of the frozen rule "
           "is very low; reported, not used for the band.",
           "- *Supplementary scored text* (2026-12-06, before any null): the Vienna text with running heads kept, "
           "as the brief asks for that variant; scored against the same thresholds, no band.",
           "- *Sensitivity arm 'word_hi'* (noted, not changed): M8.40's rule plants it at the copy-vs-copy word rate, "
           "here below the main rate, so it is not a stress test.",
           "- *Seeds*: the shuffles and planted keys reuse M8.40's seed strings (as M8.47 did).",
           "- *Triage of the crossing* (2026-12-06, after the real pass; analysis, not a design change): "
           "`m848_stubbs_1870.py triage` scores the walk statistic at the crossing's passage in the Munich copy and in "
           "M8.47's 1881 text and on each half of the numbers, as the acceptance rule asks; no threshold or band moved.",
           "- *Workers*: the controls for B1 run in the first worker after the matcher null, those for B3 and B1 part "
           "2 in the second, so no arm runs twice."]
    out += ["\n## 9. What would change the verdict\n",
            "- The 2nd or 3rd edition (1874, 1876), not held online; given 1870 = 1881 in the Magna Carta text, "
            "likely only through their other documents and notes.",
            "- A matcher with letter-level events, or more letter-count power by a cleaner model, where a band is "
            "short of closed.",
            "- A key counted with a convention not tried (side notes or footnote numbers counted separately; Roman "
            "numerals as words)."]
    out += ["\n## Files\n",
            "- Code: `beale/m848_stubbs_1870.py`, `beale/m848_report.py`, `beale/m848_run.sh` (imports "
            "`beale/m847_stubbs_early.py` and `beale/m840_stubbs.py`).",
            "- Data: `data/derived/stubbs_1870/` (`texts/` with page maps, `sections.json`, `ocr.json`, "
            "`section_diffs.json`, `null_*.jsonl`, `mnull/`, `controls_*.jsonl`, `proto_ref_*.npz`, `frozen.json`, "
            "`real.json`, `real_heads.json`, `run.log`).",
            "- Rebuild: `.venv/bin/python -I beale/m848_stubbs_1870.py texts`, `sections`, `ocr`, `diffs`; "
            "`beale/m848_run.sh` (NUMBA_NUM_THREADS=2, two processes); `freeze`; commit; `score`; `report`."]
    return out
