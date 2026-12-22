# -*- coding: utf-8 -*-
"""rf130 / CLAIM-2 attacks A5-A9.
Target: c130 sec.4/sec.5 "the production wall->wall exit leaks the levels it touched"
        (fixed TP cap beats production: OOS T=2 +0.0110R z=2.83, 27/27 cells positive,
         survives 1 spread with +0.0075R).
A5 is the headline attack: the cached paths are TRUNCATED AT 49 BARS and 23.4% of trades
run longer, so rule B is structurally unable to cap the LATE runners - and a late runner
that finishes above +T is a KNOWN, exactly-repairable loss for rule B that c130 never charged.
PRE-REGISTERED in data/rf130_prereg.md.  READ-ONLY.  No orders.  No MT5.  No new scan.
"""
import os, time, json
import numpy as np
import rf130_common as C

T0 = time.time()
rng = np.random.default_rng(C.SEED)
L = []
def say(s):
    print(s); L.append(s)

d = C.load()
n = d["n"]
R, risk, year, hold = d["R"], d["risk"], d["year"], d["hold"]
exitr, fp = d["exit_reason"], d["full_path"]
MFE, MAE, CL = C.paths(d["tr"])
T_SWEEP = [0.5, 0.75, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0]
WIN = (("IS", d["m_is"]), ("OOS", d["m_oos"]), ("RECENT", d["m_rec"]))
say(f"[load] n={n} t={time.time()-T0:.1f}s")

res = {"meta": {"prereg": "data/rf130_prereg.md", "n": n, "T_SWEEP": T_SWEEP}}

# ---------- crossings (c130's construction) ----------
b_SL = np.array([C.first_cross(m, 1.0) for m in MAE], np.int64)
b_TP = {T: np.array([C.first_cross(m, T) for m in MFE], np.int64) for T in T_SWEEP}

# ---------- identity checks c130 relied on ----------
touched_sl = b_SL < C.INF
ident = {"P_exitSL_given_mae_ge_1": float((exitr[touched_sl] == "SL").mean()),
         "min_R": float(R.min()),
         "P_mae_ge_1_given_exitSL": float(touched_sl[exitr == "SL"].mean()),
         "R_of_SL_exits_all_minus1": bool(np.allclose(R[exitr == "SL"], -1.0)),
         "frac_truncated": float((~fp).mean())}
res["identity_checks"] = ident
say(f"[identity] P(exit=SL | mae>=1 within 49 bars)={ident['P_exitSL_given_mae_ge_1']:.4f} "
    f"min(R)={ident['min_R']:.4f} all SL exits == -1.0: {ident['R_of_SL_exits_all_minus1']} "
    f"| P(mae>=1 seen | exit=SL)={ident['P_mae_ge_1_given_exitSL']:.4f}")
say("  => exit_reason != 'SL'  implies the price NEVER reached -1R over the WHOLE trade,")
say("     which is what makes the A5 repair below exact rather than assumed.")

# ---------- rule B as c130 built it, and the exact censoring repair ----------
def rule_B(T, repair="none"):
    """repair='none'    : c130's rule (cap only if the cap is seen inside the cached 49 bars)
       repair='known'   : additionally cap the trades whose FINAL R already proves mfe>=T
                          (non-SL => never touched -1R => rule B would have exited at +T)
       repair='maxB'    : upper bound - assume EVERY unresolved truncated non-SL path reached T"""
    rb = R.copy()
    tp, sl = b_TP[T], b_SL
    hit_tp = (tp < sl) & (tp < C.INF)
    hit_sl = (sl <= tp) & (sl < C.INF)
    rb[hit_tp] = T
    rb[hit_sl] = -1.0
    fallback = ~hit_tp & ~hit_sl
    if repair == "none":
        extra = np.zeros(n, bool)
    elif repair == "known":
        extra = fallback & (~fp) & (exitr != "SL") & (R > T)
        rb[extra] = T
    else:  # maxB
        extra = fallback & (~fp) & (exitr != "SL")
        rb[extra] = T
    return rb, hit_tp, hit_sl, fallback, extra

