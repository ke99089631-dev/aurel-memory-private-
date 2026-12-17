# -*- coding: utf-8 -*-
"""
[c119b 研究レーン] 2026-12-17 — c119 の (S3) FAIL を受けた較正。
H119 は事前固定 (S3) により FALSE（符号の読みが逆だった）。本スクリプトは「死んだ仮説の救済」ではなく、
(S3) が暴いた **符号写像そのものを測る** ための較正梯子 + 実データの登記（看板にしない）+ (F4) 位置統制。
事前固定 = data/c119_prereg.md（§5 (S3) / §6 (F4)）。既存 npz の読みのみ・新規 scan ゼロ・R 不使用。
出力: data/c119b_sign_map_result.md / .json
"""
import os, json, time, math, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1190217)
GAP = 12; T_SPLIT = 1577836800
ARC_V = 0.125
ARC_C = (2.0/math.pi) * (math.asin(math.sqrt(0.6)) - math.asin(math.sqrt(0.4)))
YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])


def build(sym, N):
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
    return d[sel].reshape(W, N), td[sel].reshape(W, N)


def pstats(X):
    S = np.cumsum(X, axis=1)
    return (S > 0.0).mean(axis=1), (np.argmax(S, axis=1) + 1.0) / X.shape[1]


def Vc(v):
    return float(np.var(v, ddof=1)), float(((v >= 0.4) & (v <= 0.6)).mean())


def null_f(X, b):
    W = X.shape[0]
    F = np.empty((b, W)); T = np.empty((b, W))
    for i in range(b):
        Xp = rng.permuted(X, axis=1)
        F[i], T[i] = pstats(Xp)
    return F, T


def ratios(fp, tm, F, T, m=None):
    if m is None:
        m = np.ones(len(fp), bool)
    Vo, Co = Vc(fp[m]); Vto, _ = Vc(tm[m])
    vn = np.array([Vc(F[i][m])[0] for i in range(F.shape[0])])
    cn = np.array([Vc(F[i][m])[1] for i in range(F.shape[0])])
    vtn = np.array([Vc(T[i][m])[0] for i in range(T.shape[0])])
    return dict(W=int(m.sum()), V_obs=Vo, V_n2=float(vn.mean()), V_ratio=Vo/vn.mean(),
                V_n2_sd=float(vn.std(ddof=1)), V_p=float((vn <= Vo).mean()),
                C_obs=Co, C_n2=float(cn.mean()), C_ratio=Co/cn.mean(),
                Vt_ratio=Vto/vtn.mean())


def sign_markov(shape, rho):
    W, N = shape
    s = np.empty(shape)
    s[:, 0] = np.where(rng.random(W) < 0.5, 1.0, -1.0)
    flip = rng.random(shape) >= (1.0 + rho) / 2.0
    for k in range(1, N):
        s[:, k] = np.where(flip[:, k], -s[:, k-1], s[:, k-1])
    return s


