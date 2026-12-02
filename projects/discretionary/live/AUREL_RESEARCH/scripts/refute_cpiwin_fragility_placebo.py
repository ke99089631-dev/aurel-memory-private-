"""
refute_cpiwin (第2波) — 第1波で主張は 3 本折れたが「近年 CPI の信号そのもの」はまだ立っている。
AURELIAN 反証レーン / 2026-12-03

第1波の結果（自分の負けを先に書く）:
  R1 **私の attenuation 仮説は死んだ**。合成 NFP 暦は当たっている（08:30 の |zr| 超過 CPI +321% / NFP +366%・
     時刻プロファイルは 08:30 に鋭く局在）。「NFP ゼロ」は暦の誤差では説明できない。P1 外れ（私の攻撃が失敗）。
  R2 **的中**: 近年 CPI∧金 は 3 日 144 本しかなく（CPI 金曜 41 日は全部 2010-2020 側）、NFP は 214/216 が金曜。
     金曜の共通サポートでの差の差 -0.4250 ± 1.0345 (t -0.41) ＝ 中身の差は検出不能。
  R3 **的中**: t=2.95 は m≥16 で落ちる。実際の探索木 m≈46 → 臨界 3.267。
  R6 **外れ方が重要**: 「近年」開始年には頑健（t 2.07→2.97 単調）だが、**同じ評価標本 2024+ で
     符号表の学習窓を替えると t 2.97 / 2.38 / 2.78 / 1.41** ＝ 1.56 振れた。
  R7 **外れ**: wild cluster bootstrap（G=29）で p 0.0055・boot 99% 分位 2.84 < 2.97。se は頑健。

★第2波の攻撃（事前固定）:
  S1 **二重計上の疑い（循環）**: 12-02 の「事実2: 金曜 52% 交絡は原因ではない（金曜層の差 ≈ 0）」と
     「事実1: NFP ゼロ」は、**同じ本を 2 回数えた同一の測定**ではないか。発表窓の金曜本のうち
     NFP 本が占める割合を出す。90% を超えるなら 2 本の「独立した事実」は 1 本。
  S2 **少数日への依存（fragility）**: 近年 CPI は **29 日**しかない。1 日抜き jackknife と
     上位 k 日抜きで t がどこまで落ちるか。少数の日が担っているなら fat tail であって「暦の機構」ではない。
  S3 **暦プラセボ（月次構造を保存）**: 既存の置換帰無は曜日層化した日ラベル置換で、CPI の
     「月 1 回・中旬・火〜木」という構造を壊している。構造を保存した偽暦（①全日程を ±k 日/週ずらす
     ②月 1 日・8〜20 日・CPI の曜日分布に合わせた乱数暦 500 本）で t の帰無分布を作る。
  S4 **窓の形の選択**: 510-750 min（08:30-12:30 ET・4 時間）は c79b が外で見つけた枝。
     窓長 1/2/3/4/6/8 時間と開始時刻をずらした版で、4 時間だけが効くのか。
  S5 **★コスト門はこの窓で過小**: 門 0.520 bp は $0.16 固定＝平時のスプレッド。だが窓は
     「月で最もスプレッドが開く瞬間」。XAU の板は無いので **US100 の実測スプレッド**（既存 npz・2022+）で
     08:30 の拡大倍率を測り、実効門を推定する。信号の在処と門の過小評価が同じ場所なら経済的に即死。
  S6 **08:30 からの経過時間で分解**: 効果が最初の 1-2 本（スパイクの平均回帰）に局在するなら、
     それは「暦の情報」ではなく「スパイク直後の mean reversion」で、最も執行できない場所。

走る前の予測（7 本）:
  Q1: 発表窓の金曜本のうち NFP 本は 90% 以上（＝ 事実1 と事実2 は同一測定）。
  Q2: 1 日抜き jackknife で t の最小値は 2.0 未満（＝ 29 日のうち 1 日に依存）。
  Q3: 上位 3 日を抜くと t < 1.5。
  Q4: ±7/±14 日ずらした偽暦でも |t| ≥ 2 が複数出る（＝ 日付の特異性は弱い）。
  Q5: 構造保存の乱数暦 500 本での経験 p は 0.02 より大きい（既存の 0.006 より弱い）。
  Q6: 4 時間窓だけが効く（窓長 1 時間では t < 2・8 時間では t < 2）＝ 窓長は選ばれた。
  Q7: US100 の 08:30 スプレッドは平時の 2 倍以上（＝ 実効門は 1.0 bp 超で G1 +0.23 bp は絶望的）。

安全: 読取り専用・既存 npz/csv のみ・発注なし・本番非編集・執行機/ライブサーバ/MT5/プロップ非接触・
      秘密非参照・書込は AUREL_RESEARCH/{scripts,data} のみ。seed 12032。
"""
import os, time
import numpy as np
import pandas as pd
from math import erf, sqrt

