# -*- coding: utf-8 -*-
"""[c143b] ★自己反証 + 機構テスト（事前固定 §7 A2/A3 の延長・一部は事後＝探索的と明記）
 (a) 主応答 LRV は日境界リターンを 0 にしている ＝「週末の情報」を定義上落としている。
     ギャップ込みの分散で MON/FOMC を測り直す（私の見出しへの最強の攻撃）。
 (b) 曜日プロファイル全体（「月曜が特別」か「曜日パターンの端」か）。
 (c) 【事後・族外】CPI 日ラベル（機構 = 予定された情報到着 の確認）。
 (d) 【事後・族外】予定イベント日（FOMC/CPI）を除いても MON 欠損は残るか。
 (e) 台帳側の必要取引日数（sd ∝ 1/sqrt(K) の算術）。
読取のみ。
"""
import os, sys, json, time, datetime
import numpy as np

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rf137_common as C
ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro")
SEED = 20261226
rng = np.random.default_rng(SEED + 1)
B = 20000
Z = {0.025: 2.2414027276049473, 0.0125: 2.4977011073270963}
Z80 = 0.8416212335729143
OUT = {}


def readdates(fn):
    ds = []
    with open(os.path.join(MAC, fn), encoding="utf-8") as f:
        next(f)
        for line in f:
            line = line.strip()
            if line:
                ds.append(line.split(",")[0])
    return set(ds)


FOMC = readdates("FOMC_dates.csv"); CPI = readdates("CPI_dates.csv")


def dow(d):
    return datetime.datetime.strptime(d, "%Y-%m-%d").weekday()


def meandiff(x, L):
    a, b = x[L], x[~L]
    return np.nan if len(a) == 0 or len(b) == 0 else float(a.mean() - b.mean())


def within_year_null(x, L, yr, Bn, rng, chunk=2000):
    uy = np.unique(yr); K1 = int(L.sum()); K0 = int((~L).sum()); tot = float(x.sum())
    S1 = np.zeros(Bn)
    for y in uy:
        s = np.where(yr == y)[0]; k = int(L[s].sum())
        if k == 0 or k == len(s):
            S1 += x[s].sum() if k == len(s) else 0.0
            continue
        xs = x[s]; done = 0
        while done < Bn:
            m = min(chunk, Bn - done)
            idx = np.argpartition(rng.random((m, len(s))), k - 1, axis=1)[:, :k]
            S1[done:done + m] += xs[idx].sum(axis=1); done += m
    return S1 / K1 - (tot - S1) / K0


def pval(obs, null):
    null = np.asarray(null, float)
    return float((np.abs(null) >= abs(obs) - 1e-15).sum() + 1) / (len(null) + 1)


