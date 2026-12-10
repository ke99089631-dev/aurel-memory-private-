# -*- coding: utf-8 -*-
"""
REFUTE cycle100 / attack A — "the ONE instrument both families carry: M5 ATR14".

c100c claims the live shadow ledger and the 16y path cache are compared on the SAME
instrument, and concludes (i) live agrees with the band-matched cache (z -0.96) and
(ii) disagrees with the 16y pool (z +2.03) => "the pool was wrong".

Read of the PRODUCTION engine (read-only) shows the live `features.atr14` is NOT ATR:
    setup_engine.py:120-121   trs = [h[k]-l[k] for k in range(max(1,i-14), i)]
                              atr = mean(trs)
= mean HIGH-LOW RANGE of the 14 bars STRICTLY BEFORE the break bar i.
The cache side in c100c is SMA(TRUE RANGE,14) ending at the bar whose open is
entry_time-300 == the BREAK BAR ITSELF (verified: entry_time-bts[i] == 300 for
19404/19404 trades, bts is a bar-OPEN grid).

So the two x's differ in (1) estimator (TR vs HL), (2) window alignment (includes vs
excludes the break bar - and the break bar's range is mechanically related to the stop
distance), and possibly (3) timeframe. This script measures how much each difference
moves eta, and whether the two headline z's survive the engine-matched definition.

Read-only. Writes only under AUREL_RESEARCH/.
"""
import json, os, math, time, csv, datetime as dt
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
LIVE_DIR = os.path.dirname(ROOT)
rng = np.random.default_rng(1000100)
out = []
def P(s=""):
    out.append(str(s)); print(s)

P("# REFUTE c100 / A — is the 'shared instrument' shared?")
P("")

# ---------------- M5 cache bars ----------------
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
bts, bh, bl, bc = z["ts"].astype(np.int64), z["high"], z["low"], z["close"]
prev_c = np.empty_like(bc); prev_c[0] = bc[0]; prev_c[1:] = bc[:-1]
tr = np.maximum(bh - bl, np.maximum(np.abs(bh - prev_c), np.abs(bl - prev_c)))
hlr = bh - bl
K = 14

def sma_end(v, k):
    """SMA of v over the k bars ENDING at bar i (inclusive)."""
    cs = np.cumsum(np.insert(v, 0, 0.0))
    o = np.full(len(v), np.nan)
    o[k - 1:] = (cs[k:] - cs[:-k]) / k
    return o

sma_tr = sma_end(tr, K)
sma_hl = sma_end(hlr, K)

cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]; FLOOR = float(cache["frozen"]["MIN_SL_W"])
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
crisk = np.array([float(t["risk"]) for t in TRD])
cyr = np.array([int(t["year"]) for t in TRD])
ib = np.searchsorted(bts, cts, side="left") - 1          # == the BREAK bar
P("alignment check: entry_time - bts[i] == 300 for %d / %d trades  (bts = bar OPEN grid)"
  % (int((cts - bts[ib] == 300).sum()), len(cts)))
P("=> c100c's atr[i] averages bars i-13..i, i.e. it INCLUDES the break bar.")
P("   the engine averages bars i-14..i-1, i.e. it EXCLUDES the break bar.")
P("")

VAR = {
    "A  SMA(TR,14) incl break bar  [= c100c]": sma_tr[ib],
    "B  mean(HL,14) incl break bar": sma_hl[ib],
    "C  mean(HL,14) EXCL break bar [= engine-exact]": sma_hl[ib - 1],
    "D  SMA(TR,14) EXCL break bar": sma_tr[ib - 1],
}
cprice = bc[ib]
ok = np.isfinite(crisk) & (crisk > 0) & (ib >= K + 1)
for k, v in VAR.items():
    ok &= np.isfinite(v) & (v > 0)
cts, crisk, cyr, cprice, ib = cts[ok], crisk[ok], cyr[ok], cprice[ok], ib[ok]
VAR = {k: v[ok] for k, v in VAR.items()}
cday = cts // 86400
N = len(crisk)
P("cache usable n = %d" % N)
P("")

