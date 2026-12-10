# REFUTE c98 / part B: multiplicity floor, sign-rule specificity, pairing isolation,
# exit-composition Simpson, and a pre-test of H98-B (next cycle's starred candidate).
# READ-ONLY. Existing caches/npz only. No new scan, no MT5, no orders, no production writes.
import json, os, csv, math, itertools
import numpy as np

RES = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RES, "data", "refute_c98b_mult_result.md")
OUTJ = os.path.join(RES, "data", "refute_c98b_mult.json")
rng = np.random.default_rng(980099)

d = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
rows = []
for t in d["trades"]:
    m = t.get("mfe") or []; a = t.get("mae") or []
    if not m or not a:
        continue
    rows.append((t["entry_time"], t["year"], t["jh"], t["risk"], max(m), max(a),
                 t["exit_reason"], t["hold"], t["wall_kind"], t["side"]))
et = np.array([r[0] for r in rows], float); yr = np.array([r[1] for r in rows], int)
jh = np.array([r[2] for r in rows], int); risk = np.array([r[3] for r in rows], float)
mfeR = np.array([r[4] for r in rows], float); maeR = np.array([r[5] for r in rows], float)
er = np.array([r[6] for r in rows]); hold = np.array([r[7] for r in rows], float)
wk = np.array([r[8] for r in rows]); sd = np.array([r[9] for r in rows])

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
et, yr, jh, risk, mfeR, maeR, er, hold, wk, sd, price = [
    x[keep] for x in (et, yr, jh, risk, mfeR, maeR, er, hold, wk, sd, price)]
