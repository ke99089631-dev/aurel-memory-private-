# -*- coding: utf-8 -*-
"""
refute_c81 (A) — 標的: c81「地平の分解能フロンティア」(2026-12-03 12:50)
AUREL 反証レーン / 2026-12-03 / 補遺 C（文章でなくコードで壊す）

===============================================================================
標的の言明（壊しにいく順・情報価値の大きい順）
===============================================================================
M1 (c81 §9 棄却・永久): 「**naked な日次以上の地平の族**（日次モメンタム・日次平均回帰・
   週次レジーム）は、金 M5 16.5 年では**閉鎖も棄却もできない**。新しいサイクルを割くのは
   憲章 7 条に反する。『優位なし』と書くことすらできないと登記する。」
   ← 将来の探索を永久に止める言明。壊れたときの情報価値が最大なのでここを撃つ。
M2 (c81 ③): 「必要データ量は h² に比例。h=288 の閉鎖に 266 年・h=1440 に 6651 年
   ＝ 取得では永久に解けない。」
M3 (c81 §5(i)): 「h ≥ 48 の点推定は正（h=96 で +1.83 = 門の 2.27×）で事前固定 P5 は破れた。
   ただし判定不能領域の点推定なので信号として扱わない。」
M4 (c81 §5(ii) 未説明の残差): 「在で選んだ符号が外で保たれた率は 92%（11/12）。
   『符号は保たれるが上限が門に届かない』は c78 の『情報は実在するが経済的に空』と同型。」
M5 (c81 ②/§1-2): 「フロンティア h_max = 外 24 本／在 48 本・解析解 h* = 71.7 本。」

===============================================================================
私の反証仮説（機構・なぜ壊れると考えるか）
===============================================================================
**H-REF: c81 の長地平の行は『情報』を測っていない。金の無条件ドリフト（買い持ち）を測っている。**

c81 の腕は s[x] = sign(E_IS[R|x]) を在で固定し、外で G = mean(s[x_j]·R_j) を測る。
ここで R_j は h 本の**裸の**ブロック対数収益である。h が伸びると
  E[R|x] = h·μ + (状態の条件づけ効果)
の第1項（無条件ドリフト）が第2項を圧倒する。金は本データで 1096.07 → 4005.49
（log 1.296 / 16.5 年）の強い上昇トレンドを持つので、ある h から先は**3 状態すべてで
E_IS[R|x] > 0 になり、符号表が s ≡ +1 に退化する**。そのとき
  G(h) = mean(R_oos) = h·μ_oos  ＝ **買い持ちの収益そのもの**（状態の情報は 1 ビットも入らない）。
これは c81 の 3 つの観測を**1 つのスカラー（金のドリフト）で同時に説明**する:
  (a) G(h) が h とともに単調に正へ増大（+0.51 → +1.83 → +4.51 → +24.0 bp）
  (b) §5(ii) の「符号 92% 保持」（在も外もドリフトが正だから符号は保たれる。12 地平は独立でない）
  (c) §5(i) の「P5 破れ」（判定不能領域の謎の正バイアス）
→ もしそうなら M1/M2 は「**日次以上の地平の情報が測れない**」ではなく
  「**金の 5.5 年のドリフトが 1 スプレッドを超えるかを 5.5 年のデータで判定できない**」
  という**まったく別の（しかも自明な）言明**になる。前者は研究枝の永久棄却を正当化するが、
  後者は何も正当化しない。族（モメンタム/平均回帰/レジーム）の情報は、ドリフトを
  ヘッジした対比推定量で測れば**同じデータで判定できる**はずである。

===============================================================================
事前固定（走る前に書いた。V1..V9 を実測前に印字する）
===============================================================================
V1（対照・再現）: c81 §1-2 の数値を同一パイプラインで再現する。
   valid 1165690 本・σ1 = 6.19 bp 近傍・c_oos = 0.806 bp・
   h=288 で G = +4.5110 ± 3.0991 を **|差| ≤ 0.005 bp** で再現。← 外れたら以降は無効
V2（退化）: 符号表は長地平で退化する。**h ≥ 96 で |s̄| ≥ 0.9**（s̄ = 外の賭け加重平均符号）、
   **h ≥ 288 で s̄ = +1.000（完全退化＝買い持ち）**。
V3（ドリフト同定）: a-priori の見積り（金 OOS 1900→4005 ⇒ μ_oos ≈ 0.0193 bp/本）から
   h=288 で 5.6 bp・h=1440 で 27.8 bp を予測。c81 の報告値（+4.51 / +24.0）との比は
   **0.75〜1.25** に入り、ドリフト寄与率 share = s̄·R̄/G は **h ≥ 96 で ≥ 70%**。
V4（P5 の復活）: ドリフト中立の情報成分 G_info = mean((s_j − s̄)·R_j) は
   **全 h で |G_info| < c**（＝ c81 §5(i) の「P5 破れ」はドリフト人工物）。
V5（M1/M2 の破壊・本命）: 情報成分のフロンティア **h_max_info ≥ 96 本**
   （raw の 24 本の 4 倍以上）。h=288 の情報成分も **CLOSED**（上限 ≤ c）になる。
   → 「日次尺度は閉鎖できない」は偽。必要データ量も h² でなくなる。
V6（M4 の説明）: 「符号 92% 保持」はドリフトで説明される。**ドリフト中立**の状態別平均で
   在→外の符号一致率を測り直すと **≤ 70%**（12 地平・入れ子なので検定はしない）。
V7（補遺 C・コスト倍）: 門を 2c = 1.612 bp にしても **h_max_info ≥ 48 本**。
V8（D2・レジーム）: 近年窓（2024-2026H1）だけで評価すると raw G はさらに正へ（ドリフト加速）
   だが、G_info は **|G_info| < 2c** のまま（近年でも情報は空）。
V9（★私の攻撃が失敗する条件・事前に宣言）: h ≥ 288 で **|s̄| < 0.5 かつ share < 50%** なら
   H-REF は外れ。その場合 c81 の UNDECIDED は本物の『情報の判定不能』であり、M1/M2 は survived。
   また **G_info の上限が h=288 で門を超える**なら V5 は外れ（＝ c81 の h² 則は情報成分にも効く）。

===============================================================================
設計（c81 と同一の母数・同一の門・同一の符号表。変えるのは推定量だけ）
===============================================================================
- 母数: data/macro/XAU_m5_close.npz、ts 差 300 ∧ r≠0 の連鎖（c78/c79/c81 と同一）。
- 非重複 h 本ブロック・位相 0（c81 と同一。位相の抽選は別スクリプト B で撃つ）。
- 状態: 直前ブロック R の在固定三分位（k=1・3 状態）。符号表 s[x] = sign(E_IS[R|x])。
- 在 2010-2020 / 外 2021-2026H1。門 c = 0.16 USD ÷ 窓内価格中央値。
- raw 推定量（c81）     : G      = mean(s_j·R_j)
- 情報推定量（本反証）  : G_info = mean((s_j − s̄)·R_j) = Cov(s, R)
  ＝ 平均エクスポージャ s̄ を静的にヘッジした実装可能な腕。門は raw と同じ c を課す（保守）。
  se は sd((s_j − s̄)·R_j)/√n（s̄ の推定誤差は二次・注記する）。
- 先読み: 状態と符号表は在のみ。s̄ は外の実現値（ニューサンス・パラメータの除去）なので
  厳密な前向き版（s̄ を在で推定）も併記して両方報告する。
- 帰無（較正）: 無作為オフセットの巡回シフト。c81 候補 201 に従い **|o| ≤ 2 と n−|o| ≤ 2 の
  退化オフセットを除外**し、linspace の等間隔格子は使わない。

■ 安全
読取りと分析のみ。発注なし。本番ファイル非編集。執行機/ライブサーバ/schtask 非接触。
MT5 非接続。プロップ非接触。秘密の読取/出力なし。M5 scan なし（既存 npz のみ）。
書込は AUREL_RESEARCH/{scripts,data,findings} 配下のみ。
"""
import numpy as np
import os
import time

