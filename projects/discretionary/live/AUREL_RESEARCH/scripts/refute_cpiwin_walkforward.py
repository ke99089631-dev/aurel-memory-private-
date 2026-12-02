"""
refute_cpiwin (第3波) — 第2波で私の攻撃は 5 本中 4 本失敗した。残った唯一の筋を詰める。
AURELIAN 反証レーン / 2026-12-03

第2波の結果（自分の負けを先に書く・正直に）:
  S1 **的中**: 発表窓の金曜本の **92.4%（外）/ 90.0%（近年）が NFP 本**。
     ＝ 12-02 の「事実2: 金曜層の差 ≈ 0」と「事実1: NFP ゼロ」は**同じ本を 2 回数えた 1 つの測定**。
  S2 **外れ**: 1 日抜き jackknife の t は +2.70〜+3.68。どの 1 日を抜いても生き残る。
     （ただし上位 3 日 = 寄与の 44%・上位 5 日抜きで t 1.51 ＝ 集中はある）
  S3 **外れ**: ±k 日ずらした偽暦 18 本で |t|≥2 は 1 本（-4 日・偽発表日 8 日の腕）。
     構造保存の乱数暦 500 本で片側 p = **0/500**・偽暦 t の sd 0.957（＝帰無は正しく較正されている）。
  S4 **外れ**: 窓長 1h t1.38 / 2h 2.22 / 3h 2.26 / **4h 2.97** / 6h 2.73 / 8h 2.74・
     09:00-12:30 では t **3.21** ＝ 窓の形に頑健（4 時間は最良でもない）。
  S5 **自分の攻撃が死んだ**: US100 の 08:30 スプレッド拡大 ×2.41 は **非発表日でも ×2.39**（＝時間帯効果で
     CPI 固有ではない）。しかも S6 で効果は +0〜15 分に 2〜5% しか無く、**+30〜240 分（スプレッド ×1.00）に
     62〜100%** が乗る。「スプレッドが開く瞬間だから取れない」は**成立しない**。

★第3波（残った 2 本だけを詰める・事前固定）:
  W1 **私自身のバグ修正**: 第2波の符号検定 p を `2·min(n+,n−)/n` と書いた。これは p 値ではない。
     正しい二項検定と Wilcoxon 符号順位で、**日水準**（1 日 = 1 標本）の分布自由検定をやり直す。
     fat tail（上位 3 日 44%）なら平均の t は生きても順位検定は落ちるはず。
  W2 **★唯一残った本命 = 前向き再学習（walk-forward）**: 標的の設計は「符号表を在 2010-2020 で 1 回学習し、
     以後ずっとそれを使う」。第1波 R6 で、**同じ評価標本 2024+ のまま学習窓を替えると t 2.97 → 1.41** と
     1.56 振れた。ならば効果は「CPI 窓」の性質ではなく**特定の符号表**の性質かもしれない。
     年ごとに「その年より前の全データ」で符号表を再学習し、その年だけを評価する（先読み厳密ゼロ）。
     これは実際に前向きに運用できた唯一の形なので、ここで落ちれば昇格の道は閉じる。
  W3 **同定できる言明に書き直す**: CPI vs NFP は曜日サポートが交わらないので同定不能（第1波 R2）。
     同定できるのは「CPI 日 ∧ 非金 vs 非発表日 ∧ 非金」。これを walk-forward でも出す。

走る前の予測（5 本）:
  V1: 日水準の二項検定 p > 0.05（20/29 は有意でない）。
  V2: Wilcoxon 符号順位 p > 0.05（＝ 効果は大当たりの大きさで、日の一貫性では出ない）。
  V3: walk-forward 2024-26H1 の t は 2.0 未満（＝ 固定符号表の産物）。
  V4: walk-forward 2021-26H1 の t は 1.5 未満。
  V5: walk-forward でも CPI∧非金 の点推定は正（符号は残るが有意性は落ちる）。

安全: 読取り専用・既存 npz のみ・発注なし・本番非編集・執行機/ライブサーバ/MT5/プロップ非接触・
      秘密非参照・書込は AUREL_RESEARCH/{scripts,data} のみ。seed 12033。
"""
import os, time
import numpy as np
import pandas as pd
from math import erf, sqrt, comb

t0 = time.time()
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


