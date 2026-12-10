# -*- coding: utf-8 -*-
"""
c100c: OUT-OF-SAMPLE test of the wall-width volatility elasticity on the LIVE shadow
ledger (floorless family, 2026-09-15+), using the ONE instrument both families carry:
M5 ATR14.  cache side = ATR14 recomputed from the existing XAU_m5_ohlc.npz (rolling
statistic over an existing cache, NOT a new scan).  live side = features.atr14 logged
by the engine at setup time.
Read-only. Pre-registered in data/c100_prereg.md §7b (Q4).
"""
import json, os, math, time, datetime as dt
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
LIVE_DIR = os.path.dirname(ROOT)
rng = np.random.default_rng(100300)
out = []
def P(s=""):
    out.append(str(s)); print(s)

P("# c100c — live (floorless) vs cache (floored) elasticity on the shared ATR14 instrument")
P("")

# ---------- build ATR14 on the existing M5 OHLC cache ----------
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
bts, bh, bl, bc = z["ts"].astype(np.int64), z["high"], z["low"], z["close"]
prev_c = np.empty_like(bc); prev_c[0] = bc[0]; prev_c[1:] = bc[:-1]
tr = np.maximum(bh - bl, np.maximum(np.abs(bh - prev_c), np.abs(bl - prev_c)))
k = 14
cs = np.cumsum(np.insert(tr, 0, 0.0))
atr = np.full(len(tr), np.nan)
atr[k - 1:] = (cs[k:] - cs[:-k]) / k          # SMA(TR,14) ending at bar i (inclusive)
P("ATR14 built on %d M5 bars, %s .. %s  (SMA of true range; the engine may use Wilder" %
  (len(tr), dt.datetime.utcfromtimestamp(int(bts[0])).strftime("%Y-%m-%d"),
   dt.datetime.utcfromtimestamp(int(bts[-1])).strftime("%Y-%m-%d")))
P("smoothing - a level difference, which a log-log slope is largely insensitive to; logged as a caveat.)")
P("")

def atr_at(ts_arr):
    """ATR14 of the last bar that CLOSED strictly before ts (no lookahead)."""
    i = np.searchsorted(bts, ts_arr, side="left") - 1
    ok = i >= (k - 1)
    v = np.where(ok, atr[np.clip(i, 0, None)], np.nan)
    age = ts_arr - np.where(ok, bts[np.clip(i, 0, None)], 0)
    fresh = ok & (age >= 0) & (age <= 3600)     # within an hour of the entry
    return v, fresh

# ---------- cache family ----------
cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TR = cache["trades"]; FLOOR = float(cache["frozen"]["MIN_SL_W"])
cts = np.array([t["entry_time"] for t in TR], dtype=np.int64)
crisk = np.array([float(t["risk"]) for t in TR])
cyr = np.array([int(t["year"]) for t in TR])
catr, cfresh = atr_at(cts)
cm = cfresh & np.isfinite(catr) & (catr > 0) & (crisk > 0)
cts, crisk, cyr, catr = cts[cm], crisk[cm], cyr[cm], catr[cm]
# price for the cache side: close of the last bar before entry
ci = np.searchsorted(bts, cts, side="left") - 1
cprice = bc[np.clip(ci, 0, None)]
P("cache trades with a fresh ATR14 at entry: %d / %d" % (len(crisk), len(TR)))

# ---------- live family ----------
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
        a = float(f_.get("atr14"))
        e = float(v["entry"]); s = float(v["sl"]); t_ = int(v["entry_time"])
    except Exception:
        continue
    if not (a > 0 and abs(e - s) > 0 and t_ > 0): continue
    rec.append((t_, abs(e - s), a, e, str(v.get("lane")), v.get("status"), v.get("wall_kind")))
rec.sort()
lts = np.array([r[0] for r in rec], dtype=np.int64)
lrisk = np.array([r[1] for r in rec]); latr = np.array([r[2] for r in rec])
lprice = np.array([r[3] for r in rec]); llane = np.array([r[4] for r in rec])
lstat = np.array([str(r[5]) for r in rec]); lwk = np.array([str(r[6]) for r in rec])
P("live setups with entry/sl/atr14: %d  (%s .. %s)  lanes: %s" % (
    len(lrisk), dt.datetime.utcfromtimestamp(int(lts[0])).strftime("%Y-%m-%d"),
    dt.datetime.utcfromtimestamp(int(lts[-1])).strftime("%Y-%m-%d"),
    {str(a): int((llane == a).sum()) for a in np.unique(llane)}))
P("live status mix: %s" % {str(a): int((lstat == a).sum()) for a in np.unique(lstat)})
P("")
# M5 lane = lane '3' is the 15m lane per cycle97; keep both but report separately
M5 = llane != "15m"
P("NOTE: elasticity is a property of the SETUP geometry, so all logged setups are usable")
P("      (no need to condition on closed/outcome) - this avoids the survivorship question entirely.")
P("")

