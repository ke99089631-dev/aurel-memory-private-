# -*- coding: utf-8 -*-
"""
[rf133a] 2026-12-23 反証レーン — 標的 T1
c133 §6 の「月スケール lag-1 AC が帯の外（XAU 在 +0.468 / 外 +0.595）」を**コードで壊しにいく**。
事前固定: data/rf133_prereg.md（本スクリプトを書く前に保存済み）
出力: data/rf133a_horizon_kill.md / .json
"""
import os, json, time, numpy as np
import rf133_common as C

t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}
B_PERM = 40
C133C = {  # c133 §6 の報告値（反証の照合先）
    "XAU|IS 2010-2019": 0.468, "XAU|OOS 2020-2026H1": 0.595,
    "US500|IS' 2020-2022": -0.157, "US500|OOS' 2023-2026H1": 0.305,
    "US100|IS' 2020-2022": -0.003, "US100|OOS' 2023-2026H1": 0.285,
}

say("# [rf133a] T1 — c133 §6「月 AC は状態」への攻撃 — " + time.strftime("%Y-%m-%d %H:%M"))
say("")
say("事前固定 `data/rf133_prereg.md`。判定規則は §5（結果を見てから変えない）。")
say("")

# ---------------------------------------------------------------- 準備
DD = {a: C.load(a) for a in C.ASSETS}
CELL = {}
for a in C.ASSETS:
    for n in (128, 64):
        w = C.windows(DD[a], n)
        dr = C.draws(w, B_PERM + 1, seed=hash((a, n)) % (2**31))
        nobs = C.Ntot(w["X"])
        nperm = dr[:, 1:].mean(axis=1)          # c133c と同じ 40 本平均
        delta = nobs - nperm
        dplac = dr[:, 0] - nperm                # ★順序情報ゼロのプラセボ（期待値 0）
        lv = np.log(np.median(np.abs(w["X"]), axis=1) + 1e-12)
        CELL[(a, n)] = dict(w=w, delta=delta, nobs=nobs, nperm=nperm, dplac=dplac, lv=lv,
                            mo=C.month_key(w["t0"]), yr=C.year_key(w["t0"]))
say(f"窓構築+置換 {time.time()-t0:.1f}s（3 資産 × n∈{{128,64}} × 置換 41 本）")
say("")

# ---------------------------------------------------------------- G0 再現ゲート
say("## G0. 再現ゲート（c133c は `hash(a)` seed ＝ PYTHONHASHSEED 依存で、そもそも 1 ドローの値）")
say("")
say("| 資産 | 窓 | 月数 | **私の ac1（6 seed 平均）** | seed 間 sd | c133c 報告値 | 差 | ゲート |")
say("|---|---|---|---|---|---|---|---|")
G0 = {}
for a in C.ASSETS:
    cc = CELL[(a, 128)]; w = cc["w"]
    for name, m in C.eras_for(a, w["t0"]):
        if m.sum() < 50: continue
        accs = []
        for s in range(6):
            dr = C.draws(w, B_PERM, seed=1000 + s)
            dl = cc["nobs"] - dr.mean(axis=1)
            ser, _ = C.monthly(dl, cc["mo"], m, 20, "mean")
            if len(ser) >= 8: accs.append(C.ac1(ser))
        if not accs: continue
        mu, sd = float(np.mean(accs)), float(np.std(accs))
        ref = C133C[f"{a}|{name}"]; dif = mu - ref
        ok = abs(dif) <= max(0.02, 2 * sd)
        ser0, _ = C.monthly(cc["delta"], cc["mo"], m, 20, "mean")
        G0[f"{a}|{name}"] = dict(mine=mu, sd=sd, ref=ref, diff=dif, pass_=bool(ok), months=len(ser0))
        say(f"| {a} | {name} | {len(ser0)} | **{mu:+.3f}** | {sd:.4f} | {ref:+.3f} | {dif:+.3f} | "
            f"{'PASS' if ok else 'FAIL'} |")