def binom_two_sided(k, n):
    """正確二項検定（p=0.5・両側）"""
    tot = 2.0 ** n
    lo = min(k, n - k)
    tail = sum(comb(n, i) for i in range(0, lo + 1)) / tot
    return min(1.0, 2.0 * tail)


def wilcoxon_signed_rank(x):
    """正規近似（タイ補正込み）。n>=10 で十分。"""
    x = np.asarray(x, float)
    x = x[x != 0.0]
    n = len(x)
    ax = np.abs(x)
    order = np.argsort(ax, kind="mergesort")
    rk = np.empty(n, float)
    srt = ax[order]
    i = 0
    while i < n:
        j = i
        while j + 1 < n and srt[j + 1] == srt[i]:
            j += 1
        rk[order[i:j + 1]] = 0.5 * (i + j) + 1.0
        i = j + 1
    wp = float(rk[x > 0].sum())
    mu = n * (n + 1) / 4.0
    _, cnts = np.unique(ax, return_counts=True)
    tie = float(np.sum(cnts ** 3 - cnts))
    var = n * (n + 1) * (2 * n + 1) / 24.0 - tie / 48.0
    zz = (wp - mu) / sqrt(var)
    return n, wp, zz, 2 * (1 - norm_cdf(abs(zz)))


# ---------------------------------------------------------------- データ（第1/2波と同一）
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
IS = (year >= 2010) & (year <= 2020)
CUT = np.quantile(zr[valid & IS], [1 / 3, 2 / 3])
bin3 = np.full(len(r), -1, np.int64); bin3[valid] = np.digitize(zr[valid], CUT)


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
et_min = np.asarray(et.hour * 60 + et.minute, dtype=np.int64)
wd = np.asarray(et.weekday, dtype=np.int64)
dd_ = pd.DatetimeIndex(et.date).values.astype("datetime64[D]")
is_cpi = np.isin(dd_, cpi.normalize().values.astype("datetime64[D]"))
is_nfp = np.isin(dd_, nfp.normalize().values.astype("datetime64[D]"))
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
YR_ = year[tix]
labB = WINb.astype(np.int64)
IN = IS[tix]
cost_rec = COST_USD / float(np.median(close[valid & (year >= 2024)])) * 1e4

sg0F = np.sign(np.bincount(x0[IN], weights=yr[IN], minlength=27))
sgBF = np.sign(np.bincount(x0[IN] + 27 * labB[IN], weights=yr[IN], minlength=54))
DVF = (yr * sgBF[x0 + 27 * labB] - yr * sg0F[x0]) * 1e4

P("# refute_cpiwin 第3波 — 日水準の分布自由検定（自分のバグ修正）と前向き再学習")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}")
P("")

# ================================================= W1 分布自由（バグ修正）
P("## 1. W1 — 第2波の符号検定は p 値ではなかった（自己申告）。正確二項 + Wilcoxon で再検定")
P("")
P("第2波は `2·min(n+,n−)/n = 2·9/29 = 0.621` を「符号検定 p」と印字した。これは**ただの比**で検定ではない。")
P("日水準（1 日 = 1 標本・その日の平均 d）で正しくやり直す。対照は同じ年・同曜日群の非発表窓の平均を引く。")
P("")
P("| 窓 | 腕 | 日数 n | 正の日 | 二項検定 p（両側） | Wilcoxon z | Wilcoxon p | 日平均の平均 | 日平均の中央値 |")
P("|---|---|---|---|---|---|---|---|---|")
W1 = {}
for wl, wm in [("外 2021-26H1", YR_ >= 2021), ("近年 2024-26H1", YR_ >= 2024)]:
    for nm, ev, extra in [("CPI", CPI, None), ("CPI∧非金", CPI, (WD != 4)), ("NFP", NFP, None)]:
        m1 = wm & ev & WINb
        if extra is not None:
            m1 = m1 & extra
        # 対照: 同じ年の非発表窓の平均（曜日は腕に合わせる）
        ds = np.unique(day[m1])
        vals = []
        for d0 in ds:
            yy = int(YR_[m1 & (day == d0)][0])
            w_ = (WD[m1 & (day == d0)][0])
            ctl = (YR_ == yy) & (~EV) & WINb & (WD == w_)
            base = float(DVF[ctl].mean()) if ctl.sum() >= 20 else 0.0
            vals.append(float(DVF[m1 & (day == d0)].mean()) - base)
        vals = np.array(vals)
        npos = int((vals > 0).sum())
        bp = binom_two_sided(npos, len(vals))
        nn, wpv, zz, wp = wilcoxon_signed_rank(vals)
        W1[(wl, nm)] = (len(vals), npos, bp, zz, wp, vals.mean(), np.median(vals))
        P(f"| {wl} | {nm} | {len(vals)} | {npos} | **{bp:.4f}** | {zz:+.2f} | **{wp:.4f}** | "
          f"{vals.mean():+.4f} | {np.median(vals):+.4f} |")
