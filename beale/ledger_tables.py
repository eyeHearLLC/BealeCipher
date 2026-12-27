"""Ledger tallies: check, or regenerate, every count that is derived from results/hypothesis_ledger.json.

The ledger JSON is the source. Four places are derived from it:

  1. the JSON's own `summary` (`by_status`, `by_family`, `family_by_status`, `n_rows`);
  2. the row count, the status table and the family table in results/hypothesis_ledger.md;
  3. every row of the "Ledger by family" section of results/hypothesis_ledger.md, rendered by `render_row`
     (one section per family, rows in id order), so the Markdown can never say something the JSON does not;
  4. the "Ledger status by family" table in results/final_verdict.md (Rows, Closed, Evidence against, Too weak,
     and the total row; its free-text "Other" column is checked only by the number of rows it names).

    .venv/bin/python -I beale/ledger_tables.py             # check all four; exit 1 and list every difference
    .venv/bin/python -I beale/ledger_tables.py --write     # rewrite (1) to (3) from the JSON, then check (4)

Edit a row in the JSON, never in the Markdown, then run --write.

Run it after every change to a row's status. It never edits the verdict: a difference there is fixed by hand,
as the verdict's prose names rows and not only counts. No third-party packages, no network.
"""
import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
J = ROOT / "results" / "hypothesis_ledger.json"
M = ROOT / "results" / "hypothesis_ledger.md"
V = ROOT / "results" / "final_verdict.md"
STATUSES = ["closed", "evidence against", "too weak to decide", "not excluded", "unclear", "open", "running",
            "planned", "needs outside access", "untestable", "excluded", "done", "established"]
CORE = ["closed", "evidence against", "too weak to decide"]


def counts(rows):
    by = collections.Counter(r["status"] for r in rows)
    fam = collections.defaultdict(collections.Counter)
    for r in rows:
        fam[r["family"]][r["status"]] += 1
    return by, fam


def table_cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def other_named(text):
    """Number of rows the verdict's 'Other' cell names: the leading integers of '2 done (...), 1 planned (...)'."""
    if text.strip().isdigit():
        return int(text.strip())
    return sum(int(n) for n in re.findall(r"(?:^|, )(\d+) [a-z][a-z -]*?(?: \(|,|$)", text.strip()))


HEADER = ("| ID | Cipher(s) | Hypothesis | Method; coverage | Statistic; threshold | Control power | Best result "
          "| Status | Source |")
SEP = "|---|---|---|---|---|---|---|---|---|"
BEGIN, END = "## Ledger by family", "## Gaps"


def _esc(x):
    return str(x).replace("\\|", "|").replace("|", "\\|").replace("\n", " ").strip()


def _num(hid):
    m = re.match(r"H(\d+)([a-z]?)", hid)
    return (int(m.group(1)), m.group(2))


def render_row(r):
    """One Markdown table line for a ledger row. Every field shown comes from the JSON row."""
    method, cov = r.get("method") or "-", r.get("coverage") or "-"
    if method != "-" and cov != "-":
        mc = _esc(method) + " <br>*Coverage:* " + _esc(cov)
    else:
        mc = _esc(method if method != "-" else cov)
    parts = []
    best = r.get("best_result") or "-"
    if best != "-" or not (r.get("suggested_test") or r.get("result_m8")):
        parts.append(_esc(best))
    if r.get("notes"):
        parts.append("*Note:* " + _esc(r["notes"]))
    if r.get("suggested_test"):
        parts.append("*Suggested test:* " + _esc(r["suggested_test"]))
    if r.get("result_m8"):
        parts.append("*M8 result:* " + _esc(r["result_m8"]))
    status = "**%s**<br><sub>%s</sub>" % (r["status"], _esc(r.get("status_basis") or "-"))
    cells = [r["id"], ", ".join(r.get("ciphers") or []) or "n/a", _esc(r["hypothesis"]), mc,
             _esc(r.get("statistic_threshold") or "-"), _esc(r.get("control_power") or "-"), " <br>".join(parts),
             status, _esc(r.get("source") or "-")]
    return "| " + " | ".join(cells) + " |"


def family_order(d, rows):
    order = list(d.get("summary", {}).get("by_family", {}))
    return order + [f for f in dict.fromkeys(r["family"] for r in rows) if f not in order]


def render_families(d, rows):
    out = [BEGIN, ""]
    for f in family_order(d, rows):
        mine = sorted((r for r in rows if r["family"] == f), key=lambda r: _num(r["id"]))
        if not mine:
            continue
        out += ["### %s (%d rows)" % (f, len(mine)), "", HEADER, SEP] + [render_row(r) for r in mine] + [""]
    return out


def md_rows(lines, d, rows, problems, write):
    """Check or rewrite the 'Ledger by family' section and the row-count line."""
    try:
        a, b = lines.index(BEGIN), lines.index(END)
    except ValueError:
        problems.append("ledger md: section markers not found")
        return lines
    want = render_families(d, rows)
    if lines[a:b] != want:
        have = {m.group(1): l for l in lines[a:b] for m in [re.match(r"\| (H\d+[a-z]?) \|", l)] if m}
        bad = [r["id"] for r in rows if have.get(r["id"]) != render_row(r)]
        problems.append("ledger md rows: %d row(s) differ from the JSON (%s%s) or a section heading or order differs"
                        % (len(bad), ", ".join(bad[:12]), ", ..." if len(bad) > 12 else ""))
        if write:
            lines = lines[:a] + want + lines[b:]
    for i, l in enumerate(lines):
        if re.fullmatch(r"\*\*\d+ rows\.\*\*", l.strip()) and l.strip() != "**%d rows.**" % len(rows):
            problems.append("ledger md: row-count line says %s" % l.strip())
            if write:
                lines[i] = "**%d rows.**" % len(rows)
    return lines


