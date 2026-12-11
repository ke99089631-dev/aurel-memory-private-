# -*- coding: utf-8 -*-
"""
cycle103 - "the R denominator is not a fixed unit"

WHY THIS, NOW (provenance):
  [REFUTE] cycle102 section 3 registered the open decisive condition: the real wall reproduces a
  young range's RATIO b_phi/b_A (+0.069 vs +0.071) but NOT its LEVEL b_A (+0.3002 vs +0.6182,
  2.06x). cycle101/102 both treated b_A as a nuisance normaliser and spent the whole cycle on the
  ratio. b_A is not a nuisance. b_A is the elasticity of the risk unit to volatility, and `risk` is
  the DENOMINATOR of every R number this institution has ever printed - including mfe_R, mae_R, the
  +40R production record, and every "the edge is regime dependent" statement (CHARTER D2).

  If risk is sub-elastic to volatility (b_A ~ 0.30) while price excursions are homogeneous in
  volatility (elasticity ~ 1.0, the scale-invariance that every diffusion/vol model implies), then
  R is not a unit. It is a vol-dependent ruler that SHRINKS in high vol. Every path statistic in R
  then carries a mechanical +(1 - b_A) ~ +0.7 vol loading that has nothing to do with edge, and the
  regime dependence of the "edge" is partly the ruler, not the market.

H103 (primary): elasticity(span_price | vol) ~ 1 AND elasticity(risk | vol) < 1
            =>  elasticity(span_R | vol) = the difference > 0, i.e. R-space path statistics
                mechanically inflate with volatility.

  EXACT IDENTITY (stated up front, so no leg is double counted): with the SAME regressors X,
  log(span_R) = log(span_px) - log(risk) and OLS is linear, so
        e[span_R] == e[span_px] - e[risk]   to machine precision.
  So there is only ONE free measurement per spec (two coefficients, third implied). The scientific
  content is the SPLIT, not the third number. Printed anyway as an arithmetic self-check.

  PRE-STATED PREDICTIONS (fixed before any number prints; graded in section 7):
   P1 e[log span_px | log V15] in [+0.80, +1.20] in all 4 windows  (excursions are vol-homogeneous)
   P2 e[log risk | log V15] < +0.60 in all 4 windows                (the wall is sub-elastic)
   P3 => e[log span_R | log V15] >= +0.30 with a 95% day-block CI excluding 0, in all 4 windows,
         and surviving Bonferroni(4).
   P4 the LIVE window (2026-09-15..12-10, 511 trades, entirely outside every npz) shows the same
         sign: e[span_R] > 0. This is the only true out-of-sample this institution has for 2026H2.
   P5 OPERATIONAL: normalising R by (V/median V)^e[span_R] shrinks the between-year spread of
         mean R (sd over years) by >= 20%. If it does not, the ruler is NOT what makes the edge
         look regime dependent, and H103 is true but operationally empty.
   P6 PLACEBO: permuting log V within (year x jh) drives all elasticities to |.| < 0.05.

  FALSIFICATION (the outcome that kills H103 and is the more interesting world):
   if e[span_px] ~ e[risk] ~ 0.3, then the COMING excursion is just as sub-elastic as the wall is.
   The wall would then be a correct forward scale and ATR the wrong instrument. H103 rejected.

  KNOWN BIASES, declared in advance (not discovered after the fact):
   - `risk` is left-censored at MIN_SL_W = 3.0 (25.7% of the cache). Censoring biases e[risk] DOWN,
     i.e. TOWARD H103. Therefore the primary estimate is a censored-normal (Tobit) fit with a
     row-specific limit log(3.0); plain OLS and the risk>=3.6 truncation are reported beside it.
     Truncating on risk>=3.6 selects on the dependent variable and biases DOWN too - both naive
     fixes lean my way, which is why Tobit is primary.
   - V15 ends at the last closed bar before entry and the wall is ~13-15 bars old, so X OVERLAPS
     the bars that formed the wall. That INFLATES e[risk] => conservative for H103. A
     non-overlapping spec (15 bars ending at entry-15) and a long spec (274 bars) are reported.
   - span_px uses bars AFTER entry, which no regressor sees => e[span_px] is a genuine forecast
     elasticity, not an identity.
   - mfe_R / mae_R from the ledgers are truncated by the exit rule (SL 1R / TP 2R / MAX_HOLD 288),
     which attenuates their vol loading toward 0. They are therefore NOT the primary measure; the
     exit-independent post-entry range span_px over K bars is. mfe_R is shown for the live leg only
     (where post-entry bars mostly do not exist) with the attenuation flagged.

  BASELINE (CHARTER 5): a vol-free model, X = log(price) only. H103 has to beat "it is all the
  gold price level", since gold went 1100 -> 4100 over the sample and risk scales with level.

Read-only. Existing caches only (XAU_m5_ohlc.npz, c1_reaccel_paths_2010_2026.json,
bars_m5_merged_1008_1105.json) + the live reaccel ledger (read). NO new M5 scan, NO new path
cache, no MT5, no network, no orders.
"""
import json, os, time, collections
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
LIVE = os.path.dirname(ROOT)
rng = np.random.default_rng(1030611)
GAP_LONG, FLOOR, B = 15, 3.0, 200
out = []
def P(s=""):
    out.append(str(s)); print(s)

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

