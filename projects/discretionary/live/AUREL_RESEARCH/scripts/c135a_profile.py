# -*- coding: utf-8 -*-
"""
[c135] 2026-12-23 cycle135 — H166: 金の月次 delta の `A` は「2020 の時代レジーム」か「連続ドリフト」か、
そして **それは順序情報か、分母(1 か月あたり窓数)の増加による減衰バイアスの解消か**。
事前固定: data/c135_prereg.md（コードを書く前に保存済み）。
推定量の出典は prereg §0（c134_monthly_state.py の該当行をビット単位でコピー）。
既存キャッシュのみ（data/c134_delta_cache.npz ＋ 共変量用に macro npz を 1 回読む）。新規 scan ゼロ・R 不使用・発注ゼロ。
出力: data/c135_profile.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}

# ---- prereg §3 で固定した定数 ----
GAP = 12; N_WIN = 128; MIN_W = 20; MA = 13
M_WIN = 78; STEP = 3; M_WIN_IDX = 48       # 窓長（金 / 指数）
BLOCK = 13; B_NULL = 2000; SEED = 20261223
FIX_N = 20; B_FIX = 50                      # P2: 月あたり固定窓数リサンプル
T2020 = 1577836800

# ================= c134_monthly_state.py からの再利用（改変禁止） =================
def ac(v, k=1):                                   # c134 L58-63
    v = np.asarray(v, float)
    if len(v) < k + 8: return np.nan
    a, b = v[:-k], v[k:]
    if a.std() == 0 or b.std() == 0: return np.nan
    return float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std()))

def trend_ma(ser, w=MA):                          # c134 L76-82
    n = len(ser); h = w // 2; out = np.empty(n)
    for i in range(n):
        lo, hi = max(0, i - h), min(n, i + h + 1)
        out[i] = ser[lo:hi].mean()
    return out

def stat_resid_ac1(ser):                          # c134 L85-86
    return ac(ser - trend_ma(ser), 1)

def monthly(delta, t0, mask, min_w=MIN_W):        # c134 L107-117
    mo = np.asarray(t0, dtype="datetime64[s]").astype("datetime64[M]").astype(int)
    um = np.unique(mo[mask]); ser = []; keys = []; ns = []
    for k in um:
        s = mask & (mo == k)
        nw = int(s.sum())
        if nw >= min_w:
            v = delta[s]
            ser.append(float(v.mean())); keys.append(int(k)); ns.append(nw)
    return np.asarray(ser), np.asarray(keys), np.asarray(ns)

# ================= c135 の追加部（ベクトル化・再現ゲートで検証する） =================
def trend_ma_mat(X, w=MA):
    """各行に c134 の中心化 MA を適用（cumsum 版）。再現ゲートで loop 版と一致を確認する。"""
    n = X.shape[1]; h = w // 2
    cs = np.concatenate([np.zeros((X.shape[0], 1)), np.cumsum(X, axis=1)], axis=1)
    lo = np.maximum(0, np.arange(n) - h); hi = np.minimum(n, np.arange(n) + h + 1)
    return (cs[:, hi] - cs[:, lo]) / (hi - lo).astype(float)

def ac1_mat(X):
    """各行の lag-1 AC（c134 `ac` と同じ定義: 前半/後半それぞれの平均・sd を使う）。"""
    a, b = X[:, :-1], X[:, 1:]
    am = a.mean(axis=1, keepdims=True); bm = b.mean(axis=1, keepdims=True)
    asd = a.std(axis=1); bsd = b.std(axis=1)
    num = ((a - am) * (b - bm)).mean(axis=1)
    out = np.full(X.shape[0], np.nan)
    ok = (asd > 0) & (bsd > 0)
    out[ok] = num[ok] / (asd[ok] * bsd[ok])
    return out

def rolling_A(ser, M=M_WIN, step=STEP):
    n = len(ser)
    if n < M: return np.array([], dtype=int), np.array([])
    st = np.arange(0, n - M + 1, step)
    W = ser[st[:, None] + np.arange(M)[None, :]]
    return st, ac1_mat(W - trend_ma_mat(W))

def rankdata(v):
    v = np.asarray(v, float); n = len(v); o = np.argsort(v, kind="mergesort")
    r = np.empty(n, float); r[o] = np.arange(1, n + 1, dtype=float)
    # 同順位は平均順位に
    sv = v[o]; i = 0
    while i < n:
        j = i
        while j + 1 < n and sv[j + 1] == sv[i]: j += 1
        if j > i: r[o[i:j + 1]] = (i + j + 2) / 2.0
        i = j + 1
    return r

def spearman(x, y):
    rx, ry = rankdata(x), rankdata(y)
    if rx.std() == 0 or ry.std() == 0: return np.nan
    return float(((rx - rx.mean()) * (ry - ry.mean())).mean() / (rx.std() * ry.std()))

def block_perm_null(ser, B=B_NULL, Lb=BLOCK, M=M_WIN, seed=SEED):
    """帰無: 月次残差を長さ Lb のブロックに切り**ブロック順序を置換** → tr + perm(res) を代理系列にし、
    代理から同じローリング A プロファイルを作って rho を測る（局所 AC は全時刻で保存・時間不均質だけ破壊）。"""
    rg = np.random.default_rng(seed)
    tr = trend_ma(ser); res = ser - tr
    n = len(res); idx = [np.arange(i, min(i + Lb, n)) for i in range(0, n, Lb)]
    out = np.empty(B)
    for b in range(B):
        order = rg.permutation(len(idx))
        sur = tr + res[np.concatenate([idx[i] for i in order])]
        st, A = rolling_A(sur, M=M)
        out[b] = spearman(st.astype(float), A)
    return out

def profile_rho(ser, M=M_WIN):
    st, A = rolling_A(ser, M=M)
    return spearman(st.astype(float), A), st, A

def sse_fits(t, A, tcut):
    """線形 vs ステップ の SSE（差で報告・方法論 450）。"""
    def sse(X):
        beta, *_ = np.linalg.lstsq(X, A, rcond=None)
        r = A - X @ beta
        return float((r ** 2).sum())
    one = np.ones(len(t))
    return sse(np.column_stack([one, t])), sse(np.column_stack([one, (t >= tcut).astype(float)]))

# ================= 1. データ =================
say("# [c135] H166 — `A` の時間プロファイル: 連続ドリフトか 2020 ステップか、順序情報か分母か — " + time.strftime("%Y-%m-%d %H:%M"))
say("")
say("事前固定: `data/c135_prereg.md`（コードを書く前に保存）。既存 δ キャッシュのみ・新規 scan ゼロ・R 不使用。")
say("")

Z = np.load(os.path.join(DATA, "c134_delta_cache.npz"))
ASSETS = ["XAU", "US500", "US100"]
SER = {}
for a in ASSETS:
    dl = Z[f"{a}_delta"]; t0 = Z[f"{a}_t0"]
    ser, keys, ns = monthly(dl, t0, np.ones(len(dl), bool))
    SER[a] = dict(delta=dl, t0=t0, ser=ser, keys=keys, ns=ns)
    d0 = np.datetime64(int(keys[0]), "M"); d1 = np.datetime64(int(keys[-1]), "M")
    gaps = int((np.diff(keys) != 1).sum())
    say(f"- `{a}`: 窓 {len(dl):,} / 採用月 **{len(ser)}**（{d0}〜{d1}・欠損による不連続 {gaps} 箇所）/ 月内窓数 中央値 {int(np.median(ns))}")
say("")

# ---- 再現ゲート（ベクトル化が c134 の loop 版と一致するか） ----
sx = SER["XAU"]["ser"]
st_g, A_g = rolling_A(sx)
A_loop = np.array([stat_resid_ac1(sx[s:s + M_WIN]) for s in st_g])
gate = float(np.nanmax(np.abs(A_g - A_loop)))
say(f"**再現ゲート**: ベクトル化 `A` と c134 の loop 実装の最大差 = **{gate:.2e}**（{len(st_g)} 窓）→ {'PASS' if gate < 1e-12 else 'FAIL'}")
RES["gate"] = dict(max_abs_diff=gate, n_win=int(len(st_g)), passed=bool(gate < 1e-12))
say("")

# ================= 2. P1 — プロファイルと帰無 =================
say("## P1（主）— ローリング `A`（窓 78 か月・ステップ 3）の時間傾き")
say("")
rho, st, A = profile_rho(sx)
nl = block_perm_null(sx)
q5, q95 = float(np.percentile(nl, 5)), float(np.percentile(nl, 95))
p_one = float((nl >= rho).mean())
out1 = bool(rho < q5 or rho > q95)
say(f"- 金 全期間 2010-01〜2026-06: ローリング窓 **{len(st)}** 本 / `A` の範囲 [{np.nanmin(A):+.3f}, {np.nanmax(A):+.3f}]")
say(f"- **ρ = Spearman(開始時刻, A) = {rho:+.3f}** / ブロック置換帰無 90% 帯 **[{q5:+.3f}, {q95:+.3f}]**（B={B_NULL}・ブロック長 {BLOCK}）")
say(f"- 片側 p = **{p_one:.4f}**（達成可能な最小 p = {1/(B_NULL+1):.5f}・方法論②）→ **P1 {'HIT' if out1 else 'MISS'}**")
say("")
say("| 窓開始 | " + " | ".join(str(np.datetime64(int(SER['XAU']['keys'][s]), 'M')) for s in st[::max(1, len(st)//8)]) + " |")
say("|---|" + "---|" * len(st[::max(1, len(st)//8)]))
say("| `A` | " + " | ".join(f"{A[i]:+.3f}" for i in range(0, len(st), max(1, len(st)//8))) + " |")
say("")
RES["P1"] = dict(rho=rho, q5=q5, q95=q95, p_one=p_one, hit=out1, n_windows=int(len(st)),
                 A=[float(x) for x in A], start_month=[int(SER["XAU"]["keys"][s]) for s in st])

# ================= 3. P2 — 分母（月あたり窓数）を固定したら消えるか =================
say("## P2（本命の対立仮説）— 月あたり窓数 `n_w` を **固定 20** にリサンプルしても ρ は残るか")
say("")
ns = SER["XAU"]["ns"]; keys = SER["XAU"]["keys"]
mo_all = np.asarray(SER["XAU"]["t0"], dtype="datetime64[s]").astype("datetime64[M]").astype(int)
groups = [SER["XAU"]["delta"][mo_all == k] for k in keys]
rho_t = spearman(np.arange(len(ns), dtype=float), ns.astype(float))
say(f"- まず共変量そのもの: `n_w` の時間傾き Spearman = **{rho_t:+.3f}**（月内窓数 中央値 {int(np.median(ns))}・範囲 [{ns.min()}, {ns.max()}]）")
qs = np.array_split(np.arange(len(ns)), 4)
say("- 4 分割ごとの `n_w` 中央値: " + " / ".join(f"{np.datetime64(int(keys[q[0]]),'M')}〜 **{int(np.median(ns[q]))}**" for q in qs))
rg = np.random.default_rng(SEED + 1)
rho_fix = []
for b in range(B_FIX):
    s2 = np.array([g[rg.choice(len(g), FIX_N, replace=False)].mean() for g in groups])
    rho_fix.append(profile_rho(s2)[0])
rho_fix = np.asarray(rho_fix, float)
m_fix, sd_fix = float(np.nanmean(rho_fix)), float(np.nanstd(rho_fix))
out2 = bool(m_fix > q95 or m_fix < q5)
say(f"- **固定 n=20 リサンプル {B_FIX} ドロー: ρ 平均 {m_fix:+.3f} / sd {sd_fix:.3f} / 範囲 [{np.nanmin(rho_fix):+.3f}, {np.nanmax(rho_fix):+.3f}]**")
say(f"- 生 ρ との**差** = {m_fix - rho:+.3f}（比でなく差・方法論 450）／帰無帯 [{q5:+.3f}, {q95:+.3f}] の外か → **P2 {'HIT' if out2 else 'MISS'}**")
say("")
RES["P2"] = dict(rho_fixed_mean=m_fix, sd=sd_fix, diff_vs_raw=m_fix - rho, hit=out2,
                 nw_time_slope=rho_t, nw_median=int(np.median(ns)), nw_min=int(ns.min()), nw_max=int(ns.max()),
                 nw_quartile_median=[int(np.median(ns[q])) for q in qs])

# ================= 4. P3/F1 — 形（線形 vs 2020 ステップ vs 最良転換点）・重複なし 4 分割 =================
say("## P3/F1 — 形の比較と**重複ゼロ**の 4 分割")
say("")
tt = st.astype(float)
cut2020 = float(np.searchsorted(keys, int((np.datetime64("2020-01", "M")).astype(int))))
sse_lin, sse_step = sse_fits(tt, A, cut2020)
cands = st[(st > st[2]) & (st < st[-3])]
best = min(((float(sse_fits(tt, A, float(c))[1]), c) for c in cands), key=lambda z: z[0])
say(f"- 線形 SSE **{sse_lin:.4f}** vs 2020 ステップ SSE **{sse_step:.4f}** → 差 **{sse_lin - sse_step:+.4f}**（負 = 線形が良い）→ **P3 {'HIT' if sse_lin < sse_step else 'MISS'}**")
say(f"- 最良転換点（SSE 最小）= **{np.datetime64(int(keys[best[1]]), 'M')}** 開始の窓（SSE {best[0]:.4f}）")
say("")
say("| 重複ゼロ 4 分割 | 期間 | 月数 | `A` | 月内窓数 中央値 |")
say("|---|---|---|---|---|")
q_A = []
for q in qs:
    s2 = sx[q]
    a_q = stat_resid_ac1(s2) if len(s2) >= MA else np.nan
    q_A.append(float(a_q))
    say(f"| | {np.datetime64(int(keys[q[0]]),'M')}〜{np.datetime64(int(keys[q[-1]]),'M')} | {len(q)} | **{a_q:+.3f}** | {int(np.median(ns[q]))} |")
mono = bool(all(q_A[i + 1] >= q_A[i] for i in range(3)))
say("")
say(f"- 単調増加か → **{'YES' if mono else 'NO'}** → **F1 {'不発火' if mono else '発火'}**")
say("")
RES["P3"] = dict(sse_linear=sse_lin, sse_step2020=sse_step, diff=sse_lin - sse_step, hit=bool(sse_lin < sse_step),
                 best_cut_month=int(keys[best[1]]), best_sse=best[0])
RES["F1"] = dict(quartile_A=q_A, monotone=mono, fire=not mono)

# ================= 5. F2 — 信頼性（ランダム分割・方法論 449） =================
say("## F2 — 各ローリング窓の split-half 信頼性（**ランダム分割**・方法論 449）")
say("")
rg = np.random.default_rng(SEED + 2)
H = np.zeros((20, len(sx), 2))
for r in range(20):
    for i, g in enumerate(groups):
        p = rg.permutation(len(g)); h = len(g) // 2
        H[r, i, 0] = g[p[:h]].mean(); H[r, i, 1] = g[p[h:2 * h]].mean()
rel = []
for s in st:
    rr = []
    for r in range(20):
        x, y = H[r, s:s + M_WIN, 0], H[r, s:s + M_WIN, 1]
        c = float(np.corrcoef(x, y)[0, 1])
        rr.append(2 * c / (1 + c) if c > -0.999 else np.nan)
    rel.append(float(np.nanmedian(rr)))
rel = np.asarray(rel)
med_rel = float(np.nanmedian(rel))
f2 = bool(med_rel < 0.30)
say(f"- ローリング窓ごとの `R_SB` 中央値 = **{med_rel:.3f}**（範囲 [{np.nanmin(rel):.3f}, {np.nanmax(rel):.3f}]）→ **F2 {'発火' if f2 else '不発火'}**")
say(f"- `R_SB` 自身の時間傾き Spearman = **{spearman(st.astype(float), rel):+.3f}**（信頼性も時代とともに動くか）")
say("")
RES["F2"] = dict(median_RSB=med_rel, min=float(np.nanmin(rel)), max=float(np.nanmax(rel)),
                 fire=f2, rel_time_slope=spearman(st.astype(float), rel), rel=[float(x) for x in rel])

# ================= 6. F3 — 早期データを落とす =================
say("## F3 — 2010-2013 を落としても ρ は帰無帯の外か")
say("")
m13 = keys >= int(np.datetime64("2014-01", "M").astype(int))
s13 = sx[m13]
rho13, st13, A13 = profile_rho(s13)
nl13 = block_perm_null(s13, B=500)
q5b, q95b = float(np.percentile(nl13, 5)), float(np.percentile(nl13, 95))
f3 = not bool(rho13 > q95b or rho13 < q5b)
say(f"- 2014-01〜: 月数 {len(s13)} / 窓 {len(st13)} / **ρ = {rho13:+.3f}** / 帰無 90% 帯 [{q5b:+.3f}, {q95b:+.3f}]（B=500）→ **F3 {'発火（初期データの人工物）' if f3 else '不発火'}**")
say("")
RES["F3"] = dict(rho=rho13, q5=q5b, q95=q95b, fire=f3, months=int(len(s13)), n_windows=int(len(st13)))

# ================= 7. F4 — 基盤共変量で統制 =================
say("## F4 — 配信特性（flat 率・log median|Δ|・`n_w`・月次 δ 分散）で統制しても時間傾きは残るか")
say("")
z = np.load(os.path.join(MAC, "XAU_m5_close.npz"))
ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
mo_raw = np.asarray(td, dtype="datetime64[s]").astype("datetime64[M]").astype(int)
flat = np.full(len(keys), np.nan); lmed = np.full(len(keys), np.nan); dvar = np.full(len(keys), np.nan)
for i, k in enumerate(keys):
    sm = (mo_raw == k)
    if sm.sum():
        flat[i] = float(zero[sm].mean())
        nz = np.abs(d[sm & ~zero])
        if nz.size: lmed[i] = float(np.log(np.median(nz)))
    dvar[i] = float(groups[i].var())
COV = np.column_stack([flat, lmed, ns.astype(float), dvar])
cov_win = np.array([COV[s:s + M_WIN].mean(axis=0) for s in st])
ok = np.isfinite(cov_win).all(axis=1) & np.isfinite(A)
X1 = np.column_stack([np.ones(ok.sum()), tt[ok]])
b1 = np.linalg.lstsq(X1, A[ok], rcond=None)[0][1]
X2 = np.column_stack([np.ones(ok.sum()), tt[ok], cov_win[ok]])
b2 = np.linalg.lstsq(X2, A[ok], rcond=None)[0][1]
f4 = bool(np.sign(b1) != np.sign(b2))
say("| 共変量 | 窓平均の時間傾き Spearman |")
say("|---|---|")
for nm, col in zip(["flat 率", "log median|Δ|", "n_w", "月次 δ 分散"], range(4)):
    say(f"| {nm} | {spearman(tt[ok], cov_win[ok, col]):+.3f} |")
say("")
say(f"- 時間傾き `b`: 統制前 **{b1:+.3e}** → 統制後 **{b2:+.3e}**（差 {b2-b1:+.3e}）→ **F4 {'発火（符号反転）' if f4 else '不発火'}**")
say("")
RES["F4"] = dict(b_raw=float(b1), b_ctrl=float(b2), fire=f4,
                 cov_slopes={nm: spearman(tt[ok], cov_win[ok, c]) for nm, c in
                             zip(["flat", "logmed_abs_d", "n_w", "delta_var"], range(4))})

# ================= 8. P5 — 指数（補助） =================
say("## P5（補助）— 指数でも同符号か（2020-01〜・窓 48 か月）")
say("")
say("| 資産 | 月数 | 窓 | ρ | 帰無 90% 帯(B=500) | 帯外? |")
say("|---|---|---|---|---|---|")
P5 = {}
for a in ("US500", "US100"):
    s2 = SER[a]["ser"]
    if len(s2) < M_WIN_IDX + STEP:
        say(f"| {a} | {len(s2)} | — | n/a | — | — |"); continue
    r2, st2, A2 = profile_rho(s2, M=M_WIN_IDX)
    n2 = block_perm_null(s2, B=500, M=M_WIN_IDX)
    a5, a95 = float(np.percentile(n2, 5)), float(np.percentile(n2, 95))
    P5[a] = dict(rho=r2, q5=a5, q95=a95, outside=bool(r2 > a95 or r2 < a5), months=int(len(s2)), n_win=int(len(st2)))
    say(f"| {a} | {len(s2)} | {len(st2)} | **{r2:+.3f}** | [{a5:+.3f}, {a95:+.3f}] | {'YES' if P5[a]['outside'] else 'no'} |")
same = all(v["rho"] > 0 for v in P5.values()) if P5 else False
say("")
say(f"- 金と同符号（正）か → **{'YES' if same else 'NO'}** → **P5 {'HIT' if same else 'MISS'}**")
say("")
RES["P5"] = dict(cells=P5, same_sign=same)

say(f"---\n経過 {time.time()-T0:.1f}s / 発注ゼロ・MT5 非接続・既存キャッシュのみ・新規 scan ゼロ・R 不使用（補遺 D2）。")
open(os.path.join(DATA, "c135_profile.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "c135_profile.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
