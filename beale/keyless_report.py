"""M8.9: aggregate the keyless-solver runs (data/derived/keyless_b3/runs/) into results/keyless_b3.json and
print the markdown tables used in results/keyless_b3.md.

    .venv/bin/python -m beale.keyless_b3 report
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.keyless_b3 import OUT, load_runs  # noqa: E402

JSON = ROOT / "results/keyless_b3.json"


def _q(v, qs=(0.25, 0.5, 0.75)):
    v = np.asarray(v, float)
    return [round(float(np.quantile(v, q)), 3) for q in qs] if len(v) else []


def _stat(r):
    return r["lm_per_letter"]


def summarize_tune():
    R = load_runs("tune")
    g = defaultdict(list)
    for r in R:
        j = r["job"]
        tag = j.get("tag") or "_".join(f"{k}{v}" for k, v in j["cfg"].items())
        g[(tag, j["kind"], j["n"], j["ratio"])].append(r)
    rows = []
    for (tag, kind, n, ratio), rs in sorted(g.items()):
        rows.append({"cfg": tag, "kind": kind, "n": n, "ratio": ratio, "runs": len(rs),
                     "acc_mean": round(float(np.mean([r["acc"] for r in rs])), 3),
                     "acc_each": [round(r["acc"], 3) for r in rs],
                     "search_ok": int(sum(r["search_ok"] for r in rs)),
                     "secs_mean": round(float(np.mean([r["secs"] for r in rs])), 1)})
    return rows


def summarize_simple(phase, key):
    R = load_runs(phase)
    g = defaultdict(list)
    for r in R:
        g[key(r)].append(r)
    return g


def null_stats(vals):
    v = np.asarray(vals, float)
    return {"n": int(len(v)), "mean": round(float(v.mean()), 4), "sd": round(float(v.std(ddof=1)), 4),
            "max": round(float(v.max()), 4), "q99_normal": round(float(v.mean() + 2.326 * v.std(ddof=1)), 4)}


def report():
    out = {}
    fz = OUT / "frozen_config.json"
    out["frozen_config"] = json.loads(fz.read_text()) if fz.exists() else None
    meta = OUT / "lm/lm_meta.json"
    out["lm"] = json.loads(meta.read_text()) if meta.exists() else None
    xe = OUT / "lm/heldout_xent.json"
    out["lm_heldout_xent"] = json.loads(xe.read_text()) if xe.exists() else None
    out["tune"] = summarize_tune()
    # ---- B2 gate
    b2 = {}
    for r in load_runs("b2"):
        j = r["job"]
        key = f"{j['n']}_{'shuffled' if j.get('shuffle') else 'real'}"
        b2.setdefault(key, []).append({"acc": r.get("acc"), "lm_per_letter": r["lm_per_letter"], "score": r["score"],
                                       "search_ok": r.get("search_ok"), "text": r["text"][:200]})
    out["b2_gate"] = b2
    # ---- curve
    cur = defaultdict(list)
    for r in load_runs("curve"):
        j = r["job"]
        kind = "shuffled" if j.get("shuffle") else j["kind"]
        cur[(kind, j["n"], j["ratio"])].append(r)
    curve = []
    for (kind, n, ratio), rs in sorted(cur.items()):
        row = {"kind": kind, "n": n, "ratio_target": ratio, "runs": len(rs),
               "ratio_actual": round(float(np.mean([r["k"] / r["n"] for r in rs])), 3),
               "lm_per_letter": [round(_stat(r), 3) for r in rs]}
        if kind != "shuffled":
            row["acc"] = [round(r["acc"], 3) for r in rs]
            row["acc_mean"] = round(float(np.mean(row["acc"])), 3)
            row["search_ok"] = int(sum(r["search_ok"] for r in rs))
        curve.append(row)
    out["curve"] = curve
    # ---- power, nulls, targets
    pw = defaultdict(list)
    for r in load_runs("power"):
        j = r["job"]
        pw[(j["conf"], j["kind"], j["n"])].append(r)
    out["power"] = {f"{c}|{k}|{n}": {"acc": [round(r["acc"], 3) for r in rs],
                                     "lm_per_letter": [round(_stat(r), 4) for r in rs],
                                     "coverage": [round(r["coverage"], 3) for r in rs]}
                    for (c, k, n), rs in sorted(pw.items())}
    nl = defaultdict(list)
    for r in load_runs("null"):
        j = r["job"]
        kind = ("shuf" if j.get("shuffle") else "") + j["target"]
        nl[(j["conf"], kind)].append(r)
    out["null"] = {f"{c}|{k}": {**null_stats([_stat(r) for r in rs]),
                                "values": [round(_stat(r), 4) for r in rs],
                                "coverage": [round(r["coverage"], 3) for r in rs],
                                "k": [r["k"] for r in rs]}
                   for (c, k), rs in sorted(nl.items())}
    th = OUT / "thresholds.json"
    out["thresholds"] = json.loads(th.read_text()) if th.exists() else None
    tg = defaultdict(list)
    for r in load_runs("target"):
        j = r["job"]
        tg[(j["conf"], j["target"])].append({"lm_per_letter": r["lm_per_letter"], "score": r["score"],
                                             "coverage": r["coverage"], "text": r["text"],
                                             "restart_agreement": r["restart_agreement"]})
    out["target"] = {f"{c}|{t}": v for (c, t), v in sorted(tg.items())}
    extra = OUT / "extra.json"
    if extra.exists():
        out["extra"] = json.loads(extra.read_text())
    JSON.write_text(json.dumps(out, indent=1))
    print(f"wrote {JSON}")
    return out


if __name__ == "__main__":
    report()


def _md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(out)


def tables():
    """Markdown tables for results/keyless_b3.md (printed)."""
    o = json.loads(JSON.read_text()) if JSON.exists() else report()
    md = []
    # tuning
    rows = defaultdict(dict)
    for r in o["tune"]:
        rows[r["cfg"]][f"{r['kind']} {r['n']}/{r['ratio']}"] = f"{r['acc_mean']:.2f} ({r['search_ok']}/{r['runs']})"
    cells = sorted({c for v in rows.values() for c in v})
    md.append("### Tuning (mean accuracy; in brackets: runs whose best decode scores at least the true mapping)\n")
    md.append(_md_table(["config"] + cells, [[k] + [v.get(c, "") for c in cells] for k, v in rows.items()]))
    # B2
    if o["b2_gate"]:
        md.append("\n### Gate 1: B2 without its key\n")
        rr = []
        for n in (763, 618, 314):
            real = o["b2_gate"].get(f"{n}_real", [])
            sh = o["b2_gate"].get(f"{n}_shuffled", [])
            if not real:
                continue
            best = max(real, key=lambda x: x["score"])
            shs = np.array([x["lm_per_letter"] for x in sh]) if sh else np.array([np.nan])
            rr.append([n, f"{best['acc']:.3f}", ", ".join(f"{x['acc']:.3f}" for x in real),
                       f"{best['lm_per_letter']:.3f}", f"{shs.mean():.3f} ± {shs.std(ddof=1):.3f}" if len(sh) > 1 else "",
                       f"{(best['lm_per_letter'] - shs.mean()) / shs.std(ddof=1):.1f}" if len(sh) > 1 else "",
                       best["text"][:60]])
        md.append(_md_table(["numbers", "accuracy (highest-J run)", "accuracy, each run", "LM/letter",
                             "shuffled LM/letter", "z", "decode (start)"], rr))
    # curve
    if o["curve"]:
        for kind in ("prose", "names"):
            cells = {(r["n"], r["ratio_target"]): r for r in o["curve"] if r["kind"] == kind}
            ns = sorted({k[0] for k in cells})
            rs = sorted({k[1] for k in cells})
            md.append(f"\n### Gate 2: solvability curve, {kind} (mean accuracy; actual ratio in brackets)\n")
            md.append(_md_table(["n \\ ratio"] + [str(r) for r in rs],
                                [[n] + [f"{cells[(n, r)]['acc_mean']:.2f} ({cells[(n, r)]['ratio_actual']:.2f})"
                                        if (n, r) in cells else "" for r in rs] for n in ns]))
    return "\n".join(md)


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "tables":
    print(tables())


def prereg(kind="ngram"):
    """Append the frozen thresholds to results/keyless_b3.md (before the target phase runs). kind: ngram | neural."""
    from beale.keyless_b3 import OUT as _OUT
    md = ROOT / "results/keyless_b3.md"
    f = _OUT / ("thresholds.json" if kind == "ngram" else "neural/thresholds.json")
    th = json.loads(f.read_text())
    tag = f"<!-- prereg:{kind} -->"
    text = md.read_text()
    if tag in text:
        return
    lines = [f"\n{tag}", f"### Pre-registered thresholds, {kind} solver (frozen {th.get('frozen_at')}, before any "
             f"target was scored)\n"]
    if kind == "ngram":
        lines.append("| test | threshold S | shuffled null mean ± sd (max) | fabricated null mean ± sd (max) | "
                     "control power: prose | names |")
        lines.append("|---|---|---|---|---|---|")
        for key, v in th["tests"].items():
            nl = v["nulls"]
            def fmt(k):
                return f"{nl[k]['mean']:.3f} ± {nl[k]['sd']:.3f} ({nl[k]['max']:.3f})" if k in nl else ""
            pw = v["control_power"]
            pp = lambda k: f"{pw[k]['power']:.2f} (n={pw[k]['n']})" if k in pw else ""  # noqa: E731
            names = pp("names") or pp("names_cribs")
            lines.append(f"| {key} | **{v['threshold']:.3f}** | {fmt('shuffled')} | {fmt('fabricated')} | "
                         f"{pp('prose')} | {names} |")
    else:
        nl = th["nulls"]
        lines.append(f"Statistic {th['statistic']}; threshold **{th['threshold']:.3f}**; nulls "
                     + "; ".join(f"{k}: {v['mean']:.3f} ± {v['sd']:.3f} (max {v['max']:.3f}, n={v['n']})"
                                 for k, v in nl.items())
                     + "; control power " + ", ".join(f"{k} {v:.2f}" for k, v in th["control_power"].items()))
    md.write_text(text + "\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[1] == "prereg":
    prereg(sys.argv[2])