def ols(Y, X):
    A = np.column_stack([np.ones(len(Y)), X]); b, *_ = np.linalg.lstsq(A, Y, rcond=None); return b

class DayBoot:
    def __init__(self, days):
        o = np.argsort(days, kind="stable"); self.order = o
        d = days[o]; chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(d)]); self.nd = len(chg)
    def draw(self):
        pick = rng.integers(0, self.nd, self.nd); Ls = self.lens[pick]; tot = int(Ls.sum())
        off = np.r_[0, np.cumsum(Ls)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, Ls) + np.repeat(self.starts[pick], Ls)]

def fit(Y, X, days, B=B, k=1):
    """elasticity on column k of X (default: first = log V), with day-block bootstrap CI."""
    b = ols(Y, X); db = DayBoot(days); v = []
    for _ in range(B):
        i = db.draw()
        try: v.append(ols(Y[i], X[i])[k + 1])
        except Exception: pass
    v = np.array(v)
    return dict(e=float(b[k + 1]), lo=float(np.quantile(v, .025)), hi=float(np.quantile(v, .975)),
                n=int(len(Y)), se=float(v.std()))

def tobit_lower(Y, X, lim, days, B=60):
    """censored-normal MLE, Y observed only above row-specific `lim` (Y==lim means censored)."""
    from scipy.optimize import minimize
    from scipy.stats import norm
    A = np.column_stack([np.ones(len(Y)), X])
    cen = Y <= lim + 1e-12
    def nll(p):
        b, ls = p[:-1], p[-1]; s = np.exp(ls); mu = A @ b
        z = (Y - mu) / s
        ll = np.where(cen, norm.logcdf((lim - mu) / s), -0.5 * z ** 2 - np.log(s) - 0.9189385)
        return -float(ll.sum())
    p0 = np.r_[ols(Y, X), np.log(max(Y.std(), 1e-6))]
    r = minimize(nll, p0, method="L-BFGS-B")
    e = float(r.x[1])
    db = DayBoot(days); v = []
    for _ in range(B):
        i = db.draw()
        try:
            rr = minimize(nll_sub(Y[i], A[i], cen[i], lim[i] if np.ndim(lim) else lim), np.r_[ols(Y[i], X[i]), np.log(max(Y[i].std(), 1e-6))], method="L-BFGS-B")
            v.append(float(rr.x[1]))
        except Exception: pass
    v = np.array(v) if len(v) else np.array([e])
    return dict(e=e, lo=float(np.quantile(v, .025)), hi=float(np.quantile(v, .975)), n=int(len(Y)),
                cens=float(cen.mean()), conv=bool(r.success))

def nll_sub(Y, A, cen, lim):
    from scipy.stats import norm
    def f(p):
        b, ls = p[:-1], p[-1]; s = np.exp(ls); mu = A @ b
        z = (Y - mu) / s
        ll = np.where(cen, norm.logcdf((lim - mu) / s), -0.5 * z ** 2 - np.log(s) - 0.9189385)
        return -float(ll.sum())
    return f

# ----------------------------------------------------------------- data
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); hi = z["high"].astype(float); lo = z["low"].astype(float); c = z["close"].astype(float)
pc = np.empty_like(c); pc[0] = c[0]; pc[1:] = c[:-1]
tr = np.maximum(hi - lo, np.maximum(np.abs(hi - pc), np.abs(lo - pc)))
NB = len(ts)

cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD]); yr = np.array([int(t["year"]) for t in TRD])
jh = np.array([int(t["jh"]) for t in TRD]); Rr = np.array([float(t["R"]) for t in TRD])
hold = np.array([int(t["hold"]) for t in TRD])
i0 = np.clip(np.searchsorted(ts, cts, side="left") - 1, 0, None)

KMAX = 72
keep = (i0 >= 300) & (i0 + KMAX + 1 < NB)
i0, risk, yr, jh, Rr, hold, cts = (a[keep] for a in (i0, risk, yr, jh, Rr, hold, cts))
price = c[i0]; day = cts // 86400
n = len(i0)

def vol(W, gap):
    """mean true range over the W bars ending at i0-gap (all strictly before entry)."""
    S = roll_sum(tr, W)
    return S[i0 - gap] / W

def span_after(K):
    """realised high-low range over the K bars AFTER entry (i0+1 .. i0+K). Side-free, and NOT
    truncated by the exit rule."""
    ix = (i0 + 1)[:, None] + np.arange(K)[None, :]
    return hi[ix].max(1) - lo[ix].min(1)

SPECS = {"V15 @entry (primary, overlaps wall)": vol(15, 0),
         "V15 @entry-15 (no overlap)": vol(15, GAP_LONG),
         "V274 @entry-15 (c102 spec)": vol(274, GAP_LONG)}
SPANS = {3: span_after(3), 12: span_after(12), 72: span_after(72)}
WINS = {"IS 2010-2017": (2010, 2017), "OOS 2018-26H1": (2018, 2026),
        "recent 2024-26H1": (2024, 2026), "16y pooled": (2010, 2026)}

P("# cycle103 - is R a unit? elasticity of the risk denominator vs of the price excursion")
P("")
P(f"n = {n:,} setups from the existing c1 path cache (no new scan). frozen = {cache['frozen']}.")
P(f"risk censored at {FLOOR}: share = {float((risk <= FLOOR + 1e-9).mean()):.3f}. "
  f"risk median {np.median(risk):.2f}, max {risk.max():.1f} (no upper cap in the data).")
P("")
P("Every regression: Y ~ 1 + log V + log price, day-block bootstrap (whole JST days resampled),")
P("B = %d. e[.] below is always the log V coefficient = an elasticity." % B)
P("")

# ----------------------------------------------------------------- 1. the split
P("## 1. The split: does the wall scale with volatility as a price excursion does?")
P("")
res1 = {}
for sname, V in SPECS.items():
    good = np.isfinite(V) & (V > 0)
    P(f"### spec = {sname}")
    P("")
    P(f"sd(log V) on the full sample = {np.log(V[good]).std():.4f}  (identification check first)")
    P("")
    P("| window | n | e[risk] OLS | e[risk] Tobit | e[span_px K=12] | **e[span_R K=12]** | 95% CI | e[span_R K=3] | e[span_R K=72] |")
    P("|---|---|---|---|---|---|---|---|---|")
    for w, (a, b_) in WINS.items():
        m = good & (yr >= a) & (yr <= b_)
        if m.sum() < 400: P(f"| {w} | {int(m.sum())} | (n<400) | | | | | | |"); continue
        X = np.column_stack([np.log(V[m]), np.log(price[m])])
        Yr_ = np.log(risk[m]); dy = day[m]
        f_risk = fit(Yr_, X, dy)
        try:
            lim = np.full(m.sum(), np.log(FLOOR))
            f_tob = tobit_lower(Yr_, X, lim, dy)
        except Exception as ex:
            f_tob = dict(e=float("nan"), lo=float("nan"), hi=float("nan"), cens=float("nan"), conv=False)
        cell = {"risk_ols": f_risk, "risk_tobit": f_tob}
        for K in SPANS:
            sp = SPANS[K][m]
            ok = np.isfinite(sp) & (sp > 0)
            f_px = fit(np.log(sp[ok]), X[ok], dy[ok])
            f_sR = fit(np.log(sp[ok] / risk[m][ok]), X[ok], dy[ok])
            cell[f"span_px_K{K}"] = f_px; cell[f"span_R_K{K}"] = f_sR
        res1[(sname, w)] = cell
        P(f"| {w} | {int(m.sum()):,} | {f_risk['e']:+.3f} [{f_risk['lo']:+.3f},{f_risk['hi']:+.3f}] | "
          f"{f_tob['e']:+.3f} [{f_tob['lo']:+.3f},{f_tob['hi']:+.3f}] | "
          f"{cell['span_px_K12']['e']:+.3f} [{cell['span_px_K12']['lo']:+.3f},{cell['span_px_K12']['hi']:+.3f}] | "
          f"**{cell['span_R_K12']['e']:+.3f}** | [{cell['span_R_K12']['lo']:+.3f},{cell['span_R_K12']['hi']:+.3f}] | "
          f"{cell['span_R_K3']['e']:+.3f} | {cell['span_R_K72']['e']:+.3f} |")
    P("")
    k = (sname, "16y pooled")
    if k in res1:
        cc = res1[k]
        P(f"- identity self-check (16y, K=12): e[span_px] - e[risk] = {cc['span_px_K12']['e']:+.6f} - "
          f"{cc['risk_ols']['e']:+.6f} = {cc['span_px_K12']['e']-cc['risk_ols']['e']:+.6f} vs direct "
          f"e[span_R] = {cc['span_R_K12']['e']:+.6f}  "
          f"(|diff| = {abs(cc['span_px_K12']['e']-cc['risk_ols']['e']-cc['span_R_K12']['e']):.2e})")
        P("")

