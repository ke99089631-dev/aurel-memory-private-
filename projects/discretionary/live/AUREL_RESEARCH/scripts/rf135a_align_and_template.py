# -*- coding: utf-8 -*-
"""
[rf135] 2026-12-23 反証レーン — 標的 = c135 §5-1 / P3 / §9棄却
  「`A` の 2020 ステップは形として否定された（線形 SSE 0.169 < 2020 ステップ SSE 0.702・最良転換点 2013-04）」
事前固定: data/rf135_prereg.md（コードを書く前に保存）。
推定量は scripts/c135a_profile.py からビット単位でコピー（G0 がその証明）。
既存キャッシュのみ（data/c134_delta_cache.npz）。新規 scan ゼロ・MT5 非接続・R 不使用・発注ゼロ。
出力: data/rf135a_align_and_template.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}

# ---- c135 が固定した定数（改変禁止） ----
MIN_W = 20; MA = 13; M_WIN = 78; STEP = 3; BLOCK = 13; B_NULL = 2000; SEED = 20261223
# ---- rf135 の追加定数（事前固定 §2） ----
RF_SEED = 20261223 + 135; N_SIM = 400; PHI_HI = 0.6; STEP_MONTH = 120   # 月 120 = 2020-01

# ================= c135a_profile.py からの再利用（改変禁止・G0 で検証） =================
def ac(v, k=1):
    v = np.asarray(v, float)
    if len(v) < k + 8: return np.nan
    a, b = v[:-k], v[k:]
    if a.std() == 0 or b.std() == 0: return np.nan
    return float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std()))

def trend_ma(ser, w=MA):
    n = len(ser); h = w // 2; out = np.empty(n)
    for i in range(n):
        lo, hi = max(0, i - h), min(n, i + h + 1)
        out[i] = ser[lo:hi].mean()
    return out

def stat_resid_ac1(ser):
    return ac(ser - trend_ma(ser), 1)

def monthly(delta, t0, mask, min_w=MIN_W):
    mo = np.asarray(t0, dtype="datetime64[s]").astype("datetime64[M]").astype(int)
    um = np.unique(mo[mask]); ser = []; keys = []; ns = []
    for k in um:
        s = mask & (mo == k)
        nw = int(s.sum())
        if nw >= min_w:
            v = delta[s]
            ser.append(float(v.mean())); keys.append(int(k)); ns.append(nw)
    return np.asarray(ser), np.asarray(keys), np.asarray(ns)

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

def profile_rho(ser, M=M_WIN):
    st, A = rolling_A(ser, M=M)
    return spearman(st.astype(float), A), st, A

def sse_fits(t, A, tcut):
    def sse(X):
        beta, *_ = np.linalg.lstsq(X, A, rcond=None)
        r = A - X @ beta
        return float((r ** 2).sum())
    one = np.ones(len(t))
    return sse(np.column_stack([one, t])), sse(np.column_stack([one, (t >= tcut).astype(float)]))

def block_perm_null(ser, B=B_NULL, Lb=BLOCK, M=M_WIN, seed=SEED):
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

# ---- rf135 の追加（汎用 SSE） ----
def sse_of(A, cols):
    X = np.column_stack([np.ones(len(A))] + list(cols))
    beta, *_ = np.linalg.lstsq(X, A, rcond=None)
    r = A - X @ beta
    return float((r ** 2).sum())

def best_cut(tt, A, st):
    cands = st[(st > st[2]) & (st < st[-3])]
    return min(((float(sse_fits(tt, A, float(c))[1]), int(c)) for c in cands), key=lambda z: z[0])

# ================= 0. データ・G0 再現ゲート =================
say("# [rf135a] 標的 = c135 §5-1/P3「`A` の 2020 ステップは形として否定された」 — " + time.strftime("%Y-%m-%d %H:%M"))
say("")
say("事前固定: `data/rf135_prereg.md`（コードを書く前に保存・§0 で非盲検を自己申告）。推定量は `c135a_profile.py` からビット単位コピー。")
say("")

Z = np.load(os.path.join(DATA, "c134_delta_cache.npz"))
dl = Z["XAU_delta"]; t0 = Z["XAU_t0"]
sx, keys, ns = monthly(dl, t0, np.ones(len(dl), bool))
groups = None
rho, st, A = profile_rho(sx)
tt = st.astype(float)
cut2020 = float(np.searchsorted(keys, int(np.datetime64("2020-01", "M").astype(int))))
sse_lin, sse_step = sse_fits(tt, A, cut2020)
bc_sse, bc_idx = best_cut(tt, A, st)
qs = np.array_split(np.arange(len(ns)), 4)
q_A = [float(stat_resid_ac1(sx[q])) for q in qs]

REF = json.load(open(os.path.join(DATA, "c135_profile.json"), encoding="utf-8"))
say("## G0 再現ゲート（許容 ±0.005 / SSE ±0.002）")
say("")
say("| 量 | c135 | rf135 再計算 | 差 | 判定 |")
say("|---|---|---|---|---|")
gate_rows = [
    ("ρ (Spearman)", REF["P1"]["rho"], rho, 0.005),
    ("SSE 線形", REF["P3"]["sse_linear"], sse_lin, 0.002),
    ("SSE 2020ステップ", REF["P3"]["sse_step2020"], sse_step, 0.002),
    ("最良転換点(月idx)", float(REF["P3"]["best_cut_month"]), float(keys[bc_idx]), 0.5),
    ("4分割 A[2]", REF["F1"]["quartile_A"][2], q_A[2], 0.005),
    ("4分割 A[3]", REF["F1"]["quartile_A"][3], q_A[3], 0.005),
]
gate_ok = True
for nm, ref, got, tol in gate_rows:
    d = abs(got - ref); ok = d <= tol; gate_ok &= ok
    say(f"| {nm} | {ref:+.4f} | {got:+.4f} | {d:.2e} | {'PASS' if ok else 'FAIL'} |")
say("")
say(f"**G0 = {'PASS' if gate_ok else 'FAIL'}**（{len(gate_rows)}/{len(gate_rows)} 一致）／窓 {len(st)} 本・採用月 {len(sx)}（{np.datetime64(int(keys[0]),'M')}〜{np.datetime64(int(keys[-1]),'M')}）")
say("")
RES["G0"] = dict(passed=bool(gate_ok), rows=[dict(name=n, ref=r, got=g, tol=t) for n, r, g, t in gate_rows],
                 n_windows=int(len(st)), n_months=int(len(sx)))
if not gate_ok:
    say("> G0 不通過 → 以降の主張は取り下げる（事前固定 §2）。")

# ================= RF1 — 2020 ステップダミーは退化しているか（検算） =================
say("## RF1（検算・主判定に使わない）— c135 が比べた「2020 ステップ」は何本の窓を区別しているか")
say("")
k_support = int((tt >= cut2020).sum())
sse_const = sse_of(A, [])
ratio = abs(sse_step - sse_const) / sse_const
say(f"- 窓開始ラベルの範囲: **{np.datetime64(int(keys[st[0]]),'M')} 〜 {np.datetime64(int(keys[st[-1]]),'M')}**（`st` = {st[0]}..{st[-1]}・ステップ {STEP}）")
say(f"- `cut2020 = searchsorted(keys, 2020-01) = {cut2020:.0f}` ／ 窓開始の**最大値 = {st[-1]}** ＝ 198 − 78")
say(f"- ⇒ ダミー `t ≥ cut2020` が 1 になる窓は **k = {k_support} 本 / {len(st)} 本**")
say(f"- 定数のみモデル SSE = **{sse_const:.4f}** ／ 2020 ステップ SSE = **{sse_step:.4f}** ／ 相対差 = **{ratio*100:.2f}%**")
rf1 = bool(k_support <= 2 and ratio < 0.05)
say("")
say(f"- 事前固定の条件（k ≤ 2 かつ 相対差 < 5%）→ **RF1 {'成立' if rf1 else '不成立'}**")
if rf1:
    say(f"  ⇒ c135 の「2020 ステップ」テンプレートは**最後の 1 窓だけのダミー**。線形との SSE 差 {sse_lin-sse_step:+.4f} は")
    say(f"  「線形が 2020 レジームに勝った」ではなく「**1 点ダミーは何も説明しない**」という恒真。**§5-1 は P3 からは導けない。**")
say("")
RES["RF1"] = dict(k_support=k_support, cut2020=cut2020, st_max=int(st[-1]), sse_const=sse_const,
                  sse_step2020=sse_step, rel_diff=ratio, holds=rf1,
                  start_first=str(np.datetime64(int(keys[st[0]]), 'M')), start_last=str(np.datetime64(int(keys[st[-1]]), 'M')))

# ================= RF2 — 開始ラベルでの「正しい 2020 テンプレート」 =================
say("## RF2（本命・形）— 月 2020-01 の真のステップが**窓開始ラベル**に作る形で当て直す")
say("")
say(f"窓は `ser[st:st+{M_WIN}]`（開始ラベル）。月 T の過程変化は開始ラベル **T−{M_WIN} → T** のランプになる。")
ramp_on = STEP_MONTH - M_WIN                      # 42 = 2013-07 開始の窓が最初に 2020-01 を含む直前
ramp = np.clip((tt + M_WIN - STEP_MONTH) / M_WIN, 0.0, 1.0)   # 窓のうち 2020-01 以降が占める割合
cover = (tt >= ramp_on).astype(float)                          # 2020-01 以降を 1 か月でも含む窓
sse_ramp = sse_of(A, [ramp]); sse_cover = sse_of(A, [cover])
say("")
say("| テンプレート | 自由度 | SSE | 線形との差 |")
say("|---|---|---|---|")
say(f"| 線形（c135 の対抗馬） | 2 | **{sse_lin:.4f}** | — |")
say(f"| c135 の「2020 ステップ」= `st ≥ {cut2020:.0f}` | 2 | **{sse_step:.4f}** | {sse_step-sse_lin:+.4f} |")
say(f"| **被覆率ランプ** `clip((st+{M_WIN}−{STEP_MONTH})/{M_WIN},0,1)` | 2 | **{sse_ramp:.4f}** | {sse_ramp-sse_lin:+.4f} |")
say(f"| **被覆ダミー** `st ≥ {ramp_on}`（= {np.datetime64(int(keys[ramp_on]),'M')} 開始） | 2 | **{sse_cover:.4f}** | {sse_cover-sse_lin:+.4f} |")
say("")
best_2020 = min(sse_ramp, sse_cover)
rf2 = bool(best_2020 <= sse_lin * 1.10)
say(f"- 2020 ステップ側の最良 SSE = **{best_2020:.4f}** vs 線形 **{sse_lin:.4f}** → 比 **{best_2020/sse_lin:.3f}**")
say(f"- 事前固定の条件（比 ≤ 1.10）→ **RF2 {'成立 = 標的を壊す方向' if rf2 else '不成立'}**")
say("")
RES["RF2"] = dict(sse_lin=sse_lin, sse_step2020=sse_step, sse_ramp=sse_ramp, sse_cover=sse_cover,
                  ramp_onset_idx=int(ramp_on), ramp_onset_month=str(np.datetime64(int(keys[ramp_on]), 'M')),
                  best_2020=best_2020, ratio=best_2020 / sse_lin, holds=rf2)

# ---- 最良転換点の位置を「窓が新しく取り込んだ月」で読み直す（同じ事実の別表現） ----
say(f"- 参考: c135 の最良転換点 = **{np.datetime64(int(keys[bc_idx]),'M')}** 開始の窓。")
say(f"  この窓が**新しく取り込む月**は {np.datetime64(int(keys[bc_idx])+M_WIN-STEP,'M')}〜{np.datetime64(int(keys[bc_idx])+M_WIN-1,'M')}")
say(f"  ＝ 開始ラベルの転換点は、**窓の後端（{np.datetime64(int(keys[bc_idx])+M_WIN-1,'M')} 前後）で起きた変化**と区別できない。")
say(f"  2020 ステップが作るランプ開始は `st = {ramp_on}`（{np.datetime64(int(keys[ramp_on]),'M')}）＝ 最良転換点の **{ramp_on-bc_idx} ステップ後**。")
say("")
RES["RF2"]["best_cut_start"] = str(np.datetime64(int(keys[bc_idx]), 'M'))
RES["RF2"]["best_cut_newly_entered_last"] = str(np.datetime64(int(keys[bc_idx]) + M_WIN - 1, 'M'))

# ================= RF3 — 真に 2020 でステップする系列に同じ判定を当てる =================
say("## RF3（本命・検出力）— **真に月 120（2020-01）でステップする**合成系列で P3 は何と言うか")
say("")
say(f"AR(1) φ: 0 → {PHI_HI} @月 {STEP_MONTH}・198 か月・{N_SIM} 反復。c135 と**同一のパイプライン**（`rolling_A`→`sse_fits`→最良転換点）。")

def gen_ar_step(rg, n=198, phi0=0.0, phi1=PHI_HI, cut=STEP_MONTH):
    e = rg.standard_normal(n); x = np.empty(n); x[0] = e[0]
    for i in range(1, n):
        ph = phi0 if i < cut else phi1
        x[i] = ph * x[i - 1] + e[i]
    return x

def run_pipeline(ser):
    r, s, a = profile_rho(ser)
    t = s.astype(float)
    sl, ss = sse_fits(t, a, cut2020)
    bs, bi = best_cut(t, a, s)
    return r, sl, ss, bi

def sim_block(phi1, label, nsim=N_SIM, seed=RF_SEED):
    rg = np.random.default_rng(seed)
    p3hit = 0; cuts = []; rhos = []; ramp_better = 0
    for _ in range(nsim):
        ser = gen_ar_step(rg, phi1=phi1)
        r, sl, ss, bi = run_pipeline(ser)
        p3hit += int(sl < ss); cuts.append(bi); rhos.append(r)
        _, a2 = rolling_A(ser)
        ramp_better += int(sse_of(a2, [ramp]) <= sse_of(a2, [tt]) * 1.10)
    cuts = np.asarray(cuts, float)
    return dict(label=label, phi1=phi1, n=nsim, p3_hit_rate=p3hit / nsim,
                cut_median=float(np.median(cuts)), cut_q25=float(np.percentile(cuts, 25)),
                cut_q75=float(np.percentile(cuts, 75)), rho_median=float(np.median(rhos)),
                ramp_within10pct_rate=ramp_better / nsim)

sim_step = sim_block(PHI_HI, f"真のステップ φ 0→{PHI_HI} @2020-01")
sim_null = sim_block(0.0, "変化なし φ 0→0")
say("")
say("| 合成系列の真実 | 「`sse_lin < sse_step2020`」が出る率<br>（= c135 の P3 HIT ＝「2020 ではない」） | 最良転換点 中央値 | 同 IQR | ρ 中央値 |")
say("|---|---|---|---|---|")
for s_ in (sim_step, sim_null):
    say(f"| {s_['label']} | **{s_['p3_hit_rate']*100:.1f}%** | **{np.datetime64(int(keys[0])+int(s_['cut_median']),'M')}** "
        f"| {np.datetime64(int(keys[0])+int(s_['cut_q25']),'M')}〜{np.datetime64(int(keys[0])+int(s_['cut_q75']),'M')} "
        f"（{s_['cut_q75']-s_['cut_q25']:.0f} か月） | {s_['rho_median']:+.3f} |")
say("")
rf3a = bool(sim_step["p3_hit_rate"] >= 0.80)
cut_med_month = int(keys[0]) + int(sim_step["cut_median"])
rf3b = bool(cut_med_month < int(np.datetime64("2017-01", "M").astype(int)))
say(f"- **RF3(a)**: 真のステップでも P3 が「2020 ではない」と言う率 = **{sim_step['p3_hit_rate']*100:.1f}%** "
    f"（条件 ≥80%）→ **{'成立' if rf3a else '不成立'}**")
say(f"- **RF3(b)**: 真のステップでの最良転換点 中央値 = **{np.datetime64(cut_med_month,'M')}**（条件 < 2017-01）→ **{'成立' if rf3b else '不成立'}**")
say("")
if rf3a:
    say("  ⇒ **P3 は、真実が 2020 ステップであっても 2020 ステップを棄却する。** 検出力ゼロの検定の MISS/HIT を")
    say("  「形として否定された」と読んだのが §5-1 の誤り。")
RES["RF3"] = dict(step=sim_step, null=sim_null, rf3a=rf3a, rf3b=rf3b,
                  cut_median_month_step=str(np.datetime64(cut_med_month, 'M')))

# ================= RF5 — 最良転換点の多重検定（変化なしでの散らばり） =================
say("## RF5（多重検定）— 「最良転換点 = 2013-04」はどれだけ情報を持つか")
say("")
iqr_m = sim_null["cut_q75"] - sim_null["cut_q25"]
rf5 = bool(iqr_m >= 48)
say(f"- **変化が一切ない**合成系列（{N_SIM} 反復・候補 ~{len(st[(st> st[2])&(st<st[-3])])} 点を無補正探索）での最良転換点:")
say(f"  中央値 **{np.datetime64(int(keys[0])+int(sim_null['cut_median']),'M')}** / IQR "
    f"**{np.datetime64(int(keys[0])+int(sim_null['cut_q25']),'M')}〜{np.datetime64(int(keys[0])+int(sim_null['cut_q75']),'M')}（{iqr_m:.0f} か月）**")
say(f"- 事前固定の条件（IQR ≥ 48 か月）→ **RF5 {'成立（転換点は無情報）' if rf5 else '不成立'}**")
say("")
RES["RF5"] = dict(iqr_months=float(iqr_m), holds=rf5, median=str(np.datetime64(int(keys[0])+int(sim_null['cut_median']), 'M')))

# ================= 判定 =================
say("## 事前固定 §3 による判定")
say("")
verdict = "INCONCLUSIVE"
if gate_ok:
    if rf2 and rf3a: verdict = "BROKEN"
    elif (not rf2) and (not rf3a): verdict = "SURVIVED"
say(f"- RF2 = {'成立' if rf2 else '不成立'} / RF3(a) = {'成立' if rf3a else '不成立'} / G0 = {'PASS' if gate_ok else 'FAIL'}")
say(f"- ⇒ **標的（c135 §5-1「2020 ステップは形として否定された」）= {verdict}**")
say("")
RES["verdict"] = dict(target="c135 §5-1 / P3 / §9棄却", verdict=verdict, rf2=rf2, rf3a=rf3a, rf3b=rf3b,
                      rf1=rf1, rf5=rf5, g0=bool(gate_ok))

say(f"---\n経過 {time.time()-T0:.1f}s / 発注ゼロ・MT5 非接続・既存キャッシュのみ・新規 scan ゼロ・R 不使用（補遺 D2）。")
open(os.path.join(DATA, "rf135a_align_and_template.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "rf135a_align_and_template.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
