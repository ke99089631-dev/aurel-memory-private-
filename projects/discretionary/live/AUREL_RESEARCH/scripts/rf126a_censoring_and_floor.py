# -*- coding: utf-8 -*-
"""rf126a — attack cycle126 C2 on two structural grounds the cycle never checked:
   T1 the mfe path is CENSORED at 49 samples (hold up to 288)
   T2 the SL has a hard floor (MIN_SL_W=3.0) -> mfe_R carries a price-scale drift
       (= cycle126 §5's "most severe refutation", which it deferred to a cache that is NOT needed:
        per-trade `risk` is already in the frozen path cache)
Read-only; existing caches only; writes only under AUREL_RESEARCH/data.
"""
import json, os, time
import numpy as np
import rf126_common as C

T0 = time.time(); log = []
def P(*a):
    s = " ".join(str(x) for x in a); log.append(s); print(s, flush=True)

D = C.load_trades()
q, qs = D["q"], None
qs = C.quarters(q)
mx, risk, hold, mlen, et = D["mx"], D["risk"], D["hold"], D["mlen"], D["et"]
P("ntr=%d  nq=%d  %s..%s  frozen=%s" % (len(mx), len(qs), C.qlabel(qs[0]), C.qlabel(qs[-1]), D["frozen"]))

# ---------- baseline replication of c126c C2 ----------
m_mfe = C.qmean(mx, q, qs)
hit15 = C.qfrac(mx, q, qs, 1.5)
hit20 = C.qfrac(mx, q, qs, 2.0)
base15 = C.c2(m_mfe, hit15, qs); base20 = C.c2(m_mfe, hit20, qs)
P("\n=== BASELINE (replicate c126c) ===")
P("  P(mfe>=1.5) <- prevQ mean max(mfe): %s %s %s" % (C.fmt(base15, "all"), C.fmt(base15, "IS"), C.fmt(base15, "OOS")))
P("  P(mfe>=2.0) <- prevQ mean max(mfe): %s %s %s" % (C.fmt(base20, "all"), C.fmt(base20, "IS"), C.fmt(base20, "OOS")))

# ================= T1: CENSORING =================
P("\n=== T1  censoring of the mfe path (len(mfe) capped at 49; hold up to 288) ===")
cens = (mlen != hold + 1)
P("  censored share overall = %.4f ; max len = %d ; hold max = %d" % (cens.mean(), mlen.max(), hold.max()))
tau_q = C.qmean(cens.astype(float), q, qs)

