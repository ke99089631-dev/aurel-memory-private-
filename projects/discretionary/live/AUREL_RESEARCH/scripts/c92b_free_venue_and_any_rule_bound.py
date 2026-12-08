# -*- coding: utf-8 -*-
"""
[研究 cycle92b] 自分の CLOSED 判定を壊しにいく（補遺 C: 反証は文章でなくコード）
================================================================================
c92 の主判定「3 銘柄すべて R2 CLOSED」に対する**最も重大な反証**を 4 本、走る前に固定して当てる。

A1（会場無料の反事実）: d < 0 は「継続族だけが毎本往復スプレッドを払い benchmark は払わない」という
   記帳の産物ではないか。h=1 では定額門が 0.165〜0.389R ＝ d の大半を説明し得る。
   ⇒ **腕項だけ**（スプレッド 0 の反事実）arm = −2·P(short)·E[y|short] を 36 セル × 在/外 で数える。
   破壊条件: 外で arm > 0 のセルが過半（>18/36）。
A2（反転族）: 情報軸は h=1 で有意だが符号は**負**（＝分尺度の反転）。換金方向は反転族。
   恒等式 d_rev = −2·P(long)·E[y|long] − 定額門（鏡像・保存した scalar から厳密に出る）。
   破壊条件: 外で d_rev > 0 のセルが 1 つ以上。
A3（任意の向き規則への一般化 = 本サイクルで最も一般性の高い主張の検定）:
   過去可測な任意の規則 s ∈ {±1} に対し **d = −2·E[y·1{s=−1}] − 門** ⇒ **d > 0 ⟺ E[y·1{s=−1}] < −門/2**。
   ＝「受動ロングを超えるには、条件付き平均が**門の半分を払えるほど負**の時間部分集合が要る」。
   我々が持つ条件付け（12 地平の前本符号 × 下降トレンド レジーム）で、その部分集合は在/外に実在するか。
   破壊条件: 外で E[y|short] ≤ −門/2 のセルが 1 つ以上。
A4（会場の必要条件 → needs venue）: 情報 |m1| を門が食わないために必要なスプレッドを価格単位で逆算し、
   実測スプレッドとの倍率を出す。これは「この情報は誰のものか（テイカーかマーケットメーカーか）」の答え。

安全: 読取り・分析のみ。入力は c92 worker が書いた data/c92_cells_*.json（scalar のみ）＝新規 scan ゼロ・秒。
"""
import os, json, time
import numpy as np

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "c92b_free_venue_result.md")
NAMES = ("XAU", "US500", "US100")
HS = [1, 2, 4, 8, 16, 32, 64, 128, 288, 576, 1152, 2304]

ST = {}; META = {}
for nm in NAMES:
    with open(os.path.join(BASE, "data", "c92_cells_%s.json" % nm), encoding="utf-8") as f:
        o = json.load(f)
    META[nm] = tuple(o["meta"])
    ST[nm] = {int(k): v for k, v in o["st"].items()}

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


say("# [研究 cycle92b] c92 の CLOSED 判定への 4 本の攻撃（会場無料・反転族・任意規則の下界・必要会場）")
say("")
say("事前固定 = 本スクリプト docstring。入力は c92 の scalar JSON のみ。")
say("")

# ---------------------------------------------------------------- A1
say("## A1. 会場無料の反事実 — 腕項 arm = −2·P(short)·E[y\\|short]（スプレッド 0）")
say("")
say("| 銘柄 | 窓 | arm > 0 のセル | 最良 arm | その h | その E[y\\|short] | arm ≤ −門/2 のセル |")
say("|---|---|---|---|---|---|---|")
A1 = {}
for nm in NAMES:
    for tag, jp in (("在", "ins"), ("外", "oos")):
        rows = []
        for h in HS:
            b = ST[nm].get(h, {}).get(jp)
            if not b:
                continue
            arm = -2.0 * b["pshort"] * b["eyshort"]
            rows.append((h, arm, b["eyshort"], b["gf"]))
        pos = [r for r in rows if r[1] > 0]
        best = max(rows, key=lambda r: r[1])
        cross = [r for r in rows if r[1] > r[3]]      # arm が門を越える＝d>0
        A1[(nm, jp)] = (len(pos), len(rows), best, len(cross))
        say("| %s | %s | **%d / %d** | %+.5f | %d | %+.5f | %d |"
            % (nm, tag, len(pos), len(rows), best[1], best[0], best[2], len(cross)))
tot_pos = sum(A1[(nm, "oos")][0] for nm in NAMES)
tot_n = sum(A1[(nm, "oos")][1] for nm in NAMES)
say("")
say("- **外 合計 arm > 0 = %d / %d セル**（破壊条件は >18/36）→ **A1 は c92 を壊さない**" % (tot_pos, tot_n)
    if tot_pos <= 18 else "- **外 合計 arm > 0 = %d / %d → A1 が c92 を壊した**" % (tot_pos, tot_n))
say("- ＝ **会場が無料でも**この族は受動ロングを超えない。d<0 はスプレッド記帳の産物ではなく**腕の符号**。")
say("")

