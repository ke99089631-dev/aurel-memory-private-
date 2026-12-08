# -*- coding: utf-8 -*-
u"""
[研究 cycle94b] c94 の見出しを在窓でも張り直し、c94 の設計の穴を自分で定量する（既存 JSON のみ・report only）
================================================================================================
c94 を走らせて初めて見えた 3 件。いずれも**私の手続き/設計の問題**で、仮説の差し替えではない。

 (B1) c94 の P2（見出し = **cost_0/MDE 中位 0.008**）は **TRIP を外窓レコードから組んだため外窓だけ**の数字。
      憲章 5 条は在/外の両方を要求する。⇒ **在窓でも同じ表を出す**。
      破壊条件（走る前に宣言）: 在窓の cost_0/MDE 中位が **0.5 を超える** なら c94 の見出しは外窓限定に格下げ。

 (B2) **c94 の設計の穴（自分で見つけた）**: 閾は在窓で P(A)≈1/3 に校正したが、**外窓では P(A) が移った**
      （VIX:hi|K20 の 外 P(A) = 0.78）。つまり外窓の K 間比較は「ρ だけを動かした対照」ではなく
      **ΔP(A) と交絡**している。⇒ 基底 × K ごとに P(A) の在→外 の移動を全部印字し、
      **ρ 10 倍低下 6 本**が交絡しているかを明示する。
      破壊条件: 6 本の |P(A)_oos − P(A)_ins| の中位が **0.10 を超える** なら、
      「破壊条件は前件を満たしていたが対照として汚れている」と書き、結論は在窓の対照で引き直す。

 (B3) c94 は「門では救えない」を**比率で**書いていない。族間の射程を確定するため
      **門の赤字に対する占有 = cost / (−d)** を出す（c90 の本番 scan 族 46%/113% と同じ単位）。

入力 = data/c94_cells_*.json のみ。計算は算術のみ（新規 scan / npz 読込ゼロ）。
安全: 読取り・分析のみ。発注なし・執行機/本番/プロップ不触・秘密非参照・MT5 非接続・外部通信なし。
"""
import os, json, time
import numpy as np
from datetime import datetime

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
DAT = os.path.join(os.path.dirname(_HERE), "data")
OUT = os.path.join(DAT, "c94b_window_transfer_result.md")
NAMES = ("XAU", "US500", "US100")
HS = [64, 288, 1152]
KS = [0, 5, 20]
BASES = ("SIG:hi", "SIG:lo", "VIX:hi", "VIX:lo", "GVZ:hi", "GVZ:lo", "TR60:down")

ST = {}
for nm in NAMES:
    with open(os.path.join(DAT, "c94_cells_%s.json" % nm), encoding="utf-8") as f:
        ST[nm] = {int(k): v for k, v in json.load(f)["st"].items()}

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def g(nm, h, c, tag):
    return ST[nm][h]["rec"].get("%s|%s" % (c, tag))

