"""[反証レーン 2026-12-01 / E] 標的 = cycle75（12:41）の生き残り主張を、A〜D 走より**harsh な 3 本**で壊す。
  E1 事実 2 / H75-1「組成説は決定的に FAIL（重みシフト項 1.7%）」
      → A 走 R2 は「(iii) は到達不能＝情報ゼロ」と壊したが、R3 の u×b（到達域 ±2.3 pp）では到達可能だった。
        決着のため **多変量 625 セル（u×b×risk×R6bp の各 5 分位）** で同じ分解をやる。
        これは単一 Z でなく「near を決める幾何の同時分布」そのものの組成テスト＝ c75 より強い。
  E2 事実 4「減衰は 2010-15 に局在（−1.83 pp t −3.39）」
      → A 走 R5 / C 走 T4 は **c75 が選んだ 4 era だけ**の max|t| で補正した（p 0.13 / 0.0125）。
        しかし「2010-15」という窓は**選ばれた窓**である。全**連続年窓（長さ≥4・105 本）× 2 推定子 = 210 検定**の
        max|t| で選択補正する。日クラスタ単位で年ラベルを置換・B=1000。
  E3 候補 157「雑音の床」＝ c73 主セルの「正しい t は −1.84」
      → B 走 S2 の χ²_8 CI を**モンテカルロで独立に検証**し、真の σ_design=0 の下での
        偽陽性率・t の劣化量・点推定 −1.84 の再現可能性を直接測る（腕の相関 ρ̄=0.169 を入れる）。

== 走る前に書いた私の核心仮説（外れたら c75 に有利と記録する） ==
F1: **多変量 625 セルなら組成項が gap の 50% を超える。** 理由 = c75 事実 1 は b̄ 1.108→1.588・risk 3.38→4.83 USD・
    near 率 21.5→12.5% と報告している。u は b と R6 が同方向に動くので**相殺して動かない**合成量であり、
    組成の本体（b と risk の同時分布シフト）を u 10 分位は見ていない。同時分布で層化すれば組成が出るはず。
F2: **「2010-15 局在」は窓選択の産物。** 全連続窓 210 検定の max|t| 帰無は 4 era 帰無よりはるかに右に寄るので、
    T4 の p 0.0125 は 0.05 を超えるはず。かつ観測 argmax 窓が 2010-15 でないなら c75 の記述自体が誤り。
F3: **「正しい t は −1.84」は再現不能。** 真の σ_design=0 でも 9 腕 df=8 の正部分推定量は σ̂>0 を 35-40% 出し、
    その時の「床補正 t」は −1.8 付近に落ちる。つまり −1.84 は**帰無からも出る値**＝情報ゼロ。

== 事前固定（破断条件・この docstring を書いてから数字を見る） ==
E1: **破断 = 625 セル分解で |組成項| ≥ |gap_naive|/2（0.58 pp）**。|組成項| ≥ 25% でも「u 限定」と格下げ。
    **c75 に有利と記録する条件 = 到達可能域 max|組成項| ≥ 0.58 pp（＝検定が到達可能）かつ 実測 |組成項| < 25%**。
    セル被覆率（min_cell=10 で残る母数の割合）を必ず印字。被覆 < 70% なら判定不能とする。
E2: **破断 = 全連続窓 210 検定の max|t| 選択補正 p > 0.05**。
    併記 = 観測 argmax 窓・4 era 家族での再現（T4 の 0.0125）・帰無の単セル t の中心（c74 の教訓）。
    **c75 に有利 = p ≤ 0.05 かつ argmax 窓が 2010-15 を含む**。
E3: **破断 = 真の σ_design=0 の帰無で「床補正 t ≤ −1.84」が 5% 以上の確率で出る**（＝ −1.84 は帰無と区別不能）。
    併記 = σ̂_design>0 の率・E[σ̂_design | 真 0]・床補正 t の 5-95% 域・χ²_8 CI の MC 検証。
データ = A 走キャッシュ data/refute_c75_twins.npz のみ（c75/c73 と同一双子・seed 20261201）。
M5 scan なし・MT5 なし・外部通信なし・発注なし・本番非編集。書込は data/refute_c75_window_scan.md のみ。
"""
import os, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
OUT = os.path.join(DATA, "refute_c75_window_scan.md")
SEED = 20261201
L_ = []
def say(s=""):
    print(s)
    L_.append(s)
