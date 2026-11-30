# -*- coding: utf-8 -*-
"""
[反証レーン 2026-12-01 c 走] 機構の切り分け ＋ c73 の自己 FAIL 判定を正しい帰無で再採点

b 走で判明:
  - c73 が自分の 在 Δμ −0.0257R を殺すのに使ったプラセボ max（m=0.9・−0.0249）は、
    **実 near 群と 57.5% の双子を共有**している（m=0.5 は 2.9%）。帰無でなく部分的な複製。
  - 正しい帰無（オフセット偽極値・gap≈b 条件づけ保存）では 在 −0.0257 は 20 draw の **0 分位**
    （帰無平均 +0.0058・sd 0.0061）。偶年も 0 分位。
  - 在 の負効果は年に対し単調減衰（傾き +0.00256R/年・p 0.005・負 15/17）。

本走の問い（事前固定・この docstring が正本）:
C1（c73 §8-1 の最優先実験を代行）水準密度 m の用量反応。m = δ 以内の水準族の本数
   （L = 極値 72/288/576 の高安 ＋ キリ番 50/100 ＋ 前 JST 日高安 = 10 本）。
   **m=0 の真の対照群**が実際に取れるか（c73 §5 が「無い」と書いた群）。Δμ を m=0/1/2/≥3 で。
C2（機構の決定的切り分け・本走の核心）far 群（= 72 本極値に乗っていない双子）の中で、
   **72 本極値以外の水準に乗っている群 m′≥1 vs 完全な m′=0** を比べる。
   - 水準効果が一般的なら m′≥1 も near と同じ負の Δμ を示す（→ 市場の水準効果）。
   - m′≥1 が平らで 72 本極値だけが負なら、効果は **wallbox.BAND_WIN=48/72 と同じ地平にしか
     宿らない**＝市場の水準ではなく**我々のエンジンの帯窓の影**（反証レーン 11-30 の指摘の系）。
   **判定**: |Δμ(m′≥1 vs m′=0)| < |Δμ(near vs m′=0)|/3 なら「72 本極値限定」＝エンジン地平説。
C3（c73 の事前固定判定の再採点）c73 の合否条件「内部点プラセボ max < |Δμ|/2」を
   (i) 汚染プラセボ込み（c73 原版）(ii) 清浄プラセボのみ m∈{0.3..0.7}（重なり ≤3%）
   (iii) オフセット偽極値帰無 max の 3 通りで採点。結論が変わるか。
C4 各極値地平（72/288/576）単独の Δμ。72 だけが特別かを直接見る。
安全: 読取のみ・発注なし・本番非編集・書込は AUREL_RESEARCH/ のみ。seed 20261201 / 773004。
"""
import json, os, time
import numpy as np, pandas as pd

T_START = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c73_level_free_twin_c.md")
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
NEAR72 = (np.minimum(np.abs(T_tw - hx), np.abs(T_tw - lx)) <= DELTA) & okv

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

# ------------------------------------------------- 水準族 L（10 本）
dayj = (TS + 9 * 3600) // 86400
gh = pd.Series(HI).groupby(dayj).max(); gl = pd.Series(LO).groupby(dayj).min()
HITS = {}
HITS["ex72"] = ((np.abs(T_tw - hx) <= DELTA) | (np.abs(T_tw - lx) <= DELTA)) & okv
for N in (288, 576):
    a_ = pd.Series(HI).rolling(N).max().shift(1).to_numpy()[Jf]
    b2 = pd.Series(LO).rolling(N).min().shift(1).to_numpy()[Jf]
    HITS[f"ex{N}"] = ((np.abs(T_tw - a_) <= DELTA) | (np.abs(T_tw - b2) <= DELTA)) & np.isfinite(a_) & np.isfinite(b2)
for Gr in (50.0, 100.0):
    HITS[f"rd{int(Gr)}"] = np.abs(T_tw - Gr * np.round(T_tw / Gr)) <= DELTA
ph = gh.shift(1).reindex(dayj).to_numpy()[Jf]; pl_ = gl.shift(1).reindex(dayj).to_numpy()[Jf]
HITS["pday"] = ((np.abs(T_tw - ph) <= DELTA) | (np.abs(T_tw - pl_) <= DELTA)) & np.isfinite(ph) & np.isfinite(pl_)

M_ALL = sum(v.astype(np.int8) for v in HITS.values())                 # 水準密度 m（0..6 系統）
M_NO72 = M_ALL - HITS["ex72"].astype(np.int8)                          # 72 本極値を除いた密度 m'
W = {"在 2010-2020": (yr_tw <= 2020) & okv, "外 2021-26H1": (yr_tw >= 2021) & okv,
     "偶年 (b 走で有意)": (yr_tw % 2 == 0) & okv, "近年 2024-26H1": (yr_tw >= 2024) & okv}

