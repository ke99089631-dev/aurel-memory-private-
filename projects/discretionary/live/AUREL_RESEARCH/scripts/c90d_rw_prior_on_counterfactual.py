# -*- coding: utf-8 -*-
"""
cycle90d — c90c の Manski 区間（幅 0.16R・判定不能）を、帰無模型で点に落とす
=============================================================================
c90c: ft=0 の反実仮想で「公称壁未到達の SL 本」が TP に化ける率 p が 15.2%（外）を超えると
門ゼロ残余が 0 になる。p は既存キャッシュでは観測できない（path は決着で終わる）。
しかし **p の帰無（無ドリフト RW）は閉形式で出る**:

  その本は −(1−ft) に居る。ft=0 なら SL は −1（あと ft_R だけ逆行で発火）、TP は +(b+ft)。
  無ドリフト RW（Gambler's ruin・1 次元）の到達確率は距離の比で
      p_RW = ft_R / (ft_R + (1 + b + ft_R))
  これが p* を超えるか？ 超えないなら、見出し（門ゼロでも残余は負）は帰無の下で生き残る。

走る前の宣言: ①p_RW を本ごとに計算して該当本で平均 ②必要倍率 p*/p_RW を印字
  ③x_true < 0（c27/c80 の実測＝RW より悪い）なので p_RW は**上限側**であることを明記
  ④MAX_HOLD 288 の打切りは p をさらに下げる（TIME は TP でない）＝ 無視して上限側に振る。
判定: 必要倍率 > 3 なら「見出しは帰無の下で生存」。< 1 なら「見出しは崩れる」。
"""
import json, sys, time
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
T0 = time.time()
BASE = r"C:\Users\user\.aurel\memory\projects\discretionary\live\AUREL_RESEARCH"
SPREAD, FEEDTOL = 0.16, 0.10

d = json.load(open(BASE + r"\data\refute_c4_scan_paths_2010_2026.json", encoding="utf-8"))
tr = d["trades"]
year = np.array([t["year"] for t in tr]); risk = np.array([t["risk"] for t in tr], float)
b = np.array([t["b"] for t in tr], float); ex = np.array([t["exit"] for t in tr])
mae0 = np.array([t["mae0"] for t in tr], float); hold = np.array([t["hold"] for t in tr], float)
ent = np.array([t["entry_time"] for t in tr], np.int64)
z = np.load(BASE + r"\data\macro\XAU_m5_close.npz")
price = z["close"][np.searchsorted(z["ts"].astype(np.int64), ent)].astype(float)
ft_R = FEEDTOL / risk
carry3 = 0.03 * price * (hold * 300.0 / (365.25 * 86400.0)) / risk
net2 = np.array([t["R"] for t in tr], float) - SPREAD / risk - carry3
OH_R = (SPREAD + FEEDTOL) / risk
sl = ex == "SL"

W = {"在 2010-2020": year <= 2020, "外 2021-26H1": year >= 2021, "近年 2024-26H1": year >= 2024}
print(" 窓 | 該当本 | p_RW 平均 | p* (c90c) | 必要倍率 p*/p_RW | RW 下の反実利得 | RW 補正後の門ゼロ残余")
for nm, m in W.items():
    cand = m & sl & (mae0 < 1.0)
    n = m.sum(); k = cand.sum()
    p_rw = (ft_R[cand] / (ft_R[cand] + 1.0 + b[cand] + ft_R[cand]))
    base = net2[m].mean() + OH_R[m].mean()
    gain_max = (k * (1 + b[cand].mean())) / n
    p_star = (-base) / gain_max if gain_max > 0 else np.nan
    gain_rw = (p_rw * (1 + b[cand] + ft_R[cand])).sum() / n   # TP 化で −1 → +b（+ft 記帳も消える）
    print(f" {nm} | {k:4d} | {p_rw.mean()*100:6.2f}% | {p_star*100:6.1f}% | "
          f"{(p_star/p_rw.mean()) if p_rw.mean()>0 else float('nan'):6.1f} 倍 | "
          f"{gain_rw:+.4f}R | {base+gain_rw:+.4f}R")
print("\n 読み: p_RW は上限側（c27/c80 の x_true<0 ＝ 実際は RW より走らない／MAX_HOLD 打切りも p を下げる）。")
print(f"[完了] {time.time()-T0:.1f} s")
