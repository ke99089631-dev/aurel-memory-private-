# -*- coding: utf-8 -*-
"""
[研究 cycle92c] 自分の結論に対する**最も重大な反証**を数で詰める（憲章 4 条・補遺 C）
=====================================================================================
c92/c92b の結論「どの向き規則も受動ロングを超えない（d<0・36/36 セル）」は、恒等式
   d = −2·E[y·1{s=−1}] − 門
より「**両腕の条件付き平均が正**」と等価。だが 2014-2026H1 は 3 銘柄すべてが強い上昇窓
（XAU 1200→3300・US500 1800→6000・US100 3500→22000）。
⇒ **私の「一般法則」は規則についての法則ではなく、この標本のドリフトについての法則かもしれない。**
   E[y·1{s=−1}] = P(short)·(E[y] + (E[y|short] − E[y])) と分解すると、第 1 項（ドリフト）が
   第 2 項（向きの情報）を機械的に押し潰している可能性がある。

事前固定（走る前）
  C1: **ドリフト中立版**の腕項 arm_dm = −2·P(short)·(E[y|short] − E[y]) を 36 セル × 在/外 で出し、
      門と比べる。arm_dm > 門 なら「**ドリフトを除けば規則には換金可能な向き情報がある**」。
      ※これは反事実（ドリフトの無い市場は取引できない）＝ refute_c91 §2 の指摘どおり**受取り不可**。
        しかし「情報か / ドリフトか」の科学的分離としては正しい問い。
      t は保存済み se_d で近似（P(short)·E[y] の推定誤差は低次・**近似と明記**）。
  C2: 各窓・銘柄のドリフトを印字（E[y] の h 依存と年率価格ドリフト）。
  C3: 72 セル（36 × 在/外）のうち「負の平均を持つ部分集合」が実在した**唯一のセル**を特定し、
      反対の窓での値を併記（＝在で見つけた唯一の候補が外で死ぬかを 1 行で）。
  破壊条件: 外で arm_dm > 門 のセルが過半（>18/36）なら「d<0 は標本ドリフトの産物」＝私の一般化は過大主張。
安全: 読取り・分析のみ。入力は c92 worker の scalar JSON のみ・秒。
"""
import os, json, time
import numpy as np

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "c92c_drift_vs_information_result.md")
NAMES = ("XAU", "US500", "US100")
HS = [1, 2, 4, 8, 16, 32, 64, 128, 288, 576, 1152, 2304]

ST = {}; META = {}
for nm in NAMES:
    with open(os.path.join(BASE, "data", "c92_cells_%s.json" % nm), encoding="utf-8") as f:
        o = json.load(f)
    META[nm] = tuple(o["meta"]); ST[nm] = {int(k): v for k, v in o["st"].items()}

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


say("# [研究 cycle92c] ドリフトか情報か — c92 の「一般法則」への最大の反証を数で詰める")
say("")
say("事前固定 = 本スクリプト docstring。入力は c92 の scalar JSON のみ。")
say("")

say("## C2. この標本のドリフト（まず押し潰す側の大きさを出す）")
say("")
say("| 銘柄 | 窓 | E[y] @h=1 | @h=288 | @h=2304 | 門/2 @h=288 | **E[y]@288 / (門/2)@288** |")
say("|---|---|---|---|---|---|---|")
for nm in NAMES:
    for tag, jp in (("在", "ins"), ("外", "oos")):
        a1 = ST[nm][1][jp]; a288 = ST[nm][288][jp]; a2304 = ST[nm][2304][jp]
        say("| %s | %s | %+.5f | %+.5f | %+.5f | %.5f | **%+.1f×** |"
            % (nm, tag, a1["ey"], a288["ey"], a2304["ey"], a288["gf"] / 2.0, a288["ey"] / (a288["gf"] / 2.0)))
say("")
say("- ドリフトは 1 日地平で門の半分の **数倍〜十数倍**。⇒ 腕項の符号はドリフトに支配され得る（反証の芯）。")
say("")

