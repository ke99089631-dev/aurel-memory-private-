# -*- coding: utf-8 -*-
"""
[REFUTE c71 / L=3 セル — b 走] 2026-11-30 — a 走で出た 2 つの破壊線を決着させる。

a 走（refute_c71_L3.py）の結果:
  再現 完全一致（外 Δx +5.53 pp・t +3.01・n_REP 757）。
  B1 成立: c71 自身が docstring で事前申告した **36 セル族**で max|t| ドナー置換を取り直すと
    帰無 95% = 3.12 > 観測 3.01 → FWER p = **0.0700**（c71 の 8 セル族では 0.0150）。
  B5 成立: 水準照合を一切しない **lvlfree**（「1〜3 日前に同側の本があった」だけ）が単独で
    **+3.12 pp (t +2.02)** ＝ c71 の PASS 閾値（3 pp ∧ |t|≥2）を水準内容ゼロの変数が越える。
    さらに **同水準・反対側の prior は −6.20 pp (t −2.85)**。
  B2/B3/B4/B6/B7 不成立（ただし コスト 0.32 USD で t 3.04→2.02、年別は 2025 +12.6／2026 −5.9 と不安定）。

=== b 走の事前固定（走る前に書く） ===
Q1 多重検定: FWER p は母数にどう依存するか。c71 が実際に印字した 9 定義 / 16 / 36 / 144 で p を並べ、
   「p=0.0150」が母数の選び方の産物かを見る。**壊れた = 9 定義より広い母数で p>0.05 になる。**
Q2 ★機構の同定: (A) 吸収/枯渇なら「同じ水準の指値が先に食われた」のだから、prior がどちら側から
   attack したかに**強く依存しないはず**（反対側の本も同じ水準の指値を食う）。
   観測は 同側 +5.53 / 反対側 −6.20 で**符号が反転**。これは水準の枯渇ではなく**方向の持続**
   （直近の同側シグナルが続く／反対側シグナルの後は負ける）の署名である。
   → 4 群分解（なし / 同側のみ / 反対側のみ / 両方）と、**水準照合を外した側別の対照**
     （lvlfree 同側 / lvlfree 反対側）を並べる。
   **壊れた（機構 A の棄却）= 反対側が有意に負 ∧ lvlfree 反対側も負 ∧ 4 群が「同側>なし>反対側」の
     単調な方向構造を示す。**
Q3 ★水準内容の増分: REP は「同側 prior の本数が多い」ことの言い換えか。
   同側 prior 本数（水準照合なし）ns_any の層内で REP の効果を測る（層ごとに測り、逆分散で合成）。
   **壊れた = ns_any 層内で REP の Δx が 2 pp 未満 または |t| < 1.5。**
Q4 コスト込みの正直な検定: コスト 0.32 USD（FEED_TOL+TRIG_SPREAD）の x で 36 定義族の
   置換 FWER を取り直す。**壊れた = p > 0.05。**
Q5 PASS 閾値の較正: a 走の b シャッフル帰無は Δx 95% 3.07 / 99% 4.10 pp だった（c71 のオフセット
   プラセボ max は 2.28 pp）。lvlfree・opp・vis も含めた「水準内容を持たない/壊した変数」の
   Δx 分布を並べ、c71 の PASS 条件「|Δx| > 2·max|Δx_placebo|」が何を担保していたかを示す。
データ・実装・seed は a 走と同一（新規 scan なし・外部通信なし・読取のみ）。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c71_L3_b_result.md")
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
ft = FT / risk
dec = tr["exit"].isin(["SL", "TP"]).values
tpb = (tr["exit"].values == "TP")
x = tpb.astype(float) - (1 - ft) / (1 + b)
mfe0 = tr["mfe0"].values
day = te // 86400; yr = tr["year"].values
IN = (yr >= 2010) & (yr <= 2020); OUT_ = (yr >= 2021); REC = (yr >= 2024)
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
    if len(yy) < 30: return (np.nan,) * 3 + (int(gg.sum()), int((~gg).sum()), 0)
    ud, ci = np.unique(dd, return_inverse=True)
    bb, ss = clus_fast(yy, gg, ci, len(ud))
    return bb, ss, (bb / ss if (np.isfinite(ss) and ss > 0) else np.nan), int(gg.sum()), int((~gg).sum()), len(ud)

def reuse(level, delta, Lday, same_side=True, offset_r=0.0):
    n = np.zeros(len(level), np.int32)
    j_lo = np.searchsorted(te, te - Lday * 86400, "left")
    j_hi = np.searchsorted(te, te - 86400, "right")
    tgt = level + offset_r * risk * s if offset_r != 0.0 else level
    for i in range(len(level)):
        a, c = j_lo[i], min(j_hi[i], i)
        if c <= a: continue
        m = np.abs(level[a:c] - tgt[i]) <= delta[i]
        m &= (s[a:c] == s[i]) if same_side else (s[a:c] != s[i])
        n[i] = int(m.sum())
    return n

def lvlfree_cnt(Lday, same_side=True):
    n = np.zeros(len(te), np.int32)
    j_lo = np.searchsorted(te, te - Lday * 86400, "left")
    j_hi = np.searchsorted(te, te - 86400, "right")
    for i in range(len(te)):
        a, c = j_lo[i], min(j_hi[i], i)
        if c <= a: continue
        n[i] = int(((s[a:c] == s[i]) if same_side else (s[a:c] != s[i])).sum())
    return n

say(f"# [REFUTE c71 L=3 / b 走] 機構の同定・水準内容の増分・母数依存・コスト込み FWER — {time.strftime('%Y-%m-%d %H:%M')}")
say("scripts/refute_c71_L3_b.py・seed 20261130・データ/実装は a 走と同一")

n3 = reuse(T, dmain, 3); rep3 = n3 >= 1
n3o = reuse(T, dmain, 3, same_side=False); opp3 = n3o >= 1
ns_any = lvlfree_cnt(3, True); no_any = lvlfree_cnt(3, False)
say("")
say(f"- 外窓 n={int((OUT_&dec).sum())}・REP 率 {100*rep3[OUT_].mean():.1f}%・同水準反対側率 {100*opp3[OUT_].mean():.1f}%")

# ---------------- Q2 機構の同定 ----------------
say("")
say("## Q2 ★機構の同定: 「水準の枯渇(A)」か「方向の持続」か")
say("")
say("### (a) 4 群分解（外窓・x̄ pp・水準 T±0.25risk / 1〜3 日前）")
say("| 群 | n | x̄ (pp) | vs「なし」Δ (pp) | se | t |")
say("|---|---|---|---|---|---|")
g_none = ~rep3 & ~opp3; g_same = rep3 & ~opp3; g_opp = opp3 & ~rep3; g_both = rep3 & opp3
base_m = OUT_ & dec & g_none
for nm, gm in (("prior なし", g_none), ("同側のみ", g_same), ("反対側のみ", g_opp), ("両方", g_both)):
    m = OUT_ & dec & gm
    if m.sum() < 20:
        say(f"| {nm} | {m.sum()} | n<20 | - | - | - |"); continue
    r = diff_t(x, gm, OUT_ & dec & (gm | g_none))
    say(f"| {nm} | {m.sum()} | {100*x[m].mean():+.2f} | {100*r[0]:+.2f} | {100*r[1]:.2f} | {r[2]:+.2f} |" if nm != "prior なし" else f"| {nm} | {m.sum()} | {100*x[m].mean():+.2f} | — | — | — |")
say("")
say("### (b) 水準照合を外した側別の対照（lvlfree・水準内容ゼロ）")
say("| 群変数 | 群率(外) | Δx (pp) | se | t | 在 Δx | t |")
say("|---|---|---|---|---|---|---|")
for nm, g in (("lvlfree 同側 ≥1", ns_any >= 1), ("lvlfree 反対側 ≥1", no_any >= 1),
              ("lvlfree 同側 ≥3", ns_any >= 3), ("lvlfree 反対側 ≥3", no_any >= 3),
              ("net = 同側−反対側 > 0", (ns_any - no_any) > 0),
              ("net = 同側−反対側 < 0", (ns_any - no_any) < 0)):
    ro = diff_t(x, g, OUT_ & dec); ri = diff_t(x, g, IN & dec)
    say(f"| {nm} | {100*g[OUT_].mean():.1f}% | {100*ro[0]:+.2f} | {100*ro[1]:.2f} | {ro[2]:+.2f} | {100*ri[0]:+.2f} | {ri[2]:+.2f} |")
say("")
say("### (c) 機構 A（吸収/枯渇）の予測との照合")
r_same = diff_t(x, rep3, OUT_ & dec); r_opp = diff_t(x, opp3, OUT_ & dec)
say(f"- 同じ水準 T を 1〜3 日前に attack した本が **同側** → Δx {100*r_same[0]:+.2f} pp (t {r_same[2]:+.2f})")
say(f"- 同じ水準 T を 1〜3 日前に attack した本が **反対側** → Δx {100*r_opp[0]:+.2f} pp (t {r_opp[2]:+.2f})")
say("- 機構 A の予測: その水準に置かれた指値はどちら側からの attack でも食われる → **両方 +**。")
say(f"- 観測: 符号が反転（差 {100*(r_same[0]-r_opp[0]):+.2f} pp）→ **「水準の枯渇」では説明できない。**")
MECH_A_DEAD = (r_opp[0] < 0 and abs(r_opp[2]) >= 2.0)
say(f"- → **機構 A の棄却 = {'成立' if MECH_A_DEAD else '不成立'}**")

# ---------------- Q3 水準内容の増分 ----------------
say("")
say("## Q3 ★水準内容の増分: REP は「同側 prior が多い」の言い換えか（ns_any 層内で測る）")
say("| 層 ns_any | 層内 n | REP 率 | Δx (pp) | se | t |")
say("|---|---|---|---|---|---|")
bins = [(1, 1), (2, 2), (3, 4), (5, 99)]
num = 0.0; den = 0.0; rows = []
for lo, hi in bins:
    cond = (ns_any >= lo) & (ns_any <= hi)
    m = OUT_ & dec & cond
    r = diff_t(x, rep3, m)
    rows.append((f"{lo}-{hi}" if lo != hi else f"{lo}", m.sum(), r))
    if np.isfinite(r[1]) and r[1] > 0:
        w = 1.0 / r[1] ** 2; num += w * r[0]; den += w
    say(f"| {lo}-{hi} | {m.sum()} | {100*rep3[m].mean():.1f}% | {100*r[0]:+.2f} | {100*r[1]:.2f} | {r[2]:+.2f} |"
        if r[5] and r[3] >= 20 else f"| {lo}-{hi} | {m.sum()} | {100*rep3[m].mean():.1f}% | n_REP {r[3]} 不足 | - | - |")
pool = num / den if den > 0 else np.nan; pool_se = np.sqrt(1 / den) if den > 0 else np.nan
say(f"- 層内合成（逆分散）: Δx **{100*pool:+.2f} pp・se {100*pool_se:.2f}・t {pool/pool_se:+.2f}**")
Q3_BROKEN = (100 * pool < 2.0) or (abs(pool / pool_se) < 1.5)
say(f"- → **判定 Q3（層内 <2pp または |t|<1.5）= {'成立＝壊れた' if Q3_BROKEN else '不成立（水準照合は ns_any の言い換えではない）'}**")
say("")
say("### 参考: ns_any を固定したときの「同側 prior が同水準か否か」の対比（外窓 x̄ pp）")
say("| ns_any | 水準一致なし | 水準一致あり |")
say("|---|---|---|")
for lo, hi in bins:
    cond = (ns_any >= lo) & (ns_any <= hi)
    row = []
    for rc in (~rep3, rep3):
        m = OUT_ & dec & cond & rc
        row.append(f"{100*x[m].mean():+.2f} (n{m.sum()})" if m.sum() >= 20 else f"n{m.sum()}")
    say(f"| {lo}-{hi} | " + " | ".join(row) + " |")

# ---------------- Q1 母数依存 + Q4 コスト込み FWER ----------------
say("")
say("## Q1/Q4 FWER の母数依存とコスト込み検定（日ブロック ドナー置換・max|t|）")
# 定義族を段階的に
defs9 = []
for nm, nv in (("L14 δ0.25 T 同(主)", reuse(T, dmain, 14)), ("L3", n3), ("L28", reuse(T, dmain, 28)),
               ("δ1.0USD", reuse(T, np.full(len(T), 1.0), 14)), ("δ0.10risk", reuse(T, 0.10 * risk, 14)),
               ("反対側 L14", reuse(T, dmain, 14, same_side=False)), ("S 壁 L14", reuse(S, dmain, 14)),
               ("L3 δ1.0USD", reuse(T, np.full(len(T), 1.0), 3)), ("L3 δ0.10risk", reuse(T, 0.10 * risk, 3))):
    defs9.append((nm, nv >= 1))
defs36 = []
for Ld in (3, 14, 28):
    for dn_, dv in (("0.25r", dmain), ("0.10r", 0.10 * risk), ("1.0U", np.full(len(T), 1.0))):
        for ln, lv in (("T", T), ("S", S)):
            for sn, sb in (("同", True), ("反", False)):
                defs36.append((f"L{Ld} δ{dn_} {ln} {sn}", reuse(lv, dv, Ld, same_side=sb) >= 1))
defs16 = defs36[:0] + [dd for dd in defs36 if dd[0].split()[2] == "T"]   # 水準 T のみ = 18
fams = {"c71 が印字した 9 定義": defs9, "水準 T のみ 18 定義": defs16, "事前申告の 36 定義": defs36}

ud_all, ci_all = np.unique(day, return_inverse=True); NC = len(ud_all)
order = np.lexsort((np.arange(len(te)), ci_all)); ci_s = ci_all[order]
starts = np.searchsorted(ci_s, np.arange(NC)); sizes = np.bincount(ci_s, minlength=NC)
pos = np.arange(len(ci_s)) - starts[ci_s]
inv_order = np.empty_like(order); inv_order[order] = np.arange(len(order))

def fwer(labels, y, msk, nsim, obs_t_cell):
    m = msk; yv = y[m]; ud, ci = np.unique(day[m], return_inverse=True); nc = len(ud)
    obs = []
    for nm, g in labels:
        bb, ss = clus_fast(yv, g[m], ci, nc)
        if np.isfinite(ss) and ss > 0: obs.append((nm, bb / ss))
    omax = max(abs(v) for _, v in obs)
    mt = np.empty(nsim)
    L = [g[order] for _, g in labels]
    for it in range(nsim):
        pi = rng.permutation(NC); donor = pi[ci_s]; src = starts[donor] + (pos % sizes[donor])
        mx = 0.0
        for gl in L:
            gp = gl[src][inv_order]
            bb, ss = clus_fast(yv, gp[m], ci, nc)
            if np.isfinite(ss) and ss > 0: mx = max(mx, abs(bb / ss))
        mt[it] = mx
    return obs, omax, mt, (mt >= abs(obs_t_cell)).mean()

r_l3 = diff_t(x, rep3, OUT_ & dec)
say("")
say("### Q1 母数依存（指標 x・外窓・L=3 セルの観測 t = {:+.2f} を各族で補正）".format(r_l3[2]))
say("| 族 | 定義数 | 族の観測 max|t| | 帰無 max|t| 95% | L=3 セルの FWER p |")
say("|---|---|---|---|---|")
pvals = {}
for fn, fl in fams.items():
    obs, omax, mt, pv = fwer(fl, x, OUT_ & dec, 1200, r_l3[2])
    pvals[fn] = pv
    say(f"| {fn} | {len(fl)} | {omax:.2f} | {np.percentile(mt,95):.2f} | **{pv:.4f}** |")
say(f"- c71 の報告は 8 セル族で p=0.0150。**母数を c71 自身の事前申告（36）にすると p={pvals['事前申告の 36 定義']:.4f}**。")
Q1_BROKEN = pvals["水準 T のみ 18 定義"] > 0.05 or pvals["事前申告の 36 定義"] > 0.05
say(f"- → **判定 Q1 = {'成立＝壊れた（p は母数の選び方の産物）' if Q1_BROKEN else '不成立'}**")

say("")
say("### Q4 コスト 0.32 USD（FEED_TOL+TRIG_SPREAD）での正直な検定")
c_usd = FT + TRIG; cr = c_usd / risk
tp2 = tpb & (mfe0 >= b + cr)
x2 = tp2.astype(float) - (1 - cr) / (1 + b)
r2 = diff_t(x2, rep3, OUT_ & dec)
say(f"- コスト込み 外 Δx = {100*r2[0]:+.2f} pp・se {100*r2[1]:.2f}・t {r2[2]:+.2f}（原コスト {100*r_l3[0]:+.2f} pp・t {r_l3[2]:+.2f}）")
say("| 族 | 定義数 | 族の観測 max|t| | 帰無 max|t| 95% | L=3 セルの FWER p |")
say("|---|---|---|---|---|")
for fn in ("c71 が印字した 9 定義", "事前申告の 36 定義"):
    obs, omax, mt, pv = fwer(fams[fn], x2, OUT_ & dec, 1200, r2[2])
    say(f"| {fn} | {len(fams[fn])} | {omax:.2f} | {np.percentile(mt,95):.2f} | **{pv:.4f}** |")
    if fn == "事前申告の 36 定義": Q4_BROKEN = pv > 0.05
say(f"- → **判定 Q4（コスト込み 36 定義族で p>0.05）= {'成立＝壊れた' if Q4_BROKEN else '不成立'}**")

# ---------------- Q5 PASS 閾値の較正 ----------------
say("")
say("## Q5 c71 の PASS 閾値（|Δx|≥3pp ∧ |t|≥2 ∧ |Δx|>2·max|プラセボ|）は何を担保していたか")
say("| 変数（水準内容を持たない/壊した） | 群率(外) | |Δx| (pp) | |t| |")
say("|---|---|---|---|")
cal = [("c71 のオフセット プラセボ Δ=+1.0（L=3）", reuse(T, dmain, 3, offset_r=+1.0) >= 1),
       ("同 Δ=−1.0", reuse(T, dmain, 3, offset_r=-1.0) >= 1),
       ("同 Δ=+2.0", reuse(T, dmain, 3, offset_r=+2.0) >= 1),
       ("同 Δ=−2.0", reuse(T, dmain, 3, offset_r=-2.0) >= 1),
       ("lvlfree 同側 ≥1（水準なし）", ns_any >= 1),
       ("lvlfree 反対側 ≥1（水準なし）", no_any >= 1),
       ("同水準・反対側", opp3)]
mx_pl = 0.0
for nm, g in cal:
    r = diff_t(x, g, OUT_ & dec)
    say(f"| {nm} | {100*g[OUT_].mean():.1f}% | {100*abs(r[0]):.2f} | {abs(r[2]):.2f} |")
    if "オフセット" in nm or "同 Δ" in nm: mx_pl = max(mx_pl, abs(r[0]))
say(f"- c71 が使ったオフセット族（L=3・Δ=±1,±2）の max|Δx| = {100*mx_pl:.2f} pp → 2× = {200*mx_pl:.2f} pp（観測 {100*r_l3[0]:.2f} pp）")
say(f"- 一方 a 走の b シャッフル帰無（水準だけ壊す・時間/幾何保存・500 回）は Δx 95% 3.07／99% 4.10 pp。")
say(f"- → **水準内容ゼロの変数（lvlfree 同側 +3.12 pp・t 2.02）が c71 の PASS 閾値を越える**＝")
say(f"  「3 pp ∧ |t|≥2」はこの窓・この設計では**水準の同一性の証拠にならない**。")

say("")
say(f"所要 {time.time()-t0:.1f} s")
