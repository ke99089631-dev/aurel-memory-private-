# -*- coding: utf-8 -*-
"""
c108a - MAIN pre-registered test: the arrow of time at M5 (Ramsey-Rothman bicovariance asymmetry).
Pre-registration: data/c108_prereg.md (written before this ran; c108_probe.py printed first and
printed NO test statistic).

Gamma_y(k) = [ mean(r_t^2 r_{t-k}) - mean(r_t r_{t-k}^2) ] / sigma_y^3      (dimensionless)
           = L_y(k) - M_y(k)
Year = unit of inference.  Window estimate = unweighted mean over years, CI = 1.96 sd / sqrt(#yr).

Null N_TR (exact): reverse each UTC day with prob 1/2.  Day-internal time reversal maps
A_d = sum r_t^2 r_{t-k}  <->  B_d = sum r_t r_{t-k}^2  exactly, so Gamma_d -> -Gamma_d.
=> null centre is exactly 0 by construction; draws give null sd and the overdispersion ratio.

Also runs the three pre-registered counter-argument checks C1 (winsorise), C2 (non-flat chain),
C3 (within-year shuffle placebo).

Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5, no orders, no R.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(1080001)
NDRAW = 200
MK = ("XAU", "US500", "US100")
LAGS = (1, 2, 3, 6, 12)
WIN = (("IS <=2017", 1990, 2017), ("OOS >=2018", 2018, 2099))
out, RES = [], {}
def P(s=""):
    out.append(str(s)); print(s)

def load(sym):
    f = "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"
    z = np.load(os.path.join(D, "macro", f))
    return z["ts"].astype(np.int64), z["close"].astype(float)

CACHE = {}
for sym in MK:
    ts, c = load(sym)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    yr = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    day = (ts // 86400).astype(np.int64)
    r = np.r_[np.nan, np.diff(np.log(np.where(c > 0, c, np.nan)))] * 1e4
    wd = (dow >= 1) & (dow <= 5) & np.isfinite(r)
    CACHE[sym] = dict(ts=ts, yr=yr, day=day, r=r, wd=wd)
    del ts, c


def pairset(d, k):
    """indices t with (t-k, t) usable: both weekday+finite, same UTC day, grid-contiguous."""
    ts, day, wd = d["ts"], d["day"], d["wd"]
    ok = np.zeros(len(wd), bool)
    ok[k:] = wd[k:] & wd[:-k] & (day[k:] == day[:-k]) & (ts[k:] - ts[:-k] == 300 * k)
    return np.flatnonzero(ok)


def daystats(d, idx, k, rv=None):
    """per-UTC-day sufficient statistics A_d, B_d, n_d for the given pair set."""
    r = d["r"] if rv is None else rv
    x1, x0 = r[idx], r[idx - k]
    dd = d["day"][idx]
    u, inv = np.unique(dd, return_inverse=True)
    A = np.bincount(inv, weights=x1 * x1 * x0, minlength=len(u))
    B = np.bincount(inv, weights=x1 * x0 * x0, minlength=len(u))
    n = np.bincount(inv, minlength=len(u)).astype(float)
    yday = d["yr"][idx][np.unique(inv, return_index=True)[1]]
    return u, A, B, n, yday


def sigma_by_year(d):
    idx = pairset(d, 1)
    s = {}
    for y in np.unique(d["yr"][idx]):
        s[int(y)] = float(np.std(d["r"][idx[d["yr"][idx] == y]]))
    return s


def cell(d, k, lo, hi, sig, rv=None, idx=None):
    """returns per-year Gamma/L/M arrays + per-day arrays restricted to the window."""
    if idx is None:
        idx = pairset(d, k)
    u, A, B, n, yday = daystats(d, idx, k, rv)
    m = (yday >= lo) & (yday <= hi)
    A, B, n, yday = A[m], B[m], n[m], yday[m]
    years = sorted(set(yday.tolist()))
    G, L, M, keep = [], [], [], []
    for y in years:
        j = yday == y
        if n[j].sum() < 20000:
            continue
        s3 = sig[y] ** 3
        a, b_, nn = A[j].sum(), B[j].sum(), n[j].sum()
        L.append(a / nn / s3); M.append(b_ / nn / s3); G.append((a - b_) / nn / s3); keep.append(y)
    return np.array(G), np.array(L), np.array(M), (A, B, n, yday, np.array(keep), sig)


def agg(v):
    v = np.asarray(v, float)
    if len(v) < 2:
        return float("nan"), float("nan")
    return float(v.mean()), float(1.96 * v.std(ddof=1) / np.sqrt(len(v)))


def null_sd(pack, ndraw=NDRAW):
    """exact day-reversal null: per day, flip sign of (A_d - B_d) with prob 1/2."""
    A, B, n, yday, years, sig = pack
    if len(years) == 0:
        return float("nan"), float("nan")
    diff = A - B
    draws = np.empty(ndraw)
    for b in range(ndraw):
        s = rng.choice((-1.0, 1.0), size=len(diff))
        dd = diff * s
        g = []
        for y in years:
            j = yday == y
            g.append(dd[j].sum() / n[j].sum() / sig[y] ** 3)
        draws[b] = float(np.mean(g))
    return float(draws.mean()), float(draws.std(ddof=1))


P("# c108a - the arrow of time at M5 (PRE-REGISTERED main test)")
P("")
P("Gamma(k) = [E r_t^2 r_{t-k} - E r_t r_{t-k}^2] / sigma_y^3 ; year = unit of inference.")
P(f"Null N_TR = exact day-reversal (A_d <-> B_d), {NDRAW} draws, seed 1080001. Null centre is 0 by construction.")
P("")

SIG = {s: sigma_by_year(CACHE[s]) for s in MK}

# ---------------- main cells: k = 1 ----------------
P("## 1. main cells (k=1, 5-minute arrow)")
P("")
P("| market | window | yrs | **Gamma(1)** | 95% CI | L(1) | M(1) | neg yrs | null mean | null sd | **z** | yr sd / null sd |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|")
MAIN = {}
for sym in MK:
    d = CACHE[sym]
    for wn, lo, hi in WIN:
        G, L, M, pack = cell(d, 1, lo, hi, SIG[sym])
        gm, gc = agg(G); lm, _ = agg(L); mm, _ = agg(M)
        nmu, nsd = null_sd(pack)
        z = gm / nsd if nsd == nsd and nsd > 0 else float("nan")
        od = float(np.std(G, ddof=1)) / nsd / np.sqrt(len(G)) if nsd > 0 else float("nan")
        MAIN[(sym, wn)] = dict(G=gm, ci=gc, L=lm, M=mm, z=z, nsd=nsd, nmu=nmu,
                               nyr=len(G), neg=int((G < 0).sum()), peryear=G.tolist(),
                               years=pack[4].tolist())
        P(f"| {sym} | {wn} | {len(G)} | **{gm:+.4f}** | [{gm-gc:+.4f},{gm+gc:+.4f}] | {lm:+.4f} | {mm:+.4f} "
          f"| {int((G<0).sum())}/{len(G)} | {nmu:+.5f} | {nsd:.5f} | **{z:+.1f}** | {od:.2f} |")
P("")
P("Bonferroni(6) threshold for the 6 judged cells: |z| >= 2.64.")
P("")

# ---------------- P3 null calibration ----------------
ref = max(abs(MAIN[("US500", w)]["G"]) for w in ("IS <=2017", "OOS >=2018"))
bad = [k for k, v in MAIN.items() if abs(v["nmu"]) > 0.1 * ref]
P(f"## 2. P3 null calibration: |null mean| <= 0.1*|Gamma_US500(1)|max = {0.1*ref:.5f}")
P("")
P(f"- violations: **{len(bad)}** / 6  -> P3 {'PASS' if not bad else 'FAIL (all numbers void)'}")
P("")

# ---------------- lag profile ----------------
P("## 3. lag profile (k = 1,2,3,6,12 bars = 5..60 min)")
P("")
P("| market | window | " + " | ".join(f"Gamma({k})" for k in LAGS) + " |")
P("|---|---|" + "---|" * len(LAGS))
LAGP = {}
for sym in MK:
    d = CACHE[sym]
    for wn, lo, hi in WIN:
        row = []
        for k in LAGS:
            G, _, _, _ = cell(d, k, lo, hi, SIG[sym])
            gm, gc = agg(G)
            LAGP[(sym, wn, k)] = (gm, gc)
            row.append(f"{gm:+.4f}")
        P(f"| {sym} | {wn} | " + " | ".join(row) + " |")
P("")

# ---------------- per-year series ----------------
P("## 4. per-year Gamma(1)  [D2: regime structure printed, NOT used as an edge claim]")
P("")
for sym in MK:
    d = CACHE[sym]
    G, _, _, pack = cell(d, 1, 1990, 2099, SIG[sym])
    yrs = pack[4]
    P(f"- **{sym}**: " + " ".join(f"{y}:{g:+.4f}" for y, g in zip(yrs, G)))
P("")

# ---------------- C1 winsorise ----------------
P("## 5. C1 (pre-registered) - tail artefact? winsorise |r| at year-internal 99.5%")
P("")
P("| market | window | Gamma(1) raw | Gamma(1) winsorised | ratio | verdict |")
P("|---|---|---|---|---|---|")
C1 = {}
for sym in MK:
    d = CACHE[sym]
    rv = d["r"].copy()
    for y in np.unique(d["yr"][d["wd"]]):
        m = d["wd"] & (d["yr"] == y)
        q = np.quantile(np.abs(rv[m]), 0.995)
        rv[m] = np.clip(rv[m], -q, q)
    for wn, lo, hi in WIN:
        G, _, _, _ = cell(d, 1, lo, hi, SIG[sym], rv=rv)
        gw, _ = agg(G)
        g0 = MAIN[(sym, wn)]["G"]
        rt = gw / g0 if g0 != 0 else float("nan")
        C1[(sym, wn)] = (gw, rt)
        P(f"| {sym} | {wn} | {g0:+.4f} | {gw:+.4f} | {rt:+.2f} | "
          f"{'TAIL ARTEFACT (|ratio|<0.3)' if abs(rt) < 0.3 else 'survives'} |")
P("")
P("note: sigma_y is kept at the RAW value so the two columns are in the same units.")
P("")

# ---------------- C2 non-flat chain ----------------
P("## 6. C2 (pre-registered) - staleness artefact? re-pair on the NON-FLAT chain")
P("")
P("| market | flat% | window | Gamma(1) raw | Gamma(1) non-flat chain | ratio | sign flip? |")
P("|---|---|---|---|---|---|---|")
C2 = {}
for sym in MK:
    d = CACHE[sym]
    nzmask = d["wd"] & (np.abs(d["r"]) > 0)
    nzi = np.flatnonzero(nzmask)
    flat = 1.0 - nzmask.sum() / max(d["wd"].sum(), 1)
    # chain-adjacent, same UTC day
    ok = (d["day"][nzi[1:]] == d["day"][nzi[:-1]])
    t_idx = nzi[1:][ok]; p_idx = nzi[:-1][ok]
    x1, x0 = d["r"][t_idx], d["r"][p_idx]
    dd = d["day"][t_idx]; yy = d["yr"][t_idx]
    for wn, lo, hi in WIN:
        m = (yy >= lo) & (yy <= hi)
        g = []
        for y in sorted(set(yy[m].tolist())):
            j = m & (yy == y)
            if j.sum() < 20000:
                continue
            s3 = SIG[sym][y] ** 3
            g.append(float(np.mean(x1[j] ** 2 * x0[j] - x1[j] * x0[j] ** 2) / s3))
        gm, _ = agg(g)
        g0 = MAIN[(sym, wn)]["G"]
        C2[(sym, wn)] = (gm, gm / g0 if g0 else float("nan"))
        P(f"| {sym} | {flat*100:.1f}% | {wn} | {g0:+.4f} | {gm:+.4f} | {gm/g0 if g0 else float('nan'):+.2f} "
          f"| {'YES - main result withdrawn' if gm*g0 < 0 else 'no'} |")
P("")

# ---------------- C3 shuffle placebo ----------------
P("## 7. C3 (pre-registered) - within-year shuffle placebo (order fully destroyed)")
P("")
P("| market | window | placebo mean Gamma | placebo sd | N_TR null sd | real Gamma |")
P("|---|---|---|---|---|---|")
for sym in MK:
    d = CACHE[sym]
    for wn, lo, hi in WIN:
        vals = []
        for b in range(20):
            rv = d["r"].copy()
            for y in np.unique(d["yr"][d["wd"]]):
                m = d["wd"] & (d["yr"] == y) & (d["yr"] >= lo) & (d["yr"] <= hi)
                if m.sum() < 1000:
                    continue
                v = rv[m]; rng.shuffle(v); rv[m] = v
            G, _, _, _ = cell(d, 1, lo, hi, SIG[sym], rv=rv)
            vals.append(float(np.mean(G)) if len(G) else np.nan)
        vals = np.array(vals, float)
        P(f"| {sym} | {wn} | {np.nanmean(vals):+.5f} | {np.nanstd(vals, ddof=1):.5f} "
          f"| {MAIN[(sym,wn)]['nsd']:.5f} | {MAIN[(sym,wn)]['G']:+.4f} |")
P("")

# ---------------- verdict on pre-registered predictions ----------------
P("## 8. pre-registered predictions - hit / miss")
P("")
idx_cells = [(s, w) for s in ("US500", "US100") for w, _, _ in WIN]
p1 = all(MAIN[c]["G"] < 0 and (MAIN[c]["G"] + MAIN[c]["ci"]) < 0 for c in idx_cells)
gidx = min(abs(MAIN[("US500", w)]["G"]) for w, _, _ in WIN), min(abs(MAIN[("US100", w)]["G"]) for w, _, _ in WIN)
thr = 0.5 * min(gidx)
xa = {w: MAIN[("XAU", w)]["G"] for w, _, _ in WIN}
p2_small = all(abs(v) < thr for v in xa.values())
p2_sign = any(np.sign(xa[w]) != np.sign(MAIN[("US500", w)]["G"]) for w, _, _ in WIN)
p3 = not bad
p4_cells = [c for c in idx_cells if MAIN[c]["G"] < 0 and (MAIN[c]["G"] + MAIN[c]["ci"]) < 0]
p4 = all(abs(LAGP[(c[0], c[1], 12)][0]) < abs(LAGP[(c[0], c[1], 1)][0]) for c in p4_cells) if p4_cells else None
p5 = all(abs(MAIN[c]["L"]) > 2 * abs(MAIN[c]["M"]) for c in p4_cells) if p4_cells else None
P(f"- **P1** (index Gamma(1)<0, CI excludes 0, both windows, both indices): **{'HIT' if p1 else 'MISS'}**")
P(f"- **P2** (XAU |Gamma| < 0.5*min(index) [thr={thr:.4f}] OR sign differs): "
  f"small={p2_small} sign-differs={p2_sign} -> **{'HIT' if (p2_small or p2_sign) else 'MISS'}**")
P(f"- **P3** (null centred): **{'HIT' if p3 else 'MISS'}**")
P(f"- **P4** (|Gamma(12)| < |Gamma(1)| on P1 cells): **{'HIT' if p4 else ('MISS' if p4 is False else 'n/a')}**")
P(f"- **P5** (|L(1)| > 2|M(1)| on P1 cells): **{'HIT' if p5 else ('MISS' if p5 is False else 'n/a')}**")
P(f"- overall verdict rule P1 & P2 & P3: **{'TRUE' if (p1 and (p2_small or p2_sign) and p3) else 'FALSE'}**")
P("")
P(f"runtime {time.time()-T0:.1f} s")

json.dump(dict(main={f"{k[0]}|{k[1]}": v for k, v in MAIN.items()},
               lag={f"{k[0]}|{k[1]}|{k[2]}": v for k, v in LAGP.items()},
               C1={f"{k[0]}|{k[1]}": v for k, v in C1.items()},
               C2={f"{k[0]}|{k[1]}": v for k, v in C2.items()},
               pred=dict(P1=bool(p1), P2=bool(p2_small or p2_sign), P3=bool(p3),
                         P4=(None if p4 is None else bool(p4)), P5=(None if p5 is None else bool(p5)))),
          open(os.path.join(D, "c108a_arrow_of_time.json"), "w"), indent=1)
open(os.path.join(D, "c108a_arrow_of_time_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
