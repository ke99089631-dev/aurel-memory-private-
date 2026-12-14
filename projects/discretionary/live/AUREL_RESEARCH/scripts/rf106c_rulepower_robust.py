# -*- coding: utf-8 -*-
"""
REFUTE cycle106 / attack C -- two things rf106a/b leave open.

C1  Is B2's break of c106's 1-6 a ROUNDING artifact? hold_bars has 23%/39% mass at exactly 0,
    so "rescale M5 by c and round" could be driven entirely by the zero bin. Re-run the c-scan
    on hold>=1 and hold>=2 subsets, and with a continuous (no-round) comparison, and with the
    zero mass handled separately. The break only stands if c_best stays below 0.588 everywhere.

C2  The POWER OF THE PRE-REGISTERED DECISION RULE ITSELF. c106's rule was
    "rejected in BOTH IS and OOS with the same sign, at Bonferroni alpha=0.0125".
    rf106a measured per-window power. The rule needs BOTH windows to fire, so its power is
    far lower again. Inject a known effect into both windows and run the actual rule.
Read-only. Writes only AUREL_RESEARCH/data.
"""
import json, os, math
import numpy as np
from collections import defaultdict
from scipy import stats

LIVE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
OUT = os.path.join(LIVE, "AUREL_RESEARCH", "data")
ALPHA_BONF, ALPHA_RAW = 0.05 / 4, 0.05
res = {"attack": "rf106c"}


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
        recs.append(dict(id=sid, entry_time=int(u.get("entry_time") or 0), R=float(u["R"]),
                         exit_reason=u.get("exit_reason"),
                         mfe_R=float(u.get("mfe_R", np.nan)), mae_R=float(u.get("mae_R", np.nan)),
                         hold_bars=float(u.get("hold_bars", np.nan))))
    return recs


m5, m15 = load("setup_ledger.jsonl"), load("setup_ledger_15m.jsonl")
t0 = max(min(r["entry_time"] for r in m5 if r["entry_time"] > 0),
         min(r["entry_time"] for r in m15 if r["entry_time"] > 0))
m5o = [r for r in m5 if r["entry_time"] >= t0]
m15o = [r for r in m15 if r["entry_time"] >= t0]
med_t = int(np.median([r["entry_time"] for r in m15o]))
h5 = np.array([r["hold_bars"] for r in m5o if np.isfinite(r["hold_bars"])])
h15 = np.array([r["hold_bars"] for r in m15o if np.isfinite(r["hold_bars"])])

# ======================================================================= C1
print("=" * 78)
print("C1 -- is the 1-6 break a rounding/zero-bin artifact?")
res["C1"] = {}
CS = np.arange(0.10, 2.01, 0.02)


def cscan(a, b, rounding=True, nboot=600, seed=11):
    def stat(x, y, c):
        z = np.round(x * c) if rounding else x * c
        return stats.ks_2samp(z, y).statistic
    v = np.array([stat(a, b, c) for c in CS])
    cb_ = float(CS[int(np.argmin(v))])
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(nboot):
        aa = rng.choice(a, len(a), True)
        bb = rng.choice(b, len(b), True)
        vv = np.array([stat(aa, bb, c) for c in CS])
        bs.append(CS[int(np.argmin(vv))])
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return cb_, float(lo), float(hi)


for lab, f5, f15, rnd in (
        ("all, rounded", h5, h15, True),
        ("all, NOT rounded", h5, h15, False),
        ("hold>=1, rounded", h5[h5 >= 1], h15[h15 >= 1], True),
        ("hold>=2, rounded", h5[h5 >= 2], h15[h15 >= 2], True),
        ("hold>=2, NOT rounded", h5[h5 >= 2], h15[h15 >= 2], False)):
    cb, lo, hi = cscan(f5, f15, rounding=rnd)
    # p of the PREDICTED c on this subset
    z = np.round(f5 * 0.588) if rnd else f5 * 0.588
    p588 = stats.ks_2samp(z, f15).pvalue
    z1 = np.round(f5 * 1.0) if rnd else f5 * 1.0
    p1 = stats.ks_2samp(z1, f15).pvalue
    print(f"  {lab:22s} n={len(f5):4d}/{len(f15):4d}  c_best={cb:.3f} CI95=[{lo:.3f},{hi:.3f}]  "
          f"0.588 {'INSIDE ' if lo <= 0.588 <= hi else 'OUTSIDE'}  p(c=0.588)={p588:.4f}  p(c=1)={p1:.4f}")
    res["C1"][lab] = dict(n5=len(f5), n15=len(f15), c_best=cb, ci95=[lo, hi],
                          pred_inside=bool(lo <= 0.588 <= hi), p_at_0588=float(p588), p_at_1=float(p1))

# zero-bin on its own: is P(hold=0) consistent with the predicted compression?
z5, z15 = float(np.mean(h5 == 0)), float(np.mean(h15 == 0))
pp = (np.sum(h5 == 0) + np.sum(h15 == 0)) / (len(h5) + len(h15))
se = math.sqrt(pp * (1 - pp) * (1 / len(h5) + 1 / len(h15)))
zz = (z15 - z5) / se
print(f"  zero bin P(hold=0): M5={z5:.3f} M15={z15:.3f}  z={zz:+.2f} p={2*(1-stats.norm.cdf(abs(zz))):.4f}")
res["C1"]["zero_bin"] = dict(p5=z5, p15=z15, z=float(zz), p=float(2 * (1 - stats.norm.cdf(abs(zz)))))
# and the same c-scan excluding the zero bin from BOTH, to see if the break survives without it
print(f"  conditional means given hold>=1: M5={h5[h5>=1].mean():.2f} M15={h15[h15>=1].mean():.2f} "
      f"ratio={h15[h15>=1].mean()/h5[h5>=1].mean():.3f}  (prediction 0.588)")
