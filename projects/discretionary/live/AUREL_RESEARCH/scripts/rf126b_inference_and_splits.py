# -*- coding: utf-8 -*-
"""rf126b — T3 inference under autocorrelation + multiple testing, T4 split/regime robustness,
T5 placebo, T6 cost doubling, T7 (post-hoc) does the instrument beat the target's OWN persistence.
Read-only; existing caches only."""
import json, os, time
import numpy as np
import rf126_common as C

T0 = time.time(); log = []
def P(*a):
    s = " ".join(str(x) for x in a); log.append(s); print(s, flush=True)

S = np.load(os.path.join(C.ROOT, "data", "rf126_series.npy"), allow_pickle=True).item()
qs = S["qs"]; m_mfe = S["m_mfe"]; hit15 = S["hit15"]; hit20 = S["hit20"]
m_psi = S["m_psi"]; h_psi = S["h_psi"]; vol_q = S["vol_q"]; lvl_q = S["lvl_q"]
cons = qs[1:] == qs[:-1] + 1
kk = qs[1:][cons]
x_all = m_mfe[:-1][cons]; y_all = hit15[1:][cons]
oos = kk >= C.OOS_K
R_OBS_ALL = C.spearman(x_all, y_all); R_OBS_OOS = C.spearman(x_all[oos], y_all[oos])
P("target of attack: C2  all=%+.4f (n=%d)   OOS=%+.4f (n=%d)" % (R_OBS_ALL, len(kk), R_OBS_OOS, oos.sum()))

# ---- contemporaneous sanity: do the two normalisations even agree? ----
P("\n=== T2d (post-hoc) do the R-unit and sigma-unit reach measures agree across quarters? ===")
P("  rho(mean max(mfe_R), mean psi)      = %+.3f (p=%.4g)"
  % (C.spearman(m_mfe, m_psi), C.sp_p(C.spearman(m_mfe, m_psi), len(qs))))
P("  rho(P(mfe_R>=1.5), P(psi>=T_psi))   = %+.3f (p=%.4g)"
  % (C.spearman(hit15, h_psi), C.sp_p(C.spearman(hit15, h_psi), len(qs))))
P("  rho(mean max(mfe_R), log vol)=%+.3f   rho(mean psi, log vol)=%+.3f"
  % (C.spearman(m_mfe, vol_q), C.spearman(m_psi, vol_q)))

# ================= T3 inference =================
P("\n=== T3  inference under autocorrelation ===")
def ar1p(v):
    v = np.asarray(v, float); return C.spearman(v[:-1], v[1:])
r1x, r1y = ar1p(x_all), ar1p(y_all)
r1x_o, r1y_o = ar1p(x_all[oos]), ar1p(y_all[oos])
def neff(n, a, b):
    d = 1 + a * b
    return n * (1 - a * b) / d if d > 0 else np.nan
ne_all, ne_oos = neff(len(kk), r1x, r1y), neff(int(oos.sum()), r1x_o, r1y_o)
P("  T3a AR1: inst=%+.3f target=%+.3f (OOS: %+.3f / %+.3f)" % (r1x, r1y, r1x_o, r1y_o))
P("      n_eff all = %.1f (naive 65) -> p = %.4f   [naive p=%.2g]"
  % (ne_all, C.sp_p(R_OBS_ALL, max(5, int(round(ne_all)))), C.sp_p(R_OBS_ALL, len(kk))))
P("      n_eff OOS = %.1f (naive 30) -> p = %.4f   [naive p=%.2g]"
  % (ne_oos, C.sp_p(R_OBS_OOS, max(5, int(round(ne_oos)))), C.sp_p(R_OBS_OOS, int(oos.sum()))))

rng = np.random.default_rng(20261221)
# T3b-1 circular shift of the instrument (preserves its exact autocorrelation & marginal)
sh_all, sh_oos = [], []
n = len(kk)
for s in range(1, n):
    xs = np.roll(x_all, s)
    sh_all.append(C.spearman(xs, y_all)); sh_oos.append(C.spearman(xs[oos], y_all[oos]))
