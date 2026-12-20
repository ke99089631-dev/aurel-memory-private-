# -*- coding: utf-8 -*-
"""
[REFUTE rf125c] 2026-12-21 — Q5（★決定打: 同語反復をコードで切る）＋ Q7（T3「R は原理的に測れない」は粒度の話か）。

Q5: 各トレードについて κ を **(a) entry より厳密に前の M 窓** と **(b) entry を跨ぐ M 窓** の 2 通りで作り、
    推定量・窓本数・トレード集合を揃えて成績差を比べる（rf124-Q2 の CROSS/SAME と同型）。
    c125 §5 は「同語反復である」と**散文で**書いたが測っていない。測る。
Q7: R̄ の信頼性を 四半期/半年/年/2年 の 4 粒度 × 4 推定で測り、c125 の「閉じる」が粒度依存でないかを検める。

事前固定 = data/rf125_prereg.md。既存キャッシュの読みのみ。
**新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。**
出力: data/rf125c_tautology_result.md / .json
"""
import os, json, time, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rf125_common as C

t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

OUT = {}
rng = np.random.default_rng(1250023)
B_Y = 2000

d = C.load_cells()
T0, Tend, u = d["T0"], d["Tend"], d["u"]
et, Rv, mfe, yt = d["et"], d["R"], d["MFE"], d["y_t"]
kf = C.kap_prefix(u)
nW = len(u)

say(f"# [rf125c] Q5 同語反復の切り分け ＋ Q7 「R は測れない」の粒度依存 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定 `data/rf125_prereg.md`。**既存キャッシュのみ・読取りのみ。**")
say("")
say(f"窓 **{nW:,}**（開始 {str(T0[0].astype('datetime64[s]'))[:10]} 〜 {str(T0[-1].astype('datetime64[s]'))[:10]}）"
    f"・窓の持続 中央 **{np.median(Tend-T0)/3600:.1f} 時間**・トレード **{len(et):,}**")
say("")


# ================= Q5 =================
say("## Q5 ★決定打（T2）— 同語反復をコードで切る（前方腕 FWD vs 跨ぎ腕 STRADDLE・matched）")
say("")
say("2 腕の違いは「**u を測った足が entry より前か、entry を跨ぐか**」だけ。推定量・窓本数 M・トレード集合は同一。")
say("「κ は本物のレジーム状態量」なら FWD ≈ STRADDLE。「同じ四半期の同じ経路を両辺から読んだだけ（＝同語反復）」なら **FWD ≈ 0**。")
say("")

def _pct(sorted_list, q):
    """np.percentile(..., linear) と同じ値を sorted list から O(1) で"""
    n = len(sorted_list)
    pos = (n - 1) * q / 100.0
    lo = int(np.floor(pos)); hi = min(lo + 1, n - 1)
    return sorted_list[lo] + (sorted_list[hi] - sorted_list[lo]) * (pos - lo)


def pit_terc(x, warm=2000):
    """トレード順の expanding 三分位（先読みなし・bisect で O(n·memmove)）"""
    import bisect
    lab = np.full(len(x), -1)
    idx = np.flatnonzero(np.isfinite(x))
    hist = []
    for pos, i in enumerate(idx):
        if pos >= warm:
            lo = _pct(hist, 100 / 3); hi = _pct(hist, 200 / 3)
            lab[i] = 0 if x[i] <= lo else (2 if x[i] >= hi else 1)
        bisect.insort(hist, float(x[i]))
    return lab


def year_boot_diff(lab, v, years, Bn=B_Y):
    yy = np.unique(years[lab >= 0])
    out = np.empty(Bn); out[:] = np.nan
    pre = {y: np.flatnonzero((years == y) & (lab >= 0)) for y in yy}
    for b in range(Bn):
        picks = yy[rng.integers(0, len(yy), len(yy))]
        idx = np.concatenate([pre[y] for y in picks])
        l2, v2 = lab[idx], v[idx]
        if (l2 == 2).sum() == 0 or (l2 == 0).sum() == 0:
            continue
        out[b] = v2[l2 == 2].mean() - v2[l2 == 0].mean()
    out = out[np.isfinite(out)]
    return float(np.percentile(out, 5)), float(np.percentile(out, 95)), float(out.std(ddof=1))


