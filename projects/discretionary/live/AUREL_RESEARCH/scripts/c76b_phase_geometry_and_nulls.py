# -*- coding: utf-8 -*-
"""
[cycle76b / 同サイクル内の自己反証（憲章 補遺 C）] c76 が自分で露出させた 3 つの弱点を壊しにいく。

攻撃 R1（c76 §6 が自分で出した交絡）: **グリッド位相は幾何と独立でない**
  （調和を q_RW に回すと 外 t −3.34・b に回すと +3.07）。T_tw = ent + s·b·risk なので
  T mod 50 は b·risk の離散構造（risk の MIN_SL_W 3.0 の塊・b の特定値）を引き継ぐ。
  → a1 を q・b の線形統制つき／b 10 分位 FE で測り直す。消えるなら c76 §1 の点推定は幾何の影。

攻撃 R2（c76 §3 の退化した帰無）: 位相 cos(2πT/50) は**ほぼ日レベルの変数**（金価格は 1 日で
  50 USD グリッドをほとんど移動しない）。日内で y を置換する「設計保存置換」は
  **識別の分散がある場所（日間成分）を固定してしまう**ので、名目 t の sd 0.632 は
  「クラスタ se が保守的」ではなく「帰無が退化」の症状の疑い。
  → ① cos50 の 日間/日内 分散分解を出す ② 周期を密に振った Wald の経験帰無分布
  （非キリ番 周期 150 本・全依存構造を保存）で観測 G=50 の分位を出す。

攻撃 R3（c76 §5 の用量反応の交絡）: m（水準の本数）は幾何と強く相関（q̄ 0.498 → 0.568・
  b̄ 1.178 → 0.817）＝「水準が多い」は「壁が近い」とほぼ同義（c72/c73 と同じ罠）。
  → b 10 分位 × u 10 分位の層固定重みで m≥1 − m=0 を測り直す ＋ Manski 境界。

データ = c76 と同一（既存キャッシュのみ）。M5 scan 無し・発注無し・書込は data/c76b_*.md のみ。seed 20261202。
"""
import os, json, time
import numpy as np
import pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c76b_phase_geometry_and_nulls.md")
rng = np.random.default_rng(20261202)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

z = np.load(os.path.join(DATA, "refute_c75_twins.npz"))
Jf = z["Jf"]; RS = z["RS"]; day_tw = z["day_tw"]; yr_tw = z["yr_tw"]
x_tw = z["x_tw"]; q_f = z["q_f"]; b_f = z["b_f"]; rk_f = z["rk_f"]; sg_f = z["sg_f"]
T_tw = z["T_tw"]; hx = z["hx"]; lx = z["lx"]; u = z["u"]; ok = z["ok"]; dec_tw = z["dec_tw"]
N = len(Jf)
zo = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
TS = zo["ts"].astype(np.int64); HI = zo["high"]; LO = zo["low"]; CL = zo["close"]
Hx288 = pd.Series(HI).rolling(288).max().shift(1).to_numpy()
Lx288 = pd.Series(LO).rolling(288).min().shift(1).to_numpy()
h24 = Hx288[Jf]; l24 = Lx288[Jf]; ent_tw = CL[Jf]
BASE = dec_tw & ok
IN = (yr_tw <= 2020) & BASE; OUTW = (yr_tw >= 2021) & BASE

say(f"# [cycle76b] 同サイクル内 自己反証 — 位相 × 幾何・退化した帰無・用量反応の交絡 — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/c76b_phase_geometry_and_nulls.py・事前固定は docstring・seed 20261202・既存キャッシュのみ)")
say("")

def fit(y, cols, msk, cl):
    i = np.flatnonzero(msk)
    X = np.column_stack([c[i] if hasattr(c, "__len__") else np.full(len(i), c) for c in cols])
    yy = np.asarray(y, float)[i]
    XtXi = np.linalg.inv(X.T @ X); beta = XtXi @ (X.T @ yy); e = yy - X @ beta
    _, inv = np.unique(np.asarray(cl)[i], return_inverse=True); nd = inv.max() + 1
    Xe = X * e[:, None]
    agg = np.column_stack([np.bincount(inv, weights=Xe[:, k], minlength=nd) for k in range(X.shape[1])])
    V = XtXi @ (agg.T @ agg) @ XtXi
    return beta, np.sqrt(np.diag(V)), V, len(i), int(nd)

