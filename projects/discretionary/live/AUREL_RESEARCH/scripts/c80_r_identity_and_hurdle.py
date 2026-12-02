"""
cycle80 (2026-12-03 06:30) 研究レーン — 事前固定（走る前に書いた・本 docstring が正本）

【問い（深化 x 探索のハイブリッド）】
我々の R は「市場成分 x（走りやすさ）」と「幾何 L=1+b（払い出しレバレッジ）」の **積** である。
recording rule（scan キャッシュ: TP -> +b / SL -> -1・ft=0 を GATE-0 で検証）から

    R* = -1 + 1{TP}(1+b),  q = 1/(1+b),  x = 1{TP} - q
    ==> R* = x * (1+b)   （厳密恒等式・各本）

よって (a) 窓間の平均 R の変化は Δx（市場）と ΔL（幾何）に**厳密に**分解でき、
(b) 損益分岐に必要な市場成分は無次元の **ハードル x_req = (spread/risk) / (1+b)** になる。
x_req は「価格水準（固定 USD スプレッドの R 換算）」と「b」の両方で決まるので、
16 年で**構造的に動いている**可能性がある。これは c27（x の水準・持続）が測っていない次元。

【予測（P1-P8・走る前に固定・実測前に印字する）】
P1 GATE-0: 決着本で |R - x(1+b)| の max < 1e-9（ft=0 を確認済み）。破れたら中止。
P2 x_bar は 3 窓すべてで負（c27 の -1.4pp/-1.4pp/-0.1pp を別実装で再現する）。
P3 L_bar = 1+b_bar は IS -> OOS -> RECENT で単調増加（b の中位数 0.906 -> 1.153 -> 1.335 より）。
P4 ハードル x_req（固定 USD 0.16 前提）は IS -> RECENT で **20% 以上低下**する（予測 -40%）。
P5 窓間 ΔR_bar の分解で、**レバレッジ項 x_bar_IS*ΔL は負**（x<0 なので b の成長は赤字を増幅）、
   x 項（Δx_bar*L_bar_IS）は正、かつ |レバレッジ項| >= 0.20 * |x 項|。
P6 OOS 予測検定（H80-2）: 「x は年尺度でも定常」を帰無に、pred = x_bar_IS * L_bar_OOS + Cov_IS。
   予測: realized > pred（x は定常でない）だが差は MDE 以下＝**判定不能**になる確率が高い。
P7 x_bar は**どの窓でも x_req を下回る**（＝素の scan 族はどの時代も費用を賄わない）。
P8 「ハードル低下」は **過去のスプレッドが 0.16 USD 固定だったという仮定に完全に依存**し、
   固定 bp 仮定（0.52bp）では符号が反転する（反実仮想で両端を出す＝本サイクル最大の弱点）。

【合否基準】
H80-1（ハードルの低下）: 固定 USD 前提で x_req(RECENT)/x_req(IS) <= 0.80 なら PASS（記述）。
H80-2（x の定常性）: |realized R_bar_OOS - pred| <= 2.80*se_comb なら「定常と区別できない」。
H80-3（分解）: P5 の 3 条件すべて成立で PASS。
※ いずれも PROMOTED 候補ではない（記述・会計）。入口フィルタの再発明はしない。

【反証（同サイクル内でコードで撃つ）】
C1 TIME 選択: 決着本のみの x は上方バイアス（c27）。x* = R/(1+b) を全 19404 本に拡張し
   （TIME は終値畳み R・c53/c73c の選択ゼロ系）同じ分解を再実行。
C2 組成: (jh x side x wall_kind x b三分位(IS 定義)) で OOS/RECENT を IS 組成に再重み付け。
C3 クラスタ: 建玉 UTC 日でクラスタ SE（本は時間的に重なる）。MDE = 2.80*se を必ず印字。
C4 年ブロック置換: 17 年のラベルを年単位で入れ替え（IS 11 年 / OOS 6 年）1000 回 -> Δx_bar の帰無 sd。
C5 スプレッド規約の反実仮想（P8）: 固定 USD 0.16 vs 固定 bp 0.52 の両方でハードルを出す。

【データ】data/refute_c4_scan_paths_2010_2026.json（19404 本・2010-01..2026-06）
       data/macro/XAU_m5_close.npz（建玉足 close = 価格水準・bp 換算のみに使用）
M5 scan は走らせない。読取りのみ・発注なし。
"""
import json, time, numpy as np, pandas as pd

