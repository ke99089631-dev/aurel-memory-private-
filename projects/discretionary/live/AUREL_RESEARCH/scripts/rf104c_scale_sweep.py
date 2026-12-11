# -*- coding: utf-8 -*-
"""
[REFUTE] cycle104 / attack 3 - is the headline a product of picking L=274?
Pre-registered in data/rf104_prereg.md (R5).

c104 ran its sign-permutation null at ONE scale (L=274, ~22.8h) and swept L only for the
raw zeta level (its 1-8), never with a null attached. My pre-registered prediction: gold's
departure concentrates near L=274 and falls inside the null at L=72. If instead gold departs
at 4/4 scales, my attack fails and c104's cell-level claim generalises across scale.

Also re-runs the gold-vs-US500 contrast (rf104a R3) at every scale with matched draws, so the
"only gold departs" headline is tested at more than one window length.

Read-only, existing npz only. NO new M5 scan, NO new path cache.
"""
import json, os, time, math
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
SEED = 551209
NDRAW = int(os.environ.get("RF_NDRAW", "40"))
STEP, GAP = 17, 15
LS = [72, 144, 274, 576]
out = []
def P(s=""):
    out.append(str(s)); print(s)

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

def demean(x, g):
    u, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=x, minlength=len(u)); c = np.bincount(inv, minlength=len(u))
    return x - (s / c)[inv]

def load(sym):
    if sym == "XAU":
        z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
    else:
        z = np.load(os.path.join(D, "macro", f"{sym}_m5_close.npz"))
    return z["close"].astype(float), z["ts"].astype(np.int64)

def prep(c, ts, LW):
    WW = LW + GAP - 1
    dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
    S = roll_sum(mag, LW); N = roll_sum((mag > 0).astype(float), LW)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    WK = roll_sum(((dow == 0) | (dow == 6)).astype(float), LW)
    pos = np.arange(WW + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64)
    j = pos - GAP
    V = S[j] / LW; PHI = N[j] / LW; price = c[pos]; wkf = WK[j] / LW
    base = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0) & (wkf <= 0.0)
    return dict(mag=mag, pos=pos, yr=yr, hr=hr, V=V, PHI=PHI, price=price, base=base, WW=WW, LW=LW)

