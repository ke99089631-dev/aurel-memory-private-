# -*- coding: utf-8 -*-
"""c126: reach regime = price geometry? (prereg: data/c126_prereg.md)
Read-only. Uses ONLY existing caches: data/macro/*_m5_close.npz + data/c1_reaccel_paths_2010_2026.json
No new scan, no per-bar cache build, no MT5.
"""
import json, time, os, sys
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(20261221)

NV = 288      # trailing vol window (active bars)
H = 288       # forward horizon (active bars)
STRIDE = 12   # anchor every 12 active bars
MIN_N = 200   # min anchors per quarter
RW = np.sqrt(2.0 / np.pi)   # 0.79788 : E[max] of driftless BM over the unit scale

out = {"prereg": "data/c126_prereg.md", "RW_null": RW, "NV": NV, "H": H, "STRIDE": STRIDE}
log = []
def P(*a):
    s = " ".join(str(x) for x in a)
    log.append(s); print(s, flush=True)

# ---------- helpers ----------
def qkey(ts):
    d = datetime.fromtimestamp(int(ts), tz=timezone.utc)
    return d.year * 4 + (d.month - 1) // 3     # integer quarter id

def qlabel(k):
    return "%dQ%d" % (k // 4, k % 4 + 1)

def spearman(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    ra = rankdata(a); rb = rankdata(b)
    ra = ra - ra.mean(); rb = rb - rb.mean()
    den = np.sqrt((ra * ra).sum() * (rb * rb).sum())
    return float((ra * rb).sum() / den) if den > 0 else np.nan

def rankdata(x):
    x = np.asarray(x, float)
    o = np.argsort(x, kind="mergesort")
    r = np.empty(len(x), float); r[o] = np.arange(1, len(x) + 1)
    # average ties
    sx = x[o]
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and sx[j + 1] == sx[i]:
            j += 1
        if j > i:
            r[o[i:j + 1]] = (i + j + 2) / 2.0
        i = j + 1
    return r

def sp_p(rho, n):
    """two-sided asymptotic p for spearman"""
    if n < 5 or not np.isfinite(rho):
        return np.nan
    t = rho * np.sqrt((n - 2) / max(1e-12, 1 - rho * rho))
    # normal approx on t with df=n-2 (adequate for n>=20)
    from math import erfc, sqrt
    return float(erfc(abs(t) / sqrt(2)))

def partial_spearman(x, y, z):
    rx, ry, rz = rankdata(x), rankdata(y), rankdata(z)
    def resid(a, b):
        b1 = b - b.mean(); a1 = a - a.mean()
        beta = (a1 * b1).sum() / max(1e-12, (b1 * b1).sum())
        return a1 - beta * b1
    ex, ey = resid(rx, rz), resid(ry, rz)
    den = np.sqrt((ex * ex).sum() * (ey * ey).sum())
    return float((ex * ey).sum() / den) if den > 0 else np.nan

def rolling_std(r, n):
    """std of trailing n values ending at i (inclusive), via cumsum. r[0] unused."""
    c1 = np.concatenate(([0.0], np.cumsum(r)))
    c2 = np.concatenate(([0.0], np.cumsum(r * r)))
    i = np.arange(len(r))
    lo = np.maximum(0, i - n + 1)
    cnt = (i - lo + 1).astype(float)
    s1 = c1[i + 1] - c1[lo]
    s2 = c2[i + 1] - c2[lo]
    var = np.maximum(0.0, s2 / cnt - (s1 / cnt) ** 2) * cnt / np.maximum(1.0, cnt - 1)
    return np.sqrt(var)

def reach_from_prices(c, anchors):
    """forward up/down reach over H bars at anchors, normalized by trailing vol scale."""
    r = np.diff(np.log(c))                       # len n-1, r[i] = ret into bar i+1
    sd = rolling_std(r, NV)                      # sd[i] uses returns up to bar i+1
    # scale at bar t (index t>=1): trailing sd ending at return index t-1
    sw = np.lib.stride_tricks.sliding_window_view(c, H + 1)   # rows: t -> c[t..t+H]
    valid = anchors[(anchors >= NV + 1) & (anchors + H < len(c))]
    W = sw[valid]
    c0 = c[valid]
    s = sd[valid - 1] * c0 * np.sqrt(H)
    up = (W[:, 1:].max(axis=1) - c0) / s
    dn = (c0 - W[:, 1:].min(axis=1)) / s
    return valid, 0.5 * (up + dn), up, dn, s / (c0 * np.sqrt(H))

def quarterly(valid_idx, rho, qid_bar, dayid_bar, anchor_sub=None):
    q = qid_bar[valid_idx]
    res = {}
    for k in np.unique(q):
        m = q == k
        if m.sum() < MIN_N:
            continue
        res[int(k)] = {"n": int(m.sum()), "mean": float(rho[m].mean()),
                       "sd": float(rho[m].std(ddof=1)),
                       "idx": np.where(m)[0]}
    return res

# ---------- load & build per asset ----------
assets = ["XAU", "US500", "US100"]
A = {}
for nm in assets:
    z = np.load(os.path.join(ROOT, "data", "macro", "%s_m5_close.npz" % nm))
    ts, cl = z["ts"], z["close"]
    keep = np.concatenate(([True], cl[1:] != cl[:-1]))
    flat = 1.0 - keep.mean()
    ts_a, c_a = ts[keep], cl[keep]
    anchors = np.arange(0, len(c_a), STRIDE)
    vi, rho, up, dn, volu = reach_from_prices(c_a, anchors)
    qid = np.array([qkey(t) for t in ts_a[vi]])
    dayid = (ts_a[vi] // 86400).astype(np.int64)
    A[nm] = dict(ts=ts_a, c=c_a, vi=vi, rho=rho, up=up, dn=dn, vol=volu, qid=qid, day=dayid, flat=flat)
    P("[%s] bars=%d flat=%.3f active=%d anchors_valid=%d  span=%s..%s  rho_mean=%.4f (RW=%.4f)"
      % (nm, len(cl), flat, len(c_a), len(vi),
         datetime.fromtimestamp(int(ts_a[0]), timezone.utc).strftime("%Y-%m"),
         datetime.fromtimestamp(int(ts_a[-1]), timezone.utc).strftime("%Y-%m"),
         rho.mean(), RW))

P("build t=%.1fs" % (time.time() - T0))

# ---------- quarterly series ----------
def qseries(a, key="rho"):
    q = a["qid"]; v = a[key]
    ks, ms, ns, sds, vols = [], [], [], [], []
    for k in np.unique(q):
        m = q == k
        if m.sum() < MIN_N: continue
        ks.append(int(k)); ms.append(float(v[m].mean())); ns.append(int(m.sum()))
        sds.append(float(v[m].std(ddof=1))); vols.append(float(a["vol"][m].mean()))
    return np.array(ks), np.array(ms), np.array(ns), np.array(sds), np.array(vols)

Q = {}
for nm in assets:
    k, m, n, s, v = qseries(A[nm])
    Q[nm] = dict(k=k, mean=m, n=n, sd=s, vol=v)
    P("[%s] quarters=%d  %s..%s  rho_q range %.3f..%.3f" %
      (nm, len(k), qlabel(k[0]), qlabel(k[-1]), m.min(), m.max()))

# ---------- P1 reliability (3 splits) ----------
def split_half(a, mode):
    q = a["qid"]; v = a["rho"]
    ks, a1, a2 = [], [], []
    for k in np.unique(q):
        m = np.where(q == k)[0]
        if len(m) < MIN_N: continue
        if mode == "day":
            g = (a["day"][m] % 2) == 0
        elif mode == "half":
            g = np.arange(len(m)) < len(m) // 2
        else:  # anchor parity
            g = (np.arange(len(m)) % 2) == 0
        if g.sum() < 20 or (~g).sum() < 20: continue
        ks.append(k); a1.append(v[m][g].mean()); a2.append(v[m][~g].mean())
    r = spearman(a1, a2)
    return r, 2 * r / (1 + r) if r > -1 else np.nan, len(ks)

p1 = {}
for nm in assets:
    p1[nm] = {}
    for mode in ["day", "half", "parity"]:
        r, rxx, nq = split_half(A[nm], mode)
        p1[nm][mode] = dict(r_half=r, r_xx=rxx, nq=nq)
    # moment-based real-variance fraction (overlap corrected: n_eff = n*STRIDE/H)
    k, m, n, s, _ = Q[nm]["k"], Q[nm]["mean"], Q[nm]["n"], Q[nm]["sd"], None
    se2_naive = float(np.mean(s ** 2 / n))
    se2_ov = float(np.mean(s ** 2 / np.maximum(1.0, n * STRIDE / H)))
    vb = float(np.var(m, ddof=1))
    p1[nm]["moment"] = dict(var_between=vb, se2_naive=se2_naive, se2_overlap=se2_ov,
                            real_frac_naive=max(0.0, 1 - se2_naive / vb),
                            real_frac_overlap=max(0.0, 1 - se2_ov / vb))
    P("[P1 %s] r_xx day=%.3f half=%.3f parity=%.3f | real_frac naive=%.3f overlap-corr=%.3f"
      % (nm, p1[nm]["day"]["r_xx"], p1[nm]["half"]["r_xx"], p1[nm]["parity"]["r_xx"],
         p1[nm]["moment"]["real_frac_naive"], p1[nm]["moment"]["real_frac_overlap"]))

# ---------- P2 persistence AR(1), IS/OOS ----------
def ar1(k, m, lo=None, hi=None):
    ok = np.concatenate(([False], k[1:] == k[:-1] + 1))   # consecutive quarters only
    x = m[:-1][ok[1:]]; y = m[1:][ok[1:]]; kk = k[1:][ok[1:]]
    sel = np.ones(len(kk), bool)
    if lo is not None: sel &= kk >= lo
    if hi is not None: sel &= kk < hi
    if sel.sum() < 8: return np.nan, np.nan, int(sel.sum())
    r = spearman(x[sel], y[sel])
    return r, sp_p(r, int(sel.sum())), int(sel.sum())

CUT = 2019 * 4   # quarter id of 2019Q1
p2 = {}
for nm in assets:
    k, m = Q[nm]["k"], Q[nm]["mean"]
    rall, pall, nall = ar1(k, m)
    ris, pis, nis = ar1(k, m, hi=CUT)
    ros, pos, nos = ar1(k, m, lo=CUT)
    p2[nm] = dict(all=[rall, pall, nall], IS=[ris, pis, nis], OOS=[ros, pos, nos])
    P("[P2 %s] AR1 all=%+.3f(p=%.4f,n=%d) IS=%+.3f(p=%.4f,n=%d) OOS=%+.3f(p=%.4f,n=%d)"
      % (nm, rall, pall, nall, ris, pis, nis, ros, pos, nos))

# ---------- S1 counter-test: partial out quarterly vol change ----------
s1 = {}
for nm in assets:
    k, m, v = Q[nm]["k"], Q[nm]["mean"], Q[nm]["vol"]
    ok = np.concatenate(([False], k[1:] == k[:-1] + 1))
    x = m[:-1][ok[1:]]; y = m[1:][ok[1:]]
    v0 = v[:-1][ok[1:]]; v1 = v[1:][ok[1:]]
    g = np.log(v1 / v0)
    raw = spearman(x, y)
    par = partial_spearman(x, y, g)
    rg = spearman(y, g)
    s1[nm] = dict(raw=raw, partial=par, rho_y_volchange=rg, n=len(x))
    P("[S1 %s] AR1 raw=%+.3f -> partial(vol-change removed)=%+.3f | corr(rho_q, dlog vol)=%+.3f n=%d"
      % (nm, raw, par, rg, len(x)))

# ---------- P3 cross-asset ----------
p3 = {}
for pair in [("XAU", "US500"), ("XAU", "US100"), ("US500", "US100")]:
    a, b = pair
    ka, kb = Q[a]["k"], Q[b]["k"]
    common = np.intersect1d(ka, kb)
    ia = np.isin(ka, common); ib = np.isin(kb, common)
    r = spearman(Q[a]["mean"][ia], Q[b]["mean"][ib])
    # level-change version (robust to common trend)
    da = np.diff(Q[a]["mean"][ia]); db = np.diff(Q[b]["mean"][ib])
    rd = spearman(da, db)
    p3["%s~%s" % pair] = dict(rho=r, rho_diff=rd, nq=int(len(common)), p=sp_p(r, len(common)))
    P("[P3 %s~%s] level rho=%+.3f (p=%.4f, nq=%d)  diff rho=%+.3f" % (a, b, r, sp_p(r, len(common)), len(common), rd))

# ---------- P4 bridge: geometry rho_q vs scan quarterly mean max(mfe_R) ----------
d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]
qm = {}
for t in tr:
    k = qkey(t["entry_time"])
    qm.setdefault(k, []).append(max(t["mfe"]))
kq = sorted([k for k, v in qm.items() if len(v) >= 30])
mfe_q = np.array([np.mean(qm[k]) for k in kq])
nq_tr = np.array([len(qm[k]) for k in kq])
kq = np.array(kq)
kx, mx = Q["XAU"]["k"], Q["XAU"]["mean"]
common = np.intersect1d(kq, kx)
g = mx[np.isin(kx, common)]
f = mfe_q[np.isin(kq, common)]
r_p4 = spearman(g, f)
r_p4_pear = float(np.corrcoef(g, f)[0, 1])
dg, df_ = np.diff(g), np.diff(f)
r_p4_diff = spearman(dg, df_)
P("[P4] geometry rho_q vs scan mean max(mfe_R): spearman=%+.4f (p=%.5f, nq=%d) pearson=%+.4f | diff spearman=%+.4f"
  % (r_p4, sp_p(r_p4, len(common)), len(common), r_p4_pear, r_p4_diff))
p4 = dict(spearman=r_p4, p=sp_p(r_p4, len(common)), pearson=r_p4_pear, diff=r_p4_diff,
          nq=int(len(common)), trades=int(sum(nq_tr)))

# ---------- placebo: within-quarter return shuffle ----------
B = 200
nm = "XAU"
a = A[nm]
c = a["c"]; ts = a["ts"]
r_all = np.diff(np.log(c))
qid_bar = np.array([qkey(t) for t in ts[1:]])
qs = np.unique(qid_bar)
blocks = [np.where(qid_bar == k)[0] for k in qs]
anchors = np.arange(0, len(c), STRIDE)
pl_ar1, pl_rxx, pl_mean = [], [], []
tP = time.time()
for b in range(B):
    rr = r_all.copy()
    for idx in blocks:
        rr[idx] = rng.permutation(rr[idx])
    cc = np.concatenate(([c[0]], c[0] * np.exp(np.cumsum(rr))))
    vi, rho, _, _, _ = reach_from_prices(cc, anchors)
    q = a["qid"]   # same anchor positions -> same quarter labels
    ks, ms = [], []
    for k in np.unique(q):
        m = q == k
        if m.sum() < MIN_N: continue
        ks.append(int(k)); ms.append(float(rho[m].mean()))
    ks = np.array(ks); ms = np.array(ms)
    rr1, _, _ = ar1(ks, ms)
    pl_ar1.append(rr1); pl_mean.append(ms.mean())
    # split-half (day parity) on shuffled
    a1, a2 = [], []
    for k in np.unique(q):
        m = np.where(q == k)[0]
        if len(m) < MIN_N: continue
        g2 = (a["day"][m] % 2) == 0
        if g2.sum() < 20 or (~g2).sum() < 20: continue
        a1.append(rho[m][g2].mean()); a2.append(rho[m][~g2].mean())
    rh = spearman(a1, a2)
    pl_rxx.append(2 * rh / (1 + rh))
    if b == 0:
        P("placebo rep time=%.2fs" % (time.time() - tP))
pl_ar1 = np.array(pl_ar1); pl_rxx = np.array(pl_rxx); pl_mean = np.array(pl_mean)
obs_ar1 = p2["XAU"]["all"][0]; obs_rxx = p1["XAU"]["day"]["r_xx"]
pb = dict(B=B,
          ar1_mean=float(pl_ar1.mean()), ar1_sd=float(pl_ar1.std(ddof=1)),
          ar1_p95=float(np.percentile(pl_ar1, 95)),
          ar1_pval=float((pl_ar1 >= obs_ar1).mean()),
          rxx_mean=float(np.nanmean(pl_rxx)), rxx_p95=float(np.nanpercentile(pl_rxx, 95)),
          rxx_pval=float((pl_rxx >= obs_rxx).mean()),
          rho_level_mean=float(pl_mean.mean()), rho_level_sd=float(pl_mean.std(ddof=1)),
          obs_rho_level=float(Q["XAU"]["mean"].mean()))
P("[PLACEBO B=%d XAU] AR1 null mean=%+.3f sd=%.3f p95=%+.3f -> obs %+.3f perm-p=%.4f"
  % (B, pb["ar1_mean"], pb["ar1_sd"], pb["ar1_p95"], obs_ar1, pb["ar1_pval"]))
P("[PLACEBO] r_xx null mean=%.3f p95=%.3f -> obs %.3f perm-p=%.4f" % (pb["rxx_mean"], pb["rxx_p95"], obs_rxx, pb["rxx_pval"]))
P("[PLACEBO] rho LEVEL null %.4f +-%.4f vs obs %.4f (RW=%.4f)  z=%+.2f"
  % (pb["rho_level_mean"], pb["rho_level_sd"], pb["obs_rho_level"], RW,
     (pb["obs_rho_level"] - pb["rho_level_mean"]) / pb["rho_level_sd"]))

# ---------- verdicts ----------
V = {}
V["P1"] = all(p1[nm]["day"]["r_xx"] >= 0.70 for nm in assets)
V["P2"] = (p2["XAU"]["IS"][0] >= 0.40 and p2["XAU"]["IS"][1] < 0.0125 and
           p2["XAU"]["OOS"][0] >= 0.40 and p2["XAU"]["OOS"][1] < 0.0125)
V["P3"] = (p3["XAU~US500"]["rho"] >= 0.30 and p3["XAU~US100"]["rho"] >= 0.30)
V["P4"] = r_p4 >= 0.50
P("VERDICT P1=%s P2=%s P3=%s P4=%s  (HIT %d/4)" % (V["P1"], V["P2"], V["P3"], V["P4"], sum(V.values())))

# quarterly table for XAU
tbl = [dict(q=qlabel(int(k)), rho=float(m), n=int(n), vol=float(v))
       for k, m, n, v in zip(Q["XAU"]["k"], Q["XAU"]["mean"], Q["XAU"]["n"], Q["XAU"]["vol"])]
out.update(dict(flat={nm: A[nm]["flat"] for nm in assets},
                rho_mean={nm: float(A[nm]["rho"].mean()) for nm in assets},
                nq={nm: int(len(Q[nm]["k"])) for nm in assets},
                P1=p1, P2=p2, P3=p3, P4=p4, S1=s1, placebo=pb, verdict=V,
                xau_quarters=tbl, runtime_s=time.time() - T0))
with open(os.path.join(ROOT, "data", "c126_reach_regime.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=float)
with open(os.path.join(ROOT, "data", "c126_reach_regime_log.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(log))
P("DONE t=%.1fs" % (time.time() - T0))
