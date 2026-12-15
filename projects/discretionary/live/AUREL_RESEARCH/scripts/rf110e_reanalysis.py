# -*- coding: utf-8 -*-
"""
rf110e -- K6 / K2b and the arithmetic.  **Post-processing only: no npz is read, no zeta is
computed, no draw is taken.**  Inputs are published JSONs:
    data/c110a_within_window_cut.json  (c110's own raw draws)
    data/rf110a_boundary_scan.json / rf110b_halfwindow.json / rf110c_normcut.json (mine)

K6  : seed-block band of c110's headline gap close(Q5;W4) - close(Q5;W3), and what happens
      with 5 draws (the draw count c105..c109 actually used) instead of 15.
K2b : Bonferroni over c110's OWN 6 windows = 15 pairs (alpha = 0.05/15, z = 2.713).
K3' : the arithmetic of "6/6 windows" -- IS = W1 u W2 and OOS = W3 u W4, so c110's 6 windows
      contain 4 independent samples, not 6.
Also: the denominator sign census one level below c110's windows.
"""
import json, os, itertools
import numpy as np

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
out = []
def P(s=""):
    out.append(str(s)); print(s, flush=True)

def J(name):
    return json.load(open(os.path.join(D, name), encoding="utf-8"))

c110 = J("c110a_within_window_cut.json")
rfa = J("rf110a_boundary_scan.json")
rfb = J("rf110b_halfwindow.json")
rfc = J("rf110c_normcut.json")
rfd = J("rf110d_aggregation.json")

P("# rf110e -- K6 / K2b / the arithmetic   (post-processing only: NO npz, NO zeta, NO draws)")
P("")

# ---------- K6 : seed-block band of c110's headline gap -----------------------------
raw = c110["raw"]; real = c110["real"]
NB = len(c110["meta"]["seeds"])
def A_B(bi, w, arm):
    A = np.array(raw[f"{bi}|{w}|{arm}"], float) - real[w]
    B = np.array(raw[f"{bi}|{w}|all"], float) - real[w]
    return A, B
def rom(bis, w, arm):
    A = np.concatenate([A_B(bi, w, arm)[0] for bi in bis])
    B = np.concatenate([A_B(bi, w, arm)[1] for bi in bis])
    return float(A.mean() / B.mean())

W3, W4 = "W3 2018-2021", "W4 2022-26H1"
P("## K6. c110's headline gap, seed block by seed block (its own raw draws, RoM)")
P("")
P("| c110 seed block | close(Q5;W3) | close(Q5;W4) | **gap** |")
P("|---|---|---|---|")
gaps = []
for bi in range(NB):
    a, b = rom([bi], W3, "Q5"), rom([bi], W4, "Q5")
    gaps.append(b - a)
    P(f"| block {bi+1} (seed {c110['meta']['seeds'][bi]}) | {100*a:+.0f}% | {100*b:+.0f}% | **{100*(b-a):+.0f}pp** |")
pooled = rom(list(range(NB)), W4, "Q5") - rom(list(range(NB)), W3, "Q5")
band = float(max(gaps) - min(gaps))
K6_broken = bool(band >= 0.30)
P(f"| **pooled 15 draws (c110's headline)** | {100*rom(list(range(NB)), W3, 'Q5'):+.0f}% | "
  f"{100*rom(list(range(NB)), W4, 'Q5'):+.0f}% | **{100*pooled:+.0f}pp** |")
P("")
P(f"**band of the gap over c110's 3 seed blocks = {100*min(gaps):+.0f}pp .. {100*max(gaps):+.0f}pp "
  f"= width {100*band:.0f}pp**")
P(f"**K6 verdict: {'BROKEN' if K6_broken else ('SURVIVED' if band < 0.20 else 'INCONCLUSIVE')}** "
  f"(prereg: BROKEN if band >= 30pp; SURVIVED if < 20pp)")
P("")
P("With 5 draws -- the draw count c105..c109 actually used -- the gap c110 would have reported is")
P(f"one of {', '.join(f'{100*g:+.0f}pp' for g in gaps)} depending only on which seed ran first.")
P("")

# ---------- K2b : Bonferroni over c110's own 15 pairs -------------------------------
def fieller(A, B, z):
    nj = len(A); a, b = A.mean(), B.mean(); C = np.cov(A, B, ddof=1) / nj
    qa = b * b - z * z * C[1, 1]; qb = -2.0 * (a * b - z * z * C[0, 1]); qc = a * a - z * z * C[0, 0]
    disc = qb * qb - 4.0 * qa * qc
    if qa > 0 and disc > 0:
        r = np.sqrt(disc); return (-qb - r) / (2 * qa), (-qb + r) / (2 * qa), True
    return float("nan"), float("nan"), False

WINS6 = ["IS 2010-2017", "OOS 2018-26H1", "W1 2010-2013", "W2 2014-2017", W3, W4]
AB6 = {}
for w in WINS6:
    A = np.concatenate([A_B(bi, w, "Q5")[0] for bi in range(NB)])
    B = np.concatenate([A_B(bi, w, "Q5")[1] for bi in range(NB)])
    AB6[w] = (A, B)
P("## K2b. Bonferroni over the 15 pairs c110's own 6 windows make available")
P("")
P("| window | close(Q5) | nominal 95% Fieller | **Bonferroni Fieller (alpha=0.05/15, z=2.713)** |")
P("|---|---|---|---|")
F95, FBN = {}, {}
for w in WINS6:
    A, B = AB6[w]
    F95[w] = fieller(A, B, 1.959963985); FBN[w] = fieller(A, B, 2.7131)
    P(f"| {w} | {100*A.mean()/B.mean():+.0f}% | [{100*F95[w][0]:+.0f}, {100*F95[w][1]:+.0f}] | "
      f"[{100*FBN[w][0]:+.0f}, {100*FBN[w][1]:+.0f}] |")
