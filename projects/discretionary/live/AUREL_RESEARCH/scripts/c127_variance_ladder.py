# -*- coding: utf-8 -*-
"""c127 — Where does the regime live? Per-trade variance decomposition ladder.

Pre-registered in data/c127_prereg.md (written before any number was seen).
READ-ONLY on all caches. Writes only under AUREL_RESEARCH/data/.
No new scan, no per-bar cache build, no MT5, no orders.
"""
import json, os, sys
import numpy as np
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf126_common import (ROOT, rankdata, spearman, sp_p, qkey, sb, entry_sigma, xau_bars)

RNG = np.random.default_rng(20261221)
OUT = {}
L = []
def say(s=""):
    print(s); L.append(s)

# ---------------------------------------------------------------- load
d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]
et   = np.array([t["entry_time"] for t in tr], np.int64)
risk = np.array([t["risk"] for t in tr], float)
hold = np.array([t["hold"] for t in tr], float)
Rv   = np.array([t["R"] for t in tr], float)
K    = 48
mxK  = np.array([max(t["mfe"][:K + 1]) for t in tr], float)   # uniform K -> censoring-free
sig, ok_sig = entry_sigma(et, win=288)

Y = {
    "Y_R  (R)":            Rv,
    "Y_M  (max mfe K48)":  mxK,
    "Y_P  (1[mfe>=1.5])":  (mxK >= 1.5).astype(float),
    "Y_H  (hold)":         hold,
    "Y_psi(mfe*risk/sig)": mxK * risk / np.where(ok_sig, sig, np.nan),
}
say("# c127 — per-trade variance decomposition ladder")
say("generated=%s  trades=%d  frozen=%s" % (d["generated"], len(tr), d["frozen"]))
say("K (uniform reach window) = %d bars ; mfe array len: min=%d max=%d  (rf126/418: 49-truncated)"
    % (K, min(len(t["mfe"]) for t in tr), max(len(t["mfe"]) for t in tr)))
say("entry_sigma available for %d/%d trades (%.3f)" % (ok_sig.sum(), len(tr), ok_sig.mean()))
say()

