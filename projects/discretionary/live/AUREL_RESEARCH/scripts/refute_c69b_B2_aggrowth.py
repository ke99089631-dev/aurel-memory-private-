# -*- coding: utf-8 -*-
"""
[REFUTE 2026-11-30] 標的 = refute_c69_thinday_b.py の B2 が「2 度目も survived」と記録した
**c69 の読み分け主張**（＝薄商い日の平均回帰は集約（5→15→30 分）で減衰せず *増える* ので、
気配ノイズ（bid-only quote noise）ではなく価格水準の構造である）。
2026-11-25 以降、研究レーン・反証レーンとも新しい cycle が無い（OAuth 失敗 / session limit）。
よって「最新の生存中の正の主張」＝この読み分けを標的にする。

標的の数字（refute_c69_thinday_b.md B2・この docstring 執筆時点で既読）:
  THIN  在 ρ1_5/15/30 = -0.0954 / -0.1401 / -0.1483（比 +1.47 / +1.55）n=63
        外           = -0.1206 / -0.1134 / -0.2203（比 +0.94 / +1.83）n=38
        近年         = -0.1218 / -0.1364 / -0.2617（比 +1.12 / +2.15）n=18
  Q1    在           = -0.0578 / -0.0590 / -0.0765（比 +1.02 / +1.32）n=476
        外           = -0.0291 / -0.0490 / -0.0277（比 +1.68 / +0.95）n=237
        近年         = -0.0267 / -0.0257 / +0.0435（比 +0.96 / -1.63）n=108
  判定規則（B2 原文）:「観測の (ρ1_15/ρ1_5, ρ1_30/ρ1_5) を **±0.20 以内で同時に再現**する φ が (0,1) に
  存在すれば読み分け broken、存在しなければ survived」→ 6 セル中 5 セルで「なし」→ survived。

=== 私の攻撃の事前固定（結果を見る前に確定。以後書き換えない）===
攻撃の核心は「B2 の判定規則は、*観測統計量そのものの標本誤差*と *参照曲線の MC 誤差* を
どちらも無視して、点推定を固定幅 ±0.20 の窓に当てている」点。帰無が真でも窓に入れないなら
「なし」は証拠ではない。

R1 再現: 独立実装で B2 の 18 個の ρ を再計算。|差| の最大が 0.002 を超えたら「再現不能」と記録して停止。
   XAU_m5_ohlc.npz の close と XAU_m5_close.npz の close の一致も印字（同一ベンダ由来なので
   「独立ローダ」ではなく「独立経路の整合チェック」と明記する）。

R2a 参照曲線の MC 誤差: B2 は sim 比を **nsim=60 の平均**で作り、それを ±0.20 の中心に使った。
   同じ nsim=60 を 25 個の独立 seed で回し、s15・s30 の sd を出す。
   **判定: sd(s30) > 0.20 のセル×φ が 1 つでもあれば、B2 の参照値自身が許容窓より粗い
   ＝「なし」は参照曲線のノイズでも生じる（判定規則の校正失敗 #1）。**

R2b 判定規則の検出力（主攻撃）: 参照曲線は B2 に有利に nsim=600（B2 の 10 倍）で固定する。
   そのうえで「真の φ*」を 0.0 / 0.3 / 0.5 / 0.8 と置き、各セルの日数・日別分散のまま
   **単一実現**の合成データを 400 本生成し、B2 の探索（φ グリッド 0.0-0.9・±0.20 同時窓）を
   そのまま走らせ、「φ が 1 つ以上受容される割合」＝受容率を出す。
   **判定: データが φ* から生成されているのに受容率が 0.50 未満のセル×φ* があれば、
   B2 の「なし」は帰無が真でも大半で起きる ⇒ 読み分けの survived 判定は broken（無情報）。
   全セル×全 φ* で受容率 ≥ 0.80 なら判定規則は校正されており、この攻撃は失敗。**
   併せて合成データ上の o15・o30 の sd を印字（標本誤差 vs 0.20 の直接比較）。

R3 観測統計量の標本誤差: 日クラスタ bootstrap B=4000 で ρ1_5・ρ1_15・ρ1_30、
   Δ = ρ1_30 − ρ1_5、比 15/5・30/5 の 95% CI。
   **判定: 「集約で平均回帰が増える」が主張として成立する条件 = Δ < 0 かつ 在 THIN の 95% CI が 0 を含まない
   かつ 外 THIN が同符号。在 の CI が 0 を含むなら「増える」はデータから確立していない（claim broken）。**

R4 ±0.20 窓を MC 95% 域に置き換える: R2b の参照 sim（nsim=600）の **sim ごとの比の分布**から
   両辺 2.5/97.5 パーセンタイルを取り、観測点が両方の周辺区間に入る φ を列挙。
   **判定: 在 THIN と 近年 THIN の両方で棄却されない φ ∈ [0,0.9] が 1 つ以上あれば、
   B2 の「なし」列は窓幅の産物 ⇒ 読み分け broken。**

R5 プラセボ（THIN 固有性）: 同曜日 × log RV 最近傍 K=8 からの無作為抽出で同数の疑似 THIN 集合を
   B=2000 作り、Δ と 比 30/5 の帰無分布を出す。片側 p（Δ は観測以下、比は観測以上）。
   同曜日のみ（RV 非一致）版も対照として出す。
   **判定: 在 THIN の Δ の p ≥ 0.05 なら「集約での増大」は THIN 固有でない。**

R6 多重検定: R5 の 6 セルの p に BH を当て q=0.10 で何セル残るかを印字。

R7 頑健性: 1 日 leave-one-out で ρ1_30 と Δ の最大変化。
   **判定: 1 日落とすだけで 近年 THIN の ρ1_30 が 50% 以上動くなら fragile と記録。**

R8 仕様ギャップ・先読み・生存者バイアス: 群別のゼロリターン比率（sim は連続分布でゼロ足を一切模さない）、
   bar の high==low 比率（stale 足）、Juneteenth(2022-) の 近年 窓への寄与、2026H1 を外した 近年 の値。
   これは判定ではなく「参照 sim 族が狭すぎるか」の記録。

コスト倍の検定は B4 で既に決着（非重複＋コスト後で z +0.07）なので再実行しない。
読むのは AUREL_RESEARCH/ 配下のみ。発注なし・デモ発注なし・本番ファイル編集なし・プロセス/執行機/
ライブサーバ接触なし・MT5 なし・プロップ参照なし・秘密なし・外部通信なし。
書き込みは AUREL_RESEARCH/data/refute_c69b_B2_aggrowth.md と同 _run.log のみ。seed 20261130。
"""
import os, time, math, datetime as dt
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "refute_c69b_B2_aggrowth.md"); L = []
NY = "America/New_York"; SEED = 20261130
def say(s=""):
    print(s, flush=True); L.append(s)
