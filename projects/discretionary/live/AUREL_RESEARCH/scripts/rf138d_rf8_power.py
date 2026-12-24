# -*- coding: utf-8 -*-
"""
[rf138d] RF9 = RF8（11月 vs 非11月 の直接対比）の陽性対照 / MDE。
RF7 が「RF2（full vs 除外）は M15 では α=1 でも発火しない」を示した。
ならば判定は RF8 の検出力にかかる。**RF8 が発火する α** を測らないと、
「RF8 も帯の中 ⇒ 11月は普通」は言えない（検出力ゼロの可能性）。
出力: data/rf138d_rf8_power.md / .json    読取のみ
"""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf138_common import (DATA, LANES, load_full, make_byday, derive, rho_safe, spearman, pct)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

SEED = 20261224
FREEZE = "2026-12-24 06:00:00"
B_PERM = 1500
RES = {"freeze": FREEZE, "seed": SEED}

say("# [rf138d] RF9 — RF8（直接対比）の陽性対照 / MDE")
say("")
say("RF7 の結果: **RF2（full vs 11月除外）は M15 では α=1（11月の `hold` を完全反転）でも発火しない**。")
say("⇒ RF2 の null は「11月は普通」の証拠にならない。判定は **RF8（ρ_11月 − ρ_非11月）の検出力**にかかる。")
say("同じ α グリッドで RF8 を回し、**どの汚染強度から発火するか**を測る。")
say("")
say("| 車線 | 量 | α | ρ(11月) | ρ(非11月) | 差 | 帰無 90% 帯 | 両側 p | 発火(p<0.10) |")
say("|---|---|---|---|---|---|---|---|---|")

RES["RF9"] = {}
for lname, fn in LANES:
    S, ROWS = load_full(fn, FREEZE)
    D = derive(ROWS, make_byday(S))
    days = np.array(sorted(set(D["DAY"].tolist())))
    is_nov = np.array([d.startswith("2026-11") for d in days])
    k = int(is_nov.sum())
    novset = set(days[is_nov].tolist())
    mn = np.array([d in novset for d in D["DAY"]])
    o = {}
    for qname, xk, yk in (("N_hold", "N", "HOLD"), ("N_R", "N", "R")):
        X, Y0 = D[xk], D[yk]
        oo = {}
        for alpha in (0.0, 0.25, 0.5, 0.75, 1.0):
            rg = np.random.default_rng(SEED + 997)
            Y = Y0.copy()
            idx = np.where(mn & np.isfinite(Y0))[0]
            if len(idx) >= 10:
                v = Y0[idx]
                rev = v[np.argsort(np.argsort(v))[::-1]]
                flip = rg.random(len(idx)) < alpha
                Y[idx[flip]] = rev[flip]

            def contrast(ns):
                m1 = np.array([d in ns for d in D["DAY"]])
                a, na = rho_safe(X[m1], Y[m1], nmin=25)
                b, nb = rho_safe(X[~m1], Y[~m1], nmin=25)
                return a, b

            r1, r2 = contrast(novset)
            if not (np.isfinite(r1) and np.isfinite(r2)):
                continue
            obs = r1 - r2
            rg2 = np.random.default_rng(SEED + 31)
            null = []
            for _ in range(B_PERM):
                a, b = contrast(set(rg2.choice(days, k, replace=False).tolist()))
                if np.isfinite(a) and np.isfinite(b):
                    null.append(a - b)
            null = np.array(null)
            lo, _, hi = pct(null, (5, 50, 95))
            c = float(np.mean(null))
            p = float((np.sum(np.abs(null - c) >= abs(obs - c)) + 1) / (len(null) + 1))
            say("| %s | ρ(%s,%s) | %.2f | %+.4f | %+.4f | %+.4f | [%+.4f, %+.4f] | %.4f | %s |" % (
                lname, xk, yk, alpha, r1, r2, obs, lo, hi, p, "**YES**" if p < 0.10 else "no"))
            oo["%.2f" % alpha] = dict(rho_nov=r1, rho_non=r2, diff=obs, band=[lo, hi], p=p, fire=bool(p < 0.10))
        fired = [a for a, v in oo.items() if v["fire"]]
        say("| %s | ρ(%s,%s) | **α\\* = %s** | | | | | | |" % (
            lname, xk, yk, (min(fired) if fired else "発火せず")))
        o[qname] = dict(grid=oo, alpha_star=(min(fired) if fired else None))
    RES["RF9"][lname] = o
say("")

say("_実行 %.1f 秒・発注ゼロ・本番ファイル無改変・新規 scan ゼロ_" % (time.time() - T0))
open(os.path.join(DATA, "rf138d_rf8_power.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


def _clean(o):
    if isinstance(o, float):
        return None if not np.isfinite(o) else o
    if isinstance(o, (np.floating, np.integer)):
        return _clean(float(o))
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    return o


json.dump(_clean(RES), open(os.path.join(DATA, "rf138d_rf8_power.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\nwrote data/rf138d_rf8_power.{md,json}")
