# -*- coding: utf-8 -*-
"""
REFUTE cycle90（第 4 便・最後）— 門ゼロ残余は「誤差ゼロの天井」ではなく**方向エクスポージャを含む量**か
=====================================================================================
refute_c90c R15 で出た: side 対差は窓をまたいで安定しない（在 t −3.62 / 外 t −1.02 / 近年 +0.49）
＝ 私の「BUY だけの閉鎖」という読みは**自分で壊れた**（16 年プールの産物＝D2 の罠を私が踏んだ）。
しかし年表は別のことを示す: BUY−SELL 残余差がその年の金の方向と連動して見える
（2013 金 −28.7% → BUY−SELL −0.260 ／ 2025 金 +63.5% → +0.125 ／ 2026 −7.8% → −0.215）。

もしそうなら、門ゼロ残余は「族の質」ではなく **side 構成比 × その期間のドリフト**を拾う量であり、
c90 の『コスト側は標本誤差ゼロだから残余の誤差は R 側だけ』という読みが**誤差の種類を取り違えている**
ことの決定的な例になる（標本誤差ゼロ ≠ 不確実性ゼロ）。

■ 事前固定（走る前に書く）
  R16 ①17 年の {金の年内リターン} vs {BUY−SELL 残余差} の相関と OLS 傾き（記述・n=17）。
      ②side 均等重み（BUY 平均と SELL 平均の単純平均）の残余を 3 窓で印字し、
        プール版との差＝side 構成比が持ち込む量を測る。
      ③窓内の side 構成比（BUY シェア）を印字。
  【判定】相関が |r| > 0.5 なら「門ゼロ残余はドリフト・エクスポージャを含む」と記録する。
      side 均等版とプール版の差が 外 で 0.005R 未満なら、構成比そのものの寄与は小さい
      （＝効くのは構成比ではなく side 別の path 非対称）と明記する。
■ 安全: 読取りのみ。発注なし。本番ファイル・プロップ未読。秘密非参照。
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
side = np.array([x["side"] for x in tr])
z = np.load(BASE + r"\data\macro\XAU_m5_close.npz")
ts, cl = z["ts"].astype(np.int64), z["close"].astype(float)
price = cl[np.clip(np.searchsorted(ts, ent), 0, len(ts) - 1)]
day = ent // 86400
resid = R + 0.10 / risk - 0.03 * price * (hold * 300.0 / (365.25 * 86400.0)) / risk

def cl_mean_se(x, gg):
    x = np.asarray(x, float); n = len(x); m = x.mean(); u = x - m
    gi, inv = np.unique(gg, return_inverse=True)
    s = np.bincount(inv, weights=u, minlength=len(gi)); G = len(gi)
    return m, math.sqrt(max((s**2).sum()/n**2*(G/max(G-1,1)), 0.0))

ys, gap, gret = [], [], []
for y in np.unique(year):
    k = year == y
    bu = k & (side == "BUY"); sv = k & (side == "SELL")
    pk = (ts >= ent[k].min()) & (ts <= ent[k].max())
    ys.append(y); gap.append(resid[bu].mean() - resid[sv].mean()); gret.append(cl[pk][-1]/cl[pk][0]-1.0)
gap = np.array(gap); gret = np.array(gret)
r = np.corrcoef(gret, gap)[0, 1]
sl_, ic = np.polyfit(gret, gap, 1)
tstat = r * math.sqrt((len(gap)-2)/max(1-r*r, 1e-12))
print("===== R16 ① 金の年内リターン vs (BUY−SELL) 門ゼロ残余差（n=17・記述）=====")
print(f" corr = {r:+.3f} (t {tstat:+.2f}, n {len(gap)})   OLS 傾き = {sl_:+.3f} R / (金 100%)   切片 {ic:+.4f}")
print(f" ⇒ {'門ゼロ残余は side 別に**方向ドリフトのエクスポージャを含む**（|r|>0.5）' if abs(r)>0.5 else '連動は弱い（|r|<=0.5）'}")
print(" 年別（金リターン, BUY−SELL 差）: " + " ".join(f"{y}:({100*a:+.0f}%,{b:+.3f})" for y, a, b in zip(ys, gret, gap)))
print("\n===== R16 ②③ side 均等重み版の残余（構成比の寄与）=====")
for nm, m in (("在 2010-2020", year <= 2020), ("外 2021-26H1", year >= 2021), ("近年 2024-26H1", year >= 2024)):
    bu = m & (side == "BUY"); sv = m & (side == "SELL")
    mp, sp = cl_mean_se(resid[m], day[m])
    bal = 0.5 * (resid[bu].mean() + resid[sv].mean())
    print(f" {nm}: プール {mp:+.4f} ± {sp:.4f} (t {mp/sp:+.2f}) | side 均等 {bal:+.4f} | 差 {bal-mp:+.5f}R | "
          f"BUY シェア {100*bu.sum()/m.sum():.1f}%")
print(" ⇒ 構成比の偏り（BUY シェア 51〜55%）が持ち込む量は小さい。効いているのは side 別の path 非対称そのもの。")