def rng_of(level, pos, LW, WW):
    r = np.full(len(pos), np.nan)
    blk_n = max(1, int(4.0e6 // LW))
    ar = np.arange(LW)
    for s in range(0, len(pos), blk_n):
        e = min(s + blk_n, len(pos)); ix = (pos[s:e] - WW)[:, None] + ar[None, :]
        b = level[ix]; r[s:e] = b.max(1) - b.min(1)
    return r

def coef(d, m, RNG):
    ok = m & np.isfinite(RNG) & (RNG > 0)
    n = int(ok.sum())
    if n < 500: return None
    Y = np.log(RNG[ok] / d["price"][ok])
    g = d["yr"][ok] * 100 + d["hr"][ok]
    A = np.column_stack([np.ones(n), demean(np.log(d["V"][ok]), g),
                         demean(np.log(d["PHI"][ok]), g), demean(np.log(d["price"][ok]), g)])
    b = np.linalg.pinv(A.T @ A) @ (A.T @ demean(Y, g))
    cV, cP = float(b[1]), float(b[2])
    return dict(n=n, bA=cV, zeta=1.0 + cP / cV)

def betacf(a, b, x):
    MAXIT, EPS, FPMIN = 300, 3.0e-16, 1.0e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0; d = 1.0 - qab * x / qap
    if abs(d) < FPMIN: d = FPMIN
    d = 1.0 / d; h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN: d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN: c = FPMIN
        d = 1.0 / d; h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN: d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN: c = FPMIN
        d = 1.0 / d; de = d * c; h *= de
        if abs(de - 1.0) < EPS: break
    return h

def betai(a, b, x):
    if x <= 0.0: return 0.0
    if x >= 1.0: return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x)
    if x < (a + 1.0) / (a + b + 2.0): return math.exp(lb) * betacf(a, b, x) / a
    return 1.0 - math.exp(lb) * betacf(b, a, 1.0 - x) / b

def t_sf2(t, df):
    t = abs(float(t)); return float(betai(0.5 * df, 0.5, df / (df + t * t)))

MKT = {"XAU": [("IS", 2010, 2017), ("OOS", 2018, 2026)],
       "US500": [("IS", 2018, 2021), ("OOS", 2022, 2026)]}

P("# [REFUTE] cycle104 / attack 3 - sign-permutation null at FOUR scales (R5)")
P("")
P(f"L in {LS} bars (= {[round(x*5/60,1) for x in LS]} h). NDRAW = {NDRAW}, seed {SEED}.")
P("close-only, weekend-free, year x hour FE. c104c tested L=274 only.")
P("")
P("| market | window | L | hours | n | REAL ζ | REAL b_A | null ζ mean | null sd | **REAL-null** | **t** | p | 帰無内? |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
RES = {}
RAW = {}
infl = math.sqrt(1.0 + 1.0 / NDRAW)
for sym in MKT:
    c, ts = load(sym)
    for LW in LS:
        d = prep(c, ts, LW)
        wins = {}
        for wname, a, b_ in MKT[sym]:
            wins[wname] = d["base"] & (d["yr"] >= a) & (d["yr"] <= b_)
        need = wins["IS"] | wins["OOS"]
        subpos = d["pos"][need]
        sub = {k: (v[need] if isinstance(v, np.ndarray) and v.shape == d["pos"].shape else v)
               for k, v in d.items()}
        sub["pos"] = subpos
        sm = {w: wins[w][need] for w in wins}
        realR = rng_of(c, subpos, LW, d["WW"])
        rc = {w: coef(sub, sm[w], realR) for w in sm}
        rg = np.random.default_rng(SEED + LW)
        dr = {w: [] for w in sm}
        for _ in range(NDRAW):
            sgn = rg.choice(np.array([-1.0, 1.0]), len(d["mag"]))
            R = rng_of(np.cumsum(d["mag"] * sgn), subpos, LW, d["WW"])
            for w in sm:
                o = coef(sub, sm[w], R)
                if o: dr[w].append(o["zeta"])
        for wname, a, b_ in MKT[sym]:
            if rc[wname] is None or len(dr[wname]) < 10: continue
            zs = np.array(dr[wname]); mu, sd = zs.mean(), zs.std(ddof=1)
            df_ = rc[wname]["zeta"] - mu
            t = df_ / (sd * infl); p = t_sf2(t, len(zs) - 1)
            RES[f"{sym}|{wname}|{LW}"] = dict(n=rc[wname]["n"], real=rc[wname]["zeta"],
                                              bA=rc[wname]["bA"], mu=float(mu), sd=float(sd),
                                              diff=float(df_), t=float(t), p=p,
                                              n_below=int((zs <= rc[wname]["zeta"]).sum()))
            RAW[f"{sym}|{wname}|{LW}"] = [float(v) for v in zs]
            P(f"| {sym} | {wname} | {LW} | {LW*5/60:.1f} | {rc[wname]['n']:,} | {rc[wname]['zeta']:+.4f} | "
              f"{rc[wname]['bA']:+.4f} | {mu:+.4f} | {sd:.4f} | **{df_:+.4f}** | **{t:+.2f}** | {p:.1e} | "
              f"{'yes' if abs(t) < 2 else '**NO**'} |")
        del d, sub
    del c, ts
P("")
P(f"[cells done {time.time()-T0:.1f}s]")
P("")

P("## R5 判定")
P("")
gold = {k: v for k, v in RES.items() if k.startswith("XAU")}
nneg = sum(1 for v in gold.values() if v["diff"] < 0)
nsig = sum(1 for v in gold.values() if v["diff"] < 0 and abs(v["t"]) > 2)
P(f"- 金 {len(gold)} セル（2 窓 x {len(LS)} 尺度）のうち **乖離が負 = {nneg}/{len(gold)}**、"
  f"**負かつ |t|>2 = {nsig}/{len(gold)}**")
P(f"- 私の事前予測「L=72 で |t| < 2 に落ちる」: "
  + ", ".join(f"{w} L=72 t={gold[f'XAU|{w}|72']['t']:+.2f}" for w in ("IS", "OOS") if f"XAU|{w}|72" in gold))
P("")
P("| market | window | " + " | ".join(f"L={L}" for L in LS) + " |")
P("|---|---|" + "---|" * len(LS))
for sym in MKT:
    for wname, a, b_ in MKT[sym]:
        row = [f"{RES[f'{sym}|{wname}|{L}']['diff']:+.4f} (t {RES[f'{sym}|{wname}|{L}']['t']:+.1f})"
               if f"{sym}|{wname}|{L}" in RES else "-" for L in LS]
        P(f"| {sym} | {wname} | " + " | ".join(row) + " |")
P("")
P("## R5b  金 vs US500 の対比を尺度ごとに（rf104a R3 の再掲・draw を対にする）")
P("")
P("| L | 金 IS-窓 乖離 | US500 IS-窓 乖離 | DiD | t | 分離? | 金 OOS 乖離 | US500 OOS 乖離 | DiD | t | 分離? |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
DID = {}
for LW in LS:
    row = [str(LW)]
    for wname in ("IS", "OOS"):
        kg, ki = f"XAU|{wname}|{LW}", f"US500|{wname}|{LW}"
        if kg not in RES or ki not in RES:
            row += ["-", "-", "-", "-", "-"]; continue
        dg = np.array(RAW[kg]); di = np.array(RAW[ki])
        n = min(len(dg), len(di))
        nd = (dg[:n] - dg[:n].mean()) - (di[:n] - di[:n].mean())
        sd = float(nd.std(ddof=1)) * math.sqrt(1.0 + 1.0 / n)
        did = RES[kg]["diff"] - RES[ki]["diff"]
        t = did / sd
        DID[f"{wname}|{LW}"] = dict(did=did, t=float(t), p=t_sf2(t, n - 1))
        row += [f"{RES[kg]['diff']:+.4f}", f"{RES[ki]['diff']:+.4f}", f"**{did:+.4f}**",
                f"{t:+.2f}", "**YES**" if abs(t) > 1.96 else "NO"]
    P("| " + " | ".join(row) + " |")
P("")
nd_sep = sum(1 for v in DID.values() if abs(v["t"]) > 1.96)
P(f"=> 金 vs US500 の対比が分離するのは **{nd_sep}/{len(DID)}** 尺度x窓。")
P("")
P("## b_A の尺度プロファイル（R1 の副産物: 尺度同次性の破れは金固有か）")
P("")
P("| market | window | " + " | ".join(f"b_A L={L}" for L in LS) + " |")
P("|---|---|" + "---|" * len(LS))
for sym in MKT:
    for wname, a, b_ in MKT[sym]:
        row = [f"{RES[f'{sym}|{wname}|{L}']['bA']:+.3f}" if f"{sym}|{wname}|{L}" in RES else "-"
               for L in LS]
        P(f"| {sym} | {wname} | " + " | ".join(row) + " |")
P("")
P(f"[total {time.time()-T0:.1f}s]")

json.dump(dict(meta=dict(seed=SEED, ndraw=NDRAW, LS=LS, STEP=STEP, GAP=GAP,
                         runtime_s=round(time.time() - T0, 1)),
               cells=RES, did=DID, null_draws=RAW),
          open(os.path.join(D, "rf104c_scale_sweep.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf104c_scale_sweep_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf104c_scale_sweep_result.md / .json")
