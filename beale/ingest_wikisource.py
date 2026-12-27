"""Parse the Wikisource validated transcription of the 1885 pamphlet.

Input : data/raw/wikisource_text/pageNN.txt  (raw wikitext of Page:Beale Papers.djvu/NN)
Output: data/sources/wikisource.json with
        b1, b2, b3          : lists of ints
        b2_plaintext        : the decryption of B2 as printed in the pamphlet
        doi_tokens          : the Declaration as printed, list of [word, marker_or_null]
                              (marker = the "(N)" the pamphlet prints right after that word)
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw/wikisource_text"
OUT = ROOT / "data/sources/wikisource.json"


def page(n: int) -> str:
    t = (RAW / f"page{n:02d}.txt").read_text()
    t = re.sub(r"<noinclude>.*?</noinclude>", " ", t, flags=re.S)
    return t


def clean(t: str) -> str:
    # {{dual|N|word|...}} -> "word (N)"
    t = re.sub(r"\{\{dual\|(\d+)\|([^|}]+)(?:\|[^}]*)?\}\}", r"\2 (\1)", t)
    t = re.sub(r"\{\{nop\}\}", " ", t)
    # remove remaining templates (iterate for nesting)
    prev = None
    while prev != t:
        prev = t
        t = re.sub(r"\{\{[^{}]*\}\}", " ", t)
    t = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", t)
    return t


def numbers(block: str) -> list[int]:
    return [int(x) for x in re.findall(r"\d+", block)]


def main():
    p17, p18, p19, p20, p21, p22 = (page(n) for n in range(17, 23))

    # --- Declaration of Independence as printed (pages 17-20) ---
    doi_start = p17.index("{{dual|1|When")
    doi_raw = p17[doi_start:] + " " + p18 + " " + p19 + " " + p20[: p20.index("sacred honor.") + len("sacred honor.")]
    doi = clean(doi_raw)
    doi_tokens = []
    for tok in doi.split():
        m = re.fullmatch(r"\((\d+)\)", tok)
        if m:
            doi_tokens[-1][1] = int(m.group(1))
        else:
            doi_tokens.append([tok, None])

    # --- B2 numbers & printed plaintext ---
    b2_block = p20[p20.index("is as follows.") :]
    b2_block = b2_block[: b2_block.index("By comparing")]
    b2 = numbers(clean(b2_block))

    pt = p20[p20.index("will be found to be as follows:") + len("will be found to be as follows:") :]
    pt += " " + p21[: p21.index("The following is the paper which")]
    b2_plaintext = " ".join(clean(pt).split())

    # --- B1 ---
    b1_block = p21[p21.index("THE LOCALITY OF THE VAULT") + len("THE LOCALITY OF THE VAULT") :]
    b1_block = b1_block[: b1_block.index("The following paper is marked")]
    b1 = numbers(clean(b1_block))

    # --- B3 ---
    b3_block = p22[p22.index("NAMES AND RESIDENCES") + len("NAMES AND RESIDENCES") :]
    b3_block = b3_block[: b3_block.index("The papers given above")]
    b3 = numbers(clean(b3_block))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(
            {
                "source": "en.wikisource.org Page:Beale Papers.djvu/17-22 (proofread level 4 = validated)",
                "b1": b1,
                "b2": b2,
                "b3": b3,
                "b2_plaintext": b2_plaintext,
                "doi_tokens": doi_tokens,
            },
            indent=1,
        )
    )
    print(f"B1 {len(b1)}  B2 {len(b2)}  B3 {len(b3)}  DoI tokens {len(doi_tokens)}")
    print("B2 plaintext letters:", sum(c.isalpha() for c in b2_plaintext))


if __name__ == "__main__":
    main()