P("")
v = W1[("近年 2024-26H1", "CPI")]
P(f"- **V1 判定**: 近年 CPI の二項検定 p = {v[2]:.4f}（{v[1]}/{v[0]} 日が正）→ "
  f"{'**的中（p > 0.05・20/29 は有意でない）**' if v[2] > 0.05 else '**外れ（二項でも有意）**'}")
P(f"- **V2 判定**: Wilcoxon p = {v[4]:.4f} → "
  f"{'**的中（順位検定では落ちる＝大当たり依存）**' if v[4] > 0.05 else '**外れ（順位検定も通る）**'}")
P(f"- 平均 {v[5]:+.4f} vs 中央値 {v[6]:+.4f} → 平均/中央値 比 "
  f"{(v[5]/v[6] if abs(v[6])>1e-9 else float('inf')):.2f}（1 から離れるほど fat tail 依存）")
P("")

# ================================================= W2 walk-forward
P("## 2. W2 — ★前向き再学習（walk-forward・先読み厳密ゼロ）")
P("")
P("年 Y の評価には「Y より前の全データ」だけで符号表 sg0/sgB を学習する。")
P("標的の設計（在 2010-2020 で 1 回学習して以後固定）との差が、効果が符号表の産物かどうかを決める。")
P("")
P("| 評価年 | 学習データ | CPI 窓 n | 差（WF） | se | t（WF） | 差（固定表） | t（固定表） |")
P("|---|---|---|---|---|---|---|---|")
DV_WF = np.full(len(tix), np.nan)
for Y in range(2014, 2027):
    TR = (YR_ < Y)
    if TR.sum() < 50000:
        continue
    sg0W = np.sign(np.bincount(x0[TR], weights=yr[TR], minlength=27))
    sgBW = np.sign(np.bincount(x0[TR] + 27 * labB[TR], weights=yr[TR], minlength=54))
    EM = (YR_ == Y)
    DV_WF[EM] = (yr[EM] * sgBW[x0[EM] + 27 * labB[EM]] - yr[EM] * sg0W[x0[EM]]) * 1e4
    m1 = EM & CPI & WINb
    m2 = EM & (~EV) & WINb
    if m1.sum() < 20 or m2.sum() < 20:
        continue
    d1, d2 = DV_WF[m1], DV_WF[m2]
    s1, s2 = clus_se(d1, day[m1]), clus_se(d2, day[m2])
    dd = d1.mean() - d2.mean(); ss = sqrt(s1 ** 2 + s2 ** 2)
    f1, f2 = DVF[m1], DVF[m2]
    fs1, fs2 = clus_se(f1, day[m1]), clus_se(f2, day[m2])
    fd = f1.mean() - f2.mean(); fss = sqrt(fs1 ** 2 + fs2 ** 2)
    P(f"| {Y} | <{Y} | {int(m1.sum())} | {dd:+.4f} | {ss:.4f} | **{dd/ss:+.2f}** | {fd:+.4f} | {fd/fss:+.2f} |")
