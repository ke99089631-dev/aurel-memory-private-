# -*- coding: utf-8 -*-
"""
[研究レーン cycle77c 2026-12-02] c77b R1 の決着的な衛生 — 減衰は「層化」か「被覆の落ち」か

c77b R1: 在 Δ=0 の主セルは b×u 層化 −0.0283R (t −3.45) → **b×fav6 層化 −0.0119R (t −0.86)**。
m≥2 も −0.0737 (t −4.32) → −0.0202 (t −0.83)。
しかし b×fav6 の**層被覆は 76%**（b×u は 99.7%）。よって減衰には 2 つの説明がある:
  (H-A) 層化が本当に効いている（＝処置は順方向距離 fav6 の別名）
  (H-B) 被覆が落ちた分だけ**母集団が変わった**（min_cell 10 で落ちた層は fav6 が極端な層＝効果が濃い層）
これは同じ母数で比べれば 1 行で決着する。走る前の予測: **(H-A) が主**（被覆分で説明できるのは半分未満）。

書込は data/c77c_coverage_vs_stratifier.md のみ。既存キャッシュのみ・M5 scan 無し・発注無し・読取専用。
"""
import json, os, time
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c77c_coverage_vs_stratifier.md")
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
jh = tr["jh"].to_numpy(int); N_ = len(tr)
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
Jf = JS.ravel(); sg_f = rp(s); rk_f = rp(risk); b_f = rp(b); ft_f = rp(ft)
RS, RT = simulate(Jf, sg_f, rk_f, b_f)
ent_tw = CL[Jf]; T_tw = ent_tw + sg_f * b_f * rk_f
Rst = np.where(RS == 1, b_f + ft_f, np.where(RS == 0, -(1 - ft_f), RT))
day_tw = TS[Jf] // 86400; yr_tw = pd.to_datetime(TS[Jf], unit="s").year.to_numpy()
hx = Hx72[Jf]; lx = Lx72[Jf]; R6 = hx - lx; h24 = H288[Jf]; l24 = L288[Jf]
ok = np.isfinite(hx) & np.isfinite(lx) & (R6 > 0)
u = np.where(ok, (b_f * rk_f) / np.where(R6 > 0, R6, np.nan), np.nan)
OKM = ok & np.isfinite(h24) & np.isfinite(l24); dd = 0.25 * rk_f
fav6 = np.where(sg_f > 0, hx - ent_tw, ent_tw - lx) / rk_f

def dec10(v, msk, nq=10):
    e = np.nanquantile(v[msk], np.linspace(0, 1, nq + 1)); e[0] = -np.inf; e[-1] = np.inf
    Q = np.full(len(v), -1, np.int64); f = np.isfinite(v)
    Q[f] = np.clip(np.searchsorted(e, v[f], side="right") - 1, 0, nq - 1); return Q

def strat(y, g, msk, stt, cl, min_cell=10):
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    stt = np.asarray(stt); idx = np.flatnonzero(mm); h = np.zeros(len(yy)); used = np.zeros(len(yy), bool)
    labs = np.unique(stt[idx]); labs = labs[labs >= 0]
    nq = {}; dq = {}
    for Lb in labs:
        sel = idx[stt[idx] == Lb]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[Lb] = len(sel); dq[Lb] = (yy[g1].mean(), yy[g0].mean(), g1, g0)
    tot = sum(nq.values())
    if tot == 0: return np.nan, np.nan, np.nan, used, 0.0
    delta = 0.0
    for Lb, n in nq.items():
        w = n / tot; m1, m0, g1, g0 = dq[Lb]
        delta += w * (m1 - m0)
        h[g1] = w * (yy[g1] - m1) / len(g1); h[g0] = -w * (yy[g0] - m0) / len(g0)
        used[g1] = True; used[g0] = True
    use = np.flatnonzero(h != 0)
    _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
    se = float(np.sqrt((np.bincount(inv, weights=h[use]) ** 2).sum()))
    return float(delta), se, (delta / se if se > 0 else np.nan), used, tot / max(int(mm.sum()), 1)

def famf(Tc):
    f6 = (np.minimum(np.abs(Tc - hx), np.abs(Tc - lx)) <= dd) & ok
    f24 = (np.minimum(np.abs(Tc - h24), np.abs(Tc - l24)) <= dd) & np.isfinite(h24) & np.isfinite(l24)
    g50 = np.mod(Tc, 50.0); fgr = np.minimum(g50, 50.0 - g50) <= dd
    return f6, f24, fgr
