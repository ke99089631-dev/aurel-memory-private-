# -*- coding: utf-8 -*-
"""
c81b — 帰無の較正（状態の持続が誤差棒を決める）と、較正後のフロンティア
AUREL 研究レーン cycle81 第2波 / 2026-12-03

===============================================================================
事前固定（c81 の実測を見た後に立てた新しい問い。走る前に予測を印字する）
===============================================================================

■ なぜ第2波が必要か（c81 §4 の実測）
c81 は per-bet の解析 se（非重複ブロックの iid se）でフロンティアを出し h_max = 24 本と
したが、同時に印字した**巡回シフト帰無の sd が解析 se の 25.6 倍（h=1）**だった。
しかも比は h で単調に下がり（25.6 → 18.1 → 14.7 → 10.4 → 7.5 → 5.5 → 0.95 → ...）、
**sd_null / σ(h) は 0.0443 でほぼ一定**（n に依らない）＝ 長距離持続の署名。
→ 解析 se は誤差棒として小さすぎる可能性があり、**c81 の CLOSED 判定は全部やり直し**。

■ 機構の仮説
c81 の状態 X は「直前ブロック R の生の三分位」。金はボラのクラスタリングがあるので、
静かな時間は中央分位・荒い時間は両端分位に入る → **X はボラ・レジームの指示変数**になり、
符号表 f(x) ∈ {±1} が長距離持続する。すると
  Var_o[G] = (1/n²) ΣΣ ρ_f(j−k)·R_j R_k
の非対角項が落ちず、n を増やしても精度が上がらない。
c78 は |r| の EWMA（hl=288・1 本シフト）で割った z の三分位を使っており、
この正規化がボラ持続を状態から抜く。**だから c78 の解析 se は正しいはず**。

■ 仮説 H81b
解析 se の過小は「状態の持続」から来るので、**ボラ正規化した状態では帰無が較正され**、
c78/c79 の閉鎖は無傷。一方 c81 の生の状態で出した h_max = 24 本は大幅に縮む。

■ 予測（実測前・Q1..Q6）
Q1: 符号表系列 f(x_j) の lag-288（h=1 で 1 日相当）自己相関は、
    生の状態で **≥ +0.05**、正規化状態で **≤ 0.02**。
Q2: 正規化状態の 帰無 sd / 解析 se は **0.75〜1.33**（較正される）。
Q3: 正規化状態・h=1・k=1 の 真 OOS G は c78 の **+0.0370 bp** を ±0.010 bp で再現。
Q4: 正規化状態・帰無 sd 基準のフロンティア h_max は **12〜96 本**。
Q5: 生の状態・帰無 sd 基準のフロンティア h_max は **≤ 3 本**（c81 の 24 本から縮む）。
Q6: 生の状態の |f| 持続は「状態 = ボラ分位」から来るので、
    生の状態の **中央分位の占有率はボラ低位ほど高い**（単調・差 ≥ 10 pp）。

■ 反証条件
- 正規化状態でも sd_null/se ≥ 2 → **c78/c79 の閉鎖の誤差棒が過小**（レーンの旗艦成果への訂正）。
  この場合 c78 の上限 7.1% と c79 の同値性 Δ_equiv 0.10 bp は両方とも書き換えが必要。
- Q1 が外れ（生でも持続なし）→ 過小の原因は別（R 側の長距離依存）。

■ データ・安全
`data/macro/XAU_m5_close.npz` のみ（既存キャッシュ・M5 scan なし）。読取りと分析のみ。
"""
import numpy as np
import os
import time

np.random.seed(812)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "c81b_null_calibration_result.md")

SPREAD_USD = 0.16
IS_END = 2020
OOS_START = 2021
H_LADDER = [1, 2, 3, 6, 12, 24, 48, 96, 144, 288, 576, 1440]
N_SHIFT = 200
Z196 = 1.959964

lines = []
def P(s=""):
    print(s)
    lines.append(str(s))

