# -*- coding: utf-8 -*-
"""[rf143d] 自分が出した数字を、自分が c143 に課した基準で測り直す。
対象: (a) 祝日除去後の MON (b) FOMC の窓外 (c) RF6 が開けた第1金曜（NFP）
道具: 年内円環回転帰無（非エイリアス条件つき・rf143a RF1c と同一）／時代 OOS／頑健応答／
      較正カナリア／定義スイープに対する選択補正。
読取のみ・新規 scan ゼロ・発注ゼロ。
"""
import os, sys, json, time, datetime
import numpy as np

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro")
rng = np.random.default_rng(20261228 + 3)
B = 20000
Z025 = 2.2414027276049473
OUT = {}


def dow(d):
    return datetime.datetime.strptime(d, "%Y-%m-%d").weekday()


def meandiff(x, L):
    return float(x[L].mean() - x[~L].mean())


def pval(o, n):
    n = np.asarray(n, float)
    return float((np.abs(n) >= abs(o) - 1e-15).sum() + 1) / (len(n) + 1)


def wyn(x, L, yr, Bn, rg, chunk=2000):
    K1 = int(L.sum()); K0 = int((~L).sum()); tot = float(x.sum()); S1 = np.zeros(Bn)
    for y in np.unique(yr):
        s = np.where(yr == y)[0]; k = int(L[s].sum())
        if k == 0 or k == len(s):
            S1 += x[s].sum() if k == len(s) else 0.0
            continue
        xs = x[s]; done = 0
        while done < Bn:
            m = min(chunk, Bn - done)
            idx = np.argpartition(rg.random((m, len(s))), k - 1, axis=1)[:, :k]
            S1[done:done + m] += xs[idx].sum(axis=1); done += m
    return S1 / K1 - (tot - S1) / K0


def rot_null(x, L, yr, Bn, rg):
    """年内・独立オフセットの円環回転。重なり（エイリアス度）も返す。"""
    K1 = int(L.sum()); K0 = int((~L).sum()); tot = float(x.sum())
    Sy, Oy, ms = [], [], []
    for y in np.unique(yr):
        g = np.where(yr == y)[0]
        xg, Lg = x[g], L[g]; m = len(g); ag = np.where(Lg)[0]
        if len(ag) == 0 or m < 3:
            Sy.append(np.zeros(max(m, 1))); Oy.append(np.zeros(max(m, 1))); ms.append(max(m, 1)); continue
        idx = (ag[None, :] - np.arange(m)[:, None]) % m
        Sy.append(xg[idx].sum(axis=1)); Oy.append(Lg[idx].sum(axis=1).astype(float)); ms.append(m)
    S1 = np.zeros(Bn); OV = np.zeros(Bn)
    for sv, ov, m in zip(Sy, Oy, ms):
        r = rg.integers(1, max(m, 2), size=Bn)
        S1 += sv[min(r.max(), m - 1) * 0 + r] if False else sv[np.minimum(r, m - 1)]
        OV += ov[np.minimum(r, m - 1)]
    return S1 / K1 - (tot - S1) / K0, OV / K1


def full(x, L, yr, name):
    o = meandiff(x, L)
    pn = wyn(x, L, yr, B, rng); psd = float(pn.std())
    rn, ov = rot_null(x, L, yr, B, rng)
    exp_ov = float(L.sum() / len(L))
    clean = ov <= max(0.25, exp_ov + 0.05)
    rsd = float(rn[clean].std())
    return dict(name=name, n1=int(L.sum()), n=int(len(x)), obs=o, pct=float(10 ** o - 1),
                perm_sd=psd, perm_over_sd=o / psd, perm_p=pval(o, pn),
                rot_sd_clean=rsd, rot_over_sd=o / rsd, rot_p=pval(o, rn[clean]),
                rot_frac_clean=float(clean.mean()), sd_ratio=rsd / psd,
                passes_crit_rot=bool(abs(o) / rsd >= Z025))


