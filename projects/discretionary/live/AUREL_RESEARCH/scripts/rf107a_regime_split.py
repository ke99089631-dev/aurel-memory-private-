# -*- coding: utf-8 -*-
"""
rf107a - K-R1 + K-R2.

cycle107 §9 permanently rejects the whole lag-1 binary-Markov sign class using two numbers, BOTH
pooled over OOS 2018-2026H1:
   (i) the required zeta displacement gap = 0.0873
  (ii) rev(2) = 0.5058 > 0.5
cycle105 1-6 already showed reversal halved from 2021, and cycle107 1-5 itself registered candidate
326 (do not cut / pool across the calendar). So: do the constraint and the target live in the same
years?

A. per-year zeta_real, zeta_iid (20 draws), gap, with b_V / b_phi printed (Fieller guard).
B. per-year rev(1), rev(2) - pure counting, no regression.
C. day-block bootstrap of pooled rev(2) (2000 reps) -> is "> 0.5" resolvable at all.
D. gap mass accounting against the pre-registered K-R1 threshold.

prep / rng_of / ols_cluster / demean verbatim from c107c (= c105b).
Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5. No R, no orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(7010701)
STEP, LW, GP = 17, 274, 15
WW = LW + GP - 1
NIID = 20
out = []
def P(s=""):
    out.append(str(s)); print(s)

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

def demean(x, g):
    u, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=x, minlength=len(u)); c = np.bincount(inv, minlength=len(u))
    return x - (s / c)[inv]

def ols_cluster(Y, X, cl):
    A = np.column_stack([np.ones(len(Y)), X])
    XtX_i = np.linalg.pinv(A.T @ A); b = XtX_i @ (A.T @ Y); u = Y - A @ b
    o = np.argsort(cl, kind="stable"); c = cl[o]
    chg = np.flatnonzero(np.r_[True, c[1:] != c[:-1]]); G = len(chg)
    Au = A[o] * u[o][:, None]
    cs = np.cumsum(np.r_[np.zeros((1, Au.shape[1])), Au], axis=0)
    S = cs[np.r_[chg[1:], len(c)]] - cs[chg]
    V = XtX_i @ (S.T @ S) @ XtX_i * (G / max(G - 1, 1))
    return b, V, G

def prep():
    z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
    c = z["close"].astype(float); ts = z["ts"].astype(np.int64)
    dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
    act = (mag > 0).astype(float)
    S = roll_sum(mag, LW); N = roll_sum(act, LW)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    WK = roll_sum(((dow == 0) | (dow == 6)).astype(float), LW)
    pos = np.arange(WW + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64); day = (t // 86400).astype(np.int64)
    j = pos - GP
    V = S[j] / LW; PHI = N[j] / LW; price = c[pos]; wkf = WK[j] / LW
    base = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0) & (wkf <= 0.0)
    return dict(c=c, ts=ts, dc=dc, mag=mag, pos=pos, yr=yr, hr=hr, day=day, V=V, PHI=PHI,
                price=price, base=base, Vbar=S / LW,
                yrb=ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970,
                dayb=(ts // 86400).astype(np.int64),
                wkend=(dow == 0) | (dow == 6))

def rng_of(level, pos):
    r = np.full(len(pos), np.nan)
    for s in range(0, len(pos), 20000):
        e = min(s + 20000, len(pos)); ix = (pos[s:e] - WW)[:, None] + np.arange(LW)[None, :]
        blk = level[ix]; r[s:e] = blk.max(1) - blk.min(1)
    return r

d = prep()
mag, dc = d["mag"], d["dc"]
nz = mag > 0; nzi = np.flatnonzero(nz)

def coef(mk, RG):
    """returns (b_V, b_phi, se_bV, zeta_or_nan, n, G). Fieller guard: zeta=nan if |b_V| < 3 se."""
    ok = mk & np.isfinite(RG) & (RG > 0)
    n = int(ok.sum())
    if n < 500:
        return (np.nan,) * 4 + (n, 0)
    Y = np.log(RG[ok] / d["price"][ok]); g = d["yr"][ok] * 100 + d["hr"][ok]
    b, V, G = ols_cluster(demean(Y, g),
                          np.column_stack([demean(np.log(d["V"][ok]), g),
                                           demean(np.log(d["PHI"][ok]), g),
                                           demean(np.log(d["price"][ok]), g)]), d["day"][ok])
    se_bV = float(np.sqrt(max(V[1, 1], 0.0)))
    zeta = 1.0 + b[2] / b[1] if abs(b[1]) > 3 * se_bV else np.nan
    return float(b[1]), float(b[2]), se_bV, float(zeta), n, int(G)

def iid_signs(r):
    s = np.zeros(len(mag)); s[nzi] = np.where(r.random(len(nzi)) < 0.5, -1.0, 1.0); return s

def rev_h(h, mask_bars, s):
    ok = np.zeros(len(mag), bool); ok[:-h] = mask_bars[:-h] & nz[h:]
    i = np.flatnonzero(ok)
    return float((s[i] != s[i + h]).mean()), int(len(i)), i

P("# rf107a - do the forbidding constraint and the thing to be explained live in the same years?")
P("")
P(f"L={LW}, GAP={GP}, STEP={STEP}, NIID={NIID}, seed 7010701. Pre-registration `data/rf107_prereg.md`.")
P("")

# ---------------------------------------------------------------- A/B per-year
YEARS = list(range(2010, 2027))
real_lvl = np.cumsum(mag * np.sign(dc))
RG_real = rng_of(real_lvl, d["pos"])
RG_iid = [rng_of(np.cumsum(mag * iid_signs(rng)), d["pos"]) for _ in range(NIID)]

PY = {}
P("## A+B. Per-year: zeta (real vs iid null), gap, and the reversal fingerprint")
P("")
P("| year | n win | b_V (se) | b_phi | zeta REAL | zeta iid (mean, sd) | **gap** | gap/sd | rev(1) | **rev(2)** | n rev |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
for Y in YEARS:
    mk = d["base"] & (d["yr"] == Y)
    if mk.sum() < 500:
        continue
    bV, bP, se, zr, n, G = coef(mk, RG_real)
    zs = np.array([coef(mk, R)[3] for R in RG_iid], float)
    zs_ok = zs[np.isfinite(zs)]
    mu = float(zs_ok.mean()) if len(zs_ok) else np.nan
    sd = float(zs_ok.std(ddof=1)) if len(zs_ok) > 1 else np.nan
    gap = mu - zr if np.isfinite(zr) and np.isfinite(mu) else np.nan
    mb = nz & (d["yrb"] == Y) & np.isfinite(d["Vbar"]) & (~d["wkend"])
    r1, n1, _ = rev_h(1, mb, np.sign(dc))
    r2, n2, _ = rev_h(2, mb, np.sign(dc))
    PY[Y] = dict(n=n, bV=bV, se_bV=se, bPHI=bP, zeta_real=zr, zeta_iid_mean=mu, zeta_iid_sd=sd,
                 gap=float(gap) if np.isfinite(gap) else None, rev1=r1, rev2=r2, n_rev2=n2,
                 n_iid_ok=int(len(zs_ok)))
    zrs = f"{zr:+.4f}" if np.isfinite(zr) else "**n/a**"
    gps = f"**{gap:+.4f}**" if np.isfinite(gap) else "n/a"
    gsd = f"{gap/sd:+.1f}" if np.isfinite(gap) and np.isfinite(sd) and sd > 0 else "-"
    P(f"| {Y} | {n:,} | {bV:+.4f} ({se:.4f}) | {bP:+.4f} | {zrs} | {mu:+.4f}, {sd:.4f} | {gps} | {gsd} "
      f"| {r1:.4f} | **{r2:.4f}** | {n2:,} |")
P("")

for wn, lo, hi in (("IS 2010-2017", 2010, 2017), ("OOS 2018-2026H1", 2018, 2026)):
    mk = d["base"] & (d["yr"] >= lo) & (d["yr"] <= hi)
    bV, bP, se, zr, n, G = coef(mk, RG_real)
    zs = np.array([coef(mk, R)[3] for R in RG_iid], float)
    mb = nz & (d["yrb"] >= lo) & (d["yrb"] <= hi) & np.isfinite(d["Vbar"]) & (~d["wkend"])
    r1, _, _ = rev_h(1, mb, np.sign(dc)); r2, n2, _ = rev_h(2, mb, np.sign(dc))
    PY[wn] = dict(n=n, zeta_real=zr, zeta_iid_mean=float(zs.mean()), zeta_iid_sd=float(zs.std(ddof=1)),
                  gap=float(zs.mean() - zr), rev1=r1, rev2=r2, n_rev2=n2)
    P(f"- **{wn} pooled (my replication)**: zeta REAL {zr:+.4f}, iid {zs.mean():+.4f} "
      f"(sd {zs.std(ddof=1):.4f}), gap **{zs.mean()-zr:+.4f}**, rev(1) {r1:.4f}, rev(2) **{r2:.4f}** "
      f"(n={n2:,})")
P("")
P(f"(c107b reported IS gap +0.1104 / OOS gap +0.0873 and rev(2)=0.5058; replication check above.) "
  f"[{time.time()-T0:.1f}s]")
P("")

# ---------------------------------------------------------------- C bootstrap
P("## C. K-R2 - day-block bootstrap of pooled rev(2) (2000 reps, whole UTC days resampled)")
P("")
BS = {}
for wn, lo, hi in (("IS 2010-2017", 2010, 2017), ("OOS 2018-2026H1", 2018, 2026)):
    mb = nz & (d["yrb"] >= lo) & (d["yrb"] <= hi) & np.isfinite(d["Vbar"]) & (~d["wkend"])
    for h in (1, 2):
        r, nn, idx = rev_h(h, mb, np.sign(dc))
        hit = (np.sign(dc)[idx] != np.sign(dc)[idx + h]).astype(np.float64)
        dayi = d["dayb"][idx]
        ud, inv = np.unique(dayi, return_inverse=True)
        ssum = np.bincount(inv, weights=hit, minlength=len(ud))
        scnt = np.bincount(inv, minlength=len(ud)).astype(np.float64)
        B = 2000
        pick = rng.integers(0, len(ud), size=(B, len(ud)))
        bs = ssum[pick].sum(1) / scnt[pick].sum(1)
        lo_, hi_ = np.quantile(bs, [0.05, 0.95])
        BS[f"{wn}|h={h}"] = dict(point=r, n=nn, ndays=int(len(ud)), ci90=[float(lo_), float(hi_)],
                                 se=float(bs.std(ddof=1)),
                                 p_gt_half=float((bs <= 0.5).mean()))
        P(f"- **{wn} rev({h})** = {r:.4f}  (n={nn:,}, {len(ud):,} days)  "
          f"block-bootstrap se **{bs.std(ddof=1):.4f}**, 90% CI **[{lo_:.4f}, {hi_:.4f}]**, "
          f"bootstrap share <= 0.5000 = **{(bs<=0.5).mean():.3f}**")
P("")
kr2 = BS["OOS 2018-2026H1|h=2"]["ci90"]
fired2 = (kr2[0] <= 0.5 <= kr2[1])
P(f"**K-R2 verdict**: OOS rev(2) 90% CI {'COVERS' if fired2 else 'excludes'} 0.5000 => "
  f"{'**FIRES - the >0.5 support is not resolvable**' if fired2 else 'does not fire'}")
P("")

# ---------------------------------------------------------------- D gap-mass accounting
P("## D. K-R1 - gap-mass accounting (pre-registered threshold: >= 50% of positive gap mass in years with rev(2) <= 0.5)")
P("")
KR1 = {}
for wn, lo, hi in (("IS 2010-2017", 2010, 2017), ("OOS 2018-2026H1", 2018, 2026)):
    ys = [Y for Y in YEARS if lo <= Y <= hi and Y in PY and PY[Y]["gap"] is not None]
    gp = np.array([max(PY[Y]["gap"], 0.0) for Y in ys])
    r2 = np.array([PY[Y]["rev2"] for Y in ys])
    tot = gp.sum()
    bad = gp[r2 <= 0.5].sum()
    share = float(bad / tot) if tot > 0 else float("nan")
    npos = int((np.array([PY[Y]["gap"] for Y in ys]) > 0).sum())
    KR1[wn] = dict(years=ys, share_gapmass_rev2_le_half=share, n_years=len(ys), n_pos_gap=npos,
                   n_years_rev2_le_half=int((r2 <= 0.5).sum()),
                   gap_by_year={str(Y): PY[Y]["gap"] for Y in ys},
                   rev2_by_year={str(Y): PY[Y]["rev2"] for Y in ys})
    P(f"- **{wn}**: {len(ys)} usable years, {npos} with gap>0, "
      f"**{int((r2<=0.5).sum())}/{len(ys)} years have rev(2) <= 0.5000**, "
      f"share of positive gap mass sitting in those years = **{100*share:.1f}%**")
P("")
fired1 = KR1["OOS 2018-2026H1"]["share_gapmass_rev2_le_half"] >= 0.50
P(f"**K-R1 verdict (OOS)**: {100*KR1['OOS 2018-2026H1']['share_gapmass_rev2_le_half']:.1f}% "
  f"{'>=' if fired1 else '<'} 50% => {'**FIRES**' if fired1 else 'does not fire'}")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(L=LW, GAP=GP, STEP=STEP, NIID=NIID, seed=7010701, boot=2000,
                         prereg="data/rf107_prereg.md", runtime_s=round(time.time() - T0, 1)),
               per_year=PY, bootstrap=BS, kr1=KR1,
               kr2_fires=bool(fired2), kr1_fires=bool(fired1)),
          open(os.path.join(D, "rf107a_regime_split.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf107a_regime_split_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf107a_regime_split_result.md / .json")
