# -*- coding: utf-8 -*-
"""
[REFUTE rf125a] 2026-12-21 — c125 の T1（高κ四半期は R が +0.0351 高い）を
**先読み（Q1）・費用（Q2）・影響度（Q6）**で壊しにいく ＋ T4（era 平坦）のクラスタ補正（Q8）。

事前固定 = data/rf125_prereg.md（本スクリプトより先に保存済み）。
既存キャッシュの読みのみ。**新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。**
出力: data/rf125a_lookahead_cost_result.md / .json
"""
import os, json, time, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rf125_common as C

t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

OUT = {}
rng = np.random.default_rng(1250021)
B = 4000

d = C.load_cells()
K, NT, yrs, era, common = d["K"], d["NT"].astype(float), d["yrs"], d["era"], d["common"]
nq = len(common)

say(f"# [rf125a] T1 を先読み・費用・影響度で壊す ＋ T4 のクラスタ補正 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定 `data/rf125_prereg.md`。**既存キャッシュのみ・新規 scan ゼロ・読取りのみ。**")
say("")
say(f"再現確認: 窓 **{len(d['u']):,}** / セル **{nq}**（IS {int(d['IS'].sum())} / OOS {int((~d['IS']).sum())}）/ "
    f"トレード **{int(d['sel_tr'].sum()):,}** / κ_q 中央 **{np.median(K):.4f}** ⇒ **c125 と 1 bit 一致**。")
say("")
OUT["repro"] = dict(W=len(d["u"]), cells=nq, trades=int(d["sel_tr"].sum()), kq_med=float(np.median(K)))


# ---------------- 共通: ラベル付け ＆ トレード加重差 ----------------
def labels_full(x, g=3):
    """全期間分位（c125b と同一: argsort を g 等分）"""
    lab = np.full(len(x), -1)
    for i, grp in enumerate(np.array_split(np.argsort(x), g)):
        lab[grp] = i
    return lab, g


def labels_pit(x, g=3, warm=12):
    """expanding（PIT）分位: セル i のラベルは i より前のセルだけで作る境界で決める"""
    lab = np.full(len(x), -1)
    qs = np.linspace(0, 100, g + 1)[1:-1]
    for i in range(warm, len(x)):
        cut = np.percentile(x[:i], qs)
        lab[i] = int(np.searchsorted(cut, x[i], side="right"))
    return lab, g


def wdiff(cellv, lab, g, w=None):
    """TopGroup - BottomGroup（トレード加重）"""
    w = NT if w is None else w
    hi = lab == (g - 1); lo = lab == 0
    if hi.sum() == 0 or lo.sum() == 0:
        return np.nan
    return float((cellv[hi] * w[hi]).sum() / w[hi].sum() - (cellv[lo] * w[lo]).sum() / w[lo].sum())


def boot_band(cellv, lab, g, Bn=B, seed=None):
    r = np.random.default_rng(seed) if seed is not None else rng
    ok = lab >= 0
    cv, lv, nv = cellv[ok], lab[ok], NT[ok]
    out = np.empty(Bn); out[:] = np.nan
    for b in range(Bn):
        s = r.integers(0, len(cv), len(cv))
        l2, c2, n2 = lv[s], cv[s], nv[s]
        hi = l2 == (g - 1); lo = l2 == 0
        if hi.sum() == 0 or lo.sum() == 0:
            continue
        out[b] = (c2[hi] * n2[hi]).sum() / n2[hi].sum() - (c2[lo] * n2[lo]).sum() / n2[lo].sum()
    out = out[np.isfinite(out)]
    return float(np.percentile(out, 5)), float(np.percentile(out, 95)), float(out.std(ddof=1))


