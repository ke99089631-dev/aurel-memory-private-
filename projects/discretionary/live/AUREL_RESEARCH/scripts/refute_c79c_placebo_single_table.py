"""
refute_c79 (第3波) — c79 事実9①「発表窓の ΔG は暦固有（時刻プラセボとの差 +0.2372 t +2.31 / 近年 +0.3577 t +2.02）」を壊す
AURELIAN 反証レーン / 2026-12-02

★発見した設計の瑕疵（走る前に宣言・これが本波の主張）:
  c79c §2 は「暦 vs 時刻の差」を **2 つの異なる符号表の ΔG の差**として計算している。
    行1 = 部分集合 (EV ∧ WIN) を **腕 A の符号表 sgA**（在で label = EV∧WIN として当てた表）で評価
    行2 = 部分集合 (¬EV ∧ WIN) を **腕 B の符号表 sgB**（在で label = WIN として当てた表）で評価
    §2 はこの 2 行の差を取る（c79c l.182-190）。
  腕 A の label=1 状態は **在の発表窓の本だけ**で推定されており、腕 B の label=1 状態は
  **在の全窓の本**で推定されている。したがって差は
    「暦の情報」＋「符号表が評価部分集合に特化しているかどうか」
  の和であり、暦固有性を同定していない。これは反証レーンが c77 で既に指摘した
  **「腕が別の枝に乗り換えた産物」**（12-02 09:52 T2）と同型の誤りの再発である。

正しい対照（事前固定）:
  D1 単一符号表: **腕 B（暦非依存・label = WIN）だけ**を使い、同じ表・同じラベル定義のまま
     部分集合 (EV∧WIN) と (¬EV∧WIN) の ΔG を比べる。帰無なら差 = 0。
  D2 曜日標準化: 発表窓は 外で金曜 52%（非発表日 17%・c79 自己申告）。
     曜日ごとに差を取り、**発表窓の曜日組成で重み付け**して標準化した差を主統計にする。
  D3 日ラベル置換帰無（曜日層化）: 窓を持つ日の EV フラグを**曜日の中でだけ**入れ替え、
     D1 の差の帰無分布を 500 draw で作る（腕 A 設計についても在の表を毎回再推定して検定する）。
     これは日クラスタも曜日組成も自動的に保存する。

走る前の予測（4 本・的中率を記録）:
  P10: D1（単一表）の差は |t| < 2 に落ちる（c79c の +0.2372 は表の乗り換えの産物）。
  P11: D2（曜日標準化）の差も |t| < 2。
  P12: D3 の置換帰無で、c79c が報告した**腕 A 設計の差**の経験 p > 0.05。
  P13: 腕 A の label=1 状態（27 個）の在の平均 n < 500 本（＝表が薄い）。

安全: 読取り専用・既存 npz/csv のみ・発注なし・本番非編集・書込は AUREL_RESEARCH のみ。seed 7903。
"""
import os, time
import numpy as np
import pandas as pd

t0 = time.time()
rng = np.random.default_rng(7903)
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
et = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
et_day = pd.DatetimeIndex(et.date)
et_min = np.asarray(et.hour * 60 + et.minute, dtype=np.int64)
wd = np.asarray(et.weekday, dtype=np.int64)
d830 = pd.DatetimeIndex(sorted(set(nfp_dates_v2().normalize()) | set(cpi.normalize())))
is830 = np.isin(et_day.values.astype("datetime64[D]"), d830.values.astype("datetime64[D]"))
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
EV, WINb, WD = is830[t], inwin[t], wd[t]
IN, OUT_, REC = IS[t], OS[t], RE[t]

P("# refute_c79 第3波 — 「発表窓は暦固有」は**符号表の乗り換え**の産物か（単一表・曜日標準化・置換帰無）")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 7903")
P("")
P(f"- 母数 {len(t)}・外 {int(OUT_.sum())}・近年 {int(REC.sum())}"
  f"・門 外 {cost['out']:.3f} / 近年 {cost['recent']:.3f} bp")
P(f"- 窓 08:30–12:30 ET 内 {int(WINb.sum())} 本（発表日 {int((WINb&EV).sum())}・非発表日 {int((WINb&~EV).sum())}）")
P("")

sg0 = np.sign(np.bincount(x0[IN], weights=yr[IN], minlength=27))


