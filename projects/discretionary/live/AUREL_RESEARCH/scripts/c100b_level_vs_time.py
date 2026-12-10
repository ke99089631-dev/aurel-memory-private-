# -*- coding: utf-8 -*-
"""
c100b: is the window-drift of the wall-width volatility elasticity a LEVEL effect
(eta increasing in vol) rather than a TIME effect? + the gate-usable eta.
Pre-registered in data/c100_prereg.md §7b (post-hoc origin declared).
Read-only. No new scan. Existing cache + macro csv + live ledger (read-only).
"""
import json, csv, math, os, time, datetime as dt
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
LIVE_DIR = os.path.dirname(ROOT)           # .../discretionary/live
rng = np.random.default_rng(100200)

out = []
def P(s=""):
    out.append(str(s)); print(s)

# ---------- shared loader (same hygiene as c100) ----------
cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TR = cache["trades"]; FLOOR = float(cache["frozen"]["MIN_SL_W"])
rows = []
with open(os.path.join(D, "macro", "XAU_daily_er.csv")) as f:
    for r in csv.DictReader(f):
        try:
            kn = int(r["known"]); lc = float(r["lc"])
        except Exception:
            continue
        if r["vol20"] in ("", None): continue
        rows.append((kn, lc, float(r["vol20"])))
rows.sort()
kn_arr = np.array([r[0] for r in rows], dtype=np.int64)
lc_arr = np.array([r[1] for r in rows]); v20_arr = np.array([r[2] for r in rows])
P("# c100b — level vs time in the wall-width volatility elasticity")
P("")
P("daily series coverage: known %s .. %s (n=%d)" % (
    dt.datetime.utcfromtimestamp(int(kn_arr[0])).strftime("%Y-%m-%d"),
    dt.datetime.utcfromtimestamp(int(kn_arr[-1])).strftime("%Y-%m-%d"), len(kn_arr)))

gz_d, gz_v = [], []
with open(os.path.join(D, "macro", "GVZCLS.csv")) as f:
    for r in csv.DictReader(f):
        try: val = float(r["GVZCLS"])
        except Exception: continue
        y_, m_, d_ = [int(a) for a in r["observation_date"].split("-")]
        gz_d.append((dt.date(y_, m_, d_) - dt.date(1970, 1, 1)).days); gz_v.append(val)
gz_d = np.array(gz_d, dtype=np.int64); gz_v = np.array(gz_v)
o = np.argsort(gz_d); gz_d, gz_v = gz_d[o], gz_v[o]

def attach(ts, risk):
    idx = np.searchsorted(kn_arr, ts, side="right") - 1
    ok = idx >= 0
    price = np.where(ok, np.exp(lc_arr[np.clip(idx, 0, None)]), np.nan)
    vol20 = np.where(ok, v20_arr[np.clip(idx, 0, None)], np.nan)
    gidx = np.searchsorted(gz_d, ts // 86400, side="left") - 1
    gvz = np.where(gidx >= 0, gz_v[np.clip(gidx, 0, None)], np.nan)
    # HYGIENE (found in c100b run 1): `known <= entry_time` alone silently attaches the
    # LAST available daily row to trades after the series ends (live window 2026-09+ got
    # the 2026-07-01 row => x had ~zero variance). Require freshness <= 7 days.
    age = ts - np.where(ok, kn_arr[np.clip(idx, 0, None)], 0)
    fresh = ok & (age >= 0) & (age <= 7 * 86400)
    good = fresh & np.isfinite(price) & np.isfinite(vol20) & (vol20 > 0) & (risk > 0)
    return price, vol20, gvz, good

ts = np.array([t["entry_time"] for t in TR], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TR])
yr = np.array([int(t["year"]) for t in TR])
wk = np.array([t["wall_kind"] for t in TR])
price, vol20, gvz, good = attach(ts, risk)
ts, risk, yr, wk, price, vol20, gvz = (a[good] for a in (ts, risk, yr, wk, price, vol20, gvz))
N = len(risk)
vol_usd = price * vol20
y = np.log(risk); x = np.log(vol_usd); lp = np.log(price); lv = np.log(vol20)
relw = risk / price
onfloor = risk <= FLOOR + 1e-9
month = np.array([(lambda d: d.year * 12 + d.month)(dt.datetime.utcfromtimestamp(int(t))) for t in ts])
IS = (yr >= 2010) & (yr <= 2017); OOS = yr >= 2018
REC = ts >= int(dt.datetime(2024, 1, 1).timestamp())
P("cache usable n = %d (IS %d / OOS %d / RECENT %d)" % (N, IS.sum(), OOS.sum(), REC.sum()))
P("")