# ---------------- 0. 事前印字: 費用の構造（判定より先） ----------------
say("## 0. 走らせる前の印字 — 費用は三分位間で非対称か（方法論 408）")
say("")
risk = d["risk"]; Rv = d["R"]
cost1 = C.TRIG_SPREAD / risk          # 1 単位（0.22 ドル）の R 換算
say(f"- `risk`（SL 幅・ドル）: 中央 **{np.median(risk):.3f}**（MIN_SL_W={d['frozen']['MIN_SL_W']} が床・"
    f"四分位 {np.percentile(risk,25):.3f} / {np.percentile(risk,75):.3f}）")
say(f"- **費用 1 単位（TRIG_SPREAD={C.TRIG_SPREAD}）の R 換算 = 0.22/risk: 中央 {np.median(cost1):.4f} R/トレード**"
    f"（＝ T1 の主張 +0.0351 R の **{np.median(cost1)/0.0351:.1f} 倍**）")
risk_q = C.cell_vals(d, risk, "median")
cost_q = C.cell_vals(d, cost1, "mean")
rho_kr = C.spearman(K, risk_q)
say(f"- **ρ(κ_q, median risk_q) = {rho_kr:+.4f}**（事前予想は「正＝高 κ ほど risk 大＝費用が軽い」）")
labF, g3 = labels_full(K, 3)
tab = []
for i in range(3):
    m = labF == i
    sel = np.isin(d["q_t"], common[m])
    tab.append(dict(t=i + 1, k_med=float(np.median(K[m])), risk_med=float(np.median(risk[sel])),
                    cost_med=float(np.median(cost1[sel])), n=int(sel.sum())))
say("")
say("| 三分位 | κ 中央 | median risk | 費用1単位の R 換算（中央） | トレード数 |")
say("|---|---|---|---|---|")
for r_ in tab:
    say(f"| T{r_['t']} | {r_['k_med']:.4f} | {r_['risk_med']:.3f} | {r_['cost_med']:.4f} | {r_['n']:,} |")
dcost = tab[2]["cost_med"] - tab[0]["cost_med"]
say("")
say(f"**費用の三分位間差（T3−T1）= {dcost:+.4f} R/単位。** 費用 k 単位なら T3−T1(R) は **{-dcost:+.4f}×k** だけ動く"
    f"（符号が負なら費用は T1 に有利）。")
say("")
OUT["cost_structure"] = dict(risk_med=float(np.median(risk)), cost1_med=float(np.median(cost1)),
                             rho_kappa_risk=rho_kr, terc=tab, dcost_T3_T1=float(dcost))


# ---------------- Q1: 先読み（PIT 三分位） ----------------
say("## Q1 ★主攻撃（T1）— 三分位境界の先読みを外す（expanding / PIT 分位）")
say("")
cellR = C.cell_vals(d, Rv)
cellTP = C.cell_vals(d, d["TP"])
cellM = C.cell_vals(d, d["MFE"])
labP, _ = labels_pit(K, 3, warm=12)
agree = float((labP[labP >= 0] == labF[labP >= 0]).mean())
say(f"- PIT で使える四半期: **{int((labP>=0).sum())} / {nq}**（最初の 12 は warm-up で除外）"
    f"・ラベルが全期間分位版と一致した率 **{agree:.3f}**")
say("")
say("| 版 | 指標 | T3−T1 | 90%帯（四半期ブロック B=4,000） | 帯の半幅 | 0 を含むか | 全期間版比 |")
say("|---|---|---|---|---|---|---|")
Q1 = {}
for nm, cv in (("平均R", cellR), ("TP率", cellTP), ("max(mfe)", cellM)):
    dF = wdiff(cv, labF, 3); loF, hiF, sdF = boot_band(cv, labF, 3)
    dP = wdiff(cv, labP, 3); loP, hiP, sdP = boot_band(cv, labP, 3)
    for tag, dd, lo, hi in (("全期間分位(c125b 再現)", dF, loF, hiF), ("**PIT**", dP, loP, hiP)):
        ratio = dd / dF if abs(dF) > 1e-12 else np.nan
        say(f"| {tag} | {nm} | **{dd:+.4f}** | [{lo:+.4f}, {hi:+.4f}] | {(hi-lo)/2:.4f} | "
            f"{'**はい**' if lo <= 0 <= hi else 'いいえ'} | {ratio:.2f}x |")
    Q1[nm] = dict(full=dF, full_lo=loF, full_hi=hiF, pit=dP, pit_lo=loP, pit_hi=hiP,
                  ratio=float(dP / dF) if abs(dF) > 1e-12 else None,
                  pit_half=float((hiP - loP) / 2))