F6, F24, FGR = famf(T_tw); M0 = F6.astype(int)+F24.astype(int)+FGR.astype(int)
EXT = F6 | F24; CTRL0 = (M0 == 0)
QB = dec10(b_f, OKM); QU = dec10(u, OKM); QF = dec10(fav6, OKM & np.isfinite(fav6))
CELL = QB*10+QU; CELL[(QB < 0)|(QU < 0)] = -1
C_BF = QB*10+QF; C_BF[(QB < 0)|(QF < 0)] = -1
IN = (yr_tw <= 2020) & OKM; OUTW = (yr_tw >= 2021) & OKM

say(f"# [cycle77c] 減衰は層化か被覆か（c77b R1 の決着） — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/c77c_coverage_vs_stratifier.py・既存キャッシュのみ・M5 scan 無し・読取専用)")
say("")
say("手続き: b×fav6 層化で**実際に使われた行**（used）を取り出し、**その同じ行の上で** b×u 層化と層なしを")
say("再計算する。被覆が原因なら b×u も同時に落ちる。層化が原因なら b×u は落ちない。")
say("")
say("| 窓 | 対比 | (1) b×u 全母数 | t | (2) **b×fav6** | t | 被覆 | (3) b×u を **(2) の行に制限** | t | (4) 層なし を (2) の行に制限 | t | 減衰の帰属 |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|")
for wn, wm in (("在", IN), ("外", OUTW)):
    for lab, g in (("極値族 Δ=0", EXT), ("m≥2", M0 >= 2), ("極値族 Δ=+0.6", None)):
        if g is None:
            Tc = T_tw + sg_f * 0.60 * rk_f
            f6, f24, fgr = famf(Tc); g = f6 | f24
            c0 = (f6.astype(int)+f24.astype(int)+fgr.astype(int)) == 0
        else:
            c0 = CTRL0
        sub = wm & (g | c0)
        d1, s1, t1, _, _ = strat(Rst, g, sub, CELL, day_tw)
        d2, s2, t2, used2, cov2 = strat(Rst, g, sub, C_BF, day_tw)
        d3, s3, t3, _, _ = strat(Rst, g, sub & used2, CELL, day_tw)
        d4, s4, t4, _, _ = strat(Rst, g, sub & used2, np.zeros(len(Jf), np.int64), day_tw)
        # 帰属: (1)→(3) が被覆分、(3)→(2) が層化分
        dcov = d3 - d1; dstr = d2 - d3
        att = f"被覆 {dcov:+.4f} / 層化 {dstr:+.4f}"
        if abs(dstr) > 2*abs(dcov): att = "**層化が主** " + att
        elif abs(dcov) > 2*abs(dstr): att = "**被覆が主** " + att
        say(f"| {wn} | {lab} | {d1:+.4f} | {t1:+.2f} | **{d2:+.4f}** | **{t2:+.2f}** | {100*cov2:.0f}% | "
            f"**{d3:+.4f}** | **{t3:+.2f}** | {d4:+.4f} | {t4:+.2f} | {att} |")
say("")
say("## 処置と層化変数の重なり（候補 166 の層化版）")
say("")
say("| 窓 | 量 | 値 |")
say("|---|---|---|")
for wn, wm in (("在", IN), ("外", OUTW)):
    m = wm & (EXT | CTRL0)
    f1 = fav6[m & EXT]; f0 = fav6[m & CTRL0]
    f1 = f1[np.isfinite(f1)]; f0 = f0[np.isfinite(f0)]
    sp = np.sqrt(0.5*(f1.var()+f0.var()))
    bb1 = b_f[m & EXT]
    say(f"| {wn} | fav6 中央値 処置/対照 | {np.median(f1):.3f} / {np.median(f0):.3f}（Cohen d **{(f1.mean()-f0.mean())/sp:+.3f}**） |")
    say(f"| {wn} | b 中央値（＝処置なら fav6 ≈ b が構造的） | {np.median(bb1):.3f} |")
    say(f"| {wn} | 処置 ⟺ \\|fav6 − b\\| ≤ 0.25 の一致率（Jaccard） | "
        f"{float((EXT & (np.abs(fav6-b_f)<=0.25))[m].sum())/max(float((EXT | (np.abs(fav6-b_f)<=0.25))[m].sum()),1):.3f} |")
say("")
say(f"総時間 {time.time()-T0:.1f} s")
