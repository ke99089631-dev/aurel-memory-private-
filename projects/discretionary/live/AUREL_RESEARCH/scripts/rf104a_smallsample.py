# -*- coding: utf-8 -*-
"""
[REFUTE] cycle104 / attack 1 - small-sample inference on the STORED 12 draws.
Pre-registered in data/rf104_prereg.md (R2, R3-power, R6). No data load, no new scan.

R2: c104c's `z` is (REAL-mean)/sd(ddof=1) with B=12 draws, compared against the NORMAL
    Bonferroni line 2.64. Two errors: (i) the null mean carries MC error sd/sqrt(B) so the
    denominator must be sd*sqrt(1+1/B); (ii) the reference law is t(B-1), not N(0,1).
R3: the headline contrast "only gold departs" is a difference-in-differences that was
    never tested. Build it by pairing draws, and compute the indices' power.
R6: pseudo-REAL calibration - put null draw i where REAL sits, build z from the other B-1.
Read-only.
"""
import json, os, math
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
J = json.load(open(os.path.join(D, "c104c_sign_null.json")))
C = J["cells"]
B = J["meta"]["ndraw"]
out = []
def P(s=""):
    out.append(str(s)); print(s)

# ---- exact Student-t tail via incomplete beta (no scipy dependency) ----
def betacf(a, b, x):
    MAXIT, EPS, FPMIN = 300, 3.0e-16, 1.0e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0; d = 1.0 - qab * x / qap
    if abs(d) < FPMIN: d = FPMIN
    d = 1.0 / d; h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN: d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN: c = FPMIN
        d = 1.0 / d; h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN: d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN: c = FPMIN
        d = 1.0 / d; de = d * c; h *= de
        if abs(de - 1.0) < EPS: break
    return h

def betai(a, b, x):
    if x <= 0.0: return 0.0
    if x >= 1.0: return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(lbeta) * betacf(a, b, x) / a
    return 1.0 - math.exp(lbeta) * betacf(b, a, 1.0 - x) / b

def t_sf2(t, df):
    """two-sided P(|T| > |t|) for Student t with df."""
    t = abs(float(t))
    return float(betai(0.5 * df, 0.5, df / (df + t * t)))

def t_crit(alpha2, df):
    """two-sided critical value for level alpha2, by bisection."""
    lo, hi = 0.0, 200.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if t_sf2(mid, df) > alpha2: lo = mid
        else: hi = mid
    return 0.5 * (lo + hi)

def norm_sf2(z):
    return math.erfc(abs(float(z)) / math.sqrt(2.0))

P("# [REFUTE] cycle104 / attack 1 - small-sample inference on c104c's stored draws")
P("")
P(f"B = {B} draws (seed {104304}). Nothing re-simulated here: this is c104c's own output, re-read.")
P("")

# ================= R2 =================
P("## R2  the reported `z` is a t(B-1) statistic, and the MC error of the null mean is missing")
P("")
FAM = len(C)
a_bonf = 0.05 / FAM
P(f"family = {FAM} cells -> Bonferroni two-sided alpha = 0.05/{FAM} = {a_bonf:.6f}")
lo, hi = 0.0, 20.0
for _ in range(200):
    mid = 0.5 * (lo + hi)
    if norm_sf2(mid) > a_bonf: lo = mid
    else: hi = mid
zc = 0.5 * (lo + hi)
tc = t_crit(a_bonf, B - 1)
P(f"  normal critical value  |z| > {zc:.3f}   <- the line c104 used (quoted as 2.64)")
P(f"  t({B-1}) critical value   |t| > {tc:.3f}   <- the correct line for B={B} draws")
P("")
P("| market | window | REAL-null | null sd | c104 `z` | **correct t** | two-sided p(t) | passes Bonferroni (t)? |")
P("|---|---|---|---|---|---|---|---|")
r2 = {}
infl = math.sqrt(1.0 + 1.0 / B)
for k, v in C.items():
    sym, w = k.split("|")
    t = v["diff"] / (v["null_sd"] * infl)
    p = t_sf2(t, B - 1)
    ok = "**YES**" if abs(t) > tc else "NO"
    r2[k] = dict(t=t, p=p, pass_bonf=bool(abs(t) > tc))
    P(f"| {sym} | {w} | {v['diff']:+.4f} | {v['null_sd']:.4f} | {v['z']:+.2f} | **{t:+.2f}** | {p:.4f} | {ok} |")
