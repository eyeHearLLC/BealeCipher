"""M8.47 report writer: results/stubbs_early.{md,json} from data/derived/stubbs_early/.  us-english: ok

Called by beale/m847_stubbs_early.py (freeze, score, report). Reads only derived files.
"""
from beale import m840_stubbs as S40
from beale import m847_stubbs_early as M

GROUPS, A_FAMS, MATCH_ST, KEYTEXTS = S40.GROUPS, S40.A_FAMS, S40.MATCH_ST, S40.KEYTEXTS
PRIMARY, SECOND = M.PRIMARY, M.SECOND
GNAME = S40.GNAME
FNAME = dict(S40.FNAME)
FNAME["sec"] = ("slides with starts in the Magna Carta sections (1881 pp. 290-306, the Articles and John's charter; "
                "pp. 340-354, Henry III's reissues 1216-1225)")
FNAME["proto"] = "Hammer's protocol on his three Stubbs keytexts as printed in 1881 (Methods I-IV, his lags)"
ARM_NAME = dict(S40.ARM_NAME)
ARM_NAME["sec_word"] = "word count, start in the Magna Carta sections"
ARM_NAME["natural_word"] = "natural: keyed on McKechnie's 1215 text, scanned on the 1881 book (words)"
_pc = S40._pc
DESC = {"2": "John 1215, preamble and text", "4a": "Articles, from 'Ista sunt Capitula'",
        "4b": "Articles, heading sentence omitted, from '1. Post decessum'",
        "3a": "Henry 1225, reconstructed (Stubbs's 1217 preamble, McKechnie's 1217 articles)",
        "3b": "Henry 1225 as printed on pp. 353-354 (abbreviated)"}


def write_report():
    sec = M.jload(M.OUT / "sections.json") or {}
    ocr = M.jload(M.OUT / "ocr.json") or {}
    fz = M.jload(M.FROZEN)
    real = M.jload(M.OUT / "real.json")
    tx = M.jload(M.TEXTS / "texts.json") or {}
    state = "done" if real else ("thresholds and control power frozen; real pass not yet run" if fz else "design")
    L = ["# Stubbs's *Select Charters*, 4th edition (1881), as a key (M8.47; ledger H265)  <!-- us-english: ok -->\n",
         f"Status: {state} (2026-12-06)\n", "## Where we landed\n"]
    L += landed(sec, ocr, fz, real)
    L += ["\n## 1. Question\n",
          "M8.40 (H258) scanned the 9th edition of Stubbs's *Select Charters* (1913, revised by H. W. C. Davis) and "
          "found Hammer's pages and counts fit it; but that text is not one Beale could have used (acceptance rule "
          "A6). The Internet Archive holds one edition earlier than 1885, the 4th (Oxford 1881), and the 6th (1888); "
          "both were fetched (catalog S75). Questions: where do the Magna Carta documents fall in "
          "the 1881 book and does Hammer's citation fit it; how far does its text of those documents differ from "
          "the 9th edition's; and is any part of the 1881 book (202,600 words, 1,071,000 letters) a key for B1, "
          "B1 part 2 or B3, by word count or letter count, in English or Latin? Key length: each scan counts the "
          "book's own words or letters from a start; Beale's DoI numbering (1312) is not involved.\n"]
    L += section_part(sec, tx)
    L += ocr_part(ocr)
    L += design_part(fz)
    L += prereg_part(fz)
    L += result_part(real)
    L += bands_part(fz, real)
    L += tail_part()
    M.RES_MD.write_text("\n".join(L) + "\n")
    M.jdump({"status": state, "sections": sec, "texts": tx, "ocr": ocr, "frozen": fz, "real": real,
             "ledger": "H265", "workstream": "M8.47"}, M.RES_JSON)


def _short(g):
    return GNAME[g].split(" (")[0]


