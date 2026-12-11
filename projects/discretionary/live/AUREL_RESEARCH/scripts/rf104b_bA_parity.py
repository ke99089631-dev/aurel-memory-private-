# -*- coding: utf-8 -*-
"""
[REFUTE] cycle104 / attack 2 - the ratio's DENOMINATOR, a fresh high-draw null, and the
year jackknife. Pre-registered in data/rf104_prereg.md (R1, R4, kill-condition 1).

R1 (main): zeta = b_phi/b_A is a RATIO. c104c reports REAL b_A = 1.2182 (IS) / 1.1650 (OOS)
    for gold - 17-22% off the 1.0 that exact scale homogeneity forces - while the indices sit
    within 4%. c104c's loop stores only ["zeta"] from fit(), so the NULL's b_A was never
    looked at. If REAL b_A sits outside its own null, "zeta is 0.085 lower" mixes a numerator
    channel with a denominator channel. Exact decomposition:
        zeta_r - zeta_0 = (c_phi_r - c_phi_0)/c_V_r  +  c_phi_0*(1/c_V_r - 1/c_V_0)
                          \_____ numerator _____/      \______ denominator ______/
R4: leave-one-year-out on gold, REAL and null re-estimated on the SAME year set.
Kill-1: NDRAW >= 120 with a FRESH seed (independent replication of c104c's 12 draws).

Arithmetic is c104c's, verified by reproducing REAL zeta to 1e-6. Read-only, existing npz only.
"""
import json, os, time, math
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
SEED = 970411                      # deliberately NOT c104c's 104304: independent replication
NDRAW = int(os.environ.get("RF_NDRAW", "120"))
rng = np.random.default_rng(SEED)
STEP, LW, GAP = 17, 274, 15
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

def prep(sym):
    if sym == "XAU":
        z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz")); c = z["close"].astype(float)
    else:
        z = np.load(os.path.join(D, "macro", f"{sym}_m5_close.npz")); c = z["close"].astype(float)
    ts = z["ts"].astype(np.int64)
    dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
    act = (mag > 0).astype(float)
    S = roll_sum(mag, LW); N = roll_sum(act, LW)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    WK = roll_sum(((dow == 0) | (dow == 6)).astype(float), LW)
    pos = np.arange(WW + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64); day = (t // 86400).astype(np.int64)
    j = pos - GAP
    V = S[j] / LW; PHI = N[j] / LW; price = c[pos]; wkf = WK[j] / LW
    base = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0) & (wkf <= 0.0)
    return dict(c=c, mag=mag, pos=pos, yr=yr, hr=hr, day=day, V=V, PHI=PHI, price=price, base=base)

def rng_of(level, pos):
    r = np.full(len(pos), np.nan)
    for s in range(0, len(pos), 20000):
        e = min(s + 20000, len(pos)); ix = (pos[s:e] - WW)[:, None] + np.arange(LW)[None, :]
        blk = level[ix]; r[s:e] = blk.max(1) - blk.min(1)
    return r

def coef(d, m, RNG):
    """point estimates only (no sandwich) - identical normal equations to c104c.fit"""
    ok = m & np.isfinite(RNG) & (RNG > 0)
    Y = np.log(RNG[ok] / d["price"][ok])
    g = d["yr"][ok] * 100 + d["hr"][ok]
    A = np.column_stack([np.ones(int(ok.sum())),
                         demean(np.log(d["V"][ok]), g),
                         demean(np.log(d["PHI"][ok]), g),
                         demean(np.log(d["price"][ok]), g)])
    b = np.linalg.pinv(A.T @ A) @ (A.T @ demean(Y, g))
    cV, cP = float(b[1]), float(b[2])
    return dict(n=int(ok.sum()), cV=cV, cphi=cP, bA=cV, bphi=cV + cP, zeta=1.0 + cP / cV)

# ---- t tools (shared with rf104a) ----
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

def t_crit(a2, df):
    lo, hi = 0.0, 200.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if t_sf2(mid, df) > a2: lo = mid
        else: hi = mid
    return 0.5 * (lo + hi)

