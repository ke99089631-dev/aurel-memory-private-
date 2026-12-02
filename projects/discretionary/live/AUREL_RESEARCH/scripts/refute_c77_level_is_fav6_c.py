# -*- coding: utf-8 -*-
"""
[反証レーン 2026-12-02 第 3 スクリプト] 決着 — 「同じ枝だけ」で非対称を測り直す

R8 が出した事実:
  c77 の負側腕は Δ ≤ −0.3 で**逆方向の枝 B6**（adv6 ≈ |b+Δ|）に乗り換えていて、
  その枝の Δμ は **+0.0541 (t +2.99)**（Δ=−0.6）・**+0.0636 (t +3.11)**（Δ=−0.3）＝強い正。
  さらに F24(−0.6) も +0.0706 (t +2.22)。処置に占める B6 比は Δ=−0.6 で 29.4%・−1.0 で 55.6%。
  一方 **A6 だけ（順方向の 6h 水準のみ）**の負側は −0.0184／−0.0155／−0.0245 ＝**正側と同符号**。

よって c77 の非対称統計 A = Δμ(+0.6) − Δμ(−0.6) = −0.0273 (t −2.25) は
「同じ処置を ± に振った対称性の検定」ではなく、**+ 側は順方向の枝・− 側は 3 割が逆方向の枝**という
別処置どうしの差である疑いが強い。

---- 事前固定（走る前） ----
主統計 = **A_clean(Δ) = Δμ_A6(+Δ) − Δμ_A6(−Δ)**（処置を A6 1 条件に固定・対照 CTRL0 固定・
  b×u 100 セル層化・se は影響関数の日集約の差）。11 ペア全部 + 族内 max|t| 臨界値（MVN）。
予測 P-C1: **A_clean(±0.6) は符号が c77 の A と逆（＋）になる**（R8 の A6 列から）。
予測 P-C2: A6 のみ 23 腕の族内 max|t| 5% 臨界値を超える腕は **Δ ≥ +0.4 側には無い**。
副: 各腕/各群の**層被覆**を印字（R9 の左右対比の弱点＝被覆の自己申告）。

書込は data/refute_c77_level_is_fav6_c.md のみ。読取専用・発注なし・M5 scan 無し。
"""
import json, os, time
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c77_level_is_fav6_c.md")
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
def strat(y, g, msk, stt, min_cell=10):
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    stt = np.asarray(stt); idx = np.flatnonzero(mm); h = np.zeros(len(yy))
    labs = np.unique(stt[idx]); labs = labs[labs >= 0]
    nq = {}; dq = {}
    for Lb in labs:
        sel = idx[stt[idx] == Lb]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[Lb] = len(sel); dq[Lb] = (yy[g1].mean(), yy[g0].mean(), g1, g0)
    tot = sum(nq.values())
    if tot == 0: return np.nan, np.nan, np.nan, 0.0, np.zeros(NDAY)
    delta = 0.0
    for Lb, n in nq.items():
        w = n / tot; m1, m0, g1, g0 = dq[Lb]
        delta += w * (m1 - m0)
        h[g1] = w * (yy[g1] - m1) / len(g1); h[g0] = -w * (yy[g0] - m0) / len(g0)
    Hd = np.bincount(DIDX, weights=h, minlength=NDAY)
    se = float(np.sqrt((Hd ** 2).sum())); t_ = float(delta / se) if se > 0 else np.nan
    return float(delta), se, t_, tot / max(int(mm.sum()), 1), Hd
QB = dec10(b_f, OKM); QU = dec10(u, OKM)
CELL = QB * 10 + QU; CELL[(QB < 0) | (QU < 0)] = -1
fav6 = np.where(sg_f > 0, hx - ent_tw, ent_tw - lx) / rk_f
def fam_ind(Tc):
    f6 = (np.minimum(np.abs(Tc - hx), np.abs(Tc - lx)) <= dd) & ok
    f24 = (np.minimum(np.abs(Tc - h24), np.abs(Tc - l24)) <= dd) & np.isfinite(h24) & np.isfinite(l24)
    g50 = np.mod(Tc, 50.0); fgr = np.minimum(g50, 50.0 - g50) <= dd
    return f6, f24, fgr
