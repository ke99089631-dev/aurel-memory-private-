# -*- coding: utf-8 -*-
"""
[rf134a] 2026-12-23 反証レーン — G0 再現ゲート ＋ RF2（MA13 の端）＋ RF5（多重検定）＋ RF6（帰無のトレンド固定）＋ RF7（衛生）。

標的: c134 §6 の唯一の生存セル **XAU OOS 2020-2026H1 の A = +0.232**。
事前固定: data/rf134_prereg.md（コードを書く前に保存済み）。

関数の出典（方法論 448）:
  ac / trend_ma / stat_resid_ac1 / null_ma13 / monthly 規約
  = scripts/c134_monthly_state.py L58-117（ビット単位でコピー・改変禁止）
  p_right / bh = scripts/rf133_common.py L121-131

入力: data/c134_delta_cache.npz（XAU_delta/XAU_t0 ほか）・data/c134_monthly_state.json
出力: data/rf134a_gate_edge_mt_null.json / .md
既存データのみ・新規 scan ゼロ・MT5 非接続・R 不使用・発注ゼロ。
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

MA = 13; MIN_W = 20; B_NULL = 2000
CLAIM = 0.232
TARGET = "XAU|OOS 2020-2026H1"


# ---------- c134_monthly_state.py L58-117 と同一（改変禁止） ----------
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


def null_ma13(ser, B=B_NULL, seed=7771):
    rg = np.random.default_rng(seed)
    tr = trend_ma(ser); res = ser - tr
    out = np.empty(B)
    for b in range(B):
        sur = tr + rg.permutation(res)
        out[b] = ac(sur - trend_ma(sur), 1)
    return out


# ---------- rf133_common.py L121-131 と同一 ----------
def p_right(obs, nl):
    nl = np.asarray(nl, float); nl = nl[~np.isnan(nl)]
    return float((1 + (nl >= obs).sum()) / (len(nl) + 1))


def bh(pvals, q=0.10):
    p = np.sort(np.asarray(pvals, float)); m = len(p)
    if m == 0: return 0.0
    ok = p <= (np.arange(1, m + 1) / m) * q
    return float(p[ok].max()) if ok.any() else 0.0


# ---------- rf134 の追加部 ----------
def null_interior(ser, trim=6, B=B_NULL, seed=20261223):
    """RF2 用: 代理も**同じ切り方**で評価（端を落とした ac1 の帰無）。"""
    rg = np.random.default_rng(seed)
    tr = trend_ma(ser); res = ser - tr
    out = np.empty(B)
    for b in range(B):
        sur = tr + rg.permutation(res)
        r = sur - trend_ma(sur)
        out[b] = ac(r[trim:-trim], 1)
    return out


def phase_rand(x, rg):
    """位相ランダム化: 自己相関関数（パワースペクトル）を厳密に保存し、実現値だけ引き直す。"""
    n = len(x); m = x.mean(); y = x - m
    F = np.fft.rfft(y); ph = rg.uniform(0, 2 * np.pi, len(F)); ph[0] = 0.0
    if n % 2 == 0: ph[-1] = 0.0
    out = np.fft.irfft(np.abs(F) * np.exp(1j * ph), n=n)
    s = out.std()
    if s > 0: out = out * (y.std() / s)
    return out + m


def null_trend_redrawn(ser, B=B_NULL, seed=515151):
    """RF6(b): トレンド経路自体を引き直す帰無（§11-5 の懸念の直接実装）。"""
    rg = np.random.default_rng(seed)
    tr = trend_ma(ser); res = ser - tr
    out = np.empty(B)
    for b in range(B):
        sur = phase_rand(tr, rg) + rg.permutation(res)
        out[b] = ac(sur - trend_ma(sur), 1)
    return out


def null_trend_ar1(ser, B=B_NULL, seed=626262):
    """RF6(b2): トレンドを AR(1)→MA13 平滑で作り直す（分散・滑らかさを合わせる）。"""
    rg = np.random.default_rng(seed)
    tr = trend_ma(ser); res = ser - tr; n = len(ser)
    a = ac(tr, 1)
    a = 0.0 if a != a else float(np.clip(a, -0.98, 0.98))
    out = np.empty(B)
    for b in range(B):
        e = rg.normal(0, 1, n + 60); z = np.empty(n + 60); z[0] = e[0]
        for i in range(1, n + 60):
            z[i] = a * z[i - 1] + np.sqrt(1 - a * a) * e[i]
        z = z[60:]
        zs = trend_ma(z)                      # c134 と同じ MA13 で平滑
        if zs.std() > 0: zs = zs * (tr.std() / zs.std())
        sur = zs + tr.mean() + rg.permutation(res)
        out[b] = ac(sur - trend_ma(sur), 1)
    return out


say("# [rf134a] G0 / RF2 / RF5 / RF6 / RF7 — 標的 = c134 §6 `XAU OOS A=+0.232` — " + time.strftime('%Y-%m-%d %H:%M'))
say("")
say("事前固定: `data/rf134_prereg.md`。既存キャッシュのみ・新規 scan ゼロ・R 不使用・発注ゼロ。")
say("")
RES = {}

J = json.load(open(os.path.join(DATA, "c134_monthly_state.json"), encoding="utf-8"))
Z = np.load(os.path.join(DATA, "c134_delta_cache.npz"))

# ================= G0: 再現ゲート =================
say("## G0 — 再現ゲート（c134 の数字をキャッシュから独立に再計算・許容 ±0.005）")
say("")
say("| 項目 | c134 | rf134 再計算 | 差 | PASS? |")
say("|---|---|---|---|---|")
G0 = {}


def monthly_from_cache(asset, mask_fn):
    d = Z[f"{asset}_delta"]; t0 = Z[f"{asset}_t0"]
    mo = np.asarray(t0, dtype="datetime64[s]").astype("datetime64[M]").astype(int)
    m = mask_fn(t0)
    um = np.unique(mo[m]); ser = []; keys = []; ns = []
    for k in um:
        s = m & (mo == k)
        nw = int(s.sum())
        if nw >= MIN_W:
            ser.append(float(d[s].mean())); keys.append(int(k)); ns.append(nw)
    return np.asarray(ser), np.asarray(keys), np.asarray(ns)


T2020 = 1577836800; T2023 = 1672531200
CELLS = [("XAU", "IS 2010-2019", lambda t: t < T2020),
         ("XAU", "OOS 2020-2026H1", lambda t: t >= T2020),
         ("US500", "IS' 2020-2022", lambda t: (t >= T2020) & (t < T2023)),
         ("US500", "OOS' 2023-2026H1", lambda t: t >= T2023),
         ("US100", "IS' 2020-2022", lambda t: (t >= T2020) & (t < T2023)),
         ("US100", "OOS' 2023-2026H1", lambda t: t >= T2023)]

SER = {}
for a, nm, fn in CELLS:
    ser, keys, ns = monthly_from_cache(a, fn)
    SER[f"{a}|{nm}"] = dict(ser=ser, keys=keys, ns=ns)

rows = []
tg = SER[TARGET]; ref = J["cells"][TARGET]
rows.append(("XAU OOS 月数", ref["months"], len(tg["ser"]), 1))
rows.append(("XAU OOS 生 ac1", ref["raw_ac1"], ac(tg["ser"], 1), 0.005))
rows.append(("XAU OOS A", ref["A"], stat_resid_ac1(tg["ser"]), 0.005))
ti = SER["XAU|IS 2010-2019"]; refi = J["cells"]["XAU|IS 2010-2019"]
rows.append(("XAU IS 月数", refi["months"], len(ti["ser"]), 1))
rows.append(("XAU IS 生 ac1", refi["raw_ac1"], ac(ti["ser"], 1), 0.005))
rows.append(("XAU IS A", refi["A"], stat_resid_ac1(ti["ser"]), 0.005))
nl_t = null_ma13(tg["ser"])
q5, q95 = float(np.percentile(nl_t, 5)), float(np.percentile(nl_t, 95))
rows.append(("XAU OOS 帰無 q5", ref["q5"], q5, 0.005))
rows.append(("XAU OOS 帰無 q95", ref["q95"], q95, 0.005))
ok_all = True
for nm, a1, b1, tol in rows:
    d = abs(float(a1) - float(b1)); ok = d <= tol; ok_all &= ok
    G0[nm] = dict(c134=float(a1), rf134=float(b1), diff=d, pass_=bool(ok))
    say(f"| {nm} | {float(a1):+.3f} | {float(b1):+.3f} | {d:.4f} | {'PASS' if ok else '**FAIL**'} |")
RES["G0"] = dict(rows=G0, all_pass=bool(ok_all))
say("")
say(f"**G0 = {'PASS（全項目）' if ok_all else 'FAIL あり'}**")
say("")

# ================= RF7（衛生・先に出す）: calendar gap =================
say("## RF7a — 月の欠損（`ac()` と `trend_ma()` は配列 index で動く＝欠損があれば「隣接」が嘘になる）")
say("")
say("| セル | 月数 | キー範囲 | 暦月数 | **欠損** |")
say("|---|---|---|---|---|")
GAPS = {}
for k, v in SER.items():
    span = int(v["keys"][-1] - v["keys"][0] + 1); gap = span - len(v["keys"])
    GAPS[k] = dict(months=len(v["keys"]), span=span, gaps=int(gap))
    say(f"| {k} | {len(v['keys'])} | {v['keys'][0]}–{v['keys'][-1]} | {span} | **{gap}** |")
RES["RF7_gaps"] = GAPS
say("")

# ================= RF2: MA13 の端 =================
say("## RF2（申し送り §11-3）— 中心化 MA13 の端 6 か月（78 か月中 12 か月 ＝ 15%）")
say("")
ser = tg["ser"]; tr = trend_ma(ser); res = ser - tr
A_full = ac(res, 1)
A_int = ac(res[6:-6], 1)                       # トレンドは全 78 か月から・ac1 は内側 66 か月のみ
ser_trim = ser[6:-6]
A_trim = stat_resid_ac1(ser_trim)              # 端を落としてからトレンド再推定
nl_int = null_interior(ser, trim=6)
nl_trim = null_ma13(ser_trim, seed=99881)
qi = (float(np.percentile(nl_int, 5)), float(np.percentile(nl_int, 95)))
qt = (float(np.percentile(nl_trim, 5)), float(np.percentile(nl_trim, 95)))
say("| 版 | 月数(ac1 に使う) | `A` | 帰無 90% 帯 | 帯外? | p(片側) |")
say("|---|---|---|---|---|---|")
say(f"| c134 原型（全 78） | 77 対 | **{A_full:+.3f}** | [{q5:+.3f}, {q95:+.3f}] | {'YES' if A_full>q95 else 'no'} | {p_right(A_full, nl_t):.4f} |")
say(f"| **内側のみ**（トレンドは全体から） | 65 対 | **{A_int:+.3f}** | [{qi[0]:+.3f}, {qi[1]:+.3f}] | {'YES' if A_int>qi[1] else 'no'} | {p_right(A_int, nl_int):.4f} |")
say(f"| 端落とし後に再推定（66 か月） | 65 対 | **{A_trim:+.3f}** | [{qt[0]:+.3f}, {qt[1]:+.3f}] | {'YES' if A_trim>qt[1] else 'no'} | {p_right(A_trim, nl_trim):.4f} |")
say("")
# 端 12 か月だけの寄与
res_edge = np.concatenate([res[:6], res[-6:]])
say(f"- 端 12 か月の残差分散 / 全体 = **{res_edge.var()/res.var():.2f}**（12/78 = 0.154 が等分の目安）")
rf2_broken = bool((A_int == A_int and A_int < 0.116) or (A_int == A_int and qi[0] <= A_int <= qi[1]))
RES["RF2"] = dict(A_full=A_full, A_interior=A_int, band_interior=qi, p_interior=p_right(A_int, nl_int),
                  A_trim_refit=A_trim, band_trim=qt, p_trim=p_right(A_trim, nl_trim),
                  edge_var_share=float(res_edge.var() / res.var()),
                  broken=rf2_broken)
say(f"- **RF2 判定**: BROKEN 条件（`A_interior < +0.116` または 帯の中）→ **{'BROKEN' if rf2_broken else '不発火'}**")
say("")

# ================= RF5: 多重検定 =================
say("## RF5 — 多重検定補正（6 セル・片側順列 p・B=2000）")
say("")
say(f"- **到達可能性チェック**（rf133 の自己批判③ 回避）: B=2000 の最小達成 p = 1/2001 = **{1/2001:.2e}** < Bonferroni 閾値 0.10/6 = **{0.10/6:.4f}** ⇒ **この監査は情報を持つ**")
say("")
say("| セル | A | 帰無 q95 | **片側 p** | Bonferroni(α=0.10/6) | BH(q=0.10) |")
say("|---|---|---|---|---|---|")
PV = {}
for i, (a, nm, fn) in enumerate(CELLS):
    k = f"{a}|{nm}"; s = SER[k]["ser"]
    if len(s) < 12: continue
    A = stat_resid_ac1(s)
    nl = null_ma13(s, seed=7771 + 13 * i)
    PV[k] = dict(A=float(A), q95=float(np.percentile(nl, 95)), p=p_right(A, nl))
bonf = 0.10 / len(PV)
thr_bh = bh([v["p"] for v in PV.values()], q=0.10)
for k, v in PV.items():
    v["sig_bonf"] = bool(v["p"] <= bonf); v["sig_bh"] = bool(v["p"] <= thr_bh and thr_bh > 0)
    say(f"| {k} | {v['A']:+.3f} | {v['q95']:+.3f} | **{v['p']:.4f}** | {'PASS' if v['sig_bonf'] else 'fail'} | {'PASS' if v['sig_bh'] else 'fail'} |")
rf5_broken = bool(not PV[TARGET]["sig_bonf"])
RES["RF5"] = dict(pvals=PV, bonferroni_thr=bonf, bh_thr=thr_bh, broken=rf5_broken)
say("")
say(f"- **RF5 判定**: XAU OOS の p = {PV[TARGET]['p']:.4f} vs Bonferroni 閾値 {bonf:.4f} → **{'BROKEN' if rf5_broken else '不発火'}**")
say("")

# ================= RF6: 帰無のトレンド固定 =================
say("## RF6（申し送り §11-5）— 帰無はトレンド経路を固定している。帯は狭すぎるのか**広すぎる**のか")
say("")
c_term = tr - trend_ma(tr)       # 全代理に共通で混入する決定論項
nl_pr = null_trend_redrawn(ser)
nl_ar = null_trend_ar1(ser)
qpr = (float(np.percentile(nl_pr, 5)), float(np.percentile(nl_pr, 95)))
qar = (float(np.percentile(nl_ar, 5)), float(np.percentile(nl_ar, 95)))
say(f"- (a) 代理残差に**全代理共通で混入する決定論項** `tr − MA13(tr)`: `ac1` = **{ac(c_term,1):+.3f}** / 分散比 `var(c)/var(res)` = **{c_term.var()/res.var():.3f}**")
say(f"  ⇒ 正の AC を持つ項が帰無側にだけ入る ＝ c134 の帰無は**上にずれている（保守的）** 可能性。帰無平均 = {nl_t.mean():+.4f}")
say("")
say("| 帰無の作り方 | 平均 | 90% 帯 | 上端 ≥ +0.232? | 片側 p |")
say("|---|---|---|---|---|")
say(f"| c134 原型（トレンド固定） | {nl_t.mean():+.4f} | [{q5:+.3f}, {q95:+.3f}] | {'YES' if q95>=CLAIM else 'no'} | {p_right(CLAIM, nl_t):.4f} |")
say(f"| **位相ランダム化でトレンドを引き直す** | {nl_pr.mean():+.4f} | [{qpr[0]:+.3f}, {qpr[1]:+.3f}] | {'**YES**' if qpr[1]>=CLAIM else 'no'} | {p_right(CLAIM, nl_pr):.4f} |")
say(f"| AR(1)→MA13 でトレンドを作り直す | {nl_ar.mean():+.4f} | [{qar[0]:+.3f}, {qar[1]:+.3f}] | {'**YES**' if qar[1]>=CLAIM else 'no'} | {p_right(CLAIM, nl_ar):.4f} |")
say("")
rf6_broken = bool(qpr[1] >= CLAIM or qar[1] >= CLAIM)
RES["RF6"] = dict(c_ac1=float(ac(c_term, 1)), c_var_share=float(c_term.var() / res.var()),
                  null_fixed=dict(mean=float(nl_t.mean()), q=[q5, q95], p=p_right(CLAIM, nl_t)),
                  null_phase=dict(mean=float(nl_pr.mean()), q=list(qpr), p=p_right(CLAIM, nl_pr)),
                  null_ar1=dict(mean=float(nl_ar.mean()), q=list(qar), p=p_right(CLAIM, nl_ar)),
                  broken=rf6_broken)
say(f"- **RF6 判定**: BROKEN 条件（引き直し帰無の上端 ≥ +0.232）→ **{'BROKEN' if rf6_broken else '不発火'}**")
say("")

# ================= RF7b: 比でなく差 =================
say("## RF7b（申し送り §11-6）— 「85% が消えた」を**差**で言い直す")
say("")
say("| セル | 生 ac1 | A | **比（c134 の言い方）** | **差（方法論 450 の言い方）** |")
say("|---|---|---|---|---|")
DIFF = {}
for k in ("XAU|IS 2010-2019", "XAU|OOS 2020-2026H1"):
    s = SER[k]["ser"]; r0 = ac(s, 1); A = stat_resid_ac1(s)
    DIFF[k] = dict(raw=float(r0), A=float(A), ratio=float(1 - A / r0), diff=float(A - r0))
    say(f"| {k} | {r0:+.3f} | {A:+.3f} | {1-A/r0:.0%} が消えた | **{A-r0:+.3f}** |")
RES["RF7_diff"] = DIFF
say("")
say("")
say(f"---\n経過 {time.time()-T0:.1f}s / 発注ゼロ・MT5 非接続・既存キャッシュのみ・新規 scan ゼロ・R 不使用。")

open(os.path.join(DATA, "rf134a_gate_edge_mt_null.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "rf134a_gate_edge_mt_null.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