P("")
P(f"MC-error inflation of the denominator = sqrt(1+1/{B}) = {infl:.4f} (+{100*(infl-1):.1f}%).")
g_is, g_oos = r2["XAU|IS 2010-2017"], r2["XAU|OOS 2018-26H1"]
P("")
P(f"=> XAU **IS**  : t = {g_is['t']:+.2f} vs t({B-1}) Bonferroni line {tc:.3f}  -> "
  f"{'CLEARS' if g_is['pass_bonf'] else '**FAILS**'}  (raw two-sided p = {g_is['p']:.4f}, not < {a_bonf:.4f})")
P(f"=> XAU **OOS** : t = {g_oos['t']:+.2f} vs {tc:.3f} -> {'**CLEARS**' if g_oos['pass_bonf'] else 'FAILS'}")
P("")
P("**c104 の『6 セル族の Bonferroni 閾 |z|>2.64 を両窓でクリア』は破壊**: 12 draw で推定した sd を"
  f"正規分布の臨界値と比べたことによる。t(11) では在窓は通らない（素の両側 p = {g_is['p']:.4f} で、"
  f"族補正後の線 {a_bonf:.4f} に届かない）。")
P("")

# ================= R6 : pseudo-REAL calibration =================
P("## R6  pseudo-REAL calibration: is the `z` scale itself sound?")
P("")
P("For each cell, put null draw i where REAL sits and build t from the other B-1 draws")
P("(leave-one-out). Under the null these pseudo-t must look like t(B-2) - sd near 1.")
P("")
P("| market | window | pseudo-t mean | **pseudo-t sd** | max abs | frac abs>2.64 |")
P("|---|---|---|---|---|---|")
r6 = {}
allps = []
for k, v in C.items():
    sym, w = k.split("|")
    d = np.array(v["draws"], float)
    ts = []
    for i in range(len(d)):
        o = np.delete(d, i)
        s = o.std(ddof=1)
        ts.append((d[i] - o.mean()) / (s * math.sqrt(1.0 + 1.0 / len(o))))
    ts = np.array(ts); allps += list(ts)
    r6[k] = dict(mean=float(ts.mean()), sd=float(ts.std(ddof=1)), mx=float(np.abs(ts).max()),
                 frac=float((np.abs(ts) > 2.64).mean()))
    P(f"| {sym} | {w} | {ts.mean():+.3f} | **{ts.std(ddof=1):.3f}** | {np.abs(ts).max():.2f} | {(np.abs(ts)>2.64).mean():.3f} |")
allps = np.array(allps)
P("")
P(f"pooled over {len(allps)} pseudo-REALs: mean {allps.mean():+.3f}, sd {allps.std(ddof=1):.3f}, "
  f"frac |t|>2.64 = {(np.abs(allps)>2.64).mean():.3f} (nominal under t(10) = {t_sf2(2.64,10):.3f})")
P("")
P(("=> **私の攻撃 R6 は失敗 = z の尺度は健全**" if allps.std(ddof=1) <= 1.5 else
   "=> **破壊条件 4 発火 = z の尺度が壊れている**")
  + f"（擬似 t の sd = {allps.std(ddof=1):.3f}、事前固定の線 1.5）。問題は分布の裾と族の数だけで、"
  "符号置換帰無そのものは偏っていない。")
P("")

# ================= R3 : the contrast that was never tested =================
P("## R3  'only gold departs' is a difference-in-differences that c104 never tested")
P("")
P("Gold and index series are independent, so pair draw i of each to get the null of the")
P("DiD (diff_gold - diff_index) directly; sd matches sqrt(sd_g^2+sd_i^2).")
P("")
P("| contrast | diff_gold | diff_index | **DiD** | DiD null sd | t | p | separated? |")
P("|---|---|---|---|---|---|---|---|")
r3 = {}
pairs = [("XAU|IS 2010-2017", "US500|IS 2018-2021"), ("XAU|OOS 2018-26H1", "US500|OOS 2022-26H1"),
         ("XAU|IS 2010-2017", "US100|IS 2018-2021"), ("XAU|OOS 2018-26H1", "US100|OOS 2022-26H1")]