say(f"# [c119b] 符号写像の較正梯子 + 実データ登記 + (F4) 位置統制 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("c119 の **(S3) FAIL** を受けた後続。H119 は事前固定どおり **FALSE**（予測した符号の向きが逆だった）。")
say("ここで測るのは「統計量が何を読むのか」の写像であって、死んだ仮説の救済ではない。")
say("")

X128, T128 = build("XAU", 128)
A128 = np.abs(X128)
W128 = X128.shape[0]
X32, T32 = build("XAU", 32)
A32 = np.abs(X32)

# ---------- 1. 較正梯子 ----------
say("## 1. 較正梯子 — 実データの `|Δ|` 列に 1 ラグ符号マルコフ（相関 ρ）を張った合成 path")
say("")
say("帰無 N2 = 同じ合成 path の窓内順序置換（B=40）。`|Δ|` の多重集合も `S_n` も合成と帰無で同一。")
say("")
say("| ρ (lag1 符号相関) | n | Var(f+) obs | N2 | **V 比** | N2 の MC sd | C 比 | V(t_max) 比 |")
say("|---|---|---|---|---|---|---|---|")
lad = {}
for N, Aa in [(128, A128), (32, A32)]:
    for rho in [-0.4, -0.2, -0.1, 0.0, 0.1, 0.2, 0.4]:
        Xs = Aa * sign_markov(Aa.shape, rho)
        fps, tms = pstats(Xs)
        F, T = null_f(Xs, 40)
        r = ratios(fps, tms, F, T)
        lad[f"n{N}_rho{rho}"] = r
        say(f"| {rho:+.1f} | {N} | {r['V_obs']:.4f} | {r['V_n2']:.4f} | **{r['V_ratio']:.4f}** | "
            f"{r['V_n2_sd']/r['V_n2']*100:.2f}% | {r['C_ratio']:.4f} | {r['Vt_ratio']:.4f} |")
OUT["ladder"] = lad
say("")
v128 = [lad[f"n128_rho{r}"]["V_ratio"] for r in [-0.4, -0.2, -0.1, 0.0, 0.1, 0.2, 0.4]]
mono = all(v128[i] > v128[i+1] for i in range(len(v128)-1))
say(f"n=128 の V 比は ρ に対して**単調減少 = {mono}**（{v128[0]:.4f} → {v128[-1]:.4f}・range {v128[0]-v128[-1]:.4f}）")
say("")
say("**読み（c119 の事前固定が間違えていた点）**: `V(f+)_obs/N2 < 1` は **平均回帰ではなく「符号の持続（ラン構造）」**を意味する。")
say("機構: 持続な符号列は同符号のブロックを作るので、負ブロックが先に来る窓では正味が上でも path は長く 0 の下に居る。")
say("順序置換はこのブロックを溶かして単調に近い path にするので、**帰無のほうが f+ が両端に寄る**。")
say("")
OUT["ladder_mono"] = bool(mono)

# ---------- 2. 実データの登記（看板にしない） ----------
say("## 2. 実データ（登記のみ・看板にしない / H119 は既に FALSE）")
say("")
say("| 資産/n | 窓 | V 比 ALL | p(置換) | V 比 IS | V 比 OOS | Δ(OOS−IS) | C 比 ALL | V(t_max) 比 ALL |")
say("|---|---|---|---|---|---|---|---|---|")
real = {}
SETS = [("XAU", 32, X32, T32), ("XAU", 64, None, None), ("XAU", 128, X128, T128),
        ("XAU", 256, None, None), ("XAU", 512, None, None),
        ("US500", 128, None, None), ("US100", 128, None, None)]
for sym, N, Xc, Tc in SETS:
    X, T = (Xc, Tc) if Xc is not None else build(sym, N)
    fp, tm = pstats(X)
    F, TT = null_f(X, 60)
    oos = T[:, 0] >= T_SPLIT
    a = ratios(fp, tm, F, TT)
    ri = ratios(fp, tm, F, TT, ~oos) if (~oos).sum() >= 50 else None
    ro = ratios(fp, tm, F, TT, oos) if oos.sum() >= 50 else None
    real[f"{sym}_{N}"] = dict(ALL=a, IS=ri, OOS=ro)
    vi = ri["V_ratio"] if ri else float("nan"); vo = ro["V_ratio"] if ro else float("nan")
    say(f"| {sym}/{N} | {a['W']:,} | **{a['V_ratio']:.4f}** | {a['V_p']:.4f} | {vi:.4f} | {vo:.4f} | "
        f"{vo-vi:+.4f} | {a['C_ratio']:.4f} | {a['Vt_ratio']:.4f} |")
    if sym == "XAU" and N == 128:
        keep = (X, T, fp, tm, F, TT, oos)
OUT["real"] = real
say("")

# ---------- 3. 年ブロック bootstrap（XAU n=128） ----------
X, T, fp, tm, F, TT, oos = keep
yr = 2008 + np.searchsorted(YB, T[:, 0], side="right") - 1
years = np.array(sorted(set(yr.tolist())))
say("## 3. XAU n=128 の年ブロック bootstrap 90%CI（400 本・帰無は 20 レプリカの平均）")
say("")
def boot_ratio(mask, nb=400, nrep=20):
    ysel = [y for y in years if ((yr == y) & mask).sum() >= 30]
    pools = {y: np.flatnonzero((yr == y) & mask) for y in ysel}
    out = np.empty(nb)
    for i in range(nb):
        pick = rng.choice(ysel, size=len(ysel), replace=True)
        idx = np.concatenate([pools[y] for y in pick])
        vo = np.var(fp[idx], ddof=1)
        vn = np.mean([np.var(F[j][idx], ddof=1) for j in rng.choice(F.shape[0], nrep, replace=False)])
        out[i] = vo / vn
    return float(np.quantile(out, 0.05)), float(np.quantile(out, 0.95)), float(out.mean())
ci = {}
for lab, m in [("ALL", np.ones(len(fp), bool)), ("IS", ~oos), ("OOS", oos)]:
    lo, hi, mu = boot_ratio(m)
    r_ = real["XAU_128"][lab]
    ci[lab] = dict(lo=lo, hi=hi, boot_mean=mu, point=r_["V_ratio"])
    say(f"- **{lab}**: 点推定 {r_['V_ratio']:.4f} / 90%CI **[{lo:.4f}, {hi:.4f}]** / "
        f"1.0 を {'含む（＝区別できない）' if lo <= 1.0 <= hi else '除外'}")
OUT["boot"] = ci
say("")

# ---------- 4. (F4) 位置統制 ----------
say("## 4. (F4) 位置 `p = argmax|Δ|/n` 四分位での統制（rf118 申し送り #3 の返済）")
say("")
p = (np.argmax(np.abs(X), axis=1) + 1.0) / X.shape[1]
qs = np.quantile(p, [0.25, 0.5, 0.75])
pq = np.searchsorted(qs, p, side="right")
say("| 位置四分位 | 中央 p | W | V 比 | C 比 | W(IS) | V 比 IS | W(OOS) | V 比 OOS |")
say("|---|---|---|---|---|---|---|---|---|")
cells = []
for q in range(4):
    m = pq == q
    r_ = ratios(fp, tm, F, TT, m)
    mi, mo = m & ~oos, m & oos
    ri = ratios(fp, tm, F, TT, mi) if mi.sum() >= 50 else None
    ro = ratios(fp, tm, F, TT, mo) if mo.sum() >= 50 else None
    cells.append(dict(q=q, med_p=float(np.median(p[m])), all=r_,
                      IS=ri, OOS=ro))
    say(f"| Q{q+1} | {np.median(p[m]):.3f} | {r_['W']:,} | {r_['V_ratio']:.4f} | {r_['C_ratio']:.4f} | "
        f"{int(mi.sum()):,} | {ri['V_ratio'] if ri else float('nan'):.4f} | {int(mo.sum()):,} | "
        f"{ro['V_ratio'] if ro else float('nan'):.4f} |")
dev_all = abs(real["XAU_128"]["ALL"]["V_ratio"] - 1)
wsum = sum(c["all"]["W"] for c in cells)
dev_in = sum(abs(c["all"]["V_ratio"] - 1) * c["all"]["W"] for c in cells) / wsum
retained = dev_in / dev_all if dev_all > 0 else float("nan")
say("")
say(f"無条件の乖離 `|V 比 − 1|` = {dev_all:.4f} → 位置四分位の層内加重平均 = {dev_in:.4f} "
    f"⇒ **残存 {retained*100:.1f}%**（(F4) は 50% 未満で発火）")
OUT["F4"] = dict(cells=cells, dev_all=dev_all, dev_in=dev_in, retained=retained,
                 fired=bool(retained < 0.50))
say("")

# ---------- 5. 梯子で読む ----------
say("## 5. 梯子で実測を読む（内挿・XAU n=128）")
say("")
rl = [(-0.4, lad["n128_rho-0.4"]["V_ratio"]), (-0.2, lad["n128_rho-0.2"]["V_ratio"]),
      (-0.1, lad["n128_rho-0.1"]["V_ratio"]), (0.0, lad["n128_rho0.0"]["V_ratio"]),
      (0.1, lad["n128_rho0.1"]["V_ratio"]), (0.2, lad["n128_rho0.2"]["V_ratio"]),
      (0.4, lad["n128_rho0.4"]["V_ratio"])]
xr = np.array([a[0] for a in rl]); yv = np.array([a[1] for a in rl])
o = np.argsort(yv)
imp = {}
for lab in ["ALL", "IS", "OOS"]:
    v = real["XAU_128"][lab]["V_ratio"]
    rho_hat = float(np.interp(v, yv[o], xr[o]))
    imp[lab] = dict(V_ratio=v, rho_implied=rho_hat)
    say(f"- **{lab}**: V 比 {v:.4f} → 梯子上の含意 ρ ≈ **{rho_hat:+.3f}**"
        f"{'（梯子の外・外挿禁止）' if (v > yv.max() or v < yv.min()) else ''}")
OUT["implied"] = imp
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用。")

open(os.path.join(DATA, "c119b_sign_map_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c119b_sign_map.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c119b_sign_map_result.md")
