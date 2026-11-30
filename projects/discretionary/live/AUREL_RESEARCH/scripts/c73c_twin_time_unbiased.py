# -*- coding: utf-8 -*-
"""
[研究レーン cycle73c 2026-12-01] TIME の選択を消す — 水準効果の**偏りのない点推定**

c73 は x = 1{TP} − q を決着本のみで測り 在 −0.99 pp (t −2.89)。c73b R1 は TIME を非 TP として
全双子で測ると −0.38 (t −1.12) に落ちた。どちらも偏っている:
  - 決着のみ: near 群（b 小）は速く決着するので TIME 率が低い（在 4.0% vs 6.6%）＝条件づけの選択。
  - TIME を非 TP: far 群の TIME が多い分だけ Δx が正に押される。
→ 真の値はこの 2 つの**間に挟まれる**。本走はその区間を点に潰す:
  TIME 本を「288 本後の終値で畳んだ R」で評価し、**全双子の Δμ(R*) の群差**を測る（選択ゼロ）。
  R* 規約（c27/DATA_MAP §2 注意）: TP → +(b+ft)／SL → −(1−ft)／TIME → s·(cl_288 − ent)/risk（記帳されない
  終値クローズは ft を乗せない＝公正化はせず、TIME 群が両群に同率で入るので群差には効かない）。
  E[R*]=0 が無ドリフト RW の基準（q の定義と整合）。

事前固定: 主 = 在／外・N=72・両側 min・δ=0.25·risk・T_tw・**Δμ(全双子)**・暦日クラスタ SE。
  合否 = 在 |Δμ| ≥ 0.02R ∧ |t| ≥ 2 ∧ 外 同符号 ∧ |t| ≥ 1.5 ∧ 内部点プラセボ max < |Δμ|/2。
  併記 = 決着のみ Δμ・x 版（c73 の再現）・b 10 分位 FE・TIME 群だけの Δμ。
  陽性対照 = near 群の R* に +0.05R を足して t が出るか。
データ・規則・seed は c73 と同一（refute_c4 json ＋ XAU_m5_ohlc.npz・M5 scan 無し・外部通信無し）。seed 20261201。
"""
import json, os, time
import numpy as np, pandas as pd

T_START = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c73c_twin_time_unbiased.md")
rng = np.random.default_rng(20261201)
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
te = tr["entry_time"].to_numpy(np.int64); ix = np.searchsorted(TS, te); assert (TS[ix] == te).all()
risk = tr["risk"].to_numpy(float); b = tr["b"].to_numpy(float)
s = np.where(tr["side"].to_numpy() == "BUY", 1.0, -1.0); ft = FT / risk
q = (1 - ft) / (1 + b); jh = tr["jh"].to_numpy(int); N_ = len(tr)

sh = pd.Series(HI); sl = pd.Series(LO)
RMAX = sh.rolling(72).max().shift(1).to_numpy(); RMIN = sl.rolling(72).min().shift(1).to_numpy()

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
    """res: 1=TP / 0=SL / -1=TIME, および TIME 用の終値 R を返す"""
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
        rt[sl_] = sg * (CL[jj + MAXH] - ent) / rr        # TIME 用（288 本後の終値）
    return out, rt

def rep(a): return np.repeat(a, K)
Jf = JS.ravel(); sg_f = rep(s); rk_f = rep(risk); b_f = rep(b); ft_f = rep(ft); q_f = rep(q)
RS, RT = simulate(Jf, sg_f, rk_f, b_f)
ent_tw = CL[Jf]; T_tw = ent_tw + sg_f * b_f * rk_f
dec_tw = RS >= 0; tp_tw = (RS == 1).astype(float)
Rst = np.where(RS == 1, b_f + ft_f, np.where(RS == 0, -(1 - ft_f), RT))
x_tw = tp_tw - q_f
day_tw = TS[Jf] // 86400
yr_tw = pd.to_datetime(TS[Jf], unit="s").year.to_numpy()
hx = RMAX[Jf]; lx = RMIN[Jf]; okv = np.isfinite(hx) & np.isfinite(lx)
d_min = np.minimum(np.abs(T_tw - hx), np.abs(T_tw - lx))
G = (d_min <= 0.25 * rk_f) & okv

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

W = {"在 2010-2020": (yr_tw <= 2020), "外 2021-26H1": (yr_tw >= 2021), "近年 2024-26H1": (yr_tw >= 2024)}
say(f"# [cycle73c] TIME の選択を消した水準効果の点推定 — {time.strftime('%Y-%m-%d %H:%M')} (scripts/c73c_twin_time_unbiased.py)")
say(f"双子 {len(Jf)}・TIME {100*(~dec_tw).mean():.2f}%・TIME 本の終値 R 分位 p10/50/90 = "
    f"{np.quantile(RT[~dec_tw],[0.1,0.5,0.9]).round(3).tolist()}")