jF = np.searchsorted(Tend, et, side="left")     # Tend < entry を満たす窓の個数
jS = np.searchsorted(T0, et, side="left")       # entry 以前に始まった窓の個数

say("| M | 腕 | 使えたトレード | κ 中央 | T3−T1(平均R) | 90%帯（年ブロック B=2,000） | 半幅 | 0 を含むか | FWD/STRADDLE |")
say("|---|---|---|---|---|---|---|---|---|")
Q5 = {}
for M in (40, 80, 160):
    h = M // 2
    iF, jFe = jF - M, jF
    okF = (iF >= 0) & (jFe <= nW) & (jFe - iF == M)
    kF = np.full(len(et), np.nan)
    kF[okF] = kf(iF[okF], jFe[okF])

    iS, jSe = jS - h, jS + h
    okS = (iS >= 0) & (jSe <= nW)
    kS = np.full(len(et), np.nan)
    kS[okS] = kf(iS[okS], jSe[okS])

    both = np.isfinite(kF) & np.isfinite(kS)
    kF2 = np.where(both, kF, np.nan); kS2 = np.where(both, kS, np.nan)
    rho_arm = C.spearman(kF2[both], kS2[both])
    res = {}
    for nm, kk in (("STRADDLE(跨ぎ・先読みあり)", kS2), ("**FWD(厳密に前)**", kF2)):
        lab = pit_terc(kk)
        m2 = lab == 2; m0 = lab == 0
        dd = float(Rv[m2].mean() - Rv[m0].mean())
        lo, hi, sd = year_boot_diff(lab, Rv, yt)
        res[nm] = dict(diff=dd, lo=lo, hi=hi, sd=sd, n_used=int((lab >= 0).sum()),
                       n_hi=int(m2.sum()), n_lo=int(m0.sum()), k_med=float(np.nanmedian(kk)),
                       contains0=bool(lo <= 0 <= hi), half=float((hi - lo) / 2))
    ratio = res["**FWD(厳密に前)**"]["diff"] / res["STRADDLE(跨ぎ・先読みあり)"]["diff"] \
        if abs(res["STRADDLE(跨ぎ・先読みあり)"]["diff"]) > 1e-12 else np.nan
    for nm in ("STRADDLE(跨ぎ・先読みあり)", "**FWD(厳密に前)**"):
        r_ = res[nm]
        say(f"| {M} | {nm} | {r_['n_used']:,} | {r_['k_med']:.4f} | **{r_['diff']:+.4f}** | "
            f"[{r_['lo']:+.4f}, {r_['hi']:+.4f}] | {r_['half']:.4f} | {'**はい**' if r_['contains0'] else 'いいえ'} | "
            f"{(f'{ratio:.2f}x' if nm.startswith('**FWD') else '—')} |")
    Q5[M] = dict(res=res, rho_arms=rho_arm, ratio=float(ratio), n_both=int(both.sum()))
say("")
for M in (40, 80, 160):
    say(f"- M={M}: ρ(κ_FWD, κ_STRADDLE) = **{Q5[M]['rho_arms']:+.4f}**・両腕とも計算できたトレード {Q5[M]['n_both']:,}"
        f"・三分位 n(T3/T1) = {Q5[M]['res']['**FWD(厳密に前)**']['n_hi']:,}/{Q5[M]['res']['**FWD(厳密に前)**']['n_lo']:,}")
say("")
nS = sum(1 for M in (40, 80, 160) if not Q5[M]["res"]["STRADDLE(跨ぎ・先読みあり)"]["contains0"])
nF0 = sum(1 for M in (40, 80, 160) if Q5[M]["res"]["**FWD(厳密に前)**"]["contains0"])
nFx = 3 - nF0
pow_ok = sum(1 for M in (40, 80, 160)
             if Q5[M]["res"]["**FWD(厳密に前)**"]["half"] < abs(Q5[M]["res"]["STRADDLE(跨ぎ・先読みあり)"]["diff"]))
ratios = [Q5[M]["ratio"] for M in (40, 80, 160)]
say(f"- 検出力の確認（方法論 408）: FWD の帯の半幅 < STRADDLE の点推定 ＝ **{pow_ok}/3**")
if nS >= 2 and nF0 == 3 and pow_ok >= 2:
    q5v = "**BROKEN（同語反復確定）**"
