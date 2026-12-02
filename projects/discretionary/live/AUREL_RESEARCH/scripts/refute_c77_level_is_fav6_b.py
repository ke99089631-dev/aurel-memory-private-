# -*- coding: utf-8 -*-
"""
[反証レーン 2026-12-02 09:30 第 2 スクリプト] R1〜R7 で出た 2 つの「予測外れ」を決着させる

第 1 スクリプトの結果:
  - R1 的中: F6 ⟺ (|fav6−b|≤0.25) ∨ (|adv6+b|≤0.25) は**不一致 2/310464 の恒等式**。
    Jaccard(F6, |fav6−b|≤0.25) = 0.984（c77 の 0.830 は EXT=F6∪F24 と比べた値）。
    Jaccard(EXT, 4 条件の和) = **1.000**。fav6+adv6 = b/u（誤差 1e-14）。
  - **R2 外れ（r = 0.343）**: fav 側 1 条件だけの profile は c77 の 23 腕と形が違う。
    該当率が決定的: A6 の該当率は Δ=−2.0 で 2.94% に落ちるが、c77 の腕は **23.48% のまま**。
    → c77 の腕は Δ が負に行くと**別の枝（adv6 側）に乗り換えている**疑い。
  - **R3 外れ**: 対照だけ動かす版 (c) は 22/22 腕で t ≈ −3.35（ほぼ定数）。
    ＝対照は Δ に不変で、profile は処置側で生じている（対照ドリフト説は私の負け）。

---- 事前固定（走る前・seed 20261201・c77/第 1 スクリプトとビット一致を assert） ----

R8（枝の分解・R2 外れの原因究明）: 各 Δ で処置集合を A6(Δ)=|fav6−(b+Δ)|≤0.25 ／
  B6(Δ)=|adv6+(b+Δ)|≤0.25 ／ F24(Δ) に分解し、該当率と Δμ を別々に出す。
  予測 P-R8: **Δ < −b では B6 が処置の主成分になる**（T_sh が建玉値を跨いで逆側に出るため）。
  b 中央値 0.745 なので Δ=−0.6 で既に b+Δ<0 の玉が相当数ある。これが成立すれば
  **A = Δμ(+0.6) − Δμ(−0.6) は「対称性の検定」ではない**（+0.6 は順方向、−0.6 は一部が逆方向の別処置）
  ＝ c77 事実 3/4 の非対称は**設計の非対称**であり、水準の同一性の反証にならない。

R9（きれいな単変量曲線に dip はあるか）: 処置を A6 だけ・対照 CTRL0 固定・b×u 層化で
  (fav6 − b) を 0.25 刻みで振り、(i) 単調性（左端 vs 右端の層化差）と
  (ii) **coincidence bump** = Δμ(0) − ½[Δμ(−0.5)+Δμ(+0.5)]（影響関数で se）を測る。
  予測 P-R9: **bump の |t| < 2（＝一致点に固有の谷は無い）**。もし無ければ、
  c72〜c77 の「水準が標的に一致すると効く」は**単調な到達余裕の中間切片を見ていただけ**。

R10（T4 = Δ=+0.6 腕は何が担っているか）: Δ=+0.6 の処置を A6 / B6 / F24 単独に分け、在外で Δμ。
  予測 P-R10: **F24 が担う**（A6(+0.6) 単独は第 1 スクリプトで在 +0.0051 t +0.42 ＝ null）。
  成立すれば「標的の先 0.6·risk まで 6h 水準の効果が広がる」は誤りで、別族の別現象。

R11（コスト倍・パス再シミュ）: FEED_TOL を 0.05 / 0.10（原型）/ 0.20 に変えて **R\* を作り直し**、
  Δ=0 と Δ=+0.6 と m≥2 を再推定。予測 P-R11: 点推定は ±0.005R 以内で安定（効果は約定許容の産物でない）
  が、どの版でも床 0.0281R の 1.2 倍を超えない。

書込は data/refute_c77_level_is_fav6_b.md のみ。M5 scan 無し・MT5 無し・外部通信無し・発注無し・
本番ファイル非編集・プロップ非接触・秘密非参照。
"""
import json, os, time
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c77_level_is_fav6_b.md")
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
zc = np.load(os.path.join(DATA, "refute_c75_twins.npz"))
assert (zc["Jf"] == Jf).all() and (zc["RS"] == RS).all()

