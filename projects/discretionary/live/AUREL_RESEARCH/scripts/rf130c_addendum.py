# -*- coding: utf-8 -*-
"""rf130 addendum: (1) consistency assert for the A5 repair, (2) the LITERAL pre-registered
A5 (full-path subset only) with block-bootstrap inference - reported even though it missed,
(3) binomial p for the year sign test, (4) c130 sec.6 tail table recomputed under the repair.
READ-ONLY.  No orders.  No MT5.  No new scan.
"""
import time
import numpy as np
from math import comb
import rf130_common as C

T0 = time.time()
L = []
def say(s):
    print(s); L.append(s)

d = C.load()
n = d["n"]
R, risk, year, exitr, fp = d["R"], d["risk"], d["year"], d["exit_reason"], d["full_path"]
MFE, MAE, _ = C.paths(d["tr"])
b_SL = np.array([C.first_cross(m, 1.0) for m in MAE], np.int64)
res = {}

def rule_B(T, repair="none"):
    b_TP = np.array([C.first_cross(m, T) for m in MFE], np.int64)
    rb = R.copy()
    hit_tp = (b_TP < b_SL) & (b_TP < C.INF)
    hit_sl = (b_SL <= b_TP) & (b_SL < C.INF)
    rb[hit_tp] = T; rb[hit_sl] = -1.0
    fb = ~hit_tp & ~hit_sl
    ex = np.zeros(n, bool)
    if repair == "known":
        ex = fb & (~fp) & (exitr != "SL") & (R > T)
        rb[ex] = T
    return rb, hit_tp, hit_sl, fb, ex

# (1) consistency: a FULL path that ends above T must have crossed T -> never in fallback
say("=== 1. consistency assert for the A5 repair ===")
for T in (0.5, 1.0, 2.0, 3.0, 4.0):
    _, _, _, fb, ex = rule_B(T, "known")
    bad = int((fp & fb & (R > T)).sum())
    say(f"  T={T}: full-path trades in fallback with R>T = {bad} (must be 0) | "
        f"known repairs (truncated, non-SL, R>T) = {int(ex.sum())}")
    assert bad == 0, "repair logic inconsistent"
res["consistency_assert"] = "PASS"

# (2) the LITERAL pre-registered A5: restrict to hold<=49 and re-measure
say("\n=== 2. LITERAL pre-registered A5 (full-path subset only) - the attack as frozen ===")
lit = {}
for T in (1.0, 2.0, 3.0):
    rb, *_ = rule_B(T)
    D = rb - R
    for lbl, m in (("OOS", d["m_oos"]), ("RECENT", d["m_rec"])):
        sub = m & fp
        Dv = D[sub]
        Lb = C.acf_block_len(Dv)
        b = C.block_boot_mean(Dv, n_boot=3000, L=Lb)
        full = C.block_boot_mean(D[m], n_boot=3000, L=C.acf_block_len(D[m]))
        lit[f"T{T}_{lbl}"] = {"fullpath": b, "all": full}
        say(f"  T={T} {lbl:7s} | ALL n={full['n']:5d} gain {full['mean']:+.5f} z={full['z']:+.2f} "
            f"p={full['p_two']:.4f}  ||  hold<=49 only n={b['n']:5d} gain {b['mean']:+.5f} "
            f"z={b['z']:+.2f} p={b['p_two']:.4f}")
say("  -> the literal A5 MISSES: the gain is essentially unchanged inside the full-path stratum.")
res["A5_literal_fullpath"] = lit

# (3) binomial p for the year sign test
say("\n=== 3. year sign test ===")
def binom_p(k, N):
    return float(sum(comb(N, i) for i in range(k, N + 1)) / 2 ** N)
rb0, *_ = rule_B(2.0); rb1, *_ = rule_B(2.0, "known")
D0, D1 = rb0 - R, rb1 - R
yrs = sorted(set(year[d["ok"]].tolist()))
k0 = sum(float(D0[d["ok"] & (year == y)].mean()) > 0 for y in yrs)
k1 = sum(float(D1[d["ok"] & (year == y)].mean()) > 0 for y in yrs)
res["year_sign"] = {"N": len(yrs), "k_c130": k0, "p_c130": binom_p(k0, len(yrs)),
                    "k_repaired": k1, "p_repaired": binom_p(k1, len(yrs))}
say(f"  T=2, all years (n={len(yrs)}): c130 {k0}/{len(yrs)} positive, one-sided binomial "
    f"p={binom_p(k0, len(yrs)):.3f}  ->  repaired {k1}/{len(yrs)} positive, p={binom_p(k1, len(yrs)):.3f}")

# (4) c130 sec.6 tail table, recomputed under the repair
say("\n=== 4. c130 sec.6 'most serious refutation' table, recomputed under the A5 repair ===")
tail = {}
for tag, Dv in (("c130", D0), ("repaired", D1)):
    aff = d["m_oos"] & (np.abs(Dv) > 1e-9)
    x = Dv[aff]
    srt = np.sort(np.abs(x))[::-1]
    top10 = srt[:max(1, len(srt) // 10)]
    sign_top = x[np.argsort(-np.abs(x))][:max(1, len(x) // 10)]
    tail[tag] = {"n_affected": int(aff.sum()), "mean": float(x.mean()),
                 "median": float(np.median(x)), "frac_improved": float((x > 0).mean()),
                 "top10pct_share_of_sum": float(sign_top.sum() / x.sum()) if x.sum() != 0 else None,
                 "mean_in_spreads": float(x.mean() / (C.TRIG_SPREAD / np.median(risk[aff])))}
    v = tail[tag]
    say(f"  {tag:9s} affected n={v['n_affected']:4d} | mean {v['mean']:+.4f}R "
        f"({v['mean_in_spreads']:+.2f} spreads) | median {v['median']:+.4f}R | improved "
        f"{v['frac_improved']:.3f} | top-10% carry {v['top10pct_share_of_sum']:.3f}")
res["tail_table"] = tail

res["runtime_s"] = round(time.time() - T0, 1)
C.save(res, "rf130c_addendum", L)
say(f"[done] {res['runtime_s']}s")