RES["G0"] = G0
npass = sum(v["pass_"] for v in G0.values())
say("")
say(f"**G0: {npass}/{len(G0)} PASS。** seed 間 sd が {max(v['sd'] for v in G0.values()):.4f} ＝ "
    "**c133c の報告値は 1 ドローの値で、この幅の揺れを持つ**（私の再現と c133c の差はこの幅の内か外かで読む）。")
say("")

# ---------------------------------------------------------------- A1/A2/A3/A4 本体
say("## A1–A4. 本命 — 帰無をトレンド保存に差し替え、順序ゼロのプラセボを当てる")
say("")
say("| 資産 | 窓 | 月数 | obs ac1 | **iid 帰無帯(c133c)** | 外? | **トレンド保存帯(A1)** | **外?** | A1 p | A2 残差ac1 | A2 外? | A3 Δδ ac1 |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|")
MAIN = {}
for a in C.ASSETS:
    cc = CELL[(a, 128)]; w = cc["w"]
    for name, m in C.eras_for(a, w["t0"]):
        if m.sum() < 50: continue
        ser, keys = C.monthly(cc["delta"], cc["mo"], m, 20, "mean")
        if len(ser) < 8: continue
        o = C.ac1(ser)
        ni = C.null_iid(ser, 2000); bi = C.band(ni)
        nt, tr, res = C.null_trend(ser, 2000, 1); bt = C.band(nt)
        pt = C.p_right(o, nt)
        ro = C.ac1(res); nr = C.null_iid(res, 2000, seed=77); br = C.band(nr)
        dser = np.diff(ser); do = C.ac1(dser)
        out_i = o < bi[0] or o > bi[1]; out_t = o < bt[0] or o > bt[1]
        out_r = ro < br[0] or ro > br[1]
        MAIN[f"{a}|{name}"] = dict(months=len(ser), ac1=o, iid=bi, out_iid=bool(out_i),
                                   trend=bt, out_trend=bool(out_t), p_trend=pt,
                                   res_ac1=ro, res_band=br, out_res=bool(out_r), diff_ac1=do,
                                   slope_per_month=float(np.polyfit(np.arange(len(ser)), ser, 1)[0]))
        say(f"| {a} | {name} | {len(ser)} | **{o:+.3f}** | [{bi[0]:+.3f},{bi[1]:+.3f}] | "
            f"{'YES' if out_i else 'no'} | [{bt[0]:+.3f},{bt[1]:+.3f}] | "
            f"**{'YES' if out_t else 'no'}** | {pt:.3f} | {ro:+.3f} | {'YES' if out_r else 'no'} | {do:+.3f} |")
RES["A1_A3"] = MAIN
say("")

say("### A4. プラセボ（順序情報ゼロ）と、形（ボラ/多重集合）の統制")
say("")
say("| 資産 | 窓 | δ ac1 | **N̄perm ac1**(順序ゼロ) | **δ_placebo ac1**(真値0) | logボラ ac1 | corr(δ, N̄perm) | corr(δ, logボラ) | **共変量残差 δ ac1** | 再現率 |")
say("|---|---|---|---|---|---|---|---|---|---|")
PLAC = {}
for a in C.ASSETS:
    cc = CELL[(a, 128)]; w = cc["w"]
    for name, m in C.eras_for(a, w["t0"]):
        if m.sum() < 50: continue
        s_d, _ = C.monthly(cc["delta"], cc["mo"], m, 20, "mean")
        s_p, _ = C.monthly(cc["nperm"], cc["mo"], m, 20, "mean")
        s_z, _ = C.monthly(cc["dplac"], cc["mo"], m, 20, "mean")
        s_v, _ = C.monthly(cc["lv"], cc["mo"], m, 20, "mean")
        if len(s_d) < 8: continue
        A = np.column_stack([np.ones(len(s_d)), s_p, s_v])
        beta, *_ = np.linalg.lstsq(A, s_d, rcond=None)
        rr = s_d - A @ beta
        od, op, oz, ov, orr = C.ac1(s_d), C.ac1(s_p), C.ac1(s_z), C.ac1(s_v), C.ac1(rr)
        cdp = float(np.corrcoef(s_d, s_p)[0, 1]); cdv = float(np.corrcoef(s_d, s_v)[0, 1])
        rep = (op / od) if (od and abs(od) > 1e-9) else np.nan
        nr2 = C.null_iid(rr, 2000, seed=909); br2 = C.band(nr2)
        PLAC[f"{a}|{name}"] = dict(d=od, nperm=op, plac=oz, lv=ov, corr_dp=cdp, corr_dv=cdv,
                                   resid=orr, resid_band=br2,
                                   out_resid=bool(orr < br2[0] or orr > br2[1]), repro=float(rep))
        say(f"| {a} | {name} | {od:+.3f} | **{op:+.3f}** | {oz:+.3f} | {ov:+.3f} | {cdp:+.3f} | {cdv:+.3f} | "
            f"**{orr:+.3f}** [{br2[0]:+.3f},{br2[1]:+.3f}] | {rep:+.0%} |")
