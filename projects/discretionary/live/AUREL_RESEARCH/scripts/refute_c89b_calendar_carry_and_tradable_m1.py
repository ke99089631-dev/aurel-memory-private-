# -*- coding: utf-8 -*-
"""
[REFUTE cycle89 / B] 標的 = c89 §1.7「有意域と門越え域が互いに素」／§1.5「スプレッド/σ₁ の順序法則」
                      ／c89c の m1/総門 全格子（XAU +3.58× / US100 +1.91× / US500 +0.82×）
=====================================================================================
攻撃の事前宣言（走る前に固定・実測を見て変えない）

T-4【保有比例門の時間単位が間違っている】
  c89c は「保有比例門 = マークアップ(0.0082 %/日) × **保有暦日** × 価格 ÷ w」と**書いて**いるが、
  コードは `hd = c["hold"] * 300.0 / 86400.0` ＝ **フィルタ後の足数 × 5 分**。
  しかし母数は `keep = (Δts==300) & (Δclose!=0)` で **足を間引いた後**の配列で、
  金は 1728576 → 1165690（**32.5% の足が消えている**）。さらに生の M5 格子自体に
  週末・夜間の穴がある。⇒ **足数×300 s は暦時間を下回る**。
  仮説 R-4: 真の暦保有日は c89c の印字より有意に長く、**保有比例門が主項である大 w のセル
  （金 w=40 は総門の 71% が保有比例門）で m1/総門 が大きく下がる**。
  反証条件（私の負け）: 暦保有日/足換算日 の比が全セルで < 1.15 なら T-4 は棄却。
  計測 = mean(TS[EXT] - TS[ENT]) / 86400（恒等・近似なし）。

T-5【m1 は約定可能な per-bet R ではない】
  c89 の m1 = mean(y_t · y_{t-1})。これは**自己相関**であって、継続に賭けたときの実現 R ではない。
  継続に賭ける戦略の per-bet R は **mean(y_t · sign(y_{t-1}))**。両者が一致するのは |y_{t-1}|=1
  （＝直前が barrier 到達）のときだけで、**TIME 切れ（|y|<1）が混じる大 w では一致しない**
  （金 w=40 の TIME 率 30.2%・w=48 は 40.8%）。c89 §1.7 は m1 を R 単位の門と割っているので、
  分子が約定可能量でなければ表全体が無効。
  仮説 R-5: m1_trade ≠ m1 で、差は TIME 率に比例し、**門越え域の判定が変わるセルがある**。
  反証条件（私の負け）: 全セルで |m1_trade/m1 − 1| < 0.10 かつ 門越え（>=1）の集合が不変なら T-5 は棄却。

T-6【コスト倍（憲章補遺 C の必須攻撃）】
  往復スプレッドとマークアップをそれぞれ 2 倍にして門越え域が残るかを印字。

T-7【順序法則 H89-C/H89-D は未取得の 1 数字に全体重を乗せている】
  US500 の往復スプレッドは【要取得】で US100 と同値（1.634 bp）を仮置き。
  c89b は「甘い側でない」と書いたが、それは**閉鎖の主張**に対して保守的なだけで、
  **「金が最も安い会場」「3 点が順序どおり」という H89-C/H89-D に対しては自己都合**である
  （US500 を高く置くほど順序は予想どおりになる）。
  仮説 R-7: 順序が反転する US500 スプレッドの閾値を出すと、指数 CFD で現実的な水準にある。
  反証条件（私の負け）: 反転閾値が 0.3 bp 未満（＝現実的にあり得ない水準）なら T-7 は棄却。

安全: 読取り・分析のみ。既存 npz のみ・新規 M5 scan ゼロ・MT5 非接続・発注なし・本番/プロップ不触。
      書込は AUREL_RESEARCH/data/ の 1 ファイルのみ。会長の口座の実スワップは未参照（年 3% は c88/c89 と同値のパラメータ）。
"""
import os, time, gc
import numpy as np
from datetime import datetime

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(_HERE, "c89_barrier_family_crosssection.py")
with open(_SRC, encoding="utf-8") as _f:
    _code = _f.read().split("# ================================================================ run")[0]
