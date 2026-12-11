# -*- coding: utf-8 -*-
"""
[REFUTE] cycle104 / attack 4 - the row filter the headline null never varied.

c104's MAIN spec in its own §1 is S1 = year x hour FE on ALL rows. But c104c (the sign-null
that produced the headline -0.085) silently runs on the S2 row set (weekend-free windows),
and S2 is exactly where c104's own table shows gold's b_A jumping 1.0711 -> 1.2237 while the
indices do not move (US500 1.0367 -> 1.0285, US100 0.9778 -> 0.9721). c104 §7-2 also flags S2
as the spec where identification WEAKENS (sd(log phi) 0.55 -> 0.17, CIs 3-5x wider).

So: does gold's departure from its own sign-permutation null survive when the weekend rows
are put BACK (= c104's declared main spec), and under year-month x hour FE?

Pre-registered prediction (mine, confidence medium): the gold departure SHRINKS by more than
half once weekend rows are restored, because the weekend-straddling windows are the high-
leverage low-phi rows and the sign null cannot reproduce the flat-bar geometry. If instead it
survives all 4 spec x 2 windows, my attack fails.

Read-only, existing npz only. NO new M5 scan, NO new path cache.
"""
import json, os, time, math
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
SEED = 330817
NDRAW = int(os.environ.get("RF_NDRAW", "60"))
STEP, GAP, LW = 17, 15, 274
WW = LW + GAP - 1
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
    z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz" if sym == "XAU"
                             else f"{sym}_m5_close.npz"))
    return z["close"].astype(float), z["ts"].astype(np.int64)

