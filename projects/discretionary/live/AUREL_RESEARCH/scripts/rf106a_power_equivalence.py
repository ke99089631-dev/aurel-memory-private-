# -*- coding: utf-8 -*-
"""
REFUTE cycle106 / attack A -- the headline attack on the ONE registered claim of c106:
  "space fixed, decision clock 3x coarser => dimensionless path is INDISTINGUISHABLE in/out".

A null is only a result if the test could have seen something. c106 registered the null
after (i) Bonferroni-SHRINKING alpha to 0.0125 (correction in the direction that PROTECTS a null),
(ii) using scipy KS p-values on data that is 37-54% tied at hold_bars<=1 (ties make KS p
conservative = under-rejecting), and (iii) never computing power for any functional (admitted, sec.7).

This script:
  A0  reproduce c106's 1-4 table exactly (if I cannot reproduce it, that is the finding)
  A1  ties-correct PERMUTATION p-values for all 4 tests x 3 windows, vs scipy's
  A2  POWER by injection: inject a KNOWN effect into the real M5 pool, draw groups at the real
      (n5,n15), measure detection rate at alpha=0.0125 and 0.05 -> MDE at 80% power per functional
  A3  EQUIVALENCE: bootstrap 90% CI of the actual M15-M5 difference per functional.
      What magnitude did the null actually exclude?
Read-only. No orders. Writes only AUREL_RESEARCH/data.
"""
import json, os, math, random
import numpy as np
from collections import Counter, defaultdict
from scipy import stats

LIVE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
OUT = os.path.join(LIVE, "AUREL_RESEARCH", "data")
RNG = np.random.default_rng(20261214)
FAMILY = ["KS_mfe_given_SL", "KS_mae_given_TP", "KS_hold_bars", "z_TP_rate"]
ALPHA_BONF = 0.05 / 4
ALPHA_RAW = 0.05


# ---------------------------------------------------------------- loader (identical to c106)
def load(fn):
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
        elif d.get("kind") == "update" and d.get("target"):
            for k, v in d.items():
                if k not in ("kind", "target", "logged_at"):
                    upd[d["target"]][k] = v
    recs = []
    for sid, s in setups.items():
        u = upd.get(sid, {})
        if u.get("status") != "closed" or "R" not in u:
            continue
        entry, sl = u.get("entry", s.get("entry")), s.get("sl")
        if entry is None or sl is None:
            continue
        risk = abs(float(entry) - float(sl))
        if risk <= 0:
            continue
        recs.append(dict(id=sid, side=s.get("side"), wall_kind=s.get("wall_kind"),
                         jst_hour=s.get("jst_hour"), entry=float(entry), sl=float(sl), risk=risk,
                         entry_time=int(u.get("entry_time") or 0),
                         exit_time=int(u.get("exit_time") or 0),
                         R=float(u["R"]), exit_reason=u.get("exit_reason"),
                         mfe_R=float(u.get("mfe_R", np.nan)), mae_R=float(u.get("mae_R", np.nan)),
                         hold_bars=float(u.get("hold_bars", np.nan))))
    return recs


m5, m15 = load("setup_ledger.jsonl"), load("setup_ledger_15m.jsonl")
t0 = max(min(r["entry_time"] for r in m5 if r["entry_time"] > 0),
         min(r["entry_time"] for r in m15 if r["entry_time"] > 0))
m5o = [r for r in m5 if r["entry_time"] >= t0]
m15o = [r for r in m15 if r["entry_time"] >= t0]
med_t = int(np.median([r["entry_time"] for r in m15o]))
WIN = {"IS": lambda r: r["entry_time"] < med_t,
       "OOS": lambda r: r["entry_time"] >= med_t,
       "POOL": lambda r: True}

res = {"attack": "rf106a", "target": "c106 sec.9 registered clean null",
       "n5_overlap": len(m5o), "n15_overlap": len(m15o), "split_t": med_t}
print(f"loaded: M5 closed={len(m5)} M15 closed={len(m15)}; overlap M5={len(m5o)} M15={len(m15o)} split={med_t}")


# ---------------------------------------------------------------- functional extraction
def fx(recs, name):
    """returns the vector that the given family test consumes"""
    if name == "KS_mfe_given_SL":
        return np.array([r["mfe_R"] for r in recs if r["exit_reason"] == "SL" and np.isfinite(r["mfe_R"])])
    if name == "KS_mae_given_TP":
        return np.array([r["mae_R"] for r in recs if r["exit_reason"] == "TP" and np.isfinite(r["mae_R"])])
    if name == "KS_hold_bars":
        return np.array([r["hold_bars"] for r in recs if np.isfinite(r["hold_bars"])])
    raise KeyError(name)