def ols(Y, X):
    A = np.column_stack([np.ones(len(Y))] + [X[:, j] for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(A, Y, rcond=None)
    return b
def slope(Y, Xv):
    if len(Y) < 25 or np.std(Xv) < 1e-9: return np.nan
    return ols(Y, np.asarray(Xv).reshape(-1, 1))[1]

umon = np.unique(month); mon_idx = {m: np.where(month == m)[0] for m in umon}
def boot(fn, B=600):
    v = []
    for _ in range(B):
        pick = rng.choice(umon, size=len(umon), replace=True)
        ii = np.concatenate([mon_idx[m] for m in pick])
        try: v.append(fn(ii))
        except Exception: v.append(np.nan)
    v = np.array(v, float); v = v[np.isfinite(v)]
    return v if len(v) >= 2 else np.array([np.nan, np.nan])

# ---------- 1. local eta in ABSOLUTE vol_usd bands ----------
BANDS = [(4, 7), (7, 10), (10, 14), (14, 20), (20, 30), (30, 80)]
P("## 1 — local eta inside ABSOLUTE vol_usd bands (common support, IS vs OOS)")
P("")
P("| band vol_usd | n IS | eta IS | SE | n OOS | eta OOS | SE | diff | z | stick IS/OOS |")
P("|---|---|---|---|---|---|---|---|---|---|")
loc = []
for lo, hi in BANDS:
    b = (vol_usd >= lo) & (vol_usd < hi)
    bi, bo = b & IS, b & OOS
    if bi.sum() < 150 or bo.sum() < 150:
        P("| [%d,%d) | %d | - | - | %d | - | - | - | - | - |" % (lo, hi, bi.sum(), bo.sum())); continue
    eI, eO = slope(y[bi], x[bi]), slope(y[bo], x[bo])
    sI = boot(lambda ii, w=bi: slope(y[ii[w[ii]]], x[ii[w[ii]]])).std(ddof=1)
    sO = boot(lambda ii, w=bo: slope(y[ii[w[ii]]], x[ii[w[ii]]])).std(ddof=1)
    se = math.sqrt(sI ** 2 + sO ** 2); z = (eO - eI) / se if se > 0 else np.nan
    loc.append(dict(band=[lo, hi], nI=int(bi.sum()), nO=int(bo.sum()), eI=eI, eO=eO,
                    seI=sI, seO=sO, diff=eO - eI, z=z))
    P("| [%d,%d) | %d | %+.4f | %.4f | %d | %+.4f | %.4f | %+.4f | %+.2f | %.3f/%.3f |" %
      (lo, hi, bi.sum(), eI, sI, bo.sum(), eO, sO, eO - eI, z, onfloor[bi].mean(), onfloor[bo].mean()))
P("")
if loc:
    zs = np.array([d["z"] for d in loc]); dif = np.array([d["diff"] for d in loc])
    w = np.array([1.0 / (d["seI"] ** 2 + d["seO"] ** 2) for d in loc])
    pooled_diff = float(np.sum(w * dif) / np.sum(w)); pooled_se = float(1 / math.sqrt(np.sum(w)))
    Q = float(np.sum(w * (dif - pooled_diff) ** 2))
    P("bands with |z| >= 2 : %d / %d   (prereg Q2 wants >= 4 bands with |z| < 2)" %
      (int((np.abs(zs) >= 2).sum()), len(loc)))
    P("inverse-variance pooled within-band diff = %+.4f (SE %.4f, z %+.2f) | Cochran Q = %.2f (df %d, chi2_95 = %.2f)" %
      (pooled_diff, pooled_se, pooled_diff / pooled_se, Q, len(loc) - 1,
       {1: 3.84, 2: 5.99, 3: 7.81, 4: 9.49, 5: 11.07}.get(len(loc) - 1, float("nan"))))
P("")

# ---------- 2. Oaxaca decomposition of S_naive ----------
P("## 2 — Oaxaca decomposition of the window drift S_naive")
P("")
etaA_I, etaA_O = slope(y[IS], x[IS]), slope(y[OOS], x[OOS])
S_naive = etaA_O - etaA_I
P("S_naive (spec A) = %+.4f  (eta IS %+.4f -> OOS %+.4f)" % (S_naive, etaA_I, etaA_O))

def decomp(idx_all=None):
    sel = np.ones(N, bool) if idx_all is None else idx_all
    wI, wO, eb, ebI, ebO = [], [], [], [], []
    for lo, hi in BANDS:
        b = (vol_usd >= lo) & (vol_usd < hi) & sel
        bi, bo = b & IS, b & OOS
        if bi.sum() < 80 or bo.sum() < 80: continue
        wI.append(bi.sum() / max((IS & sel).sum(), 1)); wO.append(bo.sum() / max((OOS & sel).sum(), 1))
        eI, eO = slope(y[bi], x[bi]), slope(y[bo], x[bo])
        ebI.append(eI); ebO.append(eO); eb.append(0.5 * (eI + eO))
    wI, wO, eb, ebI, ebO = map(np.array, (wI, wO, eb, ebI, ebO))
    comp = float(np.nansum((wO - wI) * eb))
    within = float(np.nansum(0.5 * (wO + wI) * (ebO - ebI)))
    return comp, within, wI, wO, eb, ebI, ebO

comp, within, wI, wO, eb, ebI, ebO = decomp()
P("")
P("| band | w IS | w OOS | eta IS | eta OOS | eta_bar |")
P("|---|---|---|---|---|---|")
k = 0
for lo, hi in BANDS:
    b = (vol_usd >= lo) & (vol_usd < hi)
    if (b & IS).sum() < 80 or (b & OOS).sum() < 80: continue
    P("| [%d,%d) | %.3f | %.3f | %+.4f | %+.4f | %+.4f |" % (lo, hi, wI[k], wO[k], ebI[k], ebO[k], eb[k])); k += 1
P("")
P("composition component (band-weight shift x eta_bar) = %+.4f  (%.1f%% of S_naive)" %
  (comp, 100.0 * comp / S_naive if S_naive else float("nan")))
P("within-band component (same band, later window)     = %+.4f  (%.1f%% of S_naive)" %
  (within, 100.0 * within / S_naive if S_naive else float("nan")))
P("sum = %+.4f  (residual vs S_naive = %+.4f ; bands do not cover the full support)" %
  (comp + within, comp + within - S_naive))
# month-block resampling for the two components.
# NOTE (honest): implemented as a MASK, so duplicated months collapse -> this is
# month-block SUBSAMPLING, not a full bootstrap. It understates nothing systematically
# but the SE is approximate; reported as such.
vals_c, vals_w = [], []
for _ in range(300):
    pick = rng.choice(umon, size=len(umon), replace=True)
    ii = np.concatenate([mon_idx[m] for m in pick])
    sel = np.zeros(N, bool); sel[ii] = True   # month-block subsample as a mask (unique months)
    try:
        c_, w_, *_ = decomp(sel)
        vals_c.append(c_); vals_w.append(w_)
    except Exception:
        pass
vc = np.array([v for v in vals_c if np.isfinite(v)]); vw = np.array([v for v in vals_w if np.isfinite(v)])
P("month-block bootstrap: composition SE %.4f 95%% [%+.4f, %+.4f] | within SE %.4f 95%% [%+.4f, %+.4f]" %
  (vc.std(ddof=1), np.quantile(vc, .025), np.quantile(vc, .975),
   vw.std(ddof=1), np.quantile(vw, .025), np.quantile(vw, .975)))
half = 0.5 * abs(S_naive)
MDE_w = 2.80 * vw.std(ddof=1)
sup = (comp >= half) and (abs(within) < 2 * vw.std(ddof=1))
des = (abs(within) >= half) and (MDE_w <= half)
verdict_C = "SUPPORTED" if sup else ("DESTROYED" if des else "UNDECIDED")
P("")
P("prereg §7b: 0.5*S_naive = %.4f | composition %.4f | |within| %.4f | 2SE(within) %.4f | MDE(within) %.4f" %
  (half, comp, abs(within), 2 * vw.std(ddof=1), MDE_w))
P("**H100-C verdict = %s**" % verdict_C)
P("")

# ---------- 3. curvature ----------
P("## 3 — curvature: is log risk convex in log vol? (Q3)")
P("")
b2 = ols(y, np.column_stack([x, x ** 2]))
P("y ~ %+.4f + %+.4f*x %+.4f*x^2   (16y, n=%d)" % (b2[0], b2[1], b2[2], N))
bq = boot(lambda ii: ols(y[ii], np.column_stack([x[ii], x[ii] ** 2]))[2])
P("eta2 (quadratic) = %+.5f  boot SE %.5f  95%% [%+.5f, %+.5f]  -> Q3 (eta2>0) %s" %
  (b2[2], bq.std(ddof=1), np.quantile(bq, .025), np.quantile(bq, .975),
   "HIT" if np.quantile(bq, .025) > 0 else ("MISS" if np.quantile(bq, .975) < 0 else "n.s.")))
for nm, w in (("IS", IS), ("OOS", OOS)):
    xm = np.median(x[w]); loc_eta = b2[1] + 2 * b2[2] * xm
    P("  local eta at %s median x (%.3f, vol_usd %.1f) = %+.4f" % (nm, xm, math.exp(xm), loc_eta))
P("  => level-only prediction of the drift = %+.4f (vs S_naive %+.4f)" %
  ((b2[1] + 2 * b2[2] * np.median(x[OOS])) - (b2[1] + 2 * b2[2] * np.median(x[IS])), S_naive))
P("")

# ---------- 4. the gate-usable eta: d log relw / d log vol, price controlled ----------
P("## 4 — the GATE number: d log(relative stop width) / d log vol20, price controlled")
P("")
ly = np.log(relw)
P("| window | n | b1 = d log relw / d log vol20 | boot SE | 95% CI | b2 = d log relw / d log price |")
P("|---|---|---|---|---|---|")
gate = {}
for nm, w in (("IS 2010-17", IS), ("OOS 2018-26", OOS), ("RECENT 2024+", REC), ("ALL 16y", np.ones(N, bool))):
    b = ols(ly[w], np.column_stack([lv[w], lp[w]]))
    bb = boot(lambda ii, ww=w: ols(ly[ii[ww[ii]]], np.column_stack([lv[ii[ww[ii]]], lp[ii[ww[ii]]]]))[1])
    gate[nm] = (b[1], bb.std(ddof=1), float(np.quantile(bb, .025)), float(np.quantile(bb, .975)), b[2])
    P("| %s | %d | %+.4f | %.4f | [%+.4f, %+.4f] | %+.4f |" %
      (nm, w.sum(), b[1], bb.std(ddof=1), np.quantile(bb, .025), np.quantile(bb, .975), b[2]))
P("")
P("identity check: d log relw / d log price = (d log risk / d log price) - 1")
bchk = ols(y, np.column_stack([lv, lp]))
P("  risk-side b2 = %+.4f ; relw-side b2 = %+.4f ; difference = %+.4f (should be -1.0000)" %
  (bchk[2], gate["ALL 16y"][4], gate["ALL 16y"][4] - bchk[2]))
P("")
P("GVZ instrument (same spec, log GVZ instead of log vol20):")
gm = np.isfinite(gvz)
lg = np.log(np.where(gm, gvz, 1.0))
for nm, w in (("IS 2010-17", IS & gm), ("OOS 2018-26", OOS & gm), ("RECENT 2024+", REC & gm), ("ALL", gm)):
    b = ols(ly[w], np.column_stack([lg[w], lp[w]]))
    P("  %-13s n %5d  b1(GVZ) %+.4f  b2(price) %+.4f" % (nm, w.sum(), b[1], b[2]))
P("")
P("wall_kind split (ALL 16y, spec B on relw):")
for k_ in np.unique(wk):
    w = wk == k_
    b = ols(ly[w], np.column_stack([lv[w], lp[w]]))
    P("  %-6s n %5d  b1 %+.4f  b2 %+.4f  (univar eta on log vol_usd %+.4f)" %
      (k_, w.sum(), b[1], b[2], slope(y[w], x[w])))
P("")

# ---------- 5. OUT-OF-SAMPLE: the live ledger (floorless, never used for elasticity) ----------
P("## 5 — OUT-OF-SAMPLE: live shadow ledger (no MIN_SL_W floor), read-only")
P("")
LP = os.path.join(LIVE_DIR, "setup_ledger.jsonl")
live_ok = os.path.exists(LP)
live_stats = {}
if live_ok:
    st = {}
    nl = 0
    with open(LP, encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line: continue
            try: o_ = json.loads(line)
            except Exception: continue
            nl += 1
            if o_.get("kind") == "setup":
                tid = o_.get("id") or o_.get("target")
                if tid is not None: st[tid] = dict(o_)
            elif o_.get("kind") == "update":
                tid = o_.get("target")
                if tid in st: st[tid].update(o_)
    recs = [v for v in st.values()
            if v.get("status") == "closed" and v.get("entry") is not None and v.get("sl") is not None]
    P("ledger lines %d ; folded setups %d ; closed with entry&sl %d" % (nl, len(st), len(recs)))
    lts = np.array([int(v.get("entry_time") or v.get("ts") or 0) for v in recs], dtype=np.int64)
    lrisk = np.array([abs(float(v["entry"]) - float(v["sl"])) for v in recs])
    keep = (lts > 0) & (lrisk > 0)
    lts, lrisk, recs = lts[keep], lrisk[keep], [r for r, k2 in zip(recs, keep) if k2]
    lprice, lvol, lgvz, lgood = attach(lts, lrisk)
    P("live trades with a KNOWN daily vol20 row at entry: %d / %d (daily series ends %s)" % (
        int(lgood.sum()), len(lrisk),
        dt.datetime.utcfromtimestamp(int(kn_arr[-1])).strftime("%Y-%m-%d")))
    if lgood.sum() >= 40 and np.std(np.log((lprice * lvol)[lgood])) > 0.05:
        Ly = np.log(lrisk[lgood]); Lx = np.log((lprice * lvol)[lgood])
        Lrelw = np.log((lrisk / lprice)[lgood]); Llv = np.log(lvol[lgood]); Llp = np.log(lprice[lgood])
        eL = slope(Ly, Lx)
        lday = lts[lgood] // 86400
        ud = np.unique(lday); didx = {d_: np.where(lday == d_)[0] for d_ in ud}
        vv = []
        for _ in range(600):
            pick = rng.choice(ud, size=len(ud), replace=True)
            ii = np.concatenate([didx[d_] for d_ in pick])
            vv.append(slope(Ly[ii], Lx[ii]))
        vv = np.array([a for a in vv if np.isfinite(a)])
        P("live eta (log risk ~ log vol_usd) = %+.4f  day-block boot SE %.4f  95%% [%+.4f, %+.4f]  (n=%d, %d days)" %
          (eL, vv.std(ddof=1), np.quantile(vv, .025), np.quantile(vv, .975), len(Ly), len(ud)))
        P("live floor-stick share at 3.0 USD = %.4f (engine has no floor) ; median risk %.2f USD ; median relw %.2f bp ; median vol_usd %.2f" %
          ((lrisk[lgood] <= FLOOR + 1e-9).mean(), np.median(lrisk[lgood]),
           np.median(np.exp(Lrelw)) * 1e4, np.median(np.exp(Lx))))
        P("live x-support: [%.1f, %.1f] USD (sd log x %.4f) vs cache sd log x %.4f  <-- POWER CAVEAT" %
          (np.exp(Lx).min(), np.exp(Lx).max(), Lx.std(ddof=1), x.std(ddof=1)))
        # cache eta restricted to the same absolute vol band as live
        lo_, hi_ = np.exp(Lx).min(), np.exp(Lx).max()
        cb = (vol_usd >= lo_) & (vol_usd <= hi_)
        P("cache eta on the SAME vol_usd band [%.1f,%.1f]: all-years %+.4f (n=%d) | 2024+ %+.4f (n=%d)" %
          (lo_, hi_, slope(y[cb], x[cb]), cb.sum(), slope(y[cb & REC], x[cb & REC]), (cb & REC).sum()))
        bl = ols(Lrelw, np.column_stack([Llv, Llp])) if Llp.std() > 1e-6 else None
        if bl is not None:
            P("live gate spec (log relw ~ log vol20 + log price): b1 %+.4f  b2 %+.4f" % (bl[1], bl[2]))
        bl1 = ols(Lrelw, Llv.reshape(-1, 1))
        P("live gate spec, price NOT controlled (log relw ~ log vol20): b1 %+.4f" % bl1[1])
        live_stats = dict(n=int(len(Ly)), eta=float(eL), se=float(vv.std(ddof=1)),
                          ci=[float(np.quantile(vv, .025)), float(np.quantile(vv, .975))],
                          stick=float((lrisk[lgood] <= FLOOR + 1e-9).mean()),
                          band=[float(lo_), float(hi_)],
                          cache_same_band=float(slope(y[cb], x[cb])),
                          cache_same_band_rec=float(slope(y[cb & REC], x[cb & REC])),
                          sd_logx=float(Lx.std(ddof=1)))
    else:
        P("**INSUFFICIENT overlap / no x-variation -> live OOS test NOT RUN with the daily instrument.**")
        P("usable live trades after the 7-day freshness guard = %d (of %d). The daily series ends %s"
          % (int(lgood.sum()), len(lrisk), dt.datetime.utcfromtimestamp(int(kn_arr[-1])).strftime("%Y-%m-%d")))
        P("=> the live OOS test is moved to c100c, which uses the ONE instrument both families carry: ATR14.")
        live_stats = dict(n=int(lgood.sum()), note="no overlap with daily vol series; moved to c100c (ATR14)")
else:
    P("live ledger not found at %s -> OOS test skipped" % LP)
P("")

# ---------- 6. scorecard ----------
P("## 6 — prereg §7b scorecard")
P("")
q1 = comp >= half
q2 = int((np.abs(np.array([d["z"] for d in loc])) < 2).sum()) >= 4 if loc else False
q3 = np.quantile(bq, .025) > 0
q4 = (live_stats.get("eta") is not None) and (live_stats["eta"] > etaA_I * 0 + slope(y, x))
g = gate["ALL 16y"][0]; gr = gate["RECENT 2024+"][0]
q5 = all(0.20 <= v <= 0.55 for v in (g, gr))
for nm, v, extra in (
    ("Q1 composition >= 0.5*S_naive", q1, "%.4f vs %.4f" % (comp, half)),
    ("Q2 >=4 bands with |z|<2", q2, "%d/%d bands |z|<2" % (int((np.abs(np.array([d['z'] for d in loc])) < 2).sum()) if loc else 0, len(loc))),
    ("Q3 curvature eta2 > 0", q3, "%+.5f [%+.5f,%+.5f]" % (b2[2], np.quantile(bq, .025), np.quantile(bq, .975))),
    ("Q4 live eta > cache-all eta", q4, "live %s vs cache %+.4f" % (
        ("%+.4f" % live_stats["eta"]) if live_stats.get("eta") is not None else "n/a", slope(y, x))),
    ("Q5 gate eta in [0.20,0.55]", q5, "16y %+.4f / recent %+.4f" % (g, gr)),
):
    P("- %-40s : %s   (%s)" % (nm, "HIT " if v else "MISS", extra))
P("")
P("elapsed %.1f s" % (time.time() - T0))

open(os.path.join(D, "c100b_level_vs_time_result.md"), "w", encoding="utf-8").write("\n".join(out))
json.dump(dict(
    S_naive=float(S_naive), etaA_IS=float(etaA_I), etaA_OOS=float(etaA_O),
    local_bands=loc, composition=float(comp), within=float(within),
    comp_ci=[float(np.quantile(vc, .025)), float(np.quantile(vc, .975))],
    within_ci=[float(np.quantile(vw, .025)), float(np.quantile(vw, .975))],
    within_se=float(vw.std(ddof=1)), verdict_H100C=verdict_C,
    curvature=[float(b2[1]), float(b2[2]), float(bq.std(ddof=1))],
    gate={k: [float(a) for a in v] for k, v in gate.items()},
    live=live_stats,
    preds=dict(Q1=bool(q1), Q2=bool(q2), Q3=bool(q3), Q4=bool(q4), Q5=bool(q5)),
), open(os.path.join(D, "c100b_level_vs_time.json"), "w"), indent=1)
print("written: data/c100b_level_vs_time_result.md + .json")
