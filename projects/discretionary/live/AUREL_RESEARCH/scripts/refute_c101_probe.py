# -*- coding: utf-8 -*-
"""
REFUTE c101 - probe only (no verdicts here). Three things to find out cheaply:
  (1) reproduce c101 sec.0/sec.1 exactly (same code path) -> is my pipeline identical?
  (2) is Y = log(risk/price) LEFT-CENSORED at the frozen MIN_SL_W = 3.0 ?  c101 never checks.
  (3) the weekday map: c101 uses wd = ((ts//86400 + 4) % 7) and calls wd<=4 "Mon-Fri".
      1970-01-01 was a THURSDAY -> check what wd<=4 actually selects.
  (4) how deterministic is log(phi) given the M5 slot-of-day? (is it a calendar variable?)
Read-only. No orders. Writes nothing except data/refute_c101_probe.md
"""
import json, os, time, datetime as dt
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
out = []
def P(s=""):
    out.append(str(s)); print(s)

# ---------------- bars (identical code path to c101) ----------------
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
bts = z["ts"].astype(np.int64); bh, bl, bc = z["high"], z["low"], z["close"]
pc = np.empty_like(bc); pc[0] = bc[0]; pc[1:] = bc[:-1]
tr = np.maximum(bh - bl, np.maximum(np.abs(bh - pc), np.abs(bl - pc)))
act = (tr > 0).astype(np.float64)
def roll(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan)
    r[w - 1:] = cs[w:] - cs[:-w]; return r
s14, n14 = roll(tr, 14), roll(act, 14)
s288, n288 = roll(tr, 288), roll(act, 288)

cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]
P("# REFUTE c101 probe")
P("")
P("frozen params in the path cache: %s" % json.dumps(cache.get("frozen", {})))
P("bars %d  %s .. %s   (full calendar grid would be %d days x 288)" % (
    len(bts), dt.datetime.utcfromtimestamp(int(bts[0])).strftime("%Y-%m-%d %H:%M"),
    dt.datetime.utcfromtimestamp(int(bts[-1])).strftime("%Y-%m-%d %H:%M"),
    len(bts) // 288))
step = np.diff(bts)
P("bar spacing: unique steps %s (counts %s)" % (
    np.unique(step)[:6].tolist(), [int((step == s).sum()) for s in np.unique(step)[:6]]))
P("")

cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD])
yr = np.array([int(t["year"]) for t in TRD]); jh = np.array([int(t["jh"]) for t in TRD])
ii = np.clip(np.searchsorted(bts, cts, side="left") - 1, 0, None)
price = bc[ii]; ATR = s14[ii] / 14.0; PHI = n14[ii] / 14.0
AMP = np.where(n14[ii] > 0, s14[ii] / np.maximum(n14[ii], 1), np.nan)
PHI288 = n288[ii] / 288.0
ok = np.isfinite(ATR) & (ATR > 0) & np.isfinite(PHI) & (PHI > 0) & np.isfinite(price) & (price > 0)
P("## 1 - reproduction of c101 sec.0")
P("setups %d  dropped %d  phi==1 share %.4f" % (ok.sum(), (~ok).sum(),
   float((PHI[ok] == 1).mean())))
cts, risk, yr, jh, price, ATR, PHI, AMP, PHI288 = (
    a[ok] for a in (cts, risk, yr, jh, price, ATR, PHI, AMP, PHI288))
Y = np.log(risk / price); LA = np.log(ATR); LP = np.log(price); LPH = np.log(PHI)
P("sd(log phi) %.4f  sd(log ATR) %.4f  rho %+.4f   [c101: 0.1958 / 0.7252 / +0.303]" % (
    np.std(LPH, ddof=1), np.std(LA, ddof=1), np.corrcoef(LPH, LA)[0, 1]))
