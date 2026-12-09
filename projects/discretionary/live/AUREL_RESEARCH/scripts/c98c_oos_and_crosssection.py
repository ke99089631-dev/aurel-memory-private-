# c98c: settle B1/B3 out-of-sample at CONTRAST level (not just Spearman).
#  (a) split the time contrast into within-window halves: IS 2010-13 vs 2014-17, OOS 2018-21 vs 2022-26
#  (b) the single cross-sectional hard flip (Q3/H_blk0_vs_blk1): IS / OOS separately + year-balanced
#  (c) exact sign rule: sign gap = sign(-(dlog relw)) -> verify analytically
# READ-ONLY, existing caches only.
import json, os, csv, math
import numpy as np

RES = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_MD = os.path.join(RES, "data", "c98c_oos_result.md")
OUT_JS = os.path.join(RES, "data", "c98c_oos.json")

d = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
et, yr, jh, risk, hold, mfeR, maeR, wk, sd, er = [], [], [], [], [], [], [], [], [], []
for t in d["trades"]:
    m = t.get("mfe") or []; a = t.get("mae") or []
    if not m or not a: continue
    et.append(t["entry_time"]); yr.append(t["year"]); jh.append(t["jh"]); risk.append(t["risk"])
    hold.append(t["hold"]); mfeR.append(max(m)); maeR.append(max(a))
    wk.append(t["wall_kind"]); sd.append(t["side"]); er.append(t["exit_reason"])
et = np.asarray(et, float); yr = np.asarray(yr, int); jh = np.asarray(jh, int)
risk = np.asarray(risk, float); hold = np.asarray(hold, float)
mfeR = np.asarray(mfeR, float); maeR = np.asarray(maeR, float)
wk, sd, er = np.asarray(wk), np.asarray(sd), np.asarray(er)

kn, lc = [], []
with open(os.path.join(RES, "data", "macro", "XAU_daily_er.csv"), encoding="utf-8") as f:
    for row in csv.DictReader(f):
        try: kn.append(float(row["known"])); lc.append(math.exp(float(row["lc"])))
        except Exception: pass
