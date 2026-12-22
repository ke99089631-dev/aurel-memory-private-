# -*- coding: utf-8 -*-
"""
[c133b 同一サイクル内の自己反証] 2026-12-23
c133 の 2 つの副産物を、散文でなくコードで壊しにいく（補遺 C）。
  副産物A: delta の水準が 3 資産とも時代で縮む（XAU -3.80 -> -1.77 等）
     -> 反証A: 窓の「物理的時間幅」が時代で変わっているだけでは（方法論 444 の n 版）
  副産物B: US500~US100 の月平均 delta が Spearman +0.73/+0.74（在外とも置換帯の外）
     -> 反証B: Nbar_perm（順序を完全に壊した同じ多重集合の記録数＝順序情報ゼロ）でも同じだけ相関するのでは
               ＋ 2 指数は同じ市場を 2 回測っているだけでは
出力: data/c133b_counter.md / .json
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

say("# [c133b] c133 の副産物への自己反証（同一サイクル・コードで壊す）— " + time.strftime('%Y-%m-%d %H:%M'))
say("")

def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)
def Ntot(X):
    return rec_count(X).astype(np.float64) + rec_count(-X).astype(np.float64)
def perm_N(X, B, rg):
    acc = np.zeros(X.shape[0])
    for _ in range(B):
        P = rg.random(X.shape).argsort(axis=1)
        acc += Ntot(np.take_along_axis(X, P, axis=1))
    return acc / B

def load(a):
    z = np.load(os.path.join(MAC, ASSETS[a]))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]
    zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0]))
    e = np.flatnonzero(np.diff(f) != 0); rs, re = e[0::2], e[1::2]
    brk = rs[(re - rs) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    return dict(d=d, td=td, ts=ts, cl=cl, zero=zero, grp=grp)

def windows(D, n=128):
    idx = np.flatnonzero(~D["zero"]); g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    X = D["d"][sel].reshape(W, n); T = D["td"][sel].reshape(W, n)
    return dict(X=X, t0=T[:, 0], span=(T[:, -1] - T[:, 0]) / 60.0, W=W)

def months(ts):
    return np.asarray(ts, dtype="datetime64[s]").astype("datetime64[M]").astype(int)
def rankit(x): return np.argsort(np.argsort(x)).astype(float)
def spearman(x, y):
    rx, ry = rankit(x), rankit(y)
    if rx.std() == 0 or ry.std() == 0: return np.nan
    return float(((rx-rx.mean())*(ry-ry.mean())).mean()/(rx.std()*ry.std()))
def perm_band(vx, vy, B=500, seed=777):
    rg = np.random.default_rng(seed)
    nl = np.array([spearman(vx, rg.permutation(vy)) for _ in range(B)])
    return float(np.percentile(nl, 5)), float(np.percentile(nl, 95))

DD = {a: load(a) for a in ASSETS}
W = {}
for a in ASSETS:
    w = windows(DD[a], 128)
    rg = np.random.default_rng(hash(a) % (2**31))
    w["Nbar"] = perm_N(w["X"], B_PERM, rg)
    w["delta"] = Ntot(w["X"]) - w["Nbar"]
    w["mo"] = months(w["t0"])
    W[a] = w

def eras(a):
    if a == "XAU":
        return [("IS 2010-2019", lambda t: t < T2020), ("OOS 2020-2026H1", lambda t: t >= T2020)]
    return [("IS' 2020-2022", lambda t: (t >= T2020) & (t < T2023)),
            ("OOS' 2023-2026H1", lambda t: t >= T2023)]

# --------------------------------------------------- 反証A: 窓の物理時間幅
say("## 反証A — 「delta の縮小」は窓が物理的に短くなっただけではないか（方法論 444 の n 版）")
say("")
say("`delta` は非ゼロ増分 128 本の窓で測る。配信が密になれば同じ 128 本が**より短い実時間**を覆う。")
say("逆持続が実時間の関数なら、覆う時間が縮めば欠損も縮む ＝ 市場の変化ではなく**単位の変化**。")
say("")
say("| 資産 | 窓 | 窓数 | **delta** | 窓の実時間幅 中央値[分] | 同 平均[分] | delta / (幅/60) |")
say("|---|---|---|---|---|---|---|")
A = {}
for a in ASSETS:
    for name, f in eras(a):
        m = f(W[a]["t0"])
        if m.sum() < 10: continue
        d = W[a]["delta"][m].mean(); sp = W[a]["span"][m]
        A[f"{a}|{name}"] = dict(W=int(m.sum()), delta=float(d), span_med=float(np.median(sp)),
                                span_mean=float(sp.mean()), per_hour=float(d / (np.median(sp)/60.0)))
        say(f"| {a} | {name} | {m.sum():,} | **{d:+.4f}** | {np.median(sp):.1f} | {sp.mean():.1f} | {d/(np.median(sp)/60.0):+.4f} |")
RES["counterA"] = A
say("")
rX = A["XAU|IS 2010-2019"]["span_med"] / A["XAU|OOS 2020-2026H1"]["span_med"]
dX = A["XAU|IS 2010-2019"]["delta"] / A["XAU|OOS 2020-2026H1"]["delta"]
say(f"- XAU: 幅の比（在/外） **{rX:.2f}x** vs delta の比 **{dX:.2f}x** "
    f"⇒ {'幅だけでは説明しきれない' if abs(dX - rX) > 0.35 else '**幅の比で説明がつく＝単位の変化**'}")
for a in ["US500", "US100"]:
    k = list(A.keys()); i = [x for x in k if x.startswith(a)]
    r = A[i[0]]["span_med"] / A[i[1]]["span_med"]; dd = A[i[0]]["delta"] / A[i[1]]["delta"]
    say(f"- {a}: 幅の比 **{r:.2f}x** vs delta の比 **{dd:.2f}x** "
        f"⇒ {'幅だけでは説明しきれない' if abs(dd - r) > 0.35 else '**幅の比で説明がつく**'}")
say("")

# --------------------------------------------------- 反証B-1: 順序ゼロのプラセボ
say("## 反証B-1 — 月平均 `Nbar_perm`（順序情報ゼロ）でも同じだけ資産間相関するか")
say("")
say("`Nbar_perm` は同じ増分多重集合を**完全に無秩序化**した記録数 ＝ 裾・尺度・周辺分布の形だけで決まる量。")
say("これが delta と同じだけ相関するなら、c133 §4 の「共有」に**順序固有の情報は無い**。")
say("")
MO = {}
for a in ASSETS:
    mo = W[a]["mo"]; um = np.unique(mo)
    MO[a] = {int(k): (float(W[a]["delta"][mo == k].mean()), float(W[a]["Nbar"][mo == k].mean()))
             for k in um if (mo == k).sum() >= 20}
pairs = [("XAU", "US500"), ("XAU", "US100"), ("US500", "US100")]
M2020 = np.datetime64("2020-01", "M").astype(int); M2023 = np.datetime64("2023-01", "M").astype(int)
say("| 期間 | ペア | 月数 | Spearman(delta) | **Spearman(Nbar_perm)=プラセボ** | 置換帯(プラセボ) | delta は上回るか |")
say("|---|---|---|---|---|---|---|")
B1 = {}
for lab, lo, hi in [("IS' 2020-2022", M2020, M2023), ("OOS' 2023-2026H1", M2023, 10**9)]:
    for x, y in pairs:
        ks = [k for k in sorted(set(MO[x]) & set(MO[y])) if lo <= k < hi]
        if len(ks) < 12: continue
        dx = np.array([MO[x][k][0] for k in ks]); dy = np.array([MO[y][k][0] for k in ks])
        nx = np.array([MO[x][k][1] for k in ks]); ny = np.array([MO[y][k][1] for k in ks])
        sd_, sn_ = spearman(dx, dy), spearman(nx, ny)
        q5, q95 = perm_band(nx, ny)
        B1[f"{lab}|{x}~{y}"] = dict(months=len(ks), sp_delta=sd_, sp_perm=sn_, q5=q5, q95=q95)
        say(f"| {lab} | {x}~{y} | {len(ks)} | {sd_:+.3f} | **{sn_:+.3f}** | [{q5:+.3f}, {q95:+.3f}] | "
            f"{'YES' if sd_ > sn_ else '**NO**'} |")
RES["counterB1"] = B1
say("")

# --------------------------------------------------- 反証B-2: 2 指数は同じ市場か
say("## 反証B-2 — US500 と US100 は「別の資産」か、それとも同じ市場を 2 回測っているだけか")
say("")
t5, t1 = DD["US500"]["ts"], DD["US100"]["ts"]
common, i5, i1 = np.intersect1d(t5, t1, return_indices=True)
c5 = DD["US500"]["cl"][i5]; c1 = DD["US100"]["cl"][i1]
dt = np.diff(common); ok = dt == 300
r5 = np.diff(np.log(c5))[ok]; r1 = np.diff(np.log(c1))[ok]
nz = (r5 != 0) & (r1 != 0)
yrs = np.asarray(common[1:][ok], dtype="datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
say("| 期間 | 同時刻 M5 本数 | corr(dlogUS500, dlogUS100) | 符号一致率 | corr(\\|d\\|,\\|d\\|) |")
say("|---|---|---|---|---|")
B2 = {}
for lab, msk in [("2020-2022", (yrs >= 2020) & (yrs < 2023)), ("2023-2026H1", yrs >= 2023)]:
    k = msk & nz
    if k.sum() < 100: continue
    cc = float(np.corrcoef(r5[k], r1[k])[0, 1])
    sg = float((np.sign(r5[k]) == np.sign(r1[k])).mean())
    ca = float(np.corrcoef(np.abs(r5[k]), np.abs(r1[k]))[0, 1])
    B2[lab] = dict(n=int(k.sum()), corr=cc, sign_agree=sg, corr_abs=ca)
    say(f"| {lab} | {k.sum():,} | **{cc:+.3f}** | **{sg:.3f}** | {ca:+.3f} |")
RES["counterB2"] = B2
say("")

# --------------------------------------------------- 反証B-3: 順序固有の残差は残るか
say("## 反証B-3 — `Nbar_perm` を統制した後に delta の資産間相関は残るか（順序固有の共有の有無）")
say("")
say("| 期間 | ペア | 月数 | Spearman(delta残差) | 置換帯 | 帯の外? |")
say("|---|---|---|---|---|---|")
B3 = {}
for lab, lo, hi in [("IS' 2020-2022", M2020, M2023), ("OOS' 2023-2026H1", M2023, 10**9)]:
    for x, y in pairs:
        ks = [k for k in sorted(set(MO[x]) & set(MO[y])) if lo <= k < hi]
        if len(ks) < 12: continue
        def resid(nm):
            d = np.array([MO[nm][k][0] for k in ks]); p = np.array([MO[nm][k][1] for k in ks])
            Z = np.column_stack([np.ones(len(ks)), p])
            b, *_ = np.linalg.lstsq(Z, d, rcond=None)
            return d - Z @ b
        rx, ry = resid(x), resid(y)
        s = spearman(rx, ry); q5, q95 = perm_band(rx, ry)
        out = bool(s < q5 or s > q95)
        B3[f"{lab}|{x}~{y}"] = dict(months=len(ks), spearman=s, q5=q5, q95=q95, outside=out)
        say(f"| {lab} | {x}~{y} | {len(ks)} | **{s:+.3f}** | [{q5:+.3f}, {q95:+.3f}] | {'YES' if out else 'no'} |")
RES["counterB3"] = B3
say("")
say(f"---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存 npz のみ・新規 scan ゼロ・R 不使用。")
open(os.path.join(DATA, "c133b_counter.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "c133b_counter.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
