# -*- coding: utf-8 -*-
"""
[cycle72d 研究レーン] 2026-11-30 — c72/c72c の null に対する**自分の最重大反証の決着**

反証: 「T が直近極値の近傍」群は定義上 b が小さい（b̄ 0.82 vs 1.23・q̄ 0.571 vs 0.486）。
x = 1{TP} − q_RW は幾何の一次を引くが、**x の b 依存が残っていれば**（c27 は本レベル β(x on q) ≈ 0 と
報告したが near 条件つきでは未検証）、真の水準効果 ±3 pp が打ち消され得る／作られ得る。
→ **b 十分位内（層化）で near vs far を比べる**（OLS: x ~ g + 層ダミー・暦日クラスタ SE）。
さらに (i) 層内の b̄・q̄ 残差差を印字（層化が効いているかの検査）、
(ii) q を連続統制した版（x ~ g + q）、(iii) 内部プラセボ水準で同じ層化推定（候補 136）。
対象は c72c と同じ N=72（主）と N=288、水準 T／S、窓 在/外。事後解析（昇格の根拠にしない）。
データ: refute_c4_scan_paths_2010_2026.json ＋ XAU_m5_ohlc.npz のみ。seed 20261130。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c72d_strat_b_decile.md")
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")

d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = d["frozen"]["FEED_TOL"]
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"]; HI = z["high"]; LO = z["low"]
te = tr["entry_time"].values.astype(np.int64)
ix = np.searchsorted(ts, te); assert (ts[ix] == te).all()
risk = tr["risk"].values; b = tr["b"].values
s = np.where(tr["side"].values == "BUY", 1.0, -1.0)
P1 = np.where(s > 0, LO[ix] + tr["mae_bar0"].values * risk, HI[ix] - tr["mae_bar0"].values * risk)
P2 = np.where(s > 0, HI[ix] - tr["mfe_bar0"].values * risk, LO[ix] + tr["mfe_bar0"].values * risk)
P = 0.5 * (P1 + P2); T = P + s * b * risk; S = P - s * risk
ft = FT / risk
dec = tr["exit"].isin(["SL", "TP"]).values
tp = (tr["exit"].values == "TP").astype(float)
q = (1 - ft) / (1 + b); x = tp - q
day = te // 86400; yr = tr["year"].values
W = {"在 2010-2020": (yr >= 2010) & (yr <= 2020), "外 2021-26H1": (yr >= 2021)}
dlt = 0.25 * risk
sh = pd.Series(HI); sl = pd.Series(LO)
ROLL = {N: (sh.rolling(N).max().to_numpy()[ix - 1], sl.rolling(N).min().to_numpy()[ix - 1]) for N in (72, 288)}

def ols_clus(y, Xm, cl):
    XtX = Xm.T @ Xm
    inv = np.linalg.pinv(XtX)
    beta = inv @ (Xm.T @ y)
    r = y - Xm @ beta
    _, iv = np.unique(cl, return_inverse=True); nc = iv.max() + 1
    meat = np.zeros((Xm.shape[1], Xm.shape[1]))
    H = np.zeros((nc, Xm.shape[1]))
    for kk in range(Xm.shape[1]):
        H[:, kk] = np.bincount(iv, weights=Xm[:, kk] * r, minlength=nc)
    meat = H.T @ H
    V = inv @ meat @ inv
    return beta, np.sqrt(np.maximum(np.diag(V), 0)), nc

def run(msk, g, extra_q=False, nq=10):
    y = x[msk].astype(float); gg = g[msk].astype(float); bb = b[msk]
    edges = np.quantile(bb, np.linspace(0, 1, nq + 1)); edges[-1] += 1e-9
    st = np.clip(np.searchsorted(edges, bb, side="right") - 1, 0, nq - 1)
    D = np.zeros((len(y), nq)); D[np.arange(len(y)), st] = 1.0
    cols = [gg[:, None], D]
    if extra_q:
        cols.append(q[msk][:, None])
    Xm = np.hstack(cols)
    beta, se, nc = ols_clus(y, Xm, day[msk])
    # 層内の残差差（層化が効いているかの検査）
    bdif = np.sum([(st == k).sum() * ((bb[(st == k) & (gg > 0)].mean() if ((st == k) & (gg > 0)).sum() else np.nan)
                                      - (bb[(st == k) & (gg == 0)].mean() if ((st == k) & (gg == 0)).sum() else np.nan))
                   for k in range(nq)]) / len(y)
    return beta[0], se[0], beta[0] / se[0] if se[0] > 0 else np.nan, nc, bdif, int(gg.sum())

say(f"# [cycle72d・事後] b 十分位 層化後の near vs far — {time.strftime('%Y-%m-%d %H:%M')}")
say(f"n={len(tr)}、決着 {dec.sum()}。**c72c の null が「幾何の打ち消し」でないかの決着**")
say("")
say("| 窓 | 水準 | N | 推定 | Δx (pp) | se | t | MDE 2.80se | 層内 b̄ 残差差 | n_near | nd |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
for wn, wm in W.items():
    for ln, lv in (("T 目標壁", T), ("S 損切り壁", S)):
        for N in (72, 288):
            Hx, Lx = ROLL[N]; ok = np.isfinite(Hx) & np.isfinite(Lx)
            g = (np.minimum(np.abs(lv - Hx), np.abs(lv - Lx)) <= dlt) & ok
            msk = wm & dec & ok
            for tag, kw in (("b 10 分位 FE", dict(extra_q=False)), ("b FE + q 連続", dict(extra_q=True))):
                m_, se, t, nc, bd, n1 = run(msk, g, **kw)
                say(f"| {wn} | {ln} | {N} | {tag} | {100*m_:+.2f} | {100*se:.2f} | {t:+.2f} | {100*2.80*se:.2f} | {bd:+.4f} | {n1} | {nc} |")

say("")
say("## プラセボ（窓内部点 m=0.25/0.5/0.75 で同じ層化推定・候補 136）")
say("| 窓 | 水準 | N | m | Δx (pp) | se | t |")
say("|---|---|---|---|---|---|---|")
for wn, wm in W.items():
    for ln, lv in (("T 目標壁", T),):
        for N in (72, 288):
            Hx, Lx = ROLL[N]; ok = np.isfinite(Hx) & np.isfinite(Lx)
            msk = wm & dec & ok
            for m2 in (0.25, 0.5, 0.75):
                gp = (np.abs(lv - (Lx + m2 * (Hx - Lx))) <= dlt) & ok
                m_, se, t, nc, bd, n1 = run(msk, gp)
                say(f"| {wn} | {ln} | {N} | {m2} | {100*m_:+.2f} | {100*se:.2f} | {t:+.2f} |")

say("")
say("## 検査: x の b 依存（near 条件つき・c27 の本レベル β(x on q)≈0 の near 内再確認）")
say("| 窓 | 群 | b 十分位 1..10 の x̄ (pp) |")
say("|---|---|---|")
for wn, wm in W.items():
    Hx, Lx = ROLL[72]; ok = np.isfinite(Hx) & np.isfinite(Lx)
    g = (np.minimum(np.abs(T - Hx), np.abs(T - Lx)) <= dlt) & ok
    msk = wm & dec & ok
    bb = b[msk]; edges = np.quantile(bb, np.linspace(0, 1, 11)); edges[-1] += 1e-9
    st = np.clip(np.searchsorted(edges, bb, side="right") - 1, 0, 9)
    for gn, sel in (("near", g[msk]), ("far", ~g[msk])):
        vals = []
        for k in range(10):
            m2 = (st == k) & sel
            vals.append(f"{100*x[msk][m2].mean():+.1f}" if m2.sum() >= 20 else "·")
        say(f"| {wn} | {gn} | {' '.join(vals)} |")
say("")
say(f"総時間 {time.time()-t0:.1f} s")