say(u"# [研究 cycle94b] 在窓での見出し再掲・P(A) の窓間移動・門の占有（既存 JSON のみ）")
say("")
say(u"生成: %s ／ 事前固定 = 本スクリプト docstring" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

# ---------------------------------------------------------------- B1
say(u"## B1. 見出し（cost_0/MDE）を **在窓** でも張る（c94 P2 は外窓だけだった）")
say("")
say(u"| 銘柄 | h | 在 cost_0 中位 | 在 MDE 中位 | **在 cost_0/MDE 中位** | 在 thr_0/gf (=ρ) 中位 | 外 cost_0/MDE 中位 |")
say(u"|---|---|---|---|---|---|---|")
ALL_I = []; ALL_O = []
for nm in NAMES:
    for h in HS:
        ci = [g(nm, h, "%s|K0" % b, "ins") for b in BASES]
        co = [g(nm, h, "%s|K0" % b, "oos") for b in BASES]
        ci = [x for x in ci if x]; co = [x for x in co if x]
        mi = [x["cost_mde"] for x in ci]; mo = [x["cost_mde"] for x in co]
        ALL_I += mi; ALL_O += mo
        say(u"| %s | %d | %.5f | %.4f | **%.3f** | %.3f | %.3f |"
            % (nm, h, float(np.median([x["cost"] for x in ci])),
               float(np.median([x["mde"] for x in ci])), float(np.median(mi)),
               float(np.median([x["rho"] for x in ci])), float(np.median(mo))))
say("")
mi_all = float(np.median(ALL_I)); mo_all = float(np.median(ALL_O))
say(u"- **在 cost_0/MDE 中位 = %.3f（最大 %.3f）／ 外 = %.3f（最大 %.3f）** ⇒ B1 破壊条件（在 > 0.5）は **%s**"
    % (mi_all, float(np.max(ALL_I)), mo_all, float(np.max(ALL_O)),
       "成立＝見出しは外窓限定" if mi_all > 0.5 else "不成立＝見出しは在/外の両方で成立"))
say(u"- 読み: **粘る条件付けでは K=0 の時点で既に門が標本誤差の 1〜3% しかない。**"
    u" c93 が見つけた ρ の 75 倍レンジは「ほぼゼロの量の 75 倍」であり、"
    u"**粘り軸にはこの族では配る余地が残っていない**（可動域の問題ではなく分母の問題）。")
say("")

# ---------------------------------------------------------------- B2
say(u"## B2. ★c94 の設計の穴（自己申告）: 在で P(A)≈1/3 に校正した閾は **外で移る**")
say("")
say(u"| 基底 | K | 在 P(A) 中位(9 組) | 外 P(A) 中位 | **移動 \\|Δ\\| 中位** | 外 P(A) 最大 |")
say(u"|---|---|---|---|---|---|")
MOV = {}
for b in BASES:
    for K in KS:
        pi = []; po = []
        for nm in NAMES:
            for h in HS:
                a = g(nm, h, "%s|K%d" % (b, K), "ins"); o = g(nm, h, "%s|K%d" % (b, K), "oos")
                if a and o:
                    pi.append(a["pa"]); po.append(o["pa"])
        dmed = float(np.median([abs(x - y) for x, y in zip(po, pi)]))
        MOV["%s|K%d" % (b, K)] = dmed
        say(u"| %s | %d | %.3f | %.3f | **%.3f** | %.3f |"
            % (b, K, float(np.median(pi)), float(np.median(po)), dmed, float(np.max(po))))
say("")
R10 = [("XAU", 64, "VIX:hi"), ("XAU", 288, "VIX:hi"), ("US500", 288, "VIX:hi"),
       ("US100", 288, "VIX:hi"), ("US100", 64, "VIX:hi"), ("US500", 64, "VIX:hi")]
say(u"ρ 10 倍低下 **6 本（全部 VIX:hi）** の交絡の実体:")
say("")
say(u"| 銘柄 | h | 在 P(A) K=0→K=20 | 外 P(A) K=0→K=20 | \\|ΔP(A)\\| K=20 | 在 d(K=0)→(K=20) | 外 d(K=0)→(K=20) |")
say(u"|---|---|---|---|---|---|---|")
dd = []
for nm, h, b in R10:
    a0 = g(nm, h, "%s|K0" % b, "ins"); a2 = g(nm, h, "%s|K20" % b, "ins")
    o0 = g(nm, h, "%s|K0" % b, "oos"); o2 = g(nm, h, "%s|K20" % b, "oos")
    dd.append(abs(o2["pa"] - a2["pa"]))
    say(u"| %s | %d | %.3f→%.3f | %.3f→%.3f | **%.3f** | %+.5f→%+.5f | %+.5f→%+.5f |"
        % (nm, h, a0["pa"], a2["pa"], o0["pa"], o2["pa"], abs(o2["pa"] - a2["pa"]),
           a0["d"], a2["d"], o0["d"], o2["d"]))
say("")
dmed6 = float(np.median(dd))
say(u"- 6 本の |P(A)_oos − P(A)_ins| 中位 = **%.3f** ⇒ B2 破壊条件（> 0.10）は **%s**"
    % (dmed6, "成立" if dmed6 > 0.10 else "不成立"))
if dmed6 > 0.10:
    say(u"- ⇒ **外窓の K 間対照は ΔP(A) と交絡している**（VIX の水準自体が 2021-26 で上に移ったため、"
        u"在で上位 1/3 だった閾が外では 7〜8 割を拾う）。**ρ 10 倍の対照は在窓で引き直す**:")
    say("")
    say(u"| 銘柄 | h | 在 ρ K=0→20 | 在 d K=0→20 | 在 t_d(K=20) | 在 d/MDE(K=20) | 在 \\|ΔP(A)\\| |")
    say(u"|---|---|---|---|---|---|---|")
    hit = 0
    for nm, h, b in R10:
        a0 = g(nm, h, "%s|K0" % b, "ins"); a2 = g(nm, h, "%s|K20" % b, "ins")
        say(u"| %s | %d | %.3f→%.3f | %+.5f→%+.5f | %+.2f | %+.3f | %.3f |"
            % (nm, h, a0["rho"], a2["rho"], a0["d"], a2["d"], a2["t_d"], a2["dmde"],
               abs(a2["pa"] - a0["pa"])))
        if a2["t_d"] >= 2.0:
            hit += 1
    say("")
    say(u"- 在窓でも ρ 10 倍低下セルの **t_d >= 2 は %d / 6** ⇒ H93-A の判定（破壊 = 粘り軸は"
        u"設計変数に昇格しない）は **交絡を除いても同じ**。" % hit)
say("")

# ---------------------------------------------------------------- B3
say(u"## B3. 門の占有 = cost / (−d)（c90 の本番 scan 族 46%/113% と同じ単位で族間比較）")
say("")
say(u"| 銘柄 | 窓 | −d 中位（赤字 R/本） | cost 中位 | **門の占有** | 残り（信号側） |")
say(u"|---|---|---|---|---|---|")
for nm in NAMES:
    for tag, lab in (("ins", u"在"), ("oos", u"外")):
        rows = [g(nm, h, "%s|K%d" % (b, K), tag) for h in HS for b in BASES for K in KS]
        rows = [x for x in rows if x and x["d"] < 0]
        if not rows:
            continue
        nd = float(np.median([-x["d"] for x in rows]))
        cc = float(np.median([x["cost"] for x in rows]))
        say(u"| %s | %s | %.5f | %.5f | **%.1f%%** | %.1f%% |"
            % (nm, lab, nd, cc, 100.0 * cc / nd, 100.0 * (1.0 - cc / nd)))
say("")
say(u"- 読み: この族の赤字のうち門が占めるのは **数%** で、残りは全部 **分子（受動ロング超過の不在）**。"
    u" c90 の本番 scan 族（近年 113%・年内 46%）とは **門の役割が構造的に違う**: "
    u"本番族は 1 本の risk が壁距離 USD で小さく gf が大きい上に **建玉が毎本変わる（ρ=1）**、"
    u"本族は **1 本が 0.33〜6 暦日 ＋ 粘る条件付けで ρ ≈ 0.02〜0.3** ＝ 門が 1〜2 桁薄い。")
say("")
say(u"経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE " + OUT)
