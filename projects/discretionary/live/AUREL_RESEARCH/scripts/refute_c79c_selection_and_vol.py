"""
refute_c79 (第5波) — 発表窓の信号が私の 4 攻撃を生き延びたので、残った 2 本を撃つ
AURELIAN 反証レーン / 2026-12-02

第3/4波の結果（自分の負けを先に書く）:
  私の予測 P10（単一表で消える）・P11（曜日標準化で消える）・P12/P15（置換帰無で消える）は**全部外れ**。
  修正後の置換帰無では 外 p 0.004・近年 p 0.006 で、c79c の報告（分析的 t 2.31/2.02）より**強い**。
  さらに効果は **CPI 日に 100% 局在**（外 CPI +0.3113 t 2.04 p 0.022 / NFP +0.0975 t 0.61 p 0.170。
  近年 CPI +0.6968 t 2.95 p 0.006 ＝ Bonferroni 2.935 も通る / NFP +0.1085 t 0.44）。

★残った 2 本の攻撃（事前固定）:
  A1 **選択経路の汚染（最重要）**: 08:30–12:30 ET の窓は c79b の攻撃 B が
     **外 の データ上で** Z_C を 3 class に分解して「class 2 に 100% 局在」と見つけた枝である。
     c79c はその class 2 を **同じ外 の データ**で検定した。＝ 外で選んで外で検定している。
     → 汚染のない検定は **在 2010-2020**（何も選んでいない窓）で同じ差が出るか。
     H_A1（帰無）: 在の差 ≈ 0 なら、外の p 0.004 は「外で選んだ枝を外で測った」値。
     注: 符号表は在で当てているので在の ΔG は上方バイアスを持つが、
        **バイアスは発表窓/非発表窓の両方に等しくかかる**ので差には概ね効かない（印字して確認する）。
  A2 **ボラの交絡**: 発表窓は |r| が大きい。自己符号表の誤りは |r| に比例して損を生むので、
     「暦」ではなく「高ボラ」で同じ ΔG が出得る。GVZ（日次）ではなく **足時点の因果 EWMA ボラ sc[t]**
     （厳密に過去）の在固定 10 分位で層化し、**発表窓のボラ組成で標準化した差**を主統計にする。
     H_A2（帰無）: ボラ層内では差が消える（＝ c79 の Z_V 腕と同じ次元の再発見で、暦ではない）。

走る前の予測（3 本）:
  P17: 在（2010-2020）の差は |t| < 2（＝ 外の有意性は選択経路に依存している）。
  P18: ボラ 10 分位で標準化すると差は 50% 以上縮む。
  P19: 発表窓のボラ分布は非発表窓より明確に右（上位分位に偏る）。

安全: 読取り専用・既存 npz/csv のみ・発注なし・本番非編集・書込は AUREL_RESEARCH のみ。seed 7905。
"""
import os, time
import numpy as np
import pandas as pd
from math import erf, sqrt

t0 = time.time()
rng = np.random.default_rng(7905)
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
    sc[i] = cur   # ★ sc[i] は r[i] を含まない = 厳密に過去
    if valid[i]:
        cur = abs(r[i]) if not np.isfinite(cur) else cur + a * (abs(r[i]) - cur)