N = len(et)
relw = risk / price * 1e4
mfe_bp = mfeR * relw
mae_bp = maeR * relw
utc_day = (et // 86400).astype(np.int64)
jst_day = ((et + 9 * 3600) // 86400).astype(np.int64)
dcode = np.unique(utc_day, return_inverse=True)[1]
nD = dcode.max() + 1
jb = np.where(jh < 8, 0, np.where(jh < 14, 1, np.where(jh < 20, 2, 3)))
m_sl, m_tp = er == "SL", er == "TP"

def diff_se(v, g1, g2, code=None, nC=None):
    code = dcode if code is None else code
    nC = (nD if nC is None else nC)
    n1, n2 = int(g1.sum()), int(g2.sum())
    if n1 < 20 or n2 < 20:
        return float("nan"), float("nan"), n1, n2
    m1, m2 = v[g1].mean(), v[g2].mean()
    psi = np.zeros(len(v)); psi[g1] = (v[g1] - m1) / n1; psi[g2] -= (v[g2] - m2) / n2
    s = np.bincount(code, weights=psi, minlength=nC)
    return float(m1 - m2), float(math.sqrt((s * s).sum())), n1, n2

def mlog(x, m):
    xx = x[m]; xx = xx[xx > 0]
    return float(np.log(xx).mean()) if len(xx) else float("nan")

def cell(vR, vB, msk, g1, g2):
    a, b = msk & g1, msk & g2
    dR, sR, n1, n2 = diff_se(vR, a, b)
    dB, sB, _, _ = diff_se(vB, a, b)
    if not (np.isfinite(dR) and np.isfinite(dB)):
        return None
    fl = np.sign(dR) != np.sign(dB)
    return dict(dR=dR, sR=sR, dB=dB, sB=sB, flip=bool(fl),
                hard=bool(fl and abs(dR) > 2 * sR and abs(dB) > 2 * sB),
                dlr=mlog(relw, a) - mlog(relw, b), n1=n1, n2=n2,
                rR=abs(dR) / (2 * sR), rB=abs(dB) / (2 * sB))

L = []; w = L.append
w("# REFUTE c98 part B — 多重性の床・符号規則の特異度・ペア化の切り分け・H98-B の先回り")
w("")
w(f"N = {N}・UTC 日 {nD}・JST 日 {len(np.unique(jst_day))}")
w("")

# ---------- X5: all 6 block pairs, and all 24 hour-vs-rest ----------
w("## X5. 4 ブロックの**全 6 ペア**（c98 は本数で 1 ペアだけ選んだ）")
w("")
w("| ペア | n1/n2 | d_R | \\|d\\|/2SE | d_bp | \\|d\\|/2SE | 反転 | hard | Δlog relw |")
w("|---|---|---|---|---|---|---|---|---|")
BL = {0: "0-7h", 1: "8-13h", 2: "14-19h", 3: "20-23h"}
pairs = {}
for i, j in itertools.combinations(range(4), 2):
    c = cell(mfeR, mfe_bp, np.ones(N, bool), jb == i, jb == j)
    pairs[f"blk{i}_vs_blk{j}"] = c
    star = " **(c98 の選択)**" if (i, j) == (0, 1) else ""
    w(f"| blk{i}({BL[i]}) vs blk{j}({BL[j]}){star} | {c['n1']}/{c['n2']} | {c['dR']:+.4f} | {c['rR']:.2f} | "
      f"{c['dB']:+.4f} | {c['rB']:.2f} | {'FLIP' if c['flip'] else '-'} | {'**yes**' if c['hard'] else '-'} | {c['dlr']:+.4f} |")
n_fl6 = sum(1 for v in pairs.values() if v["flip"]); n_hd6 = sum(1 for v in pairs.values() if v["hard"])
w("")
w(f"**6 ペア中 反転 {n_fl6} ／ hard {n_hd6}**")
w("")
w("### 24 時間 × 「その時刻 vs 残り」")
w("")
w("| JST 時 | n | 中位 relw | d_R | d_bp | 反転 | hard | Δlog relw | 規則前提 |")
w("|---|---|---|---|---|---|---|---|---|")
hr = {}
for h in range(24):
    g1 = jh == h; g2 = jh != h
    c = cell(mfeR, mfe_bp, np.ones(N, bool), g1, g2)
    if c is None:
        w(f"| {h} | {int(g1.sum())} | - | n<20 | | | | | |"); continue
    pre = (np.sign(c["dR"]) == -np.sign(c["dlr"]))
    hr[h] = dict(c, pre=bool(pre), medrelw=float(np.median(relw[g1])))
    w(f"| {h} | {c['n1']} | {np.median(relw[g1]):.2f} | {c['dR']:+.4f} | {c['dB']:+.4f} | "
      f"{'FLIP' if c['flip'] else '-'} | {'yes' if c['hard'] else '-'} | {c['dlr']:+.4f} | {'yes' if pre else 'no'} |")
w("")
w(f"24 時刻: 反転 **{sum(1 for v in hr.values() if v['flip'])}/24**・hard **{sum(1 for v in hr.values() if v['hard'])}/24**")
w("")

# ---------- X8: sign-rule as a PREDICTOR (sensitivity AND specificity) ----------
w("## X8. 符号規則の**特異度**（c98 §1-5 の 10/10 は反転セルだけを見た条件付き）")
w("")
thr_R = float(np.quantile(mfeR[m_sl], 0.85)); thr_bp = float(np.quantile(mfe_bp[m_sl], 0.85))
QS = {"Q1 E[mfe|SL]": (mfeR, mfe_bp, m_sl),
      "Q2 P(mfe>q85|SL)": ((mfeR > thr_R).astype(float), (mfe_bp > thr_bp).astype(float), m_sl),
      "Q3 E[mfe|all]": (mfeR, mfe_bp, np.ones(N, bool)),
      "Q5 E[mae|TP]": (maeR, mae_bp, m_tp)}
AXES = {"T 2018-26 vs 2010-17": (yr >= 2018, yr <= 2017),
        "W outer vs rest": (wk == "outer", wk != "outer"),
        "S BUY vs SELL": (sd == "BUY", sd != "BUY"),
        "H blk0 vs blk1": (jb == 0, jb == 1)}
w("| Q | 軸 | d_R | d_bp | Δlog relw | 実際 | 規則の前提 sign(d_R)=−sign(Δrelw) |")
w("|---|---|---|---|---|---|---|")
tp_ = fp_ = fn_ = tn_ = 0
cells20 = {}
for qn, (vR, vB, msk) in QS.items():
    for an, (g1, g2) in AXES.items():
        c = cell(vR, vB, msk, g1, g2)
        if c is None:
            continue
        pre = (np.sign(c["dR"]) == -np.sign(c["dlr"]))
        cells20[f"{qn}|{an}"] = dict(c, pre=bool(pre))
        if pre and c["flip"]:
            tp_ += 1
        elif pre and not c["flip"]:
            fp_ += 1
        elif (not pre) and c["flip"]:
            fn_ += 1
        else:
            tn_ += 1
        w(f"| {qn} | {an} | {c['dR']:+.4f} | {c['dB']:+.4f} | {c['dlr']:+.4f} | "
          f"{'FLIP' if c['flip'] else '一致'} | {'yes' if pre else 'no'} |")
w("")
w(f"混同行列（16 セル）: **TP {tp_}・FP {fp_}・FN {fn_}・TN {tn_}** ⇒ "
  f"感度 {tp_/max(1,tp_+fn_):.2f}・**特異度 {tn_/max(1,tn_+fp_):.2f}**・"
  f"**適合率（前提が成立したとき実際に反転する率）= {tp_/max(1,tp_+fp_):.2f}**")
w("")
# magnitude version of the rule
w("規則に**大きさ**を足した版（flip ⇔ \\|M̄·Δrelw + ΔCov\\| > \\|W̄·d_R\\| かつ符号が逆）を 24 時刻で検定:")
tp2 = fp2 = fn2 = tn2 = 0
for h, v in hr.items():
    g1 = jh == h; g2 = jh != h
    M1, M2 = mfeR[g1].mean(), mfeR[g2].mean(); W1, W2 = relw[g1].mean(), relw[g2].mean()
    C1 = float(((mfeR[g1] - M1) * (relw[g1] - W1)).mean()); C2 = float(((mfeR[g2] - M2) * (relw[g2] - W2)).mean())
    t1 = (W1 + W2) / 2 * (M1 - M2); t2 = (M1 + M2) / 2 * (W1 - W2); t3 = C1 - C2
    pred = (np.sign(t2 + t3) != np.sign(t1)) and (abs(t2 + t3) > abs(t1))
    if pred and v["flip"]: tp2 += 1
    elif pred and not v["flip"]: fp2 += 1
    elif (not pred) and v["flip"]: fn2 += 1
    else: tn2 += 1
w("")
w(f"24 時刻での混同行列: **TP {tp2}・FP {fp2}・FN {fn2}・TN {tn2}** ⇒ 的中率 {(tp2+tn2)/24:.2f}")
w("")

# ---------- X6: permutation placebo (null floor for "a hard flip exists") ----------
w("## X6. プラセボ（jh を JST 同日内で置換 = 日構成を保存し時刻構造だけ壊す）× 300")
w("")
BP = 300
ud, dinv = np.unique(jst_day, return_inverse=True)
order = np.argsort(dinv, kind="stable")
starts = np.searchsorted(dinv[order], np.arange(len(ud)))
ends = np.append(starts[1:], len(order))
seg = [order[s:e] for s, e in zip(starts, ends)]
cnt_hard6 = []; cnt_fl6 = []; cnt_hard01 = 0
for _ in range(BP):
    jp = jh.copy()
    for sg in seg:
        if len(sg) > 1:
            jp[sg] = jh[sg][rng.permutation(len(sg))]
    jbp = np.where(jp < 8, 0, np.where(jp < 14, 1, np.where(jp < 20, 2, 3)))
    nh = nf = 0
    for i, j in itertools.combinations(range(4), 2):
        c = cell(mfeR, mfe_bp, np.ones(N, bool), jbp == i, jbp == j)
        if c is None:
            continue
        nf += 1 if c["flip"] else 0
        nh += 1 if c["hard"] else 0
        if (i, j) == (0, 1) and c["hard"]:
            cnt_hard01 += 1
    cnt_hard6.append(nh); cnt_fl6.append(nf)
cnt_hard6 = np.asarray(cnt_hard6); cnt_fl6 = np.asarray(cnt_fl6)
w(f"- プラセボでの **hard 反転数（6 ペア中）**: 平均 {cnt_hard6.mean():.2f}・中位 {np.median(cnt_hard6):.0f}・"
  f"範囲 [{cnt_hard6.min()}, {cnt_hard6.max()}]・**P(≥1) = {(cnt_hard6>=1).mean():.3f}**・"
  f"P(≥実測 {n_hd6}) = **{(cnt_hard6>=n_hd6).mean():.3f}**")
w(f"- プラセボでの 反転数: 平均 {cnt_fl6.mean():.2f}・P(≥実測 {n_fl6}) = {(cnt_fl6>=n_fl6).mean():.3f}")
w(f"- blk0 vs blk1 の位置で hard が出たプラセボ回数 = {cnt_hard01}/{BP} (**{cnt_hard01/BP:.3f}**)")
w("")

# ---------- X9b: isolate pairing from subsetting / day-weighting ----------
w("## X9b. X9 の「d_bp が 0.86 → 0.18 に潰れる」はペア化か・部分集合か・日等重みか")
w("")
has0 = np.zeros(len(ud), bool); has1 = np.zeros(len(ud), bool)
for k, sg in enumerate(seg):
    has0[k] = bool((jb[sg] == 0).any()); has1[k] = bool((jb[sg] == 1).any())
both_day = has0 & has1
in_sub = both_day[dinv]
G0, G1 = jb == 0, jb == 1
variants = []
dR, sR, n1, n2 = diff_se(mfeR, G0, G1); dB, sB, _, _ = diff_se(mfe_bp, G0, G1)
variants.append(("(a) 全日・本等重み（c98 の推定量）", dR, sR, dB, sB, n1, n2))
dR, sR, n1, n2 = diff_se(mfeR, G0 & in_sub, G1 & in_sub); dB, sB, _, _ = diff_se(mfe_bp, G0 & in_sub, G1 & in_sub)
variants.append(("(b) ペア日のみ・本等重み（部分集合の効果）", dR, sR, dB, sB, n1, n2))
# (c) day-equal-weight unpaired on all days
def day_eq(v, g):
    acc = np.zeros(len(ud)); cnt = np.zeros(len(ud))
    np.add.at(acc, dinv[g], v[g]); np.add.at(cnt, dinv[g], 1.0)
    ok = cnt > 0
    return acc[ok] / cnt[ok], ok
aR, ok0 = day_eq(mfeR, G0); bR, ok1 = day_eq(mfeR, G1)
aB, _ = day_eq(mfe_bp, G0); bB, _ = day_eq(mfe_bp, G1)
dR = aR.mean() - bR.mean(); sR = math.sqrt(aR.var(ddof=1)/len(aR) + bR.var(ddof=1)/len(bR))
dB = aB.mean() - bB.mean(); sB = math.sqrt(aB.var(ddof=1)/len(aB) + bB.var(ddof=1)/len(bB))
variants.append(("(c) 全日・日等重み・非ペア（日重みの効果）", dR, sR, dB, sB, len(aR), len(bR)))
# (d) paired
pr = [(mfeR[sg][jb[sg] == 0].mean() - mfeR[sg][jb[sg] == 1].mean(),
       mfe_bp[sg][jb[sg] == 0].mean() - mfe_bp[sg][jb[sg] == 1].mean())
      for k, sg in enumerate(seg) if both_day[k]]
pr = np.asarray(pr)
variants.append(("(d) ペア日・同日内対差（ペア化の効果）", pr[:, 0].mean(), pr[:, 0].std(ddof=1)/math.sqrt(len(pr)),
                 pr[:, 1].mean(), pr[:, 1].std(ddof=1)/math.sqrt(len(pr)), len(pr), len(pr)))
w("| 推定量 | n1/n2 | d_R | \\|d\\|/2SE | d_bp | \\|d\\|/2SE | 反転 | hard |")
w("|---|---|---|---|---|---|---|---|")
for nm, dR, sR, dB, sB, n1, n2 in variants:
    fl = np.sign(dR) != np.sign(dB)
    w(f"| {nm} | {n1}/{n2} | {dR:+.4f} | {abs(dR)/(2*sR):.2f} | {dB:+.4f} | {abs(dB)/(2*sB):.2f} | "
      f"{'FLIP' if fl else '-'} | {'**yes**' if fl and abs(dR)>2*sR and abs(dB)>2*sB else '**NO**'} |")
w("")

# ---------- X13: exit-reason composition (Simpson on the mixture) ----------
w("## X13. Q3 は E[mfe|**全本**]。出口構成が時間帯で違えば混合の効果になる")
w("")
w("| ブロック | n | SL | TP | TIME | 平均 hold |")
w("|---|---|---|---|---|---|")
for nm, g in (("blk0", G0), ("blk1", G1)):
    w(f"| {nm} | {int(g.sum())} | {(er[g]=='SL').mean():.4f} | {(er[g]=='TP').mean():.4f} | "
      f"{(er[g]=='TIME').mean():.4f} | {hold[g].mean():.2f} |")
w("")
w("| 層 | n1/n2 | d_R | \\|d\\|/2SE | d_bp | \\|d\\|/2SE | 反転 | hard |")
w("|---|---|---|---|---|---|---|---|")
strat = {}
for nm, msk in (("SL のみ", m_sl), ("TP のみ", m_tp), ("TIME のみ", er == "TIME")):
    c = cell(mfeR, mfe_bp, msk, G0, G1)
    if c is None:
        w(f"| {nm} | n<20 | | | | | | |"); continue
    strat[nm] = c
    w(f"| {nm} | {c['n1']}/{c['n2']} | {c['dR']:+.4f} | {c['rR']:.2f} | {c['dB']:+.4f} | {c['rB']:.2f} | "
      f"{'FLIP' if c['flip'] else '-'} | {'**yes**' if c['hard'] else '**NO**'} |")
w("")

# ---------- X15: pre-test of H98-B (relw hour profile vs realized diurnal range) ----------
w("## X15. H98-B（次サイクル★第一候補）の先回り: relw の時刻プロファイルは実現レンジで説明されるか")
w("")
z = np.load(os.path.join(RES, "data", "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"]; hi = z["high"]; lo = z["low"]; cl = z["close"]
ok = np.isfinite(hi) & np.isfinite(lo) & np.isfinite(cl) & (cl > 0)
ts, hi, lo, cl = ts[ok], hi[ok], lo[ok], cl[ok]
jhm = ((ts + 9 * 3600) // 3600 % 24).astype(int)
rng_bp = (hi - lo) / cl * 1e4
prof_rng = np.array([rng_bp[jhm == h].mean() for h in range(24)])
prof_relw = np.array([np.median(relw[jh == h]) if (jh == h).sum() >= 20 else np.nan for h in range(24)])
prof_n = np.array([int((jh == h).sum()) for h in range(24)])
w("| JST 時 | n(trades) | 中位 relw [bp] | 平均 m5 レンジ [bp] | log 比 |")
w("|---|---|---|---|---|")
for h in range(24):
    lr = (math.log(prof_relw[h]) - math.log(prof_rng[h])) if np.isfinite(prof_relw[h]) else float("nan")
    w(f"| {h} | {prof_n[h]} | {prof_relw[h]:.2f} | {prof_rng[h]:.3f} | {lr:+.4f} |")
w("")
mask = np.isfinite(prof_relw)
x = np.log(prof_rng[mask]); y = np.log(prof_relw[mask])
A = np.vstack([np.ones(mask.sum()), x]).T
beta, *_ = np.linalg.lstsq(A, y, rcond=None)
res = y - A @ beta
r2 = 1 - res.var() / y.var()
rho = float(np.corrcoef(x, y)[0, 1])
w(f"OLS log(relw_h) = {beta[0]:+.4f} + **{beta[1]:+.4f}**·log(range_h)・**R² = {r2:.4f}**・corr = {rho:+.4f}（h = {mask.sum()} 時刻）")
w("")
blk_of = np.where(np.arange(24) < 8, 0, np.where(np.arange(24) < 14, 1, np.where(np.arange(24) < 20, 2, 3)))
r0 = res[blk_of[mask] == 0].mean(); r1 = res[blk_of[mask] == 1].mean()
sres = res.std(ddof=2)
n0 = (blk_of[mask] == 0).sum(); n1 = (blk_of[mask] == 1).sum()
tstat = (r0 - r1) / (sres * math.sqrt(1 / n0 + 1 / n1))
w(f"残差のブロック差: blk0 平均残差 {r0:+.4f}（{n0} 時刻）vs blk1 {r1:+.4f}（{n1} 時刻）・"
  f"**t = {tstat:+.2f}**（c98 §8-1 の破壊条件は「全時間帯で \\|t\\| < 2 なら壁幅はボラに比例しているだけ」）")
w("")
dlog_rng = math.log(prof_rng[blk_of == 0].mean()) - math.log(prof_rng[blk_of == 1].mean())
dlog_relw_prof = math.log(np.nanmean(prof_relw[blk_of == 0])) - math.log(np.nanmean(prof_relw[blk_of == 1]))
w(f"ブロック間: Δlog(実現レンジ) = **{dlog_rng:+.4f}** vs Δlog(relw 中位プロファイル) = **{dlog_relw_prof:+.4f}** "
  f"⇒ レンジが relw ギャップの **{dlog_rng/dlog_relw_prof*100:.0f}%** を説明")
w("")

json.dump(dict(N=N, pairs6=pairs, n_fl6=n_fl6, n_hd6=n_hd6,
               hours={str(k): v for k, v in hr.items()},
               conf16=dict(TP=tp_, FP=fp_, FN=fn_, TN=tn_),
               conf24=dict(TP=tp2, FP=fp2, FN=fn2, TN=tn2),
               placebo=dict(B=BP, mean_hard=float(cnt_hard6.mean()), p_ge1=float((cnt_hard6 >= 1).mean()),
                            p_ge_obs=float((cnt_hard6 >= n_hd6).mean()), p_at01=cnt_hard01 / BP),
               variants=[[nm, dR, sR, dB, sB, n1, n2] for nm, dR, sR, dB, sB, n1, n2 in variants],
               strat={k: v for k, v in strat.items()},
               h98b=dict(beta=list(beta), r2=float(r2), rho=rho, t_resid=float(tstat),
                         dlog_rng=dlog_rng, dlog_relw_prof=dlog_relw_prof,
                         prof_relw=list(prof_relw), prof_rng=list(prof_rng))),
          open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
open(OUT, "w", encoding="utf-8").write("\n".join(L))
print("\n".join(L))
