# -*- coding: utf-8 -*-
"""[c143] カレンダー軸 — 事前固定 data/c143_prereg.md のとおり。読取のみ・新規 scan ゼロ。
Universe A: 16年 M5 キャッシュ（市場水準・構造の帰無検定のみ／D2 により R の判定には流用しない）
Universe B: ライブ台帳（戦略水準）
"""
import os, sys, json, time, datetime
import numpy as np

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rf137_common as C

ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro")
FREEZE = "2026-12-24 12:30:00"
SEED = 20261226
B = 20000
rng = np.random.default_rng(SEED)

Z = {0.025: 2.2414027276049473, 0.0125: 2.4977011073270963}   # z_{1-alpha/2}
Z80 = 0.8416212335729143
OUT = dict(prereg="data/c143_prereg.md", seed=SEED, B=B, freeze=FREEZE)


# ---------------- カレンダー・ラベル（日付だけから計算・前方被覆 100%） ----------------
def readdates(fn):
    ds = []
    with open(os.path.join(MAC, fn), encoding="utf-8") as f:
        next(f)
        for line in f:
            line = line.strip()
            if line:
                ds.append(line.split(",")[0])
    return set(ds)


FOMC = readdates("FOMC_dates.csv")
CPI = readdates("CPI_dates.csv")


def dow(d):
    return datetime.datetime.strptime(d, "%Y-%m-%d").weekday()


def make_labels(daylist):
    """daylist = 取引日（昇順・Mon-Fri・活動>0 前提）に対する 4 つの 2 値ラベル"""
    dl = sorted(daylist)
    bym = {}
    for d in dl:
        bym.setdefault(d[:7], []).append(d)
    mend = set()
    for m, v in bym.items():
        for d in v[-2:]:
            mend.add(d)
        mend.add(v[0])                      # 翌月最初の取引日 = その月リストの先頭
    opex = set()
    for m, v in bym.items():
        fr = [d for d in v if dow(d) == 4]
        if len(fr) >= 3:
            opex.add(fr[2])
    return {
        "MON":  np.array([dow(d) == 0 for d in dl]),
        "MEND": np.array([d in mend for d in dl]),
        "OPEX": np.array([d in opex for d in dl]),
        "FOMC": np.array([d in FOMC for d in dl]),
    }, dl


def meandiff(x, L):
    a, b = x[L], x[~L]
    if len(a) == 0 or len(b) == 0:
        return np.nan
    return float(a.mean() - b.mean())


# ---------------- 帰無1: 暦年内でラベルを置換（年数が多いので chunk 化） ----------------
def within_year_null(x, L, yr, Bn, rng, chunk=2000):
    uy = np.unique(yr)
    K1 = int(L.sum()); K0 = int((~L).sum())
    tot = float(x.sum())
    S1 = np.zeros(Bn)
    for y in uy:
        s = np.where(yr == y)[0]
        k = int(L[s].sum())
        if k == 0 or k == len(s):
            S1 += x[s].sum() if k == len(s) else 0.0
            continue
        xs = x[s]
        done = 0
        while done < Bn:
            m = min(chunk, Bn - done)
            idx = np.argpartition(rng.random((m, len(s))), k - 1, axis=1)[:, :k]
            S1[done:done + m] += xs[idx].sum(axis=1)
            done += m
    return S1 / K1 - (tot - S1) / K0


# ---------------- 帰無2 (A2): 暦年内で巡回シフト（ラベルの暦クラスタ構造を保存） ----------------
def cyclic_null(x, L, yr, rng, nshift=None):
    uy = np.unique(yr)
    groups = [np.where(yr == y)[0] for y in uy]
    out = []
    maxs = min(min(len(g) for g in groups), 250)
    shifts = range(1, maxs)
    for sh in shifts:
        Lp = L.copy()
        for g in groups:
            Lp[g] = np.roll(L[g], sh * (1 + (len(g) % 7)) % max(len(g), 1))
        out.append(meandiff(x, Lp))
    return np.array([v for v in out if np.isfinite(v)])