ONE = np.ones(N)
C50 = np.cos(2 * np.pi * T_tw / 50.0); S50 = np.sin(2 * np.pi * T_tw / 50.0)

# ---------------- R1: 位相 × 幾何 ----------------
say("## R1 — a1 は幾何の影か（q・b の統制／b 10 分位 FE）")
say("")
def dec10(v, msk, nq=10):
    e = np.nanquantile(v[msk], np.linspace(0, 1, nq + 1)); e[0] = -np.inf; e[-1] = np.inf
    Q = np.full(len(v), -1, np.int64); f = np.isfinite(v)
    Q[f] = np.clip(np.searchsorted(e, v[f], side="right") - 1, 0, nq - 1); return Q
QB = dec10(b_f, BASE); QU = dec10(u, BASE)
say("| 窓 | 仕様 | a1 pp | se pp | t |")
say("|---|---|---|---|---|")
for wn, wm in (("在 2010-2020", IN), ("外 2021-26H1", OUTW)):
    b0, s0, _, n0, nd0 = fit(x_tw, [ONE, C50, S50], wm, day_tw)
    say(f"| {wn} | 素（c76 §1 主セル） | {100*b0[1]:+.3f} | {100*s0[1]:.3f} | {b0[1]/s0[1]:+.2f} |")
    b1, s1, _, _, _ = fit(x_tw, [ONE, C50, S50, q_f, b_f], wm, day_tw)
    say(f"| {wn} | + q_RW・b 線形 | {100*b1[1]:+.3f} | {100*s1[1]:.3f} | {b1[1]/s1[1]:+.2f} |")
    # b 10 分位 FE（ダミー 9 本）
    du = [(QB == k).astype(float) for k in range(1, 10)]
    b2, s2, _, _, _ = fit(x_tw, [ONE, C50, S50] + du, wm, day_tw)
    say(f"| {wn} | + b 10 分位 FE | {100*b2[1]:+.3f} | {100*s2[1]:.3f} | {b2[1]/s2[1]:+.2f} |")
    du2 = du + [(QU == k).astype(float) for k in range(1, 10)]
    b3, s3, _, _, _ = fit(x_tw, [ONE, C50, S50] + du2, wm, day_tw)
    say(f"| {wn} | + b × u 20 ダミー | {100*b3[1]:+.3f} | {100*s3[1]:.3f} | {b3[1]/s3[1]:+.2f} |")
say("")
# 位相が幾何に依存する度合い（R² of cos50 on geometry）
say("| 窓 | cos50 を幾何（q, b, risk, side ダミー）で説明した R² | risk = 3.00 の比率 |")
say("|---|---|---|")
for wn, wm in (("在", IN), ("外", OUTW)):
    i = np.flatnonzero(wm)
    X = np.column_stack([np.ones(len(i)), q_f[i], b_f[i], rk_f[i], sg_f[i]])
    bb = np.linalg.lstsq(X, C50[i], rcond=None)[0]; r = C50[i] - X @ bb
    r2 = 1 - r.var() / C50[i].var()
    say(f"| {wn} | {r2:.5f} | {100*float((rk_f[i]==3.0).mean()):.1f}% |")

# ---------------- R2: 帰無の退化 ----------------
say("")
say("## R2 — c76 §3 の「設計保存置換」は退化していたか（位相は日レベルの変数）")
say("")
say("| 窓 | cos50 の 日間分散シェア（日 FE の R²） | x_tw の 日間分散シェア | 日あたり双子数 中央値 |")
say("|---|---|---|---|")
for wn, wm in (("在", IN), ("外", OUTW)):
    i = np.flatnonzero(wm); _, inv = np.unique(day_tw[i], return_inverse=True)
    cnt = np.bincount(inv)
    def share(v):
        mu = np.bincount(inv, weights=v[i]) / cnt
        tot = v[i].var(); wit = (v[i] - mu[inv]).var()
        return 1 - wit / tot
    say(f"| {wn} | **{share(C50):.4f}** | {share(x_tw):.4f} | {int(np.median(cnt))} |")
