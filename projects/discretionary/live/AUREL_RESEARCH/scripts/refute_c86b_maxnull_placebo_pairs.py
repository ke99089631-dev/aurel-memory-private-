# -*- coding: utf-8 -*-
"""
[REFUTE c86b / 2026-12-07 反証レーン] c86a で出た**自分の破壊**を自分で潰す + 残りの標的
c86a の結果: T0 再現 完全一致／T-A（賭け集合の先読み）は **私の負け**（V1/V0 = 0.994・除外群は 1.1% しかない）／
  T-B・T-C は裾（|dy| の分位で f を絞る）で破壊に見えた。だが Q99.9 は n=291・日クラスタ t=1.26 ＝ **CI が広いだけ**かもしれない。
本スクリプトは順序を逆にする: **まず私の破壊を潰し**、それでも残る部分だけを verdict に書く。

=== 事前固定（seed 20261207R2・数字を見る前） ===
S1 多重検定（私の裾の主張に対する正しい帰無）: 帯 7 本を同時に見る **studentized max** を 2 つの帰無で。
  (a) 巡回シフト サロゲート（288 の整数倍 roll・k=400）＝ c86 と同じ道具。
  (b) **日単位の符号反転（Rademacher・k=2000）** ＝ 日内クラスタを保つ帰無。
  裾の賭けは少数の荒れた日に固まる（n=291 が何日に跨るかを印字）ので、(a) は分散を**過小評価**する見込み。
  判定: studentized max（max_band |G/se_cluster|）が (b) の 95 百分位を超えなければ **私の裾の破壊は消える（私の負け）**。
S2 到達可能性の算術（閉鎖か標本不足か）: break-even |dy|* = c/|β| と、その本数。（c86a で算出済み・ここで再掲）
S3 プラセボ ペア: (i) XAU/US500（重なり 0・別資産） (ii) US100 vs **1 日ずらした** US500。
  判定: 同程度の ρ1(dy)/G が出るなら「相対価値」は汎用の格子の性質で、次元としての中身は無い。
S4 分子と分母の分離（c86 事実 4「比の ρ1 は片脚の 1 桁大きい＝次元を別に測る理由の実証」への直撃）。
S5 頑健性: 暦年別・コスト 2 倍・セッション。
注（c86a からの修正）: リターンは**各銘柄の自分の格子**で差分を取ってから ts 突合で部分集合にする（c86 の load と同一）。
  突合後に差分すると落ちた足の境界でリターンが変わる（本スクリプト初版のバグ・G が 0.0445 と 0.0446 でずれた）。
出力: data/refute_c86b_result.md。読取専用・発注なし・本番編集なし・外部通信なし。
"""
import os, time, datetime as dt
from math import erfc, sqrt
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro"); OUT = os.path.join(ROOT, "data", "refute_c86b_result.md")
L = []; NY = "America/New_York"; KBIN = 5; NSH = 400; NFLIP = 2000
rng = np.random.default_rng(20261207)
def say(s=""):
    print(s, flush=True); L.append(s)
def el(): return f"{time.time()-T0:.1f}s"

say(f"# [REFUTE c86b] 多重検定で自分の破壊を潰す / プラセボ ペア / 分子と分母  {dt.datetime.now():%Y-%m-%d %H:%M}")
say("")

def load(sym):
    """c86 と同一: リターンは自分の格子で差分 → 後で ts 突合して部分集合"""
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    r = np.r_[np.nan, np.diff(np.log(cl))] * 1e4
    return ts, cl, r, np.isfinite(r) & (r != 0)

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

def calendar(tsx):
    tn = pd.to_datetime(tsx, unit="s", utc=True).tz_convert(NY)
    hr = tn.hour.to_numpy(); mn = tn.minute.to_numpy(); wd = tn.weekday.to_numpy(); yr = tn.year.to_numpy()
    did = pd.DatetimeIndex(tn.tz_localize(None).normalize()).to_numpy().astype("datetime64[D]").astype(np.int64)
    trading = (wd <= 4) & ~(hr == 17) & ~((hr == 18) & (mn < 10))
    cash = ((hr * 60 + mn) >= 9 * 60 + 30) & ((hr * 60 + mn) < 16 * 60)
    return yr, did, trading, cash

