"""One command that re-checks the project's core facts and its bookkeeping. Seconds, no network, nothing written
outside a temporary folder.

    .venv/bin/python -m beale.core_check          # exit 0 if every check passes, 1 otherwise

What it checks:
  1. the cipher texts and Beale's numbering of the Declaration (lengths, the numbering's end at 1312);
  2. Cipher 2 decodes with that numbering: 759 of 763 letters, mismatches at the four known places;
  3. the shared conventions: B1 part 1 is B1[:206]; 11 B1 numbers lie above 1312 and 10 above 1322;
  4. two fast results recomputed and compared with the stored files (M2_stats, B1_structure);
  5. the dating score: the stored figure reproduces, and so does the sensitivity file;
  6. the ledger tallies (JSON, Markdown, verdict table) agree, and the row count quoted on the page
     and in the verdict equals the ledger JSON;
  7. the built page equals a fresh build of the template, and its script parses (if node is installed);
  8. US spelling audit.

It does not rerun the heavy searches. For those see REPRODUCE.md.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
PY = sys.executable
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'ok  ' if ok else 'FAIL'}  {name}" + (f": {detail}" if detail else ""))


def run(*args, cwd=ROOT):
    return subprocess.run(list(args), cwd=cwd, capture_output=True, text=True)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ciphers_and_decode():
    from beale import stats as S
    from beale.b2_plaintext import LETTERS
    C = S.load_ciphers()
    let, _ = S.load_doi()
    b1, b2, b3 = C["B1"], C["B2"], C["B3"]
    check("cipher lengths 520 / 763 / 618", (len(b1), len(b2), len(b3)) == (520, 763, 618), f"{len(b1)} / {len(b2)} / {len(b3)}")
    check("Beale's numbering ends at 1312", max(let) == 1312 and len(let) == 1312, f"max {max(let)}, {len(let)} words")
    dec = "".join(let.get(n, "?") for n in b2)
    right = sum(a == b for a, b in zip(dec, LETTERS))
    bad = [i for i in range(len(b2)) if dec[i] != LETTERS[i]]
    check("Cipher 2 decode 759 of 763", right == 759 and len(LETTERS) == 763, f"{right} of {len(b2)}")
    check("Cipher 2 mismatches at the four known places", bad == [222, 530, 701, 722], str(bad))
    check("B1 numbers above 1312 and 1322: 11 and 10", (sum(n > 1312 for n in b1), sum(n > 1322 for n in b1)) == (11, 10))
    p1 = "".join(let.get(n, "?") for n in b1[:206])
    check("B1 part 1 ends in the alphabet run", p1.endswith("abcdefghiijklmmnohp"), p1[-19:])
    pairs = {}
    for a, b in zip(b3, b3[1:]):
        pairs[(a, b)] = pairs.get((a, b), 0) + 1
    check("B3 has 2 repeated adjacent pairs", sum(1 for v in pairs.values() if v > 1) == 2)


def fast_results():
    """Recompute two fast stored results in a scratch copy of the code and compare byte for byte."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        shutil.copytree(ROOT / "beale", tmp / "beale", ignore=shutil.ignore_patterns("__pycache__"))
        (tmp / "results").mkdir()
        (tmp / "data").mkdir()
        (tmp / "data" / "ciphers.json").write_bytes((ROOT / "data" / "ciphers.json").read_bytes())
        for sub in ("derived", "sources", "corpus", "raw"):
            (tmp / "data" / sub).symlink_to(ROOT / "data" / sub)
        for name, cmd in (("M2_stats.json", [PY, "beale/m2_fingerprint.py"]),
                          ("B1_structure.json", [PY, "-m", "beale.b1_structure"])):
            r = run(*cmd, cwd=tmp)
            new = tmp / "results" / name
            same = r.returncode == 0 and new.exists() and sha(new) == sha(ROOT / "results" / name)
            check(f"results/{name} reproduces byte for byte", same, "" if same else (r.stderr.strip().splitlines() or ["differs"])[-1])


