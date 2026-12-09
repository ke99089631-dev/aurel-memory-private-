# c98b: (a) fix spearman min-n so IS/OOS year trends compute, (b) year-level additive decomposition,
# (c) PROPER placebos: PL3 permutes PRICE (keeps risk-year), PL4 permutes both -> which channel drives flips,
# (d) analytic day-clustered SE so placebo "hard flips" (both units significant) are countable.
# READ-ONLY, existing caches only.
import json, os, csv, math
import numpy as np

RES = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json")
MACRO = os.path.join(RES, "data", "macro", "XAU_daily_er.csv")
OUT_MD = os.path.join(RES, "data", "c98b_channel_result.md")
OUT_JS = os.path.join(RES, "data", "c98b_channel.json")
rng = np.random.default_rng(98098)

d = json.load(open(CACHE, encoding="utf-8")); T = d["trades"]
et, yr, jh, risk, hold, mfeR, maeR, wk, sd, er = [], [], [], [], [], [], [], [], [], []
for t in T:
    m = t.get("mfe") or []; a = t.get("mae") or []
    if not m or not a: continue
    et.append(t["entry_time"]); yr.append(t["year"]); jh.append(t["jh"]); risk.append(t["risk"])
    hold.append(t["hold"]); mfeR.append(max(m)); maeR.append(max(a))
    wk.append(t["wall_kind"]); sd.append(t["side"]); er.append(t["exit_reason"])
et = np.asarray(et, float); yr = np.asarray(yr, int); jh = np.asarray(jh, int)
risk = np.asarray(risk, float); hold = np.asarray(hold, float)
mfeR = np.asarray(mfeR, float); maeR = np.asarray(maeR, float)
wk = np.asarray(wk); sd = np.asarray(sd); er = np.asarray(er)

kn, lc, v20 = [], [], []
with open(MACRO, encoding="utf-8") as f:
    for row in csv.DictReader(f):
        try: k = float(row["known"]); p = math.exp(float(row["lc"]))
        except Exception: continue
        try: v = float(row["vol20"])
        except Exception: v = float("nan")
        kn.append(k); lc.append(p); v20.append(v)
