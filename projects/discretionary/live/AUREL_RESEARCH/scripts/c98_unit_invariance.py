# c98 / H98-A (= cycle97 H97-B): unit-invariance audit of this lane's path conclusions.
# READ-ONLY. Existing caches only. No new scan, no MT5, no orders.
import json, os, csv, math, sys
import numpy as np

RES = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json")
MACRO = os.path.join(RES, "data", "macro", "XAU_daily_er.csv")
OUT_MD = os.path.join(RES, "data", "c98_unit_invariance_result.md")
OUT_JS = os.path.join(RES, "data", "c98_unit_invariance.json")
rng = np.random.default_rng(98098)

# ---------- load cache ----------
d = json.load(open(CACHE, encoding="utf-8"))
T = d["trades"]
frozen = d["frozen"]

et, yr, jh, risk, Rr, hold = [], [], [], [], [], []
wk, sd, er, mfeR, maeR = [], [], [], [], []
for t in T:
    m = t.get("mfe") or []
    a = t.get("mae") or []
    if not m or not a:
        continue
    et.append(t["entry_time"]); yr.append(t["year"]); jh.append(t["jh"])
    risk.append(t["risk"]); Rr.append(t["R"]); hold.append(t["hold"])
    wk.append(t["wall_kind"]); sd.append(t["side"]); er.append(t["exit_reason"])
    mfeR.append(max(m)); maeR.append(max(a))

et = np.asarray(et, float); yr = np.asarray(yr, int); jh = np.asarray(jh, int)
risk = np.asarray(risk, float); Rr = np.asarray(Rr, float); hold = np.asarray(hold, float)
mfeR = np.asarray(mfeR, float); maeR = np.asarray(maeR, float)
wk = np.asarray(wk); sd = np.asarray(sd); er = np.asarray(er)
N0 = len(et)

# ---------- price / vol, strictly "known <= entry_time" (no lookahead) ----------
kn, lc, v20 = [], [], []
with open(MACRO, encoding="utf-8") as f:
    for row in csv.DictReader(f):
        try:
            k = float(row["known"]); p = math.exp(float(row["lc"]))
        except Exception:
            continue
        try:
            v = float(row["vol20"])
        except Exception:
            v = float("nan")
        kn.append(k); lc.append(p); v20.append(v)
kn = np.asarray(kn, float); lc = np.asarray(lc, float); v20 = np.asarray(v20, float)
o = np.argsort(kn); kn, lc, v20 = kn[o], lc[o], v20[o]

pos = np.searchsorted(kn, et, side="right") - 1
ok = pos >= 0
price = np.full(N0, np.nan); vol = np.full(N0, np.nan)
price[ok] = lc[pos[ok]]; vol[ok] = v20[pos[ok]]
keep = np.isfinite(price) & np.isfinite(vol) & (price > 0) & (vol > 0) & (risk > 0)
drop_price = int((~(np.isfinite(price) & (price > 0))).sum())
drop_vol = int((np.isfinite(price) & ~np.isfinite(vol)).sum())

for nm in ("et yr jh risk Rr hold mfeR maeR price vol").split():
    globals()[nm] = globals()[nm][keep]