def landed(sec, ocr, fz, real):
    out = []
    s1 = sec.get(PRIMARY)
    if s1:
        pg = s1["pages"]
        sf = s1["span_fit"]
        pa = pg["Articles of the Barons: heading"]["page"]
        pj = pg["Great Charter 1215: Latin 'JOHANNES Dei gratia'"]["page"]
        ph = pg["Third Charter of Henry III 1225: Latin 'HENRICUS Dei gratia'"]["page"]
        out.append(
            "- **Hammer's pages do not fit the 1881 edition.** In the 4th edition (and the 6th, which keeps its "
            f"pages) the Articles of the Barons begin on p. {pa}, John's charter on p. {pj} and Henry III's 1225 "
            f"reissue on p. {ph}, against Hammer's 284, 292 and 350, which fit the 9th. His letter counts cannot "
            f"tell the editions apart: over the same stretch of John's charter the 1881 text has "
            f"{sf['2']['letters_here']} letters and the 9th {sf['2']['letters_9th']} (his "
            f"{sf['2']['hammer_letters']}); the Articles {sf['4b']['letters_here']} and {sf['4b']['letters_9th']} "
            f"(his {sf['4b']['hammer_letters']}). So Hammer keyed a later printing, paged like the 9th; the "
            "wording of his documents is in the 1881 text all the same.")
    if ocr:
        sv = ocr["sections_vs_9th"]
        out.append(
            "- **The 1881 text of the documents is the 9th's text, to within a few words.** Aligned word by word, "
            "the 1881 sections differ from the 9th edition's by " + ", ".join(
                f"{100 * sv[f'{PRIMARY}|{n}']['h1']['r']:.1f}" for n, _, _ in M.SECS) +
            " offset changes per 100 words (Articles, John 1215, Henry III 1216, 1217, 1225), about the level of "
            "two OCR runs; the edition's own changes are a handful: Davis restored some words to the Articles "
            "('nisi aliter esse debeat', 'habet per judicium', 'per cartas quas rex ...') and spelled out an "
            "abbreviated name and modernized a spelling in John's charter ('Penbrok' > 'Penbrociae', 'optinuimus' > "
            "'obtinuimus'), and the 1881 "
            "Articles cite Blackstone's *Charters* where the 9th cites the *Statutes of the Realm*.")
        po = ocr["pooled"]
        out.append(
            f"- **OCR error.** Against McKechnie's clean Latin of the 1215 charter and the Articles, the 1881 copy "
            f"shifts the word count {100 * po[f'{PRIMARY}|h1']['r']:.2f} times per 100 words and misreads "
            f"{100 * po[f'{PRIMARY}|h1']['g']:.2f}% of initials (OCR and edition drift together); the 1888 copy "
            f"{100 * po[f'{SECOND}|h1']['r']:.2f} and {100 * po[f'{SECOND}|h1']['g']:.2f}%. The two copies differ "
            f"from each other by {100 * ocr['copies']['h1']['r']:.2f} word events and "
            f"{100 * ocr['copies']['letters']['r']:.2f} letter events per 100.")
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
        out.append("- **H265, the 1881 book as a key: " +
                   ("a crossing; see section 6" if any("crossing" in r for r in rows) else "no key") + ".** " +
                   "; ".join(rows) + ". Coverage: the 4th edition's text (1881), every start, word counts under both "
                   "hyphen conventions and letter counts, English and Latin quadgram models, B2-like keys with "
                   "Beale's numbering slips at this copy's measured OCR error. Keys whose plaintext is Latin: "
                   "planted Latin-plaintext keys are found " + ", ".join(
                       f"{_pc(fz['power'][g]['latin_word']['any'])} (words) and "
                       f"{_pc(fz['power'][g]['latin_letter']['any'])} (letters) for {g}" for g in GROUPS) +
                   " of the time.")
        BB = fz["bands_if_no_crossing"]
        any_proto = any(real["copies"][PRIMARY][g]["best"]["proto"]["crosses"] for g in GROUPS)
        hp = [f"{_short(g)} {_pc(BB[g]['hammer_protocol'])} ({BB[g]['H255_stubbs']})" for g in GROUPS]
        out.append(f"- **Hammer's Stubbs keytexts in a pre-1885 text: {'a crossing (section 6)' if any_proto else 'no key'}"
                   f".** His Methods I-IV with his lags on his three keytexts as printed in 1881, at his word counts "
                   f"(the 1225 text in two readings, the Articles from either opening), find nothing; planted keys, "
                   f"re-noised at this copy's OCR error, are found {', '.join(hp)} of the time (mean over keytexts "
                   f"and Methods I and III). So his Stubbs keytexts are now covered in a text Beale could have held, "
                   f"at the bands given; the 1225 text is the same abbreviated page in 1881 as in 1913, so the "
                   f"reconstruction (3a) is again the nearest reading of what he keyed.")
        aw = [f"{_short(g)} {_pc(BB[g]['alpha_walk'])}" for g in GROUPS]
        any_a = any(real["copies"][PRIMARY][g]["best"]["alpha"]["crosses"] for g in GROUPS)
        out.append(f"- **Alphabet walks (construction source): {'a crossing (section 6)' if any_a else 'none'}.** "
                   f"Planted walks found {', '.join(aw)} of the time.")
        out.append("- **Date (A6).** The 4th edition is of 1881, earlier than the pamphlet of 1885; Stubbs's first "
                   "edition is of 1870. Editions 1-3 (1870, 1874, 1876) are not held; the 1881 text of the Magna "
                   "Carta documents is the 9th's to within a few words, so they are unlikely to differ much there.")
    elif fz:
        out.append("- Thresholds and control power are frozen (section 5); the real pass has not run yet.")
    return out


