# -*- coding: utf-8 -*-
"""
[rf138c] RF7 = 自己反証（私の RF2 の検出力 / MDE を陽性対照で測る）
         RF8 = 11月 vs 非11月 の**直接対比**（c138 も私の RF2 も使わなかった、より強い設計・探索扱い）
事前固定: data/rf138_prereg.md（RF8 は事後に追加した探索 ⇒ 主張は多重性補正つきで弱く）
出力: data/rf138c_mde_and_contrast.md / .json    読取のみ
"""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf138_common import (DATA, LANES, load_full, make_byday, derive, rho_safe, spearman, rankdata, pct)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

SEED = 20261224
FREEZE = "2026-12-24 06:00:00"
B_PLACEBO = 600
B_PERM = 2000
RES = {"freeze": FREEZE, "seed": SEED}

say("# [rf138c] RF7 自己反証（RF2 の MDE）/ RF8 11月 vs 非11月 の直接対比")
say("")
say("凍結 `%s`・seed %d・読取のみ" % (FREEZE, SEED))
say("")

LANE = {}
for lname, fn in LANES:
    S, ROWS = load_full(fn, FREEZE)
    bd = make_byday(S)
    D = derive(ROWS, bd)
    LANE[lname] = (S, ROWS, D)

# ================= RF8 先（RF7 の対照に使うため）=================
say("## RF8 — 11月 vs 非11月 の**直接対比**（探索・事後追加）")
say("")
say("c138 は「full vs 11月除外」を見た。私の RF2 も同じ。だが**本当に問うべきは")
say("`ρ_11月` と `ρ_非11月` が違うか**であり、こちらの方が検出力が高い（full は両者の混合なので差が薄まる）。")
say("帰無 = **日ラベル（11月/非11月）を日単位で置換**（群の日数を保存・建玉の日クラスタを保存）。B=%d・両側。" % B_PERM)
say("")
say("| 車線 | 量 | ρ(11月) n | ρ(非11月) n | 差 | 帰無 90% 帯 | 両側 p | 生 判定 |")
say("|---|---|---|---|---|---|---|---|")

PAIRS = [("N_hold", "N", "HOLD"), ("gap_hold", "GAP", "HOLD"), ("P_hold", "ORD", "HOLD"),
         ("N_R", "N", "R"), ("gap_R", "GAP", "R")]
RES["RF8"] = {}
raw_ps = []
for lname, fn in LANES:
    S, ROWS, D = LANE[lname]
    days = np.array(sorted(set(D["DAY"].tolist())))
    is_nov = np.array([d.startswith("2026-11") for d in days])
    k = int(is_nov.sum())
    o = {}
    for pname, xk, yk in PAIRS:
        X, Y = D[xk], D[yk]
        def contrast(novdays):
            mn = np.array([d in novdays for d in D["DAY"]])
            r1, n1 = rho_safe(X[mn], Y[mn], nmin=25)
            r2, n2 = rho_safe(X[~mn], Y[~mn], nmin=25)
            return r1, n1, r2, n2
        r1, n1, r2, n2 = contrast(set(days[is_nov].tolist()))
        if not (np.isfinite(r1) and np.isfinite(r2)):
            continue
        obs = r1 - r2
        rg = np.random.default_rng(SEED + 31)
        null = []
        for _ in range(B_PERM):
            pick = set(rg.choice(days, k, replace=False).tolist())
            a, _, b, _ = contrast(pick)
            if np.isfinite(a) and np.isfinite(b):
                null.append(a - b)
        null = np.array(null)
        lo, _, hi = pct(null, (5, 50, 95))
        p = float((np.sum(np.abs(null - np.mean(null)) >= abs(obs - np.mean(null))) + 1) / (len(null) + 1))
        out = "**帯の外**" if (obs < lo or obs > hi) else "帯の中"
        say("| %s | ρ(%s,%s) | %+.4f (%d) | %+.4f (%d) | %+.4f | [%+.4f, %+.4f] | %.4f | %s |" % (
            lname, xk, yk, r1, n1, r2, n2, obs, lo, hi, p, out))
        o[pname] = dict(rho_nov=r1, n_nov=n1, rho_non=r2, n_non=n2, diff=obs,
                        band=[lo, hi], p=p, out=out, nnull=len(null))
        raw_ps.append((lname, pname, p))
    RES["RF8"][lname] = o
say("")


def holm(ps):
    o = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0.0
    for r, i in enumerate(o):
        run = max(run, (m - r) * ps[i]); adj[i] = min(1.0, run)
    return adj