P("")
def dj(f1, f2):
    return bool(f1[2] and f2[2] and (f1[1] < f2[0] or f2[1] < f1[0]))
n95 = sum(dj(F95[x], F95[y]) for x, y in itertools.combinations(WINS6, 2))
nbn = sum(dj(FBN[x], FBN[y]) for x, y in itertools.combinations(WINS6, 2))
w34_95, w34_bn = dj(F95[W3], F95[W4]), dj(FBN[W3], FBN[W4])
K2b_broken = not w34_bn
P(f"pairs disjoint at nominal 95% = **{n95}/15**;  under Bonferroni = **{nbn}/15**")
P(f"**W3 vs W4 specifically: nominal {'disjoint' if w34_95 else 'overlapping'}, "
  f"Bonferroni {'STILL disjoint' if w34_bn else 'OVERLAPPING'}**")
P(f"**K2b verdict: {'BROKEN' if K2b_broken else 'SURVIVED'}** "
  f"(prereg: BROKEN if the W3-W4 pair is not significant under Bonferroni)")
P("")
P("Caveat against myself: the W3/W4 pair was nominated by rf109 1-5 before c110 ran, so it is")
P("not purely a max-selection from these 15.  But rf109 1-5 itself came from splitting the OOS,")
P("and rf110a shows the 2021 boundary beats it -- the selection happened one level up.")
P("")

# ---------- K3' : the arithmetic of "6/6 windows" ----------------------------------
P("## K3'. the arithmetic of c110 1-4's \"6/6 windows have Sigma >= 1.15\"")
P("")
P("c110's six windows are IS 2010-2017, OOS 2018-26H1, W1 2010-2013, W2 2014-2017,")
P("W3 2018-2021, W4 2022-26H1.  **IS = W1 u W2 and OOS = W3 u W4 exactly**: the six windows")
P("are four disjoint samples plus two unions of them.  A sign statement over them is a sign")
P("statement over **n = 4**, not n = 6:  one-sided p = 2^-4 = **0.0625**, not 2^-6 = 0.0156.")
P("**c110 1-4's 'super-additivity is universal' was never significant at 5% even on its own terms.**")
P("")
sig_b = rfb["sums"]; halves = [k for k in sig_b]
nb_below = [k for k in sig_b if sig_b[k]["sigma"] < 1.0]
P(f"Adding my 8 disjoint 2-year halves (rf110b): Sigma < 1.00 in **{len(nb_below)}/8** "
  f"{nb_below};  normalised cut (rf110c): {rfc['sigma_below_1']}")
P("")

# ---------- denominator sign census ------------------------------------------------
P("## D. the denominator one level below c110's windows")
P("")
P("c110b D1 concluded \"every window has t_B >= 5.8, the mean denominator is far from zero")
P("everywhere\" -- from its own six windows.  One level down:")
P("")
P("**B comes from the `all` arm (scramble every nonzero bar), so it is a property of the WINDOW")
P("and does not depend on the quintile cut -- one B per year, two close(Q5) values.**")
P("")
P("| year | **B = mean(zeta_all) - zeta_real** | close(Q5) within-window cut | close(Q5) normalised cut |")
P("|---|---|---|---|")
wb = {k.split("|")[0]: v for k, v in rfb["close"].items() if k.endswith("|Q5") and k.startswith("Y")}
nd = {k: v for k, v in rfd["close"].items() if k.startswith("Y")}
rows, neg = [], 0
for w in sorted(set(wb) & set(nd)):
    B = wb[w]["Bbar"]
    assert abs(B - nd[w]["Bbar"]) < 1e-9, "B must be cut-independent"
    rows.append((w, B, wb[w]["close"], nd[w]["close"]))
    flag = ""
    if 0 <= B <= 0.03:
        flag = "  **<- denominator at/below 0.03**"
    if B < 0:
        neg += 1; flag = "  **<- DENOMINATOR IS NEGATIVE: there is no gap to apportion**"
    P(f"| {w} | {B:+.4f} | {100*wb[w]['close']:+.0f}% | {100*nd[w]['close']:+.0f}% |{flag}")
P("")
P(f"**{neg} of {len(rows)} single-year windows have a NEGATIVE denominator** (sign-scrambling")
P("LOWERS zeta rather than raising it).  `close` is defined as a share of a gap that, at this")
P("granularity, is not always positive.  Every `close` number in c105..c110 is conditional on a")
P("denominator sign that was only ever checked at the 4-year and 8-year granularity.")
P("")

json.dump(dict(K6=dict(per_block_gaps=gaps, pooled=pooled, band=band, broken=K6_broken),
               K2b=dict(nominal_disjoint_pairs=n95, bonferroni_disjoint_pairs=nbn,
                        w34_nominal=w34_95, w34_bonferroni=w34_bn, broken=K2b_broken),
               K3prime=dict(effective_n=4, p_one_sided=0.0625,
                            halves_below_1=nb_below, normcut_below_1=rfc["sigma_below_1"]),
               denominator_census=[dict(window=w, B=B, close_withincut=cw, close_normcut=cn)
                                   for w, B, cw, cn in rows],
               negative_denominator_cells=neg, inputs=["c110a_within_window_cut.json",
               "rf110a_boundary_scan.json", "rf110b_halfwindow.json", "rf110c_normcut.json",
               "rf110d_aggregation.json"], zeta_computed=False),
          open(os.path.join(D, "rf110e_reanalysis.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf110e_reanalysis_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/rf110e_reanalysis_result.md / .json")
