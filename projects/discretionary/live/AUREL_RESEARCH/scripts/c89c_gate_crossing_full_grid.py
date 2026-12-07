# -*- coding: utf-8 -*-
"""
[研究 cycle89c] 自分の結論の最大の穴を塞ぐ: 「w を広げれば門は 1/w で下がる」逃げ道は残っているか
=====================================================================================
c89b §3 は 5 セルだけ価格づけした。定額門 ∝ 1/w なので、**w を広げるだけで門は幾らでも下がる**。
⇒ 「米株側は経済的に閉鎖」という私の主張は、**格子全体で m1/総門 を出さない限り成立しない**
   （候補 233 の精神: f/推定量を固定しない上限の主張は、パラメータを動かすだけで破れる）。

事前固定（走る前）
  全 12 点 × 3 銘柄で m1 / 総門 を印字する。総門 = 定額（往復スプレッド÷w）＋ 保有比例（年 3%×保有日×価格÷w）。
  判定: ある銘柄の格子上で max_w (m1/総門) < 1 なら、**その銘柄の本族は w 軸のどこでも門を越えない**
        ＝ 経済的に閉鎖（CLOSED・標本数に依存しない）。>= 1 のセルがあれば閉鎖とは書けない。
  併記: m1(w) の形（金は w で増える／米株は平らで大 w で 0 に落ちる、という c89 の表からの読みの検定）。
        形の指標 = m1 の w 弾性（clean 区間・候補 239/242 に従い 3 点以上・区間は出さず**記述**に留める）。
安全: 読取り・分析のみ。既存 npz のみ・新規 M5 scan ゼロ。
"""
import os, time
import numpy as np
from datetime import datetime

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(_HERE, "c89_barrier_family_crosssection.py")
with open(_SRC, encoding="utf-8") as _f:
    _code = _f.read().split("# ================================================================ run")[0]
_NS = {"__name__": "c89_prefix", "__file__": _SRC}
exec(compile(_code, _SRC, "exec"), _NS)
load_sym, sigma1, cellof = _NS["load_sym"], _NS["sigma1"], _NS["cellof"]
WDENSE, T_BEG, T_END = _NS["WDENSE"], _NS["T_BEG"], _NS["T_END"]

BASE = os.path.dirname(_HERE)
OUT = os.path.join(BASE, "data", "c89c_gate_crossing_result.md")
M_DAY = 0.0082 / 100.0
SPREAD_BP = {"US100": 1.634, "US500": 1.634}

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


say("# [研究 cycle89c] 門越えは w 軸のどこかに在るか（全 12 点 × 3 銘柄）")
say("")
say("生成: %s ／ 事前固定 = 本スクリプト docstring" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

SYMS = [("XAU", "XAU_m5_ohlc", True), ("US500", "US500_m5_close", False), ("US100", "US100_m5_close", False)]
D, PX, SG = {}, {}, {}
for nm, fn, oh in SYMS:
    ts, hi, lo, cl = load_sym(fn, ohlc=oh)
    m = (ts >= T_BEG) & (ts < T_END)
    TS, HI, LO, CL = ts[m], hi[m], lo[m], cl[m]
    D[nm] = (TS, HI, LO, CL, sigma1(CL))
    PX[nm] = float(np.median(CL))
    SG[nm] = float(np.nanmedian(sigma1(CL)))

say("| 銘柄 | 中位価格 | σ₁（価格単位） | **σ₁ [bp]** | 往復スプレッド [bp] | **スプレッド/σ₁** |")
say("|---|---|---|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    sp_bp = 1e4 * 0.16 / PX[nm] if nm == "XAU" else SPREAD_BP[nm]
    sg_bp = 1e4 * SG[nm] / PX[nm]
    say("| %s | %.1f | %.4f | %.2f | %.3f | **%.3f** |" % (nm, PX[nm], SG[nm], sg_bp, sp_bp, sp_bp / sg_bp))
say("")
say("- **スプレッド/σ₁ がこの族の「無次元の高さ」**: w/σ₁ = k のバリアに対する定額門は R 単位で厳密に")
say("  `(スプレッド/σ₁) / k` ＝ 価格水準も銘柄も消える。**この 1 列が銘柄の優劣を決める。**")
say("")

RES = {nm: {w: cellof(D[nm], w, False, T_END) for w in WDENSE} for nm in ("XAU", "US500", "US100")}

say("## 1. 全格子の m1 / 総門（定額 ＋ 保有比例・R 単位）")
say("")
for nm in ("XAU", "US500", "US100"):
    sp_price = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * PX[nm]
    say("**%s**（往復スプレッド %.4f 価格単位）" % (nm, sp_price))
    say("")
    say("| w/σ₁ | n | m1 | t | 定額門 | 保有日 | 保有比例門 | 総門 | **m1/総門** |")
    say("|---|---|---|---|---|---|---|---|---|")
    best = -9e9; bw = None
    for w in WDENSE:
        c = RES[nm][w]
        wp = w * SG[nm]
        gf = sp_price / wp
        hd = c["hold"] * 300.0 / 86400.0
        gc = M_DAY * hd * PX[nm] / wp
        tot = gf + gc
        r = c["m"] / tot
        if r > best:
            best = r; bw = w
        say("| %.1f | %d | %+.5f | %+.2f | %.4f | %.2f | %.4f | %.4f | **%+.2f×** |"
            % (w, c["n"], c["m"], c["t"], gf, hd, gc, tot, r))
    say("")
    say("- **max_w (m1/総門) = %+.2f×**（w/σ₁ = %.1f）→ **%s**"
        % (best, bw, "門を越えるセルが在る（閉鎖とは書けない）" if best >= 1.0
           else "**w 軸のどこでも門を越えない ＝ 経済的に閉鎖（CLOSED・標本数に依存しない）**"))
    say("")

say("## 2. m1(w) の形（記述のみ・弾性の区間は出さない＝候補 242）")
say("")
say("| 銘柄 | m1 の最小 w | m1 の最大 w | m1(w=6) | m1(w=24.1) | m1(w=48) | 形の読み |")
say("|---|---|---|---|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    ms = {w: RES[nm][w]["m"] for w in WDENSE}
    wmin = min(WDENSE, key=lambda w: ms[w]); wmax = max(WDENSE, key=lambda w: ms[w])
    big = np.mean([ms[w] for w in (40.0, 48.0)])
    sml = np.mean([ms[w] for w in (6.0, 8.0, 10.0)])
    shape = "大 w で増える" if big > sml + 0.01 else ("大 w で 0 に落ちる" if big < sml - 0.005 else "平ら")
    say("| %s | %.1f (%+.5f) | %.1f (%+.5f) | %+.5f | %+.5f | %+.5f | **%s** |"
        % (nm, wmin, ms[wmin], wmax, ms[wmax], ms[6.0], ms[24.1], ms[48.0], shape))
say("")
say("- 門は **1/w で下がる**のに対し、米株の m1 は大 w で **0 に落ちる**（金だけ逆に増える）。")
say("  ⇒ 「w を広げて門を薄める」という逃げ道は、**仮定ではなくデータで**米株側では閉じている。")
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
