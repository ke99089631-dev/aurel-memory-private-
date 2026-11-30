# -*- coding: utf-8 -*-
"""
[cycle71c] 2026-11-30 — c71b の打ち切り分（family-wise 置換・c37 レンジ再利用）だけを高速化して完走させる。
c71b はクラスタ SE を日ごとの Python ループで回したため 2000×8 セルが 250 s を超えて打ち切られた。
本スクリプトは 2 群平均差のクラスタ robust SE の閉形式
  β1 = ȳ1 − ȳ0、√V11 の中身 = Σ_c [ (S1c − n1c·ȳ1)/n1 − (S0c − n0c·ȳ0)/n0 ]²
（X=[1,g] の sandwich を代数的に簡約・bincount で O(n)）を使う。c71b の遅い実装と一致を assert する。
置換帰無（日ブロック）: 各暦日 d にドナー日 π(d) を割り当て、d の k 番目の本に π(d) の k 番目の本のラベルを
与える（短ければ循環）。日内のラベル構造とセル間のラベル相関を保ったまま「どの日が REP か」を壊す。
seed 20261130。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c71c_fwer_and_c37_result.md")
rng = np.random.default_rng(20261130)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = d["frozen"]["FEED_TOL"]
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"]; te = tr["entry_time"].values.astype(np.int64)
ix = np.searchsorted(ts, te); assert (ts[ix] == te).all()
risk = tr["risk"].values; b = tr["b"].values
s = np.where(tr["side"].values == "BUY", 1.0, -1.0)
P = 0.5 * (np.where(s > 0, z["low"][ix] + tr["mae_bar0"].values * risk, z["high"][ix] - tr["mae_bar0"].values * risk)
           + np.where(s > 0, z["high"][ix] - tr["mfe_bar0"].values * risk, z["low"][ix] + tr["mfe_bar0"].values * risk))
T = P + s * b * risk
ft = FT / risk; dec = tr["exit"].isin(["SL", "TP"]).values
x = (tr["exit"].values == "TP").astype(float) - (1 - ft) / (1 + b)
day = te // 86400; yr = tr["year"].values
W = {"在 2010-2020": (yr >= 2010) & (yr <= 2020), "外 2021-26H1": (yr >= 2021), "近年 2024-26H1": (yr >= 2024)}

def reuse(level, delta, Lday, offset_r=0.0, same_side=True):
    n = np.zeros(len(level), np.int32)
    j_lo = np.searchsorted(te, te - Lday * 86400, "left")
    j_hi = np.searchsorted(te, te - 86400, "right")
    tgt = level + offset_r * risk * s if offset_r != 0.0 else level
    for i in range(len(level)):
        a, c = j_lo[i], min(j_hi[i], i)
        if c <= a: continue
        m = np.abs(level[a:c] - tgt[i]) <= delta[i]
        m &= (s[a:c] == s[i]) if same_side else (s[a:c] != s[i])
        n[i] = int(m.sum())
    return n

def clus_slow(y, g, cc):
    gg = g.astype(float); X = np.column_stack([np.ones(len(y)), gg]); inv = np.linalg.inv(X.T @ X)
    beta = inv @ (X.T @ y); r = y - X @ beta; meat = np.zeros((2, 2))
    for cv in np.unique(cc):
        sel = cc == cv; h = X[sel].T @ r[sel]; meat += np.outer(h, h)
    return beta[1], np.sqrt((inv @ meat @ inv)[1, 1])

def clus_fast(y, g, ci, nc):
    """g: bool, ci: 0..nc-1 のクラスタ索引"""
    g1 = g; g0 = ~g
    n1 = g1.sum(); n0 = g0.sum()
    if n1 < 10 or n0 < 10: return np.nan, np.nan
    m1 = y[g1].mean(); m0 = y[g0].mean()
    S1 = np.bincount(ci[g1], weights=y[g1], minlength=nc) - np.bincount(ci[g1], minlength=nc) * m1
    S0 = np.bincount(ci[g0], weights=y[g0], minlength=nc) - np.bincount(ci[g0], minlength=nc) * m0
    v = ((S1 / n1 - S0 / n0) ** 2).sum()
    return m1 - m0, np.sqrt(max(v, 0.0))

dmain = 0.25 * risk
say(f"# [cycle71c] c71b の打ち切り分（family-wise 置換・c37 レンジ再利用） — {time.strftime('%Y-%m-%d %H:%M')} (scripts/c71c_fwer_and_c37.py)")

cells = [("L=14 δ0.25(主)", reuse(T, dmain, 14)), ("L=3", reuse(T, dmain, 3)), ("L=28", reuse(T, dmain, 28)),
         ("δ=1.0USD", reuse(T, np.full(len(T), 1.0), 14)), ("δ=0.10risk", reuse(T, 0.10 * risk, 14)),
         ("反対側", reuse(T, dmain, 14, same_side=False)), ("S 壁", reuse(P - s * risk, dmain, 14)),
         ("L=3 δ=1.0USD", reuse(T, np.full(len(T), 1.0), 3))]

wm = W["外 2021-26H1"] & dec
yw = x[wm]; dayw = day[wm]
ud, ci = np.unique(dayw, return_inverse=True); nc = len(ud)
# 実装一致の assert
g0 = (cells[1][1] >= 1)[wm]
bs, ss = clus_slow(yw, g0, dayw); bf, sf = clus_fast(yw, g0, ci, nc)
say("")
say(f"## 実装一致 assert: β 差 {abs(bs-bf):.2e}／se 差 {abs(ss-sf):.2e}（遅い実装 vs 閉形式）")
assert abs(bs - bf) < 1e-12 and abs(ss - sf) < 1e-12

say("")
say("## (a-続) 8 セル格子の family-wise p（外・日ブロック ドナー置換 2000 回・max|t|）")
obs = []
for cn, nv in cells:
    bb, ss2 = clus_fast(yw, (nv >= 1)[wm], ci, nc)
    obs.append((cn, bb / ss2))
say("- 観測 t: " + "／".join(f"{c} {t:+.2f}" for c, t in obs))
obs_max = max(abs(t) for _, t in obs)

# 日ブロック ドナー置換の索引を準備
order = np.lexsort((np.arange(wm.sum()), ci))
ci_s = ci[order]
starts = np.searchsorted(ci_s, np.arange(nc)); sizes = np.bincount(ci_s, minlength=nc)
pos = np.arange(len(ci_s)) - starts[ci_s]          # 日内の位置
labs = [(nv >= 1)[wm][order] for _, nv in cells]
y_s = yw[order]; ci_so = ci_s
nsim = 2000
maxt = np.empty(nsim)
for it in range(nsim):
    pi = rng.permutation(nc)
    donor = pi[ci_so]
    src = starts[donor] + (pos % sizes[donor])
    mt = 0.0
    for lb in labs:
        bb, ss2 = clus_fast(y_s, lb[src], ci_so, nc)
        if np.isfinite(ss2) and ss2 > 0: mt = max(mt, abs(bb / ss2))
    maxt[it] = mt
say(f"- 置換帰無 max|t| の 50/90/95/99% = {np.percentile(maxt,[50,90,95,99]).round(2)}")
say(f"- 観測 max|t| = {obs_max:.2f} → **family-wise p = {(maxt>=obs_max).mean():.4f}**")
# 単セル（L=3 だけ）の置換 p も
single = np.empty(nsim)
lb = labs[1]
for it in range(nsim):
    pi = rng.permutation(nc); donor = pi[ci_so]; src = starts[donor] + (pos % sizes[donor])
    bb, ss2 = clus_fast(y_s, lb[src], ci_so, nc)
    single[it] = abs(bb / ss2) if (np.isfinite(ss2) and ss2 > 0) else 0.0
say(f"- L=3 単セルの置換帰無 |t| 95/99% = {np.percentile(single,[95,99]).round(2)}・単セル p = {(single>=abs(obs[1][1])).mean():.4f}")
say(f"  （置換帰無の |t| 95% が 1.96 より {'大きい' if np.percentile(single,95)>1.96 else '小さい'}＝クラスタ SE の校正 {'過小' if np.percentile(single,95)>1.96 else 'OK'}）")

# ---------- (b) c37 レンジ再利用 ----------
say("")
say("## (b) c37 衛生 ③: 幾何の遅い状態は「同じレンジ（近傍の壁）の再利用」か")
lrb = np.log(risk / P * 1e4)
wk = pd.PeriodIndex(pd.to_datetime(te, unit="s"), freq="W-SUN")
def lag1(mask):
    g = pd.DataFrame({"w": wk[mask], "v": lrb[mask]}).groupby("w")["v"].agg(["mean", "size"])
    g = g[g["size"] >= 5]["mean"]
    if len(g) < 20: return np.nan, 0
    return float(np.corrcoef(g.values[:-1], g.values[1:])[0, 1]), len(g) - 1
n_same = reuse(T, dmain, 14); n_near1 = reuse(T, 1.0 * risk, 28); n_near2 = reuse(T, 2.0 * risk, 28)
n_near2o = reuse(T, 2.0 * risk, 28, same_side=False)
defs = [("全本", np.ones(len(T), bool)),
        ("同一水準なし (±0.25·risk, 14d)", n_same == 0),
        ("近傍なし (±1.0·risk, 28d)", n_near1 == 0),
        ("近傍なし (±2.0·risk, 28d)", n_near2 == 0),
        ("近傍なし 両側 (±2.0·risk, 28d)", (n_near2 == 0) & (n_near2o == 0))]
say("| 定義 | 在 r1 (週ペア) | 外 r1 | 近年 r1 | 残存率(外) |")
say("|---|---|---|---|---|")
res = {}
for dn, keep in defs:
    row = []
    for wn in W:
        r1, npair = lag1(W[wn] & keep); row.append(f"{r1:+.3f} ({npair})"); res[(dn, wn)] = r1
    say(f"| {dn} | " + " | ".join(row) + f" | {100*keep[W['外 2021-26H1']].mean():.1f}% |")
say("")
say("### 対照: 無作為間引き（残存率を揃える・各 10 回の平均と sd）＝「本を落とすと週平均が雑音化して r1 が下がる」分")
say("| 残存率 p | 在 r1 | 外 r1 | 近年 r1 |")
say("|---|---|---|---|")
for dn, keep in defs[1:]:
    p = keep[W["外 2021-26H1"]].mean(); rr = {wn: [] for wn in W}
    for _ in range(10):
        km = rng.random(len(T)) < p
        for wn in W:
            r1, _ = lag1(W[wn] & km); rr[wn].append(r1)
    say(f"| {p:.2f}（{dn} 相当） | " + " | ".join(f"{np.nanmean(rr[wn]):+.3f} ±{np.nanstd(rr[wn]):.3f}" for wn in W) + " |")
say("")
say(f"所要 {time.time()-t0:.1f} s")