def check_json(d, by, fam, problems):
    s = d.get("summary", {})
    if s.get("n_rows") != sum(by.values()):
        problems.append("JSON summary.n_rows is %s, rows say %d" % (s.get("n_rows"), sum(by.values())))
    if {k: v for k, v in s.get("by_family", {}).items() if v} != {k: sum(v.values()) for k, v in fam.items()}:
        problems.append("JSON summary.by_family differs from the rows")
    if {k: v for k, v in s.get("by_status", {}).items() if v} != dict(by):
        problems.append("JSON summary.by_status differs from the rows")
    got = {k: {a: b for a, b in v.items() if b} for k, v in s.get("family_by_status", {}).items()}
    if got != {k: dict(v) for k, v in fam.items()}:
        problems.append("JSON summary.family_by_status differs from the rows")


def md_tables(lines, rows_n, by, fam, problems, write):
    # status table: "| closed | 111 |" ... "| **total** | **267** |"
    for i, l in enumerate(lines):
        c = table_cells(l) if l.startswith("|") else []
        if len(c) == 2 and c[0] in STATUSES and c[1].isdigit():
            want = by.get(c[0], 0)
            if int(c[1]) != want:
                problems.append("ledger md status table: %s is %s, rows say %d" % (c[0], c[1], want))
                if write:
                    lines[i] = "| %s | %d |" % (c[0], want)
        if len(c) == 2 and c[0] == "**total**":
            if c[1] != "**%d**" % rows_n:
                problems.append("ledger md status table: total is %s, rows say %d" % (c[1], rows_n))
                if write:
                    lines[i] = "| **total** | **%d** |" % rows_n
    # family table
    hdr = [i for i, l in enumerate(lines) if l.startswith("| Family | closed")]
    if not hdr:
        problems.append("ledger md: family table not found")
        return
    cols = table_cells(lines[hdr[0]])
    for i in range(hdr[0] + 2, len(lines)):
        if not lines[i].startswith("| "):
            break
        c = table_cells(lines[i])
        f = c[0]
        if f not in fam:
            continue
        vals = [f] + [str(fam[f][s]) if fam[f].get(s) else "" for s in cols[1:-1]] + [str(sum(fam[f].values()))]
        if c != vals:
            problems.append("ledger md family table: row '%s' differs from the rows" % f)
            if write:
                lines[i] = "| " + " | ".join(vals) + " |"


def check_verdict(rows_n, by, fam, problems):
    lines = V.read_text(encoding="utf-8").split("\n")
    hdr = [i for i, l in enumerate(lines) if l.startswith("| Family | Rows | Closed")]
    if not hdr:
        problems.append("verdict: family table not found")
        return
    for i in range(hdr[0] + 2, len(lines)):
        if not lines[i].startswith("| "):
            break
        c = table_cells(lines[i])
        name = c[0].replace("*", "")
        if name == "total":
            want = [str(rows_n), str(by["closed"]), str(by["evidence against"]), str(by["too weak to decide"])]
            got = [x.replace("*", "") for x in c[1:5]]
            other = rows_n - sum(by[s] for s in CORE)
            if got != want or other_named(c[5].replace("*", "")) != other:
                problems.append("verdict total row: %s (Other names %d) vs rows %s (Other %d)"
                                % (got, other_named(c[5].replace("*", "")), want, other))
        elif name in fam:
            f = fam[name]
            want = [str(sum(f.values()))] + [str(f.get(s, 0)) for s in CORE]
            other = sum(f.values()) - sum(f.get(s, 0) for s in CORE)
            named = other_named(c[5]) if c[5] not in ("—", "-", "") else 0
            if c[1:5] != want or named != other:
                problems.append("verdict row '%s': %s (Other names %d) vs rows %s (Other %d)"
                                % (name, c[1:5], named, want, other))
        else:
            problems.append("verdict: family '%s' is not in the ledger" % name)


def main(argv):
    write = "--write" in argv
    d = json.loads(J.read_text(encoding="utf-8"))
    rows = d["rows"]
    by, fam = counts(rows)
    problems = []
    check_json(d, by, fam, problems)
    lines = M.read_text(encoding="utf-8").split("\n")
    md_tables(lines, len(rows), by, fam, problems, write)
    lines = md_rows(lines, d, rows, problems, write)
    if write:
        import datetime
        d.setdefault("summary", {})
        order = family_order(d, rows)
        d["summary"]["n_rows"] = len(rows)
        d["summary"]["by_family"] = {f: sum(fam[f].values()) for f in order if f in fam}
        d["summary"]["generated"] = d["summary"]["updated"] = datetime.date.today().isoformat()
        d["summary"]["by_status"] = dict(by)
        d["summary"]["family_by_status"] = {k: dict(v) for k, v in fam.items()}
        J.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
        M.write_text("\n".join(lines), encoding="utf-8")
        problems = [p for p in problems if p.startswith("verdict")]
    check_verdict(len(rows), by, fam, problems)
    for p in problems:
        print("DIFF:", p)
    print("%d rows; %s" % (len(rows), "consistent" if not problems else "%d difference(s)" % len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
