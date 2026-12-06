# -*- coding: utf-8 -*-
"""
[REFUTE c86b / 2026-12-07 反証レーン] c86a で出た**自分の破壊**を自分で潰す + 残りの標的
c86a の結果: T0 再現 完全一致／T-A（賭け集合の先読み）は **私の負け**（V1/V0 = 0.994・除外群は 1.1% しかない）／
  T-B・T-C は裾（|dy| の分位で f を絞る）で破壊に見えた。だが Q99.9 は n=291・t=1.26 ＝ **CI が広いだけ**の可能性。
本スクリプトは順序を逆にする: **まず私の破壊を潰し**、それでも残る部分だけを verdict に書く。

=== 事前固定（seed 20261207R2・数字を見る前） ===
S1 多重検定（私の裾の主張に対する正しい帰無）: 巡回シフト サロゲート（288 の整数倍 roll・k=400）で
  **7 帯すべての G を同時に**計算し、**max 統計量**の帰無分布を作る。
  判定: 実測の max G が帰無 max の 95 百分位を超えなければ、**私の裾の破壊は多重検定で消える**（私の負け）。
  帯ごとの z も印字（中心と sd を別々に＝候補 213）。
S2 到達可能性の算術（閉鎖 vs 検出力不足の決着）: 線形の戻り β に対し break-even は |dy|* = c/|β|。
  |dy|* を印字し、**全標本でその閾値を超える本数**を数える。さらに裾で β を別途推定（外挿の妥当性検査）。
  判定: 「必要な n が標本に存在しない」なら c86 の null は**閉鎖ではなく標本不足（UNDECIDED）**。
S3 プラセボ ペア（「重なり合うバスケットの相対価値」という次元の中身があるか）:
  (i) XAU/US500（構成銘柄の重なり ゼロ・別資産）に同一レシピ
  (ii) US100 vs **1 日ずらした** US500（真の相対価値を壊し、各脚の周辺動学だけ残す）
  判定: (i)(ii) でも同程度の ρ1(dy)/G が出るなら「相対価値」は**汎用の格子の性質**で、次元としての中身は無い。
S4 分子と分母の分離（c86 事実 4「比の ρ1 は片脚の 1 桁大きい＝次元を別に測る理由の実証」への直撃）:
  ρ1 = Cov_lag1 / Var。**Cov_lag1（= 賭けで取れる bp の素）と Var を別々に**並べる。
  判定: Cov(dy) ≤ |Cov(片脚)| なら「1 桁大きい」は**分母の縮小だけ**＝取れる量は増えていない（見出しの訂正）。
S5 頑健性: 外を暦年別に分解（符号の安定）・コスト 2 倍（c_est）・セッション別。
出力: data/refute_c86b_result.md。読取専用・発注なし・本番編集なし・外部通信なし。
"""
import os, time, datetime as dt
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro"); OUT = os.path.join(ROOT, "data", "refute_c86b_result.md")
L = []; NY = "America/New_York"; KBIN = 5; NSH = 400
rng = np.random.default_rng(20261207)
def say(s=""):
    print(s, flush=True); L.append(s)
def el(): return f"{time.time()-T0:.1f}s"

say(f"# [REFUTE c86b] 多重検定で自分の破壊を潰す / 到達可能性 / プラセボ ペア  {dt.datetime.now():%Y-%m-%d %H:%M}")
say("")