# ---------- 16年キャッシュ → 日次（c143 と同一の作り） ----------
z = np.load(os.path.join(MAC, "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); hi, lo, cl = z["high"], z["low"], z["close"]
dayi = ts // 86400
uq, inv = np.unique(dayi, return_inverse=True); nd = len(uq)
lr_all = np.zeros(len(ts)); lr_all[1:] = np.diff(np.log(cl))
newday = np.empty(len(ts), bool); newday[0] = True; newday[1:] = inv[1:] != inv[:-1]
lr_in = lr_all.copy(); lr_in[newday] = 0.0            # 日内のみ（c143 の主応答）
cnt_in = np.bincount(inv, weights=(~newday).astype(float), minlength=nd)
cnt_all = np.bincount(inv, minlength=nd).astype(float)
sq_in = np.bincount(inv, weights=lr_in * lr_in, minlength=nd)
sq_all = np.bincount(inv, weights=lr_all * lr_all, minlength=nd)   # ★ギャップ込み
absr = np.bincount(inv, weights=np.abs(lr_in), minlength=nd)
gap2 = sq_all - sq_in                                               # 日境界リターンの二乗

dstr = np.array([datetime.datetime.fromtimestamp(int(x) * 86400, datetime.timezone.utc).strftime("%Y-%m-%d")
                 for x in uq])
wd = np.array([dow(d) for d in dstr])
keep = (wd <= 4) & (absr > 0) & (cnt_in >= 200)
ds = dstr[keep]; wdk = wd[keep]; yr = np.array([int(d[:4]) for d in ds])
LRV = np.log10(sq_in[keep] / cnt_in[keep])
LRV_gap = np.log10(sq_all[keep] / cnt_all[keep])
GAPSH = gap2[keep] / sq_all[keep]                                   # 日次分散に占めるギャップの割合
MON = wdk == 0
FOMCL = np.array([d in FOMC for d in ds]); CPIL = np.array([d in CPI for d in ds])

# ---------- (a) ★自己反証: ギャップ込み応答 ----------
a = {}
for name, L in (("MON", MON), ("FOMC", FOMCL)):
    o1 = meandiff(LRV, L); o2 = meandiff(LRV_gap, L)
    n2 = within_year_null(LRV_gap, L, yr, B, rng)
    a[name] = dict(obs_intraday=o1, obs_with_gap=o2, p_with_gap=pval(o2, n2),
                   sd=float(n2.std()), obs_over_sd=o2 / float(n2.std()),
                   shrink_pct=float(100 * (1 - o2 / o1)) if o1 else None,
                   same_sign=bool(o1 * o2 > 0), pct_vol_with_gap=float(10 ** o2 - 1))
a["gap_share_of_daily_variance"] = dict(
    MON_mean=float(GAPSH[MON].mean()), other_mean=float(GAPSH[~MON].mean()),
    MON_median=float(np.median(GAPSH[MON])), other_median=float(np.median(GAPSH[~MON])))
OUT["a_gap_inclusive_selfattack"] = a
print("(a) %.1fs" % (time.time() - T0))

# ---------- (b) 曜日プロファイル ----------
prof = {}
for w in range(5):
    s = wdk == w
    prof[["Mon", "Tue", "Wed", "Thu", "Fri"][w]] = dict(
        n=int(s.sum()), LRV_mean=float(LRV[s].mean()),
        vs_all_pct=float(10 ** (LRV[s].mean() - LRV.mean()) - 1))
# 各曜日 vs 残り（族外・記述）
for w in range(5):
    L = wdk == w
    o = meandiff(LRV, L); nl = within_year_null(LRV, L, yr, 4000, rng)
    prof[["Mon", "Tue", "Wed", "Thu", "Fri"][w]]["vs_rest_obs"] = o
    prof[["Mon", "Tue", "Wed", "Thu", "Fri"][w]]["vs_rest_p"] = pval(o, nl)
    prof[["Mon", "Tue", "Wed", "Thu", "Fri"][w]]["vs_rest_obs_over_sd"] = o / float(nl.std())
OUT["b_weekday_profile"] = prof
print("(b) %.1fs" % (time.time() - T0))

# ---------- (c)(d) 機構 = 予定された情報到着（事後・族外） ----------
mech = {}
o = meandiff(LRV, CPIL); nl = within_year_null(LRV, CPIL, yr, B, rng)
mech["CPI_day"] = dict(n1=int(CPIL.sum()), obs=o, p=pval(o, nl), obs_over_sd=o / float(nl.std()),
                       pct_vol=float(10 ** o - 1))
# (d) 予定イベント日を全部落としても MON 欠損は残るか
ev = FOMCL | CPIL
s = ~ev
o2 = meandiff(LRV[s], MON[s]); nl2 = within_year_null(LRV[s], MON[s], yr[s], B, rng)
mech["MON_excl_event_days"] = dict(n_days=int(s.sum()), obs=o2, p=pval(o2, nl2),
                                   obs_over_sd=o2 / float(nl2.std()),
                                   full_obs=meandiff(LRV, MON),
                                   shrink_pct=float(100 * (1 - o2 / meandiff(LRV, MON))))
# 曜日ごとの予定イベント密度（なぜ月曜が静かかの直接確認）
dens = {}
for w in range(5):
    sw = wdk == w
    dens[["Mon", "Tue", "Wed", "Thu", "Fri"][w]] = dict(
        n=int(sw.sum()), fomc=int(FOMCL[sw].sum()), cpi=int(CPIL[sw].sum()),
        event_rate_pct=float(100 * ev[sw].mean()))
mech["scheduled_event_density_by_weekday"] = dens
OUT["cd_mechanism_scheduled_news"] = mech
print("(cd) %.1fs" % (time.time() - T0))

# ---------- (e) 台帳側: 必要取引日数の算術 ----------
need = {}
dj = json.load(open(os.path.join(ROOT, "data", "c143_calendar_axis.json"), encoding="utf-8"))
for key, v in dj["B_familyD_R"].items():
    if "obs" not in v:
        continue
    lane = key.split(":")[0]
    K = dj["B_params"][lane]["K"]
    r = abs(v["obs"]) / v["mde80"]
    need[key] = dict(obs=v["obs"], obs_over_mde80=r,
                     K_now=K,
                     K_for_crit=(None if r == 0 else int(np.ceil(K * (v["crit"] / abs(v["obs"])) ** 2))),
                     K_for_power80=(None if r == 0 else int(np.ceil(K / r ** 2))))
OUT["e_required_trading_days"] = need

OUT["runtime_sec"] = round(time.time() - T0, 1)
with open(os.path.join(ROOT, "data", "c143b_attack.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(json.dumps(OUT, ensure_ascii=False, indent=1, default=float))
