# -*- coding: utf-8 -*-
"""
[反証レーン 2026-12-01 b 走] a 走の結論を**自分で壊しに行く** ＋ プラセボ族の汚染検査

a 走の結果:
  B1 不発火（私の核心仮説は外れ）: 水準族 L（10 本）の far 被覆は f = 13.5〜15.0% しかなく、
    near−far は一様効果の 74〜86% を回復した。→ c73 §5 の懸案は定量的に小さい。
  B2 発火: 陽性対照 ② は x̄（+1.06 pp）で測られ、事前固定統計量 Δx は +0.05 pp しか動かない。
  B3 発火: 族 sd / クラスタ se = 在 1.99× ／ 外 1.04× ／ 近年 0.81×（候補 142 は在だけの読み）。
  B4 発火: 逆分散プール Δμ = −0.0180R (t −3.41)・プラセボプール max 0.0166 < 0.0180。
    別分割の奇/偶年では**外（偶年）Δμ = −0.0202R (t −2.82)**＝c73 の「外 ≈ 0」は時系列分割特有。

B4 が本走の争点。**B4 は私に有利な SE 選択の産物である可能性がある**（a 走 B3 が示した通り、
在ではクラスタ se が族 sd の半分）。走る前に自分の負け筋を書く:

--- 事前固定（b 走・この docstring が正本）---------------------------------------------
S1（自己反証・最重要）: プールを**族 sd を窓 SE として**取り直す。族 sd（在 0.0127／外 0.0098）で
   逆分散プールすると t はどこまで落ちるか。**私の負け条件**: |t| < 2 なら B4 は SE 選択の産物で、
   私は B4 を取り下げる。
S2（プラセボ族の汚染）: 内部点 m = 0.1..0.9 のうち max|Δμ| を出す m を特定する。m = 0.1 / 0.9 は
   lx / hx の近傍なので**実信号を含み得る**（帰無でない）。**c73 の FAIL 判定に有利/不利の両方向**:
   max が端（0.1/0.9）なら c73 は自分の信号で自分を殺した可能性。
S3（正しい帰無 = オフセット極値）: hx/lx を一様乱数 u ∈ [0.5, 2.0]·risk だけずらした偽極値で
   near' を作る。これは「バリアが建玉から 1 スイング先」という gap≈b の条件づけを**保存**し、
   実際の極値との**同一性だけを破壊**する。3 窓 ＋ プール ＋ 偶年。
   **判定**: 偽極値でも −0.02R 級が出るなら 在 の負効果は b−gap 条件づけの機械項で、水準ではない。
S4（日内置換検定・ノンパラ）: 暦日クラスタ内で near ラベルを置換（300 反復）。プール Δμ と
   奇/偶年の偶年セルの**ノンパラ p**、および**5 分割族の max|t| 帰無**（多重検定補正）。
S5（年別）: 在 の負効果は減衰か レジームか（年別 Δμ ＋ 符号カウント）。補遺 D2 に従い
   「16 年一括の数字を edge として読まない」ことを明記した上で、構造帰無としてのみ使う。
安全: 読取のみ・発注なし・本番非編集・書込は AUREL_RESEARCH/ のみ。seed 773002。
"""
import json, os, time
import numpy as np, pandas as pd
from scipy import stats as st_

T_START = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c73_level_free_twin_b.md")
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")

d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = float(d["frozen"]["FEED_TOL"]); MAXH = int(d["frozen"]["MAX_HOLD"])
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
TS = z["ts"].astype(np.int64); HI = z["high"]; LO = z["low"]; CL = z["close"]
NB = len(TS)
te = tr["entry_time"].to_numpy(np.int64); ix = np.searchsorted(TS, te)
risk = tr["risk"].to_numpy(float); b = tr["b"].to_numpy(float)
s = np.where(tr["side"].to_numpy() == "BUY", 1.0, -1.0); ft = FT / risk
q = (1 - ft) / (1 + b); jh = tr["jh"].to_numpy(int); N_ = len(tr)

