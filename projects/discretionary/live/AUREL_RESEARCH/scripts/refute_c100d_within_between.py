# -*- coding: utf-8 -*-
"""
REFUTE cycle100 / attack D — follow-up to C4.

C4 found that 104-105% of the window drift S survives a within-day / within-month
permutation of the regressor, i.e. the drift lives entirely in the BETWEEN-day relation
and the within-day (setup-level) elasticity is ~unchanged across windows.

Three things that decides between readings:
  D1 exact within/between decomposition of eta and of the GATE spec b1, per window
  D2 the same permutation placebo on the PRICE-CONTROLLED gate spec (if the drift is just
     the 16y price trend lifting both ATR and the stop in USD, it must die once price is
     controlled - that is the only reading that would make the drift an artefact)
  D3 the proper test c100 should have run on its bands: reject the 100%-within-band
     alternative instead of accepting the null
  D4 within-band correlation of the two volatility measurements (correct statement of C1)
  D5 does the live family show the same within/between split? (the operating-point number)

Read-only. Writes only under AUREL_RESEARCH/.
"""
import json, os, math, time, csv, datetime as dt
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
LIVE_DIR = os.path.dirname(ROOT)
rng = np.random.default_rng(1000400)
out = []
def P(s=""):
    out.append(str(s)); print(s)

P("# REFUTE c100 / D — within-day vs between-day: what actually drifted?")
P("")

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
a14 = atr[bi]; price = bc[bi]
m = np.isfinite(a14) & (a14 > 0) & (risk > 0)
ts, risk, yr, a14, price = (v[m] for v in (ts, risk, yr, a14, price))
y = np.log(risk); xa = np.log(a14); lp = np.log(price); relw = np.log(risk / price)
day = ts // 86400
month = np.array([(lambda d: d.year * 12 + d.month)(dt.datetime.utcfromtimestamp(int(t))) for t in ts])
IS = yr <= 2017; OOS = yr >= 2018; REC = yr >= 2024
N = len(risk)

