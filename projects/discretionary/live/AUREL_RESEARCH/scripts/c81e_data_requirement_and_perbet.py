# -*- coding: utf-8 -*-
"""
c81e — フロンティアの含意（必要データ量の算術）と、私自身への最強の反証（per-bet 選択腕）
AUREL 研究レーン cycle81 第5波 / 2026-12-03

c81 は「per-bet の se は h に線形で悪化する（log-log 傾き +0.999）」ので、
族を閉鎖できる地平に上限 h_max がある、と結論した（外 24 本 ≈ 1.9 h・在 48 本）。
c81d で帰無の実装バグ（退化オフセット）を潰し、解析 se が正しいことを 3 経路で確認した。

本波は 2 つだけやる:

【1】必要データ量の算術（この結論が「永久に」なのかを決める）
   h* = c·√N/(1.96·σ1) なので、地平 h を閉鎖するのに必要な N は h² に比例する。
   各地平について「必要な金 M5 の年数」を出す。

【2】★私自身への最強の反証（事前固定・候補 179 の per-bet 要請）
   私のフロンティアは「毎 h 本ごとに必ず張る（f = 1）」という記帳に依存している。
   実戦は**選択的**（f ≪ 1）で、強い状態だけ張る。選択は
     - 1 賭けあたりの G を大きくしうる（分子 ↑）
     - 賭けの本数を減らす（se ↑ ∝ 1/√n_bet）
   ので、上限 G + 1.96·se が**下がる**なら私のフロンティアは楽観的すぎ（＝ h_max はもっと小さい）、
   **上がる**なら悲観的すぎ（＝選択で地平を伸ばせる）。どちらに転ぶかは測るまで分からない。

   事前固定（U1..U4）:
   U1: 在で |t| 最大の 1 状態を選び外で評価する腕（f ≈ 1/3）では、se は √3 ≈ 1.73 倍になる。
   U2: その腕の 外 上限/c は、全張り腕の 上限/c より **大きい**（選択は上限を改善しない）。
       ＝ c78 の「次元/選択の利得ゼロ以下」の地平版。
   U3: h_max（選択腕）≤ h_max（全張り腕）= 24 本。
   U4: 在で選んだ状態の符号が外で保たれる率は 50〜70%（ほぼコイン）。

安全: 読取りと分析のみ・既存 npz のみ・M5 scan なし。
"""
import numpy as np, os, time
np.random.seed(815)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "c81e_data_requirement_perbet.md")
SPREAD_USD, IS_END, OOS_START, Z196 = 0.16, 2020, 2021, 1.959964
H_LADDER = [1, 2, 3, 6, 12, 24, 48, 96, 144, 288, 576, 1440]
lines = []
def P(s=""):
    print(s); lines.append(str(s))

P("# c81e — 必要データ量の算術 と 私自身への最強の反証（per-bet 選択腕）")
P(); P("走行: %s" % time.strftime("%Y-%m-%d %H:%M:%S")); P()
P("## 0. 事前固定（U1..U4）"); P()
P("- **U1**: 選択腕（在 \\|t\\| 最大の 1 状態・f≈1/3）の se は 全張りの √3 ≈ 1.73 倍")
P("- **U2**: 選択腕の 外 上限/c は 全張り腕より**大きい**（選択は上限を改善しない）")
P("- **U3**: h_max(選択) ≤ h_max(全張り) = 24 本")
P("- **U4**: 在で選んだ状態の符号が外で保たれる率は 50〜70%")
P()

d = np.load(NPZ)
ts = d["ts"].astype(np.int64); close = d["close"].astype(np.float64)
r_all = np.diff(np.log(close)); dt_all = np.diff(ts)
valid = (dt_all == 300) & (r_all != 0.0)
rv = r_all[valid]; tsv = ts[1:][valid]; pxv = close[1:][valid]
yr = np.array([time.gmtime(t).tm_year for t in tsv], dtype=np.int32)
N_all = rv.size
sig1 = rv.std(ddof=1) * 1e4
c_oos = SPREAD_USD / np.median(pxv[yr >= OOS_START]) * 1e4
yrs_span = (tsv[-1] - tsv[0]) / (365.25 * 86400.0)
P("- valid N = %d 本 = **%.1f 年**・σ1 = %.4f bp・外 門 c = %.3f bp" % (N_all, yrs_span, sig1, c_oos))
P()

# ---------------- 【1】必要データ量
P("## 1. 必要データ量の算術（h を閉鎖するには N ∝ h²）")
P()
P("上限がちょうど門に等しくなる雑音水準 1.96·se(h) = c。se(h) = σ1·h/√N より")
P("**N_req(h) = (1.96·σ1·h / c)²**。全データ（%.1f 年・N=%d）を基準にすると:" % (yrs_span, N_all))
P()
P("| h [valid 本] | 実時間 | N_req [本] | **必要年数** | 現有データの倍数 |")
P("|---|---|---|---|---|")
for h in H_LADDER:
    nreq = (Z196 * sig1 * h / c_oos) ** 2
    yreq = yrs_span * nreq / N_all
    P("| %d | %.1f h | %.3g | **%s** | %.2f× |"
      % (h, h * 5.0 / 60.0, nreq,
         ("%.1f 年" % yreq) if yreq < 1000 else ("%.0f 年" % yreq),
         nreq / N_all))
P()
h_star_full = c_oos * np.sqrt(N_all) / (Z196 * sig1)
P("- 全データを使った解析上の h* = **%.1f 本（%.1f 時間）**" % (h_star_full, h_star_full * 5.0 / 60.0))
P("- **日足尺度（h=288 本 ≈ 1 営業日相当）を閉鎖するには %.0f 年**、"
  % (yrs_span * (Z196 * sig1 * 288 / c_oos) ** 2 / N_all))
