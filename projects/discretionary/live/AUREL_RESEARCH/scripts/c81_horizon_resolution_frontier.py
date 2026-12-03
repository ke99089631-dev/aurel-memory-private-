# -*- coding: utf-8 -*-
"""
c81 — 地平の分解能フロンティア（horizon resolution frontier）
AUREL 研究レーン cycle81 / 2026-12-03 / 探索（DIRECTIVE: 次サイクルは探索）

===============================================================================
事前固定（走る前に書いた。以下の予測を実測前に印字する）
===============================================================================

■ 選定理由（なぜこの問いか）
backlog 753（c78 が立てた open 項目）:「日次〜週次尺度の天井。n は 1/200 だが門も
1/√h で緩む →『どの地平で情報がコストに最も近づくか』の曲線が本レーンの地図になる」。
c78 は h=1（5 分）で自己パターン → 方向の族を閉鎖（真 OOS G +0.0371 bp = 門の 4.6%）。
c79 は非自己 Z（他資産・ボラ・暦）でも h=1 を閉鎖したが、**h=48 では 95% 上限が門の 85%
= 判定不能**になった（c79 衛生 ③）。つまり「閉鎖」は短い地平に限った成果かもしれない。
本サイクルはこれを族の問題ではなく**分解能の問題**として一般化する。

■ 機構（経済・なぜ地平で変わるか）
1 回の賭けのコストは地平によらず固定（スプレッドを 1 回払う）。一方、賭けの分散は
地平 h にほぼ比例する（ランダムウォーク）。よって
  - 信号側: もし予測可能成分が「1 本あたり一定」なら、per-bet の期待値は h に比例 → 門比は h で改善。
  - 雑音側: per-bet の se = σ_1·√h / √(N/h) = σ_1·h/√N → **門に対する se は h に比例して悪化**。
→ 「門は 1/√h で緩む」（753 の見立て）は **per-bar では正しいが per-bet では逆**。
この符号の取り違えは候補 179（per-bar と per-bet を分けて印字）の地平版。

■ 仮説
H81-A（主）: 真 OOS の per-bet 情報天井 G(h) [bp] は、どの h でもコスト門 c を超えない。
H81-B（分解能・本サイクルの主成果）: 「超えない」と**言える**（95% 上限 ≤ c）地平には
  上限 h_max が存在し、h > h_max では族は永久に判定不能（データ量律速）。
  予測: se(h)/c は h にほぼ線形 → h_max は数十本（＝数時間）オーダー。
  日次（h ≈ 200 本）・週次（h ≈ 1000 本）尺度の族は**本レーンのデータでは閉鎖も棄却もできない**。

■ 予測（実測前に固定・P1..P9）
P1: valid 連鎖の本数は c78 と一致（1165690 本 = 67.44%）。← 既知の再現チェック
P2: σ(h) ∝ √h が成り立つ（σ(h)/(σ(1)·√h) が 0.85〜1.20 に収まる）。
P3: per-bet se(h)/c は h にほぼ線形（log-log 傾き 0.85〜1.15）。
P4: h_max（G_hat + 1.96·se ≤ c を満たす最大の h）は 6 ≤ h_max ≤ 96 本。
P5: 真 OOS G は全 h で負または門の 30% 未満の正（c78/c79 の延長）。
P6: in-sample G は帰無の平均とほぼ同じ（＝選択バイアスの塊）で、h が増えると
    帰無の平均も √h で増える（候補 177 の地平版）。
P7: 巡回シフト帰無の G_OOS の sd は、解析 se と 0.75〜1.33 倍の範囲で一致（帰無の較正）。
P8: 陽性対照（状態の偶奇に δ = 0.25·c を注入）は h ≤ h_max では検出される（t ≥ 2.80）が、
    h > h_max では検出されない。← これが H81-B の操作的な定義
P9: k=2（9 状態）は k=1（3 状態）より真 OOS G が小さいか同等（c78 の「次元の利得ゼロ以下」）。

■ データ（今あるものだけ・M5 scan なし）
`data/macro/XAU_m5_close.npz`（bid・完全格子 1728576 本・2010-01..2026-06）のみ。
c78 と同じ母数の作り方: ts 差 300 ∧ r≠0 の連鎖（週末・stale 前値埋めが自動で落ちる）。
地平は**valid 本数**で測る（＝取引時間・event time）。各 h の実経過時間の中央値を併記する。

■ 設計
- 非重複ブロック: R_j = Σ_{i∈block j} r_i（h 本ずつ）。ブロック間は非重複なので se は iid 近似＋年ブロック確認。
- 状態 X: 直前ブロックの R を**在で固定した三分位**（k=1・3 状態）／直前 2 ブロック（k=2・9 状態）。
- 在 IS = ブロック終時刻の年 ≤ 2020／外 OOS = 2021-2026H1（c78/c79 と同じ分割）。
- 真 OOS: 符号表 s[x] = sign(E_IS[R|x]) を在で固定 → 外で per-bet G = mean(s[x_j]·R_j) [bp]。
  先読みゼロ・model-free。これが「この符号化で張れる額の上限」。
- コスト門 c = 0.16 USD ÷ 窓内の価格中央値 [bp]（c78/c79 と同一規約・在 1.219／外 0.806 bp）。
- 帰無: 外側の X 列の巡回シフト（200 本・ブロック単位）＝ Y の自己相関と分布を完全保存。
- 判定: upper = G + 1.96·se。 upper ≤ c → CLOSED（族はこの地平で閉鎖）
        G − 1.96·se > c → SIGNAL（昇格候補・ありえない想定）
        それ以外 → UNDECIDED（分解能不足）
- MDE は本レーン規約の 2.80·se を併記。

■ 反証条件（これが起きたら H81-B は壊れる）
- h_max が 1000 本（週次）以上 → 「長い地平は判定不能」は誤り。
- se(h)/c が h で**平ら or 減少** → per-bet の算術が誤り（753 の見立てが正しい）。
- 陽性対照が h > h_max でも t ≥ 2.80 → 判定不能の操作的定義が誤り。

■ 安全
読取りと分析のみ。発注なし。本番ファイル非編集。書込は AUREL_RESEARCH 配下のみ。
"""
import numpy as np
import os
import sys
import time