def flush():
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")

z = np.load(os.path.join(DATA, "refute_c75_twins.npz"))
x = z["x_tw"].astype(float); near = z["near"].astype(bool)
yr = z["yr_tw"].astype(np.int64); day = z["day_tw"].astype(np.int64)
u = z["u"].astype(float); b_f = z["b_f"].astype(float); rk = z["rk_f"].astype(float)
R6bp = z["R6bp"].astype(float)
BASE = z["dec_tw"].astype(bool) & z["ok"].astype(bool)

say("# [REFUTE c75 / E] 全連続窓の選択補正・多変量 625 セル組成・雑音の床の MC — 2026-12-01")
say("(scripts/refute_c75_window_scan_e.py・事前固定は docstring が正本・A 走キャッシュ・seed 20261201)")
say("")
say(f"母数（決着 ∧ u 有効）{int(BASE.sum())}・在 2010-20 {int((BASE&(yr<=2020)).sum())}・"
    f"外 2021-26H1 {int((BASE&(yr>=2021)).sum())}・near 率 {100*near[BASE].mean():.2f}%")
say(f"x の値域 = {np.unique(x[BASE])[:4]}（0/1 なら Δx は pp）・年 {yr[BASE].min()}..{yr[BASE].max()}")

# =====================================================================
# 共通: 日 × 層 の十分統計量テーブル（窓は「日の集合」なので窓/置換を O(n_days) で回せる）
# =====================================================================
def day_cell_table(msk, strat, nq):
    """返り値: n1,n0,s1,s0 の [n_days, nq] 配列と、日ごとの年。"""
    idx = np.flatnonzero(msk & (strat >= 0))
    ud, inv = np.unique(day[idx], return_inverse=True)
    nd = len(ud); q = strat[idx]
    lin = inv * nq + q
    n1 = np.bincount(lin, weights=near[idx].astype(float), minlength=nd * nq).reshape(nd, nq)
    nt = np.bincount(lin, minlength=nd * nq).reshape(nd, nq)
    n0 = nt - n1
    s1 = np.bincount(lin, weights=x[idx] * near[idx], minlength=nd * nq).reshape(nd, nq)
    st = np.bincount(lin, weights=x[idx], minlength=nd * nq).reshape(nd, nq)
    s0 = st - s1
    yd = np.zeros(nd, np.int64)
    yd[inv] = yr[idx]
    return n1, n0, s1, s0, yd

def est_from_table(n1, n0, s1, s0, dsel, stratified, min_cell=10):
    """層固定重み（dsel 内で算出）の差 d と 日クラスタ se。dsel = 日のブール。"""
    A1 = n1[dsel]; A0 = n0[dsel]; B1 = s1[dsel]; B0 = s0[dsel]
    N1 = A1.sum(0); N0 = A0.sum(0); S1 = B1.sum(0); S0 = B0.sum(0)
    if not stratified:
        t1 = N1.sum(); t0 = N0.sum()
        if t1 < 10 or t0 < 10: return np.nan, np.nan, 0, 0
        m1 = S1.sum() / t1; m0 = S0.sum() / t0
        agg = (B1.sum(1) - A1.sum(1) * m1) / t1 - (B0.sum(1) - A0.sum(1) * m0) / t0
        se = np.sqrt((agg ** 2).sum())
        return m1 - m0, se, int(t1), int(t0)
    ok = (N1 >= min_cell) & (N0 >= min_cell)
    if not ok.any(): return np.nan, np.nan, 0, 0
    nq_ = (N1 + N0) * ok
    w = nq_ / nq_.sum()
    m1 = np.where(ok, S1 / np.maximum(N1, 1), 0.0); m0 = np.where(ok, S0 / np.maximum(N0, 1), 0.0)
    d = float((w * (m1 - m0)).sum())
    c1 = np.where(ok, w / np.maximum(N1, 1), 0.0); c0 = np.where(ok, w / np.maximum(N0, 1), 0.0)
    agg = ((B1 - A1 * m1) * c1).sum(1) - ((B0 - A0 * m0) * c0).sum(1)
    se = float(np.sqrt((agg ** 2).sum()))
    return d, se, int(N1.sum()), int(N0.sum())