def section_part(sec, tx):
    out = ["\n## 2. The two copies, the sections and Hammer's pages (step 1)\n"]
    if tx:
        out += ["| copy | file | bytes | running heads dropped | pages read from heads | words (h1 / hs) | letters |",
                "|---|---|---|---|---|---|---|"]
        for c, v in tx.items():
            out.append(f"| {c}, {M.EDITION[c]}{' (primary)' if c == PRIMARY else ' (second copy, A5)'} | "
                       f"`{M.RAW[c].name}` | {v['bytes']:,} | {v['running_heads_dropped']} | {v['page_chain']} "
                       f"({v['first_page']}-{v['last_page']}) | {v['words_h1']:,} / {v['words_hs']:,} | "
                       f"{v['letters']:,} |")
        out.append("\nThe clean text is built as in M8.40: running heads dropped, words hyphenated at a line end "
                   "joined, everything else kept (footnotes included). Pages are read from the running heads and "
                   "interpolated where a head is missing or misread; in the 1888 copy fewer heads are read, so its "
                   "pages lean more on the interpolation, but both copies give the pages of the table of contents.\n")
    if not sec:
        return out
    out += ["| document | " + " | ".join(f"page ({c})" for c in sec) + " | contents page (1881) | 9th ed. "
            "(M8.40) | Hammer |", "|---|" + "---|" * (len(sec) + 3)]
    ninth = {"Articles of the Barons: heading": 284, "Articles of the Barons: Latin 'Ista sunt Capitula'": 285,
             "Great Charter 1215: heading": 291, "Great Charter 1215: Latin 'JOHANNES Dei gratia'": 292,
             "Second Charter of Henry III 1217: Latin": 344,
             "Third Charter of Henry III 1225: heading": 349,
             "Third Charter of Henry III 1225: Latin 'HENRICUS Dei gratia'": 350}
    cont = sec[PRIMARY]["contents"]
    cmap = {"Articles of the Barons: heading": cont.get("Articles of the Barons"),
            "Great Charter 1215: heading": cont.get("Great Charter of Liberties"),
            "First Charter of Henry III 1216: heading": "339 ('33*9')",
            "Second Charter of Henry III 1217: heading": cont.get("Second Charter of Henry III"),
            "Third Charter of Henry III 1225: heading": cont.get("Third Charter of Henry III")}
    for k in sec[PRIMARY]["pages"]:
        out.append(f"| {k} | " + " | ".join(str(sec[c]["pages"][k]["page"]) for c in sec) +
                   f" | {cmap.get(k) or ''} | {ninth.get(k, '')} | {M.HAMMER_PAGE.get(k, '')} |")
    out.append("\nHammer cites p. 284 for the Articles, p. 292 for John's charter and p. 350 for the 1225 reissue. "
               "In the 4th edition those pages hold John's writ of 1207 for the assessment of the thirteenth, "
               "article 17 of the Articles, and the Charter of the Forest (1217); the documents fall on pp. 289, 296 "
               "and 353. The "
               "6th edition of 1888 keeps the 4th's pagination. Hammer's pages are the 9th edition's.\n")
    out += ["| Hammer's line | reading | first words | Hammer's words | Hammer's letters | " +
            " | ".join(f"letters in his words ({c})" for c in sec) + " | " +
            " | ".join(f"words to reach his letters ({c})" for c in sec) + " |",
            "|---|---|---|---|---|" + "---|" * (2 * len(sec))]
    for k in KEYTEXTS:
        v0 = sec[PRIMARY]["keytexts"][k]
        out.append(f"| {v0['line']} | {DESC[k]} | {v0['first_words']} | {v0['hammer_words']} | "
                   f"{v0['hammer_letters']} | " +
                   " | ".join(str(sec[c]["keytexts"][k]["letters_in_hammer_words"]) for c in sec) + " | " +
                   " | ".join(str(sec[c]["keytexts"][k]["words_to_hammer_letters"]) for c in sec) + " |")
    out += ["\nCounted in the OCR's own words, the 1881 copy falls short of Hammer's letters for John's charter "
            "(2301 against 2337) because the OCR splits several words ('ven rabilium', 'neces saria', 'confirm "
            "avimus'), so his 363rd word comes about five words earlier in the text. Counted over the same stretch of "
            "text as the 9th edition's first N words (the copy's words aligned with the 9th's), the letter counts "
            "agree:\n",
            "| keytext | Hammer's letters | 9th ed. (row4), first N words | " +
            " | ".join(f"{c}, the same stretch" for c in sec) + " |", "|---|---|---|" + "---|" * len(sec)]
    for k in ("2", "4a", "4b"):
        f0 = sec[PRIMARY]["span_fit"][k]
        out.append(f"| {k} ({DESC[k]}) | {f0['hammer_letters']} | {f0['letters_9th']} | " +
                   " | ".join(f"{sec[c]['span_fit'][k]['letters_here']} ({sec[c]['span_fit'][k]['words_here_for_9th_words']} "
                              f"words)" for c in sec) + " |")
    out.append("\nSo the letter counts fit the 1881 wording as well as the 9th's (within 4 letters for John's charter "
               "and the Articles); only the pages distinguish the editions. The 1225 reissue is printed in the same "
               "abbreviated form in 1881 as in 1913 ('1-17. Correspond with M. C. 1217, artt. 1-21.'), so as in M8.40 "
               "the reconstruction (3a) and the printed page (3b) are both kept.\n")
    return out


