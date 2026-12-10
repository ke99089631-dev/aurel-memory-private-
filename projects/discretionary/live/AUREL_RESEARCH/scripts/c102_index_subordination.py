# -*- coding: utf-8 -*-
"""
c102 / H101-E - settle cycle101's own most-severe counter-argument in a market where
"activity time" and "post-break / session" CAN be separated.

Gold: (log phi)^2 is 99.5% concentrated in JST 6-9 -> gamma unidentified.
Indices (US500/US100) have real activity structure (night ~0.45 vs US cash ~0.69)
AND cycle101 showed US-cash-hours activity is 0.64-0.73 => phi<1 exists INSIDE a
single session => identification should exist here.

Identity: V14 = (sum|dclose|)/14 = A * phi, A = per-active-bar amplitude, phi = n_act/14.
  Y ~ bA*logA + bphi*logphi + logP   with  bA = eta(clock),  bphi = eta + gamma.
  gamma=0 <=> clock vol is a sufficient statistic.  bphi=0 <=> geometry rides A only (gold's answer).

Read-only. Existing npz caches only. NO new M5 scan, NO new path cache.
Prereg: data/c102_prereg.md (written before this ran, not edited after).
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(102001)
B_MAIN, B_FE = 250, 150
STEP = 17          # coprime with 288 -> all 288 intraday slots are covered
W_ATR = 14
W_Y, GAP = 288, 15  # Y = log( range over [t-288, t-15] / price ) : no overlap with the ATR window
W_Y_A1 = 84         # A1 sensitivity (~6h)

out = []
def P(s=""):
    out.append(str(s)); print(s)

# ---------------- linear algebra helpers ----------------
def ols_full(Y, X):
    A = np.column_stack([np.ones(len(Y)), X])
    b, *_ = np.linalg.lstsq(A, Y, rcond=None)
    resid = Y - A @ b
    r2 = 1.0 - resid.var() / Y.var()
    return b[1:], r2

def demean(v, g, ng):
    s = np.bincount(g, weights=v, minlength=ng)
    c = np.bincount(g, minlength=ng).astype(np.float64)
    c[c == 0] = 1.0
    return v - (s / c)[g]

def ols_fe(Y, X, g, ng):
    Yd = demean(Y, g, ng)
    Xd = np.column_stack([demean(X[:, j], g, ng) for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(Xd, Yd, rcond=None)
    return b

class DayBoot:
    def __init__(self, days):
        o = np.argsort(days, kind="stable"); self.order = o
        d = days[o]; chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(d)]); self.nd = len(chg)
    def draw(self):
        pick = rng.integers(0, self.nd, self.nd); L = self.lens[pick]; tot = int(L.sum())
        off = np.r_[0, np.cumsum(L)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, L) + np.repeat(self.starts[pick], L)]

def fit_boot(Y, X, days, which, B=B_MAIN):
    b, r2 = ols_full(Y, X)
    db = DayBoot(days); v = np.empty(B); v[:] = np.nan
    for k in range(B):
        idx = db.draw()
        try: v[k] = ols_full(Y[idx], X[idx])[0][which]
        except Exception: pass
    v = v[np.isfinite(v)]
    if len(v) < 10: return float(b[which]), np.nan, np.nan, np.nan, r2
    return float(b[which]), float(np.std(v, ddof=1)), float(np.quantile(v, .025)), float(np.quantile(v, .975)), r2

def fit_boot_fe(Y, X, g, ng, days, which, B=B_FE):
    b = ols_fe(Y, X, g, ng)
    db = DayBoot(days); v = np.empty(B); v[:] = np.nan
    for k in range(B):
        idx = db.draw()
        try:
            gi = g[idx]
            u, gi2 = np.unique(gi, return_inverse=True)
            v[k] = ols_fe(Y[idx], X[idx], gi2, len(u))[which]
        except Exception: pass
    v = v[np.isfinite(v)]
    if len(v) < 10: return float(b[which]), np.nan, np.nan, np.nan
    return float(b[which]), float(np.std(v, ddof=1)), float(np.quantile(v, .025)), float(np.quantile(v, .975))

# ---------------- rolling range at sampled positions (chunked, no giant temporaries) ----------------
def roll_range_at(close, pos, w, gap):
    """max-min of close over [p-w, p-gap] inclusive, for each p in pos."""
    lo = pos - w; hi = pos - gap
    res = np.full(len(pos), np.nan)
    L = w - gap + 1
    CH = 20000
    for s in range(0, len(pos), CH):
        e = min(s + CH, len(pos))
        base = lo[s:e]
        ix = base[:, None] + np.arange(L)[None, :]
        blk = close[ix]
        res[s:e] = blk.max(1) - blk.min(1)
    return res

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

# ---------------- per-market build ----------------
def build(sym):
    z = np.load(os.path.join(D, "macro", f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); c = z["close"].astype(np.float64)
    r = np.abs(np.r_[0.0, np.diff(c)])
    act = (r > 0).astype(np.float64)
    S14 = roll_sum(r, W_ATR); N14 = roll_sum(act, W_ATR)
    start = max(W_Y, W_ATR) + 2
    pos = np.arange(start, len(c), STEP)
    t = ts[pos]
    yr = (t // 31556952 + 1970).astype(np.int64)  # replaced below by exact year
    # exact year via datetime-free arithmetic: use np.datetime64
    dt = ts[pos].astype("datetime64[s]")
    yr = dt.astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64)
    wd = ((t // 86400 + 3) % 7).astype(np.int64)   # 0=Mon
    day = (t // 86400).astype(np.int64)
    V = S14[pos] / W_ATR; PHI = N14[pos] / W_ATR; price = c[pos]
    RNG = roll_range_at(c, pos, W_Y, GAP)
    RNG_A1 = roll_range_at(c, pos, W_Y_A1, GAP)
    ok = np.isfinite(V) & (V > 0) & (PHI > 0) & np.isfinite(RNG) & (RNG > 0) & (price > 0) & (yr >= 2018)
    nraw = int((yr >= 2018).sum())
    d = dict(n_raw=nraw, n_drop=int(nraw - ok.sum()))
    for k, v in dict(yr=yr, hr=hr, wd=wd, day=day, V=V, PHI=PHI, price=price, RNG=RNG, RNG_A1=RNG_A1).items():
        d[k] = v[ok]
    d["Y"] = np.log(d["RNG"] / d["price"])
    d["Y_A1"] = np.log(np.maximum(d["RNG_A1"], 1e-12) / d["price"])
    d["LV"] = np.log(d["V"]); d["LPH"] = np.log(d["PHI"])
    d["LA"] = d["LV"] - d["LPH"]; d["LP"] = np.log(d["price"])
    d["ok_a1"] = d["RNG_A1"] > 0
    # full-history activity profile (for DATA_MAP), computed on ALL bars not just sampled
    hr_all = ((ts // 3600) % 24).astype(np.int64)
    yr_all = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    wd_all = ((ts // 86400 + 3) % 7).astype(np.int64)
    d["prof"] = {}
    for y in range(2018, 2027):
        m = yr_all == y
        if m.sum() < 1000: continue
        d["prof"][y] = dict(
            all=float(act[m].mean()),
            cash=float(act[m & (hr_all >= 14) & (hr_all <= 20) & (wd_all < 5)].mean()),
            night=float(act[m & (((hr_all < 14) | (hr_all >= 21))) & (wd_all < 5)].mean()))
    d["hr_prof_2018p"] = {int(h): float(act[(yr_all >= 2018) & (hr_all == h) & (wd_all < 5)].mean()) for h in range(24)}
    return d

RES = {}
P("# c102 / H101-E - subordination decomposition in a market where activity and session CAN be separated")
P("")
P(f"step={STEP} bars (85 min, coprime with 288 -> all intraday slots covered); "
  f"Y = log(range[t-{W_Y}, t-{GAP}] / close_t); V14/phi from the last {W_ATR} bars (no overlap).")
P("")

MK = {}
for sym in ("US500", "US100"):
    MK[sym] = build(sym)
    P(f"loaded {sym}: n(2018+, usable) = {len(MK[sym]['Y']):,}  dropped {MK[sym]['n_drop']:,}   t={time.time()-T0:.1f}s")
P("")

# ---------------- SECTION 1: power / identification confession (printed BEFORE coefficients) ----------------
P("## 1. Identification confession (printed before any coefficient)")
P("")
P("Gold reference (cycle101): share of sum((log phi)^2) in its top-4 UTC hours = **99.5%**; "
  "sd(log phi) 0.196 overall but 0.0143 once JST6-9 removed; phi=1 share 96.0%.")
P("")
P("| market | window | n | phi=1 share | median phi | sd(log phi) | rho(log phi, log V14) | top-4h conc. of (log phi)^2 | within (yr x hr) var share | MDE(b_phi)=2.80*se |")
P("|---|---|---|---|---|---|---|---|---|---|")

WIN = {"IS 2018-2021": (2018, 2021), "OOS 2022-26H1": (2022, 2026)}
def wmask(d, w):
    a, b = WIN[w]; return (d["yr"] >= a) & (d["yr"] <= b)

conc = {}
for sym in ("US500", "US100"):
    d = MK[sym]
    for w in WIN:
        m = wmask(d, w)
        lph = d["LPH"][m]; hr = d["hr"][m]; yr = d["yr"][m]
        sq = lph ** 2
        byh = np.bincount(hr, weights=sq, minlength=24)
        top4 = np.sort(byh)[::-1][:4].sum() / max(sq.sum(), 1e-12)
        cell = yr * 24 + hr
        u, ci = np.unique(cell, return_inverse=True)
        mu = np.bincount(ci, weights=lph, minlength=len(u)) / np.bincount(ci, minlength=len(u))
        within = float(np.var(lph - mu[ci]) / max(np.var(lph), 1e-12))
        X = np.column_stack([d["LA"][m], lph, d["LP"][m]])
        _, se, _, _, _ = fit_boot(d["Y"][m], X, d["day"][m], 1, B=80)
        conc[(sym, w)] = dict(top4=float(top4), sd=float(lph.std()), within=within,
                              phi1=float((d["PHI"][m] == 1).mean()), mde=2.80 * se)
        P(f"| {sym} | {w} | {m.sum():,} | {(d['PHI'][m]==1).mean():.3f} | {np.median(d['PHI'][m]):.3f} | "
          f"{lph.std():.4f} | {np.corrcoef(lph, d['LV'][m])[0,1]:+.3f} | **{top4*100:.1f}%** | {within:.3f} | {2.80*se:.4f} |")
P("")
P(f"t={time.time()-T0:.1f}s")
P("")

# S4 identification inside a single session
P("### 1b. Inside one session only (US cash UTC 14-20, weekdays) - the thing gold could not provide")
P("")
P("| market | window | n | n(phi<1) | phi=1 share | sd(log phi) |")
P("|---|---|---|---|---|---|")
cashid = {}
for sym in ("US500", "US100"):
    d = MK[sym]
    for w in WIN:
        m = wmask(d, w) & (d["hr"] >= 14) & (d["hr"] <= 20) & (d["wd"] < 5)
        lph = d["LPH"][m]
        cashid[(sym, w)] = dict(n=int(m.sum()), nthin=int((d["PHI"][m] < 1).sum()), sd=float(lph.std()))
        P(f"| {sym} | {w} | {m.sum():,} | {(d['PHI'][m]<1).sum():,} | {(d['PHI'][m]==1).mean():.3f} | {lph.std():.4f} |")
P("")
gate_ok = all(conc[k]["top4"] < 0.80 for k in conc) and all(
    cashid[k]["sd"] >= 0.05 and cashid[k]["nthin"] >= 500 for k in cashid)
P(f"**IDENTIFICATION GATE (prereg s.5) = {'PASS' if gate_ok else 'FAIL'}** "
  f"(need top-4h conc < 80% in all cells AND US-cash sd(log phi) >= 0.05 with n(phi<1) >= 500 in all cells)")
P("")

# ---------------- SECTION 2: main decomposition ----------------
P("## 2. Main decomposition  Y ~ bA*logA + bphi*logphi + logP   (S2), with S0/S1 identities")
P("")
P("| market | window | n | eta=bA (S0 clock) | **b_phi** | boot se | 95% CI | gamma=b_phi-bA | \\|b_phi\\| 95% upper / bA | R2(S0) | R2(S2) |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
main = {}
for sym in ("US500", "US100"):
    d = MK[sym]
    for w in WIN:
        m = wmask(d, w)
        Y = d["Y"][m]; day = d["day"][m]
        X0 = np.column_stack([d["LV"][m], d["LP"][m]])
        X2 = np.column_stack([d["LA"][m], d["LPH"][m], d["LP"][m]])
        bA, seA, loA, hiA, r2_0 = fit_boot(Y, X0, day, 0)      # S0 eta
        bA2, _, _, _, r2_2 = fit_boot(Y, X2, day, 0, B=1)       # beta_A point (= eta of S1)
        bph, se, lo, hi, _ = fit_boot(Y, X2, day, 1)
        ratio = max(abs(lo), abs(hi)) / abs(bA2) if bA2 != 0 else np.nan
        main[(sym, w)] = dict(bA=bA2, bphi=bph, se=se, lo=lo, hi=hi, ratio=float(ratio),
                              gamma=bph - bA2, eta_S0=bA, r2_0=r2_0, r2_2=r2_2)
        P(f"| {sym} | {w} | {m.sum():,} | {bA2:+.4f} | **{bph:+.4f}** | {se:.4f} | [{lo:+.4f}, {hi:+.4f}] | "
          f"{bph-bA2:+.4f} | **{ratio:.3f}** | {r2_0:.4f} | {r2_2:.4f} |")
P("")
P(f"t={time.time()-T0:.1f}s")
P("")

# ---------------- SECTION 3: the identification attack (hour FE) + session splits ----------------
P("## 3. Attack: is b_phi just a session label?  (S3 hour FE, S4 US cash only, S5 night only)")
P("")
P("| market | window | spec | n | bA | **b_phi** | boot se | 95% CI | move toward bA |")
P("|---|---|---|---|---|---|---|---|---|")
att = {}
for sym in ("US500", "US100"):
    d = MK[sym]
    for w in WIN:
        base = wmask(d, w)
        b0 = main[(sym, w)]
        # S3: UTC hour FE
        m = base
        X = np.column_stack([d["LA"][m], d["LPH"][m], d["LP"][m]])
        g = d["hr"][m]
        bfe = ols_fe(d["Y"][m], X, g, 24)
        bph_fe, se_fe, lo_fe, hi_fe = fit_boot_fe(d["Y"][m], X, g, 24, d["day"][m], 1)
        denom = (b0["bA"] - b0["bphi"])
        move = (bph_fe - b0["bphi"]) / denom if abs(denom) > 1e-9 else np.nan
        att[(sym, w, "S3 hourFE")] = dict(bA=float(bfe[0]), bphi=bph_fe, se=se_fe, lo=lo_fe, hi=hi_fe, move=float(move))
        P(f"| {sym} | {w} | S3 hour FE | {m.sum():,} | {bfe[0]:+.4f} | **{bph_fe:+.4f}** | {se_fe:.4f} | "
          f"[{lo_fe:+.4f}, {hi_fe:+.4f}] | **{move:+.2f}** |")
        for tag, mm in (("S4 US cash", base & (d["hr"] >= 14) & (d["hr"] <= 20) & (d["wd"] < 5)),
                        ("S5 night", base & ((d["hr"] < 14) | (d["hr"] >= 21)) & (d["wd"] < 5))):
            X = np.column_stack([d["LA"][mm], d["LPH"][mm], d["LP"][mm]])
            bb, _, _, _, _ = fit_boot(d["Y"][mm], X, d["day"][mm], 0, B=1)
            bp, se, lo, hi, _ = fit_boot(d["Y"][mm], X, d["day"][mm], 1, B=B_FE)
            mv = (bp - b0["bphi"]) / denom if abs(denom) > 1e-9 else np.nan
            att[(sym, w, tag)] = dict(bA=float(bb), bphi=bp, se=se, lo=lo, hi=hi, move=float(mv))
            P(f"| {sym} | {w} | {tag} | {mm.sum():,} | {bb:+.4f} | **{bp:+.4f}** | {se:.4f} | [{lo:+.4f}, {hi:+.4f}] | {mv:+.2f} |")
P("")
P(f"t={time.time()-T0:.1f}s")
P("")

# ---------------- SECTION 4: placebo (correct null) + positive control + A1 sensitivity ----------------
P("## 4. Placebo (year-only strata), positive control, Y-window sensitivity")
P("")
P("| market | window | test | b_phi (or gamma) | note |")
P("|---|---|---|---|---|")
pl = {}
for sym in ("US500", "US100"):
    d = MK[sym]
    for w in WIN:
        m = wmask(d, w)
        Y = d["Y"][m]; LA = d["LA"][m]; LPH = d["LPH"][m]; LP = d["LP"][m]; yr = d["yr"][m]; hr = d["hr"][m]
        # P1: permute log phi within YEAR cells only (cycle101 lesson 303: fine strata degenerate the null)
        vals = []
        for _ in range(60):
            perm = np.empty_like(LPH)
            for y in np.unique(yr):
                ii = np.flatnonzero(yr == y); perm[ii] = LPH[rng.permutation(ii)]
            LV = LA + LPH
            Xp = np.column_stack([LV - perm, perm, LP])   # keep the identity: A' = V/phi'
            vals.append(ols_full(Y, Xp)[0][1])
        vals = np.array(vals)
        pl[(sym, w, "P1 year-perm")] = dict(mean=float(vals.mean()), sd=float(vals.std(ddof=1)))
        P(f"| {sym} | {w} | P1 permute log phi within YEAR | {vals.mean():+.4f} (sd {vals.std(ddof=1):.4f}) | "
          f"observed b_phi {main[(sym,w)]['bphi']:+.4f} |")
        # P1b: within (year x hour) - the degenerate version, for comparison
        vals2 = []
        cell = yr * 24 + hr
        u, ci = np.unique(cell, return_inverse=True)
        order = np.argsort(ci, kind="stable"); cs = ci[order]
        bnd = np.flatnonzero(np.r_[True, cs[1:] != cs[:-1]]); lens = np.diff(np.r_[bnd, len(cs)])
        for _ in range(40):
            perm = np.empty_like(LPH)
            for s, L in zip(bnd, lens):
                ii = order[s:s + L]; perm[ii] = LPH[ii[rng.permutation(L)]]
            LV = LA + LPH
            Xp = np.column_stack([LV - perm, perm, LP])
            vals2.append(ols_full(Y, Xp)[0][1])
        vals2 = np.array(vals2)
        pl[(sym, w, "P1b yrxhr-perm")] = dict(mean=float(vals2.mean()), sd=float(vals2.std(ddof=1)))
        P(f"| {sym} | {w} | P1b permute within (year x hour) | {vals2.mean():+.4f} (sd {vals2.std(ddof=1):.4f}) | "
          f"degenerate-null check (cycle101 cand.303) |")
        # P2: positive control, inject gamma* = -0.30
        Yinj = Y - 0.30 * LPH
        Xi = np.column_stack([LA, LPH, LP])
        binj = ols_full(Yinj, Xi)[0]
        pl[(sym, w, "P2 inject")] = dict(bphi=float(binj[1]))
        P(f"| {sym} | {w} | P2 inject gamma*=-0.30 | {binj[1]:+.4f} | expect {main[(sym,w)]['bphi']-0.30:+.4f} |")
        # A1: shorter Y window
        ma = m & d["ok_a1"]
        Xa = np.column_stack([d["LA"][ma], d["LPH"][ma], d["LP"][ma]])
        ba = ols_full(d["Y_A1"][ma], Xa)[0]
        pl[(sym, w, "A1 shortY")] = dict(bA=float(ba[0]), bphi=float(ba[1]))
        P(f"| {sym} | {w} | A1 Y=range[t-84,t-15] | {ba[1]:+.4f} | bA {ba[0]:+.4f}; ratio {abs(ba[1])/abs(ba[0]):.3f} |")
P("")
P(f"t={time.time()-T0:.1f}s")
P("")

# ---------------- SECTION 5: DATA_MAP descriptive (H102-D) ----------------
P("## 5. DATA_MAP row (H102-D): index M5 activity rate, 2018+ only")
P("")
P("| market | year | all bars | US cash (UTC14-20, wd) | night (wd) |")
P("|---|---|---|---|---|")
for sym in ("US500", "US100"):
    for y, v in sorted(MK[sym]["prof"].items()):
        P(f"| {sym} | {y} | {v['all']:.3f} | {v['cash']:.3f} | {v['night']:.3f} |")
P("")
P("UTC hour profile (2018+, weekdays), activity rate:")
P("")
P("| market | " + " | ".join(f"h{h:02d}" for h in range(24)) + " |")
P("|---" * 25 + "|")
for sym in ("US500", "US100"):
    P(f"| {sym} | " + " | ".join(f"{MK[sym]['hr_prof_2018p'][h]:.2f}" for h in range(24)) + " |")
P("")

# ---------------- SECTION 6: verdict ----------------
P("## 6. Verdict against the pre-registered rules")
P("")
P(f"- Identification gate: **{'PASS' if gate_ok else 'FAIL'}**")
ratios = {k: v["ratio"] for k, v in main.items()}
a_ok = all(r < 0.25 for r in ratios.values())
gam_ok = all((main[k]["lo"] - main[k]["bA"]) * (main[k]["hi"] - main[k]["bA"]) < 0 for k in main)
P(f"- H102-A (geometry rides A only; |b_phi| 95% upper < 0.25*bA in ALL 4 cells): "
  f"**{'SUPPORTED' if a_ok else 'NOT SUPPORTED'}**  ratios = "
  + ", ".join(f"{k[0]}/{k[1]}={v:.3f}" for k, v in ratios.items()))
P(f"- H102-B (clock vol sufficient; gamma CI contains 0 i.e. b_phi CI contains bA in all cells): "
  f"**{'SUPPORTED' if gam_ok else 'NOT SUPPORTED'}**")
mv = [att[k]["move"] for k in att if k[2] == "S3 hourFE"]
P(f"- Session-alias diagnostic (move of b_phi toward bA under hour FE): "
  + ", ".join(f"{k[0]}/{k[1]}={att[k]['move']:+.2f}" for k in att if k[2] == "S3 hourFE")
  + f"  => {'ACTIVITY IS A SESSION ALIAS' if np.nanmean(mv) >= 0.5 else 'not a pure session alias'}")
P("")
P(f"total runtime {time.time()-T0:.1f}s")

# ---------------- write ----------------
def jk(d): return {f"{k[0]}|{k[1]}" + (f"|{k[2]}" if len(k) > 2 else ""): v for k, v in d.items()}
res = dict(
    meta=dict(step=STEP, w_atr=W_ATR, w_y=W_Y, gap=GAP, w_y_a1=W_Y_A1, B_main=B_MAIN, B_fe=B_FE,
              runtime_s=round(time.time() - T0, 1), windows={k: list(v) for k, v in WIN.items()}),
    n=dict((s, int(len(MK[s]["Y"]))) for s in MK),
    identification=jk(conc), cash_identification=jk(cashid),
    main=jk(main), attack=jk(att), placebo=jk(pl),
    gate_pass=bool(gate_ok), H102A=bool(a_ok), H102B=bool(gam_ok),
    activity_profile={s: {str(y): v for y, v in MK[s]["prof"].items()} for s in MK},
    hour_profile_2018p={s: MK[s]["hr_prof_2018p"] for s in MK},
)
json.dump(res, open(os.path.join(D, "c102_index_subordination.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c102_index_subordination_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c102_index_subordination_result.md / .json")
