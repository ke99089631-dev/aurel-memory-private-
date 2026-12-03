# -*- coding: utf-8 -*-
"""
refute_c81 (C) — 標的: c81 の h² 則(③) と §9 の「永久棄却」(M1) と フロンティア h_max(②)
AUREL 反証レーン / 2026-12-03 / 補遺 C

===============================================================================
第1波・第2波の結果と、第2波が「なぜ失敗したか」の同定（本波の出発点）
===============================================================================
第1波 refute_c81_drift_contamination（H = 長地平は買い持ちを測っている）= **外れ**。
  ドリフトを静的ヘッジしても se は 0.93〜1.03 倍しか動かず h_max は 24 本のまま。

第2波 refute_c81_state_persistence（H = h² 則は「状態の持続長 = 地平」の法則）= **外れ**:
  速い状態 L=1 の log-log 傾き **+1.243**（予測 [0.40,0.65]）・h=288 の 上限/c **13.91×**。

しかし第2波の出力表には**失敗の原因が印字されている**:
  h ≥ 96 の全セルで 符号表 = `+++`・s̄ = **+1.000**。3 設計（L=1 / L=12 / L=h）の
  h=96/144/288/576/1440 の行が **G も se も完全に同一**（例 h=288: G=+5.3173・se=3.0055）。
  s[x] ≡ +1 なら z_t = R_fwd(t,h) で**状態が消える** → 腕は買い持ちに退化し、
  重複和は符号が反転しないので Var ∝ h²（L に依らない）。
  ＝第2波は「持続長を変えた」つもりで、**実際には持続長を変えていなかった**（交絡）。
  退化の原因は在窓の正ドリフト（μ_is = +0.00575 bp/本 → h=288 で +1.66 bp）が
  三分位の条件付き平均を**全部正にする**こと。第1波の標的だった量が、第2波の設計を壊していた。

→ 本波は交絡を除いて同じ仮説を**もう一度**撃つ: 符号表を**ドリフト中立で作る**
  （s[x] = sign(E_IS[R_fwd|x] − h·μ_is)・報酬も同じ定数を引く）。
  三分位の脱平均条件付き平均は加重和が 0 なので**必ず +/− が混在**＝退化が構造的に不可能。
  このとき持続長 λ(L) は本当に L で動き、Var(Ĝ_ov) = (σ1²/n)·Σ_{|τ|<h} C_s(τ)(h−|τ|) が
  L << h で Σ ≈ λh（√h 則）・L ≳ h で Σ ≈ (2/3)h²〜h²（h² 則）を与えるはず。

===============================================================================
標的の言明（本波で撃つもの）
===============================================================================
M1 (§9 永久棄却): 「naked な日次以上の地平の族（日次モメンタム・日次平均回帰・週次レジーム）は
   金 M5 16.5 年では閉鎖も棄却もできない。サイクルを割くのは憲章 7 条に反する。
   『優位なし』と書くことすらできない。」
M2 (③): 「必要データ量は h² に比例。h=288 の閉鎖に 266 年・h=1440 に 6651 年。取得では永久に解けない。」
M5 (②): 「フロンティア h_max = 外 24 本・解析解 h* = 71.7 本。」
※ c81 §9 は h_max を **地平 h の関数**として登記した。本波の仮説は
  「閉鎖可能性は h ではなく **L/h（信号の持続長 ÷ 保有地平）** で決まる＝フロンティアは 2 次元」。

===============================================================================
事前固定（走る前に書いた。X1..X9 を実測前に印字する）
===============================================================================
X1（第2波の失敗の同定・対照）: 脱平均**なし**の腕は h ≥ 96 で符号表が単一符号に退化し、
   退化セルでは 利得 se_nonov/se_ov ≤ **1.10 倍**。脱平均**あり**の腕は全セルで +/− 混在（退化 0 件）。
X2（★本命）: 脱平均あり・**速い状態 L=1** の se の log-log 傾きが **[0.40, 0.70]**（√h 則）。
   同じ脱平均で **L=h**（c81 の対角）は **[0.85, 1.15]**（h² 則）＝ c81 は対角でだけ正しい。
X3（★ M2 の破壊）: 脱平均あり L=1・h=288（日足尺度）で se ≤ **0.35 bp**（c81 の非重複 2.868 bp）・
   上限/c ≤ **1.0 → CLOSED**・N_req ≤ **10 年**（c81 の 266 年）。
X4（★ M1 の破壊と scope）: h_max(L=1) ≥ **288 本**・h_max(L=h) ≤ **48 本**。
   かつ §9 が名指しした 3 族は L ≳ h（日次モメンタム L=5760/h=288・日次 MR L=288/h=288・
   週次レジーム L=5760/h=1440）なので **その 3 族では h_max ≤ 48 → §9 の棄却自体は生き残る**と予測。
   ＝ 壊れるのは「永久棄却」の**理由と一般形**（h の法則）であって、名指しされた 3 族の結論ではない。
X5（置き換える法則の検算）: 予測 se = sqrt((σ1²/n)Σ_{|τ|<h}C_s(τ)(h−|τ|)) が
   実測 se_chunk の **[0.7, 1.4]** に入るセルが **≥ 70%**。
   ※候補 202 準拠: C_s(τ) は FFT で出すが τ = 1/7/100 をブルートフォースと突合（|差| < 1e-10）してから使う。
X6（較正・自分への攻撃）: 巡回シフト帰無 sd ÷ se_use ∈ **[0.75, 1.33]** が **≥ 80%** のセルで成立。
   プラセボ被覆（帰無 draw が ±1.96·se_use に入る割合）∈ **[0.90, 0.99]**。
   ※候補 201 準拠: 退化オフセット margin = L + h + 1 を両端から除外。
X7（コスト・補遺 C）: 閉鎖主張に対する攻撃は門を**下げる**向き。L=1・h=288 は **0.5c** でも CLOSED。
X8（優位は主張しない）: SIGNAL セルは Bonferroni（全セル数 m）後に 0 件。
X9（★私の失敗条件・事前宣言）: 脱平均 L=1 の傾き ≥ **0.85**、または h=288 の 上限/c > **1.0**、
   または X6 の較正が落ちる なら、**本波も失敗で M1/M2/M5 は 3 波 survived**。

■ 安全
読取りと分析のみ。発注なし。本番ファイル非編集。執行機/ライブサーバ 8793/schtask 非接触。
MT5 非接続。プロップ非接触。秘密の読取/出力なし。M5 scan なし（既存 npz のみ）。
書込は AUREL_RESEARCH/{scripts,data,findings} 配下のみ。
"""
import numpy as np
import os
import time
import math