def ocr_part(ocr):
    if not ocr:
        return []
    out = ["\n## 3. OCR error and edition drift (steps 1-2)\n",
           "Measured with `edition_drift`'s monotone aligner as in M8.40: an *event* is a change of the word (or "
           "letter) offset between two aligned runs; *g* is the share of words in same-offset gaps whose initial "
           "differs. Against McKechnie's Latin the rate is OCR error plus edition drift. 1881 against 1888 is two "
           "scans of a book kept in the same pages, so it is the sum of both copies' OCR error plus whatever Stubbs "
           "changed between the 4th and 6th editions.\n",
           "| comparison | words aligned | word events per 100 words (h1) | wrong initials (g) | letters aligned | "
           "letter events per 100 letters |", "|---|---|---|---|---|---|"]
    for k, v in ocr["charters"].items():
        out.append(f"| {k.replace('|', ': ')} vs McKechnie | {v['h1']['n']:,} | {100 * v['h1']['r']:.2f} | "
                   f"{100 * v['h1']['g']:.2f}% | {v['letters']['n']:,} | {100 * v['letters']['r']:.2f} |")
    po = ocr["pooled"]
    for c in M.RAW:
        out.append(f"| {c}: both documents pooled | {po[f'{c}|h1']['n']:,} | {100 * po[f'{c}|h1']['r']:.2f} | "
                   f"{100 * po[f'{c}|h1']['g']:.2f}% | {po[f'{c}|letters']['n']:,} | "
                   f"{100 * po[f'{c}|letters']['r']:.2f} |")
    v = ocr["copies"]
    out.append(f"| 1881 vs 1888, whole book | {v['h1']['n']:,} | {100 * v['h1']['r']:.2f} | {100 * v['h1']['g']:.2f}% "
               f"| {v['letters']['n']:,} | {100 * v['letters']['r']:.2f} |")
    out.append("\nEvent sizes, 1881 vs 1888 (words): " +
               ", ".join(f"{k}: {n}" for k, n in v["h1"]["size_mix"].items()) + ".\n")
    out += ["**Edition drift from the 9th edition, section by section** (each copy's section aligned with M8.40's "
            "row4 text, the 1913 printing; the rates include both scans' OCR error):\n",
            "| section | words (1881 / 1888 / 9th) | 1881 vs 9th: word events per 100 (g) | 1888 vs 9th | "
            "1881 vs 1888 | 1881 vs 9th: letter events per 100 |", "|---|---|---|---|---|---|"]
    sv, sc = ocr["sections_vs_9th"], ocr["sections_copies"]
    for n, _, _ in M.SECS:
        a, b, c = sv[f"1881|{n}"], sv[f"1888|{n}"], sc[n]
        out.append(f"| {n} | {a['words_a']:,} / {b['words_a']:,} / {a['words_b']:,} | {100 * a['h1']['r']:.2f} "
                   f"({100 * a['h1']['g']:.1f}%) | {100 * b['h1']['r']:.2f} | {100 * c['h1']['r']:.2f} | "
                   f"{100 * a['letters']['r']:.2f} |")
    w = ocr["whole_vs_9th"]
    out.append(f"\nWhole book, 1881 against the 9th: {w['words_a']:,} against {w['words_b']:,} words, "
               f"{100 * w['h1']['in_runs']:.0f}% of the 1881 words in aligned runs (Davis's revision dropped, added "
               f"and rearranged documents and notes), {100 * w['h1']['r']:.2f} offset changes per 100 words.\n")
    out.append("Read word by word, most of the section differences are OCR (the Internet Archive's OCR turns "
               "Latin 'nec', 'tunc', 'eam', 'terram' into 'nee', 'tune', 'earn', 'terrain' in both early copies, and "
               "splits words at line ends the 9th's OCR joins). The edition's own changes are few: words Davis "
               "restored to the Articles ('nisi aliter esse debeat', 'habet per judicium', 'per cartas quas rex', "
               "'archiepiscopi et alio-', 'quos secum vocare'), spellings ('Cygoniis'/'Cygony', 'Medewaye'/"
               "'Medeweye', 'optinuimus'/'obtinuimus', 'aforestatae'/'afforestatae', 'Mark'/'Marc'), a name given "
               "in full ('Penbrok'/'Penbrociae'), and the source lines (Blackstone in 1881, the "
               "*Statutes of the Realm* in 1913).\n")
    out.append(f"**Primary copy.** 1881, as the brief fixes (the only pre-1885 edition held); it is also the copy "
               f"with the lower word error against McKechnie ({100 * po['1881|h1']['r']:.2f} vs "
               f"{100 * po['1888|h1']['r']:.2f} events per 100 words). 1888 is the second copy for acceptance rule "
               f"A5.\n")
    return out