sh_all = np.array(sh_all); sh_oos = np.array(sh_oos)
p_sh_all = float((sh_all >= R_OBS_ALL).mean()); p_sh_oos = float((sh_oos >= R_OBS_OOS).mean())
P("  T3b-1 circular-shift surrogate (B=%d): all p=%.4f (null p95=%+.3f) | OOS p=%.4f (null p95=%+.3f)"
  % (n - 1, p_sh_all, np.quantile(sh_all, .95), p_sh_oos, np.quantile(sh_oos, .95)))

# T3b-2 AR-matched surrogate instrument: AR(1) gaussian rank-remapped to the real marginal
def ar_surrogate(target_ar, length, B, rng):
    phi = np.clip(target_ar, -0.95, 0.95)
    e = rng.standard_normal((B, length + 200))
    z = np.empty_like(e)
    z[:, 0] = e[:, 0]
    for t in range(1, e.shape[1]):
        z[:, t] = phi * z[:, t - 1] + np.sqrt(1 - phi * phi) * e[:, t]
    return z[:, 200:]
B = 5000
Z = ar_surrogate(r1x, n, B, rng)
xs_sorted = np.sort(x_all)
sur_all = np.empty(B); sur_oos = np.empty(B)
for b in range(B):
    xb = xs_sorted[np.argsort(np.argsort(Z[b]))]     # rank-remap -> identical marginal
    sur_all[b] = C.spearman(xb, y_all); sur_oos[b] = C.spearman(xb[oos], y_all[oos])
p_sur_all = float((sur_all >= R_OBS_ALL).mean()); p_sur_oos = float((sur_oos >= R_OBS_OOS).mean())
P("  T3b-2 AR-matched surrogate (phi=%.2f, B=%d): all p=%.4f (null sd=%.3f p95=%+.3f) | OOS p=%.4f (null sd=%.3f p95=%+.3f)"
  % (r1x, B, p_sur_all, sur_all.std(), np.quantile(sur_all, .95),
     p_sur_oos, sur_oos.std(), np.quantile(sur_oos, .95)))

# moving-block bootstrap CI on OOS rho
L = 5; xo, yo = x_all[oos], y_all[oos]; no = len(xo)
bs = []
for b in range(4000):
    idx = []
    while len(idx) < no:
        s = rng.integers(0, no - L + 1); idx.extend(range(s, s + L))
    idx = np.array(idx[:no])
    bs.append(C.spearman(xo[idx], yo[idx]))
bs = np.array(bs); bs = bs[np.isfinite(bs)]
P("  T3b-3 moving-block bootstrap (L=%d, B=4000) OOS rho 95%% CI = [%+.3f, %+.3f]  frac<=0: %.4f"
  % (L, np.quantile(bs, .025), np.quantile(bs, .975), float((bs <= 0).mean())))

# T3c Holm over the full post-hoc C2 grid (4 targets x 2 instruments x 3 windows = 24)
P("  T3c Holm over the 24 post-hoc C2 cells of c126 §1-8")
d = json.load(open(os.path.join(C.ROOT, "data", "c126c_residual_reach.json")))
cells = []
for tgt, sub in d["C2"].items():
    for inst, w in sub.items():
        for win in ("all", "IS", "OOS"):
            r, p = w[win]
            cells.append((("%s<-%s[%s]" % (tgt, inst, win)), float(r), float(p)))
ps = np.array([c[2] for c in cells]); order = np.argsort(ps); m = len(cells)
adj = np.empty(m); run = 0.0
for i, oi in enumerate(order):
    v = max(run, min(1.0, (m - i) * ps[oi])); adj[oi] = v; run = v
holm = sorted([(cells[i][0], cells[i][1], cells[i][2], adj[i]) for i in range(m)], key=lambda z: z[2])
for nm, r, p, a in holm[:8]:
    P("      %-34s rho=%+.3f raw p=%.2g  Holm p=%.4f %s" % (nm, r, p, a, "OK" if a < 0.05 else "x"))
holm_oos15 = [h for h in holm if h[0].startswith("P(mfe>=1.5)<-prev mean max(mfe)[OOS]")][0]
P("      -> the registered cell P(mfe>=1.5)<-prevQ mean max(mfe)[OOS]: raw p=%.2g Holm p=%.4f  %s"
  % (holm_oos15[2], holm_oos15[3], "survives Holm" if holm_oos15[3] < 0.05 else "FAILS Holm"))