RES["A4"] = PLAC
say("")
say("`δ_placebo` = 置換ドロー 1 本を「観測」として同じ手順を通したもの（**真の水準は窓ごとに 0**）。"
    "これが帯の外に出るなら手順自体が AC を作っている。")
say("")

# ---------------------------------------------------------------- A5 レジーム部分集合
say("## A5. レジーム部分集合（3 年ブロック内で測る＝ブロック間トレンドを構成的に除く）")
say("")
say("| 資産 | ブロック | 月数 | ac1 | iid 帯 | 帯の外? |")
say("|---|---|---|---|---|---|")
BLK = {}
for a in C.ASSETS:
    cc = CELL[(a, 128)]; w = cc["w"]
    ys = np.unique(cc["yr"])
    outs = []
    for b0 in range(int(ys.min()), int(ys.max()) + 1, 3):
        m = (cc["yr"] >= b0) & (cc["yr"] < b0 + 3)
        if m.sum() < 50: continue
        ser, _ = C.monthly(cc["delta"], cc["mo"], m, 20, "mean")
        if len(ser) < 12: continue
        o = C.ac1(ser); nl = C.null_iid(ser, 2000, seed=b0); bb = C.band(nl)
        oo = o < bb[0] or o > bb[1]
        outs.append(dict(blk=f"{b0}-{b0+2}", months=len(ser), ac1=o, band=bb, outside=bool(oo)))
        say(f"| {a} | {b0}-{b0+2} | {len(ser)} | {o:+.3f} | [{bb[0]:+.3f},{bb[1]:+.3f}] | {'YES' if oo else 'no'} |")
    if outs:
        med = float(np.median([x["ac1"] for x in outs]))
        nout = sum(x["outside"] for x in outs)
        BLK[a] = dict(blocks=outs, median=med, n_out=nout, n=len(outs))
say("")
for a, v in BLK.items():
    say(f"- **{a}: ブロック内 ac1 中央値 {v['median']:+.3f}**（{v['n']} ブロック中 帯の外 {v['n_out']}）")
RES["A5"] = BLK
say("")

# ---------------------------------------------------------------- A6/A7 選択コストと多重検定
say("## A6/A7. 未払いの選択コスト（min_w × 集計 × n）と多重検定補正")
say("")
GRID = []
for a in C.ASSETS:
    for n in (128, 64):
        cc = CELL[(a, n)]; w = cc["w"]
        for name, m in C.eras_for(a, w["t0"]):
            if m.sum() < 50: continue
            for mw in (10, 20, 40):
                for ag in ("mean", "median"):
                    ser, _ = C.monthly(cc["delta"], cc["mo"], m, mw, ag)
                    if len(ser) < 8: continue
                    o = C.ac1(ser)
                    nt, _, _ = C.null_trend(ser, 600, 1, seed=4242); bt = C.band(nt)
                    ni = C.null_iid(ser, 600, seed=4243); bi = C.band(ni)
                    GRID.append(dict(a=a, era=name, n=n, min_w=mw, agg=ag, months=len(ser), ac1=o,
                                     p_trend=C.p_right(o, nt), p_iid=C.p_right(o, ni),
                                     out_trend=bool(o < bt[0] or o > bt[1]),
                                     out_iid=bool(o < bi[0] or o > bi[1])))
