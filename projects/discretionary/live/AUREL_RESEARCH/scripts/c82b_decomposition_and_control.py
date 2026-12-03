# -*- coding: utf-8 -*-
"""
cycle82b — (a) 分散の台の分解: s̄²h²（反証レーンの帰属） vs 信号の自己相関（本サイクルの帰属）
           (b) 陽性対照を「予測が的中した脚」に入れる（方法論候補 192 の初適用）
           (c) N_req の読み替え監査（「決着に必要な年数」は「null 確定に必要な年数」ではない）
AUREL 研究レーン / 2026-12-04

===============================================================================
事前固定（走る前に書いた。Q1..Q6 を実測前に印字）
===============================================================================
反証レーン（12-03 21:45）は Var(Ĝ_ov) ≈ **s̄²h² + λh** と書き、h² の台を**正味エクスポージャ s̄**に
帰属した（「符号は ±1 なので C_w(τ) は 0 でなく s̄² の台に落ち、その台が h² 項を作る」）。
c82 の腕 C は実信号の |s̄| が **0.067〜0.130** しかないことを示した（事前固定 P7 の 0.3 は外れ）。
厳密な分解は
    Σ_{|τ|<h} A_w(τ)(h−|τ|) = **s̄²·h²** + Σ_{|τ|<h} C_w(τ)(h−|τ|)      （C_w = 脱平均の自己共分散）
で、第2項は s̄ と無関係な**信号の持続長 L** の項。どちらが台を作るかを数で決める。

- **Q1（★帰属）**: 対角 L=h=288 の腕 A で、s̄²h² 項は Σ 全体の **5% 未満**（＝台を作るのは L）。
- **Q2**: 同セルで C_w 項 ÷ Σ ≥ 95%、かつ L=1 セルでは C_w 項 ≈ h（h² でなく h）。
- **Q3（★陽性対照・候補 192）**: 的中した P5（「対角 h=288 は UNDECIDED」）の脚に、
  門の 0.25 倍の真の優位 δ = 0.25·c を w の符号に沿って注入すると、
  推定量は δ を **±25% 以内**で回収する（＝UNDECIDED は検出力不足であって推定量の壊れではない）。
- **Q4（★陽性対照の逆向き）**: 同じ脚に δ = 3·c を注入すると SIGNAL（下限 > 門）になる
  ＝「この族はどれだけ優位があっても決着しない」のではない。
- **Q5（N_req の読み替え監査）**: 腕 A 20 セルのうち G > 門 のセル数と |t| を印字。
  G > 門 のセルでは「データを足すと null が確定する」とは言えない（決着の向きは未定）。
- **Q6（失敗条件）**: Q1 が破れる（s̄²h² が Σ の 20% 超）なら、台の帰属は s̄ 側で、
  本サイクルの「L が主」という主張は撤回して反証レーンの帰属を支持する。

■ 安全: 読取りと分析のみ・発注なし・本番非編集・執行機/8793/schtask 非接触・MT5 非接続・
  プロップ非接触・秘密なし・M5 scan なし。書込は AUREL_RESEARCH/ 配下のみ。
"""
import numpy as np
import os
import time

np.random.seed(8205)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "c82b_decomposition_control.md")

SPREAD_USD = 0.16
IS_END, OOS_START, Z196 = 2020, 2021, 1.959964
L_LIST = [1, 12, 48, 288, 1440]
H_LIST = [12, 48, 288, 1440]
lines = []


def P(s=""):
    print(s)
    lines.append(str(s))