np.random.seed(8183)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "refute_c81_c_persistence_grid.md")

SPREAD_USD = 0.16
IS_END = 2020
OOS_START = 2021
Z196 = 1.959964
H_LIST = [1, 6, 12, 24, 48, 96, 144, 288, 576, 1440]
L_FAST = 1
N_NULL = 200

lines = []


def P(s=""):
    print(s)
    lines.append(str(s))


P("# [REFUTE-C] 閉鎖可能性は地平 h でなく L/h（信号の持続長÷保有地平）で決まるか")
P()
P("走行: %s / seed 8183" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("## 0. 事前固定（実測前に印字・X1..X9）")
P()
for k, v in [
    ("X1", "第2波の失敗の同定: 脱平均なしは h≥96 で符号表が単一符号に退化・退化セルの利得 ≤ 1.10 倍／脱平均ありは退化 0 件"),
    ("X2", "★脱平均あり L=1 の se の log-log 傾き ∈ [0.40,0.70]（√h 則）・L=h は [0.85,1.15]（h² 則）"),
    ("X3", "★L=1・h=288 で se ≤ 0.35 bp・上限/c ≤ 1.0 → CLOSED・N_req ≤ 10 年（c81 の 266 年）"),
    ("X4", "★h_max(L=1) ≥ 288 本・h_max(L=h) ≤ 48 本／§9 が名指した 3 族は L≳h なので h_max ≤ 48 で棄却は生き残ると予測"),
    ("X5", "予測 se = sqrt((σ1²/n)ΣC_s(τ)(h−|τ|)) が実測 se_chunk の [0.7,1.4] に入るセル ≥ 70%（FFT は τ=1/7/100 で検算）"),
    ("X6", "較正: 帰無 sd ÷ se_use ∈ [0.75,1.33] が ≥80% のセル・プラセボ被覆 ∈ [0.90,0.99]（margin=L+h+1 除外）"),
    ("X7", "L=1・h=288 は門 0.5c でも CLOSED"),
    ("X8", "SIGNAL は Bonferroni 後 0 件（優位は主張しない）"),
    ("X9", "★失敗条件: L=1 の傾き ≥0.85 または h=288 の 上限/c >1.0 または X6 較正落ち → M1/M2/M5 は 3 波 survived"),
]:
    P("- **%s**: %s" % (k, v))
P()

# ---------------------------------------------------------------- データ（c81 と同一）
d = np.load(NPZ)
ts = d["ts"].astype(np.int64)
close = d["close"].astype(np.float64)
r_all = np.diff(np.log(close))
dt_all = np.diff(ts)
valid = (dt_all == 300) & (r_all != 0.0)
rv = r_all[valid]
tsv = ts[1:][valid]
pxv = close[1:][valid]
yr = np.array([time.gmtime(t).tm_year for t in tsv], dtype=np.int32)
N = rv.size
sig1 = rv.std(ddof=1) * 1e4
c_is = SPREAD_USD / np.median(pxv[yr <= IS_END]) * 1e4
c_oos = SPREAD_USD / np.median(pxv[yr >= OOS_START]) * 1e4
cs = np.concatenate([[0.0], np.cumsum(rv)])
bars_per_year = N / ((tsv[-1] - tsv[0]) / (365.2425 * 86400.0))
mu_is = float(rv[yr <= IS_END].mean()) * 1e4          # bp/本（在のみ・先読みなし）
n_oos_bars = float((yr >= OOS_START).sum())

P("## 1. 母数（c81 / 第1波 / 第2波 と同一であることの確認）")
P()
P("- valid **%d 本**（c81 1165690 と %s）・σ1 = **%.4f bp**・c_oos = **%.3f bp**・c_is = **%.3f bp**・%.0f 本/年"
  % (N, "一致" if N == 1165690 else "不一致", sig1, c_oos, c_is, bars_per_year))
P("- μ_is = **%+.5f bp/本**（在のみ。脱平均に使う定数は h·μ_is）／外 本数 %.0f" % (mu_is, n_oos_bars))
P()


def fwd(t, h):
    return (cs[t + h] - cs[t]) * 1e4


def trail(t, L):
    return (cs[t] - cs[t - L]) * 1e4


def acf_products(s, maxlag):
    """C_s(tau) = E[s_t s_{t+tau}] を FFT で（候補 202: ブルートフォースで検算してから使う）"""
    n = s.size
    nf = 1
    while nf < 2 * n:
        nf *= 2
    F = np.fft.rfft(s, nf)
    ac = np.fft.irfft(F * np.conjugate(F), nf)[: maxlag + 1]
    denom = (n - np.arange(maxlag + 1)).astype(np.float64)
    return ac[: maxlag + 1] / denom


def run_cell(L_state, h, demean, nnull=0, with_nw=False):
    t0 = max(L_state, 1)
    t1 = N - h
    t = np.arange(t0, t1, dtype=np.int64)
    xs_raw = trail(t, L_state)
    Rf = fwd(t, h)
    if demean:
        Rf = Rf - h * mu_is
    y_t = yr[t]
    y_end = yr[np.minimum(t + h, N - 1)]
    mi = (y_t <= IS_END) & (y_end <= IS_END)
    mo = (y_t >= OOS_START)
    if mi.sum() < 1000 or mo.sum() < 100:
        return None
    q = np.quantile(xs_raw[mi], [1.0 / 3.0, 2.0 / 3.0])
    x = np.searchsorted(q, xs_raw, side="right")
    sgn = np.zeros(3)
    for s in range(3):
        sel = mi & (x == s)
        if sel.sum() == 0:
            continue
        m = Rf[sel].mean()
        sgn[s] = 1.0 if m > 0 else (-1.0 if m < 0 else 0.0)
    sv = sgn[x[mo]]
    z = sv * Rf[mo]
    n = z.size
    G = float(z.mean())
    se_iid = float(z.std(ddof=1) / np.sqrt(n))
    # (a) 連続チャンク（最も保守的な経路の 1 つ）
    Lch = int(max(20 * h, 20000))
    K = n // Lch
    if K < 6:
        Lch = max(n // 8, 1)
        K = n // Lch
    cm = z[: K * Lch].reshape(K, Lch).mean(axis=1)
    se_ch = float(cm.std(ddof=1) / np.sqrt(K))
    # (b) Newey-West
    se_nw = np.nan
    if with_nw:
        Lnw = min(2 * h, 1200)
        zc = z - z.mean()
        g0 = float(np.dot(zc, zc) / n)
        acc = g0
        for k in range(1, Lnw + 1):
            acc += 2.0 * (1.0 - k / (Lnw + 1.0)) * float(np.dot(zc[:-k], zc[k:]) / n)
        se_nw = float(np.sqrt(max(acc, 0.0) / n))
    # (c) 巡回シフト帰無（候補 201: margin = L + h + 1 を除外）
    null_sd = np.nan
    null_draws = None
    if nnull > 0:
        marg = L_state + h + 1
        lo, hi = marg, n - marg
        if hi > lo + 10:
            offs = np.random.randint(lo, hi, size=nnull)
            out = np.empty(nnull)
            Ro = Rf[mo]
            xo = x[mo]
            for i, o in enumerate(offs):
                out[i] = (sgn[np.roll(xo, int(o))] * Ro).mean()
            null_sd = float(out.std(ddof=1))
            null_draws = out
    # (d) 置き換える法則の予測 se（X5）
    pred_se = np.nan
    cs_tau = None
    if h > 1:
        maxlag = min(h - 1, 4000)
        cs_tau = acf_products(sv - 0.0, maxlag)
        tau = np.arange(maxlag + 1, dtype=np.float64)
        w = np.maximum(h - tau, 0.0)
        ssum = cs_tau[0] * h + 2.0 * float(np.dot(cs_tau[1:], w[1:]))
        pred_se = float(np.sqrt(max(ssum, 0.0) * (sig1 ** 2) / n))
    else:
        pred_se = float(sig1 / np.sqrt(n))
    se_use = max([v for v in [se_ch, se_nw, null_sd] if np.isfinite(v)])
    se_nonov = sig1 * h / np.sqrt(n_oos_bars)        # c81 の物差し
    degen = (abs(sgn.sum()) == 3.0)
    return dict(h=h, L=L_state, n=n, G=G, se_iid=se_iid, se_ch=se_ch, se_nw=se_nw,
                null_sd=null_sd, null_draws=null_draws, pred_se=pred_se, se=se_use,
                se_nonov=se_nonov, degen=degen,
                sgn="".join("+" if v > 0 else ("-" if v < 0 else "0") for v in sgn),
                sbar=float(sv.mean()), cs_tau=cs_tau)


def verdict(G, se, c):
    up = G + Z196 * se
    if up <= c:
        return "CLOSED", up
    if G - Z196 * se > c:
        return "SIGNAL", up
    return "UNDECIDED", up


# ---------------------------------------------------------------- X5 の FFT 検算（候補 202）
P("## 2. 候補 202 準拠 — FFT の向きをブルートフォースで検算してから使う")
P()
_tst = np.sign(np.random.standard_normal(50000))
_fft = acf_products(_tst, 200)
_ok = []
for _lag in (1, 7, 100):
    _bf = float(np.dot(_tst[:-_lag], _tst[_lag:]) / (_tst.size - _lag))
    _ok.append(abs(_bf - _fft[_lag]))
    P("- τ=%d: FFT %+.12f / ブルートフォース %+.12f / |差| **%.2e**" % (_lag, _fft[_lag], _bf, _ok[-1]))
P("- 検算 %s（全 |差| < 1e-10: %s）" % ("合格" if max(_ok) < 1e-10 else "**失敗**", max(_ok) < 1e-10))
P()

# ---------------------------------------------------------------- X1 退化の同定
P("## 3. X1 — 第2波の失敗の同定（符号表の退化が持続長の操作を無効化していた）")
P()
P("| h | 脱平均なし L=1 符号表 | s̄ | 退化 | 利得 se_nonov/se_ov | 脱平均あり L=1 符号表 | s̄ | 退化 | 利得 |")
P("|---|---|---|---|---|---|---|---|---|")
x1_rows = []
for h in H_LIST:
    a = run_cell(L_FAST, h, demean=False)
    b = run_cell(L_FAST, h, demean=True)
    if a is None or b is None:
        continue
    ga = a["se_nonov"] / a["se"]
    gb = b["se_nonov"] / b["se"]
    x1_rows.append((h, a, b, ga, gb))
    P("| %d | `%s` | %+.3f | %s | **%.2f×** | `%s` | %+.3f | %s | **%.2f×** |"
      % (h, a["sgn"], a["sbar"], "YES" if a["degen"] else "no", ga,
         b["sgn"], b["sbar"], "YES" if b["degen"] else "no", gb))
P()
deg_raw = [r for r in x1_rows if r[1]["degen"]]
deg_dm = [r for r in x1_rows if r[2]["degen"]]
gain_deg = [r[3] for r in deg_raw]
x1 = (len(deg_dm) == 0) and (len(deg_raw) > 0) and (max(gain_deg) <= 1.10)
P("- 脱平均なしの退化セル: **%d / %d**（h = %s）・その利得の最大 **%.2f×**"
  % (len(deg_raw), len(x1_rows), [r[0] for r in deg_raw], max(gain_deg) if gain_deg else float("nan")))
P("- 脱平均ありの退化セル: **%d / %d**" % (len(deg_dm), len(x1_rows)))
P("- **X1 → %s** ＝ 第2波の `+++` は z_t = R_fwd(t,h) で状態を消し、L の操作を無効にしていた（交絡の同定）"
  % ("**的中**" if x1 else "**部分/外れ**"))
P()

# ---------------------------------------------------------------- 本走: L × h グリッド
P("## 4. X2/X3 — 2 次元フロンティア（脱平均あり・重複推定量・真 OOS・門 c = %.3f bp）" % c_oos)
P()
P("L = 信号の後ろ向き窓（持続長）。c81 が走ったのは **L = h の対角 1 本だけ**。")
P()
DESIGNS = [("速い L=1 本(5分)", 1), ("L=12 本(1h)", 12), ("L=48 本(4h)", 48),
           ("L=288 本(1日)", 288), ("c81 の対角 L=h", None), ("遅い L=4h", -4)]
store = {}
for name, L in DESIGNS:
    P("### %s" % name)
    P()
    P("| h | 実時間 | 外 n | 符号表 | s̄ | G [bp] | **se_use** | se_chunk | se_NW | 帰無 sd | 予測 se | "
      "非重複 se(c81) | 利得 | **上限/c** | 判定 | N_req [年] |")
    P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    rr = []
    for h in H_LIST:
        Ls = h if L is None else (abs(L) * h if L < 0 else L)
        if Ls >= N // 4 or Ls < 1:
            continue
        do_null = h in (24, 96, 288, 1440)
        res = run_cell(Ls, h, demean=True, nnull=N_NULL if do_null else 0,
                       with_nw=(h <= 288))
        if res is None:
            continue
        v, up = verdict(res["G"], res["se"], c_oos)
        res["verd"] = v
        res["up"] = up
        res["nreq"] = (Z196 * res["se"] / c_oos) ** 2 * res["n"] / bars_per_year
        res["name"] = name
        rr.append(res)
        P("| %d | %.1f h | %d | `%s` | %+.3f | %+.4f | **%.4f** | %.4f | %s | %s | %.4f | %.4f | "
          "**%.1f×** | **%.2f×** | %s | %.2f |"
          % (h, h * 5.0 / 60.0, res["n"], res["sgn"], res["sbar"], res["G"], res["se"],
             res["se_ch"],
             "%.4f" % res["se_nw"] if np.isfinite(res["se_nw"]) else "—",
             "%.4f" % res["null_sd"] if np.isfinite(res["null_sd"]) else "—",
             res["pred_se"], res["se_nonov"], res["se_nonov"] / res["se"],
             up / c_oos, v, res["nreq"]))
    store[name] = rr
    P()

# ---------------------------------------------------------------- X2 傾き
P("## 5. X2 — se の地平依存（√h 則 vs h² 則）")
P()
P("| 設計 | se の log-log 傾き | 理論 | 利得 中央値 | h=288 の利得 |")
P("|---|---|---|---|---|")
slopes = {}
for name, _ in DESIGNS:
    rr = store.get(name, [])
    if len(rr) < 4:
        continue
    hh = np.array([r["h"] for r in rr], dtype=float)
    ss = np.array([r["se"] for r in rr])
    msk = hh > 1
    sl = float(np.polyfit(np.log(hh[msk]), np.log(ss[msk]), 1)[0])
    slopes[name] = sl
    g = np.array([r["se_nonov"] / r["se"] for r in rr])
    r288 = [r for r in rr if r["h"] == 288]
    P("| %s | **%+.3f** | %s | %.1f× | %s |"
      % (name, sl, "0.5（√h）" if name.startswith("速い") else ("1.0（h²）" if "対角" in name or "遅い" in name else "—"),
         float(np.median(g)),
         "**%.1f×**" % (r288[0]["se_nonov"] / r288[0]["se"]) if r288 else "—"))
P()
sl_fast = slopes.get("速い L=1 本(5分)", float("nan"))
sl_diag = slopes.get("c81 の対角 L=h", float("nan"))
x2a = 0.40 <= sl_fast <= 0.70
x2b = 0.85 <= sl_diag <= 1.15
P("- **X2 → %s**（速い L=1 の傾き **%+.3f** ∈[0.40,0.70]: %s ／ c81 対角 L=h の傾き **%+.3f** ∈[0.85,1.15]: %s）"
  % ("**的中**" if (x2a and x2b) else "**部分/外れ**", sl_fast, x2a, sl_diag, x2b))
P("- 理論: Var(Ĝ_ov) = (σ1²/n)Σ_{|τ|<h}C_s(τ)(h−|τ|)。C_s が τ≈L で減衰 → L<<h で Σ≈Lh（傾き 0.5）・L≳h で Σ≈h²（傾き 1.0）")
P()

# ---------------------------------------------------------------- X3/X4
P("## 6. X3/X4 — ★ M1/M2 の破壊判定（日足・週足尺度は閉鎖できるか）")
P()
P("| 設計 | h=288（日足尺度） se | 上限/c | 判定 | N_req [年] | h=1440（週足尺度） 上限/c | 判定 | N_req [年] |")
P("|---|---|---|---|---|---|---|---|")
for name, _ in DESIGNS:
    rr = store.get(name, [])
    a = [r for r in rr if r["h"] == 288]
    b = [r for r in rr if r["h"] == 1440]
    P("| %s | %s | %s | %s | %s | %s | %s | %s |"
      % (name,
         "%.4f" % a[0]["se"] if a else "—",
         "**%.2f×**" % (a[0]["up"] / c_oos) if a else "—",
         a[0]["verd"] if a else "—",
         "**%.2f**" % a[0]["nreq"] if a else "—",
         "**%.2f×**" % (b[0]["up"] / c_oos) if b else "—",
         b[0]["verd"] if b else "—",
         "**%.2f**" % b[0]["nreq"] if b else "—"))
P()
f288 = [r for r in store.get("速い L=1 本(5分)", []) if r["h"] == 288]
f1440 = [r for r in store.get("速い L=1 本(5分)", []) if r["h"] == 1440]
x3 = bool(f288) and (f288[0]["se"] <= 0.35) and (f288[0]["up"] / c_oos <= 1.0) and (f288[0]["nreq"] <= 10.0)
P("- **X3 → %s**（L=1・h=288: se **%.4f** ≤0.35: %s ／ 上限/c **%.3f** ≤1.0: %s ／ N_req **%.2f 年** ≤10: %s）"
  % ("**的中**" if x3 else "**部分/外れ**",
     f288[0]["se"] if f288 else float("nan"), bool(f288) and f288[0]["se"] <= 0.35,
     f288[0]["up"] / c_oos if f288 else float("nan"), bool(f288) and f288[0]["up"] / c_oos <= 1.0,
     f288[0]["nreq"] if f288 else float("nan"), bool(f288) and f288[0]["nreq"] <= 10.0))
if f288:
    P("- c81 の非重複 se（同じ h・同じ外窓）= **%.4f bp** → 本波の se は **%.1f 倍** 小さい。"
      % (f288[0]["se_nonov"], f288[0]["se_nonov"] / f288[0]["se"]))
    P("- 必要データ量: c81 **266 年** → 本波 **%.2f 年**（**%.0f 倍**の改善）／現有 16.5 年で %s"
      % (f288[0]["nreq"], 266.0 / f288[0]["nreq"] if f288[0]["nreq"] > 0 else float("nan"),
         "**足りる**" if f288[0]["nreq"] <= 16.5 else "足りない"))
P()
P("### h_max（CLOSED の最大 h）＝ フロンティアは 1 次元か 2 次元か")
P()
P("| 設計 | h_max [本] | 実時間 | c81 の報告 |")
P("|---|---|---|---|")
hmax = {}
for name, _ in DESIGNS:
    cl = [r["h"] for r in store.get(name, []) if r["verd"] == "CLOSED"]
    hm = max(cl) if cl else None
    hmax[name] = hm
    P("| %s | **%s** | %s | 24 本（L=h のみ測定） |"
      % (name, hm, "%.1f h" % (hm * 5 / 60.0) if hm else "—"))
P()
x4a = (hmax.get("速い L=1 本(5分)") or 0) >= 288
x4b = (hmax.get("c81 の対角 L=h") or 99999) <= 48
P("- **X4 → %s**（h_max(L=1) = %s ≥288: %s ／ h_max(L=h) = %s ≤48: %s）"
  % ("**的中**" if (x4a and x4b) else "**部分/外れ**",
     hmax.get("速い L=1 本(5分)"), x4a, hmax.get("c81 の対角 L=h"), x4b))
P()

# ---------------------------------------------------------------- X4 scope: §9 が名指しした 3 族
P("## 7. X4(scope) — §9 が名指しした 3 族は本当に閉鎖不能か（L ≳ h なので棄却は生き残るはず）")
P()
P("| §9 の族 | L [本] | h [本] | se | 上限/c | 判定 | N_req [年] |")
P("|---|---|---|---|---|---|---|")
FAMS = [("日次モメンタム（信号 20 日・保有 1 日）", 5760, 288),
        ("日次平均回帰（信号 1 日・保有 1 日）", 288, 288),
        ("週次レジーム（信号 20 日・保有 1 週）", 5760, 1440),
        ("【参考】速い信号・日足保有（§9 の射程外）", 1, 288)]
fam_rows = []
for fname, L, h in FAMS:
    res = run_cell(L, h, demean=True, nnull=0, with_nw=(h <= 288))
    if res is None:
        P("| %s | %d | %d | — | — | データ不足 | — |" % (fname, L, h))
        continue
    v, up = verdict(res["G"], res["se"], c_oos)
    nreq = (Z196 * res["se"] / c_oos) ** 2 * res["n"] / bars_per_year
    fam_rows.append((fname, L, h, res, v, up, nreq))
    P("| %s | %d | %d | %.4f | **%.2f×** | **%s** | %.2f |"
      % (fname, L, h, res["se"], up / c_oos, v, nreq))
P()
named = [r for r in fam_rows if "参考" not in r[0]]
x4c = all(r[4] != "CLOSED" for r in named) if named else False
P("- **X4(scope) → %s**（名指しの 3 族が UNDECIDED のまま: %s）"
  % ("**的中**" if x4c else "**外れ**", x4c))
P("  ＝ 壊れるのは §9 の**理由と一般形**（「地平 h の法則」）。名指しされた 3 族の**結論は生き残る**。")
P()

# ---------------------------------------------------------------- X5 法則の検算
P("## 8. X5 — 置き換える法則の検算（予測 se / 実測 se_chunk）")
P()
P("| 設計 | h | 予測 se | 実測 se_chunk | 比 | 範囲内 |")
P("|---|---|---|---|---|---|")
x5_ok = []
for name, _ in DESIGNS:
    for r in store.get(name, []):
        if r["h"] not in (12, 48, 288, 1440):
            continue
        ratio = r["pred_se"] / r["se_ch"] if r["se_ch"] else float("nan")
        ok = 0.7 <= ratio <= 1.4
        x5_ok.append(ok)
        P("| %s | %d | %.4f | %.4f | **%.2f** | %s |"
          % (name, r["h"], r["pred_se"], r["se_ch"], ratio, "✓" if ok else "✗"))
P()
x5 = (sum(x5_ok) / len(x5_ok)) >= 0.70 if x5_ok else False
P("- **X5 → %s**（範囲内 **%d/%d = %.0f%%** ≥70%%）"
  % ("**的中**" if x5 else "**外れ**", sum(x5_ok), len(x5_ok), 100.0 * sum(x5_ok) / max(len(x5_ok), 1)))
P()

# ---------------------------------------------------------------- X6 較正・プラセボ
P("## 9. X6 — 較正とプラセボ被覆（★自分の CLOSED 主張への攻撃）")
P()
P("| 設計 | h | se_use | 帰無 sd | 比 | 範囲内 | プラセボ被覆 | se_iid/se_use |")
P("|---|---|---|---|---|---|---|---|")
cal_ok = []
cov_all = []
for name, _ in DESIGNS:
    for r in store.get(name, []):
        if not np.isfinite(r["null_sd"]):
            continue
        ratio = r["null_sd"] / r["se"]
        ok = 0.75 <= ratio <= 1.33
        cal_ok.append(ok)
        cov = float((np.abs(r["null_draws"]) <= Z196 * r["se"]).mean())
        cov_all.append(cov)
        P("| %s | %d | %.4f | %.4f | **%.2f** | %s | **%.1f%%** | %.2f |"
          % (name, r["h"], r["se"], r["null_sd"], ratio, "✓" if ok else "✗",
             100 * cov, r["se_iid"] / r["se"]))
P()
frac_cal = sum(cal_ok) / len(cal_ok) if cal_ok else 0.0
cov_med = float(np.median(cov_all)) if cov_all else float("nan")
x6 = (frac_cal >= 0.80) and (0.90 <= cov_med <= 0.99)
P("- 較正範囲内 **%d/%d = %.0f%%**（≥80%%: %s）／プラセボ被覆 中央値 **%.1f%%**（∈[90,99]: %s）"
  % (sum(cal_ok), len(cal_ok), 100 * frac_cal, frac_cal >= 0.80, 100 * cov_med,
     0.90 <= cov_med <= 0.99))
P("- **X6 → %s**" % ("**的中**" if x6 else "**部分/外れ**"))
P()

# ---------------------------------------------------------------- X7 コスト
P("## 10. X7 — 門を動かす（補遺 C。閉鎖主張への攻撃は門を**下げる**向き）")
P()
P("| 設計 | h | 上限 [bp] | 2c | c | **0.5c** | 0.25c |")
P("|---|---|---|---|---|---|---|")
for name, _ in DESIGNS:
    for r in store.get(name, []):
        if r["h"] not in (288, 1440):
            continue
        P("| %s | %d | %+.4f | %s | %s | **%s** | %s |"
          % (name, r["h"], r["up"],
             "CLOSED" if r["up"] <= 2 * c_oos else "no",
             "CLOSED" if r["up"] <= c_oos else "no",
             "CLOSED" if r["up"] <= 0.5 * c_oos else "no",
             "CLOSED" if r["up"] <= 0.25 * c_oos else "no"))
P()
x7 = bool(f288) and (f288[0]["up"] <= 0.5 * c_oos)
P("- **X7 → %s**（L=1・h=288 が 0.5c でも CLOSED: %s）" % ("**的中**" if x7 else "**外れ**", x7))
P()

# ---------------------------------------------------------------- X8 多重検定
P("## 11. X8 — 優位の主張はしない（多重検定）")
P()
allt = []
sig_cells = []
for name, _ in DESIGNS:
    for r in store.get(name, []):
        t = r["G"] / r["se"] if r["se"] else float("nan")
        allt.append((name, r["h"], t))
        if r["verd"] == "SIGNAL":
            sig_cells.append((name, r["h"], t))
m_cells = len(allt)
try:
    from statistics import NormalDist
    crit = NormalDist().inv_cdf(1 - 0.025 / m_cells)
except Exception:
    crit = 3.5
tmax = max(allt, key=lambda a: abs(a[2]) if np.isfinite(a[2]) else -1)
x8 = (len(sig_cells) == 0) and (abs(tmax[2]) < crit)
P("- セル数 m = **%d**／SIGNAL 判定 = **%s**／最大 |t| = **%+.2f**（%s・h=%d）"
  % (m_cells, sig_cells or "なし", tmax[2], tmax[0], tmax[1]))
P("- Bonferroni 両側 5%% 臨界 = Φ⁻¹(1 − 0.025/%d) = **%.3f**" % (m_cells, crit))
P("- **X8 → %s**（SIGNAL 0 件かつ 最大|t| < 臨界: %s）" % ("**的中**" if x8 else "**外れ**", x8))
P("- 本波は**優位を一切主張しない**。主張は『どの (L,h) なら門に対して決着できるか』だけ。")
P()

# ---------------------------------------------------------------- 在での独立確認
P("## 12. 在（2010-2020）での独立確認（符号表 2010-2015 → 評価 2016-2020・門 c_is = %.3f bp）" % c_is)
P()


def run_cell_is(L_state, h):
    t0 = max(L_state, 1)
    t1 = N - h
    t = np.arange(t0, t1, dtype=np.int64)
    xs_raw = trail(t, L_state)
    Rf = fwd(t, h)
    y_t = yr[t]
    y_end = yr[np.minimum(t + h, N - 1)]
    mtr = (y_t >= 2010) & (y_end <= 2015)
    mev = (y_t >= 2016) & (y_end <= 2020)
    if mtr.sum() < 1000 or mev.sum() < 100:
        return None
    mu_tr = float(np.mean(Rf[mtr])) / h
    Rd = Rf - h * mu_tr
    q = np.quantile(xs_raw[mtr], [1 / 3.0, 2 / 3.0])
    x = np.searchsorted(q, xs_raw, side="right")
    sgn = np.zeros(3)
    for s in range(3):
        sel = mtr & (x == s)
        if sel.sum() == 0:
            continue
        m = Rd[sel].mean()
        sgn[s] = 1.0 if m > 0 else (-1.0 if m < 0 else 0.0)
    z = sgn[x[mev]] * Rd[mev]
    n = z.size
    Lch = int(max(20 * h, 20000))
    K = n // Lch
    if K < 6:
        Lch = max(n // 8, 1)
        K = n // Lch
    cm = z[: K * Lch].reshape(K, Lch).mean(axis=1)
    se = float(cm.std(ddof=1) / np.sqrt(K))
    return float(z.mean()), se, n, "".join("+" if v > 0 else "-" for v in sgn)


P("| 設計 | h | 在内 n | 符号表 | G | se_chunk | 上限/c_is | 判定 |")
P("|---|---|---|---|---|---|---|---|")
for name, L in DESIGNS:
    for h in (288, 1440):
        Ls = h if L is None else (abs(L) * h if L < 0 else L)
        if Ls >= N // 4:
            continue
        out = run_cell_is(Ls, h)
        if out is None:
            continue
        G, se, n, sg = out
        up = G + Z196 * se
        P("| %s | %d | %d | `%s` | %+.4f | %.4f | **%.2f×** | %s |"
          % (name, h, n, sg, G, se, up / c_is, "CLOSED" if up <= c_is else "UNDECIDED"))
P()

# ---------------------------------------------------------------- 総括
P("## 13. 事前固定の採点と判定")
P()
score = [("X1", x1), ("X2", x2a and x2b), ("X3", x3), ("X4", x4a and x4b),
         ("X4(scope)", x4c), ("X5", x5), ("X6", x6), ("X7", x7), ("X8", x8)]
for k, v in score:
    P("- **%s**: %s" % (k, "的中" if v else "外れ/部分"))
P()
P("- 的中 **%d / %d**" % (sum(1 for _, v in score if v), len(score)))
fail = (not (0.40 <= sl_fast <= 0.70)) or (bool(f288) and f288[0]["up"] / c_oos > 1.0) or (not x6)
P("- **X9（私の失敗条件）: %s**" % ("**発火＝本波も失敗・M1/M2/M5 は 3 波 survived**" if fail
                                else "不発＝ M1/M2 の一般形は broken"))
P()
P("## 14. 走行")
P()
P("- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8183")
lines[-1] = "- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8183" % (time.time() - T0)

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