rng = np.random.default_rng(20261201)
RMAX = pd.Series(HI).rolling(72).max().shift(1).to_numpy(); RMIN = pd.Series(LO).rolling(72).min().shift(1).to_numpy()
K = 16; SPAN_S = 28 * 288; NMAX = 288
FLAT = (HI == LO); HOUR = ((TS // 3600) + 9) % 24
valid = (~FLAT) & (np.arange(NB) >= 2 * NMAX + 2) & (np.arange(NB) <= NB - MAXH - 2)
NF = np.flatnonzero(valid)
JS = np.empty((N_, K), np.int64)
for h in range(24):
    NFh = NF[HOUR[NF] == h]; ii = np.flatnonzero(jh == h)
    if len(ii) == 0 or len(NFh) == 0: continue
    lo = np.searchsorted(NFh, np.maximum(ix[ii] - SPAN_S, 0)); hi = np.searchsorted(NFh, ix[ii] + SPAN_S)
    for t_, i in enumerate(ii):
        cand = NFh[lo[t_]:hi[t_]]; cand = cand[cand != ix[i]]
        if len(cand) == 0:
            cand = NFh[max(lo[t_] - 50, 0):hi[t_] + 50]; cand = cand[cand != ix[i]]
        JS[i] = cand[rng.integers(0, len(cand), K)]

AR = np.arange(1, MAXH + 1)
def simulate(j, sgn, rk, bb, ftv=FT, chunk=1200):
    M = len(j); out = np.full(M, -1, np.int8); rt = np.zeros(M)
    for st in range(0, M, chunk):
        sl_ = slice(st, min(M, st + chunk)); jj = j[sl_]; sg = sgn[sl_]; rr = rk[sl_]; bo = bb[sl_]
        idx = jj[:, None] + AR[None, :]
        hh = HI[idx]; ll = LO[idx]
        ent = CL[jj]; slv = ent - sg * rr; tpv = ent + sg * bo * rr
        buy = sg > 0
        sl_hit = np.where(buy[:, None], ll <= (slv + ftv)[:, None], hh >= (slv - ftv)[:, None])
        tp_hit = np.where(buy[:, None], hh >= (tpv + ftv)[:, None], ll <= (tpv - ftv)[:, None])
        ks = np.where(sl_hit.any(1), sl_hit.argmax(1), 10**6); kt = np.where(tp_hit.any(1), tp_hit.argmax(1), 10**6)
        res = np.full(len(jj), -1, np.int8); res[kt < ks] = 1; res[(ks <= kt) & (ks < 10**6)] = 0
        out[sl_] = res
        rt[sl_] = sg * (CL[jj + MAXH] - ent) / rr
    return out, rt

def rep(a): return np.repeat(a, K)
Jf = JS.ravel(); sg_f = rep(s); rk_f = rep(risk); b_f = rep(b); ft_f = rep(ft); q_f = rep(q)
RS, RT = simulate(Jf, sg_f, rk_f, b_f)
ent_tw = CL[Jf]; T_tw = ent_tw + sg_f * b_f * rk_f
Rst = np.where(RS == 1, b_f + ft_f, np.where(RS == 0, -(1 - ft_f), RT))
day_tw = TS[Jf] // 86400
yr_tw = pd.to_datetime(TS[Jf], unit="s").year.to_numpy()
hx = RMAX[Jf]; lx = RMIN[Jf]; okv = np.isfinite(hx) & np.isfinite(lx)
DELTA = 0.25 * rk_f
G = (np.minimum(np.abs(T_tw - hx), np.abs(T_tw - lx)) <= DELTA) & okv

def clus_diff(y, g, cl, msk):
    yy = np.asarray(y, float)[msk]; gg = np.asarray(g, bool)[msk]; cc = np.asarray(cl)[msk]
    n1 = int(gg.sum()); n0 = int((~gg).sum())
    if n1 < 10 or n0 < 10: return np.nan, np.nan, np.nan, n1, n0, 0
    _, inv = np.unique(cc, return_inverse=True); nc = inv.max() + 1
    y1 = np.bincount(inv, weights=yy * gg, minlength=nc); y0 = np.bincount(inv, weights=yy * (~gg), minlength=nc)
    c1 = np.bincount(inv, weights=gg.astype(float), minlength=nc); c0 = np.bincount(inv, weights=(~gg).astype(float), minlength=nc)
    m1 = yy[gg].mean(); m0 = yy[~gg].mean()
    h = (y1 - c1 * m1) / n1 - (y0 - c0 * m0) / n0
    se = float(np.sqrt((h ** 2).sum()))
    return m1 - m0, se, (m1 - m0) / se if se > 0 else np.nan, n1, n0, nc

Wi = (yr_tw <= 2020) & okv; Wo = (yr_tw >= 2021) & okv; Wr_ = (yr_tw >= 2024) & okv
Wev = (yr_tw % 2 == 0) & okv; Wod = (yr_tw % 2 == 1) & okv
say(f"# [REFUTE c73 b 走] a 走の B4 を自分で壊す ＋ プラセボ族の汚染検査 — {time.strftime('%Y-%m-%d %H:%M')}")
say("scripts/refute_c73_level_free_twin_b.py")
say("")

def iv_pool(vals):
    a = np.array([v[0] for v in vals]); sv = np.array([v[1] for v in vals])
    w = 1 / sv ** 2
    return float((w * a).sum() / w.sum()), float(1 / np.sqrt(w.sum()))

# ---------------------------------------------------------------- S2 プラセボ汚染
say("## S2 — プラセボ族（内部点 m）の汚染検査: どの m が max を出しているか")
say("| 窓 | " + " | ".join(f"m={m}" for m in (0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9)) + " | argmax\\|Δμ\\| |")
say("|---|" + "---|" * 10)
PL = {}
for wn, wm in (("在", Wi), ("外", Wo), ("近年", Wr_), ("偶年", Wev)):
    row = []; vv = []
    for m in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        gp = (np.abs(T_tw - (lx + m * (hx - lx))) <= DELTA) & okv
        dp, sp2 = clus_diff(Rst, gp, day_tw, wm)[:2]
        row.append(f"{dp:+.4f}"); vv.append((dp, sp2, m))
    PL[wn] = vv
    am = max(vv, key=lambda t: abs(t[0]))
    say(f"| {wn} | " + " | ".join(row) + f" | **m={am[2]}** ({am[0]:+.4f}) |")
say("")
say("注: m=0.1 / 0.9 は lx / hx の近傍。|T_tw − lx| ≤ δ の群（= 実 near の片側）と内部点 m=0.1 の群の重なり率を測る:")
for wn, wm in (("在", Wi), ("外", Wo)):
    g01 = (np.abs(T_tw - (lx + 0.1 * (hx - lx))) <= DELTA) & okv
    g09 = (np.abs(T_tw - (lx + 0.9 * (hx - lx))) <= DELTA) & okv
    ov1 = (g01 & G & wm).sum() / max((g01 & wm).sum(), 1)
    ov9 = (g09 & G & wm).sum() / max((g09 & wm).sum(), 1)
    g05 = (np.abs(T_tw - (lx + 0.5 * (hx - lx))) <= DELTA) & okv
    ov5 = (g05 & G & wm).sum() / max((g05 & wm).sum(), 1)
    say(f"- {wn}: m=0.1 の群のうち実 near でもある割合 **{100*ov1:.1f}%** ／ m=0.5 **{100*ov5:.1f}%** ／ m=0.9 **{100*ov9:.1f}%**")
say("")

# ---------------------------------------------------------------- S1 自己反証
say("## S1（自己反証）— プールの SE を族 sd にすると B4 は生き残るか")
di, si, ti = clus_diff(Rst, G, day_tw, Wi)[:3]
do, so, to = clus_diff(Rst, G, day_tw, Wo)[:3]
sdi = np.array([v[0] for v in PL["在"]]).std(ddof=1); sdo = np.array([v[0] for v in PL["外"]]).std(ddof=1)
p_cl, s_cl = iv_pool([(di, si), (do, so)])
p_fa, s_fa = iv_pool([(di, sdi), (do, sdo)])
say(f"| SE の取り方 | 在 se | 外 se | プール Δμ | プール se | t | 判定 |")
say("|---|---|---|---|---|---|---|")
say(f"| クラスタ se（c73・a 走 B4） | {si:.4f} | {so:.4f} | {p_cl:+.4f} | {s_cl:.4f} | **{p_cl/s_cl:+.2f}** | 有意 |")
say(f"| 族 sd（c73 道具 (c)・候補 142） | {sdi:.4f} | {sdo:.4f} | {p_fa:+.4f} | {s_fa:.4f} | **{p_fa/s_fa:+.2f}** | {'有意' if abs(p_fa/s_fa)>=2 else '**null**'} |")
B4_self = abs(p_fa / s_fa) < 2
say(f"- **私の負け条件（|t| < 2）: {'発火 → B4 を取り下げる' if B4_self else '不発火 → B4 維持'}**")
say("")

# ---------------------------------------------------------------- S3 オフセット極値
say("## S3（正しい帰無）— オフセット偽極値（gap≈b の条件づけを保存し、極値との同一性だけ破壊）")
say("u ∼ U[0.5, 2.0]·risk を hx/lx に加えた偽極値で near' を作る。20 draw の分布。")
orng = np.random.default_rng(773002)
say("| 窓 | 実測 Δμ (t) | 偽極値 Δμ 平均 | 偽極値 min..max | 偽極値 sd | 実測の分位 | near' 率 vs 実 near 率 |")
say("|---|---|---|---|---|---|---|")
S3 = {}
for wn, wm, obs in (("在", Wi, di), ("外", Wo, do), ("近年", Wr_, clus_diff(Rst, G, day_tw, Wr_)[0]),
                    ("偶年", Wev, clus_diff(Rst, G, day_tw, Wev)[0])):
    vals = []; rates = []
    for _ in range(20):
        u = orng.uniform(0.5, 2.0, len(Jf)) * rk_f * np.where(orng.random(len(Jf)) < 0.5, 1.0, -1.0)
        gpp = (np.minimum(np.abs(T_tw - (hx + u)), np.abs(T_tw - (lx + u))) <= DELTA) & okv
        dv = clus_diff(Rst, gpp, day_tw, wm)[0]
        if np.isfinite(dv): vals.append(dv); rates.append(gpp[wm].mean())
    a = np.array(vals); pct = (a < obs).mean()
    S3[wn] = a
    say(f"| {wn} | {obs:+.4f} | {a.mean():+.4f} | {a.min():+.4f} .. {a.max():+.4f} | {a.std(ddof=1):.4f} | "
        f"{100*pct:.0f} 分位 | {100*np.mean(rates):.1f}% vs {100*G[wm].mean():.1f}% |")
say("")

# ---------------------------------------------------------------- S4 置換検定
say("## S4 — 暦日クラスタ内 near ラベル置換（300 反復）: ノンパラ p と 5 分割族の max|t|")
NP = 300
prng = np.random.default_rng(773003)
dkey = day_tw.copy()
ordr = np.argsort(dkey, kind="mergesort")
dsorted = dkey[ordr]
bnd = np.flatnonzero(np.r_[True, dsorted[1:] != dsorted[:-1]])
starts = bnd; ends = np.r_[bnd[1:], len(dsorted)]
SPL5 = {
    "c73 原型（外 2021-26H1）": Wo,
    "中点（外 2018-26H1）": (yr_tw >= 2018) & okv,
    "奇/偶（外 = 偶年）": Wev,
    "混合（外 = 補集合）": (~np.isin(yr_tw, [2010, 2011, 2012, 2013, 2018, 2019, 2020, 2021])) & okv,
    "3 分割（外 2022-26H1）": (yr_tw >= 2022) & okv,
}
obs_t = {}; obs_d = {}
for nm, wm in SPL5.items():
    a_, s_, t_ = clus_diff(Rst, G, day_tw, wm)[:3]; obs_t[nm] = t_; obs_d[nm] = a_
obs_pool_t = p_cl / s_cl
perm_pool = np.zeros(NP); perm_max = np.zeros(NP); perm_cells = {nm: np.zeros(NP) for nm in SPL5}
for r in range(NP):
    Gp = np.empty(len(Jf), bool)
    gs = G[ordr]
    out = np.empty(len(gs), bool)
    for a_, b2 in zip(starts, ends):
        blk = gs[a_:b2]
        out[a_:b2] = prng.permutation(blk)
    Gp[ordr] = out
    a1, s1 = clus_diff(Rst, Gp, day_tw, Wi)[:2]; a2, s2 = clus_diff(Rst, Gp, day_tw, Wo)[:2]
    if np.isfinite(a1) and np.isfinite(a2):
        pp, ss = iv_pool([(a1, s1), (a2, s2)]); perm_pool[r] = pp / ss
    ts = []
    for nm, wm in SPL5.items():
        tv = clus_diff(Rst, Gp, day_tw, wm)[2]
        perm_cells[nm][r] = tv
        if np.isfinite(tv): ts.append(abs(tv))
    perm_max[r] = max(ts) if ts else np.nan
say(f"- プール t 実測 **{obs_pool_t:+.2f}**・置換帰無 t の sd {perm_pool.std(ddof=1):.2f}・平均 {perm_pool.mean():+.3f}・"
    f"両側 p = **{(np.abs(perm_pool) >= abs(obs_pool_t)).mean():.4f}**（0/300 なら < 0.0033）")
say("")
say("| 分割（外セル） | 外 Δμ | 外 t | 置換 p（単セル） | 置換 max\\|t\\| 95% | 族補正で有意か |")
say("|---|---|---|---|---|---|")
mx95 = np.nanpercentile(perm_max, 95)
for nm in SPL5:
    pv = (np.abs(perm_cells[nm]) >= abs(obs_t[nm])).mean()
    say(f"| {nm} | {obs_d[nm]:+.4f} | {obs_t[nm]:+.2f} | {pv:.4f} | {mx95:.2f} | "
        f"{'**はい**' if abs(obs_t[nm]) > mx95 else 'いいえ'} |")
say(f"- 置換 max|t| の 95% = **{mx95:.2f}**（5 分割族）・99% = {np.nanpercentile(perm_max, 99):.2f}")
say("")

# ---------------------------------------------------------------- S5 年別
say("## S5 — 年別 Δμ（減衰か レジームか）★補遺 D2: この 16 年の数字は**構造帰無の母数**としてのみ読む。edge ではない。")
rows = []
for y in range(2010, 2027):
    m = (yr_tw == y) & okv
    if m.sum() < 2000: continue
    a_, s_, t_, n1, n0, _ = clus_diff(Rst, G, day_tw, m)
    rows.append((y, a_, t_, n1))
say("| 年 | " + " | ".join(str(r[0]) for r in rows) + " |")
say("|---|" + "---|" * len(rows))
say("| Δμ | " + " | ".join(f"{r[1]:+.3f}" for r in rows) + " |")
say("| t | " + " | ".join(f"{r[2]:+.1f}" for r in rows) + " |")
neg = sum(1 for r in rows if r[1] < 0)
say(f"- 負の年 **{neg}/{len(rows)}**・2010-15 平均 {np.mean([r[1] for r in rows if r[0]<=2015]):+.4f}・"
    f"2016-20 {np.mean([r[1] for r in rows if 2016<=r[0]<=2020]):+.4f}・2021-26 {np.mean([r[1] for r in rows if r[0]>=2021]):+.4f}")
yy = np.array([r[0] for r in rows], float); aa = np.array([r[1] for r in rows])
sl_, ic_, rv_, pv_, se_ = st_.linregress(yy, aa)
say(f"- 年に対する傾き **{sl_:+.5f}R/年 (p {pv_:.3f})** → {'単調減衰の形' if pv_ < 0.1 else '減衰の証拠は弱い'}")
say("")
say(f"総時間 {time.time()-T_START:.1f} s")