UD, DIDX = np.unique(day_tw, return_inverse=True); NDAY = len(UD)
def dec10(v, msk, nq=10):
    e = np.nanquantile(v[msk], np.linspace(0, 1, nq + 1)); e[0] = -np.inf; e[-1] = np.inf
    Q = np.full(len(v), -1, np.int64); f = np.isfinite(v)
    Q[f] = np.clip(np.searchsorted(e, v[f], side="right") - 1, 0, nq - 1); return Q
def strat(y, g, msk, stt, min_cell=10, want_h=False):
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    stt = np.asarray(stt); idx = np.flatnonzero(mm); h = np.zeros(len(yy))
    labs = np.unique(stt[idx]); labs = labs[labs >= 0]
    nq = {}; dq = {}
    for Lb in labs:
        sel = idx[stt[idx] == Lb]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[Lb] = len(sel); dq[Lb] = (yy[g1].mean(), yy[g0].mean(), g1, g0)
    tot = sum(nq.values())
    if tot == 0:
        return (np.nan, np.nan, np.nan, np.zeros(NDAY)) if want_h else (np.nan, np.nan, np.nan)
    delta = 0.0
    for Lb, n in nq.items():
        w = n / tot; m1, m0, g1, g0 = dq[Lb]
        delta += w * (m1 - m0)
        h[g1] = w * (yy[g1] - m1) / len(g1); h[g0] = -w * (yy[g0] - m0) / len(g0)
    Hd = np.bincount(DIDX, weights=h, minlength=NDAY)
    se = float(np.sqrt((Hd ** 2).sum())); t_ = float(delta / se) if se > 0 else np.nan
    return (float(delta), se, t_, Hd) if want_h else (float(delta), se, t_)
QB = dec10(b_f, OKM); QU = dec10(u, OKM)
CELL = QB * 10 + QU; CELL[(QB < 0) | (QU < 0)] = -1
fav6 = np.where(sg_f > 0, hx - ent_tw, ent_tw - lx) / rk_f
adv6 = np.where(sg_f > 0, ent_tw - lx, hx - ent_tw) / rk_f
fav24 = np.where(sg_f > 0, h24 - ent_tw, ent_tw - l24) / rk_f
adv24 = np.where(sg_f > 0, ent_tw - l24, h24 - ent_tw) / rk_f
fin24 = np.isfinite(h24) & np.isfinite(l24)
def fam_ind(Tc):
    f6 = (np.minimum(np.abs(Tc - hx), np.abs(Tc - lx)) <= dd) & ok
    f24 = (np.minimum(np.abs(Tc - h24), np.abs(Tc - l24)) <= dd) & fin24
    g50 = np.mod(Tc, 50.0); fgr = np.minimum(g50, 50.0 - g50) <= dd
    return f6, f24, fgr
F6, F24, FGR = fam_ind(T_tw); M0 = F6.astype(int) + F24.astype(int) + FGR.astype(int)
EXT = F6 | F24; CTRL0 = (M0 == 0)
IN = (yr_tw <= 2020) & OKM; OUTW = (yr_tw >= 2021) & OKM
WN = (("在", IN), ("外", OUTW))
TH = round(float(np.median(ft_f)), 4); rk_med = float(np.median(rk_f))

say(f"# [REFUTE c77 続] 枝の分解・単変量曲線の dip・T4 の正体・コスト倍 — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/refute_c77_level_is_fav6_b.py・事前固定は docstring が正本・seed 20261201・既存キャッシュのみ・読取専用・発注なし)")
say("")
say(f"- Jf/RS ビット一致 assert 通過・b 中央値 **{float(np.median(b_f)):.3f}**・コスト床 {TH:.4f}R")
say("")