def ols(Y, X):
    A = np.column_stack([np.ones(len(Y))] + [X[:, j] for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(A, Y, rcond=None)
    return b
def slope(Y, Xv):
    Xv = np.asarray(Xv)
    if len(Y) < 25 or np.std(Xv) < 1e-9: return np.nan
    return ols(Y, Xv.reshape(-1, 1))[1]
def dayboot(Y, Xv, days, B=1000, fn=None):
    ud = np.unique(days); idx = {d: np.where(days == d)[0] for d in ud}
    v = []
    for _ in range(B):
        pick = rng.choice(ud, size=len(ud), replace=True)
        ii = np.concatenate([idx[d] for d in pick])
        try: v.append(slope(Y[ii], Xv[ii]) if fn is None else fn(ii))
        except Exception: v.append(np.nan)
    v = np.array(v, float); v = v[np.isfinite(v)]
    return v if len(v) >= 2 else np.array([np.nan, np.nan])

# ---------- descriptives ----------
P("## 1 — the two families on the shared instrument")
P("")
P("| family | n | median risk USD | median ATR14 USD | median price | median relw bp | stick at 3.0 USD | sd log ATR |")
P("|---|---|---|---|---|---|---|---|")
def desc(nm, r_, a_, p_):
    P("| %s | %d | %.2f | %.2f | %.0f | %.2f | %.4f | %.4f |" % (
        nm, len(r_), np.median(r_), np.median(a_), np.median(p_),
        np.median(r_ / p_) * 1e4, (r_ <= FLOOR + 1e-9).mean(), np.std(np.log(a_), ddof=1)))
for nm, w in (("cache 2010-17", (cyr <= 2017)), ("cache 2018-26", (cyr >= 2018)),
              ("cache 2024+", (cyr >= 2024)), ("cache ALL", np.ones(len(crisk), bool))):
    desc(nm, crisk[w], catr[w], cprice[w])
desc("live ALL", lrisk, latr, lprice)
desc("live M5 lanes", lrisk[M5], latr[M5], lprice[M5])
P("")
P("live ATR14 support [%.2f, %.2f] USD ; cache ATR14 support [%.2f, %.2f] USD" %
  (latr.min(), latr.max(), catr.min(), catr.max()))
ov = (catr >= latr.min()) & (catr <= latr.max())
P("cache trades inside the live ATR band: %d (%.1f%%) ; of those in 2024+: %d" %
  (ov.sum(), 100.0 * ov.mean(), int((ov & (cyr >= 2024)).sum())))
P("")

# ---------- 2. elasticity, both families, same instrument ----------
P("## 2 — eta_ATR = d log risk / d log ATR14  (the PRIMARY out-of-sample comparison)")
P("")
cy = np.log(crisk); cx = np.log(catr); cday = cts // 86400
ly = np.log(lrisk); lx = np.log(latr); lday = lts // 86400
P("| sample | n | days | eta_ATR | day-block SE | 95% CI | stick |")
P("|---|---|---|---|---|---|---|")
res = {}
def row(nm, Y, Xv, days, stick):
    e = slope(Y, Xv); v = dayboot(Y, Xv, days)
    res[nm] = (float(e), float(v.std(ddof=1)), float(np.quantile(v, .025)), float(np.quantile(v, .975)), int(len(Y)))
    P("| %s | %d | %d | %+.4f | %.4f | [%+.4f, %+.4f] | %.3f |" %
      (nm, len(Y), len(np.unique(days)), e, v.std(ddof=1), np.quantile(v, .025), np.quantile(v, .975), stick))
for nm, w in (("cache 2010-17", cyr <= 2017), ("cache 2018-26", cyr >= 2018),
              ("cache 2024+", cyr >= 2024), ("cache ALL 16y", np.ones(len(cy), bool)),
              ("cache in live ATR band", ov), ("cache 2024+ in live band", ov & (cyr >= 2024))):
    row(nm, cy[w], cx[w], cday[w], (crisk[w] <= FLOOR + 1e-9).mean())
row("LIVE all lanes", ly, lx, lday, (lrisk <= FLOOR + 1e-9).mean())
row("LIVE M5 lanes", ly[M5], lx[M5], lday[M5], (lrisk[M5] <= FLOOR + 1e-9).mean())
P("")
cA = res["cache ALL 16y"]; cB = res["cache in live ATR band"]; L = res["LIVE all lanes"]
for nm2, c_ in (("cache ALL 16y", cA), ("cache in live ATR band", cB),
                ("cache 2024+ in live band", res["cache 2024+ in live band"])):
    d = L[0] - c_[0]; se = math.sqrt(L[1] ** 2 + c_[1] ** 2)
    P("LIVE - %s : d = %+.4f  SE %.4f  z %+.2f  MDE(2.80SE) %.4f" % (nm2, d, se, d / se if se else float("nan"), 2.80 * se))
P("")
P("prereg Q4 (live eta > cache-ALL eta): live %+.4f vs cache %+.4f -> %s" %
  (L[0], cA[0], "HIT" if L[0] > cA[0] else "MISS"))
P("")

# ---------- 3. the gate number on both families ----------
P("## 3 — the GATE number on both families: d log relw / d log ATR14 (price controlled)")
P("")
P("| sample | n | b1 (ATR) | day-block SE | 95% CI | b2 (price) |")
P("|---|---|---|---|---|---|")
gate = {}
def grow(nm, r_, a_, p_, days):
    Y = np.log(r_ / p_); X = np.column_stack([np.log(a_), np.log(p_)])
    if np.std(np.log(p_)) < 1e-6:
        b = ols(Y, np.log(a_).reshape(-1, 1)); b2v = float("nan")
    else:
        b = ols(Y, X); b2v = b[2]
    f = (lambda ii: ols(Y[ii], X[ii])[1]) if np.std(np.log(p_)) >= 1e-6 else (lambda ii: ols(Y[ii], np.log(a_[ii]).reshape(-1, 1))[1])
    v = dayboot(Y, np.log(a_), days, fn=f)
    gate[nm] = (float(b[1]), float(v.std(ddof=1)), float(np.quantile(v, .025)), float(np.quantile(v, .975)))
    P("| %s | %d | %+.4f | %.4f | [%+.4f, %+.4f] | %+.4f |" %
      (nm, len(Y), b[1], v.std(ddof=1), np.quantile(v, .025), np.quantile(v, .975), b2v))
for nm, w in (("cache 2010-17", cyr <= 2017), ("cache 2018-26", cyr >= 2018),
              ("cache 2024+", cyr >= 2024), ("cache ALL 16y", np.ones(len(cy), bool)),
              ("cache in live ATR band", ov)):
    grow(nm, crisk[w], catr[w], cprice[w], cday[w])
grow("LIVE all lanes", lrisk, latr, lprice, lday)
grow("LIVE M5 lanes", lrisk[M5], latr[M5], lprice[M5], lday[M5])
P("")

# ---------- 4. floor counterfactual on the live family ----------
P("## 4 — mechanism, run forwards: impose the cache's 3.0 USD floor on the LIVE family")
P("")
P("| imposed floor | live stick | eta_ATR | gate b1 |")
P("|---|---|---|---|")
for c in (0.0, 3.0, 4.5, 6.0):
    r2 = np.maximum(lrisk, c)
    e = slope(np.log(r2), lx)
    Yg = np.log(r2 / lprice)
    b = ols(Yg, np.column_stack([lx, np.log(lprice)]))
    P("| %.1f | %.3f | %+.4f | %+.4f |" % (c, (r2 <= c + 1e-9).mean() if c > 0 else 0.0, e, b[1]))
P("")
P("(cycle97 measured that 26.6%% of live M5 stops sit BELOW the cache floor; imposing the")
P(" floor is therefore the exact operation that maps the live family onto the cache family.)")
P("")

# ---------- 5. placebo ----------
P("## 5 — placebo: shuffle ATR14 within day (live) / within month (cache)")
P("")
vv = []
for _ in range(400):
    xs = lx.copy()
    for d in np.unique(lday):
        s = np.where(lday == d)[0]
        if len(s) > 1: xs[s] = lx[rng.permutation(s)]
    vv.append(slope(ly, xs))
vv = np.array([a for a in vv if np.isfinite(a)])
P("live within-day shuffle: eta mean %+.4f sd %.4f 95%% [%+.4f, %+.4f]  (real %+.4f)" %
  (vv.mean(), vv.std(ddof=1), np.quantile(vv, .025), np.quantile(vv, .975), L[0]))
cmon = np.array([(lambda d: d.year * 12 + d.month)(dt.datetime.utcfromtimestamp(int(t))) for t in cts])
vv2 = []
for _ in range(200):
    xs = cx.copy()
    for m in np.unique(cmon):
        s = np.where(cmon == m)[0]
        if len(s) > 1: xs[s] = cx[rng.permutation(s)]
    vv2.append(slope(cy, xs))
vv2 = np.array([a for a in vv2 if np.isfinite(a)])
P("cache within-month shuffle: eta mean %+.4f sd %.4f 95%% [%+.4f, %+.4f]  (real %+.4f)" %
  (vv2.mean(), vv2.std(ddof=1), np.quantile(vv2, .025), np.quantile(vv2, .975), cA[0]))
P("")
P("elapsed %.1f s" % (time.time() - T0))

open(os.path.join(D, "c100c_live_oos_atr_result.md"), "w", encoding="utf-8").write("\n".join(out))
json.dump(dict(eta_atr=res, gate=gate,
               live_n=int(len(lrisk)), live_band=[float(latr.min()), float(latr.max())],
               live_stick=float((lrisk <= FLOOR + 1e-9).mean()),
               cache_n=int(len(crisk)),
               placebo_live=[float(vv.mean()), float(vv.std(ddof=1))],
               placebo_cache=[float(vv2.mean()), float(vv2.std(ddof=1))]),
          open(os.path.join(D, "c100c_live_oos_atr.json"), "w"), indent=1)
print("written: data/c100c_live_oos_atr_result.md + .json")