def dating():
    from beale import anachronism_sensitivity as AS
    stored = json.loads(AS.OUT_J.read_text()) if AS.OUT_J.exists() else None
    with tempfile.TemporaryDirectory() as tmp:
        keep_j, keep_m = AS.OUT_J, AS.OUT_M
        AS.OUT_J, AS.OUT_M = Path(tmp) / "a.json", Path(tmp) / "a.md"
        try:
            out = AS.run()  # asserts that the stored headline ratio reproduces from results/anachronism.json
            ok, detail = True, f"{out['rows']['as_published']['LR_betabinom']:,.0f} : 1"
        except AssertionError as e:
            out, ok, detail = None, False, str(e)
        finally:
            AS.OUT_J, AS.OUT_M = keep_j, keep_m
    check("dating score reproduces from the stored controls", ok, detail)
    check("dating sensitivity file is current", out is not None and stored == json.loads(json.dumps(out)))


def ledger_counts_quoted(page):
    """Every place that quotes the ledger's row count says the same number as the ledger JSON."""
    import re
    data = json.loads((ROOT / "results" / "hypothesis_ledger.json").read_text())
    n = len(data if isinstance(data, list) else data.get("rows") or data.get("hypotheses"))
    found = {
        "page tile": re.findall(r'<span class="v num">(\d+)</span><span class="k">hypotheses in the ledger', page),
        "page How I tested": re.findall(r"Each hypothesis gets a row, (\d+) in all", page),
        "page glossary": re.findall(r"My list of every idea tested, (\d+) rows", page),
        "final_verdict.md": re.findall(r"\((\d+) rows on \d{4}-\d\d-\d\d", (ROOT / "results" / "final_verdict.md").read_text()),
    }
    bad = {k: v for k, v in found.items() if not v or any(int(x) != n for x in v)}
    check(f"ledger count quoted on the page and in the verdict is {n}", not bad,
          "; ".join(f"{k}: {v or 'not found'}" for k, v in bad.items()))


def bookkeeping():
    r = run(PY, "-I", "beale/ledger_tables.py")
    check("ledger tallies agree (JSON, Markdown, verdict)", r.returncode == 0, r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-200:])
    built = ROOT / "reports" / "artifact" / "beale_ciphers.html"
    copy = ROOT / "reports" / "beale_ciphers_page.html"
    before, before_copy = built.read_bytes(), copy.read_bytes() if copy.exists() else None
    r = run(PY, "reports/artifact/build.py")
    same = r.returncode == 0 and built.read_bytes() == before
    built.write_bytes(before)  # leave the tree as it was, whatever the outcome
    if before_copy is not None:
        copy.write_bytes(before_copy)
    check("built page equals a fresh build of the template", same, "" if same else "rebuild differs: run /update-page")
    ledger_counts_quoted(before.decode("utf-8"))
    node = shutil.which("node")
    if node:
        import re
        scripts = re.findall(r"<script>(.*?)</script>", before.decode("utf-8"), flags=re.S)
        with tempfile.TemporaryDirectory() as tmp:
            js = Path(tmp) / "page.js"
            js.write_text(scripts[-1])
            r = run(node, "--check", str(js))
        check("page script parses (node --check)", r.returncode == 0, r.stderr.strip()[:200])
    else:
        print("skip  page script syntax: node not found")
    r = run(PY, "-I", "beale/us_english.py", "--audit")
    check("US spelling audit", r.returncode == 0, r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "")


def main():
    ciphers_and_decode()
    fast_results()
    dating()
    bookkeeping()
    n_bad = RESULTS.count(False)
    print(f"\n{len(RESULTS) - n_bad} of {len(RESULTS)} checks passed")
    return 1 if n_bad else 0


if __name__ == "__main__":
    sys.exit(main())