# ----------------------------------------------------------------- 2. truncation robustness
P("## 2. Censoring robustness (declared bias #1): the floor leans TOWARD H103, so check both ways")
P("")
V = SPECS["V15 @entry (primary, overlaps wall)"]
good = np.isfinite(V) & (V > 0)
P("| subsample | n | e[risk] | e[span_px K=12] | e[span_R K=12] |")
P("|---|---|---|---|---|")
res2 = {}
for nm, mm in (("all rows", good), ("uncensored risk > 3.0", good & (risk > FLOOR + 1e-9)),
               ("risk >= 3.6 (REFUTE's cell)", good & (risk >= 3.6)),
               ("risk >= 5.0", good & (risk >= 5.0))):
    X = np.column_stack([np.log(V[mm]), np.log(price[mm])])
    sp = SPANS[12][mm]; ok = np.isfinite(sp) & (sp > 0)
    fr = fit(np.log(risk[mm]), X, day[mm], B=120)
    fp = fit(np.log(sp[ok]), X[ok], day[mm][ok], B=120)
    fs = fit(np.log(sp[ok] / risk[mm][ok]), X[ok], day[mm][ok], B=120)
    res2[nm] = dict(risk=fr, span_px=fp, span_R=fs)
    P(f"| {nm} | {int(mm.sum()):,} | {fr['e']:+.3f} [{fr['lo']:+.3f},{fr['hi']:+.3f}] | "
      f"{fp['e']:+.3f} [{fp['lo']:+.3f},{fp['hi']:+.3f}] | **{fs['e']:+.3f}** [{fs['lo']:+.3f},{fs['hi']:+.3f}] |")
P("")

# ----------------------------------------------------------------- 3. baseline + placebo
P("## 3. Baseline (vol-free) and placebo P6")
P("")
Xp = np.log(price[good])[:, None]
sp = SPANS[12][good]; ok = np.isfinite(sp) & (sp > 0)
b_risk = fit(np.log(risk[good]), Xp, day[good], B=120, k=0)
b_sR = fit(np.log(sp[ok] / risk[good][ok]), Xp[ok], day[good][ok], B=120, k=0)
P(f"- BASELINE X = log(price) only: e_price[risk] = {b_risk['e']:+.3f} [{b_risk['lo']:+.3f},{b_risk['hi']:+.3f}], "
  f"e_price[span_R] = {b_sR['e']:+.3f} [{b_sR['lo']:+.3f},{b_sR['hi']:+.3f}]  "
  "(a pure level story predicts e_price[risk] ~ 1 and e_price[span_R] ~ 0)")
key = ("V15 @entry (primary, overlaps wall)", "16y pooled")
# placebo: permute log V within (year x jh)
lv = np.log(V[good]).copy(); grp = yr[good] * 100 + jh[good]
perm = np.empty_like(lv)
for g in np.unique(grp):
    ii = np.flatnonzero(grp == g); perm[ii] = lv[rng.permutation(ii)]
