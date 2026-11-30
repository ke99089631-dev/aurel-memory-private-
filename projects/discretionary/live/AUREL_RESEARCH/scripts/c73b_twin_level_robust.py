# -*- coding: utf-8 -*-
"""
[研究レーン cycle73b 2026-12-01] c73 の在 −0.99 pp (t −2.89) を自分で壊しにいく（同サイクル内・補遺 C）

c73 の主セルは事前固定 FAIL（null）だが、在 2010-20 だけ Δx −0.99 pp (t −2.89)・b 10 分位 FE で
−1.26 (t −3.67) が出た。外は +0.19 (t +0.42・MDE 1.24)＝㊶ 型の疑い。
同サイクル内でコードで壊す（憲章 補遺 C）。全部 c73 と同じ双子・同じ simulate・seed。

== 事前固定（走る前） ==
R1 TIME 除外の非対称: near 群の TIME 率は far より低い（在 4.0% vs 6.6%）＝決着条件づけの選択。
   → x_all = 1{TP} − q を**全双子（TIME を非 TP として数える）**で再計算。符号が消えれば決着選択の産物。
R2 δ ラダー（refute_c72 の C2 を「率」でなく「効果」に適用）: δ = 0.25／0.125／0.0625·risk。
   真の水準同一性なら δ→0 で |Δx| は維持か拡大。帯の密度の産物なら減衰。
R3 方向分解: BUY なら T は建玉の上 → 直近高値（方向側）との一致が意味を持つ。
   両側 min は「もう通り過ぎた側（逆側）」の一致も混ぜる。方向側 / 逆側 に分ける。
R4 在の部分窓（2010-13／2014-17／2018-20）＋ 年別符号。独立 3 窓で 3/3 同符号なら局在でない。
R5 プラセボ族の再掲（内部点 m を 5 本 0.1..0.9 に増やして帰無の幅を測る・候補 139 の精神）。
判定: R1 で符号維持 ∧ R2 で δ→0 に維持 ∧ R3 方向側に局在 ∧ R4 3/3 同符号 → 「在の効果は実在（外で消滅）」。
      どれか 1 つでも崩れたら「在の −1 pp も設計の産物」。
データ・規則は c73 と同一（refute_c4 json ＋ XAU_m5_ohlc.npz・M5 scan 無し・外部通信無し）。seed 20261201。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c73b_twin_level_robust.md")
rng = np.random.default_rng(20261201)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")

d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = float(d["frozen"]["FEED_TOL"]); MAXH = int(d["frozen"]["MAX_HOLD"])
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
TS = z["ts"].astype(np.int64); HI = z["high"]; LO = z["low"]; CL = z["close"]
NB = len(TS)
te = tr["entry_time"].to_numpy(np.int64); ix = np.searchsorted(TS, te); assert (TS[ix] == te).all()
risk = tr["risk"].to_numpy(float); b = tr["b"].to_numpy(float)
s = np.where(tr["side"].to_numpy() == "BUY", 1.0, -1.0); ft = FT / risk
q = (1 - ft) / (1 + b); jh = tr["jh"].to_numpy(int); N_ = len(tr)

NMAX = 288
sh = pd.Series(HI); sl = pd.Series(LO)
RMAX = sh.rolling(72).max().shift(1).to_numpy(); RMIN = sl.rolling(72).min().shift(1).to_numpy()

K = 16; SPAN_S = 28 * 288
FLAT = (HI == LO); HOUR = ((TS // 3600) + 9) % 24
valid = (~FLAT) & (np.arange(NB) >= 2 * NMAX + 2) & (np.arange(NB) <= NB - MAXH - 2)
NF = np.flatnonzero(valid)
JS = np.empty((N_, K), np.int64)
for h in range(24):
    NFh = NF[HOUR[NF] == h]; ii = np.flatnonzero(jh == h)
    if len(ii) == 0 or len(NFh) == 0: continue
    lo = np.searchsorted(NFh, np.maximum(ix[ii] - SPAN_S, 0)); hi = np.searchsorted(NFh, ix[ii] + SPAN_S)
    for t_, i in enumerate(ii):
        cand = NFh[lo[t_]:hi[t_]]; cand = cand[cand != ix[i]]
        if len(cand) == 0:
            cand = NFh[max(lo[t_] - 50, 0):hi[t_] + 50]; cand = cand[cand != ix[i]]
        JS[i] = cand[rng.integers(0, len(cand), K)]

AR = np.arange(1, MAXH + 1)
def simulate(j, sgn, rk, bb, ftv=FT, chunk=1200):
    M = len(j); out = np.full(M, -1, np.int8)
    for st in range(0, M, chunk):
        sl_ = slice(st, min(M, st + chunk)); jj = j[sl_]; sg = sgn[sl_]; rr = rk[sl_]; bo = bb[sl_]
        idx = jj[:, None] + AR[None, :]
        hh = HI[idx]; ll = LO[idx]
        ent = CL[jj]; slv = ent - sg * rr; tpv = ent + sg * bo * rr
        buy = sg > 0
        sl_hit = np.where(buy[:, None], ll <= (slv + ftv)[:, None], hh >= (slv - ftv)[:, None])
        tp_hit = np.where(buy[:, None], hh >= (tpv + ftv)[:, None], ll <= (tpv - ftv)[:, None])
        ks = np.where(sl_hit.any(1), sl_hit.argmax(1), 10**6); kt = np.where(tp_hit.any(1), tp_hit.argmax(1), 10**6)
        res = np.full(len(jj), -1, np.int8); res[kt < ks] = 1; res[(ks <= kt) & (ks < 10**6)] = 0
        out[sl_] = res
    return out

def rep(a): return np.repeat(a, K)
Jf = JS.ravel(); sg_f = rep(s); rk_f = rep(risk); b_f = rep(b); q_f = rep(q)
RS = simulate(Jf, sg_f, rk_f, b_f)
ent_tw = CL[Jf]; T_tw = ent_tw + sg_f * b_f * rk_f
dec_tw = RS >= 0; tp_tw = (RS == 1).astype(float)
x_dec = tp_tw - q_f                      # 決着のみで使う
x_all = tp_tw - q_f                      # 全双子（TIME は非 TP として数える）
day_tw = TS[Jf] // 86400
yr_tw = pd.to_datetime(TS[Jf], unit="s").year.to_numpy()
hx = RMAX[Jf]; lx = RMIN[Jf]; okv = np.isfinite(hx) & np.isfinite(lx)
d_dir = np.where(sg_f > 0, np.abs(T_tw - hx), np.abs(T_tw - lx))   # 方向側
d_opp = np.where(sg_f > 0, np.abs(T_tw - lx), np.abs(T_tw - hx))   # 逆側
d_min = np.minimum(d_dir, d_opp)

def clus_diff(y, g, cl, msk):
    yy = np.asarray(y, float)[msk]; gg = np.asarray(g, bool)[msk]; cc = np.asarray(cl)[msk]
    n1 = int(gg.sum()); n0 = int((~gg).sum())
    if n1 < 10 or n0 < 10: return np.nan, np.nan, np.nan, n1, n0, 0
    _, inv = np.unique(cc, return_inverse=True); nc = inv.max() + 1
    y1 = np.bincount(inv, weights=yy * gg, minlength=nc); y0 = np.bincount(inv, weights=yy * (~gg), minlength=nc)
    c1 = np.bincount(inv, weights=gg.astype(float), minlength=nc); c0 = np.bincount(inv, weights=(~gg).astype(float), minlength=nc)
    m1 = yy[gg].mean(); m0 = yy[~gg].mean()
    h = (y1 - c1 * m1) / n1 - (y0 - c0 * m0) / n0
    se = float(np.sqrt((h ** 2).sum()))
    return m1 - m0, se, (m1 - m0) / se if se > 0 else np.nan, n1, n0, nc

W = {"在 2010-2020": (yr_tw <= 2020), "外 2021-26H1": (yr_tw >= 2021), "近年 2024-26H1": (yr_tw >= 2024)}
say(f"# [cycle73b] c73 の在 −0.99 pp を壊す — {time.strftime('%Y-%m-%d %H:%M')} (scripts/c73b_twin_level_robust.py)")
say(f"双子 {len(Jf)}・決着 {100*dec_tw.mean():.2f}%・JS の再現性チェック（c73 と同 seed・同規則）: "
    f"全双子 x̄(決着) {100*x_dec[dec_tw].mean():+.3f} pp")
say("")

say("## R1 TIME 除外の非対称 — 決着のみ vs 全双子（TIME を非 TP）")
say("| 窓 | 決着のみ Δx (t) | **全双子 Δx (t)** | TIME率 near/far | n_near(全) |")
say("|---|---|---|---|---|")
g = (d_min <= 0.25 * rk_f) & okv
for wn, wm in W.items():
    d1, s1, t1, _, _, _ = clus_diff(x_dec, g, day_tw, wm & dec_tw & okv)
    d2, s2, t2, n1, _, _ = clus_diff(x_all, g, day_tw, wm & okv)
    say(f"| {wn} | {100*d1:+.2f} ({t1:+.2f}) | **{100*d2:+.2f} ({t2:+.2f})** | "
        f"{100*(~dec_tw[wm&okv&g]).mean():.1f}%/{100*(~dec_tw[wm&okv&~g]).mean():.1f}% | {n1} |")
say("")

say("## R2 δ ラダー（真の同一性なら δ→0 で |Δx| 維持・密度の産物なら減衰）")
say("| 窓 | δ=0.25·risk Δx (t) n | δ=0.125 Δx (t) n | δ=0.0625 Δx (t) n |")
say("|---|---|---|---|")
for wn, wm in W.items():
    cells = []
    for dd in (0.25, 0.125, 0.0625):
        gg = (d_min <= dd * rk_f) & okv
        dx, se, t, n1, _, _ = clus_diff(x_dec, gg, day_tw, wm & dec_tw & okv)
        cells.append(f"{100*dx:+.2f} ({t:+.2f}) {n1}")
    say(f"| {wn} | " + " | ".join(cells) + " |")
say("")

say("## R3 方向分解（BUY: T は上 → 直近高値が方向側）")
say("| 窓 | 両側 min Δx (t) | **方向側のみ Δx (t) n** | 逆側のみ Δx (t) n |")
say("|---|---|---|---|")
for wn, wm in W.items():
    gd = (d_dir <= 0.25 * rk_f) & okv; go = (d_opp <= 0.25 * rk_f) & okv
    d0, _, tz = clus_diff(x_dec, g, day_tw, wm & dec_tw & okv)[:3]
    d1, _, t1, n1, _, _ = clus_diff(x_dec, gd, day_tw, wm & dec_tw & okv)
    d2, _, t2, n2, _, _ = clus_diff(x_dec, go, day_tw, wm & dec_tw & okv)
    say(f"| {wn} | {100*d0:+.2f} ({tz:+.2f}) | **{100*d1:+.2f} ({t1:+.2f}) {n1}** | {100*d2:+.2f} ({t2:+.2f}) {n2} |")
say("")

say("## R4 在の部分窓（独立 3 窓）と年別符号")
say("| 部分窓 | Δx pp | se | t | n_near |")
say("|---|---|---|---|---|")
SUB = {"2010-2013": (yr_tw >= 2010) & (yr_tw <= 2013), "2014-2017": (yr_tw >= 2014) & (yr_tw <= 2017),
       "2018-2020": (yr_tw >= 2018) & (yr_tw <= 2020), "2021-2023": (yr_tw >= 2021) & (yr_tw <= 2023),
       "2024-26H1": (yr_tw >= 2024)}
nsub = 0; nneg = 0
for sn, sm in SUB.items():
    dx, se, t, n1, _, _ = clus_diff(x_dec, g, day_tw, sm & dec_tw & okv)
    if sn.startswith(("2010", "2014", "2018")):
        nsub += 1; nneg += int(dx < 0)
    say(f"| {sn} | {100*dx:+.2f} | {100*se:.2f} | {t:+.2f} | {n1} |")
rows = []
for y in range(2010, 2027):
    ym = (yr_tw == y)
    dx, se, t, n1, _, _ = clus_diff(x_dec, g, day_tw, ym & dec_tw & okv)
    if np.isfinite(dx): rows.append((y, dx, t, n1))
say("")
say("年別: " + "; ".join(f"{y}: {100*dx:+.1f} ({t:+.1f})" for y, dx, t, _ in rows))
neg_y = sum(1 for _, dx, _, _ in rows if dx < 0)
say(f"→ 年別 Δx が負の年 {neg_y}/{len(rows)}（帰無 ≈50%）・在 3 部分窓で負 {nneg}/{nsub}")
say("")

say("## R5 プラセボ族を広げる（内部点 m = 0.1..0.9 の 9 本・帰無の幅）")
say("| 窓 | 実測 Δx (t) | プラセボ 9 本の min..max | max\\|Δx\\| (t) | sd(プラセボ) |")
say("|---|---|---|---|---|")
for wn, wm in W.items():
    d0, _, tz = clus_diff(x_dec, g, day_tw, wm & dec_tw & okv)[:3]
    vals = []
    for m in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        gp = (np.abs(T_tw - (lx + m * (hx - lx))) <= 0.25 * rk_f) & okv
        dp, _, tpp = clus_diff(x_dec, gp, day_tw, wm & dec_tw & okv)[:3]
        if np.isfinite(dp): vals.append((dp, tpp))
    arr = np.array([v[0] for v in vals]); mi = int(np.argmax(np.abs(arr)))
    say(f"| {wn} | {100*d0:+.2f} ({tz:+.2f}) | {100*arr.min():+.2f} .. {100*arr.max():+.2f} | "
        f"{100*arr[mi]:+.2f} ({vals[mi][1]:+.2f}) | {100*arr.std(ddof=1):.2f} |")
say("")

say("## 判定（事前固定）")
d_in_dec, _, t_in_dec = clus_diff(x_dec, g, day_tw, W["在 2010-2020"] & dec_tw & okv)[:3]
d_in_all, _, t_in_all = clus_diff(x_all, g, day_tw, W["在 2010-2020"] & okv)[:3]
g_s = (d_min <= 0.0625 * rk_f) & okv
d_in_s, _, t_in_s = clus_diff(x_dec, g_s, day_tw, W["在 2010-2020"] & dec_tw & okv)[:3]
gd = (d_dir <= 0.25 * rk_f) & okv
d_in_d, _, t_in_d = clus_diff(x_dec, gd, day_tw, W["在 2010-2020"] & dec_tw & okv)[:3]
ok1 = (d_in_all < 0) and abs(t_in_all) >= 2
ok2 = (d_in_s < 0) and abs(d_in_s) >= abs(d_in_dec) * 0.7
ok3 = (d_in_d < 0) and abs(t_in_d) >= 2
ok4 = (nneg == 3)
say(f"- R1 全双子で符号維持 ∧ |t|≥2: {'○' if ok1 else '×'}（{100*d_in_all:+.2f} pp t {t_in_all:+.2f}）")
say(f"- R2 δ→0.0625 で 70% 以上維持: {'○' if ok2 else '×'}（{100*d_in_s:+.2f} pp t {t_in_s:+.2f} vs 基準 {100*d_in_dec:+.2f}）")
say(f"- R3 方向側に局在 ∧ |t|≥2: {'○' if ok3 else '×'}（{100*d_in_d:+.2f} pp t {t_in_d:+.2f}）")
say(f"- R4 在 3 部分窓 3/3 同符号（負）: {'○' if ok4 else '×'}（{nneg}/3）")
say(f"- **総合: " + ("在の効果は 4 検定すべて生存（外では消滅＝㊶ 型のレジーム依存）" if (ok1 and ok2 and ok3 and ok4)
                     else "在の −1 pp も設計/選択の産物（上の × の検定で崩れた）") + "**")
say("")
say(f"総時間 {time.time()-t0:.1f} s")
