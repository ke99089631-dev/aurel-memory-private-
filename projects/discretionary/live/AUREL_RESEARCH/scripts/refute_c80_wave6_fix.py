"""
反証レーン 2026-12-03 — c80 攻撃 第6波（第1波で判明した**自分のバグ**の修正＋新しく出た穴の追撃）

【第1波で自己申告すべきこと（走る前に明記）】
 BUG-1（私のミス・T2）: x_0 - x_t = **-ft/L**（符号が逆）。私は +ft/L と書いて「不成立」と印字した。
   正しい検査は max|x_0 - x_t + ft/L| ~ 0。本波で確認する。向き = ft 規約は x を **ft/L だけ良く見せる**。
 BUG-2（私のミス・Y2・重大）: 年ブロック置換は 17 本の単年 contrast の**多重集合を不変に保つ**ので
   max|z| の帰無が退化する（他 16 年の補正 p が全部 1.000 ＝ 退化の証拠）。PC2 も無効だった
   （注入は obs だけを動かし帰無を動かさないので「拾えた」のは当たり前）。
   正しい帰無 = **本単位で年をまたいで置換**（年ごとの n を保存）→ 17 本の contrast を再計算 → max|z|。

【第6波の事前固定（予測を実測前に印字する）】
 Y2b 本単位置換で 2025 の max|z| 補正 p を出す。予測: **p_corr 0.10-0.40**（生 p は 0.01 付近）。
      → 「改善は 2025」は FWER では弱い、が完全な broken でもない、と予測。
      PC2b 陽性対照: 2025 に +3pp 注入して p_corr < 0.05 を拾えるか（拾えなければ検定が無力）。
 M3a 市場/オーバーヘッド分割の 95% CI。市場成分 = -(x_t_bar*L_bar + Cov)（R 単位）。
      予測: IS は ±10% 程度で締まるが **RECENT は CI が 0 と 100% の両方を含む**
      （x_true の MDE 2.10pp = 0.054R ≈ net の 91%）→ 「88.5% が固定費」は RECENT で非同定。
 A-1 A1/RECENT の +0.0559R は**コストか粗利か**。net1 = R - sp。
      予測: コスト節約は 0.016R 程度で、残り 0.086R は粗 R の差＝「ハードルが下がったから黒字」ではない。
      → c80 の「オーバーヘッド律速」でも私の H5 でも説明できない第三の何か（または偶然）。
 A-2 年別の A1/net1 と、**2025 を抜いた A1/RECENT**。
      予測: 2025 に大きく依存し、2025 を抜くと t < 1。
 A-3 パラメータ格子の頑健性: trailing 窓 {100,250,500} × 分位 {0.60,0.70,0.80,0.90} = 12 本を
      RECENT で全部出す。予測: q80/250 が特異で、格子の過半は t < 1 → 選択の産物。
 A-4 コスト梯子 1x/2x/3x（0.16/0.32/0.48 USD）＋ 日クラスタ wild bootstrap（Rademacher 2000）で
      A1/RECENT net1 > 0 の片側 p。予測: p > 0.05。
 A-5 fat tail: A1/RECENT net1 の 平均 vs 中央値・上位 3 日の寄与・1 日抜き jackknife の t 範囲。
      予測: 平均 >> 中央値（補遺 D どおり少数の大当たり）。
 A-6 ★H5 の最鋭形（M6「算術で閉じる」への決定打）: A1 部分集合の x_true と x_req を出す。
      予測: x_req が 2.41 → 1.2-1.5pp に下がり、必要な技量 Δx が c29 の上限 1.50pp を**下回る**
      → 「要求 2.5pp vs 上限 1.5pp = 60% で算術で閉じる」は言明として broken。
 A-7 A1 は何を選んでいるか（機構）: A1 本の年・risk・L・ボラ分布と、
      「A1 = 直近にボラが拡大した直後」というレジーム代理仮説の確認（risk の trailing 比）。
 A-8 プラセボの作り直し: 第1波の H4（無作為部分集合）は**コスト節約と L を保存しない**ので
      帰無が不当に低い。層化プラセボ = (年 × L 三分位 × risk 三分位) 内で R を置換し net1 を再計算。
      予測: 層化すると p が 0.008 → **0.10 以上**に上がる（＝第1波の H4 は過大評価だった）。

【安全】読取りと分析のみ・発注なし・本番非編集・M5 scan なし。書込は本スクリプトと data/ ・findings のみ。
"""
import json, time, numpy as np, pandas as pd
from scipy.stats import norm