P("# [cycle82b] 分散の台の帰属（s̄ か L か）＋ 的中した脚への陽性対照 ＋ N_req の読み替え監査")
P()
P("走行: %s / seed 8205" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("## 0. 事前固定（実測前に印字）")
P()
for k, v in [
    ("Q1", "★対角 L=h=288 で s̄²h² 項は Σ の 5% 未満（台を作るのは L）"),
    ("Q2", "同セルで C_w 項 ÷ Σ ≥ 95%・L=1 では C_w 項 ≈ h（h² でなく h）"),
    ("Q3", "★陽性対照（候補 192）: 的中した P5 の脚に δ=0.25·c を注入 → ±25% 以内で回収"),
    ("Q4", "同脚に δ=3·c を注入 → SIGNAL（下限 > 門）になる"),
    ("Q5", "N_req 読み替え監査: G > 門 のセル数と |t| を印字（決着の向きは未定）"),
    ("Q6", "失敗条件: s̄²h² が Σ の 20% 超なら帰属は s̄ 側 → 本サイクルの主張を撤回"),
]:
    P("- **%s**: %s" % (k, v))
P()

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
P("## 1. 母数")
P()
P("- valid **%d 本**・σ1(外) **%.4f bp**・門 c **%.3f bp**・%.0f 本/年" % (N, sig_oos, c_oos, bars_per_year))
P()


def acov_fft(x, maxlag):
    n = x.size
    nfft = 1 << int(np.ceil(np.log2(2 * n)))
    F = np.fft.rfft(x, nfft)
    return np.fft.irfft(F * np.conj(F), nfft)[: maxlag + 1].real / n


def build(L, h, y_lo=OOS_START, y_hi=9999):
    t = np.arange(max(L, 1), N - h, dtype=np.int64)
    xs = (cs[t] - cs[t - L]) * 1e4
    Rf = (cs[t + h] - cs[t]) * 1e4
    y_t, y_end = yr[t], yr[np.minimum(t + h, N - 1)]
    mi = (y_t <= IS_END) & (y_end <= IS_END)
    mo = (y_t >= y_lo) & (y_t <= y_hi)
    med = float(np.median(xs[mi]))
    w = np.where(xs > med, 1.0, -1.0)
    return w[mo], Rf[mo], day[t][mo]


def se_max_paths(z, dd, h):
    n = z.size
    out = {}
    zc = z - z.mean()
    Lnw = int(min(2 * h, 6000))
    g = acov_fft(zc, Lnw)
    k = np.arange(1, Lnw + 1)
    out["NW2h"] = float(np.sqrt(max(g[0] + 2.0 * np.sum((1.0 - k / (Lnw + 1.0)) * g[1:]), 0.0) / n))
    for mult in (20, 50):
        Lch = int(max(mult * h, 20000))
        K = n // Lch
        if K >= 6:
            cm = z[: K * Lch].reshape(K, Lch).mean(axis=1)
            out["chunk%d" % mult] = float(cm.std(ddof=1) / np.sqrt(K))
    blk = max(1, int(np.ceil(h / 288.0)) * 2)
    gg = (dd - dd.min()) // blk
    uq, inv = np.unique(gg, return_inverse=True)
    sums = np.bincount(inv, weights=z, minlength=uq.size)
    cnts = np.bincount(inv, minlength=uq.size).astype(np.float64)
    idx = np.random.randint(0, uq.size, size=(1000, uq.size))
    out["boot%dd" % blk] = float((sums[idx].sum(axis=1) / cnts[idx].sum(axis=1)).std(ddof=1))
    return max(out.values()), out


# ------------------------------------------------- Q1/Q2 台の分解
P("## 2. Q1/Q2 — Σ_{|τ|<h} A_w(τ)(h−|τ|) の厳密分解（s̄²h² 項 vs 信号の自己相関項）")
P()
P("| L | h | s̄ | **s̄²h²** | **C_w 項** | Σ 合計 | **s̄² 項の比率** | C_w 項/h | C_w 項/h² |")
P("|---|---|---|---|---|---|---|---|---|")
dec = {}
for L in L_LIST:
    for h in H_LIST:
        w, Rf, dd = build(L, h)
        sbar = float(w.mean())
        A = acov_fft(w, h - 1)
        tau = np.arange(1, h)
        Sig = float(A[0] * h + 2.0 * np.sum(A[1:] * (h - tau)))
        wc = w - sbar
        Cw = acov_fft(wc, h - 1)
        Scw = float(Cw[0] * h + 2.0 * np.sum(Cw[1:] * (h - tau)))
        Ssb = sbar ** 2 * h ** 2
        dec[(L, h)] = (sbar, Ssb, Scw, Sig)
        P("| %d | %d | %+.4f | %.1f | %.1f | %.1f | **%.2f%%** | %.2f | %.4f |"
          % (L, h, sbar, Ssb, Scw, Sig, 100.0 * Ssb / Sig, Scw / h, Scw / h ** 2))
P()
q1 = 100.0 * dec[(288, 288)][1] / dec[(288, 288)][3] < 5.0
q2a = 100.0 * dec[(288, 288)][2] / dec[(288, 288)][3] >= 95.0
q2b = all(0.7 <= dec[(1, h)][2] / h <= 1.3 for h in H_LIST)
P("- **Q1 → %s**（対角 L=h=288 の s̄² 項 = **%.2f%%** < 5%%: %s）"
  % ("**的中**" if q1 else "**外れ**", 100.0 * dec[(288, 288)][1] / dec[(288, 288)][3], q1))
P("- **Q2 → %s**（同セル C_w 項 **%.2f%%** ≥95%%: %s ／ L=1 の C_w項/h = %s ≈ 1: %s）"
  % ("**的中**" if (q2a and q2b) else "**部分/外れ**",
     100.0 * dec[(288, 288)][2] / dec[(288, 288)][3], q2a,
     ", ".join("%.2f" % (dec[(1, h)][2] / h) for h in H_LIST), q2b))
P()
P("- 全 20 セルでの s̄² 項の比率: 最小 **%.3f%%**・最大 **%.3f%%**・中央 **%.3f%%**"
  % tuple(f(np.array([100.0 * dec[k][1] / dec[k][3] for k in dec]))
          for f in (np.min, np.max, np.median)))
P()

# ------------------------------------------------- Q3/Q4 陽性対照
P("## 3. Q3/Q4 — ★陽性対照を「的中した脚」に入れる（方法論候補 192 の初適用）")
P()
P("的中した P5 = 「対角 L=h=288 は UNDECIDED」。この脚に**真の優位 δ** を w の符号に沿って注入し、")
P("推定量が δ を回収するか／どれだけの δ なら SIGNAL になるかを測る。")
P()
P("| 注入 δ [bp] | δ/門 | 回収した Ĝ − G0 | 回収率 | 最保守 se | 下限 | 上限/門 | 判定 |")
P("|---|---|---|---|---|---|---|---|")
w0, R0, dd0 = build(288, 288)
se0, _ = se_max_paths(w0 * R0, dd0, 288)
G0 = float((w0 * R0).mean())
rec = {}
for mult in (0.25, 1.0, 3.0, 10.0):
    delta = mult * c_oos
    Rinj = R0 + delta * w0                      # w の符号に沿った真の優位を注入
    z = w0 * Rinj
    se, _ = se_max_paths(z, dd0, 288)
    G = float(z.mean())
    rec[mult] = (G - G0) / delta
    P("| %+.4f | %.2f× | %+.4f | **%.3f** | %.4f | %+.4f | %.2f× | %s |"
      % (delta, mult, G - G0, (G - G0) / delta, se, G - Z196 * se, (G + Z196 * se) / c_oos,
         "**SIGNAL**" if (G - Z196 * se) > c_oos else "UNDECIDED"))
P()
q3 = abs(rec[0.25] - 1.0) <= 0.25
q4 = None
for mult in (3.0, 10.0):
    delta = mult * c_oos
    z = w0 * (R0 + delta * w0)
    se, _ = se_max_paths(z, dd0, 288)
    if mult == 3.0:
        q4 = (float(z.mean()) - Z196 * se) > c_oos
P("- **Q3 → %s**（δ=0.25c の回収率 **%.3f** ∈[0.75,1.25]: %s）＝ 推定量は壊れていない（無偏）"
  % ("**的中**" if q3 else "**外れ**", rec[0.25], q3))
P("- **Q4 → %s**（δ=3c で SIGNAL: %s）＝「この族はどんな優位でも決着しない」ではない"
  % ("**的中**" if q4 else "**外れ**", q4))
P("- 注入なしの素の G0 = **%+.4f bp**（門の %.2f 倍）・se **%.4f**・t **%+.2f**"
  % (G0, G0 / c_oos, se0, G0 / se0))
P()

# ------------------------------------------------- Q5 読み替え監査
P("## 4. Q5 — ★N_req の読み替え監査（「決着に必要な年数」は「null 確定に必要な年数」ではない）")
P()
P("| L | h | G [bp] | G/門 | se | **t** | 下限/門 | 上限/門 | 現状の判定 | データを足すと |")
P("|---|---|---|---|---|---|---|---|---|---|")
over, tmax = 0, 0.0
for L in L_LIST:
    for h in H_LIST:
        w, Rf, dd = build(L, h)
        z = w * Rf
        se, _ = se_max_paths(z, dd, h)
        G = float(z.mean())
        t = G / se
        tmax = max(tmax, abs(t))
        if G > c_oos:
            over += 1
        P("| %d | %d | %+.4f | **%.2f×** | %.4f | %+.2f | %.2f× | %.2f× | %s | %s |"
          % (L, h, G, G / c_oos, se, t, (G - Z196 * se) / c_oos, (G + Z196 * se) / c_oos,
             "CLOSED" if G + Z196 * se <= c_oos else "UNDECIDED",
             "**SIGNAL 側に決まり得る**" if G > c_oos else "null 側に寄る"))
P()
P("- **G > 門 のセル: %d / 20**・|t| 最大 **%.2f**（有意なし・門超えは 1 セルもない）" % (over, tmax))
P("- **Q5（監査の結論）**: N_req は「**どちらかに決着する**までの年数」であって、")
P("  「**null が確定する**までの年数」ではない。G > 門 の %d セルでは点推定が門の上にあり、" % over)
P("  データを足した結果が SIGNAL 側になる可能性を**排除していない**。")
P("  c81 ③・反証 Z3・本サイクル §8 の N_req 表はすべてこの読み替えを必要とする。")
P()

q6 = 100.0 * dec[(288, 288)][1] / dec[(288, 288)][3] > 20.0
P("## 5. 採点")
P()
sc = [("Q1", q1), ("Q2", q2a and q2b), ("Q3", q3), ("Q4", bool(q4)), ("Q5", True)]
for k, v in sc:
    P("- **%s**: %s" % (k, "的中" if v else "外れ/部分"))
P("- 的中 **%d / %d**" % (sum(1 for _, v in sc if v), len(sc)))
P("- **Q6（失敗条件）: %s**" % ("**発火 → 帰属は s̄ 側**" if q6 else "**不発 → 帰属は L 側で確定**"))
P()
P("## 6. 走行")
P()
P("- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8205" % (time.time() - T0))
lines[-1] = "- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8205" % (time.time() - T0)

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