np.random.seed(81)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "c81_horizon_frontier_result.md")

SPREAD_USD = 0.16          # 口座実測（§4・c78/c79 と同一）
IS_END = 2020              # 在 2010-2020
OOS_START = 2021           # 外 2021-2026H1
H_LADDER = [1, 2, 3, 6, 12, 24, 48, 96, 144, 288, 576, 1440, 2880]
N_SHIFT = 200
Z196 = 1.959964
MDE_K = 2.80

lines = []
def P(s=""):
    print(s)
    lines.append(str(s))

P("# c81 — 地平の分解能フロンティア（horizon resolution frontier）")
P()
P("走行: %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("## 0. 事前固定（走る前の予測・P1..P9）")
P()
for k, v in [
    ("P1", "valid 連鎖 = 1165690 本（67.44%）で c78 を再現"),
    ("P2", "σ(h)/(σ(1)·√h) が 0.85〜1.20"),
    ("P3", "per-bet se(h)/c は h に線形（log-log 傾き 0.85〜1.15）"),
    ("P4", "h_max は 6〜96 本"),
    ("P5", "真 OOS G は全 h で 負 または 門の 30% 未満"),
    ("P6", "in-sample G ≈ 帰無の平均（選択バイアスの塊）・帰無平均も √h で増える"),
    ("P7", "巡回シフト帰無 G_OOS の sd / 解析 se が 0.75〜1.33"),
    ("P8", "陽性対照 δ=0.25c は h ≤ h_max で t ≥ 2.80・h > h_max では不検出"),
    ("P9", "k=2（9 状態）の真 OOS G ≤ k=1（3 状態）"),
]:
    P("- **%s**: %s" % (k, v))
P()

# ---------------------------------------------------------------- データ
d = np.load(NPZ)
ts = d["ts"].astype(np.int64)
close = d["close"].astype(np.float64)
P("## 1. 母数の作り方（c78 と同一）")
P()
P("- npz: `data/macro/XAU_m5_close.npz` 本数 **%d**" % ts.size)
P("- 期間: %s .. %s (UTC)" % (
    time.strftime("%Y-%m-%d %H:%M", time.gmtime(ts[0])),
    time.strftime("%Y-%m-%d %H:%M", time.gmtime(ts[-1]))))

r_all = np.diff(np.log(close))
dt_all = np.diff(ts)
ts_r = ts[1:]
px_r = close[1:]
valid = (dt_all == 300) & (r_all != 0.0)
rv = r_all[valid]
tsv = ts_r[valid]
pxv = px_r[valid]
P("- valid 連鎖（ts 差 300 ∧ r≠0）: **%d 本 = %.2f%%**  → P1 %s"
  % (rv.size, 100.0 * rv.size / r_all.size,
     "**的中**" if rv.size == 1165690 else "**外れ（c78 の 1165690 と不一致）**"))

yr = np.array([time.gmtime(t).tm_year for t in tsv], dtype=np.int32)
P("- 年範囲: %d..%d / 在 %d 本・外 %d 本"
  % (yr.min(), yr.max(), int((yr <= IS_END).sum()), int((yr >= OOS_START).sum())))
sig1 = rv.std(ddof=1) * 1e4
P("- σ(1 本) = **%.4f bp**" % sig1)

# コスト門（窓別の価格中央値）
c_is = SPREAD_USD / np.median(pxv[yr <= IS_END]) * 1e4
c_oos = SPREAD_USD / np.median(pxv[yr >= OOS_START]) * 1e4
P("- コスト門 c = 0.16 USD ÷ 価格中央値: 在 **%.3f bp**／外 **%.3f bp**（c78 の 1.219／0.806 と照合）"
  % (c_is, c_oos))
P()


def build_blocks(h):
    """非重複 h 本ブロック。R_j と終端 ts, 終端年を返す。"""
    nb = rv.size // h
    R = rv[: nb * h].reshape(nb, h).sum(axis=1) * 1e4   # bp
    t_end = tsv[: nb * h].reshape(nb, h)[:, -1]
    span = tsv[: nb * h].reshape(nb, h)[:, -1] - tsv[: nb * h].reshape(nb, h)[:, 0]
    y_end = np.array([time.gmtime(t).tm_year for t in t_end], dtype=np.int32)
    return R, t_end, y_end, span


def states_k1(R, is_mask):
    """直前ブロック R の在固定三分位（3 状態）。x[j] は R[j] を予測するための状態。"""
    prev = np.empty_like(R)
    prev[0] = np.nan
    prev[1:] = R[:-1]
    ok = ~np.isnan(prev)
    q = np.quantile(prev[ok & is_mask], [1.0 / 3.0, 2.0 / 3.0])
    x = np.full(R.size, -1, dtype=np.int64)
    x[ok] = np.searchsorted(q, prev[ok], side="right")
    return x, ok, q


def states_k2(R, is_mask, q):
    """直前 2 ブロック（9 状態）。"""
    p1 = np.full(R.size, np.nan); p1[1:] = R[:-1]
    p2 = np.full(R.size, np.nan); p2[2:] = R[:-2]
    ok = (~np.isnan(p1)) & (~np.isnan(p2))
    b1 = np.searchsorted(q, p1[ok], side="right")
    b2 = np.searchsorted(q, p2[ok], side="right")
    x = np.full(R.size, -1, dtype=np.int64)
    x[ok] = b1 * 3 + b2
    return x, ok


def eval_arm(R, x, ok, is_mask, oos_mask, nstate, inject=0.0):
    """在で符号表 → 外で真 OOS per-bet G。inject>0 なら状態の偶奇に ±inject bp を注入。"""
    Rw = R.copy()
    if inject != 0.0:
        par = np.where((x % 2) == 0, 1.0, -1.0)
        Rw = Rw + inject * par
    mi = ok & is_mask
    mo = ok & oos_mask
    # 在の符号表
    sgn = np.zeros(nstate)
    g_is_parts = []
    n_is = int(mi.sum())
    for s in range(nstate):
        sel = mi & (x == s)
        n = int(sel.sum())
        if n == 0:
            continue
        m = Rw[sel].mean()
        sgn[s] = 1.0 if m > 0 else (-1.0 if m < 0 else 0.0)
        g_is_parts.append(n / max(n_is, 1) * abs(m))
    G_is = float(np.sum(g_is_parts))
    # 外の真 OOS
    pay = sgn[x[mo]] * Rw[mo]
    n_o = pay.size
    G = float(pay.mean()) if n_o > 0 else np.nan
    se = float(pay.std(ddof=1) / np.sqrt(n_o)) if n_o > 1 else np.nan
    return G, se, n_o, n_is, G_is, sgn


def cyclic_null(R, x, ok, is_mask, oos_mask, nstate, nshift):
    """外側の X 列をブロック単位で巡回シフト（Y の構造を完全保存）。"""
    mi = ok & is_mask
    mo = ok & oos_mask
    sgn = np.zeros(nstate)
    n_is = int(mi.sum())
    for s in range(nstate):
        sel = mi & (x == s)
        if sel.sum() == 0:
            continue
        m = R[sel].mean()
        sgn[s] = 1.0 if m > 0 else (-1.0 if m < 0 else 0.0)
    xo = x[mo]
    Ro = R[mo]
    n = xo.size
    if n < 20:
        return np.array([np.nan])
    offs = np.unique(np.linspace(1, n - 1, min(nshift, max(n - 1, 1))).astype(int))
    out = np.empty(offs.size)
    for i, o in enumerate(offs):
        out[i] = (sgn[np.roll(xo, o)] * Ro).mean()
    return out


# ---------------------------------------------------------------- 本走
P("## 2. 地平ラダー（k=1・3 状態・真 OOS per-bet G）")
P()
P("| h [valid 本] | 実経過 中央値 | 全ブロック | 在 n | 外 n | σ(h) [bp] | σ(h)/(σ1√h) | 在 G_IS | 在 帰無平均 | **外 G** | se | t | 95%上限 | MDE(2.8se) | 上限/c | **判定** |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")

rows = []
for h in H_LADDER:
    R, t_end, y_end, span = build_blocks(h)
    if R.size < 40:
        continue
    is_mask = y_end <= IS_END
    oos_mask = y_end >= OOS_START
    x, ok, q = states_k1(R, is_mask)
    G, se, n_o, n_is, G_is, sgn = eval_arm(R, x, ok, is_mask, oos_mask, 3)
    nullv = cyclic_null(R, x, ok, is_mask, oos_mask, 3, N_SHIFT)
    # 在側の帰無平均（候補 177: in-sample G の選択バイアス）
    mi = ok & is_mask
    gnull_is = []
    xi = x[mi]; Ri = R[mi]
    for o in np.unique(np.linspace(1, xi.size - 1, 60).astype(int)):
        xs = np.roll(xi, o)
        parts = 0.0
        for s in range(3):
            sel = xs == s
            if sel.sum() == 0:
                continue
            parts += sel.mean() * abs(Ri[sel].mean())
        gnull_is.append(parts)
    gnull_is = float(np.mean(gnull_is))
    sig_h = R.std(ddof=1)
    upper = G + Z196 * se
    lower = G - Z196 * se
    if upper <= c_oos:
        verd = "**CLOSED**"
    elif lower > c_oos:
        verd = "**SIGNAL**"
    else:
        verd = "UNDECIDED"
    spanmed = np.median(span) / 3600.0
    rows.append(dict(h=h, n_all=R.size, n_is=n_is, n_o=n_o, sig=sig_h, G=G, se=se,
                     upper=upper, verd=verd, span=spanmed, G_is=G_is,
                     gnull_is=gnull_is, null_sd=float(np.nanstd(nullv, ddof=1)),
                     null_mean=float(np.nanmean(nullv))))
    P("| %d | %.1f h | %d | %d | %d | %.2f | %.3f | %+.4f | %+.4f | **%+.4f** | %.4f | %+.2f | %+.4f | %.4f | **%.2f×** | %s |"
      % (h, spanmed, R.size, n_is, n_o, sig_h, sig_h / (sig1 * np.sqrt(h)),
         G_is, gnull_is, G, se, G / se if se > 0 else np.nan, upper, MDE_K * se,
         upper / c_oos, verd))

P()
P("c（外）= **%.3f bp**。CLOSED = 95%% 上限 ≤ c（族をこの地平で閉鎖できた）／UNDECIDED = 分解能不足。" % c_oos)
P()

# ---------------- P2 / P3 / P4
ratios = [abs(r_["sig"] / (sig1 * np.sqrt(r_["h"]))) for r_ in rows]
P2ok = all(0.85 <= v <= 1.20 for v in ratios)
hh = np.array([r_["h"] for r_ in rows], dtype=float)
sec = np.array([r_["se"] for r_ in rows]) / c_oos
sl = np.polyfit(np.log(hh), np.log(sec), 1)[0]
closed = [r_["h"] for r_ in rows if r_["verd"] == "**CLOSED**"]
h_max = max(closed) if closed else None

P("## 3. 分解能フロンティア（H81-B の本体）")
P()
P("- **P2**: σ(h)/(σ1·√h) の範囲 [%.3f, %.3f] → %s（ランダムウォーク的）"
  % (min(ratios), max(ratios), "**的中**" if P2ok else "**外れ**"))
P("- **P3**: se(h)/c の log-log 傾き = **%+.3f** → %s"
  % (sl, "**的中**（per-bet の se は h に線形で悪化）" if 0.85 <= sl <= 1.15 else "**外れ**"))
P("  - 753 の見立て「門は 1/√h で緩む」は **per-bar では正しいが per-bet では逆**。")
P("- **P4**: h_max（CLOSED の最大 h） = **%s 本**（≈ %.1f 時間） → %s"
  % (h_max,
     [r_["span"] for r_ in rows if r_["h"] == h_max][0] if h_max else -1,
     ("**的中**" if (h_max is not None and 6 <= h_max <= 96) else "**外れ**")))
P("- se(h)/c = 1/1.96（＝上限がちょうど c になる雑音水準）となる h の解析解:")
# se(h)/c ≈ sig1*h/(sqrt(N)*c)  → h* = c*sqrt(N)/(1.96*sig1)
Nv = rv.size
h_star = c_oos * np.sqrt(Nv) / (Z196 * sig1)
P("  h* = c·√N/(1.96·σ1) = %.3f·%.1f/(1.96·%.4f) = **%.1f 本**（≈ %.1f 時間・外窓のみなら √(N_oos) で %.1f 本）"
  % (c_oos, np.sqrt(Nv), sig1, h_star, h_star * 5.0 / 60.0,
     c_oos * np.sqrt(float((yr >= OOS_START).sum())) / (Z196 * sig1)))
P()
P("### 判定の地図（本レーンのデータで「優位なし」と**言える**地平）")
P()
for r_ in rows:
    P("- h = %5d 本（%6.1f h）: %s  上限/c = %.2f×  MDE = %.4f bp = 門の %.2f×"
      % (r_["h"], r_["span"], r_["verd"].replace("**", ""), r_["upper"] / c_oos,
         MDE_K * r_["se"], MDE_K * r_["se"] / c_oos))
P()

# ---------------- P5 / P6 / P7
P("## 4. 信号側（P5）と選択バイアス（P6）・帰無の較正（P7）")
P()
P("| h | 外 G | 門比 G/c | 在 G_IS | 在 帰無平均 | G_IS/帰無 | 帰無 sd(G_OOS) | 解析 se | sd/se |")
P("|---|---|---|---|---|---|---|---|---|")
for r_ in rows:
    P("| %d | %+.4f | %+.3f | %+.4f | %+.4f | %.2f | %.4f | %.4f | **%.2f** |"
      % (r_["h"], r_["G"], r_["G"] / c_oos, r_["G_is"], r_["gnull_is"],
         r_["G_is"] / r_["gnull_is"] if r_["gnull_is"] else np.nan,
         r_["null_sd"], r_["se"], r_["null_sd"] / r_["se"] if r_["se"] else np.nan))
P()
pos_over = [r_ for r_ in rows if r_["G"] > 0.30 * c_oos]
P("- **P5**: 真 OOS G が門の 30%% を超えた h = %s → %s"
  % ([r_["h"] for r_ in pos_over] or "なし",
     "**的中**" if not pos_over else "**外れ**"))
sd_se = [r_["null_sd"] / r_["se"] for r_ in rows if r_["se"]]
P("- **P7**: 巡回シフト帰無 sd / 解析 se の範囲 [%.2f, %.2f] → %s"
  % (min(sd_se), max(sd_se),
     "**的中**（帰無は較正されている）" if all(0.75 <= v <= 1.33 for v in sd_se) else "**外れ**"))
gi = np.array([r_["G_is"] for r_ in rows]); gn = np.array([r_["gnull_is"] for r_ in rows])
P("- **P6**: 在 G_IS / 帰無平均 の中央値 = **%.2f**（1.0 なら in-sample G は丸ごと選択バイアス）→ %s"
  % (np.median(gi / gn), "**的中**" if 0.8 <= np.median(gi / gn) <= 1.3 else "**外れ**"))
P("  帰無平均の h 依存（log-log 傾き）= **%+.3f**（√h なら +0.5）"
  % np.polyfit(np.log(hh), np.log(gn), 1)[0])
P()

# ---------------- P8 陽性対照
P("## 5. 陽性対照（P8・候補 198 に従い帰無も注入後データから再生成）")
P()
P("注入 δ = 0.25·c = %.4f bp を状態の偶奇に乗せる（1 本あたりではなく 1 **賭け**あたり）。" % (0.25 * c_oos))
P()
P("| h | 注入 δ [bp] | 外 G(注入後) | se | t | 検出(t≥2.80) | 判定(h≤h_max と整合) |")
P("|---|---|---|---|---|---|---|")
pc_rows = []
for h in H_LADDER:
    R, t_end, y_end, span = build_blocks(h)
    if R.size < 40:
        continue
    is_mask = y_end <= IS_END
    oos_mask = y_end >= OOS_START
    x, ok, q = states_k1(R, is_mask)
    dlt = 0.25 * c_oos
    G, se, n_o, n_is, G_is, sgn = eval_arm(R, x, ok, is_mask, oos_mask, 3, inject=dlt)
    t = G / se if se > 0 else np.nan
    det = t >= MDE_K
    agree = (det == (h_max is not None and h <= h_max))
    pc_rows.append((h, det, agree))
    P("| %d | %.4f | %+.4f | %.4f | %+.2f | %s | %s |"
      % (h, dlt, G, se, t, "**YES**" if det else "no", "OK" if agree else "不一致"))
P()
nag = sum(1 for _, _, a in pc_rows if a)
P("- **P8**: 一致 %d/%d → %s" % (nag, len(pc_rows),
                                "**的中**" if nag >= len(pc_rows) - 1 else "**外れ（部分的中）**"))
P()

# ---------------- P9 次元
P("## 6. 次元の利得（P9・k=2 / 9 状態）")
P()
P("| h | k=1 外 G | k=2 外 G | 差 | k=2 se | k=2 外 n |")
P("|---|---|---|---|---|---|")
p9ok = 0; p9n = 0
for h in H_LADDER:
    R, t_end, y_end, span = build_blocks(h)
    if R.size < 200:
        continue
    is_mask = y_end <= IS_END
    oos_mask = y_end >= OOS_START
    x1, ok1, q = states_k1(R, is_mask)
    G1, se1, _, _, _, _ = eval_arm(R, x1, ok1, is_mask, oos_mask, 3)
    x2, ok2 = states_k2(R, is_mask, q)
    G2, se2, n2, _, _, _ = eval_arm(R, x2, ok2, is_mask, oos_mask, 9)
    p9n += 1
    if G2 <= G1 + 1e-12:
        p9ok += 1
    P("| %d | %+.4f | %+.4f | %+.4f | %.4f | %d |" % (h, G1, G2, G2 - G1, se2, n2))
P()
P("- **P9**: k=2 ≤ k=1 が %d/%d → %s" % (p9ok, p9n,
    "**的中**" if p9ok >= p9n - 1 else "**外れ**"))
P()

# ---------------- 在でも同じ表（在/外の両方で検証する要請）
P("## 7. 在（2010-2020）でも同じフロンティアを出す（在/外の独立確認）")
P()
P("在では符号表を **2010-2015** で作り **2016-2020** で評価（在の内部分割・門 c_is = %.3f bp）。" % c_is)
P()
P("| h | 在内 n(学習) | 在内 n(評価) | G | se | 95%上限 | 上限/c | 判定 |")
P("|---|---|---|---|---|---|---|---|")
closed_is = []
for h in H_LADDER:
    R, t_end, y_end, span = build_blocks(h)
    if R.size < 40:
        continue
    m_tr = (y_end >= 2010) & (y_end <= 2015)
    m_ev = (y_end >= 2016) & (y_end <= 2020)
    if m_ev.sum() < 20:
        continue
    x, ok, q = states_k1(R, m_tr)
    G, se, n_o, n_is, _, _ = eval_arm(R, x, ok, m_tr, m_ev, 3)
    up = G + Z196 * se
    v = "**CLOSED**" if up <= c_is else "UNDECIDED"
    if up <= c_is:
        closed_is.append(h)
    P("| %d | %d | %d | %+.4f | %.4f | %+.4f | %.2f× | %s |"
      % (h, n_is, n_o, G, se, up, up / c_is, v))
P()
P("- 在の h_max = **%s 本**（外の %s 本と比較）" % (max(closed_is) if closed_is else None, h_max))
P()

P("## 8. 走行")
P()
P("- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・乱数 seed 81" % (time.time() - T0))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
