"""M8.78 (H296), stage B: the period-spelling scorer.

A Witten-Bell interpolated letter model of orders 1-7 trained on group B only (the Clark entries of PG 8419,
see beale/m878_channel.py), mixed into M8.9's standard order-7 model at every order the solver uses:
    P_mix(x | h) = lam * P_std(x | h) + (1 - lam) * P_period(x | h)
for the order-7 table (on M8.9's own context index; contexts outside it back off to the mixed order-6 table, as
in M8.9), and the dense order-6, -5 and -4 tables. Quantized like M8.9 (0.08 nat steps, cap 255).
lam is tuned on synthetic plaintexts only: held-out passages spelled with channel B (the tuning channel, built
from the same writer as the scorer and disjoint from the control channel A). The rule: the lam in LAMS with the
highest mean order-7 log-likelihood per letter on 200 channel-B-spelled passages (prose and name lists).

    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m878_lm.py build     # tables for every lam in LAMS
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m878_lm.py tune      # -> data/derived/period_spelling/lam.json
The solver is pointed at a mixed model by `use_mixed(lam)` (sets beale.keyless_b3._LM in this process only;
keyless_b3.py itself is not changed).
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m878_sources as SRC  # noqa: E402

OUT = SRC.OUT
LAMS = (0.98, 0.95, 0.9, 0.8, 0.6)
STEP = 0.08


def group_letters(g="B"):
    t = SRC.norm((OUT / f"group_{g}.txt").read_text()).lower().encode("ascii", "ignore")
    a = np.frombuffer(t, np.uint8)
    a = a[(a >= 97) & (a <= 122)].astype(np.int64) - 97
    return a


def count_tables(a):
    """For context lengths m = 0..6: sorted context codes and their 26 next-letter counts (int32)."""
    tabs = []
    for m in range(7):
        n = len(a) - m
        code = np.zeros(n, np.int64)
        for j in range(m):
            code = code * 26 + a[j:j + n]
        nxt = a[m:m + n]
        full = code * 26 + nxt
        u, c = np.unique(full, return_counts=True)
        ctxs, inv = np.unique(u // 26, return_inverse=True)
        cnt = np.zeros((len(ctxs), 26), np.int32)
        cnt[inv, u % 26] = c
        tabs.append((ctxs, cnt))
    return tabs


@njit(cache=True)
def _find(arr, x):
    i = np.searchsorted(arr, x)
    if i < len(arr) and arr[i] == x:
        return i
    return -1


@njit(cache=True)
def _pper(h, m, C0, C1, C2, C3, C4, C5, C6, K0, K1, K2, K3, K4, K5, K6, out):
    """Witten-Bell P_period(. | h) for the context code h of length m (letters base 26) -> out[26]."""
    # order 0: uniform-smoothed unigram
    tot = 0.0
    for x in range(26):
        tot += K0[0, x]
    for x in range(26):
        out[x] = (K0[0, x] + 1.0) / (tot + 26.0)
    for k in range(1, m + 1):
        hk = h % (26 ** k)
        if k == 1:
            i = _find(C1, hk); K = K1
        elif k == 2:
            i = _find(C2, hk); K = K2
        elif k == 3:
            i = _find(C3, hk); K = K3
        elif k == 4:
            i = _find(C4, hk); K = K4
        elif k == 5:
            i = _find(C5, hk); K = K5
        else:
            i = _find(C6, hk); K = K6
        if i < 0:
            break
        c, u = 0.0, 0.0
        for x in range(26):
            c += K[i, x]
            if K[i, x] > 0:
                u += 1.0
        for x in range(26):
            out[x] = (K[i, x] + u * out[x]) / (c + u)
    return out


@njit(parallel=True, cache=True)
def _mix_rows(hs, m, std_q, lam, C0, C1, C2, C3, C4, C5, C6, K0, K1, K2, K3, K4, K5, K6, out_q):
    """Rows r: context hs[r] (length m); std_q[r*26 + x] quantized -ln P_std -> out_q (mixed, quantized)."""
    for r in prange(len(hs)):
        p = np.empty(26)
        _pper(hs[r], m, C0, C1, C2, C3, C4, C5, C6, K0, K1, K2, K3, K4, K5, K6, p)
        for x in range(26):
            ps = np.exp(-STEP * std_q[r * 26 + x])
            v = -np.log(lam * ps + (1.0 - lam) * p[x]) / STEP
            q = int(v + 0.5)
            out_q[r * 26 + x] = 255 if q > 255 else (0 if q < 0 else q)


def _flat(tabs):
    C = [t[0] for t in tabs]
    K = [t[1] for t in tabs]
    return C + K


def build(lams=LAMS):
    from beale.keyless_b3 import lm
    from beale.keyless_lm import _quant_all
    a = group_letters("B")
    tabs = count_tables(a)
    F = _flat(tabs)
    M = lm()
    ctx = np.asarray(M["ctx"])
    t0 = time.time()
    codes6 = np.nonzero(ctx >= 0)[0].astype(np.int64)
    rows = ctx[codes6].astype(np.int64)
    order = np.argsort(rows)
    codes6 = codes6[order]   # codes6[r] = context of table-7 row r
    assert np.array_equal(rows[order], np.arange(len(rows)))
    print("order-7 contexts", len(codes6), f"{time.time() - t0:.0f}s", flush=True)
    tab7, tab6 = np.asarray(M["tab7"]), np.asarray(M["tab6"])
    tab5, tab4 = M["tab5"], M["tab4"]
    h5 = np.arange(26 ** 5, dtype=np.int64)
    h4 = np.arange(26 ** 4, dtype=np.int64)
    h3 = np.arange(26 ** 3, dtype=np.int64)
    meta = {"group_B_letters": int(len(a)), "lams": list(lams)}
    for lam in lams:
        d = OUT / f"lm_mix_{lam}"
        if (d / "DONE").exists():
            continue
        d.mkdir(parents=True, exist_ok=True)
        for name, hs, m, std in (("tab4", h3, 3, tab4), ("tab5", h4, 4, tab5), ("tab6", h5, 5, tab6),
                                 ("tab7", codes6, 6, tab7)):
            out = np.empty(len(std), np.uint8)
            _mix_rows(hs, m, std, float(lam), *F, out)
            out.tofile(d / f"{name}.u8")
            print(lam, name, f"{time.time() - t0:.0f}s", flush=True)
        (d / "DONE").write_text(json.dumps(meta))
    (OUT / "lm_mix_meta.json").write_text(json.dumps(meta, indent=1))


def mixed_tables(lam):
    d = OUT / f"lm_mix_{lam}"
    return {k: np.memmap(d / f"{k}.u8", dtype=np.uint8, mode="r") for k in ("tab4", "tab5", "tab6", "tab7")}


def use_mixed(lam):
    """Point beale.keyless_b3's solver (this process only) at the mixed model."""
    import beale.keyless_b3 as KB
    M = dict(KB.lm())
    T = mixed_tables(lam)
    for k in T:
        M[k] = np.asarray(T[k])
    M["mixed_lam"] = lam
    KB._LM = M
    return M