CELLS = [("IS 2010-2017", 2010, 2017), ("OOS 2018-26H1", 2018, 2026)]
STORED = json.load(open(os.path.join(D, "c104c_sign_null.json")))["cells"]

P("# [REFUTE] cycle104 / attack 2 - the denominator of the ratio, fresh null, year jackknife")
P("")
P(f"XAU close-only, weekend-free, year x hour FE. L={LW} GAP={GAP} STEP={STEP}.")
P(f"**NDRAW = {NDRAW}, seed {SEED} (c104c used 12 draws, seed 104304) = independent replication.**")
P("")

d = prep("XAU")
realR = rng_of(d["c"], d["pos"])
masks, realc = {}, {}
for wname, a, b_ in CELLS:
    masks[wname] = d["base"] & (d["yr"] >= a) & (d["yr"] <= b_)
    realc[wname] = coef(d, masks[wname], realR)

P("## 0  再現チェック（c104c の算術をそのまま使っていることの証明）")
P("")
P("| window | n (mine / c104c) | REAL zeta (mine / c104c) | abs diff | REAL b_A (mine / c104c) |")
P("|---|---|---|---|---|")
okrep = True
for wname, a, b_ in CELLS:
    s = STORED[f"XAU|{wname}"]; r = realc[wname]
    dz = abs(r["zeta"] - s["real"]); okrep &= (dz < 1e-6) and (r["n"] == s["n"])
    P(f"| {wname} | {r['n']:,} / {s['n']:,} | {r['zeta']:+.6f} / {s['real']:+.6f} | {dz:.2e} | "
      f"{r['bA']:+.4f} / {s['bA']:+.4f} |")
P("")
P(("**再現 OK**" if okrep else "**再現 失敗 - 以下は読めない**") + "（REAL は決定的なので seed 無関係）。")
P("")

# restrict the heavy range computation to positions any cell needs
need = masks["IS 2010-2017"] | masks["OOS 2018-26H1"]
subpos = d["pos"][need]
sub = {k: (v[need] if isinstance(v, np.ndarray) and v.shape == d["pos"].shape else v)
       for k, v in d.items()}
sub["pos"] = subpos
submask = {w: masks[w][need] for w in masks}
years = sorted(set(int(y) for y in d["yr"][need]))

draws = {w: [] for w in masks}
jack = {w: {y: [] for y in years} for w in masks}
t1 = time.time()
for it in range(NDRAW):
    sgn = rng.choice(np.array([-1.0, 1.0]), len(d["mag"]))
    lvl = np.cumsum(d["mag"] * sgn)
    R = rng_of(lvl, subpos)
    for w in masks:
        draws[w].append(coef(sub, submask[w], R))
        for y in years:
            mm = submask[w] & (sub["yr"] != y)
            if mm.sum() > 500:
                jack[w][y].append(coef(sub, mm, R)["zeta"])
P(f"[{NDRAW} draws x 2 windows x (full + {len(years)} LOO) done {time.time()-t1:.1f}s]")
P("")

# ================= R1 =================
P("## R1  分母 b_A のパリティ検定（c104c が保存しなかった量）")
P("")
P("| window | REAL b_A | null b_A mean | null sd | **t(b_A)** | p | REAL b_A は帰無内? |")
P("|---|---|---|---|---|---|---|")
infl = math.sqrt(1.0 + 1.0 / NDRAW)
R1 = {}
for wname, a, b_ in CELLS:
    bs = np.array([x["bA"] for x in draws[wname]])
    mu, sd = bs.mean(), bs.std(ddof=1)
    t = (realc[wname]["bA"] - mu) / (sd * infl); p = t_sf2(t, NDRAW - 1)
    R1[wname] = dict(real=realc[wname]["bA"], mu=float(mu), sd=float(sd), t=float(t), p=p)
    P(f"| {wname} | {realc[wname]['bA']:+.4f} | {mu:+.4f} | {sd:.4f} | **{t:+.2f}** | {p:.2e} | "
      f"{'yes' if abs(t) < 2 else '**NO**'} |")
