"""
c79 — 【深化/探索】H78-1: 自己パターン以外（他資産・ボラ状態・暦）を足したとき、
      金 M5 の「方向情報の天井」はコスト門を超えるか（条件付き相互情報量の増分 ΔI と 真 OOS の ΔG）
AURELIAN 研究レーン cycle79 / 2026-12-02

========================= 事前固定（憲章 5 条・走る前に宣言）=========================
動機（なぜこれを選ぶか）:
  backlog 末尾の配分行 = 「次サイクルは深化。深化側の筆頭（K=64 双子キャッシュ）は
  AUREL 本体のオフライン構築待ち → 実務上の筆頭は **H78-1**（道具が既にある・既存 npz・1〜2 分）」。
  c78 は「自己パターン → 方向」の族を情報理論の天井で閉じようとした。反証レーン 12-02 15:52 は
  主セルを survived としたが、**per-bar と per-bet を分けていない**（候補 179）と
  **同値性の検出力を事前固定していない**（実験 B）を指摘した。
  H78-1 は「X に **非自己** の説明変数（他資産 US500・ボラ状態 GVZ・暦 NFP/CPI/FOMC）を足しても
  天井は 0.04 bp 級を超えないか」。c20/c67 は市場間を**線形相関と裾**で閉じたが、
  **条件付き方向情報**では閉じていない（別の族）。

現象（仮説 H79）:
  Y = 次 1 本の符号。X0 = 自己パターン（k=3・B=3・S=27、c78 主セルと同一）。
  Z = 非自己の状態（下記 3 族）。I(X0,Z ; Y) − I(X0 ; Y) = ΔI > 0 であり、
  かつ **真 OOS の ΔG がコスト門 c を埋める向きに効く**。
対立（帰無 H0・補遺 D の既定）: ΔI は状態数増加の有限標本バイアス（巡回シフト帰無の中心）で説明でき、
  真 OOS の ΔG は「Z を日単位で入れ替えた機械的対照」と区別できない（＝非自己の次元は閉じる）。

Z の 3 族（すべて厳密に過去・先読みゼロ）:
  Z_S 他資産 = 同一 ts の US500 M5 リターンの在固定三分位（4 水準: 0=stale/非配信, 1=down, 2=mid, 3=up）
       ※ US500 の足 t は XAU の足 t と**同時刻に終わる** → y（t+1）に対しては厳密に過去。
  Z_V ボラ状態 = GVZCLS（CBOE 金 IV）の在固定三分位（3 水準）。**暦日 −1 日以前の最終観測のみ**（保守的な既知時刻）。
  Z_C 暦 = 4 水準: 0=該当なし / 1=08:30 ET 発表日（NFP∪CPI）の 08:00–08:30 ET / 2=同 08:30–12:30 ET /
       3=FOMC 声明日の 14:00–18:00 ET。暦は全部**事前に分かる**ので条件づけとして正当。
  Z_ALL = Z_S × Z_V × Z_C（S = 27×4×3×4 = 1296）。副: Z のみ（自己なし・S=48）。

主統計（事前・1 つに固定）:
  (1) ΔI = I(X1;Y) − I(X0;Y) [bit]、帰無 = **巡回シフト サロゲート**（Y を roll・候補 178）
      → z(ΔI) は「状態数が増えた分の機械的増加」を中心にして測る。
  (2) ★真 OOS ΔG: 符号表 sign(E[r|x]) を **在 2010-2020 だけ**で固定 → 外 2021-2026H1 に当てる。
      対差 d_i = r_i·(sign1[x1_i] − sign0[x0_i])·1e4 [bp] の平均（**対標本**）・建玉 UTC 日クラスタ se。
  (3) ★ΔG の帰無は 0 でない（c70b/c74 の教訓）: **Z を 1 日の整数倍だけ巡回シフト**した機械的対照
      （完全格子 1728576 = 288×6002 なので 288 の倍数の roll は**時刻帯構造を完全保存**し、
       日と日の対応だけを壊す）を 20 draw → ΔG_mech の中心と sd を主結果と並べる。
  (4) ★per-bar と per-bet を分ける（候補 179）: 在の状態別 |t|（日クラスタ）≥ θ ∈ {2,3,4} の状態だけに
      賭ける腕を事前固定し、外の per-bet G・張率 f・95% 上限 ÷ c を印字。

主セル（1 つに固定）: XAU・h=1・X0 = k3B3・Z = **Z_S**（他資産＝c20/c67 が線形で閉じた次元を方向情報で測る）・
  窓 = 在 2010-2020 推定 → 外 2021-2026H1 判定。

合否（事前・走る前に固定）:
  - 経済的 PASS = いずれかの**事前固定した腕**で「外の per-bet G の 95% **下限** > c」。
  - 統計的 PASS = 在 z(ΔI) ≥ 3 ∧ 外 z(ΔI) ≥ 3 ∧ 外 ΔG > ΔG_mech の +2sd。
  - ★同値性（族の閉鎖）＝ 事前固定 **Δ_equiv = 0.10 bp**（外のコスト門 0.806 bp の 12.4%）:
      外 ΔG の 95% 上限 < Δ_equiv ∧ f ≥ 1% の全腕で per-bet G の 95% 上限 < c
      → 「非自己の次元（他資産・ボラ・暦）は per-bar でも per-bet でも門を埋めない」と述べる。
      これが満たせないときは **inconclusive（検出力不足）**と述べ、null と言わない。
  - 多重検定: 腕は 5 本（Z_S/Z_V/Z_C/Z_ALL/Z のみ）× θ 3 本 → 族内 max|t| と Bonferroni 臨界を印字。

★走る前に印字する「到達可能域」（候補 164/167/170/150 の遵守）:
  - 外の ΔG の se（対差の日クラスタ）→ MDE(80%) = 2.80·se。これが Δ_equiv = 0.10 bp より
    大きければ **同値性の主張は走る前から不可能**（＝候補 158 の型）→ その場合は「上限値」を成果にする。
  - 門を埋めるのに必要な ΔG_req = c − G_self(外) ≈ 0.806 − 0.037 = 0.769 bp。
    ΔG_req / MDE を印字（候補 150: 維持仮説の予測効果 ÷ MDE）。

反証条件（事前）:
  - ★陽性対照（注入）: Z に依存する方向ドリフト δ = 0.25·c を注入（Z の偶奇で符号）。
    ΔI・ΔG の両方で検出できなければ **推定器の失敗として全結果を破棄**。
    （自己パターンに注入しても ΔG は動かないので、これは「非自己を拾う力」の直接の検定）
  - 希釈: per-bar の天井は濃縮した優位を否定しない → (4) の per-bet を必ず印字。
  - 補遺 D2: 一括でなく 在/外/近年（2024-2026H1）を別々に印字。優位の大きさは近年窓で述べる。

衛生（§1/§6/§6b より）:
  - XAU/US500 とも **bid のみ**・完全 5 分格子（閉場は前値埋め）→ 「ts 差 300 ∧ r≠0」の連鎖のみ（c78 と同一）。
  - US500 の夜間配信は **2014 年から**（§6b c22）→ Z_S の「stale」水準は 2010-13 に偏る（印字する）。
  - GVZ は**日次終値**（16:15 ET）→ 暦日 −1 日以前の最終観測のみ使う（look-ahead を 1 日以上の余裕で排除）。
  - 暦: NFP = BLS 規則 v2（c24）・CPI = bls アーカイブ実公表日（c44・203 日）・FOMC = 声明日（c42・155 日）。
  - M5 scan 無し・MT5 無し・外部通信無し・発注無し。既存 npz/csv のみ。seed 79。
"""
import os, time
import numpy as np
import pandas as pd

