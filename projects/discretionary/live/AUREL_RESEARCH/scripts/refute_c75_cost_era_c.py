# -*- coding: utf-8 -*-
"""
[反証レーン 2026-12-01 / C] A/B の続き。
  T1 **建設的**: 重なりの無い清浄な族（候補 144 準拠）で σ_design を測り直し、backlog 615 に答え直す。
       B 走 S4 で c75d の族は m=0.1/0.9 が実測 near 群と **57% 重なる**（= 帰無でなく複製）と判明。
       → 境界ずらし窓の族（lag 72..360 の 9 本）の重なり率を印字し、<10% の腕だけで
         族 sd・正しい床（cov 込み）・σ_design・設計保存帰無での較正を測る。
  T2 **コスト ×2**: FEED_TOL 0.1 → 0.2 USD をバリア判定と q_RW の両方に effect させて主セルと 2010-15 を再測。
       （c75 はコスト感度を一度も走らせていない。c73 の反証では Δμ について無害だったが Δx・層化版は未検査。）
  T3 **双子設計の 2 つの穴**: ① 抽出が復元ありで **重複 14.8%** → ユニーク双子足のみで再測
       ② donor 窓は ±28 日（未来の足を対照に使う）→ **後方のみ donor**（j < 親の entry）で再測（c74 の「後方のみ対照」の類推）
  T4 **c75 の実際の主統計量で era の選択補正**: A 走 R5 は naive の max|t| で p 0.13 だったが、
       c75 の見出しは **u 層化**の 2010-15 −1.83 (t −3.39)。層化推定子で同じ置換帰無（B=400）を取る。

== 事前固定（破断条件） ==
T1: 清浄族（重なり <10%）の r = 族 sd / 正しい床。**r < 1 → 水準定義の設計自由度は測れない＝クラスタ se が主統計**。
    r > 1.2 → σ_design 実在（その値で c73 主セルを読み直す）。1〜1.2 → 決着不能。
T2: **破断 = コスト ×2 で 在 strat Δx が |t| < 2 に落ちる、または符号が反転**。
T3: **破断 = ユニークのみ or 後方のみ で 在 strat |t| < 2**。
T4: **破断 = u 層化 max|t| 3.39 の選択補正 p > 0.05**（＝「2010-15 局在」は引用不能）。
較正: T4 の帰無の中心と sd を印字（c74 の教訓: 帰無の中心は 0 でない）。

データ = A 走キャッシュ（T1/T3/T4）＋ 再 simulate（T2 のみ）。M5 scan なし・発注なし・本番非編集。
書込は data/refute_c75_cost_era.md のみ。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c75_cost_era.md")
rng = np.random.default_rng(20261201)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

z = np.load(os.path.join(DATA, "refute_c75_twins.npz"))
Jf = z["Jf"]; x_tw = z["x_tw"]; day_tw = z["day_tw"]; yr_tw = z["yr_tw"]; near = z["near"]; ok = z["ok"]
dec_tw = z["dec_tw"]; T_tw = z["T_tw"]; hx = z["hx"]; lx = z["lx"]; R6 = z["R6"]; rk_f = z["rk_f"]
b_f = z["b_f"]; sg_f = z["sg_f"]; q_f = z["q_f"]; u = z["u"]; PAR = z["PAR"]
BASE = dec_tw & ok
IN = (yr_tw <= 2020) & BASE; OUTW = (yr_tw >= 2021) & BASE
e = np.nanquantile(u[BASE], np.linspace(0, 1, 11)); e[0] = -np.inf; e[-1] = np.inf
Q = np.full(len(u), -1, np.int64); fin = np.isfinite(u)
Q[fin] = np.clip(np.searchsorted(e, u[fin], side="right") - 1, 0, 9)

say(f"# [REFUTE c75 / C] 清浄族で 615 を再決着・コスト ×2・双子設計の穴・c75 の主統計量での era 選択補正 — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/refute_c75_cost_era_c.py・事前固定は docstring が正本・A 走キャッシュ・seed 20261201)")
say("")

def se_cl(h, cl=day_tw):
    use = np.flatnonzero(h != 0)
    if len(use) == 0: return np.nan
    _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
    return float(np.sqrt((np.bincount(inv, weights=h[use]) ** 2).sum()))

def infl(y, g, msk):
    yy = np.asarray(y, float); g1 = np.asarray(g, bool) & msk; g0 = (~np.asarray(g, bool)) & msk
    n1 = int(g1.sum()); n0 = int(g0.sum()); h = np.zeros(len(yy))
    if n1 < 10 or n0 < 10: return np.nan, h, n1
    m1 = yy[g1].mean(); m0 = yy[g0].mean()
    h[g1] = (yy[g1] - m1) / n1; h[g0] = -(yy[g0] - m0) / n0
    return m1 - m0, h, n1

def infl_strat(y, g, msk, strat, min_cell=10):
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    st = np.asarray(strat); idx = np.flatnonzero(mm); h = np.zeros(len(yy))
    labs = np.unique(st[mm]); labs = labs[labs >= 0]
    nq = {}; dq = {}
    for L in labs:
        sel = idx[st[idx] == L]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[L] = len(sel); dq[L] = (g1, g0)
    tot = sum(nq.values())
    if tot == 0: return np.nan, h
    delta = 0.0
    for L, n in nq.items():
        w = n / tot; g1, g0 = dq[L]
        m1 = yy[g1].mean(); m0 = yy[g0].mean(); delta += w * (m1 - m0)
        h[g1] = w * (yy[g1] - m1) / len(g1); h[g0] = -w * (yy[g0] - m0) / len(g0)
    return delta, h

# ================= T1: 清浄族（候補 144 準拠）で 615 を再決着 =================
say("## T1 — 重なりの無い清浄な族で σ_design を測り直す（B 走 S4: c75d の族は m=0.1/0.9 が near と 57% 重なる）")
HIz = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
HI = HIz["high"]; LO = HIz["low"]
sh = pd.Series(HI); sl = pd.Series(LO)
LAGS = (72, 108, 144, 180, 216, 252, 288, 324, 360)
say("")
say("| 腕（境界ずらし lag 本） | n_treat 在 | **near との重なり %** | Δx 在 pp | se pp | se/se_real | 清浄（<10%） |")
say("|---|---|---|---|---|---|---|")
dr, hr, _ = infl(x_tw, near, IN); sr = se_cl(hr)
arms = []
for lg in LAGS:
    H_ = sh.rolling(72).max().shift(1 + lg).to_numpy(); L_2 = sl.rolling(72).min().shift(1 + lg).to_numpy()
    h2 = H_[Jf]; l2 = L_2[Jf]
    okl = np.isfinite(h2) & np.isfinite(l2) & (h2 - l2 > 0)
    g = (np.minimum(np.abs(T_tw - h2), np.abs(T_tw - l2)) <= 0.25 * rk_f) & okl
    dp, hp, n1 = infl(x_tw, g, IN)
    ov = 100 * (g & near & IN).sum() / max((g & IN).sum(), 1)
    sp = se_cl(hp)
    arms.append((lg, dp, sp, hp, ov, g))
    say(f"| {lg} | {n1} | **{ov:.2f}** | {100*dp:+.2f} | {100*sp:.2f} | {sp/sr:.2f} | {ov < 10} |")
cl_arms = [a for a in arms if a[4] < 10]
say("")
say(f"清浄腕 {len(cl_arms)}/{len(arms)} 本（実測 se_real {100*sr:.2f} pp・実測 Δx {100*dr:+.2f} pp・名目 t {dr/sr:+.2f}）")
if len(cl_arms) >= 4:
    pts = np.array([a[1] for a in cl_arms]); ses = np.array([a[2] for a in cl_arms])
    Hs = np.array([a[3] for a in cl_arms])
    use = np.flatnonzero(np.abs(Hs).sum(0) != 0)
    _, inv = np.unique(day_tw[use], return_inverse=True); nc = inv.max() + 1
    AGG = np.stack([np.bincount(h[use], minlength=nc) if False else np.bincount(inv, weights=h[use], minlength=nc) for h in Hs])
    SIG = AGG @ AGG.T; k = len(pts)
    offd = (SIG.sum() - np.trace(SIG)) / (k * (k - 1))
    mse = float((ses ** 2).mean()); fl2 = mse - offd
    sd_obs = float(pts.std(ddof=1))
    r_c75 = sd_obs / np.sqrt(mse); r_ok = sd_obs / np.sqrt(max(fl2, 1e-18))
    sig = np.sqrt(max(sd_obs ** 2 - max(fl2, 0.0), 0.0))
    say("")
    say("| 族 | k | 族 sd pp | 床 sqrt(mean se²) | ρ̄ | 正しい床 pp | **r = 族sd/正しい床** | σ_design pp | 帰無 sd pp | **t** | 族平均 pp |")
    say("|---|---|---|---|---|---|---|---|---|---|---|")
    say(f"| 境界ずらし lag（清浄） | {k} | {100*sd_obs:.2f} | {100*np.sqrt(mse):.2f} | {offd/mse:+.3f} | {100*np.sqrt(max(fl2,0)):.2f} | "
        f"**{r_ok:.2f}** | {100*sig:.2f} | {100*np.sqrt(sr**2+sig**2):.2f} | **{dr/np.sqrt(sr**2+sig**2):+.2f}** | {100*pts.mean():+.2f} |")
    say("")
    say(f"- 判定（事前固定 T1）: r = {r_ok:.2f} → " + ("**< 1 ＝ 水準定義の設計自由度は測れない。クラスタ se が主統計**" if r_ok < 1 else ("**> 1.2 ＝ σ_design 実在**" if r_ok > 1.2 else "**1〜1.2 ＝ 決着不能**")))

# ================= T2: コスト ×2 =================
say("")
say("## T2 — コスト ×2（FEED_TOL 0.1 → 0.2 USD をバリア判定と q_RW の両方に）")
CL_ = HIz["close"]; TS = HIz["ts"].astype(np.int64)
MAXH = 288; AR = np.arange(1, MAXH + 1)
def simulate(j, sgn, rk, bb, ftv, chunk=1200):
    M = len(j); out = np.full(M, -1, np.int8)
    for st in range(0, M, chunk):
        s_ = slice(st, min(M, st + chunk)); jj = j[s_]; sg = sgn[s_]; rr = rk[s_]; bo = bb[s_]
        idx = jj[:, None] + AR[None, :]; hh = HI[idx]; ll = LO[idx]; ent = CL_[jj]
        slv = ent - sg * rr; tpv = ent + sg * bo * rr; buy = sg > 0
        sh_ = np.where(buy[:, None], ll <= (slv + ftv)[:, None], hh >= (slv - ftv)[:, None])
        th_ = np.where(buy[:, None], hh >= (tpv + ftv)[:, None], ll <= (tpv - ftv)[:, None])
        ks = np.where(sh_.any(1), sh_.argmax(1), 10**6); kt = np.where(th_.any(1), th_.argmax(1), 10**6)
        res = np.full(len(jj), -1, np.int8); res[kt < ks] = 1; res[(ks <= kt) & (ks < 10**6)] = 0
        out[s_] = res
    return out
t1 = time.time()
RS2 = simulate(Jf, sg_f, rk_f, b_f, ftv=0.2)
ft2 = 0.2 / rk_f; q2 = (1 - ft2) / (1 + b_f)
dec2 = RS2 >= 0; x2 = (RS2 == 1).astype(float) - q2
BASE2 = dec2 & ok
say(f"（再 simulate {time.time()-t1:.0f} s・決着率 {100*dec2.mean():.2f}% → コスト ×2 で {100*(dec2.mean()-dec_tw.mean()):+.2f} pp）")
say("")
say("| 窓/era | 推定子 | FT 0.1 Δx pp (t) | **FT 0.2 Δx pp (t)** | 変化 pp |")
say("|---|---|---|---|---|")
CELLS = [("在 2010-2020", yr_tw <= 2020), ("外 2021-26H1", yr_tw >= 2021), ("2010-15", yr_tw <= 2015),
         ("2016-20", (yr_tw >= 2016) & (yr_tw <= 2020)), ("2021-23", (yr_tw >= 2021) & (yr_tw <= 2023)), ("2024-26H1", yr_tw >= 2024)]
for cn, cm in CELLS:
    for nm in ("naive", "u 層化"):
        if nm == "naive":
            d1, h1, _ = infl(x_tw, near, cm & BASE); d2_, h2_, _ = infl(x2, near, cm & BASE2)
        else:
            d1, h1 = infl_strat(x_tw, near, cm & BASE, Q); d2_, h2_ = infl_strat(x2, near, cm & BASE2, Q)
        s1 = se_cl(h1); s2_ = se_cl(h2_)
        say(f"| {cn} | {nm} | {100*d1:+.2f} ({d1/s1:+.2f}) | **{100*d2_:+.2f} ({d2_/s2_:+.2f})** | {100*(d2_-d1):+.2f} |")

# ================= T3: 双子設計の 2 つの穴 =================
say("")
say("## T3 — 双子設計: 重複（復元抽出）と 未来 donor")
d_ = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
tr = pd.DataFrame(d_["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
te = tr["entry_time"].to_numpy(np.int64); ixp = np.searchsorted(TS, te)
BACK = Jf < ixp[PAR]
_, first = np.unique(Jf, return_index=True)
UNIQ = np.zeros(len(Jf), bool); UNIQ[first] = True
say("")
say(f"後方のみ donor（双子足 < 親 entry 足）の比率 **{100*BACK.mean():.1f}%**・ユニーク双子足のみ {100*UNIQ.mean():.1f}%")
say("")
say("| 部分集合 | 窓 | 推定子 | n | Δx pp | se pp | **t** |")
say("|---|---|---|---|---|---|---|")
for sn, sm in (("全体（c75）", np.ones(len(Jf), bool)), ("後方 donor のみ", BACK), ("ユニーク双子足のみ", UNIQ)):
    for wn, wm in (("在 2010-2020", yr_tw <= 2020), ("2010-15", yr_tw <= 2015)):
        for nm in ("naive", "u 層化"):
            msk = sm & wm & BASE
            if nm == "naive":
                dd, hh, _ = infl(x_tw, near, msk)
            else:
                dd, hh = infl_strat(x_tw, near, msk, Q)
            ss = se_cl(hh)
            say(f"| {sn} | {wn} | {nm} | {int(msk.sum())} | **{100*dd:+.2f}** | {100*ss:.2f} | **{dd/ss:+.2f}** |")

# ================= T4: c75 の実際の主統計量（u 層化）で era の選択補正 =================
say("")
say("## T4 — c75 の見出し統計量（**u 層化**）で era の max|t| 選択補正（era ラベルを日クラスタ単位で置換）")
ERAS = [("2010-15", yr_tw <= 2015), ("2016-20", (yr_tw >= 2016) & (yr_tw <= 2020)),
        ("2021-23", (yr_tw >= 2021) & (yr_tw <= 2023)), ("2024-26H1", yr_tw >= 2024)]
mb = np.flatnonzero(BASE)
days_u = np.unique(day_tw[mb])
era_of_day = np.zeros(len(days_u), np.int64)
for i, (en, em) in enumerate(ERAS):
    era_of_day[np.isin(days_u, np.unique(day_tw[em & BASE]))] = i
didx = np.searchsorted(days_u, day_tw[mb])
# 事前計算（層化推定子を bincount で高速に）
qq = Q[mb]; gg = near[mb].astype(np.int64); yy = x_tw[mb]
_, dinv = np.unique(day_tw[mb], return_inverse=True); ndc = dinv.max() + 1
NQ = 10
obs_t = []
def strat_t_fast(lab, era):
    sel = (lab == era)
    key = qq * 2 + gg
    kk = np.where(sel, key, -1)
    cnt = np.bincount(np.maximum(kk, 0), weights=sel.astype(float), minlength=2 * NQ)
    ssum = np.bincount(np.maximum(kk, 0), weights=np.where(sel, yy, 0.0), minlength=2 * NQ)
    n1 = cnt[1::2]; n0 = cnt[0::2]; s1 = ssum[1::2]; s0 = ssum[0::2]
    good = (n1 >= 10) & (n0 >= 10)
    if not good.any(): return np.nan
    tot = (n1[good] + n0[good]).sum()
    w = (n1 + n0) / tot
    m1 = np.divide(s1, np.maximum(n1, 1)); m0 = np.divide(s0, np.maximum(n0, 1))
    delta = float((w[good] * (m1[good] - m0[good])).sum())
    gq = good[qq]
    wq = w[qq]
    hh = np.where(sel & gq & (gg == 1), wq * (yy - m1[qq]) / np.maximum(n1[qq], 1),
         np.where(sel & gq & (gg == 0), -wq * (yy - m0[qq]) / np.maximum(n0[qq], 1), 0.0))
    agg = np.bincount(dinv, weights=hh, minlength=ndc)
    se = float(np.sqrt((agg ** 2).sum()))
    return delta / se if se > 0 else np.nan
lab0 = np.full(len(mb), -1, np.int64)
for i, (en, em) in enumerate(ERAS): lab0[em[mb]] = i
for i, (en, em) in enumerate(ERAS): obs_t.append(strat_t_fast(lab0, i))
obs_max = float(np.nanmax(np.abs(obs_t)))
say("")
say(f"- 実測（層化）4 era の t = {', '.join(f'{v:+.2f}' for v in obs_t)} → max|t| **{obs_max:.2f}**（c75 の −3.39 の再現）")
B = 400; nm_ = np.empty(B); nall = []
for bi in range(B):
    perm = rng.permutation(era_of_day); lab = perm[didx]
    ts_ = [abs(strat_t_fast(lab, i)) for i in range(4)]
    ts_ = [v for v in ts_ if np.isfinite(v)]
    nm_[bi] = max(ts_) if ts_ else 0.0
    nall.extend([strat_t_fast(lab, i) for i in range(4)] if bi < 100 else [])
pv = float((nm_ >= obs_max).mean())
nall = np.array([v for v in nall if np.isfinite(v)])
say(f"- 置換帰無 max|t|: 中央値 {np.median(nm_):.2f}・90% {np.quantile(nm_,0.9):.2f}・95% {np.quantile(nm_,0.95):.2f}・最大 {nm_.max():.2f}")
say(f"- 帰無の単セル t（最初 100 置換 ×4）: 中心 **{nall.mean():+.3f}**・sd **{nall.std(ddof=1):.3f}**（c74 の教訓: 帰無の中心は 0 でない）")
say(f"- **選択補正 p = {pv:.4f}**（B={B}）→ " + ("**破断（引用不能）**" if pv > 0.05 else "生き残り"))
say("")
say(f"（所要 {time.time()-t0:.0f} s）")
