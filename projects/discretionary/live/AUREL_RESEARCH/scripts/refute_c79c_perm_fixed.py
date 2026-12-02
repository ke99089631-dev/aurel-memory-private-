"""
refute_c79 (第4波) — 第3波 §3 の自分のバグを直した置換帰無 ＋ CPI/NFP 分解
AURELIAN 反証レーン / 2026-12-02

★第3波で私が出したバグ（自己申告・先に書く）:
  第3波 §3 は日単位の (EV, 曜日) を `np.where(day == dd)[0][0]`（= その **UTC 日の最初の valid 足**）
  から読んだ。UTC 日の最初の足は NY 時間で**前日の 19:00/20:00** なので、
  日ラベルも曜日ラベルも 1 日ずれた。症状 = 「発表日の曜日組成 金曜 0 日・日曜 847 日」
  （§2 の bar 水準では発表窓の 51.9% が金曜 ＝ 正しい）。発表日が 158 日しか拾えていない（真は約 418）。
  → 置換帰無の sd が過大になり、私の「帰無と区別不能」は**自分のバグの産物**だった可能性がある。
  本波は日属性を**窓の足から**読み直して再検定する。第3波 §1/§2/§4 は bar 水準なので影響なし。

本波の事前固定:
  S1 主統計 = D1（単一表・腕 B）の「発表日∧窓 − 非発表日∧窓」の ΔG 差（外/近年）。
  N1 帰無 = 窓を持つ日の発表フラグを **NY 曜日の層内で**置換（500 draw）。
      層化により金曜(NFP)/火水木(CPI) の組成は保存される。
  S2 分解 = 発表日を **CPI 日 / NFP 日**に分け、それぞれの差を同じ置換帰無に当てる。
      機構があるなら金の最大の動因である NFP で少なくとも同程度に出るべき（第3波 §2 では金曜 +0.055 ＝ ほぼゼロ）。
  多重検定 = この窓は c79b が Z_C を 3 class に分解して拾った枝。族 = 5 腕 × 3 class = 15 →
      Bonferroni 両側 5% 臨界 |t| = Φ⁻¹(1−0.025/15) = 2.935 を併記する。

走る前の予測（3 本）:
  P14: 日属性を直すと置換帰無の sd は縮む（発表日が 158 → 約 418 に増えるため）。
  P15: それでも D1 の差は 外で 経験 p > 0.05（分析的 t 1.93 < 1.96 と整合）。近年は p < 0.05 になり得る。
  P16: CPI 日の差 > NFP 日の差（NFP ≈ 0）。＝「発表の機構」では説明しにくい非対称。

安全: 読取り専用・既存 npz/csv のみ・発注なし・本番非編集・書込は AUREL_RESEARCH のみ。seed 7904。
"""
import os, time
import numpy as np
import pandas as pd
from math import erf, sqrt

t0 = time.time()
rng = np.random.default_rng(7904)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
MAC = os.path.join(OUT, "macro")
LN2 = np.log(2.0)
COST_USD = 0.16
NY = "America/New_York"
LINES = []


def P(s=""):
    print(s)
    LINES.append(s)


def clus_se(v, day):
    ud, dc = np.unique(day, return_inverse=True)
    ds = np.bincount(dc, weights=v - v.mean(), minlength=len(ud))
    return float(np.sqrt((ds ** 2).sum()) / len(v))


def norm_ppf(p):
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if 0.5 * (1 + erf(mid / sqrt(2.0))) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


z = np.load(os.path.join(MAC, "XAU_m5_close.npz"))
ts = z["ts"].astype(np.int64)
close = z["close"].astype(np.float64)
r = np.zeros(len(close)); r[1:] = np.diff(np.log(close))
contig = np.zeros(len(ts), bool); contig[1:] = (np.diff(ts) == 300)
valid = contig & (r != 0.0)
a = 1.0 - np.exp(-LN2 / 288.0)
sc = np.empty(len(r)); cur = np.nan
for i in range(len(r)):
    sc[i] = cur
    if valid[i]:
        cur = abs(r[i]) if not np.isfinite(cur) else cur + a * (abs(r[i]) - cur)
