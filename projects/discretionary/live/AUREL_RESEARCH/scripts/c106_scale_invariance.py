# -*- coding: utf-8 -*-
"""
AUREL research cycle106 (exploration): does the wall mechanism have an intrinsic scale?
Read-only. Joins the two LIVE forward ledgers (M5 lane / M15 lane) and compares
DIMENSIONLESS path functionals in the overlapping regime window.
Pre-registration: AUREL_RESEARCH/data/c106_prereg.md  (written before any test stat was seen)
"""
import json, os, sys, math, random
import numpy as np
from collections import Counter, defaultdict
from scipy import stats

LIVE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
OUT = os.path.join(LIVE, "AUREL_RESEARCH", "data")
SPREAD_USD = 0.16  # cycle4 measured (open-session mode of 0.15/0.16)

def load(fn):
    """returns dict id -> merged record (setup fields + last update fields)"""
    setups, upd = {}, defaultdict(dict)
    for line in open(os.path.join(LIVE, fn), encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("kind") == "setup":
            setups[d["id"]] = d
        elif d.get("kind") == "update":
            t = d.get("target")
            if t is None:
                continue
            for k, v in d.items():
                if k in ("kind", "target", "logged_at"):
                    continue
                upd[t][k] = v
    recs = []
    for sid, s in setups.items():
        u = upd.get(sid, {})
        if u.get("status") != "closed" or "R" not in u:
            continue
        entry = u.get("entry", s.get("entry"))
        sl = s.get("sl")
        if entry is None or sl is None:
            continue
        risk = abs(float(entry) - float(sl))
        if risk <= 0:
            continue
        recs.append(dict(
            id=sid, side=s.get("side"), wall_kind=s.get("wall_kind"), zone=s.get("zone"),
            entry_mode=s.get("entry_mode"), jst_hour=s.get("jst_hour"),
            entry=float(entry), sl=float(sl), risk=risk,
            entry_time=int(u.get("entry_time") or 0), exit_time=int(u.get("exit_time") or 0),
            R=float(u["R"]), exit_reason=u.get("exit_reason"),
            mfe_R=float(u.get("mfe_R", np.nan)), mae_R=float(u.get("mae_R", np.nan)),
            hold_bars=float(u.get("hold_bars", np.nan)),
            price=float(entry),
        ))
    return recs

def arr(recs, key):
    return np.array([r[key] for r in recs], dtype=float)

res = {"prereg": "data/c106_prereg.md", "spread_usd_assumed": SPREAD_USD}

m5 = load("setup_ledger.jsonl")
m15 = load("setup_ledger_15m.jsonl")

# ---------- STEP A: things printed BEFORE any test statistic ----------
print("=" * 78)
print("STEP A (printed before any test statistic) -- census")
for nm, rs in (("M5", m5), ("M15", m15)):
    et = sorted(r["entry_time"] for r in rs if r["entry_time"] > 0)
    print(f"  {nm}: closed n={len(rs)}  entry_time range={et[0]}..{et[-1]}")
    res[f"{nm}_n_closed"] = len(rs)
    res[f"{nm}_entry_time_min"] = et[0]
    res[f"{nm}_entry_time_max"] = et[-1]

t0 = max(min(r["entry_time"] for r in m5 if r["entry_time"] > 0),
         min(r["entry_time"] for r in m15 if r["entry_time"] > 0))
m5o = [r for r in m5 if r["entry_time"] >= t0]
m15o = [r for r in m15 if r["entry_time"] >= t0]
print(f"  overlap starts at entry_time={t0}  -> M5 n={len(m5o)}  M15 n={len(m15o)}")
res["overlap_t0"] = t0
res["M5_n_overlap"] = len(m5o)
res["M15_n_overlap"] = len(m15o)

# P1: scale factor k  (level statistic: estimating k IS the purpose)
k_abs = float(np.median(arr(m15o, "risk"))) / float(np.median(arr(m5o, "risk")))
# also in bp of price, to remove any price-level drift between the windows
bp5 = arr(m5o, "risk") / arr(m5o, "price") * 1e4
bp15 = arr(m15o, "risk") / arr(m15o, "price") * 1e4
k_bp = float(np.median(bp15)) / float(np.median(bp5))
print(f"  P1 scale factor: median risk USD  M5={np.median(arr(m5o,'risk')):.3f}  "
      f"M15={np.median(arr(m15o,'risk')):.3f}  k_abs={k_abs:.3f}")
print(f"     median risk bp   M5={np.median(bp5):.2f}  M15={np.median(bp15):.2f}  k_bp={k_bp:.3f}")
res["P1"] = dict(med_risk_usd_M5=float(np.median(arr(m5o, "risk"))),
                 med_risk_usd_M15=float(np.median(arr(m15o, "risk"))),
                 med_risk_bp_M5=float(np.median(bp5)), med_risk_bp_M15=float(np.median(bp15)),
                 k_abs=k_abs, k_bp=k_bp, predicted_range=[1.5, 3.0], brownian=math.sqrt(3))

# P5: composition
print("  P5 composition:")
for fld in ("wall_kind", "zone", "entry_mode", "side", "exit_reason"):
    c5 = Counter(r[fld] for r in m5o)
    c15 = Counter(r[fld] for r in m15o)
    print(f"     {fld:11s} M5={dict(c5)}  M15={dict(c15)}")
    res.setdefault("P5_composition", {})[fld] = {"M5": {str(a): b for a, b in c5.items()},
                                                 "M15": {str(a): b for a, b in c15.items()}}

# P4: dimensionless cost
cost5 = SPREAD_USD / float(np.median(arr(m5o, "risk")))
cost15 = SPREAD_USD / float(np.median(arr(m15o, "risk")))
print(f"  P4 cost_R(spread only): M5={cost5:.4f}R  M15={cost15:.4f}R  ratio={cost15/cost5:.3f} (pred 1/k={1/k_abs:.3f})")
res["P4"] = dict(cost_R_M5=cost5, cost_R_M15=cost15, ratio=cost15 / cost5, inv_k=1 / k_abs)

# design-failure gates
design_fail = []
if k_abs < 1.2:
    design_fail.append(f"k_abs={k_abs:.3f} < 1.2 (same levels)")
if len(m15o) < 60:
    design_fail.append(f"M15 overlap n={len(m15o)} < 60")
res["design_fail"] = design_fail
print(f"  design-failure gates: {design_fail if design_fail else 'PASSED (experiment is admissible)'}")

# ---------- STEP B: in-sample / out-of-sample split ----------
med_t = int(np.median([r["entry_time"] for r in m15o]))
res["split_t"] = med_t
windows = {
    "IS": (lambda r: r["entry_time"] < med_t),
    "OOS": (lambda r: r["entry_time"] >= med_t),
    "POOL": (lambda r: True),
}

FAMILY = ["KS_mfe_given_SL", "KS_mae_given_TP", "KS_hold_bars", "z_TP_rate"]
ALPHA = 0.05 / 4

def family_tests(a5, a15):
    """a5,a15 = lists of records. returns dict name -> (stat, p, direction)"""
    out = {}
    x = np.array([r["mfe_R"] for r in a5 if r["exit_reason"] == "SL" and np.isfinite(r["mfe_R"])])
    y = np.array([r["mfe_R"] for r in a15 if r["exit_reason"] == "SL" and np.isfinite(r["mfe_R"])])
    out["KS_mfe_given_SL"] = _ks(x, y)
    x = np.array([r["mae_R"] for r in a5 if r["exit_reason"] == "TP" and np.isfinite(r["mae_R"])])
    y = np.array([r["mae_R"] for r in a15 if r["exit_reason"] == "TP" and np.isfinite(r["mae_R"])])
    out["KS_mae_given_TP"] = _ks(x, y)
    x = np.array([r["hold_bars"] for r in a5 if np.isfinite(r["hold_bars"])])
    y = np.array([r["hold_bars"] for r in a15 if np.isfinite(r["hold_bars"])])
    out["KS_hold_bars"] = _ks(x, y)
    n5, n15 = len(a5), len(a15)
    t5 = sum(1 for r in a5 if r["exit_reason"] == "TP")
    t15 = sum(1 for r in a15 if r["exit_reason"] == "TP")
    out["z_TP_rate"] = _ztest(t5, n5, t15, n15)
    return out

def _ks(x, y):
    if len(x) < 8 or len(y) < 8:
        return dict(n5=len(x), n15=len(y), stat=float("nan"), p=float("nan"), dir=0,
                    med5=float(np.median(x)) if len(x) else None,
                    med15=float(np.median(y)) if len(y) else None)
    s, p = stats.ks_2samp(x, y)
    return dict(n5=len(x), n15=len(y), stat=float(s), p=float(p),
                dir=int(np.sign(np.median(y) - np.median(x))),
                med5=float(np.median(x)), med15=float(np.median(y)))

def _ztest(k1, n1, k2, n2):
    if n1 < 8 or n2 < 8:
        return dict(n5=n1, n15=n2, stat=float("nan"), p=float("nan"), dir=0)
    p1, p2 = k1 / n1, k2 / n2
    pp = (k1 + k2) / (n1 + n2)
    se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    z = (p2 - p1) / se if se > 0 else 0.0
    return dict(n5=n1, n15=n2, rate5=p1, rate15=p2, stat=float(z),
                p=float(2 * (1 - stats.norm.cdf(abs(z)))), dir=int(np.sign(p2 - p1)))

print("=" * 78)
print("STEP B -- family of 4 dimensionless tests, per window (Bonferroni alpha=%.4f)" % ALPHA)
res["family"] = {}
for wname, f in windows.items():
    a5 = [r for r in m5o if f(r)]
    a15 = [r for r in m15o if f(r)]
    ft = family_tests(a5, a15)
    res["family"][wname] = {"n5": len(a5), "n15": len(a15), "tests": ft}
    print(f"  [{wname}] n5={len(a5)} n15={len(a15)}")
    for nm in FAMILY:
        d = ft[nm]
        flag = "FAIL(reject self-similarity)" if (d["p"] == d["p"] and d["p"] < ALPHA) else "ok"
        extra = ""
        if "med5" in d and d["med5"] is not None:
            extra = f" med {d['med5']:.3f}->{d['med15']:.3f}"
        if "rate5" in d:
            extra = f" rate {d['rate5']:.3f}->{d['rate15']:.3f}"
        print(f"     {nm:18s} n={d['n5']:4d}/{d['n15']:4d} stat={d['stat']:+.3f} p={d['p']:.4f} "
              f"dir={d['dir']:+d}{extra}  {flag}")

# reproducibility rule: same test rejected in BOTH IS and OOS with same sign
reject = []
for nm in FAMILY:
    a, b = res["family"]["IS"]["tests"][nm], res["family"]["OOS"]["tests"][nm]
    if (a["p"] == a["p"] and b["p"] == b["p"] and a["p"] < ALPHA and b["p"] < ALPHA
            and a["dir"] == b["dir"] and a["dir"] != 0):
        reject.append(nm)
res["reject_both_windows"] = reject
print(f"  >>> rejected in BOTH windows with same sign: {reject if reject else 'NONE'}")

# ---------- STEP C: placebo calibration (false-FAIL rate of the family) ----------
print("=" * 78)
print("STEP C -- placebo: split the M5 overlap into two groups of sizes (n5,n15)")
rng = random.Random(20261214)
nd = 200
n15t = len(m15o)
fails = Counter()
any_fail = 0
pool = list(m5o)
if len(pool) >= n15t + 40:
    for _ in range(nd):
        idx = list(range(len(pool)))
        rng.shuffle(idx)
        g15 = [pool[i] for i in idx[:n15t]]
        g5 = [pool[i] for i in idx[n15t:]]
        ft = family_tests(g5, g15)
        hit = False
        for nm in FAMILY:
            d = ft[nm]
            if d["p"] == d["p"] and d["p"] < ALPHA:
                fails[nm] += 1
                hit = True
        any_fail += int(hit)
    print(f"  draws={nd} family-wise false-FAIL rate={any_fail/nd:.3f}  per-test={dict(fails)}")
    res["placebo"] = dict(draws=nd, familywise_false_fail=any_fail / nd,
                          per_test={k: v / nd for k, v in fails.items()})
else:
    print("  skipped (M5 overlap too small)")
    res["placebo"] = None

# ---------- STEP D: secondary, NOT used for the conclusion ----------
print("=" * 78)
print("STEP D -- secondary (R; underpowered by P6, reported with MDE, not a conclusion)")
res["R_secondary"] = {}
for wname, f in windows.items():
    x = np.array([r["R"] for r in m5o if f(r)])
    y = np.array([r["R"] for r in m15o if f(r)])
    if len(x) < 5 or len(y) < 5:
        continue
    t, p = stats.ttest_ind(y, x, equal_var=False)
    mde = 2 * math.sqrt(x.var(ddof=1) / len(x) + y.var(ddof=1) / len(y))
    print(f"  [{wname}] meanR M5={x.mean():+.4f} (n{len(x)}) M15={y.mean():+.4f} (n{len(y)}) "
          f"diff={y.mean()-x.mean():+.4f} t={t:+.2f} p={p:.3f} MDE(2se)={mde:.3f}R")
    res["R_secondary"][wname] = dict(meanR_M5=float(x.mean()), meanR_M15=float(y.mean()),
                                     n5=len(x), n15=len(y), diff=float(y.mean() - x.mean()),
                                     t=float(t), p=float(p), MDE_2se=float(mde))
    # net of measured spread cost
    net5, net15 = x.mean() - cost5, y.mean() - cost15
    print(f"           net of spread: M5={net5:+.4f}R  M15={net15:+.4f}R")
    res["R_secondary"][wname]["netR_M5"] = float(net5)
    res["R_secondary"][wname]["netR_M15"] = float(net15)

# ---------- STEP E: matched stratum (P5 confound control) ----------
print("=" * 78)
print("STEP E -- largest common (wall_kind) stratum, pooled window")
best = None
for wk in set(r["wall_kind"] for r in m5o) & set(r["wall_kind"] for r in m15o):
    a5 = [r for r in m5o if r["wall_kind"] == wk]
    a15 = [r for r in m15o if r["wall_kind"] == wk]
    if best is None or min(len(a5), len(a15)) > min(len(best[1]), len(best[2])):
        best = (wk, a5, a15)
if best:
    wk, a5, a15 = best
    ft = family_tests(a5, a15)
    res["matched_stratum"] = {"wall_kind": str(wk), "n5": len(a5), "n15": len(a15), "tests": ft}
    print(f"  wall_kind={wk} n5={len(a5)} n15={len(a15)}")
    for nm in FAMILY:
        d = ft[nm]
        flag = "FAIL" if (d["p"] == d["p"] and d["p"] < ALPHA) else "ok"
        print(f"     {nm:18s} n={d['n5']:4d}/{d['n15']:4d} stat={d['stat']:+.3f} p={d['p']:.4f} dir={d['dir']:+d}  {flag}")

# ---------- STEP F: hold time in MINUTES (P3 sanity, not a test) ----------
h5 = np.array([r["hold_bars"] for r in m5o if np.isfinite(r["hold_bars"])])
h15 = np.array([r["hold_bars"] for r in m15o if np.isfinite(r["hold_bars"])])
print("=" * 78)
print(f"STEP F -- P3: median hold BARS M5={np.median(h5):.1f} M15={np.median(h15):.1f}; "
      f"MINUTES M5={np.median(h5)*5:.0f} M15={np.median(h15)*15:.0f} (ratio {np.median(h15)*15/max(np.median(h5)*5,1e-9):.2f})")
res["P3"] = dict(med_bars_M5=float(np.median(h5)), med_bars_M15=float(np.median(h15)),
                 med_min_M5=float(np.median(h5) * 5), med_min_M15=float(np.median(h15) * 15))

with open(os.path.join(OUT, "c106_scale_invariance.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("=" * 78)
print("saved -> data/c106_scale_invariance.json")