say(f"衛生: 全双子 μ(R*) {Rst.mean():+.4f}R（無ドリフト RW の基準は 0・決着のみ {Rst[dec_tw].mean():+.4f}）")
say("")
say("## 主表 — Δμ(R*) の near−far（**全双子・選択ゼロ**）と従来 2 版の挟み込み")
say("| 窓 | **Δμ 全双子 R (t)** | MDE 2.80se | 決着のみ Δμ (t) | x 決着のみ pp (t) | x TIME非TP pp (t) | TIME 群だけ Δμ (t) n | n_near/far |")
say("|---|---|---|---|---|---|---|---|")
MAIN = {}
for wn, wm in W.items():
    da, sa, ta, n1, n0, nd = clus_diff(Rst, G, day_tw, wm & okv)
    dd, sd_, td, _, _, _ = clus_diff(Rst, G, day_tw, wm & dec_tw & okv)
    dx, sx, tx, _, _, _ = clus_diff(x_tw, G, day_tw, wm & dec_tw & okv)
    dn, sn, tn, _, _, _ = clus_diff(x_tw, G, day_tw, wm & okv)
    dt, st_, tt, nt, _, _ = clus_diff(Rst, G, day_tw, wm & (~dec_tw) & okv)
    MAIN[wn] = dict(da=da, sa=sa, ta=ta, n1=n1, n0=n0, nd=nd)
    say(f"| {wn} | **{da:+.4f} ({ta:+.2f})** | {2.80*sa:.4f} | {dd:+.4f} ({td:+.2f}) | {100*dx:+.2f} ({tx:+.2f}) | "
        f"{100*dn:+.2f} ({tn:+.2f}) | {dt:+.4f} ({tt:+.2f}) {nt} | {n1}/{n0} |")
say("")
say("## プラセボ族（内部点 m = 0.1..0.9 の 9 本・全双子 Δμ）＋ b 10 分位 FE ＋ 陽性対照")
say("| 窓 | 実測 Δμ (t) | プラセボ min..max | max\\|Δμ\\| (t) | sd(プラセボ) | b 10 分位 FE Δμ (t) | 陽性 +0.05R 注入 (t) |")
say("|---|---|---|---|---|---|---|")
for wn, wm in W.items():
    da = MAIN[wn]["da"]; ta = MAIN[wn]["ta"]
    vals = []
    for m in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        gp = (np.abs(T_tw - (lx + m * (hx - lx))) <= 0.25 * rk_f) & okv
        dp, _, tpp = clus_diff(Rst, gp, day_tw, wm & okv)[:3]
        if np.isfinite(dp): vals.append((dp, tpp))
    arr = np.array([v[0] for v in vals]); mi = int(np.argmax(np.abs(arr)))
    msk = wm & okv
    bq = pd.qcut(pd.Series(b_f[msk]), 10, labels=False, duplicates="drop").to_numpy()
    rv = Rst[msk]; rr_ = rv - pd.Series(rv).groupby(bq).transform("mean").to_numpy()
    d1, s1, t1 = clus_diff(rr_, G[msk], day_tw[msk], np.ones(len(rr_), bool))[:3]
    inj = Rst.copy(); inj[msk & G] += 0.05
    d2, s2, t2 = clus_diff(inj, G, day_tw, msk)[:3]
    say(f"| {wn} | {da:+.4f} ({ta:+.2f}) | {arr.min():+.4f} .. {arr.max():+.4f} | {arr[mi]:+.4f} ({vals[mi][1]:+.2f}) | "
        f"{arr.std(ddof=1):.4f} | {d1:+.4f} ({t1:+.2f}) | {d2:+.4f} ({t2:+.2f}) |")
say("")
say("## 判定（事前固定・主 = 在／外・全双子 Δμ）")
i_ = MAIN["在 2010-2020"]; o_ = MAIN["外 2021-26H1"]
vals_i = []
for m in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
    gp = (np.abs(T_tw - (lx + m * (hx - lx))) <= 0.25 * rk_f) & okv
    dp = clus_diff(Rst, gp, day_tw, W["在 2010-2020"] & okv)[0]
    if np.isfinite(dp): vals_i.append(dp)
pmax = max(abs(v) for v in vals_i)
cond = (abs(i_["da"]) >= 0.02 and abs(i_["ta"]) >= 2 and np.sign(o_["da"]) == np.sign(i_["da"])
        and abs(o_["ta"]) >= 1.5 and pmax < abs(i_["da"]) / 2)
say(f"- **H73c: {'PASS' if cond else 'null（事前固定 FAIL）'}** — 在 Δμ {i_['da']:+.4f}R (t {i_['ta']:+.2f}・MDE 2.80se {2.80*i_['sa']:.4f}・n {i_['n1']}/{i_['n0']}・nd {i_['nd']})"
    f"／外 {o_['da']:+.4f} (t {o_['ta']:+.2f}・MDE {2.80*o_['sa']:.4f})；在 プラセボ max|Δμ| {pmax:.4f}")
say(f"- **結論の数（本サイクルの成果物）**: 価格水準（直近 6h 極値）が目標バリアに一致することの効果は、"
    f"選択ゼロの点推定で 在 {i_['da']:+.4f}R（80% 検出力 MDE {2.80*i_['sa']:.4f}R）・外 {o_['da']:+.4f}R（MDE {2.80*o_['sa']:.4f}R）。")
say("")
say(f"総時間 {time.time()-T_START:.1f} s")
