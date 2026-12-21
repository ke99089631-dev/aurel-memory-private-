# -*- coding: utf-8 -*-
"""rf126c — confirm/limit the two blows:
  (a) is the C2 'instrument' just the LAGGED TARGET? (contemporaneous identity + encompassing)
  (b) is my own T4a fold-median break criterion fair, or is it just low power?
Read-only; existing caches only."""
import json, os, time
import numpy as np
import rf126_common as C

T0 = time.time(); log = []
def P(*a):
    s = " ".join(str(x) for x in a); log.append(s); print(s, flush=True)

S = np.load(os.path.join(C.ROOT, "data", "rf126_series.npy"), allow_pickle=True).item()
qs = S["qs"]; m_mfe = S["m_mfe"]; hit15 = S["hit15"]; hit20 = S["hit20"]
m_psi = S["m_psi"]; h_psi = S["h_psi"]; tau_q = S["tau_q"]
cons = qs[1:] == qs[:-1] + 1; kk = qs[1:][cons]
x = m_mfe[:-1][cons]; y = hit15[1:][cons]; ylag = hit15[:-1][cons]
oos = kk >= C.OOS_K
rng = np.random.default_rng(777)

P("=== A  is the 'instrument' anything other than the lagged target? ===")
for nm, a, b in (("mean max(mfe)  vs  P(mfe>=1.5)  SAME quarter", m_mfe, hit15),
                 ("mean max(mfe)  vs  P(mfe>=2.0)  SAME quarter", m_mfe, hit20),
                 ("mean psi       vs  P(psi>=T)    SAME quarter", m_psi, h_psi)):
    r = C.spearman(a, b); P("  rho(%s) = %+.4f (p=%.3g, n=%d)" % (nm, r, C.sp_p(r, len(qs)), len(qs)))
P("  -> the C2 'prev-quarter instrument' and the 'target' are the same quarterly statistic.")

P("\n=== B  encompassing: rank-OLS  y ~ x(lagged inst) + ylag(lagged target) ===")
def rz(v):
    r = C.rankdata(v); return (r - r.mean()) / r.std()
def enc(sel, label):
    X1 = np.column_stack([np.ones(sel.sum()), rz(x[sel])])
    X2 = np.column_stack([np.ones(sel.sum()), rz(ylag[sel])])
    X3 = np.column_stack([np.ones(sel.sum()), rz(x[sel]), rz(ylag[sel])])
    Y = rz(y[sel])
    def r2(M):
        b, *_ = np.linalg.lstsq(M, Y, rcond=None); e = Y - M @ b
        return 1 - (e * e).sum() / (Y * Y).sum(), b
    r2x, _ = r2(X1); r2y, _ = r2(X2); r2b, bb = r2(X3)
    P("  %-6s n=%2d  R2(inst only)=%.3f  R2(target lag only)=%.3f  R2(both)=%.3f"
      % (label, sel.sum(), r2x, r2y, r2b))
    P("         incremental R2 of INST over target-lag = %+.4f | of target-lag over INST = %+.4f"
      % (r2b - r2y, r2b - r2x))
    P("         betas: inst=%+.3f  target_lag=%+.3f" % (bb[1], bb[2]))
    return dict(n=int(sel.sum()), r2_inst=r2x, r2_tgtlag=r2y, r2_both=r2b,
                inc_inst=r2b - r2y, inc_tgtlag=r2b - r2x, beta_inst=bb[1], beta_tgtlag=bb[2])
E = dict(all=enc(np.ones(len(kk), bool), "all"), OOS=enc(oos, "OOS"), IS=enc(~oos, "IS"))

P("\n=== C  does the sigma-unit (floor-free) version ALSO collapse against its own lag? ===")
xp = m_psi[:-1][cons]; yp = h_psi[1:][cons]; yplag = h_psi[:-1][cons]
g = np.isfinite(xp) & np.isfinite(yp) & np.isfinite(yplag)
def pcorr(a, b, c):
    ra, rb, rc = C.rankdata(a), C.rankdata(b), C.rankdata(c)
    def rr(u, v):
        u = u - u.mean(); v = v - v.mean(); return (u * v).sum() / np.sqrt((u * u).sum() * (v * v).sum())
    rab, rac, rbc = rr(ra, rb), rr(ra, rc), rr(rb, rc)
    return float((rab - rac * rbc) / np.sqrt(max(1e-12, (1 - rac ** 2) * (1 - rbc ** 2))))
