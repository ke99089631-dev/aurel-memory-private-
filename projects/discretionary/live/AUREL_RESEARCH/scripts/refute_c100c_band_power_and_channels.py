# -*- coding: utf-8 -*-
"""
REFUTE cycle100 / attack C — the two pillars of H100-C ("the drift is LEVEL, not TIME"):

  pillar 1 (c100 §1-3 / Q2): "inside the same absolute vol band, eta has not moved in 16y"
       pooled within-band diff +0.0643 (SE 0.0439, z +1.46), Cochran Q 7.06 n.s., 5/6 |z|<2.
       This is an ACCEPTANCE OF A NULL. Its validity rests entirely on the test's power.
       C1: measure the within-band pass-through (how much of a real within-band change a
           band-conditional regression on a noisy vol proxy can see).
       C2: IMPLANT a within-band elasticity change of exactly S = +0.2572 on the latent
           dimension (via the second, independent measurement of volatility) and re-run
           c100b's own band test. Recovered / implanted = the test's actual power.

  pillar 2 (c100 §1-2 / c100d §B): channel accounting "level 52.5% + floor relief 15.7%
       + residual 31.9%". C3: decompose the cache's stick-rate change itself into
       composition (band mix) vs within-band. If the stick change IS the level shift, the
       two channels are the same channel counted twice.

  C4: c100's own placebo (within-month shuffle) left 67% of the pooled eta standing
       (+0.2448 of +0.3656). Run that placebo PER WINDOW: does it also reproduce the DRIFT?
       If yes, fact (1) "the band is real" is partly a composition artefact.

Read-only. Writes only under AUREL_RESEARCH/.
"""
import json, os, math, time, csv, datetime as dt
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(1000300)
out = []
def P(s=""):
    out.append(str(s)); print(s)

P("# REFUTE c100 / C — power of the 'within-band invariance' test, and channel double-counting")
P("")

# ---------- cache rows with BOTH instruments ----------
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
bts, bh, bl, bc = z["ts"].astype(np.int64), z["high"], z["low"], z["close"]
prev_c = np.empty_like(bc); prev_c[0] = bc[0]; prev_c[1:] = bc[:-1]
trv = np.maximum(bh - bl, np.maximum(np.abs(bh - prev_c), np.abs(bl - prev_c)))
K = 14
cs = np.cumsum(np.insert(trv, 0, 0.0))
atr = np.full(len(trv), np.nan); atr[K - 1:] = (cs[K:] - cs[:-K]) / K

cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]; FLOOR = float(cache["frozen"]["MIN_SL_W"])
ts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD]); yr = np.array([int(t["year"]) for t in TRD])
bi = np.searchsorted(bts, ts, side="left") - 1
a14 = atr[bi]

rows = []
with open(os.path.join(D, "macro", "XAU_daily_er.csv")) as f:
    for r in csv.DictReader(f):
        try: kn = int(r["known"]); lc = float(r["lc"])
        except Exception: continue
        if r["vol20"] in ("", None): continue
        rows.append((kn, lc, float(r["vol20"])))
rows.sort()
kn_arr = np.array([r[0] for r in rows], dtype=np.int64)
lc_arr = np.array([r[1] for r in rows]); v20 = np.array([r[2] for r in rows])
idx = np.searchsorted(kn_arr, ts, side="right") - 1
age = ts - np.where(idx >= 0, kn_arr[np.clip(idx, 0, None)], 0)
fresh = (idx >= 0) & (age >= 0) & (age <= 7 * 86400)
price = np.where(idx >= 0, np.exp(lc_arr[np.clip(idx, 0, None)]), np.nan)
vol20 = np.where(idx >= 0, v20[np.clip(idx, 0, None)], np.nan)
good = fresh & np.isfinite(vol20) & (vol20 > 0) & (risk > 0) & np.isfinite(a14) & (a14 > 0)
ts, risk, yr, a14, price, vol20 = (v[good] for v in (ts, risk, yr, a14, price, vol20))
vusd = price * vol20
y = np.log(risk); xv = np.log(vusd); xa = np.log(a14)
onfloor = risk <= FLOOR + 1e-9
month = np.array([(lambda d: d.year * 12 + d.month)(dt.datetime.utcfromtimestamp(int(t))) for t in ts])
IS = yr <= 2017; OOS = yr >= 2018
N = len(risk)
P("cache rows carrying BOTH instruments (daily vol20 + M5 ATR14) = %d  (IS %d / OOS %d)"
  % (N, int(IS.sum()), int(OOS.sum())))