P("  **週足尺度（h=1440）には %.0f 年**の金 M5 が必要＝**取得では解けない**。"
  % (yrs_span * (Z196 * sig1 * 1440 / c_oos) ** 2 / N_all))
P()

# ---------------- 【2】per-bet 選択腕
def blocks(h):
    nb = rv.size // h
    R = rv[: nb * h].reshape(nb, h).sum(axis=1) * 1e4
    t_end = tsv[: nb * h].reshape(nb, h)[:, -1]
    y = np.array([time.gmtime(t).tm_year for t in t_end], dtype=np.int32)
    return R, y

P("## 2. ★最強の反証: per-bet 選択腕（候補 179 の地平版）")
P()
P("| h | 全張り G | 全張り se | 全張り 上限/c | 選択状態 | f [%] | 外 n_bet | 選択 G | 選択 se | se 比 | 選択 上限/c | 符号保存 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|")
hmax_all, hmax_sel = None, None
sign_keep = []
se_ratios = []
worse = 0; tot = 0
for h in H_LADDER:
    R, y = blocks(h)
    if R.size < 60:
        continue
    prev = np.full(R.size, np.nan); prev[1:] = R[:-1]
    ok = ~np.isnan(prev)
    im = ok & (y <= IS_END); om = ok & (y >= OOS_START)
    q = np.quantile(prev[im], [1/3., 2/3.])
    x = np.full(R.size, -1, np.int64); x[ok] = np.searchsorted(q, prev[ok], side="right")
    # 全張り
    sgn = np.zeros(3)
    tstats = np.zeros(3)
    for s in range(3):
        sel = im & (x == s)
        v = R[sel]
        sgn[s] = np.sign(v.mean())
        tstats[s] = abs(v.mean() / (v.std(ddof=1) / np.sqrt(v.size))) if v.size > 2 else 0.0
    pay_all = sgn[x[om]] * R[om]
    G_all = pay_all.mean(); se_all = pay_all.std(ddof=1) / np.sqrt(pay_all.size)
    up_all = G_all + Z196 * se_all
    if up_all <= c_oos:
        hmax_all = h
    # 選択腕: 在 |t| 最大の 1 状態
    sbest = int(np.argmax(tstats))
    msel = om & (x == sbest)
    pay_sel = sgn[sbest] * R[msel]
    G_sel = pay_sel.mean(); se_sel = pay_sel.std(ddof=1) / np.sqrt(pay_sel.size)
    up_sel = G_sel + Z196 * se_sel
    if up_sel <= c_oos:
        hmax_sel = h
    f = 100.0 * msel.sum() / om.sum()
    keep = (np.sign(pay_sel.mean()) == 1.0)
    sign_keep.append(keep)
    se_ratios.append(se_sel / se_all)
    tot += 1
    if up_sel / c_oos > up_all / c_oos:
        worse += 1
    P("| %d | %+.4f | %.4f | %.2f× | %d | %.1f | %d | %+.4f | %.4f | %.2f | **%.2f×** | %s |"
      % (h, G_all, se_all, up_all / c_oos, sbest, f, int(msel.sum()),
         G_sel, se_sel, se_sel / se_all, up_sel / c_oos, "保存" if keep else "反転"))
P()
P("- **U1**: se 比の中央値 = **%.2f**（予測 ≈1.73） → %s"
  % (np.median(se_ratios), "**的中**" if 1.4 <= np.median(se_ratios) <= 2.1 else "**外れ**"))
P("- **U2**: 選択腕の 上限/c が全張りより大きかった h = **%d/%d** → %s"
  % (worse, tot, "**的中**（選択は上限を改善しない）" if worse >= tot - 2 else "**外れ**"))
P("- **U3**: h_max(選択) = **%s 本** vs h_max(全張り) = **%s 本** → %s"
  % (hmax_sel, hmax_all,
     "**的中**" if (hmax_sel is None or (hmax_all is not None and hmax_sel <= hmax_all)) else "**外れ**"))
P("- **U4**: 在で選んだ符号が外で保たれた率 = **%.0f%%**（%d/%d） → %s"
  % (100.0 * np.mean(sign_keep), int(np.sum(sign_keep)), len(sign_keep),
     "**的中**" if 0.50 <= np.mean(sign_keep) <= 0.70 else "**外れ**"))
P()

# ---------------- 退化オフセットの算術（c81d の正体の確認）
P("## 3. 退化オフセットの算術（c81d の正体・1 行で再現できる）")
P()
P("c81d: o = n−1 のシフトは roll(a,n−1)[j] = a[j+1] なので、**状態をそれを生んだ当のリターンに当て直す**")
P("（a[j+1] は R[j] の三分位の符号表）→ T(n−1) = E[sgn(tercile(R))·R] = **−3.8697 bp**（通常の ~360 倍）。")
P("`np.linspace(1, n−1, k)` は**必ず端点 n−1 を含む**ので、k 本のオフセットの sd は")
P("|T(n−1)|/√(k−1) に支配される:")
P()
P("| k | 予測 \\|T(n−1)\\|/√(k−1) | c81d 実測 sd | 比 |")
P("|---|---|---|---|")
Tdeg = 3.86966
for k, obs in [(50, 0.54850), (100, 0.38758), (200, 0.27422), (500, 0.17364), (1000, 0.12294)]:
    pred = Tdeg / np.sqrt(k - 1)
    P("| %d | %.5f | %.5f | **%.3f** |" % (k, pred, obs, obs / pred))
P()
P("→ **汚染は draw 数を増やすと 1/√k で薄まるので、『収束している』ように見えてバグに見えない。**")
P("これが候補 178（巡回シフト サロゲートを既定帰無にする）の穴。")
P()
P("- 経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
