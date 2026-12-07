# -*- coding: utf-8 -*-
"""
cycle90b — c90 の読みを壊しにいく補遺（事前固定は c90 の docstring・本ファイルは帰属分解と会計の天井）
=======================================================================================
走る前に宣言した 5 本（結果を見て増やさない）:
  B1 局在: 外の ΔR は 最上位 10 分位（dec9）だけか。dec 7-8 vs 0-2 の対差を印字（dec9 を除いた contrast）。
  B2 交絡（候補 172/173）: risk 上 3 分位 と b 上 3 分位 の **Jaccard** を印字し、
     b 3 分位の**層内**で risk 対差を取り直す（層化 vs 被覆の帰属分解）。
  B3 会計の絶対天井: net2(全) + OH_R(全) ＝ 「門をゼロにしても残る赤字」。窓別に印字。
     これは R 側だけが誤差を持つ（コスト側は標本誤差ゼロ）。
  B4 経済の正直さ: 上 3 分位だけ建てると件数は 1/3。R/年・R/週（総量）を全本と比べる。
  B5 構造: 弾性（atr>0 のみ）d log risk/d log atr（c37 の 0.2〜0.6 と比較）、d log hold/d log risk、
     および MIN_SL_W=3.0 の床に張り付く本の比率（= 最も高い門のセルはエンジンの固定 USD パラメータが作る）。
"""
import json, sys, time, math
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
T0 = time.time()
BASE = r"C:\Users\user\.aurel\memory\projects\discretionary\live\AUREL_RESEARCH"
SPREAD, FEEDTOL = 0.16, 0.10
OH = SPREAD + FEEDTOL

d = json.load(open(BASE + r"\data\refute_c4_scan_paths_2010_2026.json", encoding="utf-8"))
tr = d["trades"]
ent = np.array([t["entry_time"] for t in tr], dtype=np.int64)
year = np.array([t["year"] for t in tr], dtype=np.int64)
risk = np.array([t["risk"] for t in tr], dtype=float)
b = np.array([t["b"] for t in tr], dtype=float)
R = np.array([t["R"] for t in tr], dtype=float)
hold = np.array([t["hold"] for t in tr], dtype=float)
atr = np.array([t["atr"] for t in tr], dtype=float)
z = np.load(BASE + r"\data\macro\XAU_m5_close.npz")
ts, cl = z["ts"].astype(np.int64), z["close"].astype(float)
price = cl[np.searchsorted(ts, ent)]
day = ent // 86400
spread_R = SPREAD / risk
OH_R = OH / risk
carry3 = 0.03 * price * (hold * 300.0 / (365.25 * 86400.0)) / risk
net2 = R - spread_R - carry3

W = {"在 2010-2020": (year <= 2020), "外 2021-26H1": (year >= 2021), "近年 2024-26H1": (year >= 2024)}

def cl_mean_se(x, g):
    x = np.asarray(x, float); n = len(x)
    m = x.mean(); u = x - m
    gi, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=u, minlength=len(gi))
    G = len(gi)
    return m, math.sqrt(max((s**2).sum() / n**2 * (G/max(G-1,1)), 0.0)), G

def cl_diff(x, ma, mb, g):
    na, nb = ma.sum(), mb.sum()
    if na < 5 or nb < 5: return np.nan, np.nan, int(na), int(nb), 0
    mean_a, mean_b = x[ma].mean(), x[mb].mean()
    sel = ma | mb
    contrib = np.zeros(len(x))
    contrib[ma] = (x[ma] - mean_a) / na
    contrib[mb] = -(x[mb] - mean_b) / nb
    gg = g[sel]; cc = contrib[sel]
    gi, inv = np.unique(gg, return_inverse=True)
    s = np.bincount(inv, weights=cc, minlength=len(gi))
    G = len(gi)
    return mean_a - mean_b, math.sqrt(max((s**2).sum() * (G/max(G-1,1)), 0.0)), int(na), int(nb), G