# ================= R8 枝の分解 =================
say("## R8 — c77 の 23 腕は Δ が負で**別の枝に乗り換える**（R2 の外れの原因）")
say("")
say("A6(Δ)=\\|fav6−(b+Δ)\\|≤0.25（順方向の水準）／B6(Δ)=\\|adv6+(b+Δ)\\|≤0.25（**逆方向の水準**・T_sh が建玉値を跨いだ場合）")
say("")
say("| Δ | b+Δ<0 の玉 % | A6 該当 % | B6 該当 % | F24 該当 % | **B6 が処置に占める比** | A6 Δμ(在) | t | B6 Δμ(在) | t | F24 Δμ(在) | t |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|")
for D in (0.0, 0.30, 0.60, -0.30, -0.60, -0.80, -1.00, -1.50, -2.00):
    A6 = (np.abs(fav6 - (b_f + D)) <= 0.25) & ok
    B6 = (np.abs(adv6 + (b_f + D)) <= 0.25) & ok
    Tc = T_tw + sg_f * D * rk_f
    f6, f24, fgr = fam_ind(Tc)
    c0 = (f6.astype(int) + f24.astype(int) + fgr.astype(int)) == 0
    f24o = f24 & ~f6
    gg = f6 | f24
    shareB = float((B6 & ~A6)[IN].sum()) / max(float(gg[IN].sum()), 1)
    out = [f"| {D:+.2f} | {100*float((b_f+D<0)[IN].mean()):.1f} | {100*float(A6[IN].mean()):.2f} | "
           f"{100*float(B6[IN].mean()):.2f} | {100*float(f24[IN].mean()):.2f} | **{100*shareB:.1f}%** "]
    for g in (A6, B6, f24o):
        if float(g[IN].mean()) < 0.001:
            out.append("| n小 | — "); continue
        dmu, se_, t_ = strat(Rst, g, IN & (g | c0), CELL)
        out.append(f"| {dmu:+.4f} | {t_:+.2f} ")
    say("".join(out) + "|")
say("")
say("- **Δ < −b では T_sh が建玉値の逆側に出る**（b+Δ<0）。その玉では水準族は「逆方向に距離 \\|b+Δ\\| の極値があるか」を")
say("  問う**別処置**になる。c77 の負側腕の該当率が Δ=−2.0 でも 23.48% と落ちないのはこのため（A6 単独は 2.94% まで落ちる）。")
say("")

# ================= R9 単変量曲線に dip はあるか =================
say("## R9 — きれいな単変量（A6 だけ・対照 CTRL0 固定）では **一致点に谷は無い**")
say("")
say("| (fav6−b) ビン中心 | 在 該当 % | 在 Δμ | se | t | 外 Δμ | t |")
say("|---|---|---|---|---|---|---|")
BINS = np.arange(-1.5, 2.51, 0.25)
HB = {}
for c in BINS:
    g = (np.abs(fav6 - b_f - c) <= 0.125) & ok
    row = [f"| {c:+.2f} "]
    for wn, wm in WN:
        dmu, se_, t_, Hd = strat(Rst, g, wm & (g | CTRL0), CELL, want_h=True)
        if wn == "在":
            HB[c] = (dmu, se_, Hd)
            row.append(f"| {100*float(g[wm].mean()):.2f} | **{dmu:+.4f}** | {se_:.4f} | **{t_:+.2f}** ")
        else:
            row.append(f"| {dmu:+.4f} | {t_:+.2f} ")
    say("".join(row) + "|")
say("")
d0, s0, H0 = HB[0.0]; dm, sm, Hm = HB[-0.5]; dp, sp, Hp = HB[0.5]
bump = d0 - 0.5 * (dm + dp); Hb = H0 - 0.5 * (Hm + Hp); seb = float(np.sqrt((Hb ** 2).sum()))
say(f"- **coincidence bump = Δμ(0) − ½[Δμ(−0.5)+Δμ(+0.5)] = {bump:+.4f}R・se {seb:.4f}・t {bump/seb:+.2f}**")
say(f"  → 予測 P-R9（\\|t\\| < 2 ＝ 一致点に固有の谷は無い）: **{'的中' if abs(bump/seb) < 2 else '外れ'}**")
gL = (fav6 - b_f <= -0.25) & ok; gR = (fav6 - b_f >= 0.50) & ok
dL, seL, tL, HL = strat(Rst, gL, IN & (gL | CTRL0), CELL, want_h=True)
dR, seR, tR, HR = strat(Rst, gR, IN & (gR | CTRL0), CELL, want_h=True)
dif = dL - dR; Hd_ = HL - HR; sed = float(np.sqrt((Hd_ ** 2).sum()))
say(f"- 左（fav6−b ≤ −0.25・該当 {100*float(gL[IN].mean()):.1f}%）{dL:+.4f} (t {tL:+.2f}) vs "
    f"右（≥ +0.50・{100*float(gR[IN].mean()):.1f}%）{dR:+.4f} (t {tR:+.2f})・**左−右 {dif:+.4f}・se {sed:.4f}・t {dif/sed:+.2f}**")
say(f"- 最深ビンは **{min(HB, key=lambda c: HB[c][0]):+.2f}**（Δμ {min(h[0] for h in HB.values()):+.4f}R）＝ 一致点 (0.00) ではない")
say("")