say("")
say("→ 位相の分散のほぼ全部が日間にある（金は 1 日で 50 USD グリッドを動かない）。日内で y を置換する帰無は")
say("  **識別の分散がある成分を固定する** ので a1 の帰無分布が縮む（c76 §3 の 帰無 sd 0.11 pp vs クラスタ se 0.29 pp）。")
say("  → c76 §3 の『名目 t の sd 0.632 = クラスタ se は保守的』は **撤回**。日内置換はこの統計量の帰無ではない。")
say("")
say("### 周期を密に振った Wald の経験帰無（全依存構造を保存・非キリ番 150 周期）")
say("")
def wald_for(G, msk, inv, nd, i):
    th = 2 * np.pi * T_tw[i] / G
    X = np.column_stack([np.ones(len(i)), np.cos(th), np.sin(th)])
    XtXi = np.linalg.inv(X.T @ X); beta = XtXi @ (X.T @ x_tw[i]); e = x_tw[i] - X @ beta
    Xe = X * e[:, None]
    agg = np.column_stack([np.bincount(inv, weights=Xe[:, k], minlength=nd) for k in range(3)])
    V = XtXi @ (agg.T @ agg) @ XtXi
    bh = beta[1:3]; Vh = V[1:3, 1:3]
    return float(bh @ np.linalg.solve(Vh, bh)), float(beta[1]), float(np.sqrt(V[1, 1]))
GRID = [g for g in np.arange(13.0, 97.1, 0.56) if min(abs(g % 25.0), 25.0 - (g % 25.0)) > 1.5]
say(f"- 帰無周期 {len(GRID)} 本（13〜97 USD・25/50/75 の ±1.5 USD を除外）")
say("")
say("| 窓 | 観測 Wald(G=50) | 帰無 中央値 | 帰無 90% | 帰無 95% | **観測の分位** | 帰無 a1 の sd pp | クラスタ se pp | 比 |")
say("|---|---|---|---|---|---|---|---|---|")
for wn, wm in (("在 2010-2020", IN), ("外 2021-26H1", OUTW)):
    i = np.flatnonzero(wm); _, inv = np.unique(day_tw[i], return_inverse=True); nd = inv.max() + 1
    w50, a50, se50 = wald_for(50.0, wm, inv, nd, i)
    ws = np.array([wald_for(g, wm, inv, nd, i) for g in GRID])
    pct = float((ws[:, 0] <= w50).mean())
    say(f"| {wn} | {w50:.2f} | {np.median(ws[:,0]):.2f} | {np.quantile(ws[:,0],0.90):.2f} | {np.quantile(ws[:,0],0.95):.2f} | "
        f"**{100*pct:.1f}%** | {100*ws[:,1].std(ddof=1):.3f} | {100*se50:.3f} | {ws[:,1].std(ddof=1)/se50:.2f} |")
say("")
say("- 帰無が χ²₂ なら中央値 1.39・90% 4.61・95% 5.99。実測帰無の分位と比べてクラスタ se の較正を読む。")

# ---------------- R3: 用量反応の交絡 ----------------
say("")
say("## R3 — 用量反応 m は幾何の別名か（b×u 層固定重み ＋ Manski）")
say("")
dd = 0.25 * rk_f
f6 = (np.minimum(np.abs(T_tw - hx), np.abs(T_tw - lx)) <= dd) & ok
f24 = (np.minimum(np.abs(T_tw - h24), np.abs(T_tw - lx * 0 + h24 * 0 + l24)) <= dd) & np.isfinite(h24) & np.isfinite(l24)
f24 = (np.minimum(np.abs(T_tw - h24), np.abs(T_tw - l24)) <= dd) & np.isfinite(h24) & np.isfinite(l24)
dist50 = np.minimum(np.mod(T_tw, 50.0), 50.0 - np.mod(T_tw, 50.0))
frd = dist50 <= dd
m = f6.astype(int) + f24.astype(int) + frd.astype(int)
OKM = ok & np.isfinite(h24) & np.isfinite(l24)

