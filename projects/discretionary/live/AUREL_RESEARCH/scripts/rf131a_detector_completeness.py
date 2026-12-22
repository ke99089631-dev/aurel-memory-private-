# -*- coding: utf-8 -*-
"""rf131 / REFUTATION of cycle131.

c131 sec.4 claims the UPPER break-even detector is "strictly equivalent to a bar-provable
breach of entry (no excess, no deficit)" and that "the post-trigger detector has not one
provable defect", citing the A0 identity audit (0/1,776 misses).

This script attacks that with code:
  T1  A0's miss count is an algebraic constant (zero power) -> placebos + positive control
  T2  calibrate the INVISIBLE channel from the cache's own bar geometry (D0 = cl[0]+mae[0])
  T3  CAL estimator: fill UPPER..LOOSE with a probability, not a convention
  T4  symmetric control on rule B (extremum family) - blind-bar count is deductively 0?
  T5  censoring correction for rule E - the side c131 says it never touched

PRE-REGISTERED in data/rf131_prereg.md.  READ-ONLY.  No orders.  No MT5.  No new scan.
"""
import json, os, time
import numpy as np
import rf130_common as C

T0 = time.time()
L = []
def say(s):
    print(s); L.append(s)

d = C.load()
n = d["n"]
R, risk, year, exitr, fp = d["R"], d["risk"], d["year"], d["exit_reason"], d["full_path"]
hold, plen = d["hold"], d["plen"]
MFE, MAE, CL = C.paths(d["tr"])
b_SL = np.array([C.first_cross(m, 1.0) for m in MAE], np.int64)
WIN = (("IS", d["m_is"]), ("OOS", d["m_oos"]), ("RECENT", d["m_rec"]))
EPS = 1e-12
res = {"prereg": "data/rf131_prereg.md", "target": "cycle131 sec.4 / sec.6 / sec.9"}

say(f"[load] n={n}  IS/OOS/RECENT={int(d['m_is'].sum())}/{int(d['m_oos'].sum())}/"
    f"{int(d['m_rec'].sum())}  full_path={fp.mean():.4f}  t={time.time()-T0:.1f}s")


# ================================================================ rule E (c131 replication)
def rule_E(X, mode, mfeL=MFE, maeL=MAE, clL=CL, bsl=b_SL, eps_cl=0.0):
    """UPPER = c131/rf130 A6.  LOWER = c131's trigger-bar convention.
    eps_cl: fire when cl[j] <= eps_cl (eps_cl=0 -> UPPER exactly)."""
    N = len(mfeL)
    re_ = R[:N].copy()
    changed = np.zeros(N, bool); trig = np.zeros(N, bool)
    mae_k = np.full(N, np.nan); hit_bar = np.full(N, -1, np.int64)
    kk = np.full(N, -1, np.int64)
    for i in range(N):
        mfe, mae, cl = mfeL[i], maeL[i], clL[i]
        k = C.first_cross(mfe, X)
        if k >= len(mfe) or bsl[i] <= k:
            continue
        trig[i] = True; mae_k[i] = mae[k]; kk[i] = k
        hit = -1
        if mode == "LOWER":
            prev = mae[k - 1] if k > 0 else 0.0
            if mae[k] > prev + EPS:
                hit = k
        if hit < 0:
            base = mae[k]
            for j in range(k + 1, len(cl)):
                cond = (cl[j] <= eps_cl) or (mae[j] > base + EPS)
                if cond:
                    hit = j; break
        if hit >= 0:
            re_[i] = 0.0; changed[i] = True; hit_bar[i] = hit
    return re_, changed, trig, mae_k, hit_bar, kk