# T1a: is the censoring share itself a persistent quarterly 'regime'?
def rxx3(vals, thr=None):
    out = []
    for mode in ("day", "dayblk", "index"):
        a1, a2 = [], []
        for k in qs:
            m = np.where(q == k)[0]
            if mode == "day": g = (D["day"][m] % 2) == 0
            elif mode == "dayblk": g = ((D["day"][m] // 5) % 2) == 0
            else: g = (np.arange(len(m)) % 2) == 0
            if g.sum() < 8 or (~g).sum() < 8: continue
            if thr is None:
                a1.append(vals[m][g].mean()); a2.append(vals[m][~g].mean())
            else:
                a1.append((vals[m][g] >= thr).mean()); a2.append((vals[m][~g] >= thr).mean())
        out.append(C.sb(C.spearman(a1, a2)))
    return out

r_tau = rxx3(cens.astype(float))
consq = qs[1:] == qs[:-1] + 1
a_tau = C.spearman(tau_q[:-1][consq], tau_q[1:][consq])
P("  T1a tau_q r_xx (day/5dblk/index) = %.3f/%.3f/%.3f   AR1 = %+.3f" % (r_tau[0], r_tau[1], r_tau[2], a_tau))
P("      rho(tau_q, mean max(mfe)) = %+.3f  (p=%.4g)" % (C.spearman(tau_q, m_mfe), C.sp_p(C.spearman(tau_q, m_mfe), len(qs))))

# T1b: does tau alone reproduce C2?
t1b15 = C.c2(tau_q, hit15, qs)
P("  T1b  P(mfe>=1.5) <- prevQ tau_q ALONE: %s %s %s" % (C.fmt(t1b15, "all"), C.fmt(t1b15, "IS"), C.fmt(t1b15, "OOS")))

# T1c(i): uncensored trades only
unc = ~cens
m_unc = C.qmean(mx, q, qs, mask=unc); h_unc = C.qfrac(mx, q, qs, 1.5, mask=unc)
t1ci = C.c2(m_unc, h_unc, qs)
P("  T1c(i)  uncensored-only (n=%d, %.1f%%): %s %s %s"
  % (unc.sum(), 100 * unc.mean(), C.fmt(t1ci, "all"), C.fmt(t1ci, "IS"), C.fmt(t1ci, "OOS")))

# T1c(ii) MAIN: uniform K-bar reach for ALL trades (zero censoring heterogeneity)
T1cii = {}
for K in (12, 24, 48):
    v = D["mxK%d" % K]
    mk = C.qmean(v, q, qs); hk = C.qfrac(v, q, qs, 1.5)
    o = C.c2(mk, hk, qs); T1cii["K%d" % K] = {k: o[k] for k in ("all", "IS", "OOS")}
    P("  T1c(ii) uniform K=%2d bars: %s %s %s" % (K, C.fmt(o, "all"), C.fmt(o, "IS"), C.fmt(o, "OOS")))

# ================= T2: SL FLOOR / SCALE =================
P("\n=== T2  SL floor (MIN_SL_W=3.0) and price-scale drift  [cycle126 §5, settled WITHOUT a new scan] ===")
floor = (risk <= 3.0 + 1e-9)
phi_q = C.qmean(floor.astype(float), q, qs)
ts_a, c_a = C.xau_bars()
j = np.searchsorted(ts_a, et, side="right") - 1
px = c_a[np.clip(j, 0, len(c_a) - 1)]
rel = risk / px
rel_q = C.qmean(rel, q, qs)
vol_q, lvl_q = C.quarterly_vol_level(qs)
P("  T2a floor-bound share phi_q: first8=%s ... last8=%s"
  % (np.round(phi_q[:8], 3).tolist(), np.round(phi_q[-8:], 3).tolist()))
P("      median risk/price by quarter: first=%.5f last=%.5f  rho(rel_q, time)=%+.3f"
  % (rel_q[0], rel_q[-1], C.spearman(np.arange(len(qs)), rel_q)))
for nm, v in (("phi_q", phi_q), ("rel_q (risk/price)", rel_q)):
    r = C.spearman(v, m_mfe)
    P("      rho(%s, mean max(mfe)) = %+.3f (p=%.4g)" % (nm, r, C.sp_p(r, len(qs))))

# T2b MAIN: floor-free volatility units
sig, ok = C.entry_sigma(et)
P("  T2b entry sigma mapped for %.2f%% of trades (median sigma=%.3f USD)" % (100 * ok.mean(), np.nanmedian(sig)))
psi = mx * risk / sig                       # reach in units of trailing 1-day price sigma
# quantile-matched threshold so the base rate equals P(mfe_R>=1.5)
base_rate = float((mx >= 1.5).mean())
good = np.isfinite(psi)
T_psi = float(np.quantile(psi[good], 1 - base_rate))
P("      base rate P(mfe_R>=1.5)=%.4f  ->  T_psi=%.4f (quantile-matched)" % (base_rate, T_psi))
m_psi = C.qmean(np.where(good, psi, np.nan), q, qs, mask=good)
h_psi = C.qfrac(np.where(good, psi, -1e9), q, qs, T_psi, mask=good)
t2b = C.c2(m_psi, h_psi, qs)
P("  T2b  P(psi>=T) <- prevQ mean psi : %s %s %s" % (C.fmt(t2b, "all"), C.fmt(t2b, "IS"), C.fmt(t2b, "OOS")))
# cross forms, to see which side carries it
t2b_x1 = C.c2(m_mfe, h_psi, qs)   # old instrument -> floor-free target
t2b_x2 = C.c2(m_psi, hit15, qs)   # floor-free instrument -> old target
P("       cross: old inst -> psi target : %s | psi inst -> old target : %s"
  % (C.fmt(t2b_x1, "OOS"), C.fmt(t2b_x2, "OOS")))
# AR1 of psi vs raw (cycle126 §1-7 reported +0.619 raw / +0.081 residual)
P("       AR1 mean max(mfe_R) = %+.3f | AR1 mean psi = %+.3f"
  % (C.spearman(m_mfe[:-1][consq], m_mfe[1:][consq]), C.spearman(m_psi[:-1][consq], m_psi[1:][consq])))
P("       R^2 of mean psi ~ log(vol)+log(price) = %.4f   (c126 got 0.8713 for mean max(mfe_R))"
  % C.ols_resid(m_psi, [np.log(vol_q), np.log(lvl_q)])[1])

# T2c: residualise BOTH sides on log(vol)+log(price)
X = [np.log(vol_q), np.log(lvl_q)]
e_inst, r2i, _ = C.ols_resid(m_mfe, X)
e_tgt, r2t, _ = C.ols_resid(hit15, X)
t2c = C.c2(e_inst, e_tgt, qs)
P("  T2c  residualised both sides (R2 inst=%.3f tgt=%.3f): %s %s %s"
  % (r2i, r2t, C.fmt(t2c, "all"), C.fmt(t2c, "IS"), C.fmt(t2c, "OOS")))

out = dict(
    note="rf126a: censoring + SL-floor attack on cycle126 C2", nq=int(len(qs)),
    baseline=dict(hit15={k: base15[k] for k in ("all", "IS", "OOS")},
                  hit20={k: base20[k] for k in ("all", "IS", "OOS")}),
    T1=dict(censored_share=float(cens.mean()), tau_rxx=r_tau, tau_ar1=a_tau,
            rho_tau_mmfe=C.spearman(tau_q, m_mfe),
            T1b={k: t1b15[k] for k in ("all", "IS", "OOS")},
            T1c_i={k: t1ci[k] for k in ("all", "IS", "OOS")}, T1c_ii=T1cii),
    T2=dict(phi_first=float(phi_q[0]), phi_last=float(phi_q[-1]),
            rel_first=float(rel_q[0]), rel_last=float(rel_q[-1]),
            rho_rel_time=C.spearman(np.arange(len(qs)), rel_q),
            rho_phi_mmfe=C.spearman(phi_q, m_mfe), rho_rel_mmfe=C.spearman(rel_q, m_mfe),
            T_psi=T_psi, base_rate=base_rate,
            T2b={k: t2b[k] for k in ("all", "IS", "OOS")},
            T2b_cross_oldinst_psitgt=t2b_x1["OOS"], T2b_cross_psiinst_oldtgt=t2b_x2["OOS"],
            ar1_mmfe=C.spearman(m_mfe[:-1][consq], m_mfe[1:][consq]),
            ar1_mpsi=C.spearman(m_psi[:-1][consq], m_psi[1:][consq]),
            r2_psi_volprice=C.ols_resid(m_psi, X)[1],
            T2c={k: t2c[k] for k in ("all", "IS", "OOS")}),
    runtime_s=time.time() - T0)
np.save(os.path.join(C.ROOT, "data", "rf126_series.npy"),
        dict(qs=qs, m_mfe=m_mfe, hit15=hit15, hit20=hit20, m_psi=m_psi, h_psi=h_psi,
             tau_q=tau_q, phi_q=phi_q, rel_q=rel_q, vol_q=vol_q, lvl_q=lvl_q), allow_pickle=True)
with open(os.path.join(C.ROOT, "data", "rf126a_censoring_floor.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=float)
with open(os.path.join(C.ROOT, "data", "rf126a_log.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(log))
P("\nDONE t=%.1fs" % (time.time() - T0))
