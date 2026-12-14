# -*- coding: utf-8 -*-
"""
REFUTE cycle106 / attack B -- break the two props that hold c106's null upright.

PROP 1 (c106 1-6, used in sec.4 as SUPPORTING evidence): "the one test that FAILs (hold_bars)
  is not independent evidence, because first passage predicts (k/sqrt3)^2 = 0.588 and we
  measured 0.498 -- agreement, difference 0.09."   <- stated with NO error bars, on the mean of
  a variable with mass at 0 and a tail to 288 bars.
  B1 = bootstrap CI of the measured ratio + propagate k's own CI into the prediction.
  B2 = the FALSIFIABLE form: rescale M5's hold_bars by the predicted 0.588 and KS it against M15.
       If the mechanism is real the rescaled distributions must match. Also sweep c to find the
       c that DOES reconcile them, with a CI, and check whether 0.588 is inside.

PROP 2 (c106 1-8): the two lanes are "not independent but not synonymous" (22-34% twins), used to
  argue the agreement is not double-counting. Shared events pull the two samples TOGETHER, i.e.
  they manufacture a null.  B3 = drop the twins and re-test. B4 = twin-threshold sensitivity
  (c106 sec.7 admits the 0.5*min(risk) threshold was never swept).

PROP 3 (never checked by c106): differential CENSORING. M5 resolves 500/759 setups, M15 131/276.
  B5 = is the closed-only sample right-censored differently per lane, and does that move hold?

B6 = regime subset (session) + cost doubling on the 1-10 arithmetic.
Read-only. Writes only AUREL_RESEARCH/data.
"""
import json, os, math
import numpy as np
from collections import Counter, defaultdict
from scipy import stats

LIVE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
OUT = os.path.join(LIVE, "AUREL_RESEARCH", "data")
ALPHA_BONF, ALPHA_RAW = 0.05 / 4, 0.05
res = {"attack": "rf106b"}


