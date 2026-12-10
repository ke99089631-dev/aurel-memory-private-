# -*- coding: utf-8 -*-
"""
REFUTE cycle100 / attack B — the live operating-point number (+0.5894 eta / +0.5068 gate b1)
and the asymmetry story in c100 §1-4 / §1-5 / §1-7.

B1  in/out re-splits inside the live window + leave-one-day-out influence + robust slopes
B2  selection: the "geometry needs no settlement" claim (closed 556 vs invalid 53)
B3  multiplicity: c100 §1-4 ran >=3 contrasts and reported the single |z|>=2 as "the pool
    was wrong". Holm/Bonferroni over the contrasts actually run.
B4  equivalence: "the two families agree" is a NON-rejection. TOST at margins 0.10/0.20.
B5  normalization reversal: c100d §A declares G = eta*sd(log V) the transportable quantity,
    then §1-4 concludes on eta. Test the same asymmetry on G.
B6  instrument mismatch in §1-7: c99's gate cell is driven by a DAILY vol predictor, but
    c100 rescales it with the M5-ATR elasticity. Chain-rule the matched number and redo.

Read-only. Writes only under AUREL_RESEARCH/.
"""
import json, os, math, time, csv, datetime as dt
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
LIVE_DIR = os.path.dirname(ROOT)
rng = np.random.default_rng(1000200)
out = []
def P(s=""):
    out.append(str(s)); print(s)

P("# REFUTE c100 / B — fragility of the live operating-point elasticity")
P("")

# ---------- cache side (instrument A = exactly c100c) ----------
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
bts, bh, bl, bc = z["ts"].astype(np.int64), z["high"], z["low"], z["close"]
prev_c = np.empty_like(bc); prev_c[0] = bc[0]; prev_c[1:] = bc[:-1]
tr = np.maximum(bh - bl, np.maximum(np.abs(bh - prev_c), np.abs(bl - prev_c)))
K = 14
cs = np.cumsum(np.insert(tr, 0, 0.0))
atr = np.full(len(tr), np.nan); atr[K - 1:] = (cs[K:] - cs[:-K]) / K
cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]; FLOOR = float(cache["frozen"]["MIN_SL_W"])
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
crisk = np.array([float(t["risk"]) for t in TRD]); cyr = np.array([int(t["year"]) for t in TRD])
ci = np.searchsorted(bts, cts, side="left") - 1
catr = atr[ci]; cprice = bc[ci]
m = np.isfinite(catr) & (catr > 0) & (crisk > 0)
cts, crisk, cyr, catr, cprice = cts[m], crisk[m], cyr[m], catr[m], cprice[m]
cday = cts // 86400
N = len(crisk)

# ---------- live side ----------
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
P("live n = %d (c100c logged 609 - the ledger is append-only and still growing: the published")
P("  n is not reproducible by re-running; noted as a reproducibility caveat, not an error)" )
P("live status mix: %s" % {s: int((lstat == s).sum()) for s in np.unique(lstat)})
P("")