say(f"# [REFUTE] c69 読み分け（集約で平均回帰が増える）への攻撃 — B2 判定規則の校正・検出力・標本誤差 — {time.strftime('%Y-%m-%d %H:%M')} (scripts/refute_c69b_B2_aggrowth.py)")
say("")

# ---------------------------------------------------------------- data (B2 と同一構成)
zz = np.load(os.path.join(MAC, "XAU_m5_close.npz"))
ts = zz["ts"].astype(np.int64); cl = zz["close"].astype(float)
oh = np.load(os.path.join(MAC, "XAU_m5_ohlc.npz"))
ts_o = oh["ts"].astype(np.int64); cl_o = oh["close"].astype(float)
hi_o = oh["high"].astype(float); lo_o = oh["low"].astype(float)
same_ts = (len(ts_o) == len(ts)) and bool((ts_o == ts).all())
maxdc = float(np.nanmax(np.abs(cl_o - cl))) if same_ts else float("nan")
r = np.zeros(len(cl)); r[1:] = np.diff(np.log(cl)) * 1e4
flat = (hi_o == lo_o)

def epoch_et(dates, hour, minute):
    naive = pd.DatetimeIndex(dates) + pd.Timedelta(hours=hour, minutes=minute)
    loc = naive.tz_localize(NY, nonexistent="NaT", ambiguous="NaT")
    utc = loc.tz_convert("UTC").tz_localize(None)
    return np.asarray((utc - pd.Timestamp("1970-01-01")) / pd.Timedelta(seconds=1), dtype=float)
def easter(y):
    a = y % 19; b = y // 100; c = y % 100; d = b // 4; e = b % 4; f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19*a + b - d - g + 15) % 30; i = c // 4; k = c % 4; l = (32 + 2*e + 2*i - h - k) % 7
    m = (a + 11*h + 22*l) // 451; month = (h + l - 7*m + 114) // 31; day = ((h + l - 7*m + 114) % 31) + 1
    return dt.date(y, month, day)
