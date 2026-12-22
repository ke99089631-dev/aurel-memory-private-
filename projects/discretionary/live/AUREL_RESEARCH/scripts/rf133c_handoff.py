# -*- coding: utf-8 -*-
"""
[rf133c] 2026-12-23 反証レーン — c133 §11 の申し送り 2/4/5 への回答 ＋ rf133b B6 の自己修理。
  T2 (§11-2): rho1 の符号を n で掃く。「不安定」か「地平(分)の関数」か。
  T3 (§11-4): 位置残差の cap を掃く。z=-4.94 は選択でどこまで動くか。
  T4 (§11-5): 帰無 sd を B_NULL=30 でなく 150 で測り直す（rf132 A4 と同じ家族の検査）。
  B6': rf133b の分散分解は**プールした sd**を使っていて月間分散を二重計上していた。月内プール sd で修理。
実装は c133_ordering_state.py L71-120 と同一（windows/pos_resid/lag1）。
出力: data/rf133c_handoff.md / .json
"""
import os, json, time, numpy as np
import rf133_common as C

t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}

say("# [rf133c] 申し送り 2/4/5 への回答 ＋ 自己修理 — " + time.strftime("%Y-%m-%d %H:%M"))
say("")


# ---- c133 と同一実装（windows は群/位置/bad を返す版）
def windows_c133(D, n):
    idx = np.flatnonzero(~D["zero"]); g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]
    if len(sel) < n: return None
    W = len(sel) // n
    X = D["d"][sel].reshape(W, n); T = D["td"][sel].reshape(W, n)
    gg = g[keep].reshape(W, n); wg = gg[:, 0]; bad = gg[:, 0] != gg[:, -1]
    wpos = np.zeros(W, dtype=int)
    if W > 1:
        same = wg[1:] == wg[:-1]; c = 0
        for i in range(1, W):
            c = c + 1 if same[i - 1] else 0
            wpos[i] = c
    return dict(X=X, t0=T[:, 0], t1=T[:, -1], W=W, wg=wg, wpos=wpos, bad=bad)


def pos_resid(v, wpos, cap=2):
    if cap is None: return v.astype(float).copy()
    p = np.minimum(wpos, cap)
    out = v.astype(float).copy()
    for k in np.unique(p):
        m = p == k
        out[m] -= out[m].mean()
    return out


def lag1(v, wg, wpos, bad):
    ok = ~bad; i = np.arange(len(v) - 1)
    m = ok[i] & ok[i + 1] & (wg[i] == wg[i + 1]) & (wpos[i + 1] == wpos[i] + 1)
    a, b = v[i][m], v[i + 1][m]
    if len(a) < 30: return np.nan, 0
    sa, sb = a.std(), b.std()
    if sa == 0 or sb == 0: return np.nan, len(a)
    return float(((a - a.mean()) * (b - b.mean())).mean() / (sa * sb)), int(len(a))


def perm_N(X, B, rg):
    acc = np.zeros(X.shape[0])
    for _ in range(B):
        P = rg.random(X.shape).argsort(axis=1)
        acc += C.Ntot(np.take_along_axis(X, P, axis=1))
    return acc / B


def perm_draw(X, rg):
    P = rg.random(X.shape).argsort(axis=1)
    return C.Ntot(np.take_along_axis(X, P, axis=1))


D = C.load("XAU")
ERAS = [("IS 2010-2019", lambda t: t < C.T2020), ("OOS 2020-2026H1", lambda t: t >= C.T2020)]