P("")
P("### 集計（walk-forward の d を連結して 1 本の統計量に）")
P("")
P("| 評価窓 | CPI 窓 n | 日数 | 差（WF） | se | **t（WF）** | 差（固定表） | t（固定表） | WF/固定 比 |")
P("|---|---|---|---|---|---|---|---|---|")
WF = {}
for nm, wm in [("2014-2026H1", YR_ >= 2014), ("2021-26H1", YR_ >= 2021), ("2024-26H1", YR_ >= 2024),
               ("2024-26H1 ∧非金", (YR_ >= 2024) & (WD != 4))]:
    m1 = wm & CPI & WINb & np.isfinite(DV_WF)
    m2 = wm & (~EV) & WINb & np.isfinite(DV_WF)
    if m1.sum() < 20:
        continue
    d1, d2 = DV_WF[m1], DV_WF[m2]
    s1, s2 = clus_se(d1, day[m1]), clus_se(d2, day[m2])
    dd = d1.mean() - d2.mean(); ss = sqrt(s1 ** 2 + s2 ** 2)
    f1, f2 = DVF[m1], DVF[m2]
    fs1, fs2 = clus_se(f1, day[m1]), clus_se(f2, day[m2])
    fd = f1.mean() - f2.mean(); fss = sqrt(fs1 ** 2 + fs2 ** 2)
    WF[nm] = (dd, ss, dd / ss, fd, fd / fss, int(m1.sum()))
    P(f"| {nm} | {int(m1.sum())} | {int(np.unique(day[m1]).size)} | {dd:+.4f} | {ss:.4f} | "
      f"**{dd/ss:+.2f}** | {fd:+.4f} | {fd/fss:+.2f} | {dd/fd if abs(fd)>1e-9 else float('nan'):.2f} |")
P("")
w24 = WF.get("2024-26H1"); w21 = WF.get("2021-26H1")
P(f"- **V3 判定**: walk-forward 2024-26H1 の t = {w24[2]:+.2f} → "
  f"{'**的中（t < 2.0 ＝ 固定符号表の産物）**' if abs(w24[2]) < 2.0 else '**外れ（前向き再学習でも生き残る）**'}")
P(f"- **V4 判定**: walk-forward 2021-26H1 の t = {w21[2]:+.2f} → "
  f"{'**的中（t < 1.5）**' if abs(w21[2]) < 1.5 else '**外れ**'}")
nf = WF.get("2024-26H1 ∧非金")
P(f"- **V5 判定**: walk-forward の CPI∧非金 点推定 {nf[0]:+.4f} → "
  f"{'**的中（符号は正）**' if nf[0] > 0 else '**外れ（符号が消えた）**'}")
P("")

# ================================================= W3 水準とコスト門（WF）
P("## 3. W3 — walk-forward の**水準** G1 とコスト門（これが昇格の可否を決める）")
P("")
P("| 評価窓 | 腕 | n | 張率 f | G1（WF）[bp] | se | t | 門 c | G1 − c | G1 − 2c |")
P("|---|---|---|---|---|---|---|---|---|---|")
for nm, wm in [("2024-26H1", YR_ >= 2024), ("2021-26H1", YR_ >= 2021)]:
    tot = int((wm & np.isfinite(DV_WF)).sum())
    for an, m in [("CPI∧窓", wm & CPI & WINb), ("CPI∧窓∧非金", wm & CPI & WINb & (WD != 4)),
                  ("全体（参照）", wm)]:
        m = m & np.isfinite(DV_WF)
        if m.sum() < 20:
            continue
        # WF の G1 水準を再構成（DV_WF は対差なので G1 を直接作り直す）
        g1 = np.full(int(m.sum()), np.nan)
        idx = np.where(m)[0]
        for Y in np.unique(YR_[m]):
            TR = (YR_ < Y)
            sgBW = np.sign(np.bincount(x0[TR] + 27 * labB[TR], weights=yr[TR], minlength=54))
            sel = YR_[idx] == Y
            ii = idx[sel]
            g1[sel] = yr[ii] * sgBW[x0[ii] + 27 * labB[ii]] * 1e4
        se = clus_se(g1, day[idx])
        P(f"| {nm} | {an} | {len(g1)} | {100*len(g1)/tot:.2f}% | {g1.mean():+.4f} | {se:.4f} | "
          f"{g1.mean()/se:+.2f} | {cost_rec:.3f} | **{g1.mean()-cost_rec:+.4f}** | {g1.mean()-2*cost_rec:+.4f} |")
P("")
P(f"（門は近年の $0.16/中央値 = {cost_rec:.3f} bp。第2波 S5 で「窓のスプレッドは平時の ×1.01」"
  f"＝ 効果が乗る +30〜240 分は拡大していないので、この門をそのまま使うのが妥当。）")
P("")

P(f"所要 {time.time()-t0:.1f} s")
with open(os.path.join(OUT, "refute_cpiwin_walkforward.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_cpiwin_walkforward.md")
