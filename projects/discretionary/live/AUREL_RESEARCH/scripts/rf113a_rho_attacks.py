# -*- coding: utf-8 -*-
"""
[rf113a 反証レーン] 2026-12-16
標的 = cycle113 / H113「非取引時間の分散収縮」の ρ（IS 0.017 / OOS 0.048）。
事前固定 = data/rf113_prereg.md（本スクリプトを書く前に保存済み）。
攻撃 A1 検出器の切り詰め / A2 切り口依存 / A3 地平線整合 / A7 先読み / A9 被覆。
既存キャッシュのみ・MT5 非接続・外部通信なし・発注なし。読取のみ。
出力: data/rf113a_rho_attacks_result.md / .json
"""
import os, json, time, collections, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}

say(f"# [rf113a] 反証: ρ への 5 つの攻撃 — {time.strftime('%Y-%m-%d %H:%M')}")
say("事前固定 `data/rf113_prereg.md`（実行前に保存）。標的 `findings/2026-12-16.md` T1/T2/T5。")

z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); op = z["open"].astype(float); hi = z["high"].astype(float)
lo = z["low"].astype(float); cl = z["close"].astype(float); n = len(ts)
lcl = np.log(cl)
wd = ((ts // 86400) + 3) % 7
# (S3) 曜日変換の assert — 供.C 350 を自分にも当てる
for k in (0, n // 3, 2 * n // 3, n - 1):
    assert dt.datetime.fromtimestamp(int(ts[k]), dt.timezone.utc).weekday() == int(wd[k]), "weekday 変換が壊れている"
say(f"\n- キャッシュ {n:,} 本・{dt.datetime.fromtimestamp(ts[0],dt.timezone.utc):%Y-%m-%d}〜"
    f"{dt.datetime.fromtimestamp(ts[-1],dt.timezone.utc):%Y-%m-%d}・(S3) 曜日 assert 4 点 OK")

# ================= 0. c113 の検出器を厳密に再現（再現できなければ以降は無効） =================
chg = np.flatnonzero(np.diff(cl) != 0.0)
run_s = np.concatenate(([0], chg + 1)); run_e = np.concatenate((chg, [n - 1]))
sat12 = np.flatnonzero((wd == 5) & (ts % 86400 == 12 * 3600))
ridx = np.unique(np.searchsorted(run_s, sat12, side="right") - 1)
ridx = ridx[run_e[ridx] + 1 < n]
s_i = run_s[ridx]; e_i = run_e[ridx]
real = hi > lo; real_idx = np.flatnonzero(real)
last_real = real_idx[np.maximum(np.searchsorted(real_idx, e_i, side="right") - 1, 0)]
P_f = cl[last_real]; P_o = op[e_i + 1]
H = (ts[e_i + 1] - ts[last_real]) / 3600.0
r_w = np.log(P_o / P_f)
n_we = len(s_i)

# 平日 1 時間リターン（c113 と同一）
in_we = np.zeros(n, bool)
for a, b in zip(s_i, e_i): in_we[a + 1:b + 1] = True
idx_h = np.flatnonzero(ts % 3600 == 0)
i_all = idx_h[:-1]; j_all = idx_h[1:]
cum = np.concatenate(([0], np.cumsum(in_we.astype(np.int64))))
ok_h = (ts[j_all] - ts[i_all] == 3600) & (j_all - i_all == 12) & (cum[j_all + 1] - cum[i_all] == 0) & (wd[i_all] <= 4)
hi_i = i_all[ok_h]; r_h = lcl[j_all[ok_h]] - lcl[i_all[ok_h]]
yr_h = np.array([dt.datetime.fromtimestamp(int(t), dt.timezone.utc).year for t in ts[hi_i]])
yr_w = np.array([dt.datetime.fromtimestamp(int(t), dt.timezone.utc).year for t in ts[s_i]])
PY = {int(y): float(np.var(r_h[yr_h == y], ddof=1)) for y in np.unique(yr_h)}
s2_w = np.array([PY[int(y)] for y in yr_w])
IS = yr_w <= 2018; OOS = yr_w >= 2019

def rho_of(rr, HH, sel, s2=None):
    s2 = s2_w if s2 is None else s2
    return float(np.var(rr[sel], ddof=1) / (np.mean(s2[sel]) * np.mean(HH[sel])))

rep_is = rho_of(r_w, H, IS); rep_oos = rho_of(r_w, H, OOS)
ok_rep = (abs(rep_is - 0.017) < 0.001) and (abs(rep_oos - 0.048) < 0.001) and n_we == 858
say(f"\n## 0. c113 の再現（これが合わなければ以降の攻撃は無効）")
say(f"- n={n_we}（c113: 858）・ρ_IS {rep_is:.4f}（0.017）・ρ_OOS {rep_oos:.4f}（0.048）"
    f" → **再現 {'OK' if ok_rep else '**失敗＝以降 INCONCLUSIVE**'}**")
R["replication_ok"] = bool(ok_rep); R["rho_is_rep"] = rep_is; R["rho_oos_rep"] = rep_oos

# ================= A9. 被覆 / サバイバーシップ =================
say("\n## A9. 被覆（標本が選ばれていないか）")
d0 = dt.datetime.fromtimestamp(int(ts[0]), dt.timezone.utc).date()
d1 = dt.datetime.fromtimestamp(int(ts[-1]), dt.timezone.utc).date()
n_sat_cal = sum(1 for k in range((d1 - d0).days + 1) if (d0 + dt.timedelta(days=k)).weekday() == 5)
say(f"- 暦上の土曜日 {n_sat_cal} 日 vs 格子内の土曜 12:00 足 {len(sat12)} 本 vs 採用週末 {n_we} 本")
say(f"- → 欠損週末 **{n_sat_cal - n_we} 本**（{'**選択バイアスなし**' if n_sat_cal - n_we <= 2 else '**要注意**'}）")
R["n_sat_calendar"] = n_sat_cal; R["n_weekends"] = int(n_we)

# ================= A1. 検出器の切り詰め（最重要） =================
say("\n## A1. 停止区間検出器の切り詰め（最重要）")
say("c113 の `P_f` は「土曜 12:00 を含む close 同値 run」の値。埋め値が週末中に 1 度でも変われば run が分断され、")
say("`P_f` が**土曜以降の値**になって金曜終値→月曜始値の動きの一部が測定から落ちる（＝ Var(r_w) と ρ を下げる方向）。")
sat00 = (ts[sat12[np.searchsorted(run_s, sat12, side="right") - 1 == np.searchsorted(run_s, sat12, side="right") - 1]] // 86400) * 86400
# 各採用週末に対応する土曜 00:00 UTC を取り直す（run→sat12 の対応）
ri_of_sat = np.searchsorted(run_s, sat12, side="right") - 1
sat_for_run = {}
for sv, rv in zip(sat12, ri_of_sat):
    sat_for_run.setdefault(int(rv), int(sv))
sat_idx = np.array([sat_for_run[int(r_)] for r_ in ridx])
sat_day0 = (ts[sat_idx] // 86400) * 86400                      # その週末の土曜 00:00 UTC
# カレンダー固定 P_f = 土曜 00:00 UTC より前の最後の「実足」(hi>lo) の close
pre_sat = np.searchsorted(ts, sat_day0) - 1                    # 土曜 00:00 直前の足
cal_real = real_idx[np.maximum(np.searchsorted(real_idx, pre_sat, side="right") - 1, 0)]
P_f_cal = cl[cal_real]
H_cal = (ts[e_i + 1] - ts[cal_real]) / 3600.0
r_w_cal = np.log(P_o / P_f_cal)
n_trunc = int((P_f_cal != P_f).sum())
say(f"\n- H（c113）: 平均 {H.mean():.2f} h・中央値 {np.median(H):.1f}・p1 {np.quantile(H,.01):.1f}"
    f"  ／ IS 平均 {H[IS].mean():.2f} ・ OOS 平均 {H[OOS].mean():.2f}")
say(f"- **H < 48 h の週末（＝切り詰められた疑い）: 全 {int((H<48).sum())}/{n_we} = {(H<48).mean()*100:.1f}%"
    f"・IS {int((H[IS]<48).sum())}/{int(IS.sum())} = {(H[IS]<48).mean()*100:.1f}%"
    f"・OOS {int((H[OOS]<48).sum())}/{int(OOS.sum())} = {(H[OOS]<48).mean()*100:.1f}%**")
say(f"- カレンダー固定版（P_f = 土曜 00:00 UTC 直前の最後の実足）: **P_f が c113 と違う週末 {n_trunc} 本"
    f" = {n_trunc/n_we*100:.1f}%**（IS {int((P_f_cal!=P_f)[IS].sum())} / OOS {int((P_f_cal!=P_f)[OOS].sum())}）")
say(f"- H_cal: 平均 {H_cal.mean():.2f} h・中央値 {np.median(H_cal):.1f}・IS {H_cal[IS].mean():.2f} / OOS {H_cal[OOS].mean():.2f}")
# (S1) 自己拘束
s1_ok = abs(len(r_w_cal) - 858) <= 2
say(f"- **(S1) 自己点検**: カレンダー版 n={len(r_w_cal)}（858±2）→ {'OK' if s1_ok else '**自分の検出器が壊れている ⇒ A1 無効**'}")
R["A1_n_trunc"] = n_trunc; R["A1_S1_ok"] = bool(s1_ok)
R["A1_H_lt48"] = dict(all=float((H < 48).mean()), IS=float((H[IS] < 48).mean()), OOS=float((H[OOS] < 48).mean()))

cal_is = rho_of(r_w_cal, H_cal, IS); cal_oos = rho_of(r_w_cal, H_cal, OOS)
say(f"\n| 版 | ρ_IS | ρ_OOS | IS/OOS 比 | Var(r_w) IS | Var(r_w) OOS |")
say(f"|---|---|---|---|---|---|")
say(f"| c113（run 基準） | {rep_is:.4f} | {rep_oos:.4f} | {rep_oos/rep_is:.2f}× | {np.var(r_w[IS],ddof=1):.3e} | {np.var(r_w[OOS],ddof=1):.3e} |")
say(f"| A1 カレンダー固定 | **{cal_is:.4f}** | **{cal_oos:.4f}** | **{cal_oos/cal_is:.2f}×** | {np.var(r_w_cal[IS],ddof=1):.3e} | {np.var(r_w_cal[OOS],ddof=1):.3e} |")
a1_i = cal_is / rep_is >= 1.5
a1_ii = (cal_oos / cal_is) < 1.5
say(f"\n- **BROKEN 判定 (i) ρ_IS が 1.5× 以上上がる**: {cal_is/rep_is:.2f}× → {'**当たり**' if a1_i else '外れ'}")
say(f"- **BROKEN 判定 (ii) IS/OOS 比が 1.5× 未満**: {cal_oos/cal_is:.2f}× → {'**当たり ⇒ T2 BROKEN**' if a1_ii else '外れ（条項 (c) は依然発火）'}")
R["A1_rho_cal"] = dict(IS=cal_is, OOS=cal_oos, ratio=cal_oos / cal_is)
R["A1_broken_i"] = bool(a1_i); R["A1_broken_ii"] = bool(a1_ii)

# ================= A2. 切り口依存（ギャップだけが週末ではない） =================
say("\n## A2. 切り口依存（保有者は再開ティックで降りない）")
rows2 = {}
for k in (0, 1, 2, 4):
    jj = e_i + 1 + 12 * k
    good = jj < n
    rk = np.log(cl[np.minimum(jj, n - 1)]) - np.log(P_f)
    rk = np.where(good, rk, np.nan)
    Hk = H + k
    out = {}
    for nm, sel in (("IS", IS), ("OOS", OOS)):
        m = sel & good & ~np.isnan(rk)
        out[nm] = float(np.var(rk[m], ddof=1) / (np.mean(s2_w[m]) * np.mean(Hk[m])))
    rows2[k] = out
    say(f"- 再開 +{k} 取引時間まで測る: ρ_IS **{out['IS']:.4f}** / ρ_OOS **{out['OOS']:.4f}**"
        f"（Var 比 vs k=0: IS {np.nanvar(rk[IS],ddof=1)/np.var(r_w[IS],ddof=1):.2f}×・OOS {np.nanvar(rk[OOS],ddof=1)/np.var(r_w[OOS],ddof=1):.2f}×）")
r4_is = rows2[4]["IS"] / rows2[0]["IS"]; r4_oos = rows2[4]["OOS"] / rows2[0]["OOS"]
a2_rho = (r4_is >= 3.0) or (r4_oos >= 3.0)
say(f"- **BROKEN 判定 ρ_4 ≥ 3×ρ_0**: IS {r4_is:.2f}× / OOS {r4_oos:.2f}× → {'**当たり**' if a2_rho else '外れ'}")

# λ: 再開直後 1 時間の分散 vs 同じ時計時刻の平日 1 時間
op_hour = (ts[e_i + 1] % 86400) // 3600
mode_h = collections.Counter(op_hour.tolist()).most_common(1)[0][0]
r_reopen = np.log(cl[np.minimum(e_i + 1 + 11, n - 1)]) - np.log(op[e_i + 1])   # 再開足の open → 1 時間後の close
h_of_h = (ts[hi_i] % 86400) // 3600
same_clock = (h_of_h == mode_h)
lam = float(np.var(r_reopen, ddof=1) / np.var(r_h[same_clock], ddof=1))
lam_is = float(np.var(r_reopen[IS], ddof=1) / np.var(r_h[same_clock & (yr_h <= 2018)], ddof=1))
lam_oos = float(np.var(r_reopen[OOS], ddof=1) / np.var(r_h[same_clock & (yr_h >= 2019)], ddof=1))
say(f"- 再開直後 1 時間（最頻再開時 {mode_h}:00 UTC）の分散 / 同じ時計時刻の平日 1 時間の分散 ＝ "
    f"**λ = {lam:.2f}×**（IS {lam_is:.2f}× / OOS {lam_oos:.2f}×・平日 n={int(same_clock.sum()):,}）")
say(f"- 参考: 再開 1 時間の分散 / 週末 gap の分散 = {np.var(r_reopen,ddof=1)/np.var(r_w,ddof=1):.2f}×")
a2_lam = lam >= 2.0
say(f"- **BROKEN 判定 λ ≥ 2.0**: {lam:.2f} → {'**当たり ⇒ 見出しの言い換えが必要**' if a2_lam else '外れ'}")
R["A2_rho_by_k"] = rows2; R["A2_lambda"] = dict(all=lam, IS=lam_is, OOS=lam_oos, mode_hour=int(mode_h))
R["A2_broken_rho"] = bool(a2_rho); R["A2_broken_lambda"] = bool(a2_lam)

# ================= A3. 地平線整合（分母の iid 仮定） =================
say("\n## A3. 地平線整合（分母 σ²_1h × H は 1 時間リターンの iid を仮定している）")
# 平日の連続する有効 1 時間リターンの run を作り、非重複 49 本ブロックで合計
tstart = ts[hi_i]
brk = np.flatnonzero(np.diff(tstart) != 3600)
run_b = np.concatenate(([0], brk + 1)); run_t = np.concatenate((brk, [len(tstart) - 1]))
K = 49
blk_r = []; blk_t = []
for a, b in zip(run_b, run_t):
    m = b - a + 1
    for q in range(m // K):
        lo_ = a + q * K; hi_ = lo_ + K
        blk_r.append(float(r_h[lo_:hi_].sum())); blk_t.append(int(tstart[lo_]))
blk_r = np.array(blk_r); blk_t = np.array(blk_t)
yr_b = np.array([dt.datetime.fromtimestamp(int(t), dt.timezone.utc).year for t in blk_t])
s2_ok = len(blk_r) >= 1500
say(f"- 平日・非重複 {K} 取引時間リターン n = **{len(blk_r):,}**（(S2) 1500 以上を要求 → {'OK' if s2_ok else '**INCONCLUSIVE**'}）")
R["A3_n_blocks"] = int(len(blk_r)); R["A3_S2_ok"] = bool(s2_ok)
rows3 = {}
for nm, selb, selw in (("IS", yr_b <= 2018, IS), ("OOS", yr_b >= 2019, OOS)):
    v49 = float(np.var(blk_r[selb], ddof=1))
    s2m = float(np.mean([PY[int(y)] for y in yr_b[selb]]))
    vr = v49 / (K * s2m)
    rho_m = float(np.var(r_w[selw], ddof=1) / v49)
    rows3[nm] = dict(var49=v49, VR=vr, rho_matched=rho_m, n=int(selb.sum()))
    say(f"- {nm}: Var(平日{K}h) = {v49:.3e}・**VR({K}) = {vr:.3f}**（iid なら 1.0）"
        f" ⇒ **地平線整合 ρ' = {rho_m:.4f}**（c113 の ρ = {rep_is if nm=='IS' else rep_oos:.4f}）")
a3_broken = any(v["rho_matched"] >= 0.5 for v in rows3.values())
vr_small = any(v["VR"] <= 0.5 for v in rows3.values())
say(f"- **BROKEN 判定 ρ' ≥ 0.5**: IS {rows3['IS']['rho_matched']:.4f} / OOS {rows3['OOS']['rho_matched']:.4f}"
    f" → {'**当たり ⇒ P1 BROKEN**' if a3_broken else '外れ（P1 の方向は保つ）'}")
say(f"- **判定 VR ≤ 0.5（収縮の半分はスケーリングの非線形）**: {'**当たり**' if vr_small else '外れ'}")
R["A3"] = rows3; R["A3_broken"] = bool(a3_broken); R["A3_VR_small"] = bool(vr_small)

# ================= A7. 先読み（分母がその年の全体＝未来を含む） =================
say("\n## A7. 先読み（σ²_1h は「その年」全体＝週末より後の情報を含む）")
cums = np.concatenate(([0.0], np.cumsum(r_h ** 2))); cumn = np.arange(len(r_h) + 1)
s2_tr = np.empty(n_we); n_tr = np.empty(n_we)
for k in range(n_we):
    t_end = ts[last_real[k]]; t_beg = t_end - 20 * 86400
    a = np.searchsorted(tstart, t_beg); b = np.searchsorted(tstart, t_end)
    n_tr[k] = b - a
    s2_tr[k] = (cums[b] - cums[a]) / max(1, b - a) if b > a else np.nan   # 平均ゼロ近似の 2 次モーメント
good_tr = np.isfinite(s2_tr) & (n_tr >= 100)
say(f"- 直近 20 日の平日 1 時間リターンのみ（金曜終値より**厳密に前**）で σ² を推定・有効 {int(good_tr.sum())}/{n_we} 週末"
    f"（1 週末あたり平均 {n_tr[good_tr].mean():.0f} 本）")
rows7 = {}
for nm, sel in (("IS", IS), ("OOS", OOS)):
    m = sel & good_tr
    rr = float(np.var(r_w[m], ddof=1) / (np.mean(s2_tr[m]) * np.mean(H[m])))
    base = rho_of(r_w, H, m)
    rows7[nm] = dict(rho_trailing=rr, rho_annual_samesample=base, ratio=rr / base, n=int(m.sum()))
    say(f"- {nm}: trailing ρ = **{rr:.4f}** vs 同一標本の年次 ρ {base:.4f} ＝ **{rr/base:.2f}×**")
a7 = any(v["ratio"] >= 1.5 or v["ratio"] <= 1 / 1.5 for v in rows7.values())
say(f"- **BROKEN 判定 1.5× 以上動く**: {'**当たり ⇒ 見出し数値は先読み依存**' if a7 else '外れ（先読みの影響は小）'}")
R["A7"] = rows7; R["A7_broken"] = bool(a7)

# ================= A6 前半. 年次 ρ（レジーム部分集合） =================
say("\n## A6a. 年次 ρ（「2〜11%」という帯域は正しいか）")
yrs = sorted(set(int(y) for y in yr_w))
ry = {}
for y in yrs:
    m = yr_w == y
    if m.sum() < 20: continue
    ry[y] = rho_of(r_w, H, m)
say("- " + " / ".join(f"{y}:{v:.3f}" for y, v in ry.items()))
vmax = max(ry.values()); vmin = min(ry.values())
ymax = [k for k, v in ry.items() if v == vmax][0]; ymin = [k for k, v in ry.items() if v == vmin][0]
say(f"- **年次 ρ: max {vmax:.3f}（{ymax}）/ min {vmin:.3f}（{ymin}）＝ {vmax/vmin:.1f}×**"
    f"・中央値 {np.median(list(ry.values())):.3f}")
a6_ge05 = vmax >= 0.5; a6_spread = (vmax / vmin) >= 5.0
say(f"- **BROKEN 判定 どれかの年で ρ ≥ 0.5**: {'**当たり**' if a6_ge05 else '外れ'}")
say(f"- **BROKEN 判定 年次 max/min ≥ 5×**: {vmax/vmin:.1f}× → {'**当たり ⇒ 「2〜11%」は過小な帯域**' if a6_spread else '外れ'}")
R["A6_rho_by_year"] = ry; R["A6_broken_ge05"] = bool(a6_ge05); R["A6_broken_spread"] = bool(a6_spread)

# GVZ 3 分位
gv = {}
try:
    with open(os.path.join(DATA, "macro", "GVZCLS.csv"), "r", encoding="utf-8") as f:
        next(f)
        for line in f:
            p = line.strip().split(",")
            if len(p) >= 2 and p[1] not in ("", "."):
                gv[p[0]] = float(p[1])
except Exception as e:
    say(f"- GVZ 読込不可: {e}")
if gv:
    gkeys = sorted(gv); gts = np.array([int(dt.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp()) for d in gkeys])
    gval = np.array([gv[d] for d in gkeys])
    pos = np.searchsorted(gts, ts[last_real]) - 1       # 金曜以前の最後の GVZ（先読みなし）
    okg = pos >= 0
    gw = np.where(okg, gval[np.maximum(pos, 0)], np.nan)
    q1, q2 = np.nanquantile(gw, [1 / 3, 2 / 3])
    say(f"\n## A6b. GVZ（金 VIX・金曜以前の最後の値＝先読みなし）3 分位での ρ  しきい {q1:.1f} / {q2:.1f}")
    terc = {}
    for nm, m in (("低ボラ", gw <= q1), ("中", (gw > q1) & (gw <= q2)), ("高ボラ", gw > q2)):
        m = m & okg
        terc[nm] = dict(rho=rho_of(r_w, H, m), n=int(m.sum()), gvz=float(np.nanmean(gw[m])))
        say(f"- {nm}（GVZ 平均 {terc[nm]['gvz']:.1f}・n={terc[nm]['n']}）: **ρ = {terc[nm]['rho']:.4f}**")
    a6g = any(v["rho"] >= 0.5 for v in terc.values())
    say(f"- **BROKEN 判定 どれかの分位で ρ ≥ 0.5**: {'**当たり**' if a6g else '外れ'}")
    R["A6_gvz_tercile"] = terc; R["A6_broken_gvz"] = bool(a6g)

# ================= A5 前半 / T5. 「1 日レンジを超えた週末 gap は 1 本も無い」 =================
say("\n## T5. 「16 年で 1 日レンジを超えた週末 gap は 1 本も無い（max 0.923×）」の対照")
day = ts // 86400
uday, first = np.unique(day, return_index=True)
dhi = np.maximum.reduceat(hi, first); dlo = np.minimum.reduceat(lo, first)
drange = dhi - dlo; dwd = (uday + 3) % 7; trad = (dwd <= 4) & (drange > 0)
dpos = np.searchsorted(uday, day[last_real])
mr = np.empty(n_we)
for k, p in enumerate(dpos):
    w = [drange[q] for q in range(max(0, p - 7), p + 1) if trad[q]][-5:]
    mr[k] = np.mean(w) if w else np.nan
gap_ratio = np.abs(P_o - P_f) / mr
# 対照: 平日の同じ長さ(49 取引時間)の窓の |リターン| を、同じ正規化で測る
blk_px0 = np.exp(np.log(cl[hi_i[0]]) * 0)  # dummy
bi = []
for a, b in zip(run_b, run_t):
    m = b - a + 1
    for q in range(m // K):
        bi.append(hi_i[a + q * K])
bi = np.array(bi)
bgap = np.abs(np.exp(np.log(cl[bi]) + blk_r) - cl[bi])        # 49h 窓の |価格変化| USD
bpos = np.searchsorted(uday, day[bi])
bmr = np.empty(len(bi))
for k, p in enumerate(bpos):
    w = [drange[q] for q in range(max(0, p - 7), p + 1) if trad[q]][-5:]
    bmr[k] = np.mean(w) if w else np.nan
bratio = bgap / bmr
say(f"- 週末 gap/平均日中レンジ: median {np.nanmedian(gap_ratio):.3f}・p99 {np.nanquantile(gap_ratio,.99):.3f}・max {np.nanmax(gap_ratio):.3f}")
say(f"- **対照＝平日 {K} 取引時間窓**（n={len(bratio):,}）: median **{np.nanmedian(bratio):.3f}**"
    f"・p99 {np.nanquantile(bratio,.99):.3f}・max **{np.nanmax(bratio):.3f}**"
    f"・1.0 を超える窓 **{int(np.nansum(bratio>1.0))} 本 = {np.nanmean(bratio>1.0)*100:.1f}%**")
say(f"- ⇒ 「1 日レンジを超えない」は**週末の性質か、49 時間窓一般の性質か**: 倍率 median {np.nanmedian(bratio)/np.nanmedian(gap_ratio):.2f}×")
R["T5"] = dict(we_median=float(np.nanmedian(gap_ratio)), we_max=float(np.nanmax(gap_ratio)),
               wd_median=float(np.nanmedian(bratio)), wd_max=float(np.nanmax(bratio)),
               wd_gt1_frac=float(np.nanmean(bratio > 1.0)), n_wd=int(len(bratio)))

say(f"\n- 実行 {time.time()-t0:.1f}s・既存キャッシュの読みのみ・MT5 非接続・新規 scan なし・発注なし")
open(os.path.join(DATA, "rf113a_rho_attacks_result.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(os.path.join(DATA, "rf113a_rho_attacks.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
np.savez_compressed(os.path.join(DATA, "rf113_blocks.npz"), blk_r=blk_r, blk_t=blk_t,
                    r_w=r_w, r_w_cal=r_w_cal, H=H, yr_w=yr_w, P_f=P_f)