res["C1"]["cond_mean_ratio_ge1"] = float(h15[h15 >= 1].mean() / h5[h5 >= 1].mean())

# ======================================================================= C2
print("\n" + "=" * 78)
print("C2 -- power of c106's ACTUAL decision rule: reject in BOTH windows, same sign, alpha=0.0125")
n5_is = len([r for r in m5o if r["entry_time"] < med_t])
n15_is = len([r for r in m15o if r["entry_time"] < med_t])
n5_oos = len([r for r in m5o if r["entry_time"] >= med_t])
n15_oos = len([r for r in m15o if r["entry_time"] >= med_t])
print(f"  real sizes: IS {n5_is}/{n15_is}   OOS {n5_oos}/{n15_oos}")
pool5 = list(m5o)
NDRAW = 500


def grp(n, rng):
    return [pool5[i] for i in rng.integers(0, len(pool5), size=n)]


def inject(recs, kind, c, rng):
    out = []
    for r in recs:
        q = dict(r)
        if kind == "mfe" and q["exit_reason"] == "SL" and np.isfinite(q["mfe_R"]):
            q["mfe_R"] *= c
        elif kind == "mae" and q["exit_reason"] == "TP" and np.isfinite(q["mae_R"]):
            q["mae_R"] *= c
        elif kind == "hold" and np.isfinite(q["hold_bars"]):
            q["hold_bars"] = float(round(q["hold_bars"] * c))
        out.append(q)
    if kind == "tp":
        sl = [i for i, q in enumerate(out) if q["exit_reason"] == "SL"]
        tp = [i for i, q in enumerate(out) if q["exit_reason"] == "TP"]
        k = int(round(abs(c) * len(out)))
        src = sl if c > 0 else tp
        tgt = "TP" if c > 0 else "SL"
        if k and src:
            for i in rng.choice(src, size=min(k, len(src)), replace=False):
                out[i] = dict(out[i]); out[i]["exit_reason"] = tgt
    return out


def one_test(a5, a15, kind):
    if kind == "tp":
        t5 = sum(1 for r in a5 if r["exit_reason"] == "TP")
        t15 = sum(1 for r in a15 if r["exit_reason"] == "TP")
        p1, p2 = t5 / len(a5), t15 / len(a15)
        pp_ = (t5 + t15) / (len(a5) + len(a15))
        se_ = math.sqrt(pp_ * (1 - pp_) * (1 / len(a5) + 1 / len(a15)))
        if se_ <= 0:
            return float("nan"), 0
        zz_ = (p2 - p1) / se_
        return 2 * (1 - stats.norm.cdf(abs(zz_))), int(np.sign(p2 - p1))
    key = {"mfe": ("mfe_R", "SL"), "mae": ("mae_R", "TP"), "hold": ("hold_bars", None)}[kind]
    def vec(rs):
        if key[1] is None:
            return np.array([r[key[0]] for r in rs if np.isfinite(r[key[0]])])
        return np.array([r[key[0]] for r in rs if r["exit_reason"] == key[1] and np.isfinite(r[key[0]])])
    x, y = vec(a5), vec(a15)
    if len(x) < 8 or len(y) < 8:
        return float("nan"), 0
    return stats.ks_2samp(x, y).pvalue, int(np.sign(np.median(y) - np.median(x)))


EFF = {"mfe": [1.25, 1.5, 2.0, 0.5], "mae": [1.25, 1.5, 2.0, 0.5],
       "hold": [1.5, 2.0, 3.0, 0.33], "tp": [0.05, 0.10, 0.15, 0.20]}
res["C2"] = {}
for kind, cs in EFF.items():
    row = {}
    for c in cs:
        rng = np.random.default_rng(abs(hash((kind, c, "rule"))) % 2 ** 32)
        fire_b = fire_r = per_win = 0
        for _ in range(NDRAW):
            pi, di = one_test(grp(n5_is, rng), inject(grp(n15_is, rng), kind, c, rng), kind)
            po, do = one_test(grp(n5_oos, rng), inject(grp(n15_oos, rng), kind, c, rng), kind)
            ok = (pi == pi and po == po and di == do and di != 0)
            if ok and pi < ALPHA_BONF and po < ALPHA_BONF:
                fire_b += 1
            if ok and pi < ALPHA_RAW and po < ALPHA_RAW:
                fire_r += 1
            if po == po and po < ALPHA_BONF:
                per_win += 1
        row[str(c)] = dict(rule_power_bonf=fire_b / NDRAW, rule_power_raw=fire_r / NDRAW,
                           single_window_bonf=per_win / NDRAW)
        print(f"  {kind:5s} effect={c:+.2f}  RULE power @0.0125={fire_b/NDRAW:.3f}  "
              f"@0.05={fire_r/NDRAW:.3f}   (single OOS window @0.0125={per_win/NDRAW:.3f})")
    res["C2"][kind] = row

with open(os.path.join(OUT, "rf106c_rulepower_robust.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1, default=str)
print("\nsaved -> data/rf106c_rulepower_robust.json")