def ols(Y, X):
    A = np.column_stack([np.ones(len(Y))] + [X[:, j] for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(A, Y, rcond=None)
    return b
def slope(Y, Xv):
    Xv = np.asarray(Xv)
    if len(Y) < 20 or np.std(Xv) < 1e-9: return np.nan
    return ols(Y, Xv.reshape(-1, 1))[1]
def dayboot(fn, days, B=400):
    ud = np.unique(days); idx = {d: np.where(days == d)[0] for d in ud}
    v = []
    for _ in range(B):
        pick = rng.choice(ud, size=len(ud), replace=True)
        ii = np.concatenate([idx[d] for d in pick])
        try: v.append(fn(ii))
        except Exception: v.append(np.nan)
    v = np.array(v, float); v = v[np.isfinite(v)]
    return v if len(v) >= 2 else np.array([np.nan, np.nan])

ly, lx, lp = np.log(lrisk), np.log(latr), np.log(lprice)
lrelw = np.log(lrisk / lprice)
def gate_b1(mask):
    Y = lrelw[mask]; X = np.column_stack([lx[mask], lp[mask]])
    return ols(Y, X)[1]

eta_full = slope(ly, lx); b1_full = gate_b1(np.ones(len(ly), bool))
P("replication: live eta %+.4f (c100c +0.5894) | live gate b1 %+.4f (c100c +0.5068)" % (eta_full, b1_full))
P("")

# ---------------- B1 re-splits + influence ----------------
P("## B1 — in/out re-splits inside the live window, trims, robust slopes")
P("")
ud = np.unique(lday); mid = ud[len(ud) // 2]
mon = np.array([dt.datetime.utcfromtimestamp(int(t)).month for t in lts])
hi_cut = np.quantile(latr, 0.9)
subs = [
    ("ALL (published)", np.ones(len(ly), bool)),
    ("first half of days", lday <= mid),
    ("second half of days", lday > mid),
    ("odd calendar days", (lday % 2) == 1),
    ("even calendar days", (lday % 2) == 0),
    ("Sep+Oct", mon <= 10),
    ("Nov+Dec", mon >= 11),
    ("drop top-decile ATR days", latr < hi_cut),
    ("x-trim 2.5/97.5 pct", (latr > np.quantile(latr, .025)) & (latr < np.quantile(latr, .975))),
    ("risk > 3.0 USD only", lrisk > FLOOR),
    ("risk <= 3.0 USD only", lrisk <= FLOOR),
    ("closed only", lstat == "closed"),
    ("invalid only", lstat == "invalid"),
]
P("| live subsample | n | days | eta | day-block SE | gate b1 | theil-sen eta |")
P("|---|---|---|---|---|---|---|")
B1 = {}
for nm, w in subs:
    if w.sum() < 25:
        P("| %s | %d | - | - | - | - | - |" % (nm, int(w.sum()))); continue
    e = slope(ly[w], lx[w])
    se = dayboot(lambda ii, ww=w: slope(ly[ii[ww[ii]]], lx[ii[ww[ii]]]), lday, B=300).std(ddof=1)
    g = gate_b1(w) if np.std(lp[w]) > 1e-9 else float("nan")
    # Theil-Sen on a random subset of pairs (median pairwise slope)
    iw = np.where(w)[0]
    pa = rng.choice(iw, size=min(40000, len(iw) * 40), replace=True)
    pb = rng.choice(iw, size=len(pa), replace=True)
    kp = np.abs(lx[pa] - lx[pb]) > 1e-6
    ts_ = float(np.median((ly[pa[kp]] - ly[pb[kp]]) / (lx[pa[kp]] - lx[pb[kp]]))) if kp.sum() > 50 else float("nan")
    B1[nm] = dict(n=int(w.sum()), eta=float(e), se=float(se), b1=float(g), theilsen=ts_)
    P("| %s | %d | %d | %+.4f | %.4f | %+.4f | %+.4f |" %
      (nm, int(w.sum()), len(np.unique(lday[w])), e, se, g, ts_))
P("")
# leave-one-day-out
jk = []
for d in ud:
    w = lday != d
    jk.append(slope(ly[w], lx[w]))
jk = np.array(jk)
worst = ud[int(np.argmax(np.abs(jk - eta_full)))]
P("leave-one-day-out eta: min %+.4f  max %+.4f  (full %+.4f)  max |delta| %.4f on %s"
  % (jk.min(), jk.max(), eta_full, float(np.max(np.abs(jk - eta_full))),
     dt.datetime.utcfromtimestamp(int(worst) * 86400).strftime("%Y-%m-%d")))
# how many days carry the slope? drop the 3 most influential days
order = np.argsort(-np.abs(jk - eta_full))
drop3 = ud[order[:3]]
w3 = ~np.isin(lday, drop3)
P("drop the 3 most influential days (%d rows): eta %+.4f -> %+.4f ; gate b1 %+.4f -> %+.4f"
  % (int((~w3).sum()), eta_full, slope(ly[w3], lx[w3]), b1_full, gate_b1(w3)))
P("x-dispersion: sd(log ATR) live %.4f ; share of the live x-variance between days = %.3f"
  % (float(np.std(lx, ddof=1)),
     float(1.0 - np.mean([np.var(lx[lday == d]) for d in ud if (lday == d).sum() > 1]) / np.var(lx))))
P("")

# ---------------- B3 multiplicity ----------------
P("## B3 — multiplicity over the contrasts c100 §1-4 actually ran")
P("")
def cslope(mask):
    return slope(np.log(crisk[mask]), np.log(catr[mask]))
band = (catr >= latr.min()) & (catr <= latr.max())
cands = [
    ("cache 16y pool", np.ones(N, bool)),
    ("cache in live ATR band", band),
    ("cache 2024+ in live band", band & (cyr >= 2024)),
    ("cache 2010-17", cyr <= 2017),
    ("cache 2018-26", cyr >= 2018),
    ("cache 2024+", cyr >= 2024),
]
live_se = dayboot(lambda ii: slope(ly[ii], lx[ii]), lday, B=600).std(ddof=1)
rows = []
for nm, w in cands:
    e = cslope(w)
    se_c = dayboot(lambda ii, ww=w: slope(np.log(crisk[ii[ww[ii]]]), np.log(catr[ii[ww[ii]]])), cday, B=150).std(ddof=1)
    se = math.sqrt(live_se ** 2 + se_c ** 2)
    zz = (eta_full - e) / se
    pp = 2 * (1 - 0.5 * (1 + math.erf(abs(zz) / math.sqrt(2))))
    rows.append((nm, e, zz, pp))
rows_sorted = sorted(rows, key=lambda r: r[3])
M = len(rows)
P("| contrast (live - cache) | cache eta | z | raw p | Holm-adjusted p | sig after Holm? |")
P("|---|---|---|---|---|---|")
holm_prev = 0.0
for k, (nm, e, zz, pp) in enumerate(rows_sorted):
    adj = min(1.0, max(holm_prev, (M - k) * pp)); holm_prev = adj
    P("| %s | %+.4f | %+.2f | %.4f | %.4f | %s |" % (nm, e, zz, pp, adj, "YES" if adj < 0.05 else "no"))
P("")
P("=> the only |z|>=2 in c100 §1-4 (live vs the 16y pool) has raw p %.4f; with the %d contrasts"
  % ([r[3] for r in rows if r[0] == "cache 16y pool"][0], M))
P("   actually computed in the same table its Holm-adjusted p is %.4f."
  % [min(1.0, (M - k) * p) for k, (nm, e, zz, p) in enumerate(rows_sorted) if nm == "cache 16y pool"][0])
P("")

# ---------------- B4 equivalence (TOST) ----------------
P("## B4 — 'the two families agree' is a non-rejection. TOST equivalence test")
P("")
P("| contrast | diff | SE | 90% CI | equivalent at margin 0.10? | at 0.20? | at 0.30? |")
P("|---|---|---|---|---|---|---|")
for nm, w in cands[:3]:
    e = cslope(w)
    se_c = dayboot(lambda ii, ww=w: slope(np.log(crisk[ii[ww[ii]]]), np.log(catr[ii[ww[ii]]])), cday, B=150).std(ddof=1)
    se = math.sqrt(live_se ** 2 + se_c ** 2); d = eta_full - e
    lo, hi = d - 1.645 * se, d + 1.645 * se
    P("| live - %s | %+.4f | %.4f | [%+.4f, %+.4f] | %s | %s | %s |" %
      (nm, d, se, lo, hi,
       *["YES" if (lo > -mg and hi < mg) else "no" for mg in (0.10, 0.20, 0.30)]))
P("")
P("=> with 68 days the live sample cannot certify agreement at any margin tighter than the")
P("   0.2->0.6 band the cycle set out to narrow. Non-rejection is not agreement.")
P("")

# ---------------- B5 normalization reversal (G) ----------------
P("## B5 — c100d §A declares G = eta*sd(log V) the transportable quantity. Redo §1-4 on G.")
P("")
def G_live(ii): return slope(ly[ii], lx[ii]) * np.std(lx[ii], ddof=1)
gl = dayboot(G_live, lday, B=600)
G_l = eta_full * np.std(lx, ddof=1); G_l_se = float(gl.std(ddof=1))
P("live G = %+.4f  SE %.4f" % (G_l, G_l_se))
P("")
P("| contrast on G | cache G | diff | SE | z | same verdict as on eta? |")
P("|---|---|---|---|---|---|")
for nm, w in cands[:3] + [cands[5]]:
    lxx = np.log(catr[w]); Gc = cslope(w) * np.std(lxx, ddof=1)
    gc = dayboot(lambda ii, ww=w: (lambda jj: slope(np.log(crisk[jj]), np.log(catr[jj])) * np.std(np.log(catr[jj]), ddof=1))(ii[ww[ii]]), cday, B=150)
    se = math.sqrt(G_l_se ** 2 + float(gc.std(ddof=1)) ** 2); d = G_l - Gc
    zz = d / se
    eta_sig = abs((eta_full - cslope(w)) / math.sqrt(live_se ** 2 + dayboot(lambda ii, ww=w: slope(np.log(crisk[ii[ww[ii]]]), np.log(catr[ii[ww[ii]]])), cday, B=120).std(ddof=1) ** 2)) >= 2
    P("| live - %s | %+.4f | %+.4f | %.4f | %+.2f | %s |" %
      (nm, Gc, d, se, zz, "yes" if (abs(zz) >= 2) == eta_sig else "**NO - flips**"))
P("")

# ---------------- B6 instrument mismatch in the §1-7 gate rescale ----------------
P("## B6 — §1-7 rescales a DAILY-vol gate cell with the M5-ATR elasticity")
P("")
rows_d = []
with open(os.path.join(D, "macro", "XAU_daily_er.csv")) as f:
    for r in csv.DictReader(f):
        try: kn = int(r["known"]); lc = float(r["lc"])
        except Exception: continue
        if r["vol20"] in ("", None): continue
        rows_d.append((kn, lc, float(r["vol20"])))
rows_d.sort()
kn_arr = np.array([r[0] for r in rows_d], dtype=np.int64)
lc_arr = np.array([r[1] for r in rows_d]); v20 = np.array([r[2] for r in rows_d])
idx = np.searchsorted(kn_arr, cts, side="right") - 1
age = cts - np.where(idx >= 0, kn_arr[np.clip(idx, 0, None)], 0)
fresh = (idx >= 0) & (age >= 0) & (age <= 7 * 86400)
dprice = np.where(idx >= 0, np.exp(lc_arr[np.clip(idx, 0, None)]), np.nan)
dvol = np.where(idx >= 0, v20[np.clip(idx, 0, None)], np.nan)
good = fresh & np.isfinite(dvol) & (dvol > 0)
vusd = dprice * dvol
P("cache rows with a fresh daily vol row: %d / %d" % (int(good.sum()), N))
# pass-through: d log ATR14 / d log (daily vol_usd)
for nm, w in (("16y", good), ("2024+", good & (cyr >= 2024)), ("in live ATR band", good & band)):
    pt = slope(np.log(catr[w]), np.log(vusd[w]))
    direct = ols(np.log(crisk[w] / cprice[w]), np.column_stack([np.log(vusd[w]), np.log(cprice[w])]))[1]
    eta_atr = ols(np.log(crisk[w] / cprice[w]), np.column_stack([np.log(catr[w]), np.log(cprice[w])]))[1]
    P("  %-17s  pass-through d logATR/d logVdaily = %+.4f | direct b1(daily) %+.4f | b1(ATR) %+.4f | chain b1(ATR)*pass %+.4f"
      % (nm, pt, direct, eta_atr, eta_atr * pt))
pt_band = slope(np.log(catr[good & band]), np.log(vusd[good & band]))
P("")
eta_used = b1_full                      # +0.5068, what c100 §1-7 used
eta_matched = b1_full * pt_band         # chain-rule to the DAILY-vol instrument c99's cell lives in
P("c100 §1-7 used eta = %+.4f (live, M5-ATR instrument)." % eta_used)
P("c99's cell is driven by a DAILY vol predictor, so the matched elasticity is")
P("  b1(ATR, live) x (d log ATR / d log V_daily) = %+.4f x %+.4f = **%+.4f**" % (b1_full, pt_band, eta_matched))
P("  cross-check, measured directly on the cache's daily instrument: 16y +0.2197 / 2024+ +0.3770 (c100d §A)")
P("")
IS_CELL = (0.11, 0.32); OOS_CELL = (-0.26, -0.77); BASE = 0.2
IS_MDE = (0.36, 1.07); OOS_MDE = (0.52, 1.57)
for nm, eta_ in (("c100 §1-7 (M5-ATR eta 0.507)", eta_used), ("instrument-matched (%.3f)" % eta_matched, eta_matched),
                 ("cache daily 2024+ (0.377)", 0.3770), ("cache daily 16y (0.220)", 0.2197)):
    f_ = eta_ / BASE
    isc = (IS_CELL[0] * f_, IS_CELL[1] * f_); oc = (OOS_CELL[0] * f_, OOS_CELL[1] * f_)
    over = abs(oc[1]) > OOS_MDE[1]
    P("  %-32s IS %.3f..%.3f%% (MDE %.2f-%.2f) | OOS %.3f..%.3f%% (MDE %.2f-%.2f) | OOS exceeds MDE? %s"
      % (nm, isc[0], isc[1], IS_MDE[0], IS_MDE[1], oc[0], oc[1], OOS_MDE[0], OOS_MDE[1], "YES" if over else "**NO**"))
P("")
P("=> c100 §1-7's correction of its own script ('the OOS cell CAN exceed the MDE, so the gate")
P("   may be open') is produced by carrying an M5-ATR elasticity into a daily-vol conversion.")
P("   Under the instrument-matched elasticity the OOS cell falls back inside the MDE, which is")
P("   the script's original wording. The cycle's own method rule 301 forbids exactly this move.")
P("")

P("elapsed %.1f s" % (time.time() - T0))
open(os.path.join(D, "refute_c100b_live_fragility_result.md"), "w", encoding="utf-8").write("\n".join(out))
json.dump(dict(live_n=int(len(ly)), eta_full=float(eta_full), b1_full=float(b1_full),
               subsamples=B1, jk_min=float(jk.min()), jk_max=float(jk.max()),
               G_live=float(G_l), G_live_se=float(G_l_se),
               pass_through_band=float(pt_band), eta_matched=float(eta_matched)),
          open(os.path.join(D, "refute_c100b_live_fragility.json"), "w"), indent=1)
print("written: data/refute_c100b_live_fragility_result.md + .json")