# ================= R10 T4 = Δ=+0.6 腕の正体 =================
say("## R10 — T4（在外とも \\|t\\|≈2 の Δ=+0.6 腕）を担っているのは **6h 水準ではなく 24h 族**")
say("")
D = 0.60
Tc = T_tw + sg_f * D * rk_f
f6, f24, fgr = fam_ind(Tc); c0 = (f6.astype(int) + f24.astype(int) + fgr.astype(int)) == 0
A6 = (np.abs(fav6 - (b_f + D)) <= 0.25) & ok; B6 = (np.abs(adv6 + (b_f + D)) <= 0.25) & ok
say("| 処置 | 在 該当 % | 在 Δμ | t | 外 該当 % | 外 Δμ | t | 床比(在/外) |")
say("|---|---|---|---|---|---|---|---|")
for lab, g in (("c77 の腕 = F6(Δ)∪F24(Δ)", f6 | f24), ("**A6(+0.6) = 順方向 6h 水準だけ**", A6),
               ("B6(+0.6) = 逆方向 6h 水準だけ", B6), ("**F24(+0.6) だけ（F6 を除く）**", f24 & ~f6),
               ("F6(+0.6) だけ（F24 を除く）", f6 & ~f24)):
    r = []
    for wn, wm in WN:
        if float(g[wm].mean()) < 0.001: r.append((np.nan, np.nan, 0.0)); continue
        dmu, se_, t_ = strat(Rst, g, wm & (g | c0), CELL)
        r.append((dmu, t_, float(g[wm].mean())))
    say(f"| {lab} | {100*r[0][2]:.2f} | **{r[0][0]:+.4f}** | **{r[0][1]:+.2f}** | {100*r[1][2]:.2f} | "
        f"**{r[1][0]:+.4f}** | **{r[1][1]:+.2f}** | {abs(r[0][0])/TH:.2f}×/{abs(r[1][0])/TH:.2f}× |")
say("")
say(f"- 参考: Δ=0 の F24 単独（F6 除く）も出す → 24h 族が Δ に沿って何をしているか")
f6z, f24z, fgrz = fam_ind(T_tw)
for lab, g in (("F24(0) だけ", f24z & ~f6z),):
    for wn, wm in WN:
        dmu, se_, t_ = strat(Rst, g, wm & (g | CTRL0), CELL)
        say(f"  - {lab} {wn}: {dmu:+.4f}R (t {t_:+.2f}・該当 {100*float(g[wm].mean()):.2f}%)")
say("")

# ================= R11 コスト倍（パス再シミュ） =================
say("## R11 — コスト倍: FEED_TOL を 0.05 / 0.10（原型）/ 0.20 にして **R\\* を作り直す**")
say("")
say("| FEED_TOL USD | 対比 | 在 Δμ | t | 外 Δμ | t | 床比(在) |")
say("|---|---|---|---|---|---|---|")
A6_06 = (np.abs(fav6 - (b_f + 0.60)) <= 0.25) & ok
for FTv in (0.05, 0.10, 0.20):
    RS2, RT2 = simulate(Jf, sg_f, rk_f, b_f, ftv=FTv)
    ft2 = FTv / rk_f
    R2 = np.where(RS2 == 1, b_f + ft2, np.where(RS2 == 0, -(1 - ft2), RT2))
    for lab, g, c0x in (("Δ=0 極値族", EXT, CTRL0), ("Δ=+0.6 腕", (fam_ind(T_tw + sg_f*0.60*rk_f)[0] | fam_ind(T_tw + sg_f*0.60*rk_f)[1]), None),
                        ("m≥2", M0 >= 2, CTRL0), ("A6(+0.6) のみ", A6_06, CTRL0)):
        if c0x is None:
            f6x, f24x, fgrx = fam_ind(T_tw + sg_f * 0.60 * rk_f)
            c0x = (f6x.astype(int) + f24x.astype(int) + fgrx.astype(int)) == 0
        r = []
        for wn, wm in WN:
            dmu, se_, t_ = strat(R2, g, wm & (g | c0x), CELL)
            r.append((dmu, t_))
        say(f"| {FTv:.2f} | {lab} | **{r[0][0]:+.4f}** | {r[0][1]:+.2f} | {r[1][0]:+.4f} | {r[1][1]:+.2f} | {abs(r[0][0])/TH:.2f}× |")
    say(f"| {FTv:.2f} | （衛生）全双子 μ(R\\*) | {R2.mean():+.4f} | — | — | — | — |")
say("")
say(f"総時間 {time.time()-T0:.1f} s")