def ks_stat(x, y):
    if len(x) < 8 or len(y) < 8:
        return float("nan")
    return float(stats.ks_2samp(x, y).statistic)


def ks_perm_p(x, y, nperm=4000, rng=RNG):
    """permutation p for the KS statistic -- correct under heavy ties, unlike scipy's p."""
    if len(x) < 8 or len(y) < 8:
        return float("nan")
    obs = ks_stat(x, y)
    pool = np.concatenate([x, y])
    n = len(x)
    cnt = 0
    for _ in range(nperm):
        p = rng.permutation(pool)
        if stats.ks_2samp(p[:n], p[n:]).statistic >= obs - 1e-12:
            cnt += 1
    return (cnt + 1) / (nperm + 1)


def ztest(k1, n1, k2, n2):
    if n1 < 8 or n2 < 8:
        return float("nan"), float("nan")
    p1, p2 = k1 / n1, k2 / n2
    pp = (k1 + k2) / (n1 + n2)
    se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    z = (p2 - p1) / se if se > 0 else 0.0
    return z, 2 * (1 - stats.norm.cdf(abs(z)))


def family(a5, a15):
    out = {}
    for nm in FAMILY[:3]:
        x, y = fx(a5, nm), fx(a15, nm)
        if len(x) < 8 or len(y) < 8:
            out[nm] = dict(n5=len(x), n15=len(y), p=float("nan"), dir=0)
            continue
        s, p = stats.ks_2samp(x, y)
        out[nm] = dict(n5=len(x), n15=len(y), stat=float(s), p=float(p),
                       dir=int(np.sign(np.median(y) - np.median(x))),
                       med5=float(np.median(x)), med15=float(np.median(y)),
                       tie_frac=float(1 - len(set(np.concatenate([x, y]).tolist())) /
                                      len(np.concatenate([x, y]))))
    t5 = sum(1 for r in a5 if r["exit_reason"] == "TP")
    t15 = sum(1 for r in a15 if r["exit_reason"] == "TP")
    z, p = ztest(t5, len(a5), t15, len(a15))
    out["z_TP_rate"] = dict(n5=len(a5), n15=len(a15), stat=float(z), p=float(p),
                            rate5=t5 / len(a5), rate15=t15 / len(a15),
                            dir=int(np.sign(t15 / len(a15) - t5 / len(a5))))
    return out


# ================================================================ A0: reproduce c106 1-4
print("\n" + "=" * 78)
print("A0 -- reproduction of c106's family table (must match 1-4 or the finding is unreplicable)")
res["A0_reproduce"] = {}
for w, f in WIN.items():
    a5 = [r for r in m5o if f(r)]
    a15 = [r for r in m15o if f(r)]
    ft = family(a5, a15)
    res["A0_reproduce"][w] = {"n5": len(a5), "n15": len(a15),
                              "tests": {k: {kk: vv for kk, vv in v.items()} for k, v in ft.items()}}
    print(f"  [{w}] n5={len(a5)} n15={len(a15)}")
    for nm in FAMILY:
        d = ft[nm]
        print(f"     {nm:18s} n={d['n5']:4d}/{d['n15']:4d} p(scipy)={d['p']:.4f} dir={d['dir']:+d}"
              + (f" ties={d['tie_frac']:.2f}" if "tie_frac" in d else ""))

# ================================================================ A1: ties-correct permutation p
print("\n" + "=" * 78)
print("A1 -- permutation p (ties-correct) vs scipy p. scipy's KS p is CONSERVATIVE under ties,")
print("      and a conservative p is exactly what manufactures a 'clean null'.")
res["A1_perm"] = {}
for w, f in WIN.items():
    a5 = [r for r in m5o if f(r)]
    a15 = [r for r in m15o if f(r)]
    row = {}
    for nm in FAMILY[:3]:
        x, y = fx(a5, nm), fx(a15, nm)
        ps = stats.ks_2samp(x, y).pvalue if (len(x) >= 8 and len(y) >= 8) else float("nan")
        pp = ks_perm_p(x, y)
        row[nm] = dict(p_scipy=float(ps), p_perm=float(pp))
        print(f"  [{w}] {nm:18s} p_scipy={ps:.4f}  p_perm={pp:.4f}  "
              f"{'(perm MORE significant)' if pp == pp and ps == ps and pp < ps else ''}")
    # Fisher-exact TP rate (the z-test is normal-approx at n15~61)
    t5 = sum(1 for r in a5 if r["exit_reason"] == "TP")
    t15 = sum(1 for r in a15 if r["exit_reason"] == "TP")
    odds, pf = stats.fisher_exact([[t15, len(a15) - t15], [t5, len(a5) - t5]])
    z, pz = ztest(t5, len(a5), t15, len(a15))
    row["z_TP_rate"] = dict(p_scipy=float(pz), p_perm=float(pf))
    print(f"  [{w}] {'z_TP_rate':18s} p_z={pz:.4f}  p_fisher={pf:.4f}")
    res["A1_perm"][w] = row

