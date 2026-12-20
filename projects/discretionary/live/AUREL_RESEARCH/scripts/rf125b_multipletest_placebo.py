# -*- coding: utf-8 -*-
"""
[REFUTE rf125b] 2026-12-21 — Q3（事後の族に多重検定補正）＋ Q4（プラセボ計器＝κ の巡回シフト）。

事前固定 = data/rf125_prereg.md。既存キャッシュの読みのみ。
**新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。**
出力: data/rf125b_mt_placebo_result.md / .json
"""
import os, json, time, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rf125_common as C

t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

OUT = {}
rng = np.random.default_rng(1250022)
B_SD = 2000
B_PERM = 2000

d = C.load_cells()
K, NT, era, common, yrs = d["K"], d["NT"].astype(float), d["era"], d["common"], d["yrs"]
nq = len(common)
VARS = {"平均R": C.cell_vals(d, d["R"]), "TP率": C.cell_vals(d, d["TP"]), "max(mfe)": C.cell_vals(d, d["MFE"])}

say(f"# [rf125b] Q3 多重検定 ＋ Q4 プラセボ計器 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定 `data/rf125_prereg.md`。**既存キャッシュのみ・読取りのみ。**")
say("")


def lab_pooled(x, g):
    lab = np.full(len(x), -1)
    for i, grp in enumerate(np.array_split(np.argsort(x), g)):
        lab[grp] = i
    return lab


def lab_era(x, g):
    lab = np.full(len(x), -1)
    for e in np.unique(era):
        m = np.flatnonzero(era == e)
        o = m[np.argsort(x[m])]
        for i, grp in enumerate(np.array_split(o, g)):
            lab[grp] = i
    return lab


def wdiff(cellv, lab, g):
    hi = lab == (g - 1); lo = lab == 0
    if hi.sum() == 0 or lo.sum() == 0:
        return np.nan
    return float((cellv[hi] * NT[hi]).sum() / NT[hi].sum() - (cellv[lo] * NT[lo]).sum() / NT[lo].sum())


def boot_sd(cellv, lab, g, Bn=B_SD):
    out = np.empty(Bn); out[:] = np.nan
    for b in range(Bn):
        s = rng.integers(0, nq, nq)
        l2, c2, n2 = lab[s], cellv[s], NT[s]
        hi = l2 == (g - 1); lo = l2 == 0
        if hi.sum() == 0 or lo.sum() == 0:
            continue
        out[b] = (c2[hi] * n2[hi]).sum() / n2[hi].sum() - (c2[lo] * n2[lo]).sum() / n2[lo].sum()
    out = out[np.isfinite(out)]
    return float(out.std(ddof=1)), float(np.percentile(out, 5)), float(np.percentile(out, 95))


# ================= Q3: 多重検定 =================
say("## Q3（T1）— 事後の族 24 本に最大統計量補正")
say("")
say("族 = 分位 {2,3,4,5} × {プール, era 内} × 指標 {平均R, TP率, max(mfe)}。")
say("統計量 z = (Top−Bottom) / 四半期ブロック ブート sd（sd は実ラベルで 1 度だけ推定し、帰無でも同じ尺度で割る）。")
say("帰無 = **ラベルを四半期間で置換**（era 内の腕は era 内で置換）・B=2,000・各反復で族 24 本の max|z| を取る。")
say("")
fam = []
for g in (2, 3, 4, 5):
    for arm in ("プール", "era内"):
        lab = lab_pooled(K, g) if arm == "プール" else lab_era(K, g)
        for nm, cv in VARS.items():
            dd = wdiff(cv, lab, g)
            sd, lo, hi = boot_sd(cv, lab, g)
            fam.append(dict(g=g, arm=arm, metric=nm, diff=dd, sd=sd, z=dd / sd,
                            lo=lo, hi=hi, excl0=bool(not (lo <= 0 <= hi)), lab=lab))
say("| 分位 | 腕 | 指標 | Top−Bottom | ブート sd | z | 90%帯 | 0 除外 |")
say("|---|---|---|---|---|---|---|---|")
for f in fam:
    say(f"| {f['g']} | {f['arm']} | {f['metric']} | {f['diff']:+.4f} | {f['sd']:.4f} | **{f['z']:+.2f}** | "
        f"[{f['lo']:+.4f}, {f['hi']:+.4f}] | {'**はい**' if f['excl0'] else 'いいえ'} |")
n_excl = sum(f["excl0"] for f in fam)
obs_max = max(abs(f["z"]) for f in fam)
best = max(fam, key=lambda f: abs(f["z"]))
say("")
say(f"- **帯が 0 を除外したのは {n_excl} / 24 本**（帰無でも個別 α=0.10 両側なら期待 2.4 本）")
say(f"- 族内の最大 |z| = **{obs_max:.2f}**（{best['g']}分位・{best['arm']}・{best['metric']}・{best['diff']:+.4f}）")
say("")