def nth_weekday(y, m, wd, n):
    d = dt.date(y, m, 1); return d + dt.timedelta(days=(wd - d.weekday()) % 7 + 7*(n-1))
def last_weekday(y, m, wd):
    d = dt.date(y, 12, 31) if m == 12 else dt.date(y, m+1, 1) - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() - wd) % 7)
def observed(d, sat_to_fri=True):
    if d.weekday() == 5: return d - dt.timedelta(days=1) if sat_to_fri else None
    if d.weekday() == 6: return d + dt.timedelta(days=1)
    return d
THIN, FULL, BOND, HALF = {}, set(), set(), set()
for y in range(2010, 2027):
    THIN[nth_weekday(y,1,0,3)] = "MLK"; THIN[nth_weekday(y,2,0,3)] = "Presidents"; THIN[last_weekday(y,5,0)] = "Memorial"
    if y >= 2022: THIN[observed(dt.date(y,6,19))] = "Juneteenth"
    THIN[observed(dt.date(y,7,4))] = "July4"; THIN[nth_weekday(y,9,0,1)] = "Labor"; THIN[nth_weekday(y,11,3,4)] = "Thanksgiving"
    for h in (observed(dt.date(y,1,1), sat_to_fri=False), easter(y) - dt.timedelta(days=2), observed(dt.date(y,12,25))):
        if h is not None: FULL.add(h)
    BOND.add(nth_weekday(y,10,0,2)); BOND.add(observed(dt.date(y,11,11)))
    HALF.add(nth_weekday(y,11,3,4) + dt.timedelta(days=1))
    for d in (dt.date(y,7,3), dt.date(y,12,24)):
        if d.weekday() < 5 and d not in FULL and d not in THIN: HALF.add(d)
HOL_ALL = set(THIN) | FULL | BOND | HALF
def nfp_dates_v2(y0=2009, y1=2026):
    out = []
    for y in range(y0, y1+1):
        for mth in range(1, 13):
            d12 = pd.Timestamp(year=y, month=mth, day=12)
            sat = d12 + pd.Timedelta(days=(5 - d12.weekday()) % 7); rel = sat + pd.Timedelta(days=20)
            if rel.month == 1 and rel.day == 1: rel += pd.Timedelta(days=7)
            if rel.month == 7 and rel.day == 4: rel -= pd.Timedelta(days=1)
            out.append(rel)
    return pd.DatetimeIndex(out)
EV = (set(d.date() for d in nfp_dates_v2())
      | set(pd.to_datetime(pd.read_csv(os.path.join(MAC, "FOMC_dates.csv")).date).dt.date)
      | set(pd.to_datetime(pd.read_csv(os.path.join(MAC, "CPI_dates.csv")).date).dt.date))

dates = pd.date_range("2010-01-04", "2026-06-30", freq="D"); dates = dates[dates.weekday <= 4]
N = len(dates); ddate = np.array([d.date() for d in dates]); yr = dates.year.to_numpy(); wdy = dates.weekday.to_numpy()
di = {d: i for i, d in enumerate(ddate)}
T8 = epoch_et(dates, 8, 0); M = np.full((N, 60), np.nan); FL = np.zeros((N, 60), bool)
ok = np.isfinite(T8); i0 = np.clip(np.searchsorted(ts, T8[ok].astype(np.int64)), 0, len(ts)-60)
good = (ts[i0] == T8[ok].astype(np.int64)) & (ts[i0+59] == T8[ok].astype(np.int64) + 59*300)
rows = np.where(ok)[0][good]
M[rows] = r[i0[good][:, None] + np.arange(60)[None, :]]
if same_ts: FL[rows] = flat[i0[good][:, None] + np.arange(60)[None, :]]
is_thin = np.array([d in THIN for d in ddate]); is_hol = np.array([d in HOL_ALL for d in ddate])
is_ev = np.array([d in EV for d in ddate]); is_jun = np.array([THIN.get(d) == "Juneteenth" for d in ddate])
full_row = np.isfinite(M).all(1); nfw = np.where(full_row, np.mean(M != 0, axis=1), np.nan)
elig = full_row & (nfw >= 0.5) & ~is_ev; norm = elig & ~is_hol
WINS = [("在 2010-20", (yr >= 2010) & (yr <= 2020)), ("外 2021-26H1", yr >= 2021), ("近年 2024-26H1", yr >= 2024)]