def fit_table(lab_in):
    """在で x0 × lab の符号表と状態別 平均/t（c79c の arm() と同一）"""
    x1i = x0[IN] + 27 * lab_in
    L = int(lab_in.max()) + 1
    S = 27 * max(L, 2)
    sg = np.sign(np.bincount(x1i, weights=yr[IN], minlength=S))
    cnt = np.bincount(x1i, minlength=S)
    tv = np.zeros(S); mu = np.zeros(S)
    for xx in np.where(cnt >= 200)[0]:
        sel = x1i == xx
        v = yr[IN][sel] * 1e4
        se = clus_se(v, day[IN][sel])
        mu[xx] = v.mean()
        tv[xx] = v.mean() / se if se > 0 else 0.0
    return sg, tv, mu, cnt


labA = (EV & WINb).astype(np.int64)
labB = WINb.astype(np.int64)
sgA, tvA, muA, cntA = fit_table(labA[IN])
sgB, tvB, muB, cntB = fit_table(labB[IN])

P("## 0. P13: 腕 A（暦の表）の label=1 状態はどれだけ薄いか")
P("")
c1A = cntA[27:54]; c1B = cntB[27:54]
P(f"- 腕 A label=1（在の**発表窓**の本）27 状態: n 合計 {int(c1A.sum())}・平均 {c1A.mean():.0f}"
  f"・中央 {np.median(c1A):.0f}・最小 {int(c1A.min())}・cnt≥200 の状態 {int((c1A>=200).sum())}/27")
P(f"- 腕 B label=1（在の**全窓**の本）27 状態: n 合計 {int(c1B.sum())}・平均 {c1B.mean():.0f}"
  f"・cnt≥200 の状態 {int((c1B>=200).sum())}/27")
P(f"- **P13 判定**: 腕 A の平均 n {c1A.mean():.0f} < 500 → {'**的中**' if c1A.mean() < 500 else '外れ'}"
  f"（腕 A の表は腕 B の 1/{c1B.sum()/max(c1A.sum(),1):.1f} の情報量で推定されている）")
P("")


def dG(mask, sg, lab):
    x1 = x0[mask] + 27 * lab[mask]
    g1 = yr[mask] * sg[x1] * 1e4
    g0 = yr[mask] * sg0[x0[mask]] * 1e4
    d = g1 - g0
    return d, g1, clus_se(d, day[mask]), clus_se(g1, day[mask])


P("## 1. c79c §2 の再現（2 つの表を混ぜた差）と D1（単一表）の差")
P("")
P("| 窓 | 設計 | 発表日∧窓 ΔG | se | 非発表日∧窓 ΔG | se | **差** | se | t | 判定 |")
P("|---|---|---|---|---|---|---|---|---|---|")
rows = {}
for wl, wm in [("out", OUT_), ("recent", REC)]:
    # c79c の設計（表を乗り換える）
    dA, _, seA, _ = dG(wm & EV & WINb, sgA, labA)
    dBn, _, seBn, _ = dG(wm & (~EV) & WINb, sgB, labB)
    diff = dA.mean() - dBn.mean(); se = np.sqrt(seA ** 2 + seBn ** 2)
    P(f"| {wl} | c79c（表 A vs 表 B・**乗り換え**） | {dA.mean():+.4f} | {seA:.4f} | {dBn.mean():+.4f} | "
      f"{seBn:.4f} | **{diff:+.4f}** | {se:.4f} | {diff/se:+.2f} | "
      f"{'暦固有' if abs(diff/se)>=2 else '区別不能'} |")
    rows[(wl, "c79c")] = (diff, se)
    # D1 単一表（腕 B のみ）
    d1, g1a, se1, _ = dG(wm & EV & WINb, sgB, labB)
    d2, g1b, se2, _ = dG(wm & (~EV) & WINb, sgB, labB)
    diff1 = d1.mean() - d2.mean(); se_1 = np.sqrt(se1 ** 2 + se2 ** 2)
    P(f"| {wl} | **D1 単一表（腕 B のみ）** | {d1.mean():+.4f} | {se1:.4f} | {d2.mean():+.4f} | "
      f"{se2:.4f} | **{diff1:+.4f}** | {se_1:.4f} | {diff1/se_1:+.2f} | "
      f"{'暦固有' if abs(diff1/se_1)>=2 else '**区別不能 = 暦でなく表の乗り換え**'} |")
    rows[(wl, "D1")] = (diff1, se_1)