# 帰無分布（max|z|）
null_max = np.empty(B_PERM)
null_each = {i: np.empty(B_PERM) for i in range(len(fam))}
for b in range(B_PERM):
    perm_pool = rng.permutation(nq)
    # era 内置換用の写像
    perm_era = np.arange(nq)
    for e in np.unique(era):
        m = np.flatnonzero(era == e)
        perm_era[m] = m[rng.permutation(len(m))]
    mz = 0.0
    for i, f in enumerate(fam):
        p = perm_pool if f["arm"] == "プール" else perm_era
        lab2 = f["lab"][p]
        z = wdiff(VARS[f["metric"]], lab2, f["g"]) / f["sd"]
        null_each[i][b] = z
        mz = max(mz, abs(z))
    null_max[b] = mz
p_fw = float((np.sum(null_max >= obs_max - 1e-12) + 1) / (B_PERM + 1))
p_ind = {i: float((np.sum(np.abs(null_each[i]) >= abs(fam[i]["z"]) - 1e-12) + 1) / (B_PERM + 1)) for i in range(len(fam))}
say(f"- **族内 p（max|z| 基準・B={B_PERM}）= {p_fw:.4f}**（帰無 max|z| の中央 {np.median(null_max):.2f}・95% 点 {np.percentile(null_max,95):.2f}）")
say("")
say("主要 4 本の個別 p と族内 p の比較:")
say("")
say("| 本 | z | 個別 p（置換） | 族内 p |")
say("|---|---|---|---|")
for i, f in enumerate(fam):
    if f["metric"] in ("平均R", "max(mfe)") and f["g"] == 3:
        say(f"| {f['g']}分位・{f['arm']}・{f['metric']} | {f['z']:+.2f} | {p_ind[i]:.4f} | {p_fw if abs(f['z'])>=obs_max-1e-12 else float((np.sum(null_max>=abs(f['z'])-1e-12)+1)/(B_PERM+1)):.4f} |")
if p_fw > 0.10:
    q3v = "**BROKEN（多重検定）**"
elif p_fw <= 0.05:
    q3v = "**生存**"
else:
    q3v = "**弱い生存（0.05 < p ≤ 0.10）**"
say("")
say(f"**Q3 判定: {q3v}**")
OUT["Q3"] = dict(fam=[{k: v for k, v in f.items() if k != "lab"} for f in fam], n_excl0=n_excl,
                 obs_max_z=obs_max, best=f"{best['g']}分位/{best['arm']}/{best['metric']}",
                 p_family=p_fw, null_max_med=float(np.median(null_max)),
                 null_max_95=float(np.percentile(null_max, 95)),
                 p_individual={f"{fam[i]['g']}|{fam[i]['arm']}|{fam[i]['metric']}": p_ind[i] for i in range(len(fam))},
                 verdict=q3v)
say("")


# ================= Q4: プラセボ計器（巡回シフト） =================
say("## Q4（T1・T2）— プラセボ計器: κ_q を巡回シフト（自己相関と時代上昇の形は保つ・中身だけ無効化）")
say("")
say("κ_q の系列を lag だけ巡回シフトし、**同じ全期間三分位**と **ρ_all** を作り直す。κ 側の構造は保たれ、Y との対応だけ壊れる。")
say("")
cellR = VARS["平均R"]
obs_d = wdiff(cellR, lab_pooled(K, 3), 3)
obs_r = C.spearman(K, cellR)
obs_m = wdiff(VARS["max(mfe)"], lab_pooled(K, 3), 3)
sh_d, sh_r, sh_m = [], [], []
for lag in range(2, nq - 1):
    Ks = np.roll(K, lag)
    sh_d.append(wdiff(cellR, lab_pooled(Ks, 3), 3))
    sh_m.append(wdiff(VARS["max(mfe)"], lab_pooled(Ks, 3), 3))
    sh_r.append(C.spearman(Ks, cellR))
sh_d, sh_r, sh_m = np.array(sh_d), np.array(sh_r), np.array(sh_m)
say("| 統計量 | 実測 | 巡回シフト null 中央 | null 5%/95% | 実測は帯の外か | 片側 p |")
say("|---|---|---|---|---|---|")
Q4 = {}
for nm, obs, nl in (("T3−T1(平均R)", obs_d, sh_d), ("T3−T1(max(mfe))", obs_m, sh_m), ("ρ_all(κ_q, 平均R)", obs_r, sh_r)):
    lo, hi = np.percentile(nl, [5, 95])
    p1 = float((np.sum(nl >= obs - 1e-12) + 1) / (len(nl) + 1))
    say(f"| {nm} | **{obs:+.4f}** | {np.median(nl):+.4f} | [{lo:+.4f}, {hi:+.4f}] | "
        f"{'**はい**' if (obs < lo or obs > hi) else 'いいえ'} | {p1:.4f} |")
    Q4[nm] = dict(obs=obs, null_med=float(np.median(nl)), lo=float(lo), hi=float(hi),
                  outside=bool(obs < lo or obs > hi), p_one=p1, null_sd=float(nl.std(ddof=1)))