# assert the SL branch is the identity map (c130 sec.5-1 correction, re-derived here)
_rb, _htp, _hsl, _fb, _ = rule_B(2.0)
assert np.allclose(_rb[_hsl], R[_hsl]), "SL branch is NOT the identity map"
say(f"[assert] rule B SL branch is the identity map: PASS "
    f"(TP {_htp.mean():.3f} / SL {_hsl.mean():.3f} / fallback {_fb.mean():.3f})")

# ================= 0. SELF-CHECK: reproduce c130 sec.4 =============================
say("\n=== self-check: reproduce c130 sec.4 gains (rule B - rule A, mean R) ===")
repro = {}
for T in (1.0, 2.0, 3.0):
    rb, htp, hsl, fb, _ = rule_B(T)
    D = rb - R
    row = {lbl: float(D[m].mean()) for lbl, m in WIN}
    row["frac_affected"] = float((np.abs(D[d["ok"]]) > 1e-9).mean())
    repro[f"T{T}"] = row
    say(f"  T={T}  IS {row['IS']:+.4f}  OOS {row['OOS']:+.4f}  RECENT {row['RECENT']:+.4f}"
        f"  | affected {row['frac_affected']:.4f}   (c130: T1 +.0103/+.0229/+.0254, "
        f"T2 +.0059/+.0110/+.0152, T3 +.0060/+.0086/+.0136)")
c130_ref = {"T1.0": (0.0103, 0.0229, 0.0254), "T2.0": (0.0059, 0.0110, 0.0152),
            "T3.0": (0.0060, 0.0086, 0.0136)}
mx = max(abs(repro[k][w] - c130_ref[k][i]) for k in c130_ref for i, w in enumerate(("IS", "OOS", "RECENT")))
res["selfcheck_repro_c130_sec4"] = {"cells": repro, "max_abs_diff_vs_c130": float(mx),
                                    "PASS": bool(mx < 1e-3)}
say(f"  [selfcheck] max |diff| vs c130's published table = {mx:.5f}  -> PASS={mx < 1e-3}")

# ================= A5: censoring ===================================================
say("\n=== A5  CENSORING: the cache stops at 49 bars; rule B cannot cap the late runners ===")
A5 = {"strata": {}, "repair": {}, "fullpath_only": {}}
for T in T_SWEEP:
    rb0, htp, hsl, fb, _ = rule_B(T)
    rb1, _, _, _, ex1 = rule_B(T, "known")
    rb2, _, _, _, ex2 = rule_B(T, "maxB")
    D0, D1, D2 = rb0 - R, rb1 - R, rb2 - R
    cell = {}
    for lbl, m in WIN:
        mo = m
        cell[lbl] = {
            "c130_gain": float(D0[mo].mean()),
            "gain_repaired_known": float(D1[mo].mean()),
            "gain_upper_bound": float(D2[mo].mean()),
            "n_known_repairs": int((ex1 & mo).sum()),
            "n_unresolved": int((ex2 & mo).sum()),
            "gain_fullpath_subset": float(D0[mo & fp].mean()),
            "gain_truncated_subset": float(D0[mo & ~fp].mean()),
            "n_fullpath": int((mo & fp).sum()), "n_trunc": int((mo & ~fp).sum()),
        }
    A5["strata"][f"T{T}"] = cell
    o = cell["OOS"]
    say(f"  T={T:4.2f} OOS | c130 {o['c130_gain']:+.5f} -> repaired(known) "
        f"{o['gain_repaired_known']:+.5f} -> upper bound {o['gain_upper_bound']:+.5f}"
        f"  | known repairs n={o['n_known_repairs']:3d} unresolved n={o['n_unresolved']:4d}"
        f"  | full-path stratum {o['gain_fullpath_subset']:+.5f} / truncated stratum "
        f"{o['gain_truncated_subset']:+.5f}")

