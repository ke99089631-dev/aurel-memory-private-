# -*- coding: utf-8 -*-
"""
[研究レーン cycle75b 2026-12-01] c75 の結論（「減衰は組成でなく層内＝時代」）への**自分の最重大反証をコードで**

c75 の判定: H75-1（組成説）FAIL。重みシフト項は −0.02 pp で gap_naive −1.16 pp の **1.7%** しか作らない。
→ 私は「減衰は層内（時代/regime）」と書きたくなる。だがその前に自分で潰すべきことが 2 つある。

反証 R1（分解の前提）: **gap そのものが有意でないなら、それを組成と層内に分けるのは分類の誤り**。
  クラスタ se では gap_strat −1.51 / sqrt(0.41²+0.53²) = t −2.25 だが、
  **プラセボ族 sd（候補 142）では t −1.67** ＝ 「水準定義の選択の自由度」を帰無に入れると決着しない。
  → 族の各腕について 在/外 を両方取り、**gap の族 sd** を直接測る。
反証 R2（減衰の固有性）: 「直近 6h レンジ端」固有の減衰か、それとも**どんな水準定義でも 在→外 で同じように減衰するか**。
  後者なら、c73/c75 の減衰は「レンジ端の幾何が消えた」ではなく **双子の x 自体の測り方が時代で変わった**
  （bid 配信・flat 比率・b の拡大・決着率）の一般的な顔で、㊶ 型 7 例目として閉じる。
  → 族（内部点 m 9 本・境界ずらし・無作為群）全部で gap を測り、実測の gap が族の中で外れ値かを見る。
反証 R3（時代の形）: backlog 617 の原文は「2010-15 → 2021-26 で消えた」。
  3 分割（2010-15／2016-20／2021-26H1）で段階的減衰か単発の窓かを見る（㊶ 型の識別）。

事前固定（走る前）: データ・双子・simulate・層・near は c75 と完全同一（seed 20261201）。
  合否: R2 の判定 = **実測 gap が族（内部点 9 本）の gap 分布の外側（|実測| > max|族| かつ 2 sd 超）** なら
        「レンジ端固有の減衰」survived。族の中に埋もれれば **broken（㊶ 型として閉じる）**。
  R1 は数値の併記のみ（判定語を「決着不能」に落とすかどうかの材料）。
出力は data/c75b_decay_is_generic.md のみ。発注・本番編集なし。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c75b_decay_is_generic.md")
rng = np.random.default_rng(20261201)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = float(d["frozen"]["FEED_TOL"]); MAXH = int(d["frozen"]["MAX_HOLD"])
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
TS = z["ts"].astype(np.int64); HI = z["high"]; LO = z["low"]; CL = z["close"]; NB = len(TS)
te = tr["entry_time"].to_numpy(np.int64); ix = np.searchsorted(TS, te)
risk = tr["risk"].to_numpy(float); b = tr["b"].to_numpy(float)
s = np.where(tr["side"].to_numpy() == "BUY", 1.0, -1.0); ft = FT / risk
q = (1 - ft) / (1 + b); jh = tr["jh"].to_numpy(int); N_ = len(tr)

sh = pd.Series(HI); sl = pd.Series(LO)
Hx = sh.rolling(72).max().shift(1).to_numpy(); Lx = sl.rolling(72).min().shift(1).to_numpy()
Hs = sh.rolling(72).max().shift(73).to_numpy(); Ls = sl.rolling(72).min().shift(73).to_numpy()

K = 16; SPAN = 28 * 288; NMAX = 288
FLATB = (HI == LO); HOUR = ((TS // 3600) + 9) % 24
valid = (~FLATB) & (np.arange(NB) >= 2 * NMAX + 2) & (np.arange(NB) <= NB - MAXH - 2)
NF = np.flatnonzero(valid); JS = np.empty((N_, K), np.int64)
for h in range(24):
    NFh = NF[HOUR[NF] == h]; ii = np.flatnonzero(jh == h)
    if len(ii) == 0 or len(NFh) == 0: continue
    lo = np.searchsorted(NFh, np.maximum(ix[ii] - SPAN, 0)); hi = np.searchsorted(NFh, ix[ii] + SPAN)
    for t_, i in enumerate(ii):
        cand = NFh[lo[t_]:hi[t_]]; cand = cand[cand != ix[i]]
        if len(cand) == 0:
            cand = NFh[max(lo[t_] - 50, 0):hi[t_] + 50]; cand = cand[cand != ix[i]]
        JS[i] = cand[rng.integers(0, len(cand), K)]

AR = np.arange(1, MAXH + 1)
def simulate(j, sgn, rk, bb, ftv=FT, chunk=1200):
    M = len(j); out = np.full(M, -1, np.int8)
    for st in range(0, M, chunk):
        sl_ = slice(st, min(M, st + chunk)); jj = j[sl_]; sg = sgn[sl_]; rr = rk[sl_]; bo = bb[sl_]
        idx = jj[:, None] + AR[None, :]; hh = HI[idx]; ll = LO[idx]; ent = CL[jj]
        slv = ent - sg * rr; tpv = ent + sg * bo * rr; buy = sg > 0
        sh_ = np.where(buy[:, None], ll <= (slv + ftv)[:, None], hh >= (slv - ftv)[:, None])
        th_ = np.where(buy[:, None], hh >= (tpv + ftv)[:, None], ll <= (tpv - ftv)[:, None])
        ks = np.where(sh_.any(1), sh_.argmax(1), 10**6); kt = np.where(th_.any(1), th_.argmax(1), 10**6)
        res = np.full(len(jj), -1, np.int8); res[kt < ks] = 1; res[(ks <= kt) & (ks < 10**6)] = 0
        out[sl_] = res
    return out
rp = lambda a: np.repeat(a, K)
Jf = JS.ravel(); sg_f = rp(s); rk_f = rp(risk); b_f = rp(b); ft_f = rp(ft); q_f = rp(q)
RS = simulate(Jf, sg_f, rk_f, b_f)
ent_tw = CL[Jf]; T_tw = ent_tw + sg_f * b_f * rk_f
dec_tw = RS >= 0; x_tw = (RS == 1).astype(float) - q_f
day_tw = TS[Jf] // 86400; yr_tw = pd.to_datetime(TS[Jf], unit="s").year.to_numpy()
hx = Hx[Jf]; lx = Lx[Jf]; R6 = hx - lx; ok = np.isfinite(hx) & np.isfinite(lx) & (R6 > 0)
hs = Hs[Jf]; ls = Ls[Jf]; R6s = hs - ls; oks = np.isfinite(hs) & np.isfinite(ls) & (R6s > 0)
u = np.where(ok, (b_f * rk_f) / np.where(R6 > 0, R6, np.nan), np.nan)
BASE = dec_tw & ok
edges = np.nanquantile(u[BASE], np.linspace(0, 1, 11)); edges[0] = -np.inf; edges[-1] = np.inf
Q = np.full(len(u), -1, np.int64)
Q[np.isfinite(u)] = np.clip(np.searchsorted(edges, u[np.isfinite(u)], side="right") - 1, 0, 9)

def strat_diff(y, g, cl, msk, strat, min_cell=10):
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    st = np.asarray(strat); idx = np.flatnonzero(mm); contrib = np.zeros(len(yy))
    labs = np.unique(st[mm]); labs = labs[labs >= 0]; nq = {}; dq = {}
    for L in labs:
        sel = idx[st[idx] == L]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[L] = len(sel); dq[L] = (yy[g1].mean(), yy[g0].mean(), len(g1), len(g0))
    tot = sum(nq.values())
    if tot == 0: return np.nan, np.nan, np.nan, 0
    delta = 0.0
    for L, n in nq.items():
        w = n / tot; m1, m0, n1, n0 = dq[L]; delta += w * (m1 - m0)
        sel = idx[st[idx] == L]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        contrib[g1] = w * (yy[g1] - m1) / n1; contrib[g0] = -w * (yy[g0] - m0) / n0
    use = np.flatnonzero(contrib != 0); _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
    agg = np.bincount(inv, weights=contrib[use], minlength=inv.max() + 1)
    se = float(np.sqrt((agg ** 2).sum()))
    return delta, se, (delta / se if se > 0 else np.nan), inv.max() + 1

IN = yr_tw <= 2020; OUT_ = yr_tw >= 2021
say(f"# [cycle75b] c75 の結論への自己反証 — 減衰は「レンジ端固有」か「どの水準定義でも起きる」か — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/c75b_decay_is_generic.py・c75 と同一データ/双子/層・seed 20261201)")
say("")

# ---- 腕の定義 ----
arms = {}
arms["実測: 直近 6h 極値（両側 min）"] = ((np.minimum(np.abs(T_tw - hx), np.abs(T_tw - lx)) <= 0.25 * rk_f) & ok, BASE)
for m_ in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
    lvl = lx + m_ * R6
    arms[f"プラセボ 内部点 m={m_:.1f}"] = ((np.abs(T_tw - lvl) <= 0.25 * rk_f) & ok, BASE)
arms["プラセボ 境界ずらし窓（j−144..j−73）"] = ((np.minimum(np.abs(T_tw - hs), np.abs(T_tw - ls)) <= 0.25 * rk_f) & oks & ok,
                                              dec_tw & ok & oks)
say("## 1. 腕ごとの 在／外／gap（u 10 分位 層化・クラスタ = 双子建玉 UTC 日・gap の se は窓独立で sqrt(se²+se²)）")
say("")
say("| 腕 | 在 Δx pp (t) | 外 Δx pp (t) | **gap 在−外 pp** | se_gap | **t_gap** | near 率 在/外 % |")
say("|---|---|---|---|---|---|---|")
G = {}
for nm, (g, bm) in arms.items():
    di, si, ti, _ = strat_diff(x_tw, g, day_tw, bm & IN, Q)
    do, so, to, _ = strat_diff(x_tw, g, day_tw, bm & OUT_, Q)
    gp = di - do; sg_ = float(np.sqrt(si ** 2 + so ** 2)); G[nm] = (gp, sg_, di, do)
    say(f"| {nm} | {100*di:+.2f} ({ti:+.2f}) | {100*do:+.2f} ({to:+.2f}) | **{100*gp:+.2f}** | {100*sg_:.2f} | **{gp/sg_:+.2f}** | "
        f"{100*g[bm&IN].mean():.1f}/{100*g[bm&OUT_].mean():.1f} |")

# 無作為群（較正・5 本）
rnd_gaps = []
for r_ in range(5):
    frac_i = arms["実測: 直近 6h 極値（両側 min）"][0][BASE & IN].mean()
    gr = np.zeros(len(x_tw), bool)
    for msk_, fr in ((BASE & IN, frac_i), (BASE & OUT_, arms["実測: 直近 6h 極値（両側 min）"][0][BASE & OUT_].mean())):
        sel = np.flatnonzero(msk_); gr[rng.choice(sel, int(round(fr * len(sel))), replace=False)] = True
    di, si, _, _ = strat_diff(x_tw, gr, day_tw, BASE & IN, Q)
    do, so, _, _ = strat_diff(x_tw, gr, day_tw, BASE & OUT_, Q)
    rnd_gaps.append(di - do)
say(f"| 負の対照: 無作為群 ×5 | — | — | mean {100*np.mean(rnd_gaps):+.2f} / max\\| \\| {100*np.max(np.abs(rnd_gaps)):.2f} | — | — | — |")
say("")

real = G["実測: 直近 6h 極値（両側 min）"][0]
fam = [v[0] for k, v in G.items() if k.startswith("プラセボ 内部点")]
fam_sd = float(np.std(fam, ddof=1)); fam_max = float(np.max(np.abs(fam)))
say("## 2. R2 判定 — 減衰は「レンジ端固有」か")
say(f"- 実測 gap = **{100*real:+.2f} pp**")
say(f"- 内部点プラセボ族 9 本の gap: 平均 {100*np.mean(fam):+.2f}・sd **{100*fam_sd:.2f}**・max|gap| **{100*fam_max:.2f}**・"
    f"符号 負 {sum(1 for v in fam if v<0)}/9")
say(f"- 族を帰無 sd にした実測 gap の t = **{real/fam_sd:+.2f}**（族中心 {100*np.mean(fam):+.2f} からの偏差では {(real-np.mean(fam))/fam_sd:+.2f}）")
ok_r2 = (abs(real) > fam_max) and (abs(real) > 2 * fam_sd)
say(f"- 事前固定: |実測| > max|族| （{100*abs(real):.2f} > {100*fam_max:.2f} = {abs(real)>fam_max}）∧ |実測| > 2·族 sd "
    f"（> {100*2*fam_sd:.2f} = {abs(real)>2*fam_sd}） → **R2 = {'survived（レンジ端固有）' if ok_r2 else 'BROKEN（どの水準定義でも減衰する＝㊶ 型）'}**")
say("")

# ---- R3: 3 分割 ----
say("## 3. R3 — 時代の形（段階的減衰か単発の窓か）")
say("")
say("| 期間 | n | **Δx pp** | se | **t** | near 率 % | u 中央値 | b̄ |")
say("|---|---|---|---|---|---|---|---|")
g0 = arms["実測: 直近 6h 極値（両側 min）"][0]
for nm, wm in (("2010-2015", (yr_tw <= 2015)), ("2016-2020", (yr_tw >= 2016) & (yr_tw <= 2020)),
               ("2021-2023", (yr_tw >= 2021) & (yr_tw <= 2023)), ("2024-26H1", (yr_tw >= 2024))):
    m = BASE & wm
    dd, ss, tt, _ = strat_diff(x_tw, g0, day_tw, m, Q)
    say(f"| {nm} | {int(m.sum())} | **{100*dd:+.2f}** | {100*ss:.2f} | **{tt:+.2f}** | {100*g0[m].mean():.1f} | "
        f"{np.nanmedian(u[m]):.3f} | {b_f[m].mean():.3f} |")
say("")

# ---- R1: 族 sd 版の gap と判定語 ----
say("## 4. R1 — 分解した gap 自体の決着可能性（候補 142 の適用）")
gi = G["実測: 直近 6h 極値（両側 min）"]
say(f"- gap_strat = {100*gi[0]:+.2f} pp・クラスタ se {100*gi[1]:.2f} → t **{gi[0]/gi[1]:+.2f}**")
say(f"- 同じ gap を**プラセボ族 sd**（{100*fam_sd:.2f} pp）で読むと t **{gi[0]/fam_sd:+.2f}**")
say(f"- → c75 §2 の分解（組成 1.7% / 層内 98.3%）は、**分解される当の gap が保守側の帰無で |t| "
    f"{abs(gi[0]/fam_sd):.2f}** であることを添えて読む必要がある。")
say("")
say(f"（所要 {time.time()-t0:.0f} s）")
