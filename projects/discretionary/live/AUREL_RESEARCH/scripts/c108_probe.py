# -*- coding: utf-8 -*-
"""
c108_probe - nuisance diagnostics ONLY, printed BEFORE the pre-registration is written.

Methodology candidate 319 (cycle106): read the data-generating process and print every quantity
that could confound the planned comparison, BEFORE writing any prediction.

This probe deliberately prints NO time-reversal statistic (no gamma, no A/B term, no z).
It prints only: coverage, per-year usable pair counts, session-day counts, flat-bar rates,
per-year sigma of 5-min log returns, grid contiguity, and the wall-clock cost of one full pass.

Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5, no orders, no R.
"""
import os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
out = []
def P(s=""):
    out.append(str(s)); print(s)

MK = ("XAU", "US500", "US100")
LAGS = (1, 2, 3, 6, 12)

def load(sym):
    f = "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"
    z = np.load(os.path.join(D, "macro", f))
    return z["ts"].astype(np.int64), z["close"].astype(float)

P("# c108 probe - nuisance diagnostics (NO test statistic printed)")
P("")
P("Grid/dow convention taken verbatim from c105a: dow = ((ts//86400 + 4) %% 7), weekday = 1..5.")
P("Pair (t-k, t) is usable iff: both bars weekday, same UTC day, ts[t]-ts[t-k] == 300*k,")
P("and both closes finite & > 0.  (flat bars are KEPT in the main spec: they contribute exactly 0)")
P("")

CACHE = {}
for sym in MK:
    ts, c = load(sym)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    yr = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    day = (ts // 86400).astype(np.int64)
    r = np.r_[np.nan, np.diff(np.log(np.where(c > 0, c, np.nan)))] * 1e4  # bp
    CACHE[sym] = (ts, yr, dow, day, r)
    d = np.diff(ts)
    P(f"## {sym}")
    P(f"- bars {len(ts):,} | {str(ts[0].astype('datetime64[s]'))[:10]} .. {str(ts[-1].astype('datetime64[s]'))[:10]}")
    u, cnt = np.unique(d, return_counts=True)
    top = sorted(zip(cnt.tolist(), u.tolist()), reverse=True)[:3]
    P(f"- ts diff histogram (top3, seconds:count): " + ", ".join(f"{v}:{n:,}" for n, v in top))
    wd = (dow >= 1) & (dow <= 5)
    fin = np.isfinite(r)
    P(f"- weekday bars {int(wd.sum()):,} ({wd.mean()*100:.2f}%) | flat (|r|==0) among weekday+finite: "
      f"{float((np.abs(r[wd & fin]) == 0).mean())*100:.2f}%")
    P(f"- UTC session-days with >=50 weekday bars: "
      f"{int((np.bincount(day[wd]-day.min()) >= 50).sum()):,}")
    P("")

P("## usable pair counts per lag (whole sample, weekday & same-UTC-day & contiguous)")
P("")
P("| market | " + " | ".join(f"k={k}" for k in LAGS) + " | days used (k=1) |")
P("|---|" + "---|" * (len(LAGS) + 1))
for sym in MK:
    ts, yr, dow, day, r = CACHE[sym]
    row, d1 = [], 0
    for k in LAGS:
        ok = np.zeros(len(r), bool)
        ok[k:] = ((dow[k:] >= 1) & (dow[k:] <= 5) & (dow[:-k] >= 1) & (dow[:-k] <= 5)
                  & (day[k:] == day[:-k]) & (ts[k:] - ts[:-k] == 300 * k)
                  & np.isfinite(r[k:]) & np.isfinite(r[:-k]))
        row.append(f"{int(ok.sum()):,}")
        if k == 1:
            d1 = len(np.unique(day[np.flatnonzero(ok)]))
    P(f"| {sym} | " + " | ".join(row) + f" | {d1:,} |")
P("")

P("## per-year sigma of 5-min log return (bp) and usable k=1 pairs  [scale nuisance only]")
P("")
P("| market | year | sigma_bp | pairs k=1 | days |")
P("|---|---|---|---|---|")
for sym in MK:
    ts, yr, dow, day, r = CACHE[sym]
    ok = np.zeros(len(r), bool)
    ok[1:] = ((dow[1:] >= 1) & (dow[1:] <= 5) & (dow[:-1] >= 1) & (dow[:-1] <= 5)
              & (day[1:] == day[:-1]) & (ts[1:] - ts[:-1] == 300)
              & np.isfinite(r[1:]) & np.isfinite(r[:-1]))
    idx = np.flatnonzero(ok)
    for y in sorted(set(yr[idx].tolist())):
        j = idx[yr[idx] == y]
        P(f"| {sym} | {y} | {float(np.std(r[j])):.3f} | {len(j):,} | {len(np.unique(day[j])):,} |")
P("")

# cost of one full pass (per-day sufficient statistics for all lags, one market)
ts, yr, dow, day, r = CACHE["XAU"]
t1 = time.time()
for k in LAGS:
    ok = np.zeros(len(r), bool)
    ok[k:] = ((dow[k:] >= 1) & (dow[k:] <= 5) & (dow[:-k] >= 1) & (dow[:-k] <= 5)
              & (day[k:] == day[:-k]) & (ts[k:] - ts[:-k] == 300 * k)
              & np.isfinite(r[k:]) & np.isfinite(r[:-k]))
    i = np.flatnonzero(ok)
    x1, x0 = r[i], r[i - k]
    dd = day[i]
    u, inv = np.unique(dd, return_inverse=True)
    _ = np.bincount(inv, weights=x1 * x1 * x0, minlength=len(u))
    _ = np.bincount(inv, weights=x1 * x0 * x0, minlength=len(u))
P(f"## budget: one full XAU per-day sufficient-statistic pass over {len(LAGS)} lags = {time.time()-t1:.2f} s")
P(f"total probe {time.time()-T0:.1f} s")

open(os.path.join(D, "c108_probe.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