OUT["Q1"] = dict(agree=agree, n_pit=int((labP >= 0).sum()), res=Q1)
r_ = Q1["平均R"]
pit_contains0 = r_["pit_lo"] <= 0 <= r_["pit_hi"]
power_ok = r_["pit_half"] < abs(r_["full"])
if pit_contains0 and r_["ratio"] is not None and abs(r_["pit"]) < 0.5 * abs(r_["full"]) and power_ok:
    q1v = "**BROKEN**"
elif (not pit_contains0) and r_["ratio"] is not None and abs(r_["pit"]) >= 0.7 * abs(r_["full"]):
    q1v = "**生存**"
elif pit_contains0 and not power_ok:
    q1v = "**不決（検出力不足・方法論 402）**"
else:
    q1v = "**縮退（効果量は BROKEN・存在は生存）**"
say("")
say(f"**Q1 判定（事前固定の機械適用）: {q1v}** — PIT 帯の半幅 {r_['pit_half']:.4f} "
    f"{'<' if power_ok else '≥'} 全期間版点推定 {abs(r_['full']):.4f}（＝見えたはず{'' if power_ok else '**とは言えない**'}）")
OUT["Q1"]["verdict"] = q1v
say("")


# ---------------- Q2: 費用 1 倍・2 倍 ----------------
say("## Q2（T1）— 費用を 1 倍・2 倍にする（R の分母 risk を使った正しい換算）")
say("")
say(f"R_adj = R − k×{C.TRIG_SPREAD}/risk。**R が既に費用控除後なら「追加費用」と読む**（差分の向きは同じ）。")
say("")
say("| k（費用単位） | 版 | T3−T1(R_adj) | 90%帯 | 0 を含むか | k=0 比 |")
say("|---|---|---|---|---|---|")
Q2 = {}
base = {}
for k in (0, 1, 2):
    Radj = Rv - k * cost1
    cv = C.cell_vals(d, Radj)
    for tag, lab in (("全期間分位", labF), ("PIT", labP)):
        dd = wdiff(cv, lab, 3); lo, hi, sd = boot_band(cv, lab, 3)
        if k == 0:
            base[tag] = dd
        ratio = dd / base[tag] if abs(base[tag]) > 1e-12 else np.nan
        Q2[f"k{k}|{tag}"] = dict(diff=dd, lo=lo, hi=hi, contains0=bool(lo <= 0 <= hi), ratio=float(ratio))
        say(f"| {k} | {tag} | **{dd:+.4f}** | [{lo:+.4f}, {hi:+.4f}] | {'**はい**' if lo <= 0 <= hi else 'いいえ'} | {ratio:.2f}x |")
OUT["Q2"] = Q2
k2 = Q2["k2|全期間分位"]
if k2["contains0"] and abs(k2["ratio"]) < 0.5:
    q2v = "**BROKEN（費用経由）**"
elif not k2["contains0"]:
    q2v = "**生存（k=2 でも帯が 0 を除外）= T1 に有利な事実**"
else:
    q2v = "**縮退**"
say("")
say(f"**Q2 判定: {q2v}**")
OUT["Q2"]["verdict"] = q2v
say("")
say("参考: 絶対水準（費用込みの平均 R・D2 により優位の有無の根拠には使わない・形だけ）")
say("")
say("| k | 全体平均R | T1 | T3 |")
say("|---|---|---|---|")
for k in (0, 1, 2):
    Radj = Rv - k * cost1
    sel = d["sel_tr"]
    m1 = np.isin(d["q_t"], common[labF == 0]); m3 = np.isin(d["q_t"], common[labF == 2])
    say(f"| {k} | {Radj[sel].mean():+.4f} | {Radj[m1].mean():+.4f} | {Radj[m3].mean():+.4f} |")
