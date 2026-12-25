# -*- coding: utf-8 -*-
"""[rf143c] rf143b の時刻プロファイルの自己訂正。
rf143b の (1)(2) は log10(0+1e-24) = -24 の床に汚染されていた（市場が閉じている時間帯＝
祝日・CME ブレイク・金曜深夜）。ここでは「その時間帯に活動がある日」だけで測り直す。
※汚染は rf143b の私のコードのもの。c143 本体の日次 LRV は分母が 1 日全体なので無関係。
読取のみ・新規 scan ゼロ・発注ゼロ。
"""
import os, sys, json, time, datetime
import numpy as np

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro")
rng = np.random.default_rng(20261228 + 2)
OUT = dict(note="rf143b P1/P2 の自己訂正（log10(0) 床の除去）")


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


def test(x, L, yr, Bn=6000):
    o = meandiff(x, L); nul = wyn(x, L, yr, Bn, rng); sd = float(nul.std())
    return dict(n1=int(L.sum()), n=int(len(x)), obs=o, over_sd=o / sd, p=pval(o, nul),
                pct=float(10 ** o - 1.0))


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

FOMC = set(l.split(",")[0] for l in open(os.path.join(MAC, "FOMC_dates.csv"), encoding="utf-8").readlines()[1:]
           if l.strip())
Af = lambda st: np.array([d in st for d in dl])
bym = {}
for d in dl:
    bym.setdefault(d[:7], []).append(d)
fri1 = set(); fri3 = set()
for m, vv in bym.items():
    fr = [d for d in vv if dow(d) == 4]
    if fr:
        fri1.add(fr[0])
    if len(fr) >= 3:
        fri3.add(fr[2])
L_FOMC, L_MON, L_F1 = Af(FOMC), (wdA == 0), Af(fri1)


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

# ---- 時刻別の活動カバレッジ（床の正体） ----
sqh = np.zeros((nd, 24)); cnh = np.zeros((nd, 24))
np.add.at(sqh, (iv, hr), rv * rv)
np.add.at(cnh, (iv, hr), 1.0)
SQ = sqh[keep]; CN = cnh[keep]
alive = (SQ > 0) & (CN > 0)
OUT["hour_coverage"] = {h: dict(frac_days_alive=round(float(alive[:, h].mean()), 4),
                                frac_alive_MON=round(float(alive[L_MON, h].mean()), 4),
                                frac_alive_FRI=round(float(alive[wdA == 4, h].mean()), 4),
                                frac_alive_FOMC=round(float(alive[L_FOMC, h].mean()), 4)) for h in range(24)}

prof = {}
for nm, L in (("FOMC", L_FOMC), ("MON", L_MON), ("MON_nohol", L_MON & ~isHOL), ("FRI1", L_F1)):
    e, cov = [], []
    for h in range(24):
        a = alive[:, h]
        g1 = a & L; g0 = a & ~L & ~(L_MON if nm.startswith("MON") else np.zeros(nA, bool) if nm != "MON_nohol" else np.zeros(nA, bool))
        g0 = a & ~L
        if g1.sum() < 20 or g0.sum() < 20:
            e.append(None); cov.append(round(float(a.mean()), 3)); continue
        x = np.log10(SQ[:, h] / np.maximum(CN[:, h], 1))
        e.append(round(float(x[g1].mean() - x[g0].mean()), 4)); cov.append(round(float(a.mean()), 3))
    ev = np.array([np.nan if q is None else q for q in e], float)
    # 床汚染のない時間帯（カバレッジ >= 0.98）だけでピークを取る
    solid = np.array(cov) >= 0.98
    pk = int(np.nanargmax(np.where(solid, np.abs(ev), np.nan)))
    prof[nm] = dict(eff_by_hour=e, pct_by_hour=[None if q is None else round(10 ** q - 1, 3) for q in e],
                    coverage_by_hour=cov, solid_hours=[int(h) for h in np.where(solid)[0]],
                    peak_hour_utc_solid=pk, peak_eff=float(ev[pk]), peak_pct=float(10 ** ev[pk] - 1))
OUT["P1fix_hour_profile"] = prof
print("[P1fix] %.1fs peaks:" % (time.time() - T0),
      {k: (v["peak_hour_utc_solid"], round(v["peak_pct"], 2)) for k, v in prof.items()})

# ---- 窓分解（床を踏む日を除いて測る） ----
def split(lo, hi):
    sel = (hr >= lo) & (hr < hi)
    si = np.bincount(iv[sel], weights=rv[sel] ** 2, minlength=nd)[keep]
    ni = np.bincount(iv[sel], minlength=nd)[keep]
    so = np.bincount(iv[~sel], weights=rv[~sel] ** 2, minlength=nd)[keep]
    no = np.bincount(iv[~sel], minlength=nd)[keep]
    ok = (si > 0) & (ni > 0) & (so > 0) & (no > 0)
    return np.log10(np.where(ok, si / np.maximum(ni, 1), 1.0)), np.log10(np.where(ok, so / np.maximum(no, 1), 1.0)), ok


res = {}
pkF = prof["FOMC"]["peak_hour_utc_solid"]
for wname, (lo, hi) in (("17_22", (17, 22)), ("peak2h", (pkF, pkF + 2)), ("13_15", (13, 15))):
    xi, xo, ok = split(lo, hi)
    res[wname] = dict(window=f"{lo:02d}:00-{hi:02d}:00 UTC", n_days_ok=int(ok.sum()),
                      n_dropped=int((~ok).sum()),
                      n_dropped_MON=int((~ok & L_MON).sum()), n_dropped_FOMC=int((~ok & L_FOMC).sum()))
    for lab, L in (("FOMC", L_FOMC), ("MON", L_MON), ("MON_nohol", L_MON & ~isHOL), ("FRI1", L_F1)):
        m = ok & (~isHOL if lab == "MON_nohol" else np.ones(nA, bool))
        if (m & L).sum() < 20:
            continue
        res[wname][f"{lab}_IN"] = test(xi[m], L[m], yrA[m])
        res[wname][f"{lab}_OUT"] = test(xo[m], L[m], yrA[m])
        res[wname][f"{lab}_ratio_out_over_full"] = None
OUT["P2fix_window"] = res
print("[P2fix] %.1fs" % (time.time() - T0))

# ---- 参考: 床を踏む日の正体 ----
xi, xo, ok = split(17, 22)
OUT["floor_days_diag"] = dict(
    n_bad=int((~ok).sum()),
    bad_by_weekday={["Mon", "Tue", "Wed", "Thu", "Fri"][w]: int(((~ok) & (wdA == w)).sum()) for w in range(5)},
    bad_frac_holiday=float(isHOL[~ok].mean()) if (~ok).sum() else None,
    sample=sorted(np.array(dl)[~ok].tolist())[:12])

OUT["runtime_sec"] = round(time.time() - T0, 1)
with open(os.path.join(ROOT, "data", "rf143c_hourfix.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("RUNTIME %.1fs" % OUT["runtime_sec"])
