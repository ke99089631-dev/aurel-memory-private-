# -*- coding: utf-8 -*-
"""
cycle82 — 分解能の法則は「地平 h」ではなく「信号の持続長 L × 地平 h」である
AUREL 研究レーン / 2026-12-04 / 憲章 5 条（事前固定）・6 条（深化）・7 条（情報価値）

===============================================================================
動機（なぜここを撃つか）
===============================================================================
c81（12-03 12:50）: per-bet の se は h に線形 → N_req ∝ h² → 日足 266 年・週足 6651 年 →
  「naked な日次以上の族は取得では永久に閉鎖できない」と**族ごと永久棄却を登記**した。
反証レーン（12-03 21:45）: 同じデータ・同じ母数で、**重複（overlapping）推定量 ＋ 事前固定の
  反対称重み（s̄ ≡ 0）**に替えると h=288 は N_req **1.11 年**で CLOSED。c81 の ③ と §9 は broken。
  ただし反証レーン自身の訂正案 2 は「永久棄却を **L ≳ h（信号の持続長が保有地平以上）の族**に
  限定せよ」と書き、**L を測っていない**（反証の腕 F は trail 1 本 = L=1 の最速信号だった）。

→ 両レーンの結論が 240 倍食い違っている原因は「h」ではなく、**どちらも印字していない L**ではないか。
   これは backlog の実験 A（遡及・無料・次サイクル筆頭）の前提そのもので、
   L を測らずに過去の null を再採点すると c81 と反証のどちらの数字を使うかで 240 倍ずれる。

===============================================================================
理論（走る前の導出・これが事前固定の根拠）
===============================================================================
Ĝ_ov = (1/n)Σ_t w_t R_t(h),  R_t(h) = Σ_{j=0}^{h-1} r_{t+j}
r が無相関（c19: 外は RW）なら
    Cov(w_t R_t, w_u R_u) = E[w_t w_u]·σ1²·(h−|t−u|)_+
    Var(Ĝ_ov) = (σ1²/n)·Σ_{|τ|<h} A_w(τ)·(h−|τ|),   A_w(τ) = E[w_t w_{t+τ}]（**非脱平均**）
A_w(τ) ≈ 1 for |τ| ≲ L（持続長 L の信号）・≈ s̄² for |τ| ≫ L。よって
    L = 1, s̄ = 0 → Σ = h          → se = σ1√(h/n)        → **N_req ∝ h**（反証レーンの √h 則）
    L ≳ h, s̄ = 0 → Σ ≈ h²         → se = σ1·h/√n          → **N_req ∝ h²**（c81 の h² 則）
    一般（s̄=0）  → Σ ≈ h·min(h,L) → **N_req ∝ h·min(h,L)**
    s̄ ≠ 0        → Σ ⊃ s̄²h²       → 正味エクスポージャが h² の台を作る（反証レーンの s̄²h²+λh）
重複推定量の利得 = se_非重複/se_重複 = (σ1·h/√n)/se_ov ≈ **√(h/min(h,L))**（上限 √h）。
★ つまり **c81 と反証レーンはどちらも正しく、L 軸の両端を見ていた**（はず）。これを測る。

===============================================================================
事前固定（走る前に書いた。P1..P9 を実測前に印字する）
===============================================================================
母数: `data/macro/XAU_m5_close.npz`・valid = (ts 差 300) ∧ (r ≠ 0) → c78/c81/反証と同一（1165690 本）。
在 = 2010-2020（メディアンの位置だけを在で決める）／外 = 2021-26H1／近年 = 2024-26H1（補遺 D2）。
門 c = 0.16 USD ÷ 外中央値価格（c81 と同一規約）。

腕 A（本命・事前固定の反対称重み）: w_t = +1 if trail(t,L) > 在メディアン else −1。
  s̄ ≡ 0 が構造的（メディアン分割）・E|w| = 1 厳密 → 門は c のまま（1 賭け 1 スプレッド）。
  **L = 信号のトレイリング窓長**（持続長の操作変数）・h = 保有本数。符号は在で当てない。
腕 B（純粋な推定量の対照・価格と独立）: w は seed 固定の ±1 を L 本ずつ保持したブロック定数列。
  価格を一切見ない → G ≡ 0 の帰無で、**分散の法則だけ**を測る（腕 A の L が「情報の質」と
  「持続長」を同時に動かしてしまう交絡を切る）。
腕 C（s̄ ≠ 0 の対照）: 脱平均なしの素の TSMOM（w = sign(trail(t,L))）。s̄ を印字して s̄²h² の台を確認。

- **P1（★本命）**: 腕 A/B で 重複利得 = se_非重複/se_重複 は L に単調減少し、
  **L ≥ h のセルでは利得 ≤ 1.5**（重複は何も買わない）／**L = 1 では利得 ≥ 0.7·√h**。
- **P2**: se の log-log 傾き（h 方向）は L=1 行で **[0.40,0.60]**、対角 L=h で **[0.85,1.15]**。
- **P3**: 予測 se（上の A_w(τ) 公式）÷ 実測 se が全セルで **[0.80,1.25]**。
- **P4**: 近似則 N_req ∝ h·min(h,L) が実測 N_req と **係数 1.6 以内**で合う（全セル）。
- **P5（★再採点）**: 対角（L=h）の h=288 セルは **UNDECIDED**（上限/門 > 1）かつ N_req > 16.5 年
  → c81 ③ の「日足尺度は取得では解けない」は **L≈h の族に限れば survived**。
- **P6（★再採点）**: L=1 の h=288 セルは **CLOSED** かつ N_req < 3 年
  → 反証レーンの 1.11 年は **L=1 の族に限れば survived**。
- **P7**: 腕 C（s̄≠0）の s̄ は |s̄| ≥ 0.3 で、同じ (L,h) の腕 A より se が大きい（s̄²h² の台）。
- **P8**: SIGNAL セル（G − 1.96·se > 門）は **0 件**（本サイクルは優位を主張しない）。
- **P9（失敗条件・事前宣言）**: P1 が破れる（L ≥ h でも利得 ≥ 3）なら L 依存の説は誤りで、
  c81 と反証レーンの食い違いは L では説明されない → その旨を書いて null として閉じる。

■ 安全
読取りと分析のみ。発注なし（実弾もデモも）。本番ファイル非編集。執行機（demo_exec/fert_*/farm_*）/
ライブサーバ 8793/schtask 非接触。MT5 非接続。プロップ（g4_/FundingPips）非接触。
秘密の読取/出力なし。**M5 scan なし**（既存 npz のみ）。書込は AUREL_RESEARCH/ 配下のみ。
"""
import numpy as np
import os
import time