# ================= T4 split / regime robustness =================
P("\n=== T4  split and regime robustness ===")
sw = {}
for yr in range(2014, 2023):
    k0 = yr * 4; sel = kk >= k0
    if sel.sum() < 8: continue
    r = C.spearman(x_all[sel], y_all[sel]); sw[yr] = (r, C.sp_p(r, int(sel.sum())), int(sel.sum()))
    P("  T4a split>=%d : rho=%+.3f (p=%.4f, n=%d)" % (yr, r, sw[yr][1], sw[yr][2]))
folds = np.array_split(np.arange(n), 5)
fr = []
for i, f in enumerate(folds):
    r = C.spearman(x_all[f], y_all[f]); fr.append(r)
    P("  T4a fold%d (%s..%s, n=%d): rho=%+.3f" % (i + 1, C.qlabel(kk[f[0]]), C.qlabel(kk[f[-1]]), len(f), r))
P("  T4a -> fold median=%+.3f  min=%+.3f  n_neg=%d/5" % (np.median(fr), np.min(fr), int((np.array(fr) < 0).sum())))

sub = {}
for nm, sel in (("OOS drop 2020", oos & ~((kk >= 2020 * 4) & (kk < 2021 * 4))),
                ("OOS drop 2025-26", oos & (kk < 2025 * 4)),
                ("OOS 2025-26 only", kk >= 2025 * 4),
                ("OOS drop 2020+2025-26", oos & ~((kk >= 2020 * 4) & (kk < 2021 * 4)) & (kk < 2025 * 4))):
    if sel.sum() < 6: continue
    r = C.spearman(x_all[sel], y_all[sel]); sub[nm] = (r, C.sp_p(r, int(sel.sum())), int(sel.sum()))
    P("  T4b %-24s rho=%+.3f (p=%.4f, n=%d)" % (nm, r, sub[nm][1], sub[nm][2]))
jk = []
for i in range(int(oos.sum())):
    s = np.ones(int(oos.sum()), bool); s[i] = False
    jk.append((C.spearman(xo[s], yo[s]), C.qlabel(kk[oos][i])))
jk.sort()
P("  T4b jackknife OOS: most influential drops -> %s   (full %+.3f)"
  % (", ".join("%s:%+.3f" % (q, r) for r, q in jk[:3]), R_OBS_OOS))
# drop top-3 influential
drop = set(q for _, q in jk[:3])
s3 = np.array([C.qlabel(k) not in drop for k in kk[oos]])
r_jk3 = C.spearman(xo[s3], yo[s3])
P("  T4b drop 3 most influential quarters: rho=%+.3f (n=%d)" % (r_jk3, s3.sum()))

# ================= T5 placebo =================
Bp = 2000; pl = np.empty(Bp)
for b in range(Bp):
    pl[b] = C.spearman(xo, rng.permutation(yo))
P("\n=== T5  placebo (shuffle target within OOS, B=%d): null mean=%+.3f p95=%+.3f -> p=%.4f (positive control)"
  % (Bp, pl.mean(), np.quantile(pl, .95), float((pl >= R_OBS_OOS).mean())))

# ================= T6 cost doubling =================
P("\n=== T6  cost doubling (TRIG_SPREAD 0.22 -> per-trade R cost, threshold raised by 2x) ===")
D = C.load_trades(); q = D["q"]; mx = D["mx"]; risk = D["risk"]
qs2 = C.quarters(q)
assert np.array_equal(qs2, qs)
T6 = {}
for mult, nm in ((0.0, "no cost (base)"), (1.0, "1x cost"), (2.0, "2x cost"), (4.0, "4x cost")):
    thr = 1.5 + mult * (D["frozen"]["TRIG_SPREAD"] / risk)
    hitc = np.full(len(qs), np.nan)
    for i, k in enumerate(qs):
        m = q == k
        if m.sum() >= 8: hitc[i] = (mx[m] >= thr[m]).mean()
    o = C.c2(m_mfe, hitc, qs)
    T6[nm] = {w: o[w] for w in ("all", "IS", "OOS")}
    P("  %-14s median thr=%.3f : %s %s %s"
      % (nm, np.median(thr), C.fmt(o, "all"), C.fmt(o, "IS"), C.fmt(o, "OOS")))

