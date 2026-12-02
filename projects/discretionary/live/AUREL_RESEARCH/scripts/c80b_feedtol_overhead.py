"""
cycle80b（c80 の続き・同サイクル内の自己反証と再帰属）— 事前固定（走る前に書いた）

【c80 で出た矛盾】私の x_bar は 在 -2.90／外 -2.54／近年 -1.05 pp。c27 の報告は -1.4／-1.4／-0.1 pp。
差はちょうど ft/(1+b)（ft = FEED_TOL/risk = 0.1/risk）。原因の候補:
 (i) c27 は RW 基準を q=(1-ft)/(1+b)（＝バリアが ft ずれた幾何）で取り、
 (ii) scan json の払い出しは TP=+b / SL=-1（ft=0）。
もし engine の**物理的な発火**が -(1-ft) と +(b+ft) なら、無ドリフト RW でも**記帳上の期待値は -ft**になる
（E[R] = p(1+b) - 1 = (1-ft) - 1 = -ft）。つまり R の負の一部は市場でなく**固定 USD の記帳オーバーヘッド**。
どちらが正しいかは**path で決着する**（仮定で決めない）。

【予測（Q1-Q6・走る前に固定）】
Q1 GATE-A: SL 本の min loR（足 0..hold）で「-1 に到達していない本」が**存在する**（> 5%）。
   発火が -1 なら 0% のはず。予測: 存在する（c68 の「min lo <= -(1-ft)+0.02 が 100%」と整合）。
Q2 GATE-B: 非 TP 本（SL/TIME）に「max hiR >= b だが TP になっていない本」が**存在する**（> 3%）。
   発火が b なら 0% のはず。
Q3 恒等式: R = x_true*(1+b) - ft が全本で機械精度（x_true = 1{TP} - (1-ft)/(1+b)）。
Q4 再帰属: 固定 USD オーバーヘッド（FEED_TOL 0.10 + spread 0.16 = 0.26 USD）/risk が
   **net 赤字の 60% 以上**を占める（＝この族は「技量不足」より「オーバーヘッド律速」）。予測 70-90%。
Q5 x_true（c27 系）は 3 窓すべて負。近年の改善（在 -> 近年）は**年ブロック置換の帰無の中**（p > 0.10）。
Q6 年内 risk 五分位で、net R はハードル 0.26/(risk*L) の低下ぶん**単調に改善**する（算術の帰結）。
   ただし x_true 自体は risk に対して単調でない（c27/c29 の「幾何で条件づけても Δμ ≈ 0」）。
【合否】Q1&Q2 両方が成立 -> 「発火は ft ずれ」を確定し ft 項を**コストとして**計上する。
片方でも 0% なら c27 の q が誤りで私の x_bar が正しい（＝ft 項は市場成分）。
【データ】refute_c2_fullpaths.npz（870650 足・hiR/loR・off）＋ refute_c4 json。読取りのみ・M5 scan なし。
"""
import json, time, numpy as np, pandas as pd

T0 = time.time()
SPREAD, FEED_TOL, Z = 0.16, 0.10, 2.80
B = "C:/Users/user/.aurel/memory/projects/discretionary/live/AUREL_RESEARCH"
d = json.load(open(f"{B}/data/refute_c4_scan_paths_2010_2026.json"))
df = pd.DataFrame(d["trades"]).sort_values("entry_time").reset_index(drop=True)
z = np.load(f"{B}/data/refute_c2_fullpaths.npz")
hi, lo, off = z["hiR"], z["loR"], z["off"]
assert len(off) == len(df) + 1 and off[-1] == len(hi), (len(off), len(df), off[-1], len(hi))