def wyq(v, yr, k):
    out = np.full(len(v), -1, dtype=int)
    for y in np.unique(yr):
        m = yr == y
        r = np.argsort(np.argsort(v[m]))
        out[np.where(m)[0]] = np.minimum((r * k) // m.sum(), k - 1)
    return out

q10 = wyq(risk, year, 10); q3 = wyq(risk, year, 3); q3b = wyq(b, year, 3)

print("===== B1 局在: 外の ΔR は最上位 10 分位だけか =====")
for nm, msk in W.items():
    hi9 = msk & (q10 == 9); hi78 = msk & np.isin(q10, [7, 8]); lo = msk & np.isin(q10, [0, 1, 2])
    a1 = cl_diff(R, hi9, lo, day); a2 = cl_diff(R, hi78, lo, day)
    print(f" {nm}: dec9 − dec0-2 = {a1[0]:+.4f} ± {a1[1]:.4f} (t {a1[0]/a1[1]:+.2f}, n {a1[2]}/{a1[3]})   "
          f"dec7-8 − dec0-2 = {a2[0]:+.4f} ± {a2[1]:.4f} (t {a2[0]/a2[1]:+.2f})")
    print(f"        ΔOH_R: dec9 版 {OH_R[lo].mean()-OH_R[hi9].mean():.4f}R   dec7-8 版 {OH_R[lo].mean()-OH_R[hi78].mean():.4f}R")

print("\n===== B2 交絡（候補 172/173）: risk と b の重なり・b 層内の risk 対差 =====")
for nm, msk in W.items():
    A = msk & (q3 == 2); B = msk & (q3b == 2)
    jac = (A & B).sum() / max((A | B).sum(), 1)
    print(f" {nm}: Jaccard(risk 上 3 分位, b 上 3 分位) = {jac:.3f}   corr(log risk, log b) = {np.corrcoef(np.log(risk[msk]), np.log(b[msk]))[0,1]:+.3f}")
    num = den = 0.0; var = 0.0; parts = []
    for s in range(3):
        hi = msk & (q3 == 2) & (q3b == s); lo = msk & (q3 == 0) & (q3b == s)
        dd, se, na, nb, _ = cl_diff(R, hi, lo, day)
        parts.append(f"b層{s}: {dd:+.4f} ± {se:.4f} (n {na}/{nb})")
        if np.isfinite(dd):
            w = min(na, nb)
            num += w * dd; den += w; var += (w * se) ** 2
    pooled = num / den; pse = math.sqrt(var) / den
    print(f"        b 層内 risk 対差: " + " | ".join(parts))
    print(f"        層内プール = {pooled:+.4f} ± {pse:.4f} (t {pooled/pse:+.2f})  "
          f"（c90 の層化なし版と比べて帰属を読む）")

print("\n===== B3 会計の絶対天井（門をゼロにしても残る赤字・コスト側は標本誤差ゼロ）=====")
for nm, msk in W.items():
    mN, seN, _ = cl_mean_se(net2[msk], day[msk])
    ohm = OH_R[msk].mean()
    print(f" {nm}: net2(全) {mN:+.4f} ± {seN:.4f}   + OH_R(全) {ohm:.4f}  "
          f"→ 門ゼロの上限 net = {mN+ohm:+.4f} ± {seN:.4f} (t {(mN+ohm)/seN:+.2f})")
    hi = msk & (q3 == 2)
    mH, seH, _ = cl_mean_se(net2[hi], day[hi])
    print(f"        上 3 分位で実際に取れる分: net2 {mH:+.4f} ± {seH:.4f}  "
          f"（門ゼロ上限の {100*mH/(mN+ohm) if (mN+ohm)!=0 else float('nan'):.0f}% 相当・符号注意）")

print("\n===== B4 経済の正直さ（件数が 1/3 になる）=====")
for nm, msk in W.items():
    yspan = len(np.unique(year[msk]))
    wk = (ent[msk].max() - ent[msk].min()) / (7 * 86400)
    hi = msk & (q3 == 2)
    print(f" {nm}: 全本 n {msk.sum()} ({msk.sum()/wk:.1f} 本/週)  総 net2 {net2[msk].sum():+.1f}R  "
          f"({net2[msk].sum()/wk*4.33:+.2f}R/月)")
    print(f"        上 3 分位 n {hi.sum()} ({hi.sum()/wk:.1f} 本/週)  総 net2 {net2[hi].sum():+.1f}R  "
          f"({net2[hi].sum()/wk*4.33:+.2f}R/月)")

print("\n===== B5 構造（atr>0 のみ・MIN_SL_W の床）=====")
ok = atr > 0
print(f" atr==0 の本: {(~ok).sum()} ({100*(~ok).mean():.2f}%) ＝ §4 の log が落ちた原因（印字して除外）")
for nm, msk in W.items():
    m = msk & ok
    bb = np.polyfit(np.log(atr[m]), np.log(risk[m]), 1)[0]
    bh = np.polyfit(np.log(risk[m]), np.log(np.maximum(hold[m], 1)), 1)[0]
    floor = (risk[msk] <= 3.0001).mean()
    print(f" {nm}: d log risk/d log atr = {bb:+.3f} (c37 劣線形 0.2〜0.6)  "
          f"d log hold/d log risk = {bh:+.3f}  risk が床 3.00 USD に張り付く本 = {100*floor:.1f}%  "
          f"（床の門 = {OH/3.0:.4f}R）")
print(f"\n[完了] {time.time()-T0:.1f} s")