# block bootstrap inference on the headline cells
say("\n  -- block bootstrap (circular, L from acf of D) on the repaired OOS/RECENT gains --")
bb = {}
for T in (1.0, 2.0, 3.0):
    rb0, *_ = rule_B(T)
    rb1, *_ = rule_B(T, "known")
    for lbl, m in (("OOS", d["m_oos"]), ("RECENT", d["m_rec"])):
        D0 = (rb0 - R)[m]; D1 = (rb1 - R)[m]
        Lb = C.acf_block_len(D1)
        b0 = C.block_boot_mean(D0, n_boot=3000, L=Lb)
        b1 = C.block_boot_mean(D1, n_boot=3000, L=Lb)
        bb[f"T{T}_{lbl}"] = {"L": Lb, "c130": b0, "repaired": b1}
        say(f"    T={T} {lbl:7s} L={Lb:3d} | c130 mean {b0['mean']:+.5f} z={b0['z']:+.2f} "
            f"p={b0['p_two']:.4f}  ->  repaired mean {b1['mean']:+.5f} z={b1['z']:+.2f} p={b1['p_two']:.4f}")
A5["block_bootstrap"] = bb

# chunk-mean inference (independent of the bootstrap): 20 contiguous blocks
say("\n  -- independent inference route: 20 contiguous chunk means, t-test --")
chunk = {}
for T in (1.0, 2.0):
    rb1, *_ = rule_B(T, "known")
    rb0, *_ = rule_B(T)
    for lbl, m in (("OOS", d["m_oos"]), ("RECENT", d["m_rec"])):
        row = {}
        for tag, Dv in (("c130", (rb0 - R)[m]), ("repaired", (rb1 - R)[m])):
            parts = np.array_split(Dv, 20)
            mu = np.array([p.mean() for p in parts])
            t = mu.mean() / (mu.std(ddof=1) / np.sqrt(len(mu)))
            row[tag] = {"t20": float(t), "chunk_mean": float(mu.mean()),
                        "frac_chunks_positive": float((mu > 0).mean())}
        chunk[f"T{T}_{lbl}"] = row
        say(f"    T={T} {lbl:7s} | c130 t20={row['c130']['t20']:+.2f} "
            f"(+chunks {row['c130']['frac_chunks_positive']:.2f})  ->  repaired "
            f"t20={row['repaired']['t20']:+.2f} (+chunks {row['repaired']['frac_chunks_positive']:.2f})")
A5["chunk_t20"] = chunk
res["A5_censoring"] = A5

# ================= A6: calibration against a KNOWN loser (breakeven stop) ===========
say("\n=== A6  same machinery applied to BREAKEVEN STOP - a rule appendix D records as a LOSER ===")
def rule_E(X):
    """move SL to entry (0R) once mfe >= X.  Exit at 0 on the first later bar that trades
    back through entry (close <= 0, or a new adverse extreme deeper than the one at trigger)."""
    re_ = R.copy()
    changed = np.zeros(n, bool)
    for i in range(n):
        mfe, mae, cl = MFE[i], MAE[i], CL[i]
        k = C.first_cross(mfe, X)
        if k >= len(mfe) or (b_SL[i] <= k):        # never reached X first -> unchanged
            continue
        base = mae[k]
        j = k + 1
        hit = -1
        while j < len(cl):
            if cl[j] <= 0.0 or mae[j] > base + 1e-12:
                hit = j; break
            j += 1
        if hit >= 0:
            re_[i] = 0.0
            changed[i] = True
    return re_, changed

