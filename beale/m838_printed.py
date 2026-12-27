"""M8.38: every number Carl Hammer printed, transcribed by hand from the 300-dpi page images of NSA DOCID 656733
(data/derived/hammer_replication/ocr/doc656733_pNN.png; tesseract psm 4 text beside each image). Pages are the
PDF's page numbers (1-41). Written to data/derived/hammer_replication/hammer_printed.json by
`.venv/bin/python -m beale.m838_hammer transcribe`.

The file holds three documents: (1) Hammer's paper, pp. 1-23 (Table 1 p. 16, Table 2 p. 18, Table 3 p. 20);
(2) committee papers, pp. 24-34 (Mellen's letter of 3 Oct 1967, Memorandum #5 of 15 May 1970, Nelson's letters,
minutes of 7 Mar 1970); (3) Hammer, "How did TJB encode B2?", Cryptologia 3(1), Jan 1979, pp. 9-18 of the journal,
pp. 35-41 of the file (Table I p. 36, Table II p. 38, Table III p. 39).
"""

SETS = ["B1", "B2", "B3", "RS", "PS", "HS", "CS", "NS", "S1", "S2", "S3"]

TABLE2 = {
    "page": 18,
    "title": "Comparative statistics: CRYPTA - signature analysis",
    "N": dict(zip(SETS, [520, 763, 618, 500, 500, 424, 500, 504, 424, 424, 424])),
    "mean": dict(zip(SETS, [273, 162, 153, 270, 285, 430, 928, 433, 39, 295, 630])),
    "sigma": dict(zip(SETS, [356, 202, 177, 157, 298, 353, 624, 492, 1120, 276, 387])),
    "range": dict(zip(SETS, ["1-2906", "1-994", "1-975", "1-546", "1-1878", "1-1291", "1-2028", "1-1999", "1-818",
                             "1-1313", "2-132"])),
    # runs up/down by length 1..9 ("---" printed = 0/0 here, kept as None)
    "runs": {
        "B1": ["79/99", "44/50", "24/7", "9/2", "2/0", "1/0", None, None, None],
        "B2": ["135/156", "70/69", "30/13", "7/5", "2/0", "0/1", None, None, None],
        "B3": ["78/113", "41/41", "17/9", "14/2", "6/1", "4/1", "4/0", "0/0", "3/0"],
        "RS": ["115/116", "39/46", "14/9", "4/2", "1/0", None, None, None, None],
        "PS": ["116/115", "45/39", "11/14", "1/4", "0/1", None, None, None, None],
        "HS": ["58/67", "28/29", "17/8", "5/7", "3/2", "1/1", "0/0", "2/1", None],
        "CS": ["93/116", "52/38", "11/7", "6/3", "3/1", None, None, None, None],
        "NS": ["78/86", "58/48", "16/15", "3/4", "0/0", "0/1", None, None, None],
        "S1": ["76/98", "46/32", "12/7", "4/1", "2/0", "0/1", None, None, None],
        "S2": ["86/92", "43/43", "11/8", "4/0", None, None, None, None, None],
        "S3": ["89/96", "46/33", "6/11", "3/3", "0/1", None, None, None, None],
    },
    "logsort_A": dict(zip(SETS, [0.108, 0.074, 0.327, 0.603, 0.228, 0.147, 0.872, 0.061, 0.041, 0.435, 1.989])),
    "logsort_B": dict(zip(SETS, [1.340, 1.236, 1.035, 1.105, 1.255, 1.456, 1.251, 1.528, 1.117, 1.188, 1.071])),
    "logsort_S": dict(zip(SETS, [0.462, 0.453, 0.370, 0.107, 0.266, 0.195, 0.063, 0.495, 0.761, 0.236, 0.063])),
    "autoregression": {"B1": [16], "B2": [3, 5, 17], "B3": [3, 5, 11, 17], "RS": [2, 3], "PS": [3, 7, 23],
                       "HS": [2, 3, 5, 17, 19], "CS": [18, 23], "NS": [3, 4, 13, 19], "S1": [5],
                       "S2": [3, 11, 14, 16, 17], "S3": [3]},
    "kasiski": {"B1": [], "B2": [7], "B3": [14, 19], "RS": [], "PS": [20, 29, 33], "HS": [11, 31], "CS": [13],
                "NS": [29], "S1": [], "S2": [28], "S3": [7]},
    "modulo": {"B1": [2, 4, 5, 6, 8, 10, 12, 16, 20, 22, 24, 25],
               "B2": [2, 4, 5, 6, 7, 8, 10, 11] + list(range(13, 26)),
               "B3": [5, 10, 15, 20, 21, 25], "RS": [25], "PS": [], "HS": [9, 25], "CS": [25],
               "NS": [9, 11, 15, 18, 20, 22, 25], "S1": list(range(4, 26)), "S2": [25], "S3": [25]},
    "notes": ["* Run Up/Down of Length 7 or greater indicate significant deviations from a controlled or random "
              "process.",
              "** Known solution with Beale's version of 'Declaration of Independence' which has 1332 text words and "
              "6527 letters. (Table 1 gives 1322 words.)"],
    "transcription_notes": [
        "S3 range printed '2-132' at the right page edge: the last digit(s) are cut off by the scan.",
        "S1 sigma 1120 is impossible for data in 1-818 with mean 39: a misprint in the original.",
        "B2 range printed 1-994: the B2 used by Hammer had no 1005 (Hart's 'minus eleven' correction of 1005; "
        "Cryptologia 1979, p. 40 of the file).",
        "The counts in parentheses after each list (e.g. 25(12)) are Hammer's; the lists here are expanded."],
}