def prep(c, ts):
    dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
    S = roll_sum(mag, LW); N = roll_sum((mag > 0).astype(float), LW)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    WK = roll_sum(((dow == 0) | (dow == 6)).astype(float), LW)
    pos = np.arange(WW + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    mo = t.astype("datetime64[s]").astype("datetime64[M]").astype(int)
    hr = ((t // 3600) % 24).astype(np.int64)
    j = pos - GAP
    V = S[j] / LW; PHI = N[j] / LW; price = c[pos]; wkf = WK[j] / LW
    fin = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0)
    return dict(mag=mag, pos=pos, yr=yr, mo=mo, hr=hr, V=V, PHI=PHI, price=price,
                fin=fin, wkfree=(wkf <= 0.0))

def rng_of(level, pos):
    r = np.full(len(pos), np.nan)
    ar = np.arange(LW)
    for s in range(0, len(pos), 20000):
        e = min(s + 20000, len(pos)); ix = (pos[s:e] - WW)[:, None] + ar[None, :]
        b = level[ix]; r[s:e] = b.max(1) - b.min(1)
    return r

def coef(d, m, RNG, fe):
    ok = m & np.isfinite(RNG) & (RNG > 0)
    n = int(ok.sum())
    if n < 500: return None
    Y = np.log(RNG[ok] / d["price"][ok])
    g = (d["yr"][ok] * 100 + d["hr"][ok]) if fe == "yh" else (d["mo"][ok] * 100 + d["hr"][ok])
    A = np.column_stack([np.ones(n), demean(np.log(d["V"][ok]), g),
                         demean(np.log(d["PHI"][ok]), g), demean(np.log(d["price"][ok]), g)])
    b = np.linalg.pinv(A.T @ A) @ (A.T @ demean(Y, g))
    cV, cP = float(b[1]), float(b[2])
    return dict(n=n, bA=cV, zeta=1.0 + cP / cV, sdphi=float(np.std(np.log(d["PHI"][ok]))))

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

SPECS = [("S1  all rows, year x hour FE      (c104 の宣言した主 spec)", False, "yh"),
         ("S2  weekend-free, year x hour FE   (c104c の見出し)", True, "yh"),
         ("S3  weekend-free, yearmonth x hour", True, "mh"),
         ("S4  all rows, yearmonth x hour", False, "mh")]
MKT = {"XAU": [("IS 2010-2017", 2010, 2017), ("OOS 2018-26H1", 2018, 2026)],
       "US500": [("IS 2018-2021", 2018, 2021), ("OOS 2022-26H1", 2022, 2026)]}

P("# [REFUTE] cycle104 / attack 4 - swap the row filter and the FE that the headline null fixed")
P("")
P(f"L={LW}, close-only, NDRAW={NDRAW}, seed {SEED}. 4 spec x 2 markets x 2 windows.")
P("")
RES = {}
infl = math.sqrt(1.0 + 1.0 / NDRAW)
for sym in MKT:
    c, ts = load(sym)
    d0 = prep(c, ts)
    for si, (sname, wkonly, fe) in enumerate(SPECS):
        wins = {}
        for wname, a, b_ in MKT[sym]:
            m = d0["fin"] & (d0["yr"] >= a) & (d0["yr"] <= b_)
            if wkonly: m = m & d0["wkfree"]
            wins[wname] = m
        need = wins[MKT[sym][0][0]] | wins[MKT[sym][1][0]]
        subpos = d0["pos"][need]
        sub = {k: (v[need] if isinstance(v, np.ndarray) and v.shape == d0["pos"].shape else v)
               for k, v in d0.items()}
        sub["pos"] = subpos
        sm = {w: wins[w][need] for w in wins}
        realR = rng_of(c, subpos)
        rc = {w: coef(sub, sm[w], realR, fe) for w in sm}
        rg = np.random.default_rng(SEED + 1000 * si)
        dr = {w: [] for w in sm}
        for _ in range(NDRAW):
            sgn = rg.choice(np.array([-1.0, 1.0]), len(d0["mag"]))
            R = rng_of(np.cumsum(d0["mag"] * sgn), subpos)
            for w in sm:
                o = coef(sub, sm[w], R, fe)
                if o: dr[w].append(o["zeta"])
        for wname, a, b_ in MKT[sym]:
            if rc[wname] is None: continue
            zs = np.array(dr[wname]); mu, sd = zs.mean(), zs.std(ddof=1)
            df_ = rc[wname]["zeta"] - mu; t = df_ / (sd * infl)
            RES[f"{sym}|{wname}|{sname[:2]}"] = dict(
                spec=sname, n=rc[wname]["n"], real=rc[wname]["zeta"], bA=rc[wname]["bA"],
                sdphi=rc[wname]["sdphi"], mu=float(mu), sd=float(sd), diff=float(df_),
                t=float(t), p=t_sf2(t, len(zs) - 1), n_below=int((zs <= rc[wname]["zeta"]).sum()),
                ndraw=len(zs))
        del sub
    del c, ts, d0
P("| market | window | spec | n | sd(logφ) | REAL ζ | REAL b_A | null mean | null sd | **REAL-null** | **t** | p | 帰無内? |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for sym in MKT:
    for wname, a, b_ in MKT[sym]:
        for sname, wkonly, fe in SPECS:
            k = f"{sym}|{wname}|{sname[:2]}"
            if k not in RES: continue
            v = RES[k]
            P(f"| {sym} | {wname[:3]} | **{sname[:2]}** | {v['n']:,} | {v['sdphi']:.3f} | {v['real']:+.4f} | "
              f"{v['bA']:+.4f} | {v['mu']:+.4f} | {v['sd']:.4f} | **{v['diff']:+.4f}** | **{v['t']:+.2f}** | "
              f"{v['p']:.1e} | {'yes' if abs(v['t']) < 2 else '**NO**'} |")
P("")
P(f"[cells done {time.time()-T0:.1f}s]")
P("")
P("## 判定")
P("")
g = {k: v for k, v in RES.items() if k.startswith("XAU")}
P(f"- 金 {len(g)} セル: 乖離が負 = **{sum(1 for v in g.values() if v['diff']<0)}/{len(g)}**、"
  f"負かつ |t|>2 = **{sum(1 for v in g.values() if v['diff']<0 and abs(v['t'])>2)}/{len(g)}**")
for wname in ("IS", "OOS"):
    ks = [k for k in g if k.split("|")[1][:3] == wname]
    if not ks: continue
    s2 = [k for k in ks if k.endswith("S2")]
    base = g[s2[0]]["diff"] if s2 else float("nan")
    P(f"- 金 {wname}: S2（見出し）{base:+.4f} に対し "
      + "／".join(f"{k.split('|')[2]} {g[k]['diff']:+.4f} (t {g[k]['t']:+.2f})" for k in sorted(ks)))
P("")
halved = [k for k, v in g.items()
          if k.endswith(("S1", "S4")) and (k[:-2] + "S2") in g
          and abs(v["diff"]) < 0.5 * abs(g[k[:-2] + "S2"]["diff"])]
P("**私の事前予測「週末行を戻すと乖離が半分以下に縮む」**: "
  + ("**外れ（半分以下になったセルは無い）**" if not halved else f"**的中** {halved}"))
P("")
u = {k: v for k, v in RES.items() if k.startswith("US500")}
P(f"- US500 {len(u)} セル: 乖離が負 = **{sum(1 for v in u.values() if v['diff']<0)}/{len(u)}**、"
  f"負かつ |t|>2 = **{sum(1 for v in u.values() if v['diff']<0 and abs(v['t'])>2)}/{len(u)}**")
P("")
P("### b_A（尺度同次性 1.0 からの乖離）の spec 依存")
P("")
P("| market | window | " + " | ".join(s[:2] for s, _, _ in SPECS) + " |")
P("|---|---|" + "---|" * len(SPECS))
for sym in MKT:
    for wname, a, b_ in MKT[sym]:
        row = [f"{RES[f'{sym}|{wname}|{s[:2]}']['bA']:+.3f}" if f"{sym}|{wname}|{s[:2]}" in RES else "-"
               for s, _, _ in SPECS]
        P(f"| {sym} | {wname[:3]} | " + " | ".join(row) + " |")
P("")
P(f"[total {time.time()-T0:.1f}s]")

json.dump(dict(meta=dict(seed=SEED, ndraw=NDRAW, L=LW, STEP=STEP, GAP=GAP,
                         runtime_s=round(time.time() - T0, 1)), cells=RES),
          open(os.path.join(D, "rf104d_spec_swap.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf104d_spec_swap_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf104d_spec_swap_result.md / .json")