# ---------------- live ledger ----------------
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
    rec.append((t_, abs(e - s), a, e, str(v.get("status"))))
rec.sort()
lts = np.array([r[0] for r in rec], dtype=np.int64)
lrisk = np.array([r[1] for r in rec]); latr = np.array([r[2] for r in rec])
lprice = np.array([r[3] for r in rec]); lstat = np.array([r[4] for r in rec])
lday = lts // 86400
P("live n = %d  (%s .. %s, %d days)" % (
    len(lrisk), dt.datetime.utcfromtimestamp(int(lts[0])).strftime("%Y-%m-%d"),
    dt.datetime.utcfromtimestamp(int(lts[-1])).strftime("%Y-%m-%d"), len(np.unique(lday))))
P("")

# ---------------- regression helpers ----------------
def ols(Y, X):
    A = np.column_stack([np.ones(len(Y))] + [X[:, j] for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(A, Y, rcond=None)
    return b
def slope(Y, Xv):
    Xv = np.asarray(Xv)
    if len(Y) < 25 or np.std(Xv) < 1e-9: return np.nan
    return ols(Y, Xv.reshape(-1, 1))[1]
def dayboot(fn, days, B=300):
    ud = np.unique(days); idx = {d: np.where(days == d)[0] for d in ud}
    v = []
    for _ in range(B):
        pick = rng.choice(ud, size=len(ud), replace=True)
        ii = np.concatenate([idx[d] for d in pick])
        try: v.append(fn(ii))
        except Exception: v.append(np.nan)
    v = np.array(v, float); v = v[np.isfinite(v)]
    return v if len(v) >= 2 else np.array([np.nan, np.nan])

LIVE_BAND = (float(latr.min()), float(latr.max()))
P("live atr14 support = [%.2f, %.2f] USD (published band)" % LIVE_BAND)
P("")

# ---------------- A1: eta under each instrument variant ----------------
P("## A1 — eta_x = d log risk / d log x, by instrument variant and window")
P("")
P("| instrument variant | 2010-17 | 2018-26 | 2024+ | 16y pool | in live band | n(band) |")
P("|---|---|---|---|---|---|---|")
ETA = {}
for nm, xv in VAR.items():
    lx = np.log(xv); ly = np.log(crisk)
    band = (xv >= LIVE_BAND[0]) & (xv <= LIVE_BAND[1])
    r = {}
    for w_nm, w in (("IS", cyr <= 2017), ("OOS", cyr >= 2018), ("REC", cyr >= 2024),
                    ("ALL", np.ones(N, bool)), ("BAND", band)):
        r[w_nm] = slope(ly[w], lx[w])
    ETA[nm] = r
    P("| %s | %+.4f | %+.4f | %+.4f | %+.4f | %+.4f | %d |" %
      (nm, r["IS"], r["OOS"], r["REC"], r["ALL"], r["BAND"], int(band.sum())))
P("")
P("spread across instrument variants (same rows, same window):")
for w_nm in ("IS", "OOS", "REC", "ALL", "BAND"):
    vals = [ETA[k][w_nm] for k in VAR]
    P("  %-5s min %+.4f  max %+.4f  range %.4f" % (w_nm, min(vals), max(vals), max(vals) - min(vals)))
P("")

# ---------------- A2: do the two headline z's survive? ----------------
P("## A2 — the two headline comparisons under each cache-side instrument")
P("")
live_eta = slope(np.log(lrisk), np.log(latr))
lv = dayboot(lambda ii: slope(np.log(lrisk[ii]), np.log(latr[ii])), lday, B=600)
live_se = float(lv.std(ddof=1))
P("live eta (replicated) = %+.4f  day-block SE %.4f   [c100c: +0.5894 / 0.1101]" % (live_eta, live_se))
P("")
P("| cache-side instrument | cache 16y | z(live-16y) | cache in live band | z(live-band) | VERDICT on c100 §1-4 |")
P("|---|---|---|---|---|---|")
A2 = {}
for nm, xv in VAR.items():
    lx = np.log(xv); ly = np.log(crisk)
    band = (xv >= LIVE_BAND[0]) & (xv <= LIVE_BAND[1])
    eA = ETA[nm]["ALL"]; eB = ETA[nm]["BAND"]
    sA = dayboot(lambda ii: slope(ly[ii], lx[ii]), cday, B=200).std(ddof=1)
    sB = dayboot(lambda ii, w=band: slope(ly[ii[w[ii]]], lx[ii[w[ii]]]), cday, B=200).std(ddof=1)
    zA = (live_eta - eA) / math.sqrt(live_se ** 2 + sA ** 2)
    zB = (live_eta - eB) / math.sqrt(live_se ** 2 + sB ** 2)
    verdict = ("as published" if (abs(zA) >= 2 and abs(zB) < 2)
               else ("REVERSED (pool agrees, band disagrees)" if (abs(zA) < 2 and abs(zB) >= 2)
                     else ("both agree => no asymmetry" if (abs(zA) < 2 and abs(zB) < 2)
                           else "both disagree")))
    A2[nm] = dict(eta_all=eA, eta_band=eB, z_all=float(zA), z_band=float(zB), verdict=verdict)
    P("| %s | %+.4f | %+.2f | %+.4f | %+.2f | %s |" % (nm, eA, zA, eB, zB, verdict))
P("")

# ---------------- A3: how much is the break bar worth? ----------------
P("## A3 — the break bar's own range inside x (mechanical coupling to the stop)")
P("")
brk_rng = hlr[ib]
for nm, w in (("IS", cyr <= 2017), ("REC", cyr >= 2024), ("ALL", np.ones(N, bool))):
    r_in = np.corrcoef(np.log(crisk[w]), np.log(brk_rng[w] + 1e-9))[0, 1]
    P("  %-4s corr(log risk, log break-bar range) = %+.4f ; share of x(A) made of the break bar = %.3f"
      % (nm, r_in, float(np.mean(brk_rng[w] / (K * VAR["A  SMA(TR,14) incl break bar  [= c100c]"][w])))))
P("")
P("  => including the break bar puts a term that is itself ~0.5-correlated with log risk")
P("     into the regressor. eta(incl) - eta(excl), same estimator:")
P("     TR  : 16y %+.4f -> %+.4f   (delta %+.4f)" % (
    ETA["A  SMA(TR,14) incl break bar  [= c100c]"]["ALL"], ETA["D  SMA(TR,14) EXCL break bar"]["ALL"],
    ETA["D  SMA(TR,14) EXCL break bar"]["ALL"] - ETA["A  SMA(TR,14) incl break bar  [= c100c]"]["ALL"]))
P("     HL  : 16y %+.4f -> %+.4f   (delta %+.4f)" % (
    ETA["B  mean(HL,14) incl break bar"]["ALL"], ETA["C  mean(HL,14) EXCL break bar [= engine-exact]"]["ALL"],
    ETA["C  mean(HL,14) EXCL break bar [= engine-exact]"]["ALL"] - ETA["B  mean(HL,14) incl break bar"]["ALL"]))
P("")

# ---------------- A4: is the live instrument even on M5? (GVZ bridge) ----------------
P("## A4 — timeframe identification via the one instrument that spans BOTH windows (GVZ)")
P("")
gz_d, gz_v = [], []
with open(os.path.join(D, "macro", "GVZCLS.csv")) as f:
    for r in csv.DictReader(f):
        try: val = float(r["GVZCLS"])
        except Exception: continue
        y_, m_, d_ = [int(a) for a in r["observation_date"].split("-")]
        gz_d.append((dt.date(y_, m_, d_) - dt.date(1970, 1, 1)).days); gz_v.append(val)
gz_d = np.array(gz_d, dtype=np.int64); gz_v = np.array(gz_v)
o = np.argsort(gz_d); gz_d, gz_v = gz_d[o], gz_v[o]
P("GVZ coverage: %s .. %s (n=%d)" % (
    (dt.date(1970, 1, 1) + dt.timedelta(days=int(gz_d[0]))).isoformat(),
    (dt.date(1970, 1, 1) + dt.timedelta(days=int(gz_d[-1]))).isoformat(), len(gz_d)))

def gvz_at(ts_arr):
    gi = np.searchsorted(gz_d, ts_arr // 86400, side="left") - 1
    v = np.where(gi >= 0, gz_v[np.clip(gi, 0, None)], np.nan)
    age = (ts_arr // 86400) - np.where(gi >= 0, gz_d[np.clip(gi, 0, None)], 0)
    return np.where((gi >= 0) & (age >= 0) & (age <= 7), v, np.nan)

cgvz = gvz_at(cts); lgvz = gvz_at(lts)
P("cache rows with fresh GVZ: %d/%d ; live rows with fresh GVZ: %d/%d (GVZ ends before the live tail)"
  % (int(np.isfinite(cgvz).sum()), N, int(np.isfinite(lgvz).sum()), len(lts)))
# calibrate log(x/price) ~ log GVZ on the cache (engine-matched estimator C), then predict live
mC = np.isfinite(cgvz) & (cgvz > 0)
xC = VAR["C  mean(HL,14) EXCL break bar [= engine-exact]"]
yv = np.log(xC[mC] / cprice[mC]); xg = np.log(cgvz[mC])
bb = ols(yv, xg.reshape(-1, 1))
P("")
P("cache calibration  log(mean HL14 / price) = %+.4f %+.4f * log GVZ   (n=%d, R2 %.3f)" %
  (bb[0], bb[1], mC.sum(), 1 - np.var(yv - (bb[0] + bb[1] * xg)) / np.var(yv)))
ml = np.isfinite(lgvz) & (lgvz > 0)
pred = bb[0] + bb[1] * np.log(lgvz[ml])
obs = np.log((latr / lprice)[ml])
ratio = float(np.exp(np.median(obs - pred)))
P("live rows used for the bridge: %d (median GVZ %.2f)" % (int(ml.sum()), float(np.median(lgvz[ml]))))
P("predicted median live log(x/price) = %+.4f -> %.2f bp ; OBSERVED %+.4f -> %.2f bp" %
  (float(np.median(pred)), float(np.exp(np.median(pred))) * 1e4,
   float(np.median(obs)), float(np.exp(np.median(obs))) * 1e4))
P("observed / predicted = **%.3f x**" % ratio)
P("  sqrt-time reading: 1.00 = engine bars are M5 ; 1.73 = 15m ; 2.45 = 30m ; 0.58 = 1m")
P("  implied bar minutes (if range ~ sqrt(t)) = %.1f min" % (5.0 * ratio ** 2))
# sanity: do the same bridge in-sample on the cache tail to bound the bridge's own error
tail = mC & (cts >= int(dt.datetime(2025, 1, 1).timestamp()))
if tail.sum() > 100:
    pr2 = bb[0] + bb[1] * np.log(cgvz[tail])
    ob2 = np.log((xC / cprice)[tail])
    P("  bridge self-check on cache 2025-2026H1 (same estimator, known M5): obs/pred = %.3f x"
      % float(np.exp(np.median(ob2 - pr2))))
P("")

P("elapsed %.1f s" % (time.time() - T0))
open(os.path.join(D, "refute_c100a_instrument_identity_result.md"), "w", encoding="utf-8").write("\n".join(out))
json.dump(dict(eta_by_variant={k: {kk: float(vv) for kk, vv in v.items()} for k, v in ETA.items()},
               headline=A2, live_eta=float(live_eta), live_se=float(live_se),
               gvz_bridge_ratio=float(ratio), implied_bar_minutes=float(5.0 * ratio ** 2)),
          open(os.path.join(D, "refute_c100a_instrument_identity.json"), "w"), indent=1)
print("written: data/refute_c100a_instrument_identity_result.md + .json")