def rule_B(T, tie="SL"):
    b_TP = np.array([C.first_cross(m, T) for m in MFE], np.int64)
    rb = R.copy()
    if tie == "SL":
        hit_tp = (b_TP < b_SL) & (b_TP < C.INF); hit_sl = (b_SL <= b_TP) & (b_SL < C.INF)
    else:
        hit_tp = (b_TP <= b_SL) & (b_TP < C.INF); hit_sl = (b_SL < b_TP) & (b_SL < C.INF)
    rb[hit_tp] = T; rb[hit_sl] = -1.0
    return rb, (hit_tp | hit_sl), b_TP


def report(D, label, win=("IS", "OOS", "RECENT"), boot=True):
    row = {lbl: float(D[m].mean()) for lbl, m in WIN if lbl in win}
    if boot:
        Lb = C.acf_block_len(D[d["m_oos"]])
        row["boot_OOS"] = C.block_boot_mean(D[d["m_oos"]], n_boot=2000, L=Lb)
    row["frac_changed"] = float((np.abs(D) > 1e-9)[d["ok"]].mean())
    z = row["boot_OOS"]["z"] if boot else float("nan")
    p = row["boot_OOS"]["p_two"] if boot else float("nan")
    say(f"  {label:26s} IS {row.get('IS',float('nan')):+.5f}  OOS {row['OOS']:+.5f}  "
        f"RECENT {row.get('RECENT',float('nan')):+.5f} | chg {row['frac_changed']:.3f} "
        f"| OOS z={z:+.2f} p={p:.4f}")
    return row


# ================================================================ T1  A0 power
say("\n=== T1  is the A0 identity audit able to fail?  (c131 sec.4's only evidence) ===")

def a0_audit(X, mfeL, maeL, clL, Rv, bslv):
    N = len(mfeL)
    trig = np.zeros(N, bool); chg = np.zeros(N, bool); maek = np.full(N, np.nan)
    for i in range(N):
        mfe, mae, cl = mfeL[i], maeL[i], clL[i]
        k = C.first_cross(mfe, X)
        if k >= len(mfe) or bslv[i] <= k:
            continue
        trig[i] = True; maek[i] = mae[k]; base = mae[k]
        for j in range(k + 1, len(cl)):
            if (cl[j] <= 0.0) or (mae[j] > base + EPS):
                chg[i] = True; break
    must = trig & (Rv[:N] == -1.0) & (bslv < C.INF)
    return int(must.sum()), int((must & ~chg).sum()), trig, maek

nm, miss, trig05, maek05 = a0_audit(0.5, MFE, MAE, CL, R, b_SL)
say(f"  [real data]        must_cross={nm:5d}  MISSED={miss}   (c131 reported 0/1776)")
say(f"  algebraic check: max mae[k] over triggered trades = {np.nanmax(maek05):.4f}  "
    f"(must be < 1.0, else the trade was already stopped out)  -> "
    f"{'HOLDS' if np.nanmax(maek05) < 1.0 else 'VIOLATED'}")
say("  => for any trade with R==-1 and b_SL<INF: mae reaches 1.0 > mae[k] at j=b_SL>k,")
say("     so the UPPER condition is satisfied BY CONSTRUCTION. the audit cannot return >0.")

rng = np.random.default_rng(20261222)
plac = {}
# (i) path shuffle: R keeps its identity, paths are permuted
perm = rng.permutation(n)
Ms, As, Cs = [MFE[j] for j in perm], [MAE[j] for j in perm], [CL[j] for j in perm]
bs = np.array([C.first_cross(m, 1.0) for m in As], np.int64)
plac["shuffle"] = a0_audit(0.5, Ms, As, Cs, R, bs)[:2]
# (ii) time-reversed paths (re-accumulated so they stay monotone)
Mr, Ar, Cr = [], [], []
for i in range(n):
    m = np.maximum.accumulate(MFE[i][::-1].copy()); a = np.maximum.accumulate(MAE[i][::-1].copy())
    Mr.append(m); Ar.append(a); Cr.append(CL[i][::-1].copy())