for kg, ki in pairs:
    g, i2 = C[kg], C[ki]
    dg = np.array(g["draws"], float); di = np.array(i2["draws"], float)
    # null distribution of the DiD statistic: (real_g - mu_g) - (real_i - mu_i) under H0
    nd = (dg - dg.mean()) - (di - di.mean())
    sd = float(nd.std(ddof=1)) * math.sqrt(1.0 + 1.0 / B)
    did = g["diff"] - i2["diff"]
    t = did / sd; p = t_sf2(t, B - 1)
    sep = "**YES**" if abs(t) > 1.9599639845400545 else "NO"
    r3[f"{kg} vs {ki}"] = dict(did=did, sd=sd, t=t, p=p)
    P(f"| {kg.split('|')[0]} {kg.split('|')[1][:3]} vs {ki.split('|')[0]} | {g['diff']:+.4f} | "
      f"{i2['diff']:+.4f} | **{did:+.4f}** | {sd:.4f} | {t:+.2f} | {p:.3f} | {sep} |")
P("")
nsep = sum(1 for v in r3.values() if abs(v["t"]) > 1.96)
P(f"=> {nsep}/4 の対比で |t| > 1.96。US500 との対比は**どちらの窓でも分離しない**。")
P("")
P("### R3b  指数の『帰無内』は検出力の不在（MDE 対 金の効果量）")
P("")
P("| market | window | n | null sd | MDE (2 sd) | 金の効果 0.085 を検出できるか | 乖離の符号 |")
P("|---|---|---|---|---|---|---|")
GOLD = 0.5 * (abs(C["XAU|IS 2010-2017"]["diff"]) + abs(C["XAU|OOS 2018-26H1"]["diff"]))
for k, v in C.items():
    if k.startswith("XAU"): continue
    sym, w = k.split("|")
    mde = 2.0 * v["null_sd"] * infl
    can = "**NO**" if mde > GOLD else "yes"
    P(f"| {sym} | {w} | {v['n']:,} | {v['null_sd']:.4f} | {mde:.4f} | {can} | {'-' if v['diff']<0 else '+'} |")
P("")
P(f"金の平均効果量 |0.085| に対し、指数 4 セルの MDE は {2*min(v['null_sd'] for k,v in C.items() if not k.startswith('XAU'))*infl:.3f}"
  f"〜{2*max(v['null_sd'] for k,v in C.items() if not k.startswith('XAU'))*infl:.3f}。")
P("**US500 は在外とも金と同符号（−）で、効果量は金の 1/3。検出力が無いので『帰無内』は『効果が無い』を意味しない。**")
P("")

# family-size audit
P("## R5-pre  族の大きさの再計算（c104 は 6 と申告）")
P("")
fam = {"c104 §1 の 4 spec x 6 cells": 24, "c104b A2 活動閾値 k x3": 3, "c104b A0 定義パリティ x2": 2,
       "c104 §5 尺度掃引 L x4 (x2 市場)": 8, "c104c 符号帰無 6 cells": 6}
tot = sum(fam.values())
for k, v in fam.items(): P(f"- {k}: **{v}**")
P(f"- 合計 = **{tot}** 本の ζ 推定が本サイクル内で走った（c104c の 6 はその部分集合）。")
P(f"- 族を {tot} とすると Bonferroni 両側 alpha = {0.05/tot:.5f} -> t({B-1}) 臨界 **{t_crit(0.05/tot, B-1):.3f}**")
lo, hi = 0.0, 20.0
for _ in range(200):
    mid = 0.5 * (lo + hi)
    if norm_sf2(mid) > 0.05 / tot: lo = mid
    else: hi = mid
P(f"  （正規基準なら |z| > {0.5*(lo+hi):.3f}）")
P(f"- この族だと **XAU 外の t = {g_oos['t']:+.2f} も t({B-1}) 臨界 {t_crit(0.05/tot, B-1):.3f} を通らない** "
  f"⇒ **NDRAW を増やす以外に救う道は無い**（df が足りない）。これが attack 2 の動機。")
P("")

json.dump(dict(B=B, bonf=dict(family6=FAM, alpha6=a_bonf, z_crit=zc, t_crit=tc,
                              family_full=tot, t_crit_full=t_crit(0.05 / tot, B - 1)),
               r2=r2, r6=dict(cells=r6, pooled_sd=float(allps.std(ddof=1)), pooled_mean=float(allps.mean())),
               r3=r3),
          open(os.path.join(D, "rf104a_smallsample.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf104a_smallsample_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf104a_smallsample_result.md / .json")
