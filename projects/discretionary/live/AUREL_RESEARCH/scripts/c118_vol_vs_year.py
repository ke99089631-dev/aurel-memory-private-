# -*- coding: utf-8 -*-
"""
[c118 研究レーン] 2026-12-17 — 記録不足(obs/N2)は「暦年」の関数か「ボラ水準」の関数か
事前固定 = data/c118_prereg.md（本スクリプトより先に保存済み）
rf117 申し送り #3 の標的。既存キャッシュ data/macro/*_m5_close.npz の読みのみ。
新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用（補遺 D2）。
出力: data/c118_vol_vs_year_result.md / .json
"""
import os, json, time, math, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1180217)
GAP = 12; T_SPLIT = 1577836800; B = 120

def sa_records(n):
    k = np.arange(1, n + 1, dtype=float)
    lp = (np.vectorize(math.lgamma)(2*k+1) - 2*np.vectorize(math.lgamma)(k+1) - 2*k*math.log(2.0))
    return float(np.exp(lp).sum())

def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)

def build(sym, N):
    """rf117c と 1 bit も変えない衛生で窓を敷く"""
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // N) * N
    sel = idx[keep]; W = len(sel) // N
    X = d[sel].reshape(W, N); T = td[sel].reshape(W, N)
    return X, T, d, td, zero

def n2_mean(X):
    acc = np.zeros(X.shape[0])
    for _ in range(B):
        P = rng.random(X.shape).argsort(axis=1)
        acc += rec_count(np.take_along_axis(X, P, axis=1))
    return acc / B

def ratio(r, n2, m):
    if m.sum() == 0: return float("nan")
    return float(r[m].mean() / n2[m].mean())

YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])