# ---------------- 母数（c86 と同一） ----------------
tsA0, clA0, rA0, nfA0 = load("US100"); tsB0, clB0, rB0, nfB0 = load("US500")
ts, iA, iB = np.intersect1d(tsA0, tsB0, assume_unique=True, return_indices=True)
clA, rA, nfA = clA0[iA], rA0[iA], nfA0[iA]; rB, nfB = rB0[iB], nfB0[iB]
N = len(ts)
yr, dayid, trading, cash = calendar(ts)
dy = rA - rB
Eok = nfA & nfB & trading & (yr >= 2014) & np.isfinite(dy)
i1 = np.where(Eok & np.r_[Eok[1:], False] & np.r_[np.diff(ts) == 300, False])[0]
IS = i1[(yr[i1] >= 2014) & (yr[i1] <= 2020)]; OS = i1[yr[i1] >= 2021]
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
assert abs(G0 - 0.0446) < 1e-3 and n0 == 338561, "c86 主セルの再現が崩れた"
say(f"- 母数 再確認（c86 と一致）: 外 G {G0:+.4f} bp・se {SE0:.4f}・t {T_0:+.2f}・n {n0}・c_lb {C_LB:.3f} bp  ({el()})")
say("")

# ---------------- S1. 多重検定 ----------------
say("## S1. 私の裾の破壊を 2 つの帰無で潰す（studentized max・帯 7 本）")
say("")
QS = [0.0, 0.5, 0.80, 0.90, 0.95, 0.99, 0.999]
adx = np.abs(dy)
thrs = [(-1.0 if q == 0 else float(np.quantile(adx[IS], q))) for q in QS]
masks = [adx[OS] >= th for th in thrs]
tgt = dy[OS + 1]; dOS = dayid[OS]
obs = np.zeros(len(QS)); obse = np.zeros(len(QS)); obz = np.zeros(len(QS))
ndays = np.zeros(len(QS), int); nb = np.zeros(len(QS), int)
for k, m in enumerate(masks):
    mm, ss, tt, nn = cluster_mean(sgOS[m] * tgt[m], dOS[m])
    obs[k], obse[k], obz[k], nb[k] = mm, ss, tt, nn
    ndays[k] = len(np.unique(dOS[m]))
# (a) cyclic shift
offs = (np.arange(3, 3 + NSH) * 288) % N
nulla = np.empty((NSH, len(QS)))
for j, o in enumerate(offs):
    yroll = np.roll(dy, int(o))[OS + 1]
    for k, m in enumerate(masks):
        nulla[j, k] = float(np.mean(sgOS[m] * yroll[m]))
# (b) day-level sign flip (日内クラスタを保つ)
udays, inv = np.unique(dOS, return_inverse=True)
base = sgOS * tgt
nullb_z = np.empty((NFLIP, len(QS))); nullb_g = np.empty((NFLIP, len(QS)))
for j in range(NFLIP):
    fl = rng.choice(np.array([-1.0, 1.0]), size=len(udays))[inv]
    v = base * fl
    for k, m in enumerate(masks):
        u = v[m]; n = len(u); mu = u.mean()
        S = np.bincount(inv[m], weights=u - mu, minlength=len(udays))
        se = np.sqrt((S ** 2).sum()) / n
        nullb_g[j, k] = mu; nullb_z[j, k] = mu / se if se > 0 else 0.0
say("| 帯 | n | 日数 | 実測 G [bp] | 日クラスタ se | t | 巡回 sd | 日反転 sd | se 比（クラスタ/巡回） |")
say("|---|---|---|---|---|---|---|---|---|")
for k, q in enumerate(QS):
    say(f"| Q{q*100:g} | {nb[k]} | {ndays[k]} | {obs[k]:+.4f} | {obse[k]:.4f} | {obz[k]:+.2f} "
        f"| {nulla[:,k].std(ddof=1):.4f} | {nullb_g[:,k].std(ddof=1):.4f} | {obse[k]/nulla[:,k].std(ddof=1):.2f} |")
say("")
maxz_obs = float(np.nanmax(obz)); maxg_obs = float(obs.max())
p_a = float((nulla.max(1) >= maxg_obs).mean())
p_b_g = float((nullb_g.max(1) >= maxg_obs).mean())
p_b_z = float((nullb_z.max(1) >= maxz_obs).mean())
say(f"- 実測 max G = {maxg_obs:+.4f} bp（Q{QS[int(np.argmax(obs))]*100:g}）・実測 max t = {maxz_obs:+.2f}（Q{QS[int(np.nanargmax(obz))]*100:g}）")
say(f"- (a) 巡回シフト max 帰無: 95 百分位 {np.quantile(nulla.max(1),0.95):+.4f} → **p_max = {p_a:.4f}**")
say(f"- (b) 日反転 max 帰無（G）: 95 百分位 {np.quantile(nullb_g.max(1),0.95):+.4f} → **p_max = {p_b_g:.4f}**")
say(f"- (b) 日反転 max 帰無（studentized t）: 95 百分位 {np.quantile(nullb_z.max(1),0.95):+.2f} → **p_max = {p_b_z:.4f}**")
say(f"- 裾 Q99.9 の賭け {nb[-1]} 本は **{ndays[-1]} 日**にしか跨らない（1 日あたり {nb[-1]/max(ndays[-1],1):.1f} 本）"
    f"＝ 巡回シフトはこのクラスタを壊すので分散を過小評価する。")