elif nFx >= 2 and np.nanmin(ratios) >= 0.5:
    q5v = "**生存（本物のレジーム計器）**"
elif pow_ok < 2:
    q5v = "**不決（検出力不足・方法論 402）**"
else:
    q5v = "**部分的**"
say("")
say(f"**Q5 判定: {q5v}**（STRADDLE 0 除外 {nS}/3・FWD 0 を含む {nF0}/3・FWD/STRADDLE 比 "
    f"{', '.join(f'{r:.2f}' for r in ratios)}）")
OUT["Q5"] = dict(res={str(k): {kk: vv for kk, vv in v.items()} for k, v in Q5.items()},
                 n_straddle_excl0=nS, n_fwd_contains0=nF0, power_ok=pow_ok, verdict=q5v)
say("")


# ================= Q7 =================
say("## Q7（T3・逆向きの反証）— 「R を標的にした計器検証は原理的に不能」は粒度の話にすぎないか")
say("")
say("c125 §1-2 は**四半期**（n/セル 中央 294）で r_xx(R̄)=0.241・真分散 0.000 を出し、§8-4 で「（閉じる）」と宣言した。")
say("信頼性は `σ²_b/(σ²_b + σ²_w/n)` なので **n/セル が増えれば上がる**。粒度を上げても上がらないなら「原理的」は正しい。")
say("")

def bucket(ts, kind):
    t = np.asarray(ts, dtype="int64").astype("datetime64[s]")
    y = t.astype("datetime64[Y]").astype(int) + 1970
    m = t.astype("datetime64[M]").astype(int) % 12
    if kind == "四半期": return y * 4 + m // 3
    if kind == "半年":   return y * 2 + m // 6
    if kind == "年":     return y
    if kind == "2年":    return y // 2
    raise ValueError


def reliab(v, buck, minn=30):
    ids, cnt = np.unique(buck, return_counts=True)
    use = ids[cnt >= minn]
    means, ns, wvar = [], [], []
    oe, rnd, tmh = [], [], []
    for b in use:
        m = np.flatnonzero(buck == b)
        x = v[m]
        means.append(x.mean()); ns.append(len(x)); wvar.append(x.var(ddof=1))
        if len(x) >= 8:
            oe.append((x[0::2].mean(), x[1::2].mean()))
            p = rng.permutation(len(x)); h = len(x) // 2
            rnd.append((x[p[:h]].mean(), x[p[h:2*h]].mean()))
            h2 = len(x) // 2
            tmh.append((x[:h2].mean(), x[h2:2*h2].mean()))
    means = np.array(means); ns = np.array(ns, float); wvar = np.array(wvar)
    sb = {}
    for nm, pairs in (("偶奇", oe), ("ランダム", rnd), ("前後半", tmh)):
        a = np.array([p[0] for p in pairs]); b2 = np.array([p[1] for p in pairs])
        r = C.spearman(a, b2)
        sb[nm] = float(2 * r / (1 + r)) if r > -1 else np.nan
    samp = float(np.mean(wvar / ns))
    var_obs = float(means.var(ddof=1))
    s2b = max(0.0, var_obs - samp)
    r_mom = s2b / (s2b + samp) if (s2b + samp) > 0 else np.nan
    n_need = float(np.mean(wvar) / s2b) if s2b > 0 else float("inf")
    return dict(n_cells=len(use), n_med=float(np.median(ns)), var_obs=var_obs, samp=samp,
                s2b=s2b, sw=float(np.mean(wvar)), r_mom=float(r_mom), n_need_half=n_need, **sb)