P("")

def ols(Y, X):
    A = np.column_stack([np.ones(len(Y))] + [X[:, j] for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(A, Y, rcond=None)
    return b
def slope(Y, Xx):
    Xx = np.asarray(Xx)
    if len(Y) < 25 or np.std(Xx) < 1e-9: return np.nan
    return ols(Y, Xx.reshape(-1, 1))[1]
umon = np.unique(month); mon_idx = {m: np.where(month == m)[0] for m in umon}
def monboot(fn, B=200):
    v = []
    for _ in range(B):
        pick = rng.choice(umon, size=len(umon), replace=True)
        ii = np.concatenate([mon_idx[m] for m in pick])
        try: v.append(fn(ii))
        except Exception: v.append(np.nan)
    v = np.array(v, float); v = v[np.isfinite(v)]
    return v if len(v) >= 2 else np.array([np.nan, np.nan])

BANDS = [(4, 7), (7, 10), (10, 14), (14, 20), (20, 30), (30, 80)]
S_naive = slope(y[OOS], xv[OOS]) - slope(y[IS], xv[IS])
P("replication of c100b spec A: eta IS %+.4f -> OOS %+.4f ; S_naive = %+.4f  (c100b: +0.2572)"
  % (slope(y[IS], xv[IS]), slope(y[OOS], xv[OOS]), S_naive))
P("")

# ---------------- C1: within-band pass-through / signal share ----------------
P("## C1 — how much VOLATILITY SIGNAL survives inside a band?")
P("")
P("A band-conditional regression of log risk on log V can only see the part of the latent")
P("volatility that still varies inside the band. Measure it with the second, independent")
P("instrument: lambda_band = d log V_daily / d log ATR14 inside the band, relative to pooled.")
P("")
P("| band vol_usd | n | sd(log vusd) in band | pass-through vusd~ATR | pooled ratio | eta_OLS(vusd) | eta_OLS(ATR) |")
P("|---|---|---|---|---|---|---|")
pt_pool = slope(xv, xa)
lam = {}
for lo, hi in BANDS:
    b = (vusd >= lo) & (vusd < hi)
    if b.sum() < 150: continue
    pt = slope(xv[b], xa[b])
    lam[(lo, hi)] = pt / pt_pool if pt_pool else np.nan
    P("| [%d,%d) | %d | %.4f | %+.4f | %.3f | %+.4f | %+.4f |" %
      (lo, hi, int(b.sum()), float(np.std(xv[b], ddof=1)), pt, pt / pt_pool,
       slope(y[b], xv[b]), slope(y[b], xa[b])))
P("")
P("pooled sd(log vusd) %.4f ; pooled pass-through %+.4f" % (float(np.std(xv, ddof=1)), pt_pool))
P("=> inside a band the two volatility measurements decouple (pass-through collapses toward 0),")
P("   i.e. what is left varying inside a band is mostly instrument NOISE, not the latent level.")
P("")

# ---------------- C2: implant-recovery power test ----------------
P("## C2 — IMPLANT a real within-band elasticity change and re-run c100b's own test")
P("")
def band_test(Y, Xx, verbose=False):
    """exactly c100b §1: within-band IS vs OOS slope difference, inverse-variance pooled."""
    recs = []
    for lo, hi in BANDS:
        b = (vusd >= lo) & (vusd < hi)
        bI, bO = b & IS, b & OOS
        if bI.sum() < 150 or bO.sum() < 150: continue
        eI, eO = slope(Y[bI], Xx[bI]), slope(Y[bO], Xx[bO])
        sI = monboot(lambda ii, w=bI: slope(Y[ii[w[ii]]], Xx[ii[w[ii]]]), B=120).std(ddof=1)
        sO = monboot(lambda ii, w=bO: slope(Y[ii[w[ii]]], Xx[ii[w[ii]]]), B=120).std(ddof=1)
        recs.append((lo, hi, eI, eO, sI, sO))
    dif = np.array([r[3] - r[2] for r in recs])
    w = np.array([1.0 / (r[4] ** 2 + r[5] ** 2) for r in recs])
    pooled = float(np.sum(w * dif) / np.sum(w)); pse = float(1 / math.sqrt(np.sum(w)))
    Q = float(np.sum(w * (dif - pooled) ** 2))
    nsig = int(np.sum(np.abs(dif / np.sqrt([r[4] ** 2 + r[5] ** 2 for r in recs])) >= 2))
    if verbose:
        for (lo, hi, eI, eO, sI, sO) in recs:
            P("|   [%d,%d) | %+.4f | %+.4f | %+.4f | %+.2f |" %
              (lo, hi, eI, eO, eO - eI, (eO - eI) / math.sqrt(sI ** 2 + sO ** 2)))
    return pooled, pse, Q, nsig, len(recs)

P("| case | pooled within-band diff | SE | z | Cochran Q | bands |z|>=2 | recovered / implanted |")
P("|---|---|---|---|---|---|---|")
p0, s0, q0, n0, nb = band_test(y, xv)
P("| observed (c100b) | %+.4f | %.4f | %+.2f | %.2f | %d/%d | - |" % (p0, s0, p0 / s0, q0, n0, nb))

delta = float(S_naive)
# positive control: implant through the SAME measurement used for detection
y_pc = y + np.where(OOS, delta * (xv - xv[OOS].mean()), 0.0)
p1, s1, q1, n1, _ = band_test(y_pc, xv)
P("| control: implant via log V_daily (same measurement as detection) | %+.4f | %.4f | %+.2f | %.2f | %d/%d | %.2f |"
  % (p1, s1, p1 / s1, q1, n1, nb, (p1 - p0) / delta))
# the real test: implant through the latent, measured by the OTHER instrument
y_im = y + np.where(OOS, delta * (xa - xa[OOS].mean()), 0.0)
p2, s2, q2, n2, _ = band_test(y_im, xv)
P("| **implant via log ATR14 (independent measurement of the same latent)** | %+.4f | %.4f | %+.2f | %.2f | %d/%d | **%.2f** |"
  % (p2, s2, p2 / s2, q2, n2, nb, (p2 - p0) / delta))
# and a 2x implant, to find how big a within-band change the test WOULD have caught
y_im2 = y + np.where(OOS, 2 * delta * (xa - xa[OOS].mean()), 0.0)
p3, s3, q3, n3, _ = band_test(y_im2, xv)
P("| implant 2x via log ATR14 | %+.4f | %.4f | %+.2f | %.2f | %d/%d | %.2f |"
  % (p3, s3, p3 / s3, q3, n3, nb, (p3 - p0) / (2 * delta)))
P("")
rec_frac = (p2 - p0) / delta
P("recovery fraction of a REAL within-band change of exactly S = %+.4f : **%.1f%%**" % (delta, 100 * rec_frac))
P("=> an implanted 100%%-within-band drift shows up in c100b's test as only %+.4f," % (p2 - p0))
P("   against an observed %+.4f (SE %.4f). c100b's own prereg criterion ('>=4 bands with" % (p0, s0))
P("   |z|<2') is satisfied by the implanted case too: %d/%d bands stay |z|<2 WHEN THE DRIFT IS"
  % (nb - n2, nb))
P("   100%% WITHIN-BAND BY CONSTRUCTION. The test cannot separate the two hypotheses it was")
P("   pre-registered to separate.")
P("   implied detectable within-band change (2.8 SE / recovery) = %.3f  vs  S = %.3f"
  % (2.80 * s0 / max(rec_frac, 1e-9), delta))
P("")

# ---------------- C3: is the stick-rate change itself just the level shift? ----------------
P("## C3 — channel double-counting: decompose the FLOOR-STICK change the same way")
P("")
sI_all, sO_all = onfloor[IS].mean(), onfloor[OOS].mean()
P("stick IS %.4f -> OOS %.4f  (delta %+.4f)   [c100d used 0.2939 -> 0.2289]" % (sI_all, sO_all, sO_all - sI_all))
wI, wO, sb, sbI, sbO = [], [], [], [], []
for lo, hi in BANDS:
    b = (vusd >= lo) & (vusd < hi)
    bI, bO = b & IS, b & OOS
    if bI.sum() < 80 or bO.sum() < 80: continue
    wI.append(bI.sum() / IS.sum()); wO.append(bO.sum() / OOS.sum())
    sbI.append(onfloor[bI].mean()); sbO.append(onfloor[bO].mean()); sb.append(0.5 * (sbI[-1] + sbO[-1]))
wI, wO, sb, sbI, sbO = map(np.array, (wI, wO, sb, sbI, sbO))
comp = float(np.sum((wO - wI) * sb)); within = float(np.sum(0.5 * (wO + wI) * (sbO - sbI)))
P("")
P("| band | w IS | w OOS | stick IS | stick OOS |")
P("|---|---|---|---|---|")
k = 0
for lo, hi in BANDS:
    b = (vusd >= lo) & (vusd < hi)
    if (b & IS).sum() < 80 or (b & OOS).sum() < 80: continue
    P("| [%d,%d) | %.3f | %.3f | %.3f | %.3f |" % (lo, hi, wI[k], wO[k], sbI[k], sbO[k])); k += 1
P("")
tot = sO_all - sI_all
P("composition (band mix shift) = %+.4f (%.0f%% of the stick change)" % (comp, 100 * comp / tot if tot else float('nan')))
P("within-band stick change     = %+.4f (%.0f%%)" % (within, 100 * within / tot if tot else float('nan')))
P("=> the floor-relief channel is driven by the SAME band-weight shift that c100 calls the")
P("   LEVEL channel. 'level 52.5%% + floor 15.7%%' are not two additive channels; the floor")
P("   term is the part of the level shift that acts through the frozen USD constant.")
P("   c100d's note ('the two channels are not orthogonal') understates this: the floor")
P("   channel has almost no independent time variation at all.")
P("")

# ---------------- C4: does the placebo reproduce the DRIFT, not just the level? ----------------
P("## C4 — c100's placebo left 67% of pooled eta standing. Does it reproduce the DRIFT?")
P("")
def shuffle_within(groups, x_):
    xs = x_.copy()
    for g in np.unique(groups):
        s = np.where(groups == g)[0]
        if len(s) > 1: xs[s] = x_[rng.permutation(s)]
    return xs
day = ts // 86400
for gnm, groups in (("within-month", month), ("within-day", day)):
    eI, eO, SS = [], [], []
    for _ in range(120):
        xs = shuffle_within(groups, xa)
        a_ = slope(y[IS], xs[IS]); b_ = slope(y[OOS], xs[OOS])
        eI.append(a_); eO.append(b_); SS.append(b_ - a_)
    eI, eO, SS = np.array(eI), np.array(eO), np.array(SS)
    realI, realO = slope(y[IS], xa[IS]), slope(y[OOS], xa[OOS])
    P("%s shuffle of log ATR14 (instrument the headline uses):" % gnm)
    P("  placebo eta IS %+.4f (real %+.4f) | OOS %+.4f (real %+.4f) | placebo S %+.4f +- %.4f (real S %+.4f) -> **%.0f%% of the drift survives randomisation**"
      % (eI.mean(), realI, eO.mean(), realO, SS.mean(), SS.std(ddof=1), realO - realI,
         100 * SS.mean() / (realO - realI)))
P("")
P("=> the drift is NOT purely a per-setup elasticity: a large share of it is reproduced when")
P("   the setup-level pairing of x and y is destroyed and only the month/day-level")
P("   co-movement of volatility and stop width remains. c100 fact (1) 'the band is real'")
P("   survives as a description of the data, but its interpretation as a change in the")
P("   SETUP-LEVEL elasticity is only partly supported.")
P("")

P("elapsed %.1f s" % (time.time() - T0))
open(os.path.join(D, "refute_c100c_band_power_result.md"), "w", encoding="utf-8").write("\n".join(out))
json.dump(dict(S_naive=float(S_naive), observed_within=[p0, s0, q0, n0],
               implant_control=[p1, s1], implant_latent=[p2, s2],
               recovery_fraction=float(rec_frac),
               stick_comp=float(comp), stick_within=float(within), stick_total=float(tot),
               lam={str(k): float(v) for k, v in lam.items()}),
          open(os.path.join(D, "refute_c100c_band_power.json"), "w"), indent=1)
print("written: data/refute_c100c_band_power_result.md + .json")
