# -*- coding: utf-8 -*-
"""[rf143b] rf143a の続き — 日内局在の精密化と、RF6 が開けた逆向きの亀裂の検分。
(1) 時刻プロファイル（時計の実証＋FOMC/MON/第1金曜の局在）
(2) MON の窓効果から祝日を除く
(3) 第1金曜（= NFP 日）の検分: 他の金曜との対照・時刻ピーク
(4) RF8 台帳側 K 指数（c143 §3(c) の 370 日/182 日 外挿）
読取のみ・新規 scan ゼロ・発注ゼロ。
"""
import os, sys, json, time, datetime
import numpy as np

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rf137_common as C
ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro")
SEED = 20261228
rng = np.random.default_rng(SEED + 1)
B = 20000
FREEZE = "2026-12-24 12:30:00"
Z0125 = 2.4977011073270963
Z80 = 0.8416212335729143
OUT = dict(prereg="data/rf143_prereg.md", seed=SEED + 1)


def dow(d):
    return datetime.datetime.strptime(d, "%Y-%m-%d").weekday()


def meandiff(x, L):
    return float(x[L].mean() - x[~L].mean())


def pval(o, n):
    n = np.asarray(n, float)
    return float((np.abs(n) >= abs(o) - 1e-15).sum() + 1) / (len(n) + 1)


def within_year_null(x, L, yr, Bn, rg, chunk=2000):
    K1 = int(L.sum()); K0 = int((~L).sum()); tot = float(x.sum())
    S1 = np.zeros(Bn)
    for y in np.unique(yr):
        s = np.where(yr == y)[0]
        k = int(L[s].sum())
        if k == 0 or k == len(s):
            S1 += x[s].sum() if k == len(s) else 0.0
            continue
        xs = x[s]; done = 0
        while done < Bn:
            m = min(chunk, Bn - done)
            idx = np.argpartition(rg.random((m, len(s))), k - 1, axis=1)[:, :k]
            S1[done:done + m] += xs[idx].sum(axis=1); done += m
    return S1 / K1 - (tot - S1) / K0


def test(x, L, yr, Bn=6000):
    o = meandiff(x, L); nul = within_year_null(x, L, yr, Bn, rng)
    sd = float(nul.std())
    return dict(n1=int(L.sum()), obs=o, over_sd=o / sd, p=pval(o, nul), pct=float(10 ** o - 1.0))