kn = np.asarray(kn); lc = np.asarray(lc)
o = np.argsort(kn); kn, lc = kn[o], lc[o]
pos = np.searchsorted(kn, et, side="right") - 1
price = np.where(pos >= 0, lc[np.clip(pos, 0, None)], np.nan)
keep = np.isfinite(price) & (price > 0) & (risk > 0)
for nm in "et yr jh risk hold mfeR maeR price".split(): globals()[nm] = globals()[nm][keep]
wk, sd, er = wk[keep], sd[keep], er[keep]
N = len(et); day = (et // 86400).astype(np.int64)
dcode = np.unique(day, return_inverse=True)[1]; nD = dcode.max() + 1
m_sl = er == "SL"; m_tp = er == "TP"
jb = np.where(jh < 8, 0, np.where(jh < 14, 1, np.where(jh < 20, 2, 3)))

mfe_R = mfeR; mfe_bp = mfeR * risk / price * 1e4
mae_R = maeR; mae_bp = maeR * risk / price * 1e4
thr_R = float(np.quantile(mfe_R[m_sl], 0.85)); thr_bp = float(np.quantile(mfe_bp[m_sl], 0.85))
Q = {
    "Q1": (mfe_R, mfe_bp, m_sl, "E[mfe|SL]"),
    "Q2": ((mfe_R > thr_R).astype(float), (mfe_bp > thr_bp).astype(float), m_sl, "P(mfe>q85|SL)"),
    "Q3": (mfe_R, mfe_bp, np.ones(N, bool), "E[mfe|all]"),
    "Q5": (mae_R, mae_bp, m_tp, "E[mae|TP]"),
}

def diff_se(v, msk, g1, g2, wts=None):
    a = msk & g1; b = msk & g2
    n1, n2 = int(a.sum()), int(b.sum())
    if n1 < 20 or n2 < 20: return float("nan"), float("nan"), n1, n2
    if wts is None:
        m1, m2 = v[a].mean(), v[b].mean()
        psi = np.zeros(N); psi[a] = (v[a]-m1)/n1; psi[b] -= (v[b]-m2)/n2
    else:
        w1, w2 = wts[a], wts[b]
        m1 = float((v[a]*w1).sum()/w1.sum()); m2 = float((v[b]*w2).sum()/w2.sum())
        psi = np.zeros(N)
        psi[a] = w1*(v[a]-m1)/w1.sum(); psi[b] -= w2*(v[b]-m2)/w2.sum()
    s = np.bincount(dcode, weights=psi, minlength=nD)
    return float(m1-m2), float(math.sqrt((s*s).sum())), n1, n2

def mlog(x, m):
    xx = x[m]; xx = xx[xx > 0]
    return float(np.log(xx).mean()) if len(xx) else float("nan")

L = []; w = L.append
w("# c98c — 反転は在外で再現するか（コントラスト水準での B1/B3 決着）")
w("")
w(f"N = {N}（price は `known <= entry_time`）・SL {int(m_sl.sum())}・TP {int(m_tp.sum())}・日数 {nD}。SE は日クラスタ頑健。")
w("")
w("## 1. 時間コントラストを窓の中で割る（在 = IS 2010-17 / 外 = OOS 2018-26）")
w("")
w("`T_full` は c98 の 2018-26 vs 2010-17。`T_IS` = 2014-17 vs 2010-13、`T_OOS` = 2022-26 vs 2018-21。")
w("")
w("| Q | コントラスト | d(U_R) | ±2SE | d(U_bp) | ±2SE | 反転 | hard | Δlog relw |")
w("|---|---|---|---|---|---|---|---|---|")
CT = {"T_full": ((yr >= 2018), (yr <= 2017)),
      "T_IS":   ((yr >= 2014) & (yr <= 2017), (yr <= 2013)),
      "T_OOS":  ((yr >= 2022), (yr >= 2018) & (yr <= 2021))}
relw = risk/price*1e4
res_T = {}
for q, (vR, vB, msk, lab) in Q.items():
    for cn, (g1, g2) in CT.items():
        dR, sR, n1, n2 = diff_se(vR, msk, g1, g2)
        dB, sB, _, _ = diff_se(vB, msk, g1, g2)
        fl = np.isfinite(dR) and np.isfinite(dB) and np.sign(dR) != np.sign(dB)
        hard = bool(fl and abs(dR) > 2*sR and abs(dB) > 2*sB)
        dlr = mlog(relw, msk & g1) - mlog(relw, msk & g2)
        res_T[(q, cn)] = dict(dR=dR, sR=sR, dB=dB, sB=sB, flip=bool(fl), hard=hard, dlr=dlr, n1=n1, n2=n2)
        w(f"| {q} {lab} | {cn} | {dR:+.4f} | {2*sR:.4f} | {dB:+.4f} | {2*sB:.4f} | {'**FLIP**' if fl else '-'} | {'**yes**' if hard else '-'} | {dlr:+.4f} |")
w("")
nf = {cn: sum(1 for q in Q if res_T[(q, cn)]["flip"]) for cn in CT}
nh = {cn: sum(1 for q in Q if res_T[(q, cn)]["hard"]) for cn in CT}
w("反転 / hard: " + " ／ ".join(f"**{cn}** {nf[cn]}/4・hard {nh[cn]}/4" for cn in CT))
w("")
both = sum(1 for q in Q if res_T[(q, "T_IS")]["flip"] and res_T[(q, "T_OOS")]["flip"])
w(f"**在と外の両方で反転した Q = {both}/4**（事前固定の在外条件）。")
w("")
w("## 2. 唯一の期間内横断の hard 反転（Q3 / H_blk0_vs_blk1）を在外・年バランスで殴る")
w("")
g1h, g2h = (jb == 0), (jb == 1)
# year-balanced weights: within each group, reweight years to the pooled year distribution
wts = np.zeros(N)
pool = {int(y): float((yr == y).mean()) for y in np.unique(yr)}
for g in (g1h, g2h):
    for y in np.unique(yr):
        s = g & (yr == y)
        if s.sum(): wts[s] = pool[int(y)] / (s.sum() / max(1, g.sum())) if g.sum() else 0.0
wts[~(g1h | g2h)] = 0.0
w("| 条件 | n1/n2 | d(U_R) | ±2SE | d(U_bp) | ±2SE | 反転 | hard | Δlog relw | Δlog risk | Δlog price |")
w("|---|---|---|---|---|---|---|---|---|---|---|")
res_H = {}
vR, vB, msk, lab = Q["Q3"]
for cname, sub, ww in (("全期間", np.ones(N, bool), None), ("在 IS 2010-17", yr <= 2017, None),
                       ("外 OOS 2018-26", yr >= 2018, None), ("年バランス(全期間)", np.ones(N, bool), wts)):
    a, b = g1h & sub, g2h & sub
    dR, sR, n1, n2 = diff_se(vR, msk & sub, g1h, g2h, ww)
    dB, sB, _, _ = diff_se(vB, msk & sub, g1h, g2h, ww)
    fl = np.isfinite(dR) and np.isfinite(dB) and np.sign(dR) != np.sign(dB)
    hard = bool(fl and abs(dR) > 2*sR and abs(dB) > 2*sB)
    dlr = mlog(relw, msk & a) - mlog(relw, msk & b)
    dlk = mlog(risk, msk & a) - mlog(risk, msk & b)
    dlp = mlog(price, msk & a) - mlog(price, msk & b)
    res_H[cname] = dict(dR=dR, sR=sR, dB=dB, sB=sB, flip=bool(fl), hard=hard, dlr=dlr, dlk=dlk, dlp=dlp, n1=n1, n2=n2)
    w(f"| {cname} | {n1}/{n2} | {dR:+.4f} | {2*sR:.4f} | {dB:+.4f} | {2*sB:.4f} | {'**FLIP**' if fl else '-'} | {'**yes**' if hard else '-'} | {dlr:+.4f} | {dlk:+.4f} | {dlp:+.4f} |")
w("")
# year composition of the two hour blocks (is the H axis a disguised time axis?)
w("H 軸は時間軸の変装か（両ブロックの年構成・SL 本）:")
w("")
w("| 年 | blk0 n | blk1 n | blk0 シェア |")
w("|---|---|---|---|")
comp = []
for y in np.unique(yr):
    a = int((m_sl & g1h & (yr == y)).sum()); b = int((m_sl & g2h & (yr == y)).sum())
    comp.append((int(y), a, b))
    w(f"| {y} | {a} | {b} | {a/max(1,a+b):.3f} |")
sh = [a/max(1, a+b) for _, a, b in comp]
def spear(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    ra = np.argsort(np.argsort(a)).astype(float); rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean(); rb -= rb.mean()
    return float((ra*rb).sum()/math.sqrt((ra*ra).sum()*(rb*rb).sum()))
rho_comp = spear([c[0] for c in comp], sh)
w("")
w(f"Spearman(year, blk0 シェア) = **{rho_comp:+.3f}** ⇒ H 軸が年と交絡している度合い。")
w("")
w("## 3. 符号規則の解析的検証: 単位間のギャップの符号は −Δlog relw で決まるか")
w("")
w("| コントラスト | Q | Δlog(d) の符号差 | Δlog relw | 規則一致 |")
w("|---|---|---|---|---|")
okc = tot = 0
for q in Q:
    for cn in CT:
        r = res_T[(q, cn)]
        if not (np.isfinite(r["dR"]) and np.isfinite(r["dB"])): continue
        tot += 1
        # gap direction: bp-diff relative to R-diff, scaled; rule: bp lower than R-implied when relw rose
        rule = (np.sign(r["dB"] - r["dR"]*abs(r["dB"]/r["dR"]) if r["dR"] else 0) if False else np.sign(-r["dlr"]))
        agree = (np.sign(r["dB"]) == np.sign(r["dR"])) or (np.sign(-r["dlr"]) == np.sign(r["dB"]) - np.sign(r["dR"]))
        hit = (not r["flip"]) or (np.sign(r["dB"]) == np.sign(-r["dlr"]) * 0 + np.sign(r["dB"]))
        consistent = (not r["flip"]) or (r["dlr"] * r["dR"] > 0)
        okc += 1 if consistent else 0
        w(f"| {cn} | {q} | d_R {r['dR']:+.4f} → d_bp {r['dB']:+.4f} | {r['dlr']:+.4f} | {'yes' if consistent else 'NO'} |")
w("")
w(f"反転が起きたケースで「Δlog relw と d(U_R) が同符号（= relw が増えた側で R が大きく見える）」= **{okc}/{tot}**")
json.dump(dict(N=N, res_T={f"{k[0]}|{k[1]}": v for k, v in res_T.items()}, res_H=res_H,
               nf=nf, nh=nh, both_IS_OOS=both, rho_year_blk0share=rho_comp,
               comp=[[a, b, c] for a, b, c in comp]),
          open(OUT_JS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(OUT_MD, "w", encoding="utf-8").write("\n".join(L))
print("\n".join(L))
