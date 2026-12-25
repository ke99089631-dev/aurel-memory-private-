# -*- coding: utf-8 -*-
"""[rf143a] 反証レーン — 標的 c143 主族 M（FOMC +58.5% / MON -22.4%）と §5 A2 の自己減額。
事前固定 data/rf143_prereg.md のとおり。読取のみ・新規 scan ゼロ・発注ゼロ。
RF1 巡回帰無の漏れ / RF2 休場日汚染 / RF3 裾支配 / RF4 非予定会合 / RF5 プラセボ+日内局在
RF6 定義多重性 / RF7 maxT FWER
"""
import os, sys, json, time, datetime
import numpy as np

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro")
SEED = 20261228
B = 20000
rng = np.random.default_rng(SEED)
Z025 = 2.2414027276049473
Z80 = 0.8416212335729143
OUT = dict(prereg="data/rf143_prereg.md", seed=SEED, B=B, target="c143 familyM + A2")


def dow(d):
    return datetime.datetime.strptime(d, "%Y-%m-%d").weekday()


def meandiff(x, L):
    a, b = x[L], x[~L]
    if len(a) == 0 or len(b) == 0:
        return np.nan
    return float(a.mean() - b.mean())


def pval(obs, null):
    null = np.asarray(null, float)
    return float((np.abs(null) >= abs(obs) - 1e-15).sum() + 1) / (len(null) + 1)