surv = [f"Q{QS[k]*100:g}={obs[k]:+.4f}(t{obz[k]:+.2f})" for k in range(len(QS)) if obs[k] > 0.08]
say(f"- H-A の反証条件（真 OOS で 0.08 bp 超）を満たした帯: {surv if surv else 'なし'}")
say("")

# ---------------- S2. 到達可能性（再掲） ----------------
say("## S2. 到達可能性の算術（c86a の再掲・break-even |dy|* = c/|β|）")
say("")
b_os, b_se = cluster_beta(dy[OS], dy[OS + 1], dayid[OS])
sdy = float(np.std(dy[i1]))
say(f"- 外の β = {b_os:+.5f}（日クラスタ se {b_se:.5f}・t {b_os/b_se:+.2f}）・sd(dy) = {sdy:.2f} bp")
say("")
say("| 門 c [bp] | break-even |dy|* [bp] | sd(dy) 倍 | 全標本の本数 | 外の本数 | 年あたり |")
say("|---|---|---|---|---|---|")
for cnm, cval in [("近年 0.844", 0.844), ("裾の条件つき 1.00", 1.00), ("c_lb 1.634", C_LB), ("c_est 3.267", 2 * C_LB)]:
    star = cval / abs(b_os)
    nall = int((adx[i1] >= star).sum())
    say(f"| {cnm} | {star:.1f} | {star/sdy:.1f}× | {nall} | {int((adx[OS]>=star).sum())} | {nall/12.5:.1f} |")
say("")
say("| 帯 | n | 帯内 β（日クラスタ se） | t |")
say("|---|---|---|---|")
for q in [0.0, 0.90, 0.99]:
    th = -1.0 if q == 0 else float(np.quantile(adx[IS], q))
    s = OS[adx[OS] >= th]
    bb, bse = cluster_beta(dy[s], dy[s + 1], dayid[s])
    say(f"| Q{q*100:g} | {len(s)} | {bb:+.5f} ({bse:.5f}) | {bb/bse:+.2f} |")
say("")

# ---------------- S3. プラセボ ペア ----------------
say("## S3. プラセボ ペア（「重なり合うバスケットの相対価値」に中身はあるか）")
say("")
def recipe(d, E, tsx, yrx, didx, label):
    ii = np.where(E & np.r_[E[1:], False] & np.r_[np.diff(tsx) == 300, False])[0]
    I_ = ii[(yrx[ii] >= 2014) & (yrx[ii] <= 2020)]; O_ = ii[yrx[ii] >= 2021]
    if len(I_) < 5000 or len(O_) < 5000: return None
    cu = np.quantile(d[I_], np.arange(1, KBIN) / KBIN)
    sg = np.array([np.sign(d[I_ + 1][np.digitize(d[I_], cu) == k].mean()) for k in range(KBIN)])
    m, se, t, n = cluster_mean(sg[np.digitize(d[O_], cu)] * d[O_ + 1], didx[O_])
    return dict(lab=label, n=n, r1=float(np.corrcoef(d[O_], d[O_ + 1])[0, 1]),
                cov=float(np.cov(d[O_], d[O_ + 1])[0, 1]), var=float(np.var(d[O_])), G=m, se=se, t=t)

rows = [recipe(dy, Eok, ts, yr, dayid, "**本物 US100−US500**")]
# (ii) US500 を 1 日（288 本）ずらす
rB_sh = np.roll(rB, 288); nfB_sh = np.roll(nfB, 288)
d_sh = rA - rB_sh
rows.append(recipe(d_sh, nfA & nfB_sh & trading & (yr >= 2014) & np.isfinite(d_sh), ts, yr, dayid,
                   "プラセボ: US100 − US500(1日ずらし)"))
# (i) XAU/US500（重なり 0）
tsG0, clG0, rG0, nfG0 = load("XAU")
tsc, jG, jB2 = np.intersect1d(tsG0, tsB0, assume_unique=True, return_indices=True)
rG_, nfG_ = rG0[jG], nfG0[jG]; rB2_, nfB2_ = rB0[jB2], nfB0[jB2]
yr2, did2, tr2, _ = calendar(tsc)
d_gx = rG_ - rB2_
rows.append(recipe(d_gx, nfG_ & nfB2_ & tr2 & (yr2 >= 2014) & np.isfinite(d_gx), tsc, yr2, did2,
                   "プラセボ: XAU − US500（重なり 0）"))
