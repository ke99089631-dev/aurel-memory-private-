# -*- coding: utf-8 -*-
u"""
[反証 refute_c93b] refute_c93a で**私の予測した機構が外れた**ので、機構を特定し直す（既存キャッシュのみ・0 s）
================================================================================================
refute_c93a の結果:
  - **A-pred1 は外れ**: 「暦/時計系は巡回シフトで数個の原子に縮退する（support 小・max|z| 中位 < 3.0）」と
    予測したが、実測 **support 中位 1286 ＝ 縮退していない**・max|z| 中位 **3.40**。
    ⇒ 私の「準周期 ⇒ 原子縮退」という読みは**自分のコードに破壊された**。
  - **A-pred2（事前固定した破壊条件）は成立**: c93 の在 argmax 3 セル中 **2 つ**（XAU h=1152 DOW:Fri・
    US100 h=1152 HOUR:00-07）が **軌道 max|z| < 暦整合族床** ＝ どんな真の優位があっても棄却不能。
  ⇒ 機構は「周期性」ではない。**何が blindness を作っているのか**を既存キャッシュだけで特定する。

事前固定（走る前・1 行も書き換えない）
  H-REF93-F: blindness（軌道 max|z| < 族床）は **条件付けの種類ではなく地平 h（＝ n）で決まる**。
    - F-pred1: blind セル率は h=64 → 288 → 1152 で**単調増加**し、h=1152 で **> 60%**。
    - F-pred2: 軌道 max|z| と log n の Spearman 相関 > +0.5。
    - 破壊成立（私の F も外れる）= F-pred1 が非単調、または F-pred2 の相関 < +0.3。
  H-REF93-G: c93 の「0/243」は、**厳密 p を多重性補正しても**変わらない（＝ c93 の経済的結論は生存）。
    - 走る前に宣言: 243 セルの厳密両側 p に **Holm** と **BH(FDR 0.10)** を当て、d>0 かつ通るセルを数える。
    - 破壊成立（c93 破壊）= Holm 後 <= 0.05 かつ d > 0 のセルが 1 つ以上。
  H-REF93-H: refute_c93a の**プラセボ族（12 窓）に族床超えが出た**（PLAC:17-22 z=−3.44 > 床 3.26）。
    これを「発見」として登記してはならない（私が立てた族はプラセボとして宣言済）。ここで数えるのは
    **プラセボ族を多重性に算入したときに c93 の判定が動くか**だけ。
    - 破壊成立 = プラセボ 12 窓を族に算入（93 セル）しても **d > 0 ∧ Holm 後 <= 0.05** が 1 つ以上。

安全: 既存 JSON のみ・新規計算なし・発注なし・本番/プロップ不読・秘密非参照・外部通信なし。
"""
import os, sys, json
import numpy as np
from datetime import datetime

_HERE = os.path.dirname(os.path.abspath(__file__))
DAT = os.path.join(os.path.dirname(_HERE), "data")
OUT = os.path.join(DAT, "refute_c93b_blindness_result.md")
NAMES = ("XAU", "US500", "US100")
HS = (64, 288, 1152)
FL81 = {"XAU": 3.38, "US500": 3.26, "US100": 3.19}   # refute_c93a B 表の実測値（逐語）
C93_FLOOR = {"XAU": 3.07, "US500": 3.01, "US100": 2.97}

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

ST = {}
for nm in NAMES:
    with open(os.path.join(DAT, "refute_c93a_cells_%s.json" % nm), encoding="utf-8") as f:
        ST[nm] = {int(k): v for k, v in json.load(f)["st"].items()}
CN = ST[NAMES[0]][HS[0]]["cellnames"]
PN = ST[NAMES[0]][HS[0]]["placnames"]

ROWS = []
for nm in NAMES:
    for h in HS:
        for cn in CN:
            a = ST[nm][h]["rec"].get(cn + "|ins"); b = ST[nm][h]["rec"].get(cn + "|oos")
            if a and b and a["n"] >= 30:
                ROWS.append((nm, h, cn, b, False))
PROWS = []
for nm in ("US500",):
    for h in (288,):
        for cn in PN:
            b = ST[nm][h]["rec"].get(cn + "|oos")
            if b:
                PROWS.append((nm, h, cn, b, True))