# decision rules under both alphas, with perm p
print("\n  pre-registered rule = rejected in BOTH IS and OOS with same sign:")
res["A1_rule"] = {}
for aname, al in (("bonferroni_0.0125", ALPHA_BONF), ("raw_0.05", ALPHA_RAW), ("bh_fdr_0.05", None)):
    rej = []
    for nm in FAMILY:
        pi = res["A1_perm"]["IS"][nm]["p_perm"]
        po = res["A1_perm"]["OOS"][nm]["p_perm"]
        di = res["A0_reproduce"]["IS"]["tests"][nm]["dir"]
        do = res["A0_reproduce"]["OOS"]["tests"][nm]["dir"]
        if al is None:
            continue
        if pi == pi and po == po and pi < al and po < al and di == do and di != 0:
            rej.append(nm)
    if al is not None:
        res["A1_rule"][aname] = rej
        print(f"    alpha={aname:18s} -> {rej if rej else 'NONE'}")
# BH over the 8 (4 tests x 2 windows) perm p-values
pv = [(nm, w, res["A1_perm"][w][nm]["p_perm"]) for nm in FAMILY for w in ("IS", "OOS")]
pv = [t for t in pv if t[2] == t[2]]
pv.sort(key=lambda t: t[2])
mtot = len(pv)
bh = [t for i, t in enumerate(pv) if t[2] <= ALPHA_RAW * (i + 1) / mtot]
res["A1_rule"]["bh_fdr_0.05_cells"] = [[t[0], t[1], t[2]] for t in bh]
print(f"    BH-FDR 0.05 over {mtot} cells -> {[(t[0], t[1], round(t[2], 4)) for t in bh] if bh else 'NONE'}")

# ================================================================ A2: POWER by injection
print("\n" + "=" * 78)
print("A2 -- POWER. Inject a known effect into the real M5 overlap pool, draw (n5,n15) by")
print("      bootstrap, apply the effect to the M15-like group, measure detection rate.")
print("      c=1.0 row is the SIZE check (should sit near alpha).")
NDRAW = 400
pool5 = list(m5o)


def draw_group(n, rng):
    idx = rng.integers(0, len(pool5), size=n)
    return [pool5[i] for i in idx]


def apply_effect(recs, kind, c, rng):
    """return a shallow-copied group with the injected effect"""
    out = []
    for r in recs:
        q = dict(r)
        if kind == "mfe" and q["exit_reason"] == "SL" and np.isfinite(q["mfe_R"]):
            q["mfe_R"] = q["mfe_R"] * c
        elif kind == "mae" and q["exit_reason"] == "TP" and np.isfinite(q["mae_R"]):
            q["mae_R"] = q["mae_R"] * c
        elif kind == "hold" and np.isfinite(q["hold_bars"]):
            q["hold_bars"] = float(round(q["hold_bars"] * c))
        out.append(q)
    if kind == "tp":  # c = additive shift of the TP rate
        tp = [i for i, q in enumerate(out) if q["exit_reason"] == "TP"]
        sl = [i for i, q in enumerate(out) if q["exit_reason"] == "SL"]
        k = int(round(abs(c) * len(out)))
        if c > 0 and sl:
            for i in rng.choice(sl, size=min(k, len(sl)), replace=False):
                out[i] = dict(out[i]); out[i]["exit_reason"] = "TP"
        elif c < 0 and tp:
            for i in rng.choice(tp, size=min(k, len(tp)), replace=False):
                out[i] = dict(out[i]); out[i]["exit_reason"] = "SL"
    return out