def deciles(vals, msk, nq=10):
    e = np.nanquantile(vals[msk], np.linspace(0, 1, nq + 1)); e[0] = -np.inf; e[-1] = np.inf
    Q = np.full(len(vals), -1, np.int64); fin = np.isfinite(vals)
    Q[fin] = np.clip(np.searchsorted(e, vals[fin], side="right") - 1, 0, nq - 1)
    return Q

Q10 = deciles(u, BASE, 10)
Q1 = np.zeros(len(u), np.int64)           # 非層化用のダミー単一層

# 再現確認（c75 / A 走 と一致するか）
n1a, n0a, s1a, s0a, yda = day_cell_table(BASE, Q1, 1)
n1b, n0b, s1b, s0b, ydb = day_cell_table(BASE, Q10, 10)
say("")
say("## E0 — 日×層 十分統計量による再現（c75 / A 走 の数字と一致するか）")
say("")
say("| 窓 | 推定子 | Δx pp | se pp | t | c75 の値 |")
say("|---|---|---|---|---|---|")
REF = {("在 2010-2020", "naive"): "-0.98 / -2.86", ("在 2010-2020", "u 層化"): "-1.18 / -2.89",
       ("外 2021-26H1", "naive"): "+0.18 / +0.41", ("外 2021-26H1", "u 層化"): "+0.33 / +0.63",
       ("2010-15", "naive"): "-1.20 / -2.66", ("2010-15", "u 層化"): "-1.83 / -3.39"}
WINS = [("在 2010-2020", (2010, 2020)), ("外 2021-26H1", (2021, 2026)), ("2010-15", (2010, 2015))]
for nm, (y0, y1) in WINS:
    for lab, strat in (("naive", False), ("u 層化", True)):
        tb = (n1b, n0b, s1b, s0b, ydb) if strat else (n1a, n0a, s1a, s0a, yda)
        dsel = (tb[4] >= y0) & (tb[4] <= y1)
        d, se, _, _ = est_from_table(tb[0], tb[1], tb[2], tb[3], dsel, strat)
        say(f"| {nm} | {lab} | **{100*d:+.2f}** | {100*se:.3f} | **{d/se:+.2f}** | {REF[(nm, lab)]} |")
flush()

# =====================================================================
# E1 — 多変量 625 セル（u×b×risk×R6bp の 5 分位）での組成分解
# =====================================================================
say("")
say("## E1 — 多変量 625 セル組成分解（F1: u は合成量で組成の本体を見ていない）")
say("")
IN = BASE & (yr <= 2020); OW = BASE & (yr >= 2021)

def q5(v):
    return deciles(v, BASE, 5)
QM = q5(u) * 125 + q5(b_f) * 25 + q5(rk) * 5 + q5(R6bp)
QM[(q5(u) < 0)] = -1