# 片脚（c86 2b と同じ: 賭け集合はペアの適格足＝比較可能にする）
for nm, rr in [("片脚 a = US100（同じ賭け集合）", rA), ("片脚 b = US500（同じ賭け集合）", rB)]:
    cu = np.quantile(rr[IS], np.arange(1, KBIN) / KBIN)
    sg = np.array([np.sign(rr[IS + 1][np.digitize(rr[IS], cu) == k].mean()) for k in range(KBIN)])
    m, se, t, n = cluster_mean(sg[np.digitize(rr[OS], cu)] * rr[OS + 1], dayid[OS])
    rows.append(dict(lab=nm, n=n, r1=float(np.corrcoef(rr[OS], rr[OS + 1])[0, 1]),
                     cov=float(np.cov(rr[OS], rr[OS + 1])[0, 1]), var=float(np.var(rr[OS])), G=m, se=se, t=t))
say("| 系列 | 外 n | ρ1 | Cov_lag1 [bp²] | Var [bp²] | per-bet G [bp] | se | t |")
say("|---|---|---|---|---|---|---|---|")
for r in rows:
    if r is None: continue
    say(f"| {r['lab']} | {r['n']} | {r['r1']:+.4f} | {r['cov']:+.3f} | {r['var']:.1f} | {r['G']:+.4f} | {r['se']:.4f} | {r['t']:+.2f} |")
say("")

# ---------------- S4. 分子と分母 ----------------
say("## S4. c86 事実 4 の直撃: 「比の ρ1 は片脚の 1 桁大きい」は分子か分母か")
say("")
cov_dy = float(np.cov(dy[OS], dy[OS + 1])[0, 1]); var_dy = float(np.var(dy[OS]))
cov_a = float(np.cov(rA[OS], rA[OS + 1])[0, 1]); var_a = float(np.var(rA[OS]))
cov_b = float(np.cov(rB[OS], rB[OS + 1])[0, 1]); var_b = float(np.var(rB[OS]))
say("| 系列 | Cov_lag1 [bp²]（取れる量の素） | Var [bp²] | ρ1 = Cov/Var |")
say("|---|---|---|---|")
for nm, cv, vv in [("比 dy", cov_dy, var_dy), ("US100 (a)", cov_a, var_a), ("US500 (b)", cov_b, var_b)]:
    say(f"| {nm} | {cv:+.3f} | {vv:.1f} | {cv/vv:+.5f} |")
say("")
say(f"- 分子: |Cov(dy)|/|Cov(b)| = **{abs(cov_dy)/abs(cov_b):.2f} 倍**／分母: Var(dy)/Var(b) = **{var_dy/var_b:.3f} 倍**。")
say(f"- ρ1 の比 {abs(cov_dy/var_dy)/abs(cov_b/var_b):.1f} 倍は **ほぼ全部 分母**（分散が {var_b/var_dy:.2f} 倍に縮む）。")
say("")

# ---------------- S5. 頑健性 ----------------
say("## S5. 頑健性: 暦年別・コスト 2 倍")
say("")
say("| 年 | n | G [bp] | se | t |")
say("|---|---|---|---|---|")
sgn = 0; nyv = 0
for y in range(2021, 2027):
    s = OS[yr[OS] == y]
    if len(s) < 500: continue
    m, se, t, n = cluster_mean(sgIS[np.digitize(dy[s], cuts)] * dy[s + 1], dayid[s])
    nyv += 1; sgn += int(m > 0)
    say(f"| {y} | {n} | {m:+.4f} | {se:.4f} | {t:+.2f} |")
say("")
say(f"- 符号の安定: {sgn}/{nyv} 年で正。")
say(f"- コスト 2 倍（c_est {2*C_LB:.3f} bp）: f=1 の 95% 上限/門 = {(G0+1.96*SE0)/(2*C_LB)*100:.2f}%"
    f"／裾 Q99.9 の 95% 上限 {obs[-1]+1.96*obse[-1]:+.3f} bp = c_est の {(obs[-1]+1.96*obse[-1])/(2*C_LB)*100:.1f}%"
    f"・MDE(2.8se) {2.8*obse[-1]:.3f} bp = c_est の {2.8*obse[-1]/(2*C_LB)*100:.0f}%")
say("")
say(f"（所要 {el()}）")
with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
print("WROTE", OUT)