P("")
P("### R1b  Δζ の厳密分解（分子チャネル vs 分母チャネル）")
P("")
P("`zeta_r - zeta_0 = (c_phi_r - c_phi_0)/c_V_r + c_phi_0*(1/c_V_r - 1/c_V_0)`")
P("")
P("| window | **Δζ** | 分子チャネル | 分母チャネル | 分母の寄与率 | 事前固定線 1/3 |")
P("|---|---|---|---|---|---|")
for wname, a, b_ in CELLS:
    cVr, cPr = realc[wname]["cV"], realc[wname]["cphi"]
    cV0 = float(np.mean([x["cV"] for x in draws[wname]]))
    cP0 = float(np.mean([x["cphi"] for x in draws[wname]]))
    dz = (1 + cPr / cVr) - (1 + cP0 / cV0)
    num = (cPr - cP0) / cVr
    den = cP0 * (1.0 / cVr - 1.0 / cV0)
    share = abs(den) / (abs(num) + abs(den))
    R1[wname].update(dzeta=dz, num=num, den=den, den_share=share,
                     cVr=cVr, cPr=cPr, cV0=cV0, cP0=cP0)
    P(f"| {wname} | {dz:+.4f} | {num:+.4f} | {den:+.4f} | **{share*100:.1f}%** | "
      f"{'**超過**' if share > 1/3 else '以内'} |")
P("")
P("（分子・分母チャネルの和は Δζ に厳密一致: "
  + ", ".join(f"{wname} resid {R1[wname]['dzeta']-R1[wname]['num']-R1[wname]['den']:+.2e}"
              for wname, a, b_ in CELLS) + "）")
P("")

# ================= kill-1 : fresh high-draw null on zeta =================
P("## Kill-1  新 seed・NDRAW={} での ζ 乖離（c104c の 12 draw の独立再現）".format(NDRAW))
P("")
FAM6, FAM43 = 6, 43
tc6, tc43 = t_crit(0.05 / FAM6, NDRAW - 1), t_crit(0.05 / FAM43, NDRAW - 1)
P(f"t({NDRAW-1}) Bonferroni 臨界: 族 6 -> {tc6:.3f}／族 43 -> {tc43:.3f}")
P("")
P("| window | REAL ζ | null mean | null sd | **REAL-null** | **t** | 両側 p | 族6 | 族43 | c104c の z(12) |")
P("|---|---|---|---|---|---|---|---|---|---|")
KILL = {}
for wname, a, b_ in CELLS:
    zs = np.array([x["zeta"] for x in draws[wname]])
    mu, sd = zs.mean(), zs.std(ddof=1)
    diff = realc[wname]["zeta"] - mu
    t = diff / (sd * infl); p = t_sf2(t, NDRAW - 1)
    KILL[wname] = dict(real=realc[wname]["zeta"], mu=float(mu), sd=float(sd), diff=float(diff),
                       t=float(t), p=p, pass6=bool(abs(t) > tc6), pass43=bool(abs(t) > tc43),
                       q=[float(np.quantile(zs, q)) for q in (0.0, 0.05, 0.5, 0.95, 1.0)],
                       n_below=int((zs <= realc[wname]["zeta"]).sum()),
                       perm_p=float((np.sum(zs <= realc[wname]["zeta"]) + 1) / (NDRAW + 1)))
    P(f"| {wname} | {realc[wname]['zeta']:+.4f} | {mu:+.4f} | {sd:.4f} | **{diff:+.4f}** | **{t:+.2f}** | "
      f"{p:.2e} | {'**通る**' if abs(t)>tc6 else '通らない'} | {'**通る**' if abs(t)>tc43 else '通らない'} | "
      f"{STORED['XAU|'+wname]['z']:+.2f} |")