def load(fn, closed_only=True):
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
        st = u.get("status")
        if closed_only and (st != "closed" or "R" not in u):
            continue
        entry, sl = u.get("entry", s.get("entry")), s.get("sl")
        risk = abs(float(entry) - float(sl)) if (entry is not None and sl is not None) else 0.0
        if closed_only and risk <= 0:
            continue
        recs.append(dict(id=sid, status=st, side=s.get("side"), wall_kind=s.get("wall_kind"),
                         jst_hour=s.get("jst_hour"),
                         wall=float(s.get("wall") or 0.0), pool=float(s.get("pool") or 0.0),
                         entry=float(entry) if entry is not None else float("nan"),
                         sl=float(sl) if sl is not None else float("nan"), risk=risk,
                         break_time=int(s.get("break_time") or 0),
                         entry_time=int(u.get("entry_time") or 0),
                         exit_time=int(u.get("exit_time") or 0),
                         R=float(u["R"]) if "R" in u else float("nan"),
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
print(f"overlap: M5 n={len(m5o)} M15 n={len(m15o)}")

# ================================================================= B1
print("\n" + "=" * 78)
print("B1 -- does the 'mechanistic agreement' (pred 0.588 vs meas 0.498) survive error bars?")
rng = np.random.default_rng(106)
NB = 8000
rat_mean = np.array([rng.choice(h15, len(h15), True).mean() / max(rng.choice(h5, len(h5), True).mean(), 1e-9)
                     for _ in range(NB)])
rat_med = np.array([np.median(rng.choice(h15, len(h15), True)) /
                    max(np.median(rng.choice(h5, len(h5), True)), 1e-9) for _ in range(NB)])
lo_m, hi_m = np.percentile(rat_mean, [2.5, 97.5])
lo_d, hi_d = np.percentile(rat_med, [2.5, 97.5])
# propagate k's own bootstrap CI (c106 1-2: k[risk]=1.329 CI [1.072,1.651]) into (k/sqrt3)^2
K, KLO, KHI = 1.329, 1.072, 1.651
pred, plo, phi = (K / math.sqrt(3)) ** 2, (KLO / math.sqrt(3)) ** 2, (KHI / math.sqrt(3)) ** 2
print(f"  measured MEAN ratio  = {h15.mean()/h5.mean():.3f}  CI95=[{lo_m:.3f},{hi_m:.3f}]  "
      f"(width {hi_m-lo_m:.3f})")
print(f"  measured MEDIAN ratio= {np.median(h15)/max(np.median(h5),1e-9):.3f}  CI95=[{lo_d:.3f},{hi_d:.3f}]")
print(f"  prediction (k/sqrt3)^2 = {pred:.3f}, but k itself has CI [{KLO},{KHI}] -> "
      f"prediction CI = [{plo:.3f},{phi:.3f}]")
print(f"  => the prediction interval alone spans {phi/plo:.1f}x. Overlap with measurement: "
      f"{'YES (but so would almost any value)' if not (hi_m < plo or lo_m > phi) else 'NO'}")
frac_cov = float(np.mean((rat_mean >= plo) & (rat_mean <= phi)))
print(f"  fraction of the measurement's own bootstrap inside the prediction band = {frac_cov:.3f}")
res["B1"] = dict(mean_ratio=float(h15.mean() / h5.mean()), mean_ci95=[float(lo_m), float(hi_m)],
                 median_ratio=float(np.median(h15) / max(np.median(h5), 1e-9)),
                 median_ci95=[float(lo_d), float(hi_d)], pred=pred, pred_ci=[plo, phi],
                 pred_band_span=phi / plo, frac_meas_in_pred=frac_cov,
                 mean5=float(h5.mean()), mean15=float(h15.mean()),
                 max5=float(h5.max()), max15=float(h15.max()))

# ================================================================= B2  the falsifiable form
print("\n" + "=" * 78)
print("B2 -- FALSIFIABLE form of 1-6: if hold's gap is ONLY first passage, then rescaling M5's")
print("      hold_bars by the predicted 0.588 must RECONCILE the two distributions.")
res["B2"] = {}
for c in (1.0, 0.588, 0.498, 0.333):
    x = np.round(h5 * c)
    s, p = stats.ks_2samp(x, h15)
    print(f"  rescale M5 by c={c:.3f} -> KS={s:.3f} p={p:.4f} "
          f"{'STILL REJECTS (mechanism does not account for it)' if p < ALPHA_RAW else 'reconciled at 0.05'}")
    res["B2"][f"c_{c}"] = dict(ks=float(s), p=float(p))
# which c reconciles best, and is 0.588 inside its CI?
cs = np.arange(0.10, 2.01, 0.02)
ksv = np.array([stats.ks_2samp(np.round(h5 * c), h15).statistic for c in cs])
c_best = float(cs[int(np.argmin(ksv))])
rng = np.random.default_rng(2026)
cb = []
for _ in range(600):
    a = rng.choice(h5, len(h5), True)
    b = rng.choice(h15, len(h15), True)
    v = np.array([stats.ks_2samp(np.round(a * c), b).statistic for c in cs])
    cb.append(cs[int(np.argmin(v))])
cb = np.array(cb)
clo, chi = np.percentile(cb, [2.5, 97.5])
print(f"  best-fit rescaling c = {c_best:.3f}  bootstrap CI95=[{clo:.3f},{chi:.3f}]  "
      f"(prediction 0.588 {'INSIDE' if clo <= 0.588 <= chi else 'OUTSIDE'})")
res["B2"]["c_best"] = dict(c=c_best, ci95=[float(clo), float(chi)],
                           pred_inside=bool(clo <= 0.588 <= chi))

# ================================================================= B3/B4 twins
print("\n" + "=" * 78)
print("B3/B4 -- twin removal and threshold sensitivity. Shared events pull the samples TOGETHER,")
print("         so a null built on an overlapping sample is partly manufactured.")


def fx(recs, name):
    if name == "mfe":
        return np.array([r["mfe_R"] for r in recs if r["exit_reason"] == "SL" and np.isfinite(r["mfe_R"])])
    if name == "mae":
        return np.array([r["mae_R"] for r in recs if r["exit_reason"] == "TP" and np.isfinite(r["mae_R"])])
    return np.array([r["hold_bars"] for r in recs if np.isfinite(r["hold_bars"])])


def twins(a5, a15, tol_min, wfac):
    """ids of (m5,m15) that have a counterpart"""
    s5, s15 = set(), set()
    for b in a15:
        for a in a5:
            if a["side"] != b["side"]:
                continue
            if abs(a["entry_time"] - b["entry_time"]) > tol_min * 60:
                continue
            if abs(a["wall"] - b["wall"]) <= wfac * min(a["risk"], b["risk"]):
                s5.add(a["id"]); s15.add(b["id"])
    return s5, s15


print("  B4 twin-rate sensitivity (c106 used tol=60,wfac=0.5 only):")
res["B4"] = {}
for wfac in (0.25, 0.5, 1.0, 2.0):
    row = {}
    for tol in (15, 30, 60, 120):
        _, s15 = twins(m5o, m15o, tol, wfac)
        row[tol] = len(s15) / len(m15o)
    print(f"    wfac={wfac:<5} " + "  ".join(f"tol{t}={row[t]:.3f}" for t in row))
    res["B4"][str(wfac)] = row

print("  B3 family tests AFTER removing twins (tol=60, wfac=0.5):")
s5, s15 = twins(m5o, m15o, 60, 0.5)
res["B3"] = {}
for lab, (a5, a15) in (("as-is", (m5o, m15o)),
                       ("drop M5 twins", ([r for r in m5o if r["id"] not in s5], m15o)),
                       ("drop M15 twins", (m5o, [r for r in m15o if r["id"] not in s15])),
                       ("drop both", ([r for r in m5o if r["id"] not in s5],
                                      [r for r in m15o if r["id"] not in s15]))):
    row = {"n5": len(a5), "n15": len(a15)}
    outs = []
    for nm in ("mfe", "mae", "hold"):
        x, y = fx(a5, nm), fx(a15, nm)
        p = stats.ks_2samp(x, y).pvalue if (len(x) >= 8 and len(y) >= 8) else float("nan")
        row[nm] = float(p)
        outs.append(f"{nm}={p:.4f}")
    t5 = sum(1 for r in a5 if r["exit_reason"] == "TP")
    t15 = sum(1 for r in a15 if r["exit_reason"] == "TP")
    p1, p2 = t5 / len(a5), t15 / len(a15)
    pp = (t5 + t15) / (len(a5) + len(a15))
    se = math.sqrt(pp * (1 - pp) * (1 / len(a5) + 1 / len(a15)))
    pz = 2 * (1 - stats.norm.cdf(abs((p2 - p1) / se))) if se > 0 else float("nan")
    row["tp"] = float(pz)
    outs.append(f"tp={pz:.4f} ({p1:.3f}->{p2:.3f})")
    print(f"    {lab:16s} n={len(a5):4d}/{len(a15):4d}  " + "  ".join(outs))
    res["B3"][lab] = row

# ================================================================= B5 censoring
print("\n" + "=" * 78)
print("B5 -- differential censoring: c106 compared the CLOSED subsets and never asked whether")
print("      the two lanes resolve the same FRACTION of their setups.")
res["B5"] = {}
for fn, nm in (("setup_ledger.jsonl", "M5"), ("setup_ledger_15m.jsonl", "M15")):
    allr = load(fn, closed_only=False)
    allo = [r for r in allr if (r["break_time"] or r["entry_time"]) >= t0]
    st = Counter(r["status"] for r in allo)
    tot = len(allo)
    closed = st.get("closed", 0)
    unres = st.get(None, 0) + st.get("open", 0)
    print(f"  {nm}: setups in overlap window={tot}  closed={closed} ({closed/tot:.3f})  "
          f"unresolved(None/open)={unres} ({unres/tot:.3f})  no_retest={st.get('no_retest',0)}  "
          f"invalid={st.get('invalid',0)}")
    res["B5"][nm] = dict(total=tot, closed=closed, closed_frac=closed / tot,
                         unresolved=unres, unresolved_frac=unres / tot,
                         status={str(k): v for k, v in st.items()})
    # are the unresolved ones old (attrition) or recent (pendency)?
    tmax = max(r["break_time"] or r["entry_time"] for r in allo)
    un = [r for r in allo if r["status"] in (None, "open")]
    if un:
        age_h = [(tmax - (r["break_time"] or r["entry_time"])) / 3600.0 for r in un]
        print(f"      unresolved age vs newest setup: median {np.median(age_h):.1f}h  "
              f"frac older than 24h = {np.mean(np.array(age_h) > 24):.3f}  "
              f"(older than 24h = attrition, not pendency)")
        res["B5"][nm]["unresolved_median_age_h"] = float(np.median(age_h))
        res["B5"][nm]["unresolved_frac_over_24h"] = float(np.mean(np.array(age_h) > 24))
a, b = res["B5"]["M5"], res["B5"]["M15"]
z, pz = None, None
p1, p2 = a["closed_frac"], b["closed_frac"]
pp = (a["closed"] + b["closed"]) / (a["total"] + b["total"])
se = math.sqrt(pp * (1 - pp) * (1 / a["total"] + 1 / b["total"]))
z = (p2 - p1) / se
pz = 2 * (1 - stats.norm.cdf(abs(z)))
print(f"  resolution-rate gap: {p1:.3f} vs {p2:.3f}  z={z:+.2f} p={pz:.5f}")
res["B5"]["resolution_gap"] = dict(z=float(z), p=float(pz), frac5=p1, frac15=p2)

# ================================================================= B6 regime + cost
print("\n" + "=" * 78)
print("B6 -- regime subset (JST session) and cost doubling on the 1-10 arithmetic")


def sess(h):
    try:
        h = int(h)
    except Exception:
        return "unk"
    return "TOKYO" if 7 <= h < 15 else ("LONDON" if 15 <= h < 21 else "NY")


res["B6_sessions"] = {}
for s in ("TOKYO", "LONDON", "NY"):
    a5 = [r for r in m5o if sess(r["jst_hour"]) == s]
    a15 = [r for r in m15o if sess(r["jst_hour"]) == s]
    if min(len(a5), len(a15)) < 10:
        print(f"  {s}: n={len(a5)}/{len(a15)} -- too small")
        res["B6_sessions"][s] = dict(n5=len(a5), n15=len(a15), skipped=True)
        continue
    x, y = fx(a5, "hold"), fx(a15, "hold")
    p = stats.ks_2samp(x, y).pvalue
    t5 = sum(1 for r in a5 if r["exit_reason"] == "TP") / len(a5)
    t15 = sum(1 for r in a15 if r["exit_reason"] == "TP") / len(a15)
    print(f"  {s}: n={len(a5)}/{len(a15)} KS_hold p={p:.4f} TPrate {t5:.3f}->{t15:.3f} "
          f"meanR {np.mean([r['R'] for r in a5]):+.3f}->{np.mean([r['R'] for r in a15]):+.3f}")
    res["B6_sessions"][s] = dict(n5=len(a5), n15=len(a15), ks_hold_p=float(p), tp5=t5, tp15=t15,
                                 meanR5=float(np.mean([r["R"] for r in a5])),
                                 meanR15=float(np.mean([r["R"] for r in a15])))

d5 = len(set(r["entry_time"] // 86400 for r in m5o))
d15 = len(set(r["entry_time"] // 86400 for r in m15o))
per5, per15 = len(m5o) / d5, len(m15o) / d15
R5, R15 = float(np.mean([r["R"] for r in m5o])), float(np.mean([r["R"] for r in m15o]))
k5, k15 = float(np.median([r["risk"] for r in m5o])), float(np.median([r["risk"] for r in m15o]))
print(f"  throughput: M5 {per5:.2f}/day x {R5:+.4f}R = {per5*R5:+.3f}R/day ; "
      f"M15 {per15:.2f}/day x {R15:+.4f}R = {per15*R15:+.3f}R/day")
res["B6_cost"] = dict(per_day_5=per5, per_day_15=per15, meanR5=R5, meanR15=R15,
                      gross5=per5 * R5, gross15=per15 * R15, med_risk5=k5, med_risk15=k15, rows={})
for sp in (0.16, 0.32, 0.48):
    c5, c15 = sp / k5, sp / k15
    save = per5 * c5 - per15 * c15
    give = per5 * R5 - per15 * R15
    print(f"  spread={sp:.2f} USD: cost_R {c5:.4f}->{c15:.4f}; daily spread {per5*c5:.4f}->"
          f"{per15*c15:.4f} (save {save:+.4f}R/day); gross given up {give:+.4f}R/day; "
          f"save/give = {save/give*100 if give else float('nan'):.1f}%")
    res["B6_cost"]["rows"][str(sp)] = dict(cost5=c5, cost15=c15, daily5=per5 * c5, daily15=per15 * c15,
                                           save=save, give_up=give,
                                           pct=save / give * 100 if give else None)

with open(os.path.join(OUT, "rf106b_mechanism_dependence.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1, default=str)
print("\nsaved -> data/rf106b_mechanism_dependence.json")
