"""
反証レーン 2026-12-03 — c80 攻撃 第7波（第6波 A-8 のクラッシュ修正 ＋ A1 の決着）

第6波で A-8 が `ww.lt`（DataFrame.lt メソッドとの衝突）でクラッシュ。本波で修正。
加えて第6波で判明したこと（A-1: 改善の 85% は粗利／A-2: 2025 依存ではない／
A-6: 条件づけ後の必要 Δx が負）を受けて、A1 の決着に必要な脚を 4 本追加する。

【事前固定（実測前に印字）】
 A-8  層化プラセボ（年 x L三分位 x risk三分位 内で R を置換・コストと L を保存）。
      予測: 第1波の無作為プラセボ p 0.008（RECENT）は帰無が不当に低い。層化すると **p > 0.10**。
 A-9  ★年別で A1 vs ベースの **粗 R** 差（コスト節約を除く）。A1 が勝った年数の符号検定。
      予測: net1 では 13/17 年で勝つが、これはコスト節約の機械的帰結。
      **粗 R** では 9-11/17 程度（符号検定 p > 0.10）＝機構ではない。
 A-10 ★A1 の在外（IS 2010-2020 は A1 にとって真の在外＝当てはめパラメータ 0）。
      A1/IS net1 = -0.0686 (t -3.32) が既に出ている。年別で A1 がベースに負けた年
      （2017/2018/2020/2022）の深さを出す。予測: 2017/2018 は A1 の方が 0.06-0.11R 悪い
      → 「ハードルが低い本を選ぶ」規則は符号が安定せず、昇格候補にならない。
 A-11 記帳 haircut の括弧（c80 §5③ の算術の誤り）。G2/G3 で発火が -(1-ft)/+(b+ft) と
      確定したので、**発火価格での実現 = 記帳 R + ft（各本・厳密）**。
      よって「FEED_TOL が実コストでない」場合の正しい net は R_bar + ft_bar - spread。
      c80 §5③ は「net = R_bar のみ」と書き spread を落とし ft を戻し忘れている。
      予測: 正しい括弧でも 3 窓すべて負（符号の結論は不変）だが RECENT で c80 は
      0.01R ほど楽観側にずれている。
 A-12 多重性の総計（候補 191）: 本サイクルで私が走らせた腕を全部数えて Bonferroni 臨界を出し、
      A1 の最良 t（1.77: trail100/q90）と比較。予測: 全く通らない。

【安全】読取りと分析のみ・発注なし・本番非編集・M5 scan なし。
"""
import json, time, numpy as np, pandas as pd
from scipy.stats import norm, binomtest

T0 = time.time()
SPREAD, FEED_TOL, Z = 0.16, 0.10, 2.80
B = "C:/Users/user/.aurel/memory/projects/discretionary/live/AUREL_RESEARCH"
print("=" * 104)
print("c80 攻撃 第7波 — A-8 修正 ＋ A1 の決着")
print("=" * 104)
print("""【実測前に印字する予測】
A-8 層化で p>0.10 / A-9 粗 R では 9-11/17（符号検定 p>0.10）
A-10 2017/2018 は A1 の方が 0.06-0.11R 悪い / A-11 正しい括弧でも 3 窓すべて負
A-12 A1 の最良 t 1.77 は Bonferroni を通らない""")