T0 = time.time()
SPREAD, FEED_TOL, Z = 0.16, 0.10, 2.80
B = "C:/Users/user/.aurel/memory/projects/discretionary/live/AUREL_RESEARCH"
print("=" * 104)
print("c80 攻撃 第6波 — 自分のバグ 2 本の修正 ＋ A1/RECENT の追撃")
print("=" * 104)
print("""【実測前に印字する予測】
Y2b p_corr 0.10-0.40 / PC2b 注入を拾う / M3a RECENT の CI は 0% と 100% を含む
A-1 コスト節約 ~0.016R・残り ~0.086R は粗利 / A-2 2025 依存（抜くと t<1）
A-3 格子の過半が t<1 / A-4 bootstrap 片側 p>0.05 / A-5 平均>>中央値
A-6 ★必要 Δx が 1.50pp を下回る → M6 broken / A-7 レジーム代理 / A-8 層化で p>0.10""")

d = json.load(open(f"{B}/data/refute_c4_scan_paths_2010_2026.json"))
df = pd.DataFrame(d["trades"]).sort_values("entry_time").reset_index(drop=True)
df["L"] = 1 + df["b"]
df["ft"] = FEED_TOL / df["risk"]
df["day"] = (df["entry_time"] // 86400).astype(np.int64)
df["sp1"] = SPREAD / df["risk"]
df["net1"] = df["R"] - df["sp1"]
df["xreq"] = (FEED_TOL + SPREAD) / (df["risk"] * df["L"])
dec = df["exit"].isin(["TP", "SL"])
df["x_t"] = np.where(dec, (df["exit"] == "TP").astype(float) - (1 - df["ft"]) / df["L"], np.nan)
df["x_0"] = np.where(dec, (df["exit"] == "TP").astype(float) - 1.0 / df["L"], np.nan)
dd = df[dec].copy()


def cse(v, g):
    v = np.asarray(v, float); g = np.asarray(g)
    m = ~np.isnan(v); v, g = v[m], g[m]
    if len(v) < 3:
        return np.nan, len(v), 0
    s = pd.Series(v - v.mean()).groupby(g).sum().values
    G = len(s)
    return float(np.sqrt((s ** 2).sum()) / len(v) * np.sqrt(G / max(G - 1, 1))), len(v), G


# ---------------- BUG-1 修正 ----------------
print("\n" + "=" * 104); print("BUG-1 修正（T2 の符号）"); print("=" * 104)
e1 = (dd.x_0 - dd.x_t + dd.ft / dd.L).abs()
print(f"  max|x_0 - x_t + ft/L| = {e1.max():.3e} → "
      f"{'成立（恒等式・「2 規約で 1.4pp ずれる」は定義）' if e1.max() < 1e-12 else '不成立'}")
print(f"  向き: x_t - x_0 = +ft/L > 0 → **ft 規約は x を ft/L だけ「良く」見せる**")
for lab, m in [("IS", dd.year <= 2020), ("OOS", dd.year >= 2021), ("RECENT", dd.year >= 2024)]:
    w = dd[m]
    print(f"    {lab:<7} x_0 {100*w.x_0.mean():+.3f}pp  x_t {100*w.x_t.mean():+.3f}pp  "
          f"差 = mean(ft/L) {100*(w.ft/w.L).mean():.3f}pp")

# ---------------- BUG-2 修正: Y2b ----------------
print("\n" + "=" * 104)
print("BUG-2 修正（Y2b: 本単位置換で 17 本の単年 contrast の max|z|）")
print("=" * 104)
yrs = np.sort(dd.year.unique())
xv = dd.x_t.values.copy(); yv = dd.year.values
nby = {y: int((yv == y).sum()) for y in yrs}
tot_n = len(xv)


def contrasts(x):
    s = pd.Series(x).groupby(yv).agg(["sum", "size"])
    T, N = s["sum"].sum(), s["size"].sum()
    return np.array([s.loc[y, "sum"] / s.loc[y, "size"]
                     - (T - s.loc[y, "sum"]) / (N - s.loc[y, "size"]) for y in yrs])


obs_c = contrasts(xv)
NB = 2000
rng = np.random.default_rng(8060)
null_c = np.empty((NB, len(yrs)))
for i in range(NB):
    null_c[i] = contrasts(rng.permutation(xv))
sd_c = null_c.std(axis=0)
zo = np.abs(obs_c) / sd_c
zn = np.abs(null_c) / sd_c
maxz = zn.max(axis=1)
i25 = list(yrs).index(2025)
praw = {y: (np.abs(null_c[:, j]) >= abs(obs_c[j])).mean() for j, y in enumerate(yrs)}
pcor = {y: (maxz >= zo[j]).mean() for j, y in enumerate(yrs)}
print(f"{'年':>6}{'観測Δ[pp]':>11}{'帰無sd[pp]':>12}{'|z|':>7}{'生p':>8}{'max|z|補正p':>13}")
order = np.argsort(-zo)
for j in order[:6]:
    y = yrs[j]
    print(f"{y:>6}{100*obs_c[j]:>11.3f}{100*sd_c[j]:>12.3f}{zo[j]:>7.2f}{praw[y]:>8.4f}{pcor[y]:>13.4f}")
print(f"  帰無 max|z| の分布: 中心 {maxz.mean():.2f} / p95 {np.quantile(maxz,0.95):.2f}"
      f"（退化していない証拠: 他年の補正 p が 1.000 でない ← {[round(pcor[yrs[j]],3) for j in order[1:4]]}）")
print(f"  [Y2b] 2025: 生 p {praw[2025]:.4f} → FWER 補正 p {pcor[2025]:.4f}")
# PC2b: 2025 に +3pp 注入（帰無も再生成されるので正しい陽性対照）
xinj = xv.copy(); xinj[yv == 2025] += 0.03
oc2 = contrasts(xinj)
nn2 = np.empty((NB, len(yrs)))
rng2 = np.random.default_rng(8061)
for i in range(NB):
    nn2[i] = contrasts(rng2.permutation(xinj))
sd2 = nn2.std(axis=0); z2 = np.abs(oc2) / sd2
mz2 = (np.abs(nn2) / sd2).max(axis=1)
print(f"  [PC2b] 2025 に +3.00pp 注入 → Δ {100*oc2[i25]:+.3f}pp / |z| {z2[i25]:.2f} / "
      f"FWER p {(mz2 >= z2[i25]).mean():.4f} → "
      f"{'検定は効いている' if (mz2 >= z2[i25]).mean() < 0.05 else '★検定が無力'}")

# ---------------- M3a 分割の CI ----------------
print("\n" + "=" * 104)
print("M3a 市場/オーバーヘッド分割の 95% CI（標的の headline「64-89% が固定費」）")
print("=" * 104)
print(f"{'窓':<18}{'n':>6}{'net':>9}{'市場[R]':>9}{'se':>8}{'市場率':>8}{'95%CI(市場率)':>20}"
      f"{'OH率':>7}{'95%CI(OH率)':>20}")
for lab, m in [("IS 2010-2020", dd.year <= 2020), ("OOS 2021-26H1", dd.year >= 2021),
               ("RECENT 2024-26H1", dd.year >= 2024)]:
    w = dd[m]
    sx, n, G = cse(w.x_t, w.day)
    xb, Lb = w.x_t.mean(), w.L.mean()
    cov = (w.x_t * w.L).mean() - xb * Lb
    mkt = -(xb * Lb + cov)
    se_mkt = sx * Lb
    net = w.net1.mean()
    mr = mkt / (-net); lo = (mkt - 1.96 * se_mkt) / (-net); hi = (mkt + 1.96 * se_mkt) / (-net)
    print(f"{lab:<18}{n:>6}{net:>9.4f}{mkt:>9.4f}{se_mkt:>8.4f}{100*mr:>7.1f}%"
          f"{f'[{100*lo:+.0f}%, {100*hi:+.0f}%]':>20}{100*(1-mr):>6.1f}%"
          f"{f'[{100*(1-hi):+.0f}%, {100*(1-lo):+.0f}%]':>20}")

# ---------------- A1 の再構成 ----------------
r = df.risk.values
trail = pd.Series(r).shift(1).rolling(250, min_periods=250).quantile(0.80).values
df["A1"] = (r >= trail) & ~np.isnan(trail)
WINR = df.year >= 2024

print("\n" + "=" * 104)
print("A-1 A1/RECENT の +0.0559R はコストか粗利か")
print("=" * 104)
a = df[df.A1 & WINR]; b0 = df[WINR]
sa, na, Ga = cse(a.net1, a.day); sb, nb, Gb = cse(b0.net1, b0.day)
print(f"  共通サポート: A1∧RECENT n {na} / G {Ga} 日   ベース RECENT n {nb} / G {Gb} 日")
print(f"{'量':<22}{'A1∧RECENT':>14}{'RECENT 全体':>14}{'差':>10}")
for nm, col in [("粗 R", "R"), ("コスト sp1", "sp1"), ("net1", "net1")]:
    print(f"{nm:<22}{a[col].mean():>14.4f}{b0[col].mean():>14.4f}{a[col].mean()-b0[col].mean():>10.4f}")
print(f"{'risk 中央値 [USD]':<22}{a.risk.median():>14.2f}{b0.risk.median():>14.2f}")
print(f"{'L 平均':<22}{a.L.mean():>14.3f}{b0.L.mean():>14.3f}")
dcost = b0.sp1.mean() - a.sp1.mean(); dgross = a.R.mean() - b0.R.mean()
print(f"  → 改善 {a.net1.mean()-b0.net1.mean():+.4f}R = コスト節約 {dcost:+.4f}R "
      f"({100*dcost/(a.net1.mean()-b0.net1.mean()):.0f}%) ＋ 粗利差 {dgross:+.4f}R "
      f"({100*dgross/(a.net1.mean()-b0.net1.mean()):.0f}%)")
print(f"  [A-1] → {'粗利が主（ハードル低下では説明できない）' if dgross > dcost else 'コストが主'}")

print("\n" + "=" * 104)
print("A-2 年別 A1/net1 と 2025 を抜いた A1/RECENT")
print("=" * 104)
print(f"{'年':>6}{'A1 n':>7}{'全 n':>7}{'A1率':>7}{'A1 net1':>10}{'se':>8}{'t':>7}{'全体 net1':>11}")
for y in yrs:
    w = df[df.year == y]; wa = w[w.A1]
    if len(wa) < 20:
        print(f"{y:>6}{len(wa):>7}{len(w):>7}{100*len(wa)/len(w):>6.1f}%   n<20"); continue
    s, n_, G_ = cse(wa.net1, wa.day)
    print(f"{y:>6}{len(wa):>7}{len(w):>7}{100*len(wa)/len(w):>6.1f}%{wa.net1.mean():>10.4f}"
          f"{s:>8.4f}{wa.net1.mean()/s:>7.2f}{w.net1.mean():>11.4f}")
for lab, msk in [("A1∧RECENT", df.A1 & WINR),
                 ("A1∧RECENT\\2025", df.A1 & WINR & (df.year != 2025)),
                 ("A1∧2025", df.A1 & (df.year == 2025)),
                 ("A1∧(2024,2026)", df.A1 & df.year.isin([2024, 2026]))]:
    w = df[msk]; s, n_, G_ = cse(w.net1, w.day)
    print(f"  {lab:<18} n {n_:>5} G {G_:>4} net1 {w.net1.mean():+.4f} ± {s:.4f} (t {w.net1.mean()/s:+.2f})")

print("\n" + "=" * 104)
print("A-3 パラメータ格子（trailing 窓 x 分位 = 12 本）RECENT の net1 t")
print("=" * 104)
print(f"{'窓\\分位':>9}" + "".join(f"{q:>16.2f}" for q in [0.60, 0.70, 0.80, 0.90]))
grid = []
for W in [100, 250, 500]:
    row = f"{W:>9}"
    for q in [0.60, 0.70, 0.80, 0.90]:
        tq = pd.Series(r).shift(1).rolling(W, min_periods=W).quantile(q).values
        msk = (r >= tq) & ~np.isnan(tq) & WINR.values
        w = df[msk]; s, n_, G_ = cse(w.net1, w.day)
        t = w.net1.mean() / s
        grid.append(t)
        row += f"{f'{w.net1.mean():+.4f}/t{t:+.2f}':>16}"
    print(row)
grid = np.array(grid)
print(f"  格子 12 本: t の範囲 {grid.min():+.2f}..{grid.max():+.2f} / t>=2.80 の本数 {(grid>=2.80).sum()}"
      f" / t>=1 の本数 {(grid>=1).sum()}/12 / 中央値 t {np.median(grid):+.2f}")
print(f"  [A-3] → {'格子全体で正に寄っており選択の産物とは言えない' if np.median(grid)>1 else '格子の過半は t<1 ＝選択の産物'}")

print("\n" + "=" * 104)
print("A-4 コスト梯子 1x/2x/3x ＋ 日クラスタ wild bootstrap（Rademacher 2000・片側）")
print("=" * 104)
w = df[df.A1 & WINR].copy()
for k in [1, 2, 3]:
    nk = w.R - k * SPREAD / w.risk
    s, n_, G_ = cse(nk, w.day)
    print(f"  コスト {k}x (={k*SPREAD:.2f} USD/本): net {nk.mean():+.4f} ± {s:.4f} (t {nk.mean()/s:+.2f}) "
          f"/ MDE {Z*s:.4f}")
nk = (w.R - SPREAD / w.risk).values
dev = nk - nk.mean()
dser = pd.Series(dev, index=w.day.values)
gidx = {g: np.where(w.day.values == g)[0] for g in np.unique(w.day.values)}
gkeys = list(gidx.keys())
rngb = np.random.default_rng(8062)
bt = np.empty(2000)
for i in range(2000):
    sgn = rngb.choice([-1.0, 1.0], len(gkeys))
    v = dev.copy()
    for sg, g in zip(sgn, gkeys):
        v[gidx[g]] = dev[gidx[g]] * sg
    s, _, _ = cse(v, w.day.values)
    bt[i] = v.mean() / s
tobs = nk.mean() / cse(nk, w.day.values)[0]
print(f"  wild cluster bootstrap (G={len(gkeys)} 日): 観測 t {tobs:+.2f} / "
      f"boot t の p95 {np.quantile(bt,0.95):+.2f} / 片側 p {(bt >= tobs).mean():.4f}")
print(f"  [A-4] → {'片側 p > 0.05（黒字とは言えない）' if (bt>=tobs).mean()>0.05 else '片側 p <= 0.05'}")

print("\n" + "=" * 104)
print("A-5 fat tail（補遺 D の「少数の大当たり」か）")
print("=" * 104)
dayagg = w.groupby("day").net1.mean()
top3 = dayagg.nlargest(3).sum() / dayagg.sum() if dayagg.sum() != 0 else np.nan
print(f"  本水準: 平均 {w.net1.mean():+.4f} / 中央値 {w.net1.median():+.4f} / "
      f"正の本 {100*(w.net1>0).mean():.1f}%")
print(f"  日水準 (G={len(dayagg)}): 平均 {dayagg.mean():+.4f} / 中央値 {dayagg.median():+.4f} / "
      f"正の日 {100*(dayagg>0).mean():.1f}% / 上位 3 日の寄与 {100*top3:.1f}%")
jt = []
for g in gkeys:
    sub = w[w.day != g]
    s, _, _ = cse(sub.net1, sub.day)
    jt.append(sub.net1.mean() / s)
jt = np.array(jt)
print(f"  1 日抜き jackknife: t の範囲 {jt.min():+.2f}..{jt.max():+.2f}"
      f"（最も効く 1 日を抜くと t {jt.min():+.2f}）")
print(f"  [A-5] → {'平均 >> 中央値＝大当たり依存' if w.net1.mean() > 2*max(w.net1.median(),1e-9) else '中央値も正'}")

print("\n" + "=" * 104)
print("A-6 ★H5 の最鋭形: A1 部分集合の x_true と x_req（M6「算術で閉じる」の決着）")
print("=" * 104)
print(f"{'腕':<24}{'n':>6}{'x_true[pp]':>11}{'se':>7}{'x_req[pp]':>10}{'必要Δx[pp]':>12}"
      f"{'c29 上限 1.5pp と比':>20}")
for lab, msk in [("RECENT 全体（c80 §9）", WINR.values),
                 ("A1∧RECENT", (df.A1 & WINR).values),
                 ("A1∧RECENT(trail500,q90)", None)]:
    if msk is None:
        tq = pd.Series(r).shift(1).rolling(500, min_periods=500).quantile(0.90).values
        msk = (r >= tq) & ~np.isnan(tq) & WINR.values
    wq = dd[msk[dd.index]]
    s, n_, G_ = cse(wq.x_t, wq.day)
    req = wq.xreq.mean(); need = req - wq.x_t.mean()
    print(f"{lab:<24}{n_:>6}{100*wq.x_t.mean():>11.3f}{100*s:>7.3f}{100*req:>10.3f}"
          f"{100*need:>12.3f}{('上限内（閉じない）' if 100*need <= 1.50 else '上限超（閉じる）'):>20}")
print("  [A-6] c80 §9 の算術は『要求 2.53pp vs 上限 1.50pp = 60%』だが、x_req は entry 時点で既知の")
print("        risk で条件づけられる。条件づけ後の要求が 1.50pp を下回るなら §9 の棄却は算術で閉じない。")

print("\n" + "=" * 104)
print("A-7 A1 は何を選んでいるか（レジーム代理の確認）")
print("=" * 104)
df["trail_q80"] = trail
sub = df[df.A1]
print(f"  A1 全体 n {len(sub)} の年分布: " +
      " ".join(f"{y}:{int((sub.year==y).sum())}" for y in yrs))
print(f"  A1∧RECENT の年分布: " +
      " ".join(f"{y}:{int(((sub.year==y)).sum())}" for y in [2024, 2025, 2026]))
print(f"  A1 本の risk/trail_q80 比: p50 {(sub.risk/sub.trail_q80).median():.2f} / "
      f"p90 {(sub.risk/sub.trail_q80).quantile(.9):.2f}")
print(f"  A1 本の atr: p50 {sub.atr.median():.3f} vs 非 A1 {df[~df.A1].atr.median():.3f}")
print(f"  A1 本の L: p50 {sub.L.median():.3f} vs 非 A1 {df[~df.A1].L.median():.3f}")
print(f"  A1 本の wall_kind outer 率: {100*(sub.wall_kind=='outer').mean():.1f}% vs "
      f"非 A1 {100*(df[~df.A1].wall_kind=='outer').mean():.1f}%")

print("\n" + "=" * 104)
print("A-8 プラセボの作り直し（層化: 年 x L三分位 x risk三分位 内で R を置換）")
print("=" * 104)
for wl, wmsk in [("RECENT 2024-26H1", df.year >= 2024), ("OOS 2021-26H1", df.year >= 2021)]:
    ww = df[wmsk].copy()
    ww["lt"] = pd.qcut(ww.L.rank(method="first"), 3, labels=False)
    ww["rt"] = pd.qcut(ww.risk.rank(method="first"), 3, labels=False)
    ww["st"] = ww.year.astype(str) + "|" + ww.lt.astype(str) + "|" + ww.rt.astype(str)
    obs = ww[ww.A1].net1.mean()
    cells = {k: g.index.values for k, g in ww.groupby("st")}
    rngp = np.random.default_rng(8063)
    nul = np.empty(2000)
    Rv = ww["R"].values; spv = ww["sp1"].values
    pos = {k: np.searchsorted(ww.index.values, v) for k, v in cells.items()}
    a1pos = np.where(ww.A1.values)[0]
    for i in range(2000):
        Rp = Rv.copy()
        for k, ix in pos.items():
            Rp[ix] = Rv[ix][rngp.permutation(len(ix))]
        nul[i] = (Rp[a1pos] - spv[a1pos]).mean()
    p = (np.abs(nul - nul.mean()) >= abs(obs - nul.mean())).mean()
    print(f"  {wl:<18} 観測 {obs:+.4f} / 層化帰無 中心 {nul.mean():+.4f} sd {nul.std():.4f} / "
          f"z {(obs-nul.mean())/nul.std():+.2f} / 両側 p {p:.4f}  （セル数 {len(cells)}）")
    print(f"    第1波の無作為プラセボ（コストも L も保存しない）との比較 → "
          f"{'層化すると帰無が上がり p が大きくなる' if p > 0.05 else '層化しても p は小さい'}")

print(f"\n[done] {time.time()-T0:.1f} s")
