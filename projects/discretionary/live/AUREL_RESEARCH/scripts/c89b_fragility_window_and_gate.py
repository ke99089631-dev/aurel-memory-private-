# -*- coding: utf-8 -*-
"""
[研究 cycle89b] c89 の R4（混在）に対する**最も重大な反証を数値化する**
=====================================================================================
c89 の判定 = R4（US500 FW p 0.680 / US100 FW p 0.030）。
棄却は US100 の **w/σ₁ = 6 の 1 セル（t +3.06・調整 p 0.030）だけ**で立っている。

★私が立てる最強の反証（走る前に固定）
  c89 §4 の「定義の橋」は **max_w|t| でしか**合格した（3.10 vs 3.07・比 0.99）。
  しかし橋を**セル単位**で見ると、金の w=6 は 終値横断 t −2.97 vs OHLC 接触 t −0.39 ＝ **|Δt| 2.58**。
  US100 の棄却の余裕は max|t| 3.06 − 床 2.92 = **0.14** しかない。
  ⇒ 「金で実測された定義差と同じ大きさの摂動」を US100 の w=6 に当てれば、棄却は**容易に消える**はず。
  そして US100 には OHLC が無いので**その確認ができない**（DATA_MAP §6b【needs cache】）。
  H89-R: US100 の FW 棄却は「バリア定義の選択」に対して頑健でない。
    反証条件（= H89-R が否定される条件）: 金のセル別 |Δt| の分布の中位を US100 の w=6 の t に
    当てても FW p が 0.05 以下に留まること。

併せて事前固定した 2 点（c89 で印字しなかったもの）
  (1) 候補 246 の処方: 一括窓の符号を仮説にする前に**窓で切る**。全 12 セルの 在/外 t を印字。
  (2) 候補 244 の処方: 門を **定額（スプレッド÷w）** と **保有時間比例（マークアップ×保有日数×価格÷w）**
      の 2 項に分けて R 単位で印字。スプレッドは実測値（金 0.16 USD・US100 1.634 bp・US500 は【要取得】→
      US100 と同値を仮置き = US500 に有利でない側）。マークアップは年 3%（refute_c88 A1 と同値）。
安全: 読取り・分析のみ。既存 npz のみ・新規 M5 scan ゼロ。
"""
import os, sys, time
import numpy as np
from datetime import datetime, timezone

# c89 の母数・幾何・帰無を**逐語で**再利用する（run 節の直前までを exec）。
# import では c89 の本体が再実行されてしまうため、ソースの prefix だけを取り込む。
_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "c89_barrier_family_crosssection.py")
with open(_SRC, encoding="utf-8") as _f:
    _code = _f.read().split("# ================================================================ run")[0]
_NS = {"__name__": "c89_prefix", "__file__": _SRC}
exec(compile(_code, _SRC, "exec"), _NS)
load_sym, sigma1, cellof = _NS["load_sym"], _NS["sigma1"], _NS["cellof"]
null_family, fw_report = _NS["null_family"], _NS["fw_report"]
WDENSE, T_BEG, T_END, MAC = _NS["WDENSE"], _NS["T_BEG"], _NS["T_END"], _NS["MAC"]

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "c89b_fragility_window_gate_result.md")

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


