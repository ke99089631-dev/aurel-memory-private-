# -*- coding: utf-8 -*-
"""cycle131b - why P1 failed, and how big the bar-internal-order ambiguity actually is.
(1) PROVE MID == UPPER is an identity of the running-max array (assert on hit bars).
(2) size of the non-identified set for rule E and rule B.
(3) coin-flip order resolution (midpoint) + a loose worst-case bound.
(4) year-by-year sign of rule E under the two ends.
READ-ONLY.  No orders.  No MT5.  No new scan.  Existing cache only.
"""
import time
import numpy as np
import rf130_common as C

T0 = time.time()
L = []
def say(s):
    print(s); L.append(s)

d = C.load()
n = d["n"]
R, risk, year, fp = d["R"], d["risk"], d["year"], d["full_path"]
MFE, MAE, CL = C.paths(d["tr"])
b_SL = np.array([C.first_cross(m, 1.0) for m in MAE], np.int64)
WIN = (("IS", d["m_is"]), ("OOS", d["m_oos"]), ("RECENT", d["m_rec"]))
EPS = 1e-12
res = {}
rng = np.random.default_rng(20261222)

# ---------------------------------------------------------------- scan once per X
def scan(X):
    """returns per-trade: k (trigger bar, -1 none), ambiguous (bar k printed a new adverse
    extreme > 0), hit_up (first post-trigger bar flagged by UPPER), hit_mid (same by MID),
    ever_below_before (mae[k-1] > 0 -> bar k COULD have revisited entry, unprovable)."""
    k_ = np.full(n, -1, np.int64)
    amb = np.zeros(n, bool)
    ever = np.zeros(n, bool)
    hu = np.full(n, -1, np.int64)
    hm = np.full(n, -1, np.int64)
    for i in range(n):
        mfe, mae, cl = MFE[i], MAE[i], CL[i]
        k = C.first_cross(mfe, X)
        if k >= len(mfe) or b_SL[i] <= k:
            continue
        k_[i] = k
        prev = mae[k - 1] if k > 0 else 0.0
        amb[i] = mae[k] > prev + EPS
        ever[i] = prev > EPS
        base = mae[k]
        for j in range(k + 1, len(cl)):
            if hu[i] < 0 and ((cl[j] <= 0.0) or (mae[j] > base + EPS)):
                hu[i] = j
            if hm[i] < 0 and ((cl[j] <= 0.0) or (mae[j] > mae[j - 1] + EPS)):
                hm[i] = j
            if hu[i] >= 0 and hm[i] >= 0:
                break
    return k_, amb, ever, hu, hm

S = {X: scan(X) for X in (0.5, 1.0, 1.5)}

# ================================================= 1. MID == UPPER is an identity
say("=== 1. why P1 failed: MID == UPPER is an IDENTITY of the running-max array ===")
ident = {}
for X in (0.5, 1.0, 1.5):
    k_, amb, ever, hu, hm = S[X]
    t = k_ >= 0
    same = int((hu[t] == hm[t]).sum()); tot = int(t.sum())
    ident[f"X{X}"] = {"n_trig": tot, "identical_hit_bars": same, "frac": same / max(1, tot)}
    say(f"  X={X}: identical first-hit bar in {same}/{tot} triggered trades "
        f"({same/max(1,tot):.6f})")
    assert same == tot, "MID != UPPER - the identity argument is wrong"
say("  PROOF: while nothing has fired, mae[j-1] == mae[k] == base (no new extreme yet),")
say("  so 'mae[j] > mae[j-1]' and 'mae[j] > base' are the SAME predicate. rf130's detector")
say("  was NOT lenient post-trigger. The whole degree of freedom sits on the TRIGGER BAR.")
res["identity_MID_eq_UPPER"] = ident