zr = np.where(valid & np.isfinite(sc) & (sc > 0), r / np.where(sc > 0, sc, 1.0), np.nan)
valid = valid & np.isfinite(zr)
year = (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
IS = (year >= 2010) & (year <= 2020); OS = (year >= 2021); RE = (year >= 2024)
CUT = np.quantile(zr[valid & IS], [1 / 3, 2 / 3])
bin3 = np.full(len(r), -1, np.int64); bin3[valid] = np.digitize(zr[valid], CUT)
cost = {"in": COST_USD / float(np.median(close[valid & IS])) * 1e4,
        "out": COST_USD / float(np.median(close[valid & OS])) * 1e4,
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
SCB = sc[t]                      # 足時点の因果ボラ（厳密に過去）
CPI, NFP = is_cpi[t], is_nfp[t]
EV = CPI | NFP
WINb, WD = inwin[t], wd[t]
IN, OUT_, REC = IS[t], OS[t], RE[t]
YR_ = year[t]

P("# refute_c79 第5波 — 発表窓の信号に残った 2 本: 選択経路の汚染（在で検定）と ボラ交絡")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 7905")
P("")

sg0 = np.sign(np.bincount(x0[IN], weights=yr[IN], minlength=27))
labB = WINb.astype(np.int64)
sgB = np.sign(np.bincount(x0[IN] + 27 * labB[IN], weights=yr[IN], minlength=54))


def dvec(mask):
    """D1（単一表・腕 B）の対差 d = G1 − G0"""
    return (yr[mask] * sgB[x0[mask] + 27 * labB[mask]] - yr[mask] * sg0[x0[mask]]) * 1e4


def diff_stat(wm, ev_bar):
    m1 = wm & ev_bar & WINb
    m2 = wm & (~ev_bar) & WINb
    d1, d2 = dvec(m1), dvec(m2)
    s1, s2 = clus_se(d1, day[m1]), clus_se(d2, day[m2])
    return (float(d1.mean() - d2.mean()), float(np.sqrt(s1 ** 2 + s2 ** 2)),
            float(d1.mean()), s1, int(m1.sum()), float(d2.mean()), s2, int(m2.sum()))


# ============================================================ A1 選択経路
P("## 1. A1 — 窓は**外で選ばれた**。汚染のない 在（2010-2020）で同じ差が出るか")
P("")
P("c79b 攻撃 B が「Z_C の優位は class 2（08:30–12:30 ET 発表後）に 100% 局在」と見つけたのは **外のデータ**。")
P("c79c はその class 2 を**同じ外のデータ**で検定した。在は何も選んでいない窓なので、ここが真の確認窓。")
P("")
P("| 窓 | 発表の定義 | 発表側 n | 発表側 ΔG | 非発表側 ΔG | **差** | se | t | 名目 5% |")
P("|---|---|---|---|---|---|---|---|---|")
A1 = {}
for wl, wm in [("在 2010-2020", IN), ("外 2021-26H1", OUT_), ("近年 2024-26H1", REC)]:
    for nm, ev in [("全発表日", EV), ("CPI 日のみ", CPI), ("NFP 日のみ", NFP)]:
        v = diff_stat(wm, ev)
        A1[(wl, nm)] = v
        P(f"| {wl} | {nm} | {v[4]} | {v[2]:+.4f} | {v[5]:+.4f} | **{v[0]:+.4f}** | {v[1]:.4f} | "
          f"{v[0]/v[1]:+.2f} | {'通る' if abs(v[0]/v[1])>=1.96 else '**通らない**'} |")
P("")
P("（在の ΔG は符号表を同じ窓で当てているので上方バイアスを持つ。ただし発表窓/非発表窓の両方に等しくかかるので"
  "**差**には概ね効かない。上の「非発表側 ΔG」の在と外の水準差がそのバイアスの目安。）")
P("")
vi, vo = A1[("在 2010-2020", "CPI 日のみ")], A1[("外 2021-26H1", "CPI 日のみ")]
P(f"- **P17 判定**: 在 CPI の差 {vi[0]:+.4f} (t {vi[0]/vi[1]:+.2f}) → "
  f"{'**的中（外の有意性は選択経路に依存）**' if abs(vi[0]/vi[1]) < 2 else '外れ（在でも出る＝選択の産物ではない）'}")
P("")

P("### 年別（CPI 日・窓内）— 近年だけか")
P("")
P("| 年 | 発表窓 n | 発表 ΔG | 非発表 ΔG | 差 | se | t |")
P("|---|---|---|---|---|---|---|")
for yy in range(2010, 2027):
    wm = (YR_ == yy)
    m1 = wm & CPI & WINb
    m2 = wm & (~EV) & WINb
    if m1.sum() < 80 or m2.sum() < 80:
        continue
    d1, d2 = dvec(m1), dvec(m2)
    s1, s2 = clus_se(d1, day[m1]), clus_se(d2, day[m2])
    dd = d1.mean() - d2.mean(); ss = np.sqrt(s1 ** 2 + s2 ** 2)
    P(f"| {yy} | {int(m1.sum())} | {d1.mean():+.4f} | {d2.mean():+.4f} | {dd:+.4f} | {ss:.4f} | {dd/ss:+.2f} |")
P("")

# ============================================================ A2 ボラ交絡
P("## 2. A2 — ボラ交絡: 足時点の因果ボラ sc[t]（厳密に過去）の在固定 10 分位で層化・標準化")
P("")
qs = np.nanquantile(SCB[IN & WINb], np.arange(1, 10) / 10.0)
vbin = np.digitize(SCB, qs)
P(f"- 在の窓内 sc の 10 分位（×1e4）: " + " ".join(f"{q*1e4:.2f}" for q in qs))
P("")
P("### P19: 発表窓と非発表窓のボラ組成（これが交絡の大きさ）")
P("")
P("| 窓 | 部分集合 | 10 分位の構成比（低→高） | 平均 sc ×1e4 |")
P("|---|---|---|---|")
for wl, wm in [("外", OUT_), ("近年", REC)]:
    for nm, ev in [("発表日∧窓", EV), ("CPI∧窓", CPI), ("非発表∧窓", ~EV)]:
        m = wm & ev & WINb
        comp = " ".join(f"{100*np.mean(vbin[m]==k):.0f}" for k in range(10))
        P(f"| {wl} | {nm} | {comp} | {SCB[m].mean()*1e4:.2f} |")
P("")
P("### ボラ 10 分位で標準化した差（発表窓のボラ組成で重み付け）")
P("")
P("| 窓 | 発表の定義 | 素の差 | se | **ボラ標準化差** | se | t | 縮み |")
P("|---|---|---|---|---|---|---|---|")
A2 = {}
for wl, wm in [("out", OUT_), ("recent", REC)]:
    for nm, ev in [("全発表日", EV), ("CPI 日のみ", CPI)]:
        raw = diff_stat(wm, ev)
        mA = wm & ev & WINb
        pw = np.array([np.mean(vbin[mA] == k) for k in range(10)])
        num, var, used = 0.0, 0.0, 0.0
        for k in range(10):
            m1 = wm & ev & WINb & (vbin == k)
            m2 = wm & (~EV) & WINb & (vbin == k)
            if m1.sum() < 60 or m2.sum() < 60:
                continue
            d1, d2 = dvec(m1), dvec(m2)
            s1, s2 = clus_se(d1, day[m1]), clus_se(d2, day[m2])
            num += pw[k] * (d1.mean() - d2.mean())
            var += (pw[k] ** 2) * (s1 ** 2 + s2 ** 2)
            used += pw[k]
        num /= max(used, 1e-9); var /= max(used, 1e-9) ** 2
        A2[(wl, nm)] = (num, float(np.sqrt(var)))
        P(f"| {wl} | {nm} | {raw[0]:+.4f} | {raw[1]:.4f} | **{num:+.4f}** | {np.sqrt(var):.4f} | "
          f"{num/np.sqrt(var):+.2f} | {100*(1-num/raw[0]):+.0f}% |")
P("")
P("### 曜日 × ボラ 3 分位の二重層化（最も厳しい対照）")
P("")
vb3 = np.digitize(SCB, np.nanquantile(SCB[IN & WINb], [1 / 3, 2 / 3]))
P("| 窓 | 発表の定義 | 二重標準化差 | se | t | 使った層の重み |")
P("|---|---|---|---|---|---|")
for wl, wm in [("out", OUT_), ("recent", REC)]:
    for nm, ev in [("全発表日", EV), ("CPI 日のみ", CPI)]:
        mA = wm & ev & WINb
        num, var, used = 0.0, 0.0, 0.0
        for k in range(5):
            for j in range(3):
                m1 = wm & ev & WINb & (WD == k) & (vb3 == j)
                m2 = wm & (~EV) & WINb & (WD == k) & (vb3 == j)
                if m1.sum() < 60 or m2.sum() < 60:
                    continue
                w = np.mean((WD[mA] == k) & (vb3[mA] == j))
                d1, d2 = dvec(m1), dvec(m2)
                s1, s2 = clus_se(d1, day[m1]), clus_se(d2, day[m2])
                num += w * (d1.mean() - d2.mean())
                var += (w ** 2) * (s1 ** 2 + s2 ** 2)
                used += w
        num /= max(used, 1e-9); var /= max(used, 1e-9) ** 2
        P(f"| {wl} | {nm} | **{num:+.4f}** | {np.sqrt(var):.4f} | {num/np.sqrt(var):+.2f} | {used:.3f} |")
P("")
sh = A2[("out", "CPI 日のみ")]
raw_o = diff_stat(OUT_, CPI)
P(f"- **P18 判定**: 外 CPI の素の差 {raw_o[0]:+.4f} → ボラ標準化 {sh[0]:+.4f}（縮み {100*(1-sh[0]/raw_o[0]):+.0f}%）"
  f" → 予測（50% 以上縮む）は {'**的中**' if sh[0] < 0.5*raw_o[0] else '外れ'}")
P("")

# ============================================================ 水準（「張らない」の価値）
P("## 3. 水準で見る: 自己符号表は CPI 窓でいくら損しているか（c79 の H79-1 の下地）")
P("")
P("| 窓 | 部分集合 | n（外の全体に対する比） | 自己のみ G0 [bp] | se | t | 門 | G0 ÷ 門 |")
P("|---|---|---|---|---|---|---|---|")
for wl, wm, ck in [("外", OUT_, "out"), ("近年", REC, "recent")]:
    tot = int(wm.sum())
    for nm, m in [("全体", wm), ("CPI∧窓", wm & CPI & WINb), ("NFP∧窓", wm & NFP & WINb),
                  ("非発表∧窓", wm & (~EV) & WINb), ("CPI∧窓 を除いた全体", wm & ~(CPI & WINb))]:
        g0 = yr[m] * sg0[x0[m]] * 1e4
        se = clus_se(g0, day[m])
        P(f"| {wl} | {nm} | {int(m.sum())} ({100*m.sum()/tot:.2f}%) | {g0.mean():+.4f} | {se:.4f} | "
          f"{g0.mean()/se:+.2f} | {cost[ck]:.3f} | {g0.mean()/cost[ck]:+.3f} |")
P("")
P("（「張らない」規則は取引コストを払わないので門と比べる必要がない＝ c79 §8-1 の H79-1 の意味。"
  "ただし元の自己符号表そのものが per-bet で門を超えないので、除外しても**取引可能な戦略にはならない**。）")
P("")

P(f"所要 {time.time()-t0:.1f} s")
with open(os.path.join(OUT, "refute_c79c_selection_and_vol.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_c79c_selection_and_vol.md")