t0 = time.time()
rng = np.random.default_rng(12032)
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


def norm_cdf(x):
    return 0.5 * (1.0 + erf(x / sqrt(2.0)))


def clus_se(v, dayv):
    ud, dc = np.unique(dayv, return_inverse=True)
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
nfp = nfp_dates_v2()
et = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
et_day = pd.DatetimeIndex(et.date)
et_min = np.asarray(et.hour * 60 + et.minute, dtype=np.int64)
wd = np.asarray(et.weekday, dtype=np.int64)
dd_ = et_day.values.astype("datetime64[D]")
cpi_d = cpi.normalize().values.astype("datetime64[D]")
nfp_d = nfp.normalize().values.astype("datetime64[D]")
is_cpi = np.isin(dd_, cpi_d); is_nfp = np.isin(dd_, nfp_d)
inwin = (et_min >= 510) & (et_min < 750)

csum = np.concatenate([[0.0], np.cumsum(r)])
cv = np.concatenate([[0], np.cumsum(valid.astype(np.int64))])
K, H = 3, 1
tix = np.arange(K - 1, len(valid) - H, dtype=np.int64)
tix = tix[(cv[tix + H + 1] - cv[tix - K + 1]) == (H + K)]
tix = tix[(csum[tix + H + 1] - csum[tix + 1]) != 0.0]
yr = csum[tix + H + 1] - csum[tix + 1]
x0 = bin3[tix] + 3 * bin3[tix - 1] + 9 * bin3[tix - 2]
day = ts[tix] // 86400
CPI, NFP = is_cpi[tix], is_nfp[tix]
EV = CPI | NFP
WINb, WD = inwin[tix], wd[tix]
IN, OUT_, REC = IS[tix], OS[tix], RE[tix]
ETM = et_min[tix]
DDAY = dd_[tix]

sg0 = np.sign(np.bincount(x0[IN], weights=yr[IN], minlength=27))
labB = WINb.astype(np.int64)
sgB = np.sign(np.bincount(x0[IN] + 27 * labB[IN], weights=yr[IN], minlength=54))
# 対差ベクトル d = G1 − G0（全足分・以降は mask で切るだけ）
DV = (yr * sgB[x0 + 27 * labB] - yr * sg0[x0]) * 1e4
G1V = yr * sgB[x0 + 27 * labB] * 1e4


def stat(m1, m2):
    if m1.sum() < 20 or m2.sum() < 20:
        return None
    d1, d2 = DV[m1], DV[m2]
    s1, s2 = clus_se(d1, day[m1]), clus_se(d2, day[m2])
    dd = float(d1.mean() - d2.mean()); ss = float(sqrt(s1 ** 2 + s2 ** 2))
    return dd, ss, dd / ss, int(m1.sum()), int(np.unique(day[m1]).size)


P("# refute_cpiwin 第2波 — 循環・少数日依存・構造保存プラセボ・窓の形・実効コスト")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 12032")
P("")
b = stat(REC & CPI & WINb, REC & (~EV) & WINb)
P(f"基準（再現）: 近年 CPI 窓の差 {b[0]:+.4f} ± {b[1]:.4f} → **t {b[2]:+.2f}**（n {b[3]}・日 {b[4]}）")
P("")