np.random.seed(8204)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "c82_resolution_law_result.md")

SPREAD_USD = 0.16
IS_END = 2020
OOS_START = 2021
Z196 = 1.959964
N_BOOT = 1000

L_LIST = [1, 12, 48, 288, 1440]
H_LIST = [12, 48, 288, 1440]

lines = []


def P(s=""):
    print(s)
    lines.append(str(s))


P("# [cycle82] 分解能の法則は h ではなく L×h — c81（h² 則）と反証レーン（√h 則）の 240 倍の食い違いの正体")
P()
P("走行: %s / seed 8204 / M5 scan なし（既存 npz のみ）" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("## 0. 事前固定（実測前に印字）")
P()
for k, v in [
    ("P1", "★腕 A/B で 重複利得は L に単調減少・L ≥ h で利得 ≤ 1.5・L=1 で 利得 ≥ 0.7·√h"),
    ("P2", "se の log-log 傾き（h 方向）: L=1 行 ∈[0.40,0.60]／対角 L=h ∈[0.85,1.15]"),
    ("P3", "予測 se（A_w(τ) 公式）÷ 実測 se が全セルで ∈[0.80,1.25]"),
    ("P4", "N_req ∝ h·min(h,L) が実測と係数 1.6 以内"),
    ("P5", "★対角 L=h の h=288 は UNDECIDED かつ N_req > 16.5 年（c81 ③ は L≈h 族で survived）"),
    ("P6", "★L=1 の h=288 は CLOSED かつ N_req < 3 年（反証レーンの 1.11 年は L=1 族で survived）"),
    ("P7", "腕 C（素の TSMOM・s̄≠0）は |s̄| ≥ 0.3 で、同じ (L,h) の腕 A より se が大きい"),
    ("P8", "SIGNAL セル（G − 1.96se > 門）は 0 件（優位は主張しない）"),
    ("P9", "失敗条件: L ≥ h でも利得 ≥ 3 なら L 依存の説は誤り → null として閉じる"),
]:
    P("- **%s**: %s" % (k, v))
P()

# ---------------------------------------------------------------- 母数（c78/c81/反証と同一）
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
day = (tsv // 86400).astype(np.int64)
N = rv.size
sig1_all = rv.std(ddof=1) * 1e4
sig1_oos = rv[yr >= OOS_START].std(ddof=1) * 1e4
c_oos = SPREAD_USD / np.median(pxv[yr >= OOS_START]) * 1e4
cs = np.concatenate([[0.0], np.cumsum(rv)])
bars_per_year = N / ((tsv[-1] - tsv[0]) / (365.2425 * 86400.0))

P("## 1. 母数（c78/c81/反証レーンと同一であることの確認）")
P()
P("- valid **%d 本**（c81 1165690 と **%s**）・σ1(全) **%.4f bp**・σ1(外) **%.4f bp**"
  % (N, "一致" if N == 1165690 else "不一致", sig1_all, sig1_oos))
P("- 門 c = 0.16 USD ÷ 外中央値価格 = **%.3f bp**（c81 0.806 と %s）・%.0f valid 本/年・288 本 ≈ 1 営業日"
  % (c_oos, "一致" if abs(c_oos - 0.806) < 0.005 else "不一致", bars_per_year))
P()


# ---------------------------------------------------------------- 道具
def acov_fft(x, maxlag):
    """(1/n)Σ_t x_t x_{t+τ} を τ=0..maxlag で返す（FFT・O(n log n)）"""
    n = x.size
    nfft = 1 << int(np.ceil(np.log2(2 * n)))
    F = np.fft.rfft(x, nfft)
    ac = np.fft.irfft(F * np.conj(F), nfft)[: maxlag + 1].real / n
    return ac


def se_nw(z, h):
    """Newey-West（Bartlett・ラグ 2h・FFT 経由）"""
    n = z.size
    zc = z - z.mean()
    Lnw = int(min(2 * h, 6000))
    g = acov_fft(zc, Lnw)
    k = np.arange(1, Lnw + 1)
    S = g[0] + 2.0 * np.sum((1.0 - k / (Lnw + 1.0)) * g[1:])
    return float(np.sqrt(max(S, 0.0) / n))


def se_chunk(z, h, mult):
    n = z.size
    Lch = int(max(mult * h, 20000))
    K = n // Lch
    if K < 6:
        return None
    cm = z[: K * Lch].reshape(K, Lch).mean(axis=1)
    return float(cm.std(ddof=1) / np.sqrt(K))


def se_blockboot(z, dd, h):
    blk = max(1, int(np.ceil(h / 288.0)) * 2)
    g = (dd - dd.min()) // blk
    uq, inv = np.unique(g, return_inverse=True)
    sums = np.bincount(inv, weights=z, minlength=uq.size)
    cnts = np.bincount(inv, minlength=uq.size).astype(np.float64)
    nb = uq.size
    idx = np.random.randint(0, nb, size=(N_BOOT, nb))
    bm = sums[idx].sum(axis=1) / cnts[idx].sum(axis=1)
    return float(bm.std(ddof=1)), blk, nb


def se_theory(w, h, sig1):
    """Var = (σ1²/n)·Σ_{|τ|<h} A_w(τ)(h−|τ|)  （A_w = 非脱平均の second moment）"""
    n = w.size
    A = acov_fft(w, h - 1)
    tau = np.arange(1, h)
    S = A[0] * h + 2.0 * np.sum(A[1:] * (h - tau))
    return float(sig1 * np.sqrt(max(S, 0.0) / n))


def build(L, h, arm="A", y_lo=OOS_START, y_hi=9999):
    """戻り: w, Rf, day（すべて評価窓に限定・index は連続）"""
    t = np.arange(max(L, 1), N - h, dtype=np.int64)
    xs = (cs[t] - cs[t - L]) * 1e4
    Rf = (cs[t + h] - cs[t]) * 1e4
    y_t = yr[t]
    y_end = yr[np.minimum(t + h, N - 1)]
    mi = (y_t <= IS_END) & (y_end <= IS_END)
    mo = (y_t >= y_lo) & (y_t <= y_hi)
    if arm == "A":
        med = float(np.median(xs[mi]))          # 在で決めるのはメディアンの位置だけ
        w = np.where(xs > med, 1.0, -1.0)
    elif arm == "C":
        w = np.where(xs > 0.0, 1.0, -1.0)       # 素の TSMOM（s̄ ≠ 0）
    elif arm == "B":
        nb = int(np.ceil(t.size / float(L)))
        rng = np.random.RandomState(1000 + L)
        blocks = np.where(rng.rand(nb) > 0.5, 1.0, -1.0)
        w = np.repeat(blocks, L)[: t.size]      # 価格を見ない ブロック定数 ±1
    return w[mo], Rf[mo], day[t][mo]


def cell(L, h, arm="A", y_lo=OOS_START, y_hi=9999, nboot=True):
    w, Rf, dd = build(L, h, arm=arm, y_lo=y_lo, y_hi=y_hi)
    z = w * Rf
    n = z.size
    paths = {"NW2h": se_nw(z, h)}
    for m in (20, 50):
        s = se_chunk(z, h, m)
        if s is not None:
            paths["chunk%d" % m] = s
    if nboot:
        sb, blk, nb = se_blockboot(z, dd, h)
        paths["boot%dd" % blk] = sb
    se_max = max(paths.values())
    se_name = max(paths, key=lambda k: paths[k])
    sig = rv[yr >= OOS_START].std(ddof=1) * 1e4 if y_lo == OOS_START and y_hi == 9999 else \
        rv[(yr >= y_lo) & (yr <= y_hi)].std(ddof=1) * 1e4
    se_th = se_theory(w, h, sig)
    se_nonov = sig * h / np.sqrt(n)
    G = float(z.mean())
    up = G + Z196 * se_max
    lo = G - Z196 * se_max
    nreq = (Z196 * se_max / c_oos) ** 2 * n / bars_per_year
    return dict(L=L, h=h, n=n, sbar=float(w.mean()), eabs=float(np.abs(w).mean()),
                G=G, se=se_max, se_name=se_name, se_nw=paths["NW2h"], se_th=se_th,
                se_nonov=se_nonov, gain=se_nonov / se_max, up=up, lo=lo,
                closed=(up <= c_oos), nreq=nreq, signal=(lo > c_oos), paths=paths)


# ---------------------------------------------------------------- §2 腕 B（純粋な推定量の法則）
P("## 2. 腕 B — 価格を見ない ブロック定数 ±1（G ≡ 0 の帰無／分散の法則だけを測る）")
P()
P("| L (信号持続) | h | 外 n | s̄ | 重複 se [bp] | 非重複 se | **利得** | √(h/min(h,L)) | 予測/実測 |")
P("|---|---|---|---|---|---|---|---|---|")
B = {}
for L in L_LIST:
    for h in H_LIST:
        r = cell(L, h, arm="B", nboot=False)
        B[(L, h)] = r
        pred_gain = np.sqrt(h / float(min(h, L)))
        P("| %d | %d | %d | %+.4f | %.4f | %.4f | **%.2f×** | %.2f | %.2f |"
          % (L, h, r["n"], r["sbar"], r["se"], r["se_nonov"], r["gain"], pred_gain,
             r["se_th"] / r["se"]))
P()
gB = {(L, h): B[(L, h)]["gain"] for L in L_LIST for h in H_LIST}
P("- 利得の行列（行 = L・列 = h）:")
P()
P("| L \\ h | " + " | ".join(str(h) for h in H_LIST) + " |")
P("|---|" + "---|" * len(H_LIST))
for L in L_LIST:
    P("| **%d** | " % L + " | ".join("%.2f×" % gB[(L, h)] for h in H_LIST) + " |")
P()

# ---------------------------------------------------------------- §3 腕 A（実信号）
P("## 3. 腕 A — 事前固定の反対称重み（trail(L) の在メディアン分割・s̄ ≡ 0 構造的）")
P()
P("| L | h | 外 n | s̄ | G [bp] | 最保守 se（経路） | 利得 | 上限/門 | 判定 | N_req [年] | h·min(h,L) 則 |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
A = {}
base = None
for L in L_LIST:
    for h in H_LIST:
        r = cell(L, h, arm="A")
        A[(L, h)] = r
        if (L, h) == (1, 12):
            base = r
        pred_nreq = base["nreq"] * (h * min(h, L)) / (12 * 1) if base else float("nan")
        P("| %d | %d | %d | %+.4f | %+.4f | **%.4f**（%s） | %.2f× | **%.2f×** | %s | **%.2f** | %.2f |"
          % (L, h, r["n"], r["sbar"], r["G"], r["se"], r["se_name"], r["gain"],
             r["up"] / c_oos, "CLOSED" if r["closed"] else "UNDECIDED", r["nreq"], pred_nreq))
P()

# ---------------------------------------------------------------- §4 事前固定の採点
P("## 4. 事前固定の採点")
P()
# P1
p1_rows = []
for L in L_LIST:
    for h in H_LIST:
        if L >= h:
            p1_rows.append(("Lge", L, h, A[(L, h)]["gain"], B[(L, h)]["gain"]))
p1_le = all(max(a, b) <= 1.5 for _, _, _, a, b in p1_rows)
p1_fast = all(A[(1, h)]["gain"] >= 0.7 * np.sqrt(h) and B[(1, h)]["gain"] >= 0.7 * np.sqrt(h)
              for h in H_LIST)
mono = all(all(A[(L_LIST[i], h)]["gain"] >= A[(L_LIST[i + 1], h)]["gain"] - 0.05
               for i in range(len(L_LIST) - 1)) for h in H_LIST)
P("### P1（★本命）")
P()
P("| L ≥ h のセル | 腕 A 利得 | 腕 B 利得 |")
P("|---|---|---|")
for _, L, h, a, b in p1_rows:
    P("| L=%d, h=%d | **%.2f×** | **%.2f×** |" % (L, h, a, b))
P()
P("- L=1 行の利得 vs 0.7√h: " + " / ".join(
    "h=%d: A %.2f B %.2f (閾 %.2f)" % (h, A[(1, h)]["gain"], B[(1, h)]["gain"], 0.7 * np.sqrt(h))
    for h in H_LIST))
P("- L に単調減少（±0.05 許容）: **%s**" % mono)
P("- **P1 → %s**（L≥h で利得 ≤1.5: %s ／ L=1 で ≥0.7√h: %s ／ 単調: %s）"
  % ("**的中**" if (p1_le and p1_fast and mono) else "**部分/外れ**", p1_le, p1_fast, mono))
P()
# P2
hs = np.array(H_LIST, dtype=float)
sl_fast = float(np.polyfit(np.log(hs), np.log([A[(1, h)]["se"] for h in H_LIST]), 1)[0])
diag = [(L, L) for L in L_LIST if L in H_LIST]
sl_diag = float(np.polyfit(np.log([h for _, h in diag]),
                           np.log([A[(L, h)]["se"] for L, h in diag]), 1)[0])
p2 = (0.40 <= sl_fast <= 0.60) and (0.85 <= sl_diag <= 1.15)
P("### P2 — se の log-log 傾き")
P()
P("- **L=1 行（速い信号）: 傾き %+.3f**（∈[0.40,0.60]: %s）＝ **√h 則**（反証レーンの腕 F と同型）"
  % (sl_fast, 0.40 <= sl_fast <= 0.60))
P("- **対角 L=h（遅い信号）: 傾き %+.3f**（∈[0.85,1.15]: %s）＝ **h 則**（c81 の per-bet と同型）"
  % (sl_diag, 0.85 <= sl_diag <= 1.15))
P("- **P2 → %s**" % ("**的中**" if p2 else "**部分/外れ**"))
P()
# P3
rat = [A[(L, h)]["se_th"] / A[(L, h)]["se"] for L in L_LIST for h in H_LIST]
ratB = [B[(L, h)]["se_th"] / B[(L, h)]["se"] for L in L_LIST for h in H_LIST]
p3 = all(0.80 <= x <= 1.25 for x in rat + ratB)
P("### P3 — 予測 se（A_w(τ) 公式）÷ 実測 se")
P()
P("- 腕 A: 範囲 **%.2f〜%.2f**（%d/%d が [0.80,1.25]）／腕 B: **%.2f〜%.2f**（%d/%d）"
  % (min(rat), max(rat), sum(1 for x in rat if 0.80 <= x <= 1.25), len(rat),
     min(ratB), max(ratB), sum(1 for x in ratB if 0.80 <= x <= 1.25), len(ratB)))
P("- **P3 → %s**" % ("**的中**" if p3 else "**部分/外れ**"))
P()
# P4
pr, ac = [], []
for L in L_LIST:
    for h in H_LIST:
        pr.append(base["nreq"] * (h * min(h, L)) / 12.0)
        ac.append(A[(L, h)]["nreq"])
fac = [max(p / a, a / p) for p, a in zip(pr, ac)]
p4 = max(fac) <= 1.6
P("### P4 — N_req ∝ h·min(h,L)")
P()
P("- 予測/実測 の係数ずれ: 中央値 **%.2f×**・最大 **%.2f×**（閾 1.6: %s）"
  % (float(np.median(fac)), max(fac), p4))
P("- **P4 → %s**" % ("**的中**" if p4 else "**部分/外れ**"))
P()
# P5/P6
c288d = A[(288, 288)]
c288f = A[(1, 288)]
p5 = (not c288d["closed"]) and (c288d["nreq"] > 16.5)
p6 = c288f["closed"] and (c288f["nreq"] < 3.0)
P("### P5/P6（★再採点・c81 と反証レーンのどちらが正しいか）")
P()
P("| 族 | L | h | G [bp] | 最保守 se | 上限/門 | 判定 | N_req [年] | 現有 16.5 年で |")
P("|---|---|---|---|---|---|---|---|---|")
for lbl, r in [("遅い信号（対角 L=h・c65 TSMOM 型）", c288d),
               ("速い信号（L=1・反証レーン 腕 F 型）", c288f),
               ("中間（L=48 ≈ 4 h）", A[(48, 288)])]:
    P("| %s | %d | %d | %+.4f | %.4f | **%.2f×** | **%s** | **%.2f** | %s |"
      % (lbl, r["L"], r["h"], r["G"], r["se"], r["up"] / c_oos,
         "CLOSED" if r["closed"] else "UNDECIDED", r["nreq"],
         "足りる" if r["nreq"] <= 16.5 else "**足りない**"))
P()
P("- **P5 → %s**（対角 h=288: 上限/門 %.2f・N_req %.2f 年）"
  % ("**的中**" if p5 else "**外れ**", c288d["up"] / c_oos, c288d["nreq"]))
P("- **P6 → %s**（L=1 h=288: 上限/門 %.2f・N_req %.2f 年）"
  % ("**的中**" if p6 else "**外れ**", c288f["up"] / c_oos, c288f["nreq"]))
P()

# ---------------------------------------------------------------- §5 腕 C（s̄≠0）
P("## 5. 腕 C — 素の TSMOM（w = sign(trail(L))・脱平均なし）＝ s̄ ≠ 0 の台")
P()
P("| L | h | 外 n | **s̄** | G [bp] | se（腕 C） | se（腕 A 同セル） | se_C/se_A | 上限/門 | 判定 |")
P("|---|---|---|---|---|---|---|---|---|---|")
p7_sbar, p7_se = [], []
for L in (288, 1440):
    for h in (288, 1440):
        rc = cell(L, h, arm="C")
        ra = A[(L, h)]
        p7_sbar.append(abs(rc["sbar"]))
        p7_se.append(rc["se"] > ra["se"])
        P("| %d | %d | %d | **%+.4f** | %+.4f | %.4f | %.4f | **%.2f** | %.2f× | %s |"
          % (L, h, rc["n"], rc["sbar"], rc["G"], rc["se"], ra["se"], rc["se"] / ra["se"],
             rc["up"] / c_oos, "CLOSED" if rc["closed"] else "UNDECIDED"))
P()
p7 = (min(p7_sbar) >= 0.3) and all(p7_se)
P("- **P7 → %s**（min |s̄| = %.3f ≥0.3: %s ／ se_C > se_A: %d/%d）"
  % ("**的中**" if p7 else "**部分/外れ**", min(p7_sbar), min(p7_sbar) >= 0.3,
     sum(p7_se), len(p7_se)))
P()

# ---------------------------------------------------------------- §6 D2 近年窓
P("## 6. 補遺 D2 — 近年窓（2024-26H1）での同じ判定（反証レーンの最重大の反証 1 への応答）")
P()
P("| 窓 | 族 | L | h | n | G [bp] | se | 上限/門 | 判定 | N_req [年] |")
P("|---|---|---|---|---|---|---|---|---|---|")
d2 = {}
for wl, lo, hi in [("外 2021-26H1", OOS_START, 9999), ("近年 2024-26H1", 2024, 9999)]:
    for lbl, L in [("速い L=1", 1), ("遅い L=h", 288)]:
        r = cell(L, 288, arm="A", y_lo=lo, y_hi=hi)
        d2[(wl, L)] = r
        P("| %s | %s | %d | 288 | %d | %+.4f | %.4f | **%.2f×** | %s | %.2f |"
          % (wl, lbl, L, r["n"], r["G"], r["se"], r["up"] / c_oos,
             "CLOSED" if r["closed"] else "UNDECIDED", r["nreq"]))
P()

# ---------------------------------------------------------------- §7 SIGNAL 監査
sig_cells = [(L, h) for L in L_LIST for h in H_LIST if A[(L, h)]["signal"]]
p8 = len(sig_cells) == 0
P("## 7. P8 — SIGNAL 監査（優位の主張の有無）")
P()
P("- 腕 A 全 %d セルのうち G − 1.96·se > 門 となるセル: **%d 件**%s"
  % (len(A), len(sig_cells), ("（%s）" % sig_cells) if sig_cells else ""))
P("- G の範囲 **%+.4f〜%+.4f bp**（門 %.3f）・|t| 最大 **%.2f**"
  % (min(r["G"] for r in A.values()), max(r["G"] for r in A.values()), c_oos,
     max(abs(r["G"] / r["se"]) for r in A.values())))
P("- **P8 → %s**。本サイクルは**優位を 1 つも主張しない**（主張は分散の法則と再採点のみ）。"
  % ("**的中**" if p8 else "**外れ**"))
P()

# ---------------------------------------------------------------- §8 総括
P("## 8. 判定と採点")
P()
score = [("P1", p1_le and p1_fast and mono), ("P2", p2), ("P3", p3), ("P4", p4),
         ("P5", p5), ("P6", p6), ("P7", p7), ("P8", p8)]
for k, v in score:
    P("- **%s**: %s" % (k, "的中" if v else "外れ/部分"))
P()
P("- 的中 **%d / %d**" % (sum(1 for _, v in score if v), len(score)))
P("- **P9（失敗条件）: %s**"
  % ("**発火 → L 依存の説は誤り**" if not p1_le else "**不発 → L 依存の説は支持された**"))
P()
P("### c81 ③ / 反証レーンの N_req 表の統合（置き換え案）")
P()
P("| 地平 h | c81 ③（非重複・s̄≠0） | 反証 E 波（重複・L=1） | **本サイクル: L=h（遅い信号）** | **L=1（速い信号）** |")
P("|---|---|---|---|---|")
for h, c81v, refv in [(288, "266 年", "1.11 年"), (1440, "6651 年", "11.43 年")]:
    Ld = h if (h, h) in A else None
    slow = A[(h, h)]["nreq"] if (h, h) in A else float("nan")
    fast = A[(1, h)]["nreq"]
    P("| %d（%.1f h） | %s | %s | **%.2f 年** | **%.2f 年** |"
      % (h, h * 5 / 60.0, c81v, refv, slow, fast))
P()
P("## 9. 走行")
P()
P("- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8204・N_BOOT %d" % (time.time() - T0, N_BOOT))
lines[-1] = "- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8204・N_BOOT %d" \
            % (time.time() - T0, N_BOOT)

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