P("")
for wl in ["out", "recent"]:
    c_, d_ = rows[(wl, "c79c")], rows[(wl, "D1")]
    P(f"- {wl}: c79c の差 {c_[0]:+.4f} (t {c_[0]/c_[1]:+.2f}) → 単一表では {d_[0]:+.4f} (t {d_[0]/d_[1]:+.2f})"
      f" ＝ **{100*(1-abs(d_[0])/max(abs(c_[0]),1e-9)):.0f}% が表の乗り換えで説明される**")
P(f"- **P10 判定**: 単一表の |t| 外 {abs(rows[('out','D1')][0]/rows[('out','D1')][1]):.2f}・"
  f"近年 {abs(rows[('recent','D1')][0]/rows[('recent','D1')][1]):.2f} → "
  f"{'**的中（破れた）**' if max(abs(rows[('out','D1')][0]/rows[('out','D1')][1]), abs(rows[('recent','D1')][0]/rows[('recent','D1')][1])) < 2 else '外れ（残った）'}")
P("")

P("## 2. D2 曜日標準化（発表窓は金曜に偏る — c79 自己申告の交絡を実際に処理する）")
P("")
P("| 窓 | 曜日 | 発表窓の構成比 | 発表 ΔG | 非発表 ΔG | 差 | se |")
P("|---|---|---|---|---|---|---|")
for wl, wm in [("out", OUT_), ("recent", REC)]:
    mA = wm & EV & WINb
    pw = np.array([np.mean(WD[mA] == k) for k in range(5)])
    num, var = 0.0, 0.0
    for k in range(5):
        m1 = wm & EV & WINb & (WD == k)
        m2 = wm & (~EV) & WINb & (WD == k)
        if m1.sum() < 100 or m2.sum() < 100:
            P(f"| {wl} | {k} | {100*pw[k]:.1f}% | n<100 | | | |")
            continue
        d1, _, s1, _ = dG(m1, sgB, labB)
        d2, _, s2, _ = dG(m2, sgB, labB)
        dd = d1.mean() - d2.mean()
        ss = np.sqrt(s1 ** 2 + s2 ** 2)
        num += pw[k] * dd
        var += (pw[k] ** 2) * (s1 ** 2 + s2 ** 2)
        P(f"| {wl} | {k} | {100*pw[k]:.1f}% | {d1.mean():+.4f} | {d2.mean():+.4f} | {dd:+.4f} | {ss:.4f} |")
    P(f"| **{wl}** | **標準化** | — | — | — | **{num:+.4f}** | **{np.sqrt(var):.4f}** |")
    rows[(wl, "D2")] = (num, float(np.sqrt(var)))
P("")
for wl in ["out", "recent"]:
    v = rows[(wl, "D2")]
    P(f"- {wl} 曜日標準化差 **{v[0]:+.4f} ± {v[1]:.4f} (t {v[0]/v[1]:+.2f})**")
P(f"- **P11 判定**: {'**的中（破れた）**' if max(abs(rows[('out','D2')][0]/rows[('out','D2')][1]), abs(rows[('recent','D2')][0]/rows[('recent','D2')][1])) < 2 else '外れ（残った）'}")
P("")

P("## 3. D3 日ラベル置換帰無（曜日層化・500 draw）— c79c の統計量そのものを帰無分布に当てる")
P("")
# 窓を持つ日のリスト（全期間・在の表の再推定に必要なので IS も含めて置換する）
has_win = WINb
udays, uidx = np.unique(day[has_win], return_inverse=True)
day_wd = np.zeros(len(udays), np.int64)
day_ev = np.zeros(len(udays), bool)
for i, dd in enumerate(udays):
    sel = np.where(day == dd)[0][0]
    day_wd[i] = WD[sel]
    day_ev[i] = EV[sel]
P(f"- 窓を持つ日 {len(udays)} 日（発表日 {int(day_ev.sum())}・非発表日 {int((~day_ev).sum())}）")
P(f"- 発表日の曜日組成: " + " ".join(f"{k}:{int((day_wd[day_ev]==k).sum())}" for k in range(7)))
P(f"- 非発表日の曜日組成: " + " ".join(f"{k}:{int((day_wd[~day_ev]==k).sum())}" for k in range(7)))
P("")

day_index = {int(d): i for i, d in enumerate(udays)}
bar_dayi = np.full(len(t), -1, np.int64)
m_ = has_win
bar_dayi[m_] = np.array([day_index[int(d)] for d in day[m_]], np.int64)