t_start = time.time()
np.random.seed(79)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
MAC = os.path.join(OUT, "macro")
LN2 = np.log(2.0)
COST_USD = 0.16
NY = "America/New_York"
DELTA_EQUIV = 0.10   # bp（事前固定）
LINES = []


def P(s=""):
    print(s)
    LINES.append(s)


def load_npz(name):
    z = np.load(os.path.join(MAC, name))
    return z["ts"].astype(np.int64), z["close"].astype(np.float64)


def prep(ts, close):
    lc = np.log(close)
    r = np.zeros(len(lc))
    r[1:] = np.diff(lc)
    contig = np.zeros(len(ts), bool)
    contig[1:] = (np.diff(ts) == 300)
    return r, contig & (r != 0.0)


def causal_scale(r, valid, halflife=288.0):
    a = 1.0 - np.exp(-LN2 / halflife)
    absr = np.abs(r)
    s = np.empty(len(r))
    cur = np.nan
    for i in range(len(r)):
        s[i] = cur
        if valid[i]:
            cur = absr[i] if not np.isfinite(cur) else cur + a * (absr[i] - cur)
    return s


def mi_bits(xi, y, S):
    n = len(y)
    cnt = np.bincount(xi * 2 + y, minlength=S * 2).astype(np.float64).reshape(S, 2)
    px = cnt.sum(1) / n
    py = cnt.sum(0) / n
    p = cnt / n
    with np.errstate(divide="ignore", invalid="ignore"):
        lg = np.log(p / (px[:, None] * py[None, :])) / LN2
    lg[~np.isfinite(lg)] = 0.0
    return float((p * lg).sum())