kn = np.asarray(kn); lc = np.asarray(lc); v20 = np.asarray(v20)
o = np.argsort(kn); kn, lc, v20 = kn[o], lc[o], v20[o]
pos = np.searchsorted(kn, et, side="right") - 1
price = np.where(pos >= 0, lc[np.clip(pos, 0, None)], np.nan)
vol = np.where(pos >= 0, v20[np.clip(pos, 0, None)], np.nan)
keep = np.isfinite(price) & np.isfinite(vol) & (price > 0) & (vol > 0) & (risk > 0)
for nm in "et yr jh risk hold mfeR maeR price vol".split(): globals()[nm] = globals()[nm][keep]
wk, sd, er = wk[keep], sd[keep], er[keep]
N = len(et)
day = (et // 86400).astype(np.int64)
dcode = np.unique(day, return_inverse=True)[1]
nD = dcode.max() + 1
m_sl = (er == "SL"); m_tp = (er == "TP")
jb = np.where(jh < 8, 0, np.where(jh < 14, 1, np.where(jh < 20, 2, 3)))
risk_med = float(np.median(risk))

AX = {"T_late_vs_early": (yr >= 2018, yr <= 2017),
      "W_outer_vs_rest": (wk == "outer", wk != "outer"),
      "S_buy_vs_sell":   (sd == "BUY", sd != "BUY"),
      "H_blk0_vs_blk1":  (jb == 0, jb == 1)}
AXN = list(AX)
QDEF = {"Q1": ("mfe", m_sl), "Q2": ("mfe_tail", m_sl), "Q3": ("mfe", np.ones(N, bool)),
        "Q4": ("hold", np.ones(N, bool)), "Q5": ("mae", m_tp)}
QLAB = {"Q1": "E[mfe|SL]", "Q2": "P(mfe>q85|SL)", "Q3": "E[mfe|all]", "Q4": "hold(control)", "Q5": "E[mae|TP]"}
UNITS = ["U_R", "U_bp", "U_vol", "U_px"]

def conv(v_R, rk, px):
    return {"U_R": v_R, "U_bp": v_R*rk/px*1e4, "U_vol": v_R*rk/(px*vol)*1e4, "U_px": v_R*risk_med/px*1e4}

def values(rk, px):
    mf = conv(mfeR, rk, px); ma = conv(maeR, rk, px); V = {}
    for u in UNITS:
        V[("Q1", u)] = mf[u]; V[("Q3", u)] = mf[u]; V[("Q5", u)] = ma[u]; V[("Q4", u)] = hold
        V[("Q2", u)] = (mf[u] > float(np.quantile(mf[u][m_sl], 0.85))).astype(float)
    return V

def diff_se(v, msk, g1, g2):
    """mean difference + analytic day-clustered SE via influence function."""
    a = msk & g1; b = msk & g2
    n1, n2 = int(a.sum()), int(b.sum())
    if n1 < 20 or n2 < 20: return float("nan"), float("nan")
    m1 = v[a].mean(); m2 = v[b].mean()
    psi = np.zeros(N)
    psi[a] = (v[a] - m1) / n1
    psi[b] -= (v[b] - m2) / n2
    s = np.bincount(dcode, weights=psi, minlength=nD)
    return float(m1 - m2), float(math.sqrt((s * s).sum()))

def flip_counts(rk, px, uB="U_bp", ref=None):
    V = values(rk, px)
    tot = hard = 0; det = []
    for q in QDEF:
        for an in AXN:
            g1, g2 = AX[an]; msk = QDEF[q][1]
            dB, sB = diff_se(V[(q, uB)], msk, g1, g2)
            dA, sA = (ref[(q, an)] if ref else diff_se(V[(q, "U_R")], msk, g1, g2))
            if not (np.isfinite(dA) and np.isfinite(dB)): continue
            if np.sign(dA) != np.sign(dB):
                tot += 1
                if abs(dA) > 2*sA and abs(dB) > 2*sB: hard += 1; det.append((q, an))
    return tot, hard, det

V0 = values(risk, price)
REF = {}
for q in QDEF:
    for an in AXN:
        g1, g2 = AX[an]
        REF[(q, an)] = diff_se(V0[(q, "U_R")], QDEF[q][1], g1, g2)

obs = {u: flip_counts(risk, price, u, REF) for u in ("U_bp", "U_vol", "U_px")}

# ---------- spearman with explicit min-n ----------
def spearman(a, b, minn=5):
    a = np.asarray(a, float); b = np.asarray(b, float)
    f = np.isfinite(a) & np.isfinite(b); a, b = a[f], b[f]
    if len(a) < minn: return float("nan")
    ra = np.argsort(np.argsort(a)).astype(float); rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean(); rb -= rb.mean()
    return float((ra*rb).sum()/math.sqrt((ra*ra).sum()*(rb*rb).sum()))

def yr_series(v, msk, sub, minc=30):
    xs, zs = [], []
    for y in np.unique(yr[msk & sub]):
        s = msk & sub & (yr == y)
        if s.sum() < minc: continue
        xs.append(float(y)); zs.append(float(v[s].mean()))
    return xs, zs

IS = yr <= 2017; OOS = yr >= 2018; ALL = np.ones(N, bool)
YS = {}
for q in QDEF:
    for u in UNITS:
        for lab, sub in (("full", ALL), ("IS", IS), ("OOS", OOS)):
            xs, zs = yr_series(V0[(q, u)], QDEF[q][1], sub)
            YS[(q, u, lab)] = (spearman(xs, zs, 5), len(xs))

# ---------- year-level additive decomposition (log) ----------
rows = []
for y in np.unique(yr):
    s = m_sl & (yr == y)
    if s.sum() < 30: continue
    rows.append(dict(y=int(y), n=int(s.sum()),
                     lR=math.log(V0[("Q1", "U_R")][s].mean()),
                     lbp=math.log(V0[("Q1", "U_bp")][s].mean()),
                     lrelw=math.log(np.median(risk[s]/price[s]*1e4)),
                     mrisk=float(np.median(risk[s])), mpx=float(np.median(price[s])),
                     floor=float((risk[s] <= 3.0001).mean())))
y0, y1 = rows[0], rows[-1]
dec = dict(d_lR=y1["lR"]-y0["lR"], d_lbp=y1["lbp"]-y0["lbp"], d_lrelw=y1["lrelw"]-y0["lrelw"],
           d_lrisk=math.log(y1["mrisk"]/y0["mrisk"]), d_lpx=math.log(y1["mpx"]/y0["mpx"]),
           resid=(y1["lR"]-y0["lR"]) - ((y1["lbp"]-y0["lbp"]) - (y1["lrelw"]-y0["lrelw"])))

# ---------- placebos ----------
NPL = 300
PL = {}
def run_pl(name, fn):
    t = np.empty(NPL, int); h = np.empty(NPL, int)
    for i in range(NPL):
        rk, px = fn()
        t[i], h[i], _ = flip_counts(rk, px, "U_bp", REF)
    PL[name] = dict(tot_mean=float(t.mean()), tot_med=float(np.median(t)),
                    tot_rng=[int(t.min()), int(t.max())],
                    hard_mean=float(h.mean()), hard_med=float(np.median(h)),
                    hard_rng=[int(h.min()), int(h.max())],
                    p_tot=float((t >= obs["U_bp"][0]).mean()), p_hard=float((h >= obs["U_bp"][1]).mean()))

def perm_within(a, by):
    out = a.copy()
    for g in np.unique(by):
        s = np.where(by == g)[0]; out[s] = rng.permutation(a[s])
    return out

run_pl("PL1_risk_global",   lambda: (rng.permutation(risk), price))
run_pl("PL2_risk_withinyr", lambda: (perm_within(risk, yr), price))
run_pl("PL3_price_global",  lambda: (risk, rng.permutation(price)))
run_pl("PL4_both_global",   lambda: (rng.permutation(risk), rng.permutation(price)))
run_pl("PL5_relw_fixed",    lambda: (price*float(np.median(risk/price)), price))  # stop policy held CONSTANT in bp

# ---------- report ----------
L = []; w = L.append
w("# c98b — どのチャネルが符号反転を生むのか（price 水準 vs stop 政策）＋ IS/OOS 修正")
w("")
w(f"N = {N}・SL {int(m_sl.sum())}・TP {int(m_tp.sum())}・日数 {nD}・プラセボ各 {NPL} 回。SE は日クラスタ頑健（影響関数）。")
w("")
w("## 1. c98 の NaN バグ修正（`spearman` の最小 n が 10 固定で、8/9 年の IS/OOS を落としていた）")
w("")
w("| Q | 単位 | full ρ | IS(2010-17) ρ | OOS(2018-26) ρ | 年数 full/IS/OOS |")
w("|---|---|---|---|---|---|")
for q in ("Q1", "Q2", "Q3", "Q4", "Q5"):
    for u in UNITS:
        w("| {q} {lb} | {u} | {f:+.3f} | {i:+.3f} | {o:+.3f} | {kf}/{ki}/{ko} |".format(
            q=q, lb=QLAB[q], u=u, f=YS[(q,u,'full')][0], i=YS[(q,u,'IS')][0], o=YS[(q,u,'OOS')][0],
            kf=YS[(q,u,'full')][1], ki=YS[(q,u,'IS')][1], ko=YS[(q,u,'OOS')][1]))
w("")
sgn = lambda x: (0 if not np.isfinite(x) else (1 if x > 0 else -1))
ooscheck = [(q, sgn(YS[(q,'U_R','IS')][0]) != sgn(YS[(q,'U_bp','IS')][0]),
                sgn(YS[(q,'U_R','OOS')][0]) != sgn(YS[(q,'U_bp','OOS')][0])) for q in ("Q1","Q2","Q3","Q5")]
w("**在/外での符号不一致（R vs bp）**: " + " / ".join(f"{q}: IS {'不一致' if a else '一致'}・OOS {'不一致' if b else '一致'}" for q, a, b in ooscheck))
w(f"- 両方の窓で不一致 = {sum(1 for _,a,b in ooscheck if a and b)}/4 本（事前固定 B3/在外条件）")
w("")
w("## 2. 年次の加法分解（log）: log E[mfe_R|SL] = log E[mfe_bp|SL] − log relw + 残差")
w("")
w("| 年 | n(SL) | E[mfe_R\\|SL] | E[mfe_bp\\|SL] | relw 中位 bp | risk 中位 | price 中位 | risk=3.0 床の比 |")
w("|---|---|---|---|---|---|---|---|")
for r in rows:
    w(f"| {r['y']} | {r['n']} | {math.exp(r['lR']):.4f} | {math.exp(r['lbp']):.2f} | {math.exp(r['lrelw']):.2f} | {r['mrisk']:.2f} | {r['mpx']:.0f} | {r['floor']:.3f} |")
w("")
w(f"初年 {y0['y']} → 終年 {y1['y']}: Δlog E[mfe_R] **{dec['d_lR']:+.4f}** ／ Δlog E[mfe_bp] **{dec['d_lbp']:+.4f}** ／ Δlog relw **{dec['d_lrelw']:+.4f}**（= Δlog risk {dec['d_lrisk']:+.4f} − Δlog price {dec['d_lpx']:+.4f}）／ 恒等式残差 {dec['resid']:+.4f}")
w("")
w("## 3. 実測の反転数（日クラスタ SE で「両単位とも |d|>2SE」= hard）")
w("")
w("| 比較 | 反転(20 本中) | うち hard | hard の内訳 |")
w("|---|---|---|---|")
for u in ("U_bp", "U_vol", "U_px"):
    t, h, det = obs[u]
    w(f"| U_R vs {u} | {t} | **{h}** | {', '.join(f'{a}/{b}' for a, b in det) if det else '—'} |")
w("")
w("## 4. プラセボ（どのチャネルを壊すと反転が消えるか）")
w("")
w("| プラセボ | 壊した対応 | 反転 平均(中位・範囲) | hard 平均(中位・範囲) | P(反転≥実測) | P(hard≥実測) |")
w("|---|---|---|---|---|---|")
desc = {"PL1_risk_global": "risk↔年（risk を全体置換）", "PL2_risk_withinyr": "risk↔本（年内置換・年対応は保存）",
        "PL3_price_global": "**price↔年**（price を全体置換）", "PL4_both_global": "risk も price も",
        "PL5_relw_fixed": "stop 政策を bp で**一定**に固定（relw 一定）"}
for k, v in PL.items():
    w("| {k} | {d} | {tm:.2f} ({tmd:.0f}, {t0}-{t1}) | {hm:.2f} ({hmd:.0f}, {h0}-{h1}) | {pt:.3f} | {ph:.3f} |".format(
        k=k, d=desc[k], tm=v["tot_mean"], tmd=v["tot_med"], t0=v["tot_rng"][0], t1=v["tot_rng"][1],
        hm=v["hard_mean"], hmd=v["hard_med"], h0=v["hard_rng"][0], h1=v["hard_rng"][1],
        pt=v["p_tot"], ph=v["p_hard"]))
w("")
w(f"実測 = 反転 **{obs['U_bp'][0]}** / hard **{obs['U_bp'][1]}**。")
w("")
w("## 5. 事前固定 B4 の再判定")
b4_tot = PL["PL1_risk_global"]["p_tot"] >= 0.05
b4_hard = PL["PL1_risk_global"]["p_hard"] >= 0.05
w(f"- c98 が宣言した B4（PL1 の反転数が実測以上 ⇒ 集計ノイズ）: 反測 p {PL['PL1_risk_global']['p_tot']:.3f} ⇒ **{'成立=H98-A 破壊' if b4_tot else '不成立'}**")
w(f"- hard 反転で測り直すと: p {PL['PL1_risk_global']['p_hard']:.3f} ⇒ **{'成立' if b4_hard else '不成立'}**")
w(f"- PL3（price↔年 を壊す）: 反転 {PL['PL3_price_global']['tot_mean']:.2f}・hard {PL['PL3_price_global']['hard_mean']:.2f}")
w(f"- PL5（stop 政策を bp 一定に固定）: 反転 {PL['PL5_relw_fixed']['tot_mean']:.2f}・hard {PL['PL5_relw_fixed']['hard_mean']:.2f}")
json.dump(dict(N=N, obs={k: [v[0], v[1], v[2]] for k, v in obs.items()}, PL=PL,
               YS={f"{k[0]}|{k[1]}|{k[2]}": (None if not np.isfinite(v[0]) else v[0], v[1]) for k, v in YS.items()},
               years=rows, dec=dec, ooscheck=[[q, bool(a), bool(b)] for q, a, b in ooscheck]),
          open(OUT_JS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(OUT_MD, "w", encoding="utf-8").write("\n".join(L))
print("\n".join(L))