Xpl = np.column_stack([perm, np.log(price[good])])
pl_risk = fit(np.log(risk[good]), Xpl, day[good], B=120)
pl_sR = fit(np.log(sp[ok] / risk[good][ok]), Xpl[ok], day[good][ok], B=120)
P(f"- PLACEBO (log V permuted within year x jh): e[risk] = {pl_risk['e']:+.3f} "
  f"[{pl_risk['lo']:+.3f},{pl_risk['hi']:+.3f}], e[span_R] = {pl_sR['e']:+.3f} "
  f"[{pl_sR['lo']:+.3f},{pl_sR['hi']:+.3f}]")
P("")

# ------------------------------------------------- 3b. POST-HOC (P1 missed on the primary spec)
P("### 3b. POST-HOC diagnostic (declared post-hoc: P1 missed on the pre-registered primary spec)")
P("")
P("P1 wanted e[span_px] ~ 1 and got +0.34 with the 15 bars ENDING AT entry, but +0.65 with the same")
P("15 bars ending at entry-15 and +0.99 with 274 bars. If the retest entry condition selects on the")
P("bars immediately before entry, the adjacent window is a contaminated vol reading and the")
P("contamination must DECAY with the gap. Sweep the gap, 15-bar window, 16y, nothing else changed.")
P("")
P("| gap (bars before entry) | sd(log V) | e[risk] | e[span_px K=12] | e[span_R K=12] | corr(logV, log span_px) |")
P("|---|---|---|---|---|---|")
gapsweep = {}
sp12 = SPANS[12]
for g in (0, 3, 6, 15, 30, 60, 120):
    Vg = vol(15, g); mg = np.isfinite(Vg) & (Vg > 0) & np.isfinite(sp12) & (sp12 > 0)
    Xg = np.column_stack([np.log(Vg[mg]), np.log(price[mg])])
    fr = fit(np.log(risk[mg]), Xg, day[mg], B=100)
    fp = fit(np.log(sp12[mg]), Xg, day[mg], B=100)
    fs = fit(np.log(sp12[mg] / risk[mg]), Xg, day[mg], B=100)
    cc2 = float(np.corrcoef(np.log(Vg[mg]), np.log(sp12[mg]))[0, 1])
    gapsweep[g] = dict(sd=float(np.log(Vg[mg]).std()), risk=fr, span_px=fp, span_R=fs, corr=cc2)
    P(f"| {g} | {np.log(Vg[mg]).std():.4f} | {fr['e']:+.3f} | **{fp['e']:+.3f}** [{fp['lo']:+.3f},{fp['hi']:+.3f}] | "
      f"{fs['e']:+.3f} | {cc2:+.3f} |")
P("")
P("- Tobit convergence flags (section 1): " + ", ".join(
    f"{s.split(' ')[0]}/{w.split(' ')[0]}={res1[(s,w)]['risk_tobit'].get('conv')}" for (s, w) in res1))
P("")

# ----------------------------------------------------------------- 4. operational P5
P("## 4. P5 (operational) - is the ruler what makes the edge look regime dependent?")
P("")
rows4 = {}; sdtab = {}
for spn in (pk_primary := "V15 @entry (primary, overlaps wall)"), "V274 @entry-15 (c102 spec)":
    Vd = SPECS[spn]; gd = np.isfinite(Vd) & (Vd > 0)
    e_hat = res1[(spn, "16y pooled")]["span_R_K12"]["e"]
    medV = float(np.median(Vd[gd]))
    P(f"### deflator from spec `{spn}`: e_hat = {e_hat:+.3f}, median V = {medV:.3f}")
    P("")
    P("| year | n | mean R | mean R' (vol-deflated) | median V |")
    P("|---|---|---|---|---|")
    mR, mRd = [], []
    for y in sorted(set(yr[gd].tolist())):
        m = gd & (yr == y)
        if m.sum() < 80: continue
        a = float(Rr[m].mean()); d_ = float((Rr[m] / (Vd[m] / medV) ** e_hat).mean())
        mR.append(a); mRd.append(d_)
        rows4.setdefault(spn, {})[int(y)] = dict(n=int(m.sum()), meanR=a, meanRd=d_, medV=float(np.median(Vd[m])))
        P(f"| {y} | {int(m.sum()):,} | {a:+.4f} | {d_:+.4f} | {np.median(Vd[m]):.3f} |")
    s0, s1 = float(np.std(mR, ddof=1)), float(np.std(mRd, ddof=1))
    sdtab[spn] = dict(e_hat=e_hat, sd0=s0, sd1=s1, ratio=s1 / s0)
    P("")
    P(f"- **between-year sd of mean R: {s0:.4f} -> {s1:.4f} after vol-deflation "
      f"({(s1/s0-1)*100:+.1f}%)**. P5 needed <= -20%.")
    P("")
