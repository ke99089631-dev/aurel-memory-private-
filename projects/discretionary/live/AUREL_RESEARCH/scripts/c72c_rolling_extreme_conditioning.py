# -*- coding: utf-8 -*-
"""
[cycle72c 研究レーン] 2026-11-30 — c72b Q2 で同定された「本物の壁の正体」で条件づける

**事後（post-hoc）であることを明記する。** c72 の事前固定は族 A（キリ番）× T × x だった。
c72b Q2 が「T 目標壁は直近 6h の極値と 在 27.4%／外 20.6% 一致（内部プラセボ 4.6/4.1%・t 50/33）」
＝同定の本体を出したので、その**同定された群**で x = 1{TP} − q_RW を測る。
CHARTER 5 により、これは新仮説であり判定は「在で決め外で確認」でも**昇格の根拠にはしない**
（事前固定の外・前向き登記の候補にするかだけを決める）。

機構（両側・c72 と同じ）: (A) 磁石型なら T が直近極値 = 届きやすい（Δx>0）。
  (B) 守られた水準なら届きにくい（Δx<0）。(0) 帰無 = 幾何の代理（T が近いほど b·risk が小さい＝q が高い）。
  **(0) が最有力**: 近傍群は定義上 b·risk が小さい（目標が近い）→ q̄ が高い → 候補 137 により
  生 TP 率でなく x で読み、q̄・b̄ を必ず併記する。
プラセボ族: 窓内部点 m = 0.25/0.5/0.75（c57 設計）で同じ群分け → max|Δx| を併記（候補 136）。
副: S 損切り壁は c72b で**反一致**（内部プラセボより低い）なので「S が直近極値にある稀な本」を群にする。
δ=0.25·risk、N=72（主・6h）／288（副・1d）、窓 在/外/近年、暦日クラスタ SE、MDE 2se/2.80se（候補 121）。
データ: refute_c4_scan_paths_2010_2026.json ＋ XAU_m5_ohlc.npz のみ。seed 20261130。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c72c_rolling_extreme_conditioning.md")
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
q = (1 - ft) / (1 + b); x = tp - q; Rs = tr["R"].values + ft * dec
day = te // 86400; yr = tr["year"].values
W = {"在 2010-2020": (yr >= 2010) & (yr <= 2020), "外 2021-26H1": (yr >= 2021), "近年 2024-26H1": (yr >= 2024)}
dlt = 0.25 * risk

def clus_diff(y, g, cl, msk):
    yy = y[msk].astype(float); gg = g[msk].astype(bool); cc = cl[msk]
    n1 = int(gg.sum()); n0 = int((~gg).sum())
    if n1 < 10 or n0 < 10: return np.nan, np.nan, np.nan, n1, n0, 0
    _, inv = np.unique(cc, return_inverse=True); nc = inv.max() + 1
    y1 = np.bincount(inv, weights=yy * gg, minlength=nc); y0 = np.bincount(inv, weights=yy * (~gg), minlength=nc)
    c1 = np.bincount(inv, weights=gg.astype(float), minlength=nc); c0 = np.bincount(inv, weights=(~gg).astype(float), minlength=nc)
    m1 = yy[gg].mean(); m0 = yy[~gg].mean()
    h = (y1 - c1 * m1) / n1 - (y0 - c0 * m0) / n0
    se = np.sqrt((h ** 2).sum())
    return m1 - m0, se, ((m1 - m0) / se if se > 0 else np.nan), n1, n0, nc

sh = pd.Series(HI); sl = pd.Series(LO)
ROLL = {N: (sh.rolling(N).max().to_numpy()[ix - 1], sl.rolling(N).min().to_numpy()[ix - 1]) for N in (72, 288)}

say(f"# [cycle72c・事後] 同定された壁（直近極値）で条件づける — {time.strftime('%Y-%m-%d %H:%M')}")
say(f"n={len(tr)}、決着 {dec.sum()}、FEED_TOL={FT}。**事後解析（c72 の事前固定の外）＝昇格の根拠にしない**")
say("")
say("| 窓 | 水準 | N | Δx (pp) | se | t | MDE 2se | MDE 2.80se | プラセボ max\\|Δx\\| (t) | n_near | n_far | q̄_near | q̄_far | b̄_near | b̄_far |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for wn, wm in W.items():
    for ln, lv in (("T 目標壁", T), ("S 損切り壁", S)):
        for N in (72, 288):
            Hx, Lx = ROLL[N]
            ok = np.isfinite(Hx) & np.isfinite(Lx)
            g = (np.minimum(np.abs(lv - Hx), np.abs(lv - Lx)) <= dlt) & ok
            m_, se, t, n1, n0, nd = clus_diff(x, g, day, wm & dec & ok)
            pm, pt = 0.0, 0.0
            for m2 in (0.25, 0.5, 0.75):
                gp = (np.abs(lv - (Lx + m2 * (Hx - Lx))) <= dlt) & ok
                dp, sp, tp_, _, _, _ = clus_diff(x, gp, day, wm & dec & ok)
                if not np.isnan(dp) and abs(dp) > abs(pm): pm, pt = dp, tp_
            mk = wm & dec & ok
            say(f"| {wn} | {ln} | {N} | {100*m_:+.2f} | {100*se:.2f} | {t:+.2f} | {100*2*se:.2f} | {100*2.80*se:.2f} | "
                f"{100*pm:+.2f} ({pt:+.2f}) | {n1} | {n0} | {q[mk&g].mean():.3f} | {q[mk&~g].mean():.3f} | "
                f"{b[mk&g].mean():.3f} | {b[mk&~g].mean():.3f} |")

say("")
say("## 生 TP 率との対比（候補 137 の実演: 生で読むと何が見えるか）")
say("| 窓 | 水準 | N | 生 TP率 near | 生 TP率 far | 生差 (pp) | q̄ 差 (pp) | Δx (pp) |")
say("|---|---|---|---|---|---|---|---|")
for wn, wm in W.items():
    for ln, lv in (("T 目標壁", T), ("S 損切り壁", S)):
        for N in (72,):
            Hx, Lx = ROLL[N]; ok = np.isfinite(Hx) & np.isfinite(Lx)
            g = (np.minimum(np.abs(lv - Hx), np.abs(lv - Lx)) <= dlt) & ok
            mk = wm & dec & ok
            m_, se, t, _, _, _ = clus_diff(x, g, day, mk)
            say(f"| {wn} | {ln} | {N} | {100*tp[mk&g].mean():.1f}% | {100*tp[mk&~g].mean():.1f}% | "
                f"{100*(tp[mk&g].mean()-tp[mk&~g].mean()):+.2f} | {100*(q[mk&g].mean()-q[mk&~g].mean()):+.2f} | {100*m_:+.2f} |")

say("")
say("## ゲート ㉛（Δμ・R* 平均差・全本）")
for wn, wm in W.items():
    Hx, Lx = ROLL[72]; ok = np.isfinite(Hx) & np.isfinite(Lx)
    g = (np.minimum(np.abs(T - Hx), np.abs(T - Lx)) <= dlt) & ok
    dm, sm, tm, n1, n0, nd = clus_diff(Rs, g, day, wm & ok)
    say(f"- {wn} T·N=72: Δμ {dm:+.4f}R (se {sm:.4f}・t {tm:+.2f}・MDE 2.80se {2.80*sm:.4f}) n {n1}/{n0} → "
        + ("在 で +0.05R 以上" if (dm >= 0.05 and wn.startswith('在')) else "不通過"))
say("")
say(f"総時間 {time.time()-t0:.1f} s")