a_d = np.nansum(M[:, 1:]*M[:, :-1], 1); b_d = np.nansum(M[:, 1:]**2, 1)
V_all = np.nansum(b_d[norm]) / max((np.isfinite(b_d) & norm).sum()*59, 1)
rho_all = np.nansum(a_d[norm])/np.nansum(b_d[norm]); sig_u2 = max(-rho_all*V_all, 1e-9)
HS = [1, 3, 6]
NUM = {}; DEN = {}
for h in HS:
    k = 60 // h; X = np.nan_to_num(M[:, :k*h]).reshape(N, k, h).sum(2)
    NUM[h] = (X[:, 1:]*X[:, :-1]).sum(1); DEN[h] = (X[:, 1:]**2).sum(1)
    NUM[h][~full_row] = 0.0; DEN[h][~full_row] = 0.0
def rho_of(idx, h):
    d = DEN[h][idx].sum(); return (NUM[h][idx].sum()/d) if d > 0 else np.nan

# ---------------------------------------------------------------- cells (B2 と同一定義)
lv = np.where(elig & (b_d > 0), np.log(np.maximum(np.nansum(M**2, 1), 1e-12)), np.nan)
CELLS = []
for gname in ("Q1", "THIN"):
    for nm, wm in WINS:
        if gname == "Q1":
            ixw = np.where(norm & wm & np.isfinite(lv))[0]
            q = np.quantile(lv[ixw], .2); mk = np.zeros(N, bool); mk[ixw[lv[ixw] <= q]] = True
        else:
            mk = is_thin & elig & wm
        CELLS.append((f"{gname} {nm}", gname, nm, wm, np.where(mk)[0]))

PRINTED = {  # refute_c69_thinday_b.md B2 の印字値
    "Q1 在 2010-20":      (-0.0578, -0.0590, -0.0765, 476),
    "Q1 外 2021-26H1":    (-0.0291, -0.0490, -0.0277, 237),
    "Q1 近年 2024-26H1":  (-0.0267, -0.0257, +0.0435, 108),
    "THIN 在 2010-20":    (-0.0954, -0.1401, -0.1483, 63),
    "THIN 外 2021-26H1":  (-0.1206, -0.1134, -0.2203, 38),
    "THIN 近年 2024-26H1":(-0.1218, -0.1364, -0.2617, 18),
}

# ====================================================================== R1
say("## R1 再現 — 独立実装で B2 の 18 個の ρ を再計算")
say(f"- XAU_m5_close.npz と XAU_m5_ohlc.npz: ts 一致 {same_ts}・close 最大差 {maxdc:.3e}（同一ベンダ由来なので独立ローダではなく整合チェック）")
say(f"- 校正: 全体 ρ1 {rho_all:+.5f}・V {V_all:.2f} bp² → σ_u² {sig_u2:.4f} bp²（B2 と一致すべき）")
say("")
say("| セル | n(B2) | n(本走) | ρ1_5 | ρ1_15 | ρ1_30 | 比15/5 | 比30/5 | B2 との最大差 |")
say("|---|---|---|---|---|---|---|---|---|")
OBS = {}
dmax = 0.0
for key, gname, nm, wm, idx in CELLS:
    r5, r15, r30 = (rho_of(idx, h) for h in HS)
    p5, p15, p30, pn = PRINTED[key]
    d = max(abs(r5-p5), abs(r15-p15), abs(r30-p30)); dmax = max(dmax, d)
    OBS[key] = (r5, r15, r30)
    say(f"| {key} | {pn} | {len(idx)} | {r5:+.4f} | {r15:+.4f} | {r30:+.4f} | **{r15/r5:+.2f}** | **{r30/r5:+.2f}** | {d:.4f} |")
say("")
say(f"- **最大差 {dmax:.4f}**（事前固定の閾値 0.002）→ {'再現' if dmax <= 0.002 else '**再現不能**'}")
if dmax > 0.002:
    say(""); say("事前固定どおり、再現不能なのでここで停止する。")
    open(OUT, "w", encoding="utf-8").write("\n".join(L)); raise SystemExit(0)
say("")