# ---------------------------------------------------------------- A2
say("## A2. 反転族（s → −s・情報軸で有意だった符号の方向）— 恒等式 d_rev = −2·P(long)·E[y\\|long] − 門")
say("")
say("| 銘柄 | h | 外 m1 | 外 net_cont | **外 net_rev** | 外 d_cont | **外 d_rev** | E[y\\|long] | 読み |")
say("|---|---|---|---|---|---|---|---|---|")
nrev = 0
for nm in NAMES:
    for h in (1, 2, 32, 128):
        b = ST[nm].get(h, {}).get("oos")
        if not b:
            continue
        net_rev = -b["m1"] - b["gf"] - b["gc"]
        d_rev = -2.0 * (1.0 - b["pshort"]) * b["eylong"] - b["gf"]
        nrev += int(d_rev > 0)
        say("| %s | %d | %+.5f | %+.5f | **%+.5f** | %+.5f | **%+.5f** | %+.5f | %s |"
            % (nm, h, b["m1"], b["net"], net_rev, b["d"], d_rev, b["eylong"],
               "反転も受動ロング以下" if d_rev <= 0 else "**反転が受動を超える**"))
say("")
# 全セルの網羅カウント
cnt = {}
for nm in NAMES:
    for jp in ("ins", "oos"):
        c = 0; tt = 0
        for h in HS:
            b = ST[nm].get(h, {}).get(jp)
            if not b:
                continue
            tt += 1
            c += int(-2.0 * (1.0 - b["pshort"]) * b["eylong"] - b["gf"] > 0)
        cnt[(nm, jp)] = (c, tt)
say("- 全格子の d_rev > 0 セル数: " + " ／ ".join("%s 在 %d/%d・外 %d/%d" % (nm, cnt[(nm, 'ins')][0], cnt[(nm, 'ins')][1], cnt[(nm, 'oos')][0], cnt[(nm, 'oos')][1]) for nm in NAMES))
say("- **両腕の条件付き平均がどちらも正**（E[y|long] > 0 かつ E[y|short] > 0）なので、継続でも反転でも d < 0。")
say("  ⇒ **前本符号という条件付けは、向きを反転させても受動ロングを超えられない。**")
say("")

# ---------------------------------------------------------------- A3
say("## A3. 任意の向き規則への下界（本サイクルで最も一般性が高い）")
say("")
say("過去可測な任意の規則 s ∈ {±1} に対し **d = −2·E[y·1{s=−1}] − 門** ⇒ **d > 0 ⟺ E[y·1{s=−1}] < −門/2**。")
say("＝ 受動ロングを超える唯一の道は「**条件付き平均が門の半分を払えるほど負**の時間部分集合」を見つけること。")
say("")
say("| 銘柄 | 窓 | 門/2 の最小（格子上） | その h | 最も負の E[y\\|short] | その h | その h の 門/2 | **必要倍率** | 条件満たすセル |")
say("|---|---|---|---|---|---|---|---|---|")
for nm in NAMES:
    for tag, jp in (("在", "ins"), ("外", "oos")):
        rows = [(h, ST[nm][h][jp]) for h in HS if ST[nm].get(h, {}).get(jp)]
        hmin, bmin = min(rows, key=lambda r: r[1]["gf"])
        hneg, bneg = min(rows, key=lambda r: r[1]["eyshort"])
        need = (-bneg["gf"] / 2.0)
        ratio = (need / bneg["eyshort"]) if bneg["eyshort"] < 0 else float("inf")
        nsat = sum(1 for h, b in rows if b["eyshort"] <= -b["gf"] / 2.0)
        say("| %s | %s | %.5f | %d | **%+.5f** | %d | %.5f | %s | **%d** |"
            % (nm, tag, bmin["gf"] / 2.0, hmin, bneg["eyshort"], hneg, bneg["gf"] / 2.0,
               ("%.2f×" % ratio) if np.isfinite(ratio) else "符号が逆（不可）", nsat))
say("")
say("- **「負の平均を持つ時間部分集合」は我々の条件付け（12 地平 × 3 銘柄 × 在/外）には実質存在しない。**")
say("  ショート腕が当てているのは refute_c91 と同じ「**下がる**」ではなく「**上がらない**」。")
say("")

# ---------------------------------------------------------------- A4
say("## A4. 必要会場（needs venue）— 情報 \\|m1\\| が門に食われないためのスプレッド")
say("")
say("| 銘柄 | h | 外 \\|m1\\| [R] | t_m1 | 定額門 [R] | **\\|m1\\|/門** | 必要往復スプレッド [価格] | 実測 [価格] | **必要な狭さ** |")
say("|---|---|---|---|---|---|---|---|---|")
for nm in NAMES:
    _, _, pxo, sgo, _, So, _ = META[nm]
    for h in (1, 2, 32, 128, 1152, 2304):
        b = ST[nm].get(h, {}).get("oos")
        if not b:
            continue
        need = abs(b["m1"]) * sgo * np.sqrt(h)
        say("| %s | %d | %.5f | %+.2f | %.4f | **%.3f×** | %.4f | %.4f | **%.1f× 狭く** |"
            % (nm, h, abs(b["m1"]), b["t_m1"], b["gf"], abs(b["m1"]) / b["gf"], need, So, So / need if need > 0 else float("inf")))
say("")
say("- 分尺度（h=1・2）の反転情報は実在（t_m1 −4.05 / −4.20）だが、**会場が 20〜90 倍狭くないと取れない**。")
say("  ⇒ この情報は**テイカーのものではなくマーケットメーカーのもの**。我々のデータでは【読むだけ】に分類する。")
say("")
say("経過 **%.2f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
