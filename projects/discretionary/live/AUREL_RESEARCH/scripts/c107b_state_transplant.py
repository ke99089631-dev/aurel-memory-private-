# -*- coding: utf-8 -*-
"""
c107b - P2/P3/P4/P6: TRANSPLANT the observed sign footprint and ask whether the zeta gap reproduces.

Pre-registered in data/c107_prereg.md sections 2 and 4.
Decisive condition of rf105 section 4 ("my strongest counter-argument to my own destruction").

Method = REPRODUCE, not destroy (methodology candidate 320). The real |step| column is kept
bit-identical (so V, PHI, price and the year x hour FE cells are bit-identical); only signs are
synthesised, from a lag-1 Markov process whose flip probability is READ OFF THE DATA with zero
free parameters:

  S-size  : p = row marginal rev[size quintile of previous non-zero bar]      (c105/rf105's claim)
  S-state : p = col marginal rev[state quintile of previous non-zero bar]     (SIZE-BLIND, the new arm)
  S-joint : p = rev[size q, state q]  (the full 5x5 footprint from c107a)

reproduction = (mu_iid - zeta_arm) / (mu_iid - zeta_REAL).

prep / rng_of / fit / ols_cluster are verbatim from scripts/c105b_targeted_sign_null.py.
Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5. No R, no orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(1070101)
STEP, LW, GAP = 17, 274, 15
WW = LW + GAP - 1
NIID, NARM = 20, 8
out = []
def P(s=""):
    out.append(str(s)); print(s)

# ---- verbatim from c105b ----------------------------------------------------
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

def prep():
    z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
    c = z["close"].astype(float); ts = z["ts"].astype(np.int64)
    dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
    act = (mag > 0).astype(float)
    S = roll_sum(mag, LW); N = roll_sum(act, LW)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    WK = roll_sum(((dow == 0) | (dow == 6)).astype(float), LW)
    pos = np.arange(WW + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64); day = (t // 86400).astype(np.int64)
    j = pos - GAP
    V = S[j] / LW; PHI = N[j] / LW; price = c[pos]; wkf = WK[j] / LW
    base = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0) & (wkf <= 0.0)
    return dict(c=c, ts=ts, dc=dc, mag=mag, pos=pos, yr=yr, hr=hr, day=day,
                V=V, PHI=PHI, price=price, base=base, Vbar=S / LW,
                yrb=ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970,
                wkend=(dow == 0) | (dow == 6))

def rng_of(level, pos):
    r = np.full(len(pos), np.nan)
    for s in range(0, len(pos), 20000):
        e = min(s + 20000, len(pos)); ix = (pos[s:e] - WW)[:, None] + np.arange(LW)[None, :]
        blk = level[ix]; r[s:e] = blk.max(1) - blk.min(1)
    return r

def fit(d, m, RNG):
    ok = m & np.isfinite(RNG) & (RNG > 0)
    Y = np.log(RNG[ok] / d["price"][ok])
    g = d["yr"][ok] * 100 + d["hr"][ok]
    b, V, G = ols_cluster(demean(Y, g),
                          np.column_stack([demean(np.log(d["V"][ok]), g),
                                           demean(np.log(d["PHI"][ok]), g),
                                           demean(np.log(d["price"][ok]), g)]), d["day"][ok])
    return float(1.0 + b[2] / b[1])
# -----------------------------------------------------------------------------

d = prep()
mag, dc = d["mag"], d["dc"]
nz = mag > 0
nzi = np.flatnonzero(nz)
FP = json.load(open(os.path.join(D, "c107a_state_footprint.json")))["windows"]

P("# c107b - transplant the observed sign footprint; does the zeta gap reproduce?")
P("")
P(f"L={LW} GAP={GAP} STEP={STEP}; |step| bit-identical across all arms; seed 1070101; "
  f"iid {NIID} draws, each transplant arm {NARM} draws.")
P("")

RES = {}
for wn, lo, hi in (("IS 2010-2017", 2010, 2017), ("OOS 2018-2026H1", 2018, 2026)):
    fp = FP[wn]
    m = d["base"] & (d["yr"] >= lo) & (d["yr"] <= hi)
    sel = nz & (d["yrb"] >= lo) & (d["yrb"] <= hi) & np.isfinite(d["Vbar"]) & (~d["wkend"])
    qs = np.array(fp["size_cuts"]); qv = np.array(fp["state_cuts"])
    lab = np.searchsorted(qs, mag, side="right")
    lv = np.searchsorted(qv, np.nan_to_num(d["Vbar"], nan=-1.0), side="right")
    lab_nz, lv_nz = lab[nzi], lv[nzi]

    TAB = np.array(fp["rev_5x5"]); ROW = np.array(fp["row_marg"]); COL = np.array(fp["col_marg"])

    def make_signs(pmat, r):
        """lag-1 Markov signs over non-zero bars; flip prob at bar i from labels of bar i-1."""
        pr = np.empty(len(nzi)); pr[0] = 0.0
        pr[1:] = pmat[lab_nz[:-1], lv_nz[:-1]]
        mult = np.where(r.random(len(nzi)) < pr, -1.0, 1.0)
        s = np.zeros(len(mag)); s[nzi] = np.cumprod(mult)
        return s

    def realised(s):
        """size gradient, state gradient and the realised 5x5, measured exactly as c107a does."""
        ok = np.zeros(len(mag), bool); ok[:-1] = sel[:-1] & nz[1:]
        i = np.flatnonzero(ok); rv = (s[i] != s[i + 1]).astype(float)
        la, lb = lab[i], lv[i]
        row = np.array([float(rv[la == a].mean()) for a in range(5)])
        col = np.array([float(rv[lb == b_].mean()) for b_ in range(5)])
        return float(row[4] - row[0]), float(col[4] - col[0]), row, col

    # ---- iid baseline (depends on |step| only) ----
    zs = [fit(d, m, rng_of(np.cumsum(mag * np.where(nz, rng.choice(np.array([-1.0, 1.0]), len(mag)), 0.0)), d["pos"]))
          for _ in range(NIID)]
    mu_iid = float(np.mean(zs)); sd_iid = float(np.std(zs, ddof=1)); se_iid = sd_iid / np.sqrt(NIID)
    z_real = fit(d, m, rng_of(d["c"], d["pos"]))
    gap_real = mu_iid - z_real

    P(f"## {wn}   (windows n={int(m.sum()):,})")
    P("")
    P(f"- **iid sign null (N3-all)** = {mu_iid:+.4f}  (draw sd {sd_iid:.4f}, se {se_iid:.4f}, {NIID} draws)")
    P(f"- **REAL zeta** = {z_real:+.4f}")
    P(f"- **gap to reproduce = {gap_real:+.4f}**")
    P("")
    arms = (("S-size  (row marginal, size only)", np.tile(ROW[:, None], (1, 5)), "size"),
            ("S-state (col marginal, SIZE-BLIND)", np.tile(COL[None, :], (5, 1)), "state"),
            ("S-joint (full 5x5 footprint)", TAB, "both"))
    P("| arm | conditioning | realised size grad | realised state grad | zeta (mean) | draw sd | gap produced | **reproduction** |")
    P("|---|---|---|---|---|---|---|---|")
    A = {}
    for nm, pmat, kind in arms:
        zz, gsz, gst = [], [], []
        for _ in range(NARM):
            s0 = make_signs(pmat, rng)
            a1, a2, _r, _c = realised(s0)
            gsz.append(a1); gst.append(a2)
            zz.append(fit(d, m, rng_of(np.cumsum(mag * s0), d["pos"])))
        zm = float(np.mean(zz)); zsd = float(np.std(zz, ddof=1))
        gp = mu_iid - zm; rep = gp / gap_real
        A[nm] = dict(kind=kind, zeta=zm, zeta_sd=zsd, gap=float(gp), repro=float(rep),
                     realised_size_grad=float(np.mean(gsz)), realised_state_grad=float(np.mean(gst)),
                     draws=[float(x) for x in zz], pmat=[[float(x) for x in r] for r in pmat])
        P(f"| {nm} | {kind} | {np.mean(gsz):+.4f} | {np.mean(gst):+.4f} | {zm:+.4f} | {zsd:.4f} | "
          f"{gp:+.4f} | **{100*rep:.0f}%** |")
    tgt_sz = fp["size_marg_grad"]["pooled"]; tgt_st = fp["state_marg_grad"]["pooled"]
    P(f"| *target (real data, c107a)* | *both* | *{tgt_sz:+.4f}* | *{tgt_st:+.4f}* | *{z_real:+.4f}* | - | "
      f"*{gap_real:+.4f}* | ***100%*** |")
    P("")
    P(f"**generator self-check (prereg 5-1)**: S-joint realised size grad {A['S-joint (full 5x5 footprint)']['realised_size_grad']:+.4f} "
      f"vs target {tgt_sz:+.4f}; realised state grad {A['S-joint (full 5x5 footprint)']['realised_state_grad']:+.4f} "
      f"vs target {tgt_st:+.4f}.")
    rj = A["S-joint (full 5x5 footprint)"]["repro"]
    P(f"**K-P4 check ({wn})**: S-joint reproduction {100*rj:.0f}% -- "
      f"{'**FIRES** (<35%: lag-1 sign dependence of ANY conditioning cannot make the gap)' if rj < 0.35 else ('P4 met (>=60%)' if rj >= 0.60 else 'in the undecided band 35-60%')}")
    P("")
    RES[wn] = dict(n_windows=int(m.sum()), mu_iid=mu_iid, sd_iid=sd_iid, se_iid=se_iid,
                   zeta_real=z_real, gap_real=float(gap_real), arms=A,
                   target_size_grad=float(tgt_sz), target_state_grad=float(tgt_st))

# ---- P6: transplant the IS footprint into the OOS data (true out-of-sample transplant) ----
P("## P6 - out-of-sample transplant (IS 5x5 footprint -> OOS data)")
P("")
fp_is, fp_oos = FP["IS 2010-2017"], FP["OOS 2018-2026H1"]
m = d["base"] & (d["yr"] >= 2018) & (d["yr"] <= 2026)
sel = nz & (d["yrb"] >= 2018) & (d["yrb"] <= 2026) & np.isfinite(d["Vbar"]) & (~d["wkend"])
qs = np.array(fp_oos["size_cuts"]); qv = np.array(fp_oos["state_cuts"])
lab = np.searchsorted(qs, mag, side="right")
lv = np.searchsorted(qv, np.nan_to_num(d["Vbar"], nan=-1.0), side="right")
lab_nz, lv_nz = lab[nzi], lv[nzi]
TAB_IS = np.array(fp_is["rev_5x5"])
zz = []
for _ in range(NARM):
    pr = np.empty(len(nzi)); pr[0] = 0.0; pr[1:] = TAB_IS[lab_nz[:-1], lv_nz[:-1]]
    mult = np.where(rng.random(len(nzi)) < pr, -1.0, 1.0)
    s = np.zeros(len(mag)); s[nzi] = np.cumprod(mult)
    zz.append(fit(d, m, rng_of(np.cumsum(mag * s), d["pos"])))
zm = float(np.mean(zz))
rep_oos_is = (RES["OOS 2018-2026H1"]["mu_iid"] - zm) / RES["OOS 2018-2026H1"]["gap_real"]
rep_oos_own = RES["OOS 2018-2026H1"]["arms"]["S-joint (full 5x5 footprint)"]["repro"]
P(f"- IS 5x5 transplanted into OOS bars: zeta {zm:+.4f} => reproduction **{100*rep_oos_is:.0f}%**")
P(f"- OOS's own 5x5 transplanted into OOS bars: reproduction **{100*rep_oos_own:.0f}%**")
P(f"- difference {100*(rep_oos_is-rep_oos_own):+.0f} pp => **K-P6 "
  f"{'does NOT fire' if abs(rep_oos_is-rep_oos_own) <= 0.15 else 'FIRES (footprint is regime dependent)'}** "
  f"(threshold +-15 pp)")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, seed=1070101, NIID=NIID, NARM=NARM,
                         prereg="data/c107_prereg.md", runtime_s=round(time.time() - T0, 1)),
               windows=RES,
               p6=dict(zeta_is_into_oos=zm, repro_is_into_oos=float(rep_oos_is),
                       repro_oos_own=float(rep_oos_own), draws=[float(x) for x in zz])),
          open(os.path.join(D, "c107b_state_transplant.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c107b_state_transplant_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c107b_state_transplant_result.md / .json")