np.random.seed(8181)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "refute_c81_drift_contamination.md")

SPREAD_USD = 0.16
IS_END = 2020
OOS_START = 2021
H_LADDER = [1, 2, 3, 6, 12, 24, 48, 96, 144, 288, 576, 1440, 2880]
Z196 = 1.959964
MDE_K = 2.80
N_NULL = 300

lines = []
def P(s=""):
    print(s)
    lines.append(str(s))

P("# [REFUTE-A] c81 の長地平は『情報』でなく『金のドリフト』を測っている")
P()
P("走行: %s / seed 8181" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("## 0. 事前固定（実測前に印字・V1..V9）")
P()
for k, v in [
    ("V1", "対照: c81 §2 を再現（h=288 で G=+4.5110 ± 3.0991 を |差| ≤ 0.005 bp）"),
    ("V2", "符号表の退化: h ≥ 96 で |s̄| ≥ 0.9・h ≥ 288 で s̄ = +1.000（買い持ちに退化）"),
    ("V3", "ドリフト同定: a-priori μ_oos ≈ 0.0193 bp/本 → h=288 で 5.6・h=1440 で 27.8 bp。"
           "予測/報告 比 0.75〜1.25・share = s̄R̄/G ≥ 70%（h ≥ 96）"),
    ("V4", "P5 の復活: ドリフト中立 G_info は全 h で |G_info| < c"),
    ("V5", "★本命: h_max_info ≥ 96 本（raw 24 の 4 倍以上）・h=288 の情報成分も CLOSED"),
    ("V6", "M4 の説明: ドリフト中立の在→外 符号一致率 ≤ 70%（92% はドリフト由来）"),
    ("V7", "補遺 C: 門 2c でも h_max_info ≥ 48 本"),
    ("V8", "D2: 近年 2024-2026H1 評価でも |G_info| < 2c"),
    ("V9", "★失敗条件: h ≥ 288 で |s̄| < 0.5 かつ share < 50% なら H-REF は外れ／"
           "G_info の上限が h=288 で門を超えるなら V5 は外れ"),
]:
    P("- **%s**: %s" % (k, v))
P()

# ---------------------------------------------------------------- データ（c81 と同一）
d = np.load(NPZ)
ts = d["ts"].astype(np.int64)
close = d["close"].astype(np.float64)
r_all = np.diff(np.log(close))
dt_all = np.diff(ts)
ts_r = ts[1:]
px_r = close[1:]
valid = (dt_all == 300) & (r_all != 0.0)
rv = r_all[valid]
tsv = ts_r[valid]
pxv = px_r[valid]
yr = np.array([time.gmtime(t).tm_year for t in tsv], dtype=np.int32)
sig1 = rv.std(ddof=1) * 1e4
c_is = SPREAD_USD / np.median(pxv[yr <= IS_END]) * 1e4
c_oos = SPREAD_USD / np.median(pxv[yr >= OOS_START]) * 1e4

P("## 1. 母数の照合（c81 と同一であることの確認）")
P()
P("- npz 本数 %d / valid 連鎖 **%d 本 = %.2f%%** → c78/c81 の 1165690 と %s"
  % (ts.size, rv.size, 100.0 * rv.size / r_all.size,
     "**一致**" if rv.size == 1165690 else "**不一致**"))
P("- σ(1 本) = **%.4f bp**（c81 の h* 逆算値 6.192 と照合）" % sig1)
P("- 門 c: 在 **%.3f** / 外 **%.3f** bp（c81 の 1.219/0.806 と照合）" % (c_is, c_oos))
P("- 価格 %.2f → %.2f（log %.4f）。全 valid 本の μ = **%.5f bp/本**"
  % (close[0], close[-1], np.log(close[-1] / close[0]), rv.mean() * 1e4))
mu_oos = rv[yr >= OOS_START].mean() * 1e4
mu_is = rv[yr <= IS_END].mean() * 1e4
P("- **μ_oos = %.5f bp/本**（a-priori 見積り 0.0193 との比 %.3f）／μ_is = %.5f bp/本"
  % (mu_oos, mu_oos / 0.0193, mu_is))
P()


def build_blocks(h, phase=0):
    """非重複 h 本ブロック（c81 と同一・phase=0 が c81）。"""
    base = rv[phase:]
    tsb = tsv[phase:]
    nb = base.size // h
    R = base[: nb * h].reshape(nb, h).sum(axis=1) * 1e4
    t_end = tsb[: nb * h].reshape(nb, h)[:, -1]
    span = t_end - tsb[: nb * h].reshape(nb, h)[:, 0]
    y_end = np.array([time.gmtime(t).tm_year for t in t_end], dtype=np.int32)
    return R, t_end, y_end, span


def states_k1(R, is_mask):
    prev = np.empty_like(R)
    prev[0] = np.nan
    prev[1:] = R[:-1]
    ok = ~np.isnan(prev)
    q = np.quantile(prev[ok & is_mask], [1.0 / 3.0, 2.0 / 3.0])
    x = np.full(R.size, -1, dtype=np.int64)
    x[ok] = np.searchsorted(q, prev[ok], side="right")
    return x, ok, q


def sign_table(R, x, mi, nstate):
    sgn = np.zeros(nstate)
    mean_is = np.full(nstate, np.nan)
    n_is_s = np.zeros(nstate, dtype=np.int64)
    for s in range(nstate):
        sel = mi & (x == s)
        n = int(sel.sum())
        n_is_s[s] = n
        if n == 0:
            continue
        m = R[sel].mean()
        mean_is[s] = m
        sgn[s] = 1.0 if m > 0 else (-1.0 if m < 0 else 0.0)
    return sgn, mean_is, n_is_s


def null_sd(R, x, sgn, mo, nnull, kstate_lag=2):
    """無作為オフセットの巡回シフト。候補 201: 退化オフセット |o|<=k, n-|o|<=k を除外。"""
    xo = x[mo]
    Ro = R[mo]
    n = xo.size
    if n < 40:
        return np.nan, np.nan, 0
    lo, hi = kstate_lag + 1, n - kstate_lag - 1
    if hi <= lo:
        return np.nan, np.nan, 0
    offs = np.random.randint(lo, hi, size=min(nnull, max(hi - lo, 1)))
    out = np.empty(offs.size)
    for i, o in enumerate(offs):
        out[i] = (sgn[np.roll(xo, int(o))] * Ro).mean()
    return float(out.std(ddof=1)), float(out.mean()), offs.size


# ---------------------------------------------------------------- 本走: raw vs 情報成分
P("## 2. raw（c81）と ドリフト中立の情報成分 の対比（外 2021-2026H1・真 OOS）")
P()
P("G = mean(s·R)（c81） / G_info = mean((s − s̄)·R) = Cov(s,R)（平均エクスポージャを静的ヘッジ）")
P()
P("| h | 外 n | s̄ | 符号表 | **G (c81)** | se | 上限/c | 判定 | ドリフト s̄·R̄ | share | "
  "**G_info** | se_i | t_i | 上限_i/c | **判定_i** |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")

rows = []
for h in H_LADDER:
    R, t_end, y_end, span = build_blocks(h)
    if R.size < 40:
        continue
    is_mask = y_end <= IS_END
    oos_mask = y_end >= OOS_START
    x, ok, q = states_k1(R, is_mask)
    mi = ok & is_mask
    mo = ok & oos_mask
    sgn, mean_is, n_is_s = sign_table(R, x, mi, 3)

    s_j = sgn[x[mo]]
    R_j = R[mo]
    n_o = R_j.size
    # raw（c81 と同一）
    pay = s_j * R_j
    G = float(pay.mean())
    se = float(pay.std(ddof=1) / np.sqrt(n_o))
    upper = G + Z196 * se
    verd = "**CLOSED**" if upper <= c_oos else ("**SIGNAL**" if G - Z196 * se > c_oos else "UNDECIDED")
    # ドリフト分解
    sbar = float(s_j.mean())
    Rbar = float(R_j.mean())
    drift = sbar * Rbar
    share = drift / G if G != 0 else np.nan
    # 情報成分（静的ヘッジ）
    pay_i = (s_j - sbar) * R_j
    G_i = float(pay_i.mean())
    se_i = float(pay_i.std(ddof=1) / np.sqrt(n_o))
    up_i = G_i + Z196 * se_i
    verd_i = "**CLOSED**" if up_i <= c_oos else ("**SIGNAL**" if G_i - Z196 * se_i > c_oos else "UNDECIDED")
    # 厳密前向き版: s̄ を在で推定してヘッジ
    s_is = sgn[x[mi]]
    sbar_is = float(s_is.mean())
    pay_f = (s_j - sbar_is) * R_j
    G_f = float(pay_f.mean())
    se_f = float(pay_f.std(ddof=1) / np.sqrt(n_o))
    up_f = G_f + Z196 * se_f

    tbl = "".join("+" if v > 0 else ("-" if v < 0 else "0") for v in sgn)
    rows.append(dict(h=h, n_o=n_o, sbar=sbar, tbl=tbl, G=G, se=se, upper=upper, verd=verd,
                     drift=drift, share=share, G_i=G_i, se_i=se_i, up_i=up_i, verd_i=verd_i,
                     G_f=G_f, se_f=se_f, up_f=up_f, span=np.median(span) / 3600.0,
                     Rbar=Rbar, mean_is=mean_is, sgn=sgn.copy(), x=None))
    P("| %d | %d | %+.3f | `%s` | **%+.4f** | %.4f | %.2f× | %s | %+.4f | %s | **%+.4f** | %.4f | %+.2f | %.2f× | %s |"
      % (h, n_o, sbar, tbl, G, se, upper / c_oos, verd.replace("**", ""), drift,
         ("%.0f%%" % (100 * share)) if np.isfinite(share) else "n/a",
         G_i, se_i, G_i / se_i if se_i > 0 else np.nan, up_i / c_oos, verd_i))
P()
P("c（外）= **%.3f bp**。判定_i は情報成分（ドリフト中立）での CLOSED/UNDECIDED。" % c_oos)
P()

# ---------------------------------------------------------------- V1 対照
P("## 3. V1（対照・再現）")
P()
r288 = [r for r in rows if r["h"] == 288][0]
d288G = abs(r288["G"] - 4.5110)
d288se = abs(r288["se"] - 3.0991)
v1 = (d288G <= 0.005) and (d288se <= 0.005)
P("- h=288: G = **%+.4f**（c81 報告 +4.5110・|差| %.5f）／se = **%.4f**（報告 3.0991・|差| %.5f）"
  % (r288["G"], d288G, r288["se"], d288se))
P("- **V1 → %s**%s" % ("**的中（パイプライン一致・以降の比較は有効）**" if v1 else "**外れ**",
                        "" if v1 else "  ※不一致なら以降の数値は c81 と直接比較できない"))
P()

# ---------------------------------------------------------------- V2/V3 退化とドリフト
P("## 4. V2/V3 — 符号表の退化と ドリフト同定（H-REF の本体）")
P()
P("| h | 符号表 | s̄ | 在の状態別平均 E_IS[R|x] [bp] | h·μ_is | 外 R̄ | h·μ_oos | G | s̄·R̄ | share |")
P("|---|---|---|---|---|---|---|---|---|---|")
for r in rows:
    mi_s = " / ".join("%+.3f" % v if np.isfinite(v) else "nan" for v in r["mean_is"])
    P("| %d | `%s` | %+.3f | %s | %+.3f | %+.3f | %+.3f | %+.4f | %+.4f | %s |"
      % (r["h"], r["tbl"], r["sbar"], mi_s, r["h"] * mu_is, r["Rbar"], r["h"] * mu_oos,
         r["G"], r["drift"],
         ("%.0f%%" % (100 * r["share"])) if np.isfinite(r["share"]) else "n/a"))
P()
deg = [r for r in rows if abs(r["sbar"]) >= 0.9]
full = [r for r in rows if abs(r["sbar"]) >= 0.999]
v2a = all(abs(r["sbar"]) >= 0.9 for r in rows if r["h"] >= 96)
v2b = all(abs(r["sbar"]) >= 0.999 for r in rows if r["h"] >= 288)
P("- |s̄| ≥ 0.9 の h: %s / 完全退化（|s̄| = 1）の h: %s"
  % ([r["h"] for r in deg] or "なし", [r["h"] for r in full] or "なし"))
P("- **V2 → %s**（h ≥ 96 で |s̄| ≥ 0.9: %s ／ h ≥ 288 で完全退化: %s）"
  % ("**的中**" if (v2a and v2b) else "**部分/外れ**", v2a, v2b))
shares = [r["share"] for r in rows if r["h"] >= 96 and np.isfinite(r["share"])]
v3b = all(s >= 0.70 for s in shares)
pred288 = 288 * 0.0193
pred1440 = 1440 * 0.0193
g288 = [r["G"] for r in rows if r["h"] == 288][0]
g1440 = [r["G"] for r in rows if r["h"] == 1440]
g1440 = g1440[0] if g1440 else np.nan
P("- a-priori 予測 vs 実測: h=288 **%.2f / %.2f = %.3f**・h=1440 **%.2f / %.2f = %.3f**"
  % (pred288, g288, pred288 / g288, pred1440, g1440, pred1440 / g1440))
P("- h ≥ 96 の share: %s" % ", ".join("h=%d:%.0f%%" % (r["h"], 100 * r["share"])
                                      for r in rows if r["h"] >= 96))
P("- **V3 → %s**" % ("**的中**" if (v3b and 0.75 <= pred288 / g288 <= 1.25) else "**部分/外れ**"))
P()

# ---------------------------------------------------------------- V4/V5 フロンティア
P("## 5. V4/V5 — 情報成分のフロンティア（★ M1/M2 を壊すか）")
P()
closed_raw = [r["h"] for r in rows if r["verd"] == "**CLOSED**"]
closed_inf = [r["h"] for r in rows if r["verd_i"] == "**CLOSED**"]
h_max_raw = max(closed_raw) if closed_raw else None
h_max_inf = max(closed_inf) if closed_inf else None
P("| h | 実時間 | raw 上限/c | raw 判定 | info 上限/c | **info 判定** | info MDE/c | 前向きヘッジ 上限/c |")
P("|---|---|---|---|---|---|---|---|")
for r in rows:
    P("| %d | %.1f h | %.2f× | %s | **%.2f×** | %s | %.2f× | %.2f× |"
      % (r["h"], r["span"], r["upper"] / c_oos, r["verd"].replace("**", ""),
         r["up_i"] / c_oos, r["verd_i"].replace("**", ""),
         MDE_K * r["se_i"] / c_oos, r["up_f"] / c_oos))
P()
P("- raw の h_max = **%s 本**（c81 報告 24 本）／**情報成分の h_max = %s 本**"
  % (h_max_raw, h_max_inf))
v4 = all(abs(r["G_i"]) < c_oos for r in rows)
v5 = (h_max_inf is not None and h_max_inf >= 96)
c288 = [r for r in rows if r["h"] == 288][0]
v5b = c288["verd_i"] == "**CLOSED**"
P("- **V4 → %s**（全 h で |G_info| < c: %s・最大 |G_info|/c = %.2f×）"
  % ("**的中**" if v4 else "**外れ**", v4, max(abs(r["G_i"]) for r in rows) / c_oos))
P("- **V5 → %s**（h_max_info ≥ 96: %s ／ h=288 の情報成分 CLOSED: %s）"
  % ("**的中**" if (v5 and v5b) else "**部分/外れ**", v5, v5b))
P()
P("### 必要データ量の再計算（M2 の h² 則は情報成分にも効くか）")
P()
P("| h | raw se | info se | se 比 info/raw | raw N_req [年] | info N_req [年] |")
P("|---|---|---|---|---|---|")
bars_per_year = rv.size / ((tsv[-1] - tsv[0]) / (365.2425 * 86400.0))
for r in rows:
    # se(h) = k*h/sqrt(N) → N_req = (1.96*se*sqrt(N)/c)^2
    N_now = float((yr >= OOS_START).sum())
    f_raw = (Z196 * r["se"] / c_oos) ** 2 * N_now
    f_inf = (Z196 * r["se_i"] / c_oos) ** 2 * N_now
    P("| %d | %.4f | %.4f | %.3f | %.1f | **%.1f** |"
      % (r["h"], r["se"], r["se_i"], r["se_i"] / r["se"] if r["se"] else np.nan,
         f_raw / bars_per_year, f_inf / bars_per_year))
P()
P("（N_req = (1.96·se/c)²·N_oos ÷ %.0f 本/年。raw 列が c81 §1-4 の 266 年系列に対応）"
  % bars_per_year)
P()

# ---------------------------------------------------------------- V6 符号一致率
P("## 6. V6 — 「符号 92% 保持」(c81 §5(ii)) はドリフトで説明されるか")
P()
P("raw: s_IS[x] = sign(E_IS[R|x]) と s_OOS[x] = sign(E_OOS[R|x]) の一致率。")
P("info: 両窓で**窓内平均を引いた**状態別平均の符号の一致率（ドリフト中立）。")
P()
P("| h | raw 一致 /3 | info 一致 /3 | raw 在符号 | raw 外符号 | info 在符号 | info 外符号 |")
P("|---|---|---|---|---|---|---|")
agree_raw = agree_inf = tot = 0
for h in H_LADDER:
    R, t_end, y_end, span = build_blocks(h)
    if R.size < 200:
        continue
    is_mask = y_end <= IS_END
    oos_mask = y_end >= OOS_START
    x, ok, q = states_k1(R, is_mask)
    mi = ok & is_mask
    mo = ok & oos_mask
    mu_i = R[mi].mean()
    mu_o = R[mo].mean()
    ar = ai = 0
    sir = sor = sii = soi = ""
    for s in range(3):
        a = R[mi & (x == s)]
        b = R[mo & (x == s)]
        if a.size < 5 or b.size < 5:
            sir += "."; sor += "."; sii += "."; soi += "."
            continue
        r_i = np.sign(a.mean()); r_o = np.sign(b.mean())
        i_i = np.sign(a.mean() - mu_i); i_o = np.sign(b.mean() - mu_o)
        sir += "+" if r_i > 0 else "-"; sor += "+" if r_o > 0 else "-"
        sii += "+" if i_i > 0 else "-"; soi += "+" if i_o > 0 else "-"
        ar += int(r_i == r_o); ai += int(i_i == i_o)
    agree_raw += ar; agree_inf += ai; tot += 3
    P("| %d | %d/3 | %d/3 | `%s` | `%s` | `%s` | `%s` |" % (h, ar, ai, sir, sor, sii, soi))
P()
rate_raw = agree_raw / tot
rate_inf = agree_inf / tot
P("- 状態 x 単位の一致率: raw **%.1f%%** (%d/%d) / info **%.1f%%** (%d/%d)"
  % (100 * rate_raw, agree_raw, tot, 100 * rate_inf, agree_inf, tot))
P("- **V6 → %s**（info 一致率 ≤ 70%%: %s）"
  % ("**的中**" if rate_inf <= 0.70 else "**外れ**", rate_inf <= 0.70))
P()

# ---------------------------------------------------------------- V7 コスト倍
P("## 7. V7 — 補遺 C（コスト倍 2c = %.3f bp）" % (2 * c_oos))
P()
closed_raw2 = [r["h"] for r in rows if r["upper"] <= 2 * c_oos]
closed_inf2 = [r["h"] for r in rows if r["up_i"] <= 2 * c_oos]
P("- 2c での h_max: raw **%s 本** / info **%s 本**"
  % (max(closed_raw2) if closed_raw2 else None, max(closed_inf2) if closed_inf2 else None))
P("- 注: 門を**上げる**と閉鎖は**易しくなる**（補遺 C の『コスト倍』は優位主張を潰す向きの操作だが、")
P("  本サイクルの標的は『閉鎖不能』の主張なので、閉鎖を**難しくする**向き＝門を**半分**にする攻撃も併記する。")
closed_rawh = [r["h"] for r in rows if r["upper"] <= 0.5 * c_oos]
closed_infh = [r["h"] for r in rows if r["up_i"] <= 0.5 * c_oos]
P("- **門 0.5c（閉鎖を難しくする向き）での h_max: raw %s 本 / info %s 本**"
  % (max(closed_rawh) if closed_rawh else None, max(closed_infh) if closed_infh else None))
v7 = (max(closed_inf2) if closed_inf2 else 0) >= 48
P("- **V7 → %s**" % ("**的中**" if v7 else "**外れ**"))
P()

# ---------------------------------------------------------------- V8 近年レジーム
P("## 8. V8 — D2（近年窓 2024-2026H1 のみで評価・ドリフトが最も強い窓）")
P()
P("| h | 近年 n | 近年 R̄ | s̄ | raw G | se | G/c | **G_info** | se_i | 上限_i/c | 判定_i |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
v8ok = True
for h in H_LADDER:
    R, t_end, y_end, span = build_blocks(h)
    if R.size < 40:
        continue
    is_mask = y_end <= IS_END
    rec_mask = (y_end >= 2024)
    x, ok, q = states_k1(R, is_mask)
    mi = ok & is_mask
    mr = ok & rec_mask
    if mr.sum() < 30:
        continue
    sgn, mean_is, _ = sign_table(R, x, mi, 3)
    s_j = sgn[x[mr]]; R_j = R[mr]
    n = R_j.size
    pay = s_j * R_j
    G = float(pay.mean()); se = float(pay.std(ddof=1) / np.sqrt(n))
    sbar = float(s_j.mean())
    pay_i = (s_j - sbar) * R_j
    G_i = float(pay_i.mean()); se_i = float(pay_i.std(ddof=1) / np.sqrt(n))
    up_i = G_i + Z196 * se_i
    vi = "**CLOSED**" if up_i <= c_oos else "UNDECIDED"
    if abs(G_i) >= 2 * c_oos:
        v8ok = False
    P("| %d | %d | %+.3f | %+.3f | %+.4f | %.4f | %+.2f× | **%+.4f** | %.4f | %.2f× | %s |"
      % (h, n, R_j.mean(), sbar, G, se, G / c_oos, G_i, se_i, up_i / c_oos, vi.replace("**", "")))
P()
P("- **V8 → %s**（近年でも |G_info| < 2c）" % ("**的中**" if v8ok else "**外れ**"))
P()

# ---------------------------------------------------------------- 帰無較正
P("## 9. 情報成分の se は較正されているか（帰無・候補 201 準拠で退化オフセット除外）")
P()
P("| h | 外 n | 帰無 draw | 帰無 sd(G_raw) | 解析 se | 比 | 帰無 sd(G_info) | 解析 se_i | 比 |")
P("|---|---|---|---|---|---|---|---|---|")
for h in [12, 24, 48, 96, 288, 1440]:
    R, t_end, y_end, span = build_blocks(h)
    if R.size < 40:
        continue
    is_mask = y_end <= IS_END
    oos_mask = y_end >= OOS_START
    x, ok, q = states_k1(R, is_mask)
    mi = ok & is_mask
    mo = ok & oos_mask
    sgn, _, _ = sign_table(R, x, mi, 3)
    xo = x[mo]; Ro = R[mo]
    n = xo.size
    lo, hi = 3, n - 3
    offs = np.random.randint(lo, hi, size=min(N_NULL, max(hi - lo, 1)))
    gr = np.empty(offs.size); gi = np.empty(offs.size)
    for i, o in enumerate(offs):
        sj = sgn[np.roll(xo, int(o))]
        gr[i] = (sj * Ro).mean()
        gi[i] = ((sj - sj.mean()) * Ro).mean()
    rr = [r for r in rows if r["h"] == h][0]
    P("| %d | %d | %d | %.4f | %.4f | **%.2f** | %.4f | %.4f | **%.2f** |"
      % (h, n, offs.size, gr.std(ddof=1), rr["se"], gr.std(ddof=1) / rr["se"],
         gi.std(ddof=1), rr["se_i"], gi.std(ddof=1) / rr["se_i"] if rr["se_i"] else np.nan))
P()

P("## 10. 走行")
P()
P("- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8181")
lines[-1] = "- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8181" % (time.time() - T0)

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