say(f"# [c118] 記録不足は「年」か「ボラ」か — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say(f"事前固定 = `data/c118_prereg.md`。衛生 GAP={GAP} / 帰無 N2 = 窓内置換 B={B} / 種 1180217 / 分割 2020-01-01。")
say("")

# ---------- (S2) 解析 SA の検算 ----------
sa128 = sa_records(128); sa64 = sa_records(64)
s2_ok = abs(sa128 - 11.8035) < 0.001
say(f"**(S2)** 解析 `<R_128>` = {sa128:.4f}（期待 11.8035）/ `<R_64>` = {sa64:.4f} → "
    f"{'PASS' if s2_ok else 'FAIL'}")
OUT["S2"] = dict(sa128=sa128, sa64=sa64, ok=bool(s2_ok))
say("")

STORE = {}
for sym in ["XAU", "US500", "US100"]:
    for N in ([128, 64] if sym == "XAU" else [128]):
        X, T, d, td, zero = build(sym, N)
        r = rec_count(X).astype(float); n2 = n2_mean(X)
        v = np.median(np.abs(X), axis=1)                      # 窓ボラ（窓内で決まる・先読みなし）
        t0w = T[:, 0]
        yr = 2008 + np.searchsorted(YB, t0w, side="right") - 1
        span = (T[:, -1] - T[:, 0]) / 300.0 + 1.0              # 窓が覆う実時間 bar 数
        flat_w = 1.0 - (N / span)                              # 窓内の flat 率（圧縮で落ちた割合）
        oos = t0w >= T_SPLIT
        STORE[(sym, N)] = dict(r=r, n2=n2, v=v, yr=yr, oos=oos, flat=flat_w, W=len(r))

# ---------- (S1) 複製ゲート ----------
k = ("XAU", 128); S = STORE[k]
w_tot = S["W"]
yrep = {}
for y in [2013, 2021, 2023, 2026]:
    yrep[y] = ratio(S["r"], S["n2"], S["yr"] == y)
exp = {2013: 0.777, 2021: 0.988, 2023: 0.998, 2026: 0.870}
dev = {y: abs(yrep[y] - exp[y]) for y in exp}
s1_ok = (w_tot == 8500) and all(v < 0.005 for v in dev.values())
say("## (S1) 複製ゲート — rf117c / c117 の数字を再現するか")
say("")
say(f"XAU n=128 窓数 `W` = **{w_tot:,}**（期待 8,500 = c117 の IS 5,210 + OOS 3,290）")
say("")
say("| 年 | 本サイクル obs/N2 | rf117c | 差 |")
say("|---|---|---|---|")
for y in exp:
    say(f"| {y} | {yrep[y]:.4f} | {exp[y]:.3f} | {dev[y]:+.4f} |")
say("")
say(f"**(S1) → {'PASS' if s1_ok else 'FAIL'}**")
OUT["S1"] = dict(W=int(w_tot), year_rep={str(y): yrep[y] for y in yrep},
                 expected={str(y): exp[y] for y in exp}, ok=bool(s1_ok))
if not s1_ok:
    say(""); say("**(S1) FAIL ⇒ 事前固定 §5 により以降の数字は報告しない。**")
    open(os.path.join(DATA, "c118_vol_vs_year_result.md"), "w", encoding="utf-8").write("\n".join(L))
    json.dump(OUT, open(os.path.join(DATA, "c118_vol_vs_year.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    raise SystemExit(0)
say("")

# ---------- 主分析: ボラ bin × 時代 ----------
def binned(S, nb):
    v = S["v"]; q = np.quantile(v, np.linspace(0, 1, nb + 1)[1:-1])
    b = np.searchsorted(q, v, side="right")
    return b, q

OUT["main"] = {}
for (sym, N), S in STORE.items():
    res = {}
    r, n2, oos, v, flat = S["r"], S["n2"], S["oos"], S["v"], S["flat"]
    d_raw = ratio(r, n2, oos) - ratio(r, n2, ~oos)
    res["raw"] = dict(IS=ratio(r, n2, ~oos), OOS=ratio(r, n2, oos), gap=d_raw,
                      W_IS=int((~oos).sum()), W_OOS=int(oos.sum()))
    for nb in [3, 5]:
        b, q = binned(S, nb)
        cells = []; gaps = []; wts = []
        for i in range(nb):
            mi = (b == i) & ~oos; mo = (b == i) & oos
            c = dict(bin=i, lo=float(v[b == i].min()), hi=float(v[b == i].max()),
                     med_v=float(np.median(v[b == i])),
                     W_IS=int(mi.sum()), W_OOS=int(mo.sum()),
                     IS=ratio(r, n2, mi), OOS=ratio(r, n2, mo),
                     all=ratio(r, n2, b == i),
                     flat_IS=float(flat[mi].mean()) if mi.sum() else float("nan"),
                     flat_OOS=float(flat[mo].mean()) if mo.sum() else float("nan"))
            c["gap"] = c["OOS"] - c["IS"]
            c["support"] = bool(mi.sum() >= 50 and mo.sum() >= 50)
            cells.append(c)
            if c["support"]:
                gaps.append(c["gap"]); wts.append(mi.sum() + mo.sum())
        adj = float(np.average(gaps, weights=wts)) if gaps else float("nan")
        res[f"bins{nb}"] = dict(cells=cells, gap_adj=adj,
                                retained=float(adj / d_raw) if d_raw else float("nan"))
    # 単調性（三分位・各時代）
    c3 = res["bins3"]["cells"]
    res["mono_IS"] = bool(c3[0]["IS"] > c3[1]["IS"] > c3[2]["IS"])
    res["mono_OOS"] = bool(c3[0]["OOS"] > c3[1]["OOS"] > c3[2]["OOS"])
    res["grad_IS"] = c3[0]["IS"] - c3[2]["IS"]
    res["grad_OOS"] = c3[0]["OOS"] - c3[2]["OOS"]
    OUT["main"][f"{sym}_{N}"] = res

say("## 1. 主結果 — ボラ三分位 × 時代（`obs/N2`）")
say("")
for key in ["XAU_128", "XAU_64", "US500_128", "US100_128"]:
    R_ = OUT["main"][key]; raw = R_["raw"]
    say(f"### {key}  (W_IS={raw['W_IS']:,} / W_OOS={raw['W_OOS']:,})")
    say("")
    say(f"無条件: IS **{raw['IS']:.4f}** / OOS **{raw['OOS']:.4f}** / **Δ_raw = {raw['gap']:+.4f}**")
    say("")
    say("| ボラ三分位 | 中央\\|Δlog\\| | W(IS) | W(OOS) | obs/N2 (IS) | obs/N2 (OOS) | Δ | flat率 IS | flat率 OOS | 支持 |")
    say("|---|---|---|---|---|---|---|---|---|---|")
    for c in R_["bins3"]["cells"]:
        say(f"| T{c['bin']+1} | {c['med_v']*1e4:.2f}bp | {c['W_IS']:,} | {c['W_OOS']:,} | "
            f"{c['IS']:.4f} | {c['OOS']:.4f} | {c['gap']:+.4f} | {c['flat_IS']:.3f} | {c['flat_OOS']:.3f} | "
            f"{'o' if c['support'] else 'x'} |")
    say("")
    say(f"単調減少(IS) = **{R_['mono_IS']}** / 単調減少(OOS) = **{R_['mono_OOS']}** / "
        f"勾配 T1−T3: IS {R_['grad_IS']:+.4f}, OOS {R_['grad_OOS']:+.4f}")
    say(f"**Δ_adj(三分位) = {R_['bins3']['gap_adj']:+.4f}（残存 {R_['bins3']['retained']*100:.1f}%）** / "
        f"Δ_adj(五分位) = {R_['bins5']['gap_adj']:+.4f}（残存 {R_['bins5']['retained']*100:.1f}%）")
    say("")

# ---------- (F3) プラセボ: 時代内でボララベル置換 ----------
say("## 2. (F3) プラセボ — 時代内で窓ボラのラベルを置換（1,000 本）")
say("")
say("| 資産/n | 実測 勾配(T1−T3, 全窓) | 置換 90%ile | 置換 p(片側) | 判定 |")
say("|---|---|---|---|---|")
OUT["placebo"] = {}
for (sym, N), S in STORE.items():
    r, n2, oos, v = S["r"], S["n2"], S["oos"], S["v"]
    b, _ = binned(S, 3)
    obs_g = ratio(r, n2, b == 0) - ratio(r, n2, b == 2)
    sim = np.empty(1000)
    for it in range(1000):
        bp = b.copy()
        for era in [False, True]:
            m = np.flatnonzero(oos == era)
            bp[m] = b[m][rng.permutation(len(m))]
        sim[it] = ratio(r, n2, bp == 0) - ratio(r, n2, bp == 2)
    p = float((sim >= obs_g).mean())
    q90 = float(np.quantile(sim, 0.90))
    OUT["placebo"][f"{sym}_{N}"] = dict(obs=obs_g, q90=q90, p=p,
                                        sim_mean=float(sim.mean()), sim_sd=float(sim.std()))
    say(f"| {sym}/{N} | {obs_g:+.4f} | {q90:+.4f} | {p:.4f} | "
        f"{'勾配は偶然でない' if p < 0.10 else '(F3) 発火'} |")
say("")

# ---------- P4: 年次の外挿対決 ----------
say("## 3. P4 — 年次モデルの外挿対決（2010-19 で当てはめ → 2020-26 を予測）")
say("")
S = STORE[("XAU", 128)]
r, n2, yr, v = S["r"], S["n2"], S["yr"], S["v"]
years = [y for y in sorted(set(yr.tolist())) if (yr == y).sum() >= 20]
ytab = []
for y in years:
    m = yr == y
    ytab.append(dict(y=int(y), W=int(m.sum()), ratio=ratio(r, n2, m),
                     med_v=float(np.median(v[m]))))
ys = np.array([a["y"] for a in ytab], float)
rr = np.array([a["ratio"] for a in ytab])
vv = np.array([a["med_v"] for a in ytab])
wt = np.array([a["W"] for a in ytab], float)
tr = ys < 2020; te = ~tr

def fit_pred(x, y, w, tr, te):
    A = np.vstack([np.ones(tr.sum()), x[tr]]).T
    Wd = np.diag(w[tr])
    beta = np.linalg.solve(A.T @ Wd @ A, A.T @ Wd @ y[tr])
    fit = A @ beta
    resid = y[tr] - fit
    dof = max(tr.sum() - 2, 1)
    sig = float(np.sqrt((w[tr] * resid**2).sum() / w[tr].sum() * tr.sum() / dof))
    pr = beta[0] + beta[1] * x[te]
    rmse = float(np.sqrt(np.average((y[te] - pr)**2, weights=w[te])))
    return beta, pr, rmse, sig

bv, prv, rmse_v, sig_v = fit_pred(np.log(vv), rr, wt, tr, te)
by, pry, rmse_y, sig_y = fit_pred(ys, rr, wt, tr, te)
say("| 年 | W | obs/N2 | 中央\\|Δlog\\| | ボラモデル予測 | 年モデル予測 |")
say("|---|---|---|---|---|---|")
jv = 0
for i, a in enumerate(ytab):
    if te[i]:
        say(f"| {a['y']} | {a['W']:,} | {a['ratio']:.4f} | {a['med_v']*1e4:.2f}bp | "
            f"{prv[jv]:.4f} | {pry[jv]:.4f} |"); jv += 1
    else:
        say(f"| {a['y']} | {a['W']:,} | {a['ratio']:.4f} | {a['med_v']*1e4:.2f}bp | (in-sample) | (in-sample) |")
say("")
say(f"**外挿 RMSE: ボラモデル = {rmse_v:.4f} / 年モデル = {rmse_y:.4f} → "
    f"P4 = {'HIT（ボラの勝ち）' if rmse_v < rmse_y else 'MISS（年の勝ち）'}**")
say(f"IS 当てはめ係数: ボラ `obs/N2 = {bv[0]:.4f} {bv[1]:+.4f}·log v`（残差 SD {sig_v:.4f}）/ "
    f"年 `= {by[0]:.4f} {by[1]:+.5f}·y`（残差 SD {sig_y:.4f}）")
say("")
# P3: 2026 の位置
i26 = [i for i, a in enumerate(ytab) if a["y"] == 2026]
OUT["P3"] = None
if i26:
    i26 = i26[0]; a = ytab[i26]
    p26 = float(bv[0] + bv[1] * math.log(a["med_v"]))
    lo, hi = p26 - 1.645 * sig_v, p26 + 1.645 * sig_v
    inside = bool(lo <= a["ratio"] <= hi)
    p26y = float(by[0] + by[1] * a["y"])
    loy, hiy = p26y - 1.645 * sig_y, p26y + 1.645 * sig_y
    insidey = bool(loy <= a["ratio"] <= hiy)
    say(f"**P3 (2026 の位置)**: 実測 {a['ratio']:.4f} / ボラモデル予測 {p26:.4f} "
        f"90%PI [{lo:.4f}, {hi:.4f}] → **{'含む = HIT' if inside else '外れ = MISS'}** ／ "
        f"年モデル予測 {p26y:.4f} 90%PI [{loy:.4f}, {hiy:.4f}] → {'含む' if insidey else '外れ'}")
    OUT["P3"] = dict(obs=a["ratio"], pred_vol=p26, pi_vol=[lo, hi], inside_vol=inside,
                     pred_year=p26y, pi_year=[loy, hiy], inside_year=insidey,
                     med_v=a["med_v"], W=a["W"])
say("")
OUT["P4"] = dict(rmse_vol=rmse_v, rmse_year=rmse_y, beta_vol=bv.tolist(), beta_year=by.tolist(),
                 sig_vol=sig_v, sig_year=sig_y, years=ytab,
                 pred_vol=prv.tolist(), pred_year=pry.tolist())

# ---------- 判定 ----------
say("## 4. 事前固定の判定")
say("")
m = OUT["main"]["XAU_128"]
P1 = m["mono_IS"] and m["mono_OOS"]
ret = m["bins3"]["retained"]
P2 = ret <= 0.50
P5 = (OUT["main"]["US500_128"]["grad_IS"] > 0 and OUT["main"]["US100_128"]["grad_IS"] > 0)
P3 = OUT["P3"]["inside_vol"] if OUT["P3"] else False
P4 = rmse_v < rmse_y
F1 = ret >= 0.80
F2 = (not m["mono_IS"]) and (not m["mono_OOS"])
F3 = OUT["placebo"]["XAU_128"]["p"] >= 0.10
verdict = "FALSE" if (F1 or F2 or F3) else "SURVIVED"
for nm, val in [("P1 ボラ勾配の単調性(両時代)", P1), ("P2 時代差が 50% 以下に縮む", P2),
                ("P3 2026 がボラ曲線上", P3), ("P4 外挿でボラ > 年", P4), ("P5 指数も同符号", P5)]:
    say(f"- **{nm}** = {'HIT' if val else 'MISS'}")
say("")
say(f"- (F1) 残存 {ret*100:.1f}% ≥ 80% ⇒ {'FIRED' if F1 else 'not fired'}")
say(f"- (F2) 両時代で非単調 ⇒ {'FIRED' if F2 else 'not fired'}")
say(f"- (F3) プラセボ p = {OUT['placebo']['XAU_128']['p']:.4f} ≥ 0.10 ⇒ {'FIRED' if F3 else 'not fired'}")
say("")
say(f"### **H118 = {verdict}**")
OUT["verdict"] = dict(P1=bool(P1), P2=bool(P2), P3=bool(P3), P4=bool(P4), P5=bool(P5),
                      F1=bool(F1), F2=bool(F2), F3=bool(F3), H118=verdict, retained=ret)
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用。")

open(os.path.join(DATA, "c118_vol_vs_year_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c118_vol_vs_year.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c118_vol_vs_year_result.md")