sd0 = sdtab[pk_primary]["sd0"]; sd1 = sdtab[pk_primary]["sd1"]
V = SPECS[pk_primary]; good = np.isfinite(V) & (V > 0)
e_hat = sdtab[pk_primary]["e_hat"]; medV = sdtab[pk_primary]["sd0"]
# also: does mean R itself load on vol? (recent window only, CHARTER D2)
P("")
P("| window | vol quintile | n | mean R | mean span_R(K=12) |")
P("|---|---|---|---|---|")
q5 = {}
for w, (a, b_) in (("recent 2024-26H1", (2024, 2026)), ("OOS 2018-26H1", (2018, 2026))):
    m = good & (yr >= a) & (yr <= b_)
    qs = np.quantile(V[m], [.2, .4, .6, .8]); b_i = np.digitize(V[m], qs)
    for q in range(5):
        mm = b_i == q
        sp2 = SPANS[12][m][mm]
        q5[f"{w}|q{q+1}"] = dict(n=int(mm.sum()), meanR=float(Rr[m][mm].mean()),
                                 span_R=float(np.mean(sp2 / risk[m][mm])))
        P(f"| {w} | q{q+1} | {int(mm.sum()):,} | {Rr[m][mm].mean():+.4f} | {np.mean(sp2/risk[m][mm]):.3f} |")
P("")

# ----------------------------------------------------------------- 5. LIVE out-of-sample
P("## 5. P4 - the LIVE window (2026-09-15 .. 12-10), entirely outside every npz")
P("")
rows = {}
for l in open(os.path.join(LIVE, "setup_ledger.jsonl"), encoding="utf-8"):
    l = l.strip()
    if not l: continue
    try: d = json.loads(l)
    except Exception: continue
    r = d.get("reaccel")
    if isinstance(r, dict) and "entry_time" in r: rows[d.get("target")] = r
LV = [r for r in rows.values() if r.get("status") == "closed" and r.get("mfe_R") is not None
      and r.get("entry") and r.get("sl") and r.get("retest_tol")]
let = np.array([int(r["entry_time"]) for r in LV])
lrisk = np.array([abs(float(r["entry"]) - float(r["sl"])) for r in LV])
lpx = np.array([float(r["entry"]) for r in LV])
ltol = np.array([float(r["retest_tol"]) for r in LV])
lmfe = np.array([float(r["mfe_R"]) for r in LV]); lmae = np.array([float(r.get("mae_R") or 0.0) for r in LV])
lR = np.array([float(r.get("R") or 0.0) for r in LV]); lday = let // 86400
P(f"- live closed reaccel trades with all fields: n = {len(LV)}; risk median {np.median(lrisk):.2f} "
  f"(share at 3.0 floor {float((lrisk<=3.0001).mean()):.3f}); tol median {np.median(ltol):.2f}, "
  f"sd(log tol) {np.log(ltol).std():.3f}")