say("### 0. 走らせる前の印字（方法論 408）— 四半期の半裂値から予測される各粒度の理論 r_xx")
say("")
q0 = reliab(Rv, bucket(et, "四半期"))
r_q_split = q0["偶奇"]
s2b_pred = (r_q_split / (1 - r_q_split)) * (q0["sw"] / q0["n_med"]) if 0 < r_q_split < 1 else 0.0
say(f"- 四半期: n/セル 中央 **{q0['n_med']:.0f}**・σ²_w（セル内分散 平均）**{q0['sw']:.4f}**")
say(f"- 半裂（偶奇）r_xx = **{r_q_split:+.4f}** から逆算した σ²_b = **{s2b_pred:.6f}** ／ モーメント推定の σ²_b = **{q0['s2b']:.6f}**")
say("")
say("| 粒度 | n/セル（見込み） | 半裂由来 σ²_b での理論 r_xx | モーメント由来 σ²_b での理論 r_xx |")
say("|---|---|---|---|")
for kind, mult in (("四半期", 1), ("半年", 2), ("年", 4), ("2年", 8)):
    nn = q0["n_med"] * mult
    t1 = s2b_pred / (s2b_pred + q0["sw"] / nn) if s2b_pred > 0 else 0.0
    t2 = q0["s2b"] / (q0["s2b"] + q0["sw"] / nn) if q0["s2b"] > 0 else 0.0
    say(f"| {kind} | {nn:.0f} | {t1:.3f} | {t2:.3f} |")
say("")
say(f"⇒ **閾値 0.50 は半裂由来なら 年/2年 で到達可能・モーメント由来なら永遠に不可能。この 2 つを実測で分ける。**")
say("")

say("### 1. 実測 — 平均R の信頼性（4 粒度 × 4 推定）")
say("")
say("| 粒度 | セル | n/セル 中央 | 半裂 偶奇 | 半裂 ランダム | 半裂 前後半 | モーメント | **≥0.50 の本数** | r_xx=0.5 に要る n |")
say("|---|---|---|---|---|---|---|---|---|")
Q7R = {}
for kind in ("四半期", "半年", "年", "2年"):
    r_ = reliab(Rv, bucket(et, kind))
    vals = [r_["偶奇"], r_["ランダム"], r_["前後半"], r_["r_mom"]]
    n50 = sum(1 for x in vals if x == x and x >= 0.50)
    Q7R[kind] = dict(r_, n_ge50=n50)
    nn_s = "∞" if r_["n_need_half"] == float("inf") else "%.0f" % r_["n_need_half"]
    say(f"| {kind} | {r_['n_cells']} | {r_['n_med']:.0f} | {r_['偶奇']:+.3f} | {r_['ランダム']:+.3f} | "
        f"{r_['前後半']:+.3f} | {r_['r_mom']:+.3f} | **{n50}/4** | {nn_s} |")
say("")
say("### 2. 対照 — max(mfe) の信頼性（c125 は四半期で 0.934 と申告）")
say("")
say("| 粒度 | セル | 半裂 偶奇 | 半裂 ランダム | 半裂 前後半 | モーメント |")
say("|---|---|---|---|---|---|")
Q7M = {}
for kind in ("四半期", "半年", "年", "2年"):
    r_ = reliab(mfe, bucket(et, kind))
    Q7M[kind] = r_
    say(f"| {kind} | {r_['n_cells']} | {r_['偶奇']:+.3f} | {r_['ランダム']:+.3f} | {r_['前後半']:+.3f} | {r_['r_mom']:+.3f} |")
say("")
best = max((Q7R["年"]["n_ge50"], "年"), (Q7R["2年"]["n_ge50"], "2年"))
all_low = all(sum(1 for x in (Q7R[k]["偶奇"], Q7R[k]["ランダム"], Q7R[k]["前後半"], Q7R[k]["r_mom"])
                  if x == x and x < 0.50) >= 3 for k in Q7R)
if best[0] >= 3:
    q7v = f"**BROKEN（閉じすぎ）— {best[1]}粒度で r_xx ≥ 0.50 が {best[0]}/4**"
elif all_low and Q7R["四半期"]["s2b"] <= 1e-9:
    q7v = "**生存（粒度を上げても測れない＝「原理的」は正しい）**"
else:
    q7v = "**部分的**"
say(f"**Q7 判定: {q7v}**")
OUT["Q7"] = dict(R=Q7R, MFE=Q7M, s2b_pred_from_split=float(s2b_pred), verdict=q7v)
say("")
say(f"所要 {time.time()-t0:.1f}s。読取りと分析のみ・新規 scan ゼロ・発注ゼロ・本番無変更。")

open(os.path.join(C.DATA, "rf125c_tautology_result.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(OUT, open(os.path.join(C.DATA, "rf125c_tautology.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