say(f"# [REFUTE c73 c 走] 機構の切り分け ＋ c73 自己 FAIL 判定の再採点 — {time.strftime('%Y-%m-%d %H:%M')}")
say("scripts/refute_c73_level_free_twin_c.py")
say("")
say("## C1 — 水準密度 m の用量反応（c73 §8-1 の「最優先」実験を反証レーンが代行）")
say("m = δ 以内にある水準系統の本数（6 系統: 極値 72/288/576・キリ番 50/100・前 JST 日高安）")
say("**c73 §5 が「無い」と書いた m=0 の真の対照群は実在する**（下表 n を参照）")
say("")
say("| 窓 | m=0 の n（対照） | Δμ(m=1 vs m=0) | Δμ(m=2 vs m=0) | Δμ(m≥3 vs m=0) | 単調か |")
say("|---|---|---|---|---|---|")
for wn, wm in W.items():
    base = wm & (M_ALL == 0)
    n0 = int(base.sum()); row = []
    for lo_, hi_ in ((1, 1), (2, 2), (3, 99)):
        grp = wm & (M_ALL >= lo_) & (M_ALL <= hi_)
        msk = base | grp
        a_, s_, t_ = clus_diff(Rst, grp, day_tw, msk)[:3]
        row.append((a_, t_, int(grp.sum())))
    mono = (row[0][0] >= row[1][0] >= row[2][0]) or (row[0][0] <= row[1][0] <= row[2][0])
    say(f"| {wn} | {n0} | {row[0][0]:+.4f} ({row[0][1]:+.2f}) n {row[0][2]} | "
        f"{row[1][0]:+.4f} ({row[1][1]:+.2f}) n {row[1][2]} | {row[2][0]:+.4f} ({row[2][1]:+.2f}) n {row[2][2]} | "
        f"{'はい' if mono else '**いいえ**'} |")
say("")

say("## C2（核心）— 「72 本極値」だけが効くのか、水準一般が効くのか")
say("far 群（72 本極値に乗っていない双子）の中で m′（72 を除いた水準密度）≥1 vs m′=0 を比べる。")
say("| 窓 | (i) near72 vs m′=0・m=0 群 | (ii) **m′≥1 vs m′=0（72 以外の水準）** | 比 (ii)/(i) | 判定 |")
say("|---|---|---|---|---|")
C2 = {}
for wn, wm in W.items():
    pure = wm & (M_ALL == 0)                                 # どの水準にも乗っていない
    n72 = wm & HITS["ex72"]
    o_lv = wm & (~HITS["ex72"]) & (M_NO72 >= 1)              # 72 以外の水準だけに乗っている
    a1, _, t1, k1, k0, _ = clus_diff(Rst, n72, day_tw, pure | n72)
    a2, _, t2, k2, _, _ = clus_diff(Rst, o_lv, day_tw, pure | o_lv)
    ratio = abs(a2) / max(abs(a1), 1e-9)
    C2[wn] = dict(a1=a1, a2=a2, ratio=ratio)
    say(f"| {wn} | {a1:+.4f} (t {t1:+.2f}) n {k1}/{k0} | **{a2:+.4f} (t {t2:+.2f})** n {k2} | {ratio:.2f} | "
        f"{'**72 限定＝エンジン地平説**' if ratio < 1/3 else '水準一般'} |")
say("")

say("## C4 — 各極値地平 単独の Δμ（対照はすべて m=0 の純群）")
say("| 窓 | " + " | ".join(HITS.keys()) + " |")
say("|---|" + "---|" * len(HITS))
for wn, wm in W.items():
    pure = wm & (M_ALL == 0); cells = []
    for k, v in HITS.items():
        grp = wm & v & (M_NO72 + HITS["ex72"].astype(np.int8) >= 1)
        grp = wm & v
        a_, _, t_ = clus_diff(Rst, grp, day_tw, pure | grp)[:3]
        cells.append(f"{a_:+.4f} ({t_:+.1f})")
    say(f"| {wn} | " + " | ".join(cells) + " |")
say("")

say("## C3 — c73 の事前固定合否条件「内部点プラセボ max < |Δμ|/2」を 3 通りの帰無で再採点（在）")
wi = W["在 2010-2020"]
obs, se_i = clus_diff(Rst, NEAR72, day_tw, wi)[:2]
pls = {}
for m in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
    gp = (np.abs(T_tw - (lx + m * (hx - lx))) <= DELTA) & okv
    pls[m] = clus_diff(Rst, gp, day_tw, wi)[0]
all_max = max(abs(v) for v in pls.values())
clean_max = max(abs(pls[m]) for m in (0.3, 0.4, 0.5, 0.6, 0.7))
orng = np.random.default_rng(773004)
off = []
for _ in range(20):
    u = orng.uniform(0.5, 2.0, len(Jf)) * rk_f * np.where(orng.random(len(Jf)) < 0.5, 1.0, -1.0)
    gpp = (np.minimum(np.abs(T_tw - (hx + u)), np.abs(T_tw - (lx + u))) <= DELTA) & okv
    v = clus_diff(Rst, gpp, day_tw, wi)[0]
    if np.isfinite(v): off.append(abs(v))
off_max = max(off)
say(f"- 実測 在 Δμ = **{obs:+.4f}R**・判定閾値 |Δμ|/2 = {abs(obs)/2:.4f}")
say("| 帰無の種類 | max\\|Δμ\\| | 閾値 |Δμ|/2 を超えるか | c73 条件の採点 |")
say("|---|---|---|---|")
for nm, v in (("(i) 内部点 9 本（c73 原版・m=0.1/0.9 は near と 57% 重複）", all_max),
              ("(ii) 清浄内部点のみ m∈{0.3..0.7}（重複 ≤3%）", clean_max),
              ("(iii) オフセット偽極値 20 draw（gap≈b 保存・同一性破壊）", off_max)):
    say(f"| {nm} | {v:.4f} | {'はい' if v >= abs(obs)/2 else 'いいえ'} | **{'FAIL' if v >= abs(obs)/2 else 'PASS'}** |")
say("")
say(f"- 清浄内部点 5 本の値: " + " ／ ".join(f"m={m} {pls[m]:+.4f}" for m in (0.3, 0.4, 0.5, 0.6, 0.7)))
say(f"- 汚染 2 本の値: m=0.1 {pls[0.1]:+.4f}（near 重複 57.4%）／ m=0.9 {pls[0.9]:+.4f}（57.5%・**c73 が引用した max**）")
say("")
say(f"総時間 {time.time()-T_START:.1f} s")