P("# c81b — 帰無の較正（状態の持続が誤差棒を決める）と較正後のフロンティア")
P()
P("走行: %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("## 0. 事前固定（Q1..Q6・走る前）")
P()
for k, v in [
    ("Q1", "f(x) の lag-288 自己相関: 生 ≥ +0.05 / 正規化 ≤ 0.02"),
    ("Q2", "正規化状態の 帰無 sd / 解析 se が 0.75〜1.33"),
    ("Q3", "正規化・h=1・k=1 の 真 OOS G が c78 の +0.0370 bp を ±0.010 で再現"),
    ("Q4", "正規化・帰無 sd 基準の h_max が 12〜96 本"),
    ("Q5", "生・帰無 sd 基準の h_max が ≤ 3 本"),
    ("Q6", "生の状態の中央分位の占有はボラ低位ほど高い（差 ≥ 10 pp・単調）"),
]:
    P("- **%s**: %s" % (k, v))
P()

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
sig1 = rv.std(ddof=1) * 1e4
c_oos = SPREAD_USD / np.median(pxv[yr >= OOS_START]) * 1e4
P("- valid %d 本・σ1 %.4f bp・外 門 c = %.3f bp" % (rv.size, sig1, c_oos))
P()


def ewma(x, hl):
    """半減期 hl の EWMA（因果・shift なし）。"""
    lam = 0.5 ** (1.0 / hl)
    out = np.empty_like(x)
    acc = x[0]
    out[0] = acc
    for i in range(1, x.size):
        acc = lam * acc + (1.0 - lam) * x[i]
        out[i] = acc
    return out


def blocks(h):
    nb = rv.size // h
    R = rv[: nb * h].reshape(nb, h).sum(axis=1) * 1e4
    t_end = tsv[: nb * h].reshape(nb, h)[:, -1]
    y = np.array([time.gmtime(t).tm_year for t in t_end], dtype=np.int32)
    return R, y


def state_raw(R, is_mask):
    prev = np.full(R.size, np.nan); prev[1:] = R[:-1]
    ok = ~np.isnan(prev)
    q = np.quantile(prev[ok & is_mask], [1/3., 2/3.])
    x = np.full(R.size, -1, np.int64)
    x[ok] = np.searchsorted(q, prev[ok], side="right")
    return x, ok, None


def state_norm(R, is_mask, hl_bars=288.0, h=1):
    """c78 式: |R| の EWMA（1 ブロック シフト = 厳密に過去）で割った z の在固定三分位。"""
    hl = max(1.0, hl_bars / h)
    s = ewma(np.abs(R), hl)
    s_sh = np.full(R.size, np.nan); s_sh[1:] = s[:-1]      # j-1 までの情報
    prev = np.full(R.size, np.nan); prev[1:] = R[:-1]
    z = prev / s_sh
    ok = np.isfinite(z) & (s_sh > 0)
    # 最初の 3 半減期は EWMA が暖まっていないので落とす
    warm = int(min(R.size - 1, max(5, 3 * hl)))
    ok[:warm] = False
    q = np.quantile(z[ok & is_mask], [1/3., 2/3.])
    x = np.full(R.size, -1, np.int64)
    x[ok] = np.searchsorted(q, z[ok], side="right")
    return x, ok, z


def signtable(R, x, mi, ns=3):
    sgn = np.zeros(ns)
    for s in range(ns):
        sel = mi & (x == s)
        if sel.sum() == 0:
            continue
        m = R[sel].mean()
        sgn[s] = 1.0 if m > 0 else (-1.0 if m < 0 else 0.0)
    return sgn


def run(R, x, ok, is_mask, oos_mask, ns=3, nshift=N_SHIFT):
    mi = ok & is_mask
    mo = ok & oos_mask
    sgn = signtable(R, x, mi, ns)
    xo, Ro = x[mo], R[mo]
    pay = sgn[xo] * Ro
    G = float(pay.mean()); se = float(pay.std(ddof=1) / np.sqrt(pay.size))
    n = xo.size
    offs = np.unique(np.linspace(1, n - 1, min(nshift, max(n - 1, 1))).astype(int))
    nullv = np.array([(sgn[np.roll(xo, o)] * Ro).mean() for o in offs])
    f = sgn[xo]
    def ac(lag):
        if lag >= f.size:
            return np.nan
        a, b = f[:-lag], f[lag:]
        sa, sb = a.std(), b.std()
        return float(np.mean((a - a.mean()) * (b - b.mean())) / (sa * sb)) if sa > 0 and sb > 0 else np.nan
    return dict(G=G, se=se, n=n, null_sd=float(nullv.std(ddof=1)),
                null_mean=float(nullv.mean()), ac1=ac(1), ac288=ac(288), sgn=sgn.copy())


# ---------------------------------------------------- Q1 / Q6: 持続の機構
P("## 1. 持続の機構（Q1・Q6）— h=1 で生 vs 正規化")
P()
R1, y1 = blocks(1)
is1, oo1 = (y1 <= IS_END), (y1 >= OOS_START)
xr, okr, _ = state_raw(R1, is1)
xn, okn, zn = state_norm(R1, is1, 288.0, 1)
res_r = run(R1, xr, okr, is1, oo1)
res_n = run(R1, xn, okn, is1, oo1)
P("| 状態 | 符号表 | f(x) lag1 自己相関 | f(x) lag288 自己相関 | 外 n |")
P("|---|---|---|---|---|")
P("| 生 三分位（c81） | %s | %+.4f | **%+.4f** | %d |"
  % (res_r["sgn"].tolist(), res_r["ac1"], res_r["ac288"], res_r["n"]))
P("| ボラ正規化 三分位（c78 式） | %s | %+.4f | **%+.4f** | %d |"
  % (res_n["sgn"].tolist(), res_n["ac1"], res_n["ac288"], res_n["n"]))
q1ok = (res_r["ac288"] >= 0.05) and (abs(res_n["ac288"]) <= 0.02)
P()
P("- **Q1**: 生 lag288 = %+.4f（≥ +0.05 か）／正規化 lag288 = %+.4f（≤ 0.02 か） → %s"
  % (res_r["ac288"], res_n["ac288"], "**的中**" if q1ok else "**外れ**"))
P()
# Q6: 生の中央分位の占有をボラ分位別に
s_abs = ewma(np.abs(R1), 288.0)
s_sh = np.full(R1.size, np.nan); s_sh[1:] = s_abs[:-1]
mv = okr & np.isfinite(s_sh)
vq = np.quantile(s_sh[mv], [0.2, 0.4, 0.6, 0.8])
bins = np.searchsorted(vq, s_sh[mv], side="right")
mid_occ = []
for b in range(5):
    sel = bins == b
    mid_occ.append(100.0 * (xr[mv][sel] == 1).mean())
P("| ボラ五分位（EWMA\\|R\\|・低→高） | 1 | 2 | 3 | 4 | 5 |")
P("|---|---|---|---|---|---|")
P("| 生の状態が中央分位である率 [%%] | %.1f | %.1f | %.1f | %.1f | %.1f |" % tuple(mid_occ))
mono = all(mid_occ[i] >= mid_occ[i + 1] for i in range(4))
q6ok = mono and (mid_occ[0] - mid_occ[-1] >= 10.0)
P()
P("- **Q6**: 単調減少 %s・差 %.1f pp → %s（＝生の状態は実質ボラ・レジームの指示変数）"
  % (mono, mid_occ[0] - mid_occ[-1], "**的中**" if q6ok else "**外れ**"))
P()

# ---------------------------------------------------- Q2/Q3: 較正と c78 再現
P("## 2. 帰無の較正（Q2）と c78 の再現（Q3）")
P()
P("| 状態 | h | 外 G [bp] | 解析 se | 帰無 sd | **sd/se** | 帰無 平均 |")
P("|---|---|---|---|---|---|---|")
for nm, res in [("生", res_r), ("正規化", res_n)]:
    P("| %s | 1 | %+.4f | %.4f | %.4f | **%.2f** | %+.4f |"
      % (nm, res["G"], res["se"], res["null_sd"], res["null_sd"] / res["se"], res["null_mean"]))
P()
P("- **Q3**: 正規化・h=1・k=1 の 真 OOS G = **%+.4f bp** vs c78 報告 +0.0370 → %s"
  % (res_n["G"], "**的中**" if abs(res_n["G"] - 0.0370) <= 0.010 else "**外れ（差 %+.4f）**" % (res_n["G"] - 0.0370)))
P()

# ---------------------------------------------------- フロンティア（両状態・帰無 sd 基準）
P("## 3. 較正後のフロンティア（Q2・Q4・Q5）")
P()
P("誤差棒に**帰無 sd**（巡回シフト・候補 178）を使い直した上限 = G + 1.96·sd_null。")
P()
P("| h | 実時間 | 外 n | 生 G | 生 sd_null | 生 sd/se | 生 上限/c | 生 判定 | 正規 G | 正規 sd_null | 正規 sd/se | 正規 上限/c | 正規 判定 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
hmax_raw, hmax_norm = None, None
cal_norm = []
rows = []
for h in H_LADDER:
    R, y = blocks(h)
    if R.size < 60:
        continue
    im, om = (y <= IS_END), (y >= OOS_START)
    xr_, okr_, _ = state_raw(R, im)
    xn_, okn_, _ = state_norm(R, im, 288.0, h)
    a = run(R, xr_, okr_, im, om)
    b = run(R, xn_, okn_, im, om)
    ua = a["G"] + Z196 * a["null_sd"]
    ub = b["G"] + Z196 * b["null_sd"]
    va = "**CLOSED**" if ua <= c_oos else "UNDECIDED"
    vb = "**CLOSED**" if ub <= c_oos else "UNDECIDED"
    if ua <= c_oos:
        hmax_raw = h
    if ub <= c_oos:
        hmax_norm = h
    cal_norm.append(b["null_sd"] / b["se"])
    rows.append((h, a, b, ua, ub, va, vb))
    P("| %d | %.1f h | %d | %+.4f | %.4f | %.2f | %.2f× | %s | %+.4f | %.4f | %.2f | %.2f× | %s |"
      % (h, h * 5.0 / 60.0, b["n"], a["G"], a["null_sd"], a["null_sd"] / a["se"], ua / c_oos, va,
         b["G"], b["null_sd"], b["null_sd"] / b["se"], ub / c_oos, vb))
P()
P("- **Q2**: 正規化状態の sd/se の範囲 [%.2f, %.2f] → %s"
  % (min(cal_norm), max(cal_norm),
     "**的中**（較正されている）" if all(0.75 <= v <= 1.33 for v in cal_norm) else "**外れ**"))
P("- **Q4**: 正規化・帰無 sd 基準の h_max = **%s 本**（≈ %.1f 時間） → %s"
  % (hmax_norm, (hmax_norm or 0) * 5.0 / 60.0,
     "**的中**" if (hmax_norm is not None and 12 <= hmax_norm <= 96) else "**外れ**"))
P("- **Q5**: 生・帰無 sd 基準の h_max = **%s 本**（c81 の解析 se 基準 24 本から） → %s"
  % (hmax_raw, "**的中**" if (hmax_raw is not None and hmax_raw <= 3) else "**外れ**"))
P()

# ---------------------------------------------------- c78/c79 への含意
P("## 4. c78／c79 への含意（旗艦成果は無傷か）")
P()
up78 = res_n["G"] + Z196 * res_n["null_sd"]
P("- c78 の閉鎖（h=1・自己パターン）を**帰無 sd で測り直した上限** = %+.4f + 1.96×%.4f = **%+.4f bp = 門の %.1f%%**"
  % (res_n["G"], res_n["null_sd"], up78, 100.0 * up78 / c_oos))
P("  - c78 報告の 95%% 上限 = 門の **7.1%%**。→ %s"
  % ("**無傷（どちらも門の 1/10 以下）**" if up78 / c_oos <= 0.10 else
     "**訂正が必要（上限が %.1f%% へ拡大）**" % (100.0 * up78 / c_oos)))
P("- 生の状態（c81）での上限 = %+.4f bp = 門の %.1f%% → %s"
  % (res_r["G"] + Z196 * res_r["null_sd"], 100.0 * (res_r["G"] + Z196 * res_r["null_sd"]) / c_oos,
     "閉鎖" if (res_r["G"] + Z196 * res_r["null_sd"]) <= c_oos else "**判定不能**"))
P()

# ---------------------------------------------------- 陽性対照（候補 198 準拠）
P("## 5. 陽性対照（注入後のデータから帰無を再生成・候補 198）")
P()
P("| 状態 | h | 注入 δ=0.25c | G(注入後) | 帰無 sd(注入後) | z = G/sd_null | 検出(z≥1.96) |")
P("|---|---|---|---|---|---|---|")
for h in [1, 3, 12, 24, 48, 96]:
    R, y = blocks(h)
    im, om = (y <= IS_END), (y >= OOS_START)
    for nm, fn in [("生", state_raw), ("正規化", state_norm)]:
        if nm == "生":
            xx, okk, _ = state_raw(R, im)
        else:
            xx, okk, _ = state_norm(R, im, 288.0, h)
        dlt = 0.25 * c_oos
        par = np.where((xx % 2) == 0, 1.0, -1.0)
        Rw = R + dlt * par
        res = run(Rw, xx, okk, im, om, nshift=120)
        z = res["G"] / res["null_sd"] if res["null_sd"] > 0 else np.nan
        P("| %s | %d | %.4f | %+.4f | %.4f | %+.2f | %s |"
          % (nm, h, dlt, res["G"], res["null_sd"], z, "**YES**" if z >= Z196 else "no"))
P()
P("## 6. 走行")
P()
P("- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 812" % (time.time() - T0))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