# ---------------------------------------------------------------- T2
say("## T2（申し送り §11-2）— `rho1` の符号は「不安定」か、それとも**地平(分)の関数**か")
say("")
say("c133 は n=64 と n=128 で符号が割れたことを『不安定』と書いた。n を掃けば関数かどうか分かる。")
say("")
say("| n | **窓の実時間幅 中央値[分]** | 在 ペア数 | **在 rho1(位置残差)** | 在 z | 外 ペア数 | **外 rho1** | 外 z | 符号(在/外) |")
say("|---|---|---|---|---|---|---|---|---|")
T2 = {}
for n in (16, 32, 48, 64, 96, 128, 192, 256):
    w = windows_c133(D, n)
    if w is None: continue
    rg = np.random.default_rng(777 + n)
    nref = perm_N(w["X"], 30, rg)
    delta = C.Ntot(w["X"]) - nref
    span = np.median((w["t1"] - w["t0"]) / 60.0)
    row = [f"| {n} | **{span:.0f}**"]; rec = dict(span_min=float(span))
    sgn = []
    for nm, f in ERAS:
        m = f(w["t0"])
        if m.sum() < 200:
            row.append("— | — | —"); continue
        r, npair = lag1(pos_resid(delta[m], w["wpos"][m]), w["wg"][m], w["wpos"][m], w["bad"][m])
        nulls = []
        for b in range(20):
            dn = perm_draw(w["X"][m], np.random.default_rng(5000 + b)) - nref[m]
            rn, _ = lag1(pos_resid(dn, w["wpos"][m]), w["wg"][m], w["wpos"][m], w["bad"][m])
            if not np.isnan(rn): nulls.append(rn)
        mu, sd = float(np.mean(nulls)), float(np.std(nulls))
        z = (r - mu) / sd if sd > 0 else np.nan
        rec[nm] = dict(rho1=r, npair=npair, null_mu=mu, null_sd=sd, z=float(z))
        sgn.append("+" if r > 0 else "−")
        row.append(f"{npair:,} | **{r:+.4f}** | {z:+.2f}")
    T2[n] = rec
    say(" | ".join(row) + f" | {'/'.join(sgn)} |")
RES["T2"] = T2
say("")

# ---------------------------------------------------------------- T3
say("## T3（申し送り §11-4）— 位置残差の `cap` を掃く。c133 の `z = -4.94` は選択でどこまで動くか")
say("")
w128 = windows_c133(D, 128)
rg = np.random.default_rng(2024)
nref128 = perm_N(w128["X"], 30, rg)
delta128 = C.Ntot(w128["X"]) - nref128
say("| cap | 在 rho1 | 在 帰無sd | **在 z** | 外 rho1 | 外 帰無sd | **外 z** |")
say("|---|---|---|---|---|---|---|")
T3 = {}
NULLDRAW = {}
for nm, f in ERAS:
    m = f(w128["t0"])
    NULLDRAW[nm] = [perm_draw(w128["X"][m], np.random.default_rng(6000 + b)) - nref128[m] for b in range(30)]
for cap in (None, 1, 2, 3, 4, 8):
    row = [f"| {'生(なし)' if cap is None else cap}"]; rec = {}
    for nm, f in ERAS:
        m = f(w128["t0"])
        r, _ = lag1(pos_resid(delta128[m], w128["wpos"][m], cap), w128["wg"][m], w128["wpos"][m], w128["bad"][m])
        nl = []
        for dn in NULLDRAW[nm]:
            rn, _ = lag1(pos_resid(dn, w128["wpos"][m], cap), w128["wg"][m], w128["wpos"][m], w128["bad"][m])
            if not np.isnan(rn): nl.append(rn)
        mu, sd = float(np.mean(nl)), float(np.std(nl))
        z = (r - mu) / sd if sd > 0 else np.nan
        rec[nm] = dict(rho1=r, null_sd=sd, z=float(z))
        row.append(f"{r:+.4f} | {sd:.4f} | **{z:+.2f}**")
    T3[str(cap)] = rec
    say(" | ".join(row) + " |")
RES["T3"] = T3
say("")

