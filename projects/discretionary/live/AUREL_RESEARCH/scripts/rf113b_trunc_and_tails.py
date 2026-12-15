# -*- coding: utf-8 -*-
"""
[rf113b 反証レーン] 2026-12-16
rf113a で事前固定どおり発火した「H<48h が IS 32.1% / OOS 0.0%」の正体を特定し（A1'・事後と明記）、
さらに A4 裾のプラセボ / A5 尖度の不確実性 / A8 多重検定 / 条項(b) の窓別再検査を行う。
事前固定 = data/rf113_prereg.md。既存キャッシュのみ・読取のみ・発注なし。
出力: data/rf113b_trunc_and_tails_result.md / .json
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

say(f"# [rf113b] 反証: 切り詰めの正体 と 裾の対照 — {time.strftime('%Y-%m-%d %H:%M')}")

z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); op = z["open"].astype(float); hi = z["high"].astype(float)
lo = z["low"].astype(float); cl = z["close"].astype(float); n = len(ts); lcl = np.log(cl)
wd = ((ts // 86400) + 3) % 7
assert U(ts[0]).weekday() == int(wd[0])

chg = np.flatnonzero(np.diff(cl) != 0.0)
run_s = np.concatenate(([0], chg + 1)); run_e = np.concatenate((chg, [n - 1]))
sat12 = np.flatnonzero((wd == 5) & (ts % 86400 == 12 * 3600))
ri_raw = np.searchsorted(run_s, sat12, side="right") - 1
ridx = np.unique(ri_raw)
ridx = ridx[run_e[ridx] + 1 < n]
s_i = run_s[ridx]; e_i = run_e[ridx]
real = hi > lo; real_idx = np.flatnonzero(real)
last_real = real_idx[np.maximum(np.searchsorted(real_idx, e_i, side="right") - 1, 0)]
P_f = cl[last_real]; P_o = op[e_i + 1]; P_oc = cl[e_i + 1]
H = (ts[e_i + 1] - ts[last_real]) / 3600.0
r_w = np.log(P_o / P_f); r_wc = np.log(P_oc / P_f)
n_we = len(s_i)
sat_for_run = {}
for sv, rv in zip(sat12, ri_raw): sat_for_run.setdefault(int(rv), int(sv))
sat_idx = np.array([sat_for_run[int(r_)] for r_ in ridx])
sat_day0 = (ts[sat_idx] // 86400) * 86400

yr_w = np.array([U(t).year for t in ts[s_i]])
IS = yr_w <= 2018; OOS = yr_w >= 2019

in_we = np.zeros(n, bool)
for a, b in zip(s_i, e_i): in_we[a + 1:b + 1] = True
idx_h = np.flatnonzero(ts % 3600 == 0); i_all = idx_h[:-1]; j_all = idx_h[1:]
cum = np.concatenate(([0], np.cumsum(in_we.astype(np.int64))))
ok_h = (ts[j_all] - ts[i_all] == 3600) & (j_all - i_all == 12) & (cum[j_all + 1] - cum[i_all] == 0) & (wd[i_all] <= 4)
hi_i = i_all[ok_h]; r_h = lcl[j_all[ok_h]] - lcl[i_all[ok_h]]
yr_h = np.array([U(t).year for t in ts[hi_i]])
PY = {int(y): float(np.var(r_h[yr_h == y], ddof=1)) for y in np.unique(yr_h)}
s2_w = np.array([PY[int(y)] for y in yr_w])
def rho_of(rr, HH, sel): return float(np.var(rr[sel], ddof=1) / (np.mean(s2_w[sel]) * np.mean(HH[sel])))

# ===================== B1. 切り詰めの正体（事前固定 A1 の診断が発火した箇所） =====================
say("\n## B1. 「H<48h が IS 32.1% / OOS 0.0%」の正体")
short = H < 48
say(f"- 短 H 週末 {int(short.sum())} 本の内訳")
cnt_y = collections.Counter(yr_w[short].tolist())
say("  年別: " + " / ".join(f"{y}:{cnt_y[y]}" for y in sorted(cnt_y)))
re_bar = e_i + 1
say(f"  再開足とされた足の 曜日 {dict(collections.Counter(wd[re_bar][short].tolist()))}（0=月..5=土,6=日）"
    f"・UTC 時 最頻 {collections.Counter(((ts[re_bar][short]%86400)//3600).tolist()).most_common(3)}")
say(f"  正常 H 週末の 曜日 {dict(collections.Counter(wd[re_bar][~short].tolist()))}"
    f"・UTC 時 最頻 {collections.Counter(((ts[re_bar][~short]%86400)//3600).tolist()).most_common(3)}")
say(f"  その足は実足(hi>lo)か: 短H {int(real[re_bar][short].sum())}/{int(short.sum())}"
    f"・正常 {int(real[re_bar][~short].sum())}/{int((~short).sum())}")
for k in np.flatnonzero(short)[:5]:
    say(f"  例: 金曜終値 {U(ts[last_real[k]]):%Y-%m-%d %H:%M} ({P_f[k]:.2f}) → 「再開」{U(ts[re_bar[k]]):%Y-%m-%d %H:%M}"
        f" ({P_o[k]:.2f})・H={H[k]:.1f}h・gap {P_o[k]-P_f[k]:+.2f} USD")
R["B1_short_by_year"] = {int(k): int(v) for k, v in cnt_y.items()}

# A1' 正しい端の固定: P_o = 「日曜 21:00 UTC を含む run」の終端 +1
say("\n### A1'（事後・明記）: 正しい端を固定する — P_o = 日曜 21:00 UTC を含む同値 run の終端 +1")
sun21 = sat_day0 + 86400 + 21 * 3600
pos = np.searchsorted(ts, sun21)
pos = np.minimum(pos, n - 1)
rr_ = np.searchsorted(run_s, pos, side="right") - 1
fix_idx = run_e[rr_] + 1
ok_fix = fix_idx < n
fix_idx = np.minimum(fix_idx, n - 1)
P_o_fix = op[fix_idx]; H_fix = (ts[fix_idx] - ts[last_real]) / 3600.0
r_w_fix = np.log(P_o_fix / P_f)
say(f"- (S1) n = {int(ok_fix.sum())}（858±2 を要求）→ {'OK' if abs(int(ok_fix.sum())-858)<=2 else '**無効**'}")
say(f"- H_fix 中央値 {np.median(H_fix):.1f}h・平均 {H_fix.mean():.2f}・**H_fix<48h = {int((H_fix<48).sum())} 本**"
    f"（IS {int((H_fix[IS]<48).sum())} / OOS {int((H_fix[OOS]<48).sum())}）")
say(f"- 再開足の曜日 {dict(collections.Counter(wd[fix_idx].tolist()))}・UTC 時 最頻 "
    f"{collections.Counter(((ts[fix_idx]%86400)//3600).tolist()).most_common(3)}")
say(f"- P_o が c113 と違う週末 **{int((P_o_fix!=P_o).sum())} 本**（IS {int((P_o_fix!=P_o)[IS].sum())} / OOS {int((P_o_fix!=P_o)[OOS].sum())}）")
f_is = rho_of(r_w_fix, H_fix, IS); f_oos = rho_of(r_w_fix, H_fix, OOS)
b_is = rho_of(r_w, H, IS); b_oos = rho_of(r_w, H, OOS)
say(f"\n| 版 | ρ_IS | ρ_OOS | OOS/IS 比 | Var(r_w) IS |")
say(f"|---|---|---|---|---|")
say(f"| c113 | {b_is:.4f} | {b_oos:.4f} | {b_oos/b_is:.2f}× | {np.var(r_w[IS],ddof=1):.3e} |")
say(f"| A1' 端を固定 | **{f_is:.4f}** | **{f_oos:.4f}** | **{f_oos/f_is:.2f}×** | {np.var(r_w_fix[IS],ddof=1):.3e} |")
say(f"- Var(r_w) IS が {np.var(r_w_fix[IS],ddof=1)/np.var(r_w[IS],ddof=1):.2f}× に増える"
    f"（OOS は {np.var(r_w_fix[OOS],ddof=1)/np.var(r_w[OOS],ddof=1):.2f}×）")
a1p_i = f_is / b_is >= 1.5
a1p_ii = (f_oos / f_is) < 1.5
say(f"- **事前固定 A1 の閾値 (i) ρ_IS 1.5× 以上**: {f_is/b_is:.2f}× → {'**当たり**' if a1p_i else '外れ'}")
say(f"- **事前固定 A1 の閾値 (ii) IS/OOS 比 < 1.5×**: {f_oos/f_is:.2f}× → "
    f"{'**当たり ⇒ T2（条項(c) の非定常）は測定由来 ＝ BROKEN**' if a1p_ii else '外れ（T2 は残る）'}")
R["A1p"] = dict(rho_is=f_is, rho_oos=f_oos, ratio=f_oos / f_is, base_ratio=b_oos / b_is,
                var_is_mult=float(np.var(r_w_fix[IS], ddof=1) / np.var(r_w[IS], ddof=1)),
                n_po_diff=int((P_o_fix != P_o).sum()), broken_i=bool(a1p_i), broken_ii=bool(a1p_ii))

# ===================== B2. c113 自身の条項 (b) を窓別に再検査 =====================
say("\n## B2. c113 の自己拘束 条項 (b) を窓別に（c113 は pooled でしか見ていない）")
say("条項 (b) = 「open 版と close 版で Var(r_w) が 1.30× 以上ずれたら全結論を INCONCLUSIVE に格下げ」")
rows_b = {}
for nm, sel in (("pooled", np.ones(n_we, bool)), ("IS", IS), ("OOS", OOS)):
    vo = float(np.var(r_w[sel], ddof=1)); vc = float(np.var(r_wc[sel], ddof=1))
    rt = max(vo, vc) / min(vo, vc)
    rows_b[nm] = dict(var_open=vo, var_close=vc, ratio=rt, fires=bool(rt >= 1.30))
    say(f"- {nm:<6}: open {vo:.3e} / close {vc:.3e} = **{rt:.3f}×** → {'**条項(b) 発火**' if rt>=1.30 else 'OK'}")
b2 = rows_b["IS"]["fires"] or rows_b["OOS"]["fires"]
say(f"- ⇒ pooled では {rows_b['pooled']['ratio']:.3f}× で通るが、**IS 単独では {rows_b['IS']['ratio']:.3f}×**。"
    f"{'**窓別に当てれば c113 は自分の条項 (b) で INCONCLUSIVE に落ちていた**' if b2 else ''}")
R["B2_cond_b"] = rows_b; R["B2_fires"] = bool(b2)

# ===================== A4/A5. 裾の対照（プラセボ）と尖度の不確実性 =====================
say("\n## A4. 裾のプラセボ（c113 の対照は正規分布＝藁人形。正しい対照は同じ長さの平日窓）")
K = 49
tstart = ts[hi_i]
brk = np.flatnonzero(np.diff(tstart) != 3600)
run_b = np.concatenate(([0], brk + 1)); run_t = np.concatenate((brk, [len(tstart) - 1]))
blk_r = []; blk_t = []
for a, b in zip(run_b, run_t):
    m = b - a + 1
    for q in range(m // K):
        lo_ = a + q * K
        blk_r.append(float(r_h[lo_:lo_ + K].sum())); blk_t.append(int(tstart[lo_]))
blk_r = np.array(blk_r); blk_t = np.array(blk_t)
yr_b = np.array([U(t).year for t in blk_t])

def tailstats(x):
    x = np.asarray(x, float); m = x.mean(); sd = x.std(ddof=1); zz = np.abs(x - m) / sd
    k = float(((x - m) ** 4).mean() / sd ** 4 - 3.0)
    thr = np.quantile(np.abs(x - m), 0.99)
    y = x[np.abs(x - m) <= thr]
    share = float(1 - np.var(y, ddof=1) / np.var(x, ddof=1))
    return dict(n=len(x), sd=float(sd), exkurt=k, z3=float((zz > 3).mean()), zmax=float(zz.max()), top1=share)

rng = np.random.default_rng(113113)
def boot_kurt(x, B=5000):
    x = np.asarray(x, float); out = np.empty(B)
    for b in range(B):
        s = x[rng.integers(0, len(x), len(x))]
        m = s.mean(); sd = s.std(ddof=1)
        out[b] = ((s - m) ** 4).mean() / sd ** 4 - 3.0
    return float(np.quantile(out, .05)), float(np.quantile(out, .95))

say(f"\n| 標本 | n | 超過尖度 | 90% boot CI | CI 幅 | \\|z\\|>3 率 | \\|z\\|max | 上位1%の分散寄与 |")
say("|---|---|---|---|---|---|---|---|")
rows45 = {}
for nm, x in (("週末 gap IS", r_w[IS]), ("週末 gap OOS", r_w[OOS]),
              ("対照 平日49h IS", blk_r[yr_b <= 2018]), ("対照 平日49h OOS", blk_r[yr_b >= 2019])):
    s = tailstats(x); ci = boot_kurt(x)
    s["ci"] = ci; s["ci_width"] = ci[1] - ci[0]; rows45[nm] = s
    say(f"| {nm} | {s['n']} | **{s['exkurt']:+.2f}** | [{ci[0]:+.1f}, {ci[1]:+.1f}] | **{ci[1]-ci[0]:.1f}** | "
        f"{s['z3']*100:.2f}% | {s['zmax']:.1f}σ | **{s['top1']*100:.1f}%** |")

wd_is = rows45["対照 平日49h IS"]["exkurt"]; wd_oos = rows45["対照 平日49h OOS"]["exkurt"]
in_ci_is = rows45["週末 gap IS"]["ci"][0] <= wd_is <= rows45["週末 gap IS"]["ci"][1]
in_ci_oos = rows45["週末 gap OOS"]["ci"][0] <= wd_oos <= rows45["週末 gap OOS"]["ci"][1]
top_in = all(0.30 <= rows45[k]["top1"] <= 0.50 for k in ("対照 平日49h IS", "対照 平日49h OOS"))
say(f"\n- **A4 BROKEN 判定 (1) 平日 49h の尖度が週末の 90% CI に入る**: IS {in_ci_is} / OOS {in_ci_oos}"
    f" → {'**当たり**' if (in_ci_is or in_ci_oos) else '外れ（週末の裾は平日 49h より厚い＝週末固有）'}")
say(f"- **A4 BROKEN 判定 (2) 平日 49h の上位1%寄与が 30〜50%**: "
    f"IS {rows45['対照 平日49h IS']['top1']*100:.1f}% / OOS {rows45['対照 平日49h OOS']['top1']*100:.1f}%"
    f" → {'**当たり ⇒ T4 は週末の性質ではない**' if top_in else '外れ'}")
R["A4"] = {k: {kk: vv for kk, vv in v.items()} for k, v in rows45.items()}
R["A4_broken_kurt"] = bool(in_ci_is or in_ci_oos); R["A4_broken_top1"] = bool(top_in)

say("\n## A5. 尖度「+19.70 / +19.55 の一致＝不変量」は主張できるか")
for nm in ("週末 gap IS", "週末 gap OOS"):
    s = rows45[nm]; x = r_w[IS] if "IS" in nm else r_w[OOS]
    m = x.mean(); zz = np.abs(x - m) / x.std(ddof=1)
    j = np.argmax(zz); y = np.delete(x, j)
    k1 = float(((y - y.mean()) ** 4).mean() / y.std(ddof=1) ** 4 - 3.0)
    say(f"- {nm}: 尖度 {s['exkurt']:+.2f}・**90% CI 幅 {s['ci_width']:.1f}**（閾値 10）"
        f"・**最大|z| 1 本除去で {k1:+.2f}（{(k1-s['exkurt'])/s['exkurt']*100:+.1f}%）**（閾値 ±25%）")
    R[f"A5_jack_{nm}"] = dict(full=s["exkurt"], drop1=k1, pct=float((k1 - s["exkurt"]) / s["exkurt"] * 100),
                              ci_width=s["ci_width"])
a5_ci = any(rows45[k]["ci_width"] >= 10 for k in ("週末 gap IS", "週末 gap OOS"))
a5_jk = any(abs(R[f"A5_jack_{k}"]["pct"]) >= 25 for k in ("週末 gap IS", "週末 gap OOS"))
# 2 窓の差が偶然で説明できるか: 差の bootstrap
d_boot = []
for b in range(3000):
    a = r_w[IS][rng.integers(0, int(IS.sum()), int(IS.sum()))]
    c = r_w[OOS][rng.integers(0, int(OOS.sum()), int(OOS.sum()))]
    ka = ((a - a.mean()) ** 4).mean() / a.std(ddof=1) ** 4 - 3.0
    kc = ((c - c.mean()) ** 4).mean() / c.std(ddof=1) ** 4 - 3.0
    d_boot.append(ka - kc)
d_boot = np.array(d_boot)
say(f"- **2 窓の尖度差 (IS−OOS) = {rows45['週末 gap IS']['exkurt']-rows45['週末 gap OOS']['exkurt']:+.2f}"
    f"・その 90% bootstrap CI [{np.quantile(d_boot,.05):+.1f}, {np.quantile(d_boot,.95):+.1f}]**"
    f" ⇒ 差 0 は CI の内側 ＝ **一致は「不変量」の証拠にならない（識別力が無い）**")
say(f"- **A5 BROKEN 判定 CI 幅 ≥ 10**: {'**当たり**' if a5_ci else '外れ'}"
    f" ／ **1 本除去で ±25% 以上**: {'**当たり**' if a5_jk else '外れ'}")
R["A5_broken_ci"] = bool(a5_ci); R["A5_broken_jack"] = bool(a5_jk)
R["A5_kurt_diff_ci"] = [float(np.quantile(d_boot, .05)), float(np.quantile(d_boot, .95))]

# ===================== A8. 多重検定 =====================
say("\n## A8. 多重検定（c113 が報告した p 値一式）")
fam = [("P3 IS 週末drift差", 2.28), ("P3 OOS 週末drift差", -3.57), ("P4 IS corr r_friday", 0.46),
       ("P4 IS corr r_prev_week", -0.09), ("P4 OOS corr r_friday", 0.46), ("P4 OOS corr r_prev_week", -1.48)]
from math import erfc, sqrt
ps = [(nm, float(erfc(abs(t) / sqrt(2)))) for nm, t in fam]
srt = sorted(range(len(ps)), key=lambda q: ps[q][1])
mm = len(ps); holm_thr = {}; bh_thr = {}
for rank, q in enumerate(srt):
    holm_thr[q] = 0.05 / (mm - rank); bh_thr[q] = 0.05 * (rank + 1) / mm
say("| 検定 | t | p | Holm しきい | Holm | BH しきい | BH |")
say("|---|---|---|---|---|---|---|")
holm_sig = {}
run_ok = True
for rank, q in enumerate(srt):
    nm, p = ps[q]
    sig_h = run_ok and (p < holm_thr[q])
    if not sig_h: run_ok = False
    holm_sig[nm] = sig_h
    say(f"| {nm} | {fam[q][1]:+.2f} | {p:.4f} | {holm_thr[q]:.4f} | {'**有意**' if sig_h else '非有意'} "
        f"| {bh_thr[q]:.4f} | {'有意' if p < bh_thr[q] else '非有意'} |")
a8 = not (holm_sig.get("P3 IS 週末drift差", False))
say(f"- **A8 BROKEN 判定 P3 の『有意差』が Holm 後に消える**: IS {'**消える ⇒ 当たり**' if a8 else '残る'}"
    f"／OOS {'消える' if not holm_sig.get('P3 OOS 週末drift差', False) else '**残る**'}")
R["A8_holm"] = {k: bool(v) for k, v in holm_sig.items()}; R["A8_broken"] = bool(a8)

say(f"\n- 実行 {time.time()-t0:.1f}s・既存キャッシュの読みのみ・MT5 非接続・発注なし・書込は AUREL_RESEARCH 配下のみ")
open(os.path.join(DATA, "rf113b_trunc_and_tails_result.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(os.path.join(DATA, "rf113b_trunc_and_tails.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