NPERM = 500
stat_obs = {}
stat_null = {wl: [] for wl in ["out", "recent"]}
stat_null_A = {wl: [] for wl in ["out", "recent"]}
for wl, wm in [("out", OUT_), ("recent", REC)]:
    stat_obs[wl] = (rows[(wl, "D1")][0], rows[(wl, "c79c")][0])

for p_ in range(NPERM):
    ev_perm_day = day_ev.copy()
    for k in range(7):
        sl = np.where(day_wd == k)[0]
        if len(sl) > 1:
            ev_perm_day[sl] = day_ev[sl][rng.permutation(len(sl))]
    EVp = np.zeros(len(t), bool)
    EVp[m_] = ev_perm_day[bar_dayi[m_]]
    labAp = (EVp & WINb).astype(np.int64)
    # 腕 A の表は EV に依存するので毎回再推定（c79c の設計を帰無で回す）
    x1i = x0[IN] + 27 * labAp[IN]
    sgAp = np.sign(np.bincount(x1i, weights=yr[IN], minlength=54))
    for wl, wm in [("out", OUT_), ("recent", REC)]:
        m1 = wm & EVp & WINb
        m2 = wm & (~EVp) & WINb
        # D1（単一表・腕 B は EV に依存しないので表は不変）
        x1a = x0[m1] + 27 * labB[m1]; x1b = x0[m2] + 27 * labB[m2]
        d1 = (yr[m1] * sgB[x1a] - yr[m1] * sg0[x0[m1]]) * 1e4
        d2 = (yr[m2] * sgB[x1b] - yr[m2] * sg0[x0[m2]]) * 1e4
        stat_null[wl].append(d1.mean() - d2.mean())
        # c79c 設計（表 A vs 表 B）
        dA = (yr[m1] * sgAp[x0[m1] + 27 * labAp[m1]] - yr[m1] * sg0[x0[m1]]) * 1e4
        stat_null_A[wl].append(dA.mean() - d2.mean())

P("| 窓 | 統計量 | 実測 | 置換帰無 中心 | 置換帰無 sd | z | 片側 経験 p | 判定 |")
P("|---|---|---|---|---|---|---|---|")
for wl in ["out", "recent"]:
    for nm, obs, nul in [("D1 単一表の差", stat_obs[wl][0], np.array(stat_null[wl])),
                         ("c79c 設計の差（表 A vs B）", stat_obs[wl][1], np.array(stat_null_A[wl]))]:
        zz = (obs - nul.mean()) / nul.std(ddof=1)
        pv = float(np.mean(nul >= obs))
        P(f"| {wl} | {nm} | {obs:+.4f} | {nul.mean():+.4f} | {nul.std(ddof=1):.4f} | {zz:+.2f} | "
          f"{pv:.3f} | {'★帰無を棄却' if pv < 0.05 else '帰無と区別不能'} |")
P("")
p_outA = float(np.mean(np.array(stat_null_A["out"]) >= stat_obs["out"][1]))
p_recA = float(np.mean(np.array(stat_null_A["recent"]) >= stat_obs["recent"][1]))
P(f"- **P12 判定**: c79c 設計の差の経験 p = 外 {p_outA:.3f}・近年 {p_recA:.3f} → "
  f"{'**的中（破れた）**' if min(p_outA, p_recA) > 0.05 else '外れ（置換帰無でも生き残った）'}")
P("")

P("## 4. 絶対水準の再確認（単一表・c79 事実9③を独立に検算）")
P("")
P("| 窓 | 部分集合 | n | G1 絶対 [bp] | se | t | 自己のみ G0 | 門 | G1 95% 上限 ÷ 門 |")
P("|---|---|---|---|---|---|---|---|---|")
for wl, wm in [("out", OUT_), ("recent", REC)]:
    for sl, sm in [("発表日∧窓", EV & WINb), ("非発表日∧窓", (~EV) & WINb)]:
        m = wm & sm
        d_, g1_, se_d, se_1 = dG(m, sgB, labB)
        g0_ = yr[m] * sg0[x0[m]] * 1e4
        P(f"| {wl} | {sl} | {int(m.sum())} | {g1_.mean():+.4f} | {se_1:.4f} | {g1_.mean()/se_1:+.2f} | "
          f"{g0_.mean():+.4f} | {cost[wl]:.3f} | {(g1_.mean()+1.96*se_1)/cost[wl]:.3f} |")
P("")
P(f"所要 {time.time()-t0:.1f} s")
with open(os.path.join(OUT, "refute_c79c_placebo_single_table.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_c79c_placebo_single_table.md")
