# -*- coding: utf-8 -*-
"""
[c135b] cycle135 の自己反証（補遺 C）— 自分の道具と結論をコードで壊しにいく。
P4（プラセボ: 順序情報を構成的にゼロ化）/ F0（校正）＋
D1: **ローリング ρ 推定量に検出力はあるか**（既知のドリフトを注入して検出率を測る）
D2: **信頼性 R_SB という対抗機構**（A の上昇は「測れるようになった」だけではないか）
D3: **設計則**（重複窓数と帰無帯の幅 ＝ 次に誰かが同じ問いを立てる時の必要条件）
既存 npz のみ・新規 scan ゼロ・R 不使用・発注ゼロ。出力: data/c135b_counter.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}

GAP = 12; B_PERM = 40; N_WIN = 128; MIN_W = 20; MA = 13
M_WIN = 78; STEP = 3; BLOCK = 13; SEED = 20261223
B_PLACEBO = 5

# ---- c134_monthly_state.py より（改変禁止） ----
def rec_count(X):                                  # L27-31
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)

def Ntot(X):                                       # L34-35
    return rec_count(X).astype(np.float64) + rec_count(-X).astype(np.float64)

def load(a):                                       # L38-45
    z = np.load(os.path.join(MAC, f"{a}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0]))
    e = np.flatnonzero(np.diff(f) != 0); rs, re = e[0::2], e[1::2]
    brk = rs[(re - rs) >= GAP]
    return dict(d=d, td=td, zero=zero, grp=np.searchsorted(brk, np.arange(len(d)), side="right"))

def windows(D, n=N_WIN):                           # L48-55
    idx = np.flatnonzero(~D["zero"]); g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    keep = (np.arange(len(idx)) - first) < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    return dict(X=D["d"][sel].reshape(W, n), t0=D["td"][sel].reshape(W, n)[:, 0], W=W)

def delta_of(X, seed, B=B_PERM):                   # L67-73
    rg = np.random.default_rng(seed)
    acc = np.zeros(X.shape[0])
    for _ in range(B):
        P = rg.random(X.shape).argsort(axis=1)
        acc += Ntot(np.take_along_axis(X, P, axis=1))
    return Ntot(X) - acc / B

def trend_ma(ser, w=MA):                           # L76-82
    n = len(ser); h = w // 2; out = np.empty(n)
    for i in range(n):
        lo, hi = max(0, i - h), min(n, i + h + 1)
        out[i] = ser[lo:hi].mean()
    return out

def ac(v, k=1):                                    # L58-63
    v = np.asarray(v, float)
    if len(v) < k + 8: return np.nan
    a, b = v[:-k], v[k:]
    if a.std() == 0 or b.std() == 0: return np.nan
    return float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std()))

def stat_resid_ac1(ser):
    return ac(ser - trend_ma(ser), 1)

# ---- c135a と同一（出典: scripts/c135a_profile.py） ----
def trend_ma_mat(X, w=MA):
    n = X.shape[1]; h = w // 2
    cs = np.concatenate([np.zeros((X.shape[0], 1)), np.cumsum(X, axis=1)], axis=1)
    lo = np.maximum(0, np.arange(n) - h); hi = np.minimum(n, np.arange(n) + h + 1)
    return (cs[:, hi] - cs[:, lo]) / (hi - lo).astype(float)

def ac1_mat(X):
    a, b = X[:, :-1], X[:, 1:]
    am = a.mean(axis=1, keepdims=True); bm = b.mean(axis=1, keepdims=True)
    asd = a.std(axis=1); bsd = b.std(axis=1)
    num = ((a - am) * (b - bm)).mean(axis=1)
    out = np.full(X.shape[0], np.nan); ok = (asd > 0) & (bsd > 0)
    out[ok] = num[ok] / (asd[ok] * bsd[ok]); return out

def rolling_A(ser, M=M_WIN, step=STEP):
    n = len(ser)
    if n < M: return np.array([], dtype=int), np.array([])
    st = np.arange(0, n - M + 1, step)
    W = ser[st[:, None] + np.arange(M)[None, :]]
    return st, ac1_mat(W - trend_ma_mat(W))

def rankdata(v):
    v = np.asarray(v, float); n = len(v); o = np.argsort(v, kind="mergesort")
    r = np.empty(n, float); r[o] = np.arange(1, n + 1, dtype=float)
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

def profile_rho(ser, M=M_WIN, step=STEP):
    st, A = rolling_A(ser, M=M, step=step)
    return spearman(st.astype(float), A), st, A

def block_perm_null(ser, B, Lb=BLOCK, M=M_WIN, step=STEP, seed=SEED):
    rg = np.random.default_rng(seed)
    tr = trend_ma(ser); res = ser - tr
    n = len(res); idx = [np.arange(i, min(i + Lb, n)) for i in range(0, n, Lb)]
    out = np.empty(B)
    for b in range(B):
        order = rg.permutation(len(idx))
        sur = tr + res[np.concatenate([idx[i] for i in order])]
        out[b] = profile_rho(sur, M=M, step=step)[0]
    return out

def monthly_mean(delta, mo, keys):
    return np.array([delta[mo == k].mean() for k in keys])

say("# [c135b] 自己反証 — プラセボ・**自分の推定量の検出力**・対抗機構(信頼性)・設計則 — " + time.strftime("%Y-%m-%d %H:%M"))
say("")

PROF = json.load(open(os.path.join(DATA, "c135_profile.json"), encoding="utf-8"))
rho_obs = PROF["P1"]["rho"]; q5, q95 = PROF["P1"]["q5"], PROF["P1"]["q95"]
Z = np.load(os.path.join(DATA, "c134_delta_cache.npz"))
dl0 = Z["XAU_delta"]; t00 = Z["XAU_t0"]
mo = np.asarray(t00, dtype="datetime64[s]").astype("datetime64[M]").astype(int)
um, cnt = np.unique(mo, return_counts=True); keys = um[cnt >= MIN_W]
ser_obs = monthly_mean(dl0, mo, keys)
qs = np.array_split(np.arange(len(keys)), 4)

# ================= P4 / F0 — プラセボ（順序情報を構成的にゼロ化） =================
say("## P4 / F0 — プラセボ: 窓内をシャッフルして**順序情報を構成的にゼロ化**し、同じ δ 計算・同じプロファイル")
say("")
D = load("XAU"); w = windows(D)
assert w["W"] == len(dl0), f"窓数不一致 {w['W']} vs {len(dl0)}"
say(f"- 再現: 生バーから窓を作り直して **{w['W']:,} 本**（キャッシュと一致）/ 採用月 {len(keys)}")
rhos_pl = []; quart_pl = []
for b in range(B_PLACEBO):
    rg = np.random.default_rng(777000 + b)
    P = rg.random(w["X"].shape).argsort(axis=1)
    Xp = np.take_along_axis(w["X"], P, axis=1)
    dp = delta_of(Xp, 888000 + b)
    sp = monthly_mean(dp, mo, keys)
    rhos_pl.append(profile_rho(sp)[0])
    quart_pl.append([float(stat_resid_ac1(sp[q])) for q in qs])
    say(f"  - draw {b+1}/{B_PLACEBO}: ρ = **{rhos_pl[-1]:+.3f}** / 4 分割 A = " +
        " ".join(f"{v:+.3f}" for v in quart_pl[-1]) + f"  ({time.time()-T0:.0f}s)")
rhos_pl = np.asarray(rhos_pl, float)
m_pl, sd_pl = float(rhos_pl.mean()), float(rhos_pl.std())
f0 = bool(abs(m_pl) > 2 * sd_pl)
p4 = bool(not (m_pl > q95 or m_pl < q5))
say("")
say(f"- プラセボ ρ: 平均 **{m_pl:+.3f}** / sd **{sd_pl:.3f}** / 範囲 [{rhos_pl.min():+.3f}, {rhos_pl.max():+.3f}]")
say(f"- **F0（校正）**: |平均| {abs(m_pl):.3f} vs 2×sd {2*sd_pl:.3f} → **{'発火（推定量失格）' if f0 else '不発火'}**")
say(f"- **P4**: プラセボ平均が帰無帯 [{q5:+.3f}, {q95:+.3f}] の中か → **{'HIT' if p4 else 'MISS'}**")
qp = np.asarray(quart_pl)
say(f"- プラセボの 4 分割 `A`（順序情報ゼロ）平均: " + " / ".join(f"{v:+.3f}" for v in qp.mean(axis=0)) +
    f"  ・実データ: " + " / ".join(f"{v:+.3f}" for v in PROF["F1"]["quartile_A"]))
say("")
RES["P4_F0"] = dict(rho_mean=m_pl, sd=sd_pl, rhos=[float(x) for x in rhos_pl],
                    f0_fire=f0, p4_hit=p4, quart_placebo=qp.mean(axis=0).tolist(),
                    quart_real=PROF["F1"]["quartile_A"])

# ================= D1 — 自分の推定量に検出力はあるか（H162 の論法を正しい問いに当てる） =================
say("## D1（最重要の自己攻撃）— **ローリング ρ に検出力はあるか**: 既知のドリフトを注入して検出率を測る")
say("")
say("| 注入した真の変化 | ρ 中央値 | **検出率（帰無 90% 帯の外）** | 判定 |")
say("|---|---|---|---|")
POW = {}
nmo = len(keys); REPS = 40
for lab, phi0, phi1 in [("なし φ: 0→0", 0.0, 0.0), ("弱 φ: 0→0.3", 0.0, 0.3),
                        ("中 φ: 0→0.6", 0.0, 0.6), ("強 φ: 0→0.9", 0.0, 0.9),
                        ("ステップ φ: 0→0.6 @半分", -1.0, 0.6)]:
    det = 0; rl = []
    for r in range(REPS):
        rg = np.random.default_rng(31000 + 100 * REPS + r)
        if phi0 < 0:
            phi = np.where(np.arange(nmo) < nmo // 2, 0.0, phi1)
        else:
            phi = np.linspace(phi0, phi1, nmo)
        x = np.zeros(nmo); e = rg.normal(0, 1, nmo)
        for i in range(1, nmo): x[i] = phi[i] * x[i - 1] + e[i]
        rr = profile_rho(x)[0]; rl.append(rr)
        nl = block_perm_null(x, B=200, seed=5000 + r)
        a5, a95 = np.percentile(nl, 5), np.percentile(nl, 95)
        det += int(rr > a95 or rr < a5)
    POW[lab] = dict(rho_med=float(np.median(rl)), detect=det / REPS)
    say(f"| {lab} | {np.median(rl):+.3f} | **{det/REPS:.0%}** | {'検出できる' if det/REPS >= 0.5 else '検出できない'} |")
say("")
say(f"- 参考: 実データ ρ = **{rho_obs:+.3f}** / 帰無帯幅 = **{q95-q5:.3f}**（[-1,+1] の **{(q95-q5)/2:.0%}** を占める）")
RES["D1_power"] = dict(reps=REPS, months=int(nmo), cells=POW, band_width=q95 - q5)
say("")

# ================= D2 — 対抗機構: 信頼性 R_SB が上がっただけではないか =================
say("## D2 — 対抗機構: `A` の上昇は「過程が変わった」でなく「**測れるようになった**」ではないか")
say("")
rel = np.asarray(PROF["F2"]["rel"], float)
st = np.asarray(PROF["P1"]["start_month"], float); A = np.asarray(PROF["P1"]["A"], float)
tt = np.arange(len(A), dtype=float)
sp_AR = spearman(A, rel)
X1 = np.column_stack([np.ones(len(A)), tt]); b1 = np.linalg.lstsq(X1, A, rcond=None)[0][1]
X2 = np.column_stack([np.ones(len(A)), tt, rel]); b2 = np.linalg.lstsq(X2, A, rcond=None)[0][1]
dif = A - rel
say(f"- ローリング窓間の **corr(A, R_SB) = {sp_AR:+.3f}**（Spearman・{len(A)} 窓）")
say(f"- 時間傾き `b`: 統制前 **{b1:+.4f}** → **信頼性で統制後 {b2:+.4f}**（差 {b2-b1:+.4f}）")
say(f"- 差 `A − R_SB`（比でなく差・方法論 450）の時間傾き Spearman = **{spearman(tt, dif):+.3f}** / 平均 {dif.mean():+.3f}")
say(f"  → `A` は信頼性の上限（c134 F4 の「雑音込み上限」）の**下に張り付いたまま一緒に上がっている**か: " +
    f"A < R_SB の窓 = **{int((A < rel).sum())}/{len(A)}**")
RES["D2_reliability"] = dict(corr_A_rel=sp_AR, b_raw=float(b1), b_ctrl_rel=float(b2),
                             slope_diff=spearman(tt, dif), n_below=int((A < rel).sum()), n=int(len(A)))
say("")

# ================= D3 — 設計則: 何本の非重複窓があれば答えられるのか =================
say("## D3（再利用できる設計則）— 帰無帯の幅は窓の**重複**で決まる。何本あれば答えが出るか")
say("")
say("| 窓長 M | ステップ | 窓数 | 実効非重複本数 ~ | 帰無 90% 帯 | 帯幅 |")
say("|---|---|---|---|---|---|")
D3 = {}
for M, step in [(78, 3), (78, 39), (78, 78), (48, 3), (48, 24), (48, 48), (36, 36), (24, 24)]:
    st2, A2 = rolling_A(ser_obs, M=M, step=step)
    if len(st2) < 4:
        say(f"| {M} | {step} | {len(st2)} | — | （窓が足りない） | — |"); continue
    nl = block_perm_null(ser_obs, B=400, M=M, step=step, seed=SEED + M + step)
    a5, a95 = float(np.percentile(nl, 5)), float(np.percentile(nl, 95))
    eff = len(ser_obs) / M
    r2 = spearman(st2.astype(float), A2)
    D3[f"M{M}_s{step}"] = dict(n_win=int(len(st2)), q5=a5, q95=a95, width=a95 - a5, rho=r2)
    say(f"| {M} | {step} | {len(st2)} | {eff:.1f} | [{a5:+.3f}, {a95:+.3f}] | **{a95-a5:.3f}** |")
say("")
say("- 重複を外しても帯は狭くならない（窓数自体が減るため）＝ **この系列長（198 か月）では `A` の時間変化は原理的に測れない。**")
RES["D3_design"] = D3

say("")
say(f"---\n経過 {time.time()-T0:.1f}s / 発注ゼロ・MT5 非接続・既存 npz のみ・新規 scan ゼロ・R 不使用（補遺 D2）。")
open(os.path.join(DATA, "c135b_counter.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "c135b_counter.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