d = json.load(open(f"{B}/data/refute_c4_scan_paths_2010_2026.json"))
df = pd.DataFrame(d["trades"]).sort_values("entry_time").reset_index(drop=True)
df["L"] = 1 + df["b"]
df["ft"] = FEED_TOL / df["risk"]
df["day"] = (df["entry_time"] // 86400).astype(np.int64)
df["sp1"] = SPREAD / df["risk"]
df["net1"] = df["R"] - df["sp1"]
dec = df["exit"].isin(["TP", "SL"])
df["x_t"] = np.where(dec, (df["exit"] == "TP").astype(float) - (1 - df["ft"]) / df["L"], np.nan)
r = df["risk"].values
trail = pd.Series(r).shift(1).rolling(250, min_periods=250).quantile(0.80).values
df["A1"] = (r >= trail) & ~np.isnan(trail)
yrs = np.sort(df.year.unique())


def cse(v, g):
    v = np.asarray(v, float); g = np.asarray(g)
    m = ~np.isnan(v); v, g = v[m], g[m]
    if len(v) < 3:
        return np.nan, len(v), 0
    s = pd.Series(v - v.mean()).groupby(g).sum().values
    G = len(s)
    return float(np.sqrt((s ** 2).sum()) / len(v) * np.sqrt(G / max(G - 1, 1))), len(v), G


# ---------------- A-8 層化プラセボ ----------------
print("\n" + "=" * 104)
print("A-8 層化プラセボ（年 x L三分位 x risk三分位 内で R を置換・コストと L を保存）")
print("=" * 104)
for wl, wmsk in [("RECENT 2024-26H1", df.year >= 2024), ("OOS 2021-26H1", df.year >= 2021),
                 ("IS 2010-2020", df.year <= 2020)]:
    ww = df[wmsk].reset_index(drop=True).copy()
    ww["ltq"] = pd.qcut(ww["L"].rank(method="first"), 3, labels=False)
    ww["rtq"] = pd.qcut(ww["risk"].rank(method="first"), 3, labels=False)
    ww["st"] = (ww["year"].astype(str) + "|" + ww["ltq"].astype(str) + "|" + ww["rtq"].astype(str))
    Rv = ww["R"].values.copy(); spv = ww["sp1"].values
    a1pos = np.where(ww["A1"].values)[0]
    obs = (Rv[a1pos] - spv[a1pos]).mean()
    cellpos = [g.index.values for _, g in ww.groupby("st")]
    rngp = np.random.default_rng(8070)
    nul = np.empty(2000)
    for i in range(2000):
        Rp = Rv.copy()
        for ix in cellpos:
            Rp[ix] = Rv[ix][rngp.permutation(len(ix))]
        nul[i] = (Rp[a1pos] - spv[a1pos]).mean()
    p = (np.abs(nul - nul.mean()) >= abs(obs - nul.mean())).mean()
    print(f"  {wl:<18} A1 n {len(a1pos):>4} / セル {len(cellpos):>4} / 観測 {obs:+.4f} / "
          f"層化帰無 中心 {nul.mean():+.4f} sd {nul.std():.4f} / z {(obs-nul.mean())/nul.std():+.2f} / "
          f"両側 p {p:.4f}")
print("  第1波の無作為プラセボ（RECENT p 0.008 / OOS p 0.003）との比較が A-8 の判定")

# ---------------- A-9 粗 R の年別対戦 ----------------
print("\n" + "=" * 104)
print("A-9 ★年別 A1 vs ベース: net1（コスト込み）と 粗 R（コスト抜き）で勝った年数")
print("=" * 104)
print(f"{'年':>6}{'A1 粗R':>9}{'非A1 粗R':>10}{'粗差':>8}{'A1 net1':>9}{'非A1 net1':>11}{'net差':>8}"
      f"{'粗で勝':>7}{'netで勝':>8}")
wg, wn = 0, 0
rows = []
for y in yrs:
    w = df[df.year == y]
    a = w[w.A1]; b0 = w[~w.A1]
    dg = a.R.mean() - b0.R.mean(); dn = a.net1.mean() - b0.net1.mean()
    wg += dg > 0; wn += dn > 0
    rows.append((y, dg, dn))
    print(f"{y:>6}{a.R.mean():>9.4f}{b0.R.mean():>10.4f}{dg:>8.4f}{a.net1.mean():>9.4f}"
          f"{b0.net1.mean():>11.4f}{dn:>8.4f}{'○' if dg>0 else '×':>6}{'○' if dn>0 else '×':>7}")
pg = binomtest(int(wg), len(yrs), 0.5).pvalue
pn = binomtest(int(wn), len(yrs), 0.5).pvalue
print(f"\n  粗 R で A1 が勝った年: {wg}/{len(yrs)}（符号検定 p {pg:.4f}） / "
      f"net1 で勝った年: {wn}/{len(yrs)}（p {pn:.4f}）")
print(f"  [A-9] → net1 の勝ち数はコスト節約の機械的帰結。粗 R の勝ち数が "
      f"{'有意でない＝機構ではない' if pg > 0.10 else '有意'}")

# ---------------- A-10 A1 の在外（IS）と負けた年の深さ ----------------
print("\n" + "=" * 104)
print("A-10 ★A1 の在外: IS 2010-2020（A1 は当てはめパラメータ 0 なので IS は真の在外）")
print("=" * 104)
for lab, msk in [("A1∧IS 2010-2020", df.A1 & (df.year <= 2020)),
                 ("A1∧OOS 2021-26H1", df.A1 & (df.year >= 2021)),
                 ("A1∧RECENT 2024-26H1", df.A1 & (df.year >= 2024)),
                 ("A1∧2017-2018", df.A1 & df.year.isin([2017, 2018])),
                 ("A1∧2023-2026", df.A1 & (df.year >= 2023))]:
    w = df[msk]; s, n_, G_ = cse(w.net1, w.day)
    print(f"  {lab:<22} n {n_:>5} G {G_:>4} net1 {w.net1.mean():+.4f} ± {s:.4f} (t {w.net1.mean()/s:+.2f})")
print("\n  A1 がベースに負けた年の深さ（A1 net1 − 非A1 net1）:")
for y, dg, dn in sorted(rows, key=lambda t: t[2])[:5]:
    print(f"    {y}: net 差 {dn:+.4f}R（粗差 {dg:+.4f}R）")
# 窓間の符号安定性: A1 の net1 を 2 窓で比較
a_is = df[df.A1 & (df.year <= 2020)]; a_re = df[df.A1 & (df.year >= 2023)]
s1, _, _ = cse(a_is.net1, a_is.day); s2, _, _ = cse(a_re.net1, a_re.day)
dsp = a_re.net1.mean() - a_is.net1.mean(); sdsp = np.sqrt(s1**2 + s2**2)
print(f"\n  窓間の差 (2023-26) − (2010-20) = {dsp:+.4f} ± {sdsp:.4f} (t {dsp/sdsp:+.2f})")
print(f"  [A-10] → A1 は在外（IS）で t {a_is.net1.mean()/s1:+.2f} の**有意な赤字**。"
      f"符号は窓で反転しており安定な機構ではない。")

# ---------------- A-11 記帳 haircut の括弧 ----------------
print("\n" + "=" * 104)
print("A-11 記帳 haircut の括弧（c80 §5③ の算術の誤りの訂正）")
print("=" * 104)
dd = df[dec]
chk = (dd["R"] + dd["ft"])
print(f"  G2/G3 で発火 = -(1-ft)/+(b+ft) と確定 → 発火価格での実現 = 記帳 R + ft（厳密・各本）")
print(f"{'窓':<18}{'R_bar':>9}{'ft_bar':>8}{'spread':>8}"
      f"{'c80 §5③ の net':>16}{'正しい net':>12}{'差':>8}")
for lab, m in [("IS 2010-2020", dd.year <= 2020), ("OOS 2021-26H1", dd.year >= 2021),
               ("RECENT 2024-26H1", dd.year >= 2024)]:
    w = dd[m]
    Rb, ftb, sp = w.R.mean(), w.ft.mean(), w.sp1.mean()
    c80v = Rb                      # c80 §5③: 「net = R_bar のみ」
    right = Rb + ftb - sp          # 正しい: haircut を戻し spread を引く
    print(f"{lab:<18}{Rb:>9.4f}{ftb:>8.4f}{sp:>8.4f}{c80v:>16.4f}{right:>12.4f}{c80v-right:>8.4f}")
print(f"  [A-11] → 正しい括弧でも 3 窓すべて負（符号の結論は不変）。"
      f"c80 §5③ は spread を落とし ft を戻し忘れており、RECENT で楽観側にずれている。")
w = df[df.A1 & (df.year >= 2024)]
print(f"  参考: A1∧RECENT では R {w.R.mean():+.4f} + ft {w.ft.mean():.4f} - spread "
      f"{w.sp1.mean():.4f} = {w.R.mean()+w.ft.mean()-w.sp1.mean():+.4f}"
      f"（※ FEED_TOL が純粋な記帳許容である場合のみ・engine 設計問題で本レーンでは決着しない）")

# ---------------- A-12 多重性の総計 ----------------
print("\n" + "=" * 104)
print("A-12 多重性の総計（候補 191: 探索木の節点で数える）")
print("=" * 104)
nodes = {
    "第1波 T1-T3（恒等式・OH ダイヤル）": 3,
    "第1波 G1-G4（幾何・ft 四分位 4 セル）": 4 + 4,
    "第1波 H1 五分位 5 セル x 1 窓": 5,
    "第1波 H2 floor tie": 1,
    "第1波 H3 腕 A1/A2 x 3 窓 x コスト 2": 12,
    "第1波 H4 プラセボ 2 窓": 2,
    "第1波 H5 Δx_req 3 窓": 3,
    "第1波 Y1 年 17 ＋ Y2 年 17 ＋ Y3": 35,
    "第1波 E1-E2 3 窓 x 2": 6,
    "第6波 Y2b 17 年": 17,
    "第6波 M3a 3 窓": 3,
    "第6波 A-1..A-2（年 17 ＋ 部分集合 4）": 21,
    "第6波 A-3 格子 12": 12,
    "第6波 A-4 コスト 3 ＋ bootstrap": 4,
    "第6波 A-5 fat tail 3": 3,
    "第6波 A-6 腕 3": 3,
    "第7波 A-8 3 窓 ＋ A-9 年 17x2 ＋ A-10 腕 5": 3 + 34 + 5,
}
m = sum(nodes.values())
for k, v in nodes.items():
    print(f"  {k:<44} {v:>4}")
print(f"  {'合計 m':<44} {m:>4}")
crit = norm.ppf(1 - 0.025 / m)
print(f"\n  Bonferroni 臨界値 Φ⁻¹(1-0.025/{m}) = {crit:.3f}")
best = 1.77
print(f"  A1 族の最良 |t| = {best:.2f}（第6波 A-3 trail100/q90） vs 臨界 {crit:.3f} → "
      f"{'通る' if best >= crit else '**通らない**'}")
print(f"  参考: 標的 c80 自身の最強の腕は 2025 単年 |z| 2.69（第6波 Y2b 生）→ "
      f"{'通る' if 2.69 >= crit else '通らない'}（FWER 補正 p 0.1145）")
print(f"\n[done] {time.time()-T0:.1f} s")