say("## C1. ドリフト中立版の腕項 arm_dm = −2·P(short)·(E[y\\|short] − E[y]) vs 門（★反証本体）")
say("")
say("| 銘柄 | 窓 | arm_dm > 0 セル | **arm_dm > 門 セル** | 最良 arm_dm | その h | その 門 | 近似 t (d_dm/se_d) |")
say("|---|---|---|---|---|---|---|---|")
TOT = {"ins": [0, 0], "oos": [0, 0]}
BEST = {}
for nm in NAMES:
    for tag, jp in (("在", "ins"), ("外", "oos")):
        rows = []
        for h in HS:
            b = ST[nm].get(h, {}).get(jp)
            if not b:
                continue
            dev = b["eyshort"] - b["ey"]
            adm = -2.0 * b["pshort"] * dev
            ddm = adm - b["gf"]
            rows.append((h, adm, b["gf"], ddm, ddm / b["se_d"] if b["se_d"] > 0 else 0.0))
        npos = sum(1 for r in rows if r[1] > 0)
        ncross = sum(1 for r in rows if r[3] > 0)
        TOT[jp][0] += ncross; TOT[jp][1] += len(rows)
        best = max(rows, key=lambda r: r[3])
        BEST[(nm, jp)] = best
        say("| %s | %s | %d / %d | **%d / %d** | %+.5f | %d | %.4f | %+.2f |"
            % (nm, tag, npos, len(rows), ncross, len(rows), best[1], best[0], best[2], best[4]))
say("")
say("- **外 合計 arm_dm > 門 = %d / %d セル**／在 **%d / %d**（破壊条件は 外 >18/36）" % (TOT["oos"][0], TOT["oos"][1], TOT["ins"][0], TOT["ins"][1]))
say("- 判定: **%s**" % ("反証が成立 — d<0 は標本ドリフトの産物であり、c92 の一般化は過大主張"
                      if TOT["oos"][0] > 18 else
                      "反証は**不成立** — ドリフトを除いても（反事実の世界でも）腕の向き情報は門を越えない"))
say("")
say("| 銘柄 | 窓 | h | E[y\\|short] | E[y] | 偏差 E[y\\|short]−E[y] | arm_dm | 門 | d_dm | 近似 t |")
say("|---|---|---|---|---|---|---|---|---|---|")
for nm in NAMES:
    for tag, jp in (("在", "ins"), ("外", "oos")):
        for h in (1, 2, 32, 288, 1152):
            b = ST[nm].get(h, {}).get(jp)
            if not b:
                continue
            dev = b["eyshort"] - b["ey"]
            adm = -2.0 * b["pshort"] * dev
            say("| %s | %s | %d | %+.5f | %+.5f | **%+.5f** | %+.5f | %.4f | %+.5f | %+.2f |"
                % (nm, tag, h, b["eyshort"], b["ey"], dev, adm, b["gf"], adm - b["gf"],
                   (adm - b["gf"]) / b["se_d"] if b["se_d"] > 0 else 0.0))
say("")

say("## C3. 72 セル中「負の平均を持つ部分集合」が実在した唯一のセルと、その反対窓")
say("")
say("| 銘柄 | h | 窓 | n | E[y\\|short] | 門/2 | 条件 E[y\\|short] ≤ −門/2 | d | t_d | d/MDE |")
say("|---|---|---|---|---|---|---|---|---|---|")
for nm in NAMES:
    for h in HS:
        for tag, jp in (("在", "ins"), ("外", "oos")):
            b = ST[nm].get(h, {}).get(jp)
            if not b:
                continue
            if b["eyshort"] <= -b["gf"] / 2.0:
                for tag2, jp2 in (("在", "ins"), ("外", "oos")):
                    c = ST[nm][h][jp2]
                    say("| %s | %d | %s%s | %d | **%+.5f** | %.5f | %s | %+.5f | %+.2f | %+.2f× |"
                        % (nm, h, tag2, "（該当）" if jp2 == jp else "（反対窓）", c["n"], c["eyshort"],
                           c["gf"] / 2.0, "満たす" if c["eyshort"] <= -c["gf"] / 2.0 else "**満たさない**",
                           c["d"], c["t_d"], c["dmde"]))
say("")
say("経過 **%.2f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