# ---------------------------------------------------------------- T4
say("## T4（申し送り §11-5）— 帰無 sd を B_NULL=30 でなく **150** で測り直す（rf132 A4 と同じ検査）")
say("")
say("| 窓 | c133 の帰無sd(B=30) | **私の帰無sd(B=150)** | 比 | c133 の z | **honest z** | 2×sd 検出帯 |")
say("|---|---|---|---|---|---|---|")
C133Z = {"IS 2010-2019": (0.0152, -4.94, -0.0740), "OOS 2020-2026H1": (0.0231, 1.37, 0.0301)}
T4 = {}
for nm, f in ERAS:
    m = f(w128["t0"])
    r, _ = lag1(pos_resid(delta128[m], w128["wpos"][m]), w128["wg"][m], w128["wpos"][m], w128["bad"][m])
    nl = []
    for b in range(150):
        dn = perm_draw(w128["X"][m], np.random.default_rng(90000 + b)) - nref128[m]
        rn, _ = lag1(pos_resid(dn, w128["wpos"][m]), w128["wg"][m], w128["wpos"][m], w128["bad"][m])
        if not np.isnan(rn): nl.append(rn)
    mu, sd = float(np.mean(nl)), float(np.std(nl))
    old_sd, old_z, old_r = C133Z[nm]
    z = (r - mu) / sd
    T4[nm] = dict(sd30=old_sd, sd150=sd, ratio=sd / old_sd, z_c133=old_z, z_honest=float(z),
                  rho1_mine=r, rho1_c133=old_r, band=2 * sd)
    say(f"| {nm} | {old_sd:.4f} | **{sd:.4f}** | {sd/old_sd:.2f}x | {old_z:+.2f} | **{z:+.2f}** | "
        f"\\|rho1\\| < {2*sd:.4f} |")
RES["T4"] = T4
say("")
say("※ c133 の F0 が出した『検出不能帯 |rho1| < 0.0562』は**合成ガウス 1,200 窓**の値。"
    "実データのセル（在 3,638 ペア）での帯は上表の右端。")
say("")

# ---------------------------------------------------------------- B6'
say("## B6'（自己修理）— rf133b の分散分解は月間分散を二重計上していた。月内プール sd で測り直す")
say("")
say("| 資産 | 窓 | 月数 | **月内プール δ sd** | 月あたり窓数 中央値 | 月平均の SE | 月系列 sd | **真の月間 sd** | 信号/雑音 | 雑音込み ac1 の上限 |")
say("|---|---|---|---|---|---|---|---|---|---|")
B6 = {}
B_PERM = 40
for a in C.ASSETS:
    w = C.windows(C.load(a), 128)
    dr = C.draws(w, B_PERM, seed=hash((a, "b6")) % (2**31))
    delta = C.Ntot(w["X"]) - dr.mean(axis=1)
    mo = C.month_key(w["t0"])
    for nm, m in C.eras_for(a, w["t0"]):
        if m.sum() < 50: continue
        ser, keys = C.monthly(delta, mo, m, 20, "mean")
        if len(ser) < 8: continue
        # 月内プール分散（月平均を抜いてから）
        res = []
        cnts = []
        for k in keys:
            s = m & (mo == k)
            res.append(delta[s] - delta[s].mean()); cnts.append(int(s.sum()))
        res = np.concatenate(res)
        within = float(np.sqrt((res ** 2).sum() / max(len(res) - len(keys), 1)))
        nmed = float(np.median(cnts)); se = within / np.sqrt(nmed)
        tot = float(ser.std()); true = float(np.sqrt(max(tot ** 2 - se ** 2, 0.0)))
        frac = (true ** 2) / (tot ** 2) if tot > 0 else 0.0
        B6[f"{a}|{nm}"] = dict(within=within, n_med=nmed, se=float(se), month_sd=tot,
                               true_sd=true, snr=float(true / se) if se else np.nan, ac1_cap=float(frac))
        say(f"| {a} | {nm} | {len(ser)} | {within:.3f} | {nmed:.0f} | {se:.3f} | {tot:.3f} | **{true:.3f}** | "
            f"{true/se:.2f} | **{frac:.2f}** |")
RES["B6_fixed"] = B6
say("")
say("**『雑音込み ac1 の上限』= 真の月間分散 / 月系列の全分散。** 月平均の推定誤差は月を跨いで独立なので、"
    "観測 ac1 はこの値を超えられない（超えたら、雑音が独立でないか、分解が間違っている）。")
say("")
say(f"---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存 npz のみ・R 不使用。")
open(os.path.join(C.DATA, "rf133c_handoff.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(C.DATA, "rf133c_handoff.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
