# -*- coding: utf-8 -*-
"""
rf105a - ATTACK A1 (pre-registered in data/rf105_prereg.md section 2).

c105a keeps a pair (t,t+1) whenever |r_t|>0 and |r_t+1|>0 on weekdays. The npz is a PADDED
regular 5-minute grid whose non-trading time is filled with the stale previous close, so the
first live bar after a hole (weekend / daily break / holiday / feed outage) carries an increment
spanning the WHOLE hole and lands mechanically in Q5. This script re-runs G with that single
definitional hole closed, one change at a time.

Variants:
  rep  : verbatim c105a replication (must reproduce +0.0468 / +0.0284)
  H1   : + require |r_{t-1}| > 0  (drop hole-spanning increments)
  H2   : H1 + drop increments following a hole of >=6 bars + drop 22h/23h UTC
  hour : G by UTC hour (year-wide quintile labels) and G with the top-2 hours removed
  dow  : G by weekday and G without Monday

Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
out = []
def P(s=""):
    out.append(str(s)); print(s)

MK = ("XAU", "US500", "US100")
WIN = (("IS <=2017", 1990, 2017), ("OOS >=2018", 2018, 2099))
MINY = 2000           # c105a's minimum pairs per year


def load(sym):
    f = "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"
    z = np.load(os.path.join(D, "macro", f))
    return z["ts"].astype(np.int64), z["close"].astype(float)


def agg(v):
    """year-level mean, 95% half-width, sd  (c105a's aggregator, verbatim)"""
    v = np.asarray(v, float)
    if len(v) < 3: return float("nan"), float("nan"), float("nan")
    return float(v.mean()), float(1.96 * v.std(ddof=1) / np.sqrt(len(v))), float(v.std(ddof=1))


def tstat(v):
    v = np.asarray(v, float)
    if len(v) < 3: return float("nan"), 0
    se = v.std(ddof=1) / np.sqrt(len(v))
    return (float(v.mean() / se) if se > 0 else float("nan")), len(v) - 1


CACHE = {}
for sym in MK:
    ts, c = load(sym)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    yr = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((ts // 3600) % 24).astype(np.int64)
    r = np.r_[np.nan, np.diff(np.log(np.where(c > 0, c, np.nan)))]
    live = np.isfinite(r) & (np.abs(r) > 0)
    ii = np.arange(len(r))
    # last live row STRICTLY BEFORE i  (v2 fix: the un-shifted accumulate returns i itself for a
    # live row, which made holelen == -1 everywhere and silenced the A1-1b table in v1)
    last_live = np.r_[-1, np.maximum.accumulate(np.where(live, ii, -1))[:-1]]
    holelen = ii - last_live - 1          # dead bars immediately before row i
    CACHE[sym] = dict(yr=yr, dow=dow, hr=hr, r=r, live=live, holelen=holelen)
    del ts, c, ii, last_live

P("# rf105a - ATTACK A1: is G an artefact of the padded grid / session boundary?")
P("")
P("Pre-registration: data/rf105_prereg.md section 2 (written after the probe, before any statistic).")
P("All definitions are c105a's; exactly one thing changes per variant. Year = unit of inference.")
P("t = year-level t (mean / se across years), df = years-1. c105a's published z used the BINOMIAL")
P("null sd instead and is therefore not comparable; A4 handles that separately.")
P("")

res = {}


def run(sym, a, b_, extra=None, drop_hours=(), label=""):
    d = CACHE[sym]
    yr, dow, hr, r, live, holelen = d["yr"], d["dow"], d["hr"], d["r"], d["live"], d["holelen"]
    ok = np.zeros(len(r), bool)
    ok[:-1] = live[:-1] & live[1:] & (dow[:-1] >= 1) & (dow[:-1] <= 5) & (dow[1:] >= 1) & (dow[1:] <= 5)
    if extra is not None:
        ok &= extra
    if drop_hours:
        ok &= ~np.isin(hr, np.array(drop_hours))
    idx = np.flatnonzero(ok)
    idx = idx[(yr[idx] >= a) & (yr[idx] <= b_)]
    gs, revs_all, ny = [], {k: [] for k in range(5)}, 0
    for y in sorted(set(yr[idx].tolist())):
        j = idx[yr[idx] == y]
        if len(j) < MINY: continue
        x, xn = r[j], r[j + 1]
        q = np.quantile(np.abs(x), [.2, .4, .6, .8])
        lab = np.searchsorted(q, np.abs(x), side="right")
        sx, sxn = np.sign(x), np.sign(xn)
        rv = [float(np.mean(sx[lab == k] != sxn[lab == k])) for k in range(5)]
        for k in range(5): revs_all[k].append(rv[k])
        gs.append(rv[4] - rv[0]); ny += 1
    gm, gci, gsd = agg(gs)
    tt, df = tstat(gs)
    return dict(label=label, n_pairs=int(len(idx)), years=ny, G=gm, ci=gci, year_sd=gsd, t=tt, df=df,
                rev=[agg(revs_all[k])[0] for k in range(5)], G_per_year=[float(v) for v in gs])


# ---------------- A1-0 / A1-1 / A1-2 ----------------
P("## A1-0/1/2  G under the padding filters")
P("")
P("| market | window | variant | pairs | dropped% | years | rev Q1 | rev Q5 | **G** | 95% CI | **year t** |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
for sym in MK:
    d = CACHE[sym]
    prev_live = np.r_[False, d["live"][:-1]]
    h1 = prev_live
    h2 = prev_live & ~(d["holelen"] >= 6)
    for wn, a, b_ in WIN:
        base = run(sym, a, b_, None, (), "rep")
        v1 = run(sym, a, b_, h1, (), "H1")
        v2 = run(sym, a, b_, h2, (22, 23), "H2")
        for v in (base, v1, v2):
            res[f"{sym}|{wn}|{v['label']}"] = v
            dropped = 100 * (1 - v["n_pairs"] / base["n_pairs"])
            P(f"| {sym} | {wn} | {v['label']} | {v['n_pairs']:,} | {dropped:.1f}% | {v['years']} | "
              f"{v['rev'][0]:.4f} | {v['rev'][4]:.4f} | **{v['G']:+.4f}** | "
              f"[{v['G']-v['ci']:+.4f},{v['G']+v['ci']:+.4f}] | **{v['t']:+.2f}** (df {v['df']}) |")
P("")
P(f"[A1-0/1/2 {time.time()-T0:.1f}s]")
P("")

# ---------------- what the hole-spanning increments actually do ----------------
P("## A1-1b  the dropped increments themselves (smoking-gun check)")
P("")
P("Pairs whose r_t spans a hole, split by hole length. rev = next-bar opposite sign.")
P("'Q5 share' = share of those pairs that c105a's year-wide quintiles put in Q5.")
P("")
P("| market | window | hole bars | pairs | share of all pairs | rev | Q5 share | rev within Q5 |")
P("|---|---|---|---|---|---|---|---|")
hole_res = {}
for sym in MK:
    d = CACHE[sym]
    yr, dow, r, live, holelen = d["yr"], d["dow"], d["r"], d["live"], d["holelen"]
    ok = np.zeros(len(r), bool)
    ok[:-1] = live[:-1] & live[1:] & (dow[:-1] >= 1) & (dow[:-1] <= 5) & (dow[1:] >= 1) & (dow[1:] <= 5)
    for wn, a, b_ in WIN:
        idx = np.flatnonzero(ok); idx = idx[(yr[idx] >= a) & (yr[idx] <= b_)]
        lab = np.zeros(len(idx), np.int64)
        for y in sorted(set(yr[idx].tolist())):
            s = yr[idx] == y
            if s.sum() < MINY: continue
            q = np.quantile(np.abs(r[idx[s]]), [.2, .4, .6, .8])
            lab[s] = np.searchsorted(q, np.abs(r[idx[s]]), side="right")
        rvrs = np.sign(r[idx]) != np.sign(r[idx + 1])
        hl = holelen[idx]
        for lo, hi, nm in ((1, 5, "1-5"), (6, 11, "6-11"), (12, 10**9, ">=12"), (1, 10**9, "any")):
            s = (hl >= lo) & (hl <= hi)
            if s.sum() < 20: continue
            q5 = s & (lab == 4)
            hole_res[f"{sym}|{wn}|{nm}"] = dict(n=int(s.sum()), share=float(s.mean()),
                                                rev=float(rvrs[s].mean()), q5share=float(q5.sum() / max(s.sum(), 1)),
                                                rev_q5=float(rvrs[q5].mean()) if q5.sum() > 20 else float("nan"))
            h = hole_res[f"{sym}|{wn}|{nm}"]
            P(f"| {sym} | {wn} | {nm} | {h['n']:,} | {100*h['share']:.2f}% | {h['rev']:.4f} | "
              f"{100*h['q5share']:.1f}% | {h['rev_q5']:.4f} |")
P("")
P(f"[A1-1b {time.time()-T0:.1f}s]")
P("")

# ---------------- A1-3 hour decomposition ----------------
P("## A1-3  where in the clock does G live?  (year-wide quintile labels, rev by UTC hour)")
P("")
hourG = {}
for sym in ("XAU",):
    d = CACHE[sym]
    yr, dow, hr, r, live = d["yr"], d["dow"], d["hr"], d["r"], d["live"]
    ok = np.zeros(len(r), bool)
    ok[:-1] = live[:-1] & live[1:] & (dow[:-1] >= 1) & (dow[:-1] <= 5) & (dow[1:] >= 1) & (dow[1:] <= 5)
    for wn, a, b_ in WIN:
        idx = np.flatnonzero(ok); idx = idx[(yr[idx] >= a) & (yr[idx] <= b_)]
        lab = np.zeros(len(idx), np.int64)
        for y in sorted(set(yr[idx].tolist())):
            s = yr[idx] == y
            if s.sum() < MINY: continue
            q = np.quantile(np.abs(r[idx[s]]), [.2, .4, .6, .8])
            lab[s] = np.searchsorted(q, np.abs(r[idx[s]]), side="right")
        rvrs = (np.sign(r[idx]) != np.sign(r[idx + 1])).astype(float)
        H = hr[idx]
        row = {}
        for h in range(24):
            s1 = (H == h) & (lab == 0); s5 = (H == h) & (lab == 4)
            if s1.sum() < 200 or s5.sum() < 200: continue
            row[h] = dict(G=float(rvrs[s5].mean() - rvrs[s1].mean()), n5=int(s5.sum()),
                          rev5=float(rvrs[s5].mean()), rev1=float(rvrs[s1].mean()))
        hourG[f"{sym}|{wn}"] = row
        top = sorted(row, key=lambda h: -row[h]["G"])[:3]
        P(f"**{sym} {wn}** — hourly G (pooled, Q5-Q1): " +
          " ".join(f"{h}h {row[h]['G']:+.3f}" for h in sorted(row)))
        P(f"  top-3 hours by G: " + ", ".join(f"{h}h ({row[h]['G']:+.4f}, n_Q5={row[h]['n5']:,})" for h in top))
        d2 = run(sym, a, b_, None, tuple(top[:2]), f"drop_top2_hours{top[:2]}")
        res[f"{sym}|{wn}|droptop2"] = d2
        P(f"  G with the top-2 hours removed: **{d2['G']:+.4f}** "
          f"[{d2['G']-d2['ci']:+.4f},{d2['G']+d2['ci']:+.4f}]  year t **{d2['t']:+.2f}** (df {d2['df']}), "
          f"pairs {d2['n_pairs']:,}")
        P("")
P(f"[A1-3 {time.time()-T0:.1f}s]")
P("")

# ---------------- A1-4 day of week ----------------
P("## A1-4  day of week")
P("")
P("| market | window | variant | pairs | **G** | 95% CI | year t |")
P("|---|---|---|---|---|---|---|")
for sym in ("XAU",):
    d = CACHE[sym]
    nomon = (d["dow"] != 1)
    for wn, a, b_ in WIN:
        v = run(sym, a, b_, nomon, (), "no_Monday")
        res[f"{sym}|{wn}|no_Monday"] = v
        P(f"| {sym} | {wn} | no Monday | {v['n_pairs']:,} | **{v['G']:+.4f}** | "
          f"[{v['G']-v['ci']:+.4f},{v['G']+v['ci']:+.4f}] | {v['t']:+.2f} |")
P("")
P(f"total runtime {time.time()-T0:.1f}s")

json.dump(dict(meta=dict(runtime_s=round(time.time() - T0, 1), prereg="data/rf105_prereg.md"),
               variants=res, holes=hole_res, hourly=hourG),
          open(os.path.join(D, "rf105a_padding_hygiene.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf105a_padding_hygiene_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf105a_padding_hygiene_result.md / .json")
