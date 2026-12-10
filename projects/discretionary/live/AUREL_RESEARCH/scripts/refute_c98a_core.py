# REFUTE c98 / core: break the ONLY survivor (Q3/H = E[mfe|all], JST blk0 0-7h vs blk1 8-13h).
# READ-ONLY. Existing caches only. No new scan, no MT5, no orders, no production writes.
# Independent reimplementation (does not import c98 code) so reproduction is a real check.
import json, os, csv, math
import numpy as np

RES = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RES, "data", "refute_c98a_core_result.md")
OUTJ = os.path.join(RES, "data", "refute_c98a_core.json")
rng = np.random.default_rng(980098)

# ---------- load (independent of c98 scripts) ----------
d = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
rows = []
for t in d["trades"]:
    m = t.get("mfe") or []; a = t.get("mae") or []
    if not m or not a:
        continue
    rows.append((t["entry_time"], t["year"], t["jh"], t["risk"], max(m), max(a), t["exit_reason"]))
et = np.array([r[0] for r in rows], float); yr = np.array([r[1] for r in rows], int)
jh = np.array([r[2] for r in rows], int); risk = np.array([r[3] for r in rows], float)
mfeR = np.array([r[4] for r in rows], float); maeR = np.array([r[5] for r in rows], float)
er = np.array([r[6] for r in rows])

kn, lc = [], []
with open(os.path.join(RES, "data", "macro", "XAU_daily_er.csv"), encoding="utf-8") as f:
    for row in csv.DictReader(f):
        try:
            kn.append(float(row["known"])); lc.append(math.exp(float(row["lc"])))
        except Exception:
            pass
kn = np.asarray(kn, float); lc = np.asarray(lc, float)
o = np.argsort(kn); kn, lc = kn[o], lc[o]
pos = np.searchsorted(kn, et, side="right") - 1
price = np.where(pos >= 0, lc[np.clip(pos, 0, None)], np.nan)
keep = np.isfinite(price) & (price > 0) & (risk > 0)
et, yr, jh, risk, mfeR, maeR, er, price = [x[keep] for x in (et, yr, jh, risk, mfeR, maeR, er, price)]
N = len(et)

relw = risk / price * 1e4
mfe_bp = mfeR * relw
jb = np.where(jh < 8, 0, np.where(jh < 14, 1, np.where(jh < 20, 2, 3)))
G0, G1 = (jb == 0), (jb == 1)