A6 = {}
for X in (0.5, 1.0, 1.5):
    rE, chg = rule_E(X)
    DE = rE - R
    row = {lbl: float(DE[m].mean()) for lbl, m in WIN}
    row["frac_changed"] = float(chg[d["ok"]].mean())
    Lb = C.acf_block_len(DE[d["m_oos"]])
    row["boot_OOS"] = C.block_boot_mean(DE[d["m_oos"]], n_boot=3000, L=Lb)
    A6[f"X{X}"] = row
    say(f"  breakeven@{X}R | IS {row['IS']:+.5f}  OOS {row['OOS']:+.5f}  RECENT {row['RECENT']:+.5f}"
        f"  | changed {row['frac_changed']:.3f}  OOS z={row['boot_OOS']['z']:+.2f} "
        f"p={row['boot_OOS']['p_two']:.4f}")
res["A6_known_loser_calibration"] = A6

# ================= A7: family-wise max-|z| over the T sweep (OOS) ==================
say("\n=== A7  multiple testing: family = 9 T values, joint circular block bootstrap (OOS) ===")
def family_maxT(mask, repair):
    idx = np.where(mask)[0]; m = len(idx)
    Dm = np.column_stack([(rule_B(T, repair)[0] - R)[idx] for T in T_SWEEP])
    Lb = C.acf_block_len(Dm[:, T_SWEEP.index(2.0)])
    nb = int(np.ceil(m / Lb)); offs = np.arange(Lb)
    DD = np.vstack([Dm, Dm])
    nboot = 3000
    starts = rng.integers(0, m, size=(nboot, nb))
    bm = np.empty((nboot, len(T_SWEEP)))
    for b in range(nboot):
        ii = (starts[b][:, None] + offs[None, :]).ravel()[:m] % m
        bm[b] = DD[ii].mean(axis=0)
    obs = Dm.mean(axis=0)
    sd = bm.std(axis=0, ddof=1)
    z = obs / sd
    znull = np.abs(bm - bm.mean(axis=0)) / sd
    p_fam = float((znull.max(axis=1) >= np.abs(z).max()).mean())
    return {"L": Lb, "T": T_SWEEP, "gain": obs.tolist(), "z": z.tolist(),
            "z_max": float(np.abs(z).max()), "T_at_zmax": float(T_SWEEP[int(np.argmax(np.abs(z)))]),
            "p_familywise": p_fam,
            "p_percell_best": float((np.abs(bm[:, int(np.argmax(np.abs(z)))]
                                            - bm[:, int(np.argmax(np.abs(z)))].mean())
                                     >= abs(z[int(np.argmax(np.abs(z)))] * sd[int(np.argmax(np.abs(z)))])).mean())}
A7 = {}
for repair in ("none", "known"):
    for lbl, m in (("OOS", d["m_oos"]), ("RECENT", d["m_rec"])):
        r = family_maxT(m, repair)
        A7[f"{repair}_{lbl}"] = r
        say(f"  {repair:6s} {lbl:7s} L={r['L']:3d} | best T={r['T_at_zmax']} |z|max={r['z_max']:.2f} "
            f"| per-cell p={r['p_percell_best']:.4f}  family-wise p={r['p_familywise']:.4f}")
        say(f"           gains by T: " + " ".join(f"{t}:{g:+.4f}" for t, g in zip(r["T"], r["gain"])))
res["A7_family"] = A7

# ================= A8: cost, charged only where R actually changes =================
say("\n=== A8  cost in spreads, charged ONLY to trades whose R actually changed ===")
sp_R = C.TRIG_SPREAD / risk          # one spread expressed in R units, per trade
A8 = {}
for T in (1.0, 2.0, 3.0):
    for repair in ("none", "known"):
        rb, *_ = rule_B(T, repair)
        D = rb - R
        chg = np.abs(D) > 1e-9
        row = {}
        for lbl, m in (("OOS", d["m_oos"]), ("RECENT", d["m_rec"])):
            g = float(D[m].mean())
            cost1 = float((sp_R * chg)[m].mean())
            row[lbl] = {"gain": g, "frac_changed": float(chg[m].mean()),
                        "cost_1sp": cost1, "net_1sp": g - cost1,
                        "net_2sp": g - 2 * cost1, "net_3sp": g - 3 * cost1,
                        "breakeven_spreads": g / cost1 if cost1 > 0 else None}
        A8[f"T{T}_{repair}"] = row
        o = row["OOS"]
        say(f"  T={T} {repair:6s} OOS | gain {o['gain']:+.5f} changed {o['frac_changed']:.4f} "
            f"cost/1sp {o['cost_1sp']:.5f} | net 1sp {o['net_1sp']:+.5f} 2sp {o['net_2sp']:+.5f} "
            f"3sp {o['net_3sp']:+.5f} | breakeven {o['breakeven_spreads']:.2f} spreads")