_NS = {"__name__": "c89_prefix", "__file__": _SRC}
exec(compile(_code, _SRC, "exec"), _NS)
load_sym, sigma1, chain, se_day = _NS["load_sym"], _NS["sigma1"], _NS["chain"], _NS["se_day"]
WDENSE, T_BEG, T_END = _NS["WDENSE"], _NS["T_BEG"], _NS["T_END"]

BASE = os.path.dirname(_HERE)
OUT = os.path.join(BASE, "data", "refute_c89b_result.md")
M_DAY = 0.0082 / 100.0                      # c89c 逐語（年 3% 相当）
SPREAD_BP = {"US100": 1.634, "US500": 1.634}  # c89c 逐語（US500 は仮置き）

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def cell_full(D, wsig, touch, t_end):
    """c89 の cellof を逐語で踏襲し、KD と暦保有時間を追加で返す"""
    TS, HI, LO, CL, SIG = D
    ENT, EXT, Y, KD = chain(TS, HI, LO, CL, wsig * SIG, touch)
    TSE = TS[ENT]
    s = TSE < t_end
    Y, KD, TSE = Y[s], KD[s], TSE[s]
    hold_bars = float(np.mean(EXT[s] - ENT[s]))
    hold_cal = float(np.mean(TS[EXT[s]] - TS[ENT[s]])) / 86400.0
    hold_cal_med = float(np.median(TS[EXT[s]] - TS[ENT[s]])) / 86400.0
    x = Y[1:] * Y[:-1]                       # c89 の m1
    xs = Y[1:] * np.sign(Y[:-1])             # 約定可能な継続ベットの R
    tt = TSE[1:]
    day = tt // 86400
    u, inv = np.unique(day, return_inverse=True)
    nu = len(u)
    se = se_day(x, inv, nu); ses = se_day(xs, inv, nu)
    return dict(w=wsig, n=len(x), m=float(x.mean()), se=se,
                t=float(x.mean() / se) if se > 0 else 0.0,
                mtr=float(xs.mean()), setr=ses,
                ttr=float(xs.mean() / ses) if ses > 0 else 0.0,
                time_rate=float((KD == 0).mean()),
                prev_time_rate=float((KD[:-1] == 0).mean()),
                hold_bars=hold_bars, hold_cal=hold_cal, hold_cal_med=hold_cal_med)