# Table 1, p. 16: the fourteen keytexts of Table 3 (runs n, 20+n, 40+n against B1, B2, B3)
TABLE1 = {
    "page": 16,
    "rows": [
        {"line": 1, "runs": "1-21-41", "language": "Latin", "document": "Magna Carta", "author": "John", "date": "12[15]",
         "source": "Encyclopaedia", "words": 180, "letters": 1253, "description": "Preamble Only"},  # us-english: ok
        {"line": 2, "runs": "2-22-42", "language": "Latin", "document": "Magna Carta", "author": "John", "date": "121[5]",
         "source": "Stubbs, p. 292", "words": 363, "letters": 2337, "description": "Preamble and Text"},
        {"line": 3, "runs": "3-23-43", "language": "Latin", "document": "Magna Carta", "author": "Henry", "date": "1225",
         "source": "Stubbs, p. 350", "words": 284, "letters": 1725, "description": "Preamble and Text"},
        {"line": 4, "runs": "4-24-44", "language": "Latin", "document": "Magna Carta", "author": "John", "date": "1215",
         "source": "Stubbs, p. 284", "words": 344, "letters": 1990, "description": "Preamble Omitted"},
        {"line": 5, "runs": "5-25-45", "language": "English", "document": "Magna Carta", "author": "John",
         "date": "1215", "source": "Encyclopaedia", "words": 228, "letters": 1140,  # us-english: ok
         "description": "Preamble Only"},
        {"line": 6, "runs": "6-26-46", "language": "English", "document": "Magna Carta", "author": "Henry",
         "date": "1225", "source": "Swindler", "words": 676, "letters": 2852,
         "description": "Preamble and Text; Itali[cs], no brackets"},
        {"line": 7, "runs": "7-27-47", "language": "English", "document": "Magna Carta", "author": "John",
         "date": "1215", "source": "Swindler", "words": 692, "letters": 3010,
         "description": "Preamble and Text; Brack[ets], no italics"},
        {"line": 8, "runs": "8-28-48", "language": "English", "document": "Magna Carta", "author": "Henry",
         "date": "1225", "source": "Swindler", "words": 671, "letters": 2806,
         "description": "Preamble Omitted; Bold, italics"},
        {"line": 9, "runs": "9-29-49", "language": "English", "document": "Magna Carta", "author": "Henry",
         "date": "1225", "source": "Swindler", "words": 456, "letters": 2280,
         "description": "Preamble Omitted; no brackets"},
        {"line": 10, "runs": "10-30-50", "language": "English", "document": "Magna Carta", "author": "John",
         "date": "1215", "source": "Swindler", "words": 576, "letters": 2390,
         "description": "Preamble Omitted; Bold, no italics"},
        {"line": 11, "runs": "11-31-51", "language": "English", "document": "Magna Carta", "author": "John",
         "date": "1215", "source": "Swindler", "words": 355, "letters": 1439,
         "description": "Preamble Omitted; Bold, brackets, italics"},
        {"line": 12, "runs": "12-32-52", "language": "English", "document": "Magna Carta", "author": "John",
         "date": "1215", "source": "Swindler", "words": 269, "letters": 1100,
         "description": "Preamble Omitted; III O[...] 'Forever' one word; bra[ckets], italics; variation on "
                        "r[un] 11-31-51 (right edge cut)"},
        {"line": 13, "runs": "13-33-53", "language": "English", "document": "Declaration of Independence",
         "author": "Beale", "date": "1789", "source": "Committee", "words": 1322, "letters": 6527,
         "description": "Beale's version; Declar[ation] of Independence"},
        {"line": 14, "runs": "14-34-54", "language": "English", "document": "Essay", "author": "Hammer",
         "date": "1968", "source": "UNIVAC", "words": 522, "letters": 2656, "description": "Modern Text; Calibratio[n]"},
    ],
    "bibliography": {"Encyclopaedia": "Encyclopaedia Britannica, 'Declaration of Independence and Magna Carta' "  # us-english: ok
                                      "(edition not given; ref. 3, p. 23)",
                     "Stubbs": "William Stubbs, Select Charters of English Constitutional History, Oxford, Clarendon "
                               "Press (edition not given; ref. 10, p. 23)",
                     "Swindler": "William F. Swindler, Magna Carta - Legend and Legacy, Bobbs-Merrill, New York "
                                 "(ref. 11, p. 23; first published 1965)"},
    "text_p15": "four Latin and eight English versions ... used as keytexts in relevant decoding attempts of Beale "
                "Cyphers 1 and 3 ... two additional documents, the Declaration of Independence and a modern English "
                "text ... to establish further benchmarks",
}