def design_part(fz):
    out = ["\n## 4. Design (steps 3-4)\n",
           "M8.40's design and code, unchanged (`beale/m840_stubbs.py`, imported; its paths and copies rebound to "
           "this workstream's files), with its accepted deviations from the start: the OCR-tolerant matcher as a "
           "fourth decipherment family on words and letters, the two word streams pooled for the matcher's null "
           "(deviation 3), and keys planted at the primary copy's own rate against McKechnie (deviation 4). Only "
           "the section finder is new (`m847_stubbs_early.section_offsets`), because this OCR misreads the headings "
           "('AETICLES OF THE BAKOXS', 'OBDER FOR INQUIRY', 'FIKST CHARTER', 'HEXRICUS', 'HENRICTJS').\n",
           "**Targets.** B1 (520 numbers, largest 2,906), B1 part 2 = `B1[206:]` (314), with `B1[207:]` (313) in the "
           "same family as a boundary check, and B3 (618, largest 975); B1 also as its 509 numbers <= 1312, and B1 "
           "part 1 (`B1[:206]`) by the alphabet-walk detector.\n",
           "**Families (per cipher).** Four decipherment families, each at alpha = 0.01 / 4 (family-wise 0.01 per "
           "cipher):\n"]
    for f in A_FAMS:
        out.append(f"- *{f}*: {FNAME[f]}.")
    out.append(f"- and one construction-source family at alpha = 0.01 (claim type B): {FNAME['alpha']}.\n")
    out.append("Statistics, null and controls as M8.40 section 4: slides are `m6_keysearch.slide_scores` z over every "
               "start; the matcher is `newspapers.issue_scan` (M8.8's rz, GPD tail, (alpha/4)/K per candidate); "
               "Hammer's protocol is `m838_h255.protocol_scores` with z against 100 shuffles per cell. Null: 300 "
               "shuffles per cipher through every cell of the slide, section, protocol and alpha families (threshold "
               "= max of the empirical quantile and a Gumbel fit at 1 - alpha) and 8 shuffles per cipher and stream "
               "for the matcher. Planted controls: B2-like keys with Beale's numbering slips (DoI rate), keyed at a "
               "random start of the 1881 copy, the stream re-noised at the measured rate; natural controls keyed on "
               "McKechnie's clean 1215 text and scanned on the 1881 book; protocol controls on each keytext "
               "re-noised; walk controls. The shuffles and plants use M8.40's seeds, so they are the same draws laid "
               "on a different book.\n")
    if fz:
        R = fz["rates"]
        out.append(f"**Rates used** (M8.40's rule): words h1 r = {100 * R['h1']['r']:.2f} events per 100 words, "
                   f"g = {100 * R['h1']['g']:.2f}% (the 1881 copy against McKechnie); letters r = "
                   f"{100 * R['letters']['r']:.2f}, g = {100 * R['letters']['g']:.2f}% (copy vs copy); sensitivity "
                   f"arm at the copy-vs-copy word rate r = {100 * R['hi']['r']:.2f} (here almost the same as the main "
                   f"rate, so this arm is a replicate rather than a stress test).\n")
    out.append("**Decision rules.** A *crossing* is any family's best score at or above its frozen threshold on the "
               "1881 copy; it goes through `results/acceptance_rule.md` A1-A7 (the 1888 copy serves A5) and is "
               "reported whatever happens. If no decipherment family crosses for a cipher, its H265 band is the "
               "weaker of the word-count power (slide, matcher or section) and the letter-count power; Hammer's own "
               "keytexts by the protocol's mean power over keytexts x Methods I and III; alphabet walks by the walk "
               "controls. Bands: closed >= 0.80, evidence against 0.50-0.80, too weak to decide < 0.50.\n")
    return out