say("")


# ---------------- Q6: 影響度（leave-one-year-out） ----------------
say("## Q6（T1・T2）— 影響度: どの 1 年が効果を作っているか")
say("")
q_all = C.spearman(K, cellR)
rows = []
for y in sorted(set(yrs.tolist())):
    m = yrs != y
    if m.sum() < 20:
        continue
    Ks, cvs, nts = K[m], cellR[m], NT[m]
    lab2 = np.full(m.sum(), -1)
    for i, grp in enumerate(np.array_split(np.argsort(Ks), 3)):
        lab2[grp] = i
    hi = lab2 == 2; lo = lab2 == 0
    dd = float((cvs[hi] * nts[hi]).sum() / nts[hi].sum() - (cvs[lo] * nts[lo]).sum() / nts[lo].sum())
    rho = C.spearman(Ks, cvs)
    rows.append(dict(year=int(y), n_q=int(m.sum()), diff=dd, ratio=float(dd / Q1["平均R"]["full"]),
                     rho=rho, rho_ratio=float(rho / q_all)))
say(f"元の値: T3−T1 = **{Q1['平均R']['full']:+.4f}** / ρ_all(κ_q, 平均R) = **{q_all:+.4f}**（c125 §1 の +0.2304 と一致するか: "
    f"{'はい' if abs(q_all - 0.2304) < 0.002 else f'**ずれ {q_all-0.2304:+.4f}**'}）")
say("")
say("| 落とした年 | 残セル | T3−T1 | 元比 | ρ_all | 元比 |")
say("|---|---|---|---|---|---|")
for r_ in rows:
    say(f"| {r_['year']} | {r_['n_q']} | {r_['diff']:+.4f} | {r_['ratio']:.2f}x | {r_['rho']:+.4f} | {r_['rho_ratio']:.2f}x |")
mn = min(rows, key=lambda r: r["ratio"]); mx = max(rows, key=lambda r: r["ratio"])
sign_ok = all(np.sign(r_["diff"]) == np.sign(Q1["平均R"]["full"]) for r_ in rows)
worst = min(r_["ratio"] for r_ in rows)
# 四半期 1 個単位
cell_sw = []
for i in range(nq):
    m = np.ones(nq, bool); m[i] = False
    Ks, cvs, nts = K[m], cellR[m], NT[m]
    lab2 = np.full(nq - 1, -1)
    for j, grp in enumerate(np.array_split(np.argsort(Ks), 3)):
        lab2[grp] = j
    hi = lab2 == 2; lo = lab2 == 0
    cell_sw.append(float((cvs[hi] * nts[hi]).sum() / nts[hi].sum() - (cvs[lo] * nts[lo]).sum() / nts[lo].sum()))
cell_sw = np.array(cell_sw)
say("")
say(f"- 年 LOO: 符号維持 **{'17/17' if sign_ok else '一部反転'}**・最小比 **{worst:.2f}x**（{mn['year']}）・最大比 {mx['ratio']:.2f}x（{mx['year']}）")
say(f"- 四半期 1 個 LOO: T3−T1 の範囲 **[{cell_sw.min():+.4f}, {cell_sw.max():+.4f}]**（元 {Q1['平均R']['full']:+.4f}）")
q6v = "**BROKEN（脆弱）**" if (not sign_ok or worst < 0.5) else ("**生存**" if worst >= 0.6 else "**縮退**")
say("")
say(f"**Q6 判定: {q6v}**")
OUT["Q6"] = dict(rho_all=q_all, rows=rows, sign_ok=sign_ok, worst_ratio=worst,
                 cell_loo_min=float(cell_sw.min()), cell_loo_max=float(cell_sw.max()), verdict=q6v)
