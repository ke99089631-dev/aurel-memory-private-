# -*- coding: utf-8 -*-
"""
[c132c] 2026-12-22 — c132b §D が出した最強の反証を詰める:
「D は “セッション再開 pop” の人工物か、それともセッション内部にも在るか」
1. 窓位置（セッション内 0/1/2+）別の D
2. 先頭窓を除いた D に、年ブロック 90%CI と 符号乱択帰無（2 seed）を付ける
3. 指数 2 本の OOS' についても同じ切り方
読みのみ・発注ゼロ・R 不使用。出力: data/c132c_resume.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}; rng = np.random.default_rng(13202)
GAP = 12; T2020 = 1577836800; T2023 = 1672531200; N = 128; B = 40

def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)
def asym(X): return rec_count(X).astype(np.float64) - rec_count(-X).astype(np.float64)
def Dvec(X, B=B, rg=None):
    rg = rg or rng; W, n = X.shape; acc = np.zeros(W); st = np.empty(B)
    for b in range(B):
        P = rg.random((W, n)).argsort(axis=1)
        a = asym(np.take_along_axis(X, P, axis=1)); acc += a; st[b] = a.mean()
    return asym(X) - acc / B, float(st.std(ddof=1))
def yrboot(v, yr, Bb=1000):
    uy = np.unique(yr); parts = {y: v[yr == y] for y in uy}; out = np.empty(Bb)
    for b in range(Bb):
        pick = rng.choice(uy, size=len(uy), replace=True)
        out[b] = np.concatenate([parts[y] for y in pick]).mean()
    return float(np.percentile(out, 5)), float(np.percentile(out, 95))

def load(f):
    z = np.load(os.path.join(MAC, f)); ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    a = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(a) != 0)
    rs, re = e[0::2], e[1::2]; brk = rs[(re - rs) >= GAP]
    return dict(d=d, td=td, zero=zero, grp=np.searchsorted(brk, np.arange(len(d)), side="right"))
def windows(D, n):
    idx = np.flatnonzero(~D["zero"]); g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]; pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n; sel = idx[keep]; W = len(sel) // n
    return dict(X=D["d"][sel].reshape(W, n), t0=D["td"][sel].reshape(W, n)[:, 0],
                wpos=(pos[keep].reshape(W, n)[:, 0] // n))

say(f"# [c132c] 「D はセッション再開 pop の人工物か」— {time.strftime('%Y-%m-%d %H:%M')}")
say("c132b §D が出した最強の反証を詰める。事前固定は書き換えない（本節も事前固定外の攻撃）。")
say("")

SET = {"XAU": ("XAU_m5_close.npz", [("IS 2010-2019", lambda t: t < T2020), ("OOS 2020-2026H1", lambda t: t >= T2020)]),
       "US500": ("US500_m5_close.npz", [("OOS' 2023-2026H1", lambda t: t >= T2023)]),
       "US100": ("US100_m5_close.npz", [("OOS' 2023-2026H1", lambda t: t >= T2023)])}

say("## 1. セッション内の窓位置別 D（位置 0 = 再開直後の 128 手）")
say("| 資産 | 窓 | 位置0 D (n) | 位置1 D (n) | 位置≥2 D (n) |")
say("|---|---|---|---|---|")
W_ = {}
for a, (f, ers) in SET.items():
    W_[a] = windows(load(f), N)
    for nm, fn in ers:
        m = fn(W_[a]["t0"]); p = W_[a]["wpos"][m]; X = W_[a]["X"][m]
        cells = []
        for sel in [p == 0, p == 1, p >= 2]:
            if sel.sum() < 100: cells.append("n/a"); continue
            d, sd = Dvec(X[sel], B=20)
            cells.append(f"**{d.mean():+.4f}** ({sel.sum():,}, sd {sd:.3f})")
            R.setdefault("by_pos", {})[f"{a}|{nm}|{len(cells)-1}"] = dict(D=float(d.mean()), n=int(sel.sum()), sd=sd)
        say(f"| {a} | {nm} | " + " | ".join(cells) + " |")
say("")

say("## 2. 先頭窓（位置0）を除いた D — 年ブロック 90%CI と 符号乱択帰無つき")
say("| 資産 | 窓 | n | **D(位置≥1)** | 置換 sd | 90%CI(年ブロック) | 符号乱択帰無 D (2 seed) | 0 を跨ぐ? |")
say("|---|---|---|---|---|---|---|---|")
for a, (f, ers) in SET.items():
    for nm, fn in ers:
        m = fn(W_[a]["t0"]); p = W_[a]["wpos"][m]
        X = W_[a]["X"][m][p >= 1]; t = W_[a]["t0"][m][p >= 1]
        if len(X) < 200: continue
        yr = np.asarray(t, dtype="datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
        d, sd = Dvec(X); lo, hi = yrboot(d, yr)
        nulls = []
        for s in range(2):
            rg = np.random.default_rng(700 + s); sg = rg.integers(0, 2, X.shape) * 2 - 1
            dn, _ = Dvec(np.abs(X) * sg, B=20, rg=rg); nulls.append(float(dn.mean()))
        cross = (lo <= 0 <= hi)
        say(f"| {a} | {nm} | {len(X):,} | **{d.mean():+.4f}** | {sd:.4f} | [{lo:+.4f}, {hi:+.4f}] | "
            f"{', '.join(f'{v:+.4f}' for v in nulls)} | {'**YES**' if cross else 'NO'} |")
        R.setdefault("no_first", {})[f"{a}|{nm}"] = dict(n=int(len(X)), D=float(d.mean()), sd=sd,
                                                         lo=lo, hi=hi, nulls=nulls, crosses_zero=bool(cross))
say("")
say(f"---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・既存 npz の読みのみ・R 不使用。")
open(os.path.join(DATA, "c132c_resume.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(R, open(os.path.join(DATA, "c132c_resume.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