# Table 3, p. 20: average chi-square of pseudotext letter frequencies against English, per method
_T3 = """
1  L* 346 698 175 177 555 1082 374 308 487 970 248 249 252 451 151 12?
2  L* 380 775 173 142 590 1213 372 348 519 1015 237 240 321 646 145 15?
3  L* 362 658 192 150 617 1154 368 386 571 946 248 245 333 498 153 16?
4  L  721 587 165 171 1329 905 299 449 951 826 193 182 564 558 146 12?
5  E* 370 479 128 103 676 868 302 190 545 724 193 146 285 348 93 8?
6  E* 368 511 99 104 634 757 266 210 525 659 145 148 349 416 71 5?
7  E* 461 532 126 118 810 997 297 209 614 872 192 180 405 496 88 6?
8  E  289 439 74 61 461 719 160 172 341 529 106 91 270 365 65 5?
9  E  338 448 81 77 644 804 172 195 491 571 113 93 302 395 71 6?
10 E  269 360 79 68 465 561 180 138 368 507 120 105 278 360 67 6?
11 E  367 365 74 62 725 667 165 183 549 464 92 84 310 329 55 4?
12 E  346 356 75 62 730 609 168 184 539 449 93 82 301 278 54 4?
13 E  355 347 54 62 514 624 147 147 462 418 71 68 278 315 50 5?
14 E  305 236 61 45 532 464 166 149 416 388 92 84 286 248 43 4?
1-3 AV 363 710 180 156 587 1150 371 347 526 977 244 245 302 532 150 14?
5-7 AV 400 507 118 108 707 874 288 203 561 752 177 158 346 420 84 7?
8-12 AV 322 394 77 66 605 672 171 174 458 504 105 91 292 345 62 5?
13-14 AV 330 292 58 54 523 544 156 148 439 403 82 76 282 282 46 5?
1-4 AV 452 680 176 160 773 1088 353 372 632 939 232 229 368 538 149 14?
5-12 AV 347 407 85 76 619 707 203 178 485 558 122 108 306 355 66 5?
1-14 AV 377 485 111 100 663 816 246 233 527 667 153 143 324 407 90 8?
"""