F6, F24, FGR = fam_ind(T_tw); M0 = F6.astype(int) + F24.astype(int) + FGR.astype(int)
CTRL0 = (M0 == 0)
IN = (yr_tw <= 2020) & OKM; OUTW = (yr_tw >= 2021) & OKM
TH = round(float(np.median(ft_f)), 4)

say(f"# [REFUTE c77 決着] 「同じ枝だけ」の位置プロファイルと非対称統計 — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/refute_c77_level_is_fav6_c.py・事前固定は docstring が正本・seed 20261201・読取専用・発注なし)")
say("")
say("処置 = **A6(Δ) = \\|fav6 − (b+Δ)\\| ≤ 0.25 の 1 条件のみ**（F24 も B6〔逆方向の枝〕も混ぜない）・")
say("対照 = CTRL0 固定・b×u 100 セル層化・SE = 建玉 UTC 日クラスタ。c77 の 23 腕と同じ Δ。")
say("")
OFFS = [0.0, 0.05, -0.05, 0.10, -0.10, 0.15, -0.15, 0.20, -0.20, 0.30, -0.30,
        0.40, -0.40, 0.60, -0.60, 0.80, -0.80, 1.00, -1.00, 1.50, -1.50, 2.00, -2.00]
say("| Δ | 在 該当 % | 在 Δμ | se | **在 t** | 層被覆 | 外 Δμ | **外 t** | 外 層被覆 |")
say("|---|---|---|---|---|---|---|---|---|")
HI_ = np.zeros((NDAY, len(OFFS))); DI = np.zeros(len(OFFS)); TI = np.zeros(len(OFFS))
HO_ = np.zeros((NDAY, len(OFFS))); DO = np.zeros(len(OFFS)); TO = np.zeros(len(OFFS))
for k, D in enumerate(OFFS):
    g = (np.abs(fav6 - (b_f + D)) <= 0.25) & ok
    di, sei, ti, cvi, Hi = strat(Rst, g, IN & (g | CTRL0), CELL)
    do, seo, to, cvo, Ho = strat(Rst, g, OUTW & (g | CTRL0), CELL)
    HI_[:, k] = Hi; DI[k] = di; TI[k] = ti; HO_[:, k] = Ho; DO[k] = do; TO[k] = to
    say(f"| {D:+.2f} | {100*float(g[IN].mean()):.2f} | **{di:+.4f}** | {sei:.4f} | **{ti:+.2f}** | {100*cvi:.1f}% | "
        f"{do:+.4f} | **{to:+.2f}** | {100*cvo:.1f}% |")
say("")
C = HI_.T @ HI_; sd = np.sqrt(np.diag(C)); CORR = C / np.outer(sd, sd)
LA = np.linalg.cholesky(CORR + 1e-9 * np.eye(len(OFFS)))
mx = np.abs(LA @ rng.standard_normal((len(OFFS), 200000))).max(0)
crit = float(np.quantile(mx, 0.95))
ev = np.linalg.eigvalsh(CORR); ev = np.clip(ev, 1e-12, None)
say(f"- 族内 max\\|t\\| 5% 臨界値 **{crit:.2f}**（有効独立検定数 {float(ev.sum()**2/(ev**2).sum()):.2f}）")
say(f"- 族内 5% を超える腕: **{[f'{OFFS[k]:+.2f}' for k in range(len(OFFS)) if abs(TI[k])>crit]}**")
pos = [k for k, D in enumerate(OFFS) if D >= 0.4]
say(f"- 予測 P-C2（Δ ≥ +0.4 側に族内有意な腕は無い）: **{'的中' if not any(abs(TI[k])>crit for k in pos) else '外れ'}**"
    f"（Δ≥+0.4 の max|t| = {max(abs(TI[k]) for k in pos):.2f}）")