n = len(df)
hold = df["hold"].values
assert (np.diff(off) == hold + 1).all(), "off の区間長 != hold+1"
mn0 = np.array([lo[off[i]:off[i + 1]].min() for i in range(n)])       # 足 0..hold
mx0 = np.array([hi[off[i]:off[i + 1]].max() for i in range(n)])
mn1 = np.array([lo[off[i] + 1:off[i + 1]].min() if hold[i] >= 1 else np.nan for i in range(n)])
mx1 = np.array([hi[off[i] + 1:off[i + 1]].max() if hold[i] >= 1 else np.nan for i in range(n)])
df["mn0"], df["mx0"], df["mn1"], df["mx1"] = mn0, mx0, mn1, mx1
df["ft"] = FEED_TOL / df["risk"]
df["L"] = 1 + df["b"]
df["day"] = (df["entry_time"] // 86400).astype(np.int64)

print("=" * 100)
print("§A バリア幾何の決着（発火は -1 / +b か、-(1-ft) / +(b+ft) か）")
print("=" * 100)
sl = df[df.exit == "SL"]
print(f"SL 本 n={len(sl)}")
for lab, col in [("足 0..hold", "mn0"), ("足 1..hold", "mn1")]:
    v = sl[col].dropna()
    r1 = (v > -1.0).mean(); r2 = (v > -(1 - sl.loc[v.index, "ft"])).mean()
    print(f"  {lab}: min loR > -1 （公称壁に未到達）= {100*r1:.2f}%  / "
          f"min loR > -(1-ft) = {100*r2:.2f}%  / 中央値 {v.median():.3f} / p95 {v.quantile(.95):.3f}")
print(f"  [Q1] -1 未到達 > 5% か: {100*(sl.mn0 > -1).mean():.2f}% -> "
      f"{'成立' if (sl.mn0 > -1).mean() > 0.05 else '不成立'}")
nt = df[df.exit != "TP"]
reach_b = (nt.mx0 >= nt.b).mean(); reach_bft = (nt.mx0 >= nt.b + nt.ft).mean()
print(f"\n非 TP 本 n={len(nt)}: max hiR >= b なのに TP でない = {100*reach_b:.2f}% / "
      f">= b+ft = {100*reach_bft:.2f}%")
print(f"  [Q2] > 3% か: -> {'成立' if reach_b > 0.03 else '不成立'}")
tp = df[df.exit == "TP"]
print(f"TP 本 n={len(tp)}: max hiR >= b+ft-0.002 = {100*(tp.mx0 >= tp.b + tp.ft - 0.002).mean():.2f}% "
      f"（発火が b+ft なら ~100%） / >= b+2ft = {100*(tp.mx0 >= tp.b + 2*tp.ft).mean():.2f}%")
print(f"SL 本: min loR <= -(1-ft)-0.002 = {100*(sl.mn0 <= -(1-sl.ft)-0.002).mean():.2f}% "
      f"（発火が -(1-ft) なら ~100%）")

df["x_t"] = np.where(df.exit.isin(["TP", "SL"]),
                     (df.exit == "TP").astype(float) - (1 - df.ft) / df.L, np.nan)
dd = df[df.exit.isin(["TP", "SL"])].copy()
e = (dd.R - (dd.x_t * dd.L - dd.ft)).abs()
print(f"\n[Q3] 恒等式 R = x_true*(1+b) - ft : max |err| {e.max():.3e} / median {e.median():.3e} -> "
      f"{'PASS（json の R 丸め 1e-3 以内）' if e.max() <= 1e-3 else 'FAIL'}")


def cse(v, g):
    v = np.asarray(v, float); g = np.asarray(g); m = ~np.isnan(v); v, g = v[m], g[m]
    s = pd.Series(v - v.mean()).groupby(g).sum().values
    return float(np.sqrt((s**2).sum()) / len(v) * np.sqrt(len(s) / (len(s)-1))), len(v), len(s)


WIN = [("IS 2010-2020", dd.year <= 2020), ("OOS 2021-26H1", dd.year >= 2021),
       ("RECENT 2024-26H1", dd.year >= 2024)]
print("\n" + "=" * 100)
print("§B 再帰属  R_bar = x_true_bar*L_bar + Cov - ft_bar   /   net = R_bar - spread/risk")
print("=" * 100)
h = (f"{'窓':<18}{'n':>6}{'x_true[pp]':>11}{'se':>6}{'MDE':>6}{'*L':>8}{'Cov':>8}{'-ft':>8}"
     f"{'=R_bar':>8}{'-spread':>8}{'=net':>8}{'OH率':>7}{'市場率':>7}")
print(h); print("-" * len(h))
ACC = {}
for lab, m in WIN:
    w = dd[m]
    sx, nn, G = cse(w.x_t, w.day)
    xb, Lb, ftb = w.x_t.mean(), w.L.mean(), w.ft.mean()
    cov = (w.x_t * w.L).mean() - xb * Lb
    Rb = w.R.mean(); sp = (SPREAD / w.risk).mean(); net = Rb - sp
    oh = (ftb + sp) / (-net) if net < 0 else np.nan
    mk = (-(xb * Lb + cov)) / (-net) if net < 0 else np.nan
    ACC[lab] = dict(xb=xb, sx=sx, Lb=Lb, cov=cov, ftb=ftb, Rb=Rb, sp=sp, net=net, n=nn,
                    risk=w.risk.median())
    print(f"{lab:<18}{nn:>6}{100*xb:>11.3f}{100*sx:>6.3f}{100*Z*sx:>6.2f}{xb*Lb:>8.4f}"
          f"{cov:>8.4f}{-ftb:>8.4f}{Rb:>8.4f}{-sp:>8.4f}{net:>8.4f}{100*oh:>6.1f}%{100*mk:>6.1f}%")
print(f"\n[Q4] 固定 USD オーバーヘッド（FEED_TOL+spread = {FEED_TOL+SPREAD} USD/本）が net 赤字の "
      + " / ".join(f"{k.split()[0]} {100*(v['ftb']+v['sp'])/(-v['net']):.0f}%" for k, v in ACC.items())
      + f" -> {'Q4 成立(>=60%)' if all((v['ftb']+v['sp'])/(-v['net'])>=0.60 for v in ACC.values()) else 'Q4 不成立'}")
print("     R 単位の固定オーバーヘッド: " + " / ".join(
    f"{k.split()[0]} {v['ftb']+v['sp']:.4f}R（risk 中央値 {v['risk']:.2f} USD）" for k, v in ACC.items()))
print("     必要 x_true（損益分岐 = (FEED_TOL+spread)/(risk*L)）: " + " / ".join(
    f"{k.split()[0]} {100*((FEED_TOL+SPREAD)/(dd[m].risk*dd[m].L)).mean():.2f}pp" for (k, m) in WIN))

print("\n" + "=" * 100)
print("§C [Q5] 近年の x_true 改善は年ブロック置換の帰無の中か（年単位の交換可能性）")
print("=" * 100)
gy = dd.groupby("year").x_t.agg(["sum", "size"])
yrs = np.sort(dd.year.unique()); rng = np.random.default_rng(80)


def pm(k, sel):
    obs = (gy.loc[sel, "sum"].sum()/gy.loc[sel, "size"].sum()
           - gy.loc[~gy.index.isin(sel), "sum"].sum()/gy.loc[~gy.index.isin(sel), "size"].sum())
    nul = []
    for _ in range(2000):
        p = rng.permutation(yrs)[:k]
        a = gy.loc[p]; b2 = gy.loc[~gy.index.isin(p)]
        nul.append(a["sum"].sum()/a["size"].sum() - b2["sum"].sum()/b2["size"].sum())
    nul = np.array(nul)
    return obs, nul.mean(), nul.std(), (np.abs(nul-nul.mean()) >= abs(obs-nul.mean())).mean()


for lab, sel in [("OOS(6y) - IS(11y)", [y for y in yrs if y >= 2021]),
                 ("RECENT(3y) - 他(14y)", [y for y in yrs if y >= 2024]),
                 ("2025 単年 - 他(16y)", [2025])]:
    o, mu, sd, p = pm(len(sel), sel)
    print(f"{lab:<22} 観測 {100*o:+.3f}pp / 帰無 中心 {100*mu:+.3f} sd {100*sd:.3f} / "
          f"z {(o-mu)/sd:+.2f} / 両側 p {p:.3f}")

print("\n" + "=" * 100)
print("§D [Q6] 年内 risk 五分位（時代交絡を除く）: ハードルは幾何で下がるが x_true は動くか")
print("=" * 100)
dd["rq"] = dd.groupby("year").risk.transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
hh = (f"{'窓':<14}{'rq':>3}{'n':>6}{'risk$':>7}{'L':>6}{'x_true[pp]':>11}{'se':>6}"
      f"{'必要[pp]':>9}{'x-必要':>8}{'R_bar':>8}{'net':>8}")
print(hh); print("-" * len(hh))
for lab, m in WIN[:1] + WIN[1:]:
    w = dd[m]
    for q in range(5):
        s = w[w.rq == q]
        sx, nn, G = cse(s.x_t, s.day)
        req = ((FEED_TOL + SPREAD) / (s.risk * s.L)).mean()
        net = s.R.mean() - (SPREAD / s.risk).mean()
        print(f"{lab.split()[0]:<14}{q:>3}{nn:>6}{s.risk.median():>7.2f}{s.L.mean():>6.2f}"
              f"{100*s.x_t.mean():>11.3f}{100*sx:>6.3f}{100*req:>9.3f}"
              f"{100*(s.x_t.mean()-req):>8.3f}{s.R.mean():>8.4f}{net:>8.4f}")
    print()
sp_r = dd.groupby("rq").apply(lambda s: pd.Series(
    {"x_true": 100*s.x_t.mean(), "net": s.R.mean()-(SPREAD/s.risk).mean()}))
print("全窓プール:", sp_r.round(4).to_dict())
rho = dd[["risk", "x_t"]].dropna().corr(method="spearman").iloc[0, 1]
print(f"Spearman ρ(risk, x_true) = {rho:+.4f}（n {dd.x_t.notna().sum()}）")
print(f"\n[done] {time.time()-T0:.1f} s")