def prereg_part(fz):
    if not fz:
        return ["\n## 5. Pre-registration\n", "Not yet frozen.\n"]
    out = ["\n## 5. Pre-registration\n",
           f"Written {fz['frozen_at']} from `data/derived/stubbs_early/frozen.json`, from nulls and planted controls "
           f"only, before any score of B1, B1 part 2 or B3 against the 1881 or 1888 book, and committed before the "
           f"real pass (`M8.47: threshold and control power frozen before the real Stubbs 1881 pass`).\n",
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
    out.append("\nFor comparison, M8.40's frozen thresholds on the 9th edition were 5.67-5.90 (slides), 5.73-8.32 "
               "(matcher), 5.14-5.41 (sections), 4.71-5.06 (protocol) and 5.85-6.01 (alpha).\n")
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
            "| cipher | word-count keys | letter-count keys | H265 band | Hammer's Stubbs keytexts (1881) | "
            "alphabet walks |", "|---|---|---|---|---|---|"]
    for g in GROUPS:
        B = fz["bands_if_no_crossing"][g]
        out.append(f"| {GNAME[g]} | {_pc(B['word_key'])} | {_pc(B['letter_key'])} | {B['H258']} | "
                   f"{B['H255_stubbs']} ({_pc(B['hammer_protocol'])}) | {B['alpha_band']} ({_pc(B['alpha_walk'])}) |")
    out.append("\n(The column 'H265 band' is computed by M8.40's `bands`, whose key is named for its own ledger "
               "row, H258.)\n")
    return out


