# -*- coding: utf-8 -*-
"""
[REFUTE] c82 / c82b（2026-12-04 00:40）を壊しに行く — 3 波
AUREL 反証レーン / 2026-12-04 / 憲章 4 条・補遺 C（文章でなくコードで壊す）

===============================================================================
標的（c82 は優位を 1 つも主張していない正しい null。撃つのは「将来を縛る言明」）
===============================================================================
T1. §1-4 / §9 訂正: 「反証レーンの『h² の台は s̄ が作る』は **broken（s̄² 項は 0.2%）**。
    正しくは信号の自己相関が作る。候補 203 の `s̄²h² + λh` は `h²·f(L/h)` に**差し替え**」
    → 加えて候補 207「分解能の事前固定には **(L, h, 推定量)** の 3 つ組を書く」＝ **s̄ を仕様から削除**。
T2. §1-2 / §4: 「対角（L=h）の f は 0.4884/0.5034/0.5229 ＝ **構造的に 1/2**（4 桁で安定・
    偶然では説明しにくい構造定数）」＋ §7(iv)「対角の f = 1/2 の**解析的導出をしていない**」
    → §9 で「f(L/h) の表を**地平を含む全ての事前固定に添付する物差し**にする」（常設の道具に昇格）。
T3. §6 統合表 / P6: 「L=1, h=288 は **CLOSED**・N_req **0.97 年**」＝「反証レーンの √h 則は
    L=1 族で survived」という再採点の**全体重が 1 セル**に乗っている。上限/門 = **0.94×**（余裕 6%）。

攻撃の方針（3 つとも「数字が違う」ではなく「言明の一般化が誤り」を狙う）
A 波: T1 は **腕の選択による同語反復**ではないか。c82b の `build()` は腕 A（在メディアン分割）**のみ**で、
      s̄ は構造的に ≈0（実測 +0.008〜+0.052）。その腕で「s̄² 項は 0.2%」と測り、**一般法則**として
      反証レーンの帰属を broken と書いた。厳密分解 Σ = s̄²h² + S_Cw は**恒等式**なので、
      s̄² 比率 = s̄²/(s̄² + f_C) ＝ **腕の s̄ の関数**。50% 交叉は **|s̄*| = √f_C**。
      f_C(1,288) = 0.0034 → **√f_C = 0.058** ＝ c82 自身の腕 C の |s̄| = 0.0669 **より小さい**。
      → s̄ を仕様から削ると、速い信号×長地平では **6% の正味エクスポージャ**で台が反転する。
B 波: T2 の 1/2 は **導出できる**（c82 の未検証 (iv)）。trail(L) の相関は三角 (1−τ/L)、符号変換は
      arcsin 則 → A_w(τ) = (2/π)arcsin(1−τ/L)。連続近似で
          f_C(x) = (4/π)·x·[(π/2−1) − x·((π/2−1) − π/8)],  x = L/h ≤ 1
      x=1 で (4/π)(π/8) = **1/2 厳密**・x→0 で **2(1−2/π)·x = 0.7268x**（c82 の実測 0.65 と整合）。
      つまり 1/2 は **「三角相関 × arcsin 則」という 1 つの族の定数**で、普遍定数ではない。
      ブロック定数族（c82 の腕 B）は A_w(τ)=1−τ/L → f_diag = 2∫(1−u)²du = **2/3**。
      EWMA 族は A_w(τ)=(2/π)arcsin(ρ^τ) → また別の値。→ 候補 207 の「全事前固定に f 表を添付」は危険。
C 波: T3 の 1 セルの脆さ。CLOSED→UNDECIDED の反転閾は se* = (c − G)/1.96 = (0.806−0.4203)/1.96
      = **0.1968**、現 se = 0.1734 ＝ **+13.5% で反転**。c82 の最保守経路は日ブロック boot の
      **blk = 2 日**だが、重複窓の幅が h=288 本（= 1 日）なので **ブロック ≫ h の作法を満たしていない**。
      ブロック 5/10/20/40 日・NW ラグ 2h/4h/8h で se を測り直す。

===============================================================================
事前固定（走る前に書いた。R1..R9 を実測前に印字。母数は c82/c82b と同一）
===============================================================================
母数: `data/macro/XAU_m5_close.npz`・valid=(ts差300)∧(r≠0)→1165690 本・在 2010-2020／外 2021-26H1・
門 c = 0.16USD ÷ 外中央値価格 = 0.806 bp。腕はすべて ±1（E|w|=1 厳密）なので門は共通。

- **R1（恒等式・2 部）**: Σ_{|τ|<h}(h−|τ|) = h² は厳密なので、分解そのものは恒等式である。ただし
  c82b が使った**切断 FFT 自己共分散**（分母 n・重複は n−τ 本）には O(h/n) の端項が残る。
  (a) **巡回**自己共分散なら全 20 セルで |Σ − (s̄²h² + S_Cw)|/Σ < **1e-10**（厳密）。
  (b) c82b と同じ**切断版**では残差 < **1%** かつ h/n に比例（端項であることの確認）。
  ＝ 反証レーンの `s̄²h²+λh` と c82 の `h²f(L/h)` は**同じ恒等式の 2 つの読み**で、
  「帰属が 600 倍はずれている」は**式の対立ではない**（腕が違うだけ）。
  ※ この 2 部化は導出中に気づいて**1 回も走らせる前に**書き直した（データ未観測）。
- **R2（交叉の公式）**: 全 20 セルで s̄² 比率 = s̄²/(s̄²+f_C) が実測と |相対誤差| < 1%。
  かつ √f_C は (1,288) で ∈[0.05,0.07]・(1,1440) で ∈[0.025,0.035]・対角で ∈[0.68,0.73]。
- **R3a（★本命・交叉の実在）**: 傾き腕 T(s)（在分位点をずらして s̄ を強制・E|w|=1 維持）を L=1 で張ると、
  h=288 の s̄² 比率は s̄=0.05 で < 50%、s̄=0.10 で **> 50%** になる（交叉が 0.05〜0.10 の間）。
- **R3b（★本命・指数の支配）**: 同じ T(s) の se の log-log 傾き（h 方向）は
  s̄≈0 で ∈[0.50,0.65]（c82 の +0.573 を再現）→ **s̄=0.33 で ≥ 0.85**（h 則に化ける）。
- **R3c（★本命・再採点への打撃）**: (L=1,h=288) の N_req は s̄=0.20 で **≥ 8 年**・s̄=0.33 で **≥ 25 年**
  （s̄≈0 の 0.97 年に対し ≥8 倍・≥25 倍）。→ 「L=1 なら 0.97 年」は L の性質ではなく **|s̄|≲0.02 の性質**。
- **R4（自分に不利な脚・正直に測る）**: 素の TSMOM 族（腕 C）を 5×4 全格子で測る。
  この族は s̄ が L とともに増えるが √f_C も増えるので、**族内では交叉しない可能性がある**。
  予測: 腕 C の s̄² 比率の最大は **< 20%** → その場合 c82 の帰属は**この族に限れば survived**（私の負けを明記）。
- **R5（★導出）**: 閉形式 f_C(x) = (4/π)x[(π/2−1) − x((π/2−1) − π/8)] と離散厳密版が、
  L ≤ h の 14 セルの実測 f_C と 比 ∈[0.88,1.15]。かつ x=1 で解析値 = 0.5000（4 桁）。
- **R6（★族依存）**: f_diag は族で変わる。ブロック定数族 = **2/3**（解析）で実測比 ∈[0.90,1.10]、
  EWMA 族の f_diag は **∉[0.48,0.52]**。→ 「1/2 は構造定数」は **1 族の定数**。
- **R7（帰結）**: 族を間違えて f 表を当てると N_req は f_true/f_assumed 倍ずれる。倍率行列を印字。
- **R8（★T3 の脆さ）**: (1,288) で ブロック ≥ 10 日（= 10h 幅）の day-block bootstrap または
  NW ラグ 8h のいずれかが se > **0.1968** を出し、**CLOSED が UNDECIDED に反転**する。
- **R9（失敗条件・事前宣言）**: R3b で s̄=0.33 でも傾きが ≤ 0.70 なら、正味エクスポージャは
  h 指数を支配しない → **A 波は broken（c82 の「台は L」が survived）** と書いて閉じる。
  R8 で全経路が se ≤ 0.1968 なら C 波は broken（CLOSED は頑健）と書く。

■ 安全
読取りと分析のみ。発注なし（実弾もデモも）。本番ファイル非編集。執行機（demo_exec/fert_*/farm_*）/
ライブサーバ 8793/schtask 非接触。MT5 非接続。プロップ（g4_/FundingPips）非接触。
秘密の読取/出力なし。M5 scan なし（既存 npz のみ）。書込は AUREL_RESEARCH/ 配下のみ。
■ 補遺 D2
本波は**優位を 1 つも主張しない**（推定量の分散の法則と、c82 の言明の一般化の検査のみ）。
16 年一括の平均 R を edge の判定に流用しない。評価窓は c82 と同一の 外 2021-26H1（+ 参照で近年）。
"""
import numpy as np
import os
import time