P("")
for wname, a, b_ in CELLS:
    k = KILL[wname]
    P(f"- {wname}: 帰無 {NDRAW} draw の範囲 [{k['q'][0]:+.4f}, {k['q'][4]:+.4f}]・5%分位 {k['q'][1]:+.4f}。"
      f"REAL を下回った draw = **{k['n_below']}/{NDRAW}** ⇒ 置換 p = **{k['perm_p']:.4f}**"
      + ("（12 draw では下限 0.077 だった）" if k['n_below'] == 0 else ""))
P("")
P("**破壊条件 1（|t| < 2 が在/外のどちらかで出る）**: "
  + ("**発火せず**" if all(abs(KILL[w]["t"]) >= 2 for w in KILL) else "**発火**")
  + f"（在 {KILL['IS 2010-2017']['t']:+.2f}／外 {KILL['OOS 2018-26H1']['t']:+.2f}）。")
P("")

# ================= R4 : leave-one-year-out =================
P("## R4  年 leave-one-year-out（REAL と帰無を同じ年集合で再推定）")
P("")
P("| 除外年 | 在: REAL-null | 在 t | 外: REAL-null | 外 t |")
P("|---|---|---|---|---|")
JK = {}
for y in years:
    row = [str(y)]
    for wname, a, b_ in CELLS:
        if not (a <= y <= b_) or len(jack[wname][y]) == 0:
            row += ["-", "-"]; continue
        mm = submask[wname] & (sub["yr"] != y)
        rz = coef(sub, mm, realR[need])["zeta"]
        zs = np.array(jack[wname][y]); mu, sd = zs.mean(), zs.std(ddof=1)
        df_ = rz - mu; t = df_ / (sd * infl)
        JK[f"{wname}|{y}"] = dict(diff=float(df_), t=float(t), real=float(rz), mu=float(mu))
        row += [f"{df_:+.4f}", f"{t:+.2f}"]
    P("| " + " | ".join(row) + " |")
P("")
for wname, a, b_ in CELLS:
    ds = [v["diff"] for k, v in JK.items() if k.startswith(wname)]
    ts = [v["t"] for k, v in JK.items() if k.startswith(wname)]
    full = KILL[wname]["diff"]
    P(f"- **{wname}**: LOO {len(ds)} 本すべて符号 {'負' if max(ds) < 0 else '混在'}／"
      f"乖離の範囲 [{min(ds):+.4f}, {max(ds):+.4f}]（全標本 {full:+.4f}）／"
      f"最大 |Δ| = {max(abs(x-full) for x in ds):.4f}（事前固定線 0.03）／|t| の最小 {min(abs(x) for x in ts):.2f}")
    worst = max(JK.items(), key=lambda kv: kv[1]["diff"] if kv[0].startswith(wname) else -9)
    P(f"  最も乖離を弱める年 = **{worst[0].split('|')[1]}**（除外時 {worst[1]['diff']:+.4f}）")
P("")
half = {}
for wname, a, b_ in CELLS:
    full = KILL[wname]["diff"]
    half[wname] = [k.split("|")[1] for k, v in JK.items()
                   if k.startswith(wname) and abs(v["diff"]) < 0.5 * abs(full)]
P("**破壊条件 3（1 年の除去で乖離が半分以下）**: "
  + ("**発火せず**" if not any(half.values()) else f"**発火** {half}")
  + "。")
P("")
P(f"[total {time.time()-T0:.1f}s]")

json.dump(dict(meta=dict(seed=SEED, ndraw=NDRAW, L=LW, GAP=GAP, STEP=STEP,
                         reproduced=bool(okrep), runtime_s=round(time.time() - T0, 1)),
               real={w: realc[w] for w in realc}, R1=R1, kill1=KILL, jackknife=JK,
               null_bA={w: [x["bA"] for x in draws[w]] for w in draws},
               null_zeta={w: [x["zeta"] for x in draws[w]] for w in draws}),
          open(os.path.join(D, "rf104b_bA_parity.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf104b_bA_parity_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf104b_bA_parity_result.md / .json")