def use_standard():
    import beale.keyless_b3 as KB
    if KB._LM is not None and "mixed_lam" in KB._LM:
        KB._LM = None
    return KB.lm()


def tune(npass=100):
    from beale import m878_channel as CH
    from beale.keyless_lm import text_logprob
    from beale.keyless_b3 import lm
    rng = np.random.default_rng(20261210)
    P = []
    for i in range(npass):
        for kind in ("prose", "names"):
            c, p, _ = CH.plain_pair(rng, 618, kind, "B")
            P.append((kind, c, p))
    M = lm()
    ctx = np.asarray(M["ctx"])
    res = {}
    for lam in (1.0,) + LAMS:
        if lam == 1.0:
            t7, t6 = np.asarray(M["tab7"]), np.asarray(M["tab6"])
        else:
            T = mixed_tables(lam)
            t7, t6 = np.asarray(T["tab7"]), np.asarray(T["tab6"])
        r = {}
        for kind in ("prose", "names"):
            for arm, j in (("clean", 1), ("periodB", 2)):
                v = [text_logprob(x[j], ctx, t7, t6) for x in P if x[0] == kind]
                r[f"{kind}_{arm}"] = float(np.mean([s / m for s, m in v]))
        r["periodB_mean"] = (r["prose_periodB"] + r["names_periodB"]) / 2
        res[str(lam)] = r
        print(lam, {k: round(v, 4) for k, v in r.items()}, flush=True)
    best = max(LAMS, key=lambda l: res[str(l)]["periodB_mean"])
    out = {"rule": "lam in LAMS maximizing mean order-7 log-likelihood per letter on channel-B-spelled held-out "
                   "passages (100 prose + 100 name lists, 618 letters)", "results": res, "lam": best,
           "frozen_at": time.strftime("%Y-%m-%d %H:%M")}
    (OUT / "lam.json").write_text(json.dumps(out, indent=1))
    print("lam =", best)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "tune"])
    a = ap.parse_args()
    {"build": build, "tune": tune}[a.cmd]()