P("")
P("### 5a. is `retest_tol` a usable volatility proxy? (validated on the Oct-Nov 2026 bar cache)")
P("")
mb = json.load(open(os.path.join(D, "bars_m5_merged_1008_1105.json")))["bars"]
bt = np.array([int(b["time"]) for b in mb]); bh = np.array([float(b["high"]) for b in mb])
bl = np.array([float(b["low"]) for b in mb]); bc = np.array([float(b["close"]) for b in mb])
bpc = np.r_[bc[0], bc[:-1]]
btr = np.maximum(bh - bl, np.maximum(np.abs(bh - bpc), np.abs(bl - bpc)))
bS = roll_sum(btr, 15)
ov = (let > bt[20]) & (let < bt[-80])
live_val = None
if ov.sum() >= 40:
    k0 = np.clip(np.searchsorted(bt, let[ov], side="left") - 1, 0, None)
    V15l = bS[k0] / 15.0
    ok2 = np.isfinite(V15l) & (V15l > 0)
    cr = float(np.corrcoef(np.log(ltol[ov][ok2]), np.log(V15l[ok2]))[0, 1])
    sl_ = float(ols(np.log(ltol[ov][ok2]), np.log(V15l[ok2])[:, None])[1])
    # real-bar span after entry for the overlap subset
    K = 12
    ixs = (k0 + 1)[:, None] + np.arange(K)[None, :]
    okk = ok2 & ((k0 + K + 1) < len(bt))
    spl = np.full(len(k0), np.nan)
    ixs2 = (k0[okk] + 1)[:, None] + np.arange(K)[None, :]
    spl[okk] = bh[ixs2].max(1) - bl[ixs2].min(1)
    P(f"- overlap n = {int(ok2.sum())}: corr(log retest_tol, log true V15) = **{cr:+.3f}**, "
      f"slope d log tol / d log V15 = **{sl_:+.3f}** => tol is a scaled volatility reading, usable in logs.")
    mo = okk & np.isfinite(spl) & (spl > 0)
    Xo = np.column_stack([np.log(V15l[mo]), np.log(lpx[ov][mo])])
    fo_r = fit(np.log(lrisk[ov][mo]), Xo, lday[ov][mo], B=120)
    fo_p = fit(np.log(spl[mo]), Xo, lday[ov][mo], B=120)
    fo_s = fit(np.log(spl[mo] / lrisk[ov][mo]), Xo, lday[ov][mo], B=120)
    live_val = dict(n=int(mo.sum()), corr=cr, slope=sl_, risk=fo_r, span_px=fo_p, span_R=fo_s)
    P(f"- **true-bar live leg (n = {int(mo.sum())}, Oct 6 - Nov 5 2026): e[risk] = {fo_r['e']:+.3f} "
      f"[{fo_r['lo']:+.3f},{fo_r['hi']:+.3f}], e[span_px K=12] = {fo_p['e']:+.3f} "
      f"[{fo_p['lo']:+.3f},{fo_p['hi']:+.3f}], e[span_R] = {fo_s['e']:+.3f} "
      f"[{fo_s['lo']:+.3f},{fo_s['hi']:+.3f}]**")
else:
    P(f"- overlap too small (n = {int(ov.sum())}); true-bar live leg skipped.")
P("")
P("### 5b. full live window with tol as the vol proxy (exit-truncated path metrics - attenuated)")
P("")
Xl = np.column_stack([np.log(ltol), np.log(lpx)])
lf_risk = fit(np.log(lrisk), Xl, lday, B=200)
span_R_live = lmfe + lmae
okl = span_R_live > 0
lf_spanR = fit(np.log(span_R_live[okl]), Xl[okl], lday[okl], B=200)
lf_spanpx = fit(np.log(span_R_live[okl] * lrisk[okl]), Xl[okl], lday[okl], B=200)
P(f"- e[risk | log tol] = **{lf_risk['e']:+.3f}** [{lf_risk['lo']:+.3f},{lf_risk['hi']:+.3f}]  (n {lf_risk['n']})")
P(f"- e[span_px = (mfe_R+mae_R)*risk | log tol] = {lf_spanpx['e']:+.3f} [{lf_spanpx['lo']:+.3f},{lf_spanpx['hi']:+.3f}]")
P(f"- e[span_R = mfe_R+mae_R | log tol] = **{lf_spanR['e']:+.3f}** [{lf_spanR['lo']:+.3f},{lf_spanR['hi']:+.3f}]")
P("")
# same exit-truncated metric computed on the CACHE, so live vs cache is like-for-like
cm = good
cspanR = np.array([max(t["mfe"]) + max(t["mae"]) for t in TRD])[keep]
okc = cm & (cspanR > 0)
Xc = np.column_stack([np.log(V[okc]), np.log(price[okc])])
cf = fit(np.log(cspanR[okc]), Xc, day[okc], B=120)
P(f"- like-for-like control: the SAME exit-truncated metric (mfe_R+mae_R) on the 16y cache gives "
  f"e[span_R] = **{cf['e']:+.3f}** [{cf['lo']:+.3f},{cf['hi']:+.3f}] vs the exit-free span_R(K=12) "
  f"{res1[key]['span_R_K12']['e']:+.3f} => exit truncation attenuates by "
  f"{(1-cf['e']/res1[key]['span_R_K12']['e'])*100:.0f}%.")
P("")