def decomp(strat, msk_in, msk_out, min_cell=10):
    """Oaxaca 型: gap = Σ(w_in-w_out)·d̄ + Σ w̄·(d_in-d_out)。到達可能域も返す。"""
    labs = np.unique(strat[(msk_in | msk_out) & (strat >= 0)])
    rows = []
    for L in labs:
        c = (strat == L)
        for m in (msk_in, msk_out):
            sel = c & m
            n1 = int((sel & near).sum()); n0 = int((sel & ~near).sum())
            if n1 < min_cell or n0 < min_cell: break
        else:
            si = c & msk_in; so = c & msk_out
            d_i = x[si & near].mean() - x[si & ~near].mean()
            d_o = x[so & near].mean() - x[so & ~near].mean()
            rows.append((L, int(si.sum()), int(so.sum()), d_i, d_o))
    if not rows: return None
    ni = np.array([r[1] for r in rows], float); no = np.array([r[2] for r in rows], float)
    di = np.array([r[3] for r in rows]); do = np.array([r[4] for r in rows])
    wi = ni / ni.sum(); wo = no / no.sum()
    dbar = 0.5 * (di + do); wbar = 0.5 * (wi + wo)
    comp = float(((wi - wo) * dbar).sum()); within = float((wbar * (di - do)).sum())
    gap_strat = comp + within
    dw = wi - wo
    hi = float(np.sort(dw) @ np.sort(dbar)); lo = float(np.sort(dw) @ np.sort(dbar)[::-1])
    cov_in = ni.sum() / max(int(msk_in.sum()), 1); cov_out = no.sum() / max(int(msk_out.sum()), 1)
    return dict(k=len(rows), comp=comp, within=within, gap=gap_strat, hi=hi, lo=lo,
                tv=float(np.abs(dw).sum() / 2), cov_in=cov_in, cov_out=cov_out)

gap_naive = (x[IN & near].mean() - x[IN & ~near].mean()) - (x[OW & near].mean() - x[OW & ~near].mean())
say(f"gap_naive = **{100*gap_naive:+.2f} pp**（c75 の −1.16 の再現）／(iii) が要求する組成 = **{abs(100*gap_naive)/2:.2f} pp**")
say("")
say("| 層 Z | セル数 k | 被覆 在/外 % | gap_strat pp | **組成項 pp** | 組成比 % | 層内項 pp | 到達可能域 pp | Σ\\|Δw\\|/2 % | 到達可能？ |")
say("|---|---|---|---|---|---|---|---|---|---|")
E1 = {}
for nm, S in (("u 10 分位（c75 主セル）", Q10), ("u×b×risk×R6bp 625 セル（新）", QM)):
    r = decomp(S, IN, OW)
    if r is None:
        say(f"| {nm} | — | — | 判定不能 | | | | | | |"); continue
    E1[nm] = r
    reach = max(abs(r["hi"]), abs(r["lo"])) >= abs(gap_naive) / 2
    say(f"| {nm} | {r['k']} | {100*r['cov_in']:.1f}/{100*r['cov_out']:.1f} | {100*r['gap']:+.2f} | "
        f"**{100*r['comp']:+.3f}** | {r['comp']/gap_naive*100:+.2f} | {100*r['within']:+.2f} | "
        f"[{100*r['hi']:+.3f}, {100*r['lo']:+.3f}] | {100*r['tv']:.2f} | **{reach}** |")
say("")
say("### E1 陽性対照 — 「gap が 100% 組成」の世界を作って分解が返すか（A 走 R2 の対照より正しい形）")
say("")
say("外窓の層内効果を**在窓の値に強制**（d_out,q := d_in,q）＝ gap は定義上すべて組成。分解の恒等式が成立するか。")
say("")
say("| 層 Z | 強制後 gap pp | 強制後 組成項 pp | 組成比 % | 判定 |")
say("|---|---|---|---|---|")
for nm, S in (("u 10 分位", Q10), ("625 セル", QM)):
    if nm == "u 10 分位": S_ = Q10
    labs = np.unique(S[(IN | OW) & (S >= 0)])
    rows = []
    for L in labs:
        c = (S == L); si = c & IN; so = c & OW
        if (si & near).sum() < 10 or (si & ~near).sum() < 10 or (so & near).sum() < 10 or (so & ~near).sum() < 10:
            continue
        d_i = x[si & near].mean() - x[si & ~near].mean()
        rows.append((int(si.sum()), int(so.sum()), d_i, d_i))   # d_out := d_in
    ni = np.array([r[0] for r in rows], float); no = np.array([r[1] for r in rows], float)
    di = np.array([r[2] for r in rows]); do = np.array([r[3] for r in rows])
    wi = ni / ni.sum(); wo = no / no.sum()
    comp = float(((wi - wo) * 0.5 * (di + do)).sum()); within = float((0.5 * (wi + wo) * (di - do)).sum())
    g = comp + within
    say(f"| {nm} | {100*g:+.3f} | **{100*comp:+.3f}** | {comp/g*100 if g!=0 else float('nan'):+.1f} | "
        f"{'分解は厳密（組成 100%・層内 0）' if abs(within) < 1e-12 else '恒等式が壊れている'} |")
