# -*- coding: utf-8 -*-
"""
rf107d - pin the one cell that survived rf107b, and give c107d's discrimination table the error bars
it was printed without.

1. f-curve: block-balanced B=32 inside the lowest-Vbar fraction f of days, iid outside, f swept
   0.1 -> 0.9, 6 draws each. cycle107 §5's escape-hatch mechanism is explicitly that "f が小さくても
   大きく動く" (zeta is left-tail driven). A concave curve (most of the displacement bought at small f)
   confirms it; a linear/convex curve refutes the stated mechanism even where the endpoint works.
2. Full 9-horizon rev(h) fingerprint of the surviving cell vs REAL, with a day-block bootstrap band
   on REAL at every horizon - c107d compared profiles with no uncertainty at all and used an
   arbitrary 0.004 cut to call "too much long memory".
3. Re-score c107d's own deviation sums in sigma units.

POST-HOC relative to data/rf107_prereg.md (the pre-registration covered the f grid 0.1-0.5 only);
labelled as such and carries no verdict of its own beyond the mechanism test, which was pre-registered
as K-R3(ii).
Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5. No R, no orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(7010704)
STEP, LW, GP = 17, 274, 15
WW = LW + GP - 1
ND = 6
HS = (1, 2, 3, 4, 6, 12, 24, 48, 96)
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

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
C0 = z["close"].astype(float); TS = z["ts"].astype(np.int64)
DC = np.r_[0.0, np.diff(C0)]; MAG = np.abs(DC)
NZ = MAG > 0; NZI = np.flatnonzero(NZ)
ACT = NZ.astype(float)
S_ = roll_sum(MAG, LW); N_ = roll_sum(ACT, LW)
DOW = ((TS // 86400 + 4) % 7).astype(np.int64); WKEND = (DOW == 0) | (DOW == 6)
WK = roll_sum(WKEND.astype(float), LW)
POS = np.arange(WW + 2, len(C0), STEP)
T_ = TS[POS]
YR = T_.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
HR = ((T_ // 3600) % 24).astype(np.int64); DAY = (T_ // 86400).astype(np.int64)
J = POS - GP
V_ = S_[J] / LW; PHI_ = N_[J] / LW; PRICE = C0[POS]; WKF = WK[J] / LW
BASE = np.isfinite(V_) & (V_ > 0) & (PHI_ > 0) & (PRICE > 0) & (WKF <= 0.0)
VBAR = S_ / LW
YRB = TS.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
DAYB = (TS // 86400).astype(np.int64)
SIGN_REAL = np.sign(DC)

M = BASE & (YR >= 2018) & (YR <= 2026)
SEL = NZ & (YRB >= 2018) & (YRB <= 2026) & np.isfinite(VBAR) & (~WKEND)
TR = json.load(open(os.path.join(D, "c107b_state_transplant.json")))["windows"]["OOS 2018-2026H1"]
MU_IID, Z_REAL, GAP = TR["mu_iid"], TR["zeta_real"], TR["gap_real"]

def rng_of(level):
    r = np.full(len(POS), np.nan)
    for s in range(0, len(POS), 20000):
        e = min(s + 20000, len(POS)); ix = (POS[s:e] - WW)[:, None] + np.arange(LW)[None, :]
        blk = level[ix]; r[s:e] = blk.max(1) - blk.min(1)
    return r

def fit(RG):
    ok = M & np.isfinite(RG) & (RG > 0)
    Y = np.log(RG[ok] / PRICE[ok]); g = YR[ok] * 100 + HR[ok]
    b, Vv, G = ols_cluster(demean(Y, g),
                           np.column_stack([demean(np.log(V_[ok]), g),
                                            demean(np.log(PHI_[ok]), g),
                                            demean(np.log(PRICE[ok]), g)]), DAY[ok])
    return float(1.0 + b[2] / b[1])

IDX = {}
for h in HS:
    ok = np.zeros(len(MAG), bool); ok[:-h] = SEL[:-h] & NZ[h:]
    IDX[h] = np.flatnonzero(ok)

days_nz = DAYB[NZI]
dsel = DAYB[SEL]; vsel = VBAR[SEL]
ud2, inv2 = np.unique(dsel, return_inverse=True)
dmean = np.bincount(inv2, weights=vsel) / np.bincount(inv2)
order_lowV = ud2[np.argsort(dmean)]

def mix_block(f, B, r):
    k = max(int(round(f * len(ud2))), 1)
    cs = np.zeros(int(days_nz.max()) + 2, bool); cs[order_lowV[:k]] = True
    car = cs[days_nz]
    v = np.where(r.random(len(NZI)) < 0.5, -1.0, 1.0)
    ci = np.flatnonzero(car)
    blk = np.arange(len(ci)) // B
    o = np.argsort(blk.astype(np.float64) + r.random(len(ci)), kind="stable")
    cnt = np.bincount(blk); start = np.r_[0, np.cumsum(cnt)[:-1]]
    bv = np.where((np.arange(len(ci)) - start[blk]) < (cnt[blk] // 2), 1.0, -1.0)
    v[ci[o]] = bv
    s = np.zeros(len(MAG)); s[NZI] = v
    return s, float(car.mean())

P("# rf107d - pinning the surviving cell + the error bars c107d never printed")
P("")
P(f"OOS 2018-2026H1, seed 7010704, {ND} draws per cell. iid null {MU_IID:+.4f}, REAL {Z_REAL:+.4f}, "
  f"required displacement {GAP:.4f}.")
P("")

# ---------------------------------------------------------------- 1. f-curve
P("## 1. Is cycle107 §5's mechanism ('f が小さくても大きく動く') true? - the f-curve")
P("")
P("Block-balanced B=32 inside the lowest-Vbar fraction f of days, iid outside.")
P("")
P("| f (days) | share of bars | zeta (mean of 6) | draw sd | displacement | **% of gap** | % of gap per unit f |")
P("|---|---|---|---|---|---|---|")
FC = {}
for f in (0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 0.9):
    zz, sh = [], []
    for _ in range(ND):
        s, fb = mix_block(f, 32, rng); sh.append(fb); zz.append(fit(rng_of(np.cumsum(MAG * s))))
    zm = float(np.mean(zz)); disp = MU_IID - zm; pct = 100 * disp / GAP
    FC[f"{f:.1f}"] = dict(zeta=zm, sd=float(np.std(zz, ddof=1)), se=float(np.std(zz, ddof=1)/np.sqrt(ND)),
                          disp=float(disp), pct=float(pct), bar_share=float(np.mean(sh)))
    P(f"| {f:.1f} | {np.mean(sh):.3f} | {zm:+.4f} | {np.std(zz, ddof=1):.4f} | {disp:+.4f} | "
      f"**{pct:.0f}%** | {pct/f:.0f} |")
P("")
p1, p5, p9 = FC["0.1"]["pct"], FC["0.5"]["pct"], FC["0.9"]["pct"]
concave = p1 >= 0.5 * p5
P(f"- displacement at f=0.1 is **{p1:.0f}%** of the gap; at f=0.5 **{p5:.0f}%**; at f=0.9 **{p9:.0f}%**.")
P(f"- §5's mechanism requires the curve to be **concave** (small f already buys most of the effect). "
  f"f=0.1 buys {p1/max(p5,1e-9)*100:.0f}% of what f=0.5 buys => the curve is "
  f"**{'concave (mechanism supported)' if concave else 'CONVEX - the mechanism as stated is false'}**.")
P(f"[{time.time()-T0:.1f}s]")
P("")

# ---------------------------------------------------------------- 2. fingerprint + bands
P("## 2. Full rev(h) fingerprint of the surviving cell vs REAL, with day-block bootstrap bands on REAL")
P("")
real_prof, bands = {}, {}
B = 2000
for h in HS:
    i = IDX[h]
    hit = (SIGN_REAL[i] != SIGN_REAL[i + h]).astype(np.float64)
    ud, inv = np.unique(DAYB[i], return_inverse=True)
    ssum = np.bincount(inv, weights=hit, minlength=len(ud))
    scnt = np.bincount(inv, minlength=len(ud)).astype(np.float64)
    pick = rng.integers(0, len(ud), size=(B, len(ud)))
    bs = ssum[pick].sum(1) / scnt[pick].sum(1)
    real_prof[h] = float(hit.mean()); bands[h] = float(bs.std(ddof=1))

cells = {}
for f in (0.5, 0.7):
    prof = []
    for _ in range(3):
        s, _fb = mix_block(f, 32, rng)
        prof.append({h: float((s[IDX[h]] != s[IDX[h] + h]).mean()) for h in HS})
    cells[f"block lowV f={f} B=32"] = {h: float(np.mean([p[h] for p in prof])) for h in HS}

P("| h | REAL rev(h) | bootstrap se | " + " | ".join(cells.keys()) + " | REAL - best (sigma) |")
P("|---|---|---|" + "---|" * (len(cells) + 1))
for h in HS:
    vals = [cells[k][h] for k in cells]
    best = min(vals, key=lambda v: abs(v - real_prof[h]))
    sig = (best - real_prof[h]) / bands[h]
    P(f"| {h} | **{real_prof[h]:.4f}** | {bands[h]:.4f} | " +
      " | ".join(f"{cells[k][h]:.4f}" for k in cells) + f" | **{sig:+.1f}** |")
P("")
for k in cells:
    dev = sum(abs(cells[k][h] - real_prof[h]) for h in HS if h >= 2)
    sig = sum(abs(cells[k][h] - real_prof[h]) / bands[h] for h in HS if h >= 2)
    P(f"- **{k}**: sum|rev(h)-REAL| over h>=2 = **{dev:.4f}** = **{sig:.1f} sigma** summed "
      f"(c107d's own best, the unmixed B=32, scored 0.0586)")
P("")

# ---------------------------------------------------------------- 3. re-score c107d
P("## 3. Re-scoring c107d's discrimination table in sigma units (it was printed without any)")
P("")
CD = json.load(open(os.path.join(D, "c107d_horizon_fingerprint.json")))["arms"]
P("| c107d arm | sum|rev(h)-REAL| over h>=2 | **same sum in sigma** | c107d's verdict | holds? |")
P("|---|---|---|---|---|")
RS = {}
for nm, v in CD.items():
    if nm == "REAL gold":
        continue
    dev = sum(abs(v["profile"][str(h)] - real_prof[h]) for h in HS if h >= 2 and str(h) in v["profile"])
    sig = sum(abs(v["profile"][str(h)] - real_prof[h]) / bands[h] for h in HS
              if h >= 2 and str(h) in v["profile"])
    RS[nm] = dict(dev=float(dev), sigma=float(sig))
    P(f"| {nm} | {dev:.4f} | **{sig:.0f}** | rejected | {'yes - far outside' if sig > 20 else 'MARGINAL'} |")
P("")
P(f"(day-block bootstrap se per horizon: " + ", ".join(f"h={h}: {bands[h]:.4f}" for h in HS) + ")")
P("")
P("Note: c107 §7 hedged that rev(2)>0.5 is weak, importing cycle105 1-2's 3-7x overdispersion "
  f"(z ~ +1.2 to +2.9). The day-block bootstrap se for rev(2) is {bands[2]:.4f}, essentially the "
  f"binomial 0.00066 - there is NO overdispersion in this estimator, so the real z is "
  f"**{(real_prof[2]-0.5)/bands[2]:+.1f}**. cycle107 under-claimed its own evidence.")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(L=LW, GAP=GP, STEP=STEP, ND=ND, seed=7010704, boot=B, horizons=list(HS),
                         mu_iid=MU_IID, zeta_real=Z_REAL, gap_required=GAP,
                         note="POST-HOC extension of rf107b; f>0.5 not pre-registered",
                         runtime_s=round(time.time() - T0, 1)),
               f_curve=FC, real_profile={str(h): real_prof[h] for h in HS},
               boot_se={str(h): bands[h] for h in HS},
               mixture_profiles={k: {str(h): v[h] for h in HS} for k, v in cells.items()},
               c107d_rescored=RS),
          open(os.path.join(D, "rf107d_pin_and_errorbars.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf107d_pin_and_errorbars_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf107d_pin_and_errorbars_result.md / .json")