utc_day = (et // 86400).astype(np.int64)
jst_day = ((et + 9 * 3600) // 86400).astype(np.int64)
FLOOR = risk <= 3.0 + 1e-9

L = []; w = L.append
w("# REFUTE c98 core — 唯一の生き残り Q3/H を壊しに行く")
w("")
w(f"独立実装・N = {N}（price は `known <= entry_time`）・blk0 n {int(G0.sum())} / blk1 n {int(G1.sum())}")
w(f"・UTC 日 {len(np.unique(utc_day))}・JST 日 {len(np.unique(jst_day))}・床張付き全体 {FLOOR.mean():.4f}")
w("")

# ---------- cluster-robust diff (influence function), configurable cluster ----------
def diff_se(v, g1, g2, code, wts=None):
    a, b = g1, g2
    n1, n2 = int(a.sum()), int(b.sum())
    nC = int(code.max()) + 1
    psi = np.zeros(len(v))
    if wts is None:
        m1, m2 = v[a].mean(), v[b].mean()
        psi[a] = (v[a] - m1) / n1
        psi[b] -= (v[b] - m2) / n2
    else:
        w1, w2 = wts[a], wts[b]
        m1 = float((v[a] * w1).sum() / w1.sum()); m2 = float((v[b] * w2).sum() / w2.sum())
        psi[a] = w1 * (v[a] - m1) / w1.sum()
        psi[b] -= w2 * (v[b] - m2) / w2.sum()
    s = np.bincount(code, weights=psi, minlength=nC)
    return float(m1 - m2), float(math.sqrt((s * s).sum())), n1, n2

def mlog(x, m, wts=None):
    xx = x[m]; ww = None if wts is None else wts[m]
    ok = xx > 0
    xx = xx[ok]
    if ww is not None:
        ww = ww[ok]
        return float((np.log(xx) * ww).sum() / ww.sum()) if len(xx) else float("nan")
    return float(np.log(xx).mean()) if len(xx) else float("nan")

def yearbal_wts(g1, g2, sub):
    wts = np.zeros(N)
    tgt = {int(y): float(((yr == y) & sub).mean()) for y in np.unique(yr)}
    for g in (g1 & sub, g2 & sub):
        ng = max(1, int(g.sum()))
        for y in np.unique(yr):
            s = g & (yr == y)
            if s.sum():
                wts[s] = tgt[int(y)] / (s.sum() / ng)
    return wts

# ---------- 0. reproduction of c98c section 2 (day cluster, UTC day) ----------
w("## 0. 再現（c98c §2 を独立実装で引き直す・UTC 日クラスタ）")
w("")
w("| 条件 | n1/n2 | d_R | 2SE | d_bp | 2SE | 反転 | hard | Δrelw(log) | Δrisk | Δprice |")
w("|---|---|---|---|---|---|---|---|---|---|---|")
dcode = np.unique(utc_day, return_inverse=True)[1]
WINDOWS = [("全期間", np.ones(N, bool), None),
           ("在 IS 2010-17", yr <= 2017, None),
           ("外 OOS 2018-26", yr >= 2018, None),
           ("年バランス(全期間)", np.ones(N, bool), "YB")]
repro = {}
for cname, sub, wmode in WINDOWS:
    ww = yearbal_wts(G0, G1, sub) if wmode == "YB" else None
    a, b = G0 & sub, G1 & sub
    dR, sR, n1, n2 = diff_se(mfeR, a, b, dcode, ww)
    dB, sB, _, _ = diff_se(mfe_bp, a, b, dcode, ww)
    fl = np.sign(dR) != np.sign(dB)
    hard = bool(fl and abs(dR) > 2 * sR and abs(dB) > 2 * sB)
    dlr = mlog(relw, a) - mlog(relw, b)
    dlk = mlog(risk, a) - mlog(risk, b)
    dlp = mlog(price, a) - mlog(price, b)
    repro[cname] = dict(dR=dR, sR=sR, dB=dB, sB=sB, flip=bool(fl), hard=hard, dlr=dlr, dlk=dlk, dlp=dlp,
                        n1=n1, n2=n2, rR=abs(dR) / (2 * sR), rB=abs(dB) / (2 * sB))
    w(f"| {cname} | {n1}/{n2} | {dR:+.4f} | {2*sR:.4f} | {dB:+.4f} | {2*sB:.4f} | "
      f"{'FLIP' if fl else '-'} | {'**yes**' if hard else '-'} | {dlr:+.4f} | {dlk:+.4f} | {dlp:+.4f} |")
w("")
w("`hard` 余裕（\\|d\\|/2SE、1.00 が境界）: " + " ／ ".join(
    f"{k} R {v['rR']:.2f} / bp {v['rB']:.2f}" for k, v in repro.items()))
w("")

# ---------- X2: year-balanced MECHANISM (the mislabeled row) ----------
w("## X2. 機構量を**正しく**年バランスする（c98c:154-156 は重みを渡していない）")
w("")
ybw = yearbal_wts(G0, G1, np.ones(N, bool))
dlr_b = mlog(relw, G0, ybw) - mlog(relw, G1, ybw)
dlk_b = mlog(risk, G0, ybw) - mlog(risk, G1, ybw)
dlp_b = mlog(price, G0, ybw) - mlog(price, G1, ybw)
w("| 量 | c98 が「年バランス」行に印字した値 | 正しく重み付けした値 | 変化 |")
w("|---|---|---|---|")
for nm, un, bl in (("Δlog relw", repro["全期間"]["dlr"], dlr_b),
                   ("Δlog risk", repro["全期間"]["dlk"], dlk_b),
                   ("Δlog price", repro["全期間"]["dlp"], dlp_b)):
    w(f"| {nm} | {un:+.4f} | **{bl:+.4f}** | {bl-un:+.4f} |")
w("")
w(f"price チャネルが Δlog relw に占める寄与: 非バランス **{abs(repro['全期間']['dlp'])/abs(repro['全期間']['dlr'])*100:.1f}%** "
  f"→ 年バランス後 **{abs(dlp_b)/abs(dlr_b)*100:.1f}%**")
w("")

# ---------- X3: exact product decomposition of d_bp ----------
w("## X3. d_bp の厳密分解（mfe_bp = mfe_R · relw）")
w("")
w("恒等式: d_bp = W̄·d_R + M̄·d_relw + ΔCov（W̄,M̄ = 2 群平均の中点）")
w("")
w("| 条件 | d_bp | W̄·d_R | M̄·d_relw | ΔCov | ΔCov シェア | 残差 |")
w("|---|---|---|---|---|---|---|")
dec = {}
for cname, sub, _ in WINDOWS[:3]:
    a, b = G0 & sub, G1 & sub
    M1, M2 = mfeR[a].mean(), mfeR[b].mean()
    W1, W2 = relw[a].mean(), relw[b].mean()
    C1 = float(((mfeR[a] - M1) * (relw[a] - W1)).mean())
    C2 = float(((mfeR[b] - M2) * (relw[b] - W2)).mean())
    dB = mfe_bp[a].mean() - mfe_bp[b].mean()
    t1 = (W1 + W2) / 2 * (M1 - M2)
    t2 = (M1 + M2) / 2 * (W1 - W2)
    t3 = C1 - C2
    dec[cname] = dict(dB=dB, t1=t1, t2=t2, t3=t3, share_cov=t3 / dB if dB else float("nan"),
                      relw1=W1, relw2=W2, mfe1=M1, mfe2=M2)
    w(f"| {cname} | {dB:+.4f} | {t1:+.4f} | {t2:+.4f} | {t3:+.4f} | **{t3/dB*100:+.1f}%** | {dB-t1-t2-t3:+.2e} |")
w("")
w("参考（水準）: " + " ／ ".join(
    f"{k}: E[mfe_R] {v['mfe1']:.4f}/{v['mfe2']:.4f}・E[relw] {v['relw1']:.3f}/{v['relw2']:.3f} bp" for k, v in dec.items()))
w("")

# ---------- X1: cluster robustness (day -> week -> month -> quarter) ----------
w("## X1. クラスタを粗くする（同じ影響関数 SE・時間帯コントラストは日をまたいで自己相関する）")
w("")
CL = [("UTC 日", utc_day), ("JST 日", jst_day),
      ("週", utc_day // 7), ("月", (et // (86400 * 30.44)).astype(np.int64)),
      ("四半期", (et // (86400 * 91.3)).astype(np.int64)), ("年", yr.astype(np.int64))]
w("| クラスタ | 単位数 | d_R 2SE | \\|d\\|/2SE | d_bp 2SE | \\|d\\|/2SE | hard |")
w("|---|---|---|---|---|---|---|")
clres = {}
for cn, cv in CL:
    code = np.unique(cv, return_inverse=True)[1]
    dR, sR, _, _ = diff_se(mfeR, G0, G1, code)
    dB, sB, _, _ = diff_se(mfe_bp, G0, G1, code)
    hard = bool((np.sign(dR) != np.sign(dB)) and abs(dR) > 2 * sR and abs(dB) > 2 * sB)
    clres[cn] = dict(sR=sR, sB=sB, rR=abs(dR) / (2 * sR), rB=abs(dB) / (2 * sB), hard=hard)
    w(f"| {cn} | {int(code.max())+1} | {2*sR:.4f} | {abs(dR)/(2*sR):.2f} | {2*sB:.4f} | {abs(dB)/(2*sB):.2f} | "
      f"{'**yes**' if hard else '**NO**'} |")
w("")

# ---------- X11 (main): window power + bootstrap P(flip) ----------
w("## X11（本命）. 窓内の「反転保持」は c98 自身の基準で何と呼ぶべきか")
w("")
B = 2000
def boot_pflip(sub, ww=None):
    a, b = G0 & sub, G1 & sub
    dcl = np.unique(utc_day[sub], return_inverse=True)[1]
    idx_by = [np.where(dcl == k)[0] for k in range(dcl.max() + 1)]
    sub_i = np.where(sub)[0]
    mR = mfeR[sub_i]; mB = mfe_bp[sub_i]; ga = G0[sub_i]; gb = G1[sub_i]
    wv = None if ww is None else ww[sub_i]
    nD = len(idx_by)
    cnt_fl = 0; cnt_hardlike = 0; ok = 0
    for _ in range(B):
        pick = rng.integers(0, nD, nD)
        sel = np.concatenate([idx_by[p] for p in pick])
        A = ga[sel]; Bm = gb[sel]
        if A.sum() < 20 or Bm.sum() < 20:
            continue
        if wv is None:
            dR = mR[sel][A].mean() - mR[sel][Bm].mean()
            dB = mB[sel][A].mean() - mB[sel][Bm].mean()
        else:
            w1 = wv[sel][A]; w2 = wv[sel][Bm]
            dR = (mR[sel][A] * w1).sum() / w1.sum() - (mR[sel][Bm] * w2).sum() / w2.sum()
            dB = (mB[sel][A] * w1).sum() / w1.sum() - (mB[sel][Bm] * w2).sum() / w2.sum()
        ok += 1
        if np.sign(dR) != np.sign(dB):
            cnt_fl += 1
        if dR < 0 and dB > 0:
            cnt_hardlike += 1
    return cnt_fl / max(1, ok), cnt_hardlike / max(1, ok), ok

w("| 窓 | d_bp | 2SE(bp) | **MDE 比** = 2SE / \\|d_bp(全期間)\\| | d_R MDE 比 | P(反転) boot | P(d_R<0 & d_bp>0) | c98 §1-6 の呼び方 |")
w("|---|---|---|---|---|---|---|---|")
ref_bp = abs(repro["全期間"]["dB"]); ref_R = abs(repro["全期間"]["dR"])
x11 = {}
for cname, sub, wmode in WINDOWS[:3] + [("近年 2022-26 (D2)", yr >= 2022, None)]:
    v = None
    if cname in repro:
        v = repro[cname]
        dB, sB, sR = v["dB"], v["sB"], v["sR"]
    else:
        a, b = G0 & sub, G1 & sub
        dR2, sR, _, _ = diff_se(mfeR, a, b, np.unique(utc_day, return_inverse=True)[1])
        dB, sB, _, _ = diff_se(mfe_bp, a, b, np.unique(utc_day, return_inverse=True)[1])
    pf, ph, okn = boot_pflip(sub)
    mde_bp = 2 * sB / ref_bp; mde_R = 2 * sR / ref_R
    verdict = "未決着（検出力不足）" if mde_bp > 1 else ("真の非再現" if abs(dB) < 2 * sB else "保持")
    if cname == "全期間":
        verdict = "(基準)"
    x11[cname] = dict(dB=dB, sB=sB, mde_bp=mde_bp, mde_R=mde_R, pflip=pf, phard=ph, verdict=verdict)
    w(f"| {cname} | {dB:+.4f} | {2*sB:.4f} | **{mde_bp:.2f}** | {mde_R:.2f} | {pf:.3f} | {ph:.3f} | {verdict} |")
w("")

# ---------- X4: MIN_SL_W floor ----------
w("## X4. `MIN_SL_W = 3.0` 床の寄与（c98 §1-2 が自分で見つけた次元つき定数）")
w("")
w("| ブロック | n | 床張付率 | 中位 relw [bp] | 平均 relw |")
w("|---|---|---|---|---|")
for nm, g in (("blk0 0-7h", G0), ("blk1 8-13h", G1)):
    w(f"| {nm} | {int(g.sum())} | **{FLOOR[g].mean():.4f}** | {np.median(relw[g]):.3f} | {relw[g].mean():.3f} |")
w("")
nf_sub = ~FLOOR
dR_nf, sR_nf, n1, n2 = diff_se(mfeR, G0 & nf_sub, G1 & nf_sub, dcode)
dB_nf, sB_nf, _, _ = diff_se(mfe_bp, G0 & nf_sub, G1 & nf_sub, dcode)
dlr_nf = mlog(relw, G0 & nf_sub) - mlog(relw, G1 & nf_sub)
fl_nf = np.sign(dR_nf) != np.sign(dB_nf)
hard_nf = bool(fl_nf and abs(dR_nf) > 2 * sR_nf and abs(dB_nf) > 2 * sB_nf)
w(f"**床張付きを除外**（n {n1}/{n2}）: d_R {dR_nf:+.4f} ±{2*sR_nf:.4f}（比 {abs(dR_nf)/(2*sR_nf):.2f}）・"
  f"d_bp {dB_nf:+.4f} ±{2*sB_nf:.4f}（比 {abs(dB_nf)/(2*sB_nf):.2f}）・"
  f"Δlog relw {dlr_nf:+.4f}（全体 {repro['全期間']['dlr']:+.4f}・変化 {(dlr_nf/repro['全期間']['dlr']-1)*100:+.1f}%）"
  f"・反転 {'FLIP' if fl_nf else 'なし'}・hard {hard_nf}")
w("")
fl_only = FLOOR
if (G0 & fl_only).sum() > 20 and (G1 & fl_only).sum() > 20:
    dR_f, sR_f, n1f, n2f = diff_se(mfeR, G0 & fl_only, G1 & fl_only, dcode)
    dB_f, sB_f, _, _ = diff_se(mfe_bp, G0 & fl_only, G1 & fl_only, dcode)
    dlr_f = mlog(relw, G0 & fl_only) - mlog(relw, G1 & fl_only)
    w(f"**床張付きのみ**（n {n1f}/{n2f}）: d_R {dR_f:+.4f} ±{2*sR_f:.4f}・d_bp {dB_f:+.4f} ±{2*sB_f:.4f}・"
      f"Δlog relw {dlr_f:+.4f}・反転 {np.sign(dR_f)!=np.sign(dB_f)}")
w("")

# ---------- X9: within-JST-day paired contrast ----------
w("## X9. JST 同日内ペア差（日・年・レジーム構成を厳密に除去）")
w("")
ud = np.unique(jst_day)
dr, db, nn = [], [], 0
for dd in ud:
    s = jst_day == dd
    a = s & G0; b = s & G1
    if a.sum() and b.sum():
        dr.append(mfeR[a].mean() - mfeR[b].mean())
        db.append(mfe_bp[a].mean() - mfe_bp[b].mean())
        nn += 1
dr = np.asarray(dr); db = np.asarray(db)
mR_p, seR_p = dr.mean(), dr.std(ddof=1) / math.sqrt(len(dr))
mB_p, seB_p = db.mean(), db.std(ddof=1) / math.sqrt(len(db))
fl_p = np.sign(mR_p) != np.sign(mB_p)
w(f"両ブロックが揃った JST 日 = **{nn}**。日を等重みで平均した対差:")
w("")
w(f"- d_R = **{mR_p:+.4f}** ±{2*seR_p:.4f}（比 {abs(mR_p)/(2*seR_p):.2f}）")
w(f"- d_bp = **{mB_p:+.4f}** ±{2*seB_p:.4f}（比 {abs(mB_p)/(2*seB_p):.2f}）")
w(f"- 反転 = **{'FLIP' if fl_p else 'なし'}**・hard = **{bool(fl_p and abs(mR_p)>2*seR_p and abs(mB_p)>2*seB_p)}**")
w("")

# ---------- X10: per-year ----------
w("## X10. 年別に反転を数える（プール限定の現象か）")
w("")
w("| 年 | n0/n1 | d_R | d_bp | 反転 | Δlog relw |")
w("|---|---|---|---|---|---|")
nflip_y = 0; nyr = 0; signR = []
for y in np.unique(yr):
    s = yr == y
    a, b = G0 & s, G1 & s
    if a.sum() < 20 or b.sum() < 20:
        continue
    code = np.unique(utc_day[s], return_inverse=True)[1]
    dR_y = mfeR[a].mean() - mfeR[b].mean()
    dB_y = mfe_bp[a].mean() - mfe_bp[b].mean()
    fl = np.sign(dR_y) != np.sign(dB_y)
    nflip_y += 1 if fl else 0; nyr += 1
    signR.append(np.sign(dR_y))
    dlr_y = mlog(relw, a) - mlog(relw, b)
    w(f"| {y} | {int(a.sum())}/{int(b.sum())} | {dR_y:+.4f} | {dB_y:+.4f} | {'FLIP' if fl else '-'} | {dlr_y:+.4f} |")
w("")
w(f"**反転した年 = {nflip_y}/{nyr}**・d_R が負（blk0 が R 単位で劣る）の年 = "
  f"**{int(sum(1 for s in signR if s<0))}/{nyr}**")
w("")

# ---------- X7: cost in bp ----------
w("## X7. コストを bp で引く（コストは価格単位で払う ⇒ R 単位の差に非対称に効く）")
w("")
inv1 = (1.0 / relw[G0]).mean(); inv2 = (1.0 / relw[G1]).mean()
dR0 = repro["全期間"]["dR"]
cstar = dR0 / (inv1 - inv2) if (inv1 - inv2) != 0 else float("nan")
w("| コスト c [bp] | d_R(net) | d_bp(net) | 反転 |")
w("|---|---|---|---|")
for c in (0.0, 0.35, 1.0, 2.0, 4.0, 9.0):
    mR_n = mfeR - c / relw
    mB_n = mfe_bp - c
    dRn = mR_n[G0].mean() - mR_n[G1].mean()
    dBn = mB_n[G0].mean() - mB_n[G1].mean()
    w(f"| {c:.2f} | {dRn:+.4f} | {dBn:+.4f} | {'FLIP' if np.sign(dRn)!=np.sign(dBn) else '-'} |")
w("")
w(f"E[1/relw]: blk0 {inv1:.5f} / blk1 {inv2:.5f}（差 {inv1-inv2:+.5f}）⇒ "
  f"**d_R の符号が消える臨界コスト c\\* = {cstar:.2f} bp**（実測スプレッド ~0.35 bp ⇒ 現実的コストでは壊れない）")
w("")

json.dump(dict(N=N, repro={k: v for k, v in repro.items()}, yb=dict(dlr=dlr_b, dlk=dlk_b, dlp=dlp_b),
               dec=dec, clusters=clres, x11=x11,
               floor=dict(rate0=float(FLOOR[G0].mean()), rate1=float(FLOOR[G1].mean()),
                          dR=dR_nf, sR=sR_nf, dB=dB_nf, sB=sB_nf, dlr=dlr_nf, hard=hard_nf),
               paired=dict(nd=nn, dR=mR_p, seR=seR_p, dB=mB_p, seB=seB_p, flip=bool(fl_p)),
               peryear=dict(nflip=nflip_y, nyr=nyr), cstar=cstar),
          open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
open(OUT, "w", encoding="utf-8").write("\n".join(L))
print("\n".join(L))