def strat_diff(y, g, msk, strat, cl, min_cell=10):
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    st = np.asarray(strat); idx = np.flatnonzero(mm); h = np.zeros(len(yy))
    labs = np.unique(st[idx]); labs = labs[labs >= 0]
    nq = {}; dq = {}
    for L in labs:
        sel = idx[st[idx] == L]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[L] = len(sel); dq[L] = (yy[g1].mean(), yy[g0].mean(), g1, g0)
    tot = sum(nq.values())
    if tot == 0: return np.nan, np.nan, np.nan, 0.0
    delta = 0.0
    for L, n in nq.items():
        w = n / tot; m1, m0, g1, g0 = dq[L]
        delta += w * (m1 - m0)
        h[g1] = w * (yy[g1] - m1) / len(g1); h[g0] = -w * (yy[g0] - m0) / len(g0)
    use = np.flatnonzero(h != 0)
    _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
    se = float(np.sqrt((np.bincount(inv, weights=h[use]) ** 2).sum()))
    return delta, se, delta / se, tot / max(int(mm.sum()), 1)

QB2 = dec10(b_f, OKM & dec_tw); QU2 = dec10(u, OKM & dec_tw)
CELL = QB2 * 10 + QU2; CELL[(QB2 < 0) | (QU2 < 0)] = -1
say("| 窓 | 対比 | 素 Δx pp | t | **b 10 分位 層化 Δx** | t | **b×u 100 セル 層化** | t | 被覆 % |")
say("|---|---|---|---|---|---|---|---|---|")
for wn, wm0 in (("在", (yr_tw <= 2020) & OKM & dec_tw), ("外", (yr_tw >= 2021) & OKM & dec_tw)):
    for lab, g in (("m≥1 − m=0", m >= 1), ("m≥2 − m=0", m >= 2)):
        sub = wm0 & (g | (m == 0))
        d0, s0, t0_, _ = strat_diff(x_tw, g, sub, np.zeros(N, np.int64), day_tw)
        d1, s1, t1_, c1 = strat_diff(x_tw, g, sub, QB2, day_tw)
        d2, s2, t2_, c2 = strat_diff(x_tw, g, sub, CELL, day_tw)
        say(f"| {wn} | {lab} | {100*d0:+.3f} | {t0_:+.2f} | **{100*d1:+.3f}** | {t1_:+.2f} | **{100*d2:+.3f}** | {t2_:+.2f} | {100*c2:.1f} |")
say("")
say("### Manski 境界（m=0 対照の決着率差・候補 163）")
say("")
say("| 窓 | 対比 | m=0 決着率 % | 処置群 決着率 % | Δx(決着のみ) | **Manski 下限 / 上限 pp** |")
say("|---|---|---|---|---|---|")
for wn, wmA in (("在", (yr_tw <= 2020) & OKM), ("外", (yr_tw >= 2021) & OKM)):
    for lab, g in (("m≥1 − m=0", m >= 1), ("m≥2 − m=0", m >= 2)):
        A = wmA & g; B0 = wmA & (m == 0)
        dA = float(dec_tw[A].mean()); dB = float(dec_tw[B0].mean())
        sub = wmA & dec_tw & (g | (m == 0))
        d0, s0, t0_, _ = strat_diff(x_tw, g, sub, np.zeros(N, np.int64), day_tw)
        def gm(msk, best):
            y = np.where(dec_tw[msk], x_tw[msk], (1 - q_f[msk]) if best else (-q_f[msk])); return float(y.mean())
        lo = gm(A, False) - gm(B0, True); hi = gm(A, True) - gm(B0, False)
        say(f"| {wn} | {lab} | {100*dB:.2f} | {100*dA:.2f} | {100*d0:+.3f} | **{100*lo:+.2f} / {100*hi:+.2f}** |")

say("")
say(f"実行 {time.time()-t0:.1f} s")