flush()

# =====================================================================
# E2 — 全連続年窓（長さ≥4）× 2 推定子 の max|t| 選択補正
# =====================================================================
say("")
say("## E2 — 「2010-15 局在」の**窓選択**補正（全連続年窓 × 2 推定子・日クラスタで年ラベル置換）")
say("")
YS = np.arange(2010, 2027)
CAND = [(y0, y1) for i, y0 in enumerate(YS) for y1 in YS[i:] if (y1 - y0 + 1) >= 4]
ERA4 = [(2010, 2015), (2016, 2020), (2021, 2023), (2024, 2026)]

def all_t(yd_vec, wins, tables):
    out = []
    for (y0, y1) in wins:
        for strat, tb in tables:
            dsel = (yd_vec >= y0) & (yd_vec <= y1)
            d, se, n1, n0 = est_from_table(tb[0], tb[1], tb[2], tb[3], dsel, strat)
            out.append(np.nan if (not np.isfinite(d) or not np.isfinite(se) or se <= 0) else d / se)
    return np.array(out, float)

TB = [(False, (n1a, n0a, s1a, s0a)), (True, (n1b, n0b, s1b, s0b))]
assert np.array_equal(yda, ydb), "日の順序が 2 テーブルで違う"
yd = yda
obs_all = all_t(yd, CAND, TB)
obs_e4 = all_t(yd, ERA4, TB)
k_all = int(np.isfinite(obs_all).sum())
am = int(np.nanargmax(np.abs(obs_all)))
aw = CAND[am // 2]; ae = "u 層化" if (am % 2) else "naive"
say(f"検定数 = 連続窓 {len(CAND)} × 2 推定子 = **{len(obs_all)}**（有効 {k_all}）・長さ≥4 年")
say(f"観測 max|t| = **{np.nanmax(np.abs(obs_all)):.2f}**（窓 **{aw[0]}-{aw[1]}**・推定子 **{ae}**）")
say(f"4 era 家族（c75/T4）の観測 max|t| = **{np.nanmax(np.abs(obs_e4)):.2f}**")

rng = np.random.default_rng(SEED)
B = 1000
mx_all = np.empty(B); mx_e4 = np.empty(B); cell_t = []
for bi in range(B):
    yp = rng.permutation(yd)
    ta = all_t(yp, CAND, TB); te = all_t(yp, ERA4, TB)
    mx_all[bi] = np.nanmax(np.abs(ta)); mx_e4[bi] = np.nanmax(np.abs(te))
    if bi < 200: cell_t.append(te)
cell_t = np.concatenate(cell_t)
p_all = float((mx_all >= np.nanmax(np.abs(obs_all))).mean())
p_e4 = float((mx_e4 >= np.nanmax(np.abs(obs_e4))).mean())
say("")
say("| 家族 | 検定数 | 観測 max\\|t\\| | 帰無 max\\|t\\| 中央値 | 90% | 95% | 最大 | **選択補正 p** |")
say("|---|---|---|---|---|---|---|---|")
say(f"| **全連続窓 ×2 推定子（新・E2）** | {len(obs_all)} | **{np.nanmax(np.abs(obs_all)):.2f}** | "
    f"{np.median(mx_all):.2f} | {np.quantile(mx_all,0.90):.2f} | {np.quantile(mx_all,0.95):.2f} | "
    f"{mx_all.max():.2f} | **{p_all:.4f}** |")
say(f"| 4 era ×2 推定子（c75 の家族・T4 相当） | {len(obs_e4)} | **{np.nanmax(np.abs(obs_e4)):.2f}** | "
    f"{np.median(mx_e4):.2f} | {np.quantile(mx_e4,0.90):.2f} | {np.quantile(mx_e4,0.95):.2f} | "
    f"{mx_e4.max():.2f} | **{p_e4:.4f}** |")
say("")
say(f"- 帰無の**単セル** t（最初 200 置換・4 era ×2）: 中心 **{np.nanmean(cell_t):+.3f}**・sd **{np.nanstd(cell_t):.3f}**"
    f"（c74 の教訓: 帰無の中心は 0 でない。出所 = 16 年プールの非ゼロ）")
say("")
say("### E2b — 2010-15 窓そのものの t と、長さ別の観測 max|t|（局在の形）")
say("")
say("| 窓長 | 窓数 | 観測 max\\|t\\| | argmax 窓 | 帰無 95%（その長さのみ） |")
say("|---|---|---|---|---|")
for L in (4, 6, 8, 11, 17):
    sub = [(i, w) for i, w in enumerate(CAND) if (w[1] - w[0] + 1) == L]
    if not sub: continue
    ii = np.array([i * 2 + j for i, _ in sub for j in (0, 1)])
    vals = np.abs(obs_all[ii]); k = int(np.nanargmax(vals))
    w = sub[k // 2][1]; e = "u 層化" if (k % 2) else "naive"
    nullmx = np.array([np.nanmax(np.abs(all_t(rng.permutation(yd), [w_ for _, w_ in sub], TB))) for _ in range(150)])
    say(f"| {L} 年 | {len(sub)} | **{np.nanmax(vals):.2f}** | {w[0]}-{w[1]}（{e}） | {np.quantile(nullmx,0.95):.2f} |")
flush()

# =====================================================================
# E3 — 雑音の床の MC（候補 157 / 「正しい t は −1.84」）
# =====================================================================
say("")
say("## E3 — 「床補正 t = −1.84」は帰無から出る値か（9 腕 df=8 の正部分推定量の MC）")
say("")
D_REAL = -0.0098; SE_REAL = 0.00343      # c73/c75 主セル 在 2010-20（名目 t -2.86）
SE_ARM = 0.0054                          # c75d の床 sqrt(mean se_i^2)
RHO = 0.169                               # B 走 S1 が実測した腕どうしの平均相関
NARM = 9; M = 20000
rg = np.random.default_rng(SEED + 1)

def mc(sig_design):
    com = rg.standard_normal((M, 1)) * (SE_ARM * np.sqrt(RHO))
    ido = rg.standard_normal((M, NARM)) * (SE_ARM * np.sqrt(max(1 - RHO, 0)))
    eps = com + ido
    des = rg.standard_normal((M, NARM)) * sig_design
    d = des + eps
    var = d.var(axis=1, ddof=1)
    s2_naive = np.maximum(0.0, var - SE_ARM ** 2)                       # c75d の式
    floor_ok = SE_ARM ** 2 * (1 - RHO)                                  # cov 込みの正しい床
    s2_ok = np.maximum(0.0, var - floor_ok)
    t_naive = D_REAL / np.sqrt(SE_REAL ** 2 + s2_naive)
    t_ok = D_REAL / np.sqrt(SE_REAL ** 2 + s2_ok)
    return s2_naive, s2_ok, t_naive, t_ok

say("| 真の σ_design pp | σ̂>0 の率 % | E[σ̂] pp | **床補正 t 中央値** | 5% | 95% | P(床補正 t ≤ −1.84) % | P(\\|t\\|<2) % |")
say("|---|---|---|---|---|---|---|---|")
RES = {}
for sd_true in (0.0, 0.0041, 0.0060):
    s2n, s2o, tn, to = mc(sd_true)
    RES[sd_true] = (s2n, tn)
    say(f"| {100*sd_true:.2f}{'（＝真に設計自由度なし）' if sd_true==0 else ''} | {100*(s2n>0).mean():.1f} | "
        f"{100*np.sqrt(s2n).mean():.3f} | **{np.median(tn):+.2f}** | {np.quantile(tn,0.05):+.2f} | "
        f"{np.quantile(tn,0.95):+.2f} | **{100*(tn<=-1.84).mean():.1f}** | {100*(np.abs(tn)<2).mean():.1f} |")
say("")
s2n0, tn0 = RES[0.0]
say(f"- **帰無（真 σ_design=0）で c75d の式が吐く σ̂_design の 95 パーセンタイル = {100*np.sqrt(np.quantile(s2n0,0.95)):.3f} pp**"
    f"（c75d の実測 0.41 pp は帰無の {100*(s2n0 <= 0.0041**2).mean():.1f} パーセンタイル）")
say(f"- cov 込みの正しい床を使うと帰無での σ̂>0 率は {100*(mc(0.0)[1]>0).mean():.1f}%（c75d の式より**悪化**＝床を下げるので）")
say("")
say("### E3b — χ²_8 CI の MC 検証（B 走 S2 の「CI が名目 −2.86 を含む」の独立確認）")
say("")
var_obs = (0.0068) ** 2
from math import sqrt
try:
    from scipy.stats import chi2
    lo = var_obs * 8 / chi2.ppf(0.975, 8); hi = var_obs * 8 / chi2.ppf(0.025, 8)
    src = "scipy chi2"
except Exception:
    ch = rg.chisquare(8, 400000); lo = var_obs * 8 / np.quantile(ch, 0.975); hi = var_obs * 8 / np.quantile(ch, 0.025)
    src = "MC chi2"
for nm, v in (("下限", lo), ("上限", hi)):
    sd_ = sqrt(max(0.0, v - SE_ARM ** 2))
    say(f"- 族 var の 95% CI {nm} → σ_design {100*sd_:.3f} pp → **床補正 t = {D_REAL/sqrt(SE_REAL**2+sd_**2):+.2f}**（{src}）")
say(f"- ＝ 「正しい t は −1.84」の 95% CI は **名目 −2.86 を含む**（族 var の下限で σ_design が 0 に潰れる）")
flush()
say("")
say("## 判定（事前固定の破断条件に対して）")
say("")
r625 = E1.get("u×b×risk×R6bp 625 セル（新）")
if r625:
    reach625 = max(abs(r625["hi"]), abs(r625["lo"])) >= abs(gap_naive) / 2
    share = abs(r625["comp"] / gap_naive)
    v1 = ("**broken**" if abs(r625["comp"]) >= abs(gap_naive) / 2 else
          ("**格下げ（u 限定）**" if share >= 0.25 else "**survived**"))
    say(f"- **E1（F1 = 私の仮説）**: 625 セル 組成項 {100*r625['comp']:+.3f} pp = gap の {100*share:.1f}%・"
        f"到達可能域 ±{100*max(abs(r625['hi']),abs(r625['lo'])):.2f} pp（到達可能 {reach625}）・被覆 "
        f"{100*r625['cov_in']:.1f}/{100*r625['cov_out']:.1f}% → c75 事実 2 は {v1}")
say(f"- **E2（F2 = 私の仮説）**: 全連続窓 ×2 推定子 {len(obs_all)} 検定の選択補正 p = **{p_all:.4f}** "
    f"→ {'**broken**（窓選択の産物）' if p_all > 0.05 else '**survived**（窓選択では説明できない）'}"
    f"・argmax 窓 {aw[0]}-{aw[1]}")
s2n0, tn0 = RES[0.0]
pe3 = float((tn0 <= -1.84).mean())
say(f"- **E3（F3 = 私の仮説）**: 真 σ_design=0 の帰無で 床補正 t ≤ −1.84 が **{100*pe3:.1f}%** "
    f"→ 候補 157 の点推定は {'**broken**（帰無と区別不能）' if pe3 >= 0.05 else '**survived**'}")
flush()
print(f"\n書込: {OUT}")