# ============================================================ S1 循環
P("## 1. S1 — 「金曜交絡は原因ではない」と「NFP ゼロ」は同一の測定か")
P("")
P("| 窓 | 発表窓の金曜本 | うち NFP 本 | NFP 占有率 | うち CPI 本 | 発表窓全体に占める金曜比 |")
P("|---|---|---|---|---|---|")
for wl, wm in [("外", OUT_), ("近年", REC)]:
    fri = wm & EV & WINb & (WD == 4)
    nf = wm & NFP & WINb & (WD == 4)
    cf = wm & CPI & WINb & (WD == 4)
    allev = wm & EV & WINb
    P(f"| {wl} | {int(fri.sum())} | {int(nf.sum())} | **{100*nf.sum()/max(fri.sum(),1):.1f}%** | "
      f"{int(cf.sum())} | {100*fri.sum()/max(allev.sum(),1):.1f}% |")
occ = (OUT_ & NFP & WINb & (WD == 4)).sum() / max((OUT_ & EV & WINb & (WD == 4)).sum(), 1)
P("")
P(f"- **Q1 判定**: 外の発表窓・金曜本の NFP 占有率 {100*occ:.1f}% → "
  f"{'**的中（事実1 と事実2 は同一測定の二重計上）**' if occ >= 0.90 else '外れ'}")
P("")

# ============================================================ S2 fragility
P("## 2. S2 — 近年 CPI は 29 日。1 日抜き jackknife")
P("")
m1 = REC & CPI & WINb
m2 = REC & (~EV) & WINb
days_cpi = np.unique(day[m1])
rows = []
for d0 in days_cpi:
    mm = m1 & (day != d0)
    s = stat(mm, m2)
    contrib = float(DV[m1 & (day == d0)].mean())
    rows.append((d0, s[2], s[0], contrib, int((m1 & (day == d0)).sum())))
rows_t = sorted(rows, key=lambda x: x[1])
P(f"- 全 {len(days_cpi)} 日。jackknife t の範囲 **{rows_t[0][1]:+.2f} 〜 {rows_t[-1][1]:+.2f}**")
P("")
P("### t を最も下げる 6 日（= 効果を担っている日）")
P("")
P("| 抜いた日 | 残りの差 | 残りの t | その日の平均 d [bp] | その日の本数 |")
P("|---|---|---|---|---|")
for d0, tv, dv, co, nn in rows_t[:6]:
    P(f"| {np.datetime64(int(d0)*86400,'s').astype('datetime64[D]')} | {dv:+.4f} | **{tv:+.2f}** | {co:+.3f} | {nn} |")
P("")
P("### 日ごとの寄与の集中度")
P("")
per_day = sorted([(float(DV[m1 & (day == d0)].mean()), d0) for d0 in days_cpi], reverse=True)
tot = sum(v for v, _ in per_day)
P(f"- 29 日の平均 d の単純合計 {tot:+.3f} bp。上位 1 日 {per_day[0][0]:+.3f}（{100*per_day[0][0]/tot:.0f}%）・"
  f"上位 3 日 {sum(v for v,_ in per_day[:3]):+.3f}（{100*sum(v for v,_ in per_day[:3])/tot:.0f}%）・"
  f"上位 5 日 {sum(v for v,_ in per_day[:5]):+.3f}（{100*sum(v for v,_ in per_day[:5])/tot:.0f}%）")
P(f"- 正の日 {sum(1 for v,_ in per_day if v>0)} / 29、負の日 {sum(1 for v,_ in per_day if v<0)} / 29"
  f"（符号検定 p = {2*min(sum(1 for v,_ in per_day if v>0), sum(1 for v,_ in per_day if v<0))/29:.3f} 程度）")
