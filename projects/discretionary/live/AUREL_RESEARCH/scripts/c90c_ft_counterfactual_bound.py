# -*- coding: utf-8 -*-
"""
cycle90c — 自分の見出しを壊しにいく（最も重大な反証を数値にする）
================================================================
c90 §B3 の見出し「門をゼロにしても net は −0.024R（外）」は **記帳の反実仮想**である:
c80 の恒等式 R = x_true·L − ft は「ft を足し戻す」ことを厳密にするが、
ft = 0 の世界では**バリアの発火時刻そのものが変わる**（SL は −(1−ft) でなく −1 で初めて発火）。
c80 は「SL 本の 14.17% は公称壁 −1 に未到達」と測っている ＝ その本は ft=0 なら**まだ生きていた**。
その後の帰結（TP／SL／TIME）は既存キャッシュでは分からない（path は決着で終わる）。

走る前に宣言する 3 本:
  C1 14.17% の独立再現: SL 本で mae0 < 1.0（公称壁未到達）の比率。c80 は fullpaths の min loR、
     本スクリプトは cache の mae0 ＝ **別経路の再現**。
  C2 Manski 型の境界: ft=0 の反実仮想で E[R] が動く幅は
       下限 0（全部そのまま SL）〜 上限 f·share_SL·(1+b̄)（全部 TP に化ける）。
     → 「門ゼロの残余赤字」は点ではなく**区間**になる。区間が 0 を跨ぐなら見出しは判定不能。
  C3 どの程度の反転率で残余が 0 になるか（臨界 TP 化率 p*）。これを印字して
     「決着には ft=0 の再 scan（オフライン）が必要」と登記する。
"""
import json, sys, math, time
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
T0 = time.time()
BASE = r"C:\Users\user\.aurel\memory\projects\discretionary\live\AUREL_RESEARCH"
SPREAD, FEEDTOL = 0.16, 0.10

d = json.load(open(BASE + r"\data\refute_c4_scan_paths_2010_2026.json", encoding="utf-8"))
tr = d["trades"]
year = np.array([t["year"] for t in tr]); risk = np.array([t["risk"] for t in tr], float)
b = np.array([t["b"] for t in tr], float); R = np.array([t["R"] for t in tr], float)
hold = np.array([t["hold"] for t in tr], float); ex = np.array([t["exit"] for t in tr])
mae0 = np.array([t["mae0"] for t in tr], float)
ent = np.array([t["entry_time"] for t in tr], np.int64)
z = np.load(BASE + r"\data\macro\XAU_m5_close.npz")
price = z["close"][np.searchsorted(z["ts"].astype(np.int64), ent)].astype(float)
ft_R = FEEDTOL / risk
carry3 = 0.03 * price * (hold * 300.0 / (365.25 * 86400.0)) / risk
net2 = R - SPREAD / risk - carry3
day = ent // 86400

W = {"在 2010-2020": year <= 2020, "外 2021-26H1": year >= 2021, "近年 2024-26H1": year >= 2024}

def cl_se(x, g):
    x = np.asarray(x, float); n = len(x); u = x - x.mean()
    gi, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=u, minlength=len(gi)); G = len(gi)
    return math.sqrt(max((s**2).sum()/n**2*(G/max(G-1,1)), 0.0))

print("===== C1 「SL 本の 14.17% は公称壁 −1 に未到達」の独立再現（経路: cache の mae0）=====")
sl = ex == "SL"
print(f" 全窓: SL 本 {sl.sum()}  うち mae0 < 1.0 ＝ {(sl & (mae0 < 1.0)).sum()} "
      f"({100*(mae0[sl] < 1.0).mean():.2f}%)   c80（fullpaths の min loR）= 14.17%")
print(f"       mae0 < 1−ft_R の本 = {(sl & (mae0 < 1 - ft_R)).sum()} "
      f"({100*(mae0[sl] < (1-ft_R)[sl]).mean():.2f}%)   c80 = 0.13%")

print("\n===== C2/C3 ft=0 反実仮想の Manski 境界と臨界反転率 =====")
for nm, m in W.items():
    nsl = (m & sl).sum(); n = m.sum()
    cand = m & sl & (mae0 < 1.0)
    f = cand.sum() / max(nsl, 1)
    share_sl = nsl / n
    bbar = b[cand].mean() if cand.sum() else np.nan
    # 1 本あたりの上限利得: その本が TP に化けると R は −1 → +b（+ft の記帳も消える）
    gain_max = (cand.sum() * (1 + bbar)) / n
    mN = net2[m].mean(); se = cl_se(net2[m], day[m]); ohm = ((SPREAD + FEEDTOL) / risk)[m].mean()
    base = mN + ohm                      # 記帳上の「門ゼロ」残余
    print(f"\n--- {nm} ---")
    print(f" SL {nsl} ({100*share_sl:.1f}% of {n})・公称壁未到達 {cand.sum()} 本 (= SL の {100*f:.2f}%・全本の {100*cand.sum()/n:.2f}%)  b̄(該当本) {bbar:.3f}")
    print(f" 記帳上の門ゼロ残余 = {base:+.4f} ± {se:.4f}R")
    print(f" ft=0 反実仮想の Manski 区間 = [{base:+.4f}, {base+gain_max:+.4f}]R  （幅 {gain_max:.4f}R）"
          f" → {'0 を跨ぐ＝判定不能' if base < 0 < base + gain_max else '0 を跨がない'}")
    p_star = (-base) / (cand.sum() * (1 + bbar) / n) if cand.sum() else np.nan
    print(f" 臨界反転率 p* = {100*p_star:.1f}%  "
          f"（該当 {cand.sum()} 本のうち この割合が ft=0 で TP に化ければ 門ゼロ残余 = 0）")
    print(f" 参考: 該当本の実測 hold 中央値 {np.median(hold[cand]):.0f} 足・残り MAX_HOLD 余裕 "
          f"{288-np.median(hold[cand]):.0f} 足（＝生き延びる余地はある）")

print(f"\n[完了] {time.time()-T0:.1f} s")