def _table3():
    rows = []
    for ln in _T3.strip().splitlines():
        p = ln.split()
        vals = p[2:]
        rec = {"line": p[0], "language": p[1]}
        for k, cy in enumerate(["B1", "B2", "B3", "PS"]):
            rec[cy] = {}
            for j, m in enumerate(["I", "II", "III", "IV"]):
                v = vals[4 * k + j]
                rec[cy][m] = int(v) if v.isdigit() else v
        rows.append(rec)
    return rows


TABLE3 = {
    "page": 20,
    "title": "Chi-square significance tests on letter frequencies for four decoding methods",
    "rows": None,  # filled by _table3()
    "notes": ["* With Preamble", "** Known Solution in this Group with chi2 = 73 (marked at B2 line 13 Method I, "
                                 "514**, and B2 line 13-14 AV 523*, line 1-14 AV 663**)"],
    "transcription_notes": ["Poisson Random Data, Method IV: the right page edge cuts the column; only the leading "
                            "digit(s) are legible and are given with '?' for the lost digit(s)."],
    "methods_p19": {"I": "first letters, word count, lags -5..+5 (11 pseudotexts)",
                    "II": "last letters, leads 0..2 (3)",
                    "III": "letter count ignoring spaces and punctuation, lags -10..+10 (21)",
                    "IV": "letter count including spaces between words, lags -2..+2 (5)",
                    "averaging": "all entries in Table 3 reflect averages over the number of pseudotexts"},
}
TABLE3["rows"] = _table3()

TEXT_VALUES = {
    "p10": {"B1": {"N": 520, "mean": 273, "range": "1-2906", "autoregression": [16], "modulo_count": 12},
            "B2": {"N": 763, "range": "1-994", "mean": 162, "autoregression": [3, 5, 17], "modulo_count": 21},
            "B3": {"N": 618, "range": "1-975", "mean": 153, "runs_up_9": 3, "autoregression": [3, 5, 11, 17],
                   "modulo_count": 6}},
    "p21_ratios_I_over_III": {
        "AV 5-12": {"B2": 3.05, "B1": 4.09, "B3": 3.97, "PS": 4.64},
        "line 13 (Beale's DoI)": {"B2": 3.5, "B1": 6.58, "B3": 6.50, "PS": 5.55},
        "quote": "For at least one document (Beale's version of the Declaration of Independence) Method III produces "
                 "significantly better letter frequencies ... than expected, for Beale Cyphers B1 and B3"},
    "p21_known_solution_chi2": 73,
    "p12_B1_method_I_pseudotext": "SCS ETFA GSDOTTUCWOTWIAAIWDBIIDIT WITAABBPLAAABWCT",
    "p13_B1_method_III_pseudotext": "EONECTONBO ESOOHCDELSCSTBOS SHWHEERSCLCSDEESTAILMCAREHD",
    "p13_B1_lag_example": "71, 194, 38, 1701 -> words 70, 193, 37, 1700 or letters 73, 196, 40, 1703",
    "p13_HS_cleartext": "COMPUTERSHAVESTARTEDTODOANAZINGTHINGSTHEYDESIGNAIRPLANESGUIDEMISSILES",
    "p13_HS_lead_1": "AFIESOLEEIAXTRCEOXAOPIPNEMISEOOATHOAXNEVET",
    "p14_CS_letter_count_unlagged": "BOMHHLOLNS T B WP PJITA TDA NDOFWN TAIPIAD T IPG RS",
    "p14_NS_word_count_unlagged": "OTTSO SOWOC RTRNESAWAOTI THTBAATLAONIPAANR",
    "p14_S_lag_1": "OFAENHVEEUNAVEHNEHVIHFIF",
    "p17_text": "B3 has six significant moduli, namely 5, 10, 15, 20, 21 and 25; Nelson's data (NS) look very much like "
                "those of a real code, while Caldwell (CS) might have used a very efficient computer random number "
                "generator or good tables.",
    "p22_conclusions": [
        "(i) Beale Cyphers 1 and 3 are 'for real.' They are not random doodles but do contain intelligence and "
        "messages of some sort.",
        "(ii) The method used for encoding cyphers 1 and 3 is similar to that used for cypher 2. It is very probable "
        "that a letter-counting, rather than a word-counting method was used. If it was indeed a letter-count, then "
        "spaces between letters and punctuation marks were not included in the count.",
        "(iii) The basic text used for encoding cyphers 1 and 3 is not Latin. There is enough evidence to assume it "
        "was English."],
    "p30_minutes": "He has used 3000 lags in the Declaration of Independence (DOI) out of a possible of some 6000 "
                   "letters to determine a starting place without success.",
}