# ---------------- データ（rf143a と同一） ----------------
z = np.load(os.path.join(MAC, "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); cl = z["close"]
uq, inv = np.unique(ts // 86400, return_inverse=True); nd = len(uq)
lr = np.zeros(len(ts)); lr[1:] = np.diff(np.log(cl))
newday = np.empty(len(ts), bool); newday[0] = True; newday[1:] = inv[1:] != inv[:-1]
lr[newday] = 0.0
v = ~newday
cnt_in = np.bincount(inv, weights=v.astype(float), minlength=nd)
absr = np.bincount(inv, weights=np.abs(lr), minlength=nd)
nact = np.bincount(inv, weights=((lr != 0) & v).astype(float), minlength=nd)
dstr = np.array([datetime.datetime.fromtimestamp(int(x) * 86400, datetime.timezone.utc).strftime("%Y-%m-%d")
                 for x in uq])
wdall = np.array([dow(d) for d in dstr])
keep = (wdall <= 4) & (absr > 0) & (cnt_in >= 200)
dstrA = dstr[keep]; wdA = wdall[keep]; yrA = np.array([int(d[:4]) for d in dstrA]); nA = len(dstrA)
dl = list(dstrA)
kidx = np.where(keep)[0]
remap = -np.ones(nd, int); remap[kidx] = np.arange(nA)

iv = inv[v]; rv = lr[v]; hr = ((ts % 86400) // 3600)[v]
FOMC = set(l.split(",")[0] for l in open(os.path.join(MAC, "FOMC_dates.csv"), encoding="utf-8").readlines()[1:]
           if l.strip())
Afn = lambda st: np.array([d in st for d in dl])

# ---- 祝日（rf143a と同一の算術） ----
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
isHOL = Afn(HOL)

# ---- 第1金曜（= NFP 日） / 第3金曜 ----
bym = {}
for d in dl:
    bym.setdefault(d[:7], []).append(d)
fri1, fri3 = set(), set()
for m, vv in bym.items():
    fr = [d for d in vv if dow(d) == 4]
    if fr:
        fri1.add(fr[0])
    if len(fr) >= 3:
        fri3.add(fr[2])
L_F1, L_F3 = Afn(fri1), Afn(fri3)
L_FOMC, L_MON = Afn(FOMC), (wdA == 0)

# ================= (1) 時刻プロファイル =================
# 各 (日, 時) の平均二乗リターン -> log10
HH = 24
sqh = np.zeros((nd, HH)); cnh = np.zeros((nd, HH))
np.add.at(sqh, (iv, hr), rv * rv)
np.add.at(cnh, (iv, hr), 1.0)
LRVh = np.log10(np.where(cnh > 0, sqh / np.maximum(cnh, 1), np.nan) + 1e-24)[keep]   # (nA, 24)

prof = {}
for nm, L in (("FOMC", L_FOMC), ("MON", L_MON), ("FRI1", L_F1), ("FRI3", L_F3)):
    e = []
    for h in range(HH):
        col = LRVh[:, h]
        ok = np.isfinite(col)
        e.append(float(col[ok & L].mean() - col[ok & ~L].mean()) if (ok & L).sum() > 5 else np.nan)
    e = np.array(e)
    pk = int(np.nanargmax(np.abs(e)))
    prof[nm] = dict(by_hour_utc=[None if not np.isfinite(x) else round(float(x), 4) for x in e],
                    by_hour_pct=[None if not np.isfinite(x) else round(float(10 ** x - 1), 3) for x in e],
                    peak_hour_utc=pk, peak_obs=float(e[pk]), peak_pct=float(10 ** e[pk] - 1),
                    n_hours_gt_half_peak=int((np.abs(e) >= 0.5 * abs(e[pk])).sum()))
OUT["P1_hour_profile"] = prof
print("[P1] %.1fs" % (time.time() - T0))

# ================= (2) FOMC: 狭窓 / 窓外（祝日統制つき）=================
def win_resp(lo_h, hi_h):
    sel = (hr >= lo_h) & (hr < hi_h)
    s_in = np.bincount(iv[sel], weights=rv[sel] ** 2, minlength=nd); n_in = np.bincount(iv[sel], minlength=nd)
    s_ou = np.bincount(iv[~sel], weights=rv[~sel] ** 2, minlength=nd); n_ou = np.bincount(iv[~sel], minlength=nd)
    return (np.log10(s_in[keep] / np.maximum(n_in[keep], 1) + 1e-24),
            np.log10(s_ou[keep] / np.maximum(n_ou[keep], 1) + 1e-24))


pk_f = prof["FOMC"]["peak_hour_utc"]
res = {}
for nm, (a, b) in (("wide_17_22", win_resp(17, 22)), ("narrow_peak", win_resp(pk_f, pk_f + 2))):
    for lab, L in (("FOMC", L_FOMC),):
        res[f"{lab}_{nm}_IN"] = test(a, L, yrA)
        res[f"{lab}_{nm}_OUT"] = test(b, L, yrA)
LRVw, LRVo = win_resp(17, 22)
nh = ~isHOL
res["MON_wide_IN"] = test(LRVw, L_MON, yrA)
res["MON_wide_OUT"] = test(LRVo, L_MON, yrA)
res["MON_wide_IN_nohol"] = test(LRVw[nh], L_MON[nh], yrA[nh])
res["MON_wide_OUT_nohol"] = test(LRVo[nh], L_MON[nh], yrA[nh])
OUT["P2_window"] = dict(peak_hour=pk_f, results=res)
print("[P2] %.1fs" % (time.time() - T0))

# ================= (3) 第1金曜（NFP）の検分 =================
sq = np.bincount(iv, weights=rv * rv, minlength=nd); cn = np.bincount(iv, minlength=nd)
LRV = np.log10(sq[keep] / np.maximum(cn[keep], 1))
isFri = wdA == 4
nfp = {}
nfp["all_days"] = test(LRV, L_F1, yrA)
nfp["within_fridays_only"] = test(LRV[isFri], L_F1[isFri], yrA[isFri])      # ★ 金曜どうしの対照
nfp["fri3_within_fridays"] = test(LRV[isFri], L_F3[isFri], yrA[isFri])
nfp["excl_fomc"] = test(LRV[~L_FOMC], L_F1[~L_FOMC], yrA[~L_FOMC])
nfp["excl_hol"] = test(LRV[nh], L_F1[nh], yrA[nh])
LRVn_in, LRVn_out = win_resp(13, 15)                                        # 13:30 UTC = 8:30 ET
nfp["win1315_IN"] = test(LRVn_in, L_F1, yrA)
nfp["win1315_OUT"] = test(LRVn_out, L_F1, yrA)
nfp["n_fri1"] = int(L_F1.sum()); nfp["n_fri"] = int(isFri.sum())
# 年次符号
sg = [np.sign(meandiff(LRV[yrA == y], L_F1[yrA == y])) for y in np.unique(yrA)]
nfp["year_signs_pos"] = int(sum(1 for s in sg if s > 0)); nfp["years"] = len(sg)
OUT["P3_first_friday_NFP"] = nfp
print("[P3] %.1fs" % (time.time() - T0))

# ================= (4) RF8 台帳側 K 指数 =================
rf8 = {}
for lane, fn in C.LANES:
    rows, _ = C.load_lane(fn, freeze=FREEZE)
    R = np.array([r["R"] for r in rows], float); DAY = np.array([r["day"] for r in rows])
    fin = np.isfinite(R); R, DAY = R[fin], DAY[fin]
    td = sorted(set(DAY.tolist()))
    sumR = np.array([R[DAY == d].sum() for d in td]); nR = np.array([int((DAY == d).sum()) for d in td])
    K = len(td)
    labsB = Afn.__call__ if False else None
    bym2 = {}
    for d in td:
        bym2.setdefault(d[:7], []).append(d)
    mend = set()
    for m, vv in bym2.items():
        for d in vv[-2:]:
            mend.add(d)
        mend.add(vv[0])
    lab = {"MON": np.array([dow(d) == 0 for d in td]), "MEND": np.array([d in mend for d in td])}
    out = {}
    for nm, L in lab.items():
        k = int(L.sum())
        if k < 2:
            continue
        frac = k / K
        sds = {}
        for Kp in (20, 35, 50, K):
            kk = max(1, int(round(frac * Kp)))
            if kk >= Kp:
                continue
            sel = rng.integers(0, K, size=(4000, Kp))      # 日のブートストラップ標本
            s_all = sumR[sel].sum(axis=1); n_all = nR[sel].sum(axis=1)
            idx = np.argpartition(rng.random((4000, Kp)), kk - 1, axis=1)[:, :kk]
            rowi = np.arange(4000)[:, None]
            s1 = sumR[sel[rowi, idx]].sum(axis=1); n1 = nR[sel[rowi, idx]].sum(axis=1)
            good = (n1 > 0) & (n_all - n1 > 0)
            st = s1[good] / n1[good] - (s_all[good] - s1[good]) / (n_all[good] - n1[good])
            sds[Kp] = float(np.std(st))
        ks = np.array(sorted(sds)); vs = np.array([sds[int(x)] for x in ks])
        expo = float(np.polyfit(np.log(ks), np.log(vs), 1)[0])
        out[nm] = dict(sd_by_K={int(a): b for a, b in sds.items()}, K_exponent=expo,
                       c143_assumed=-0.5, deviation=expo + 0.5)
    rf8[lane] = dict(K=K, n=int(len(R)), per_label=out)
OUT["P4_ledger_K_exponent"] = rf8

OUT["runtime_sec"] = round(time.time() - T0, 1)
with open(os.path.join(ROOT, "data", "rf143b_locality.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("RUNTIME %.1fs" % OUT["runtime_sec"])
