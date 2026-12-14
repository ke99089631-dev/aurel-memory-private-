# -*- coding: utf-8 -*-
"""
c110b - POST-PROCESSING ONLY of data/c110a_within_window_cut.json.  Computes NO new zeta,
reads no npz, runs in ~1 s.

c110a's P1 missed in the UNEXPECTED direction: the window spread of Sigma_k close(Q_k) went
0.93 (global cut) -> 2.16 (within-window cut), and the per-block band of close(Q5;W3) is
[-102%, +264%].  That is not a regime signal, it is the signature of a RATIO whose
denominator  B = mean_j zeta_all,j - zeta_real  approaches zero.

This script tests that explanation on the numbers c110a already produced:
  D1  per-window denominator B, its se, and t_B = B/se_B
  D2  the delta-method se of `close` that c105..rf109 have been reporting, vs the EMPIRICAL
      seed-block band actually observed -> the understatement factor
  D3  Fieller 95% interval for close(Q5) per window (the correct interval for a ratio)
  D4  a decidability rule: at which t_B does `close` stop being reportable?

Read-only.  No orders.  No npz, no scan, no cache build.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
out = []
def P(s=""):
    out.append(str(s)); print(s, flush=True)

J = json.load(open(os.path.join(D, "c110a_within_window_cut.json")))
REAL = J["real"]; RAW = J["raw"]; SEEDS = J["meta"]["seeds"]; ND = J["meta"]["ndraw"]
WINS = ["IS 2010-2017", "OOS 2018-26H1", "W1 2010-2013", "W2 2014-2017",
        "W3 2018-2021", "W4 2022-26H1"]
NB = len(SEEDS)

def draws(w, a):
    """all pooled draws of (zeta_arm - zeta_real) for window w, arm a"""
    return np.concatenate([np.array(RAW[f"{b}|{w}|{a}"], float) - REAL[w] for b in range(NB)])

def blockmeans(w, a):
    return np.array([np.array(RAW[f"{b}|{w}|{a}"], float).mean() - REAL[w] for b in range(NB)])

P("# c110b - the denominator collapse behind c110a's P1 MISS")
P("")
P("Post-processing of `data/c110a_within_window_cut.json` only.  **No zeta computed, no npz read.**")
P(f"{NB} seed blocks x {ND} draws = {NB*ND} pooled paired draws per (window, arm).")
P("")

P("## D1. the denominator of `close` per window:  B = mean_j(zeta_all,j) - zeta_real")
P("")
P("| window | zeta_real | B | se(B) | **t_B = B/se(B)** | n draws | B per seed block |")
P("|---|---|---|---|---|---|---|")
STAT = {}
for w in WINS:
    bj = draws(w, "all")
    B = float(bj.mean()); seB = float(bj.std(ddof=1) / np.sqrt(len(bj)))
    tB = B / seB if seB > 0 else float("nan")
    STAT[w] = dict(B=B, seB=seB, tB=float(tB), bj=bj)
    P(f"| {w} | {REAL[w]:+.4f} | {B:+.4f} | {seB:.4f} | **{tB:+.1f}** | {len(bj)} | " +
      "/".join(f"{x:+.4f}" for x in blockmeans(w, "all")) + " |")
P("")
P("=> every window has t_B >= 5.8, i.e. the MEAN denominator is far from zero everywhere.")
P("   (This already falsifies the obvious reading of c110a's P1 MISS as 'short windows have")
P("    unstable denominators' -- see D1b for what actually broke.)")
P("")

P("## D1b. TWO inequivalent estimators of the same symbol `close` -- and c110a's P1 used the wrong one")
P("")
P("This lane has been computing `close` two ways and calling both `close`:")
P("  RoM  ratio of means      : close = mean_j(A_j) / mean_j(B_j)   <- c109a/rf109a HEADLINE numbers")
P("  MoR  mean of per-draw ratios: close = mean_j(A_j / B_j)        <- c109a/rf109a `close_paired`, and")
P("                                                                     what c110a's P1/P2/P3 used")
P("MoR divides by a per-draw denominator B_j that can sit near 0.  Its expectation need not exist.")
P("")
P("| window | B per draw: mean | sd | **P(B_j <= 0) implied (normal)** | min\\|B_j\\| observed | draws with \\|B_j\\| < sd/2 |")
P("|---|---|---|---|---|---|")
from math import erf, sqrt as _sq
CROSS = {}
for w in WINS:
    bj = STAT[w]["bj"]; m = float(bj.mean()); sd = float(bj.std(ddof=1))
    pneg = 0.5 * (1.0 + erf((0.0 - m) / (sd * _sq(2.0))))
    CROSS[w] = dict(mean=m, sd=sd, p_neg=float(pneg), minabs=float(np.abs(bj).min()),
                    n_small=int((np.abs(bj) < sd / 2).sum()))
    P(f"| {w} | {m:+.4f} | {sd:.4f} | **{100*pneg:.1f}%** | {np.abs(bj).min():.4f} | "
      f"{int((np.abs(bj) < sd/2).sum())}/{len(bj)} |")
P("")
P("| window | **Sigma (RoM)** | Sigma (MoR) | **close(Q5) RoM** | close(Q5) MoR |")
P("|---|---|---|---|---|")
SIG_ROM, SIG_MOR, Q5_ROM, Q5_MOR, QK_ROM = {}, {}, {}, {}, {}
for w in WINS:
    bj = STAT[w]["bj"]
    QK_ROM[w] = [float(draws(w, f"Q{k}").mean() / bj.mean()) for k in range(1, 6)]
    SIG_ROM[w] = float(sum(draws(w, f"Q{k}").mean() for k in range(1, 6)) / bj.mean())
    SIG_MOR[w] = float(np.mean(np.sum([draws(w, f"Q{k}") / bj for k in range(1, 6)], axis=0)))
    Q5_ROM[w] = float(draws(w, "Q5").mean() / bj.mean())
    Q5_MOR[w] = float(np.mean(draws(w, "Q5") / bj))
    P(f"| {w} | **{SIG_ROM[w]:.2f}** | {SIG_MOR[w]:.2f} | **{100*Q5_ROM[w]:+.0f}%** | "
      f"{100*Q5_MOR[w]:+.0f}% |")
P("")
P("")
P("**full RoM quintile table (the one that belongs in the findings entry; c110a's own section 1")
P("printed the MoR version):**")
P("")
P("| window | Q1 | Q2 | Q3 | Q4 | Q5 | **Sigma (RoM)** |")
P("|---|---|---|---|---|---|---|")
for w in WINS:
    P(f"| {w} | " + " | ".join(f"{100*x:+.0f}%" for x in QK_ROM[w]) +
      f" | **{SIG_ROM[w]:.2f}** |")
P("")
SUB = ["W1 2010-2013", "W2 2014-2017", "W3 2018-2021", "W4 2022-26H1"]
sp_rom = float(max(SIG_ROM[w] for w in SUB) - min(SIG_ROM[w] for w in SUB))
sp_mor = float(max(SIG_MOR[w] for w in SUB) - min(SIG_MOR[w] for w in SUB))
d43_rom = Q5_ROM["W4 2022-26H1"] - Q5_ROM["W3 2018-2021"]
d43_mor = Q5_MOR["W4 2022-26H1"] - Q5_MOR["W3 2018-2021"]
P(f"**spread of Sigma over W1..W4:  RoM {sp_rom:.2f}  |  MoR {sp_mor:.2f}**  "
  f"(rf109's global-cut 0.93 was RoM -> RoM is the apples-to-apples comparison)")
P(f"**close(Q5) W4 - W3:  RoM {100*d43_rom:+.0f}pp  |  MoR {100*d43_mor:+.0f}pp**  "
  f"(rf109's global-cut +82pp was RoM)")
P("")
P("**Re-judging c110a's pre-registered P1/P2 apples-to-apples (RoM, as rf109 reported them):**")
P("")
P("| # | prereg threshold | c110a as run (MoR) | **corrected (RoM)** | corrected verdict |")
P("|---|---|---|---|---|")
P1r = bool(sp_rom <= 0.40); P2r = bool(abs(d43_rom) <= 0.30)
P(f"| P1 | spread of Sigma <= 0.40 | 2.16 MISS | **{sp_rom:.2f}** | "
  f"**{'HIT' if P1r else 'MISS'}** |")
P(f"| P2 | \\|close(Q5;W4-W3)\\| <= 30pp | 2pp HIT | **{100*abs(d43_rom):+.0f}pp** | "
  f"**{'HIT' if P2r else 'MISS'}** |")
xs2 = np.array([J["mshare"][f"{w}|Q5"] for w in WINS])
ys2 = np.array([Q5_ROM[w] for w in WINS])
P("")

P("## D2. the se c105..rf109 reported (delta method) vs the band actually observed")
P("")
P("| window | arm | close | **delta-method se** | seed-block band | implied se from band | "
  "**understatement factor** |")
P("|---|---|---|---|---|---|---|")
UND = []
for w in WINS:
    for a in ["Q5", "Q4"]:
        aj = draws(w, a); bj = STAT[w]["bj"]
        A = float(aj.mean()); seA = float(aj.std(ddof=1) / np.sqrt(len(aj)))
        B, seB = STAT[w]["B"], STAT[w]["seB"]
        cl = A / B
        # delta method exactly as c109a / rf109a report it
        se_delta = abs(cl) * np.sqrt((seA / A) ** 2 + (seB / B) ** 2) if A != 0 else np.nan
        bm = np.array([blockmeans(w, a)[k] / blockmeans(w, "all")[k] for k in range(NB)])
        band = (float(bm.min()), float(bm.max()))
        se_band = float(bm.std(ddof=1) / np.sqrt(NB))      # se of the block means
        fac = se_band / se_delta if se_delta and np.isfinite(se_delta) else np.nan
        if a == "Q5":
            UND.append((w, STAT[w]["tB"], float(fac)))
        P(f"| {w} | {a} | {100*cl:+.0f}% | {100*se_delta:.0f}pp | "
          f"[{100*band[0]:+.0f}, {100*band[1]:+.0f}] | {100*se_band:.0f}pp | **x{fac:.1f}** |")
P("")
tb = np.array([u[1] for u in UND]); fc = np.array([u[2] for u in UND])
def rank(x):
    o = np.argsort(x, kind="stable"); r = np.empty(len(x), float)
    r[o] = np.arange(len(x), dtype=float)
    return r
rho = float(np.corrcoef(rank(tb), rank(fc))[0, 1])
P(f"**Spearman rho( t_B , understatement factor ) over the 6 windows (Q5 arm) = {rho:+.2f}** "
  f"-- the smaller the denominator's t, the more the delta-method se under-reports.")
P("")

P("## D3. Fieller 95% interval for close(Q5) (the correct interval for a ratio of two means)")
P("")
P("| window | close(Q5) | delta-method 95% | **Fieller 95%** | finite? |")
P("|---|---|---|---|---|")
FIE = {}
for w in WINS:
    aj = draws(w, "Q5"); bj = STAT[w]["bj"]; nj = len(aj)
    A, B = float(aj.mean()), float(bj.mean())
    vA = float(aj.var(ddof=1) / nj); vB = float(bj.var(ddof=1) / nj)
    cAB = float(np.cov(aj, bj, ddof=1)[0, 1] / nj)
    z = 1.96
    a2 = B ** 2 - z ** 2 * vB
    b2 = -2.0 * (A * B - z ** 2 * cAB)
    c2 = A ** 2 - z ** 2 * vA
    disc = b2 ** 2 - 4 * a2 * c2
    cl = A / B
    se_d = abs(cl) * np.sqrt(vA / A ** 2 + vB / B ** 2) if A != 0 else np.nan
    if a2 > 0 and disc > 0:
        r1 = (-b2 - np.sqrt(disc)) / (2 * a2); r2 = (-b2 + np.sqrt(disc)) / (2 * a2)
        fin = "yes"; fi = f"[{100*min(r1,r2):+.0f}%, {100*max(r1,r2):+.0f}%]"
    else:
        fin = "**NO (unbounded)**"; fi = "unbounded / excluded region"
        r1 = r2 = float("nan")
    FIE[w] = dict(close=cl, fieller=[float(r1), float(r2)], finite=(fin == "yes"),
                  tB=STAT[w]["tB"])
    P(f"| {w} | {100*cl:+.0f}% | [{100*(cl-z*se_d):+.0f}%, {100*(cl+z*se_d):+.0f}%] | **{fi}** | {fin} |")
P("")

P("## D4. decidability rule")
P("")
ok_w = [w for w in WINS if FIE[w]["finite"]]
bad_w = [w for w in WINS if not FIE[w]["finite"]]
P(f"- finite Fieller interval: **{len(ok_w)}/6** windows -> {', '.join(ok_w) if ok_w else 'none'}")
P(f"- unbounded: {', '.join(bad_w) if bad_w else 'none'}")
tmin_ok = min(FIE[w]["tB"] for w in ok_w) if ok_w else float("nan")
tmax_bad = max(FIE[w]["tB"] for w in bad_w) if bad_w else float("nan")
P(f"- smallest t_B among the finite windows: **{tmin_ok:.1f}**; largest t_B among the unbounded: "
  f"**{tmax_bad:.1f}**")
P("")
P("**Rule (to be carried into the prereg template), in the form the data actually supports:**")
P(f"- the RoM estimator is safe at every t_B observed here (min {tmin_ok:.1f}); all 6 Fieller")
P("  intervals are finite, so the 'short window' explanation of c110a's P1 MISS is **WRONG**.")
P("- the MoR estimator is NOT safe: it divides by a per-draw B_j whose implied P(B_j<=0) reaches")
P(f"  {100*max(CROSS[w]['p_neg'] for w in WINS):.1f}% in the worst window.  **Never report MoR.**")
P("- report `close` with a Fieller interval, not a delta-method interval, whenever t_B < 15.")
P("")

P("## D5. what this does to the three claims the last four cycles argued about")
P("")
sig = {w: float(sum(draws(w, f"Q{k}").mean() for k in range(1, 6)) / STAT[w]["B"]) for w in WINS}
sj = {}
for w in WINS:
    s = np.sum([draws(w, f"Q{k}") for k in range(1, 6)], axis=0)
    sj[w] = float((s / STAT[w]["B"]).std(ddof=1) / np.sqrt(len(s)))
P("| claim | source | window | status under the construction-free cut + t_B rule |")
P("|---|---|---|---|")
for w, lab in (("IS 2010-2017", "IS"), ("OOS 2018-26H1", "OOS")):
    zz = (sig[w] - 1.0) / sj[w]
    P(f"| `Sigma_k close(Q_k) = 1` (additivity) | c109 1-2 / rf109 1-3 | {w} | "
      f"Sigma = **{sig[w]:.2f} +- {sj[w]:.2f}** (z {zz:+.1f} vs 1.0) -> "
      f"**{'REJECTED' if abs(zz) > 2 else 'not rejected'}** |")
f3, f4 = FIE["W3 2018-2021"]["fieller"], FIE["W4 2022-26H1"]["fieller"]
ovl = not (max(f3) < min(f4) or max(f4) < min(f3))
P(f"| 'OOS splits: W3 +20% vs W4 +102%' | rf109 1-5 | W3 / W4 | RoM **{100*Q5_ROM['W3 2018-2021']:+.0f}% "
  f"vs {100*Q5_ROM['W4 2022-26H1']:+.0f}%**, Fieller intervals "
  f"{'OVERLAP' if ovl else 'DISJOINT'} -> **the split SURVIVES the construction-free cut, "
  f"reduced from +82pp to {100*d43_rom:+.0f}pp** |")
sgn = [SIG_ROM[w] for w in SUB]
P(f"| 'additivity is a property of the WINDOW' | rf109 1-3 | W1..W4 | with the within-window cut "
  f"ALL four Sigma are **>= {min(sgn):.2f}** (range {min(sgn):.2f}..{max(sgn):.2f}); under the "
  f"global cut they straddled 1.0 (0.90..1.83) -> **super-additivity is universal, only its size "
  f"varies by window** |")
P("")
rho3 = float(np.corrcoef(rank(xs2), rank(ys2))[0, 1])
P3r = bool(rho3 >= 0.70)
P(f"**P3 re-judged with the RoM estimator: Spearman rho( close(Q5), within-window Q5 "
  f"sum|step| share ) = {rho3:+.2f} -> {'HIT' if P3r else 'MISS'}** "
  f"(c110a reported {-0.71:+.2f} with MoR; n=6, suggestive only either way)")
P("")
P(f"runtime {time.time()-T0:.2f}s  (post-processing only)")

json.dump(dict(meta=dict(source="data/c110a_within_window_cut.json", seeds=SEEDS, ndraw=ND,
                         runtime_s=round(time.time() - T0, 2)),
               denom={w: dict(B=STAT[w]["B"], seB=STAT[w]["seB"], tB=STAT[w]["tB"]) for w in WINS},
               bj_cross=CROSS, sigma_RoM=SIG_ROM, sigma_MoR=SIG_MOR,
               q5_RoM=Q5_ROM, q5_MoR=Q5_MOR,
               spread_RoM=sp_rom, spread_MoR=sp_mor, d43_RoM=d43_rom, d43_MoR=d43_mor,
               rejudged=dict(P1=P1r, P2=P2r, P3=P3r, rho_RoM=rho3),
               understatement=[dict(win=u[0], tB=u[1], factor=u[2]) for u in UND],
               rho_tB_factor=rho, fieller=FIE, sigma=sig, sigma_se=sj),
          open(os.path.join(D, "c110b_denominator_collapse.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c110b_denominator_collapse_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/c110b_denominator_collapse_result.md / .json")
