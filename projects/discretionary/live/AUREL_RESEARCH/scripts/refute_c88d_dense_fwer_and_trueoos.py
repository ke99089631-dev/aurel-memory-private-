# -*- coding: utf-8 -*-
"""
[REFUTE] cycle88 — 攻撃 D: 密格子の族全体の多重性と「どの w を登記すべきか」の真 OOS
=====================================================================================
攻撃 B の B3（c88 が印字した 4 点の族）は **非破壊**（family-wise p 0.013）だった。
＝ 「barrier 連鎖に何か帰無でないものがある」は 4 点の族では生き残る。
しかし攻撃 B の B4 で密格子（11 点）を開いたところ、**t は +1.55〜+3.18 で非単調に暴れ、
最大は c88 が選んだ 24.1 ではなく w/σ₁ = 28（t +3.18）** だった。
⇒ 次サイクルが「28 が良い」と拾う罠が開いている。先に塞ぐ。

標的 1 (T-D1) = 密格子（研究者が実際に探索する族）の family-wise 多重性
  検定 = 巡回シフト帰無を 11 点に同時適用し max_w|t| の族分布 → FW p と step-down 調整 p。
  事前固定: 密格子の FW p > 0.05 なら、「どの w にも帰無と区別できるセルは無い」＝族は破壊。
            FW p ≤ 0.05 なら族は生存（私の負け）だが、**個別セルの調整 p** を全部印字して
            「どのセルも単独では登記できない」かどうかを別に判定する。

標的 2 (T-D2) = w の選択そのものが雑音か（真 OOS）
  c88 の w/σ₁ = 24.1 は **c85 の生存セルから持ってきた事後の値**。
  検定 = 在（< 2021-01-01）だけで密格子の argmax t を選び、**外でその w を当てる**（model-free・先読みゼロ）。
  事前固定の破壊条件: 在 argmax の w の外 t < 1.0 ⇒ w の選択は雑音 ⇒
    「w 軸で分解能を買う／売る」という議論の前提（w ごとに安定した量がある）が崩れる。

標的 3 (T-D3) = 符号の整合
  族の FW 棄却は |t| で測るので、**w=6 の −2.02 と w=48 の +2.68 が同じ棄却に寄与する**。
  検定 = 符号付きの族検定（max_w t と min_w t を別々に）＋ 帰無での「両端が揃う」確率。
  事前固定: 符号付きで見ても両側が同時に有意なら、「1 つの符号付き優位」という読み方は破壊。

[母数・幾何] c88 と逐語同一。
"""
import os, time
import numpy as np
from datetime import datetime, timezone
from math import sqrt

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "refute_c88d_result.md")

HMAX = 1440
NROLL = 2000
NSHIFT = 1000
RNG = np.random.default_rng(8804)
WDENSE = [6.0, 8.0, 10.0, 12.0, 14.0, 16.0, 20.0, 24.1, 28.0, 32.0, 40.0, 48.0]

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())

T_OOS = epoch(2021, 1, 1)
T_END = epoch(2026, 7, 1)

def se_day(x, day):
    u, inv = np.unique(day, return_inverse=True)
    s = np.bincount(inv, weights=x - x.mean(), minlength=len(u))
    return float(np.sqrt((s ** 2).sum()) / len(x))

