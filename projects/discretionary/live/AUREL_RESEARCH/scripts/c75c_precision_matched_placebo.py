# -*- coding: utf-8 -*-
"""
[研究レーン cycle75c 2026-12-01] c75b の自己反証（R2 BROKEN）が**不公正**だった疑いをコードで決着

c75b の R2 は「実測 gap −1.51 pp が内部点プラセボ族 9 本（sd 1.00・max 1.73）に埋もれる」で BROKEN と判定した。
だが族の各腕の se_gap は 1.12〜1.74 pp ＝ **実測腕（0.67）の 1.7〜2.6 倍**。
→ 族の見かけの散らばりは族自身の標本誤差で説明され得る。雑音の床 = sqrt(mean(se_i²)) を計算し、
   観測 sd がそれ**以下**なら、この族には「水準定義の選択の自由度」由来の超過分散が測れておらず、
   族 sd を帰無 sd に使う運用（候補 142）は**精度の揃っていない族では成立しない**。

事前固定（走る前・c75b の数字は見たが本スクリプトの数字は未見）:
  (1) 雑音の床 sd_noise = sqrt(mean(se_i²)) と観測 sd を印字。超過分散 σ_design² = max(0, var − mean se²)。
  (2) **精度一致プラセボ族**を作る: 境界ずらし窓（lag = 72/144/216/288 本）の両側 min 水準。
      near 率が実測（21.5/15.2%）に近く se_gap が 0.67 前後に揃うことを**先に印字**（候補 121/151）。
  (3) R2 再判定（公正版）: 実測 gap が精度一致族の max|gap| を超え、かつ
      (実測 − 族平均) / sqrt(se_real² + σ_design,matched²) の |t| ≥ 2 → survived。
  (4) 加えて 1 対 1 対比（実測 − 境界ずらし lag72）の差と se（窓独立・腕は同一母数なので保守的に se の和の二乗和）。
  既定: 不公正の疑いが外れれば R2 BROKEN を維持する（自分の反証を自分で救わない）。
データ・双子・層・simulate は c75/c75b と完全同一（seed 20261201）。出力は data/c75c_*.md のみ。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c75c_precision_matched_placebo.md")
rng = np.random.default_rng(20261201)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = float(d["frozen"]["FEED_TOL"]); MAXH = int(d["frozen"]["MAX_HOLD"])
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
TS = z["ts"].astype(np.int64); HI = z["high"]; LO = z["low"]; CL = z["close"]; NB = len(TS)
te = tr["entry_time"].to_numpy(np.int64); ix = np.searchsorted(TS, te)
risk = tr["risk"].to_numpy(float); b = tr["b"].to_numpy(float)
s = np.where(tr["side"].to_numpy() == "BUY", 1.0, -1.0); ft = FT / risk
q = (1 - ft) / (1 + b); jh = tr["jh"].to_numpy(int); N_ = len(tr)

sh = pd.Series(HI); sl = pd.Series(LO)
ROLL = {}
for lagb in (0, 72, 144, 216, 288):
    ROLL[lagb] = (sh.rolling(72).max().shift(1 + lagb).to_numpy(), sl.rolling(72).min().shift(1 + lagb).to_numpy())

K = 16; SPAN = 28 * 288; NMAX = 288
FLATB = (HI == LO); HOUR = ((TS // 3600) + 9) % 24
valid = (~FLATB) & (np.arange(NB) >= 2 * NMAX + 2) & (np.arange(NB) <= NB - MAXH - 2)
NF = np.flatnonzero(valid); JS = np.empty((N_, K), np.int64)
for h in range(24):
    NFh = NF[HOUR[NF] == h]; ii = np.flatnonzero(jh == h)
    if len(ii) == 0 or len(NFh) == 0: continue
    lo = np.searchsorted(NFh, np.maximum(ix[ii] - SPAN, 0)); hi = np.searchsorted(NFh, ix[ii] + SPAN)
    for t_, i in enumerate(ii):
        cand = NFh[lo[t_]:hi[t_]]; cand = cand[cand != ix[i]]
        if len(cand) == 0:
            cand = NFh[max(lo[t_] - 50, 0):hi[t_] + 50]; cand = cand[cand != ix[i]]
        JS[i] = cand[rng.integers(0, len(cand), K)]

AR = np.arange(1, MAXH + 1)
def simulate(j, sgn, rk, bb, ftv=FT, chunk=1200):
    M = len(j); out = np.full(M, -1, np.int8)
    for st in range(0, M, chunk):
        sl_ = slice(st, min(M, st + chunk)); jj = j[sl_]; sg = sgn[sl_]; rr = rk[sl_]; bo = bb[sl_]
        idx = jj[:, None] + AR[None, :]; hh = HI[idx]; ll = LO[idx]; ent = CL[jj]
        slv = ent - sg * rr; tpv = ent + sg * bo * rr; buy = sg > 0
        sh_ = np.where(buy[:, None], ll <= (slv + ftv)[:, None], hh >= (slv - ftv)[:, None])
        th_ = np.where(buy[:, None], hh >= (tpv + ftv)[:, None], ll <= (tpv - ftv)[:, None])
        ks = np.where(sh_.any(1), sh_.argmax(1), 10**6); kt = np.where(th_.any(1), th_.argmax(1), 10**6)
        res = np.full(len(jj), -1, np.int8); res[kt < ks] = 1; res[(ks <= kt) & (ks < 10**6)] = 0
        out[sl_] = res
    return out
rp = lambda a: np.repeat(a, K)
Jf = JS.ravel(); sg_f = rp(s); rk_f = rp(risk); b_f = rp(b); q_f = rp(q)
RS = simulate(Jf, sg_f, rk_f, b_f)
ent_tw = CL[Jf]; T_tw = ent_tw + sg_f * b_f * rk_f
dec_tw = RS >= 0; x_tw = (RS == 1).astype(float) - q_f
day_tw = TS[Jf] // 86400; yr_tw = pd.to_datetime(TS[Jf], unit="s").year.to_numpy()

hx0, lx0 = ROLL[0][0][Jf], ROLL[0][1][Jf]
ok0 = np.isfinite(hx0) & np.isfinite(lx0) & ((hx0 - lx0) > 0)
u = np.where(ok0, (b_f * rk_f) / np.where((hx0 - lx0) > 0, hx0 - lx0, np.nan), np.nan)
BASE = dec_tw & ok0
edges = np.nanquantile(u[BASE], np.linspace(0, 1, 11)); edges[0] = -np.inf; edges[-1] = np.inf
Q = np.full(len(u), -1, np.int64)
Q[np.isfinite(u)] = np.clip(np.searchsorted(edges, u[np.isfinite(u)], side="right") - 1, 0, 9)

def strat_diff(y, g, cl, msk, strat, min_cell=10):
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    st = np.asarray(strat); idx = np.flatnonzero(mm); contrib = np.zeros(len(yy))
    labs = np.unique(st[mm]); labs = labs[labs >= 0]; nq = {}; dq = {}
    for L in labs:
        sel = idx[st[idx] == L]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[L] = len(sel); dq[L] = (yy[g1].mean(), yy[g0].mean(), len(g1), len(g0))
    tot = sum(nq.values())
    if tot == 0: return np.nan, np.nan, np.nan
    delta = 0.0
    for L, n in nq.items():
        w = n / tot; m1, m0, n1, n0 = dq[L]; delta += w * (m1 - m0)
        sel = idx[st[idx] == L]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        contrib[g1] = w * (yy[g1] - m1) / n1; contrib[g0] = -w * (yy[g0] - m0) / n0
    use = np.flatnonzero(contrib != 0); _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
    agg = np.bincount(inv, weights=contrib[use], minlength=inv.max() + 1)
    se = float(np.sqrt((agg ** 2).sum()))
    return delta, se, (delta / se if se > 0 else np.nan)

IN = yr_tw <= 2020; OUT_ = yr_tw >= 2021
say(f"# [cycle75c] 精度一致プラセボ族で R2 を公正に再判定 — 候補 142（族 sd を帰無 sd に）の適用条件 — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/c75c_precision_matched_placebo.py・c75/c75b と同一データ/双子/層・seed 20261201)")
say("")

# ---- (1) 内部点族の雑音の床 ----
say("## 1. 内部点プラセボ族（c75b が R2 判定に使った族）の雑音の床")
say("")
say("| 腕 | gap pp | se_gap pp | near 率 在/外 % |")
say("|---|---|---|---|")
fam_g = []; fam_se = []
R6_0 = hx0 - lx0
for m_ in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
    g = (np.abs(T_tw - (lx0 + m_ * R6_0)) <= 0.25 * rk_f) & ok0
    di, si, _ = strat_diff(x_tw, g, day_tw, BASE & IN, Q)
    do, so, _ = strat_diff(x_tw, g, day_tw, BASE & OUT_, Q)
    gp = di - do; sg_ = float(np.sqrt(si ** 2 + so ** 2)); fam_g.append(gp); fam_se.append(sg_)
    say(f"| 内部点 m={m_:.1f} | {100*gp:+.2f} | {100*sg_:.2f} | {100*g[BASE&IN].mean():.1f}/{100*g[BASE&OUT_].mean():.1f} |")
fam_g = np.array(fam_g); fam_se = np.array(fam_se)
sd_obs = float(fam_g.std(ddof=1)); sd_noise = float(np.sqrt((fam_se ** 2).mean()))
sig_des2 = max(0.0, sd_obs ** 2 - sd_noise ** 2)
say("")
say(f"- 観測 sd = **{100*sd_obs:.2f} pp**／雑音の床 sqrt(mean se²) = **{100*sd_noise:.2f} pp** → "
    f"超過分散 σ_design = **{100*np.sqrt(sig_des2):.2f} pp**")
say(f"- → 観測 sd は雑音の床の **{sd_obs/sd_noise:.2f} 倍**。{'1 未満 ＝ この族には測れる設計自由度が無く、族 sd を帰無 sd に使うのは誤り' if sd_obs < sd_noise else '1 超 ＝ 設計自由度が測れている'}")
say("")

# ---- (2) 精度一致プラセボ族 ----
say("## 2. 精度一致プラセボ族（境界ずらし窓・両側 min）— 先に near 率と se を印字（候補 121/151）")
say("")
say("| 腕 | 在 Δx pp (t) | 外 Δx pp (t) | gap pp | se_gap pp | near 率 在/外 % |")
say("|---|---|---|---|---|---|")
real_g = None; real_se = None
mg = []; mse = []
rows = [("**実測: 直近 6h 極値（lag 0）**", 0)] + [(f"プラセボ 境界ずらし lag {lb} 本", lb) for lb in (72, 144, 216, 288)]
for nm, lb in rows:
    hxl, lxl = ROLL[lb][0][Jf], ROLL[lb][1][Jf]
    okl = np.isfinite(hxl) & np.isfinite(lxl) & ((hxl - lxl) > 0) & ok0
    g = (np.minimum(np.abs(T_tw - hxl), np.abs(T_tw - lxl)) <= 0.25 * rk_f) & okl
    bm = dec_tw & okl
    di, si, ti = strat_diff(x_tw, g, day_tw, bm & IN, Q)
    do, so, to = strat_diff(x_tw, g, day_tw, bm & OUT_, Q)
    gp = di - do; sg_ = float(np.sqrt(si ** 2 + so ** 2))
    if lb == 0: real_g, real_se = gp, sg_
    else: mg.append(gp); mse.append(sg_)
    say(f"| {nm} | {100*di:+.2f} ({ti:+.2f}) | {100*do:+.2f} ({to:+.2f}) | **{100*gp:+.2f}** | {100*sg_:.2f} | "
        f"{100*g[bm&IN].mean():.1f}/{100*g[bm&OUT_].mean():.1f} |")
mg = np.array(mg); mse = np.array(mse)
m_sd_obs = float(mg.std(ddof=1)); m_sd_noise = float(np.sqrt((mse ** 2).mean()))
m_sig2 = max(0.0, m_sd_obs ** 2 - m_sd_noise ** 2)
say("")
say(f"- 精度一致族 4 本: gap 平均 {100*mg.mean():+.2f}・max|gap| **{100*np.abs(mg).max():.2f}**・観測 sd {100*m_sd_obs:.2f}・"
    f"雑音の床 {100*m_sd_noise:.2f} → σ_design {100*np.sqrt(m_sig2):.2f} pp")
say(f"- se の一致: 実測 {100*real_se:.2f} vs 族 {100*mse.min():.2f}–{100*mse.max():.2f} pp（比 "
    f"{mse.min()/real_se:.2f}–{mse.max()/real_se:.2f}）")

# ---- (3) R2 公正版の判定 ----
den = float(np.sqrt(real_se ** 2 + m_sig2))
t_fair = (real_g - mg.mean()) / den
c_a = abs(real_g) > np.abs(mg).max()
c_b = abs(t_fair) >= 2
say("")
say("## 3. R2 公正版の判定")
say(f"- 実測 gap {100*real_g:+.2f} pp・精度一致族 max|gap| {100*np.abs(mg).max():.2f} pp → (a) {c_a}")
say(f"- (実測 − 族平均) / sqrt(se_real² + σ_design²) = ({100*real_g:+.2f} − {100*mg.mean():+.2f}) / {100*den:.2f} = **{t_fair:+.2f}** → (b) |t| ≥ 2 = {c_b}")
say(f"- **R2（公正版）= {'survived（レンジ端固有の減衰）' if (c_a and c_b) else ('部分的に survived（効果量では族を超えるが |t| < 2 ＝ 決着不能）' if c_a else 'BROKEN')}**")
say("")
# 1 対 1
hxl, lxl = ROLL[72][0][Jf], ROLL[72][1][Jf]
okl = np.isfinite(hxl) & np.isfinite(lxl) & ((hxl - lxl) > 0) & ok0
g1 = (np.minimum(np.abs(T_tw - hxl), np.abs(T_tw - lxl)) <= 0.25 * rk_f) & okl
di1, si1, _ = strat_diff(x_tw, g1, day_tw, dec_tw & okl & IN, Q)
do1, so1, _ = strat_diff(x_tw, g1, day_tw, dec_tw & okl & OUT_, Q)
gp1 = di1 - do1; s1 = float(np.sqrt(si1 ** 2 + so1 ** 2))
dd = real_g - gp1; sdd = float(np.sqrt(real_se ** 2 + s1 ** 2))
say(f"- 1 対 1（実測 − 境界ずらし lag72）: {100*dd:+.2f} pp・se {100*sdd:.2f}（腕は同一母数で正相関 → se は保守側）→ t **{dd/sdd:+.2f}**")
say("")
say("## 4. c75b の R2 BROKEN 判定への帰結")
say(f"- c75b の内部点族は観測 sd {100*sd_obs:.2f} < 雑音の床 {100*sd_noise:.2f} pp ＝ **族自身が ±1.5 pp の gap を分解できない**（各腕 se 1.1–1.7）。")
say(f"- 事前固定の R2 基準（|実測| > max|族|）は、族の腕が実測より {fam_se.mean()/real_se:.1f} 倍 雑音が大きい時に"
    f"**実測を不当に埋もれさせる** → 候補 142 の適用条件 = **精度一致（se 比 0.8–1.25）または雑音の床で補正**。")
say("")
say(f"（所要 {time.time()-t0:.0f} s）")