# ---------------------------------------------------------------- level keys
dt = [datetime.fromtimestamp(int(t), tz=timezone.utc) for t in et]
lev = {
    "day":     np.array([x.toordinal() for x in dt]),
    "week":    np.array([x.toordinal() // 7 for x in dt]),
    "month":   np.array([x.year * 12 + x.month - 1 for x in dt]),
    "quarter": np.array([qkey(t) for t in et]),
    "half":    np.array([x.year * 2 + (x.month - 1) // 6 for x in dt]),
    "year":    np.array([x.year for x in dt]),
    "era4y":   np.array([(x.year - 2010) // 4 for x in dt]),
}
LEV_ORDER = ["day", "week", "month", "quarter", "half", "year", "era4y"]

# ---------------------------------------------------------------- ICC core
def cellstats(y, g):
    """per-cell n, sum, sumsq for finite y."""
    m = np.isfinite(y)
    y, g = y[m], g[m]
    u, inv = np.unique(g, return_inverse=True)
    n  = np.bincount(inv).astype(float)
    s1 = np.bincount(inv, weights=y)
    s2 = np.bincount(inv, weights=y * y)
    return u, n, s1, s2

def icc_from_cells(n, s1, s2):
    """Searle unbalanced one-way random-effects ICC from cell sufficient stats."""
    keep = n >= 2
    n, s1, s2 = n[keep], s1[keep], s2[keep]
    k = len(n); N = n.sum()
    if k < 2 or N - k < 2: return np.nan, np.nan, k, N
    cm = (s1 * s1 / n).sum()
    SSB = cm - s1.sum() ** 2 / N
    SSW = s2.sum() - cm
    MSB = SSB / (k - 1); MSW = SSW / (N - k)
    n0 = (N - (n * n).sum() / N) / (k - 1)
    icc = (MSB - MSW) / (MSB + (n0 - 1) * MSW) if (MSB + (n0 - 1) * MSW) != 0 else np.nan
    return float(icc), float(n0), int(k), float(N)

def icc_of(y, g, minn=2):
    m = np.isfinite(y)
    yy, gg = y[m], g[m]
    u, inv = np.unique(gg, return_inverse=True)
    n = np.bincount(inv).astype(float)
    big = np.isin(inv, np.where(n >= minn)[0])
    yy, gg = yy[big], gg[big]
    if len(yy) < 10: return dict(icc=np.nan, n0=np.nan, k=0, N=0)
    _, n, s1, s2 = cellstats(yy, gg)
    icc, n0, k, N = icc_from_cells(n, s1, s2)
    return dict(icc=icc, n0=n0, k=k, N=N)

def icc_boot(y, g, minn=2, B=1000):
    """90% band by resampling CELLS with replacement (block bootstrap)."""
    m = np.isfinite(y); yy, gg = y[m], g[m]
    u, inv = np.unique(gg, return_inverse=True)
    n = np.bincount(inv).astype(float)
    sel = np.where(n >= minn)[0]
    if len(sel) < 3: return (np.nan, np.nan)
    keep = np.isin(inv, sel); yy, gg = yy[keep], gg[keep]
    _, n, s1, s2 = cellstats(yy, gg)
    k = len(n); out = np.empty(B)
    for b in range(B):
        j = RNG.integers(0, k, k)
        out[b] = icc_from_cells(n[j], s1[j], s2[j])[0]
    return (float(np.nanpercentile(out, 5)), float(np.nanpercentile(out, 95)))

def icc_placebo(y, g, minn=2, B=200):
    """C2: shuffle cell labels keeping cell sizes -> null ICC distribution."""
    m = np.isfinite(y); yy, gg = y[m], g[m]
    u, inv = np.unique(gg, return_inverse=True)
    n = np.bincount(inv).astype(float)
    sel = np.where(n >= minn)[0]
    keep = np.isin(inv, sel); yy, inv2 = yy[keep], inv[keep]
    u2, inv2 = np.unique(inv2, return_inverse=True)
    nn = np.bincount(inv2).astype(float)
    obs = icc_from_cells(*cellstats(yy, inv2)[1:])[0]
    nul = np.empty(B)
    for b in range(B):
        p = RNG.permutation(len(yy))
        ys = yy[p]
        s1 = np.bincount(inv2, weights=ys); s2 = np.bincount(inv2, weights=ys * ys)
        nul[b] = icc_from_cells(nn, s1, s2)[0]
    return obs, float(np.nanmean(nul)), float(np.nanpercentile(nul, 95)), float((nul >= obs).mean())

def mde_icc(icc, n0, k):
    v = 2 * (1 - icc) ** 2 * (1 + (n0 - 1) * icc) ** 2 / (n0 * (n0 - 1) * (k - 1))
    return float(np.sqrt(v))

# ---------------------------------------------------------------- MDE FIRST (methodology 408)
say("## 0. MDE printed BEFORE results (methodology 408)")
q = lev["quarter"]
probe = icc_of(Rv, q, minn=30)
say("quarter cells (minn=30): k=%d  n0=%.1f  N=%.0f" % (probe["k"], probe["n0"], probe["N"]))
for trial in (0.005, 0.05):
    se = mde_icc(trial, probe["n0"], probe["k"])
    say("  SE(ICC | ICC=%.3f) = %.5f   -> 1.645*SE = %.5f" % (trial, se, 1.645 * se))
say("  prereg A1 threshold 0.01 (band upper <0.03): reachable? %s"
    % ("YES" if 1.645 * mde_icc(0.005, probe["n0"], probe["k"]) < 0.01 else "NO"))
say("  prereg A2 lower bound 0.01: reachable? %s"
    % ("YES" if 1.645 * mde_icc(0.05, probe["n0"], probe["k"]) < 0.04 else "NO"))
say()
OUT["mde"] = dict(k=probe["k"], n0=probe["n0"], N=probe["N"],
                  se_at_0005=mde_icc(0.005, probe["n0"], probe["k"]),
                  se_at_005=mde_icc(0.05, probe["n0"], probe["k"]))

# ---------------------------------------------------------------- 1. the ladder
say("## 1. ICC ladder (minn=2 ; prereg said minn=30 which is degenerate for day/week -> DEVIATION, see §6)")
say("%-22s | %s" % ("outcome", " | ".join("%-13s" % l for l in LEV_ORDER)))
ladder = {}
for name, y in Y.items():
    row = []
    ladder[name] = {}
    for l in LEV_ORDER:
        r = icc_of(y, lev[l], minn=2)
        ladder[name][l] = r
        row.append("%+.4f(k%d)" % (r["icc"], r["k"]) if np.isfinite(r["icc"]) else "nan")
    say("%-22s | %s" % (name, " | ".join("%-13s" % c for c in row)))
say()
say("cell sizes n0 by level: " + "  ".join("%s=%.1f" % (l, ladder["Y_R  (R)"][l]["n0"]) for l in LEV_ORDER))
say()
OUT["ladder"] = {k: {l: v[l] for l in LEV_ORDER} for k, v in ladder.items()}

# prereg-literal (minn=30) ladder for the coarse levels
say("## 1b. prereg-literal minn=30 (coarse levels only)")
lad30 = {}
for name, y in Y.items():
    row = []; lad30[name] = {}
    for l in LEV_ORDER:
        r = icc_of(y, lev[l], minn=30); lad30[name][l] = r
        row.append("%+.4f(k%d)" % (r["icc"], r["k"]) if np.isfinite(r["icc"]) and r["k"] >= 2 else "--")
    say("%-22s | %s" % (name, " | ".join("%-13s" % c for c in row)))
say()
OUT["ladder_minn30"] = {k: {l: v[l] for l in LEV_ORDER} for k, v in lad30.items()}

# ---------------------------------------------------------------- 2. A1/A2 with bands + placebo
say("## 2. A1 / A2 — quarter-level ICC with 90% band and size-preserving placebo (C2)")
say("%-22s | %8s | %-20s | %8s | %8s | %6s" % ("outcome", "ICC_q", "90% band", "null mean", "null p95", "p"))
a12 = {}
for name, y in Y.items():
    r = icc_of(y, q, minn=30)
    lo, hi = icc_boot(y, q, minn=30, B=1000)
    obs, nm, np95, pv = icc_placebo(y, q, minn=30, B=200)
    a12[name] = dict(icc=r["icc"], lo=lo, hi=hi, null_mean=nm, null_p95=np95, p=pv, k=r["k"], n0=r["n0"])
    say("%-22s | %+8.4f | [%+.4f,%+.4f] | %+8.4f | %+8.4f | %6.3f"
        % (name, r["icc"], lo, hi, nm, np95, pv))
OUT["A12"] = a12
A1 = a12["Y_R  (R)"]
say()
say("A1 (ICC_q(R) < 0.010 and band upper < 0.030): ICC=%.5f upper=%.5f -> %s"
    % (A1["icc"], A1["hi"], "HIT" if (A1["icc"] < 0.010 and A1["hi"] < 0.030) else "MISS"))
A2 = a12["Y_M  (max mfe K48)"]
say("A2 (0.010 <= ICC_q(Y_M) <= 0.200 and band lower > null p95): ICC=%.5f lower=%.5f nullp95=%.5f -> %s"
    % (A2["icc"], A2["lo"], A2["null_p95"],
       "HIT" if (0.010 <= A2["icc"] <= 0.200 and A2["lo"] > A2["null_p95"]) else "MISS"))
say()

# ---------------------------------------------------------------- 3. A3 Spearman-Brown reconstruction
def halfmeans(y, g, mode, minn=30):
    """returns (m1, m2) arrays of half-cell means across cells, split by `mode`."""
    m = np.isfinite(y); yy, gg = y[m], g[m]
    u, inv = np.unique(gg, return_inverse=True)
    n = np.bincount(inv).astype(float)
    sel = np.where(n >= minn)[0]
    o1, o2 = [], []
    for ci in sel:
        idx = np.where(inv == ci)[0]
        if mode == "oddeven":   a, b = idx[0::2], idx[1::2]
        elif mode == "random":
            p = RNG.permutation(len(idx)); a, b = idx[p[:len(idx) // 2]], idx[p[len(idx) // 2:]]
        elif mode == "halves":  a, b = idx[:len(idx) // 2], idx[len(idx) // 2:]
        if len(a) < 3 or len(b) < 3: continue
        o1.append(yy[a].mean()); o2.append(yy[b].mean())
    return np.array(o1), np.array(o2)

say("## 3. A3 ★ — IS-only ICC  --SB-->  predicted OOS cell-mean reliability  vs  measured OOS reliability")
is_m = lev["year"] < 2019
oos_m = ~is_m
say("%-22s | %8s | %7s | %9s | %8s %8s %8s | %8s | %7s"
    % ("outcome", "ICC_IS", "n0_OOS", "r_hat(SB)", "oddeven", "random", "halves", "median", "|diff|"))
a3 = {}
for name, y in Y.items():
    ri = icc_of(y[is_m], q[is_m], minn=30)
    ro = icc_of(y[oos_m], q[oos_m], minn=30)
    n0o = ro["n0"]
    rhat = n0o * ri["icc"] / (1 + (n0o - 1) * ri["icc"]) if np.isfinite(ri["icc"]) else np.nan
    meas = {}
    for mode in ("oddeven", "random", "halves"):
        m1, m2 = halfmeans(y[oos_m], q[oos_m], mode, minn=30)
        meas[mode] = sb(spearman(m1, m2)) if len(m1) >= 5 else np.nan
    med = float(np.nanmedian(list(meas.values())))
    a3[name] = dict(icc_is=ri["icc"], icc_oos=ro["icc"], n0_oos=n0o, rhat=rhat,
                    meas=meas, median=med, diff=abs(rhat - med),
                    spread=float(np.nanmax(list(meas.values())) - np.nanmin(list(meas.values()))))
    say("%-22s | %+8.4f | %7.1f | %+9.4f | %+8.3f %+8.3f %+8.3f | %+8.3f | %7.3f"
        % (name, ri["icc"], n0o, rhat, meas["oddeven"], meas["random"], meas["halves"], med, abs(rhat - med)))
OUT["A3"] = a3
hitR = a3["Y_R  (R)"]["diff"] <= 0.15
hitM = a3["Y_M  (max mfe K48)"]["diff"] <= 0.15
say()
say("A3 (|r_hat - measured median| <= 0.15 for BOTH Y_R and Y_M): Y_R=%.3f Y_M=%.3f -> %s"
    % (a3["Y_R  (R)"]["diff"], a3["Y_M  (max mfe K48)"]["diff"], "HIT" if (hitR and hitM) else "MISS"))
say("C3 (3-split spread; >0.3 => 'not measurable'): " +
    "  ".join("%s=%.3f" % (k.split()[0], v["spread"]) for k, v in a3.items()))
say()

# ---------------------------------------------------------------- 4. A4 oracle ceiling
say("## 4. A4 — ceiling of a PERFECT quarterly oracle (most generous: terciles cut on realised cell means)")
say("%-22s | %8s | %9s | %9s | %9s | %9s" % ("outcome", "sd_trade", "orac T3-T1", "in sd units", "theory(ICC)", "noise infl."))
a4 = {}
for name, y in Y.items():
    m = np.isfinite(y); yy, gg = y[m], q[m]
    u, inv = np.unique(gg, return_inverse=True)
    n = np.bincount(inv).astype(float)
    sel = np.where(n >= 30)[0]
    keep = np.isin(inv, sel); yy2, inv2 = yy[keep], inv[keep]
    cm = np.array([yy2[inv2 == c].mean() for c in sel])
    o = np.argsort(cm); t = len(sel) // 3
    lo_c, hi_c = sel[o[:t]], sel[o[-t:]]
    g1 = yy2[np.isin(inv2, lo_c)]; g3 = yy2[np.isin(inv2, hi_c)]
    sd = yy2.std(ddof=1)
    gain = g3.mean() - g1.mean()
    iccq = a12[name]["icc"]
    theo = 2.1803 * np.sqrt(max(0.0, iccq)) * sd   # E[T3-T1] for normal latent cell effect
    a4[name] = dict(sd=sd, gain=gain, gain_sd=gain / sd, theory=theo,
                    infl=(gain / theo if theo > 0 else np.inf))
    say("%-22s | %8.4f | %+9.4f | %+9.4f | %+9.4f | %9.2fx"
        % (name, sd, gain, gain / sd, theo, a4[name]["infl"]))
OUT["A4"] = a4
say()
say("A4 (oracle T3-T1 for Y_R <= 0.10*sd): %.4f sd -> %s"
    % (a4["Y_R  (R)"]["gain_sd"], "HIT" if a4["Y_R  (R)"]["gain_sd"] <= 0.10 else "MISS"))
say()

# ---------------------------------------------------------------- 5. A5 + C1 overlap knife
say("## 5. A5 — ladder slope, and C1 (the pre-declared main refutation): is the fine level overlap, not regime?")
r_day = ladder["Y_M  (max mfe K48)"]["day"]["icc"]
r_q   = ladder["Y_M  (max mfe K48)"]["quarter"]["icc"]
say("ICC_day(Y_M)=%.4f  ICC_quarter(Y_M)=%.4f  ratio=%.2f -> A5 (ratio>=3) %s"
    % (r_day, r_q, r_day / r_q if r_q > 0 else np.nan, "HIT" if (r_q > 0 and r_day / r_q >= 3) else "MISS"))
mono = [ladder["Y_M  (max mfe K48)"][l]["icc"] for l in LEV_ORDER]
say("monotone non-increasing across 7 levels? %s   (%s)"
    % (all(mono[i] >= mono[i + 1] - 1e-9 for i in range(len(mono) - 1)),
       " > ".join("%.4f" % v for v in mono)))
say()
c1 = {}
for sep_h, tag in ((4, "4h (=48 M5 bars clock)"), (12, "12h (conservative)")):
    sep = sep_h * 3600
    order = np.argsort(et)
    keepmask = np.zeros(len(et), bool)
    last_day, last_t = None, -1
    for i in order:
        dkey = lev["day"][i]
        if dkey != last_day:
            keepmask[i] = True; last_day = dkey; last_t = et[i]
        elif et[i] - last_t > sep:
            keepmask[i] = True; last_t = et[i]
    sub = {}
    for name in ("Y_M  (max mfe K48)", "Y_R  (R)", "Y_H  (hold)"):
        y = Y[name]
        r_all = icc_of(y[keepmask], lev["day"][keepmask], minn=2)
        sub[name] = r_all
    c1[tag] = {k: v for k, v in sub.items()}
    say("C1 sep>%s: kept %d/%d trades (%.3f) | " % (tag, keepmask.sum(), len(et), keepmask.mean())
        + "  ".join("%s ICC_day=%+.4f(k%d,n0=%.2f)" % (k.split()[0], v["icc"], v["k"], v["n0"])
                    for k, v in sub.items()))
OUT["C1"] = {k: {kk: vv for kk, vv in v.items()} for k, v in c1.items()}
say()

# ---------------------------------------------------------------- 6. C4 era subsets
say("## 6. C4 — ICC_quarter by era (D2: never read a 16y pooled number as the edge)")
say("%-22s | %s" % ("outcome", " | ".join("%-16s" % e for e in ("2010-2013", "2014-2017", "2018-2021", "2022-2026"))))
yr = lev["year"]
eras = [(2010, 2014), (2014, 2018), (2018, 2022), (2022, 2027)]
c4 = {}
for name, y in Y.items():
    row = []; c4[name] = []
    for a, b in eras:
        m = (yr >= a) & (yr < b)
        r = icc_of(y[m], q[m], minn=30)
        c4[name].append(r)
        row.append("%+.4f(k%d)" % (r["icc"], r["k"]))
    say("%-22s | %s" % (name, " | ".join("%-16s" % c for c in row)))
OUT["C4"] = c4
say()

# ---------------------------------------------------------------- 7. summary
say("## 7. pre-registered verdict table")
verd = {
    "A1 ICC_q(R)<0.01 & upper<0.03":      "HIT" if (A1["icc"] < 0.010 and A1["hi"] < 0.030) else "MISS",
    "A2 0.01<=ICC_q(Y_M)<=0.20 & >null":  "HIT" if (0.010 <= A2["icc"] <= 0.200 and A2["lo"] > A2["null_p95"]) else "MISS",
    "A3 SB reconstruction both <=0.15":   "HIT" if (hitR and hitM) else "MISS",
    "A4 oracle(Y_R)<=0.10sd":             "HIT" if a4["Y_R  (R)"]["gain_sd"] <= 0.10 else "MISS",
    "A5 ICC_day/ICC_q(Y_M)>=3":           "HIT" if (r_q > 0 and r_day / r_q >= 3) else "MISS",
}
for k, v in verd.items(): say("  %-36s %s" % (k, v))
say("  TOTAL HIT = %d / 5" % sum(v == "HIT" for v in verd.values()))
OUT["verdict"] = verd

os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
json.dump(OUT, open(os.path.join(ROOT, "data", "c127_variance_ladder.json"), "w"),
          indent=1, default=lambda o: None if (isinstance(o, float) and not np.isfinite(o)) else float(o))
open(os.path.join(ROOT, "data", "c127_variance_ladder_log.txt"), "w", encoding="utf-8").write("\n".join(L))
print("\n[written] data/c127_variance_ladder.json + _log.txt")
