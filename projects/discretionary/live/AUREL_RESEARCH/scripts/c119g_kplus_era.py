# -*- coding: utf-8 -*-
"""
[c119g 研究レーン] 2026-12-17 — c119f が特定した「本当の道具」= `Var(k+/n)` を時代で切る（補遺 D2 準拠）。
k+ = 窓内の上げ足の本数 / n。iid 符号（p=1/2）の帰無は **解析的に Var = 1/(4n)**（MC 不要・c119f で 0.00196 vs 1/512 = 0.0019531 と一致確認済）。
比 κ = Var(k+/n)_obs / (1/(4n))。κ < 1 = 「上げ足の本数が公平コインより散らばらない（過少分散）」。
出力: data/c119g_kplus_era_result.md / .json
"""
import os, json, time, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1190217)
GAP = 12; T_SPLIT = 1577836800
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


def kap(k, N):
    return float(np.var(k, ddof=1)) / (0.25 / N)


say(f"# [c119g] 上げ足本数の過少分散 κ を時代・年で切る — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("κ = `Var(k+/n)_obs ÷ 1/(4n)`（帰無は解析・MC 不要）。κ<1 = 公平コインより散らばらない。")
say("参考（c119f の較正梯子・XAU n=128 の |Δ| に符号マルコフ）: ρ=−0.4 → 0.441 / ρ=0 → 1.012 / ρ=+0.4 → 2.284。")
say("")
say("| 資産/n | W | κ ALL | 90%CI(年ブロック) | κ IS | κ OOS | Δ(OOS−IS) | 含意 ρ(ALL) |")
say("|---|---|---|---|---|---|---|---|")
# 梯子（解析帰無で引き直す・内挿用）
Xr, _ = build("XAU", 128); Ar = np.abs(Xr)
def sign_markov(shape, rho):
    W, N = shape
    s = np.empty(shape); s[:, 0] = np.where(rng.random(W) < 0.5, 1.0, -1.0)
    flip = rng.random(shape) >= (1.0 + rho) / 2.0
    for k in range(1, N):
        s[:, k] = np.where(flip[:, k], -s[:, k-1], s[:, k-1])
    return s
rh = [-0.4, -0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.4]
lad = []
for r_ in rh:
    Xs = Ar * sign_markov(Ar.shape, r_)
    lad.append(kap((Xs > 0).mean(axis=1), 128))
OUT["ladder"] = dict(rho=rh, kappa=lad)
lo_ = np.argsort(lad)

OUT["cells"] = {}
for sym, Ns in [("XAU", [32, 64, 128, 256]), ("US500", [128]), ("US100", [128])]:
    for N in Ns:
        X, T = build(sym, N)
        k = (X > 0).mean(axis=1)
        oos = T[:, 0] >= T_SPLIT
        yr = 2008 + np.searchsorted(YB, T[:, 0], side="right") - 1
        ka = kap(k, N)
        ki = kap(k[~oos], N) if (~oos).sum() >= 50 else float("nan")
        ko = kap(k[oos], N) if oos.sum() >= 50 else float("nan")
        ys = [y for y in sorted(set(yr.tolist())) if (yr == y).sum() >= 30]
        pools = {y: np.flatnonzero(yr == y) for y in ys}
        bs = np.empty(1000)
        for i in range(1000):
            pick = rng.choice(ys, size=len(ys), replace=True)
            bs[i] = kap(k[np.concatenate([pools[y] for y in pick])], N)
        lo, hi = float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95))
        imp = float(np.interp(ka, np.array(lad)[lo_], np.array(rh)[lo_])) if N == 128 else float("nan")
        OUT["cells"][f"{sym}_{N}"] = dict(W=int(len(k)), kappa=ka, ci=[lo, hi], IS=ki, OOS=ko,
                                          gap=ko - ki, implied_rho=imp,
                                          mean_k=float(k.mean()))
        say(f"| {sym}/{N} | {len(k):,} | **{ka:.4f}** | [{lo:.4f}, {hi:.4f}] | {ki:.4f} | {ko:.4f} | "
            f"{ko-ki:+.4f} | {imp:+.3f} |")
say("")
say("梯子（XAU n=128・解析帰無）: " + " / ".join(f"ρ={r_:+.1f}→{v:.3f}" for r_, v in zip(rh, lad)))
say("")

# 年別（XAU n=128）
X, T = build("XAU", 128); k = (X > 0).mean(axis=1)
yr = 2008 + np.searchsorted(YB, T[:, 0], side="right") - 1
say("## 年別 κ（XAU n=128）")
say("")
say("| 年 | W | κ | 平均 k+ |")
say("|---|---|---|---|")
yrow = []
for y in sorted(set(yr.tolist())):
    m = yr == y
    if m.sum() < 30: continue
    v = kap(k[m], 128)
    yrow.append(dict(y=int(y), W=int(m.sum()), kappa=v, mean_k=float(k[m].mean())))
    say(f"| {y} | {m.sum():,} | {v:.4f} | {k[m].mean():.4f} |")
OUT["years"] = yrow
say("")
ks = [a["kappa"] for a in yrow]
say(f"17 年すべてで κ < 1 = **{all(v < 1 for v in ks)}**（最大 {max(ks):.4f} @ {yrow[int(np.argmax(ks))]['y']} / "
    f"最小 {min(ks):.4f} @ {yrow[int(np.argmin(ks))]['y']}）")
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用。")
open(os.path.join(DATA, "c119g_kplus_era_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c119g_kplus_era.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c119g_kplus_era_result.md")