# ---------------------------------------------------------------- simulator (B2 の sim_ratios と同一モデル)
def sim_rhos(idx, phi, nsim, rng):
    """returns (nsim,3) pooled rho at h=1,3,6 under eff+diff(AR1 noise), B2 と同じ校正"""
    nd = len(idx); se2 = np.maximum(b_d[idx]/59 - 2*sig_u2, 1e-9)
    sd = np.sqrt(se2)[None, :, None]
    out = np.empty((nsim, 3)); step = max(1, int(3.0e6 // max(nd*61, 1)))
    done = 0
    while done < nsim:
        c = min(step, nsim - done)
        eff = rng.standard_normal((c, nd, 60)) * sd
        if phi <= 0:
            u = rng.standard_normal((c, nd, 61)) * math.sqrt(sig_u2)
        else:
            eps = rng.standard_normal((c, nd, 61)) * math.sqrt(sig_u2*(1-phi**2))
            u = np.empty((c, nd, 61)); u[:, :, 0] = rng.standard_normal((c, nd))*math.sqrt(sig_u2)
            for j in range(1, 61): u[:, :, j] = phi*u[:, :, j-1] + eps[:, :, j]
        Ms = eff + np.diff(u, axis=2)
        for t, h in enumerate(HS):
            k = 60//h; X = Ms[:, :, :k*h].reshape(c, nd, k, h).sum(3)
            out[done:done+c, t] = (X[:, :, 1:]*X[:, :, :-1]).sum((1, 2)) / (X[:, :, 1:]**2).sum((1, 2))
        done += c
    return out
PHIS = [round(0.1*i, 1) for i in range(10)]
HEAD = ["THIN 在 2010-20", "THIN 外 2021-26H1", "THIN 近年 2024-26H1", "Q1 在 2010-20"]
CMAP = {k: idx for k, g, nm, wm, idx in CELLS}

# ====================================================================== R2a
say("## R2a 参照曲線の MC 誤差 — B2 は nsim=60 の平均を ±0.20 窓の中心に使った")
say("- 同じ nsim=60 を独立 25 seed で回し、s15 = mean(ρ15)/mean(ρ5)・s30 = mean(ρ30)/mean(ρ5) の sd を出す。")
say("")
say("| セル | φ | s15 平均 | **sd(s15)** | s30 平均 | **sd(s30)** | sd>0.20? |")
say("|---|---|---|---|---|---|---|")
r2a_fail = []
for key in HEAD:
    idx = CMAP[key]
    for phi in (0.0, 0.5, 0.8):
        s15s, s30s = [], []
        for s in range(25):
            g = np.random.default_rng(SEED + 7919*s + int(phi*1000))
            m = sim_rhos(idx, phi, 60, g).mean(0)
            s15s.append(m[1]/m[0]); s30s.append(m[2]/m[0])
        s15s = np.array(s15s); s30s = np.array(s30s)
        bad = (s15s.std(ddof=1) > 0.20) or (s30s.std(ddof=1) > 0.20)
        if bad: r2a_fail.append((key, phi, s15s.std(ddof=1), s30s.std(ddof=1)))
        say(f"| {key} | {phi:.1f} | {s15s.mean():+.3f} | **{s15s.std(ddof=1):.3f}** | {s30s.mean():+.3f} | **{s30s.std(ddof=1):.3f}** | {'**YES**' if bad else 'no'} |")
say("")
say(f"- 校正失敗 #1 判定: sd>0.20 のセル×φ = **{len(r2a_fail)} 件** → {'**B2 の参照値自身が許容窓より粗い**' if r2a_fail else 'B2 の参照値は窓より細かい（この攻撃は失敗）'}")
say("")

# ====================================================================== R2b / R4 共用の参照 sim
say("## R2b 判定規則の検出力（主攻撃）— 参照曲線は B2 に有利に nsim=600（B2 の 10 倍）で固定")
NREF, NSYN = 600, 400
REF = {}      # (key, phi) -> (nsim,3) rhos
for key in HEAD:
    for phi in PHIS:
        REF[(key, phi)] = sim_rhos(CMAP[key], phi, NREF, np.random.default_rng(SEED + 104729 + int(phi*1000) + 31*HEAD.index(key)))
REFR = {}     # (key,phi) -> (s15,s30) ratio-of-means, B2 と同じ作り方
for (key, phi), v in REF.items():
    m = v.mean(0); REFR[(key, phi)] = (m[1]/m[0], m[2]/m[0])
say("")
say("| セル | 真の φ* | o15 平均 (sd) | o30 平均 (sd) | **受容率(φ が 1 つ以上)** | 真の φ* 自身の受容率 |")
say("|---|---|---|---|---|---|")
POWER = {}
for key in HEAD:
    idx = CMAP[key]
    for pstar in (0.0, 0.3, 0.5, 0.8):
        syn = sim_rhos(idx, pstar, NSYN, np.random.default_rng(SEED + 555 + int(pstar*1000) + 97*HEAD.index(key)))
        o15 = syn[:, 1]/syn[:, 0]; o30 = syn[:, 2]/syn[:, 0]
        acc_any = np.zeros(NSYN, bool); acc_true = np.zeros(NSYN, bool)
        for phi in PHIS:
            s15, s30 = REFR[(key, phi)]
            hit = (np.abs(s15-o15) <= 0.20) & (np.abs(s30-o30) <= 0.20)
            acc_any |= hit
            if abs(phi - pstar) < 1e-9: acc_true = hit
        POWER[(key, pstar)] = acc_any.mean()
        say(f"| {key} | {pstar:.1f} | {o15.mean():+.2f} ({o15.std(ddof=1):.2f}) | {o30.mean():+.2f} ({o30.std(ddof=1):.2f}) | **{acc_any.mean()*100:.1f}%** | {acc_true.mean()*100:.1f}% |")
say("")
worst = min(POWER.values()); nlow = sum(1 for v in POWER.values() if v < 0.50)
say(f"- **最低受容率 {worst*100:.1f}%**・0.50 未満のセル×φ* = **{nlow}/{len(POWER)}** 件")
say(f"- 事前固定の判定: {'**broken — B2 の「なし」は帰無が真でも大半で起きる＝survived 判定は無情報**' if nlow > 0 else '判定規則は校正されている（この攻撃は失敗）' }")
say("")

# ====================================================================== R3
say("## R3 観測統計量の標本誤差 — 日クラスタ bootstrap B=4000")
NBOOT = 4000
say("")
say("| セル | n | ρ1_5 [95% CI] | ρ1_30 [95% CI] | **Δ = ρ1_30 − ρ1_5 [95% CI]** | 比30/5 [95% CI] | Δ<0 かつ CI が 0 を除く |")
say("|---|---|---|---|---|---|---|")
R3 = {}
for key, gname, nm, wm, idx in CELLS:
    g = np.random.default_rng(SEED + 31337 + len(key))
    n = len(idx); draw = g.integers(0, n, size=(NBOOT, n))
    bs = {}
    for h in HS:
        nu = NUM[h][idx][draw].sum(1); de = DEN[h][idx][draw].sum(1)
        bs[h] = np.where(de > 0, nu/np.maximum(de, 1e-300), np.nan)
    d = bs[6] - bs[1]; rt = bs[6]/bs[1]
    q = lambda a: (np.nanpercentile(a, 2.5), np.nanpercentile(a, 97.5))
    o5, o15, o30 = OBS[key]; od = o30 - o5
    c5, c30, cd, cr = q(bs[1]), q(bs[6]), q(d), q(rt)
    excl = (cd[0] < 0 and cd[1] < 0)
    R3[key] = dict(d=od, ci=cd, excl=excl, p_d=float(np.mean(d >= 0)))
    say(f"| {key} | {n} | {o5:+.4f} [{c5[0]:+.4f},{c5[1]:+.4f}] | {o30:+.4f} [{c30[0]:+.4f},{c30[1]:+.4f}] | **{od:+.4f} [{cd[0]:+.4f},{cd[1]:+.4f}]** | {o30/o5:+.2f} [{cr[0]:+.2f},{cr[1]:+.2f}] | {'**YES**' if excl else 'no'} |")
say("")
zai, soto = R3["THIN 在 2010-20"], R3["THIN 外 2021-26H1"]
claim_ok = (zai["d"] < 0) and zai["excl"] and (soto["d"] < 0)
say(f"- 事前固定の判定: 在 THIN Δ {zai['d']:+.4f} CI {zai['ci']} ・外 THIN Δ {soto['d']:+.4f} → "
    f"{'「集約で増える」はデータから確立している（この攻撃は失敗）' if claim_ok else '**「集約で平均回帰が増える」はデータから確立していない（claim broken）**'}")
say("")

# ====================================================================== R4
say("## R4 ±0.20 窓を MC 95% 域に置き換える（参照 sim の sim ごとの比の分布から両辺 2.5/97.5%）")
say("")
say("| セル | 観測 (比15/5, 比30/5) | 棄却されない φ | φ=0 の 95% 域 比15/5 | φ=0 の 95% 域 比30/5 |")
say("|---|---|---|---|---|")
R4 = {}
for key in HEAD:
    o5, o15v, o30v = OBS[key]; o15, o30 = o15v/o5, o30v/o5
    keep = []
    for phi in PHIS:
        v = REF[(key, phi)]; a = v[:, 1]/v[:, 0]; b = v[:, 2]/v[:, 0]
        lo15, hi15 = np.percentile(a, [2.5, 97.5]); lo30, hi30 = np.percentile(b, [2.5, 97.5])
        if lo15 <= o15 <= hi15 and lo30 <= o30 <= hi30: keep.append(f"{phi:.1f}")
    v0 = REF[(key, 0.0)]; a0 = v0[:, 1]/v0[:, 0]; b0 = v0[:, 2]/v0[:, 0]
    R4[key] = keep
    say(f"| {key} | ({o15:+.2f}, {o30:+.2f}) | {'・'.join(keep) if keep else '**なし**'} | [{np.percentile(a0,2.5):+.2f},{np.percentile(a0,97.5):+.2f}] | [{np.percentile(b0,2.5):+.2f},{np.percentile(b0,97.5):+.2f}] |")
say("")
r4_break = bool(R4["THIN 在 2010-20"]) and bool(R4["THIN 近年 2024-26H1"])
say(f"- 事前固定の判定: {'**在 THIN・近年 THIN の両方で棄却されない φ が存在 ⇒ B2 の「なし」列は窓幅の産物（読み分け broken）**' if r4_break else '両方で全 φ が棄却される（この攻撃は失敗）'}")
say("")

# ====================================================================== R5
say("## R5 プラセボ — 同曜日 × log RV 最近傍 K=8 からの無作為抽出で疑似 THIN 集合（B=2000）")
NPL = 2000; K = 8
say("")
say("| セル | 観測 Δ | 一致プラセボ Δ 平均 (sd) | **p(Δ)** | 観測 比30/5 | プラセボ 比 平均 | p(比) | 同曜日のみ Δ 平均 | p(Δ) |")
say("|---|---|---|---|---|---|---|---|---|")
R5 = {}
pool_ok = elig & ~is_hol
for key, gname, nm, wm, idx in CELLS:
    g = np.random.default_rng(SEED + 909 + len(key)*13)
    cand_m, cand_w = [], []
    for i in idx:
        pm = np.where(pool_ok & wm & (wdy == wdy[i]) & np.isfinite(lv))[0]
        if len(pm) == 0: pm = np.where(pool_ok & wm & np.isfinite(lv))[0]
        order = pm[np.argsort(np.abs(lv[pm] - lv[i]))][:K]
        cand_m.append(order); cand_w.append(pm)
    def draw_stat(cands):
        sel = np.array([c[g.integers(0, len(c))] for c in cands])
        n5, d5 = NUM[1][sel].sum(), DEN[1][sel].sum(); n30, d30 = NUM[6][sel].sum(), DEN[6][sel].sum()
        if d5 <= 0 or d30 <= 0: return np.nan, np.nan
        r5, r30 = n5/d5, n30/d30
        return r30 - r5, r30/r5
    Dm = np.empty(NPL); Rm = np.empty(NPL); Dw = np.empty(NPL)
    for b in range(NPL):
        Dm[b], Rm[b] = draw_stat(cand_m)
        Dw[b], _ = draw_stat(cand_w)
    o5, _, o30 = OBS[key]; od = o30 - o5; orat = o30/o5
    pD = float(np.nanmean(Dm <= od)); pR = float(np.nanmean(Rm >= orat)); pW = float(np.nanmean(Dw <= od))
    R5[key] = dict(pD=pD, pR=pR, pW=pW)
    say(f"| {key} | {od:+.4f} | {np.nanmean(Dm):+.4f} ({np.nanstd(Dm, ddof=1):.4f}) | **{pD:.4f}** | {orat:+.2f} | {np.nanmean(Rm):+.2f} | {pR:.4f} | {np.nanmean(Dw):+.4f} | {pW:.4f} |")
say("")
say(f"- 事前固定の判定: 在 THIN の p(Δ) = **{R5['THIN 在 2010-20']['pD']:.4f}** → "
    f"{'**「集約での増大」は THIN 固有でない**' if R5['THIN 在 2010-20']['pD'] >= 0.05 else 'THIN 固有性は残る（この攻撃は失敗）'}")
say("")

# ====================================================================== R6
say("## R6 多重検定 — R5 の 6 セルの p(Δ) に BH、q=0.10")
ps = sorted(((R5[k]['pD'], k) for k in R5), key=lambda t: t[0]); m = len(ps)
say("")
say("| 順位 | セル | p | BH 閾値 (i/m)·q | 残る |")
say("|---|---|---|---|---|")
kmax = 0
for i, (p, k) in enumerate(ps, 1):
    if p <= i/m*0.10: kmax = i
for i, (p, k) in enumerate(ps, 1):
    say(f"| {i} | {k} | {p:.4f} | {i/m*0.10:.4f} | {'YES' if i <= kmax else 'no'} |")
say("")
say(f"- q=0.10 で残るセル = **{kmax}/6**")
say("")

# ====================================================================== R7
say("## R7 頑健性 — 1 日 leave-one-out")
say("")
say("| セル | n | ρ1_30 | LOO で最大振れ ρ1_30 | 変化率 | Δ の LOO 最大振れ | fragile? |")
say("|---|---|---|---|---|---|---|")
R7 = {}
for key, gname, nm, wm, idx in CELLS:
    n30, d30 = NUM[6][idx], DEN[6][idx]; n5, d5 = NUM[1][idx], DEN[1][idx]
    base30 = n30.sum()/d30.sum(); base5 = n5.sum()/d5.sum(); based = base30 - base5
    loo30 = (n30.sum()-n30)/(d30.sum()-d30); loo5 = (n5.sum()-n5)/(d5.sum()-d5)
    j = int(np.argmax(np.abs(loo30 - base30))); jd = int(np.argmax(np.abs((loo30-loo5) - based)))
    chg = abs(loo30[j]-base30)/abs(base30) if base30 else np.nan
    R7[key] = chg
    say(f"| {key} | {len(idx)} | {base30:+.4f} | {loo30[j]:+.4f} ({ddate[idx[j]]}) | **{chg*100:.0f}%** | {(loo30-loo5)[jd]:+.4f} ({ddate[idx[jd]]}) | {'**YES**' if chg > 0.50 else 'no'} |")
say("")
say(f"- 事前固定の判定: 近年 THIN の変化率 {R7['THIN 近年 2024-26H1']*100:.0f}% → {'**fragile**' if R7['THIN 近年 2024-26H1'] > 0.50 else '1 日では壊れない'}")
say("")

# ====================================================================== R8
say("## R8 仕様ギャップ・先読み・生存者バイアス（判定ではなく記録）")
say("")
say("| セル | n | ゼロリターン足 % | high==low 足 % | 平均 log RV |")
say("|---|---|---|---|---|")
for key, gname, nm, wm, idx in CELLS:
    z = float(np.mean(M[idx] == 0)*100); f = float(np.mean(FL[idx])*100) if same_ts else float("nan")
    say(f"| {key} | {len(idx)} | {z:.1f}% | {f:.1f}% | {np.nanmean(lv[idx]):+.2f} |")
say("")
say("- sim は連続分布（Gauss eff + AR(1) noise の差分）なのでゼロ足・stale 足を一切模していない。φ グリッドで探した族の外。")
say("")
say("| 変種 | n | ρ1_5 | ρ1_30 | Δ | 比30/5 |")
say("|---|---|---|---|---|---|")
jx = np.where(is_thin & elig & (yr >= 2024))[0]
for lab, sub in (("近年 THIN そのまま", jx),
                 ("近年 THIN − Juneteenth", jx[~is_jun[jx]]),
                 ("近年 THIN − 2026H1", jx[yr[jx] <= 2025]),
                 ("近年 THIN − 2026H1 − Juneteenth", jx[(yr[jx] <= 2025) & ~is_jun[jx]])):
    if len(sub) == 0: continue
    r5, r30 = rho_of(sub, 1), rho_of(sub, 6)
    say(f"| {lab} | {len(sub)} | {r5:+.4f} | {r30:+.4f} | {r30-r5:+.4f} | {r30/r5:+.2f} |")
say("")
say(f"（実行 {time.time()-T0:.1f}s・seed {SEED}・NREF {NREF}・NSYN {NSYN}・boot {NBOOT}・placebo {NPL}）")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\nwrote", OUT)
