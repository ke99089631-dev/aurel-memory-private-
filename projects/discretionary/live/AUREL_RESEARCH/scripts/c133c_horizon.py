# -*- coding: utf-8 -*-
"""
[c133c] 2026-12-23 ★事後・記述のみ（事前固定に含まれない。主張には使わない＝方法論 434）
c133 の結論「delta は状態ではなく水準」への**最も重大な反証**を数値化する:
  窓 1 本の実時間幅は中央値 640 分 ＝ 隣接窓の rho1 は「約 10.6 時間ラグ」の持続しか測っていない。
  一方 c133b 反証A で水準は時代間で 1.5〜2.1 倍動く（単位変化ではない）。
  ⇒ 「10.6h では状態でない」と「年スケールでは動く」は両立する。未検査なのは**月〜四半期**。
出力: data/c133c_horizon.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}
GAP = 12; B_PERM = 40
T2020 = 1577836800; T2023 = 1672531200
ASSETS = {"XAU": "XAU_m5_close.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}

say("# [c133c] ★事後・記述 — 「状態でない」はどの地平での話か（主張に使わない）— " + time.strftime('%Y-%m-%d %H:%M'))
say("")
say("**この節は事前固定 `c133_prereg.md` に含まれない。** c133 の結論への反証を散文でなく数で置くためだけの記述（方法論 434）。")
say("")

def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)
def Ntot(X): return rec_count(X).astype(np.float64) + rec_count(-X).astype(np.float64)

def load(a):
    z = np.load(os.path.join(MAC, ASSETS[a]))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0]))
    e = np.flatnonzero(np.diff(f) != 0); rs, re = e[0::2], e[1::2]
    brk = rs[(re - rs) >= GAP]
    return dict(d=d, td=td, zero=zero, grp=np.searchsorted(brk, np.arange(len(d)), side="right"))

def windows(D, n=128):
    idx = np.flatnonzero(~D["zero"]); g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    keep = (np.arange(len(idx)) - first) < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    X = D["d"][sel].reshape(W, n); T = D["td"][sel].reshape(W, n)
    return dict(X=X, t0=T[:, 0], W=W)

def ac1(v):
    v = np.asarray(v, float)
    if len(v) < 8: return np.nan
    a, b = v[:-1], v[1:]
    if a.std() == 0 or b.std() == 0: return np.nan
    return float(((a-a.mean())*(b-b.mean())).mean()/(a.std()*b.std()))

DD = {a: load(a) for a in ASSETS}
say("| 資産 | 期間 | 月数 | 月平均 delta の sd | **月系列 lag-1 AC** | 置換帰無 90% 帯 | 帯の外? | 年平均 delta（最初→最後） |")
say("|---|---|---|---|---|---|---|---|")
OUT = {}
for a in ASSETS:
    w = windows(DD[a], 128)
    rg = np.random.default_rng(hash(a) % (2**31))
    acc = np.zeros(w["W"])
    for _ in range(B_PERM):
        P = rg.random(w["X"].shape).argsort(axis=1)
        acc += Ntot(np.take_along_axis(w["X"], P, axis=1))
    delta = Ntot(w["X"]) - acc / B_PERM
    mo = np.asarray(w["t0"], dtype="datetime64[s]").astype("datetime64[M]").astype(int)
    yr = np.asarray(w["t0"], dtype="datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    eras = ([("IS 2010-2019", w["t0"] < T2020), ("OOS 2020-2026H1", w["t0"] >= T2020)] if a == "XAU"
            else [("IS' 2020-2022", (w["t0"] >= T2020) & (w["t0"] < T2023)), ("OOS' 2023-2026H1", w["t0"] >= T2023)])
    for name, m in eras:
        if m.sum() < 50: continue
        um = np.unique(mo[m])
        ser = np.array([delta[m][mo[m] == k].mean() for k in um if (mo[m] == k).sum() >= 20])
        if len(ser) < 8: continue
        r = ac1(ser)
        rg2 = np.random.default_rng(31)
        nl = np.array([ac1(rg2.permutation(ser)) for _ in range(1000)])
        q5, q95 = float(np.percentile(nl, 5)), float(np.percentile(nl, 95))
        uy = np.unique(yr[m])
        ys = [float(delta[m][yr[m] == y].mean()) for y in uy]
        OUT[f"{a}|{name}"] = dict(months=len(ser), sd=float(ser.std()), ac1=r, q5=q5, q95=q95,
                                  outside=bool(r < q5 or r > q95), yr_first=ys[0], yr_last=ys[-1],
                                  yr_series={int(y): v for y, v in zip(uy, ys)})
        say(f"| {a} | {name} | {len(ser)} | {ser.std():.3f} | **{r:+.3f}** | [{q5:+.3f}, {q95:+.3f}] | "
            f"{'YES' if (r < q5 or r > q95) else 'no'} | {ys[0]:+.3f} → {ys[-1]:+.3f} |")
RES["monthly"] = OUT
say("")
say("**読み（記述のみ）**: 窓 1 本 ≈ 640 分なので、c133 §2 の `rho1` は **約 10.6 時間ラグ**の持続しか見ていない。")
say("月スケールの AC が帯の外なら、c133 の「状態ではない」は**地平限定の主張**に弱まる。")
say("")
say(f"---\n経過 {time.time()-t0:.1f}s / 事後・記述・主張に使わない。発注ゼロ・既存 npz のみ・R 不使用。")
open(os.path.join(DATA, "c133c_horizon.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "c133c_horizon.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
