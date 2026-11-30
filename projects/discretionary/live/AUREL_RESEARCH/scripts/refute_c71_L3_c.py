# -*- coding: utf-8 -*-
"""
[REFUTE c71 / L=3 セル — c 走] 2026-11-30 — 残った 1 本を決着させる。

a/b 走で確定したこと:
  再現 完全一致（外 Δx +5.53 pp・t +3.01）。
  機構 A（水準の吸収/枯渇）は棄却: 同じ水準 T を 1〜3 日前に attack した本が
    **同側 +5.53 pp (t +3.01)** / **反対側 −6.20 pp (t −2.85)**、4 群 x̄ は
    なし −1.55 / 同側のみ +3.81 / 反対側のみ −8.31 / 両方 +0.61。側で符号が反転する。
  しかし **方向の持続でもない**: 水準照合を外した側別変数は死んでいる
    （lvlfree 同側 +3.12 t 2.02 / 反対側 −1.41 t −0.91 / net>0 **+0.34 t 0.29**）。
  同側 prior の本数（ns_any）層内でも REP は +5.26 pp (t 2.85) で残る。
  FWER p は母数依存（8→0.0150 / 9→0.0242 / 18→0.0500 / 36→0.0650）。
  コスト 0.32USD で t 3.01→2.02、36 定義族 FWER p=0.605。

=== c 走の事前固定（走る前に書く） ===
残る対立仮説（これが通れば「壁の同一性」は完全に不要になる）:
  **(C) 水準の側（position relative to the wall）**: 反対側 prior が存在する ⇔ 価格が 1〜3 日前に
  **T_i の向こう側に居た**（SELL j が T_j≈T_i を目標にするには j の建玉が T_i より上＝BUY i の目標の
  向こう側）。同側 prior が存在する ⇔ 価格が T_i の**手前側**で同じ attack を繰り返していた。
  つまり「我々の本の同一性」は、**「直近 1〜3 日に価格が目標壁の向こう側に居たか」という
  純粋な pre-entry path 変数の粗い代理**かもしれない。c71 の vis_T（T±δ を触ったか・−0.45 pp）は
  「触った」だけで**どちら側に居たか**を見ていないので、これを統制していない。
Q6 `beyond_T` = [te−3d, te−1d] に M5 高安が T_i を**進行方向に δ_i を超えて**越えたか（我々の本と無関係）。
   `beyond_S` = 同窓で損切り壁 S_i を逆方向に越えたか（参考）。
   **壊れた判定 C1: beyond_T 単独が |Δx| ≥ 3 pp ∧ |t| ≥ 2 を出し、かつ beyond_T の層内で
     REP(同側) の Δx が 2 pp 未満 または |t| < 1.5 に落ちる**（＝REP は beyond_T の代理）。
   逆に層内で REP が残るなら (C) は否定され、「水準×側の同一性」に固有の内容が残る（＝部分 survived）。
Q7 反対側腕（−6.20 pp）自体の多重検定補正後の p（36 定義族）。
Q8 コスト ×2（0.20 USD・TRIG_SPREAD を二重計上しない保守版）での FWER。
データ・実装・seed は a/b 走と同一。読取のみ。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c71_L3_c_result.md")
rng = np.random.default_rng(20261130)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = d["frozen"]["FEED_TOL"]; TRIG = d["frozen"]["TRIG_SPREAD"]
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"]; ZH = z["high"]; ZL = z["low"]
te = tr["entry_time"].values.astype(np.int64)
ix = np.searchsorted(ts, te); assert (ts[ix] == te).all()
risk = tr["risk"].values; b = tr["b"].values
s = np.where(tr["side"].values == "BUY", 1.0, -1.0)
P = 0.5 * (np.where(s > 0, ZL[ix] + tr["mae_bar0"].values * risk, ZH[ix] - tr["mae_bar0"].values * risk)
           + np.where(s > 0, ZH[ix] - tr["mfe_bar0"].values * risk, ZL[ix] + tr["mfe_bar0"].values * risk))
T = P + s * b * risk; S = P - s * risk
ft = FT / risk; dec = tr["exit"].isin(["SL", "TP"]).values
tpb = (tr["exit"].values == "TP"); mfe0 = tr["mfe0"].values
x = tpb.astype(float) - (1 - ft) / (1 + b)
day = te // 86400; yr = tr["year"].values
IN = (yr >= 2010) & (yr <= 2020); OUT_ = (yr >= 2021)
dmain = 0.25 * risk

def clus_fast(y, g, ci, nc):
    n1 = int(g.sum()); n0 = len(g) - n1
    if n1 < 10 or n0 < 10: return np.nan, np.nan
    m1 = y[g].mean(); m0 = y[~g].mean()
    S1 = np.bincount(ci[g], weights=y[g], minlength=nc) - np.bincount(ci[g], minlength=nc) * m1
    S0 = np.bincount(ci[~g], weights=y[~g], minlength=nc) - np.bincount(ci[~g], minlength=nc) * m0
    return m1 - m0, np.sqrt(max(((S1 / n1 - S0 / n0) ** 2).sum(), 0.0))

def diff_t(y, g, msk):
    yy = y[msk]; gg = g[msk]; dd = day[msk]
    if len(yy) < 30 or gg.sum() < 10 or (~gg).sum() < 10:
        return (np.nan,) * 3 + (int(gg.sum()), int((~gg).sum()), 0)
    ud, ci = np.unique(dd, return_inverse=True)
    bb, ss = clus_fast(yy, gg, ci, len(ud))
    return bb, ss, (bb / ss if (np.isfinite(ss) and ss > 0) else np.nan), int(gg.sum()), int((~gg).sum()), len(ud)

def reuse(level, delta, Lday, same_side=True):
    n = np.zeros(len(level), np.int32)
    j_lo = np.searchsorted(te, te - Lday * 86400, "left"); j_hi = np.searchsorted(te, te - 86400, "right")
    for i in range(len(level)):
        a, c = j_lo[i], min(j_hi[i], i)
        if c <= a: continue
        m = (np.abs(level[a:c] - level[i]) <= delta[i])
        m = m & ((s[a:c] == s[i]) if same_side else (s[a:c] != s[i]))
        n[i] = int(m.sum())
    return n

say(f"# [REFUTE c71 L=3 / c 走] 残る対立仮説 (C)「目標壁の向こう側に居たか」= 純 path 変数で説明できるか — {time.strftime('%Y-%m-%d %H:%M')}")
say("scripts/refute_c71_L3_c.py・seed 20261130・a/b 走と同一データ/実装")

n3 = reuse(T, dmain, 3); rep3 = n3 >= 1
n3o = reuse(T, dmain, 3, same_side=False); opp3 = n3o >= 1

# ---------------- Q6 beyond_T ----------------
def beyond(level, delta, sign, lo_days=3, hi_days=1):
    """sign=+1: 進行方向に level+delta を越えたか（BUY なら high > T+δ）/ sign=-1: 逆方向"""
    a = np.searchsorted(ts, te - lo_days * 86400, "left"); c = np.searchsorted(ts, te - hi_days * 86400, "right")
    v = np.zeros(len(te), bool)
    for i in range(len(te)):
        if c[i] <= a[i]: continue
        if s[i] * sign > 0:
            v[i] = bool(np.any(ZH[a[i]:c[i]] > level[i] + delta[i]))
        else:
            v[i] = bool(np.any(ZL[a[i]:c[i]] < level[i] - delta[i]))
    return v
bT = beyond(T, dmain, +1)       # 価格が目標壁の「向こう側」に居た
bS = beyond(S, dmain, -1)       # 価格が損切り壁の「向こう側」に居た
say("")
say("## Q6 ★対立仮説 (C): pre-entry path 変数「直近 1〜3 日に価格が目標壁の向こう側に居たか」")
say("")
say("### (a) 単独の効果（外窓・我々の本の同一性を一切使わない）")
say("| 変数 | 定義 | 群率(外) | Δx (pp) | se | t | 在 Δx | t |")
say("|---|---|---|---|---|---|---|---|")
for nm, g, ds in (("beyond_T", bT, "T_i を進行方向に δ 超えて越えた"),
                  ("beyond_S", bS, "S_i を逆方向に δ 超えて越えた")):
    ro = diff_t(x, g, OUT_ & dec); ri = diff_t(x, g, IN & dec)
    say(f"| {nm} | {ds} | {100*g[OUT_].mean():.1f}% | {100*ro[0]:+.2f} | {100*ro[1]:.2f} | {ro[2]:+.2f} | {100*ri[0]:+.2f} | {ri[2]:+.2f} |")
say("")
say("### (b) beyond_T と 我々の prior 群の重なり（外窓・%）")
say("| | beyond_T=0 | beyond_T=1 |")
say("|---|---|---|")
for nm, g in (("REP 同側", rep3), ("同水準 反対側", opp3)):
    m0 = OUT_ & g
    say(f"| {nm} | {100*(~bT[m0]).mean():.1f}% (n{int((m0&~bT).sum())}) | {100*bT[m0].mean():.1f}% (n{int((m0&bT).sum())}) |")
say("")
say("### (c) ★層別: beyond_T を固定した中での REP(同側) と 反対側 の効果（外窓）")
say("| 層 | 層内 n | 群 | 群 n | Δx (pp) | se | t |")
say("|---|---|---|---|---|---|---|")
pool = {}
for gn, g in (("REP 同側", rep3), ("反対側", opp3)):
    num = den = 0.0
    for sn, cond in (("beyond_T=0", ~bT), ("beyond_T=1", bT)):
        m = OUT_ & dec & cond
        r = diff_t(x, g, m)
        say(f"| {sn} | {m.sum()} | {gn} | {r[3]} | {100*r[0]:+.2f} | {100*r[1]:.2f} | {r[2]:+.2f} |"
            if r[5] and r[3] >= 20 else f"| {sn} | {m.sum()} | {gn} | {r[3]} | n 不足 | - | - |")
        if np.isfinite(r[1]) and r[1] > 0 and r[3] >= 20:
            w = 1 / r[1] ** 2; num += w * r[0]; den += w
    pool[gn] = (num / den, np.sqrt(1 / den)) if den > 0 else (np.nan, np.nan)
say("")
for gn in pool:
    pv, ps = pool[gn]
    say(f"- beyond_T 層内合成（逆分散）: **{gn} Δx {100*pv:+.2f} pp・se {100*ps:.2f}・t {pv/ps:+.2f}**")
say("")
say("### (d) 4x2 セル平均（外窓・x̄ pp）")
say("| | beyond_T=0 | beyond_T=1 |")
say("|---|---|---|")
for nm, gm in (("prior なし", ~rep3 & ~opp3), ("同側のみ", rep3 & ~opp3), ("反対側のみ", opp3 & ~rep3), ("両方", rep3 & opp3)):
    row = []
    for cond in (~bT, bT):
        m = OUT_ & dec & gm & cond
        row.append(f"{100*x[m].mean():+.2f} (n{m.sum()})" if m.sum() >= 20 else f"n{m.sum()}")
    say(f"| {nm} | " + " | ".join(row) + " |")
rT = diff_t(x, bT, OUT_ & dec)
C1 = (abs(100 * rT[0]) >= 3.0 and abs(rT[2]) >= 2.0) and (100 * pool["REP 同側"][0] < 2.0 or abs(pool["REP 同側"][0] / pool["REP 同側"][1]) < 1.5)
say("")
say(f"- → **判定 C1（REP は beyond_T の代理）= {'成立＝完全に壊れた' if C1 else '不成立'}**")
say(f"  （beyond_T 単独 {100*rT[0]:+.2f} pp・t {rT[2]:+.2f}／層内 REP {100*pool['REP 同側'][0]:+.2f} pp・t {pool['REP 同側'][0]/pool['REP 同側'][1]:+.2f}）")

# ---------------- Q7/Q8 FWER ----------------
say("")
say("## Q7/Q8 多重検定（36 定義族・日ブロック ドナー置換 1200 回）")
defs36 = []
for Ld in (3, 14, 28):
    for dn_, dv in (("0.25r", dmain), ("0.10r", 0.10 * risk), ("1.0U", np.full(len(T), 1.0))):
        for ln, lv in (("T", T), ("S", S)):
            for sn, sb in (("同", True), ("反", False)):
                defs36.append((f"L{Ld} δ{dn_} {ln} {sn}", reuse(lv, dv, Ld, same_side=sb) >= 1))
ud_all, ci_all = np.unique(day, return_inverse=True); NC = len(ud_all)
order = np.lexsort((np.arange(len(te)), ci_all)); ci_s = ci_all[order]
starts = np.searchsorted(ci_s, np.arange(NC)); sizes = np.bincount(ci_s, minlength=NC)
pos = np.arange(len(ci_s)) - starts[ci_s]
inv_order = np.empty_like(order); inv_order[order] = np.arange(len(order))

def null_max(y, msk, labels, nsim=1200):
    m = msk; yv = y[m]; ud, ci = np.unique(day[m], return_inverse=True); nc = len(ud)
    L = [g[order] for _, g in labels]
    mt = np.empty(nsim)
    for it in range(nsim):
        pi = rng.permutation(NC); donor = pi[ci_s]; src = starts[donor] + (pos % sizes[donor])
        mx = 0.0
        for gl in L:
            bb, ss = clus_fast(yv, gl[src][inv_order][m], ci, nc)
            if np.isfinite(ss) and ss > 0: mx = max(mx, abs(bb / ss))
        mt[it] = mx
    return mt
mt = null_max(x, OUT_ & dec, defs36)
r_same = diff_t(x, rep3, OUT_ & dec); r_opp = diff_t(x, opp3, OUT_ & dec)
say(f"- 帰無 max|t| 50/90/95/99% = {np.percentile(mt,[50,90,95,99]).round(2)}")
say(f"- 同側 L=3（t {r_same[2]:+.2f}）→ FWER p = **{(mt>=abs(r_same[2])).mean():.4f}**")
say(f"- 反対側 L=3（t {r_opp[2]:+.2f}）→ FWER p = **{(mt>=abs(r_opp[2])).mean():.4f}**")
c2 = 2 * FT; cr2 = c2 / risk
x2 = (tpb & (mfe0 >= b + cr2)).astype(float) - (1 - cr2) / (1 + b)
r2 = diff_t(x, rep3, OUT_ & dec); r2c = diff_t(x2, rep3, OUT_ & dec); r2co = diff_t(x2, opp3, OUT_ & dec)
mt2 = null_max(x2, OUT_ & dec, defs36)
say(f"- **コスト ×2（0.20 USD・TRIG を二重計上しない保守版）**: 同側 Δx {100*r2c[0]:+.2f} pp・t {r2c[2]:+.2f} → FWER p = **{(mt2>=abs(r2c[2])).mean():.4f}**")
say(f"  反対側 Δx {100*r2co[0]:+.2f} pp・t {r2co[2]:+.2f} → FWER p = **{(mt2>=abs(r2co[2])).mean():.4f}**（帰無 max|t| 95% {np.percentile(mt2,95):.2f}）")
say("")
say(f"所要 {time.time()-t0:.1f} s")