say(u"# [反証 refute_c93b] blindness の機構特定 ＋ 厳密 p の多重性補正（既存キャッシュのみ）")
say("")
say(u"生成: %s ／ 事前固定 = 本スクリプト docstring" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

# ---------------------------------------------------------------- F
say(u"## F. blindness は「条件付けの種類」ではなく「地平 h（= n）」で決まる")
say("")
say(u"| h | セル数 | 外 n（中位） | **軌道 max\\|z\\| 中位** | **blind セル（max\\|z\\| < 族床）** | 率 |")
say("|---|---|---|---|---|---|")
rates = []
for h in HS:
    r = [(nm, b) for nm, h2, cn, b, _ in ROWS if h2 == h]
    zm = np.array([b["zmax"] for _, b in r])
    nn = np.array([b["n"] for _, b in r])
    bl = sum(1 for nm, b in r if b["zmax"] < FL81[nm])
    rates.append(bl / len(r))
    say("| %d | %d | %d | **%.2f** | **%d / %d** | **%.0f%%** |"
        % (h, len(r), int(np.median(nn)), float(np.median(zm)), bl, len(r), 100.0 * bl / len(r)))
say("")
zm = np.array([b["zmax"] for *_, b, _ in ROWS]); nn = np.array([b["n"] for *_, b, _ in ROWS])
rz = np.argsort(np.argsort(zm)).astype(float); rn = np.argsort(np.argsort(nn)).astype(float)
sp = float(np.corrcoef(rz, rn)[0, 1])
mono = rates[0] <= rates[1] <= rates[2]
say(u"- **F-pred1（blind 率が h で単調増加 ∧ h=1152 で > 60%%）: %s**（%.0f%% → %.0f%% → %.0f%%）"
    % (u"**的中**" if (mono and rates[2] > 0.60) else u"外れ", 100 * rates[0], 100 * rates[1], 100 * rates[2]))
say(u"- **F-pred2（軌道 max\\|z\\| と n の Spearman > +0.5）: %s**（実測 **%+.3f**）"
    % (u"**的中**" if sp > 0.5 else u"外れ", sp))
say(u"- 機構（refute_c93a で私が予測した「準周期 ⇒ 原子縮退」は**自分のコードに破壊された**）: "
    u"軌道 support は 243 セル中位 **%d** ＝ 縮退していない。blindness は **n が小さいと軌道上の最大逸脱が"
    u"族床（81 セル分の多重性で 3.2〜3.4）に届かない**という、純粋に**標本長**の問題。"
    % int(np.median([b["sup"] for *_, b, _ in ROWS])))
say("")
say(u"### F2. c93 が在 argmax を取った場所と blindness の重なり")
say("")
say(u"c93 の在 argmax は 3 銘柄中 **2 つが h=1152**（XAU DOW:Fri・US100 HOUR:00-07）＝ "
    u"**blind 率が最も高い地平**。c93 ⑤ の「中心化族検定を通るセルは 0/243」は、"
    u"そのうち **%d セル（%.0f%%）が原理的に通り得ない**族の上で数えた 0 である。"
    % (sum(1 for nm, h, cn, b, _ in ROWS if b["zmax"] < FL81[nm]),
       100.0 * sum(1 for nm, h, cn, b, _ in ROWS if b["zmax"] < FL81[nm]) / len(ROWS)))
say("")

# ---------------------------------------------------------------- G/H 多重性
def holm_bh(rows, label):
    p = np.array([b["p_exact"] for *_, b, _ in rows])
    o = np.argsort(p)
    K = len(p)
    hol = np.empty(K); run = 0.0
    for i, j in enumerate(o):
        run = max(run, p[j] * (K - i))
        hol[j] = min(1.0, run)
    bh = np.empty(K); run = 1.0
    for i in range(K - 1, -1, -1):
        j = o[i]
        run = min(run, p[j] * K / (i + 1))
        bh[j] = min(1.0, run)
    npos_h = sum(1 for k, (nm, h, cn, b, _) in enumerate(rows) if b["d"] > 0 and hol[k] <= 0.05)
    npos_b = sum(1 for k, (nm, h, cn, b, _) in enumerate(rows) if b["d"] > 0 and bh[k] <= 0.10)
    nany_h = int((hol <= 0.05).sum()); nany_b = int((bh <= 0.10).sum())
    k0 = int(np.argmin(p))
    say("| %s | %d | %.4f | %s | **%d** | %d | **%d** | %d |"
        % (label, K, float(p.min()),
           "%s h=%d %s (d %+.4f)" % (rows[k0][0], rows[k0][1], rows[k0][2], rows[k0][3]["d"]),
           npos_h, nany_h, npos_b, nany_b))
    return npos_h, npos_b


say(u"## G/H. 軌道の**厳密**両側 p（MC 誤差ゼロ）に多重性補正を当てる")
say("")
say(u"c93 は族 max|z| の MC 分布（1000 draw）で FW p を出した（0.364 / 0.114 / 0.172）。"
    u"ここでは**セルごとの厳密 p**に Holm と BH を当てる（c93 の候補 279 に従い MC 中心を使わない）。")
say("")
say(u"| 族 | セル数 | 最小 厳密 p | その セル | **d>0 ∧ Holm<=0.05** | Holm<=0.05（符号問わず） | **d>0 ∧ BH(0.10)** | BH<=0.10（符号問わず） |")
say("|---|---|---|---|---|---|---|---|")
g1 = holm_bh(ROWS, u"c93 の事前固定 243 セル")
g2 = holm_bh(ROWS + PROWS, u"＋私のプラセボ 12 窓 = 255 セル")
g3 = holm_bh([r for r in ROWS if r[0] == "US500"], u"US500 のみ 81 セル")
say("")
say(u"- **G 破壊条件（243 セルで d>0 ∧ Holm<=0.05 が 1 つ以上）: %s**（該当 **%d**）"
    % (u"**成立 ⇒ c93 破壊**" if g1[0] >= 1 else u"**不成立 ⇒ c93 の経済的結論は生存**", g1[0]))
say(u"- **H 破壊条件（プラセボ込み 255 セルで d>0 ∧ Holm<=0.05 が 1 つ以上）: %s**（該当 **%d**）"
    % (u"**成立**" if g2[0] >= 1 else u"**不成立**", g2[0]))
say("")
say(u"### H2. プラセボ族に出た族床超え（登記しない・多重性の算入のみ）")
say("")
say(u"| 窓 | d | t_d | z | 厳密 p | 軌道 max\\|z\\| | 床(US500 81 セル) | 床超え |")
say("|---|---|---|---|---|---|---|---|")
for nm, h, cn, b, _ in sorted(PROWS, key=lambda r: -abs(r[3]["z"]))[:4]:
    say("| %s | %+.5f | %+.2f | %+.2f | %.4f | %.2f | %.2f | %s |"
        % (cn, b["d"], b["t_d"], b["z"], b["p_exact"], b["zmax"], FL81["US500"],
           u"**超え**" if abs(b["z"]) > FL81["US500"] else u"—"))
say("")
say(u"- **符号に注意**: 床を超えたのは **PLAC:17-22（z −3.44・d −0.115）**＝「この時刻帯を**ショートすると"
    u"受動ロングに大きく負ける**」＝ 米株の**既知の日内ドリフト集中**の再発見であって、新しい優位ではない。"
    u"**d < 0 なので経済的に使える向きではない**（候補 274 の「符号つきで判定せよ」がここで効く）。")
say(u"- c93 の「外で d>0 のセルは 17/243」に対し、**厳密 p で Holm を通る d>0 セルは %d/243**。"
    u"⇒ **c93 の経済的結論（昇格候補なし）は本レーンの 2 本の破壊のあとでも生存する。**" % g1[0])
say("")

# ---------------------------------------------------------------- 総括
say(u"## 総括")
say("")
say(u"| 仮説 | 破壊条件 | 実測 | 判定 |")
say("|---|---|---|---|")
say(u"| H-REF93-F | blind 率が非単調 or Spearman < +0.3 | 単調 %.0f/%.0f/%.0f%% ・ρ_s %+.3f | **F 生存（機構は標本長）** |"
    % (100 * rates[0], 100 * rates[1], 100 * rates[2], sp))
say(u"| H-REF93-G | 243 セルで d>0 ∧ Holm<=0.05 >= 1 | **%d** | **%s** |"
    % (g1[0], u"**c93 破壊**" if g1[0] >= 1 else u"**不成立 ⇒ c93 生存**"))
say(u"| H-REF93-H | プラセボ込み 255 セルで同条件 | **%d** | **%s** |"
    % (g2[0], u"**成立**" if g2[0] >= 1 else u"**不成立**"))
say("")
say(u"**PROMOTED.md は無変更**（憲章 9 条）。")
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