if raw_ps:
    ps = np.array([p for _, _, p in raw_ps]); ha = holm(ps)
    say("**多重性（RF8 は %d 検定・探索なので必須）**: " % len(ps) +
        " / ".join("%s %s Holm=%.3f" % (l, n, h) for (l, n, _), h in zip(raw_ps, ha)))
    say("")
    say("**Holm(0.10) 通過 = %d / %d**" % (int(np.sum(ha < 0.10)), len(ps)))
    say("")
    RES["RF8_holm"] = [dict(lane=l, name=n, p=p, holm=float(h)) for (l, n, p), h in zip(raw_ps, ha)]

# ================= RF7 自己反証: RF2 の MDE =================
say("## RF7 — ★自己反証: 「11月は普通」という私の結論は、**私の検定が何も見えないだけ**ではないか")
say("")
say("陽性対照で **RF2 の最小検出効果（MDE）** を測る。合成世界を作る:")
say("11 月の行だけ `hold` の順位を **α の確率で反転方向へ入替える**（α=0 は実データ・α=1 は 11 月内で完全反転）。")
say("各 α について `ρ(N,hold)` の Δρ(11月除外) と、**同じ合成世界で引き直した P-rand プラセボ**の百分位を出す。")
say("α* = 百分位が 95 を超える最小の α ＝ **私の検定が検出できる汚染の大きさ**。")
say("")
say("| 車線 | α | ρ(N,hold) 合成 full | 11月除外 | Δρ | P-rand p95 | 百分位 | 発火 |")
say("|---|---|---|---|---|---|---|---|")
RES["RF7"] = {}
for lname, fn in LANES:
    S, ROWS, D = LANE[lname]
    alldays = sorted(set(D["DAY"].tolist()))
    novdays = set(d for d in alldays if d.startswith("2026-11"))
    k = len(novdays)
    mn = np.array([d in novdays for d in D["DAY"]])
    N, HOLD = D["N"], D["HOLD"]
    o = {}
    for alpha in (0.0, 0.25, 0.5, 0.75, 1.0):
        rg = np.random.default_rng(SEED + 997)
        H = HOLD.copy()
        idx = np.where(mn & np.isfinite(HOLD))[0]
        if len(idx) >= 10:
            v = HOLD[idx]
            rev = v[np.argsort(np.argsort(v))[::-1]]        # 順位反転版
            flip = rg.random(len(idx)) < alpha
            H[idx[flip]] = rev[flip]
        def est(dropset):
            m = ~np.array([d in dropset for d in D["DAY"]]) & np.isfinite(N) & np.isfinite(H)
            if m.sum() < 30:
                return np.nan
            # N は検出集合から作られるので、日を落としたら他日の N は不変（日内集計）
            return spearman(N[m], H[m])
        full = est(set())
        nonov = est(novdays)
        dreal = nonov - full
        rg2 = np.random.default_rng(SEED + 555)
        pr = []
        for _ in range(B_PLACEBO):
            ds = set(rg2.choice(alldays, k, replace=False).tolist())
            e = est(ds)
            if np.isfinite(e):
                pr.append(abs(e - full))
        pr = np.array(pr)
        q95 = float(np.percentile(pr, 95)) if len(pr) else np.nan
        pc = 100.0 * float(np.mean(pr <= abs(dreal))) if len(pr) else np.nan
        say("| %s | %.2f | %+.4f | %+.4f | %+.4f | %.4f | **%.1f** | %s |" % (
            lname, alpha, full, nonov, dreal, q95, pc, "**YES**" if pc >= 95 else "no"))
        o["%.2f" % alpha] = dict(full=full, nonov=nonov, delta=dreal, p95=q95, pctile=pc, fire=bool(pc >= 95))
    fired = [a for a, v in o.items() if v["fire"]]
    say("| %s | **α\\* = %s** | | | | | | |" % (lname, (min(fired) if fired else "発火せず(α=1 でも不可)")))
    RES["RF7"][lname] = dict(grid=o, alpha_star=(min(fired) if fired else None))
say("")

say("_実行 %.1f 秒・発注ゼロ・本番ファイル無改変・新規 scan ゼロ_" % (time.time() - T0))
open(os.path.join(DATA, "rf138c_mde_and_contrast.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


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


json.dump(_clean(RES), open(os.path.join(DATA, "rf138c_mde_and_contrast.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\nwrote data/rf138c_mde_and_contrast.{md,json}")