def pval(obs, null):
    null = np.asarray(null, float)
    return float((np.abs(null) >= abs(obs) - 1e-15).sum() + 1) / (len(null) + 1)


# ================= Universe A: 16 年 M5 キャッシュ =================
z = np.load(os.path.join(MAC, "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64)
op, hi, lo, cl = z["open"], z["high"], z["low"], z["close"]
dayi = ts // 86400
uq, inv = np.unique(dayi, return_inverse=True)
nd = len(uq)
lr = np.zeros(len(ts)); lr[1:] = np.diff(np.log(cl))
# 日境界をまたぐリターンを除外（日内のみ）
newday = np.empty(len(ts), bool); newday[0] = True; newday[1:] = inv[1:] != inv[:-1]
lr[newday] = 0.0
cnt_in = np.bincount(inv, weights=(~newday).astype(float), minlength=nd)
sq = np.bincount(inv, weights=lr * lr, minlength=nd)
absr = np.bincount(inv, weights=np.abs(lr), minlength=nd)
dhi = np.full(nd, -np.inf); np.maximum.at(dhi, inv, hi)
dlo = np.full(nd, np.inf); np.minimum.at(dlo, inv, lo)
first_idx = np.zeros(nd, int); first_idx[inv[::-1]] = np.arange(len(ts))[::-1]
last_idx = np.zeros(nd, int); last_idx[inv] = np.arange(len(ts))
d_open = op[first_idx]; d_close = cl[last_idx]

dstr = np.array([datetime.datetime.fromtimestamp(int(x) * 86400, datetime.timezone.utc).strftime("%Y-%m-%d")
                 for x in uq])
wd = np.array([dow(d) for d in dstr])
keep = (wd <= 4) & (absr > 0) & (cnt_in >= 200)
dstrA = dstr[keep]
LRV = np.log10(sq[keep] / cnt_in[keep])
LRNG = np.log10((dhi[keep] - dlo[keep]) / d_close[keep] + 1e-12)
RET = np.log(d_close[keep] / d_open[keep])
yrA = np.array([int(d[:4]) for d in dstrA])
labsA, dlA = make_labels(list(dstrA))
assert list(dlA) == list(dstrA)

OUT["universeA_params"] = dict(days=int(keep.sum()), first=str(dstrA[0]), last=str(dstrA[-1]),
                               LRV_mean=float(LRV.mean()), LRV_sd=float(LRV.std()),
                               label_days={k: int(v.sum()) for k, v in labsA.items()})

famM = {}
nulls_cache = {}
for name, L in labsA.items():
    obs = meandiff(LRV, L)
    nul = within_year_null(LRV, L, yrA, B, rng)
    nulls_cache[name] = nul
    sd = float(nul.std())
    p = pval(obs, nul)
    famM[name] = dict(n1=int(L.sum()), n0=int((~L).sum()), obs=obs, null_sd=sd,
                      obs_over_sd=obs / sd, p=p, bonf_hit=bool(p < 0.025),
                      crit=Z[0.025] * sd, mde80=(Z[0.025] + Z80) * sd,
                      obs_over_mde80=abs(obs) / ((Z[0.025] + Z80) * sd),
                      pct_change_in_vol=float(10 ** obs - 1.0))
OUT["A_familyM_LRV"] = famM
print("[A] familyM done %.1fs" % (time.time() - T0))

# --- P2 時代 OOS（主統計量 LRV に束縛） ---
half = dstrA < "2018-07-01"
p2 = {}
for name, L in labsA.items():
    a = meandiff(LRV[half], L[half]); b = meandiff(LRV[~half], L[~half])
    p2[name] = dict(era1=a, era2=b, n1_era1=int(L[half].sum()), n1_era2=int(L[~half].sum()),
                    same_sign=bool(np.isfinite(a) and np.isfinite(b) and a * b > 0))
OUT["A_P2_era"] = p2

# --- P3 識別（曜日統制） ---
LRVc = LRV.copy()
for w in range(5):
    s = wd[keep] == w
    LRVc[s] -= LRV[s].mean()
p3 = {}
for name, L in labsA.items():
    if name == "MON":
        s = (wd[keep] == 0) | (wd[keep] == 1)
        o = meandiff(LRV[s], L[s])
        nul = within_year_null(LRV[s], L[s], yrA[s], 4000, rng)
        p3[name] = dict(control="Mon vs Tue only", obs=o, p=pval(o, nul),
                        same_sign=bool(o * famM[name]["obs"] > 0), n=int(s.sum()))
    else:
        o = meandiff(LRVc, L)
        nul = within_year_null(LRVc, L, yrA, 4000, rng)
        p3[name] = dict(control="weekday-centered", obs=o, p=pval(o, nul),
                        same_sign=bool(o * famM[name]["obs"] > 0))
OUT["A_P3_identification"] = p3
print("[A] P2/P3 done %.1fs" % (time.time() - T0))

# --- P4 較正カナリア（周辺度数一致の偽ラベル 2000 本 = 年内置換の実現値） ---
p4 = {}
for name, L in labsA.items():
    fake = within_year_null(LRV, L, yrA, 2000, rng)
    nul = nulls_cache[name]
    crit = np.quantile(np.abs(nul), 1 - 0.025)
    p4[name] = dict(nominal=0.025, realized=float((np.abs(fake) >= crit).mean()),
                    ok=bool(0.005 <= float((np.abs(fake) >= crit).mean()) <= 0.045))
OUT["A_P4_canary"] = p4
print("[A] P4 done %.1fs" % (time.time() - T0))

# --- A2 巡回シフト帰無（クラスタ保存）／A3 応答差し替え ---
a2 = {}
for name, L in labsA.items():
    nul = cyclic_null(LRV, L, yrA, rng)
    a2[name] = dict(n_shift=len(nul), obs=famM[name]["obs"], p_cyclic=pval(famM[name]["obs"], nul),
                    cyc_sd=float(nul.std()), perm_sd=famM[name]["null_sd"],
                    sd_ratio=float(nul.std() / famM[name]["null_sd"]))
OUT["A2_cyclic_null"] = a2

a3 = {}
for name, L in labsA.items():
    d = {}
    for rn, rv in (("LRNG", LRNG), ("RET", RET), ("ABSRET", np.abs(RET))):
        o = meandiff(rv, L)
        nul = within_year_null(rv, L, yrA, 4000, rng)
        d[rn] = dict(obs=o, p=pval(o, nul), sd=float(nul.std()))
    a3[name] = d
OUT["A3_alt_response"] = a3
print("[A] A2/A3 done %.1fs" % (time.time() - T0))

# --- A1 年次符号 ---
a1 = {}
for name, L in labsA.items():
    sg = []
    for y in np.unique(yrA):
        s = yrA == y
        v = meandiff(LRV[s], L[s])
        if np.isfinite(v):
            sg.append(np.sign(v))
    sg = np.array(sg)
    pos = int((sg > 0).sum()); n = len(sg)
    from math import comb
    k = max(pos, n - pos)
    pb = 2 * sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n
    a1[name] = dict(years=n, pos=pos, neg=int((sg < 0).sum()), p_binom=min(1.0, pb))
OUT["A1_year_signs"] = a1

# ================= Universe B: ライブ台帳 =================
famD = {}
Binfo = {}
for lane, fn in C.LANES:
    rows, byday = C.load_lane(fn, freeze=FREEZE)
    R = np.array([r["R"] for r in rows], float)
    DAY = np.array([r["day"] for r in rows])
    fin = np.isfinite(R)
    R, DAY = R[fin], DAY[fin]
    tdays = sorted(set(DAY.tolist()))
    sumR = np.array([R[DAY == d].sum() for d in tdays])
    nR = np.array([int((DAY == d).sum()) for d in tdays])
    labsB, _ = make_labels(tdays)
    Binfo[lane] = dict(n=int(len(R)), K=int(len(tdays)), meanR=float(R.mean()), totR=float(R.sum()),
                       label_days={k: int(v.sum()) for k, v in labsB.items()})
    tot, totn = sumR.sum(), nR.sum()
    for name, L in labsB.items():
        k = int(L.sum())
        if k == 0 or k == len(tdays):
            famD[f"{lane}:{name}"] = dict(skipped="k=0 or k=K", k=k)
            continue
        obs = float(sumR[L].sum() / nR[L].sum() - (tot - sumR[L].sum()) / (totn - nR[L].sum()))
        # 日ラベル置換
        idx = np.argpartition(rng.random((B, len(tdays))), k - 1, axis=1)[:, :k]
        s1 = sumR[idx].sum(axis=1); n1 = nR[idx].sum(axis=1)
        nul = s1 / n1 - (tot - s1) / (totn - n1)
        sd = float(nul.std()); p = pval(obs, nul)
        mde = (Z[0.0125] + Z80) * sd
        famD[f"{lane}:{name}"] = dict(k_days=k, n_trades_on=int(nR[L].sum()),
                                      meanR_on=float(sumR[L].sum() / nR[L].sum()),
                                      meanR_off=float((tot - sumR[L].sum()) / (totn - nR[L].sum())),
                                      obs=obs, null_sd=sd, p=p, bonf_hit=bool(p < 0.0125),
                                      crit=Z[0.0125] * sd, mde80=mde, obs_over_mde80=abs(obs) / mde,
                                      decidable=bool(abs(obs) >= mde))
OUT["B_params"] = Binfo
OUT["B_familyD_R"] = famD

# --- A4 自己反証: 台帳側カナリア（偽日ラベル 2000 本・公称 0.0125） ---
a4 = {}
for lane, fn in C.LANES:
    rows, byday = C.load_lane(fn, freeze=FREEZE)
    R = np.array([r["R"] for r in rows], float); DAY = np.array([r["day"] for r in rows])
    fin = np.isfinite(R); R, DAY = R[fin], DAY[fin]
    tdays = sorted(set(DAY.tolist()))
    sumR = np.array([R[DAY == d].sum() for d in tdays]); nR = np.array([int((DAY == d).sum()) for d in tdays])
    tot, totn = sumR.sum(), nR.sum()
    for name in ("MON", "MEND"):
        labsB, _ = make_labels(tdays)
        k = int(labsB[name].sum())
        idx = np.argpartition(rng.random((B, len(tdays))), k - 1, axis=1)[:, :k]
        s1 = sumR[idx].sum(axis=1); n1 = nR[idx].sum(axis=1)
        nul = s1 / n1 - (tot - s1) / (totn - n1)
        crit = np.quantile(np.abs(nul), 1 - 0.0125)
        idx2 = np.argpartition(rng.random((2000, len(tdays))), k - 1, axis=1)[:, :k]
        s2 = sumR[idx2].sum(axis=1); n2 = nR[idx2].sum(axis=1)
        fake = s2 / n2 - (tot - s2) / (totn - n2)
        a4[f"{lane}:{name}"] = dict(nominal=0.0125, realized=float((np.abs(fake) >= crit).mean()))
OUT["A4_ledger_canary"] = a4

OUT["runtime_sec"] = round(time.time() - T0, 1)
with open(os.path.join(ROOT, "data", "c143_calendar_axis.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(json.dumps({k: OUT[k] for k in ("universeA_params", "A_familyM_LRV", "A_P2_era", "A_P3_identification",
                                      "A_P4_canary", "A1_year_signs", "A2_cyclic_null")},
                 ensure_ascii=False, indent=1, default=float))
print("RUNTIME %.1fs" % OUT["runtime_sec"])