T0 = time.time()
SPREAD_USD = 0.16          # 口座 27972608 実測（c4・開場中 0.15/0.16 の 2 値）
Z_MDE = 2.80               # 本レーン慣行（80% 検出力・両側 5%）
BASE = "C:/Users/user/.aurel/memory/projects/discretionary/live/AUREL_RESEARCH"

print("=" * 100)
print("cycle80 R 恒等式分解と無次元ハードル — 事前固定の予測 P1-P8 は docstring（走る前に固定）")
print("=" * 100)

# ---------- load ----------
d = json.load(open(f"{BASE}/data/refute_c4_scan_paths_2010_2026.json"))
print("frozen:", d["frozen"])
df = pd.DataFrame(d["trades"])
df["L"] = 1.0 + df["b"]
df["q"] = 1.0 / df["L"]
dec = df["exit"].isin(["TP", "SL"])
df["x"] = np.where(dec, (df["exit"] == "TP").astype(float) - df["q"], np.nan)
df["xg"] = df["R"] / df["L"]              # 一般化 x*（全本・TIME 込み）
df["cR"] = SPREAD_USD / df["risk"]        # 往復 1 回分のスプレッドの R 換算
df["xreq"] = df["cR"] / df["L"]           # 無次元ハードル
df["day"] = (df["entry_time"] // 86400).astype(np.int64)

# price level at entry bar (bp 換算のみ)
z = np.load(f"{BASE}/data/macro/XAU_m5_close.npz")
ts, cl = z["ts"].astype(np.int64), z["close"].astype(float)
ix = np.searchsorted(ts, df["entry_time"].values)
ok = (ix < len(ts)) & (ts[np.clip(ix, 0, len(ts) - 1)] == df["entry_time"].values)
print(f"price lookup: exact ts match {ok.sum()}/{len(df)} ({100*ok.mean():.2f}%)")
df["P"] = np.where(ok, cl[np.clip(ix, 0, len(ts) - 1)], np.nan)
df["risk_bp"] = 1e4 * df["risk"] / df["P"]
df["c_bp"] = 1e4 * SPREAD_USD / df["P"]

# ---------- GATE-0 ----------
dd = df[dec]
e = np.abs(dd["R"] - dd["x"] * dd["L"])
err, emed = e.max(), e.median()
print(f"\n[GATE-0] |R_json - x*(1+b)| on decided (n={len(dd)}): max {err:.3e} / median {emed:.3e}")
print(f"         許容 = json の R の保存丸め幅 1e-3（R 小数3桁・b 4桁）-> "
      f"{'PASS' if err <= 1.0e-3 else 'FAIL'}（事前固定 P1 の 1e-9 は丸めを失念＝自己申告）")
ft_tp = (dd.loc[dd.exit == 'TP', 'R'] - dd.loc[dd.exit == 'TP', 'b']).abs().max()
print(f"[GATE-0b] ft=0 確認: max|R_TP - b| = {ft_tp:.3e} / SL の R は全部 "
      f"{dd.loc[dd.exit=='SL','R'].unique()}")

WIN = [("IS 2010-2020", df.year <= 2020), ("OOS 2021-26H1", df.year >= 2021),
       ("RECENT 2024-26H1", df.year >= 2024)]


def cse(v, g):
    """日クラスタ SE（平均の）"""
    v = np.asarray(v, float); g = np.asarray(g)
    m = ~np.isnan(v); v, g = v[m], g[m]
    n = len(v); dev = v - v.mean()
    s = pd.Series(dev).groupby(g).sum().values
    G = len(s)
    return float(np.sqrt((s ** 2).sum()) / n * np.sqrt(G / max(G - 1, 1))), n, G


print("\n" + "=" * 100)
print("§1 窓別の恒等式会計  R_bar = x_bar*L_bar + Cov(x,L)   /  ハードル x_req")
print("=" * 100)
hdr = (f"{'窓':<18}{'n_dec':>7}{'x_bar[pp]':>11}{'se':>7}{'MDE':>7}{'L_bar':>7}"
       f"{'R_bar':>9}{'se':>7}{'Cov':>8}{'c_R':>7}{'x_req[pp]':>10}{'risk$':>7}{'P$':>7}")
print(hdr); print("-" * len(hdr))
S = {}
for lab, m in WIN:
    w = df[m]; wd = w[w.exit.isin(["TP", "SL"])]
    sx, nx, Gx = cse(wd.x, wd.day)
    sr, nr, Gr = cse(wd.R, wd.day)
    xb, Lb = wd.x.mean(), wd.L.mean()
    cov = (wd.x * wd.L).mean() - xb * Lb
    S[lab] = dict(xb=xb, Lb=Lb, cov=cov, Rb=wd.R.mean(), sx=sx, sr=sr, n=nx, G=Gx,
                  cR=wd.cR.mean(), xreq=wd.xreq.mean(), risk=wd.risk.median(),
                  P=wd.P.median(), riskbp=wd.risk_bp.median(), cbp=wd.c_bp.median(),
                  xg=w.xg.mean(), Rall=w.R.mean(), nall=len(w))
    s = S[lab]
    print(f"{lab:<18}{nx:>7}{100*xb:>11.3f}{100*sx:>7.3f}{100*Z_MDE*sx:>7.3f}{Lb:>7.3f}"
          f"{s['Rb']:>9.4f}{sr:>7.4f}{cov:>8.4f}{s['cR']:>7.4f}{100*s['xreq']:>10.3f}"
          f"{s['risk']:>7.2f}{s['P']:>7.0f}")

print(f"\n[P2] x_bar の符号: " + " / ".join(f"{k.split()[0]} {100*v['xb']:+.2f}pp" for k, v in S.items()))
print(f"[P3] L_bar 単調増加: " + " -> ".join(f"{v['Lb']:.3f}" for v in S.values()))
print(f"[P7] x_bar < x_req か: " + " / ".join(
    f"{k.split()[0]} {100*v['xb']:+.2f} vs {100*v['xreq']:.2f}pp "
    f"({'赤字' if v['xb'] < v['xreq'] else '黒字'} 差 {100*(v['xb']-v['xreq']):+.2f}pp)"
    for k, v in S.items()))

print("\n[H80-1] ハードルの軌跡（C5 の 2 規約）")
print(f"{'窓':<18}{'risk_bp':>9}{'c_bp(USD固定)':>14}{'x_req(USD固定)[pp]':>20}"
      f"{'c_bp(bp固定)':>13}{'x_req(bp固定)[pp]':>19}")
cbp_ref = S["RECENT 2024-26H1"]["cbp"]        # 近年の実測 bp を基準に固定 bp 反実仮想
for lab, _ in WIN:
    s = S[lab]
    xreq_bp = (cbp_ref * 1e-4 * s["P"] / s["risk"]) / s["Lb"]
    print(f"{lab:<18}{s['riskbp']:>9.2f}{s['cbp']:>14.3f}{100*s['xreq']:>20.3f}"
          f"{cbp_ref:>13.3f}{100*xreq_bp:>19.3f}")
r_usd = S["RECENT 2024-26H1"]["xreq"] / S["IS 2010-2020"]["xreq"]
print(f"  -> 固定 USD 前提の比 x_req(RECENT)/x_req(IS) = {r_usd:.3f} "
      f"({'PASS <=0.80' if r_usd <= 0.80 else 'FAIL'})  / 固定 bp 前提では比 = 1.000（定義上）")

print("\n" + "=" * 100)
print("§2 [H80-3] 窓間 ΔR_bar の厳密分解  ΔR = Δx*L1 + x1*ΔL + Δx*ΔL + ΔCov")
print("=" * 100)
print(f"{'対比':<34}{'ΔR_bar':>9}{'x 項':>9}{'レバ項':>9}{'交互':>8}{'ΔCov':>9}{'残差':>9}")
for a, b_ in [("IS 2010-2020", "OOS 2021-26H1"), ("IS 2010-2020", "RECENT 2024-26H1"),
              ("OOS 2021-26H1", "RECENT 2024-26H1")]:
    s1, s2 = S[a], S[b_]
    dx, dL = s2["xb"] - s1["xb"], s2["Lb"] - s1["Lb"]
    t_x, t_l, t_i, t_c = dx * s1["Lb"], s1["xb"] * dL, dx * dL, s2["cov"] - s1["cov"]
    dR = s2["Rb"] - s1["Rb"]
    print(f"{a.split()[0]}->{b_.split()[0]:<26}{dR:>9.4f}{t_x:>9.4f}{t_l:>9.4f}"
          f"{t_i:>8.4f}{t_c:>9.4f}{dR-(t_x+t_l+t_i+t_c):>9.2e}")
s1, s2 = S["IS 2010-2020"], S["RECENT 2024-26H1"]
dx, dL = s2["xb"] - s1["xb"], s2["Lb"] - s1["Lb"]
t_x, t_l = dx * s1["Lb"], s1["xb"] * dL
print(f"\n[P5] x 項 {t_x:+.4f}（正か: {t_x>0}） / レバ項 {t_l:+.4f}（負か: {t_l<0}） / "
      f"|レバ|/|x| = {abs(t_l)/abs(t_x):.3f}（>=0.20 か: {abs(t_l)/abs(t_x)>=0.20}）")

print("\n" + "=" * 100)
print("§3 [H80-2] OOS 予測検定（帰無: x は年尺度でも定常 -> R は観測済みの幾何で予測できる）")
print("=" * 100)
for tgt in ["OOS 2021-26H1", "RECENT 2024-26H1"]:
    s1, s2 = S["IS 2010-2020"], S[tgt]
    pred = s1["xb"] * s2["Lb"] + s1["cov"]
    se_comb = np.sqrt((s1["sx"] * s2["Lb"]) ** 2 + s2["sr"] ** 2)
    diff = s2["Rb"] - pred
    print(f"{tgt:<18} pred {pred:+.4f}  realized {s2['Rb']:+.4f}  diff {diff:+.4f}"
          f"  se {se_comb:.4f}  t {diff/se_comb:+.2f}  MDE {Z_MDE*se_comb:.4f}"
          f"  -> {'定常と区別できない' if abs(diff) <= Z_MDE*se_comb else '定常は棄却'}")

print("\n" + "=" * 100)
print("§4 反証 C1 TIME 選択（x* = R/(1+b) を全本に拡張・選択ゼロ系）")
print("=" * 100)
print(f"{'窓':<18}{'n_all':>7}{'xs_bar[pp]':>12}{'se':>7}{'MDE':>7}{'R_bar(all)':>11}{'se':>8}"
      f"{'TIME率':>8}{'x_bar(dec)[pp]':>15}{'差[pp]':>9}")
for lab, m in WIN:
    w = df[m]
    sxs, n, G = cse(w.xg, w.day); srr, _, _ = cse(w.R, w.day)
    tr = (w.exit == "TIME").mean()
    print(f"{lab:<18}{n:>7}{100*w.xg.mean():>12.3f}{100*sxs:>7.3f}{100*Z_MDE*sxs:>7.3f}"
          f"{w.R.mean():>11.4f}{srr:>8.4f}{100*tr:>8.2f}{100*S[lab]['xb']:>15.3f}"
          f"{100*(w.xg.mean()-S[lab]['xb']):>9.3f}")

print("\n" + "=" * 100)
print("§5 反証 C2 組成（jh x side x wall_kind x b三分位(IS 定義)で IS 組成に再重み付け）")
print("=" * 100)
isw = df[df.year <= 2020]
qa, qb = isw.b.quantile([1/3, 2/3])
df["bt"] = np.where(df.b <= qa, 0, np.where(df.b <= qb, 1, 2))
df["cell"] = df.jh.astype(str) + "|" + df.side + "|" + df.wall_kind + "|" + df.bt.astype(str)
wi = isw.assign(cell=df.loc[isw.index, "cell"]).cell.value_counts(normalize=True)
dfd = df[df.exit.isin(["TP", "SL"])]
print(f"{'窓':<18}{'生 x_bar[pp]':>13}{'IS組成 x_bar[pp]':>18}{'差':>8}{'被覆セル':>10}{'被覆重み':>10}")
for lab, m in WIN:
    w = dfd[m[dfd.index]]
    g = w.groupby("cell").x.agg(["mean", "size"])
    wt = wi.reindex(g.index).dropna()
    g2 = g.reindex(wt.index)
    adj = float((g2["mean"] * wt).sum() / wt.sum())
    print(f"{lab:<18}{100*w.x.mean():>13.3f}{100*adj:>18.3f}{100*(adj-w.x.mean()):>8.3f}"
          f"{len(wt):>10}{wt.sum():>10.3f}")

print("\n" + "=" * 100)
print("§6 反証 C4 年ブロック置換（17 年を年単位で IS11/OOS6 に無作為割当・1000 回）")
print("=" * 100)
yrs = np.sort(df.year.unique()); rng = np.random.default_rng(80)
dd2 = df[df.exit.isin(["TP", "SL"])]
gy = dd2.groupby("year").x.agg(["sum", "size"])
obs = (gy.loc[gy.index >= 2021, "sum"].sum() / gy.loc[gy.index >= 2021, "size"].sum()
       - gy.loc[gy.index <= 2020, "sum"].sum() / gy.loc[gy.index <= 2020, "size"].sum())
null = []
for _ in range(1000):
    p = rng.permutation(yrs); A, B = p[:11], p[11:]
    a, b2 = gy.loc[A], gy.loc[B]
    null.append(b2["sum"].sum() / b2["size"].sum() - a["sum"].sum() / a["size"].sum())
null = np.array(null)
print(f"観測 Δx_bar(OOS-IS) = {100*obs:+.3f}pp / 年置換帰無 中心 {100*null.mean():+.3f}pp "
      f"sd {100*null.std():.3f}pp / z {(obs-null.mean())/null.std():+.2f} / "
      f"両側 p {(np.abs(null-null.mean())>=abs(obs-null.mean())).mean():.3f}")

print("\n" + "=" * 100)
print("§7 年別（D2 準拠: 一括で優位を語らない・年ごとに x_bar と ハードルを並べる）")
print("=" * 100)
print(f"{'年':>6}{'n_dec':>7}{'x_bar[pp]':>11}{'se':>7}{'L_bar':>7}{'R_bar':>9}"
      f"{'risk$':>7}{'risk_bp':>9}{'x_req[pp]':>10}{'x-x_req':>9}")
for y in yrs:
    w = dd2[dd2.year == y]
    sx, n, G = cse(w.x, w.day)
    print(f"{y:>6}{n:>7}{100*w.x.mean():>11.3f}{100*sx:>7.3f}{w.L.mean():>7.3f}"
          f"{w.R.mean():>9.4f}{w.risk.median():>7.2f}{w.risk_bp.median():>9.2f}"
          f"{100*w.xreq.mean():>10.3f}{100*(w.x.mean()-w.xreq.mean()):>9.3f}")
print(f"\n年別 x_bar>0 の年数: {sum(dd2[dd2.year==y].x.mean()>0 for y in yrs)}/{len(yrs)} / "
      f"x_bar>x_req の年数: {sum(dd2[dd2.year==y].x.mean()>dd2[dd2.year==y].xreq.mean() for y in yrs)}/{len(yrs)}")

print(f"\n[done] {time.time()-T0:.1f} s")