def ols(Yw, X):
    A = np.column_stack([np.ones(len(Yw))] + [X[:, j] for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(A, Yw, rcond=None); return b
for nm, m in (("IS", yr <= 2017), ("OOS", yr >= 2018), ("16y", np.ones(len(yr), bool))):
    b = ols(Y[m], np.column_stack([LA[m], LPH[m], LP[m]]))
    P("  %-4s n %5d  eta %+.4f  gamma %+.4f   [c101 gamma: IS -0.2601 OOS -0.4330 16y -0.3768]" % (
        nm, m.sum(), b[1], b[2]))
P("")

# ---------------- 2 - is risk censored at MIN_SL_W? ----------------
P("## 2 - LEFT CENSORING of the dependent variable at MIN_SL_W (c101 never checks this)")
P("")
MIN = float(cache.get("frozen", {}).get("MIN_SL_W", 3.0))
P("MIN_SL_W = %.4f" % MIN)
q = np.quantile(risk, [0, .01, .05, .10, .25, .50, .75, .95, 1.0])
P("risk quantiles (USD): " + " ".join("%.3f" % v for v in q))
flo = risk <= MIN + 1e-9
P("**share of setups exactly AT the floor (risk <= MIN_SL_W+1e-9) = %.4f (%d / %d)**" % (
    flo.mean(), int(flo.sum()), len(flo)))
P("floored share by window: IS %.4f | OOS %.4f | REC %.4f" % (
    flo[yr <= 2017].mean(), flo[yr >= 2018].mean(), flo[yr >= 2024].mean()))
thin = PHI < 1
P("floored share: phi==1 %.4f (n %d) | phi<1 %.4f (n %d)" % (
    flo[~thin].mean(), int((~thin).sum()), flo[thin].mean(), int(thin.sum())))
P("floored share by n_act bucket:")
na = (PHI * 14 + .5).astype(int)
for lo_, hi_ in ((1, 4), (5, 8), (9, 12), (13, 13), (14, 14)):
    m = (na >= lo_) & (na <= hi_)
    if m.sum(): P("   n_act %2d-%2d  n %5d  floored %.4f  median risk %.3f  median ATR %.3f" % (
        lo_, hi_, m.sum(), flo[m].mean(), np.median(risk[m]), np.median(ATR[m])))
P("")

# ---------------- 3 - the weekday map ----------------
P("## 3 - c101's weekday map  wd = ((ts//86400 + 4) %% 7), used as 'wd<=4 = Mon-Fri, 0=Mon'")
P("")
probe = [int(dt.datetime(2026, 12, d, 12, 0).replace(tzinfo=dt.timezone.utc).timestamp()) for d in range(7, 14)]
for t in probe:
    d0 = dt.datetime.utcfromtimestamp(t)
    P("  %s (%s)  true idx(0=Mon) %d   c101 wd %d   c101 keeps it as 'weekday'? %s" % (
        d0.strftime("%Y-%m-%d"), d0.strftime("%a"), d0.weekday(),
        (t // 86400 + 4) % 7, "YES" if ((t // 86400 + 4) % 7) <= 4 else "no"))
P("")

# ---------------- 4 - is log phi a function of the M5 slot of day? ----------------
P("## 4 - is log(phi) a CALENDAR variable? (slot of day = 5-min bucket, 288 of them)")
P("")
slot = ((cts % 86400) // 300).astype(int)
P("number of distinct slots used by setups: %d" % len(np.unique(slot)))
# R^2 of log phi on slot fixed effects (within/between decomposition)
gm = LPH.mean(); sst = ((LPH - gm) ** 2).sum()
fit_ = np.zeros(len(LPH))
for s in np.unique(slot):
    msk = slot == s; fit_[msk] = LPH[msk].mean()
ssb = ((fit_ - gm) ** 2).sum()
P("**var(log phi) explained by slot-of-day fixed effects alone: R2 = %.4f**" % (ssb / sst))
P("   (i.e. only %.1f%% of the variation in log phi is day-specific given the clock slot)" % (
    100 * (1 - ssb / sst)))
msk = thin
gm2 = LPH[msk].mean(); sst2 = ((LPH[msk] - gm2) ** 2).sum()
f2 = np.zeros(msk.sum()); sl2 = slot[msk]; L2 = LPH[msk]
for s in np.unique(sl2):
    mm = sl2 == s; f2[mm] = L2[mm].mean()
P("   within the phi<1 subsample only: slot-FE R2 = %.4f (n %d, slots %d)" % (
    ((f2 - gm2) ** 2).sum() / sst2, msk.sum(), len(np.unique(sl2))))
P("")
P("## 5 - phi288: what carries its variation?")
L288 = np.log(PHI288)
wd_true = np.array([dt.datetime.utcfromtimestamp(int(t)).weekday() for t in cts])
P("sd(log phi288) = %.4f ; median phi288 = %.4f" % (np.std(L288, ddof=1), np.median(PHI288)))
P("| true weekday | n | median phi288 | mean log phi288 |")
P("|---|---|---|---|")
for w in range(7):
    m = wd_true == w
    if m.sum(): P("| %s | %d | %.4f | %+.4f |" % (
        ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][w], m.sum(), np.median(PHI288[m]), L288[m].mean()))
gm3 = L288.mean(); sst3 = ((L288 - gm3) ** 2).sum(); f3 = np.zeros(len(L288))
for w in range(7):
    m = wd_true == w
    if m.sum(): f3[m] = L288[m].mean()
P("**var(log phi288) explained by day-of-week alone: R2 = %.4f**" % (((f3 - gm3) ** 2).sum() / sst3))
P("")
P("elapsed %.1f s" % (time.time() - T0))
open(os.path.join(D, "refute_c101_probe.md"), "w", encoding="utf-8").write("\n".join(out))
print("written: data/refute_c101_probe.md")
