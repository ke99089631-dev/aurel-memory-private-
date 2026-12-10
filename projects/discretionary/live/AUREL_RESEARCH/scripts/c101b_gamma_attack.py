# -*- coding: utf-8 -*-
"""
c101b - attack gamma (the log-phi loading) found in c101.
Concerns: (1) 96% of setups have phi=1, so gamma is estimated off 777 rows, a few with huge
leverage (n_act=1..3 -> log phi = -2.64..-1.54); (2) phi<1 may be concentrated in the thin
JST hour around the daily feed break, so gamma could be 'setups near the break' not 'activity';
(3) the prereg placebo P1 passed by a hair (|gamma_P1| = 0.43-0.49 x |gamma|).
Read-only, no new scan, reuses the same two existing caches as c101.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(101002)
B = 400
out = []
def P(s=""):
    out.append(str(s)); print(s)

def ols(Y, X):
    A = np.column_stack([np.ones(len(Y))] + [X[:, j] for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(A, Y, rcond=None)
    return b

class DayBoot:
    def __init__(self, days):
        o = np.argsort(days, kind="stable"); self.order = o
        d = days[o]; chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(d)]); self.nd = len(chg)
    def draw(self):
        pick = rng.integers(0, self.nd, self.nd)
        L = self.lens[pick]; tot = int(L.sum())
        off = np.r_[0, np.cumsum(L)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, L) + np.repeat(self.starts[pick], L)]

def fit(Yw, Xw, dw, which):
    b = ols(Yw, Xw); db = DayBoot(dw)
    v = np.empty(B); v[:] = np.nan
    for k in range(B):
        idx = db.draw()
        try: v[k] = ols(Yw[idx], Xw[idx])[which]
        except Exception: pass
    v = v[np.isfinite(v)]
    if len(v) < 10: return b[which], np.nan, np.nan, np.nan
    return b[which], float(np.std(v, ddof=1)), float(np.quantile(v, .025)), float(np.quantile(v, .975))

# ---------- rebuild (same code path as c101) ----------
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
bts = z["ts"].astype(np.int64); bh, bl, bc = z["high"], z["low"], z["close"]
pc = np.empty_like(bc); pc[0] = bc[0]; pc[1:] = bc[:-1]
tr = np.maximum(bh - bl, np.maximum(np.abs(bh - pc), np.abs(bl - pc)))
act = (tr > 0).astype(np.float64)
def roll(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r
s14, n14 = roll(tr, 14), roll(act, 14)

cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD]); yr = np.array([int(t["year"]) for t in TRD])
jh = np.array([int(t["jh"]) for t in TRD]); hold = np.array([int(t["hold"]) for t in TRD])
Rr = np.array([float(t["R"]) for t in TRD])
ii = np.clip(np.searchsorted(bts, cts, side="left") - 1, 0, None)
price = bc[ii]; ATR = s14[ii] / 14.0; NACT = n14[ii]; PHI = NACT / 14.0
ok = np.isfinite(ATR) & (ATR > 0) & (PHI > 0) & (price > 0)
cts, risk, yr, jh, hold, Rr, price, ATR, NACT, PHI = (a[ok] for a in
    (cts, risk, yr, jh, hold, Rr, price, ATR, NACT, PHI))
day = cts // 86400
Y = np.log(risk / price); LA = np.log(ATR); LP = np.log(price); LPH = np.log(PHI)
AMP = ATR / PHI; LAMP = np.log(AMP)
IS, OOS, ALL = yr <= 2017, yr >= 2018, np.ones(len(yr), bool)
WN = (("IS 2010-2017", IS), ("OOS 2018-26H1", OOS), ("ALL 16y", ALL))

P("# c101b - attacking gamma (the log-phi loading)")
P("")
P("## A - where do the phi<1 setups live? (composition, before any coefficient)")
P("")
thin = PHI < 1
P("n = %d ; phi<1: %d (%.2f%%)" % (len(Y), thin.sum(), 100 * thin.mean()))
P("")
P("| JST hour | n total | n(phi<1) | share phi<1 | median n_act | share of all phi<1 |")
P("|---|---|---|---|---|---|")
for h in range(24):
    m = jh == h
    if m.sum() == 0: continue
    t = thin & m
    if t.sum() == 0: continue
    P("| %d | %d | %d | %.3f | %.1f | %.3f |" % (h, m.sum(), t.sum(), t.mean(),
      np.median(NACT[t]) if t.sum() else np.nan, t.sum() / thin.sum()))
P("")
hi_lev = NACT <= 4
P("extreme leverage rows (n_act <= 4): %d (%.2f%% of all, %.1f%% of phi<1); their |log phi| mean %.3f"
  % (hi_lev.sum(), 100 * hi_lev.mean(), 100 * hi_lev.sum() / thin.sum(), np.abs(LPH[hi_lev]).mean()))
P("sum of (log phi)^2 contributed by n_act<=4: %.1f%% of total" %
  (100 * (LPH[hi_lev] ** 2).sum() / (LPH ** 2).sum()))
P("")

# ---------- B: robustness grid on gamma ----------
P("## B - gamma under 7 attacks (all: Y ~ eta*logATR + gamma*X_phi + b2*logprice)")
P("")
P("| attack | window | n | gamma | boot se | 95% CI | z |")
P("|---|---|---|---|---|---|---|")
rows = {}
def row(tag, nm, m, xphi, cols_extra=()):
    Xw = np.column_stack([LA[m], xphi[m], LP[m]] + [c[m] for c in cols_extra])
    g, se, lo, hi = fit(Y[m], Xw, day[m], 2)
    rows[(tag, nm)] = (g, se, lo, hi, int(m.sum()))
    P("| %s | %s | %d | %+.4f | %.4f | [%+.4f, %+.4f] | %+.2f |" %
      (tag, nm, m.sum(), g, se, lo, hi, g / se if se and se > 0 else np.nan))

for nm, w in WN: row("A0 baseline (c101 S1)", nm, w, LPH)
for nm, w in WN: row("A1 drop n_act<=4", nm, w & ~hi_lev, LPH)
for nm, w in WN: row("A2 drop n_act<=8", nm, w & (NACT > 8), LPH)
w5 = np.clip(LPH, np.quantile(LPH[LPH < 0], 0.05) if (LPH < 0).any() else -1, 0)
for nm, w in WN: row("A3 winsor log phi at p5 of negatives", nm, w, w5)
bin_ = (PHI < 1).astype(float)
for nm, w in WN: row("A4 binary 1{phi<1} (not log)", nm, w, bin_)
thin_h = np.isin(jh, [5, 6, 7])
for nm, w in WN: row("A5 drop JST hours 5-7 (feed break)", nm, w & ~thin_h, LPH)
for nm, w in WN: row("A6 only JST hours 5-7", nm, w & thin_h, LPH)
P("")
P("A7 = beta_phi itself (the economically meaningful null: does the walls' width load on phi at all?)")
P("")
P("| window | n | beta_A | beta_phi | boot se(beta_phi) | 95% CI | |beta_phi| 95% upper |")
P("|---|---|---|---|---|---|---|")
for nm, w in WN:
    Xw = np.column_stack([LAMP[w], LPH[w], LP[w]])
    bA = ols(Y[w], Xw)[1]
    bp, se, lo, hi = fit(Y[w], Xw, day[w], 2)
    P("| %s | %d | %+.4f | **%+.4f** | %.4f | [%+.4f, %+.4f] | %.4f |" %
      (nm, w.sum(), bA, bp, se, lo, hi, max(abs(lo), abs(hi))))
P("")

# ---------- C: placebo, properly centred ----------
P("## C - the placebo is DEGENERATE: centre gamma on it")
P("")
P("P1 permutes log phi inside (year x JST hour). But phi<1 is concentrated in a few hours,")
P("so permutation inside those cells barely moves the values -> P1 keeps the cell-level loading")
P("and only destroys the WITHIN-cell placement. Report the centred estimate explicitly.")
P("")
cell = yr * 100 + jh
P("| window | gamma | gamma_P1 (mean of 20 permutations) | sd over perms | centred gamma - gamma_P1 |")
P("|---|---|---|---|---|")
for nm, w in WN:
    gs = []
    for _ in range(20):
        lp = LPH.copy()
        for cv in np.unique(cell[w]):
            s = np.flatnonzero((cell == cv) & w)
            if len(s) > 1: lp[s] = LPH[rng.permutation(s)]
        gs.append(ols(Y[w], np.column_stack([LA[w], lp[w], LP[w]]))[2])
    gs = np.array(gs)
    g0 = rows[("A0 baseline (c101 S1)", nm)][0]
    P("| %s | %+.4f | %+.4f | %.4f | **%+.4f** |" % (nm, g0, gs.mean(), gs.std(ddof=1), g0 - gs.mean()))
P("")
P("stronger placebo (destroys the hour concentration too): permute log phi inside YEAR only")
P("")
P("| window | gamma_P3 (year-only permutation, mean of 20) | sd |")
P("|---|---|---|")
for nm, w in WN:
    gs = []
    for _ in range(20):
        lp = LPH.copy()
        for cv in np.unique(yr[w]):
            s = np.flatnonzero((yr == cv) & w)
            if len(s) > 1: lp[s] = LPH[rng.permutation(s)]
        gs.append(ols(Y[w], np.column_stack([LA[w], lp[w], LP[w]]))[2])
    gs = np.array(gs)
    P("| %s | %+.4f | %.4f |" % (nm, gs.mean(), gs.std(ddof=1)))
P("")

# ---------- D: does it matter at the operating point? ----------
P("## D - does the correction change anything where the engine actually lives?")
P("")
P("for phi == 1, A == ATR14 exactly, so the corrected instrument equals the old one.")
P("| window | share phi==1 | median |log phi| over phi<1 | implied log-relw correction at median phi<1 |")
P("|---|---|---|---|")
for nm, w in WN:
    t = w & thin
    g0 = rows[("A0 baseline (c101 S1)", nm)][0]
    mlp = np.median(LPH[t]) if t.sum() else np.nan
    P("| %s | %.4f | %.4f | %+.4f log (= %+.1f%% in relw) |" %
      (nm, (w & ~thin).sum() / w.sum(), abs(mlp), g0 * mlp, 100 * (np.exp(g0 * mlp) - 1)))
P("")
P("## E - sanity: is this only about stop width, or does R/hold also live in activity time?")
P("")
P("| outcome | window | n | coef on log phi (ATR + price controlled) | se | 95% CI |")
P("|---|---|---|---|---|---|")
for lab, yv in (("log hold_bars", np.log(np.maximum(hold, 1).astype(float))), ("R", Rr)):
    for nm, w in WN:
        Xw = np.column_stack([LA[w], LPH[w], LP[w]])
        g, se, lo, hi = fit(yv[w], Xw, day[w], 2)
        P("| %s | %s | %d | %+.4f | %.4f | [%+.4f, %+.4f] |" % (lab, nm, w.sum(), g, se, lo, hi))
P("")
P("elapsed %.1f s" % (time.time() - T0))
open(os.path.join(D, "c101b_gamma_attack_result.md"), "w", encoding="utf-8").write("\n".join(out))
json.dump({"%s|%s" % k: dict(gamma=v[0], se=v[1], lo=v[2], hi=v[3], n=v[4]) for k, v in rows.items()},
          open(os.path.join(D, "c101b_gamma_attack.json"), "w"), indent=1)
print("written: data/c101b_gamma_attack_result.md + .json")
