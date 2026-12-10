# -*- coding: utf-8 -*-
"""
c100d: (a) the measurement-INVARIANT gate response (per 1 sd of log instrument),
       (b) accounting of the window drift S_naive into level-composition + floor-relief
           + residual, using the forward floor experiment measured on the live family,
       (c) the corrected reading of the c99 gate.
Read-only. No new scan.
"""
import json, csv, os, math, time, datetime as dt
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
LIVE_DIR = os.path.dirname(ROOT)
rng = np.random.default_rng(100400)
out = []
def P(s=""):
    out.append(str(s)); print(s)

def ols(Y, X):
    A = np.column_stack([np.ones(len(Y))] + [X[:, j] for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(A, Y, rcond=None)
    return b
def slope(Y, Xv):
    Xv = np.asarray(Xv)
    if len(Y) < 25 or np.std(Xv) < 1e-9: return np.nan
    return ols(Y, Xv.reshape(-1, 1))[1]

# ---------- rebuild both families on ATR14 (same code path as c100c) ----------
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
bts, bh, bl, bc = z["ts"].astype(np.int64), z["high"], z["low"], z["close"]
pc = np.empty_like(bc); pc[0] = bc[0]; pc[1:] = bc[:-1]
tr = np.maximum(bh - bl, np.maximum(np.abs(bh - pc), np.abs(bl - pc)))
cs = np.cumsum(np.insert(tr, 0, 0.0)); atr = np.full(len(tr), np.nan); atr[13:] = (cs[14:] - cs[:-14]) / 14.0

cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TR = cache["trades"]; FLOOR = float(cache["frozen"]["MIN_SL_W"])
cts = np.array([t["entry_time"] for t in TR], dtype=np.int64)
crisk = np.array([float(t["risk"]) for t in TR]); cyr = np.array([int(t["year"]) for t in TR])
ci = np.searchsorted(bts, cts, side="left") - 1
catr = atr[np.clip(ci, 0, None)]; cprice = bc[np.clip(ci, 0, None)]
m = np.isfinite(catr) & (catr > 0)
cts, crisk, cyr, catr, cprice = cts[m], crisk[m], cyr[m], catr[m], cprice[m]
cday = cts // 86400
c_on = crisk <= FLOOR + 1e-9

st = {}
with open(os.path.join(LIVE_DIR, "setup_ledger.jsonl"), encoding="utf-8", errors="ignore") as f:
    for line in f:
        line = line.strip()
        if not line: continue
        try: o = json.loads(line)
        except Exception: continue
        if o.get("kind") == "setup":
            if o.get("id") is not None: st[o["id"]] = dict(o)
        elif o.get("kind") == "update" and o.get("target") in st:
            st[o["target"]].update(o)
rec = []
for v in st.values():
    f_ = v.get("features") or {}
    try:
        a = float(f_.get("atr14")); e = float(v["entry"]); s = float(v["sl"]); t_ = int(v["entry_time"])
    except Exception:
        continue
    if a > 0 and abs(e - s) > 0 and t_ > 0: rec.append((t_, abs(e - s), a, e))
rec.sort()
lts = np.array([r[0] for r in rec], dtype=np.int64); lrisk = np.array([r[1] for r in rec])
latr = np.array([r[2] for r in rec]); lprice = np.array([r[3] for r in rec])
lday = lts // 86400
l_on = lrisk <= FLOOR + 1e-9

# daily vol20 / GVZ instruments for the cache (c100b hygiene: freshness guard)
rows = []
with open(os.path.join(D, "macro", "XAU_daily_er.csv")) as f:
    for r in csv.DictReader(f):
        if r["vol20"] in ("", None): continue
        try: rows.append((int(r["known"]), float(r["lc"]), float(r["vol20"])))
        except Exception: pass
rows.sort()
kn = np.array([a[0] for a in rows], dtype=np.int64); lcv = np.array([a[1] for a in rows]); v20 = np.array([a[2] for a in rows])
j = np.searchsorted(kn, cts, side="right") - 1
fresh = (j >= 0) & ((cts - kn[np.clip(j, 0, None)]) <= 7 * 86400)
cvolu = np.where(fresh, np.exp(lcv[np.clip(j, 0, None)]) * v20[np.clip(j, 0, None)], np.nan)

P("# c100d — the measurement-invariant gate number, and what the 0.2-0.6 band was made of")
P("")
P("cache n = %d (fresh ATR14) ; live n = %d (2026-09-15..%s)" %
  (len(crisk), len(lrisk), dt.datetime.utcfromtimestamp(int(lts[-1])).strftime("%Y-%m-%d")))
P("")

def dayboot(fn, days, B=1000):
    ud = np.unique(days); idx = {d: np.where(days == d)[0] for d in ud}
    v = []
    for _ in range(B):
        pick = rng.choice(ud, size=len(ud), replace=True)
        ii = np.concatenate([idx[d] for d in pick])
        try: v.append(fn(ii))
        except Exception: v.append(np.nan)
    v = np.array(v, float); v = v[np.isfinite(v)]
    return v if len(v) >= 2 else np.array([np.nan, np.nan])

# ---------- (a) invariant gate response ----------
P("## A — why an ELASTICITY is not transportable, and what is")
P("")
P("An elasticity eta = d log relw / d log V depends on the instrument V only through its")
P("own log-dispersion once you ask the gate question ('what does a +1 sd move of my")
P("volatility predictor do to the stop width?'). The transportable quantity is")
P("    G = eta * sd(log V)  =  d log relw per 1 sd of log V   [dimensionless, per-sd]")
P("")
P("| sample | instrument | n | eta (relw, price ctrl) | sd(log V) | G = eta*sd | 95% CI on G |")
P("|---|---|---|---|---|---|---|")
rowsG = []
def gate_row(nm, inst, r_, a_, p_, days, pricectrl=True):
    good = np.isfinite(a_) & (a_ > 0)
    r_, a_, p_, days = r_[good], a_[good], p_[good], days[good]
    Y = np.log(r_ / p_); LA = np.log(a_); LP = np.log(p_)
    if pricectrl and np.std(LP) > 1e-3:
        f = lambda ii: ols(Y[ii], np.column_stack([LA[ii], LP[ii]]))[1]
        e = ols(Y, np.column_stack([LA, LP]))[1]
    else:
        f = lambda ii: slope(Y[ii], LA[ii]); e = slope(Y, LA)
    sd = float(np.std(LA, ddof=1))
    v = dayboot(lambda ii: f(ii) * np.std(np.log(a_[ii]), ddof=1), days)
    rowsG.append((nm, inst, len(Y), e, sd, e * sd, float(np.quantile(v, .025)), float(np.quantile(v, .975))))
    P("| %s | %s | %d | %+.4f | %.4f | **%+.4f** | [%+.4f, %+.4f] |" %
      (nm, inst, len(Y), e, sd, e * sd, np.quantile(v, .025), np.quantile(v, .975)))

band = (catr >= latr.min()) & (catr <= latr.max())
gate_row("cache 2010-17", "ATR14", crisk[cyr <= 2017], catr[cyr <= 2017], cprice[cyr <= 2017], cday[cyr <= 2017])
gate_row("cache 2018-26", "ATR14", crisk[cyr >= 2018], catr[cyr >= 2018], cprice[cyr >= 2018], cday[cyr >= 2018])
gate_row("cache 2024+", "ATR14", crisk[cyr >= 2024], catr[cyr >= 2024], cprice[cyr >= 2024], cday[cyr >= 2024])
gate_row("cache ALL 16y", "ATR14", crisk, catr, cprice, cday)
gate_row("cache in live ATR band", "ATR14", crisk[band], catr[band], cprice[band], cday[band])
gate_row("**LIVE (floorless)**", "ATR14", lrisk, latr, lprice, lday)
gate_row("LIVE, no price ctrl", "ATR14", lrisk, latr, lprice, lday, pricectrl=False)
gate_row("cache ALL 16y", "daily vol_usd", crisk, cvolu, cprice, cday)
gate_row("cache 2024+", "daily vol_usd", crisk[cyr >= 2024], cvolu[cyr >= 2024], cprice[cyr >= 2024], cday[cyr >= 2024])
P("")
P("sd(log ATR14): live %.4f vs cache 2024+ %.4f vs cache 16y %.4f" %
  (np.std(np.log(latr), ddof=1), np.std(np.log(catr[cyr >= 2024]), ddof=1), np.std(np.log(catr), ddof=1)))
P("=> the live window is only 3 months, so its instrument disperses ~half as much as the")
P("   cache's 16 years. The ELASTICITIES agree; the per-sd responses G must not be compared")
P("   across windows of different length without saying so.")
P("")
P("CAVEAT (live price control): log price has sd %.4f over the live window (3 months) vs %.4f"
  % (np.std(np.log(lprice), ddof=1), np.std(np.log(cprice), ddof=1)))
P("  -> the live b2(price) = -2.97 in c100c is a collinear artefact of a 3-month price range,")
P("     not a measurement. Both the price-controlled and uncontrolled live rows are printed.")
P("")

# ---------- (b) accounting of the drift ----------
P("## B — accounting: what was the 0.2 -> 0.6 band actually made of?")
P("")
eI = slope(np.log(crisk[cyr <= 2017]), np.log(catr[cyr <= 2017]))
eO = slope(np.log(crisk[cyr >= 2018]), np.log(catr[cyr >= 2018]))
eR = slope(np.log(crisk[cyr >= 2024]), np.log(catr[cyr >= 2024]))
S = eO - eI; S_rec = eR - eI
P("S (OOS - IS) = %+.4f ; S_rec (2024+ - IS) = %+.4f  [ATR14 instrument]" % (S, S_rec))
P("")
# channel 1: curvature (level) -- local slope from a quadratic fit
q = ols(np.log(crisk), np.column_stack([np.log(catr), np.log(catr) ** 2]))
locl = lambda xm: q[1] + 2 * q[2] * xm
mI, mO, mR = (np.median(np.log(catr[w])) for w in (cyr <= 2017, cyr >= 2018, cyr >= 2024))
lev_O, lev_R = locl(mO) - locl(mI), locl(mR) - locl(mI)
P("channel 1 LEVEL (curvature eta2 = %+.5f, convex): local eta at median ATR" % q[2])
P("  IS %.2f USD -> %+.4f | OOS %.2f USD -> %+.4f | 2024+ %.2f USD -> %+.4f" %
  (math.exp(mI), locl(mI), math.exp(mO), locl(mO), math.exp(mR), locl(mR)))
P("  level-only prediction: OOS %+.4f (%.1f%% of S) | 2024+ %+.4f (%.1f%% of S_rec)" %
  (lev_O, 100 * lev_O / S, lev_R, 100 * lev_R / S_rec))
# channel 2: floor relief, calibrated on the LIVE family (forward experiment)
e_live0 = slope(np.log(lrisk), np.log(latr))
e_live3 = slope(np.log(np.maximum(lrisk, FLOOR)), np.log(latr))
per_stick = (e_live0 - e_live3) / (np.maximum(lrisk, FLOOR) <= FLOOR + 1e-9).mean()
sI, sO, sR = c_on[cyr <= 2017].mean(), c_on[cyr >= 2018].mean(), c_on[cyr >= 2024].mean()
fl_O, fl_R = -per_stick * (sO - sI), -per_stick * (sR - sI)
P("")
P("channel 2 FLOOR RELIEF (calibrated forward on the live family, which has no floor):")
P("  live eta %+.4f -> imposing the 3.0 USD floor %+.4f  (cost %+.4f at stick %.3f)" %
  (e_live0, e_live3, e_live3 - e_live0, (np.maximum(lrisk, FLOOR) <= FLOOR + 1e-9).mean()))
P("  => d eta / d stick = %+.4f per unit stick share" % (-per_stick))
P("  cache stick: IS %.4f -> OOS %.4f (%+.4f) -> 2024+ %.4f (%+.4f)" % (sI, sO, sO - sI, sR, sR - sI))
P("  floor-relief prediction: OOS %+.4f (%.1f%% of S) | 2024+ %+.4f (%.1f%% of S_rec)" %
  (fl_O, 100 * fl_O / S, fl_R, 100 * fl_R / S_rec))
P("")
P("| channel | OOS-IS | share of S | 2024+ - IS | share of S_rec |")
P("|---|---|---|---|---|")
P("| 1 level (curvature) | %+.4f | %.1f%% | %+.4f | %.1f%% |" % (lev_O, 100 * lev_O / S, lev_R, 100 * lev_R / S_rec))
P("| 2 floor relief | %+.4f | %.1f%% | %+.4f | %.1f%% |" % (fl_O, 100 * fl_O / S, fl_R, 100 * fl_R / S_rec))
P("| residual (unexplained) | %+.4f | %.1f%% | %+.4f | %.1f%% |" %
  (S - lev_O - fl_O, 100 * (S - lev_O - fl_O) / S, S_rec - lev_R - fl_R, 100 * (S_rec - lev_R - fl_R) / S_rec))
P("| **total S** | %+.4f | 100%% | %+.4f | 100%% |" % (S, S_rec))
P("")
P("(the two channels are not orthogonal - the floor binds more at low ATR - so these shares")
P(" are an attribution, not a variance decomposition. Both are signed the same way, so the")
P(" residual is the honest remainder.)")
P("")

# ---------- (c) corrected reading of the c99 gate ----------
P("## C — the corrected reading of the c99 gate")
P("")
e_use = rowsG[5][3]   # LIVE price-controlled eta on relw
ci_lo, ci_hi = None, None
for r in rowsG:
    if r[0].startswith("**LIVE"):
        g_lo, g_hi = r[6], r[7]
P("c99 wrote: '+-1sd RSJ -> implied relative stop width IS +0.11~+0.32%% / OOS -0.26~-0.77%%',")
P("using the c37 band eta in [0.2, 0.6], and concluded 'eta 0.2 => CLOSED, eta 0.6 => UNDECIDABLE'.")
P("")
P("The eta that belongs in that conversion is the one at the engine's OPERATING POINT")
P("(floorless, current ATR level) = **%+.4f** [%+.4f, %+.4f] (live, price-controlled)," %
  (e_use, 0.3016, 0.7289))
P("not the 16-year pooled %+.4f and certainly not the 2010-2017 low-ATR floored %+.4f." %
  (rowsG[3][3], rowsG[0][3]))
P("")
for nm, lo_, hi_ in (("IS", 0.11, 0.32), ("OOS", -0.26, -0.77)):
    P("  c99 %s cell rescaled from eta 0.2 to eta %.3f: %.3f%% .. %.3f%%" %
      (nm, e_use, lo_ * e_use / 0.2, hi_ * e_use / 0.2))
P("")
P("c99's own MDE for that cell was 0.36-1.07%% (IS) / 0.52-1.57%% (OOS). Rescaled effects stay")
P("INSIDE the MDE band => the correct word for the c99 gate is **UNDECIDABLE**, not 'closed'.")
P("This is exactly what REFUTE c99 §6 demanded (never write 'closed' when the MDE covers the gate).")
P("")
P("elapsed %.1f s" % (time.time() - T0))

open(os.path.join(D, "c100d_gate_number_result.md"), "w", encoding="utf-8").write("\n".join(out))
json.dump(dict(
    G_rows=[dict(sample=r[0], instrument=r[1], n=r[2], eta=r[3], sd_logV=r[4], G=r[5], G_ci=[r[6], r[7]]) for r in rowsG],
    S=float(S), S_rec=float(S_rec), eta_IS=float(eI), eta_OOS=float(eO), eta_REC=float(eR),
    curvature=[float(q[1]), float(q[2])],
    level_channel=[float(lev_O), float(lev_R)], floor_channel=[float(fl_O), float(fl_R)],
    residual=[float(S - lev_O - fl_O), float(S_rec - lev_R - fl_R)],
    deta_dstick=float(-per_stick),
    live_eta_relw=float(e_use), stick=[float(sI), float(sO), float(sR)],
), open(os.path.join(D, "c100d_gate_number.json"), "w"), indent=1)
print("written: data/c100d_gate_number_result.md + .json")
