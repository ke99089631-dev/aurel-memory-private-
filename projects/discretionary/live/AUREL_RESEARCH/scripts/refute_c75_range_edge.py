# -*- coding: utf-8 -*-
"""
[反証レーン 2026-12-01] 標的 = cycle75（12:41）の **null でなく「生き残った」主張**
  A1 事実 2 / H75-1「組成説は決定的に FAIL（重みシフト項は gap の 1.7%）→ c72/c73 の near−far は u で交絡していない（両者に有利な訂正）」
  A2 事実 4「減衰は 2010-15 に局在（−1.83 pp t −3.39）」
  A3 主セルの t そのもの（名目 −2.86／床補正 −1.84 の**分母の議論の前に分子の設計**）

== 走る前に書いた私の核心仮説（これが外れたら c75 に有利と記録する） ==
B1: **双子の se は日クラスタでは足りない。** 双子は K=16 本/親で、1 親の 16 本は b・risk・side・T の幾何を
    **完全に継承**し、±28 日・同 JST 時に散る。つまり親レベルの相関は**日クラスタを横断**するので
    day クラスタでは吸収されない。near_f の定義は T_tw = CL[J] + s·b·risk ＝ **b·risk は親由来**。
    → 親クラスタ／二元クラスタ（day + parent）で se は膨らみ、主セル |t| は 2 を割るはず。
    もしそうなら、615/候補 142/候補 157 の「分母（族 sd か クラスタ se か）」の論争は**全部 moot**＝
    どちらの分母も親相関を含んでいない。
B2: **H75-1 の合否条件 (iii)（|gap_strat| ≤ |gap_naive|/2）は、データを見る前から達成不能。**
    組成項 = Σ_q Δw_q·d̄_q は ΣΔw=0 なので Δw と d̄ の**共分散**。c75 の事実 6 が d̄_q を平坦
    （−0.02〜−1.35 pp・Spearman ρ −0.18）と報告している以上、観測された Δw でどう並べ替えても
    組成項は gap/2 = 0.58 pp に届かない。→ 「決定的に FAIL」は**検定の情報量ゼロ**。
    かつ事実 2 と事実 6 は独立な 2 証拠ではない（事実 6 ⇒ 事実 2 がほぼ恒等）。
B3: **u は組成変数として弱い。b̄ 1.108→1.588・risk 中央値 3.38→4.83 USD の方が時代で大きく動いている。**
    → b・risk・R6bp・jh で同じ分解をやると、どれかで組成項が gap の 50% を超えるはず
    （超えたら「減衰は組成でない」は u 限定の主張に縮む）。
B4: 2010-15 局在は **データ品質**（古い bid 配信の flat 足・stale 極値）で作れる。
    → 直前 72 本窓の flat 率で層化／低 flat 部分集合で再測すると消えるはず。

== 事前固定（破断条件・この docstring を書いてから数字を見る） ==
R1（クラスタ）: 主セル 在 2010-20 の naive/strat Δx を ① day（c75 再現）② parent ③ 二元(day+parent)
   ④ donor 月 で測る。**破断 = 二元 |t| < 2.0**（＝ c75/c73 の「t −2.86」は分母の過小評価）。
   較正: 同じ 4 クラスタで**無作為群分け**（near と同数・5 回）の |t| を印字。無作為群で二元 |t| が
   1 付近に収まることを確認してから R1 の判定を読む（過大補正でないことの対照）。
R2（分解の到達可能域）: 観測 Δw_q と観測 d̄_q（両窓プール）に対し、d̄ の並べ替え全体での
   組成項の最大/最小（rearrangement inequality）と、総変動 Σ|Δw|/2 を印字。
   **破断 = max|組成項| < |gap_naive|/2**（＝ (iii) は走る前から達成不能・H75-1 FAIL は情報ゼロ）。
   併せて 組成項の se（Σ Δw²·se(d̄_q)² ＋ 層間 cov を影響関数で）と、
   **陽性対照**: 真に層依存な効果（q≤2 に −4 pp 注入）を入れて分解が組成項に帰属できるかを実測。
R3（別の組成変数・B3）: Z ∈ {u（c75）, b, risk, R6bp, jh, u×b} の 10 分位で同じ分解。
   **破断 = どれかで |組成項| ≥ |gap_naive|/2**。|組成項| ≥ 25% でも「u 限定」と記録。
R4（2010-15 の品質・B4）: 直前 72 本の flat 率 f72 を era 別に印字。
   **破断 = f72 低位（2021-26 の中央値以下）部分集合で 2010-15 の Δx が |t| < 2 かつ |Δx| < 1.0 pp**。
R5（era の選択補正）: era ラベルを**日クラスタ単位で置換** B=400 → 4 era の max|t| の帰無分布。
   **破断 = 実測 max|t| 3.39 の選択補正 p > 0.05**。
R6（交互分割・候補 147）: 奇/偶年、奇/偶月での 在/外 を併記。**破断 = 2010-15 内の奇年と偶年で符号が逆**。

データ: 既存キャッシュのみ（data/refute_c4_scan_paths_2010_2026.json ＋ data/macro/XAU_m5_ohlc.npz）。
  双子・simulate・near・u・層は c75 と**同一コード・同一 seed 20261201**（再現性のため丸写し）。
  M5 scan なし・MT5 なし・外部通信なし・発注なし。書込は data/refute_c75_*.md と data/refute_c75_twins.npz のみ。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c75_range_edge.md")
CACHE = os.path.join(DATA, "refute_c75_twins.npz")
rng = np.random.default_rng(20261201)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

# ---------------- データ（c75 と同一） ----------------
d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = float(d["frozen"]["FEED_TOL"]); MAXH = int(d["frozen"]["MAX_HOLD"])
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
TS = z["ts"].astype(np.int64); HI = z["high"]; LO = z["low"]; CL = z["close"]; NB = len(TS)
te = tr["entry_time"].to_numpy(np.int64); ix = np.searchsorted(TS, te); assert (TS[ix] == te).all()
risk = tr["risk"].to_numpy(float); b = tr["b"].to_numpy(float)
s = np.where(tr["side"].to_numpy() == "BUY", 1.0, -1.0); ft = FT / risk
q = (1 - ft) / (1 + b); jh = tr["jh"].to_numpy(int); yr = tr["year"].to_numpy(int); N_ = len(tr)

FLATB = (HI == LO); HOUR = ((TS // 3600) + 9) % 24
sh = pd.Series(HI); sl = pd.Series(LO)
Hx72 = sh.rolling(72).max().shift(1).to_numpy(); Lx72 = sl.rolling(72).min().shift(1).to_numpy()
# 直前 72 本の flat 率（R4・look-ahead なし: shift(1)）
f72 = pd.Series(FLATB.astype(float)).rolling(72).mean().shift(1).to_numpy()

K = 16; SPAN_S = 28 * 288; NMAX = 288
valid = (~FLATB) & (np.arange(NB) >= 2 * NMAX + 2) & (np.arange(NB) <= NB - MAXH - 2)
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
        idx = jj[:, None] + AR[None, :]; hh = HI[idx]; ll = LO[idx]; ent = CL[jj]
        slv = ent - sg * rr; tpv = ent + sg * bo * rr; buy = sg > 0
        sh_ = np.where(buy[:, None], ll <= (slv + ftv)[:, None], hh >= (slv - ftv)[:, None])
        th_ = np.where(buy[:, None], hh >= (tpv + ftv)[:, None], ll <= (tpv - ftv)[:, None])
        ks = np.where(sh_.any(1), sh_.argmax(1), 10**6); kt = np.where(th_.any(1), th_.argmax(1), 10**6)
        res = np.full(len(jj), -1, np.int8); res[kt < ks] = 1; res[(ks <= kt) & (ks < 10**6)] = 0
        out[sl_] = res
    return out

rp = lambda a: np.repeat(a, K)
Jf = JS.ravel(); sg_f = rp(s); rk_f = rp(risk); b_f = rp(b); ft_f = rp(ft); q_f = rp(q)
PAR = np.repeat(np.arange(N_), K)                      # ★親トレード id（B1）
t1 = time.time(); RS = simulate(Jf, sg_f, rk_f, b_f)
say(f"# [REFUTE c75] レンジ端の壁効果 — 双子の se・分解の到達可能域・2010-15 局在 — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/refute_c75_range_edge.py・事前固定は docstring が正本・seed 20261201・既存キャッシュのみ・M5 scan 無し)")
say("")
say(f"双子 {len(Jf)} 本 simulate {time.time()-t1:.0f} s・親 {N_}・K {K}")

ent_tw = CL[Jf]; T_tw = ent_tw + sg_f * b_f * rk_f
dec_tw = RS >= 0; x_tw = (RS == 1).astype(float) - q_f
day_tw = TS[Jf] // 86400
yr_tw = pd.to_datetime(TS[Jf], unit="s").year.to_numpy()
mon_tw = pd.to_datetime(TS[Jf], unit="s").month.to_numpy()
hx = Hx72[Jf]; lx = Lx72[Jf]; R6 = hx - lx
ok = np.isfinite(hx) & np.isfinite(lx) & (R6 > 0)
u = np.where(ok, (b_f * rk_f) / np.where(R6 > 0, R6, np.nan), np.nan)
near = (np.minimum(np.abs(T_tw - hx), np.abs(T_tw - lx)) <= 0.25 * rk_f) & ok
R6bp = 1e4 * R6 / ent_tw
f72_tw = f72[Jf]
BASE = dec_tw & ok
IN = (yr_tw <= 2020) & BASE; OUTW = (yr_tw >= 2021) & BASE

# 重複双子（with replacement の副作用）
uq = len(np.unique(Jf)); say(f"双子足のユニーク数 {uq} / {len(Jf)}（重複率 {100*(1-uq/len(Jf)):.1f}%・抽出は復元あり）")
say(f"主母数（決着 ∧ u 有効）{int(BASE.sum())}・在 {int(IN.sum())}・外 {int(OUTW.sum())}・near 率 在 {100*near[IN].mean():.2f}% 外 {100*near[OUTW].mean():.2f}%")

# ---------------- 影響関数 → 任意クラスタの se ----------------
def infl_diff(y, g, msk):
    """差の推定量 d と、観測ごとの影響関数 h（msk 外は 0）。c75 clus_diff と同一の h。"""
    yy = np.asarray(y, float); gg = np.asarray(g, bool) & msk; g0 = (~np.asarray(g, bool)) & msk
    n1 = int(gg.sum()); n0 = int(g0.sum())
    h = np.zeros(len(yy))
    if n1 < 10 or n0 < 10: return np.nan, h, n1, n0
    m1 = yy[gg].mean(); m0 = yy[g0].mean()
    h[gg] = (yy[gg] - m1) / n1; h[g0] = -(yy[g0] - m0) / n0
    return m1 - m0, h, n1, n0

def infl_strat(y, g, msk, strat, min_cell=10):
    """層固定重みの差（c75 strat_diff と同一）と観測ごとの影響関数。"""
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    st = np.asarray(strat); idx = np.flatnonzero(mm); h = np.zeros(len(yy))
    labs = np.unique(st[mm]); labs = labs[labs >= 0]
    nq = {}; dq = {}
    for L in labs:
        sel = idx[st[idx] == L]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[L] = len(sel); dq[L] = (yy[g1].mean(), yy[g0].mean(), len(g1), len(g0), g1, g0)
    tot = sum(nq.values())
    if tot == 0: return np.nan, h, {}, 0.0
    delta = 0.0; out = {}
    for L, n in nq.items():
        w = n / tot; m1, m0, n1, n0, g1, g0 = dq[L]
        delta += w * (m1 - m0); out[L] = (m1 - m0, w, n1, n0)
        h[g1] = w * (yy[g1] - m1) / n1; h[g0] = -w * (yy[g0] - m0) / n0
    return delta, h, out, tot / max(int(mm.sum()), 1)

def se_cl(h, cl):
    use = np.flatnonzero(h != 0)
    if len(use) == 0: return np.nan
    _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
    agg = np.bincount(inv, weights=h[use])
    return float(np.sqrt((agg ** 2).sum()))

def se_two(h, cl1, cl2):
    """二元クラスタ（Cameron-Gelbach-Miller）: V = V1 + V2 − V12。"""
    v1 = se_cl(h, cl1) ** 2; v2 = se_cl(h, cl2) ** 2
    both = np.asarray(cl1, np.int64) * (int(np.max(cl2)) + 1) + np.asarray(cl2, np.int64)
    v12 = se_cl(h, both) ** 2
    v = v1 + v2 - v12
    return (float(np.sqrt(v)) if v > 0 else np.nan), v1, v2, v12

# 層 = u の 10 分位（c75 と同一: 全 16 年プールで固定）
def deciles(vals, msk, nq=10):
    e = np.nanquantile(vals[msk], np.linspace(0, 1, nq + 1)); e[0] = -np.inf; e[-1] = np.inf
    Q = np.full(len(vals), -1, np.int64)
    fin = np.isfinite(vals)
    Q[fin] = np.clip(np.searchsorted(e, vals[fin], side="right") - 1, 0, nq - 1)
    return Q, e
Q, _ = deciles(u, BASE)
QB, _ = deciles(b_f, BASE)
QUB = Q * 10 + QB; QUB[Q < 0] = -1

don_mon = (np.asarray(day_tw) // 30).astype(np.int64)   # donor 約 1 か月ブロック

# ================= R1: クラスタの水準（B1） =================
say("")
say("## R1 — 主セルの se は日クラスタで足りるか（私の核心仮説 B1: 1 親 16 双子が b・risk・side を完全継承）")
say("")
say("| 窓 | 推定子 | Δx pp | se(day) | t(day) | se(parent) | t(parent) | **se(二元)** | **t(二元)** | se(donor月) | t(donor月) | nd_day | n_par |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
R1 = {}
for wn, wm in (("在 2010-2020", IN), ("外 2021-26H1", OUTW), ("近年 2024-26H1", (yr_tw >= 2024) & BASE)):
    dn, hn, n1, n0 = infl_diff(x_tw, near, wm)
    ds, hs, dqs, cov = infl_strat(x_tw, near, wm, Q)
    for nm, (dd, hh) in (("naive", (dn, hn)), ("u 層化", (ds, hs))):
        s_day = se_cl(hh, day_tw); s_par = se_cl(hh, PAR)
        s_two, v1, v2, v12 = se_two(hh, day_tw, PAR)
        s_mon = se_cl(hh, don_mon)
        nd = len(np.unique(day_tw[hh != 0])); npar = len(np.unique(PAR[hh != 0]))
        R1[(wn, nm)] = dict(d=dd, day=s_day, par=s_par, two=s_two)
        say(f"| {wn} | {nm} | **{100*dd:+.2f}** | {100*s_day:.3f} | **{dd/s_day:+.2f}** | {100*s_par:.3f} | {dd/s_par:+.2f} | "
            f"**{100*s_two:.3f}** | **{dd/s_two:+.2f}** | {100*s_mon:.3f} | {dd/s_mon:+.2f} | {nd} | {npar} |")
say("")
say("較正（過大補正でないことの対照）= **無作為群分け 5 回**（near と同数・同じ 4 クラスタ）")
say("")
say("| 回 | Δx pp | t(day) | t(parent) | **t(二元)** | t(donor月) |")
say("|---|---|---|---|---|---|")
tt = {"day": [], "par": [], "two": [], "mon": []}
sel_in = np.flatnonzero(IN); k_in = int(round(near[IN].mean() * len(sel_in)))
for r in range(5):
    gr = np.zeros(len(x_tw), bool); gr[rng.choice(sel_in, k_in, replace=False)] = True
    dd, hh, _, _ = infl_diff(x_tw, gr, IN)
    a = se_cl(hh, day_tw); bb_ = se_cl(hh, PAR); cc, _, _, _ = se_two(hh, day_tw, PAR); ee = se_cl(hh, don_mon)
    tt["day"].append(dd/a); tt["par"].append(dd/bb_); tt["two"].append(dd/cc); tt["mon"].append(dd/ee)
    say(f"| {r+1} | {100*dd:+.2f} | {dd/a:+.2f} | {dd/bb_:+.2f} | **{dd/cc:+.2f}** | {dd/ee:+.2f} |")
say(f"- 無作為群 |t| 平均: day {np.mean(np.abs(tt['day'])):.2f}／parent {np.mean(np.abs(tt['par'])):.2f}／**二元 {np.mean(np.abs(tt['two'])):.2f}**／donor月 {np.mean(np.abs(tt['mon'])):.2f}")

# 親レベル相関の直接測定: 親内 ICC（x と near）
def icc(v, msk):
    vv = np.asarray(v, float)[msk]; pp = PAR[msk]
    _, inv = np.unique(pp, return_inverse=True); nc = inv.max() + 1
    cnt = np.bincount(inv, minlength=nc); ssum = np.bincount(inv, weights=vv, minlength=nc)
    gm = vv.mean(); mi = ssum / np.maximum(cnt, 1)
    sb = float((cnt * (mi - gm) ** 2).sum() / max(len(vv) - 1, 1))
    st = float(((vv - gm) ** 2).sum() / max(len(vv) - 1, 1))
    kbar = cnt.mean()
    # Fisher 風: ICC ≈ (MSB - MSW)/(MSB + (k-1)MSW)
    msb = sb * (len(vv) - 1) / max(nc - 1, 1)
    msw = (st * (len(vv) - 1) - sb * (len(vv) - 1)) / max(len(vv) - nc, 1)
    return (msb - msw) / max(msb + (kbar - 1) * msw, 1e-12)
say(f"- 親内 ICC（在）: x {icc(x_tw, IN):+.4f}／near {icc(near.astype(float), IN):+.4f}／u {icc(np.nan_to_num(u), IN):+.4f}（near と u は親継承の幾何を含むので高いはず）")

# ================= R2: 分解の到達可能域（B2） =================
say("")
say("## R2 — H75-1 (iii) は走る前から達成可能だったか（組成項 = Δw と d̄ の共分散）")
_, h_all, dq_all, _ = infl_strat(x_tw, near, BASE, Q)
dbar = {L: v[0] for L, v in dq_all.items()}
tin = int(IN.sum()); tout = int(OUTW.sum())
wi = {L: (IN & (Q == L)).sum() / tin for L in dbar}
wo = {L: (OUTW & (Q == L)).sum() / tout for L in dbar}
dw = np.array([wi[L] - wo[L] for L in sorted(dbar)])
db = np.array([dbar[L] for L in sorted(dbar)])
comp = float((dw * db).sum())
gn = R1[("在 2010-2020", "naive")]["d"] - R1[("外 2021-26H1", "naive")]["d"]
gs = R1[("在 2010-2020", "u 層化")]["d"] - R1[("外 2021-26H1", "u 層化")]["d"]
# 並べ替え最大/最小（rearrangement inequality: ΣΔw=0 なので中心化不要）
mx = float((np.sort(dw) * np.sort(db)[::-1]).sum()); mn = float((np.sort(dw) * np.sort(db)).sum())
tv = float(np.abs(dw).sum() / 2)
# 組成項の se（層内 d̄ の影響関数から・層間 cov 込み）
hc = np.zeros(len(x_tw))
for i, L in enumerate(sorted(dbar)):
    sel = np.flatnonzero(BASE & (Q == L)); g1 = sel[near[sel]]; g0 = sel[~near[sel]]
    m1 = x_tw[g1].mean(); m0 = x_tw[g0].mean()
    hc[g1] += dw[i] * (x_tw[g1] - m1) / len(g1); hc[g0] += -dw[i] * (x_tw[g0] - m0) / len(g0)
se_comp = se_cl(hc, day_tw); se_comp2, _, _, _ = se_two(hc, day_tw, PAR)
say(f"- gap_naive **{100*gn:+.2f} pp**／gap_strat {100*gs:+.2f} pp／組成項 **{100*comp:+.2f} pp**（c75 の −0.02 の再現）")
say(f"- 組成項の **到達可能域**（観測 Δw と観測 d̄ の並べ替え全体）= [{100*mn:+.3f}, {100*mx:+.3f}] pp・総変動 Σ|Δw|/2 = {100*tv:.2f}%")
say(f"- (iii) が要求する大きさ = |gap_naive|/2 = **{100*abs(gn)/2:.2f} pp** → 到達可能域に入るか: **{bool(mn <= -abs(gn)/2 or mx >= abs(gn)/2)}**")
say(f"- 組成項の se = {100*se_comp:.3f} pp（day）／{100*se_comp2:.3f} pp（二元）→ 95% CI 約 [{100*(comp-1.96*se_comp2):+.3f}, {100*(comp+1.96*se_comp2):+.3f}] pp "
    f"＝ gap の [{100*(comp-1.96*se_comp2)/gn*100:+.0f}%, {100*(comp+1.96*se_comp2)/gn*100:+.0f}%]")
say("")
say("### R2 陽性対照 — 真に層依存な効果を注入して分解が組成項に帰属できるか")
say("")
say("| 注入 | gap_naive pp | gap_strat pp | 組成項 pp | 組成比 % | 判定 |")
say("|---|---|---|---|---|---|")
for nm, qs, mag in (("q0–q2 に −4 pp", (0, 1, 2), -0.04), ("q7–q9 に −4 pp", (7, 8, 9), -0.04), ("q0–q2 に −12 pp", (0, 1, 2), -0.12)):
    xi = x_tw.copy()
    hit = BASE & near & np.isin(Q, qs)
    nflip = int(round(abs(mag) * hit.sum()))
    cand = np.flatnonzero(hit & (x_tw < 0))  # SL 側を TP へ（= Δx を上げる）→ 符号は mag に合わせる
    cand2 = np.flatnonzero(hit & (x_tw > 0))
    pick = rng.choice(cand2 if mag < 0 else cand, min(nflip, len(cand2 if mag < 0 else cand)), replace=False)
    xi[pick] = (0.0 - q_f[pick]) if mag < 0 else (1.0 - q_f[pick])
    din_, _, _, _ = infl_diff(xi, near, IN); dout_, _, _, _ = infl_diff(xi, near, OUTW)
    dis_, _, _, _ = infl_strat(xi, near, IN, Q); dos_, _, _, _ = infl_strat(xi, near, OUTW, Q)
    _, _, dqi, _ = infl_strat(xi, near, BASE, Q)
    dbi = np.array([dqi[L][0] for L in sorted(dqi)])
    ci = float((dw * dbi).sum()); gni = din_ - dout_; gsi = dis_ - dos_
    say(f"| {nm} | {100*gni:+.2f} | {100*gsi:+.2f} | {100*ci:+.3f} | {100*ci/gni if gni!=0 else np.nan:+.1f} | "
        f"{'組成に帰属できる' if abs(ci) >= abs(gni)/2 else '**帰属できない（分解に検出力なし）**'} |")

# ================= R3: 別の組成変数（B3） =================
say("")
say("## R3 — 「減衰は組成でない」は u 限定の主張か（別の Z で同じ分解・B3）")
say("")
say("| Z（10 分位） | 在 Δx strat pp (t day) | 外 Δx strat pp | gap_strat pp | **組成項 pp** | 組成比 % | 到達可能域 pp | Σ\\|Δw\\|/2 % |")
say("|---|---|---|---|---|---|---|---|")
Zs = [("u = b·risk/R6（c75）", u), ("b（壁幅）", b_f), ("risk USD", rk_f), ("R6 bp", R6bp), ("jh（JST 時）", jh.astype(float)[PAR] if False else rp(jh.astype(float)))]
for zn, zv in Zs:
    Qz, _ = deciles(np.asarray(zv, float), BASE)
    dzi, _, _, _ = infl_strat(x_tw, near, IN, Qz); dzo, _, _, _ = infl_strat(x_tw, near, OUTW, Qz)
    _, hzz, dqz, _ = infl_strat(x_tw, near, BASE, Qz)
    ls = sorted(dqz)
    dwz = np.array([(IN & (Qz == L)).sum() / tin - (OUTW & (Qz == L)).sum() / tout for L in ls])
    dbz = np.array([dqz[L][0] for L in ls])
    cz = float((dwz * dbz).sum()); gsz = dzi - dzo
    mxz = float((np.sort(dwz) * np.sort(dbz)[::-1]).sum()); mnz = float((np.sort(dwz) * np.sort(dbz)).sum())
    dz_, hz_, _, _ = infl_diff(x_tw, near, IN)
    say(f"| {zn} | {100*dzi:+.2f} | {100*dzo:+.2f} | {100*gsz:+.2f} | **{100*cz:+.3f}** | {100*cz/gn:+.1f} | "
        f"[{100*mnz:+.3f}, {100*mxz:+.3f}] | {100*np.abs(dwz).sum()/2:.2f} |")
# u×b 二重層化（100 セル）
dzi, _, _, _ = infl_strat(x_tw, near, IN, QUB); dzo, _, _, _ = infl_strat(x_tw, near, OUTW, QUB)
_, _, dqz, _ = infl_strat(x_tw, near, BASE, QUB); ls = sorted(dqz)
dwz = np.array([(IN & (QUB == L)).sum() / tin - (OUTW & (QUB == L)).sum() / tout for L in ls])
dbz = np.array([dqz[L][0] for L in ls]); cz = float((dwz * dbz).sum())
mxz = float((np.sort(dwz) * np.sort(dbz)[::-1]).sum()); mnz = float((np.sort(dwz) * np.sort(dbz)).sum())
say(f"| u×b 100 セル | {100*dzi:+.2f} | {100*dzo:+.2f} | {100*(dzi-dzo):+.2f} | **{100*cz:+.3f}** | {100*cz/gn:+.1f} | [{100*mnz:+.3f}, {100*mxz:+.3f}] | {100*np.abs(dwz).sum()/2:.2f} |")

# ================= R4/R5/R6: 2010-15 局在 =================
say("")
say("## R4 — 2010-15 局在は データ品質（stale bid / flat 足）で作れるか")
ERAS = [("2010-15", (yr_tw <= 2015)), ("2016-20", (yr_tw >= 2016) & (yr_tw <= 2020)),
        ("2021-23", (yr_tw >= 2021) & (yr_tw <= 2023)), ("2024-26H1", yr_tw >= 2024)]
say("")
say("| era | n | 直前 72 本 flat 率 中央値 % | p90 % | f72 = 0 の比率 % | near 率 % | R6 bp 中央値 | risk 中央値 |")
say("|---|---|---|---|---|---|---|---|")
for en, em in ERAS:
    m = em & BASE
    say(f"| {en} | {int(m.sum())} | {100*np.nanmedian(f72_tw[m]):.2f} | {100*np.nanquantile(f72_tw[m],0.9):.2f} | "
        f"{100*np.mean(f72_tw[m]==0):.1f} | {100*near[m].mean():.2f} | {np.nanmedian(R6bp[m]):.1f} | {np.median(rk_f[m]):.2f} |")
thr = float(np.nanmedian(f72_tw[(yr_tw >= 2021) & BASE]))
say("")
say(f"低 flat 部分集合の閾値 = 2021-26 の f72 中央値 **{100*thr:.2f}%** 以下")
say("")
say("| era | 推定子 | 全体 Δx pp (t day / t 二元) | **低 flat のみ Δx pp (t day / t 二元)** | n 低flat | 高 flat のみ Δx pp (t) |")
say("|---|---|---|---|---|---|")
LOWF = np.nan_to_num(f72_tw, nan=1.0) <= thr
for en, em in ERAS:
    for nm, fn, arg in (("naive", infl_diff, None), ("u 層化", infl_strat, Q)):
        def mk(msk):
            if arg is None:
                dd, hh, _, _ = infl_diff(x_tw, near, msk)
            else:
                dd, hh, _, _ = infl_strat(x_tw, near, msk, arg)
            if not np.isfinite(dd): return None
            a = se_cl(hh, day_tw); c2, _, _, _ = se_two(hh, day_tw, PAR)
            return dd, dd / a, (dd / c2 if np.isfinite(c2) else np.nan)
        A = mk(em & BASE); B = mk(em & BASE & LOWF); C = mk(em & BASE & ~LOWF)
        f = lambda r: "—" if r is None else f"{100*r[0]:+.2f} ({r[1]:+.2f} / {r[2]:+.2f})"
        say(f"| {en} | {nm} | {f(A)} | **{f(B)}** | {int((em & BASE & LOWF).sum())} | {f(C)} |")

say("")
say("## R5 — era の選択補正（era ラベルを日クラスタ単位で置換・B=400）")
days_u = np.unique(day_tw[BASE])
era_of_day = np.zeros(len(days_u), np.int64)
for i, (en, em) in enumerate(ERAS):
    dd = np.unique(day_tw[em & BASE]); era_of_day[np.isin(days_u, dd)] = i
pos = {dv: i for i, dv in enumerate(days_u)}
didx = np.full(len(x_tw), -1, np.int64)
mb = np.flatnonzero(BASE); didx[mb] = np.searchsorted(days_u, day_tw[mb])
obs = []
for i, (en, em) in enumerate(ERAS):
    dd, hh, _, _ = infl_diff(x_tw, near, em & BASE); obs.append(dd / se_cl(hh, day_tw))
obs_max = float(np.nanmax(np.abs(obs)))
B = 400; nullmax = np.empty(B)
for bi in range(B):
    perm = rng.permutation(era_of_day)
    lab = np.where(didx >= 0, perm[np.maximum(didx, 0)], -1)
    ts_ = []
    for i in range(4):
        m = BASE & (lab == i)
        dd, hh, _, _ = infl_diff(x_tw, near, m)
        ts_.append(abs(dd / se_cl(hh, day_tw)) if np.isfinite(dd) else 0.0)
    nullmax[bi] = max(ts_)
pv = float((nullmax >= obs_max).mean())
say(f"- 実測 4 era の t = {', '.join(f'{v:+.2f}' for v in obs)}（max|t| **{obs_max:.2f}**）")
say(f"- 置換帰無 max|t|: 中央値 {np.median(nullmax):.2f}・90% {np.quantile(nullmax,0.9):.2f}・95% {np.quantile(nullmax,0.95):.2f} → **選択補正 p = {pv:.4f}**（B={B}）")

say("")
say("## R6 — 交互分割（候補 147）: 2010-15 の内部で奇年/偶年・奇月/偶月")
say("")
say("| 部分集合 | n | Δx pp | t(day) | t(二元) |")
say("|---|---|---|---|---|")
SUB = [("2010-15 全体", (yr_tw <= 2015)), ("2010-15 奇年", (yr_tw <= 2015) & (yr_tw % 2 == 1)),
       ("2010-15 偶年", (yr_tw <= 2015) & (yr_tw % 2 == 0)), ("2010-15 奇月", (yr_tw <= 2015) & (mon_tw % 2 == 1)),
       ("2010-15 偶月", (yr_tw <= 2015) & (mon_tw % 2 == 0)),
       ("全 16y 奇年", (yr_tw % 2 == 1)), ("全 16y 偶年", (yr_tw % 2 == 0))]
for sn, sm in SUB:
    m = sm & BASE
    dd, hh, _, _ = infl_diff(x_tw, near, m)
    a = se_cl(hh, day_tw); c2, _, _, _ = se_two(hh, day_tw, PAR)
    say(f"| {sn} | {int(m.sum())} | **{100*dd:+.2f}** | {dd/a:+.2f} | **{dd/c2 if np.isfinite(c2) else np.nan:+.2f}** |")

np.savez_compressed(CACHE, Jf=Jf, RS=RS, PAR=PAR, day_tw=day_tw, yr_tw=yr_tw, mon_tw=mon_tw,
                    x_tw=x_tw, q_f=q_f, b_f=b_f, rk_f=rk_f, sg_f=sg_f, ft_f=ft_f, T_tw=T_tw,
                    hx=hx, lx=lx, R6=R6, u=u, near=near, ok=ok, dec_tw=dec_tw, f72_tw=f72_tw, R6bp=R6bp)
say("")
say(f"（所要 {time.time()-t0:.0f} s・キャッシュ {os.path.basename(CACHE)} を書いた）")
