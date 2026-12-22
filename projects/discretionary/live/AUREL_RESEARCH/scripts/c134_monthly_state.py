# -*- coding: utf-8 -*-
"""
[c134] 2026-12-23 cycle134 — H161: 月スケールの delta 持続は「使える遅い状態」か、低周波トレンドの別名か。
事前固定: data/c134_prereg.md（コードを書く前に保存済み）。
窓作り/記録数/delta は c133c_horizon.py L28-51 と **ビット単位で同一**（実装差を交絡にしない）。
既存 npz のみ・新規 scan ゼロ・R 不使用・発注ゼロ。
出力: data/c134_monthly_state.md / .json / c134_delta_cache.npz
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}

GAP = 12; B_PERM = 40; N_WIN = 128; MIN_W = 20; MA = 13; B_NULL = 2000
T2020 = 1577836800; T2023 = 1672531200
ASSETS = ["XAU", "US500", "US100"]
FILES = {"XAU": "XAU_m5_close.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}
SEED_BASE = 20261223  # 固定整数 seed（hash() 由来 seed は禁止・rf133 衛生指摘）


# ---------- c133c / rf133_common と同一（改変禁止） ----------
def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)


def Ntot(X):
    return rec_count(X).astype(np.float64) + rec_count(-X).astype(np.float64)


def load(a):
    z = np.load(os.path.join(MAC, FILES[a]))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0]))
    e = np.flatnonzero(np.diff(f) != 0); rs, re = e[0::2], e[1::2]
    brk = rs[(re - rs) >= GAP]
    return dict(d=d, td=td, zero=zero, grp=np.searchsorted(brk, np.arange(len(d)), side="right"))


def windows(D, n=N_WIN):
    idx = np.flatnonzero(~D["zero"]); g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    keep = (np.arange(len(idx)) - first) < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    X = D["d"][sel].reshape(W, n); T = D["td"][sel].reshape(W, n)
    return dict(X=X, t0=T[:, 0], W=W)


def ac(v, k=1):
    v = np.asarray(v, float)
    if len(v) < k + 8: return np.nan
    a, b = v[:-k], v[k:]
    if a.std() == 0 or b.std() == 0: return np.nan
    return float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std()))


# ---------- c134 の追加部 ----------
def delta_of(X, seed, B=B_PERM):
    rg = np.random.default_rng(seed)
    acc = np.zeros(X.shape[0])
    for _ in range(B):
        P = rg.random(X.shape).argsort(axis=1)
        acc += Ntot(np.take_along_axis(X, P, axis=1))
    return Ntot(X) - acc / B


def trend_ma(ser, w=MA):
    """中心化 w か月移動平均（端は利用可能分で正規化）。"""
    n = len(ser); h = w // 2; out = np.empty(n)
    for i in range(n):
        lo, hi = max(0, i - h), min(n, i + h + 1)
        out[i] = ser[lo:hi].mean()
    return out


def stat_resid_ac1(ser):
    return ac(ser - trend_ma(ser), 1)


def null_ma13(ser, B=B_NULL, seed=7771):
    """★帰無: trend + 置換(resid) で代理系列を作り、**代理からトレンドを再推定**して ac1 を測る。
    MA フィルタ自身が誘導する負の AC を帰無側も同じだけ浴びる（帰無の誤指定回避）。"""
    rg = np.random.default_rng(seed)
    tr = trend_ma(ser); res = ser - tr
    out = np.empty(B)
    for b in range(B):
        sur = tr + rg.permutation(res)
        out[b] = ac(sur - trend_ma(sur), 1)
    return out


def null_simple(ser, B=B_NULL, seed=7772):
    rg = np.random.default_rng(seed)
    res = ser - trend_ma(ser)
    return np.array([ac(rg.permutation(res), 1) for _ in range(B)])


def monthly(delta, t0, mask, min_w=MIN_W):
    mo = np.asarray(t0, dtype="datetime64[s]").astype("datetime64[M]").astype(int)
    um = np.unique(mo[mask]); ser = []; keys = []; ns = []; halves = []
    for k in um:
        s = mask & (mo == k)
        nw = int(s.sum())
        if nw >= min_w:
            v = delta[s]
            ser.append(float(v.mean())); keys.append(int(k)); ns.append(nw)
            halves.append((float(v[0::2].mean()), float(v[1::2].mean())))
    return np.asarray(ser), np.asarray(keys), np.asarray(ns), np.asarray(halves)


def eras_for(a, t0):
    if a == "XAU":
        return [("IS 2010-2019", t0 < T2020), ("OOS 2020-2026H1", t0 >= T2020)]
    return [("IS' 2020-2022", (t0 >= T2020) & (t0 < T2023)), ("OOS' 2023-2026H1", t0 >= T2023)]


say("# [c134] H161 — 月次 delta の持続は「遅い状態」か「時代ドリフト」か — " + time.strftime('%Y-%m-%d %H:%M'))
say("")
say("事前固定: `data/c134_prereg.md`（コードを書く前に保存）。既存 npz のみ・新規 scan ゼロ・R 不使用。")
say("")

# ---------------- 1. delta を作る ----------------
CACHE = {}
for i, a in enumerate(ASSETS):
    D = load(a); w = windows(D)
    dl = delta_of(w["X"], SEED_BASE + i)
    # 月次の配信特性（H160・E 用）: flat率 / log median|Δ| / 月内窓数
    mo_raw = np.asarray(D["td"], dtype="datetime64[s]").astype("datetime64[M]").astype(int)
    CACHE[a] = dict(delta=dl, t0=w["t0"], W=w["W"], mo_raw=mo_raw, zero=D["zero"], absd=np.abs(D["d"]))
    say(f"- `{a}`: 窓 {w['W']:,} 本（n={N_WIN}）/ delta mean **{dl.mean():+.3f}** / sd {dl.std():.3f}")
say("")
np.savez_compressed(os.path.join(DATA, "c134_delta_cache.npz"),
                    **{f"{a}_delta": CACHE[a]["delta"] for a in ASSETS},
                    **{f"{a}_t0": CACHE[a]["t0"] for a in ASSETS})

# ---------------- 2. 主表 ----------------
say("## 主表 — A: MA13 残差 ac1（＝低周波トレンドを抜いた後の lag-1 AC）")
say("")
say("| 資産 | 期間 | 月数 | 生 ac1 | **雑音込み上限**(F4) | **A: MA13残差 ac1** | 帰無90%帯(再推定) | 帯外? | B: ac6 / ac1^6 | R(split-half) |")
say("|---|---|---|---|---|---|---|---|---|---|")
CELL = {}
for a in ASSETS:
    C = CACHE[a]
    for name, m in eras_for(a, C["t0"]):
        if m.sum() < 50: continue
        ser, keys, ns, halves = monthly(C["delta"], C["t0"], m)
        if len(ser) < 8: continue
        raw_ac1 = ac(ser, 1)
        # F4: 雑音込み上限（rf133c B6' と同じ分解）
        pooled = []
        mo = np.asarray(C["t0"], dtype="datetime64[s]").astype("datetime64[M]").astype(int)
        for k in keys:
            v = C["delta"][m & (mo == k)]
            pooled.append(((v - v.mean()) ** 2).sum())
        within_var = float(np.sum(pooled) / max(1, (ns.sum() - len(ns))))
        se2 = within_var / float(np.median(ns))
        tot = float(ser.var())
        ceiling = max(0.0, (tot - se2)) / tot if tot > 0 else np.nan
        # A
        A = stat_resid_ac1(ser)
        nl = null_ma13(ser); q5, q95 = float(np.percentile(nl, 5)), float(np.percentile(nl, 95))
        outside = bool(A < q5 or A > q95)
        z = (A - nl.mean()) / nl.std() if nl.std() > 0 else np.nan
        # B: ACF の尾（残差で測る）
        res = ser - trend_ma(ser)
        a1, a6 = ac(res, 1), ac(res, 6)
        ratio = (a6 / (a1 ** 6)) if (not np.isnan(a1) and not np.isnan(a6) and abs(a1) > 1e-9) else np.nan
        # R: split-half（Spearman-Brown）
        h = np.asarray(halves)
        rh = float(np.corrcoef(h[:, 0], h[:, 1])[0, 1]) if len(h) > 3 else np.nan
        Rsb = (2 * rh / (1 + rh)) if (not np.isnan(rh) and rh > -0.999) else np.nan
        CELL[f"{a}|{name}"] = dict(months=int(len(ser)), raw_ac1=raw_ac1, ceiling=ceiling,
                                   A=A, q5=q5, q95=q95, outside=outside, z=float(z),
                                   ac1_res=a1, ac6_res=a6, tail_ratio=float(ratio) if ratio == ratio else None,
                                   R_halfsplit=float(rh) if rh == rh else None,
                                   R_sb=float(Rsb) if Rsb == Rsb else None,
                                   ser=[float(x) for x in ser], keys=[int(x) for x in keys],
                                   nwin=[int(x) for x in ns])
        say(f"| {a} | {name} | {len(ser)} | {raw_ac1:+.3f} | {ceiling:.3f} | **{A:+.3f}** | "
            f"[{q5:+.3f}, {q95:+.3f}] | {'YES' if outside else 'no'} | "
            f"{(f'{ratio:+.2f}' if ratio == ratio else 'n/a')} | {(f'{Rsb:.3f}' if Rsb == Rsb else 'n/a')} |")
RES["cells"] = {k: {kk: vv for kk, vv in v.items() if kk not in ("ser", "keys", "nwin")} for k, v in CELL.items()}
RES["series"] = {k: dict(ser=v["ser"], keys=v["keys"], nwin=v["nwin"]) for k, v in CELL.items()}
say("")

# ---------------- 3. F5: カレンダー人工物（28日ビン × 4 オフセット） ----------------
say("## F5（H160）— 暦月でなく 28 日ビンを 0/7/14/21 日ずらす。ac1 は境界の選び方に依存するか")
say("")
say("| 資産 | 期間 | off=0 | off=7 | off=14 | off=21 | **sd** | F5(>0.10)? |")
say("|---|---|---|---|---|---|---|---|")
CAL = {}
for a in ASSETS:
    C = CACHE[a]
    for name, m in eras_for(a, C["t0"]):
        if m.sum() < 50: continue
        vals = []
        for off in (0, 7, 14, 21):
            b = ((C["t0"] - off * 86400) // (28 * 86400)).astype(np.int64)
            ub = np.unique(b[m]); s2 = []
            for k in ub:
                sel = m & (b == k)
                if sel.sum() >= MIN_W: s2.append(float(C["delta"][sel].mean()))
            s2 = np.asarray(s2)
            vals.append(stat_resid_ac1(s2) if len(s2) >= 12 else np.nan)
        vals = np.asarray(vals, float)
        sd = float(np.nanstd(vals))
        CAL[f"{a}|{name}"] = dict(vals=[None if v != v else float(v) for v in vals], sd=sd, fire=bool(sd > 0.10))
        say(f"| {a} | {name} | " + " | ".join((f"{v:+.3f}" if v == v else "n/a") for v in vals) +
            f" | **{sd:.3f}** | {'FIRE' if sd > 0.10 else 'no'} |")
RES["calendar_F5"] = CAL
say("")

# ---------------- 4. F6/P4: 配信特性の統制 ----------------
say("## P4/F6（H160）— 配信特性（flat率・刻み・月内窓数）＋トレンドを統制した後も残るか")
say("")
say("| 資産 | 期間 | A(統制前) | **A'(統制後)** | 保持率 | P4(>=50%)? |")
say("|---|---|---|---|---|---|")
CTRL = {}
for a in ASSETS:
    C = CACHE[a]
    for name, m in eras_for(a, C["t0"]):
        key = f"{a}|{name}"
        if key not in CELL: continue
        ser = np.asarray(CELL[key]["ser"]); keys = np.asarray(CELL[key]["keys"]); ns = np.asarray(CELL[key]["nwin"])
        flat = []; lmed = []
        for k in keys:
            sm = (C["mo_raw"] == k)
            flat.append(float(C["zero"][sm].mean()) if sm.sum() else np.nan)
            nz = C["absd"][sm & ~C["zero"]]
            lmed.append(float(np.log(np.median(nz))) if nz.size else np.nan)
        Xd = np.column_stack([np.ones(len(ser)), np.asarray(flat), np.asarray(lmed), ns.astype(float)])
        ok = np.isfinite(Xd).all(axis=1)
        res = ser - trend_ma(ser)
        A_before = ac(res, 1)
        if ok.sum() >= 12:
            beta, *_ = np.linalg.lstsq(Xd[ok], res[ok], rcond=None)
            r2 = res.copy(); r2[ok] = res[ok] - Xd[ok] @ beta
            A_after = ac(r2[ok], 1)
        else:
            A_after = np.nan
        keep = (A_after / A_before) if (A_before == A_before and abs(A_before) > 1e-9 and A_after == A_after) else np.nan
        CTRL[key] = dict(A_before=float(A_before), A_after=None if A_after != A_after else float(A_after),
                         keep=None if keep != keep else float(keep),
                         p4=bool(keep == keep and keep >= 0.5))
        say(f"| {a} | {name} | {A_before:+.3f} | **{(f'{A_after:+.3f}' if A_after == A_after else 'n/a')}** | "
            f"{(f'{keep:+.0%}' if keep == keep else 'n/a')} | {'HIT' if (keep == keep and keep >= 0.5) else 'MISS'} |")
RES["control_P4"] = CTRL
say("")

# ---------------- 5. F0: 合成交換可能データでの校正 ----------------
say("## F0（校正・方法論 443）— 合成の交換可能データに**同じパイプライン全体**を通す（20 反復・固定 seed）")
say("")
ref = CELL.get("XAU|IS 2010-2019")
nmo = len(ref["ser"]) if ref else 120
nper = int(np.median(ref["nwin"])) if ref else 43
accA = []
for rep in range(20):
    rg = np.random.default_rng(90000 + rep)
    Wsyn = nmo * nper
    Xs = rg.normal(0.0002, 0.01, size=(Wsyn, N_WIN))  # ドリフトつきガウス iid ＝ 交換可能
    ds = delta_of(Xs, 50000 + rep, B=B_PERM)
    sersyn = ds.reshape(nmo, nper).mean(axis=1)
    accA.append(stat_resid_ac1(sersyn))
accA = np.asarray(accA, float)
mA, sA = float(np.nanmean(accA)), float(np.nanstd(accA))
f0 = bool(abs(mA) > 2 * sA)
say(f"- 合成 `A = MA13残差 ac1` の **平均 {mA:+.4f} / 反復間 sd {sA:.4f}** → 閾値 `2×sd = {2*sA:.4f}` → **F0 {'FIRE（推定量 失格）' if f0 else '不発火'}**")
say(f"- 合成（交換可能）での `A` の実現値の範囲: [{np.nanmin(accA):+.4f}, {np.nanmax(accA):+.4f}]（n={len(accA)} 反復・合成は 1 反復 {nmo} か月 × {nper} 窓）")
say(f"- **検出不能帯**（実データで |A| がこれ以下なら合成の揺らぎと区別できない）: `|A| < {2*sA:.4f}`")
RES["F0"] = dict(mean=mA, sd=sA, thr=2 * sA, fire=f0, reps=20, months=nmo, win_per_month=nper)
say("")

say(f"---\n経過 {time.time()-T0:.1f}s / 発注ゼロ・MT5 非接続・既存 npz のみ・新規 scan ゼロ・R 不使用。")
open(os.path.join(DATA, "c134_monthly_state.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "c134_monthly_state.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