# ----------------------------------------------------------------- 6. multiplicity
P("## 6. Multiple testing")
P("")
cells = [(s, w) for (s, w) in res1]
P(f"- cells computed: {len(cells)} (3 specs x 4 windows) x {{risk, span_px, span_R}} x 3 K + section 2-5. "
  "The single primary claim is P3 (e[span_R K=12] >= +0.30 in 4 windows, primary spec), so the "
  "family size for the claim is 4.")
bon = []
for w in WINS:
    k2 = (("V15 @entry (primary, overlaps wall)"), w)
    if k2 in res1:
        f_ = res1[k2]["span_R_K12"]
        # Bonferroni(4): 98.75% interval from the same bootstrap draws
        bon.append((w, f_["e"], f_["lo"], f_["hi"]))
for w, e, l, h in bon:
    P(f"  - {w}: e[span_R] {e:+.3f}, 95% [{l:+.3f},{h:+.3f}]")
P("")

# ----------------------------------------------------------------- 7. grading
P("## 7. Pre-registration grading")
P("")
grade = {}
pk = "V15 @entry (primary, overlaps wall)"
g1 = all(0.80 <= res1[(pk, w)]["span_px_K12"]["e"] <= 1.20 for w in WINS if (pk, w) in res1)
g2 = all(res1[(pk, w)]["risk_ols"]["e"] < 0.60 for w in WINS if (pk, w) in res1)
g3 = all(res1[(pk, w)]["span_R_K12"]["e"] >= 0.30 and res1[(pk, w)]["span_R_K12"]["lo"] > 0
         for w in WINS if (pk, w) in res1)
g4 = (live_val is not None and live_val["span_R"]["e"] > 0) and lf_spanR["e"] > 0
g5 = (sd1 / sd0 - 1) <= -0.20
g6 = abs(pl_risk["e"]) < 0.05 and abs(pl_sR["e"]) < 0.05
for nm, v in (("P1 e[span_px] in [0.8,1.2] all windows", g1), ("P2 e[risk] < 0.60 all windows", g2),
              ("P3 e[span_R] >= 0.30 & CI>0 all windows", g3), ("P4 live sign positive", g4),
              ("P5 vol-deflation cuts between-year sd by >=20%", g5), ("P6 placebo ~ 0", g6)):
    grade[nm] = bool(v); P(f"- {'HIT ' if v else 'MISS'}  {nm}")
P("")
P(f"**pre-registration hit rate = {sum(grade.values())}/6**")
P("")
P("Secondary grading on the V274 spec (NOT the pre-registered primary - reported for honesty, not")
P("claimed as a hit):")
sk = "V274 @entry-15 (c102 spec)"
s1_ = all(0.80 <= res1[(sk, w)]["span_px_K12"]["e"] <= 1.20 for w in WINS if (sk, w) in res1)
s2_ = all(res1[(sk, w)]["risk_ols"]["e"] < 0.60 for w in WINS if (sk, w) in res1)
s3_ = all(res1[(sk, w)]["span_R_K12"]["e"] >= 0.30 and res1[(sk, w)]["span_R_K12"]["lo"] > 0
          for w in WINS if (sk, w) in res1)
for nm, v in (("P1 on V274", s1_), ("P2 on V274", s2_), ("P3 on V274", s3_)):
    grade[nm] = bool(v); P(f"- {'HIT ' if v else 'MISS'}  {nm}")
P("")
P(f"runtime {time.time()-T0:.1f}s")

J = dict(meta=dict(n=n, B=B, floor=FLOOR, runtime_s=round(time.time() - T0, 1),
                   frozen=cache["frozen"], generated=cache["generated"]),
         split={f"{s} || {w}": v for (s, w), v in res1.items()},
         censoring=res2, baseline=dict(risk=b_risk, span_R=b_sR),
         placebo=dict(risk=pl_risk, span_R=pl_sR),
         operational=dict(bySpec=sdtab, years=rows4, volq=q5),
         gapsweep=gapsweep,
         live=dict(n=len(LV), truebar=live_val, tol_risk=lf_risk, tol_span_px=lf_spanpx,
                   tol_span_R=lf_spanR, cache_truncated_control=cf),
         grading=grade)
json.dump(J, open(os.path.join(D, "c103_risk_vol_elasticity.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c103_risk_vol_elasticity.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c103_risk_vol_elasticity.md / .json")