P("")
P("### 上位 k 日を抜く")
P("")
P("| 抜いた日数 k | 残り日数 | 差 | se | t |")
P("|---|---|---|---|---|")
drop = []
for k in [0, 1, 2, 3, 5]:
    drop = [d for _, d in per_day[:k]]
    mm = m1 & ~np.isin(day, drop)
    s = stat(mm, m2)
    P(f"| {k} | {s[4]} | {s[0]:+.4f} | {s[1]:.4f} | **{s[2]:+.2f}** |")
P("")
s1 = stat(m1 & ~np.isin(day, [d for _, d in per_day[:1]]), m2)
s3 = stat(m1 & ~np.isin(day, [d for _, d in per_day[:3]]), m2)
P(f"- **Q2 判定**: jackknife t の最小 {rows_t[0][1]:+.2f} → "
  f"{'**的中（1 日に依存）**' if rows_t[0][1] < 2.0 else '**外れ（どの 1 日を抜いても t ≥ 2）**'}")
P(f"- **Q3 判定**: 上位 3 日抜きで t {s3[2]:+.2f} → "
  f"{'**的中（t < 1.5）**' if s3[2] < 1.5 else '**外れ**'}")
P("")

# ============================================================ S3 プラセボ暦
P("## 3. S3 — 構造を保存した偽暦。既存の置換帰無は月次構造を壊している")
P("")


def placebo_stat(pl_days_d64, wm):
    """偽暦 pl（datetime64[D] 配列）を発表側、真の発表日でも偽暦でもない窓内本を対照側"""
    ispl = np.isin(DDAY, pl_days_d64)
    a1 = wm & ispl & WINb & (~EV)
    a2 = wm & (~EV) & WINb & (~ispl)
    return stat(a1, a2)


P("### (a) 全日程を一律にずらす（CPI の月次・曜日構造をそのまま保存）")
P("")
P("| ずらし | 偽発表日数（近年・窓内） | 差 | se | t |")
P("|---|---|---|---|---|")
shift_t = []
for k in [-28, -21, -14, -7, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 7, 14, 21, 28]:
    pl = (cpi + pd.Timedelta(days=k)).normalize().values.astype("datetime64[D]")
    s = placebo_stat(pl, REC)
    if s is None:
        continue
    shift_t.append((k, s[2]))
    P(f"| {k:+d} 日 | {s[4]} | {s[0]:+.4f} | {s[1]:.4f} | {s[2]:+.2f} |")
P("")
big = [k for k, tv in shift_t if abs(tv) >= 2]
P(f"- |t| ≥ 2 になったずらし: {big if big else 'なし'}（{len(big)}/{len(shift_t)}）")
P(f"- ずらし t の最大 {max(abs(tv) for _,tv in shift_t):.2f} vs 真の暦 {b[2]:+.2f}")
P(f"- **Q4 判定**: → {'**的中（日付の特異性は弱い）**' if len(big)>=2 else '**外れ（真の CPI 日だけが効く）**'}")
P("")
P("### (b) 構造保存の乱数暦 500 本（月 1 日・8〜20 日・CPI の曜日分布に一致・真の発表日を除外）")
P("")
cpi_rec = cpi[(cpi >= pd.Timestamp("2024-01-01")) & (cpi < pd.Timestamp("2026-07-01"))]
wd_p = np.array([np.mean(cpi_rec.weekday == k) for k in range(5)])
wd_p = wd_p / wd_p.sum()
months = pd.period_range("2024-01", "2026-06", freq="M")
real_all = np.concatenate([cpi_d, nfp_d])
NP_ = 500
tp = []
for it in range(NP_):
    picks = []
    for mo in months:
        want = int(rng.choice(5, p=wd_p))
        cands = [d for d in pd.date_range(mo.start_time + pd.Timedelta(days=7),
                                          mo.start_time + pd.Timedelta(days=19))
                 if d.weekday() == want and
                 np.datetime64(d.date()) not in real_all]
        if cands:
            picks.append(rng.choice(cands))
    pl = pd.DatetimeIndex(picks).normalize().values.astype("datetime64[D]")
    s = placebo_stat(pl, REC)
    if s is not None:
        tp.append(s[2])
