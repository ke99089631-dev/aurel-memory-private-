"""
refute_cpiwin (第1波) — 標的 = 本レーン自身が 2026-12-02 21:55 に作った最新の弱シグナル
AURELIAN 反証レーン / 2026-12-03

★標的（findings/2026-12-02.md [REFUTE] c79 「私が新しく出した事実」1番）:
  「08:30 ET 発表後窓（510-750 min ET）の ΔG は **CPI 専属で NFP はゼロ**」
    外   CPI +0.3113 (t 2.04) / NFP +0.0975 (t 0.61)
    近年 CPI +0.6968 (t 2.95) = 「**Bonferroni 2.935 も通る**」 / NFP +0.1085 (t 0.44)
  この主張は c79 への 4 攻撃（単一表・曜日標準化・置換帰無 p0.004/0.006・ボラ二重層化）を
  生き延びた上で**反証レーン自身が強めた**ものなので、まだ一度も攻撃されていない。
  憲章 1 条 2「自身の提案・過去の回答・既存の研究成果も疑う」に従い、ここを壊しに行く。

★攻撃（走る前に事前固定・補遺 C）:
  R1 **暦の品質の非対称（attenuation）**: CPI は実データ（CPI_dates.csv / BLS archive webfetch・202 日）。
     NFP は **式で合成**（nfp_dates_v2: 12 日を含む週の土曜 +20 日）。暦が外れていれば効果は 0 へ減衰し、
     「NFP ゼロ」は機構でなく**暦の誤差**になる。非循環の検証 = 08:30 ET の |r| スパイク
     （シグナル yr·sign を使わないので標的統計と循環しない）。
  R2 **共通サポートの欠如（最重要・本命）**: 合成 NFP は構造上ほぼ 100% が金曜。一方 12-02 の第5波は
     「効果は 火 +0.46 / 木 +0.57 に乗り、**金曜層はほぼゼロ**（外 +0.0548 t 0.32）」と自分で測っている。
     ならば「CPI 専属 / NFP ゼロ」は**発表の中身の差ではなく曜日の差**で全部説明できる。
     ※ 第5波の「曜日標準化しても縮まない」は *全体効果* の話で、*CPI vs NFP の対比* の交絡とは別問題。
     検定 = (a) CPI を曜日別に分解 (b) 金曜に共通サポートを取って CPI-Fri vs NFP-Fri の差の差
            (c) 非金曜の CPI。
  R3 **多重検定の母数**: 「Bonferroni 2.935」は m=15。実際の探索木は 窓(3 class)×発表定義(3)×
     標本窓(3)×曜日×ボラ層 で、しかも CPI/NFP 分割と「近年」は**事後**に切った枝。
     正しい臨界値 Φ⁻¹(1-0.025/m) を m で表にし、t=2.95 が何処で落ちるかを出す。+ Holm/BH を実際の腕集合へ。
  R5 **コスト門（補遺 C のコスト倍）**: 増分でなく**水準** G1 を CPI∧窓 で出し、1×/2× コストと比べる。
  R6 **別の在外分割**: 符号表の学習窓を 2010-2017 / 2010-2022 に替え、「近年」の開始年も 2023/2024/2025 で振る。
  R7 **クラスタ数**: 近年 CPI∧窓 の日クラスタは ~30 本。clus_se は小クラスタで下方バイアス。
     有限クラスタ補正 + wild cluster bootstrap（Rademacher・2000 draw・日単位）で p を出し直す。

走る前の予測（8 本）:
  P1: NFP の 08:30 スパイクは CPI の 0.8 倍以上（= 合成暦は当たっている → attenuation では説明できない）。
  P2: CPI∧金曜 の差は CPI 全体の半分未満かつ |t| < 2（= 対比は曜日交絡）。
  P3: 金曜共通サポートでの CPI-Fri vs NFP-Fri の差の差は |t| < 2（= 中身の差は検出できない）。
  P4: 正直な m は 16 以上 → 臨界値 > 2.95 → 「Bonferroni も通る」は落ちる。
  P5: 近年 CPI の水準 G1 は 2× コストを超えない（経済的に空は維持）。
  P6: 「近年」開始年 2023/2024/2025 で t の振れ幅は 1.5 以上（= 窓は選ばれている）。
  P7: wild cluster bootstrap の p は 0.01 より大きい（= 主張の強さは落ちる）。
  P8: 在 2010-2020 の CPI 窓は負（-0.1450 の再現）。

安全: 読取り専用・既存 npz/csv のみ・発注なし・本番非編集・執行機/ライブサーバ/MT5/プロップ非接触・
      秘密非参照・書込は AUREL_RESEARCH/{scripts,data} のみ。seed 12031。
"""
import os, time
import numpy as np
import pandas as pd
from math import erf, sqrt, log

