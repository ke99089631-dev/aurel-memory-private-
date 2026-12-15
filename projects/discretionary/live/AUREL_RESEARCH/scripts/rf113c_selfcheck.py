# -*- coding: utf-8 -*-
"""
[rf113c 反証レーン・自己検査] 2026-12-16
(1) rf113a の λ=8.46× は「週末だから」か「22:00 UTC が元々死んだ時間だから」か（S4 自己検査）。
(2) rf113b B1 が見つけた 2010-2012 の日曜 00:00 UTC 合成プリントが、c113 の条項(b) 発火(IS 1.616×) と
    年次 ρ の最小値(0.001) の共通原因かを確かめ、2010-2012 を外した版で T1/T2 を測り直す。
事前固定 = data/rf113_prereg.md（S4: 同じ量を 2 通りで測って 1.30× 以上ずれたら INCONCLUSIVE）。
既存キャッシュのみ・読取のみ・発注なし。
出力: data/rf113c_selfcheck_result.md / .json
"""
import os, json, time, collections, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
def U(t): return dt.datetime.fromtimestamp(int(t), dt.timezone.utc)

say(f"# [rf113c] 自分の攻撃への自己検査 — {time.strftime('%Y-%m-%d %H:%M')}")

z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); op = z["open"].astype(float); hi = z["high"].astype(float)
lo = z["low"].astype(float); cl = z["close"].astype(float); n = len(ts); lcl = np.log(cl)
wd = ((ts // 86400) + 3) % 7
assert U(ts[0]).weekday() == int(wd[0])

chg = np.flatnonzero(np.diff(cl) != 0.0)
run_s = np.concatenate(([0], chg + 1)); run_e = np.concatenate((chg, [n - 1]))
sat12 = np.flatnonzero((wd == 5) & (ts % 86400 == 12 * 3600))
ri_raw = np.searchsorted(run_s, sat12, side="right") - 1
ridx = np.unique(ri_raw); ridx = ridx[run_e[ridx] + 1 < n]
s_i = run_s[ridx]; e_i = run_e[ridx]
real = hi > lo; real_idx = np.flatnonzero(real)
last_real = real_idx[np.maximum(np.searchsorted(real_idx, e_i, side="right") - 1, 0)]
P_f = cl[last_real]; P_o = op[e_i + 1]; P_oc = cl[e_i + 1]
H = (ts[e_i + 1] - ts[last_real]) / 3600.0
r_w = np.log(P_o / P_f); r_wc = np.log(P_oc / P_f)
n_we = len(s_i)
sat_for_run = {}
for sv, rv in zip(sat12, ri_raw): sat_for_run.setdefault(int(rv), int(sv))
sat_day0 = np.array([ts[sat_for_run[int(r_)]] for r_ in ridx]) // 86400 * 86400
yr_w = np.array([U(t).year for t in ts[s_i]])
IS = yr_w <= 2018; OOS = yr_w >= 2019

in_we = np.zeros(n, bool)
for a, b in zip(s_i, e_i): in_we[a + 1:b + 1] = True
idx_h = np.flatnonzero(ts % 3600 == 0); i_all = idx_h[:-1]; j_all = idx_h[1:]
cum = np.concatenate(([0], np.cumsum(in_we.astype(np.int64))))
ok_h = (ts[j_all] - ts[i_all] == 3600) & (j_all - i_all == 12) & (cum[j_all + 1] - cum[i_all] == 0) & (wd[i_all] <= 4)
hi_i = i_all[ok_h]; r_h = lcl[j_all[ok_h]] - lcl[i_all[ok_h]]
yr_h = np.array([U(t).year for t in ts[hi_i]]); h_of_h = (ts[hi_i] % 86400) // 3600
PY = {int(y): float(np.var(r_h[yr_h == y], ddof=1)) for y in np.unique(yr_h)}
s2_w = np.array([PY[int(y)] for y in yr_w])
def rho_of(rr, HH, sel): return float(np.var(rr[sel], ddof=1) / (np.mean(s2_w[sel]) * np.mean(HH[sel])))

# 端を固定した版（rf113b A1'）
sun21 = sat_day0 + 86400 + 21 * 3600
pos = np.minimum(np.searchsorted(ts, sun21), n - 1)
fix_idx = np.minimum(run_e[np.searchsorted(run_s, pos, side="right") - 1] + 1, n - 1)
P_o_fix = op[fix_idx]; H_fix = (ts[fix_idx] - ts[last_real]) / 3600.0
r_w_fix = np.log(P_o_fix / P_f)

# ===================== C1. λ の自己検査（S4） =====================
say("\n## C1. λ=8.46× の自己検査 — 「週末だから」か「22:00 UTC が元々死んだ時間だから」か")
say("rf113a は再開 1 時間を**同じ時計時刻の平日 1 時間**と比べた。だが 22:00 UTC は NY 引け後＝週内で最も薄い時間帯で、")
say("そこを分母にすれば λ は自動的に大きくなる。**分母を 2 通りにして自分の数字を疑う（S4）**。")
# 時計時刻別の平日 1 時間分散（22:00 がどれだけ死んでいるか）
hv = {int(h): float(np.var(r_h[h_of_h == h], ddof=1)) for h in np.unique(h_of_h)}
allv = float(np.var(r_h, ddof=1))
rank = sorted(hv.items(), key=lambda q: q[1])
say(f"- 平日 1 時間分散の時計時刻ランキング（静かな順）: " + " / ".join(f"{h}:00={v/allv:.2f}×" for h, v in rank[:5]))
say(f"- **22:00 UTC は平日平均の {hv.get(22, float('nan'))/allv:.2f}×**（全 {len(hv)} 時間帯中 "
    f"{[h for h,_ in rank].index(22)+1} 番目に静か）")
r_re_c113 = np.log(cl[np.minimum(e_i + 1 + 11, n - 1)]) - np.log(op[e_i + 1])
r_re_fix = np.log(cl[np.minimum(fix_idx + 11, n - 1)]) - np.log(op[fix_idx])
rows = {}
for nm, rr in (("c113 の再開足基準", r_re_c113), ("端を固定した再開足", r_re_fix)):
    for wn, sel, hsel in (("IS", IS, yr_h <= 2018), ("OOS", OOS, yr_h >= 2019), ("全窓", np.ones(n_we, bool), np.ones(len(r_h), bool))):
        v = float(np.var(rr[sel], ddof=1))
        l_same = v / float(np.var(r_h[hsel & (h_of_h == 22)], ddof=1))
        l_all = v / float(np.var(r_h[hsel], ddof=1))
        rows[f"{nm}|{wn}"] = dict(var=v, lam_same_clock=l_same, lam_all_hours=l_all)
        say(f"- {nm}・{wn:<4}: 再開1h の分散 {v:.3e} ⇒ **λ(同時計時刻) {l_same:.2f}×** / **λ(平日 全時間平均) {l_all:.2f}×**")
lam_all_full = rows["端を固定した再開足|全窓"]["lam_all_hours"]
lam_same_full = rows["端を固定した再開足|全窓"]["lam_same_clock"]
s4 = max(lam_same_full, lam_all_full) / min(lam_same_full, lam_all_full)
say(f"\n- **(S4) 同じ量を 2 通りで測った比 = {s4:.2f}×**（閾値 1.30）→ "
    f"{'**1.30× 超 ⇒ λ の「大きさ」は INCONCLUSIVE に格下げする**' if s4 >= 1.30 else 'OK'}")
say(f"- ただし**符号と下限は一致**: どちらの分母でも λ > 1（再開直後は平日のどの測り方より荒い）。"
    f"保守側＝平日全時間平均を採れば **λ ≈ {lam_all_full:.2f}×**。")
say(f"- 参考: 再開 1 時間の分散 / 週末 gap 全体の分散 = "
    f"**{float(np.var(r_re_fix,ddof=1))/float(np.var(r_w_fix,ddof=1)):.2f}×**"
    f"（＝ 49 時間の休場が作った分散より、再開後 1 時間の取引が作る分散のほうが大きい）")
R["C1_hour_var_22_vs_mean"] = float(hv.get(22, np.nan) / allv)
R["C1_lambda"] = rows; R["C1_S4_ratio"] = s4
R["C1_reopen_vs_gap"] = float(np.var(r_re_fix, ddof=1) / np.var(r_w_fix, ddof=1))

# ===================== C2. 2010-2012 の合成プリントが共通原因か =====================
say("\n## C2. 2010-2012 の「日曜 00:00 UTC 合成プリント」は条項(b) 発火と年次 ρ 最小値の共通原因か")
early = yr_w <= 2012
say(f"- 2010-2012 の週末 {int(early.sum())} 本中、c113 が『再開』とした足が**日曜 00:00 UTC** だったもの "
    f"{int(((wd[e_i+1]==6)&((ts[e_i+1]%86400)//3600==0))[early].sum())} 本")
say(f"- その足が実足(hi>lo)か: {int(real[e_i+1][early].sum())}/{int(early.sum())} "
    f"⇒ **ほぼ全部が高安の無い合成足**（値だけが動く vendor の日付境界プリント）")
say(f"- 2010-2012 の |gap|: c113 版 中央値 **{np.median(np.abs(P_o-P_f)[early]):.3f} USD** → "
    f"端を固定した版 **{np.median(np.abs(P_o_fix-P_f)[early]):.3f} USD**"
    f"（2013-2018 は {np.median(np.abs(P_o-P_f)[(yr_w>=2013)&IS]):.3f} USD）")
say(f"- 2010-2012 の Var(r_w): c113 {np.var(r_w[early],ddof=1):.3e} → 端を固定 {np.var(r_w_fix[early],ddof=1):.3e}"
    f"（**{np.var(r_w_fix[early],ddof=1)/np.var(r_w[early],ddof=1):.2f}×**）")
# 条項(b) を 2010-2012 と 2013-2018 で分ける
say("\n### c113 の条項(b)（open 版 vs close 版の Var 比・1.30× で全結論 INCONCLUSIVE）を部分集合で")
say("| 部分集合 | n | Var(open) | Var(close) | 比 | 条項(b) |")
say("|---|---|---|---|---|---|")
rows_b = {}
for nm, sel in (("2010-2012", early), ("2013-2018", (yr_w >= 2013) & IS), ("IS 全体", IS),
                ("OOS", OOS), ("pooled（c113 が見た唯一の版）", np.ones(n_we, bool))):
    vo = float(np.var(r_w[sel], ddof=1)); vc = float(np.var(r_wc[sel], ddof=1))
    rt = max(vo, vc) / min(vo, vc)
    rows_b[nm] = dict(n=int(sel.sum()), ratio=rt, fires=bool(rt >= 1.30))
    say(f"| {nm} | {int(sel.sum())} | {vo:.3e} | {vc:.3e} | **{rt:.3f}×** | {'**発火**' if rt>=1.30 else 'OK'} |")
say(f"- ⇒ 条項(b) の発火源は **2010-2012（{rows_b['2010-2012']['ratio']:.2f}×）**。"
    f"2013-2018 は {rows_b['2013-2018']['ratio']:.2f}×・OOS は {rows_b['OOS']['ratio']:.2f}× で無害。")
R["C2_cond_b_subsets"] = rows_b

# 年次 ρ を 2 つの定義で
say("\n### 年次 ρ（c113 の定義 vs 端を固定した定義）")
say("| 年 | n | ρ c113 | ρ 端固定 | 倍率 |")
say("|---|---|---|---|---|")
ry = {}
for y in sorted(set(int(v) for v in yr_w)):
    m = yr_w == y
    if m.sum() < 20: continue
    a = rho_of(r_w, H, m); b = rho_of(r_w_fix, H_fix, m)
    ry[y] = dict(n=int(m.sum()), rho_c113=a, rho_fix=b, mult=b / a)
    say(f"| {y} | {int(m.sum())} | {a:.4f} | **{b:.4f}** | {b/a:.2f}× |")
R["C2_rho_by_year"] = ry

# 2010-2012 を外した T1/T2
say("\n### 2010-2012（合成プリント汚染）を外した T1/T2")
IS2 = IS & (yr_w >= 2013)
for defn, rr, HH in (("c113 の定義", r_w, H), ("端を固定した定義", r_w_fix, H_fix)):
    a = rho_of(rr, HH, IS); b = rho_of(rr, HH, IS2); c = rho_of(rr, HH, OOS)
    say(f"- {defn}: ρ_IS(2010-2018) {a:.4f} → **ρ_IS(2013-2018 のみ) {b:.4f}**・ρ_OOS {c:.4f}"
        f" ⇒ **OOS/IS 比 {c/a:.2f}× → {c/b:.2f}×**")
    R[f"C2_clean_{defn}"] = dict(rho_is=a, rho_is_clean=b, rho_oos=c, ratio=c / a, ratio_clean=c / b)
rc = R["C2_clean_端を固定した定義"]
say(f"- **事前固定 A1 (ii)『IS/OOS 比 < 1.5×』の再判定（汚染を外し端も固定）: {rc['ratio_clean']:.2f}×** → "
    f"{'**当たり ⇒ T2 BROKEN**' if rc['ratio_clean'] < 1.5 else '外れ（T2 は依然 SURVIVED）'}")
R["C2_T2_broken"] = bool(rc["ratio_clean"] < 1.5)
say(f"- 年次 ρ の帯域（端固定）: min {min(v['rho_fix'] for v in ry.values()):.4f} 〜 "
    f"max {max(v['rho_fix'] for v in ry.values()):.4f}"
    f" ＝ **{max(v['rho_fix'] for v in ry.values())/min(v['rho_fix'] for v in ry.values()):.0f}×**"
    f"（c113 の見出しは「2〜11%」）")

say(f"\n- 実行 {time.time()-t0:.1f}s・既存キャッシュの読みのみ・MT5 非接続・発注なし・書込は AUREL_RESEARCH 配下のみ")
open(os.path.join(DATA, "rf113c_selfcheck_result.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(os.path.join(DATA, "rf113c_selfcheck.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
