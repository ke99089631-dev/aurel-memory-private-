# -*- coding: utf-8 -*-
"""
[rf113d 反証レーン・自分の破壊への反証] 2026-12-16
rf113c が出した「年次 ρ の帯域 0.0011〜0.0790 = 72×」は本物のレジーム変動か、n≈52 の標本誤差か。
週末を疑似年にランダム再配分（置換）して帰無分布を作り、観測 72× を較べる。
これは自分の攻撃 A6 を自分で壊しに行く手順（補遺 C）。既存キャッシュのみ・読取のみ・発注なし。
出力: data/rf113d_year_permutation_result.md / .json
"""
import os, json, time, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
def U(t): return dt.datetime.fromtimestamp(int(t), dt.timezone.utc)

say(f"# [rf113d] 自分の攻撃 A6 への反証 — 年次 ρ の 72× は本物か標本誤差か — {time.strftime('%Y-%m-%d %H:%M')}")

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
real_idx = np.flatnonzero(hi > lo)
last_real = real_idx[np.maximum(np.searchsorted(real_idx, e_i, side="right") - 1, 0)]
P_f = cl[last_real]
sat_for_run = {}
for sv, rv in zip(sat12, ri_raw): sat_for_run.setdefault(int(rv), int(sv))
sat_day0 = np.array([ts[sat_for_run[int(r_)]] for r_ in ridx]) // 86400 * 86400
sun21 = sat_day0 + 86400 + 21 * 3600
pos = np.minimum(np.searchsorted(ts, sun21), n - 1)
fix_idx = np.minimum(run_e[np.searchsorted(run_s, pos, side="right") - 1] + 1, n - 1)
r_w = np.log(op[fix_idx] / P_f); H = (ts[fix_idx] - ts[last_real]) / 3600.0
yr_w = np.array([U(t).year for t in ts[s_i]]); n_we = len(s_i)

in_we = np.zeros(n, bool)
for a, b in zip(s_i, e_i): in_we[a + 1:b + 1] = True
idx_h = np.flatnonzero(ts % 3600 == 0); i_all = idx_h[:-1]; j_all = idx_h[1:]
cum = np.concatenate(([0], np.cumsum(in_we.astype(np.int64))))
ok_h = (ts[j_all] - ts[i_all] == 3600) & (j_all - i_all == 12) & (cum[j_all + 1] - cum[i_all] == 0) & (wd[i_all] <= 4)
r_h = lcl[j_all[ok_h]] - lcl[i_all[ok_h]]
yr_h = np.array([U(t).year for t in ts[i_all[ok_h]]])
PY = {int(y): float(np.var(r_h[yr_h == y], ddof=1)) for y in np.unique(yr_h)}
s2_w = np.array([PY[int(y)] for y in yr_w])

# ρ は「標準化した週末リターン」の分散として書き直せる: u = r_w / sqrt(s2*H)
u = r_w / np.sqrt(s2_w * H)
yrs = np.array(sorted(set(int(v) for v in yr_w if (yr_w == v).sum() >= 20)))
keep = np.isin(yr_w, yrs)
uu = u[keep]; yy = yr_w[keep]
obs = {int(y): float(np.var(uu[yy == y], ddof=1)) for y in yrs}
o_max = max(obs.values()); o_min = min(obs.values()); o_ratio = o_max / o_min
say(f"\n- 標準化 u = r_w / sqrt(σ²_1h·H) の年次分散 ＝ 年次 ρ（n={len(uu)}・{len(yrs)} 年）")
say("- 観測: " + " / ".join(f"{y}:{obs[y]:.4f}" for y in yrs))
say(f"- **観測 max/min = {o_ratio:.1f}×**（max {o_max:.4f} {max(obs,key=obs.get)} / min {o_min:.4f} {min(obs,key=obs.get)}）")

rng = np.random.default_rng(31113)
B = 5000
rat = np.empty(B); sprd = np.empty(B)
lab = yy.copy()
for b in range(B):
    p = rng.permutation(len(uu))
    v = np.array([np.var(uu[p][lab == y], ddof=1) for y in yrs])
    rat[b] = v.max() / v.min(); sprd[b] = float(np.var(np.log(v), ddof=1))
p_rat = float((rat >= o_ratio).mean())
o_sprd = float(np.var(np.log([obs[y] for y in yrs]), ddof=1))
p_sprd = float((sprd >= o_sprd).mean())
say(f"\n## 置換（週末を疑似年にランダム再配分・B={B}・年ごとの本数は保存）")
say(f"- 帰無分布の max/min: 中央値 {np.median(rat):.1f}×・90%点 {np.quantile(rat,.90):.1f}×・99%点 {np.quantile(rat,.99):.1f}×")
say(f"- **観測 {o_ratio:.1f}× の置換 p = {p_rat:.4f}**")
say(f"- 年次 log ρ の分散: 観測 {o_sprd:.3f} vs 帰無 中央値 {np.median(sprd):.3f}・99%点 {np.quantile(sprd,.99):.3f}"
    f" ⇒ **p = {p_sprd:.4f}**")
real_disp = (p_rat < 0.05) or (p_sprd < 0.05)
say(f"- ⇒ **年による ρ の散らばりは {'本物（標本誤差では説明できない）' if real_disp else '標本誤差で説明できる ＝ 自分の A6 は過大主張'}**"
    f"（p_max/min {p_rat:.4f}・p_分散 {p_sprd:.4f}）")
R = dict(obs_by_year=obs, obs_ratio=o_ratio, p_ratio=p_rat, obs_logvar=o_sprd, p_logvar=p_sprd,
         null_ratio_median=float(np.median(rat)), null_ratio_p99=float(np.quantile(rat, .99)),
         real_dispersion=bool(real_disp), n=int(len(uu)))

# どこまでが「2 窓」で説明でき、どこからが年か（IS/OOS の 2 群 vs 17 年）
v_is = float(np.var(uu[yy <= 2018], ddof=1)); v_oos = float(np.var(uu[yy >= 2019], ddof=1))
say(f"\n- 参考: 2 群だけに潰すと ρ_IS {v_is:.4f} / ρ_OOS {v_oos:.4f} = {v_oos/v_is:.2f}×"
    f"（年次の真の散らばり {o_ratio:.0f}× を 2 群で要約すると {o_ratio/(v_oos/v_is):.0f} 倍ぶん潰れる）")
R["rho_IS"] = v_is; R["rho_OOS"] = v_oos

say(f"\n- 実行 {time.time()-t0:.1f}s・既存キャッシュの読みのみ・MT5 非接続・発注なし・書込は AUREL_RESEARCH 配下のみ")
open(os.path.join(DATA, "rf113d_year_permutation_result.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(os.path.join(DATA, "rf113d_year_permutation.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