# ================= T7 (post-hoc) beyond the target's own persistence =================
P("\n=== T7 (post-hoc) does the instrument add anything over the target's OWN lag-1? ===")
y_lag = hit15[:-1][cons]
r_yy = C.spearman(y_lag, y_all); r_yy_o = C.spearman(y_lag[oos], y_all[oos])
P("  target self-AR1: all=%+.3f  OOS=%+.3f   (vs instrument all=%+.3f OOS=%+.3f)"
  % (r_yy, r_yy_o, R_OBS_ALL, R_OBS_OOS))
def pcorr(a, b, c):
    ra, rb, rc = C.rankdata(a), C.rankdata(b), C.rankdata(c)
    def rr(u, v):
        u = u - u.mean(); v = v - v.mean(); return (u * v).sum() / np.sqrt((u * u).sum() * (v * v).sum())
    rab, rac, rbc = rr(ra, rb), rr(ra, rc), rr(rb, rc)
    return (rab - rac * rbc) / np.sqrt(max(1e-12, (1 - rac ** 2) * (1 - rbc ** 2)))
pc_all = pcorr(x_all, y_all, y_lag); pc_oos = pcorr(x_all[oos], y_all[oos], y_lag[oos])
P("  partial rho(inst, target | target_lag1): all=%+.3f (p=%.4f)  OOS=%+.3f (p=%.4f)"
  % (pc_all, C.sp_p(pc_all, len(kk) - 1), pc_oos, C.sp_p(pc_oos, int(oos.sum()) - 1)))
pc2_all = pcorr(x_all, y_all, np.log(vol_q[:-1][cons]))
pc2_oos = pcorr(x_all[oos], y_all[oos], np.log(vol_q[:-1][cons])[oos])
P("  partial rho(inst, target | prevQ log vol): all=%+.3f (p=%.4f)  OOS=%+.3f (p=%.4f)"
  % (pc2_all, C.sp_p(pc2_all, len(kk) - 1), pc2_oos, C.sp_p(pc2_oos, int(oos.sum()) - 1)))

out = dict(obs=dict(all=R_OBS_ALL, OOS=R_OBS_OOS, n_all=len(kk), n_oos=int(oos.sum())),
           T2d=dict(rho_mmfe_mpsi=C.spearman(m_mfe, m_psi), rho_hit_hpsi=C.spearman(hit15, h_psi),
                    rho_mmfe_vol=C.spearman(m_mfe, vol_q), rho_mpsi_vol=C.spearman(m_psi, vol_q)),
           T3=dict(ar1_inst=r1x, ar1_tgt=r1y, ar1_inst_oos=r1x_o, ar1_tgt_oos=r1y_o,
                   n_eff_all=ne_all, n_eff_oos=ne_oos,
                   p_neff_all=C.sp_p(R_OBS_ALL, max(5, int(round(ne_all)))),
                   p_neff_oos=C.sp_p(R_OBS_OOS, max(5, int(round(ne_oos)))),
                   p_shift_all=p_sh_all, p_shift_oos=p_sh_oos,
                   p_surr_all=p_sur_all, p_surr_oos=p_sur_oos,
                   surr_sd_oos=float(sur_oos.std()), surr_p95_oos=float(np.quantile(sur_oos, .95)),
                   block_ci=[float(np.quantile(bs, .025)), float(np.quantile(bs, .975))],
                   holm_registered_cell=dict(raw_p=holm_oos15[2], holm_p=holm_oos15[3]),
                   holm_table=[(h[0], h[1], h[2], h[3]) for h in holm]),
           T4=dict(split_sweep=sw, folds=[float(v) for v in fr], fold_median=float(np.median(fr)),
                   subsets=sub, jackknife_worst=[(float(r), s) for r, s in jk[:3]], drop3=float(r_jk3)),
           T5=dict(placebo_p=float((pl >= R_OBS_OOS).mean()), p95=float(np.quantile(pl, .95))),
           T6=T6,
           T7=dict(target_ar1_all=r_yy, target_ar1_oos=r_yy_o, partial_vs_targetlag=[pc_all, pc_oos],
                   partial_vs_prevvol=[pc2_all, pc2_oos]),
           runtime_s=time.time() - T0)
with open(os.path.join(C.ROOT, "data", "rf126b_inference_splits.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=float)
with open(os.path.join(C.ROOT, "data", "rf126b_log.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(log))
P("\nDONE t=%.1fs" % (time.time() - T0))