EFFECTS = {
    "mfe": ("KS_mfe_given_SL", [1.0, 1.15, 1.25, 1.5, 1.75, 2.0, 0.85, 0.75, 0.5]),
    "mae": ("KS_mae_given_TP", [1.0, 1.15, 1.25, 1.5, 1.75, 2.0, 0.85, 0.75, 0.5]),
    "hold": ("KS_hold_bars", [1.0, 1.25, 1.5, 2.0, 3.0, 0.75, 0.5, 0.33]),
    "tp": ("z_TP_rate", [0.0, 0.05, 0.10, 0.15, 0.20, -0.05, -0.10, -0.15]),
}
res["A2_power"] = {}
for wname in ("OOS", "POOL"):
    f = WIN[wname]
    n5 = len([r for r in m5o if f(r)])
    n15 = len([r for r in m15o if f(r)])
    print(f"\n  window={wname} at the REAL sizes n5={n5} n15={n15}")
    res["A2_power"][wname] = {"n5": n5, "n15": n15, "effects": {}}
    for kind, (tname, cs) in EFFECTS.items():
        row = {}
        for c in cs:
            rng = np.random.default_rng(abs(hash((wname, kind, c))) % (2 ** 32))
            hit_b = hit_r = 0
            for _ in range(NDRAW):
                g5 = draw_group(n5, rng)
                g15 = apply_effect(draw_group(n15, rng), kind, c, rng)
                ft = family(g5, g15)
                p = ft[tname]["p"]
                if p == p:
                    hit_b += int(p < ALPHA_BONF)
                    hit_r += int(p < ALPHA_RAW)
            row[c] = dict(pow_bonf=hit_b / NDRAW, pow_raw=hit_r / NDRAW)
            tag = "  <-- SIZE" if c in (1.0, 0.0) else ""
            print(f"     {tname:18s} effect={c:+.2f}  power@0.0125={hit_b/NDRAW:.3f}  "
                  f"power@0.05={hit_r/NDRAW:.3f}{tag}")
        res["A2_power"][wname]["effects"][kind] = {str(k): v for k, v in row.items()}
        # MDE at 80% power
        up = [c for c in cs if c > (1.0 if kind != "tp" else 0.0) and row[c]["pow_bonf"] >= 0.80]
        dn = [c for c in cs if c < (1.0 if kind != "tp" else 0.0) and row[c]["pow_bonf"] >= 0.80]
        mde = dict(up=min(up) if up else None, dn=max(dn) if dn else None)
        res["A2_power"][wname]["effects"][kind]["MDE80_bonf"] = mde
        print(f"     >>> MDE@80% (alpha=0.0125): up={mde['up']}  down={mde['dn']}"
              f"{'   *** NO effect in the tested range reaches 80% ***' if not up and not dn else ''}")

# ================================================================ A3: what did the null EXCLUDE?
print("\n" + "=" * 78)
print("A3 -- EQUIVALENCE: bootstrap 90% CI of the REAL M15-M5 difference. A null claim is only")
print("      informative if this interval is narrow. (c106 sec.7 admits it never did this.)")
NB = 4000
res["A3_equiv"] = {}
for wname in ("OOS", "POOL"):
    f = WIN[wname]
    a5 = [r for r in m5o if f(r)]
    a15 = [r for r in m15o if f(r)]
    row = {}
    for nm, lab in (("KS_mfe_given_SL", "median mfe_R|SL"), ("KS_mae_given_TP", "median mae_R|TP"),
                    ("KS_hold_bars", "median hold_bars")):
        x, y = fx(a5, nm), fx(a15, nm)
        if len(x) < 8 or len(y) < 8:
            continue
        rng = np.random.default_rng(777)
        d = np.array([np.median(rng.choice(y, len(y), True)) - np.median(rng.choice(x, len(x), True))
                      for _ in range(NB)])
        lo, hi = np.percentile(d, [5, 95])
        # ratio too (dimensionless comparison)
        rng = np.random.default_rng(778)
        rr = np.array([np.median(rng.choice(y, len(y), True)) /
                       max(np.median(rng.choice(x, len(x), True)), 1e-9) for _ in range(NB)])
        rlo, rhi = np.percentile(rr, [5, 95])
        row[nm] = dict(label=lab, med5=float(np.median(x)), med15=float(np.median(y)),
                       diff=float(np.median(y) - np.median(x)), ci90=[float(lo), float(hi)],
                       ratio=float(np.median(y) / max(np.median(x), 1e-9)), ratio_ci90=[float(rlo), float(rhi)])
        print(f"  [{wname}] {lab:20s} {np.median(x):+.3f} -> {np.median(y):+.3f}  "
              f"diff CI90=[{lo:+.3f},{hi:+.3f}]  ratio CI90=[{rlo:.2f},{rhi:.2f}]")
    t5 = sum(1 for r in a5 if r["exit_reason"] == "TP")
    t15 = sum(1 for r in a15 if r["exit_reason"] == "TP")
    p1, p2 = t5 / len(a5), t15 / len(a15)
    se = math.sqrt(p1 * (1 - p1) / len(a5) + p2 * (1 - p2) / len(a15))
    row["z_TP_rate"] = dict(label="TP rate", rate5=p1, rate15=p2, diff=p2 - p1,
                            ci90=[p2 - p1 - 1.645 * se, p2 - p1 + 1.645 * se])
    print(f"  [{wname}] {'TP rate':20s} {p1:.3f} -> {p2:.3f}  diff CI90="
          f"[{p2-p1-1.645*se:+.3f},{p2-p1+1.645*se:+.3f}]")
    res["A3_equiv"][wname] = row

with open(os.path.join(OUT, "rf106a_power_equivalence.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1, default=str)
print("\nsaved -> data/rf106a_power_equivalence.json")
