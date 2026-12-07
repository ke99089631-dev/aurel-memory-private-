# -*- coding: utf-8 -*-
"""
REFUTE cycle90（第 5 便）— 日クラスタは正しい単位か（門ゼロ残余は年次ドリフトを拾う量）
=====================================================================================
refute_c90d: (BUY−SELL) 門ゼロ残余差 と 金の年内リターンの相関 = +0.860 (t +6.52, n 17)。
⇒ 残余は **年スケールの共通成分（実現ドリフト）を持つ**。c90 の se は全部 **建玉 UTC 日**クラスタ。
日クラスタは「同じ日の本は相関する」までしか吸収しない。年スケールの共通ショックがあるなら
日クラスタ se は**過小**で、t は過大になる。

■ 事前固定（走る前に書く）
  R17 クラスタ単位を 日 / 週 / 月 / 四半期 / 年 に広げて残余の se と t を印字（c90 と同じ CRVE 式）。
      小 G の警告のため G と t_{0.975, G−1} 臨界値も印字。ブロック・ブートは週/月/年で別途。
  【破壊条件】月クラスタ（外 G ≈ 66・CRVE が信頼できる下限以上）で 外 の |t| < 2。
      ＋ 年クラスタで |t| が 1 を割るなら、「標本誤差ゼロのコスト側 ⇒ 残余の誤差は小さい」という
      c90 の枠組み自体が**単位の取り違え**。
"""
import json, sys, math
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
BASE = r"C:\Users\user\.aurel\memory\projects\discretionary\live\AUREL_RESEARCH"
d = json.load(open(BASE + r"\data\refute_c4_scan_paths_2010_2026.json", encoding="utf-8"))
tr = d["trades"]
g = lambda k, t=float: np.array([x[k] for x in tr], dtype=t)
ent = g("entry_time", np.int64); year = g("year", np.int64)
risk = g("risk"); R = g("R"); hold = g("hold")
z = np.load(BASE + r"\data\macro\XAU_m5_close.npz")
ts, cl = z["ts"].astype(np.int64), z["close"].astype(float)
price = cl[np.clip(np.searchsorted(ts, ent), 0, len(ts) - 1)]
resid = R + 0.10 / risk - 0.03 * price * (hold * 300.0 / (365.25 * 86400.0)) / risk
net2 = R - 0.16 / risk - 0.03 * price * (hold * 300.0 / (365.25 * 86400.0)) / risk
units = {"日": ent // 86400, "週": ent // (7*86400), "月": ent // (30*86400),
         "四半期": ent // (91*86400), "年": year}
def cl_mean_se(x, gg):
    x = np.asarray(x, float); n = len(x); m = x.mean(); u = x - m
    gi, inv = np.unique(gg, return_inverse=True)
    s = np.bincount(inv, weights=u, minlength=len(gi)); G = len(gi)
    return m, math.sqrt(max((s**2).sum()/n**2*(G/max(G-1,1)), 0.0)), G
TC = {2: 4.303, 5: 2.571, 6: 2.447, 10: 2.228, 16: 2.120, 20: 2.086, 30: 2.042, 60: 2.000, 100: 1.984}
def tcrit(G):
    for k in sorted(TC):
        if G - 1 <= k: return TC[k]
    return 1.96
print("===== R17 クラスタ単位 × 門ゼロ残余（と比較用 net2）=====")
for nm, m in (("在 2010-2020", year <= 2020), ("外 2021-26H1", year >= 2021), ("近年 2024-26H1", year >= 2024)):
    print(f"\n--- {nm} (n={m.sum()}) ---")
    print("  単位   |   G | 残余 se | 残余 t | 臨界 t | 判定 | net2 se | net2 t")
    for un, gv in units.items():
        mm, ss, G = cl_mean_se(resid[m], gv[m])
        m2, s2, _ = cl_mean_se(net2[m], gv[m])
        tc = tcrit(G)
        print(f"  {un:6s} | {G:4d} | {ss:.4f} | {mm/ss:+6.2f} | {tc:5.3f} | "
              f"{'有意' if abs(mm/ss)>tc else '**非有意**'} | {s2:.4f} | {m2/s2:+6.2f}")
# 年ブロック・ブート（外のみ・B=4000）
rng = np.random.default_rng(20261208)
for nm, m in (("在 2010-2020", year <= 2020), ("外 2021-26H1", year >= 2021)):
    yv = year[m]; xv = resid[m]
    yu, yi = np.unique(yv, return_inverse=True)
    sums = np.bincount(yi, weights=xv, minlength=len(yu)); cnts = np.bincount(yi, minlength=len(yu)).astype(float)
    dr = rng.integers(0, len(yu), size=(4000, len(yu)))
    bs = sums[dr].sum(axis=1) / cnts[dr].sum(axis=1)
    print(f"\n {nm} 年ブロック・ブート (年 {len(yu)}): se {bs.std(ddof=1):.4f}  "
          f"95%CI [{np.percentile(bs,2.5):+.4f}, {np.percentile(bs,97.5):+.4f}] → "
          f"0 を {'含む' if np.percentile(bs,2.5)<=0<=np.percentile(bs,97.5) else '含まない'}")
print("\n 読み: 残余は年スケールの実現ドリフトを拾う（c90d の r +0.86）ので、独立単位は『日』ではなく"
      "『レジーム/年』に近い。日クラスタ se は年次共通成分を吸収しない。")