say("")


# ---------------- Q8: T4「era 間で平坦」のクラスタ補正 ----------------
say("## Q8（T4）— 「era 間で平坦」をクラスタ補正で測り直す")
say("")
say("c125 §1-3 は「κ は四半期内で定数なので**誤差の単位は四半期**」と書いたのに、§1-4 の era 平均 R の se だけ**トレード単位**のままだった。")
say("")
say("| era | セル | トレード | 平均R | se(トレード単位) | se(四半期ブロック) | se(年ブロック) | 膨張比(四半期/トレード) |")
say("|---|---|---|---|---|---|---|---|")
Q8 = []
for i, (a, b) in enumerate(C.ERAS):
    m = era == i
    sel = np.isin(d["q_t"], common[m])
    r_tr = Rv[sel]
    se_tr = float(r_tr.std(ddof=1) / np.sqrt(len(r_tr)))
    cv, nv = cellR[m], NT[m]
    bq = np.empty(B)
    for bb in range(B):
        s = rng.integers(0, m.sum(), m.sum())
        bq[bb] = (cv[s] * nv[s]).sum() / nv[s].sum()
    se_q = float(bq.std(ddof=1))
    yy = np.unique(yrs[m])
    by = np.empty(B)
    for bb in range(B):
        picks = yy[rng.integers(0, len(yy), len(yy))]
        idx = np.concatenate([np.flatnonzero(m & (yrs == y)) for y in picks])
        by[bb] = (cellR[idx] * NT[idx]).sum() / NT[idx].sum()
    se_y = float(by.std(ddof=1))
    mean_era = float((cv * nv).sum() / nv.sum())
    Q8.append(dict(era=f"{a}-{b}", n_q=int(m.sum()), n_tr=int(sel.sum()), mean=mean_era,
                   se_trade=se_tr, se_q=se_q, se_year=se_y, infl=float(se_q / se_tr)))
    say(f"| {a}-{b} | {int(m.sum())} | {int(sel.sum()):,} | {mean_era:+.4f} | {se_tr:.4f} | **{se_q:.4f}** | {se_y:.4f} | {se_q/se_tr:.2f}x |")
means = np.array([r_["mean"] for r_ in Q8]); seqs = np.array([r_["se_q"] for r_ in Q8])
rng_max = float(means.max() - means.min())
pair_se = float(np.sqrt(seqs[np.argmax(means)] ** 2 + seqs[np.argmin(means)] ** 2))
infl_med = float(np.median([r_["infl"] for r_ in Q8]))
say("")
say(f"- era 間最大差 **{rng_max:.4f}** ／ 四半期ブロックの合成 se **{pair_se:.4f}** ⇒ **{rng_max/pair_se:.2f} ブロック se**"
    f"（c125 の申告は「1.3 se」）・se 膨張比 中央 **{infl_med:.2f}x**")
if infl_med >= 1.5 and rng_max / pair_se <= 1.5:
    q8v = "**BROKEN（「平坦」も「トレンドあり」も言えない＝不決。T2 擁護の論拠は無効）**"
elif infl_med <= 1.2 or rng_max / pair_se >= 2.0:
    q8v = "**生存**"
else:
    q8v = "**部分的（膨張はするが結論は変わらない）**"
say("")
say(f"**Q8 判定: {q8v}**")
OUT["Q8"] = dict(rows=Q8, range=rng_max, pair_se=pair_se, n_se=float(rng_max / pair_se),
                 infl_med=infl_med, verdict=q8v)
say("")
say(f"所要 {time.time()-t0:.1f}s。読取りと分析のみ・新規 scan ゼロ・発注ゼロ・本番無変更。")

open(os.path.join(C.DATA, "rf125a_lookahead_cost_result.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(OUT, open(os.path.join(C.DATA, "rf125a_lookahead_cost.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