def clus_se(v, day):
    """平均の日クラスタ se。"""
    ud, dc = np.unique(day, return_inverse=True)
    ds = np.bincount(dc, weights=v - v.mean(), minlength=len(ud))
    return float(np.sqrt((ds ** 2).sum()) / len(v))


# ---------------------------------------------------------------- XAU
P("# c79 — H78-1: 非自己（他資産・ボラ・暦）を足した方向情報の天井（ΔI と 真 OOS ΔG）")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 79  Δ_equiv = {DELTA_EQUIV:.2f} bp（事前固定）")
P("")
P("## 0. データ衛生")
ts, close = load_npz("XAU_m5_close.npz")
r, valid = prep(ts, close)
scale = causal_scale(r, valid)
zr = np.where(valid & np.isfinite(scale) & (scale > 0), r / np.where(scale > 0, scale, 1.0), np.nan)
valid = valid & np.isfinite(zr)
year = (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
IS = (year >= 2010) & (year <= 2020)
OS = (year >= 2021)
RE = (year >= 2024)
P(f"- XAU {len(ts)} 本 {np.array(ts[0]).astype('datetime64[s]')}..{np.array(ts[-1]).astype('datetime64[s]')}"
  f"・格子連続 {100*np.mean(np.diff(ts)==300):.3f}%・valid {int(valid.sum())} ({100*valid.mean():.2f}%)")
CUT = np.quantile(zr[valid & IS], [1 / 3, 2 / 3])
bin3 = np.full(len(r), -1, np.int64)
bin3[valid] = np.digitize(zr[valid], CUT)
P(f"- 在固定 三分位 切り口 z {CUT[0]:+.4f}/{CUT[1]:+.4f}（c78 と同一手順・外で再推定しない）")
med = {"in": float(np.median(close[valid & IS])), "out": float(np.median(close[valid & OS])),
       "recent": float(np.median(close[valid & RE]))}
cost_bp = {k: COST_USD / v * 1e4 for k, v in med.items()}
P(f"- コスト門 c = 0.16 USD = 在 {cost_bp['in']:.3f} / 外 {cost_bp['out']:.3f} / 近年 {cost_bp['recent']:.3f} bp")

# ---------------------------------------------------------------- Z_S : US500
ts2, close2 = load_npz("US500_m5_close.npz")
r2, valid2 = prep(ts2, close2)
scale2 = causal_scale(r2, valid2)
zr2 = np.where(valid2 & np.isfinite(scale2) & (scale2 > 0), r2 / np.where(scale2 > 0, scale2, 1.0), np.nan)
valid2 = valid2 & np.isfinite(zr2)
# ★格子が違う（US500 2012-01-01..2026-06-09・XAU 2010-01-01..2026-06-30）→ ts で突合する
IS2 = (ts2.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970 >= 2010) & \
      (ts2.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970 <= 2020)
cut2 = np.quantile(zr2[valid2 & IS2], [1 / 3, 2 / 3])
b2 = np.where(valid2, 1 + np.digitize(zr2, cut2), 0).astype(np.int64)   # 0 = stale/非配信
pos2 = np.searchsorted(ts2, ts)
hit = (pos2 < len(ts2)) & (ts2[np.clip(pos2, 0, len(ts2) - 1)] == ts)
zS = np.where(hit, b2[np.clip(pos2, 0, len(ts2) - 1)], -1).astype(np.int64)  # -1 = 被覆外（落とす）
P(f"- US500 {len(ts2)} 本 {np.array(ts2[0]).astype('datetime64[s]')}..{np.array(ts2[-1]).astype('datetime64[s]')}"
  f"・valid {int(valid2.sum())} ({100*valid2.mean():.2f}%)・切り口 {cut2[0]:+.3f}/{cut2[1]:+.3f}")
P(f"- ★格子は不一致 → ts 突合。XAU valid 本のうち US500 被覆内 {100*np.mean(zS[valid]>=0):.2f}%"
  f"（被覆外 = 2010-11 と 2026-06-10 以降 → Z_S 腕では落とす・対標本なので baseline も同じ本で測る）")
for lab, m in [("2012-13", (year >= 2012) & (year <= 2013)), ("在2010-20", IS), ("外2021-26H1", OS)]:
    mm = m & valid & (zS >= 0)
    P(f"  - Z_S stale(=0) 比率（XAU valid ∧ 被覆内）{lab}: {100*np.mean(zS[mm]==0):.1f}%（n {int(mm.sum())}）")

# ---------------------------------------------------------------- Z_V : GVZ
g = pd.read_csv(os.path.join(MAC, "GVZCLS.csv"))
g["d"] = pd.to_datetime(g["observation_date"])
g = g[np.isfinite(pd.to_numeric(g["GVZCLS"], errors="coerce"))]
gd = (g["d"] - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1)
gd = np.asarray(gd, dtype=np.int64)
gv = np.asarray(pd.to_numeric(g["GVZCLS"]), dtype=np.float64)
bar_day = ts // 86400
pos = np.searchsorted(gd, bar_day - 1, side="right") - 1   # 暦日 −1 日以前の最終観測（保守）
gvz_bar = np.where(pos >= 0, gv[np.clip(pos, 0, len(gv) - 1)], np.nan)
lag_days = np.where(pos >= 0, bar_day - gd[np.clip(pos, 0, len(gv) - 1)], np.nan)
qv = np.nanquantile(gvz_bar[valid & IS], [1 / 3, 2 / 3])
zV = np.where(np.isfinite(gvz_bar), np.digitize(gvz_bar, qv), -1).astype(np.int64)
P(f"- GVZ {len(gv)} 日 {g['d'].iloc[0].date()}..{g['d'].iloc[-1].date()}・在固定三分位 {qv[0]:.2f}/{qv[1]:.2f}"
  f"・既知遅れ 中央値 {np.nanmedian(lag_days[valid]):.0f} 日（最小 {np.nanmin(lag_days[valid]):.0f}）"
  f"・欠損 valid 内 {int((zV[valid]<0).sum())}")

# ---------------------------------------------------------------- Z_C : calendar
def nfp_dates_v2(y0=2009, y1=2026):
    out = []
    for y in range(y0, y1 + 1):
        for mth in range(1, 13):
            d12 = pd.Timestamp(year=y, month=mth, day=12)
            sat = d12 + pd.Timedelta(days=(5 - d12.weekday()) % 7)
            rel = sat + pd.Timedelta(days=20)
            if rel.month == 1 and rel.day == 1:
                rel += pd.Timedelta(days=7)
            if rel.month == 7 and rel.day == 4:
                rel -= pd.Timedelta(days=1)
            out.append(rel)
    return pd.DatetimeIndex(out)

cpi = pd.DatetimeIndex(pd.read_csv(os.path.join(MAC, "CPI_dates.csv"))["date"].map(pd.Timestamp))
fom = pd.read_csv(os.path.join(MAC, "FOMC_dates.csv"))
fom = pd.DatetimeIndex(fom.loc[fom["scheduled"] == 1, "date"].map(pd.Timestamp))
nfp = nfp_dates_v2()
et = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
et_day = pd.DatetimeIndex(et.date)
et_min = np.asarray(et.hour * 60 + et.minute, dtype=np.int64)
d830 = pd.DatetimeIndex(sorted(set(nfp.normalize()) | set(cpi.normalize())))
is830 = np.isin(et_day.values.astype("datetime64[D]"), d830.values.astype("datetime64[D]"))
isfom = np.isin(et_day.values.astype("datetime64[D]"), fom.normalize().values.astype("datetime64[D]"))
zC = np.zeros(len(r), np.int64)
zC[is830 & (et_min >= 480) & (et_min < 510)] = 1     # 08:00-08:30 ET pre
zC[is830 & (et_min >= 510) & (et_min < 750)] = 2     # 08:30-12:30 ET post
zC[isfom & (et_min >= 840) & (et_min < 1080)] = 3    # 14:00-18:00 ET post
P(f"- 暦: NFP {int(((nfp>=pd.Timestamp('2010-01-01'))&(nfp<=pd.Timestamp('2026-06-30'))).sum())}"
  f"・CPI {len(cpi)}・FOMC(scheduled) {len(fom)}・08:30 日 {len(d830)}")
for lab, m in [("在", IS), ("外", OS)]:
    mm = m & valid
    tot = mm.sum()
    P(f"  - Z_C 構成 {lab}: 0 {100*np.mean(zC[mm]==0):.2f}% / 1 pre {100*np.mean(zC[mm]==1):.2f}% / "
      f"2 post {100*np.mean(zC[mm]==2):.2f}% / 3 FOMC {100*np.mean(zC[mm]==3):.2f}%（n {tot}）")
P("")

csum = np.concatenate([[0.0], np.cumsum(r)])
K, B, H = 3, 3, 1
v64 = valid.astype(np.int64)
cv = np.concatenate([[0], np.cumsum(v64)])
tall = np.arange(K - 1, len(valid) - H, dtype=np.int64)
ok = (cv[tall + H + 1] - cv[tall - K + 1]) == (H + K)
tall = tall[ok]
yr_all = csum[tall + H + 1] - csum[tall + 1]
tall = tall[yr_all != 0.0]
x0_all = bin3[tall] + 3 * bin3[tall - 1] + 9 * bin3[tall - 2]
yr_all = csum[tall + H + 1] - csum[tall + 1]
day_all = ts[tall] // 86400
yr_all_ = yr_all

ARMS = [
    ("Z_S 他資産(US500)", zS, 4),
    ("Z_V ボラ(GVZ)", zV, 3),
    ("Z_C 暦", zC, 4),
    ("Z_ALL 3 族", None, 48),
    ("Z のみ(自己なし)", None, 48),
]


def arm_states(name, zarr, L, idx):
    """(x0, x1, S0, S1, keep) を返す。idx は tall 内の位置・zarr は bar index。"""
    bi = tall[idx]
    if name.startswith("Z_ALL") or name.startswith("Z のみ"):
        za = np.maximum(zS[bi], 0) * 12 + np.maximum(zV[bi], 0) * 4 + zC[bi]
        keep = (zV[bi] >= 0) & (zS[bi] >= 0)
        if name.startswith("Z_ALL"):
            return x0_all[idx], x0_all[idx] + 27 * za, 27, 27 * 48, keep
        return np.zeros(len(idx), np.int64), za, 1, 48, keep
    z = zarr[bi]
    keep = z >= 0
    return x0_all[idx], x0_all[idx] + 27 * np.maximum(z, 0), 27, 27 * L, keep


WIN = {"in": IS, "out": OS, "recent": RE}
wmask_idx = {w: np.where(m[tall])[0] for w, m in WIN.items()}

# ---------------------------------------------------------------- reachable domain
P("## 1. ★走る前の「到達可能域」（候補 164/167/170/150）")
i_out = wmask_idx["out"]
sd_r = float(np.std(yr_all[i_out]) * 1e4)
# 対差 d = r·(s1−s0) は s1≠s0 のときだけ非ゼロ → 最大 2·|r|。
# 悲観的（全足で符号が異なる）se: 2·sd_r/sqrt(n_eff)。日クラスタの膨張は実測で置き換える。
n_out = len(i_out)
nday_out = len(np.unique(day_all[i_out]))
se_naive = 2 * sd_r / np.sqrt(n_out)
P(f"- 外 n {n_out}・日数 {nday_out}・sd(r_1) {sd_r:.2f} bp・コスト門 c {cost_bp['out']:.3f} bp")
P(f"- 対差の se（上界・符号が全足で変わる最悪値・iid）= 2·sd/√n = {se_naive:.4f} bp"
  f" → MDE(80%) = 2.80·se = {2.80*se_naive:.4f} bp")
dG_req = cost_bp["out"] - 0.0371   # c78 の自己のみ 外 G
P(f"- ★門を埋めるのに必要な ΔG_req = c − G_self(外 c78 +0.0371) = {dG_req:.3f} bp"
  f" → ΔG_req / MDE = **{dG_req/(2.80*se_naive):.1f}**（候補 150）")
P(f"- ★同値性: 事前固定 Δ_equiv = {DELTA_EQUIV:.2f} bp vs MDE {2.80*se_naive:.4f} bp"
  f" → {'同値性の主張は到達可能' if 2.80*se_naive < DELTA_EQUIV else '★到達不能（候補 158 の型）'}")
P("  注: 上の se は最悪値。実際の対差は s1=s0 の足で 0 なので se は小さくなる（§2 で実測）。")
P("")

# ---------------------------------------------------------------- main: dI and dG
P("## 2. ΔI（巡回シフト帰無）と 真 OOS ΔG（在で符号表を固定・対標本）")
P("")
P("| 腕 | 窓 | n | S1 | I(X0) | I(X1) | ΔI | 帰無 ΔI 中心 | z(ΔI) | G_oos(X0) | G_oos(X1) | **ΔG** | se | t | 95% 上限 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")

NSUR = 60
res = {}
for (name, zarr, L) in ARMS:
    # 在で符号表
    i_in = wmask_idx["in"]
    x0i, x1i, S0, S1, kin = arm_states(name, zarr, L, i_in)
    x0i, x1i = x0i[kin], x1i[kin]
    yri = yr_all[i_in][kin]
    dayi = day_all[i_in][kin]
    s0sum = np.bincount(x0i, weights=yri, minlength=S0)
    s1sum = np.bincount(x1i, weights=yri, minlength=S1)
    sg0, sg1 = np.sign(s0sum), np.sign(s1sum)
    cnt1 = np.bincount(x1i, minlength=S1)
    res[name] = dict(sg0=sg0, sg1=sg1, S0=S0, S1=S1, cnt1=cnt1,
                     x0i=x0i, x1i=x1i, yri=yri, dayi=dayi)
    for w in ["in", "out", "recent"]:
        idx = wmask_idx[w]
        x0, x1, _, _, keep = arm_states(name, zarr, L, idx)
        x0, x1 = x0[keep], x1[keep]
        yr = yr_all[idx][keep]
        day = day_all[idx][keep]
        y = (yr > 0).astype(np.int64)
        I0 = mi_bits(x0, y, S0) if S0 > 1 else 0.0
        I1 = mi_bits(x1, y, S1)
        dI = I1 - I0
        nulls = np.empty(NSUR)
        n = len(y)
        shifts = np.random.randint(288, n - 288, size=NSUR)
        for j, sh in enumerate(shifts):
            ys = np.roll(y, sh)
            nulls[j] = mi_bits(x1, ys, S1) - (mi_bits(x0, ys, S0) if S0 > 1 else 0.0)
        zdI = (dI - nulls.mean()) / nulls.std(ddof=1)
        # 真 OOS（在の符号表）
        g0 = yr * sg0[x0] * 1e4 if S0 > 1 else np.zeros(len(yr))
        g1 = yr * sg1[x1] * 1e4
        d = g1 - g0
        se_d = clus_se(d, day)
        P(f"| {name} | {w} | {len(yr)} | {S1} | {I0:.3e} | {I1:.3e} | {dI:+.2e} | {nulls.mean():+.2e} | "
          f"{zdI:+.2f} | {g0.mean():+.4f} | {g1.mean():+.4f} | **{d.mean():+.4f}** | {se_d:.4f} | "
          f"{d.mean()/se_d if se_d>0 else 0:+.2f} | {d.mean()+1.96*se_d:+.4f} |")
        if w == "out":
            res[name]["dG"] = (d.mean(), se_d, d.mean() + 1.96 * se_d)
            res[name]["g1_out"] = (g1.mean(), clus_se(g1, day))
P("")
P("注: 在の行は符号表を同じ窓で推定した in-sample 値（上方バイアス）。判定は 外 の ΔG のみ。")
P("")

# ---------------------------------------------------------------- mechanical null for dG
P("## 3. ★ΔG の帰無は 0 でない — Z を 1 日の整数倍だけ巡回シフトした機械的対照（20 draw）")
P("")
P("| 腕 | 実測 ΔG 外 | 機械 ΔG 中心 | 機械 sd | (実測 − 中心)/sd | 解釈 |")
P("|---|---|---|---|---|---|")
NDRAW = 20
mech_rows = {}
for (name, zarr, L) in ARMS:
    if zarr is None and name.startswith("Z のみ"):
        continue
    vals = np.empty(NDRAW)
    for j in range(NDRAW):
        kday = int(np.random.randint(20, 4000))
        sh = 288 * kday
        if zarr is not None:
            zsh = np.roll(zarr, sh)
            zS_, zV_, zC_ = None, None, None
        else:
            zS_, zV_, zC_ = np.roll(zS, sh), np.roll(zV, sh), np.roll(zC, sh)
        def st(idx):
            bi = tall[idx]
            if zarr is not None:
                z = zsh[bi]
                return x0_all[idx] + 27 * np.maximum(z, 0), z >= 0, 27 * L
            za = np.maximum(zS_[bi], 0) * 12 + np.maximum(zV_[bi], 0) * 4 + zC_[bi]
            return x0_all[idx] + 27 * za, (zV_[bi] >= 0) & (zS_[bi] >= 0), 27 * 48
        i_in = wmask_idx["in"]
        x1i, kin, S1 = st(i_in)
        yri = yr_all[i_in][kin]
        sg1 = np.sign(np.bincount(x1i[kin], weights=yri, minlength=S1))
        sg0 = res[name]["sg0"]
        idx = wmask_idx["out"]
        x1o, ko, _ = st(idx)
        x0o = x0_all[idx][ko]
        yro = yr_all[idx][ko]
        vals[j] = np.mean(yro * sg1[x1o[ko]] * 1e4 - yro * sg0[x0o] * 1e4)
    dG, se_d, hi = res[name]["dG"]
    zm = (dG - vals.mean()) / vals.std(ddof=1)
    mech_rows[name] = (vals.mean(), vals.std(ddof=1), zm)
    P(f"| {name} | {dG:+.4f} | {vals.mean():+.4f} | {vals.std(ddof=1):.4f} | {zm:+.2f} | "
      f"{'実測 > 機械 +2sd' if zm > 2 else '機械と区別不能'} |")
P("")
P("  （288 の倍数の roll は完全格子上で**時刻帯・曜日位相を保存**し、日と日の対応だけを壊す＝"
  "「状態空間を細かくした機械的コスト」そのものの分布。候補 178 の X 側への適用。）")
P("")

# ---------------------------------------------------------------- per-bet (candidate 179)
P("## 4. ★per-bar と per-bet を分ける（反証レーン 候補 179）— 在 |t| ≥ θ の状態だけに賭ける")
P("")
P("| 腕 | θ | 在 選択状態数 | 外 張率 f | 外 per-bet G [bp] | se | t | 95% 上限 | 上限 ÷ c | 門 |")
P("|---|---|---|---|---|---|---|---|---|---|")
maxt = 0.0
nfam = 0
perbet = []
for (name, zarr, L) in ARMS:
    R = res[name]
    x1i, yri, dayi, S1 = R["x1i"], R["yri"], R["dayi"], R["S1"]
    # 在の状態別 平均と日クラスタ se
    tv = np.zeros(S1)
    mu = np.zeros(S1)
    cnt = np.bincount(x1i, minlength=S1)
    for x in np.where(cnt >= 200)[0]:
        sel = x1i == x
        v = yri[sel] * 1e4
        se = clus_se(v, dayi[sel])
        mu[x] = v.mean()
        tv[x] = v.mean() / se if se > 0 else 0.0
    idx = wmask_idx["out"]
    x0o, x1o, _, _, ko = arm_states(name, zarr, L, idx)
    x1o = x1o[ko]
    yro = yr_all[idx][ko]
    dayo = day_all[idx][ko]
    for th in [2.0, 3.0, 4.0]:
        sel_states = np.abs(tv) >= th
        pick = sel_states[x1o]
        f = pick.mean()
        nfam += 1
        if pick.sum() < 200:
            P(f"| {name} | {th:.0f} | {int(sel_states.sum())} | {100*f:.2f}% | n<200 | | | | | — |")
            continue
        v = yro[pick] * np.sign(mu[x1o[pick]]) * 1e4
        se = clus_se(v, dayo[pick])
        hi = v.mean() + 1.96 * se
        maxt = max(maxt, abs(v.mean() / se))
        perbet.append((name, th, f, v.mean(), se, hi))
        P(f"| {name} | {th:.0f} | {int(sel_states.sum())} | {100*f:.2f}% | {v.mean():+.4f} | {se:.4f} | "
          f"{v.mean()/se:+.2f} | {hi:+.4f} | {hi/cost_bp['out']:.3f} | "
          f"{'★下限>c' if v.mean()-1.96*se > cost_bp['out'] else ('上限<c=閉' if hi < cost_bp['out'] else '判定不能')} |")
P("")
P(f"- 族内 max|t| = {maxt:.2f}（腕 {nfam} 本・Bonferroni 両側 5% 臨界 ≈ {abs(float(np.round(2.0+0.5*np.log(nfam),2))):.2f}）")
P("")

# ---------------------------------------------------------------- positive control
P("## 5. ★陽性対照（注入）— 非自己（Z）に依存する優位を推定器が拾えるか")
P("")
P("| 注入 δ | 腕 | 窓 | ΔI | 帰無中心 | z(ΔI) | ΔG 外 | se | t |")
P("|---|---|---|---|---|---|---|---|---|")
for mult in [0.25, 1.0]:
    inj = cost_bp["in"] * mult / 1e4
    for (name, zarr, L) in [ARMS[0], ARMS[1]]:
        # 在で符号表を再推定（注入後）
        i_in = wmask_idx["in"]
        x0i, x1i, S0, S1, kin = arm_states(name, zarr, L, i_in)
        x0i, x1i = x0i[kin], x1i[kin]
        zi = zarr[tall[i_in]][kin]
        yri = yr_all[i_in][kin] + np.where(zi % 2 == 0, inj, -inj)
        s0 = np.sign(np.bincount(x0i, weights=yri, minlength=S0))
        s1 = np.sign(np.bincount(x1i, weights=yri, minlength=S1))
        y = (yri > 0).astype(np.int64)
        I0 = mi_bits(x0i, y, S0)
        I1 = mi_bits(x1i, y, S1)
        nulls = np.empty(40)
        for j in range(40):
            sh = int(np.random.randint(288, len(y) - 288))
            ys = np.roll(y, sh)
            nulls[j] = mi_bits(x1i, ys, S1) - mi_bits(x0i, ys, S0)
        idx = wmask_idx["out"]
        x0o, x1o, _, _, ko = arm_states(name, zarr, L, idx)
        x0o, x1o = x0o[ko], x1o[ko]
        zo = zarr[tall[idx]][ko]
        yro = yr_all[idx][ko] + np.where(zo % 2 == 0, inj, -inj)
        d = yro * s1[x1o] * 1e4 - yro * s0[x0o] * 1e4
        se = clus_se(d, day_all[idx][ko])
        P(f"| {mult:.2f}·c = {cost_bp['in']*mult:.3f} bp | {name} | 在→外 | {I1-I0:+.2e} | {nulls.mean():+.2e} | "
          f"{(I1-I0-nulls.mean())/nulls.std(ddof=1):+.2f} | {d.mean():+.4f} | {se:.4f} | {d.mean()/se:+.2f} |")
P("")

# ---------------------------------------------------------------- verdict
P("## 6. 事前固定の判定")
P("")
for (name, zarr, L) in ARMS:
    dG, se_d, hi = res[name]["dG"]
    mc = mech_rows.get(name)
    mtxt = f"機械中心 {mc[0]:+.4f}・z {mc[2]:+.2f}" if mc else "機械対照なし"
    P(f"- **{name}**: 外 ΔG {dG:+.4f} ± {se_d:.4f} bp（95% 上限 {hi:+.4f}・{mtxt}）"
      f" → 同値性 Δ_equiv {DELTA_EQUIV:.2f} bp: {'**上限 < Δ_equiv ＝ 閉**' if hi < DELTA_EQUIV else '上限 ≥ Δ_equiv ＝ 判定不能'}")
P("")
pass_econ = any((m - 1.96 * s) > cost_bp["out"] for (_, _, _, m, s, _) in perbet)
P(f"- 経済的 PASS（どれかの per-bet 腕で 95% **下限** > c）: **{'YES' if pass_econ else 'NO'}**")
P(f"- 全腕の per-bet 95% 上限の最大 ÷ c = "
  f"{max((h/cost_bp['out'] for (_,_,_,_,_,h) in perbet), default=float('nan')):.3f}")
P("")
P(f"所要 {time.time()-t_start:.1f} s")

with open(os.path.join(OUT, "c79_conditional_information_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/c79_conditional_information_result.md")