say("")
say("## A_clean(Δ) = Δμ_A6(+Δ) − Δμ_A6(−Δ) — 11 ペア全部")
say("")
say("| Δ | **A_clean（在）** | se | **t** | ρ(h₊,h₋) | 参考: c77 の A（混合枝） | 符号一致 |")
say("|---|---|---|---|---|---|---|")
C77A = {0.05: -0.0045, 0.10: -0.0095, 0.15: -0.0131, 0.20: -0.0184, 0.30: -0.0250,
        0.40: -0.0230, 0.60: -0.0273, 0.80: -0.0167, 1.00: -0.0087, 1.50: -0.0178, 2.00: -0.0099}
PAIRS = [0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 0.60, 0.80, 1.00, 1.50, 2.00]
AC = []
for D in PAIRS:
    kp = OFFS.index(D); km = OFFS.index(-D)
    hd = HI_[:, kp] - HI_[:, km]; se_a = float(np.sqrt((hd ** 2).sum()))
    A = DI[kp] - DI[km]; rho = float(C[kp, km] / (sd[kp] * sd[km])); AC.append(A / se_a)
    say(f"| ±{D:.2f} | **{A:+.4f}** | {se_a:.4f} | **{A/se_a:+.2f}** | {rho:+.3f} | {C77A[D]:+.4f} | "
        f"{'一致' if np.sign(A) == np.sign(C77A[D]) else '**逆**'} |")
AC = np.array(AC)
HA = np.column_stack([HI_[:, OFFS.index(D)] - HI_[:, OFFS.index(-D)] for D in PAIRS])
CA = HA.T @ HA; sda = np.sqrt(np.diag(CA)); CRA = CA / np.outer(sda, sda)
LB = np.linalg.cholesky(CRA + 1e-9 * np.eye(len(PAIRS)))
mxa = np.abs(LB @ rng.standard_normal((len(PAIRS), 200000))).max(0)
critA = float(np.quantile(mxa, 0.95))
say("")
say(f"- **A_clean(±0.60) = {DI[OFFS.index(0.60)]-DI[OFFS.index(-0.60)]:+.4f} (t {AC[PAIRS.index(0.60)]:+.2f})**"
    f" ／ c77 の A(±0.60) = −0.0273 (t −2.25) → 予測 P-C1（符号が逆）: "
    f"**{'的中' if np.sign(DI[OFFS.index(0.60)]-DI[OFFS.index(-0.60)]) > 0 else '外れ'}**")
say(f"- 11 ペア族 max\\|t\\| 5% 臨界値 {critA:.2f}・A_clean の max\\|t\\| {np.abs(AC).max():.2f}"
    f"（±{PAIRS[int(np.argmax(np.abs(AC)))]:.2f}）→ **{'族内有意' if np.abs(AC).max()>critA else '族内 有意な非対称は無い'}**")
say("")
say("## 片側平均（c77 の §1-3 と同じ集計を A6 だけで）")
say("")
for lab, sel in (("Δ>0 側（+0.05〜+0.6）", [0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 0.60]),
                 ("Δ<0 側（−0.05〜−0.6）", [-0.05, -0.10, -0.15, -0.20, -0.30, -0.40, -0.60])):
    v = np.array([DI[OFFS.index(D)] for D in sel]); t = np.array([TI[OFFS.index(D)] for D in sel])
    say(f"- {lab}: 平均 Δμ **{v.mean():+.4f}R**・t 平均 {t.mean():+.2f}・|t|≥2 が {int((np.abs(t)>=2).sum())}/{len(t)}")
say("")
say(f"- c77 §1-3 の混合枝版: Δ>0 **−0.0229** vs Δ<0 **+0.0000**（片側平均が 0 になるのは逆枝 B6 の +0.054 と F24 の +0.071 による）")
say("")
say(f"総時間 {time.time()-T0:.1f} s")