zr = np.where(valid & np.isfinite(sc) & (sc > 0), r / np.where(sc > 0, sc, 1.0), np.nan)
valid = valid & np.isfinite(zr)
year = (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
IS = (year >= 2010) & (year <= 2020); OS = (year >= 2021); RE = (year >= 2024)
CUT = np.quantile(zr[valid & IS], [1 / 3, 2 / 3])
bin3 = np.full(len(r), -1, np.int64); bin3[valid] = np.digitize(zr[valid], CUT)
cost = {"out": COST_USD / float(np.median(close[valid & OS])) * 1e4,
        "recent": COST_USD / float(np.median(close[valid & RE])) * 1e4}


def nfp_dates_v2(y0=2009, y1=2026):
    out = []
    for yy in range(y0, y1 + 1):
        for m in range(1, 13):
            d12 = pd.Timestamp(year=yy, month=m, day=12)
            sat = d12 + pd.Timedelta(days=(5 - d12.weekday()) % 7)
            rel = sat + pd.Timedelta(days=20)
            if rel.month == 1 and rel.day == 1:
                rel += pd.Timedelta(days=7)
            if rel.month == 7 and rel.day == 4:
                rel -= pd.Timedelta(days=1)
            out.append(rel)
    return pd.DatetimeIndex(out)


cpi = pd.DatetimeIndex(pd.read_csv(os.path.join(MAC, "CPI_dates.csv"))["date"].map(pd.Timestamp))
nfp = nfp_dates_v2()
et = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
et_day = pd.DatetimeIndex(et.date)
et_min = np.asarray(et.hour * 60 + et.minute, dtype=np.int64)
wd = np.asarray(et.weekday, dtype=np.int64)
dd_ = et_day.values.astype("datetime64[D]")
is_cpi = np.isin(dd_, cpi.normalize().values.astype("datetime64[D]"))
is_nfp = np.isin(dd_, nfp.normalize().values.astype("datetime64[D]"))
inwin = (et_min >= 510) & (et_min < 750)

csum = np.concatenate([[0.0], np.cumsum(r)])
cv = np.concatenate([[0], np.cumsum(valid.astype(np.int64))])
K, H = 3, 1
t = np.arange(K - 1, len(valid) - H, dtype=np.int64)
t = t[(cv[t + H + 1] - cv[t - K + 1]) == (H + K)]
t = t[(csum[t + H + 1] - csum[t + 1]) != 0.0]
yr = csum[t + H + 1] - csum[t + 1]
x0 = bin3[t] + 3 * bin3[t - 1] + 9 * bin3[t - 2]
day = ts[t] // 86400
CPI, NFP = is_cpi[t], is_nfp[t]
EV = CPI | NFP
WINb, WD = inwin[t], wd[t]
IN, OUT_, REC = IS[t], OS[t], RE[t]

P("# refute_c79 第4波 — 置換帰無の修正版（日属性を窓の足から読む）＋ CPI/NFP 分解")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 7904")
P("")

sg0 = np.sign(np.bincount(x0[IN], weights=yr[IN], minlength=27))
labB = WINb.astype(np.int64)
x1i = x0[IN] + 27 * labB[IN]
sgB = np.sign(np.bincount(x1i, weights=yr[IN], minlength=54))

# ---- 日属性を**窓の足**から読む（第3波のバグの修正）
wi = np.where(WINb)[0]
udays, first = np.unique(day[wi], return_index=True)
pos0 = wi[first]
day_ev = EV[pos0].copy()
day_cpi = CPI[pos0].copy()
day_nfp = NFP[pos0].copy()
day_wd = WD[pos0].copy()
P(f"- 窓を持つ日 {len(udays)}・発表日 **{int(day_ev.sum())}**（CPI {int(day_cpi.sum())}・NFP {int(day_nfp.sum())}"
  f"・重複 {int((day_cpi&day_nfp).sum())}）")
P(f"- 発表日の NY 曜日組成（月=0）: " + " ".join(f"{k}:{int((day_wd[day_ev]==k).sum())}" for k in range(7)))
P(f"- 非発表日の NY 曜日組成: " + " ".join(f"{k}:{int((day_wd[~day_ev]==k).sum())}" for k in range(7)))
P(f"- ★第3波の壊れた版は「発表日 158・金曜 0」だった → **修正済み**"
  f"（P14 の前段: 発表日が {int(day_ev.sum())} に回復）")
P("")

bar_di = np.full(len(t), -1, np.int64)
idx_map = {int(d): i for i, d in enumerate(udays)}
bar_di[wi] = np.array([idx_map[int(d)] for d in day[wi]], np.int64)


def stat_diff(wm, ev_bar):
    """D1（単一表・腕 B）の 発表∧窓 − 非発表∧窓 の ΔG 差。se は日クラスタ（独立な日集合）。"""
    m1 = wm & ev_bar & WINb
    m2 = wm & (~ev_bar) & WINb
    d1 = (yr[m1] * sgB[x0[m1] + 27] - yr[m1] * sg0[x0[m1]]) * 1e4
    d2 = (yr[m2] * sgB[x0[m2] + 27] - yr[m2] * sg0[x0[m2]]) * 1e4
    s1, s2 = clus_se(d1, day[m1]), clus_se(d2, day[m2])
    return (float(d1.mean() - d2.mean()), float(np.sqrt(s1 ** 2 + s2 ** 2)),
            float(d1.mean()), s1, int(m1.sum()), float(d2.mean()), s2, int(m2.sum()))


P("## 1. 主統計 D1（単一表）と CPI/NFP 分解")
P("")
P("| 窓 | 発表の定義 | 発表側 n | 発表側 ΔG | se | 非発表側 ΔG | se | **差** | se | t |")
P("|---|---|---|---|---|---|---|---|---|---|")
OBS = {}
DEFS = [("全発表日 (CPI ∪ NFP)", EV, day_ev), ("CPI 日のみ", CPI, day_cpi), ("NFP 日のみ", NFP, day_nfp)]
for wl, wm in [("out", OUT_), ("recent", REC)]:
    for nm, ev_bar, ev_day in DEFS:
        v = stat_diff(wm, ev_bar)
        OBS[(wl, nm)] = v
        P(f"| {wl} | {nm} | {v[4]} | {v[2]:+.4f} | {v[3]:.4f} | {v[5]:+.4f} | {v[6]:.4f} | "
          f"**{v[0]:+.4f}** | {v[1]:.4f} | {v[0]/v[1]:+.2f} |")
P("")

P("## 2. 置換帰無（窓を持つ日の発表フラグを **NY 曜日の層内で** 置換・500 draw）")
P("")
NPERM = 500
NULLS = {k: [] for k in OBS}
strata = [np.where(day_wd == k)[0] for k in range(7)]
for _ in range(NPERM):
    for nm, ev_bar, ev_day in DEFS:
        perm = ev_day.copy()
        for sl in strata:
            if len(sl) > 1:
                perm[sl] = ev_day[sl][rng.permutation(len(sl))]
        evp = np.zeros(len(t), bool)
        evp[wi] = perm[bar_di[wi]]
        for wl, wm in [("out", OUT_), ("recent", REC)]:
            m1 = wm & evp & WINb
            m2 = wm & (~evp) & WINb
            if m1.sum() < 50 or m2.sum() < 50:
                NULLS[(wl, nm)].append(np.nan); continue
            d1 = (yr[m1] * sgB[x0[m1] + 27] - yr[m1] * sg0[x0[m1]]) * 1e4
            d2 = (yr[m2] * sgB[x0[m2] + 27] - yr[m2] * sg0[x0[m2]]) * 1e4
            NULLS[(wl, nm)].append(float(d1.mean() - d2.mean()))
BONF = norm_ppf(1 - 0.025 / 15)
P(f"（多重検定: 族 = 5 腕 × 3 class = 15 → Bonferroni 両側 5% 臨界 |t| = {BONF:.3f}）")
P("")
P("| 窓 | 発表の定義 | 実測 差 | 分析的 t | 置換 中心 | 置換 sd | 置換 z | 片側 経験 p | 名目 5% | Bonferroni |")
P("|---|---|---|---|---|---|---|---|---|---|")
for wl in ["out", "recent"]:
    for nm, _, _ in DEFS:
        obs = OBS[(wl, nm)]
        nul = np.array(NULLS[(wl, nm)], dtype=float)
        nul = nul[np.isfinite(nul)]
        zz = (obs[0] - nul.mean()) / nul.std(ddof=1)
        pv = float(np.mean(nul >= obs[0]))
        P(f"| {wl} | {nm} | {obs[0]:+.4f} | {obs[0]/obs[1]:+.2f} | {nul.mean():+.4f} | {nul.std(ddof=1):.4f} | "
          f"{zz:+.2f} | **{pv:.3f}** | {'通る' if abs(obs[0]/obs[1])>=1.96 else '**通らない**'} | "
          f"{'通る' if abs(obs[0]/obs[1])>=BONF else '**通らない**'} |")
P("")

P("## 3. 第3波 §3 との比較（バグの影響・P14）")
P("")
P("| 窓 | 版 | 発表日数 | 置換 sd | 経験 p |")
P("|---|---|---|---|---|")
for wl, old_sd, old_p in [("out", 0.1461, 0.086), ("recent", 0.2619, 0.070)]:
    nul = np.array(NULLS[(wl, "全発表日 (CPI ∪ NFP)")], dtype=float)
    nul = nul[np.isfinite(nul)]
    P(f"| {wl} | 第3波（バグ・日属性が 1 日ずれ） | 158 | {old_sd:.4f} | {old_p:.3f} |")
    P(f"| {wl} | **第4波（修正）** | {int(day_ev.sum())} | **{nul.std(ddof=1):.4f}** | "
      f"**{float(np.mean(nul >= OBS[(wl,'全発表日 (CPI ∪ NFP)')][0])):.3f}** |")
P("")

P("## 4. 曜日別の内訳（単一表・修正版・P16 の材料）")
P("")
P("| 窓 | 曜日 | 発表窓 n | 発表 ΔG | 非発表 ΔG | 差 | se | t |")
P("|---|---|---|---|---|---|---|---|")
for wl, wm in [("out", OUT_), ("recent", REC)]:
    for k in range(5):
        m1 = wm & EV & WINb & (WD == k)
        m2 = wm & (~EV) & WINb & (WD == k)
        if m1.sum() < 100 or m2.sum() < 100:
            P(f"| {wl} | {k} | {int(m1.sum())} | n<100 | | | | |")
            continue
        d1 = (yr[m1] * sgB[x0[m1] + 27] - yr[m1] * sg0[x0[m1]]) * 1e4
        d2 = (yr[m2] * sgB[x0[m2] + 27] - yr[m2] * sg0[x0[m2]]) * 1e4
        s1, s2 = clus_se(d1, day[m1]), clus_se(d2, day[m2])
        dd2 = d1.mean() - d2.mean(); ss = np.sqrt(s1 ** 2 + s2 ** 2)
        P(f"| {wl} | {k} | {int(m1.sum())} | {d1.mean():+.4f} | {d2.mean():+.4f} | {dd2:+.4f} | {ss:.4f} | "
          f"{dd2/ss:+.2f} |")
P("")

P(f"所要 {time.time()-t0:.1f} s")
with open(os.path.join(OUT, "refute_c79c_perm_fixed.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_c79c_perm_fixed.md")
