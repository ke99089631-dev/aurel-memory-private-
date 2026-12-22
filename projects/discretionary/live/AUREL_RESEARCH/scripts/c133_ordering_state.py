# -*- coding: utf-8 -*-
"""
[c133 研究レーン・探索] 2026-12-23
H156 = 「順序の欠損 delta は“状態”か（時間的に持続し、資産を跨いで共有されるか）」
事前固定 = data/c133_prereg.md（本スクリプトを書く前に保存済み）
既存 npz の読みのみ。MT5 非接続・外部通信なし・発注なし。R 不使用（補遺 D2）。
出力: data/c133_ordering_state.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}
rng = np.random.default_rng(13300)

GAP = 12
T2020 = 1577836800
T2023 = 1672531200
B_PERM = 40       # Nbar_perm 用
B_NULL = 30       # rho1 の帰無（置換窓を「観測」として扱う反復）
ASSETS = {"XAU": "XAU_m5_close.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}

say("# [c133] 順序の欠損 delta は状態か — 時間持続 rho1 と資産間共有 — " + time.strftime('%Y-%m-%d %H:%M'))
say("事前固定: `data/c133_prereg.md`（コードを書く前に保存）。探索枠。R 不使用。既存 npz のみ・新規 scan ゼロ。")
say("")

# ----------------------------------------------------------------- 推定量
def rec_count(X):
    """X:(W,n) 増分 -> 厳密上側記録数（S_0=0 起点）。c117/c132 と同一実装。"""
    S = np.cumsum(X, axis=1)
    A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)

def Ntot(X):
    """両側記録数 N = R+ + R-。"""
    return rec_count(X).astype(np.float64) + rec_count(-X).astype(np.float64)

def perm_N(X, B, rg):
    """窓内置換の N 平均（多重集合＝尺度・裾・ドリフト・周辺分布を保存、順序だけ壊す）。"""
    W, n = X.shape
    acc = np.zeros(W)
    for _ in range(B):
        P = rg.random((W, n)).argsort(axis=1)
        acc += Ntot(np.take_along_axis(X, P, axis=1))
    return acc / B

def perm_draw(X, rg):
    """置換を 1 回引いてその N を返す（帰無の『観測』）。"""
    P = rg.random(X.shape).argsort(axis=1)
    return Ntot(np.take_along_axis(X, P, axis=1))

# ----------------------------------------------------------------- データ
def load(a):
    z = np.load(os.path.join(MAC, ASSETS[a]))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]
    zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0]))
    e = np.flatnonzero(np.diff(f) != 0)
    rs, re = e[0::2], e[1::2]
    brk = rs[(re - rs) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    return dict(d=d, td=td, zero=zero, grp=grp)

def windows(D, n):
    """c132 と同一の build（圧縮・GAP=12 セッション分割・非重複 n 本窓）＋ 群/位置を返す。"""
    idx = np.flatnonzero(~D["zero"])
    g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]
    if len(sel) < n: return None
    W = len(sel) // n
    X = D["d"][sel].reshape(W, n)
    T = D["td"][sel].reshape(W, n)
    gg = g[keep].reshape(W, n)
    wg = gg[:, 0]
    bad = gg[:, 0] != gg[:, -1]
    # セッション内の窓位置
    wpos = np.zeros(W, dtype=int)
    if W > 1:
        same = wg[1:] == wg[:-1]
        c = 0
        for i in range(1, W):
            c = c + 1 if same[i-1] else 0
            wpos[i] = c
    return dict(X=X, t0=T[:, 0], W=W, wg=wg, wpos=wpos, bad=bad)

def years(ts):
    return np.asarray(ts, dtype="datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
def months(ts):
    return np.asarray(ts, dtype="datetime64[s]").astype("datetime64[M]").astype(int)

def pos_resid(v, wpos, cap=2):
    """位置セル平均を抜く（方法論 444: 位置ラベルは時代で距離が変わる→位置で必ず中心化）。"""
    p = np.minimum(wpos, cap)
    out = v.astype(float).copy()
    for k in np.unique(p):
        m = p == k
        out[m] -= out[m].mean()
    return out

def lag1(v, wg, wpos, bad):
    """同一セッション内・位置が連続する隣接窓ペアの Pearson 相関。"""
    ok = ~bad
    i = np.arange(len(v) - 1)
    m = ok[i] & ok[i+1] & (wg[i] == wg[i+1]) & (wpos[i+1] == wpos[i] + 1)
    a, b = v[i][m], v[i+1][m]
    if len(a) < 30: return np.nan, 0
    sa, sb = a.std(), b.std()
    if sa == 0 or sb == 0: return np.nan, len(a)
    return float(((a - a.mean()) * (b - b.mean())).mean() / (sa * sb)), int(len(a))

def rankit(x):
    o = np.argsort(np.argsort(x)).astype(float)
    return o
def spearman(x, y):
    rx, ry = rankit(x), rankit(y)
    sx, sy = rx.std(), ry.std()
    if sx == 0 or sy == 0: return np.nan
    return float(((rx - rx.mean()) * (ry - ry.mean())).mean() / (sx * sy))

# ----------------------------------------------------------------- (S0) 境界効果 assert
say("## (S0) 境界規約の assert（事前固定 §7）")
Zc = rng.standard_normal((400, 128)) + 0.002
n_obs0 = Ntot(Zc); n_prm0 = perm_N(Zc, 8, np.random.default_rng(7))
say(f"- `N` は `S_0=0` 起点の境界項を持つ（合成で N_obs 平均 {n_obs0.mean():.3f} / N_perm 平均 {n_prm0.mean():.3f}）。")
say(f"- **両項が同じ規約を通るので delta から落ちる**: 合成（交換可能）で delta 平均 **{float((n_obs0-n_prm0).mean()):+.4f}**。")
RES["s0"] = dict(N_obs=float(n_obs0.mean()), N_perm=float(n_prm0.mean()), delta=float((n_obs0-n_prm0).mean()))
say("")

# ----------------------------------------------------------------- (F0) 校正（方法論 443: 閾値は実測ノイズの倍数）
say("## (F0) 校正 — 交換可能な合成データで `rho1(delta)` のノイズを先に実測する（方法論 443）")
reps = []
for r in range(20):
    rg = np.random.default_rng(900 + r)
    Xc = rg.standard_normal((1200, 128)) + 0.02
    dl = Ntot(Xc) - perm_N(Xc, B_PERM, rg)
    wgc = np.repeat(np.arange(400), 3)          # 1 セッション 3 窓の合成構造
    wpc = np.tile(np.arange(3), 400)
    rr, _ = lag1(pos_resid(dl, wpc), wgc, wpc, np.zeros(1200, bool))
    reps.append(rr)
reps = np.array(reps, dtype=float)
f0_mean, f0_sd = float(np.nanmean(reps)), float(np.nanstd(reps, ddof=1))
f0_fire = bool(abs(f0_mean) > 2 * f0_sd)
say(f"- 20 反復: `mean rho1` = **{f0_mean:+.4f}**、反復間 sd = **{f0_sd:.4f}**（1 ドローの実測ノイズ）。")
say(f"- 事前固定 F0（`|mean| > 2 x sd`）: **{'FIRED' if f0_fire else 'not fired'}** ⇒ 推定量は交換可能データで無偏。")
say(f"- ★ 以後 `|rho1| < {2*f0_sd:.4f}` は **この推定量では検出不能**（c132 の F0 失敗＝絶対値閾値の再発を防ぐ）。")
RES["F0"] = dict(mean=f0_mean, sd=f0_sd, fired=f0_fire, reps=[None if np.isnan(x) else float(x) for x in reps])
say("")

# ----------------------------------------------------------------- 本体
DD = {a: load(a) for a in ASSETS}
def eras(a):
    if a == "XAU":
        return [("IS 2010-2019", lambda t: t < T2020), ("OOS 2020-2026H1", lambda t: t >= T2020)]
    return [("IS' 2020-2022", lambda t: (t >= T2020) & (t < T2023)),
            ("OOS' 2023-2026H1", lambda t: t >= T2023)]

CACHE = {}
def prep(a, n):
    key = (a, n)
    if key in CACHE: return CACHE[key]
    w = windows(DD[a], n)
    if w is None: CACHE[key] = None; return None
    rg = np.random.default_rng(hash((a, n)) % (2**31))
    Nb = perm_N(w["X"], B_PERM, rg)
    w["delta"] = Ntot(w["X"]) - Nb
    w["Nbar"] = Nb
    w["v"] = np.log(np.median(np.abs(w["X"]), axis=1) + 1e-12)
    w["absS"] = np.abs(w["X"].sum(axis=1))
    w["yr"] = years(w["t0"]); w["mo"] = months(w["t0"])
    CACHE[key] = w
    return w

# ---- 1. 水準（P1）
say("## 1. 水準 — `delta = N_obs - Nbar_perm`（両側記録数・単位 = 本/窓）  ... P1")
say("")
say("| 資産 | 窓 | n=128 窓数 | N_obs | Nbar_perm | **delta** | obs/perm | corr(delta, logボラ) |")
say("|---|---|---|---|---|---|---|---|")
LV = {}
for a in ASSETS:
    w = prep(a, 128)
    for name, f in eras(a):
        m = f(w["t0"])
        if m.sum() < 10: continue
        no = Ntot(w["X"][m]).mean(); nb = w["Nbar"][m].mean(); dl = w["delta"][m]
        cv = np.corrcoef(dl, w["v"][m])[0, 1]
        LV[f"{a}|{name}"] = dict(W=int(m.sum()), N_obs=float(no), N_perm=float(nb),
                                 delta=float(dl.mean()), ratio=float(no/nb), corr_v=float(cv))
        say(f"| {a} | {name} | {m.sum():,} | {no:.3f} | {nb:.3f} | **{dl.mean():+.4f}** | {no/nb:.4f} | {cv:+.3f} |")
RES["levels"] = LV
say("")
p1 = all(v["delta"] < 0 for v in LV.values())
say(f"**P1（3 資産 x 在/外 すべてで delta < 0）= {'HIT' if p1 else 'MISS'}**")
say("")

# ---- 2. 時間持続 rho1（P2/P3/F1/F2/F5）
say("## 2. 時間持続 — 同一セッション内の隣接窓の lag-1 自己相関 `rho1(delta)`  ... P2/P3")
say("")
say("正本 = **位置残差**（セッション内の窓位置 0/1/2+ のセル平均を抜く・方法論 444）。生も併記。")
say("帰無 = 窓内置換を 1 回引いて「観測」として同じ手順を通す反復（B=30）。中心は帰無平均で取る（c132 の教訓）。")
say("")
say("| 資産 | 窓 | ペア数 | rho1 生 | **rho1 位置残差** | 帰無平均 | 帰無 sd | **z（中心化）** |")
say("|---|---|---|---|---|---|---|---|")
RHO = {}
for a in ASSETS:
    for n in (128, 64):
        w = prep(a, n)
        if w is None: continue
        for name, f in eras(a):
            m = f(w["t0"])
            if m.sum() < 50: continue
            dl, wg, wp, bd = w["delta"][m], w["wg"][m], w["wpos"][m], w["bad"][m]
            r_raw, npair = lag1(dl, wg, wp, bd)
            r_res, _ = lag1(pos_resid(dl, wp), wg, wp, bd)
            if npair < 30: continue
            rg = np.random.default_rng(4000 + n + hash(a) % 1000)
            Xm = w["X"][m]; Nb = w["Nbar"][m]
            nulls = []
            for _ in range(B_NULL):
                dn = perm_draw(Xm, rg) - Nb
                rn, _ = lag1(pos_resid(dn, wp), wg, wp, bd)
                nulls.append(rn)
            nulls = np.array(nulls, dtype=float)
            nm, ns = float(np.nanmean(nulls)), float(np.nanstd(nulls, ddof=1))
            z = (r_res - nm) / ns if ns > 0 else np.nan
            RHO[f"{a}|{n}|{name}"] = dict(n=n, W=int(m.sum()), pairs=npair, raw=r_raw, res=r_res,
                                          null_mean=nm, null_sd=ns, z=float(z))
            tag = f"{a} n={n}"
            say(f"| {tag} | {name} | {npair:,} | {r_raw:+.4f} | **{r_res:+.4f}** | {nm:+.4f} | {ns:.4f} | **{z:+.2f}** |")
RES["rho1"] = RHO
say("")

K_IS, K_OOS = "XAU|128|IS 2010-2019", "XAU|128|OOS 2020-2026H1"
xi, xo = RHO.get(K_IS), RHO.get(K_OOS)
p2 = bool(xi and xi["res"] > 0 and abs(xi["z"]) >= 2)
p3 = bool(xi and xo and np.sign(xi["res"]) == np.sign(xo["res"]))
f1 = bool(xi and xo and np.sign(xi["res"]) != np.sign(xo["res"]))
f2 = bool(xi and abs(xi["z"]) < 2)
f3 = bool(xi and xo and (xi["W"] < 200 or xo["W"] < 200))

# F5: leave-one-year-out（XAU 在）
say("### F5 — 1 年抜き（XAU 在 n=128・位置残差 rho1）")
w = prep("XAU", 128); m = w["t0"] < T2020
dl, wg, wp, bd, yr = w["delta"][m], w["wg"][m], w["wpos"][m], w["bad"][m], w["yr"][m]
loo = {}
for y in np.unique(yr):
    k = yr != y
    rr, npr = lag1(pos_resid(dl[k], wp[k]), wg[k], wp[k], bd[k])
    if npr >= 30: loo[int(y)] = float(rr)
say("| 抜いた年 | " + " | ".join(str(y) for y in loo) + " |")
say("|---|" + "---|" * len(loo))
say("| rho1 | " + " | ".join(f"{v:+.4f}" for v in loo.values()) + " |")
f5 = bool(loo and (min(loo.values()) < 0 < max(loo.values())))
say(f"- **F5 = {'FIRED' if f5 else 'not fired'}**（符号反転 {'あり' if f5 else 'なし'}・範囲 [{min(loo.values()):+.4f}, {max(loo.values()):+.4f}]）")
RES["loo"] = loo
say("")

# ---- 3. ボラの別名か（P5/F4）
say("## 3. delta はボラ/符号チャネルの別名か — 共変量回帰後の残差 rho1  ... P5/F4")
say("")
say("統制: `logボラ v`（窓内 median|dlog|）・`|sum dlog|`（符号チャネル）・位置ダミー（0/1/2+）。")
say("")
say("| 資産 | 窓 | rho1 位置残差 | **rho1 共変量残差** | 保持率 | R2(delta ~ 共変量) |")
say("|---|---|---|---|---|---|")
P5T = {}
for a in ASSETS:
    w = prep(a, 128)
    for name, f in eras(a):
        m = f(w["t0"])
        if m.sum() < 50: continue
        dl, wp = w["delta"][m], w["wpos"][m]
        P = np.minimum(wp, 2)
        Zd = np.column_stack([np.ones(m.sum()), w["v"][m], w["absS"][m],
                              (P == 1).astype(float), (P >= 2).astype(float)])
        beta, *_ = np.linalg.lstsq(Zd, dl, rcond=None)
        resid = dl - Zd @ beta
        r2 = 1 - resid.var() / dl.var() if dl.var() > 0 else 0.0
        base = RHO.get(f"{a}|128|{name}", {}).get("res", np.nan)
        rr, npr = lag1(resid, w["wg"][m], wp, w["bad"][m])
        keep = rr / base if (base and not np.isnan(base) and base != 0) else np.nan
        P5T[f"{a}|{name}"] = dict(base=float(base), cov=float(rr), keep=float(keep), r2=float(r2))
        say(f"| {a} | {name} | {base:+.4f} | **{rr:+.4f}** | {keep:.2f} | {r2:.4f} |")
RES["p5"] = P5T
kx = P5T.get("XAU|IS 2010-2019", {})
p5 = bool(kx and not np.isnan(kx.get("keep", np.nan)) and kx["keep"] >= 0.50)
f4 = not p5
say("")
say(f"**P5（XAU 在 の共変量残差 rho1 が生の 50% 以上を保持）= {'HIT' if p5 else 'MISS'}** / **F4 = {'FIRED' if f4 else 'not fired'}**")
say("")

# ---- 4. 資産間共有（P4/F6）
say("## 4. 資産間共有 — 月平均 delta の Spearman（共通クリーン期 2020+：指数の日曜再開は 2020 から）  ... P4/F6")
say("")
MO = {}
for a in ASSETS:
    w = prep(a, 128)
    mo, dl = w["mo"], w["delta"]
    um = np.unique(mo)
    MO[a] = {int(k): float(dl[mo == k].mean()) for k in um if (mo == k).sum() >= 20}
pairs = [("XAU", "US500"), ("XAU", "US100"), ("US500", "US100")]
M2020 = (np.datetime64("2020-01", "M")).astype(int)
M2023 = (np.datetime64("2023-01", "M")).astype(int)
say("| 期間 | ペア | 月数 | Spearman | 置換帰無 90% 帯 | 帯の外? |")
say("|---|---|---|---|---|---|")
CROSS = {}
for lab, lo, hi in [("IS' 2020-2022", M2020, M2023), ("OOS' 2023-2026H1", M2023, 10**9)]:
    for x, y in pairs:
        ks = sorted(set(MO[x]) & set(MO[y]))
        ks = [k for k in ks if lo <= k < hi]
        if len(ks) < 12: continue
        vx = np.array([MO[x][k] for k in ks]); vy = np.array([MO[y][k] for k in ks])
        s = spearman(vx, vy)
        rg = np.random.default_rng(777)
        nl = np.array([spearman(vx, rg.permutation(vy)) for _ in range(500)])
        q5, q95 = float(np.percentile(nl, 5)), float(np.percentile(nl, 95))
        out = bool(s < q5 or s > q95)
        CROSS[f"{lab}|{x}~{y}"] = dict(months=len(ks), spearman=float(s), q5=q5, q95=q95, outside=out)
        say(f"| {lab} | {x}~{y} | {len(ks)} | **{s:+.3f}** | [{q5:+.3f}, {q95:+.3f}] | {'YES' if out else 'no'} |")
RES["cross"] = CROSS
p4 = bool(CROSS) and all(v["spearman"] > 0 for v in CROSS.values())
f6 = not (bool(CROSS) and all(v["outside"] for v in CROSS.values()))
say("")
say(f"**P4（在'/外' とも 3 ペア全部正）= {'HIT' if p4 else 'MISS'}** / **F6（置換帯の中が 1 つでもある）= {'FIRED' if f6 else 'not fired'}**")
say("")

# ---- 判定
say("## 5. 事前固定の判定（c133_prereg.md §3〜§5・数字を見てから書き換えない）")
hits = 0
for k, v, d in [("P1", p1, "3 資産 x 在/外 で delta < 0"),
                ("P2", p2, "XAU 在 の位置残差 rho1 > 0 かつ |z| >= 2"),
                ("P3", p3, "XAU 外 の rho1 が 在 と同符号"),
                ("P4", p4, "月平均 delta の資産間 Spearman が在'/外' とも 3 ペア正"),
                ("P5", p5, "共変量残差 rho1 が生の 50% 以上")]:
    hits += int(v); say(f"- **{k} = {'HIT' if v else 'MISS'}** — {d}")
say("")
fired = []
for k, v, d in [("F0", f0_fire, "校正で |mean rho1| > 2 x 実測sd"), ("F1", f1, "rho1 が 在/外 で符号反転"),
                ("F2", f2, "XAU 在 の |z| < 2（検出できていない）"), ("F3", f3, "有効窓数 < 200"),
                ("F4", f4, "共変量残差が生の 50% 未満＝ボラ/符号の別名"),
                ("F5", f5, "1 年抜きで符号反転"), ("F6", f6, "資産間相関が置換帯の中")]:
    if v: fired.append(k)
    say(f"- **{k} = {'FIRED' if v else 'not fired'}** — {d}")
hard = [k for k in fired if k in ("F0", "F1", "F2", "F3")]
if hard:
    verdict = "H156 = 名乗らない（主条項 " + ",".join(hard) + " 発火）"
elif "F4" in fired:
    verdict = "H156 = 状態だが新規性ゼロ（ボラ/符号チャネルの別名）"
elif "F6" in fired or "F5" in fired:
    verdict = "H156 = 時間的には状態・資産横断/頑健性は未確認（弱める）"
else:
    verdict = f"H156 = 反証条項ゼロ・HIT {hits}/5 ⇒ レジーム・メーター候補として backlog へ"
say("")
say(f"**判定: {verdict}（HIT {hits}/5・発火 {fired if fired else 'なし'}）**")
RES["prereg"] = dict(P1=p1, P2=p2, P3=p3, P4=p4, P5=p5, hits=hits, fired=fired, verdict=verdict)

say("")
say(f"---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存 npz のみ・新規 scan ゼロ・R 不使用・書込は AUREL_RESEARCH 配下のみ。")
open(os.path.join(DATA, "c133_ordering_state.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "c133_ordering_state.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