tp = np.array(tp)
pemp = float(np.mean(tp >= b[2]))
pemp2 = float(np.mean(np.abs(tp) >= abs(b[2])))
P(f"- 有効 draw {len(tp)}／{NP_}。偽暦 t の平均 {tp.mean():+.3f}・sd {tp.std():.3f}・"
  f"分位 [5% {np.quantile(tp,0.05):+.2f}, 50% {np.quantile(tp,0.5):+.2f}, 95% {np.quantile(tp,0.95):+.2f}, "
  f"99% {np.quantile(tp,0.99):+.2f}]")
P(f"- 真の t {b[2]:+.2f} → **片側経験 p = {pemp:.4f}**・両側 {pemp2:.4f}")
P(f"- **Q5 判定**: p {pemp:.4f} → "
  f"{'**的中（既存の 0.006 より弱い）**' if pemp > 0.02 else '**外れ（構造保存プラセボでも強い）**'}")
P("")

# ============================================================ S4 窓の形
P("## 4. S4 — 窓の形は選ばれているか（510-750 = 4 時間は c79b が外で見つけた枝）")
P("")
P("| 窓（ET） | 長さ | 近年 CPI 本 | 差 | se | t |")
P("|---|---|---|---|---|---|")
for lo, hi, nm in [(510, 570, "08:30-09:30"), (510, 630, "08:30-10:30"), (510, 690, "08:30-11:30"),
                   (510, 750, "08:30-12:30 ★標的"), (510, 870, "08:30-14:30"), (510, 990, "08:30-16:30"),
                   (525, 750, "08:45-12:30"), (540, 750, "09:00-12:30"), (570, 750, "09:30-12:30"),
                   (450, 750, "07:30-12:30")]:
    w = (ETM >= lo) & (ETM < hi)
    s = stat(REC & CPI & w, REC & (~EV) & w)
    if s is None:
        P(f"| {nm} | {(hi-lo)/60:.1f}h | — | （n<20） | | |"); continue
    P(f"| {nm} | {(hi-lo)/60:.1f}h | {s[3]} | {s[0]:+.4f} | {s[1]:.4f} | **{s[2]:+.2f}** |")
P("")
w1 = (ETM >= 510) & (ETM < 570); w8 = (ETM >= 510) & (ETM < 990)
sa = stat(REC & CPI & w1, REC & (~EV) & w1)
sb_ = stat(REC & CPI & w8, REC & (~EV) & w8)
P(f"- **Q6 判定**: 1 時間窓 t {sa[2]:+.2f}・8 時間窓 t {sb_[2]:+.2f} vs 4 時間 {b[2]:+.2f} → "
  f"{'**的中（窓長は選ばれた）**' if (sa[2] < 2 and sb_[2] < 2) else '**外れ（窓長に頑健）**'}")
P("")

# ============================================================ S6 経過時間
P("## 5. S6 — 08:30 からの経過時間で分解。効果はどこにあるか")
P("")
P("| 08:30 からの経過 | 近年 CPI 本 | 差 | se | t | 累積寄与比 |")
P("|---|---|---|---|---|---|")
tot_d = float(DV[REC & CPI & WINb].sum())
cum = 0.0
for lo, hi in [(510, 515), (515, 525), (525, 540), (540, 570), (570, 630), (630, 690), (690, 750)]:
    w = (ETM >= lo) & (ETM < hi)
    s = stat(REC & CPI & w, REC & (~EV) & w)
    seg = float(DV[REC & CPI & w].sum()); cum += seg
    lbl = f"+{lo-510}〜{hi-510} 分"
    if s is None:
        P(f"| {lbl} | {int((REC&CPI&w).sum())} | — | | | {100*cum/tot_d:.0f}% |"); continue
    P(f"| {lbl} | {s[3]} | {s[0]:+.4f} | {s[1]:.4f} | {s[2]:+.2f} | {100*cum/tot_d:.0f}% |")
P("")