HAND_SETS = {
    "verdict": "not printed",
    "evidence": [
        "p. 9, s. 3.3: HS was encoded by hand from 'a speech recently published by this writer' against a listing of "
        "Beale's DoI; only the first 68 letters of its cleartext are printed (p. 13), no numbers.",
        "p. 9, s. 3.4: Caldwell's CS: 'Upon receipt of his manuscript, data cards were punched'; no numbers printed.",
        "p. 9, s. 3.5: Nelson's NS 'was punched up and subjected to analysis'; no numbers printed.",
        "pp. 13-14: only pseudotext fragments of HS (lead 1), CS (letter count) and NS (word count) are printed.",
        "No appendix of data sets is in the file: the table of contents lists Appendix 9.1-9.4 (the three ciphers "
        "and Beale's DoI) only, and those pages are not in the NSA copy.",
        "Memorandum #5 (p. 26) mailed a 'CRYPT Program Listing and Output'; it is not in the file."],
    "consequence": "CS, NS and HS cannot join results/human_random.md's benchmarks; only their printed statistics "
                   "(Table 2) are reported.",
}

CRYPTOLOGIA_1979 = {
    "pages": "35-41",
    "citation": "C. Hammer, 'How did TJB encode B2?', Cryptologia 3(1):9-15, January 1979 (presented at the Beale "
                "Cypher Symposium, Washington DC, 15 April 1972)",
    "table_I": {
        "page": 36,
        "DOI_n": {"a": 167, "b": 48, "c": 53, "d": 37, "e": 36, "f": 64, "g": 19, "h": 80, "i": 68, "j": 10, "k": 4,
                  "l": 34, "m": 29, "n": 19, "o": 144, "p": 63, "q": 1, "r": 40, "s": 64, "t": 254, "u": 28, "v": 2,
                  "w": 59, "x": 0, "y": 0, "z": 0, "total": 1323},
        "B2C_n": {"a": 43, "b": 11, "c": 17, "d": 49, "e": 105, "f": 21, "g": 15, "h": 37, "i": 55, "j": 2, "k": 1,
                  "l": 32, "m": 6, "n": 69, "o": 63, "p": 12, "q": 0, "r": 38, "s": 48, "t": 70, "u": 25, "v": 18,
                  "w": 13, "x": 4, "y": 9, "z": 0, "total": 763},
        "English_f": {"a": .0781, "b": .0128, "c": .0293, "d": .0411, "e": .1305, "f": .0288, "g": .0139, "h": .0585,
                      "i": .0677, "j": .0023, "k": .0042, "l": .0360, "m": .0262, "n": .0728, "o": .0821, "p": .0215,
                      "q": .0014, "r": .0664, "s": .0646, "t": .0902, "u": .0277, "v": .0100, "w": .0149, "x": .0030,
                      "y": .0151, "z": .0009},
    },
    "table_II": {
        "page": 38,
        "title": "Order of elements by first occurrence in B2 (sorted lists and even/odd/total counts)",
        "sorted": {
            "a": [24, 25, 27, 28, 36, 45, 51, 81, 83, 98, 147, 150, 152, 229, 284],
            "b": [9, 18, 77, 134, 193, 308, 495], "c": [4, 21, 63, 84, 92, 94, 199],
            "d": [15, 52, 63, 118, 135, 210, 246, 252, 320, 406, 591],
            "e": [7, 33, 37, 49, 79, 85, 138, 190, 496, 520, 557, 584, 612, 629],
            "f": [11, 122, 131, 159, 195, 273, 360, 676], "g": [48, 113, 133, 270],
            "h": [6, 20, 73, 107, 204, 301, 394, 466], "i": [2, 8, 67, 115, 140, 154, 158, 314, 657],
            "j": [120, 590], "k": [305], "l": [42, 101, 102, 137, 176, 196, 233, 400, 405, 420],
            "m": [58, 82, 117, 207], "n": [10, 44, 47, 287, 353, 549, 566, 616],
            "o": [5, 12, 31, 43, 46, 56, 57, 106, 125, 136, 143, 302], "p": [17, 30, 103, 121],
            "r": [53, 59, 96, 112, 219, 248, 344],
            "s": [35, 38, 62, 71, 78, 110, 216, 242, 275, 283, 297, 515, 609],
            "t": [3, 14, 16, 22, 26, 29, 32, 34, 39, 41, 50, 60, 61, 64, 288, 543, 653],
            "u": [95, 238, 250, 316, 371, 388, 409, 440], "v": [818], "w": [1, 19, 40, 66, 72, 290, 459],
            "x": [994], "y": [882]},
        "counts_EOT": {"a": [7, 8, 15], "b": [3, 4, 7], "c": [3, 4, 7], "d": [7, 4, 11], "e": [6, 7, 14],
                       "f": [3, 5, 8], "g": [2, 2, 4], "h": [5, 3, 8], "i": [6, 3, 9], "j": [2, 0, 2],
                       "k": [0, 1, 1], "l": [6, 4, 10], "m": [2, 2, 4], "n": [4, 4, 8], "o": [6, 6, 12],
                       "p": [1, 3, 4], "q": [0, 0, 0], "r": [4, 3, 7], "s": [6, 7, 13], "t": [10, 7, 17],
                       "u": [5, 3, 8], "v": [1, 0, 1], "w": [4, 3, 7], "x": [1, 0, 1], "y": [1, 0, 1],
                       "total": [95, 84, 179]},
        "transcription_notes": ["Row E prints 6 even, 7 odd, 14 total (6 + 7 = 13; its sorted list has 6 even and 8 "
                                "odd numbers).",
                                "Row P in order of appearance reads 17 105 30 121 and sorted 17 30 103 121 "
                                "(blurred; 103 or 105).",
                                "The text says Y = 822 ('fundamentally'); the table prints 882."]},
    "text": {"distinct": 179, "below_100": 80, "100_200": 36, "above_200": 63, "even": 95, "odd": 84,
             "tokens_below": {"100": 407, "200": 574, "300": 637, "400": 673, "500": 690, "600": 718, "700": 732},
             "none_between": "700-800", "distant": {"V": 818, "Y": 882, "X": 994},
             "hart_corrections": "+1 to 53, 84; -1 to 21 elements 96-241; +10 to 4 elements 449-505; +9 to 11 elements "
                                 "511-620; +10 to 643, 647, 666; +11 to 807, 811; -11 to 1005 (p. 40)"},
}


def printed():
    return {"source": "NSA DOCID 656733 (data/raw/nsa_zip/Beale Papers/doc656733.pdf), 41 pp.",
            "method": "re-OCR at 300 dpi (PyMuPDF render, tesseract 5 --psm 4 from the shell) and hand transcription "
                      "from the page images; every table cell read by eye",
            "table1": TABLE1, "table2": TABLE2, "table3": TABLE3, "text": TEXT_VALUES, "hand_sets": HAND_SETS,
            "cryptologia_1979": CRYPTOLOGIA_1979}