say("")
# era 内置換 null の sd と比較（c125 の帰無が緩すぎたか）
perm_sd = []
for b in range(B_PERM):
    p = np.arange(nq)
    for e in np.unique(era):
        m = np.flatnonzero(era == e)
        p[m] = m[rng.permutation(len(m))]
    perm_sd.append(C.spearman(K[p], cellR))
perm_sd = np.array(perm_sd)
say(f"- **帰無分布の sd 比較（ρ_all）**: 巡回シフト **{sh_r.std(ddof=1):.4f}** 対 era 内置換（c125 の R1 と同型）**{perm_sd.std(ddof=1):.4f}** "
    f"⇒ 比 **{sh_r.std(ddof=1)/perm_sd.std(ddof=1):.2f}x**")
say(f"- 参考: 巡回シフト null の ρ 範囲 [{sh_r.min():+.4f}, {sh_r.max():+.4f}]・"
    f"era 内置換 null の 90%帯 [{np.percentile(perm_sd,5):+.4f}, {np.percentile(perm_sd,95):+.4f}]（c125 の申告 [−0.063, +0.219]）")
say("")
out_cnt = sum(1 for v in Q4.values() if v["outside"])
if out_cnt == 0:
    q4v = "**BROKEN（プラセボと区別がつかない）**"
elif out_cnt >= 2:
    q4v = "**生存**"
else:
    q4v = "**部分的（3 本中 1 本だけ帯の外）**"
say(f"**Q4 判定: {q4v}**（帯の外 {out_cnt}/3）")
OUT["Q4"] = dict(res=Q4, sd_circ=float(sh_r.std(ddof=1)), sd_perm=float(perm_sd.std(ddof=1)),
                 perm_lo=float(np.percentile(perm_sd, 5)), perm_hi=float(np.percentile(perm_sd, 95)),
                 n_outside=out_cnt, verdict=q4v)
say("")
# ================= Q3b: 刻みを細かくすると効果は拡大するか（単調性の診断） =================
say("## Q3b（診断）— 刻みを細かくすると効果は拡大するか（真の単調関係なら κ ギャップに比例して拡大するはず）")
say("")
say("Top/Bottom 群の κ 平均の差（ギャップ）で効果を割る。**真に単調な潜在関係なら「効果/ギャップ」は刻みによらず一定。**")
say("")
say("| 分位 | 端群の κ ギャップ | 平均R の差 | 効果/ギャップ | max(mfe) の差 | 効果/ギャップ |")
say("|---|---|---|---|---|---|")
Q3b = {}
for g in (2, 3, 4, 5):
    lab = lab_pooled(K, g)
    hi = lab == (g - 1); lo = lab == 0
    gap = float(K[hi].mean() - K[lo].mean())
    dR = wdiff(VARS["平均R"], lab, g); dM = wdiff(VARS["max(mfe)"], lab, g)
    Q3b[g] = dict(gap=gap, dR=dR, dM=dM, rR=dR / gap, rM=dM / gap)
    say(f"| {g} | {gap:.4f} | {dR:+.4f} | {dR/gap:+.4f} | {dM:+.4f} | {dM/gap:+.4f} |")
rR = [Q3b[g]["rR"] for g in (2, 3, 4, 5)]
rM = [Q3b[g]["rM"] for g in (2, 3, 4, 5)]
say("")
say(f"- **平均R**: 効果/ギャップ は {rR[0]:+.4f} → {rR[-1]:+.4f}（2→5 分位で **{rR[-1]/rR[0]:.2f}x** ＝ **ほぼ一定**）"
    f"・効果そのものは {Q3b[2]['dR']:+.4f} → {Q3b[5]['dR']:+.4f}")
say(f"- **max(mfe)**: 効果/ギャップ は {rM[0]:+.4f} → {rM[-1]:+.4f}（**{rM[-1]/rM[0]:.2f}x** ＝ **拡大**）"
    f"・効果そのものは {Q3b[2]['dM']:+.4f} → {Q3b[5]['dM']:+.4f}")
say("")
say("⇒ **正しい読み（この診断は R を否定しない）**: 平均R は 効果/ギャップ がほぼ一定 ＝ **κ に対して線形**")
say("（傾き ≈ +0.09 R / κ 1 単位）。max(mfe) は 効果/ギャップ が 2.4 倍に増える ＝ **凸（端ほど効く）**。")
say("したがってこの診断が言えるのは「**幾何の関係は κ の端に集中している**」までで、「R の関係は単調でない」ではない。")
say("（走らせる前に書いた予想は「R は拡大しない＝単調でない」だった。**外れた**ので訂正して登記する。）")
OUT["Q3b"] = Q3b
say("")
say(f"所要 {time.time()-t0:.1f}s。読取りと分析のみ・新規 scan ゼロ・発注ゼロ・本番無変更。")

open(os.path.join(C.DATA, "rf125b_mt_placebo_result.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(OUT, open(os.path.join(C.DATA, "rf125b_mt_placebo.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
