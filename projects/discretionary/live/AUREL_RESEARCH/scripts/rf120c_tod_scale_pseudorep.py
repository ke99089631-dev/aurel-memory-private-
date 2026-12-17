# -*- coding: utf-8 -*-
"""
[rf120c 反証レーン] 2026-12-17 — 残り 3 本。
A11 ★時刻帯の交絡 — rf118 §6 が自分の★最重大反証として記録した「**OOS の窓開始時刻は実質 4 つしかない**」
    （c117/c118/c120 は同じ build()）。c120 はこれを一度も統制していない。positivity から見る。
A12 時間スケール — 構造が「10〜40 分という実時間」にあるなら M15/M30 では h=1 に畳まれて excess は消えるはず。
    M5 固有なら、バー構成のアーティファクト。
A13 「6/6 セル」の擬似反復 — XAU n=32/64/128/256 は同じ金データ 4 回、指数 2 本は相互に高相関。
    独立な検定は何本か。
出力: data/rf120c_result.md / .json
"""
import os, json, time, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1202222)
GAP = 12; T_SPLIT = 1577836800
YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])


def raw(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    return z["ts"].astype(np.int64), z["close"].astype(float)


def build_ts(ts, cl, N, gap):
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // N) * N
    sel = idx[keep]; W = len(sel) // N
    return d[sel].reshape(W, N), td[sel].reshape(W, N)


class Suf:
    def __init__(self, S):
        W, n = S.shape; self.W, self.n = W, n
        self.u = S.sum(1)
        cs = np.cumsum(S, axis=1)
        self.head = np.concatenate([np.zeros((W, 1)), cs], axis=1)
        rcs = np.cumsum(S[:, ::-1], axis=1)
        self.tail = np.concatenate([np.zeros((W, 1)), rcs], axis=1)
        P = np.empty((W, n)); P[:, 0] = float(n)
        for h in range(1, n):
            P[:, h] = (S[:, :n - h] * S[:, h:]).sum(1)
        self.P = P

    def eval(self, mask):
        n = self.n; u = self.u[mask]; W = len(u)
        m = float(u.sum()) / (W * n); den = 1.0 - m * m
        kap = float(np.var(u, ddof=1)) / n
        h = np.arange(n)
        Ps = self.P[mask].sum(0)
        Qs = 2.0 * float(u.sum()) - self.head[mask].sum(0)[:n] - self.tail[mask].sum(0)[:n]
        npair = (W * (n - h)).astype(float); npair[0] = W * n
        r = (Ps / npair - m * Qs / npair + m * m) / den
        r[0] = 1.0
        km = kmarkov(r[1], n)
        return dict(W=W, den=den, kappa=kap, rho=r, markov=km, excess=km - kap)


def kmarkov(rho, n):
    h = np.arange(1, n)
    return 1.0 + (2.0 / n) * float(np.sum((n - h) * rho ** h))


def spear(a, b):
    ra = np.argsort(np.argsort(a)).astype(float); rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean(); rb -= rb.mean()
    return float((ra * rb).sum() / np.sqrt((ra * ra).sum() * (rb * rb).sum()))


say(f"# [rf120c] 時刻帯・時間スケール・擬似反復 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")

n = 128
ts0, cl0 = raw("XAU")
X, T = build_ts(ts0, cl0, n, GAP)
S = np.where(X > 0, 1.0, -1.0)
oos = T[:, 0] >= T_SPLIT
st = Suf(S)
bI = st.eval(~oos); bO = st.eval(oos)
dex0 = bO["excess"] - bI["excess"]; dk0 = bO["kappa"] - bI["kappa"]
say(f"基準: ex_IS {bI['excess']:+.4f} / ex_OOS {bO['excess']:+.4f} / Δexcess {dex0:+.4f} / Δκ {dk0:+.4f}")
say("")

# ================================================================ A11 時刻帯
say("## A11. ★時刻帯の交絡 — rf118 §6 が記録した「OOS の窓開始時刻は実質 4 つしかない」を c120 に当てる")
say("")
hh = ((T[:, 0] % 86400) // 3600).astype(int)
say("| 開始 UTC 時 | W_IS | W_OOS |")
say("|---|---|---|")
cells = []
for h_ in range(24):
    mi = (hh == h_) & ~oos; mo = (hh == h_) & oos
    if mi.sum() + mo.sum() == 0: continue
    cells.append((h_, int(mi.sum()), int(mo.sum())))
    say(f"| {h_:02d} | {int(mi.sum()):,} | {int(mo.sum()):,} |")
n_is_cells = sum(1 for c in cells if c[1] >= 50)
n_oos_cells = sum(1 for c in cells if c[2] >= 50)
n_both = sum(1 for c in cells if c[1] >= 50 and c[2] >= 50)
say("")
say(f"**positivity**: IS が ≥50 窓を持つ時刻セル = **{n_is_cells}** / OOS = **{n_oos_cells}** / "
    f"両方を持つ = **{n_both}**（rf118 が c118 で見たのと同じ幾何）")
say("")
say("### 共存セル内での時代勾配")
say("")
say("| 時 | W_IS | W_OOS | κ_IS | κ_OOS | ex_IS | ex_OOS | Δexcess |")
say("|---|---|---|---|---|---|---|---|")
ws = dxw = dkw = 0.0; crow = []
for h_, wi, wo in cells:
    if wi < 50 or wo < 50: continue
    mi = (hh == h_) & ~oos; mo = (hh == h_) & oos
    vi = st.eval(mi); vo = st.eval(mo); w = min(wi, wo)
    ws += w; dxw += w * (vo["excess"] - vi["excess"]); dkw += w * (vo["kappa"] - vi["kappa"])
    crow.append(dict(h=h_, W_IS=wi, W_OOS=wo, ex_IS=vi["excess"], ex_OOS=vo["excess"],
                     d_excess=vo["excess"] - vi["excess"], k_IS=vi["kappa"], k_OOS=vo["kappa"]))
    say(f"| {h_:02d} | {wi:,} | {wo:,} | {vi['kappa']:.4f} | {vo['kappa']:.4f} | {vi['excess']:+.4f} | "
        f"{vo['excess']:+.4f} | **{vo['excess']-vi['excess']:+.4f}** |")
say("")
if ws > 0:
    dxs = dxw / ws; rat = abs(dxs) / abs(dex0)
    sg = sum(1 for c in crow if c["d_excess"] < 0)
    v11 = "BROKEN" if rat <= 0.30 else ("縮小要求" if rat <= 0.70 else "不発")
    say(f"**セル内加重 Δexcess = {dxs:+.4f}**（無条件 {dex0:+.4f}）→ **残存 {rat*100:.1f}%** / "
        f"符号一致 {sg}/{len(crow)} / セル内加重 Δκ = {dkw/ws:+.4f}（残存 {abs(dkw/ws)/abs(dk0)*100:.1f}%）")
    say(f"**A11 判定 = {v11}**")
    OUT["A11"] = dict(cells=crow, within=dxs, ratio=rat, verdict=v11, n_is_cells=n_is_cells,
                      n_oos_cells=n_oos_cells, n_both=n_both)
else:
    say("**共存セルなし = 時刻帯を統制すると時代差は識別不能 → B は BROKEN（識別不能）**")
    OUT["A11"] = dict(cells=[], verdict="identification_failure", n_both=0)
say("")
# 時刻そのものの効果
say("### 時刻帯そのものは excess を動かすか（時代を混ぜたまま）")
say("")
ex_h = []
for h_, wi, wo in cells:
    m_ = hh == h_
    if m_.sum() < 100: continue
    ex_h.append((h_, int(m_.sum()), st.eval(m_)["excess"]))
say(" / ".join(f"{a:02d}h {c:+.3f}(W{b})" for a, b, c in ex_h))
if len(ex_h) >= 4:
    say("")
    say(f"時刻セル間の excess の幅 = {min(c for _,_,c in ex_h):+.4f} 〜 {max(c for _,_,c in ex_h):+.4f}")
OUT["A11_hours"] = [dict(h=a, W=b, excess=c) for a, b, c in ex_h]
say("")

# ================================================================ A12 時間スケール
say("## A12. 時間スケール — 構造は「実時間 10〜40 分」に固定か、スケール不変か")
say("")
say("M5 の close を 15/30/60 分に正しく束ね直し（各期間の最終 close）、同じ n=128・同じ衛生で κ/excess を測る。"
    "構造が実時間 10〜40 分に固定なら M15 では h=1-3 に畳まれ、M30/H1 では excess は消えるはず。")
say("")
say("| 足 | GAP | W | ρ1 | ρ2 | ρ2/ρ1 | 幾何予測 ρ1 | κ | κ_markov | **excess** | ex_IS | ex_OOS | Δexcess |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
a12 = []
for mins, k in [(5, 1), (15, 3), (30, 6), (60, 12)]:
    if k == 1:
        ts_k, cl_k = ts0, cl0
    else:
        per = ts0 // (60 * mins)
        last = np.flatnonzero(np.diff(per) != 0)
        last = np.concatenate([last, [len(per) - 1]])
        ts_k = (per[last] * 60 * mins).astype(np.int64); cl_k = cl0[last]
    gp = max(2, GAP // k)
    Xk, Tk = build_ts(ts_k, cl_k, n, gp)
    if Xk.shape[0] < 200:
        say(f"| M{mins} | {gp} | {Xk.shape[0]} | 窓不足 | | | | | | | | | |"); continue
    Sk = np.where(Xk > 0, 1.0, -1.0)
    sk = Suf(Sk); ok = Tk[:, 0] >= T_SPLIT
    vA = sk.eval(np.ones(sk.W, bool))
    vI = sk.eval(~ok) if (~ok).sum() > 200 else None
    vO = sk.eval(ok) if ok.sum() > 200 else None
    dxx = (vO["excess"] - vI["excess"]) if (vI and vO) else float("nan")
    a12.append(dict(mins=mins, W=int(sk.W), rho1=vA["rho"][1], rho2=vA["rho"][2],
                    kappa=vA["kappa"], markov=vA["markov"], excess=vA["excess"],
                    ex_IS=vI["excess"] if vI else None, ex_OOS=vO["excess"] if vO else None,
                    d_excess=dxx))
    say(f"| M{mins} | {gp} | {sk.W:,} | {vA['rho'][1]:+.5f} | {vA['rho'][2]:+.5f} | "
        f"{vA['rho'][2]/vA['rho'][1]:.2f} | {vA['rho'][1]**2:+.5f} | {vA['kappa']:.4f} | {vA['markov']:.4f} | "
        f"**{vA['excess']:+.4f}** | {vI['excess'] if vI else float('nan'):+.4f} | "
        f"{vO['excess'] if vO else float('nan'):+.4f} | **{dxx:+.4f}** |")
say("")
m5e = a12[0]["excess"]
surv = [a["excess"] / m5e for a in a12]
say(f"excess の M5 比: " + " / ".join(f"M{a['mins']} {s*100:.0f}%" for a, s in zip(a12, surv)))
v12 = "BROKEN" if (len(a12) > 2 and a12[2]["excess"] < 0.03) else "不発"
say(f"**A12 判定（M30 で excess<0.03 なら「M5 固有のアーティファクト」として A を BROKEN）= {v12}**")
OUT["A12"] = dict(rows=a12, verdict=v12)
say("")

# ================================================================ A13 擬似反復
say("## A13. 「6/6 セルで excess>0」は独立な 6 本か（擬似反復の点検）")
say("")
say("c120 §1-7 の 6 セル = XAU n=32/64/128/256（**同じ金 M5 を 4 回**）+ US500/US100（**相互に高相関な指数 2 本**）。")
say("")
say("| ペア | 年次 excess の Pearson | 年次 κ の Pearson |")
say("|---|---|---|")
yr_curves = {}
for sym, N in [("XAU", 32), ("XAU", 64), ("XAU", 128), ("XAU", 256), ("US500", 128), ("US100", 128)]:
    ts_s, cl_s = raw(sym)
    Xs, Ts = build_ts(ts_s, cl_s, N, GAP)
    Ss = np.where(Xs > 0, 1.0, -1.0)
    ss = Suf(Ss)
    yrs = 2008 + np.searchsorted(YB, Ts[:, 0], side="right") - 1
    cur = {}
    for y in sorted(set(yrs.tolist())):
        m_ = yrs == y
        if m_.sum() < 30: continue
        v = ss.eval(m_); cur[int(y)] = (v["excess"], v["kappa"])
    yr_curves[f"{sym}_{N}"] = cur
keys = list(yr_curves.keys())
pairs = []
for i in range(len(keys)):
    for j in range(i + 1, len(keys)):
        a, b = yr_curves[keys[i]], yr_curves[keys[j]]
        com = sorted(set(a) & set(b))
        if len(com) < 8: continue
        ea = np.array([a[y][0] for y in com]); eb = np.array([b[y][0] for y in com])
        ka = np.array([a[y][1] for y in com]); kb = np.array([b[y][1] for y in com])
        pe = float(np.corrcoef(ea, eb)[0, 1]); pk = float(np.corrcoef(ka, kb)[0, 1])
        pairs.append(dict(a=keys[i], b=keys[j], r_excess=pe, r_kappa=pk, nyr=len(com)))
        say(f"| {keys[i]} × {keys[j]} | {pe:+.3f} | {pk:+.3f} |")
say("")
xau = [p for p in pairs if p["a"].startswith("XAU") and p["b"].startswith("XAU")]
idx = [p for p in pairs if (not p["a"].startswith("XAU")) and (not p["b"].startswith("XAU"))]
cross = [p for p in pairs if p["a"].startswith("XAU") != p["b"].startswith("XAU")]
say(f"XAU 内（n 違い）の平均 r(excess) = **{np.mean([p['r_excess'] for p in xau]):+.3f}**（{len(xau)} ペア）")
if idx: say(f"指数 2 本の r(excess) = **{idx[0]['r_excess']:+.3f}**")
say(f"金 × 指数の平均 r(excess) = **{np.mean([p['r_excess'] for p in cross]):+.3f}**（{len(cross)} ペア）")
# 実効独立本数（相関行列の固有値から）
M = np.zeros((len(keys), len(keys)))
for i in range(len(keys)):
    M[i, i] = 1.0
for p in pairs:
    i, j = keys.index(p["a"]), keys.index(p["b"]); M[i, j] = M[j, i] = p["r_excess"]
ev = np.linalg.eigvalsh(M); ev = np.clip(ev, 0, None)
neff = float(ev.sum() ** 2 / (ev ** 2).sum())
say("")
say(f"**実効独立本数（固有値による Neff）= {neff:.2f} / 6**。"
    f"「6/6 で符号一致」は **独立な ~{neff:.1f} 本**の一致と読むべき。")
OUT["A13"] = dict(pairs=pairs, neff=neff,
                  mean_r_xau=float(np.mean([p["r_excess"] for p in xau])),
                  r_index=idx[0]["r_excess"] if idx else None,
                  mean_r_cross=float(np.mean([p["r_excess"] for p in cross])))
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用（補遺 D2）。")
open(os.path.join(DATA, "rf120c_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf120c_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf120c_result.md")