# ---------------- データ ----------------
z = np.load(os.path.join(MAC, "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); cl = z["close"]
uq, inv = np.unique(ts // 86400, return_inverse=True); nd = len(uq)
lr = np.zeros(len(ts)); lr[1:] = np.diff(np.log(cl))
newday = np.empty(len(ts), bool); newday[0] = True; newday[1:] = inv[1:] != inv[:-1]
lr[newday] = 0.0
v = ~newday
cnt_in = np.bincount(inv, weights=v.astype(float), minlength=nd)
absr = np.bincount(inv, weights=np.abs(lr), minlength=nd)
dstr = np.array([datetime.datetime.fromtimestamp(int(x) * 86400, datetime.timezone.utc).strftime("%Y-%m-%d")
                 for x in uq])
wdall = np.array([dow(d) for d in dstr])
keep = (wdall <= 4) & (absr > 0) & (cnt_in >= 200)
dstrA = dstr[keep]; wdA = wdall[keep]; yrA = np.array([int(d[:4]) for d in dstrA]); nA = len(dstrA)
dl = list(dstrA)
iv = inv[v]; rv = lr[v]; hr = ((ts % 86400) // 3600)[v]
sq = np.bincount(iv, weights=rv * rv, minlength=nd); cn = np.bincount(iv, minlength=nd)
LRV = np.log10(sq[keep] / np.maximum(cn[keep], 1))

# 頑健応答
cnts = np.bincount(iv, minlength=nd)
ordv = np.lexsort((np.abs(rv), iv))
offs = np.concatenate([[0], np.cumsum(cnts)[:-1]])
rk = np.arange(len(rv)) - offs[iv[ordv]]
sel = rk == (cnts // 2)[iv[ordv]]
med = np.zeros(nd); med[iv[ordv][sel]] = rv[ordv][sel] ** 2
kt = rk < np.floor(0.90 * cnts[iv[ordv]])
tsq = np.bincount(iv[ordv][kt], weights=rv[ordv][kt] ** 2, minlength=nd)
tn = np.bincount(iv[ordv][kt], minlength=nd)
LRV_MED = np.log10(med[keep] + 1e-24); LRV_TRIM = np.log10(tsq[keep] / np.maximum(tn[keep], 1) + 1e-24)

FOMC = set(l.split(",")[0] for l in open(os.path.join(MAC, "FOMC_dates.csv"), encoding="utf-8").readlines()[1:]
           if l.strip())
Af = lambda st: np.array([d in st for d in dl])
bym = {}
for d in dl:
    bym.setdefault(d[:7], []).append(d)
FRI = {}
for w in (1, 2, 3, 4, 5):
    s = set()
    for m, vv in bym.items():
        fr = [d for d in vv if dow(d) == 4]
        if len(fr) >= w:
            s.add(fr[w - 1])
    FRI[w] = Af(s)
L_FOMC, L_MON, L_F1 = Af(FOMC), (wdA == 0), FRI[1]


def nth_dow(y, mo, w, n):
    d = datetime.date(y, mo, 1); d += datetime.timedelta(days=(w - d.weekday()) % 7)
    return d + datetime.timedelta(days=7 * (n - 1))


def last_dow(y, mo, w):
    d = datetime.date(y, mo + 1, 1) - datetime.timedelta(days=1)
    return d - datetime.timedelta(days=(d.weekday() - w) % 7)


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4; f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30; i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7; m = (a + 11 * h + 22 * l) // 451
    mo = (h + l - 7 * m + 114) // 31; day = ((h + l - 7 * m + 114) % 31) + 1
    return datetime.date(y, mo, day)


HOL = set()
for y in range(2009, 2028):
    for c0 in [datetime.date(y, 1, 1), nth_dow(y, 1, 0, 3), nth_dow(y, 2, 0, 3),
               easter(y) - datetime.timedelta(days=2), last_dow(y, 5, 0), datetime.date(y, 6, 19),
               datetime.date(y, 7, 4), nth_dow(y, 9, 0, 1), nth_dow(y, 10, 0, 2),
               datetime.date(y, 11, 11), nth_dow(y, 11, 3, 4), datetime.date(y, 12, 25),
               datetime.date(y, 12, 24), datetime.date(y, 12, 26), datetime.date(y, 12, 31)]:
        HOL.add(c0.isoformat())
        if c0.weekday() == 5:
            HOL.add((c0 - datetime.timedelta(days=1)).isoformat())
        if c0.weekday() == 6:
            HOL.add((c0 + datetime.timedelta(days=1)).isoformat())
isHOL = Af(HOL)

# 窓外応答（18-20 UTC 以外）— rf143c と同一構成
selw = (hr >= 18) & (hr < 20)
so = np.bincount(iv[~selw], weights=rv[~selw] ** 2, minlength=nd)[keep]
no = np.bincount(iv[~selw], minlength=nd)[keep]
okw = (so > 0) & (no > 0)
LRV_OUT = np.log10(np.where(okw, so / np.maximum(no, 1), 1.0))

# ================= (A) 回転帰無で測り直す =================
nh = ~isHOL
res = {}
res["MON_full"] = full(LRV, L_MON, yrA, "MON 全日（c143 の数字）")
res["MON_nohol"] = full(LRV[nh], L_MON[nh], yrA[nh], "MON 祝日除去")
res["FOMC_full"] = full(LRV, L_FOMC, yrA, "FOMC 全日（c143 の数字）")
res["FOMC_out1820"] = full(LRV_OUT[okw], L_FOMC[okw], yrA[okw], "FOMC 18-20UTC 窓外")
res["FRI1_all"] = full(LRV, L_F1, yrA, "第1金曜 vs 全日")
isF = wdA == 4
res["FRI1_vs_fri"] = full(LRV[isF], L_F1[isF], yrA[isF], "第1金曜 vs 他の金曜")
res["FRI1_nohol"] = full(LRV[nh], L_F1[nh], yrA[nh], "第1金曜 祝日除去")
OUT["A_rotation_null"] = res
print("[A] %.1fs" % (time.time() - T0))

# ================= (B) 時代 OOS（c143 の P2 と同じ規約） =================
half = np.array(dl) < "2018-07-01"
era = {}
for nm, L, m in (("MON_nohol", L_MON, nh), ("FOMC", L_FOMC, np.ones(nA, bool)),
                 ("FRI1", L_F1, np.ones(nA, bool)), ("FRI1_vs_fri", L_F1, isF)):
    a = meandiff(LRV[m & half], L[m & half]); b = meandiff(LRV[m & ~half], L[m & ~half])
    era[nm] = dict(era1=a, era1_pct=float(10 ** a - 1), era2=b, era2_pct=float(10 ** b - 1),
                   same_sign=bool(a * b > 0))
OUT["B_era_oos"] = era

# ================= (C) 年次符号 =================
ysign = {}
for nm, L, m in (("MON_nohol", L_MON, nh), ("FOMC", L_FOMC, np.ones(nA, bool)),
                 ("FRI1", L_F1, np.ones(nA, bool)), ("FRI1_vs_fri", L_F1, isF)):
    sg = []
    for y in np.unique(yrA):
        s = m & (yrA == y)
        if (s & L).sum() >= 1 and (s & ~L).sum() >= 1:
            sg.append(np.sign(meandiff(LRV[s], L[s])))
    from math import comb
    n = len(sg); pos = int(sum(1 for q in sg if q > 0)); k = max(pos, n - pos)
    ysign[nm] = dict(years=n, pos=pos, p_binom=min(1.0, 2 * sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n))
OUT["C_year_signs"] = ysign

# ================= (D) 頑健応答 =================
rob = {}
for nm, L, m in (("MON_nohol", L_MON, nh), ("FOMC", L_FOMC, np.ones(nA, bool)),
                 ("FRI1", L_F1, np.ones(nA, bool))):
    d = {}
    for rn, X in (("LRV", LRV), ("LRV_MED", LRV_MED), ("LRV_TRIM", LRV_TRIM)):
        o = meandiff(X[m], L[m]); nul = wyn(X[m], L[m], yrA[m], 6000, rng)
        d[rn] = dict(obs=o, pct=float(10 ** o - 1), over_sd=o / float(nul.std()), p=pval(o, nul))
    d["med_ratio"] = d["LRV_MED"]["obs"] / d["LRV"]["obs"]
    d["trim_ratio"] = d["LRV_TRIM"]["obs"] / d["LRV"]["obs"]
    rob[nm] = d
OUT["D_robust"] = rob
print("[D] %.1fs" % (time.time() - T0))

# ================= (E) 較正カナリア + 選択補正 =================
can = {}
for nm, L in (("FRI1", L_F1),):
    nul = wyn(LRV, L, yrA, B, rng)
    crit = np.quantile(np.abs(nul), 1 - 0.025)
    fake = wyn(LRV, L, yrA, 2000, rng)
    can[nm] = dict(nominal=0.025, realized=float((np.abs(fake) >= crit).mean()))
# 第1〜第5金曜の全数（＝私が実際に掃いた定義空間）
sweep = {}
for w in (1, 2, 3, 4, 5):
    L = FRI[w]
    if L.sum() < 20:
        continue
    o = meandiff(LRV, L); nul = wyn(LRV, L, yrA, 6000, rng)
    sweep[f"fri{w}"] = dict(n=int(L.sum()), obs=o, pct=float(10 ** o - 1),
                            over_sd=o / float(nul.std()), p=pval(o, nul))
ps = [x["p"] for x in sweep.values()]
OUT["E_canary_and_selection"] = dict(
    canary=can, friday_sweep=sweep,
    n_definitions_swept=len(ps), min_p=min(ps), bonf_over_sweep=min(1.0, min(ps) * len(ps)),
    bonf_over_sweep_plus_mend=min(1.0, min(ps) * (len(ps) + 9)),
    note="床 1/(6001)=1.7e-4 に貼り付いているため Bonferroni も床×本数")

OUT["runtime_sec"] = round(time.time() - T0, 1)
with open(os.path.join(ROOT, "data", "rf143d_confirm.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("RUNTIME %.1fs" % OUT["runtime_sec"])