say("# [研究 cycle89b] R4（混在）の最重大反証の数値化 ＋ 窓分割 ＋ 2 項の門")
say("")
say("生成: %s ／ 事前固定 = 本スクリプト docstring" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

SYMS = [("XAU", "XAU_m5_ohlc", True), ("US500", "US500_m5_close", False), ("US100", "US100_m5_close", False)]
D = {}
PX = {}
SG = {}
for nm, fn, oh in SYMS:
    ts, hi, lo, cl = load_sym(fn, ohlc=oh)
    m = (ts >= T_BEG) & (ts < T_END)
    TS, HI, LO, CL = ts[m], hi[m], lo[m], cl[m]
    D[nm] = (TS, HI, LO, CL, sigma1(CL))
    PX[nm] = float(np.median(CL))
    SG[nm] = float(np.nanmedian(sigma1(CL)))

RES = {nm: {w: cellof(D[nm], w, False, T_END) for w in WDENSE} for nm in ("XAU", "US500", "US100")}
GT = {w: cellof(D["XAU"], w, True, T_END) for w in WDENSE}

# ------------------------------------------------------------------ (1) 窓分割
say("## 1. 候補 246 の処方: 全 12 セルを窓で切る（在 <2021 / 外 >=2021）")
say("")
say("| w/σ₁ | XAU 在 t | XAU 外 t | US500 在 t | US500 外 t | **US100 在 t** | **US100 外 t** | 符号一致（3 銘柄） |")
say("|---|---|---|---|---|---|---|---|")
for w in WDENSE:
    row = []
    agree = 0
    for nm in ("XAU", "US500", "US100"):
        a, b = RES[nm][w]["is"], RES[nm][w]["os"]
        row += ["%+.2f" % a["t"] if a else "—", "%+.2f" % b["t"] if b else "—"]
        if a and b and np.sign(a["m"]) == np.sign(b["m"]):
            agree += 1
    say("| %.1f | %s | %d / 3 |" % (w, " | ".join(row), agree))
say("")
w6 = RES["US100"][6.0]
say("- **US100 の棄却セル w=6 の中身**: 一括 t %+.2f（m1 %+.5f・n %d）／在 t %+.2f（n %d）／外 t %+.2f（n %d）"
    % (w6["t"], w6["m"], w6["n"], w6["is"]["t"], w6["is"]["n"], w6["os"]["t"], w6["os"]["n"]))
g6 = RES["XAU"][6.0]
say("- 比較: 金の w=6 は 一括 t %+.2f／在 %+.2f／外 %+.2f ＝ **US100 と符号が逆**"
    % (g6["t"], g6["is"]["t"], g6["os"]["t"]))
say("")

# ------------------------------------------------------------------ (2) 定義の脆さ
say("## 2. ★最重大反証の数値化: 定義の橋はセル単位では合格していない")
say("")
say("| w/σ₁ | 金 終値横断 t | 金 OHLC 接触 t | **\\|Δt\\|** | n 比 |")
say("|---|---|---|---|---|")
DT = []
for w in WDENSE:
    a, b = RES["XAU"][w], GT[w]
    dt = abs(a["t"] - b["t"]); DT.append(dt)
    say("| %.1f | %+.2f | %+.2f | **%.2f** | %.2f |" % (w, a["t"], b["t"], dt, a["n"] / max(b["n"], 1)))
DT = np.array(DT)
say("")
say("- セル別 |Δt| = 中位 **%.2f**・最大 **%.2f**（w=%.1f）・小 w 側 3 セル（6/8/10）の平均 **%.2f**"
    % (np.median(DT), DT.max(), WDENSE[int(np.argmax(DT))], DT[:3].mean()))
say("- **max_w|t| では 0.99 倍（合格）でも、セル単位では中位 %.2f・小 w で最大 %.2f の摂動が入る。**"
    % (np.median(DT), DT[:3].max()))
say("")

F100 = fw_report(RES["US100"], null_family(RES["US100"], WDENSE), WDENSE, "US100")
floor = F100["floor"]
obs6 = abs(RES["US100"][6.0]["t"])
margin = obs6 - floor
say("US100 の棄却の余裕 = max\\|t\\| %.2f − 床 %.2f = **%.2f**。これを上の摂動と比べる:" % (obs6, floor, margin))
say("")
say("| 当てる摂動（金で実測した定義差） | 大きさ | 摂動後の US100 w=6 の \\|t\\| | **摂動後 FW p** | 棄却は残るか |")
say("|---|---|---|---|---|")


def fwp_after(delta):
    """US100 の w=6 の t だけを delta だけ悪化させたときの FW p（他セルと帰無はそのまま）"""
    obs = {w: abs(RES["US100"][w]["t"]) for w in WDENSE}
    obs[6.0] = abs(abs(RES["US100"][6.0]["t"]) - delta)
    wm = max(WDENSE, key=lambda w: obs[w])
    M = np.max(np.abs(np.column_stack([F100["TN"][w] for w in WDENSE])), axis=1)
    return float((M >= obs[wm]).mean()), obs[wm], wm


for lab, dl in (("セル別 |Δt| の中位", float(np.median(DT))),
                ("小 w 3 セルの平均", float(DT[:3].mean())),
                ("金 w=6 の実測 |Δt|", float(DT[0])),
                ("（参考）余裕ちょうど", float(margin))):
    p, om, wm = fwp_after(dl)
    say("| %s | %.2f | %.2f | **%.3f** | %s |"
        % (lab, dl, abs(abs(RES["US100"][6.0]["t"]) - dl), p,
           "残る" if p <= 0.05 else "**消える**"))
say("")
say("- **H89-R の判定: %s**（反証条件 = 中位摂動でも FW p <= 0.05 に留まること）"
    % ("**H89-R は否定されない ＝ US100 の棄却は定義に対して頑健でない**"
       if fwp_after(float(np.median(DT)))[0] > 0.05 else "H89-R は否定された（棄却は頑健）"))
say("- そして **US100 には OHLC が無い**ので、この摂動を実際に当てることは**できない**（【needs cache】）。")
say("  金で定義差が最大になるのは小 w（接触バリアは 1 本の高安で先に発火する）＝ **US100 の棄却セルは最悪の位置にある**。")
say("")

# ------------------------------------------------------------------ (3) 2 項の門
say("## 3. 候補 244 の処方: 門を 2 項（定額 ＋ 保有時間比例）に分けて R 単位で")
say("")
SPREAD_BP = {"XAU": None, "US100": 1.634, "US500": 1.634}   # US500 は【要取得】→ US100 と同値を仮置き
M_DAY = 0.0082 / 100.0                                       # 年 3% マークアップ（refute_c88 A1 と同値）
say("定額門 = 往復スプレッド ÷ w ／ 保有比例門 = マークアップ(0.0082 %/日) × 保有暦日 × 価格 ÷ w。両方 R 単位。")
say("金のスプレッドは実測 0.16 USD（§4）、US100 は実測 1.634 bp、**US500 は【要取得】なので US100 と同値を仮置き**（甘い側でない）。")
say("")
say("| 銘柄 | 注目セル | w [σ₁] | w [価格単位] | w [bp] | m1 | 定額門 | 保有日 | 保有比例門 | **総門** | **m1/総門** |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
CELLS = [("XAU", 40.0), ("XAU", 24.1), ("US100", 6.0), ("US100", 12.0), ("US500", 12.0)]
for nm, w in CELLS:
    c = RES[nm][w]
    wprice = w * SG[nm]
    wbp = 1e4 * wprice / PX[nm]
    sp_price = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * PX[nm]
    g_fix = sp_price / wprice
    hold_d = c["hold"] * 300.0 / 86400.0
    g_car = M_DAY * hold_d * PX[nm] / wprice
    tot = g_fix + g_car
    say("| %s | w=%.1f | %.1f | %.2f | %.2f | %+.5f | %.4f | %.2f | %.4f | **%.4f** | **%.2f×** |"
        % (nm, w, w, wprice, wbp, c["m"], g_fix, hold_d, g_car, tot, c["m"] / tot if tot > 0 else 0))
say("")
say("- **US100 の棄却セル w=6 は、幅がスプレッドに対して薄すぎる**: w %.2f bp に対し往復スプレッド 1.634 bp"
    % (1e4 * 6.0 * SG["US100"] / PX["US100"]))
say("  ＝ 定額門だけで m1 の **%.0f 倍**。統計的に棄却されても**経済的にはゼロの方向に決着している**。"
    % (( (SPREAD_BP["US100"]*1e-4*PX["US100"]) / (6.0*SG["US100"]) ) / RES["US100"][6.0]["m"]))
say("- 金の w=40 は逆に幅が広く（%.2f bp）、総門の **%.1f 倍**。ただし保有 %.1f 日で保有比例門が定額門の %.1f 倍を占める。"
    % (1e4 * 40.0 * SG["XAU"] / PX["XAU"],
       RES["XAU"][40.0]["m"] / ((0.16 / (40.0 * SG["XAU"])) + M_DAY * (RES["XAU"][40.0]["hold"] * 300 / 86400) * PX["XAU"] / (40.0 * SG["XAU"])),
       RES["XAU"][40.0]["hold"] * 300 / 86400,
       (M_DAY * (RES["XAU"][40.0]["hold"] * 300 / 86400) * PX["XAU"] / (40.0 * SG["XAU"])) / (0.16 / (40.0 * SG["XAU"]))))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