wk = wk[keep]; sd = sd[keep]; er = er[keep]
N = len(et)
day = (et // 86400).astype(np.int64)

relw_bp = risk / price * 1e4           # relative stop width (c97's drifting quantity)

# ---------- units ----------
# U_R  : /risk                (current habit; risk is a DESIGN variable)
# U_bp : /price               (design-free; carries price-level trend)
# U_vol: /(price*vol20)       (market-scale-free)
# U_px : /price with risk held CONSTANT at the global median -> isolates price-level channel
risk_med = float(np.median(risk))
def to_units(v_R, rk):
    return {
        "U_R":   v_R,
        "U_bp":  v_R * rk / price * 1e4,
        "U_vol": v_R * rk / (price * vol) * 1e4,
        "U_px":  v_R * risk_med / price * 1e4,
    }
UNITS = ["U_R", "U_bp", "U_vol", "U_px"]

# ---------- quantities ----------
m_sl = (er == "SL"); m_tp = (er == "TP")

def build_values(rk):
    mf = to_units(mfeR, rk); ma = to_units(maeR, rk)
    V = {}
    for u in UNITS:
        V[("Q1", u)] = (mf[u], m_sl)                 # E[mfe | SL]
        V[("Q3", u)] = (mf[u], np.ones(N, bool))     # E[mfe | all]
        V[("Q5", u)] = (ma[u], m_tp)                 # E[mae | TP]
        V[("Q4", u)] = (hold, np.ones(N, bool))      # control: already unit-free
    # Q2: tail rate. per-unit threshold = 85th pct of the SL subset in THAT unit
    thr = {}
    for u in UNITS:
        th = float(np.quantile(mf[u][m_sl], 0.85))
        thr[u] = th
        V[("Q2", u)] = ((mf[u] > th).astype(float), m_sl)
    return V, thr

QLAB = {"Q1": "E[mfe|SL]", "Q2": "P(mfe>q85|SL)", "Q3": "E[mfe|all]",
        "Q4": "hold (control)", "Q5": "E[mae|TP]"}

# ---------- axes ----------
jb = np.where(jh < 8, 0, np.where(jh < 14, 1, np.where(jh < 20, 2, 3)))
AX = {}
AX["T_late_vs_early"] = (yr >= 2018, yr <= 2017)
AX["W_outer_vs_rest"] = (wk == "outer", wk != "outer")
AX["S_buy_vs_sell"]   = (sd == "BUY", sd != "BUY")
# H: hour block with most trades vs fewest (fixed by sample size, not by outcome)
cnt = [int((jb == b).sum()) for b in range(4)]
hi, lo = int(np.argmax(cnt)), int(np.argmin(cnt))
AX["H_blk%d_vs_blk%d" % (hi, lo)] = (jb == hi, jb == lo)
AXN = list(AX.keys())

def diff(v, msk, g1, g2):
    a = v[msk & g1]; b = v[msk & g2]
    if len(a) < 20 or len(b) < 20:
        return float("nan")
    return float(a.mean() - b.mean())

V0, THR = build_values(risk)

point = {}
for q in QLAB:
    for u in UNITS:
        v, msk = V0[(q, u)]
        for an in AXN:
            g1, g2 = AX[an]
            point[(q, u, an)] = diff(v, msk, g1, g2)

# ---------- block bootstrap (by calendar day) ----------
B = 2000
udays, dinv = np.unique(day, return_inverse=True)
order = np.argsort(dinv, kind="stable")
starts = np.searchsorted(dinv[order], np.arange(len(udays)))
ends = np.append(starts[1:], len(order))
day_idx = [order[starts[i]:ends[i]] for i in range(len(udays))]
nD = len(udays)

keys = [(q, u, an) for q in QLAB for u in UNITS for an in AXN]
boot = {k: np.empty(B) for k in keys}
for bi in range(B):
    pick = rng.integers(0, nD, nD)
    idx = np.concatenate([day_idx[p] for p in pick])
    for q in QLAB:
        for u in UNITS:
            v, msk = V0[(q, u)]
            vv = v[idx]; mm = msk[idx]
            for an in AXN:
                g1, g2 = AX[an]
                a = mm & g1[idx]; b = mm & g2[idx]
                na, nb = int(a.sum()), int(b.sum())
                boot[(q, u, an)][bi] = (vv[a].sum()/na - vv[b].sum()/nb) if (na >= 20 and nb >= 20) else np.nan

def ci(x):
    x = x[np.isfinite(x)]
    if len(x) < 50: return (float("nan"), float("nan"))
    return (float(np.quantile(x, 0.025)), float(np.quantile(x, 0.975)))

# ---------- flip detection: U_R vs U_bp (primary), U_R vs U_vol (secondary) ----------
def flip_table(uA, uB):
    rows = []
    for q in QLAB:
        for an in AXN:
            dA = point[(q, uA, an)]; dB = point[(q, uB, an)]
            if not (np.isfinite(dA) and np.isfinite(dB)):
                rows.append(dict(q=q, ax=an, dA=dA, dB=dB, flip=None, both_sig=None, p_flip=None)); continue
            flip = (np.sign(dA) != np.sign(dB)) and dA != 0 and dB != 0
            cA = ci(boot[(q, uA, an)]); cB = ci(boot[(q, uB, an)])
            sigA = np.isfinite(cA[0]) and (cA[0] > 0 or cA[1] < 0)
            sigB = np.isfinite(cB[0]) and (cB[0] > 0 or cB[1] < 0)
            ba, bb = boot[(q, uA, an)], boot[(q, uB, an)]
            fin = np.isfinite(ba) & np.isfinite(bb)
            p_flip = float((np.sign(ba[fin]) != np.sign(bb[fin])).mean()) if fin.sum() > 50 else float("nan")
            rows.append(dict(q=q, ax=an, dA=dA, dB=dB, ciA=cA, ciB=cB,
                             sigA=bool(sigA), sigB=bool(sigB),
                             flip=bool(flip), both_sig=bool(sigA and sigB), p_flip=p_flip))
    return rows

FL_bp = flip_table("U_R", "U_bp")
FL_vol = flip_table("U_R", "U_vol")
FL_bpvol = flip_table("U_bp", "U_vol")     # B3 check

# ---------- P3: per-trade rank agreement ----------
def spearman(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    f = np.isfinite(a) & np.isfinite(b)
    a, b = a[f], b[f]
    if len(a) < 10: return float("nan")
    ra = np.argsort(np.argsort(a)).astype(float); rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean(); rb -= rb.mean()
    return float((ra*rb).sum() / math.sqrt((ra*ra).sum()*(rb*rb).sum()))

mfu = to_units(mfeR, risk)
P3 = {u: spearman(mfu["U_R"][m_sl], mfu[u][m_sl]) for u in ("U_bp", "U_vol", "U_px")}
P3_all = {u: spearman(mfu["U_R"], mfu[u]) for u in ("U_bp", "U_vol", "U_px")}

# ---------- time axis: year Spearman per unit, full / IS / OOS ----------
def yr_spear(vals, msk, sub):
    m = msk & sub
    ys = np.unique(yr[m])
    xs, zs = [], []
    for y in ys:
        s = m & (yr == y)
        if s.sum() < 30: continue
        xs.append(float(y)); zs.append(float(vals[s].mean()))
    if len(xs) < 5: return float("nan"), len(xs)
    return spearman(xs, zs), len(xs)

IS = (yr <= 2017); OOS = (yr >= 2018); ALL = np.ones(N, bool)
YS = {}
for q in ("Q1", "Q2", "Q3", "Q4", "Q5"):
    for u in UNITS:
        v, msk = V0[(q, u)]
        for lab, sub in (("full", ALL), ("IS", IS), ("OOS", OOS)):
            r, k = yr_spear(v, msk, sub)
            YS[(q, u, lab)] = (r, k)

# ---------- analytic mechanism: log-decomposition of the R->bp gap ----------
# log mfe_bp = log mfe_R + log(risk/price) ; so the unit gap on any contrast
# is driven by the group difference in log relative stop width.
def mlog(x, m):
    xx = x[m]; xx = xx[xx > 0]
    return float(np.log(xx).mean()) if len(xx) else float("nan")
MECH = {}
for an in AXN:
    g1, g2 = AX[an]
    MECH[an] = dict(
        d_log_relw=mlog(relw_bp, m_sl & g1) - mlog(relw_bp, m_sl & g2),
        d_log_risk=mlog(risk, m_sl & g1) - mlog(risk, m_sl & g2),
        d_log_price=mlog(price, m_sl & g1) - mlog(price, m_sl & g2),
        n1=int((m_sl & g1).sum()), n2=int((m_sl & g2).sum()),
    )

# ---------- B4 placebo: permute risk ----------
def flips_for_risk(rk, uB="U_bp"):
    V, _ = build_values(rk)
    n = 0; detail = []
    for q in QLAB:
        for an in AXN:
            v, msk = V[(q, uB)]
            g1, g2 = AX[an]
            dB = diff(v, msk, g1, g2); dA = point[(q, "U_R", an)]
            if np.isfinite(dA) and np.isfinite(dB) and np.sign(dA) != np.sign(dB):
                n += 1; detail.append((q, an))
    return n, detail

NPL = 200
pl_global = np.empty(NPL, int); pl_within = np.empty(NPL, int)
for i in range(NPL):
    pl_global[i] = flips_for_risk(rng.permutation(risk))[0]
    rk = risk.copy()
    for y in np.unique(yr):
        s = np.where(yr == y)[0]
        rk[s] = rng.permutation(risk[s])
    pl_within[i] = flips_for_risk(rk)[0]

obs_flips = sum(1 for r in FL_bp if r["flip"])
obs_flips_T = sum(1 for r in FL_bp if r["flip"] and r["ax"] == "T_late_vs_early")
obs_flips_X = obs_flips - obs_flips_T

# ---------- report ----------
L = []
w = L.append
w("# c98 / H98-A — 単位不変性の監査（path 結論は R 単位の産物か）")
w("")
w("事前固定 = `data/c98_prereg.md`（走らせる前に書いた）。母数 = `c1_reaccel_paths_2010_2026.json`（新規 scan ゼロ）。")
w("")
w("## 0. 標本")
w(f"- cache trades {len(T)} / 経路あり {N0} / price+vol20 が `known <= entry_time` で取れた **N = {N}**（価格欠落 {drop_price}・vol20 欠落 {drop_vol}）")
w(f"- frozen = {json.dumps(frozen)}")
w(f"- SL {int(m_sl.sum())} / TP {int(m_tp.sum())} / 他 {N-int(m_sl.sum())-int(m_tp.sum())}")
w(f"- 相対 stop 幅 risk/price: 中位 {np.median(relw_bp):.2f} bp（2010 {np.median(relw_bp[yr==2010]):.2f} → 2026 {np.median(relw_bp[yr==2026]):.2f}）")
w(f"- Q2 の単位別閾値（SL 分布の 85 パーセンタイル）= " + " / ".join(f"{u} {THR[u]:.4g}" for u in UNITS))
w(f"- 軸 H は本数で固定: blk{hi}(n {cnt[hi]}) vs blk{lo}(n {cnt[lo]})、ブロック数 {cnt}")
w(f"- 日ブロック bootstrap: 日数 {nD}・B = {B}")
w("")
w("## 1. 主判定: U_R vs U_bp の符号反転")
w("")
w("| Q | 軸 | d(U_R) | 95%CI | d(U_bp) | 95%CI | 両方有意 | 反転 | P(反転) |")
w("|---|---|---|---|---|---|---|---|---|")
for r in FL_bp:
    if r["flip"] is None:
        w(f"| {r['q']} | {r['ax']} | n/a | | n/a | | | | |"); continue
    w("| {q} | {ax} | {dA:+.4f} | [{a0:+.4f},{a1:+.4f}] | {dB:+.4f} | [{b0:+.4f},{b1:+.4f}] | {bs} | {fl} | {pf:.3f} |".format(
        q=r["q"], ax=r["ax"], dA=r["dA"], a0=r["ciA"][0], a1=r["ciA"][1], dB=r["dB"],
        b0=r["ciB"][0], b1=r["ciB"][1], bs=("yes" if r["both_sig"] else "no"),
        fl=("**FLIP**" if r["flip"] else "-"), pf=r["p_flip"]))
w("")
w(f"反転合計 **{obs_flips}/20**（時間軸 T {obs_flips_T}/5・期間内横断 W/S/H {obs_flips_X}/15）")
w("")
w("### 両方 bootstrap 有意 かつ 反転（= 実質的な反転）")
hard = [r for r in FL_bp if r["flip"] and r["both_sig"]]
if hard:
    for r in hard:
        w(f"- **{r['q']} / {r['ax']}**: U_R {r['dA']:+.4f} [{r['ciA'][0]:+.4f},{r['ciA'][1]:+.4f}] vs U_bp {r['dB']:+.4f} [{r['ciB'][0]:+.4f},{r['ciB'][1]:+.4f}]・P(反転) {r['p_flip']:.3f}・Bonferroni(20) p {min(1.0,(1-r['p_flip'])*20):.3g}")
else:
    w("- なし")
w("")
w("## 2. U_R vs U_vol / U_bp vs U_vol（B3）")
w("")
w("| Q | 軸 | d(U_R) | d(U_vol) | 反転 | d(U_bp) | d(U_vol) | bp-vol 反転 |")
w("|---|---|---|---|---|---|---|---|")
for r, r2 in zip(FL_vol, FL_bpvol):
    if r["flip"] is None: continue
    w(f"| {r['q']} | {r['ax']} | {r['dA']:+.4f} | {r['dB']:+.4f} | {'**FLIP**' if r['flip'] else '-'} | {r2['dA']:+.4f} | {r2['dB']:+.4f} | {'**FLIP**' if r2['flip'] else '-'} |")
w("")
w(f"U_R vs U_vol 反転 **{sum(1 for r in FL_vol if r['flip'])}/20** ／ U_bp vs U_vol 反転 **{sum(1 for r in FL_bpvol if r['flip'])}/20**")
w("")
w("## 3. 時間軸: Spearman(year, Q) 単位別・full/IS/OOS")
w("")
w("| Q | 窓 | " + " | ".join(UNITS) + " | 年数 |")
w("|---|---|---|---|---|---|---|")
for q in ("Q1", "Q2", "Q3", "Q4", "Q5"):
    for lab in ("full", "IS", "OOS"):
        vals = " | ".join(f"{YS[(q,u,lab)][0]:+.3f}" for u in UNITS)
        w(f"| {q} {QLAB[q]} | {lab} | {vals} | {YS[(q,'U_R',lab)][1]} |")
w("")
w("## 4. P3 per-trade 順位一致 Spearman(mfe_R, mfe_X)")
w("")
w("| 部分集合 | " + " | ".join(P3.keys()) + " |")
w("|---|---|---|---|")
w("| SL 本 | " + " | ".join(f"{P3[u]:+.4f}" for u in P3) + " |")
w("| 全本 | " + " | ".join(f"{P3_all[u]:+.4f}" for u in P3_all) + " |")
w("")
w("## 5. 機構（解析的）: log mfe_bp = log mfe_R + log(risk) − log(price)")
w("")
w("| 軸 | n1/n2(SL) | Δ log relw | Δ log risk | Δ log price |")
w("|---|---|---|---|---|")
for an in AXN:
    m = MECH[an]
    w(f"| {an} | {m['n1']}/{m['n2']} | {m['d_log_relw']:+.4f} | {m['d_log_risk']:+.4f} | {m['d_log_price']:+.4f} |")
w("")
w("## 6. B4 プラセボ（risk 列の置換・各 %d 回）" % NPL)
w("")
w(f"- 実データの反転数（U_R vs U_bp・20 本中）= **{obs_flips}**")
w(f"- PL1 全体置換（risk-year の対応を破壊）: 平均 {pl_global.mean():.2f}・中位 {np.median(pl_global):.1f}・範囲 [{pl_global.min()},{pl_global.max()}]・P(≥実測) = **{float((pl_global>=obs_flips).mean()):.3f}**")
w(f"- PL2 年内置換（risk-year の対応を保存）: 平均 {pl_within.mean():.2f}・中位 {np.median(pl_within):.1f}・範囲 [{pl_within.min()},{pl_within.max()}]・P(≥実測) = **{float((pl_within>=obs_flips).mean()):.3f}**")
w("")
w("## 7. 事前固定の判定")
P1 = any(r["flip"] for r in FL_bp if r["ax"] == "T_late_vs_early" and r["q"] in ("Q1", "Q2", "Q3"))
P2 = (obs_flips_X == 0)
P3ok = all(v >= 0.80 for v in P3.values())
P4 = not any(r["flip"] for r in FL_bp if r["q"] == "Q4")
sgn = lambda x: (0 if not np.isfinite(x) else (1 if x > 0 else (-1 if x < 0 else 0)))
P5 = sum(1 for q in ("Q1","Q2","Q3","Q5") if sgn(YS[(q,"U_vol","full")][0]) == sgn(YS[(q,"U_bp","full")][0])) \
     >= sum(1 for q in ("Q1","Q2","Q3","Q5") if sgn(YS[(q,"U_vol","full")][0]) == sgn(YS[(q,"U_R","full")][0]))
B1 = any(r["flip"] and r["both_sig"] for r in FL_bp if r["ax"] != "T_late_vs_early")
B2 = not P1
B3 = any(r["flip"] for r in FL_bpvol if r["ax"] == "T_late_vs_early")
B4 = bool((pl_global >= obs_flips).mean() >= 0.05)
for k, v in (("P1 T で Q1/Q2/Q3 のどれかが反転", P1), ("P2 期間内横断で反転 0", P2),
             ("P3 per-trade Spearman >= 0.80", P3ok), ("P4 対照 Q4 は反転しない", P4),
             ("P5 U_vol は U_bp 寄り", P5)):
    w(f"- {k}: **{'的中' if v else '外れ'}**")
w("")
for k, v in (("B1 横断軸で有意な反転(時間軸限定版の破壊)", B1), ("B2 T で反転 0 ⇒ H97-B 空振り", B2),
             ("B3 bp と vol が時間軸で不一致 ⇒ 特権的な単位なし", B3),
             ("B4 プラセボが実測以上の反転 ⇒ 集計ノイズ", B4)):
    w(f"- {k}: **{'成立' if v else '不成立'}**")
w("")
verdict = "H98-A 破壊" if (B2 or B4) else ("H98-A 生存（ただし B3 で主張を弱める）" if B3 else "H98-A 生存")
w(f"**判定 = {verdict}**")

open(OUT_MD, "w", encoding="utf-8").write("\n".join(L))
js = dict(N=N, N0=N0, nD=nD, B=B, NPL=NPL, frozen=frozen, thr=THR,
          point={f"{k[0]}|{k[1]}|{k[2]}": (None if not np.isfinite(v) else v) for k, v in point.items()},
          ci={f"{k[0]}|{k[1]}|{k[2]}": ci(boot[k]) for k in keys},
          yr_spear={f"{k[0]}|{k[1]}|{k[2]}": (None if not np.isfinite(v[0]) else v[0], v[1]) for k, v in YS.items()},
          P3=P3, P3_all=P3_all, mech=MECH,
          flips_bp=obs_flips, flips_T=obs_flips_T, flips_X=obs_flips_X,
          flips_vol=sum(1 for r in FL_vol if r["flip"]), flips_bpvol=sum(1 for r in FL_bpvol if r["flip"]),
          placebo_global=pl_global.tolist(), placebo_within=pl_within.tolist(),
          hard_flips=[(r["q"], r["ax"]) for r in hard],
          prereg=dict(P1=bool(P1), P2=bool(P2), P3=bool(P3ok), P4=bool(P4), P5=bool(P5),
                      B1=bool(B1), B2=bool(B2), B3=bool(B3), B4=bool(B4)), verdict=verdict)
json.dump(js, open(OUT_JS, "w", encoding="utf-8"), ensure_ascii=False, indent=1,
          default=lambda o: None if isinstance(o, float) and not np.isfinite(o) else float(o))
print("\n".join(L))