z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi, lo, cl = (z[k].astype(np.float64) for k in ("high", "low", "close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS, HI, LO, CL = ts_all[idx], hi[idx], lo[idx], cl[idx]
assert len(idx) == 1165690, len(idx)
n = len(CL)
absd = np.abs(np.diff(CL))
cum = np.concatenate(([0.0], np.cumsum(absd)))
SIG = np.full(n, np.nan)
kk = np.arange(NROLL, n)
SIG[kk] = 1.2533 * (cum[kk] - cum[kk - NROLL]) / NROLL


def chain_rolling(wvec, hmax=HMAX, i0=NROLL):
    cap = n // 2 + 8
    ent = np.empty(cap, dtype=np.int64); ext = np.empty(cap, dtype=np.int64)
    yy = np.empty(cap); kd = np.empty(cap, dtype=np.int8); ww = np.empty(cap)
    kc = 0; i = i0; chunks = (16, 64, 256, 1024)
    while i < n - 1:
        w = wvec[i]
        if not np.isfinite(w) or w <= 0:
            i += 1; continue
        P = CL[i]; up = P + w; dn = P - w; end = min(i + 1 + hmax, n)
        j = i + 1; hit = -1; yv = 0.0; kd_ = 1; ci = 0
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1; ke = min(j + step, end)
            bu = HI[j:ke] >= up; bl = LO[j:ke] <= dn; bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                if bu[t] and bl[t]:
                    yv = -1.0; kd_ = 2
                else:
                    yv = 1.0 if bu[t] else -1.0
                break
            j = ke
        if hit < 0:
            hit = end - 1; yv = (CL[hit] - P) / w; kd_ = 0
        ent[kc] = i; ext[kc] = hit; yy[kc] = yv; kd[kc] = kd_; ww[kc] = w; kc += 1
        i = hit
        if i >= n - 1:
            break
    return ent[:kc], ext[:kc], yy[:kc], kd[:kc], ww[:kc]


def cellof(wsig):
    ENT, EXT, Y, KD, WB = chain_rolling(wsig * SIG)
    TSE = TS[ENT]
    s = TSE < T_END
    Y, KD, TSE, WB = Y[s], KD[s], TSE[s], WB[s]
    x = Y[1:] * Y[:-1]
    d = (TSE // 86400)[1:]
    tt = TSE[1:]
    out = dict(w=wsig, Y=Y, x=x, day=d, tse=tt, n=len(x),
               m=float(x.mean()), se=se_day(x, d), time_rate=float((KD == 0).mean()),
               wmed=float(np.median(WB)))
    out["t"] = out["m"] / out["se"]
    for nm, mk in (("is", tt < T_OOS), ("os", tt >= T_OOS)):
        xx = x[mk]
        if len(xx) < 40:
            out[nm] = None; continue
        se = se_day(xx, d[mk])
        out[nm] = dict(n=len(xx), m=float(xx.mean()), se=se, t=float(xx.mean() / se))
    return out


say("# [REFUTE] cycle88 攻撃 D — 密格子の族全体の多重性と「どの w」の真 OOS")
say("")
say("生成: %s ／ 事前固定は本スクリプト docstring" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")
C = {w: cellof(w) for w in WDENSE}

# ---------------------------------------------------------------- T-D1
say("## 1. T-D1: 密格子 %d 点の family-wise 多重性（巡回シフト帰無 %d draw）" % (len(WDENSE), NSHIFT))
say("")
TN = {w: np.empty(NSHIFT) for w in WDENSE}
for q in range(NSHIFT):
    for w in WDENSE:
        Y = C[w]["Y"]
        off = int(RNG.integers(3, len(Y) - 3))
        Yr = np.roll(Y, off)
        xs = Y[1:] * Yr[:-1]
        se = se_day(xs, C[w]["day"])
        TN[w][q] = xs.mean() / se if se > 0 else 0.0
MAXT = np.max(np.abs(np.column_stack([TN[w] for w in WDENSE])), axis=1)
obs_abs = {w: abs(C[w]["t"]) for w in WDENSE}
wmax = max(WDENSE, key=lambda w: obs_abs[w])
fw_p = float((MAXT >= obs_abs[wmax]).mean())

order = sorted(WDENSE, key=lambda w: -obs_abs[w])
remaining = list(order)
adj_prev = 0.0
ADJ = {}
for w in order:
    mx = np.max(np.abs(np.column_stack([TN[k] for k in remaining])), axis=1)
    praw = float((np.abs(TN[w]) >= obs_abs[w]).mean())
    padj = max(adj_prev, float((mx >= obs_abs[w]).mean()))
    adj_prev = padj
    ADJ[w] = (praw, padj)
    remaining.remove(w)

say("| w/σ₁ | n | t | 単独 p | **step-down 調整 p** | 調整後 < 0.05 |")
say("|---|---|---|---|---|---|")
for w in order:
    praw, padj = ADJ[w]
    say("| %.1f | %d | %+.2f | %.3f | **%.3f** | %s |"
        % (w, C[w]["n"], C[w]["t"], praw, padj, "**はい**" if padj < 0.05 else "いいえ"))
say("")
say("- 実測 max_w|t| = **%.2f**（w/σ₁ %.1f）／帰無 max の平均 %.2f・95 分位 **%.2f**"
    % (obs_abs[wmax], wmax, MAXT.mean(), float(np.percentile(MAXT, 95))))
say("- **密格子の family-wise p = %.3f**" % fw_p)
nsurv = sum(1 for w in WDENSE if ADJ[w][1] < 0.05)
say("- 調整後 p < 0.05 のセル = **%d / %d**" % (nsurv, len(WDENSE)))
say("- **T-D1 判定: %s**（事前固定: FW p > 0.05 で族は破壊）"
    % ("**破壊 BROKEN**" if fw_p > 0.05 else "**非破壊（族は生存）**"))
say("- 参考: c88 の 4 点族の帰無 max 95 分位は 2.32 だったが、密格子 11 点では **%.2f** に上がる"
    % float(np.percentile(MAXT, 95)))
say("  ＝ **格子を細かくするほど「良いセル」の帰無の床が上がる**（候補 240 の w 軸版）。")
say("")

# ---------------------------------------------------------------- T-D2 真 OOS
say("## 2. ★T-D2: w の選択は雑音か（在で argmax を選び、外で当てる・先読みゼロ）")
say("")
say("| w/σ₁ | 在 n | 在 t | 外 n | 外 t | 在→外 の符号 |")
say("|---|---|---|---|---|---|")
for w in WDENSE:
    a = C[w]["is"]; b = C[w]["os"]
    if a is None or b is None:
        continue
    say("| %.1f | %d | %+.2f | %d | %+.2f | %s |"
        % (w, a["n"], a["t"], b["n"], b["t"],
           "一致" if np.sign(a["m"]) == np.sign(b["m"]) else "**反転**"))
say("")
cand = [w for w in WDENSE if C[w]["is"] and C[w]["os"]]
w_is = max(cand, key=lambda w: C[w]["is"]["t"])
say("- **在 argmax t = w/σ₁ %.1f**（在 t %+.2f）→ **外 t = %+.2f**（外 m1 %+.5f・n %d）"
    % (w_is, C[w_is]["is"]["t"], C[w_is]["os"]["t"], C[w_is]["os"]["m"], C[w_is]["os"]["n"]))
say("- 比較: c88 が c85 から持ってきた **24.1** は 在 t %+.2f → 外 t %+.2f"
    % (C[24.1]["is"]["t"], C[24.1]["os"]["t"]))
say("- 外で最大の w は **%.1f**（外 t %+.2f）＝ 在 argmax と %s"
    % (max(cand, key=lambda w: C[w]["os"]["t"]),
       max(C[w]["os"]["t"] for w in cand),
       "一致" if max(cand, key=lambda w: C[w]["os"]["t"]) == w_is else "**不一致**"))
rho = np.corrcoef([C[w]["is"]["t"] for w in cand], [C[w]["os"]["t"] for w in cand])[0, 1]
say("- 在 t と 外 t の 格子上の相関 = **%+.2f**（n=%d 点・格子は入れ子標本なので独立ではない）"
    % (rho, len(cand)))
say("- **T-D2 判定: %s**（事前固定: 在 argmax の 外 t < 1.0 で破壊）"
    % ("**破壊 BROKEN**" if C[w_is]["os"]["t"] < 1.0 else "非破壊"))
say("")

# ---------------------------------------------------------------- T-D3 符号
say("## 3. T-D3: 族の棄却は「1 つの符号付き優位」と読めるか")
say("")
MAXS = np.max(np.column_stack([TN[w] for w in WDENSE]), axis=1)
MINS = np.min(np.column_stack([TN[w] for w in WDENSE]), axis=1)
o_max = max(C[w]["t"] for w in WDENSE)
o_min = min(C[w]["t"] for w in WDENSE)
p_up = float((MAXS >= o_max).mean())
p_dn = float((MINS <= o_min).mean())
both = float(((MAXS >= o_max) & (MINS <= o_min)).mean())
say("| 側 | 実測 | 帰無 95/5 分位 | 片側 FW p |")
say("|---|---|---|---|")
say("| max_w t（継続） | %+.2f | %+.2f | **%.3f** |" % (o_max, float(np.percentile(MAXS, 95)), p_up))
say("| min_w t（反転） | %+.2f | %+.2f | **%.3f** |" % (o_min, float(np.percentile(MINS, 5)), p_dn))
say("")
say("- 実測は **小さい w で負（w/σ₁ 6 で t %+.2f）・大きい w で正（28 で t %+.2f）** の両側。"
    % (C[6.0]["t"], C[28.0]["t"]))
say("- 帰無で「両側が同時に実測以上」= %.3f。**片側ずつでは上側 p %.3f / 下側 p %.3f**" % (both, p_up, p_dn))
say("- **T-D3 判定: %s**（事前固定: 両側が同時に有意なら「1 つの符号付き優位」という読み方は破壊）"
    % ("**破壊 BROKEN**" if (p_up < 0.05 and p_dn < 0.05) else "非破壊"))
say("")
say("## 4. 次サイクルが登記すべき 1 つの統計量（反証レーンからの構成的な出力）")
say("")
say("密格子を開くと t は %+.2f〜%+.2f で非単調に暴れる（攻撃 B の B4）。個別セルを選ぶのは候補 240 の罠。"
    % (min(C[w]["t"] for w in WDENSE), max(C[w]["t"] for w in WDENSE)))
say("登記可能な 1 つの量 = **max_w|t| の族統計量とその FW p**（本表 §1）。これは")
say("セル選択の自由度を帰無の中に入れ込むので、事後に w を選び直しても値が動かない。")
say("")
say("| 登記候補 | 実測 | FW p | 次サイクルで使えるか |")
say("|---|---|---|---|")
say("| max_w|t|（11 点格子） | %.2f | %.3f | %s |"
    % (obs_abs[wmax], fw_p, "**使える**" if fw_p < 0.05 else "使えない"))
say("| 在 argmax → 外 の t（真 OOS・1 自由度） | %+.2f | — | **使える（先読みゼロ）** |"
    % C[w_is]["os"]["t"])
say("| 個別セル（例 w=28 の t %+.2f） | %+.2f | %.3f | %s |"
    % (C[28.0]["t"], C[28.0]["t"], ADJ[28.0][1],
       "使える" if ADJ[28.0][1] < 0.05 else "**使えない（調整後 p %.3f）**" % ADJ[28.0][1]))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
