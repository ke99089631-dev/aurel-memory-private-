# -*- coding: utf-8 -*-
"""
[研究 cycle91c] c91/c91b が互いに矛盾した 1 点を潰す ＋ side 中立 net に SE を付ける
=====================================================================================
■ 矛盾（走ってから見つけた・これが本サイクル最大の反証候補）
  c91 §5 の 外 2 分割は 金 w=40 で **前半 −0.0174 (n 205) / 後半 +0.1800 (n 240)** ＝ **符号不一致**。
  ところが c91b §3 の暦年別は **2021〜2026 の 6 年すべて正**。両立するには
  「2023 年の後半（分割点 ≈ 2023-09）に極端な正の塊がある」しかない。**どちらが本当かを測る。**

■ 事前固定（走る前）
  E1 半期別 net（n つき）: 2021H1 .. 2026H1。c91 §5 と c91b §3 の両方と整合する分解を 1 枚で出す。
  E2 **四半期 leave-one-out jackknife**: 1 四半期を落としたときの 外 net の最小値。
     判定: 最小値が <= 0 なら「1 四半期の除去で消える ＝ 1 エピソード」。
     併せて Σnet の最大寄与四半期のシェア（> 50% なら 1 エピソード確定）。
  E3 side 中立 net（c91b §2）に**日クラスタ SE と t** を付ける（c91b は SE を印字していなかった）。
     side 中立 net = (long net + short net)/2 は、ドリフトが long に +d / short に −d と対称に入る限り
     ドリフトを 1 次で除去した推定量。その t が 2 を割るなら、ドリフト除去後は**判定不能**。
  E4 まとめの 1 行: 3 銘柄の max_w (net/MDE) と、**事前固定 R2 の knife-edge 性**（「12 点すべて <= 0」）を印字。
  対象: 金 w=40（1 自由度セル）・金 w=28（外 最大 t セル）・US500 w=32・US100 w=20。

安全: 読取り・分析のみ。既存 npz のみ・新規 M5 scan ゼロ・発注なし・本番/プロップ不触・外部通信なし。
"""
import os, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(_HERE, "c91_barrier_gate_zero_oos.py")
with open(_SRC, encoding="utf-8") as _f:
    _code = _f.read().split("\n# ================================================================ run")[0]
_NS = {"__name__": "c91_prefix", "__file__": _SRC}
exec(compile(_code, _SRC, "exec"), _NS)
cell, agg, load_sym, sigma1, se_day = _NS["cell"], _NS["agg"], _NS["load_sym"], _NS["sigma1"], _NS["se_day"]
WDENSE, T_BEG, T_END, T_OOS = _NS["WDENSE"], _NS["T_BEG"], _NS["T_END"], _NS["T_OOS"]
SPREAD_BP, MDE_K = _NS["SPREAD_BP"], _NS["MDE_K"]