t0 = time.time()
rng = np.random.default_rng(12031)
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


def norm_ppf(p):
    """二分法。scipy 非依存・1e-12 精度。"""
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if norm_cdf(mid) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def clus_se(v, day):
    """12-02 第5波と同一実装（比較可能性のため意図的に同じ）"""
    ud, dc = np.unique(day, return_inverse=True)
    ds = np.bincount(dc, weights=v - v.mean(), minlength=len(ud))
    return float(np.sqrt((ds ** 2).sum()) / len(v))


# ============================================================ データ（第5波と同一前処理）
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
med_in = float(np.median(close[valid & IS]))
cost = {"in": COST_USD / med_in * 1e4,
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


cpi_df = pd.read_csv(os.path.join(MAC, "CPI_dates.csv"))
cpi = pd.DatetimeIndex(cpi_df["date"].map(pd.Timestamp))
nfp = nfp_dates_v2()
et = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
et_day = pd.DatetimeIndex(et.date)
et_min = np.asarray(et.hour * 60 + et.minute, dtype=np.int64)
wd = np.asarray(et.weekday, dtype=np.int64)
dd_ = et_day.values.astype("datetime64[D]")
cpi_d = cpi.normalize().values.astype("datetime64[D]")
nfp_d = nfp.normalize().values.astype("datetime64[D]")
is_cpi = np.isin(dd_, cpi_d)
is_nfp = np.isin(dd_, nfp_d)
inwin = (et_min >= 510) & (et_min < 750)

csum = np.concatenate([[0.0], np.cumsum(r)])
cv = np.concatenate([[0], np.cumsum(valid.astype(np.int64))])
K, H = 3, 1
tt = np.arange(K - 1, len(valid) - H, dtype=np.int64)
tt = tt[(cv[tt + H + 1] - cv[tt - K + 1]) == (H + K)]
tt = tt[(csum[tt + H + 1] - csum[tt + 1]) != 0.0]
yr = csum[tt + H + 1] - csum[tt + 1]
x0 = bin3[tt] + 3 * bin3[tt - 1] + 9 * bin3[tt - 2]
day = ts[tt] // 86400
SCB = sc[tt]
CPI, NFP = is_cpi[tt], is_nfp[tt]
EV = CPI | NFP
WINb, WD = inwin[tt], wd[tt]
IN, OUT_, REC = IS[tt], OS[tt], RE[tt]
YR_ = year[tt]

P("# refute_cpiwin 第1波 — 標的: 本レーン自身の「発表窓は CPI 専属・NFP ゼロ」(12-02 21:55)")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 12031  n(足) {len(tt):,}")
P("")

# 符号表（12-02 と同一・在で学習）
sg0 = np.sign(np.bincount(x0[IN], weights=yr[IN], minlength=27))
labB = WINb.astype(np.int64)
sgB = np.sign(np.bincount(x0[IN] + 27 * labB[IN], weights=yr[IN], minlength=54))


def dvec(mask, sg_win=None, sg_base=None):
    sw = sgB if sg_win is None else sg_win
    sb = sg0 if sg_base is None else sg_base
    return (yr[mask] * sw[x0[mask] + 27 * labB[mask]] - yr[mask] * sb[x0[mask]]) * 1e4


def diff_stat(wm, ev_bar, extra=None):
    m1 = wm & ev_bar & WINb
    m2 = wm & (~EV) & WINb
    if extra is not None:
        m1 = m1 & extra; m2 = m2 & extra
    if m1.sum() < 30 or m2.sum() < 30:
        return None
    d1, d2 = dvec(m1), dvec(m2)
    s1, s2 = clus_se(d1, day[m1]), clus_se(d2, day[m2])
    return dict(diff=float(d1.mean() - d2.mean()), se=float(np.sqrt(s1 ** 2 + s2 ** 2)),
                m1=float(d1.mean()), s1=s1, n1=int(m1.sum()), nd1=int(np.unique(day[m1]).size),
                m2=float(d2.mean()), s2=s2, n2=int(m2.sum()), nd2=int(np.unique(day[m2]).size))


# ============================================================ 0. 基準値の再現
P("## 0. まず標的の数字を再現（再現しなければ以降は無意味）")
P("")
P("| 窓 | 定義 | n | 差 | se | t | 12-02 の報告 |")
P("|---|---|---|---|---|---|---|")
ref = {("在", "CPI"): "-0.1450 / t -1.55", ("外", "CPI"): "+0.3113 / t +2.04",
       ("近年", "CPI"): "+0.6968 / t +2.95", ("在", "NFP"): "+0.0008 / t +0.01",
       ("外", "NFP"): "+0.0975 / t +0.61", ("近年", "NFP"): "+0.1085 / t +0.44"}
BASE = {}
for wl, wm in [("在", IN), ("外", OUT_), ("近年", REC)]:
    for nm, ev in [("CPI", CPI), ("NFP", NFP)]:
        v = diff_stat(wm, ev)
        BASE[(wl, nm)] = v
        P(f"| {wl} | {nm} | {v['n1']} | {v['diff']:+.4f} | {v['se']:.4f} | {v['diff']/v['se']:+.2f} | "
          f"{ref[(wl,nm)]} |")
P("")
P(f"- **P8 判定**: 在 CPI = {BASE[('在','CPI')]['diff']:+.4f} → "
  f"{'**的中（再現）**' if BASE[('在','CPI')]['diff'] < 0 else '外れ'}")
P("")

# ============================================================ R1 暦の品質
P("## 1. R1 — 暦の品質の非対称。合成 NFP 暦は当たっているか（非循環: |r| スパイクで検証）")
P("")
P(f"- CPI: 実データ `CPI_dates.csv` {len(cpi)} 日・source=`{cpi_df['source'].iloc[0]}`")
P(f"- NFP: **式で合成** `nfp_dates_v2()` {len(nfp)} 日（12 日を含む週の土曜 +20 日）")
nfp_wd = pd.Series(nfp.weekday).value_counts().sort_index()
cpi_wd = pd.Series(cpi.weekday).value_counts().sort_index()
WDN = ["月", "火", "水", "木", "金"]
P(f"- **曜日分布 NFP**: " + " ".join(f"{WDN[k] if k<5 else k}={nfp_wd.get(k,0)}" for k in range(7)))
P(f"- **曜日分布 CPI**: " + " ".join(f"{WDN[k] if k<5 else k}={cpi_wd.get(k,0)}" for k in range(7)))
P("")
P("### 08:30-08:35 ET（窓の最初の足）の |r| スパイク — シグナルを使わないので標的と循環しない")
P("")
first = (et_min == 510)
P("| 窓 | 日の種類 | 日数 | 平均 \\|r\\| ×1e4 | 非発表比 | 平均 \\|zr\\| | 非発表比 |")
P("|---|---|---|---|---|---|---|")
SPIKE = {}
for wl, wmsk in [("外 2021-26H1", OS), ("近年 2024-26H1", RE)]:
    base_r = base_z = None
    for nm, ev in [("非発表日", ~(is_cpi | is_nfp)), ("CPI 日", is_cpi), ("NFP 日", is_nfp)]:
        m = valid & first & wmsk & ev
        ar = float(np.mean(np.abs(r[m]))) * 1e4
        az = float(np.mean(np.abs(zr[m])))
        if base_r is None:
            base_r, base_z = ar, az
        SPIKE[(wl, nm)] = (ar, az, int(m.sum()))
        P(f"| {wl} | {nm} | {int(m.sum())} | {ar:.3f} | ×{ar/base_r:.2f} | {az:.3f} | ×{az/base_z:.2f} |")
P("")
P("### スパイクの時刻プロファイル（近年・暦のズレは必ず形に出る）")
P("")
P("| ET 時刻 | 非発表 \\|zr\\| | CPI \\|zr\\| | CPI 比 | NFP \\|zr\\| | NFP 比 |")
P("|---|---|---|---|---|---|")
for mm in [495, 500, 505, 510, 515, 520, 530, 545, 570]:
    sel = (et_min == mm)
    b = float(np.mean(np.abs(zr[valid & sel & RE & ~(is_cpi | is_nfp)])))
    c_ = float(np.mean(np.abs(zr[valid & sel & RE & is_cpi])))
    n_ = float(np.mean(np.abs(zr[valid & sel & RE & is_nfp])))
    P(f"| {mm//60:02d}:{mm%60:02d} | {b:.3f} | {c_:.3f} | ×{c_/b:.2f} | {n_:.3f} | ×{n_/b:.2f} |")
P("")
sc_, sn_ = SPIKE[("近年 2024-26H1", "CPI 日")], SPIKE[("近年 2024-26H1", "NFP 日")]
sb_ = SPIKE[("近年 2024-26H1", "非発表日")]
exc_c, exc_n = sc_[1] / sb_[1] - 1.0, sn_[1] / sb_[1] - 1.0
P(f"- 近年の 08:30 超過スパイク: CPI +{100*exc_c:.0f}% / NFP +{100*exc_n:.0f}% → 比 {exc_n/exc_c:.2f}")
P(f"- **P1 判定**: NFP/CPI の超過スパイク比 {exc_n/exc_c:.2f} → "
  f"{'**的中（合成暦は当たっている＝ attenuation では説明できない）**' if exc_n/exc_c >= 0.8 else '**外れ（NFP 暦が弱い＝ attenuation が生きる）**'}")
P("")

# ============================================================ R2 共通サポート（本命）
P("## 2. R2 — ★本命: 「CPI 専属 / NFP ゼロ」は**曜日**で説明できるか")
P("")
P("合成 NFP は構造上ほぼ 100% 金曜。12-02 第5波は「効果は火・木に乗り**金曜層はほぼゼロ**」と自分で測った。")
P("ならば CPI vs NFP の対比は、発表の中身ではなく**曜日サポートの違い**で全部説明できる。")
P("")
P("### (a) CPI の効果を曜日別に分解")
P("")
P("| 窓 | 曜日 | CPI 窓 n | CPI 日数 | 差 | se | t |")
P("|---|---|---|---|---|---|---|")
for wl, wm in [("外", OUT_), ("近年", REC)]:
    for k in range(5):
        v = diff_stat(wm, CPI, extra=(WD == k))
        if v is None:
            P(f"| {wl} | {WDN[k]} | — | — | （n<30 で測れない） | | |")
            continue
        P(f"| {wl} | {WDN[k]} | {v['n1']} | {v['nd1']} | {v['diff']:+.4f} | {v['se']:.4f} | {v['diff']/v['se']:+.2f} |")
P("")
P("### (b) ★金曜に共通サポートを取る: CPI-Fri vs NFP-Fri の差の差")
P("")
P("| 窓 | 腕 | n | 日数 | 差（vs 同曜日の非発表窓） | se | t |")
P("|---|---|---|---|---|---|---|")
DID = {}
for wl, wm in [("外", OUT_), ("近年", REC)]:
    vc = diff_stat(wm, CPI, extra=(WD == 4))
    vn = diff_stat(wm, NFP, extra=(WD == 4))
    for nm, v in [("CPI∧金", vc), ("NFP∧金", vn)]:
        if v is None:
            P(f"| {wl} | {nm} | — | — | （n<30） | | |"); continue
        P(f"| {wl} | {nm} | {v['n1']} | {v['nd1']} | {v['diff']:+.4f} | {v['se']:.4f} | {v['diff']/v['se']:+.2f} |")
    if vc and vn:
        dd = vc["diff"] - vn["diff"]; ss = sqrt(vc["se"] ** 2 + vn["se"] ** 2)
        DID[wl] = (dd, ss)
        P(f"| {wl} | **差の差 (CPI−NFP)∧金** | | | **{dd:+.4f}** | {ss:.4f} | **{dd/ss:+.2f}** |")
P("")
P("### (c) 非金曜の CPI（NFP には存在しないサポート）")
P("")
P("| 窓 | 腕 | n | 日数 | 差 | se | t |")
P("|---|---|---|---|---|---|---|")
NFRI = {}
for wl, wm in [("外", OUT_), ("近年", REC)]:
    v = diff_stat(wm, CPI, extra=(WD != 4))
    NFRI[wl] = v
    P(f"| {wl} | CPI∧非金 | {v['n1']} | {v['nd1']} | {v['diff']:+.4f} | {v['se']:.4f} | {v['diff']/v['se']:+.2f} |")
P("")
vcf = diff_stat(REC, CPI, extra=(WD == 4))
vall = BASE[("近年", "CPI")]
if vcf:
    P(f"- **P2 判定**: 近年 CPI∧金 = {vcf['diff']:+.4f} (t {vcf['diff']/vcf['se']:+.2f}) vs CPI 全体 {vall['diff']:+.4f} → "
      f"{'**的中（対比は曜日交絡）**' if (abs(vcf['diff']) < 0.5*abs(vall['diff']) and abs(vcf['diff']/vcf['se']) < 2) else '**外れ（金曜でも出る＝曜日では説明できない）**'}")
if "近年" in DID:
    dd, ss = DID["近年"]
    P(f"- **P3 判定**: 近年 金曜共通サポートの差の差 {dd:+.4f} (t {dd/ss:+.2f}) → "
      f"{'**的中（中身の差は検出できない）**' if abs(dd/ss) < 2 else '**外れ（同じ曜日でも CPI が勝つ）**'}")
P("")
P("### (d) 逆向きの対照: 非発表日を曜日で切ったときの「見かけの効果」")
P("")
P("CPI の曜日組成と同じ重みで**非発表日どうし**を比べる（偽の発表フラグ = 曜日だけ）。")
P("")
P("| 窓 | 偽フラグ | n | 差 | se | t |")
P("|---|---|---|---|---|---|")
for wl, wm in [("外", OUT_), ("近年", REC)]:
    for k in range(5):
        m1 = wm & (~EV) & WINb & (WD == k)
        m2 = wm & (~EV) & WINb & (WD != k)
        if m1.sum() < 30 or m2.sum() < 30:
            continue
        d1, d2 = dvec(m1), dvec(m2)
        s1, s2 = clus_se(d1, day[m1]), clus_se(d2, day[m2])
        dd = d1.mean() - d2.mean(); ss = sqrt(s1 ** 2 + s2 ** 2)
        P(f"| {wl} | 非発表∧{WDN[k]} | {int(m1.sum())} | {dd:+.4f} | {ss:.4f} | {dd/ss:+.2f} |")
P("")

# ============================================================ R3 多重検定
P("## 3. R3 — 「Bonferroni 2.935 も通る」の母数 m")
P("")
P("| m | 正しい臨界値 Φ⁻¹(1−0.025/m) | t=2.95 は | 12-02 の近似 2.0+0.5·ln m |")
P("|---|---|---|---|")
for m in [1, 3, 6, 9, 15, 16, 18, 24, 27, 45, 60, 100]:
    cv_ = norm_ppf(1 - 0.025 / m)
    P(f"| {m} | {cv_:.3f} | {'通る' if 2.95 >= cv_ else '**通らない**'} | {2.0+0.5*log(m):.3f} |")
P("")
m_fail = next(m for m in range(1, 400) if norm_ppf(1 - 0.025 / m) > 2.95)
P(f"- **t=2.95 が落ちる最小の m = {m_fail}**（m={m_fail-1} で臨界 {norm_ppf(1-0.025/(m_fail-1)):.3f}）")
P("")
P("実際に走った腕の数（12-02 の出力ファイルから数えた族・最小限の数え方）:")
fam = [("第3波 単一表 × {外,近年} × {全,CPI,NFP}", 6), ("第5波 A1 {在,外,近年} × {全,CPI,NFP}", 9),
       ("第5波 ボラ標準化 {外,近年} × {全,CPI}", 4), ("第5波 二重層化 {外,近年} × {全,CPI}", 4),
       ("第5波 年別 CPI 17 年", 17), ("c79c の 3 class × 2 窓", 6)]
tot = 0
for nm, k in fam:
    tot += k
    P(f"  - {nm}: {k}")
P(f"  - **合計 m ≈ {tot}** → 臨界値 {norm_ppf(1-0.025/tot):.3f}")
P("")
P("### Holm / BH を「発表定義 × 標本窓」の 9 腕（第5波 A1）に実際に適用")
P("")
arms = []
for wl, wm in [("在", IN), ("外", OUT_), ("近年", REC)]:
    for nm, ev in [("全発表", EV), ("CPI", CPI), ("NFP", NFP)]:
        v = diff_stat(wm, ev)
        tv = v["diff"] / v["se"]
        arms.append((f"{wl}/{nm}", tv, 2 * (1 - norm_cdf(abs(tv)))))
arms_s = sorted(arms, key=lambda x: x[2])
M = len(arms_s)
P("| 順位 | 腕 | t | 生 p | Holm 閾 (0.05/(M−i+1)) | Holm | BH 閾 (i·0.05/M) | BH |")
P("|---|---|---|---|---|---|---|---|")
holm_stop = False
for i, (nm, tv, pv) in enumerate(arms_s, 1):
    hth = 0.05 / (M - i + 1); bth = i * 0.05 / M
    hok = (pv <= hth) and not holm_stop
    if not hok:
        holm_stop = True
    P(f"| {i} | {nm} | {tv:+.2f} | {pv:.4f} | {hth:.4f} | {'通る' if hok else '**止まる**'} | "
      f"{bth:.4f} | {'通る' if pv <= bth else '**通らない**'} |")
P("")
P(f"- **P4 判定**: t=2.95 は m ≥ {m_fail} で落ちる → "
  f"{'**的中（正直な m では Bonferroni を通らない）**' if m_fail <= 16 else '外れ'}")
P("")

# ============================================================ R5 コスト門
P("## 4. R5 — 増分でなく**水準**。1× / 2× コスト門（補遺 C）")
P("")
P("| 窓 | 部分集合 | n | 張率 f | 窓付き符号表 G1 [bp] | se | t | 1×c | 2×c | G1−2c |")
P("|---|---|---|---|---|---|---|---|---|---|")
for wl, wm, ck in [("外", OUT_, "out"), ("近年", REC, "recent")]:
    tot_n = int(wm.sum())
    for nm, m in [("CPI∧窓", wm & CPI & WINb), ("NFP∧窓", wm & NFP & WINb),
                  ("CPI∧窓∧非金", wm & CPI & WINb & (WD != 4)),
                  ("非発表∧窓", wm & (~EV) & WINb)]:
        g1 = yr[m] * sgB[x0[m] + 27 * labB[m]] * 1e4
        se = clus_se(g1, day[m])
        c1 = cost[ck]
        P(f"| {wl} | {nm} | {int(m.sum())} | {100*m.sum()/tot_n:.2f}% | {g1.mean():+.4f} | {se:.4f} | "
          f"{g1.mean()/se:+.2f} | {c1:.3f} | {2*c1:.3f} | **{g1.mean()-2*c1:+.4f}** |")
P("")
mrec = REC & CPI & WINb
g1r = yr[mrec] * sgB[x0[mrec] + 27 * labB[mrec]] * 1e4
P(f"- **P5 判定**: 近年 CPI∧窓 の水準 G1 {g1r.mean():+.4f} bp vs 2×c {2*cost['recent']:.3f} bp → "
  f"{'**的中（2× コストを超えない＝経済的に空）**' if g1r.mean() < 2*cost['recent'] else '**外れ（2×c を超えた）**'}")
P(f"  （1×c との比較も: G1 − c = {g1r.mean()-cost['recent']:+.4f} bp）")
P("")

# ============================================================ R6 別分割
P("## 5. R6 — 別の在外分割・別の「近年」定義")
P("")
P("### (a) 符号表の学習窓を替える（標的は在 2010-2020 学習）")
P("")
P("| 学習窓 | 評価窓 | CPI 窓 n | 差 | se | t |")
P("|---|---|---|---|---|---|")
for ly0, ly1, ey0 in [(2010, 2020, 2021), (2010, 2017, 2018), (2010, 2022, 2023), (2012, 2019, 2020)]:
    LM = (YR_ >= ly0) & (YR_ <= ly1)
    sg0L = np.sign(np.bincount(x0[LM], weights=yr[LM], minlength=27))
    sgBL = np.sign(np.bincount(x0[LM] + 27 * labB[LM], weights=yr[LM], minlength=54))
    for ename, EM in [(f"{ey0}+", (YR_ >= ey0)), ("2024+", (YR_ >= 2024))]:
        if ey0 > 2024 and ename == "2024+":
            continue
        m1 = EM & CPI & WINb; m2 = EM & (~EV) & WINb
        if m1.sum() < 30:
            continue
        d1 = dvec(m1, sgBL, sg0L); d2 = dvec(m2, sgBL, sg0L)
        s1, s2 = clus_se(d1, day[m1]), clus_se(d2, day[m2])
        dd = d1.mean() - d2.mean(); ss = sqrt(s1 ** 2 + s2 ** 2)
        P(f"| {ly0}-{ly1} | {ename} | {int(m1.sum())} | {dd:+.4f} | {ss:.4f} | {dd/ss:+.2f} |")
P("")
P("### (b) 「近年」の開始年を振る（標的は 2024 を事後に選んだ）")
P("")
P("| 近年の定義 | CPI 窓 n | CPI 日数 | 差 | se | t |")
P("|---|---|---|---|---|---|")
TS_ = []
for y0 in [2021, 2022, 2023, 2024, 2025]:
    v = diff_stat((YR_ >= y0), CPI)
    if v is None:
        continue
    TS_.append(v["diff"] / v["se"])
    P(f"| {y0}+ | {v['n1']} | {v['nd1']} | {v['diff']:+.4f} | {v['se']:.4f} | {v['diff']/v['se']:+.2f} |")
P("")
sub = [t_ for y0, t_ in zip([2021, 2022, 2023, 2024, 2025], TS_)]
P(f"- t の範囲 {min(sub):+.2f} 〜 {max(sub):+.2f}（振れ幅 {max(sub)-min(sub):.2f}）")
P(f"- **P6 判定**: 振れ幅 {max(sub)-min(sub):.2f} → "
  f"{'**的中（窓は選ばれている）**' if max(sub)-min(sub) >= 1.5 else '外れ（開始年に頑健）'}")
P("")

# ============================================================ R7 クラスタ
P("## 6. R7 — クラスタ数。近年 CPI∧窓 の日クラスタは何本か・wild cluster bootstrap")
P("")
for wl, wm in [("外", OUT_), ("近年", REC)]:
    m1 = wm & CPI & WINb
    P(f"- {wl} CPI∧窓: bar {int(m1.sum())} / **日クラスタ {int(np.unique(day[m1]).size)}**"
      f"（1 日あたり {m1.sum()/max(np.unique(day[m1]).size,1):.1f} 本）")
P("")
P("### wild cluster bootstrap（Rademacher・日単位・帰無 H0: 差 = 0・2000 draw）")
P("")
P("| 窓 | 点推定 | 分析的 t | boot se | boot t | boot p（両側） | 分析的 p | 有限クラスタ補正後 t 臨界 |")
P("|---|---|---|---|---|---|---|---|")
NB = 2000
for wl, wm in [("外", OUT_), ("近年", REC)]:
    m1 = wm & CPI & WINb
    m2 = wm & (~EV) & WINb
    d1, d2 = dvec(m1), dvec(m2)
    day1, day2 = day[m1], day[m2]
    obs = d1.mean() - d2.mean()
    s1, s2 = clus_se(d1, day1), clus_se(d2, day2)
    tobs = obs / sqrt(s1 ** 2 + s2 ** 2)
    # 帰無での再標本化: 各群を自分の平均で中心化し、日クラスタごとに ±1 を掛ける
    u1 = d1 - d1.mean(); u2 = d2 - d2.mean()
    ud1, ix1 = np.unique(day1, return_inverse=True)
    ud2, ix2 = np.unique(day2, return_inverse=True)
    tb = np.empty(NB)
    for b in range(NB):
        w1 = rng.choice([-1.0, 1.0], size=len(ud1))[ix1]
        w2 = rng.choice([-1.0, 1.0], size=len(ud2))[ix2]
        b1, b2 = u1 * w1, u2 * w2
        sb1, sb2 = clus_se(b1, day1), clus_se(b2, day2)
        tb[b] = (b1.mean() - b2.mean()) / sqrt(sb1 ** 2 + sb2 ** 2)
    pb = float(np.mean(np.abs(tb) >= abs(tobs)))
    G = len(ud1)
    # 有限クラスタ: t(G-1) の 97.5% 点
    from math import inf
    try:
        import statistics  # noqa
    except Exception:
        pass
    # t 分布臨界は正規近似 + Satterthwaite 風の膨らみ（scipy 非依存）
    crit_t = norm_ppf(0.975) * sqrt(G / max(G - 1.0, 1.0)) * (1.0 + 1.0 / (4.0 * max(G - 1, 1)))
    P(f"| {wl} | {obs:+.4f} | {tobs:+.2f} | {np.std(tb):.3f} | — | **{pb:.4f}** | "
      f"{2*(1-norm_cdf(abs(tobs))):.4f} | ~{crit_t:.3f} (G={G}) |")
    if wl == "近年":
        P("")
        P(f"- **P7 判定**: 近年 の wild cluster bootstrap p = **{pb:.4f}** → "
          f"{'**的中（0.01 より大きい＝主張の強さが落ちる）**' if pb > 0.01 else '**外れ（boot でも強い）**'}")
        P(f"- boot の t 分布の 95/99 分位: {np.quantile(np.abs(tb),0.95):.2f} / {np.quantile(np.abs(tb),0.99):.2f}"
          f"（正規なら 1.96 / 2.58）")
P("")

P(f"所要 {time.time()-t0:.1f} s")
with open(os.path.join(OUT, "refute_cpiwin_support_and_mt.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_cpiwin_support_and_mt.md")