res["A8_cost"] = A8

# ================= A9: regime subsets =============================================
say("\n=== A9  regime subsets (OOS, T=2, repaired) ===")
rb2, *_ = rule_B(2.0, "known"); D2r = rb2 - R
rb2n, *_ = rule_B(2.0); D2n = rb2n - R
A9 = {"subsets": {}, "by_year": {}}
for name, sel in (("wall=outer", d["wall_kind"] == "outer"), ("wall=mid", d["wall_kind"] == "mid"),
                  ("side=BUY", d["side"] == "BUY"), ("side=SELL", d["side"] == "SELL"),
                  ("jh0-6", d["jh"] <= 6), ("jh7-23", d["jh"] >= 7)):
    m = d["m_oos"] & sel
    A9["subsets"][name] = {"n": int(m.sum()), "gain_c130": float(D2n[m].mean()),
                           "gain_repaired": float(D2r[m].mean())}
    v = A9["subsets"][name]
    say(f"  {name:11s} n={v['n']:5d} | c130 {v['gain_c130']:+.5f} -> repaired {v['gain_repaired']:+.5f}")
yrs = sorted(set(year[d["ok"]].tolist()))
pos_n, pos_r = 0, 0
for y in yrs:
    m = d["ok"] & (year == y)
    gn, gr = float(D2n[m].mean()), float(D2r[m].mean())
    A9["by_year"][int(y)] = {"n": int(m.sum()), "gain_c130": gn, "gain_repaired": gr}
    pos_n += gn > 0; pos_r += gr > 0
A9["years_positive_c130"] = f"{pos_n}/{len(yrs)}"
A9["years_positive_repaired"] = f"{pos_r}/{len(yrs)}"
say(f"  years with positive gain: c130 {pos_n}/{len(yrs)}  ->  repaired {pos_r}/{len(yrs)}")
res["A9_subsets"] = A9

# ================= prereg verdict for CLAIM-2 ====================================
o2 = A5["strata"]["T2.0"]["OOS"]
b2 = bb["T2.0_OOS"]["repaired"]
t1 = bool(o2["gain_repaired_known"] < 0 or abs(b2["z"]) < 1.96)
t2 = bool(max(A6[k]["boot_OOS"]["z"] for k in A6) >= bb["T2.0_OOS"]["c130"]["z"])
t3 = bool(A7["known_OOS"]["p_familywise"] >= 0.05)
t4 = bool(A8["T2.0_known"]["OOS"]["breakeven_spreads"] is not None
          and A8["T2.0_known"]["OOS"]["breakeven_spreads"] < 1.0)
res["CLAIM2_verdict"] = {
    "trigger1_repaired_flips_or_insignificant": t1,
    "trigger2_known_loser_scores_as_high": t2,
    "trigger3_familywise_p_ge_05": t3,
    "trigger4_breakeven_below_1_spread": t4,
    "verdict": "BROKEN" if (t1 or t2 or t3 or t4) else "SURVIVED"}
say(f"\n=== CLAIM-2 VERDICT: {res['CLAIM2_verdict']['verdict']}  "
    f"(triggers 1/2/3/4 = {t1}/{t2}/{t3}/{t4}) ===")

res["meta"]["runtime_s"] = round(time.time() - T0, 1)
C.save(res, "rf130b_claim2", L)
say(f"[done] {res['meta']['runtime_s']}s")