BASE = os.path.dirname(_HERE)
OUT = os.path.join(BASE, "data", "c91c_episode_sideneutral_result.md")

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def dayse(v, ts):
    u, inv = np.unique(ts // 86400, return_inverse=True)
    return se_day(v, inv, len(u))

def ymd(t):
    return datetime.fromtimestamp(int(t), tz=timezone.utc)


say("# [研究 cycle91c] 1 エピソード検査（半期・四半期 jackknife）＋ side 中立 net の SE")
say("")
say("生成: %s ／ 事前固定 = 本スクリプト docstring" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

SYMS = [("XAU", "XAU_m5_ohlc", True), ("US500", "US500_m5_close", False), ("US100", "US100_m5_close", False)]
D, SP = {}, {}
for nm, fn, oh in SYMS:
    ts, hi, lo, cl = load_sym(fn, ohlc=oh)
    m = (ts >= T_BEG) & (ts < T_END)
    TS, HI, LO, CL = ts[m], hi[m], lo[m], cl[m]
    D[nm] = (TS, HI, LO, CL, sigma1(CL))
    px = float(np.median(CL))
    SP[nm] = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * px

TARG = [("XAU", 40.0), ("XAU", 28.0), ("US500", 32.0), ("US100", 20.0)]
CC = {}
for nm, w in TARG:
    c = cell(D[nm], w, False, SP[nm])
    m = c["ts"] >= T_OOS
    CC[(nm, w)] = dict(net=c["net"][m], ts=c["ts"][m], sgn=c["sgn"][m])

# ------------------------------------------------------------------ E1
say("## 1. E1 — 半期別 net（c91 §5 の 2 分割と c91b §3 の暦年別を同時に説明する分解）")
say("")
for nm, w in (("XAU", 40.0), ("XAU", 28.0)):
    d = CC[(nm, w)]
    lab = np.array(["%dH%d" % (ymd(t).year, 1 if ymd(t).month <= 6 else 2) for t in d["ts"]])
    say("**%s w=%.1f**（外 net %+.5f・n %d・Σnet %+.2f）"
        % (nm, w, float(d["net"].mean()), len(d["net"]), float(d["net"].sum())))
    say("")
    say("| 半期 | n | net | Σnet | 寄与シェア |")
    say("|---|---|---|---|---|")
    tot = float(d["net"].sum())
    for u in sorted(set(lab.tolist())):
        k = lab == u
        s = float(d["net"][k].sum())
        say("| %s | %d | %+.5f | %+.3f | %+.1f%% |" % (u, int(k.sum()), float(d["net"][k].mean()), s, 100 * s / tot))
    say("")

# ------------------------------------------------------------------ E2
say("## 2. E2 — ★四半期 leave-one-out jackknife（1 エピソード判定）")
say("")
say("| 銘柄 | w | 外 net | **1Q 落としの最小 net** | その四半期 | 最大寄与 Q のシェア | 正の Q / 全 Q | 判定 |")
say("|---|---|---|---|---|---|---|---|")
for nm, w in TARG:
    d = CC[(nm, w)]
    q = np.array(["%dQ%d" % (ymd(t).year, (ymd(t).month - 1) // 3 + 1) for t in d["ts"]])
    qs = sorted(set(q.tolist()))
    tot = float(d["net"].sum())
    jk = {}
    for u in qs:
        k = q != u
        jk[u] = float(d["net"][k].mean())
    wmin = min(jk, key=lambda u: jk[u])
    shares = {u: float(d["net"][q == u].sum()) / tot for u in qs}
    smax = max(shares, key=lambda u: shares[u])
    npos = sum(1 for u in qs if d["net"][q == u].mean() > 0)
    say("| %s | %.1f | %+.5f | **%+.5f** | %s | **%+.1f%%**（%s） | %d / %d | %s |"
        % (nm, w, float(d["net"].mean()), jk[wmin], wmin, 100 * shares[smax], smax, npos, len(qs),
           "**1 四半期で消える**" if jk[wmin] <= 0 else ("**1 エピソード（>50%）**" if shares[smax] > 0.5 else "1 エピソードではない")))
say("")

# ------------------------------------------------------------------ E3
say("## 3. E3 — side 中立 net に SE と t を付ける（c91b §2 の欠落を埋める）")
say("")
say("| 銘柄 | w | 外 net (t) | **side 中立 net** | そのSE | **その t** | MDE | net/MDE | 判定 |")
say("|---|---|---|---|---|---|---|---|---|")
for nm, w in TARG:
    d = CC[(nm, w)]
    lo_ = d["sgn"] > 0; sh_ = ~lo_
    pl, ps = lo_.mean(), sh_.mean()
    # side 中立 = 等重み平均。各本に重み 0.5/p_side を与えた平均の日クラスタ SE
    wgt = np.where(lo_, 0.5 / pl, 0.5 / ps)
    v = d["net"] * wgt
    se = dayse(v, d["ts"])
    mn = float(v.mean())
    se0 = dayse(d["net"], d["ts"])
    say("| %s | %.1f | %+.5f (%+.2f) | **%+.5f** | %.5f | **%+.2f** | %.5f | %+.2f× | %s |"
        % (nm, w, float(d["net"].mean()), float(d["net"].mean()) / se0, mn, se, mn / se,
           MDE_K * se, mn / (MDE_K * se),
           "side 中立でも t>=2" if mn / se >= 2.0 else "**ドリフト除去後は判定不能（t<2）**"))
say("")
say("- side 中立 net は、ドリフトが long に +d / short に −d と**対称に**入る限りドリフトを 1 次で除去する。")
say("  c91 §4 の μ̂ 模型（+0.0644）とこの等重み（下表）が近ければ、除去は模型の選択に頑健。")
say("")

# ------------------------------------------------------------------ E4
say("## 4. E4 — まとめ: 3 銘柄の max_w (net/MDE) と 事前固定 R2 の knife-edge 性")
say("")
say("| 銘柄 | max_w net | その w | max_w (net/MDE) | net>0 のセル数 | **R2「12 点すべて<=0」** | 経済的な読み |")
say("|---|---|---|---|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    A = {}
    for w in WDENSE:
        c = cell(D[nm], w, False, SP[nm])
        A[w] = agg(c, c["ts"] >= T_OOS)
    wm = max(WDENSE, key=lambda w: A[w]["net"] if A[w] else -9e9)
    rat = {w: (A[w]["net"] / A[w]["mde"]) if A[w] else -9e9 for w in WDENSE}
    wr = max(WDENSE, key=lambda w: rat[w])
    npos = sum(1 for w in WDENSE if A[w] and A[w]["net"] > 0)
    say("| %s | %+.5f | %.1f | **%+.2f×**（w %.1f） | %d / 12 | %s | %s |"
        % (nm, A[wm]["net"], wm, rat[wr], wr, npos, "成立" if npos == 0 else "**不成立**",
           "門を越える余地あり" if rat[wr] >= 1.0 else ("すべて MDE 未満 ＝ **測れていない**" if rat[wr] > 0 else "全セル負")))
say("")
say("- **事前固定 R2 は knife-edge だった**: 「12 点すべて net<=0」は 1 セルが +0.00016（US500 w=16・net/MDE +0.00×）")
say("  でも不成立になる。経済的に意味のある閉鎖条件は **max_w (net/MDE) < 閾** であるべき（方法論候補へ）。")
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