def result_part(real):
    if not real:
        return []
    out = ["\n## 6. Result (the real pass)\n", f"Scored {real['scored_at']}, after the freeze commit.\n",
           "| cipher | family | best score | threshold | crosses | where |", "|---|---|---|---|---|---|"]
    for copy in (PRIMARY, SECOND):
        if copy == SECOND:
            out += [f"\nSecond copy ({SECOND}; for A5 only, against the same thresholds):\n",
                    "| cipher | family | best score | threshold | crosses | where |", "|---|---|---|---|---|---|"]
        for g in GROUPS:
            for f in A_FAMS + ("alpha",):
                b = real["copies"][copy][g]["best"][f]
                where = b["cell"].replace("|", " ") + (f", start {b['start']}" if "start" in b else "")
                out.append(f"| {_short(g)} | {f} | {b['z']:.2f} | {b['thr']:.2f} | "
                           f"{'**yes**' if b['crosses'] else 'no'} | {where} |")
    out.append("\nBest decodes on the 1881 copy (first 60 letters; triage tags where the stream is words):\n")
    for g in GROUPS:
        for f in ("slide", "sec", "alpha"):
            b = real["copies"][PRIMARY][g]["best"][f]
            tags = {k: b[k] for k in ("decode_ioc", "cap_density", "index_like", "likely_artifact") if k in b}
            out.append(f"- {g} {f} ({b['cell'].replace('|', ' ')}, z {b['z']:.2f}): `{b['decode'][:60]}` "
                       f"{tags if tags else ''}")
    return out