RES["grid"] = GRID
say(f"格子 = {len(GRID)} 検定（資産 3 × 時代 2 × n 2 × min_w 3 × 集計 2）。")
say("")
say("| 資産 | 窓 | n=128 の符号分布（12 設定） | ac1 範囲 | iid 帯の外 | **トレンド帯の外** |")
say("|---|---|---|---|---|---|")
for a in C.ASSETS:
    for name, _ in C.eras_for(a, CELL[(a, 128)]["w"]["t0"]):
        g = [x for x in GRID if x["a"] == a and x["era"] == name]
        if not g: continue
        v = [x["ac1"] for x in g]
        pos = sum(1 for x in v if x > 0)
        say(f"| {a} | {name} | +{pos} / −{len(v)-pos} | [{min(v):+.3f}, {max(v):+.3f}] | "
            f"{sum(x['out_iid'] for x in g)}/{len(g)} | **{sum(x['out_trend'] for x in g)}/{len(g)}** |")
say("")
pt = [x["p_trend"] for x in GRID]; pi = [x["p_iid"] for x in GRID]
th_t = C.bh(pt, 0.10); th_i = C.bh(pi, 0.10)
bonf = 0.05 / len(GRID)
RES["mt"] = dict(m=len(GRID), bh_thresh_trend=th_t, bh_thresh_iid=th_i, bonf=bonf,
                 n_sig_trend_bh=int(sum(p <= th_t for p in pt)),
                 n_sig_iid_bh=int(sum(p <= th_i for p in pi)),
                 n_sig_trend_bonf=int(sum(p <= bonf for p in pt)),
                 n_sig_iid_bonf=int(sum(p <= bonf for p in pi)))
say(f"- **BH(q=0.10)**: iid 帰無 p で有意 **{RES['mt']['n_sig_iid_bh']}/{len(GRID)}**、"
    f"トレンド保存帰無 p で有意 **{RES['mt']['n_sig_trend_bh']}/{len(GRID)}**。")
say(f"- **Bonferroni(0.05/{len(GRID)} = {bonf:.2e})**: iid **{RES['mt']['n_sig_iid_bonf']}**、"
    f"トレンド保存 **{RES['mt']['n_sig_trend_bonf']}**。")
say("")

# ---------------------------------------------------------------- 判定
say("## 判定（事前固定 §5 の規則をそのまま適用）")
say("")
key_cells = ["XAU|IS 2010-2019", "XAU|OOS 2020-2026H1"]
a1_inside = all(not MAIN[k]["out_trend"] for k in key_cells if k in MAIN)
a4_repro = max([PLAC[k]["repro"] for k in key_cells if k in PLAC] or [0])
a5_med_inside = True
for a in ("XAU",):
    if a in BLK:
        v = BLK[a]; a5_med_inside = (v["n_out"] == 0)
cond = []
cond.append(("A1 がトレンド保存帯の内", a1_inside))
cond.append((f"A4 プラセボ再現率 ≥80%（実測 max {a4_repro:+.0%}）", a4_repro >= 0.80))
cond.append(("A5 ブロック内で帯の外ゼロ", a5_med_inside))
for t, v in cond:
    say(f"- {t}: **{'YES' if v else 'NO'}**")
broken = any(v for _, v in cond)
survived = (not cond[0][1]) and (a4_repro < 0.50) and (not cond[2][1])
verdict = "BROKEN" if broken else ("SURVIVED" if survived else "INCONCLUSIVE")
RES["verdict_T1"] = dict(verdict=verdict, conds={t: bool(v) for t, v in cond}, a4_repro=float(a4_repro))
say("")
say(f"### **T1 判定 = {verdict}**")
say("")
say(f"---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存 npz のみ・R 不使用。")
open(os.path.join(C.DATA, "rf133a_horizon_kill.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(C.DATA, "rf133a_horizon_kill.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