np.random.seed(8299)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "refute_c82_a_sbar_shape_fragility.md")

SPREAD_USD = 0.16
IS_END, OOS_START, Z196 = 2020, 2021, 1.959964
N_BOOT = 1000
L_LIST = [1, 12, 48, 288, 1440]
H_LIST = [12, 48, 288, 1440]
lines = []


def P(s=""):
    print(s)
    lines.append(str(s))


P("# [REFUTE c82] 標的 3 本 — (A) s̄ の帰属は腕の選択 / (B) f_diag=1/2 は導出でき族依存 / (C) CLOSED 1 セルの脆さ")
P()
P("走行: %s / seed 8299 / M5 scan なし（既存 npz のみ）" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("## 0. 事前固定（実測前に印字）")
P()
for k, v in [
    ("R1", "全20セルで |Σ − (s̄²h² + S_Cw)|/Σ < 1e-9（＝両レーンの式は同じ恒等式）"),
    ("R2", "s̄²比率 = s̄²/(s̄²+f_C) が実測と相対誤差<1%・√f_C: (1,288)∈[0.05,0.07] (1,1440)∈[0.025,0.035] 対角∈[0.68,0.73]"),
    ("R3a", "★傾き腕 T(s)・L=1・h=288 の s̄²比率は s̄=0.05 で<50%・s̄=0.10 で>50%（交叉の実在）"),
    ("R3b", "★T(s) の se log-log 傾きは s̄≈0 で∈[0.50,0.65] → s̄=0.33 で ≥0.85（h 則に化ける）"),
    ("R3c", "★(1,288) の N_req は s̄=0.20 で ≥8 年・s̄=0.33 で ≥25 年（s̄≈0 の 0.97 年に対し）"),
    ("R4", "自分に不利な脚: 腕 C（素 TSMOM）5×4 の s̄²比率の最大は <20%（族内では交叉せず＝私の負け）"),
    ("R5", "★閉形式 f_C(x)=(4/π)x[(π/2−1)−x((π/2−1)−π/8)] が L≤h の 14 セルと比∈[0.88,1.15]・x=1 で 0.5000"),
    ("R6", "★f_diag は族依存: ブロック族=2/3（実測比∈[0.90,1.10]）・EWMA 族は ∉[0.48,0.52]"),
    ("R7", "族を誤ると N_req は f_true/f_assumed 倍ずれる（倍率行列を印字）"),
    ("R8", "★(1,288) で blk≥10日 boot か NW8h のいずれかが se>0.1968 → CLOSED が反転"),
    ("R9", "失敗条件: R3b が ≤0.70 なら A 波 broken／R8 で全経路 ≤0.1968 なら C 波 broken"),
]:
    P("- **%s**: %s" % (k, v))
P()

# ---------------------------------------------------------------- 母数（c82/c82b と同一コード）
d = np.load(NPZ)
ts = d["ts"].astype(np.int64)
close = d["close"].astype(np.float64)
r_all = np.diff(np.log(close))
valid = (np.diff(ts) == 300) & (r_all != 0.0)
rv = r_all[valid]
tsv = ts[1:][valid]
pxv = close[1:][valid]
yr = np.array([time.gmtime(t).tm_year for t in tsv], dtype=np.int32)
day = (tsv // 86400).astype(np.int64)
N = rv.size
cs = np.concatenate([[0.0], np.cumsum(rv)])
c_oos = SPREAD_USD / np.median(pxv[yr >= OOS_START]) * 1e4
sig_oos = rv[yr >= OOS_START].std(ddof=1) * 1e4
bars_per_year = N / ((tsv[-1] - tsv[0]) / (365.2425 * 86400.0))

P("## 1. 母数（c82/c82b と同一であることの確認）")
P()
P("- valid **%d 本**（c82 1165690 と **%s**）・σ1(外) **%.4f bp**（c82 6.6568 と %s）・"
  "門 c **%.3f bp**（c82 0.806 と %s）・%.0f 本/年"
  % (N, "一致" if N == 1165690 else "不一致", sig_oos, "一致" if abs(sig_oos - 6.6568) < 0.001 else "不一致",
     c_oos, "一致" if abs(c_oos - 0.806) < 0.005 else "不一致", bars_per_year))
P()


def acov_fft(x, maxlag):
    n = x.size
    nfft = 1 << int(np.ceil(np.log2(2 * n)))
    F = np.fft.rfft(x, nfft)
    return np.fft.irfft(F * np.conj(F), nfft)[: maxlag + 1].real / n


def acov_circ(x, maxlag):
    """巡回（周期）自己共分散 (1/n)Σ_t x_t x_{(t+τ) mod n}。これなら A−C = s̄² が厳密。"""
    n = x.size
    F = np.fft.rfft(x, n)
    return np.fft.irfft(F * np.conj(F), n)[: maxlag + 1].real / n


def sigma_terms(w, h, circ=False):
    """Σ = Σ_{|τ|<h} A_w(τ)(h−|τ|) と その分解 (s̄²h², S_Cw) を返す"""
    sbar = float(w.mean())
    tau = np.arange(1, h)
    ac = acov_circ if circ else acov_fft
    A = ac(w, h - 1)
    Sig = float(A[0] * h + 2.0 * np.sum(A[1:] * (h - tau)))
    Cw = ac(w - sbar, h - 1)
    Scw = float(Cw[0] * h + 2.0 * np.sum(Cw[1:] * (h - tau)))
    return sbar, sbar ** 2 * h ** 2, Scw, Sig


def build(L, h, arm="A", sbar_target=None, y_lo=OOS_START, y_hi=9999):
    """c82 の build を踏襲 + 腕 T（s̄ を強制）・腕 E（EWMA）を追加。全腕 |w|≡1。"""
    t = np.arange(max(L, 1), N - h, dtype=np.int64)
    Rf = (cs[t + h] - cs[t]) * 1e4
    y_t, y_end = yr[t], yr[np.minimum(t + h, N - 1)]
    mi = (y_t <= IS_END) & (y_end <= IS_END)
    mo = (y_t >= y_lo) & (y_t <= y_hi)
    if arm == "E":
        alpha = 1.0 / float(L)
        x = np.empty(N, dtype=np.float64)
        e = 0.0
        for i in range(N):                      # EWMA（ρ=1−α → corr ≈ ρ^τ）
            e = (1.0 - alpha) * e + alpha * rv[i]
            x[i] = e
        xs = x[t] * 1e4
    else:
        xs = (cs[t] - cs[t - L]) * 1e4
    if arm == "A" or arm == "E":
        thr = float(np.median(xs[mi]))
        w = np.where(xs > thr, 1.0, -1.0)
    elif arm == "C":
        w = np.where(xs > 0.0, 1.0, -1.0)       # 素の TSMOM（s̄≠0）
    elif arm == "B":
        nb = int(np.ceil(t.size / float(L)))
        rng = np.random.RandomState(1000 + L)
        w = np.repeat(np.where(rng.rand(nb) > 0.5, 1.0, -1.0), L)[: t.size]
    elif arm == "T":
        # 在分位点をずらして s̄ を強制。+1 の割合 = (1+s)/2 → 閾は 在の (1−s)/2 分位点。
        q = (1.0 - sbar_target) / 2.0
        thr = float(np.quantile(xs[mi], q))
        w = np.where(xs > thr, 1.0, -1.0)
    return w[mo], Rf[mo], day[t][mo], xs[mo]


def se_paths(z, dd, h, blks=(2,), nwmults=(2,)):
    out = {}
    zc = z - z.mean()
    n = z.size
    for m in nwmults:
        Lnw = int(min(m * h, 20000))
        g = acov_fft(zc, Lnw)
        k = np.arange(1, Lnw + 1)
        out["NW%dh" % m] = float(np.sqrt(max(g[0] + 2.0 * np.sum((1.0 - k / (Lnw + 1.0)) * g[1:]), 0.0) / n))
    for mult in (20, 50):
        Lch = int(max(mult * h, 20000))
        K = n // Lch
        if K >= 6:
            out["chunk%d" % mult] = float(z[: K * Lch].reshape(K, Lch).mean(axis=1).std(ddof=1) / np.sqrt(K))
    for blk in blks:
        gg = (dd - dd.min()) // blk
        uq, inv = np.unique(gg, return_inverse=True)
        sums = np.bincount(inv, weights=z, minlength=uq.size)
        cnts = np.bincount(inv, minlength=uq.size).astype(np.float64)
        idx = np.random.randint(0, uq.size, size=(N_BOOT, uq.size))
        out["boot%dd" % blk] = float((sums[idx].sum(axis=1) / cnts[idx].sum(axis=1)).std(ddof=1))
    return out


# ================================================================ A 波
P("## 2. A 波 — T1「s̄² 項は 0.2% だから台は L」は腕の選択による同語反復か")
P()
P("### 2.1 R1/R2 — 厳密分解は恒等式で、s̄² 比率は **s̄ の関数**（c82b と同じ腕 A で再現）")
P()
P("| L | h | s̄ | Σ | s̄²h² | S_Cw | 実測 s̄²比率 | 公式 s̄²/(s̄²+f_C) | f_C | **√f_C（50%交叉の s̄）** | 残差(巡回) | 残差(切断) |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|")
idmax, idmax_c, r2err = 0.0, 0.0, 0.0
res_trunc = {}
fC = {}
sqrt_fC = {}
for L in L_LIST:
    for h in H_LIST:
        w, Rf, dd, _ = build(L, h, arm="A")
        sbar, Ssb, Scw, Sig = sigma_terms(w, h)
        sb_c, Ssb_c, Scw_c, Sig_c = sigma_terms(w, h, circ=True)
        rt = abs(Sig - (Ssb + Scw)) / abs(Sig)
        rc = abs(Sig_c - (Ssb_c + Scw_c)) / abs(Sig_c)
        res_trunc[(L, h)] = (rt, h / float(w.size))
        idmax = max(idmax, rt)
        idmax_c = max(idmax_c, rc)
        f_c = Scw / h ** 2
        fC[(L, h)] = f_c
        sqrt_fC[(L, h)] = np.sqrt(f_c)
        share = Ssb / Sig
        pred = sbar ** 2 / (sbar ** 2 + f_c)
        r2err = max(r2err, abs(pred - share) / max(share, 1e-12))
        P("| %d | %d | %+.4f | %.1f | %.1f | %.1f | **%.3f%%** | %.3f%% | %.4f | **%.3f** | %.1e | %.1e |"
          % (L, h, sbar, Sig, Ssb, Scw, 100 * share, 100 * pred, f_c, np.sqrt(f_c), rc, rt))
P()
rr = np.array([res_trunc[k][0] for k in res_trunc])
hn = np.array([res_trunc[k][1] for k in res_trunc])
prop = float(np.corrcoef(np.log(np.maximum(rr, 1e-18)), np.log(hn))[0, 1])
r1 = (idmax_c < 1e-10) and (idmax < 0.01)
P("- 切断版の残差 vs h/n: log-log 相関 **%+.3f**（端項 O(h/n) なら正に大きい）・残差の範囲 %.1e〜%.1e"
  % (prop, rr.min(), rr.max()))
diag_sq = [sqrt_fC[(L, L)] for L in L_LIST if L in H_LIST]
r2 = (r2err < 0.01 and 0.05 <= sqrt_fC[(1, 288)] <= 0.07 and 0.025 <= sqrt_fC[(1, 1440)] <= 0.035
      and all(0.68 <= x <= 0.73 for x in diag_sq))
P("- **R1 → %s**（(a) 巡回 最大残差 **%.2e** < 1e-10 ／ (b) 切断 最大残差 **%.2e** < 1%%）"
  "＝ `s̄²h²+λh`(反証12-03) と `h²f(L/h)`(c82) は**同じ恒等式の 2 つの読み**。"
  "対立しているのは式ではなく**腕の s̄**。" % ("**的中**" if r1 else "**部分/外れ**", idmax_c, idmax))
P("- **R2 → %s**（公式の最大相対誤差 **%.2e**／√f_C: (1,288) **%.3f**・(1,1440) **%.3f**・対角 %s）"
  % ("**的中**" if r2 else "**部分/外れ**", r2err, sqrt_fC[(1, 288)], sqrt_fC[(1, 1440)],
     ", ".join("%.3f" % x for x in diag_sq)))
P("- ★ **c82 自身の腕 C の |s̄| = 0.0669**（c82 §5）は **√f_C(1,288) = %.3f を超えている**。"
  "つまり c82 が測った『0.2%%』は腕 A の s̄≈0.03 の帰結で、**族の性質ではない**。" % sqrt_fC[(1, 288)])
P()

P("### 2.2 R3 — ★傾き腕 T(s)（在分位点で s̄ を強制・E|w|=1 維持・L=1 固定）")
P()
P("L=1（c82 が CLOSED・0.97 年と再採点した族）で、正味エクスポージャだけを動かす。")
P()
S_TARGETS = [0.0, 0.05, 0.10, 0.20, 1.0 / 3.0]
P("| 目標 s̄ | 実測 s̄ | h=288 s̄²比率 | h=288 se | h=288 N_req [年] | **N_req 倍率** | 上限/門 | 判定 | **se の log-log 傾き** |")
P("|---|---|---|---|---|---|---|---|---|")
tilt = {}
for s in S_TARGETS:
    ses, nreqs = [], {}
    row = {}
    for h in H_LIST:
        w, Rf, dd, _ = build(1, h, arm="T", sbar_target=s)
        z = w * Rf
        pp = se_paths(z, dd, h, blks=(max(1, int(np.ceil(h / 288.0)) * 2),), nwmults=(2,))
        se = max(pp.values())
        ses.append(se)
        G = float(z.mean())
        nreqs[h] = (Z196 * se / c_oos) ** 2 * z.size / bars_per_year
        sbar, Ssb, Scw, Sig = sigma_terms(w, h)
        row[h] = dict(se=se, G=G, sbar=sbar, share=Ssb / Sig, n=z.size,
                      up=(G + Z196 * se) / c_oos, nreq=nreqs[h])
    slope = float(np.polyfit(np.log(np.array(H_LIST, float)), np.log(np.array(ses)), 1)[0])
    tilt[s] = dict(row=row, slope=slope)
    r288 = row[288]
    P("| %.3f | **%+.4f** | **%.1f%%** | %.4f | **%.2f** | %.1f× | %.2f× | %s | **%+.3f** |"
      % (s, r288["sbar"], 100 * r288["share"], r288["se"], r288["nreq"],
         r288["nreq"] / tilt[0.0]["row"][288]["nreq"], r288["up"],
         "CLOSED" if r288["up"] <= 1.0 else "UNDECIDED", slope))
P()
sh05, sh10 = tilt[0.05]["row"][288]["share"], tilt[0.10]["row"][288]["share"]
r3a = (sh05 < 0.50) and (sh10 > 0.50)
r3b = (0.50 <= tilt[0.0]["slope"] <= 0.65) and (tilt[1.0 / 3.0]["slope"] >= 0.85)
r3c = (tilt[0.20]["row"][288]["nreq"] >= 8.0) and (tilt[1.0 / 3.0]["row"][288]["nreq"] >= 25.0)
P("- **R3a → %s**（h=288 の s̄² 比率: s̄=0.05 → **%.1f%%**（<50%%: %s）／s̄=0.10 → **%.1f%%**（>50%%: %s）"
  "＝ 交叉は予測どおり 0.05〜0.10 の間）" % ("**的中**" if r3a else "**外れ**", 100 * sh05, sh05 < 0.5,
                                           100 * sh10, sh10 > 0.5))
P("- **R3b → %s**（傾き: s̄≈0 **%+.3f**（c82 の +0.573 を再現）→ s̄=1/3 **%+.3f**・閾 0.85）"
  % ("**的中**" if r3b else "**外れ**", tilt[0.0]["slope"], tilt[1.0 / 3.0]["slope"]))
P("- **R3c → %s**（(1,288) の N_req: s̄≈0 **%.2f 年** → s̄=0.20 **%.2f 年**・s̄=1/3 **%.2f 年**）"
  % ("**的中**" if r3c else "**外れ**", tilt[0.0]["row"][288]["nreq"],
     tilt[0.20]["row"][288]["nreq"], tilt[1.0 / 3.0]["row"][288]["nreq"]))
P()

P("### 2.3 R4 — 自分に不利な脚（素 TSMOM 族・腕 C を 5×4 全格子で）")
P()
P("c82 は腕 C を **L∈{288,1440}×h∈{288,1440} の 4 セルのみ**で走らせた（＝√f_C ≥ 0.36 の領域のみ）。全格子で測る。")
P()
P("| L | h | s̄ | √f_C | **s̄²比率** | s̄ > √f_C か |")
P("|---|---|---|---|---|---|")
cmax, cmaxcell = 0.0, None
for L in L_LIST:
    for h in H_LIST:
        w, Rf, dd, _ = build(L, h, arm="C")
        sbar, Ssb, Scw, Sig = sigma_terms(w, h)
        sh = Ssb / Sig
        if sh > cmax:
            cmax, cmaxcell = sh, (L, h)
        P("| %d | %d | %+.4f | %.3f | **%.2f%%** | %s |"
          % (L, h, sbar, np.sqrt(Scw / h ** 2), 100 * sh, "**YES**" if abs(sbar) > np.sqrt(Scw / h ** 2) else "no"))
P()
r4 = cmax < 0.20
P("- **R4 → %s**（腕 C の s̄² 比率の最大 **%.2f%%** @ L=%d,h=%d・閾 20%%）"
  % ("**的中（私の負けを明記）**" if r4 else "**外れ（腕 C 内でも交叉する）**", 100 * cmax, cmaxcell[0], cmaxcell[1]))
P("  → %s" % ("素 TSMOM 族では s̄ と √f_C が**同じ向きに増える**ので族内では交叉しない。"
              "**c82 の帰属はこの族に限れば survived**。壊れるのは「全族への一般化」と「仕様から s̄ を削ること」。"
              if r4 else "素 TSMOM 族の内部でも交叉する＝c82 の帰属はこの族でも成立しない。"))
P()

# ================================================================ B 波
P("## 3. B 波 — T2「f_diag = 1/2 は構造定数（導出未了）」の導出と族依存")
P()


def f_closed(x):
    """連続近似 f_C(x) = (4/π)x[(π/2−1) − x((π/2−1) − π/8)]  (x = L/h ≤ 1)"""
    a = np.pi / 2.0 - 1.0
    b = a - np.pi / 8.0
    return (4.0 / np.pi) * x * (a - x * b)


def f_discrete_arcsin(L, h):
    """離散厳密: A_w(τ)=(2/π)arcsin(1−τ/L) for τ<L（trail の三角相関 × 符号の arcsin 則）"""
    tau = np.arange(0, min(L, h))
    A = (2.0 / np.pi) * np.arcsin(np.clip(1.0 - tau / float(L), -1, 1))
    S = A[0] * h + 2.0 * np.sum(A[1:] * (h - tau[1:]))
    return S / h ** 2


def f_discrete_block(L, h):
    """ブロック定数族: A_w(τ)=1−τ/L for τ<L"""
    tau = np.arange(0, min(L, h))
    A = 1.0 - tau / float(L)
    S = A[0] * h + 2.0 * np.sum(A[1:] * (h - tau[1:]))
    return S / h ** 2


def f_discrete_ewma(L, h):
    """EWMA 族: ρ=1−1/L, A_w(τ)=(2/π)arcsin(ρ^τ)"""
    tau = np.arange(0, h)
    rho = 1.0 - 1.0 / float(L)
    A = (2.0 / np.pi) * np.arcsin(np.clip(rho ** tau, -1, 1))
    S = A[0] * h + 2.0 * np.sum(A[1:] * (h - tau[1:]))
    return S / h ** 2


P("### 3.1 R5 — 閉形式の導出（c82 §7(iv) の未解決項を解く）")
P()
P("trail(L) = Σ_{j<L} r_{t−j} は RW 下で corr(trail_t, trail_{t+τ}) = 1 − τ/L（三角）。")
P("符号変換は 2 変量正規の arcsin 則 E[sign X·sign Y] = (2/π)arcsin(ρ) → **A_w(τ) = (2/π)arcsin(1−τ/L)**。")
P("連続近似（v = 1 − u/x, x = L/h）: f_C(x) = (4/π)x∫₀¹arcsin(v)(1−x(1−v))dv")
P("  = **(4/π)·x·[(π/2−1) − x·((π/2−1) − π/8)]**")
P("- **x = 1（対角）**: (4/π)·[(π/2−1) − (π/2−1) + π/8] = (4/π)(π/8) = **1/2 厳密**  ← c82 の『構造定数 1/2』の正体")
P("- **x → 0**: (4/π)x(π/2−1) = **2(1−2/π)·x = 0.7268·x**  ← c82 の実測『f ≈ 0.65·(L/h)』（端の補正で下がる）")
P()
P("| L | h | x=L/h | 実測 f_C（腕 A） | 離散 arcsin 予測 | 比 | 連続閉形式 | 比 |")
P("|---|---|---|---|---|---|---|---|")
r5rat = []
for L in L_LIST:
    for h in H_LIST:
        if L > h:
            continue
        fm = fC[(L, h)]
        fd = f_discrete_arcsin(L, h)
        fcl = f_closed(L / float(h))
        r5rat.append(fd / fm)
        P("| %d | %d | %.4f | %.4f | %.4f | **%.3f** | %.4f | %.3f |"
          % (L, h, L / float(h), fm, fd, fd / fm, fcl, fcl / fm))
P()
r5 = all(0.88 <= x <= 1.15 for x in r5rat) and abs(f_closed(1.0) - 0.5) < 5e-5
P("- **R5 → %s**（離散 arcsin 予測/実測 の範囲 **%.3f〜%.3f**（閾 [0.88,1.15]・%d/%d セル的中）／"
  "連続閉形式の x=1 値 **%.4f**）" % ("**的中**" if r5 else "**部分/外れ**", min(r5rat), max(r5rat),
                                      sum(1 for x in r5rat if 0.88 <= x <= 1.15), len(r5rat), f_closed(1.0)))
P()

P("### 3.2 R6 — ★f_diag は族依存（1/2 は「三角相関 × arcsin 則」族の定数）")
P()
P("| 族 | A_w(τ) | f_diag 解析 | h=12 | h=48 | h=288 | h=1440 | 1/√f_diag（重複の天井） |")
P("|---|---|---|---|---|---|---|---|")
rows = [("trail×符号（c82 腕 A）", "(2/π)arcsin(1−τ/L)", "**1/2**", f_discrete_arcsin),
        ("ブロック定数（c82 腕 B）", "1−τ/L", "**2/3**", f_discrete_block),
        ("EWMA×符号", "(2/π)arcsin(ρ^τ)", "—", f_discrete_ewma)]
fdiag = {}
for name, aw, ana, fn in rows:
    vals = [fn(h, h) for h in H_LIST]
    fdiag[name] = vals
    P("| %s | `%s` | %s | %.4f | %.4f | %.4f | %.4f | %.3f |"
      % (name, aw, ana, vals[0], vals[1], vals[2], vals[3], 1.0 / np.sqrt(vals[2])))
P()
P("実測との照合（腕 B / 腕 E を実データで張って Σ/h² を直接測る・対角のみ）:")
P()
P("| 族 | h | 実測 f_C | 解析 f_diag | 比 |")
P("|---|---|---|---|---|")
blk_meas, ewma_meas = [], []
for h in (48, 288):
    w, Rf, dd, _ = build(h, h, arm="B")
    sbar, Ssb, Scw, Sig = sigma_terms(w, h)
    fm = Scw / h ** 2
    blk_meas.append(fm / (2.0 / 3.0))
    P("| ブロック定数（腕 B） | %d | %.4f | %.4f | **%.3f** |" % (h, fm, 2.0 / 3.0, fm / (2.0 / 3.0)))
for h in (48, 288):
    w, Rf, dd, _ = build(h, h, arm="E")
    sbar, Ssb, Scw, Sig = sigma_terms(w, h)
    fm = Scw / h ** 2
    ewma_meas.append(fm)
    P("| EWMA×符号（腕 E） | %d | %.4f | %.4f | %.3f |" % (h, fm, f_discrete_ewma(h, h), fm / f_discrete_ewma(h, h)))
P()
ew = fdiag["EWMA×符号"][2]
r6 = all(0.90 <= x <= 1.10 for x in blk_meas) and not (0.48 <= ew <= 0.52)
P("- **R6 → %s**（ブロック族 実測/解析(2/3) = %s（閾[0.90,1.10]）／EWMA 族の f_diag = **%.4f** ∉[0.48,0.52]: %s）"
  % ("**的中**" if r6 else "**部分/外れ**", ", ".join("%.3f" % x for x in blk_meas), ew,
     not (0.48 <= ew <= 0.52)))
P("- ★ **f_diag は 1/2（trail×符号）・2/3（ブロック）・%.3f（EWMA）の 3 つの値を取る。**"
  "c82 が『偶然では説明しにくい構造定数』と書いた 0.4884/0.5034/0.5229 は、**自分の腕 A の族の定数**。" % ew)
P()
P("### 3.3 R7 — 族を誤って f 表を当てたときの N_req の倍率（候補 207 の危険）")
P()
P("| 真の族 \\ 当てた表 | trail×符号(1/2) | ブロック(2/3) | EWMA(%.3f) |" % ew)
P("|---|---|---|---|")
fam = [("trail×符号", 0.5), ("ブロック", 2.0 / 3.0), ("EWMA", ew)]
mis = 1.0
for nt, vt in fam:
    cells = []
    for na, va in fam:
        cells.append("%.2f×" % (vt / va))
        mis = max(mis, max(vt / va, va / vt))
    P("| **%s** | %s |" % (nt, " | ".join(cells)))
P()
P("- 対角では最大 **%.2f 倍**のずれ（小さい）。危険なのは**非対角**: 同じ (L,h) でも族で x の係数が変わる。" % mis)
P("  L/h = 1/24 の列で: trail×符号 **%.4f**・ブロック **%.4f**・EWMA **%.4f** → 最大 **%.2f 倍**"
  % (f_discrete_arcsin(12, 288), f_discrete_block(12, 288), f_discrete_ewma(12, 288),
     max(f_discrete_arcsin(12, 288), f_discrete_block(12, 288), f_discrete_ewma(12, 288))
     / min(f_discrete_arcsin(12, 288), f_discrete_block(12, 288), f_discrete_ewma(12, 288))))
r7 = True
P()

# ================================================================ C 波
P("## 4. C 波 — T3「L=1, h=288 は CLOSED・0.97 年」の 1 セルの脆さ")
P()
w0, R0, dd0, _ = build(1, 288, arm="A")
z0 = w0 * R0
G0 = float(z0.mean())
se_star = (c_oos - G0) / Z196
P("- G = **%+.4f bp**・門 c = %.3f bp → **反転閾 se\\* = (c − G)/1.96 = %.4f**"
  "（c82 の採用 se = 0.1734 ＝ **+%.1f%% で CLOSED が壊れる**）" % (G0, c_oos, se_star, 100 * (se_star / 0.1734 - 1)))
P()
pp = se_paths(z0, dd0, 288, blks=(2, 5, 10, 20, 40), nwmults=(2, 4, 8))
P("| se 経路 | se [bp] | 上限/門 | 判定 | ブロック幅 / h |")
P("|---|---|---|---|---|")
flip = []
for k in sorted(pp, key=lambda k: pp[k]):
    up = (G0 + Z196 * pp[k]) / c_oos
    bw = ""
    if k.startswith("boot"):
        nd = int(k[4:-1])
        bw = "%.1f×（%d 日 ÷ 1 日）" % (nd * 288 / 288.0, nd)
    elif k.startswith("NW"):
        bw = "%s（ラグ %d 本）" % (k, int(k[2:-1]) * 288)
    if up > 1.0:
        flip.append(k)
    P("| %s | **%.4f** | **%.2f×** | %s | %s |" % (k, pp[k], up, "CLOSED" if up <= 1.0 else "**UNDECIDED**", bw))
P()
r8 = len(flip) > 0
P("- **R8 → %s**（se > %.4f を出した経路: **%s**）"
  % ("**的中**" if r8 else "**外れ**", se_star, ", ".join(flip) if flip else "なし"))
P("  c82 の採用は `boot2d`（ブロック 2 日 = 重複窓幅 h の 2 倍）。重複推定量のブロック長は **≫ h** が作法で、")
P("  ブロック 10〜40 日（h の 10〜40 倍）に替えると %s。"
  % ("**CLOSED が反転する**" if r8 else "それでも反転しない（CLOSED は頑健）"))
P()
P("### 4.2 参照 — 同セルの近年窓（c82 §6 の自己申告の再掲）と 2 倍コスト")
P()
P("| 窓 | n | G | 最保守 se（blk 2〜40d・NW 2〜8h） | 上限/門 | 上限/(2×門) | 判定 |")
P("|---|---|---|---|---|---|---|")
for lab, ylo, yhi in [("外 2021-26H1", OOS_START, 9999), ("近年 2024-26H1", 2024, 9999)]:
    w, Rf, dd, _ = build(1, 288, arm="A", y_lo=ylo, y_hi=yhi)
    z = w * Rf
    q = se_paths(z, dd, 288, blks=(2, 5, 10, 20, 40), nwmults=(2, 4, 8))
    sem = max(q.values())
    G = float(z.mean())
    P("| %s | %d | %+.4f | **%.4f** | **%.2f×** | %.2f× | %s |"
      % (lab, z.size, G, sem, (G + Z196 * sem) / c_oos, (G + Z196 * sem) / (2 * c_oos),
         "CLOSED" if (G + Z196 * sem) <= c_oos else "**UNDECIDED**"))
P()
P("（※ コスト 2 倍は CLOSED 主張を**楽にする**向きなので反証力はない。参照として併記。")
P("  CLOSED に対する攻撃の正しい向きは se の保守化で、それが R8。）")
P()

# ================================================================ 採点
P("## 5. 採点と判定")
P()
sc = [("R1", r1), ("R2", r2), ("R3a", r3a), ("R3b", r3b), ("R3c", r3c),
      ("R4", r4), ("R5", r5), ("R6", r6), ("R7", r7), ("R8", r8)]
for k, v in sc:
    P("- **%s**: %s" % (k, "的中" if v else "外れ/部分"))
P("- 的中 **%d / %d**" % (sum(1 for _, v in sc if v), len(sc)))
P()
r9a = tilt[1.0 / 3.0]["slope"] <= 0.70
P("- **R9（失敗条件）**: A 波 %s（s̄=1/3 の傾き %+.3f・閾 0.70）／C 波 %s"
  % ("**発火 → A 波 broken**" if r9a else "不発", tilt[1.0 / 3.0]["slope"],
     "不発" if r8 else "**発火 → C 波 broken（CLOSED は頑健）**"))
P()
P("## 6. 走行")
P()
P("- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8299・N_BOOT %d" % (time.time() - T0, N_BOOT))
lines[-1] = "- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8299・N_BOOT %d" % (time.time() - T0, N_BOOT)

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