def bands_part(fz, real):
    if not (fz and real):
        return []
    out = ["\n## 7. Band per cipher\n",
           "| cipher | H265: Stubbs 4th ed. (1881) as a key | word-count keys | letter-count keys | Hammer's Stubbs "
           "keytexts in the 1881 text | alphabet walk (construction source) |", "|---|---|---|---|---|---|"]
    for g in GROUPS:
        B = fz["bands_if_no_crossing"][g]
        b = real["copies"][PRIMARY][g]["best"]
        h = "crossing: see the acceptance-rule triage" if any(b[f]["crosses"] for f in A_FAMS) else \
            f"no key; **{B['H258']}** (word {_pc(B['word_key'])}, letter {_pc(B['letter_key'])})"
        p = "crossing" if b["proto"]["crosses"] else f"no key; **{B['H255_stubbs']}** ({_pc(B['hammer_protocol'])})"
        a = "crossing" if b["alpha"]["crosses"] else f"no walk; **{B['alpha_band']}** ({_pc(B['alpha_walk'])})"
        out.append(f"| {GNAME[g]} | {h} | {B['word_key_band']} ({_pc(B['word_key'])}) | {B['letter_key_band']} "
                   f"({_pc(B['letter_key'])}) | {p} | {a} |")
    out.append("\n**Coverage.** Text: Stubbs, *Select Charters*, 4th edition (Oxford 1881), the whole book in the "
               "University of California copy (Internet Archive `selectchartersot00stubrich`; the 6th edition of "
               "1888, same pagination, as second copy): every start, word counts with hyphenated words as one and as "
               "two words, letter counts, English and Latin quadgram models; Hammer's three keytexts in five "
               "readings under his protocol. Not covered: the 1st-3rd editions (1870, 1874, 1876) except where "
               "their text is the same; keys counted with running heads, side notes or line numbers; codes other "
               "than a book cipher.\n")
    return out


def tail_part():
    out = ["\n## 8. Deviations (from the brief)\n",
           "- *M8.40's accepted deviations adopted from the start* (brief): matcher as a fourth family on words and "
           "letters; pooled word-stream matcher null (3); planting at the primary copy's own rate (4).",
           "- *Section finder replaced* (2026-12-06, before any null): M8.40's patterns did not match this OCR's "
           "misread headings; `section_offsets` here tolerates them and also marks the end of the 1216 and 1217 "
           "charters for the drift table. The section family's ranges are defined as in M8.40 (the Articles to the "
           "end of John's charter; Henry III's 1216 charter to the end of the 1225 charter).",
           "- *Sensitivity arm* (noted, not changed): M8.40's rule plants the 'word_hi' arm at the copy-vs-copy rate; "
           "here that rate (0.54) is almost the main rate (0.54), so the arm is a replicate.",
           "- *Seeds*: the shuffles and planted keys reuse M8.40's seed strings, so the draws are the same as M8.40's "
           "laid on a different book.",
           "- *Controls split over two processes* (2026-12-06, during calibration): when the matcher null finished, a "
           "second process ran the controls for B1 and B1 part 2 in reverse order beside the first; the two overlapped "
           "on nine B1 part 2 arms, whose records are duplicated in `controls_B1p2.jsonl` and identical (same seeds), "
           "so power is unchanged.",
           "- *Matcher threshold for B1 part 2 words* (noted, not changed): the frozen GPD threshold on the pooled "
           "word streams is 4.64, lower than M8.40's 6.38 on the 9th edition; it is the pre-registered rule's output "
           "and is kept, so B1 part 2's word-stream matcher is the most permissive cell of this pass."]
    out += ["\n## 9. What would change the verdict\n",
            "- The 1st-3rd editions (1870, 1874, 1876), not held online in the Internet Archive.",
            "- A cleaner copy of the 4th edition (a lower OCR rate) or a matcher with letter-level events, where a "
            "band is short of closed.",
            "- A key counted with a convention not tried (running heads, side notes or footnote numbers counted; "
            "Roman numerals as words)."]
    out += ["\n## Files\n",
            "- Code: `beale/m847_stubbs_early.py`, `beale/m847_report.py`, `beale/m847_run.sh` (imports "
            "`beale/m840_stubbs.py`).",
            "- Data: `data/derived/stubbs_early/` (`texts/`, `sections.json`, `ocr.json`, `null_*.jsonl`, `mnull/`, "
            "`controls_*.jsonl`, `proto_ref_*.npz`, `frozen.json`, `real.json`, `run.log`).",
            "- Rebuild: `.venv/bin/python -I beale/m847_stubbs_early.py texts`, `sections`, `ocr`; "
            "`beale/m847_run.sh` (NUMBA_NUM_THREADS=2, two processes); `freeze`; commit; `score`; `report`."]
    return out