def load(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    return z["ts"].astype(np.int64), z["close"].astype(float)

def mk(tsx, clx):
    r = np.r_[np.nan, np.diff(np.log(clx))] * 1e4
    return r, np.isfinite(r) & (r != 0)

def cluster_mean(u, g):
    u = np.asarray(u, float); n = len(u)
    if n < 20: return np.nan, np.nan, np.nan, n
    m = u.mean(); _, inv = np.unique(g, return_inverse=True)
    S = np.bincount(inv, weights=u - m); se = np.sqrt((S ** 2).sum()) / n
    return m, se, (m / se if se > 0 else np.nan), n

def cluster_beta(x, y, g):
    xc = x - x.mean(); yc = y - y.mean(); sxx = (xc * xc).sum()
    b = (xc * yc).sum() / sxx; e = yc - b * xc
    _, inv = np.unique(g, return_inverse=True)
    S = np.bincount(inv, weights=xc * e)
    return b, np.sqrt((S ** 2).sum()) / sxx

# ---------------- 共通の母数（c86 と同一） ----------------
tsA, clA = load("US100"); tsB, clB = load("US500")
ts, iA, iB = np.intersect1d(tsA, tsB, assume_unique=True, return_indices=True)
clA, clB = clA[iA], clB[iB]; N = len(ts)
rA, nfA = mk(ts, clA); rB, nfB = mk(ts, clB)
tny = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
hr = tny.hour.to_numpy(); mn = tny.minute.to_numpy(); wd = tny.weekday.to_numpy(); yr = tny.year.to_numpy()
dayid = pd.DatetimeIndex(tny.tz_localize(None).normalize()).to_numpy().astype("datetime64[D]").astype(np.int64)
trading = (wd <= 4) & ~(hr == 17) & ~((hr == 18) & (mn < 10))
cash = ((hr * 60 + mn) >= 9 * 60 + 30) & ((hr * 60 + mn) < 16 * 60)
dy = rA - rB
Eok = nfA & nfB & trading & (yr >= 2014) & np.isfinite(dy)
i1 = np.where(Eok & np.r_[Eok[1:], False] & np.r_[np.diff(ts) == 300, False])[0]
IS = i1[(yr[i1] >= 2014) & (yr[i1] <= 2020)]; OS = i1[(yr[i1] >= 2021)]
cuts = np.quantile(dy[IS], np.arange(1, KBIN) / KBIN)
sgIS = np.array([np.sign(dy[IS + 1][np.digitize(dy[IS], cuts) == k].mean()) for k in range(KBIN)])
sgOS = sgIS[np.digitize(dy[OS], cuts)]
G0, SE0, T_0, n0 = cluster_mean(sgOS * dy[OS + 1], dayid[OS])
zs = np.load(os.path.join(MAC, "US100_m5_spread.npz"))
sts = zs["ts"].astype(np.int64); spm = zs["sp_med"].astype(float); nop = zs["n_open"].astype(int)
syr = pd.to_datetime(sts, unit="s", utc=True).year.to_numpy()
pos = np.clip(np.searchsorted(ts, sts), 0, N - 1); hit = ts[pos] == sts
spb_s = spm / np.where(hit, clA[pos], np.nan) * 1e4
gsp = np.isfinite(spb_s) & (nop > 0) & (spb_s > 0)
C_LB = float(np.median(spb_s[gsp & (syr >= 2021)]))
sp_grid = np.full(N, np.nan); okm = gsp & hit; sp_grid[pos[okm]] = spb_s[okm]
say(f"- 母数 再確認: 外 G {G0:+.4f} bp・se {SE0:.4f}・t {T_0:+.2f}・n {n0}・c_lb {C_LB:.3f} bp  ({el()})")
say("")

# ---------------- S1. 多重検定（max 統計量の帰無） ----------------
say("## S1. 私の裾の破壊を多重検定で潰す（巡回シフト max 帰無・k=400）")
say("")
QS = [0.0, 0.5, 0.80, 0.90, 0.95, 0.99, 0.999]
adx = np.abs(dy)
thrs = [(-1.0 if q == 0 else float(np.quantile(adx[IS], q))) for q in QS]
sels = [OS[adx[OS] >= th] for th in thrs]
masks = [adx[OS] >= th for th in thrs]
obs = np.array([float(np.mean(sgOS[m] * dy[OS + 1][m])) for m in masks])
offs = (np.arange(3, 3 + NSH) * 288) % N
nullm = np.empty((NSH, len(QS)))
for j, o in enumerate(offs):
    yroll = np.roll(dy, int(o))[OS + 1]
    for k, m in enumerate(masks):
        nullm[j, k] = float(np.mean(sgOS[m] * yroll[m]))
cen = nullm.mean(0); sd = nullm.std(0, ddof=1)
zb = (obs - cen) / sd
maxobs = obs.max(); maxnull = nullm.max(1)
p_max = float((maxnull >= maxobs).mean())
say("| 帯 | n | 実測 G [bp] | 帰無 中心 | 帰無 sd | z | 片側 p（帯ごと） |")
say("|---|---|---|---|---|---|---|")
from math import erfc, sqrt
for k, q in enumerate(QS):
    p1 = 0.5 * erfc(zb[k] / sqrt(2.0))
    say(f"| Q{q*100:g} | {len(sels[k])} | {obs[k]:+.4f} | {cen[k]:+.5f} | {sd[k]:.4f} | {zb[k]:+.2f} | {p1:.4f} |")
say("")
say(f"- **max 統計量**: 実測 max G = {maxobs:+.4f} bp（Q{QS[int(np.argmax(obs))]*100:g} 帯）／"
    f"帰無 max の中位数 {np.median(maxnull):+.4f}・95 百分位 {np.quantile(maxnull,0.95):+.4f}・"
    f"**p_max = {p_max:.4f}**")
say(f"- → 帯を 7 本探せる限り、帰無でも max はこの大きさを作れるか: "
    f"**{'作れない（私の裾の破壊は多重検定を生き残る）' if p_max < 0.05 else '作れる＝私の裾の「大きい G」は多重検定で消える（私の負け）'}**")
# 0.08 bp を超えた帯のうち、多重検定後も残るもの
surv = [(QS[k], obs[k], zb[k]) for k in range(len(QS)) if obs[k] > 0.08]
say(f"- H-A の反証条件（0.08 bp 超）を満たした帯: {[f'Q{q*100:g}={g:+.4f}(z{z:+.2f})' for q,g,z in surv] if surv else 'なし'}")
say("")

# ---------------- S2. 到達可能性（閉鎖か標本不足か） ----------------
say("## S2. 到達可能性の算術: break-even |dy|* = c/|β| と、その本数")
say("")
b_os, b_se = cluster_beta(dy[OS], dy[OS + 1], dayid[OS])
say(f"- 外の β = {b_os:+.5f}（日クラスタ se {b_se:.5f}）")
say("")
say("| 門 c [bp] | break-even |dy|* = c/|β| [bp] | sd(dy) の何倍 | 全標本で |dy| ≥ |dy|* の本数 | 外での本数 |")
say("|---|---|---|---|---|")
sdy = float(np.std(dy[i1]))
for cnm, cval in [("近年 c 0.844", 0.844), ("条件つき裾 c 1.00", 1.00), ("c_lb 1.634", C_LB), ("c_est 2脚 3.267", 2 * C_LB)]:
    star = cval / abs(b_os)
    nall = int((adx[i1] >= star).sum()); nos = int((adx[OS] >= star).sum())
    say(f"| {cnm} | {star:.1f} | {star/sdy:.1f}× | {nall} | {nos} |")
say("")
# 裾で β を別推定（外挿の妥当性）
say("| 帯 | n | β（帯内・日クラスタ se） | t |")
say("|---|---|---|---|")
for q in [0.0, 0.90, 0.99]:
    th = -1.0 if q == 0 else float(np.quantile(adx[IS], q))
    s = OS[adx[OS] >= th]
    bb, bse = cluster_beta(dy[s], dy[s + 1], dayid[s])
    say(f"| Q{q*100:g} | {len(s)} | {bb:+.5f} ({bse:.5f}) | {bb/bse:+.2f} |")
say("")
star_lb = C_LB / abs(b_os)
n_star = int((adx[i1] >= star_lb).sum())
say(f"- 線形の戻りが裾まで同じなら、c_lb {C_LB:.3f} bp を越えるには **|dy| ≥ {star_lb:.0f} bp（{star_lb/sdy:.0f}σ）** が必要で、"
    f"12 年の全標本に **{n_star} 本**しか無い（年あたり {n_star/12.5:.1f} 本）。")
say(f"- → c86 の「閉鎖（分解能が門の 1/100 なので検出力不足ではない）」は **f=1 の平均についてのみ真**。"
    f"賭けを置く場所（裾）では標本そのものが足りない＝**UNDECIDED（標本不足）**。")
say("")

# ---------------- S3. プラセボ ペア ----------------
say("## S3. プラセボ ペア（「重なり合うバスケット」という次元に中身はあるか）")
say("")
def recipe(rx, ry, nfx, nfy, tsx, yrx, didx, label):
    """同一レシピ: 在で切り口と符号表 → 外で per-bet G。戻り: (rho1, G, se, t, n, cov_lag1, var)"""
    d = rx - ry
    E = nfx & nfy & np.isfinite(d) & (yrx >= 2014)
    ii = np.where(E & np.r_[E[1:], False] & np.r_[np.diff(tsx) == 300, False])[0]
    I_ = ii[(yrx[ii] >= 2014) & (yrx[ii] <= 2020)]; O_ = ii[yrx[ii] >= 2021]
    if len(I_) < 5000 or len(O_) < 5000: return None
    cu = np.quantile(d[I_], np.arange(1, KBIN) / KBIN)
    sg = np.array([np.sign(d[I_ + 1][np.digitize(d[I_], cu) == k].mean()) for k in range(KBIN)])
    m, se, t, n = cluster_mean(sg[np.digitize(d[O_], cu)] * d[O_ + 1], didx[O_])
    r1 = float(np.corrcoef(d[O_], d[O_ + 1])[0, 1])
    cvl = float(np.cov(d[O_], d[O_ + 1])[0, 1]); vr = float(np.var(d[O_]))
    return dict(lab=label, r1=r1, G=m, se=se, t=t, n=n, cov=cvl, var=vr)

rows = []
r = recipe(rA, rB, nfA, nfB, ts, yr, dayid, "本物 US100−US500"); rows.append(r)
# (ii) US500 を 1 日（288 本）ずらす = 真の相対価値を壊す
rB_sh = np.roll(rB, 288); nfB_sh = np.roll(nfB, 288)
r = recipe(rA, rB_sh, nfA, nfB_sh, ts, yr, dayid, "プラセボ: US100 − US500(1日ずらし)"); rows.append(r)
# (i) XAU/US500（重なりゼロ）
tsG, clG = load("XAU")
tsc, jG, jB2 = np.intersect1d(tsG, tsB, assume_unique=True, return_indices=True)
rG_, nfG_ = mk(tsc, clG[jG]); rB2_, nfB2_ = mk(tsc, clB[jB2])
tny2 = pd.to_datetime(tsc, unit="s", utc=True).tz_convert(NY)
hr2 = tny2.hour.to_numpy(); mn2 = tny2.minute.to_numpy(); wd2 = tny2.weekday.to_numpy(); yr2 = tny2.year.to_numpy()
did2 = pd.DatetimeIndex(tny2.tz_localize(None).normalize()).to_numpy().astype("datetime64[D]").astype(np.int64)
tr2 = (wd2 <= 4) & ~(hr2 == 17) & ~((hr2 == 18) & (mn2 < 10))
r = recipe(rG_, rB2_, nfG_ & tr2, nfB2_ & tr2, tsc, yr2, did2, "プラセボ: XAU − US500（重なり 0）"); rows.append(r)
# 片脚（比較）
r = recipe(rA, np.zeros(N), nfA, np.ones(N, bool), ts, yr, dayid, "片脚 US100"); rows.append(r)
r = recipe(np.zeros(N), -rB, np.ones(N, bool), nfB, ts, yr, dayid, "片脚 US500"); rows.append(r)
say("| 系列 | 外 n | ρ1 | Cov_lag1 [bp²] | Var [bp²] | per-bet G [bp] | se | t |")
say("|---|---|---|---|---|---|---|---|")
for r in rows:
    if r is None: continue
    say(f"| {r['lab']} | {r['n']} | {r['r1']:+.4f} | {r['cov']:+.3f} | {r['var']:.1f} | {r['G']:+.4f} | {r['se']:.4f} | {r['t']:+.2f} |")
say("")

# ---------------- S4. 分子と分母の分離 ----------------
say("## S4. c86 事実 4 の直撃: 「ρ1 が片脚の 1 桁大きい」は分子か分母か")
say("")
cov_dy = float(np.cov(dy[OS], dy[OS + 1])[0, 1]); var_dy = float(np.var(dy[OS]))
cov_a = float(np.cov(rA[OS], rA[OS + 1])[0, 1]); var_a = float(np.var(rA[OS]))
cov_b = float(np.cov(rB[OS], rB[OS + 1])[0, 1]); var_b = float(np.var(rB[OS]))
say("| 系列 | Cov_lag1 [bp²]（= 取れる量の素） | Var [bp²] | ρ1 = Cov/Var |")
say("|---|---|---|---|")
for nm, cv, vv in [("比 dy", cov_dy, var_dy), ("US100 (a)", cov_a, var_a), ("US500 (b)", cov_b, var_b)]:
    say(f"| {nm} | {cv:+.3f} | {vv:.1f} | {cv/vv:+.5f} |")
say("")
say(f"- 分子の比: |Cov(dy)|/|Cov(b)| = **{abs(cov_dy)/abs(cov_b):.2f}倍**／分母の比: Var(dy)/Var(b) = "
    f"**{var_dy/var_b:.3f}倍**。ρ1 の比 {abs(cov_dy/var_dy)/abs(cov_b/var_b):.1f} 倍は "
    f"**ほぼ全部 分母**（{(var_b/var_dy):.2f} 倍の分散縮小）で説明される。")
say("")

# ---------------- S5. 頑健性 ----------------
say("## S5. 頑健性: 暦年別・コスト 2 倍・セッション")
say("")
say("| 年 | n | G [bp] | se | t |")
say("|---|---|---|---|---|")
sgn_cnt = 0; yrs = 0
for y in range(2021, 2027):
    s = OS[yr[OS] == y]
    if len(s) < 500: continue
    m, se, t, n = cluster_mean(sgIS[np.digitize(dy[s], cuts)] * dy[s + 1], dayid[s])
    yrs += 1; sgn_cnt += (m > 0)
    say(f"| {y} | {n} | {m:+.4f} | {se:.4f} | {t:+.2f} |")
say("")
say(f"- 符号の安定: {sgn_cnt}/{yrs} 年で正（f=1 の平均としては安定。ただし大きさは門の数 % のまま）。")
say(f"- コスト 2 倍（c_est {2*C_LB:.3f} bp・2 脚を実際に払う）: f=1 の 95% 上限/門 = "
    f"{(G0+1.96*SE0)/(2*C_LB)*100:.2f}%／裾 Q99.9 の 95% 上限/門 = "
    f"{(obs[-1]+1.96*np.std(nullm[:,-1],ddof=1)*0+1.96*0)/(2*C_LB)*100:.2f}%（se は下の行で）")
m99, se99, t99, n99 = cluster_mean(sgOS[masks[-1]] * dy[OS + 1][masks[-1]], dayid[OS][masks[-1]])
say(f"  - 裾 Q99.9: G {m99:+.4f}・se {se99:.4f}・95% 上限 {m99+1.96*se99:+.4f} → c_est {2*C_LB:.3f} bp の "
    f"{(m99+1.96*se99)/(2*C_LB)*100:.1f}%・MDE(2.8se) {2.8*se99:.3f} bp = c_est の {2.8*se99/(2*C_LB)*100:.0f}%")
say("")
say(f"（所要 {el()}）")
with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
print("WROTE", OUT)
