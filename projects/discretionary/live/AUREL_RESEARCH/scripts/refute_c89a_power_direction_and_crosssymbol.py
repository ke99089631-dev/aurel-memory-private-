# -*- coding: utf-8 -*-
"""
[REFUTE cycle89 / A] 標的 = c89 の★新事実 2「事前検出力が足りた（US500 0.980 / US100 0.995）」
                      ＋ §1.3 の判定 R4（US100 FW p 0.030 が片方だけ 0.05 を切る）
=====================================================================================
攻撃の事前宣言（走る前に固定・実測を見て変えない）

T-1【検出力の向きが違う】
  c89 §6 の shift(w) = m1_XAU(w) / se_sym(w)。印字された「最大 shift」は 2 銘柄とも **w=6.0** で
  **負**（US500 -2.76 / US100 -2.86）。しかし金の w=6 の m1 は **-0.01926 ＝ 反転（mean reversion）**で、
  本サイクルが問うている「barrier 連鎖の**継続**」とは符号が逆である。
  ⇒ 仮説 R-1: **0.98/0.995 は「金の小 w 反転を米株で検出できる確率」であり、
     「金の大 w 継続を米株で検出できる確率」ではない。**
  反証条件（私の負け）: 継続成分だけ（m1_XAU(w) > 0 のセルのみ）の対立仮説でも検出力 >= 0.50 なら
     c89 の「検出力は足りた」は向きを問わず成立し、T-1 は棄却。
  併せて: shift_XAU(w) ≡ t_XAU(w) を数値で確認（＝「XAU 行は上限の健全性チェック」は恒等式・情報ゼロ）。
  併せて: 勝者の呪い。対立仮説は金の**実現点推定**（しかも max が選ばれたもの）なので、
     1σ ハンデ（|m1| - se_XAU を 0 で床止め）と倍率 λ 走査で検出力曲線を出す。

T-2【銘柄横断の多重性が入っていない】
  c89 §5 の帰無は **w 12 点の族内多重性**だけを閉じている。しかし判定は
  「US500 と US100 の **2 銘柄**の FW p」を見て R1/R2/R4 を分ける ⇒ 検定は 2 系列ある。
  US100 の 0.030 は銘柄横断で未補正。
  ⇒ 仮説 R-2: **銘柄次元を帰無に入れると US100 の棄却は 0.05 を越え、R4（片方だけ棄却）は成立しない。**
  実装: 巡回シフトの**回転率 f を全銘柄・全セルで共通**にして帰無を作る（US100/US500 corr 0.93 の
     断面依存を保つ＝Bonferroni より緩い正しい補正）。
     (i) 整列帰無での銘柄別 FW p（c89 の独立 draw 版と apples-to-apples に並べる）
     (ii) 24 セル（2 銘柄 × 12 w）の joint FW p  … (ii)-(i) が純粋な銘柄横断の代金
     (iii) 36 セル（＋XAU 終値横断。同サイクル・同定義で走った 3 本目）
  反証条件（私の負け）: (ii) でも US100 を含む joint FW p <= 0.05 なら T-2 は棄却。

T-3【p=0.030 の Monte Carlo 脆さ】
  NSHIFT=600 ⇒ 0.030 は 18/600。粒度 1/600・二項 95% CI・種 8 本での再現幅を出す。
  反証条件（私の負け）: 8 種すべてで FW p <= 0.05 なら T-3 は棄却（脆くない）。

共通の作法: c89 のソースを run 節直前まで exec して母数・幾何・se・帰無を**逐語で**再利用する
            （c89b/c89c と同じ方式）。セルの再現（n/m1/t）を最初に印字して恒等性を示す。
安全: 読取り・分析のみ。既存 npz のみ・新規 M5 scan ゼロ・MT5 非接続・発注なし・本番/プロップ不触。
      書込は AUREL_RESEARCH/data/ の 1 ファイルのみ。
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
load_sym, sigma1, cellof, se_day = _NS["load_sym"], _NS["sigma1"], _NS["cellof"], _NS["se_day"]
null_family, fw_report, power_fw = _NS["null_family"], _NS["fw_report"], _NS["power_fw"]
WDENSE, T_BEG, T_END, T_OOS = _NS["WDENSE"], _NS["T_BEG"], _NS["T_END"], _NS["T_OOS"]
NSHIFT = _NS["NSHIFT"]

BASE = os.path.dirname(_HERE)
OUT = os.path.join(BASE, "data", "refute_c89a_result.md")

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def null_aligned(cells, nshift, seed):
    """回転率 f を全セル共通にした巡回シフト帰無（断面依存を保つ）"""
    rng = np.random.default_rng(seed)
    keys = list(cells.keys())
    out = {k: np.empty(nshift) for k in keys}
    fr = rng.random(nshift)
    for q in range(nshift):
        f = fr[q]
        for k in keys:
            c = cells[k]; Y = c["Y"]; n = len(Y)
            off = min(max(int(f * n), 3), n - 4)
            xs = Y[1:] * np.roll(Y, off)[:-1]
            se = se_day(xs, c["inv"], c["nu"])
            out[k][q] = xs.mean() / se if se > 0 else 0.0
    return out


def fwp_from(TN, keys, obs):
    M = np.column_stack([TN[k] for k in keys])
    MAXT = np.max(np.abs(M), axis=1)
    o = max(abs(obs[k]) for k in keys)
    return float((MAXT >= o).mean()), float(np.percentile(MAXT, 95)), o, MAXT


say("# [REFUTE cycle89 / A] 検出力の向き ＋ 銘柄横断の多重性 ＋ p=0.030 の MC 脆さ")
say("")
say("生成: %s ／ 事前宣言 = 本スクリプト docstring（実行前に確定）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

# ---------------------------------------------------------------- 母数（c89 逐語）
SYMS = [("XAU", "XAU_m5_ohlc", True), ("US500", "US500_m5_close", False), ("US100", "US100_m5_close", False)]
# メモリ節約（他プロセス稼働中）: 銘柄ごとに読み込み→セル化→大配列を即解放
import gc
RES = {}
for nm, fn, oh in SYMS:
    ts, hi, lo, cl = load_sym(fn, ohlc=oh)
    m = (ts >= T_BEG) & (ts < T_END)
    TS, HI, LO, CL = ts[m], hi[m], lo[m], cl[m]
    del ts, hi, lo, cl, m; gc.collect()
    Dn = (TS, HI, LO, CL, sigma1(CL))
    RES[nm] = {w: cellof(Dn, w, False, T_END) for w in WDENSE}
    del Dn, TS, HI, LO, CL; gc.collect()

say("## 0. 恒等性（c89 §3 のセルを再現しているか）")
say("")
say("| 銘柄 | w | c89 n | 本 n | c89 t | 本 t | 一致 |")
say("|---|---|---|---|---|---|---|")
CHK = [("XAU", 40.0, 1007, 3.10), ("XAU", 6.0, 22056, -2.97),
       ("US500", 12.0, 6356, 1.72), ("US100", 6.0, 22789, 3.06)]
ok_all = True
for nm, w, n0, t0 in CHK:
    c = RES[nm][w]
    ok = (c["n"] == n0) and abs(c["t"] - t0) < 0.006
    ok_all &= ok
    say("| %s | %.1f | %d | **%d** | %+.2f | **%+.2f** | %s |" % (nm, w, n0, c["n"], t0, c["t"], "はい" if ok else "**いいえ**"))
say("")
say("恒等性: **%s**" % ("4/4 一致 ＝ 以下の攻撃は c89 と同じ数字の上で行われている" if ok_all else "**不一致あり**"))
say("")

# ================================================================ T-1
say("## T-1 検出力の向き — 0.98 は「継続」の検出力ではない")
say("")
say("### T-1a shift(w) の全格子（c89 §6 は最大の 1 行しか印字していない）")
say("")
say("| w/σ₁ | m1_XAU | 符号の意味 | shift US500 | shift US100 | shift XAU(=t_XAU) | 観測 t US500 | 観測 t US100 |")
say("|---|---|---|---|---|---|---|---|")
SH = {}
for nm in ("US500", "US100", "XAU"):
    SH[nm] = {w: (RES["XAU"][w]["m"] / RES[nm][w]["se"] if RES[nm][w]["se"] > 0 else 0.0) for w in WDENSE}
for w in WDENSE:
    mg = RES["XAU"][w]["m"]
    say("| %.1f | %+.5f | %s | %+.2f | %+.2f | %+.2f | %+.2f | %+.2f |"
        % (w, mg, "**反転**" if mg < 0 else "継続", SH["US500"][w], SH["US100"][w], SH["XAU"][w],
           RES["US500"][w]["t"], RES["US100"][w]["t"]))
say("")
dev = max(abs(SH["XAU"][w] - RES["XAU"][w]["t"]) for w in WDENSE)
say("- **shift_XAU(w) ≡ t_XAU(w)** を数値で確認: 最大乖離 **%.2e** ⇒ c89 §6 の「XAU 行は検出力の上限の"
    "健全性チェック」は **恒等式の再印字**であって検定ではない（自分の実現 t に自分の帰無雑音を足して"
    "自分の床を越える確率＝ max|t| 3.10 > 床 2.98 が既に真なので 1 に近いのは自動）。" % dev)
say("")

# ---- 分解した検出力
def mask_shift(sh, keep):
    return {w: (sh[w] if keep(w) else 0.0) for w in WDENSE}

TNI = {nm: null_family(RES[nm], WDENSE) for nm in ("US500", "US100", "XAU")}
F = {nm: fw_report(RES[nm], TNI[nm], WDENSE, nm) for nm in ("US500", "US100", "XAU")}

say("### T-1b 対立仮説を分解した検出力（帰無 draw は c89 と同じ独立巡回シフト・床も c89 の床）")
say("")
say("| 対立仮説（金のどの成分を米株に仮定するか） | 使うセル | US500 検出力 | US100 検出力 |")
say("|---|---|---|---|")
SCEN = [
    ("c89 の対立仮説（全 12 点・符号そのまま）", lambda w: True),
    ("**継続成分のみ**（m1_XAU > 0 の 10 セル）", lambda w: RES["XAU"][w]["m"] > 0),
    ("**反転成分のみ**（m1_XAU < 0 ＝ w=6,8 の 2 セル）", lambda w: RES["XAU"][w]["m"] < 0),
    ("**w=6 の 1 セルだけ**（最大 shift のセル）", lambda w: w == 6.0),
    ("**大 w の継続域のみ**（w >= 20・門越え域）", lambda w: w >= 20.0),
    ("**金の棄却セルだけ**（w=40 ＝ max_w|t| の出所）", lambda w: w == 40.0),
]
POWS = {}
for lab, kp in SCEN:
    row = []
    for nm in ("US500", "US100"):
        p = power_fw(F[nm]["TN"], WDENSE, mask_shift(SH[nm], kp), F[nm]["floor"])
        row.append(p); POWS[(lab, nm)] = p
    say("| %s | %d | **%.3f** | **%.3f** |" % (lab, sum(1 for w in WDENSE if kp(w)), row[0], row[1]))
say("")
say("### T-1c 片側（継続方向だけ）の検出力 — 問いは「継続で優位を取るか」なので両側 max|t| は過大")
say("")
say("| 対立仮説 | 片側 床（帰無 max_w t の 95 分位） | US500 片側 検出力 | US100 片側 検出力 |")
say("|---|---|---|---|")
for lab, kp in [SCEN[0], SCEN[1], SCEN[4]]:
    row = []
    for nm in ("US500", "US100"):
        M0 = np.column_stack([F[nm]["TN"][w] for w in WDENSE])
        fl1 = float(np.percentile(np.max(M0, axis=1), 95))
        sh = mask_shift(SH[nm], kp)
        M1 = np.column_stack([F[nm]["TN"][w] + sh[w] for w in WDENSE])
        row.append((fl1, float((np.max(M1, axis=1) >= fl1).mean())))
    say("| %s | %.2f / %.2f | **%.3f** | **%.3f** |" % (lab, row[0][0], row[1][0], row[0][1], row[1][1]))
say("")

say("### T-1d 勝者の呪い: 対立仮説の大きさは金の**実現**点推定（max が選ばれたもの）")
say("")
say("| 対立仮説の倍率 λ（m1_XAU × λ） | US500 検出力（全点） | US100 検出力（全点） | US500（継続のみ） | US100（継続のみ） |")
say("|---|---|---|---|---|")
for lam in (1.0, 0.8, 0.6, 0.5, 0.4, 0.3, 0.2):
    r = []
    for kp in (SCEN[0][1], SCEN[1][1]):
        for nm in ("US500", "US100"):
            sh = {w: lam * v for w, v in mask_shift(SH[nm], kp).items()}
            r.append(power_fw(F[nm]["TN"], WDENSE, sh, F[nm]["floor"]))
    say("| %.1f | %.3f | %.3f | %.3f | %.3f |" % (lam, r[0], r[1], r[2], r[3]))
say("")
say("1σ ハンデ付き対立仮説（金の各 w で |m1| から se_XAU を引き 0 で床止め・標準的な保守的デバイアス）:")
say("")
say("| 対立仮説 | US500 検出力 | US100 検出力 |")
say("|---|---|---|")
for lab, kp in [("1σ ハンデ・全点", lambda w: True), ("1σ ハンデ・継続のみ", lambda w: RES["XAU"][w]["m"] > 0)]:
    r = []
    for nm in ("US500", "US100"):
        sh = {}
        for w in WDENSE:
            mg = RES["XAU"][w]["m"]; sg = RES["XAU"][w]["se"]
            adj = np.sign(mg) * max(abs(mg) - sg, 0.0)
            sh[w] = (adj / RES[nm][w]["se"]) if (kp(w) and RES[nm][w]["se"] > 0) else 0.0
        r.append(power_fw(F[nm]["TN"], WDENSE, sh, F[nm]["floor"]))
    say("| %s | **%.3f** | **%.3f** |" % (lab, r[0], r[1]))
say("")
say("### T-1e 判定への影響")
say("")
pc5 = POWS[(SCEN[1][0], "US500")]; pc1 = POWS[(SCEN[1][0], "US100")]
say("c89 の規則 R2/R3 の分岐は **検出力 >= 0.50**。継続成分のみの対立仮説では min 検出力 = **%.3f** ⇒ %s"
    % (min(pc5, pc1), "**R3（UNDECIDED）側に落ちる**" if min(pc5, pc1) < 0.50 else "R2 側に留まる（T-1 は棄却）"))
say("")
say("そして **符号**: 検出力を作っている w=6 の対立仮説は「負（反転）」だが、")
say("実測は US500 **%+.2f** / US100 **%+.2f** ＝ **どちらも正**。"
    % (RES["US500"][6.0]["t"], RES["US100"][6.0]["t"]))
say("検出力 0.98 が保証しているのは「**もし米株が金と同じ w=6 の反転を持っていたら見える**」ことだけで、")
say("c89 §9 が CLOSED と書いた対象（**大 w の継続でテイカーが優位を取る**）の検出力ではない。")
say("")

# ================================================================ T-2
say("## T-2 銘柄横断の多重性 — R4 は 1 銘柄分の未補正 p で立っている")
say("")
CELLS = {}
for nm in ("US500", "US100", "XAU"):
    for w in WDENSE:
        CELLS[(nm, w)] = RES[nm][w]
TA = null_aligned(CELLS, NSHIFT, 89001)
OBS = {k: CELLS[k]["t"] for k in CELLS}

say("### T-2a 整列帰無（回転率 f 共通）での銘柄別 FW p — c89 の独立 draw 版と並べる")
say("")
say("| 系列 | 観測 max\\|t\\| | c89（独立 draw）床 / FW p | 整列帰無 床 / FW p |")
say("|---|---|---|---|")
for nm in ("US500", "US100", "XAU"):
    ks = [(nm, w) for w in WDENSE]
    p, fl, o, _ = fwp_from(TA, ks, OBS)
    say("| %s | %.2f | %.2f / %.3f | **%.2f / %.3f** |" % (nm, o, F[nm]["floor"], F[nm]["fwp"], fl, p))
say("")
say("- c89 の `null_family` は **w ごとに独立な巡回オフセット**を引くので、入れ子格子の正の相関を"
    "帰無側で壊している。整列帰無はその相関を保つ。どちら向きに効くかを上の表で明示した。")
say("")
say("### T-2b 判定が使う 2 銘柄（24 セル）を 1 つの族として閉じる")
say("")
K2 = [("US500", w) for w in WDENSE] + [("US100", w) for w in WDENSE]
K3 = K2 + [("XAU", w) for w in WDENSE]
p2, fl2, o2, _ = fwp_from(TA, K2, OBS)
p3, fl3, o3, _ = fwp_from(TA, K3, OBS)
p1a, fl1a, o1a, _ = fwp_from(TA, [("US100", w) for w in WDENSE], OBS)
say("| 族の定義 | セル数 | 観測 max\\|t\\| | 床（95 分位） | **FW p** | 0.05 を切るか |")
say("|---|---|---|---|---|---|")
say("| US100 のみ（c89 の族・整列帰無） | 12 | %.2f | %.2f | **%.3f** | %s |" % (o1a, fl1a, p1a, "はい" if p1a <= 0.05 else "**いいえ**"))
say("| **判定が使う 2 銘柄**（US500 ∪ US100） | 24 | %.2f | %.2f | **%.3f** | %s |" % (o2, fl2, p2, "はい" if p2 <= 0.05 else "**いいえ**"))
say("| 同サイクルで走った 3 系列（＋XAU 終値横断） | 36 | %.2f | %.2f | **%.3f** | %s |" % (o3, fl3, p3, "はい" if p3 <= 0.05 else "**いいえ**"))
say("")
sid2 = 1.0 - (1.0 - F["US100"]["fwp"]) ** 2
sid3 = 1.0 - (1.0 - F["US100"]["fwp"]) ** 3
say("参考（断面依存を無視した上限）: Šidák 2 系列 = **%.4f** ／ 3 系列 = **%.4f**（Bonferroni 2 系列 = %.3f）"
    % (sid2, sid3, min(1.0, 2 * F["US100"]["fwp"])))
say("")
say("### T-2c R4 の再当てはめ")
say("")
say("| 版 | US500 p | US100 p | 片方だけ <= 0.05（R4） |")
say("|---|---|---|---|")
say("| c89（銘柄横断 未補正） | %.3f | **%.3f** | **はい → R4** |" % (F["US500"]["fwp"], F["US100"]["fwp"]))
p5a, _, _, _ = fwp_from(TA, [("US500", w) for w in WDENSE], OBS)
say("| 整列帰無・銘柄横断 未補正 | %.3f | %.3f | %s |" % (p5a, p1a, "はい" if (p5a <= 0.05) != (p1a <= 0.05) else "**いいえ**"))
say("| **24 セルを 1 族（銘柄横断 補正）** | — | **%.3f** | **%s** |" % (p2, "はい" if p2 <= 0.05 else "**いいえ ⇒ R4 不成立**"))
say("| Šidák 2 系列 | — | **%.4f** | %s |" % (sid2, "はい" if sid2 <= 0.05 else "**いいえ ⇒ R4 不成立**"))
say("")

# ================================================================ T-3
say("## T-3 FW p = 0.030 の Monte Carlo 脆さ（NSHIFT=600）")
say("")
k_hit = int(round(F["US100"]["fwp"] * NSHIFT))
say("- 0.030 は **%d / %d**。粒度 1/600 = 0.00167。" % (k_hit, NSHIFT))
try:
    from scipy.stats import beta as _beta
    lo = float(_beta.ppf(0.025, k_hit, NSHIFT - k_hit + 1)); hi = float(_beta.ppf(0.975, k_hit + 1, NSHIFT - k_hit))
    say("- 二項 95% CI（Clopper-Pearson）= **[%.4f, %.4f]** ⇒ 上端は 0.05 %s。" % (lo, hi, "を越えない" if hi < 0.05 else "**を越える**"))
except Exception as e:
    say("- CI 計算 skip（%s）" % e)
say("")
say("| 種 | US100 独立 draw FW p | US100 整列 draw FW p | 24 セル joint FW p |")
say("|---|---|---|---|")
seeds = [8901, 11, 202, 3003, 40404, 55, 606060, 777]
arr_i, arr_a, arr_j = [], [], []
for sd in seeds:
    _NS["RNG"] = np.random.default_rng(sd)
    tn = null_family(RES["US100"], WDENSE)
    r = fw_report(RES["US100"], tn, WDENSE, "US100")
    ta = null_aligned(CELLS, NSHIFT, sd)
    pa, _, _, _ = fwp_from(ta, [("US100", w) for w in WDENSE], OBS)
    pj, _, _, _ = fwp_from(ta, K2, OBS)
    arr_i.append(r["fwp"]); arr_a.append(pa); arr_j.append(pj)
    say("| %d | %.3f | %.3f | %.3f |" % (sd, r["fwp"], pa, pj))
say("")
say("- 独立 draw: 中位 **%.3f**・範囲 [%.3f, %.3f]・0.05 超の種 **%d/8**"
    % (float(np.median(arr_i)), min(arr_i), max(arr_i), sum(1 for v in arr_i if v > 0.05)))
say("- 整列 draw: 中位 **%.3f**・範囲 [%.3f, %.3f]・0.05 超の種 **%d/8**"
    % (float(np.median(arr_a)), min(arr_a), max(arr_a), sum(1 for v in arr_a if v > 0.05)))
say("- 24 セル joint: 中位 **%.3f**・範囲 [%.3f, %.3f]・0.05 超の種 **%d/8**"
    % (float(np.median(arr_j)), min(arr_j), max(arr_j), sum(1 for v in arr_j if v > 0.05)))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
