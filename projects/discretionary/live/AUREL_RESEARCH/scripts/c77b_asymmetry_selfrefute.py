# -*- coding: utf-8 -*-
"""
[研究レーン cycle77b 2026-12-02] 同サイクル内の自己反証（補遺 C）— c77 の位置プロファイルの
**非対称性**を自分で壊しにいく。

c77 §2 が出した予想外の形（走る前に予測していなかった）:
  Δ>0（水準が**目標より先**）側は Δ=+0.60·risk まで効果が残る（在 −0.0190R・t −2.05・Jaccard 0.061）
  Δ<0（水準が**経路の内側**）側は Δ=−0.30 で 0 になる（−0.0012R・t −0.15）
→ 「水準が目標バリアに**一致する**こと」の効果なら ±対称でなければならない。非対称なら推定量は
  「水準の同一性」ではなく **方向つきの幾何（entry から順方向 6h/24h 極値までの距離 ÷ risk が b 以上か）**
  を測っている疑いが強い。c77 の層化は b×u（u = b·risk / R6・R6 = 全レンジ）で、**順方向の距離次元は
  押さえていない**（反証 c76 B2 は Δ=0 でのみ fav6 層化を試し生存を報告したが、**プロファイルの
  非対称性に対しては誰も試していない**）。

走る前の予測（事前固定・本 docstring が正本）
  R1 予測（本命・私は自分の主結果を疑う）: b×fav6 層化（fav6 = 順方向 6h 極値距離 ÷ risk）を入れると
    **Δ>0 側の尾が落ちて Δ=0 付近だけが残る**（非対称が消える）。消えれば c77 の形は幾何の別名。
  R2 予測: 非対称統計 A = Δμ(+0.6) − Δμ(−0.6) は 在で |t| ≥ 2（共分散を影響関数で取る）。
  R3 予測: 在 m≥2 の −0.0737R（コスト床の 2.62×）は 2 族の**組合せ**に局在せず、
    交互分割（暦月 奇偶）で両半が同符号。
  R4 予測（較正の訂正）: c77 §6 の無作為群 |t| 平均 0.65／0.59 は **iid 割付**の群なので
    日クラスタ se に対して保守的に見えるだけ。**日水準で割り付けた無作為群**なら |t| 平均 ≈ 1。
    → 候補 162 に従い c77 の t を再スケールしない根拠を数字で出す。

データ・seed・規約は c77 と完全同一（M5 scan 無し・外部通信無し・発注無し・読取専用）。
書込は data/c77b_asymmetry_selfrefute.md のみ。
"""
import json, os, time
import numpy as np, pandas as pd
from scipy import stats as st

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c77b_asymmetry_selfrefute.md")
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
te = tr["entry_time"].to_numpy(np.int64); ix = np.searchsorted(TS, te); assert (TS[ix] == te).all()
risk = tr["risk"].to_numpy(float); b = tr["b"].to_numpy(float)
s = np.where(tr["side"].to_numpy() == "BUY", 1.0, -1.0); ft = FT / risk
q = (1 - ft) / (1 + b); jh = tr["jh"].to_numpy(int); N_ = len(tr)
FLATB = (HI == LO); HOUR = ((TS // 3600) + 9) % 24
sh = pd.Series(HI); sl_ = pd.Series(LO)
Hx72 = sh.rolling(72).max().shift(1).to_numpy(); Lx72 = sl_.rolling(72).min().shift(1).to_numpy()
H288 = sh.rolling(288).max().shift(1).to_numpy(); L288 = sl_.rolling(288).min().shift(1).to_numpy()
K = 16; SPAN_S = 28 * 288; NMAX = 288
valid = (~FLATB) & (np.arange(NB) >= 2 * NMAX + 2) & (np.arange(NB) <= NB - MAXH - 2)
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
    for st0 in range(0, M, chunk):
        sc = slice(st0, min(M, st0 + chunk)); jj = j[sc]; sg = sgn[sc]; rr = rk[sc]; bo = bb[sc]
        idx = jj[:, None] + AR[None, :]; hh = HI[idx]; ll = LO[idx]; ent = CL[jj]
        slv = ent - sg * rr; tpv = ent + sg * bo * rr; buy = sg > 0
        shh = np.where(buy[:, None], ll <= (slv + ftv)[:, None], hh >= (slv - ftv)[:, None])
        thh = np.where(buy[:, None], hh >= (tpv + ftv)[:, None], ll <= (tpv - ftv)[:, None])
        ks = np.where(shh.any(1), shh.argmax(1), 10**6); kt = np.where(thh.any(1), thh.argmax(1), 10**6)
        res = np.full(len(jj), -1, np.int8); res[kt < ks] = 1; res[(ks <= kt) & (ks < 10**6)] = 0
        out[sc] = res; rt[sc] = sg * (CL[jj + MAXH] - ent) / rr
    return out, rt
rp = lambda a: np.repeat(a, K)
Jf = JS.ravel(); sg_f = rp(s); rk_f = rp(risk); b_f = rp(b); ft_f = rp(ft); q_f = rp(q)
PAR = np.repeat(np.arange(N_), K)
RS, RT = simulate(Jf, sg_f, rk_f, b_f)
ent_tw = CL[Jf]; T_tw = ent_tw + sg_f * b_f * rk_f
dec_tw = RS >= 0
Rst = np.where(RS == 1, b_f + ft_f, np.where(RS == 0, -(1 - ft_f), RT))
day_tw = TS[Jf] // 86400; yr_tw = pd.to_datetime(TS[Jf], unit="s").year.to_numpy()
mon_tw = pd.to_datetime(TS[Jf], unit="s").month.to_numpy()
hx = Hx72[Jf]; lx = Lx72[Jf]; R6 = hx - lx; h24 = H288[Jf]; l24 = L288[Jf]
ok = np.isfinite(hx) & np.isfinite(lx) & (R6 > 0)
u = np.where(ok, (b_f * rk_f) / np.where(R6 > 0, R6, np.nan), np.nan)
OKM = ok & np.isfinite(h24) & np.isfinite(l24)
dd = 0.25 * rk_f
# 方向つき幾何（c77 の層化が押さえていない次元）
fav6 = np.where(sg_f > 0, hx - ent_tw, ent_tw - lx) / rk_f
fav24 = np.where(sg_f > 0, h24 - ent_tw, ent_tw - l24) / rk_f
adv6 = np.where(sg_f > 0, ent_tw - lx, hx - ent_tw) / rk_f

def dec10(v, msk, nq=10):
    e = np.nanquantile(v[msk], np.linspace(0, 1, nq + 1)); e[0] = -np.inf; e[-1] = np.inf
    Q = np.full(len(v), -1, np.int64); f = np.isfinite(v)
    Q[f] = np.clip(np.searchsorted(e, v[f], side="right") - 1, 0, nq - 1); return Q

def strat_h(y, g, msk, strat, min_cell=10):
    """層サイズ重みの群差 + **影響関数ベクトル h**（共分散を取るため）"""
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    stt = np.asarray(strat); idx = np.flatnonzero(mm); h = np.zeros(len(yy))
    labs = np.unique(stt[idx]); labs = labs[labs >= 0]
    nq = {}; dq = {}
    for Lb in labs:
        sel = idx[stt[idx] == Lb]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[Lb] = len(sel); dq[Lb] = (yy[g1].mean(), yy[g0].mean(), g1, g0)
    tot = sum(nq.values())
    if tot == 0: return np.nan, np.nan, np.nan, h, 0.0
    delta = 0.0
    for Lb, n in nq.items():
        w = n / tot; m1, m0, g1, g0 = dq[Lb]
        delta += w * (m1 - m0)
        h[g1] = w * (yy[g1] - m1) / len(g1); h[g0] = -w * (yy[g0] - m0) / len(g0)
    return float(delta), h, tot / max(int(mm.sum()), 1), None, None

def clse(h, cl):
    use = np.flatnonzero(h != 0)
    _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
    return float(np.sqrt((np.bincount(inv, weights=h[use]) ** 2).sum()))

def est(y, g, msk, strat, cl=None):
    cl = day_tw if cl is None else cl
    dmu, h, cov, _, _ = strat_h(y, g, msk, strat)
    se = clse(h, cl)
    return dmu, se, (dmu / se if se > 0 else np.nan), h, cov

def fam(Tc):
    f6 = (np.minimum(np.abs(Tc - hx), np.abs(Tc - lx)) <= dd) & ok
    f24 = (np.minimum(np.abs(Tc - h24), np.abs(Tc - l24)) <= dd) & np.isfinite(h24) & np.isfinite(l24)
    g50 = np.mod(Tc, 50.0); fgr = np.minimum(g50, 50.0 - g50) <= dd
    return f6, f24, fgr

F6, F24, FGR = fam(T_tw); M0 = F6.astype(int) + F24.astype(int) + FGR.astype(int)
EXT = F6 | F24; CTRL0 = (M0 == 0)
QB = dec10(b_f, OKM); QU = dec10(u, OKM); QF = dec10(fav6, OKM & np.isfinite(fav6))
QF24 = dec10(fav24, OKM & np.isfinite(fav24)); QA = dec10(adv6, OKM & np.isfinite(adv6))
CELL = QB*10 + QU; CELL[(QB < 0) | (QU < 0)] = -1
C_BF = QB*10 + QF; C_BF[(QB < 0) | (QF < 0)] = -1
C_BF24 = QB*10 + QF24; C_BF24[(QB < 0) | (QF24 < 0)] = -1
C_FA = QF*10 + QA; C_FA[(QF < 0) | (QA < 0)] = -1
IN = (yr_tw <= 2020) & OKM; OUTW = (yr_tw >= 2021) & OKM
WN = (("在", IN), ("外", OUTW))

say(f"# [cycle77b] 位置プロファイルの非対称性を自分で壊す（補遺 C） — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/c77b_asymmetry_selfrefute.py・事前固定は docstring が正本・seed 20261201・既存キャッシュのみ)")
say("")

# ========== R1: 方向つき幾何での層化 ==========
say("## R1 — [本命の自己反証] 順方向距離 fav6 を層化に入れると Δ>0 側の尾は残るか")
say("")
say("fav6 = (順方向 6h 極値 − entry) ÷ risk。処置の定義は「水準が T_sh の ±0.25·risk 以内」なので、")
say("Δ>0 の腕は構造的に **fav6 ≈ b + Δ** を選ぶ。これが尾の正体なら層化で消える。")
say("")
say("| 窓 | Δ | b×u(c77 主) Δμ | t | **b×fav6 100 セル** | t | 被覆 | **b×fav24** | t | fav6×adv6 | t |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
OFF = [0.0, 0.20, -0.20, 0.40, -0.40, 0.60, -0.60, 1.00, -1.00]
R1 = {}
for wn, wm in WN:
    for D in OFF:
        Tc = T_tw + sg_f * D * rk_f
        f6, f24, fgr = fam(Tc); g = f6 | f24; c0 = (f6.astype(int)+f24.astype(int)+fgr.astype(int)) == 0
        sub = wm & (g | c0)
        d0, s0, t0_, _, _ = est(Rst, g, sub, CELL)
        d1, s1, t1_, _, cv = est(Rst, g, sub, C_BF)
        d2, s2, t2_, _, _ = est(Rst, g, sub, C_BF24)
        d3, s3, t3_, _, _ = est(Rst, g, sub, C_FA)
        R1[(wn, D)] = (d0, t0_, d1, t1_)
        say(f"| {wn} | {D:+.2f} | {d0:+.4f} | {t0_:+.2f} | **{d1:+.4f}** | **{t1_:+.2f}** | {100*cv:.0f}% | "
            f"{d2:+.4f} | {t2_:+.2f} | {d3:+.4f} | {t3_:+.2f} |")
say("")
for wn, _ in WN:
    a = np.array([R1[(wn, D)][2] for D in (0.20, 0.40, 0.60)])
    bb = np.array([R1[(wn, D)][2] for D in (-0.20, -0.40, -0.60)])
    a0 = np.array([R1[(wn, D)][0] for D in (0.20, 0.40, 0.60)])
    b0 = np.array([R1[(wn, D)][0] for D in (-0.20, -0.40, -0.60)])
    say(f"- {wn}: b×u 層化での 片側平均 Δ>0 **{a0.mean():+.4f}** vs Δ<0 **{b0.mean():+.4f}**（非対称 {a0.mean()-b0.mean():+.4f}）"
        f"→ b×fav6 層化では Δ>0 **{a.mean():+.4f}** vs Δ<0 **{bb.mean():+.4f}**（非対称 {a.mean()-bb.mean():+.4f}）")
say("")

# ========== R2: 非対称統計の se（影響関数の共分散） ==========
say("## R2 — 非対称統計 A = Δμ(+0.6) − Δμ(−0.6) の se（影響関数の共分散で正しく取る）")
say("")
say("| 窓 | 層化 | Δμ(+0.6) | Δμ(−0.6) | **A** | se(A) | **t(A)** | ρ(h₊,h₋) |")
say("|---|---|---|---|---|---|---|---|")
for wn, wm in WN:
    for sn, S in (("b×u（c77 主）", CELL), ("b×fav6", C_BF)):
        hs = {}
        for D in (0.60, -0.60):
            Tc = T_tw + sg_f * D * rk_f
            f6, f24, fgr = fam(Tc); g = f6 | f24; c0 = (f6.astype(int)+f24.astype(int)+fgr.astype(int)) == 0
            dmu, se_, t_, h, _ = est(Rst, g, wm & (g | c0), S)
            hs[D] = (dmu, se_, h)
        hp = hs[0.60][2] - hs[-0.60][2]
        se_a = clse(hp, day_tw); A = hs[0.60][0] - hs[-0.60][0]
        use = (hs[0.60][2] != 0) | (hs[-0.60][2] != 0)
        _, inv = np.unique(day_tw[use], return_inverse=True)
        a1 = np.bincount(inv, weights=hs[0.60][2][use]); a2 = np.bincount(inv, weights=hs[-0.60][2][use])
        rho = float(np.corrcoef(a1, a2)[0, 1])
        say(f"| {wn} | {sn} | {hs[0.60][0]:+.4f} | {hs[-0.60][0]:+.4f} | **{A:+.4f}** | {se_a:.4f} | "
            f"**{A/se_a:+.2f}** | {rho:+.3f} |")
say("")

# ========== R3: m≥2 の中身と交互分割 ==========
say("## R3 — 在 m≥2 の −0.0737R（コスト床 2.62×）は何の組合せか・交互分割で両半同符号か")
say("")
PAIRS = (("6h ∧ 24h", F6 & F24), ("6h ∧ グリッド", F6 & FGR), ("24h ∧ グリッド", F24 & FGR),
         ("3 族すべて", F6 & F24 & FGR), ("m≥2", M0 >= 2))
say("| 窓 | 組合せ | 該当率 % | Δμ(R\\*) b×u | t | **b×fav6** | t |")
say("|---|---|---|---|---|---|---|")
for wn, wm in WN:
    for pn, g in PAIRS:
        sub = wm & (g | CTRL0)
        if int((sub & g).sum()) < 200:
            say(f"| {wn} | {pn} | {100*float(g[wm].mean()):.2f} | n<200 | — | — | — |"); continue
        d0, s0, t0_, _, _ = est(Rst, g, sub, CELL)
        d1, s1, t1_, _, _ = est(Rst, g, sub, C_BF)
        say(f"| {wn} | {pn} | {100*float(g[wm].mean()):.2f} | {d0:+.4f} | {t0_:+.2f} | **{d1:+.4f}** | {t1_:+.2f} |")
say("")
ym = yr_tw.astype(np.int64)*100 + mon_tw.astype(np.int64)
umo = np.unique(ym); rk_ = {v: k for k, v in enumerate(umo)}
par_m = np.array([rk_[v] % 2 for v in ym])
say("| 半分（暦月 奇偶・両半に全 era） | 対比 | Δμ b×u | t | n |")
say("|---|---|---|---|---|")
for pn, pv in (("偶数月", 0), ("奇数月", 1)):
    for lab, g in (("極値族", EXT), ("m≥2", M0 >= 2)):
        sub = OKM & (par_m == pv) & (g | CTRL0)
        d0, s0, t0_, _, _ = est(Rst, g, sub, CELL)
        say(f"| {pn} | {lab} | {d0:+.4f} | {t0_:+.2f} | {int(sub.sum())} |")
say("")

# ========== R4: 較正（日水準で割り付けた無作為群） ==========
say("## R4 — 較正の訂正: c77 §6 の無作為群 \\|t\\| 平均 0.65 は iid 割付の産物か")
say("")
say("実処置（水準）は**日水準の特徴**なので、較正に使う無作為群も日水準で割り付けねばならない。")
say("")
say("| 窓 | 割付 | 腕数 | \\|t\\| 平均 | \\|t\\| sd | max\\|t\\| | \\|t\\|≥2 の率 | 名目 5% の実効 |")
say("|---|---|---|---|---|---|---|---|")
for wn, wm in WN:
    sub0 = wm & (EXT | CTRL0); pr = float(EXT[sub0].mean())
    days = np.unique(day_tw[wm]); B = 40
    for an in ("iid 行", "**日水準**"):
        ts = []
        for _ in range(B):
            if an == "iid 行":
                gr = rng.random(len(Jf)) < pr
            else:
                sel = set(days[rng.random(len(days)) < pr].tolist())
                gr = np.isin(day_tw, list(sel)) if len(sel) else np.zeros(len(Jf), bool)
            sub = wm & (gr | ~gr)
            d0, s0, t0_, _, _ = est(Rst, gr, wm, CELL)
            if np.isfinite(t0_): ts.append(abs(t0_))
        ts = np.array(ts)
        say(f"| {wn} | {an} | {len(ts)} | **{ts.mean():.2f}** | {ts.std(ddof=1):.2f} | {ts.max():.2f} | "
            f"{100*float((ts>=2).mean()):.0f}% | {100*float((ts>=1.96).mean()):.0f}% |")
say("")

# ========== 判定 ==========
say("## 判定（R1〜R4・予測の的中）")
say("")
a_in = np.array([R1[("在", D)][2] for D in (0.20, 0.40, 0.60)])
a0_in = np.array([R1[("在", D)][0] for D in (0.20, 0.40, 0.60)])
d0_bf = R1[("在", 0.0)][2]; d0_bu = R1[("在", 0.0)][0]
say(f"- **R1（本命）**: Δ>0 側の尾の平均は b×u で {a0_in.mean():+.4f}R → b×fav6 で **{a_in.mean():+.4f}R**"
    f"（Δ=0 自体は {d0_bu:+.4f} → {d0_bf:+.4f}）。私の予測「尾が落ちて非対称が消える」は "
    f"**{'的中' if abs(a_in.mean()) < 0.5*abs(a0_in.mean()) else '外れ'}**。")
say(f"- 以上はすべて 既存キャッシュのみ・M5 scan なし・発注なし・読取専用。")
say("")
say(f"総時間 {time.time()-T0:.1f} s")