br = np.array([C.first_cross(m, 1.0) for m in Ar], np.int64)
plac["reversed"] = a0_audit(0.5, Mr, Ar, Cr, R, br)[:2]
# (iii) synthetic random walk paths
Mw, Aw, Cw = [], [], []
for i in range(n):
    T_ = len(CL[i])
    w = np.cumsum(rng.normal(0, 0.25, T_))
    Cw.append(w)
    Mw.append(np.maximum.accumulate(np.maximum(w + abs(rng.normal(0, .1, T_)), 0.0)))
    Aw.append(np.maximum.accumulate(np.maximum(-w + abs(rng.normal(0, .1, T_)), 0.0)))
bw = np.array([C.first_cross(m, 1.0) for m in Aw], np.int64)
plac["randomwalk"] = a0_audit(0.5, Mw, Aw, Cw, R, bw)[:2]
for kk_, (mustn, missn) in plac.items():
    say(f"  [placebo {kk_:11s}] must_cross={mustn:5d}  MISSED={missn}")

# positive control: trades that DO have an invisible break-even touch, but end positive
mfe_s = np.array([0.6, 0.6, 0.6, 3.0, 3.0]); mae_s = np.array([0.30] * 5)
cl_s = np.array([0.50, 0.55, 0.05, 2.00, 3.00])     # bar 2 closes +0.05R, low unknown, could be <0
NS = 500
Mp = [mfe_s.copy() for _ in range(NS)]; Ap = [mae_s.copy() for _ in range(NS)]
Cp = [cl_s.copy() for _ in range(NS)]
Rp = np.full(NS, 3.0); bp = np.array([C.first_cross(m, 1.0) for m in Ap], np.int64)
pc_must, pc_miss, pc_trig, _ = a0_audit(0.5, Mp, Ap, Cp, Rp, bp)
say(f"  [POSITIVE CONTROL] {NS} synthetic trades, each with a bar closing at +0.05R whose low")
say(f"     may be below entry while the cumulative mae is unchanged (invisible break-even touch),")
say(f"     final R=+3.0.  triggered={int(pc_trig.sum())}  audit's must_cross set={pc_must}  "
    f"MISSED reported={pc_miss}")
say(f"     => the audit never even looks at them (must_cross requires R==-1). POWER = 0.")

Q1 = bool(all(v[1] == 0 for v in plac.values()) and pc_miss == 0)
res["T1_A0_power"] = {"real": {"must": nm, "missed": miss},
                      "placebo": {k_: {"must": v[0], "missed": v[1]} for k_, v in plac.items()},
                      "positive_control": {"n": NS, "must_cross": pc_must, "missed": pc_miss,
                                           "n_trig": int(pc_trig.sum())},
                      "max_mae_at_trigger": float(np.nanmax(maek05)), "Q1": Q1}
say(f"  Q1 (audit has no power) = {Q1}")