# ================================================= 2. size of the non-identified set
say("\n=== 2. how big is the bar-internal-order ambiguity? ===")
amb_tab = {}
for X in (0.5, 1.0, 1.5):
    k_, amb, ever, hu, hm = S[X]
    t = (k_ >= 0) & d["ok"]
    a = amb & t
    # of the ambiguous ones, how many would UPPER have let run to a GOOD end?
    amb_tab[f"X{X}"] = {
        "n_trig": int(t.sum()),
        "frac_ambiguous": float(a.sum() / max(1, t.sum())),
        "n_ambiguous": int(a.sum()),
        "frac_unprovable_revisit": float((ever & t & ~amb).sum() / max(1, t.sum())),
        "mean_R_ambiguous_under_UPPER": float(np.where(hu[a] >= 0, 0.0, R[a]).mean()),
        "frac_amb_ending_SL": float((R[a] == -1.0).mean()),
        "mean_R_amb_true": float(R[a].mean())}
    v = amb_tab[f"X{X}"]
    say(f"  X={X} | triggered {v['n_trig']:5d} | trigger bar PROVABLY crossed entry too "
        f"{v['n_ambiguous']:5d} ({v['frac_ambiguous']:.3f}) | additionally could have "
        f"(unprovable) {v['frac_unprovable_revisit']:.3f}")
    say(f"        of the ambiguous set: prototype mean R {v['mean_R_amb_true']:+.4f}, "
        f"SL rate {v['frac_amb_ending_SL']:.3f}, UPPER's value for them "
        f"{v['mean_R_ambiguous_under_UPPER']:+.4f}")
res["ambiguity_set"] = amb_tab

# ================================================= 3. coin-flip midpoint + loose worst case
say("\n=== 3. rule E gain across the ORDER interval (OOS) ===")
def gain_E(X, mode, draw=None):
    k_, amb, ever, hu, hm = S[X]
    r = R.copy()
    t = k_ >= 0
    if mode == "UPPER":
        stop = t & (hu >= 0)
    elif mode == "LOWER":
        stop = t & (amb | (hu >= 0))
    elif mode == "COIN":
        stop = t & ((amb & draw) | (hu >= 0))
    elif mode == "LOOSE":                      # also charge the unprovable revisit
        stop = t & (amb | ever | (hu >= 0))
    r[stop] = 0.0
    return r - R, stop

tab3 = {}
for X in (0.5, 1.0, 1.5):
    row = {}
    for mode in ("UPPER", "LOWER", "LOOSE"):
        D, stop = gain_E(X, mode)
        row[mode] = {lbl: float(D[m].mean()) for lbl, m in WIN}
        row[mode]["frac_changed"] = float(stop[d["ok"]].mean())
    # coin flip, 400 draws
    k_, amb, ever, hu, hm = S[X]
    outs = []
    for _ in range(400):
        draw = rng.random(n) < 0.5
        D, _ = gain_E(X, "COIN", draw)
        outs.append(float(D[d["m_oos"]].mean()))
    outs = np.array(outs)
    row["COIN_OOS"] = {"mean": float(outs.mean()), "sd": float(outs.std(ddof=1)),
                       "q05": float(np.percentile(outs, 5)), "q95": float(np.percentile(outs, 95))}
    tab3[f"X{X}"] = row
    say(f"  X={X} OOS | UPPER {row['UPPER']['OOS']:+.5f}  COIN {row['COIN_OOS']['mean']:+.5f}"
        f" (sd {row['COIN_OOS']['sd']:.5f})  LOWER {row['LOWER']['OOS']:+.5f}  "
        f"LOOSE {row['LOOSE']['OOS']:+.5f}")
res["order_interval_E"] = tab3