for nm, sel in (("all", g), ("OOS", g & oos)):
    r = C.spearman(xp[sel], yp[sel]); pc = pcorr(xp[sel], yp[sel], yplag[sel])
    P("  psi C2 %-4s rho=%+.3f (p=%.4f, n=%d)  |  partial vs own lag = %+.3f (p=%.4f)"
      % (nm, r, C.sp_p(r, int(sel.sum())), sel.sum(), pc, C.sp_p(pc, int(sel.sum()) - 1)))
PSI = {nm: (C.spearman(xp[s], yp[s]), pcorr(xp[s], yp[s], yplag[s]), int(s.sum()))
       for nm, s in (("all", g), ("OOS", g & oos))}

P("\n=== D  is my own T4a fold-median criterion fair? (power check) ===")
# If the relation were REALLY present at the observed all-sample strength everywhere,
# how often would 5 non-overlapping folds of n=13 give a median <= the observed +0.225?
n = len(kk); folds = np.array_split(np.arange(n), 5)
obs_fold = [C.spearman(x[f], y[f]) for f in folds]
obs_med = float(np.median(obs_fold))
B = 4000; meds = np.empty(B)
for b in range(B):
    idx = rng.integers(0, n, n)              # iid resample of the real pairs: relation present, homogeneous
    xb, yb = x[idx], y[idx]
    meds[b] = np.median([C.spearman(xb[f], yb[f]) for f in folds])
P("  observed fold rho = %s  median=%+.3f" % (["%+.3f" % v for v in obs_fold], obs_med))
P("  iid-resample null (relation present & HOMOGENEOUS, B=%d): fold-median mean=%+.3f sd=%.3f p05=%+.3f"
  % (B, meds.mean(), meds.std(), np.quantile(meds, .05)))
P("  P(fold-median <= observed %.3f | homogeneous relation) = %.4f" % (obs_med, float((meds <= obs_med).mean())))
P("  -> %s" % ("fold collapse is NOT explained by low power: the relation is time-INHOMOGENEOUS"
             if float((meds <= obs_med).mean()) < 0.05 else
             "fold collapse IS within what low power alone can produce; T4a is weak evidence on its own"))

# same power check for T2c (residualised) and for the OOS-drop-2025/26 subset
P("\n=== E  how much of the OOS result is the last 6 quarters? ===")
for nm, sel in (("OOS full", oos), ("OOS w/o 2025-26", oos & (kk < 2025 * 4))):
    r = C.spearman(x[sel], y[sel]); pc = pcorr(x[sel], y[sel], ylag[sel])
    P("  %-16s rho=%+.3f (n=%d)  partial vs target-lag=%+.3f" % (nm, r, sel.sum(), pc))
P("  floor-bound share phi: 2010-2024 mean=%.3f  2025-26 mean=%.3f"
  % (np.nanmean(S["phi_q"][qs < 2025 * 4]), np.nanmean(S["phi_q"][qs >= 2025 * 4])))

out = dict(A=dict(rho_same_q_mfe_hit15=C.spearman(m_mfe, hit15),
                  rho_same_q_mfe_hit20=C.spearman(m_mfe, hit20),
                  rho_same_q_psi=C.spearman(m_psi, h_psi)),
           B=E, C_psi=PSI,
           D=dict(obs_folds=[float(v) for v in obs_fold], obs_median=obs_med,
                  null_mean=float(meds.mean()), null_sd=float(meds.std()),
                  null_p05=float(np.quantile(meds, .05)),
                  p_power=float((meds <= obs_med).mean())),
           runtime_s=time.time() - T0)
with open(os.path.join(C.ROOT, "data", "rf126c_tautology_power.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=float)
with open(os.path.join(C.ROOT, "data", "rf126c_log.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(log))
P("\nDONE t=%.1fs" % (time.time() - T0))