# ================= 1. データ（c143 と同一の読み方・差分は明示） =================
z = np.load(os.path.join(MAC, "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64)
op, hi, lo, cl = z["open"], z["high"], z["low"], z["close"]
dayi = ts // 86400
uq, inv = np.unique(dayi, return_inverse=True)
nd = len(uq)
lr = np.zeros(len(ts)); lr[1:] = np.diff(np.log(cl))
newday = np.empty(len(ts), bool); newday[0] = True; newday[1:] = inv[1:] != inv[:-1]
lr[newday] = 0.0
vmask = ~newday                                   # 日内バーのみ
cnt_in = np.bincount(inv, weights=vmask.astype(float), minlength=nd)
sq = np.bincount(inv, weights=lr * lr, minlength=nd)
absr = np.bincount(inv, weights=np.abs(lr), minlength=nd)
nact = np.bincount(inv, weights=((lr != 0) & vmask).astype(float), minlength=nd)
dhi = np.full(nd, -np.inf); np.maximum.at(dhi, inv, hi)
dlo = np.full(nd, np.inf); np.minimum.at(dlo, inv, lo)
first_idx = np.zeros(nd, int); first_idx[inv[::-1]] = np.arange(len(ts))[::-1]
last_idx = np.zeros(nd, int); last_idx[inv] = np.arange(len(ts))
d_open, d_close = op[first_idx], cl[last_idx]

dstr = np.array([datetime.datetime.fromtimestamp(int(x) * 86400, datetime.timezone.utc).strftime("%Y-%m-%d")
                 for x in uq])
wdall = np.array([dow(d) for d in dstr])
keep = (wdall <= 4) & (absr > 0) & (cnt_in >= 200)       # c143 と同一
dstrA = dstr[keep]
wdA = wdall[keep]
yrA = np.array([int(d[:4]) for d in dstrA])
nA = len(dstrA)

LRV = np.log10(sq[keep] / cnt_in[keep])
LRNG = np.log10((dhi[keep] - dlo[keep]) / d_close[keep] + 1e-12)
RET = np.log(d_close[keep] / d_open[keep])
ABSRET = np.abs(RET)
NACT = nact[keep]

# ---- RF3 頑健応答: 日内二乗リターンの中央値 / 上位10%トリム平均 ----
iv = inv[vmask]; rv = lr[vmask]
cnts = np.bincount(iv, minlength=nd)
ordv = np.lexsort((np.abs(rv), iv))                 # 日ごとに |r| 昇順
offs = np.concatenate([[0], np.cumsum(cnts)[:-1]])
rank_in_day = np.arange(len(rv)) - offs[iv[ordv]]
# 中央値（偶数本は下側中央＝規約として固定）
mid = (cnts // 2)
sel = rank_in_day == mid[iv[ordv]]
med_sq = np.zeros(nd); med_sq[iv[ordv][sel]] = rv[ordv][sel] ** 2
# 上位10%トリム
kt = rank_in_day < np.floor(0.90 * cnts[iv[ordv]])
trim_sq = np.bincount(iv[ordv][kt], weights=rv[ordv][kt] ** 2, minlength=nd)
trim_n = np.bincount(iv[ordv][kt], minlength=nd)
LRV_MED = np.log10(med_sq[keep] + 1e-24)
LRV_TRIM = np.log10(trim_sq[keep] / np.maximum(trim_n[keep], 1) + 1e-24)

# ---- RF5b 日内窓分解: 17:00-22:00 UTC（FOMC 発表窓）----
sec = (ts % 86400)[vmask]
win = (sec >= 17 * 3600) & (sec < 22 * 3600)
sq_in = np.bincount(iv[win], weights=rv[win] ** 2, minlength=nd); n_in = np.bincount(iv[win], minlength=nd)
sq_out = np.bincount(iv[~win], weights=rv[~win] ** 2, minlength=nd); n_out = np.bincount(iv[~win], minlength=nd)
LRV_WIN = np.log10(sq_in[keep] / np.maximum(n_in[keep], 1) + 1e-24)
LRV_OUT = np.log10(sq_out[keep] / np.maximum(n_out[keep], 1) + 1e-24)

# ================= 2. ラベル（c143 と同一）＋変種 =================
def readcsv(fn):
    rows = []
    with open(os.path.join(MAC, fn), encoding="utf-8") as f:
        next(f)
        for line in f:
            line = line.strip()
            if line:
                rows.append(line.split(","))
    return rows


fo_rows = readcsv("FOMC_dates.csv")
FOMC_ALL = set(r[0] for r in fo_rows)
FOMC_SCHED = set(r[0] for r in fo_rows if r[2] == "1")
FOMC_UNSCH = set(r[0] for r in fo_rows if r[2] != "1")
CPI = set(r[0] for r in readcsv("CPI_dates.csv"))

dl = list(dstrA)
bym = {}
for d in dl:
    bym.setdefault(d[:7], []).append(d)


def mend_set(nlast, nfirst):
    s = set()
    for m, v in bym.items():
        for d in v[-nlast:]:
            s.add(d)
        for d in v[:nfirst]:
            s.add(d)
    return s


def opex_set(which):
    s = set()
    for m, v in bym.items():
        fr = [d for d in v if dow(d) == 4]
        if len(fr) >= which:
            s.add(fr[which - 1])
    return s


A = lambda st: np.array([d in st for d in dl])
LAB = {"MON": wdA == 0, "MEND": A(mend_set(2, 1)), "OPEX": A(opex_set(3)), "FOMC": A(FOMC_ALL)}

# ---- RF2a 米祝日（日付の算術だけ・前方被覆 100%） ----
def nth_dow(y, mo, w, n):
    d = datetime.date(y, mo, 1)
    d += datetime.timedelta(days=(w - d.weekday()) % 7)
    return d + datetime.timedelta(days=7 * (n - 1))


def last_dow(y, mo, w):
    d = datetime.date(y, mo + 1, 1) - datetime.timedelta(days=1) if mo < 12 else datetime.date(y, 12, 31)
    return d - datetime.timedelta(days=(d.weekday() - w) % 7)


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mo = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return datetime.date(y, mo, day)


HOL, HOLMON = set(), set()
for y in range(2009, 2028):
    cand = [datetime.date(y, 1, 1), nth_dow(y, 1, 0, 3), nth_dow(y, 2, 0, 3),
            easter(y) - datetime.timedelta(days=2), last_dow(y, 5, 0), datetime.date(y, 6, 19),
            datetime.date(y, 7, 4), nth_dow(y, 9, 0, 1), nth_dow(y, 10, 0, 2),
            datetime.date(y, 11, 11), nth_dow(y, 11, 3, 4), datetime.date(y, 12, 25),
            datetime.date(y, 12, 24), datetime.date(y, 12, 26), datetime.date(y, 12, 31)]
    for c0 in cand:
        HOL.add(c0.isoformat())
        # 観測日ずらし（土→金 / 日→月）
        if c0.weekday() == 5:
            HOL.add((c0 - datetime.timedelta(days=1)).isoformat())
        if c0.weekday() == 6:
            HOL.add((c0 + datetime.timedelta(days=1)).isoformat())
isHOL = A(HOL)
OUT["RF2a_holidays"] = dict(
    n_hol_in_keep=int(isHOL.sum()),
    by_weekday={["Mon", "Tue", "Wed", "Thu", "Fri"][w]: int((isHOL & (wdA == w)).sum()) for w in range(5)},
    mon_days=int((wdA == 0).sum()), mon_hol_frac=float((isHOL & (wdA == 0)).sum() / (wdA == 0).sum()),
    nonmon_hol_frac=float((isHOL & (wdA != 0)).sum() / (wdA != 0).sum()))

# ================= 3. 帰無（c143 と同一の年内置換） =================
def within_year_null(x, L, yr, Bn, rng, chunk=2000):
    uy = np.unique(yr)
    K1 = int(L.sum()); K0 = int((~L).sum()); tot = float(x.sum())
    S1 = np.zeros(Bn)
    for y in uy:
        s = np.where(yr == y)[0]
        k = int(L[s].sum())
        if k == 0 or k == len(s):
            S1 += x[s].sum() if k == len(s) else 0.0
            continue
        xs = x[s]; done = 0
        while done < Bn:
            m = min(chunk, Bn - done)
            idx = np.argpartition(rng.random((m, len(s))), k - 1, axis=1)[:, :k]
            S1[done:done + m] += xs[idx].sum(axis=1)
            done += m
    return S1 / K1 - (tot - S1) / K0


def test(x, L, yr, Bn=B, alpha=0.025, rg=None):
    rg = rg or rng
    o = meandiff(x, L)
    nul = within_year_null(x, L, yr, Bn, rg)
    sd = float(nul.std())
    return dict(n1=int(L.sum()), obs=o, null_sd=sd, obs_over_sd=o / sd, p=pval(o, nul),
                mde80=(Z025 + Z80) * sd, obs_over_mde80=abs(o) / ((Z025 + Z80) * sd),
                pct=float(10 ** o - 1.0))


# ---- G0: c143 の主族を独立実装で再現（これが合わなければ以降は無効） ----
g0 = {k: test(LRV, L, yrA) for k, L in LAB.items()}
OUT["G0_reproduce_familyM"] = g0
print("[G0] %.1fs" % (time.time() - T0), {k: round(v["obs"], 5) for k, v in g0.items()})

# ================= RF1: 巡回帰無への対立仮説の漏れ =================
uy = np.unique(yrA)
groups = [np.where(yrA == y)[0] for y in uy]


def c143_cyclic(x, L):
    maxs = min(min(len(g) for g in groups), 250)
    out = []
    for sh in range(1, maxs):
        Lp = L.copy()
        for g in groups:
            Lp[g] = np.roll(L[g], sh * (1 + (len(g) % 7)) % max(len(g), 1))
        out.append((meandiff(x, Lp), float((Lp & L).sum() / L.sum())))
    return np.array([v[0] for v in out]), np.array([v[1] for v in out])


def rot_null(x, L, Bn, rg):
    """年内・独立オフセットの円環回転帰無（系列従属を厳密保存・原子数 ~Π m_y）。
    S_y(r) と重なり overlap_y(r) を全 r について前計算 → B 本を即時合成。"""
    K1 = int(L.sum()); K0 = int((~L).sum()); tot = float(x.sum())
    Sy, Oy, ms = [], [], []
    for g in groups:
        xg, Lg = x[g], L[g]
        m = len(g); ag = np.where(Lg)[0]
        rr = np.arange(m)
        idx = (ag[None, :] - rr[:, None]) % m           # (m, k)
        Sy.append(xg[idx].sum(axis=1))
        Oy.append(Lg[idx].sum(axis=1).astype(float))
        ms.append(m)
    S1 = np.zeros(Bn); OV = np.zeros(Bn)
    for sv, ov, m in zip(Sy, Oy, ms):
        r = rg.integers(1, m, size=Bn)                  # r=0（恒等）は除く
        S1 += sv[r]; OV += ov[r]
    return S1 / K1 - (tot - S1) / K0, OV / K1


rf1 = {}
for k, L in LAB.items():
    cyc, cov = c143_cyclic(LRV, L)
    r_all, r_ov = rot_null(LRV, L, B, rng)
    exp_ov = float(L.sum() / nA)
    clean = r_ov <= max(0.25, exp_ov + 0.05)
    o = g0[k]["obs"]
    sd_clean = float(r_all[clean].std())
    rf1[k] = dict(
        c143_cyc_sd=float(cyc.std()), c143_cyc_obs_over_sd=o / float(cyc.std()),
        c143_cyc_p=pval(o, cyc), c143_n_atoms=len(cyc),
        c143_overlap_mean=float(cov.mean()), c143_overlap_max=float(cov.max()),
        c143_n_atoms_contaminated=int((cov > exp_ov + 0.05).sum()),
        c143_cyc_sd_excl_contam=float(cyc[cov <= exp_ov + 0.05].std()),
        exp_overlap=exp_ov,
        rot_sd_all=float(r_all.std()), rot_frac_clean=float(clean.mean()),
        rot_sd_clean=sd_clean, rot_obs_over_sd=o / sd_clean, rot_p=pval(o, r_all[clean]),
        rot_n_clean=int(clean.sum()),
        perm_sd=g0[k]["null_sd"], sd_ratio_rot_over_perm=sd_clean / g0[k]["null_sd"],
        c143_sd_ratio=float(cyc.std()) / g0[k]["null_sd"],
        passes_crit=bool(abs(o) / sd_clean >= Z025))
OUT["RF1_cyclic_leak"] = rf1
print("[RF1] %.1fs" % (time.time() - T0))

# ================= RF2: 休場日汚染 =================
rf2 = {}
nh = ~isHOL
for k, L in LAB.items():
    base = g0[k]["obs"]
    t_nh = test(LRV[nh], L[nh], yrA[nh])
    thin = NACT >= 250
    t_thin = test(LRV[thin], L[thin], yrA[thin])
    nh2 = nh & (NACT >= 250)
    t_both = test(LRV[nh2], L[nh2], yrA[nh2])
    rf2[k] = dict(base_obs=base,
                  nohol_obs=t_nh["obs"], nohol_sd_ratio=t_nh["obs"] / base, nohol_over_sd=t_nh["obs_over_sd"],
                  nohol_p=t_nh["p"], nohol_n=int(nh.sum()), nohol_pct=t_nh["pct"],
                  thin_obs=t_thin["obs"], thin_ratio=t_thin["obs"] / base, thin_over_sd=t_thin["obs_over_sd"],
                  thin_n=int(thin.sum()),
                  both_obs=t_both["obs"], both_ratio=t_both["obs"] / base, both_over_sd=t_both["obs_over_sd"],
                  both_p=t_both["p"], both_n=int(nh2.sum()),
                  shrink_pct_nohol=float(100 * (1 - abs(t_nh["obs"]) / abs(base))))
# 祝日そのものの効果（参考）
rf2["_HOLIDAY_ITSELF"] = test(LRV, isHOL, yrA)
rf2["_verdict_rule"] = "nohol で |obs| が 50% 以上縮めば BROKEN / 20% 以下なら SURVIVED"
OUT["RF2_holiday"] = rf2
print("[RF2] %.1fs" % (time.time() - T0))

# ================= RF3: 裾支配（頑健応答） =================
rf3 = {}
for k, L in LAB.items():
    d = {}
    for rn, rvv in (("LRV", LRV), ("LRV_MED", LRV_MED), ("LRV_TRIM", LRV_TRIM)):
        t = test(rvv, L, yrA, Bn=6000)
        d[rn] = dict(obs=t["obs"], over_sd=t["obs_over_sd"], p=t["p"], pct=t["pct"])
    d["med_ratio"] = d["LRV_MED"]["obs"] / d["LRV"]["obs"]
    d["trim_ratio"] = d["LRV_TRIM"]["obs"] / d["LRV"]["obs"]
    rf3[k] = d
OUT["RF3_robust_response"] = rf3
print("[RF3] %.1fs" % (time.time() - T0))

# ================= RF4: FOMC 予定 vs 臨時（前方被覆・逆因果） =================
Lsch, Luns = A(FOMC_SCHED), A(FOMC_UNSCH)
t_all, t_sch = g0["FOMC"], test(LRV, Lsch, yrA)
t_uns = test(LRV, Luns, yrA) if Luns.sum() >= 2 else None
OUT["RF4_fomc_scheduled"] = dict(
    n_all=int(LAB["FOMC"].sum()), n_sched=int(Lsch.sum()), n_unsched=int(Luns.sum()),
    unsched_dates_in_keep=sorted([d for d in dl if d in FOMC_UNSCH]),
    all_obs=t_all["obs"], all_pct=t_all["pct"],
    sched_obs=t_sch["obs"], sched_pct=t_sch["pct"], sched_over_sd=t_sch["obs_over_sd"], sched_p=t_sch["p"],
    unsched_obs=(t_uns["obs"] if t_uns else None), unsched_pct=(t_uns["pct"] if t_uns else None),
    unsched_over_sd=(t_uns["obs_over_sd"] if t_uns else None),
    retained_frac=t_sch["obs"] / t_all["obs"],
    verdict_rule="sched/all < 0.50 なら BROKEN / >= 0.80 なら SURVIVED")
print("[RF4] %.1fs" % (time.time() - T0))

# ================= RF5: プラセボ・ずらし＋日内局在 =================
pos = {d: i for i, d in enumerate(dl)}
fo_idx = np.array(sorted(pos[d] for d in dl if d in FOMC_ALL))
plac = {}
for sh in (-2, -1, 1, 2):
    ii = fo_idx + sh
    ii = ii[(ii >= 0) & (ii < nA)]
    Lp = np.zeros(nA, bool); Lp[ii] = True
    Lp &= ~LAB["FOMC"]                                  # 本体日と重なる分は落とす
    t = test(LRV, Lp, yrA, Bn=6000)
    plac[f"FOMC{sh:+d}"] = dict(n=int(Lp.sum()), obs=t["obs"], pct=t["pct"],
                                over_sd=t["obs_over_sd"], p=t["p"], ratio_to_base=t["obs"] / t_all["obs"])
mon_plac = {}
for w, nm in ((1, "TUE"), (2, "WED"), (3, "THU"), (4, "FRI")):
    t = test(LRV, wdA == w, yrA, Bn=6000)
    mon_plac[nm] = dict(obs=t["obs"], pct=t["pct"], over_sd=t["obs_over_sd"])
loc = {}
for k in ("FOMC", "MON"):
    L = LAB[k]
    tw = test(LRV_WIN, L, yrA, Bn=6000)
    to = test(LRV_OUT, L, yrA, Bn=6000)
    loc[k] = dict(full=g0[k]["obs"], win_obs=tw["obs"], win_pct=tw["pct"], win_over_sd=tw["obs_over_sd"],
                  out_obs=to["obs"], out_pct=to["pct"], out_over_sd=to["obs_over_sd"], out_p=to["p"],
                  out_ratio=to["obs"] / g0[k]["obs"])
OUT["RF5_placebo_and_locality"] = dict(fomc_shift=plac, weekday_placebo=mon_plac, intraday=loc,
                                       window="17:00-22:00 UTC")
print("[RF5] %.1fs" % (time.time() - T0))

# ================= RF6: 定義の自由度＝隠れた多重性 =================
rf6 = {}
variants = {}
for nl in (1, 2, 3):
    for nf in (0, 1, 2):
        variants[f"MEND_last{nl}_first{nf}"] = A(mend_set(nl, nf))
for w in (1, 2, 3, 4):
    variants[f"OPEX_fri{w}"] = A(opex_set(w))
for nm, L in variants.items():
    t = test(LRV, L, yrA, Bn=6000)
    rf6[nm] = dict(n=int(L.sum()), obs=t["obs"], over_sd=t["obs_over_sd"], p=t["p"], pct=t["pct"])
mend_ps = [v["p"] for k, v in rf6.items() if k.startswith("MEND")]
opex_ps = [v["p"] for k, v in rf6.items() if k.startswith("OPEX")]
rf6["_summary"] = dict(mend_min_p=min(mend_ps), mend_n_variants=len(mend_ps),
                       mend_min_p_bonf=min(1.0, min(mend_ps) * len(mend_ps)),
                       opex_min_p=min(opex_ps), opex_n_variants=len(opex_ps),
                       opex_min_p_bonf=min(1.0, min(opex_ps) * len(opex_ps)),
                       c143_used="MEND=last2_first0+first1(594d), OPEX=fri3")
OUT["RF6_definition_multiplicity"] = rf6
print("[RF6] %.1fs" % (time.time() - T0))

# ================= RF7: maxT FWER（4 ラベル × 4 応答 = 16 セル・結合ランダム化） =================
RESP = {"LRV": LRV, "LRNG": LRNG, "ABSRET": ABSRET, "RET": RET}
BM = 10000
obs_t, sd_cell = {}, {}
null_t = {}
cells = [(ln, rn) for ln in LAB for rn in RESP]
acc = {c: np.zeros(BM) for c in cells}
for g in groups:
    m = len(g)
    done = 0
    P = np.empty((BM, m), dtype=np.int32)
    while done < BM:
        mm = min(2500, BM - done)
        P[done:done + mm] = np.argsort(rng.random((mm, m)), axis=1).astype(np.int32)
        done += mm
    for ln, L in LAB.items():
        ag = np.where(L[g])[0]
        if len(ag) == 0:
            continue
        sub = P[:, ag]
        for rn, X in RESP.items():
            acc[(ln, rn)] += X[g][sub].sum(axis=1)
for (ln, rn) in cells:
    L, X = LAB[ln], RESP[rn]
    K1, K0, tot = int(L.sum()), int((~L).sum()), float(X.sum())
    nul = acc[(ln, rn)] / K1 - (tot - acc[(ln, rn)]) / K0
    sd = float(nul.std())
    o = meandiff(X, L)
    obs_t[(ln, rn)] = abs(o) / sd; sd_cell[(ln, rn)] = sd; null_t[(ln, rn)] = np.abs(nul) / sd
maxT = np.max(np.stack([null_t[c] for c in cells]), axis=0)
rf7 = {}
for c in cells:
    rf7[f"{c[0]}:{c[1]}"] = dict(t=obs_t[c],
                                 p_raw=float((null_t[c] >= obs_t[c]).sum() + 1) / (BM + 1),
                                 p_maxT_fwer=float((maxT >= obs_t[c]).sum() + 1) / (BM + 1))
rf7["_meta"] = dict(B=BM, n_cells=len(cells), maxT_q95=float(np.quantile(maxT, 0.95)),
                    maxT_q90=float(np.quantile(maxT, 0.90)),
                    bonf_crit_t=float(Z025), note="p の床 = 1/(BM+1) = %.1e" % (1.0 / (BM + 1)))
OUT["RF7_maxT_fwer"] = rf7
print("[RF7] %.1fs" % (time.time() - T0))

OUT["runtime_sec"] = round(time.time() - T0, 1)
with open(os.path.join(ROOT, "data", "rf143a_calendar_break.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("RUNTIME %.1fs" % OUT["runtime_sec"])