# ================================================================ T2  bar geometry calibration
say("\n=== T2  how big is the invisible wick?  D0 = cl[0] + mae[0]  (bar 0 = unconditional) ===")
cl0 = np.array([c[0] for c in CL]); mae0 = np.array([m[0] for m in MAE])
D0 = cl0 + mae0
say(f"  D0 >= 0 for all trades: {bool((D0 >= -1e-9).all())}   (low <= close is required)")
# `risk` is discrete (SL width in $), so percentile bins collapse -> use rank-based quintiles
rank = np.empty(n, np.int64); rank[np.argsort(risk, kind="stable")] = np.arange(n)
rbin = np.minimum(rank * 5 // n, 4)
cal = {}
for b in range(5):
    v = np.sort(D0[rbin == b])
    cal[b] = v
    say(f"  risk bin {b} (n={v.size:5d}, risk {risk[rbin==b].min():.2f}-{risk[rbin==b].max():.2f}): "
        f"D0 median {np.median(v):.4f}R  q75 {np.percentile(v,75):.4f}  q90 {np.percentile(v,90):.4f}")
med_all = float(np.median(D0))
say(f"  POOLED D0 median = {med_all:.4f}R   mean {D0.mean():.4f}   q25 {np.percentile(D0,25):.4f}"
    f"  q75 {np.percentile(D0,75):.4f}")
Q2 = bool(med_all >= 0.15)
say(f"  Q2 (median D0 >= 0.15R) = {Q2}")
res["T2_wick"] = {"median_pooled": med_all, "mean": float(D0.mean()),
                  "q25": float(np.percentile(D0, 25)), "q75": float(np.percentile(D0, 75)),
                  "by_risk_bin": {str(b): {"n": int(cal[b].size), "median": float(np.median(cal[b])),
                                           "q75": float(np.percentile(cal[b], 75))} for b in range(5)},
                  "Q2": Q2}

def p_touch_bar(c, b):
    """P(a bar closing c R above entry actually traded at/below entry) = P(D0 >= c)."""
    v = cal[b]
    return float(1.0 - np.searchsorted(v, c, side="left") / v.size)


# ================================================================ T3  CAL estimator
say("\n=== T3  CAL: fill the UPPER..LOOSE gap with a calibrated probability, not a convention ===")
T3 = {}
for X in (0.5, 1.0, 1.5):
    rU, chgU, trigU, maekU, hitU, kU = rule_E(X, "UPPER")
    DU = rU - R
    p_ind = np.zeros(n); p_max = np.zeros(n)
    for i in np.where(trigU & ~chgU)[0]:
        cl = CL[i]; k = kU[i]; b = rbin[i]
        if k + 1 >= len(cl):
            continue
        ps = np.array([p_touch_bar(float(cl[j]), b) for j in range(k + 1, len(cl))])
        p_ind[i] = 1.0 - float(np.prod(1.0 - ps))
        p_max[i] = float(ps.max()) if ps.size else 0.0
    D_ind = DU.copy(); D_max = DU.copy()
    nc = trigU & ~chgU
    D_ind[nc] = p_ind[nc] * (0.0 - R[nc])
    D_max[nc] = p_max[nc] * (0.0 - R[nc])
    say(f"  --- X={X}  triggered={int(trigU.sum())}  UPPER-converted={int(chgU.sum())}  "
        f"not converted={int(nc.sum())}  mean p_touch INDEP={p_ind[nc].mean():.3f} "
        f"MAXDEP={p_max[nc].mean():.3f}")
    rowU = report(DU, f"E X={X} UPPER")
    rowI = report(D_ind, f"E X={X} CAL-INDEP")
    rowM = report(D_max, f"E X={X} CAL-MAXDEP")
    T3[f"X{X}"] = {"UPPER": rowU, "CAL_INDEP": rowI, "CAL_MAXDEP": rowM,
                   "n_trig": int(trigU.sum()), "n_conv": int(chgU.sum()),
                   "mean_p_indep": float(p_ind[nc].mean()), "mean_p_max": float(p_max[nc].mean())}
    if X == 0.5:
        # does the collapse live on mae[k] > 0 trades?  (c131 sec.9.4 says P4 was irrelevant)
        deep = nc & (maekU > 1e-9)
        flat = nc & (maekU <= 1e-9)
        lost_deep = float((DU[deep & d["m_oos"]] - D_ind[deep & d["m_oos"]]).sum())
        lost_flat = float((DU[flat & d["m_oos"]] - D_ind[flat & d["m_oos"]]).sum())
        tot = lost_deep + lost_flat
        say(f"  [CLAIM-C test] OOS gain destroyed by the invisible channel: "
            f"mae[k]>0 trades {lost_deep:+.3f}R ({100*lost_deep/tot if tot else 0:.1f}%)  "
            f"vs mae[k]==0 trades {lost_flat:+.3f}R  | n_deep={int(deep.sum())} n_flat={int(flat.sum())}")
        T3["claimC"] = {"lost_deep": lost_deep, "lost_flat": lost_flat,
                        "share_deep": (lost_deep / tot) if tot else None,
                        "n_deep": int(deep.sum()), "n_flat": int(flat.sum()),
                        "frac_trig_with_maek_gt0": float((maekU[trigU] > 1e-9).mean())}
        D_ind_05, D_max_05, DU_05, trig05b, chg05b, maek05b, k05 = (
            D_ind, D_max, DU, trigU, chgU, maekU, kU)

gU = T3["X0.5"]["UPPER"]["OOS"]; gI = T3["X0.5"]["CAL_INDEP"]["OOS"]; gM = T3["X0.5"]["CAL_MAXDEP"]["OOS"]
Q3 = bool(gI <= 0.01)
say(f"  Q3 (CAL-INDEP X=0.5 OOS <= +0.01R) = {Q3}   "
    f"[UPPER {gU:+.5f} -> INDEP {gI:+.5f} ({100*(gU-gI)/abs(gU):.1f}% gone) -> MAXDEP {gM:+.5f} "
    f"({100*(gU-gM)/abs(gU):.1f}% gone)]")
res["T3_CAL"] = T3; res["T3_Q3"] = Q3

# eps sweep (model-free sensitivity curve)
say("\n  -- eps sweep: fire when a post-trigger bar closes within eps of entry --")
sw = {}
for e in (0.0, 0.05, 0.10, 0.15, 0.20, 0.30):
    rE, chg, _, _, _, _ = rule_E(0.5, "UPPER", eps_cl=e)
    sw[f"eps{e}"] = report(rE - R, f"E X=0.5 eps={e:.2f}")
res["T3_eps_sweep"] = sw


# ================================================================ T4  symmetric control, rule B
say("\n=== T4  symmetric control: does rule B (extremum family) have the same blind channel? ===")
blindE = 0; totE = 0; blindB = 0; totB = 0
TT = 2.0
b_TP2 = np.array([C.first_cross(m, TT) for m in MFE], np.int64)
for i in range(n):
    if not trig05b[i]:
        continue
    mae, cl, mfe = MAE[i], CL[i], MFE[i]
    k = k05[i]
    for j in range(k + 1, len(cl)):
        totE += 1
        # rule E blind bar: cumulative max unchanged AND close above entry
        if (mae[j] <= mae[j - 1] + EPS) and (cl[j] > 0.0):
            blindE += 1
        if (mae[j] > mae[j - 1] + EPS) or (cl[j] <= 0.0):
            break
for i in range(n):
    bt = b_TP2[i]
    hi = min(len(MFE[i]), bt if bt < C.INF else len(MFE[i]))
    mfe = MFE[i]
    for j in range(1, hi):
        totB += 1
        # rule B blind bar: the bar's HIGH reached T but mfe did not record a new max -> impossible
        if (mfe[j] <= mfe[j - 1] + EPS) and (mfe[j] >= TT - EPS):
            blindB += 1
say(f"  rule E (break-even, intermediate level): blind bars {blindE}/{totE} = "
    f"{blindE/max(1,totE):.4f} of post-trigger bars carry ZERO detection capability")
say(f"  rule B (TP cap at T={TT}, new extremum)  : blind bars {blindB}/{totB} = "
    f"{blindB/max(1,totB):.6f}  (deductively 0: any touch of T sets a new cumulative mfe max)")
# how much WOULD rule B move if it had a channel of the same size?
rB, chgB, _ = rule_B(TT, "SL")
DB = rB - R
pB = np.zeros(n)
for i in np.where(~chgB & d["ok"])[0]:
    mfe, cl = MFE[i], CL[i]; b = rbin[i]
    ps = np.array([p_touch_bar(float(TT - cl[j]), b) for j in range(len(cl)) if cl[j] < TT])
    pB[i] = 1.0 - float(np.prod(1.0 - ps)) if ps.size else 0.0
DB_hyp = DB.copy()
m_nc = ~chgB
DB_hyp[m_nc] = DB[m_nc] + pB[m_nc] * (TT - R[m_nc])
rowB = report(DB, "B T=2 tieSL (c130)")
rowBh = report(DB_hyp, "B T=2 +hypoth. channel")
chgB_rel = abs(rowBh["OOS"] - rowB["OOS"]) / abs(rowB["OOS"])
Q4 = bool(blindB == 0)
say(f"  Q4 (rule B has a structurally EMPTY blind channel) = {Q4}   "
    f"[if it had one of the same size it would move {100*chgB_rel:.1f}% -> the asymmetry is real, "
    f"not an artefact of a small channel]")
res["T4_symmetric_control"] = {"blind_bars_E": blindE, "post_trigger_bars_E": totE,
                               "blind_frac_E": blindE / max(1, totE),
                               "blind_bars_B": blindB, "bars_B": totB,
                               "ruleB_actual": rowB, "ruleB_hypothetical": rowBh,
                               "hypoth_rel_move": chgB_rel, "Q4": Q4}


# ================================================================ T5  censoring for rule E
say("\n=== T5  censoring: the side c131 says it never touched, applied to rule E ===")
cens = ~fp                      # plen < hold+1  (hold >= 49)
tgt = trig05b & ~chg05b & cens & (exitr == "SL") & (R == -1.0)
D_cens = DU_05.copy()
D_cens[tgt] = 1.0               # deductive: +X -> -1R must pass entry, after bar 48
say(f"  censored trades {int(cens[d['ok']].sum())} ({cens[d['ok']].mean():.3f} of sample); "
    f"triggered & unconverted & ended SL = {int(tgt.sum())} (OOS {int((tgt & d['m_oos']).sum())})")
rowC = report(D_cens, "E X=0.5 UPPER + censor fix")
say(f"  => censoring moves rule E by {rowC['OOS']-gU:+.5f}R (OOS), the OPPOSITE sign to rule B's "
    f"censoring bias (rf130: -0.0070R)")
Q5 = bool((rowC["OOS"] - gU) >= 0.002)
say(f"  Q5 (rule E censoring correction >= +0.002R and positive) = {Q5}")
# combined: censor fix AND invisible channel
D_both = D_ind_05.copy(); D_both[tgt] = 1.0
rowBoth = report(D_both, "E X=0.5 CAL-INDEP+censor")
res["T5_censoring"] = {"n_censored": int(cens[d["ok"]].sum()), "n_fixed": int(tgt.sum()),
                       "upper_plus_censor": rowC, "delta_vs_upper": rowC["OOS"] - gU,
                       "cal_plus_censor": rowBoth, "Q5": Q5}


# ================================================================ verdict
say("\n=== VERDICT (frozen rule, data/rf131_prereg.md sec.3) ===")
hits = {"Q1": Q1, "Q2": Q2, "Q3": Q3, "Q4": Q4, "Q5": Q5}
claimA = bool(Q1 and Q2 and Q3)
claimC = bool(Q3 and (res["T3_CAL"]["claimC"]["share_deep"] or 0) > 0.5)
claimB = bool(Q4)
say(f"  {hits}  -> HIT {sum(hits.values())}/5")
say(f"  CLAIM-A (detector is strictly equivalent / defect-free) = "
    f"{'BROKEN' if claimA else 'SURVIVED'}")
say(f"  CLAIM-B (extremum family is identifiable; metho.440)    = "
    f"{'SURVIVED' if claimB else 'BROKEN'}")
say(f"  CLAIM-C (c131 sec.9.4: P4 was 'true but irrelevant')     = "
    f"{'BROKEN - P4 named the mechanism' if claimC else 'SURVIVED'}")
res["verdict"] = {"hits": hits, "n_hit": int(sum(hits.values())),
                  "CLAIM_A_broken": claimA, "CLAIM_B_survived": claimB,
                  "CLAIM_C_broken": claimC}
res["runtime_s"] = round(time.time() - T0, 1)
C.save(res, "rf131a_detector_completeness", L)
say(f"[done] {res['runtime_s']}s")