say("\n=== 3b. rule B gain across its order interval (same-bar tie), OOS ===")
tab3b = {}
for T in (1.0, 2.0, 3.0):
    b_TP = np.array([C.first_cross(m, T) for m in MFE], np.int64)
    tie = (b_TP == b_SL) & (b_TP < C.INF)
    row = {"n_tie": int((tie & d["ok"]).sum()),
           "frac_tie_of_changed": None}
    for lbl2, pri in (("tieSL", "SL"), ("tieTP", "TP")):
        rb = R.copy()
        if pri == "SL":
            ht = (b_TP < b_SL) & (b_TP < C.INF); hs = (b_SL <= b_TP) & (b_SL < C.INF)
        else:
            ht = (b_TP <= b_SL) & (b_TP < C.INF); hs = (b_SL < b_TP) & (b_SL < C.INF)
        rb[ht] = T; rb[hs] = -1.0
        D = rb - R
        row[lbl2] = {lbl: float(D[m].mean()) for lbl, m in WIN}
        row[lbl2]["frac_changed"] = float((np.abs(D) > 1e-9)[d["ok"]].mean())
    row["span_OOS"] = row["tieTP"]["OOS"] - row["tieSL"]["OOS"]
    row["span_frac_of_gain"] = row["span_OOS"] / row["tieSL"]["OOS"] if row["tieSL"]["OOS"] else None
    tab3b[f"T{T}"] = row
    say(f"  T={T} OOS | tieSL {row['tieSL']['OOS']:+.5f} tieTP {row['tieTP']['OOS']:+.5f} "
        f"span {row['span_OOS']:+.5f} = {100*row['span_frac_of_gain']:.1f}% of the gain | "
        f"ties n={row['n_tie']}")
res["order_interval_B"] = tab3b

# ================================================= 4. year-by-year sign
say("\n=== 4. year-by-year sign of rule E (X=0.5) at the two ends ===")
yrs = sorted(set(year[d["ok"]].tolist()))
Du, _ = gain_E(0.5, "UPPER")
Dl, _ = gain_E(0.5, "LOWER")
ku = sum(float(Du[d["ok"] & (year == y)].mean()) > 0 for y in yrs)
kl = sum(float(Dl[d["ok"] & (year == y)].mean()) > 0 for y in yrs)
say(f"  years n={len(yrs)} | UPPER positive in {ku}/{len(yrs)} | LOWER positive in {kl}/{len(yrs)}")
res["year_sign_E"] = {"n_years": len(yrs), "k_upper": ku, "k_lower": kl}

# ================================================= 5. exposure ratio, the headline
say("\n=== 5. HEADLINE: fraction of each rule's measured gain that lives inside bar-internal order ===")
eu = tab3["X0.5"]["UPPER"]["OOS"]; el = tab3["X0.5"]["LOWER"]["OOS"]
bs = tab3b["T2.0"]["tieSL"]["OOS"]; bt = tab3b["T2.0"]["tieTP"]["OOS"]
head = {"ruleE_X0.5": {"gain_reported": eu, "order_span": eu - el,
                       "span_over_gain": (eu - el) / abs(eu)},
        "ruleB_T2.0": {"gain_reported": bs, "order_span": bt - bs,
                       "span_over_gain": (bt - bs) / abs(bs)}}
say(f"  rule E X=0.5 : reported {eu:+.5f}  order span {eu-el:+.5f}  = {100*(eu-el)/abs(eu):.0f}% "
    f"of the reported gain (sign flips inside the interval)")
say(f"  rule B T=2.0 : reported {bs:+.5f}  order span {bt-bs:+.5f}  = {100*(bt-bs)/abs(bs):.0f}% "
    f"of the reported gain (sign does NOT flip; c130 already sat at the pessimistic end)")
head["ratio_E_over_B"] = ((eu - el) / abs(eu)) / ((bt - bs) / abs(bs))
say(f"  exposure ratio E/B = {head['ratio_E_over_B']:.1f}x")
res["headline"] = head

res["runtime_s"] = round(time.time() - T0, 1)
C.save(res, "c131b_ambiguity_budget", L)
say(f"[done] {res['runtime_s']}s")