# ============================================================ S5 実効コスト
P("## 6. S5 — ★実効コスト門。門 0.520 bp は平時のスプレッド。窓は月で最も開く瞬間")
P("")
P("XAU の板は本環境に無いので、**US100 の実測スプレッド**（既存 npz・2022-01 以降）で 08:30 の拡大倍率を測る。")
P("（代理である点は限界として明記。だが「08:30 直後にスプレッドが拡大しない」方が蓋然性が低い。）")
P("")
zs = np.load(os.path.join(MAC, "US100_m5_spread.npz"))
sts = zs["ts"].astype(np.int64)
spm = zs["sp_med"].astype(np.float64)
nop = zs["n_open"].astype(np.int64)
ok = (nop > 0) & np.isfinite(spm) & (spm > 0)
set_ = pd.to_datetime(sts, unit="s", utc=True).tz_convert(NY)
smin = np.asarray(set_.hour * 60 + set_.minute, dtype=np.int64)
sday = pd.DatetimeIndex(set_.date).values.astype("datetime64[D]")
syear = (sts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
s_cpi = np.isin(sday, cpi_d); s_nfp = np.isin(sday, nfp_d)
s_rec = (syear >= 2024)
base_sp = float(np.median(spm[ok & s_rec & (smin >= 540) & (smin < 900) & ~(s_cpi | s_nfp)]))
P(f"- 基準スプレッド（近年・09:00-15:00 ET・非発表日の中央値）= {base_sp:.3f} pt")
P("")
P("| ET 時刻 | 日の種類 | n | 中央スプレッド | 基準比 | 平均 | p90 |")
P("|---|---|---|---|---|---|---|")
RAT = {}
for lo, hi, nm in [(510, 515, "08:30-08:35"), (515, 525, "08:35-08:45"), (525, 540, "08:45-09:00"),
                   (540, 570, "09:00-09:30"), (570, 750, "09:30-12:30")]:
    for dn, dm in [("CPI 日", s_cpi), ("非発表日", ~(s_cpi | s_nfp))]:
        m = ok & s_rec & (smin >= lo) & (smin < hi) & dm
        if m.sum() < 20:
            continue
        md = float(np.median(spm[m]))
        RAT[(nm, dn)] = md / base_sp
        P(f"| {nm} | {dn} | {int(m.sum())} | {md:.3f} | **×{md/base_sp:.2f}** | {spm[m].mean():.3f} | "
          f"{np.quantile(spm[m],0.9):.3f} |")
P("")
# 窓全体（08:30-12:30）の CPI 日スプレッドを本数重み付けで平均比に
mw = ok & s_rec & (smin >= 510) & (smin < 750) & s_cpi
ratio_win = float(np.median(spm[mw])) / base_sp
ratio_first = RAT.get(("08:30-08:35", "CPI 日"), np.nan)
c_rec = cost["recent"]
P(f"- CPI 日・窓全体（08:30-12:30）の中央スプレッド比 = **×{ratio_win:.2f}**／最初の 5 分 = **×{ratio_first:.2f}**")
P("")
P("| 実効門の見積り | 倍率 | 実効門 [bp] | 近年 CPI∧窓 G1 = +0.2307 bp はどうなるか |")
P("|---|---|---|---|")
for nm, ra in [("平時（標的が使った門）", 1.0), ("CPI 日・窓全体", ratio_win), ("CPI 日・08:30 直後", ratio_first)]:
    eff = c_rec * ra
    P(f"| {nm} | ×{ra:.2f} | {eff:.3f} | G1 − 門 = **{0.2307-eff:+.3f} bp**（門の {0.2307/eff:.2f} 倍） |")
P("")
P(f"- **Q7 判定**: 08:30 直後のスプレッド比 ×{ratio_first:.2f} → "
  f"{'**的中（実効門は 2 倍以上）**' if ratio_first >= 2.0 else '**外れ（拡大は小さい）**'}")
P("")

P(f"所要 {time.time()-t0:.1f} s")
with open(os.path.join(OUT, "refute_cpiwin_fragility_placebo.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_cpiwin_fragility_placebo.md")