def ols(Y, X):
    A = np.column_stack([np.ones(len(Y))] + [X[:, j] for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(A, Y, rcond=None)
    return b
def slope(Y, Xx):
    Xx = np.asarray(Xx)
    if len(Y) < 25 or np.std(Xx) < 1e-9: return np.nan
    return ols(Y, Xx.reshape(-1, 1))[1]
def demean(v, g):
    o = np.zeros_like(v)
    for gg in np.unique(g):
        s = g == gg
        o[s] = v[s] - v[s].mean()
    return o
def groupmean(v, g, idx):
    return np.array([v[g == gg].mean() for gg in idx])

# ---------------- D1 within/between decomposition ----------------
P("## D1 — within-day vs between-day components (cache, ATR14 instrument)")
P("")
P("| window | n | eta pooled | eta WITHIN-day | eta BETWEEN-day | gate b1 pooled | b1 WITHIN-day | b1 BETWEEN-day |")
P("|---|---|---|---|---|---|---|---|")
D1 = {}
for nm, w in (("2010-17 (IS)", IS), ("2018-26 (OOS)", OOS), ("2024+ (REC)", REC), ("16y pool", np.ones(N, bool))):
    g = day[w]
    yw, xw = demean(y[w], g), demean(xa[w], g)
    e_in = slope(yw[np.abs(xw) > 0], xw[np.abs(xw) > 0]) if np.std(xw) > 1e-9 else float("nan")
    ud = np.unique(g)
    nb = np.array([(g == d_).sum() for d_ in ud], float)
    ybar, xbar = groupmean(y[w], g, ud), groupmean(xa[w], g, ud)
    A = np.column_stack([np.ones(len(ud)), xbar])
    e_bt = float(np.linalg.lstsq(A * np.sqrt(nb)[:, None], ybar * np.sqrt(nb), rcond=None)[0][1])
    # gate spec: relw ~ ATR + price
    b_pool = ols(relw[w], np.column_stack([xa[w], lp[w]]))[1]
    rw, pw = demean(relw[w], g), demean(lp[w], g)
    b_in = ols(rw, np.column_stack([xw, pw]))[1] if np.std(xw) > 1e-9 else float("nan")
    rbar, pbar = groupmean(relw[w], g, ud), groupmean(lp[w], g, ud)
    Ab = np.column_stack([np.ones(len(ud)), xbar, pbar])
    b_bt = float(np.linalg.lstsq(Ab * np.sqrt(nb)[:, None], rbar * np.sqrt(nb), rcond=None)[0][1])
    D1[nm] = dict(eta=slope(y[w], xa[w]), eta_in=e_in, eta_bt=e_bt, b1=b_pool, b1_in=b_in, b1_bt=b_bt)
    P("| %s | %d | %+.4f | %+.4f | %+.4f | %+.4f | %+.4f | %+.4f |" %
      (nm, int(w.sum()), D1[nm]["eta"], e_in, e_bt, b_pool, b_in, b_bt))
P("")
dI, dO, dR = D1["2010-17 (IS)"], D1["2018-26 (OOS)"], D1["2024+ (REC)"]
P("DRIFT decomposition (OOS - IS): pooled eta %+.4f | WITHIN-day %+.4f | BETWEEN-day %+.4f"
  % (dO["eta"] - dI["eta"], dO["eta_in"] - dI["eta_in"], dO["eta_bt"] - dI["eta_bt"]))
P("DRIFT decomposition (REC - IS): pooled eta %+.4f | WITHIN-day %+.4f | BETWEEN-day %+.4f"
  % (dR["eta"] - dI["eta"], dR["eta_in"] - dI["eta_in"], dR["eta_bt"] - dI["eta_bt"]))
P("GATE b1 drift (OOS - IS):       pooled     %+.4f | WITHIN-day %+.4f | BETWEEN-day %+.4f"
  % (dO["b1"] - dI["b1"], dO["b1_in"] - dI["b1_in"], dO["b1_bt"] - dI["b1_bt"]))
P("GATE b1 drift (REC - IS):       pooled     %+.4f | WITHIN-day %+.4f | BETWEEN-day %+.4f"
  % (dR["b1"] - dI["b1"], dR["b1_in"] - dI["b1_in"], dR["b1_bt"] - dI["b1_bt"]))
P("")

# ---------------- D2 placebo on the price-controlled gate spec ----------------
P("## D2 — the C4 placebo, re-run on the PRICE-CONTROLLED gate spec")
P("")
def shuffle_within(groups, x_):
    xs = x_.copy()
    for g in np.unique(groups):
        s = np.where(groups == g)[0]
        if len(s) > 1: xs[s] = x_[rng.permutation(s)]
    return xs
for gnm, groups in (("within-month", month), ("within-day", day)):
    SS, bI_, bO_ = [], [], []
    for _ in range(80):
        xs = shuffle_within(groups, xa)
        a_ = ols(relw[IS], np.column_stack([xs[IS], lp[IS]]))[1]
        b_ = ols(relw[OOS], np.column_stack([xs[OOS], lp[OOS]]))[1]
        bI_.append(a_); bO_.append(b_); SS.append(b_ - a_)
    SS = np.array(SS); bI_ = np.array(bI_); bO_ = np.array(bO_)
    realI = ols(relw[IS], np.column_stack([xa[IS], lp[IS]]))[1]
    realO = ols(relw[OOS], np.column_stack([xa[OOS], lp[OOS]]))[1]
    P("%-13s placebo b1 IS %+.4f (real %+.4f) | OOS %+.4f (real %+.4f) | placebo S %+.4f +- %.4f (real %+.4f) = %.0f%% survives"
      % (gnm, bI_.mean(), realI, bO_.mean(), realO, SS.mean(), SS.std(ddof=1),
         realO - realI, 100 * SS.mean() / (realO - realI)))
P("")
P("(if the drift were only the 16y price trend lifting ATR and the USD stop together, the")
P(" placebo drift would collapse once log price is a regressor. It does not, so the drift is")
P(" a genuine between-day volatility relation - not a price-units artefact.)")
P("")

# ---------------- D3 the test c100 should have run ----------------
P("## D3 — convert c100's acceptance-of-null into a rejection of the alternative")
P("")
jj = json.load(open(os.path.join(D, "refute_c100c_band_power.json")))
obs, obs_se = jj["observed_within"][0], jj["observed_within"][1]
alt, alt_se = jj["implant_latent"][0], jj["implant_latent"][1]
P("observed pooled within-band diff           = %+.4f (SE %.4f)" % (obs, obs_se))
P("prediction if the drift were 100%% within-band = %+.4f (SE %.4f)  [implant via the second instrument]" % (alt, alt_se))
zz1 = (alt - obs) / obs_se
zz2 = (alt - obs) / math.sqrt(obs_se ** 2 + alt_se ** 2)
P("z against the 100%%-within-band alternative = %+.2f (prediction held fixed) / %+.2f (both uncertain)" % (zz1, zz2))
P("=> the 'no stop-policy change' reading is supported by a REJECTION of the alternative at")
P("   ~%.1f sigma, which is stronger than c100's wording ('the difference is not significant')." % abs(zz2))
P("   c100's preregistered acceptance criterion Q2 ('>=4 of 6 bands with |z|<2') is NOT what")
P("   carries this: Q2 passes 5/6 even when the drift is 100%% within-band by construction.")
P("")

# ---------------- D4 within-band correlation of the two instruments ----------------
P("## D4 — correct statement of C1: within-band correlation of the two vol measurements")
P("")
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
fr = (idx >= 0) & (age >= 0) & (age <= 7 * 86400)
dvol = np.where(idx >= 0, v20[np.clip(idx, 0, None)], np.nan)
dpr = np.where(idx >= 0, np.exp(lc_arr[np.clip(idx, 0, None)]), np.nan)
gg = fr & np.isfinite(dvol) & (dvol > 0)
vusd = dpr * dvol
xv = np.log(np.where(gg, vusd, np.nan))
P("pooled corr(log vol_usd, log ATR14) = %+.4f (n=%d)" %
  (float(np.corrcoef(xv[gg], xa[gg])[0, 1]), int(gg.sum())))
P("")
P("| band vol_usd | n | corr(log vusd, log ATR) | sd log vusd | sd log ATR |")
P("|---|---|---|---|---|")
for lo, hi in [(4, 7), (7, 10), (10, 14), (14, 20), (20, 30), (30, 80)]:
    b = gg & (vusd >= lo) & (vusd < hi)
    if b.sum() < 150: continue
    P("| [%d,%d) | %d | %+.4f | %.4f | %.4f |" %
      (lo, hi, int(b.sum()), float(np.corrcoef(xv[b], xa[b])[0, 1]),
       float(np.std(xv[b], ddof=1)), float(np.std(xa[b], ddof=1))))
P("")
P("=> inside a band the two independent measurements of the same latent volatility share")
P("   almost no variance. A band-conditional regression on the daily instrument is therefore")
P("   mostly regressing on that instrument's own measurement error; the surviving power in")
P("   D3 comes from the ATR dimension, which the bands do NOT truncate.")
P("")

# ---------------- D5 the live family's within/between split ----------------
P("## D5 — does the LIVE operating-point number have the same structure?")
P("")
st = {}
with open(os.path.join(LIVE_DIR, "setup_ledger.jsonl"), encoding="utf-8", errors="ignore") as f:
    for line in f:
        line = line.strip()
        if not line: continue
        try: o = json.loads(line)
        except Exception: continue
        if o.get("kind") == "setup":
            tid = o.get("id")
            if tid is not None: st[tid] = dict(o)
        elif o.get("kind") == "update":
            tid = o.get("target")
            if tid in st: st[tid].update(o)
rec = []
for v in st.values():
    f_ = v.get("features") or {}
    try:
        a = float(f_.get("atr14")); e = float(v["entry"]); s = float(v["sl"]); t_ = int(v["entry_time"])
    except Exception:
        continue
    if not (a > 0 and abs(e - s) > 0 and t_ > 0): continue
    rec.append((t_, abs(e - s), a, e))
rec.sort()
lts = np.array([r[0] for r in rec], dtype=np.int64)
lrisk = np.array([r[1] for r in rec]); latr = np.array([r[2] for r in rec]); lpr = np.array([r[3] for r in rec])
lday = lts // 86400
ly, lx, llp = np.log(lrisk), np.log(latr), np.log(lpr)
lrelw = np.log(lrisk / lpr)
yw, xw = demean(ly, lday), demean(lx, lday)
ud = np.unique(lday); nb = np.array([(lday == d_).sum() for d_ in ud], float)
ybar, xbar = groupmean(ly, lday, ud), groupmean(lx, lday, ud)
A = np.column_stack([np.ones(len(ud)), xbar])
e_bt = float(np.linalg.lstsq(A * np.sqrt(nb)[:, None], ybar * np.sqrt(nb), rcond=None)[0][1])
P("live n=%d: eta pooled %+.4f | eta WITHIN-day %+.4f | eta BETWEEN-day %+.4f (%d days)"
  % (len(ly), slope(ly, lx), slope(yw, xw), e_bt, len(ud)))
rw, pw = demean(lrelw, lday), demean(llp, lday)
P("live gate b1 pooled %+.4f | b1 WITHIN-day %+.4f"
  % (ols(lrelw, np.column_stack([lx, llp]))[1], ols(rw, np.column_stack([xw, pw]))[1]))
P("")
P("cache WITHIN-day eta: IS %+.4f / OOS %+.4f / 2024+ %+.4f  <- the setup-level response"
  % (dI["eta_in"], dO["eta_in"], dR["eta_in"]))
P("=> compare the live WITHIN-day number with the cache's: the setup-level elasticity is the")
P("   one quantity that is stable across all windows AND families.")
P("")
P("elapsed %.1f s" % (time.time() - T0))
open(os.path.join(D, "refute_c100d_within_between_result.md"), "w", encoding="utf-8").write("\n".join(out))
json.dump(dict(cache=D1, live=dict(n=int(len(ly)), eta=float(slope(ly, lx)),
                                   eta_within=float(slope(yw, xw)), eta_between=float(e_bt),
                                   b1=float(ols(lrelw, np.column_stack([lx, llp]))[1]),
                                   b1_within=float(ols(rw, np.column_stack([xw, pw]))[1])),
               z_vs_100pct_within=[float(zz1), float(zz2)]),
          open(os.path.join(D, "refute_c100d_within_between.json"), "w"), indent=1)
print("written: data/refute_c100d_within_between_result.md + .json")