say("# [REFUTE cycle89 / B] 暦保有時間の単位バグ ＋ m1 が約定可能量でない ＋ コスト倍 ＋ 順序法則の閾値")
say("")
say("生成: %s ／ 事前宣言 = 本スクリプト docstring（実行前に確定）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

SYMS = [("XAU", "XAU_m5_ohlc", True), ("US500", "US500_m5_close", False), ("US100", "US100_m5_close", False)]
C, PX, SG, NRAW, NKEEP = {}, {}, {}, {}, {}
for nm, fn, oh in SYMS:
    ts, hi, lo, cl = load_sym(fn, ohlc=oh)
    NRAW[nm] = int(len(np.load(os.path.join(_NS["MAC"], "%s.npz" % fn))["ts"]))
    NKEEP[nm] = int(len(ts))
    m = (ts >= T_BEG) & (ts < T_END)
    TS, HI, LO, CL = ts[m], hi[m], lo[m], cl[m]
    del ts, hi, lo, cl, m; gc.collect()
    SIG = sigma1(CL)
    PX[nm] = float(np.median(CL)); SG[nm] = float(np.nanmedian(SIG))
    Dn = (TS, HI, LO, CL, SIG)
    C[nm] = {w: cell_full(Dn, w, False, T_END) for w in WDENSE}
    del Dn, TS, HI, LO, CL, SIG; gc.collect()

say("## 0. 恒等性（c89c の m1/n/t を再現しているか）")
say("")
say("| 銘柄 | w | c89 n | 本 n | c89 m1 | 本 m1 | c89 t | 本 t |")
say("|---|---|---|---|---|---|---|---|")
for nm, w, n0, m0, t0 in [("XAU", 40.0, 1007, 0.07409, 3.10), ("XAU", 24.1, 1976, 0.04955, 2.29),
                          ("US100", 24.1, 2086, 0.03791, 1.77), ("US500", 16.0, 3807, 0.02763, 1.69)]:
    c = C[nm][w]
    say("| %s | %.1f | %d | **%d** | %+.5f | **%+.5f** | %+.2f | **%+.2f** |" % (nm, w, n0, c["n"], m0, c["m"], t0, c["t"]))
say("")

# ================================================================ T-4
say("## T-4 保有比例門の時間単位 — 「保有暦日」と書いてあるが足数×5分で計算されている")
say("")
say("| 銘柄 | npz 全本 | 有効本（Δts=300 ∧ Δclose≠0） | **間引き率** |")
say("|---|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    say("| %s | %d | %d | **%.1f%% の足が消えている** | " % (nm, NRAW[nm], NKEEP[nm], 100 * (1 - NKEEP[nm] / NRAW[nm])))
say("")
say("| 銘柄 | w/σ₁ | c89c の保有日（足数×300/86400） | **実測 暦保有日（平均）** | 暦/足換算 **比** | 暦保有日（中位） |")
say("|---|---|---|---|---|---|")
RAT = []
for nm in ("XAU", "US500", "US100"):
    for w in WDENSE:
        c = C[nm][w]
        hb = c["hold_bars"] * 300.0 / 86400.0
        r = c["hold_cal"] / hb if hb > 0 else float("nan")
        RAT.append(r)
        say("| %s | %.1f | %.2f | **%.2f** | **%.2f×** | %.2f |" % (nm, w, hb, c["hold_cal"], r, c["hold_cal_med"]))
say("")
say("- 比の 中位 **%.2f×**・最小 **%.2f×**・最大 **%.2f×** ⇒ 反証条件（全セル < 1.15）は **%s**"
    % (float(np.median(RAT)), min(RAT), max(RAT), "満たされない ＝ T-4 生存" if min(RAT) >= 1.15 else "一部満たされる（下記で範囲を明示）"))
say("")

# ================================================================ T-5
say("## T-5 m1 は約定可能な per-bet R ではない（mean(y·y) vs mean(y·sign(y))）")
say("")
say("| 銘柄 | w/σ₁ | TIME 率 | **直前が TIME の率** | m1 = E[y·y₋₁] | **m1_trade = E[y·sign(y₋₁)]** | 比 | t(m1) | **t(m1_trade)** |")
say("|---|---|---|---|---|---|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    for w in WDENSE:
        c = C[nm][w]
        rr = c["mtr"] / c["m"] if abs(c["m"]) > 1e-12 else float("nan")
        say("| %s | %.1f | %.1f%% | %.1f%% | %+.5f | **%+.5f** | %.2f× | %+.2f | **%+.2f** |"
            % (nm, w, 100 * c["time_rate"], 100 * c["prev_time_rate"], c["m"], c["mtr"], rr, c["t"], c["ttr"]))
say("")
dev = [abs(C[nm][w]["mtr"] / C[nm][w]["m"] - 1) for nm in C for w in WDENSE if abs(C[nm][w]["m"]) > 1e-12]
say("- |m1_trade/m1 − 1| の 中位 **%.3f**・最大 **%.3f** ⇒ 反証条件（全セル < 0.10）は **%s**"
    % (float(np.median(dev)), max(dev), "満たされない ＝ T-5 生存" if max(dev) >= 0.10 else "満たされる ＝ T-5 棄却"))
say("")

# ================================================================ 門の再計算
def gate_table(nm, hold_mode, num_mode, sp_mult=1.0, mk_mult=1.0):
    sp_price = (0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * PX[nm]) * sp_mult
    rows = []
    for w in WDENSE:
        c = C[nm][w]
        wp = w * SG[nm]
        g_fix = sp_price / wp
        hd = c["hold_cal"] if hold_mode == "cal" else c["hold_bars"] * 300.0 / 86400.0
        g_car = M_DAY * mk_mult * hd * PX[nm] / wp
        num = c["mtr"] if num_mode == "trade" else c["m"]
        tot = g_fix + g_car
        rows.append((w, num, g_fix, hd, g_car, tot, num / tot if tot > 0 else 0.0))
    return rows


say("## T-4＋T-5 合成: 門越え域の再計算（全 12 点 × 3 銘柄）")
say("")
VARIANTS = [
    ("V0 c89c 逐語（足換算 hold ＋ m1）", "bar", "m1", 1.0, 1.0),
    ("V1 **暦 hold** ＋ m1（T-4 のみ）", "cal", "m1", 1.0, 1.0),
    ("V2 足換算 hold ＋ **m1_trade**（T-5 のみ）", "bar", "trade", 1.0, 1.0),
    ("V3 **暦 hold ＋ m1_trade**（T-4＋T-5）", "cal", "trade", 1.0, 1.0),
    ("V4 V3 ＋ **コスト 2 倍**（スプレッド×2・マークアップ×2）", "cal", "trade", 2.0, 2.0),
]
say("| 版 | XAU max(num/総門) | その w | US500 max | その w | US100 max | その w | 門越えセル数 XAU/US500/US100 |")
say("|---|---|---|---|---|---|---|---|")
BEST = {}
for lab, hm, numm, sm, mm in VARIANTS:
    o = []
    for nm in ("XAU", "US500", "US100"):
        rows = gate_table(nm, hm, numm, sm, mm)
        b = max(rows, key=lambda r: r[6])
        o.append((b[6], b[0], sum(1 for r in rows if r[6] >= 1.0)))
        BEST[(lab, nm)] = rows
    say("| %s | **%+.2f×** | %.1f | **%+.2f×** | %.1f | **%+.2f×** | %.1f | **%d / %d / %d** |"
        % (lab, o[0][0], o[0][1], o[1][0], o[1][1], o[2][0], o[2][1], o[0][2], o[1][2], o[2][2]))
say("")
say("### 内訳: V3（暦 hold ＋ m1_trade）の全格子")
say("")
for nm in ("XAU", "US500", "US100"):
    say("**%s**" % nm)
    say("")
    say("| w/σ₁ | m1_trade | 定額門 | 暦保有日 | 保有比例門 | 総門 | **m1_trade/総門** | c89c の値 |")
    say("|---|---|---|---|---|---|---|---|")
    r3 = BEST[("V3 **暦 hold ＋ m1_trade**（T-4＋T-5）", nm)]
    r0 = BEST[("V0 c89c 逐語（足換算 hold ＋ m1）", nm)]
    for a, b in zip(r3, r0):
        say("| %.1f | %+.5f | %.4f | %.2f | %.4f | **%.4f** | **%+.2f×** | %+.2f× |"
            % (a[0], a[1], a[2], a[3], a[4], a[5], a[6], b[6]))
    say("")

# ================================================================ §1.7 の再当てはめ
say("## §1.7「有意域と門越え域が互いに素」の再当てはめ")
say("")
say("| 銘柄 | c89 の max(m1/総門) とその w | **V3 の max とその w** | V4（コスト 2 倍）の max | 門越え域は空か（V3 / V4） |")
say("|---|---|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    b0 = max(BEST[("V0 c89c 逐語（足換算 hold ＋ m1）", nm)], key=lambda r: r[6])
    b3 = max(BEST[("V3 **暦 hold ＋ m1_trade**（T-4＋T-5）", nm)], key=lambda r: r[6])
    b4 = max(BEST[("V4 V3 ＋ **コスト 2 倍**（スプレッド×2・マークアップ×2）", nm)], key=lambda r: r[6])
    say("| %s | %+.2f× (w=%.1f) | **%+.2f× (w=%.1f)** | %+.2f× | **%s / %s** |"
        % (nm, b0[6], b0[0], b3[6], b3[0], b4[6],
           "空" if b3[6] < 1.0 else "非空", "空" if b4[6] < 1.0 else "非空"))
say("")

# ================================================================ T-7
say("## T-7 順序法則（§1.5 / H89-C / H89-D）は未取得の US500 スプレッドで反転する")
say("")
say("| 銘柄 | 中位価格 | σ₁ [bp] | 往復スプレッド [bp] | スプレッド/σ₁ | 出所 |")
say("|---|---|---|---|---|---|")
SPSG = {}
for nm in ("XAU", "US500", "US100"):
    sg_bp = 1e4 * SG[nm] / PX[nm]
    sp_bp = 1e4 * 0.16 / PX[nm] if nm == "XAU" else SPREAD_BP[nm]
    SPSG[nm] = (sp_bp, sg_bp, sp_bp / sg_bp)
    say("| %s | %.1f | %.2f | %.3f | **%.3f** | %s |"
        % (nm, PX[nm], sg_bp, sp_bp, sp_bp / sg_bp, "実測" if nm != "US500" else "**仮置き（US100 と同値）**"))
say("")
sg5 = SPSG["US500"][1]
thr_order_xau = SPSG["XAU"][2] * sg5
thr_order_us100 = SPSG["US100"][2] * sg5
say("- US500 の `スプレッド/σ₁` が **金（%.3f）より小さくなる閾値** = %.3f × %.2f bp = **%.3f bp**"
    % (SPSG["XAU"][2], SPSG["XAU"][2], sg5, thr_order_xau))
say("- US100（%.3f）より小さくなる閾値 = **%.3f bp**" % (SPSG["US100"][2], thr_order_us100))
say("- 仮置き値は **%.3f bp**。⇒ 実スプレッドが **%.3f bp 未満**なら「金が最も安い会場」は偽になり、"
    "H89-D の「3 点が順序どおり」は崩れる。" % (SPSG["US500"][0], thr_order_xau))
say("")
say("### 同じ閾値軸に 3 本の判定を並べる（US500 の往復スプレッド [bp] を走査）")
say("")
say("| US500 往復スプレッド [bp] | スプレッド/σ₁ | 会場順序 | V0 max(m1/総門) | **V3 max** | V4 max |")
say("|---|---|---|---|---|---|")
for s in (0.2, 0.4, 0.6, 0.8, 0.947, 1.0, 1.240, 1.634, 2.0):
    SPREAD_BP["US500"] = s
    r0 = max(gate_table("US500", "bar", "m1"), key=lambda r: r[6])[6]
    r3 = max(gate_table("US500", "cal", "trade"), key=lambda r: r[6])[6]
    r4 = max(gate_table("US500", "cal", "trade", 2.0, 2.0), key=lambda r: r[6])[6]
    ratio = s / sg5
    if ratio < SPSG["XAU"][2]:
        od = "**US500 が最安（順序 反転）**"
    elif ratio < SPSG["US100"][2]:
        od = "**US500 < US100（順序 崩れ）**"
    else:
        od = "c89 の順序どおり"
    say("| %.3f | %.3f | %s | %+.2f× | **%+.2f×** | %+.2f× |" % (s, ratio, od, r0, r3, r4))
SPREAD_BP["US500"] = 1.634
say("")
say("- c89 反証 3 の「収支分岐 1.240 bp」は **V0（足換算 hold ＋ m1）** での値。V3 では分岐が下に動く。")
say("- 「仮置きは甘い側でない」は **閉鎖の主張に対して**は正しいが、**順序法則 H89-C/H89-D に対しては"
    "自己都合**（US500 を高く置くほど予想どおりの順序になる）。同じ 1 つの未取得値が、"
    "一方の結論を保守的にし、他方の結論を自分に有利にしている。")
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
