# -*- coding: utf-8 -*-
"""
[rf120b 反証レーン] 2026-12-17 — rf120a の 5 攻撃が全部不発だったので、残った筋を全部撃つ。
A3  窓レベルの「足の大きさ（≒相対スプレッド）」で統制しても時代勾配は残るか（positivity も見る）
A3b 年次 excess は同時点のマイクロ構造（med|ΔP|）で説明し尽くされるか（c118 の「ボラの関数」の再演）
A6  ★コストを課す／倍にする — スプレッド未満の足を落として符号を定義し直す（c120 §5 の決着をデータ取得なしで試みる）
A8  帯の切り方の恣意性 + Holm
A9  離散化プラセボ（記憶ゼロ RW をグリッドに丸める）の上界
A10 年ブロック置換で時代勾配の p 値（窓ブートストラップより保守的な帰無）
事前固定 = data/rf120_prereg.md。既存キャッシュの読みのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用。
出力: data/rf120b_result.md / .json
"""
import os, json, time, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1202221)
GAP = 12; T_SPLIT = 1577836800
YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])
BANDS = [(1, 1), (2, 8), (9, 32), (33, 127)]


def raw(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    return z["ts"].astype(np.int64), z["close"].astype(float)


def build_filt(sym, N, drop_extra=None):
    """c120 の build() と同じ衛生。group の切れ目は**元の零足ラン**で決める（＝市場クローズ）。
    drop_extra（bool 配列・d と同長）が与えられたら、その足も splice するが group 境界は変えない。"""
    ts, cl = raw(sym)
    d = np.diff(np.log(cl)); dp = np.diff(cl); td = ts[1:]; pr = cl[1:]
    zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    rm = zero if drop_extra is None else (zero | drop_extra)
    idx = np.flatnonzero(~rm); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // N) * N
    sel = idx[keep]; W = len(sel) // N
    return (d[sel].reshape(W, N), td[sel].reshape(W, N), np.abs(dp[sel]).reshape(W, N),
            pr[sel].reshape(W, N), float(np.mean(~rm[~zero])))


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


def bandc(r, den, n, parts):
    out = {}
    for a, b in parts:
        bb = min(b, n - 1); hh = np.arange(a, bb + 1)
        out[f"{a}-{b}"] = den * 2.0 * float(np.sum((1.0 - hh / n) * r[a:bb + 1]))
    return out


def spear(a, b):
    ra = np.argsort(np.argsort(a)).astype(float); rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean(); rb -= rb.mean()
    return float((ra * rb).sum() / np.sqrt((ra * ra).sum() * (rb * rb).sum()))


say(f"# [rf120b] c120 採択 A/B — 残りの攻撃を全部撃つ — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("rf120a で A1(窓スパン)・A2(実時間固定窓)・A4(分割日)・A5(汚染年)・A7(ブートストラップ) が**全部不発**。"
    "ここでは「足の大きさ＝相対スプレッド」「コストを課す」「帯の恣意性」「離散化」「年ブロック置換」を撃つ。")
say("")

n = 128
X, T, AP, PR, _ = build_filt("XAU", n)
S = np.where(X > 0, 1.0, -1.0)
oos = T[:, 0] >= T_SPLIT
yr = 2008 + np.searchsorted(YB, T[:, 0], side="right") - 1
st = Suf(S)
base_A = st.eval(np.ones(st.W, bool)); base_I = st.eval(~oos); base_O = st.eval(oos)
dk0 = base_O["kappa"] - base_I["kappa"]; dex0 = base_O["excess"] - base_I["excess"]
say(f"基準（rf120a 再掲）: excess ALL {base_A['excess']:+.4f} / IS {base_I['excess']:+.4f} / "
    f"OOS {base_O['excess']:+.4f} / Δκ {dk0:+.4f} / Δexcess {dex0:+.4f}")
say("")

# ================================================================ A3 足の大きさで統制
say("## A3. 窓レベルの「足の大きさ」で統制しても時代勾配は残るか")
say("")
mv = np.median(AP, axis=1)                 # 窓の中央 |ΔP|（価格単位・≒ スプレッドの逆数の代理）
mvrel = mv / np.median(PR, axis=1)         # 価格水準で割った相対サイズ
say("`med|ΔP|` は金のスプレッド（ドル建てでほぼ一定）に対する**相対コストの逆数**の代理。"
    "c119/rf119/c120 が 3 サイクル連続で詰まっている `needs data: 2010-19 の bid/ask` を、"
    "**スプレッドが時代でほぼ一定**という仮定の下で代用する（この仮定自体が弱点＝後述）。")
say("")
say("| 窓集合 | med|ΔP| 中央値 | p10 | p90 | 相対サイズ中央値(bp) |")
say("|---|---|---|---|---|")
for lab, m_ in [("IS(<2020)", ~oos), ("OOS(2020+)", oos)]:
    say(f"| {lab} | {np.median(mv[m_]):.3f} | {np.percentile(mv[m_],10):.3f} | "
        f"{np.percentile(mv[m_],90):.3f} | {np.median(mvrel[m_])*1e4:.2f} |")
say("")
ov_lo = max(np.percentile(mv[~oos], 1), np.percentile(mv[oos], 1))
ov_hi = min(np.percentile(mv[~oos], 99), np.percentile(mv[oos], 99))
ov = (mv >= ov_lo) & (mv <= ov_hi)
say(f"**positivity 検査**: IS/OOS の med|ΔP| 分布の共通支持域 = [{ov_lo:.3f}, {ov_hi:.3f}] に "
    f"IS {int((ov&~oos).sum()):,}/{int((~oos).sum()):,} 窓・OOS {int((ov&oos).sum()):,}/{int(oos.sum()):,} 窓。")
say("")
for name, cov in [("med|ΔP|（絶対・ドル）", mv), ("相対サイズ |ΔP|/P", mvrel)]:
    say(f"### 層別: {name}（全窓を十分位に切り、層内で IS vs OOS）")
    say("")
    qs = np.quantile(cov, np.arange(1, 10) / 10.0)
    sidx = np.searchsorted(qs, cov, side="right")
    say("| 十分位 | 範囲 | W_IS | W_OOS | κ_IS | κ_OOS | Δκ | ex_IS | ex_OOS | Δexcess |")
    say("|---|---|---|---|---|---|---|---|---|---|")
    ws = dex_w = dk_w = dm_w = 0.0; rows = []
    for q in range(10):
        mq = sidx == q; mi = mq & ~oos; mo = mq & oos
        lo, hi = cov[mq].min(), cov[mq].max()
        if mi.sum() < 80 or mo.sum() < 80:
            say(f"| D{q+1} | {lo:.4g}–{hi:.4g} | {int(mi.sum()):,} | {int(mo.sum()):,} | — | — | — | — | — | "
                f"**共存不足** |")
            rows.append(dict(q=q + 1, W_IS=int(mi.sum()), W_OOS=int(mo.sum()), ok=False)); continue
        vi = st.eval(mi); vo = st.eval(mo); w = min(mi.sum(), mo.sum())
        ws += w; dex_w += w * (vo["excess"] - vi["excess"]); dk_w += w * (vo["kappa"] - vi["kappa"])
        dm_w += w * (vo["markov"] - vi["markov"])
        rows.append(dict(q=q + 1, lo=float(lo), hi=float(hi), W_IS=int(mi.sum()), W_OOS=int(mo.sum()),
                         k_IS=vi["kappa"], k_OOS=vo["kappa"], ex_IS=vi["excess"], ex_OOS=vo["excess"], ok=True))
        say(f"| D{q+1} | {lo:.4g}–{hi:.4g} | {int(mi.sum()):,} | {int(mo.sum()):,} | {vi['kappa']:.4f} | "
            f"{vo['kappa']:.4f} | {vo['kappa']-vi['kappa']:+.4f} | {vi['excess']:+.4f} | {vo['excess']:+.4f} | "
            f"**{vo['excess']-vi['excess']:+.4f}** |")
    say("")
    if ws > 0:
        dex_s = dex_w / ws; dk_s = dk_w / ws
        rat = abs(dex_s) / abs(dex0)
        vv = "BROKEN" if rat <= 0.30 else ("縮小要求" if rat <= 0.70 else "不発")
        say(f"**層内加重 Δexcess = {dex_s:+.4f}**（無条件 {dex0:+.4f}）→ **残存 {rat*100:.1f}%** / "
            f"層内加重 Δκ = {dk_s:+.4f}（残存 {abs(dk_s)/abs(dk0)*100:.1f}%） → **判定 {vv}**")
        OUT[f"A3_{name}"] = dict(rows=rows, d_excess_within=dex_s, ratio=rat, verdict=vv,
                                 d_kappa_within=dk_s)
    else:
        say("**全層で共存不足 = 統制後は識別不能**")
        OUT[f"A3_{name}"] = dict(rows=rows, verdict="identification_failure")
    say("")
    # 層そのものと excess の関係（時代を混ぜたまま）
    ex_q = []
    for q in range(10):
        mq = sidx == q
        ex_q.append(st.eval(mq)["excess"])
    say(f"参考（時代を混ぜた）十分位 excess: " + " / ".join(f"D{i+1} {v:+.3f}" for i, v in enumerate(ex_q)))
    say(f"Spearman(十分位, excess) = **{spear(np.arange(10.0), np.array(ex_q)):+.4f}**")
    say("")

# ================================================================ A3b 年次 excess vs 同時点マイクロ構造
say("## A3b. 年次 excess は同時点の med|ΔP| で説明し尽くされるか（c118 の「ボラの関数」の再演）")
say("")
yrows = []
for y in sorted(set(yr.tolist())):
    m_ = yr == y
    if m_.sum() < 30: continue
    v = st.eval(m_)
    yrows.append(dict(y=int(y), W=int(m_.sum()), mv=float(np.median(mv[m_])), rho1=v["rho"][1],
                      kappa=v["kappa"], excess=v["excess"]))
ys = np.array([a["y"] for a in yrows], float)
exy = np.array([a["excess"] for a in yrows], float)
mvy = np.array([a["mv"] for a in yrows], float)
sp_ym, sp_me, sp_ye = spear(ys, mvy), spear(mvy, exy), spear(ys, exy)
say(f"Spearman(暦年, med|ΔP|) = **{sp_ym:+.4f}** / Spearman(med|ΔP|, excess) = **{sp_me:+.4f}** / "
    f"Spearman(暦年, excess) = {sp_ye:+.4f}")
# 偏相関（順位ベース）
def rk(a):
    r_ = np.argsort(np.argsort(a)).astype(float); return (r_ - r_.mean()) / r_.std()
rY, rM, rE = rk(ys), rk(mvy), rk(exy)
pr_ye_m = (spear(ys, exy) - sp_ym * sp_me) / np.sqrt((1 - sp_ym ** 2) * (1 - sp_me ** 2))
pr_me_y = (sp_me - sp_ym * sp_ye) / np.sqrt((1 - sp_ym ** 2) * (1 - sp_ye ** 2))
say(f"**偏順位相関**: 年|med 固定 = **{pr_ye_m:+.4f}** / med|年 固定 = **{pr_me_y:+.4f}**")
say("")
say("| 年 | med|ΔP| | κ | excess |")
say("|---|---|---|---|")
for a in yrows:
    say(f"| {a['y']} | {a['mv']:.3f} | {a['kappa']:.4f} | **{a['excess']:+.4f}** |")
say("")
OUT["A3b"] = dict(years=yrows, sp_year_mv=sp_ym, sp_mv_excess=sp_me, sp_year_excess=sp_ye,
                  partial_year_given_mv=pr_ye_m, partial_mv_given_year=pr_me_y)

# ================================================================ A6 ★コストを課す／倍にする
say("## A6. ★コストを課す／倍にする — スプレッド未満の足を捨てて符号を定義し直す")
say("")
say("c120 §5 / rf119 §5 / c119 §5 は 3 サイクル連続で「金 2010-19 の bid/ask が無い」で詰まっている。"
    "**スプレッドを測る代わりに課す**: |ΔP| ≤ 閾値 の足を splice して（group 境界は元のまま）窓を作り直す。"
    "跳ね（スプレッド往復）が正体なら、スプレッド幅の足を落とした時点で excess は消えるはず。")
say("")
ts_r, cl_r = raw("XAU")
dp_r = np.abs(np.diff(cl_r)); td_r = ts_r[1:]
yr_r = 2008 + np.searchsorted(YB, td_r, side="right") - 1
med_y = {y: float(np.median(dp_r[(yr_r == y) & (dp_r > 0)])) for y in sorted(set(yr_r.tolist()))}
say("| 方式 | 閾値 | 残った足の率 | W | ρ1 | κ | κ_markov | **excess** | ex_IS | ex_OOS | **Δexcess** | 残存 |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|")
a6 = []
specs = [("絶対（$）", "abs", 0.10), ("絶対（$）", "abs", 0.20), ("絶対（$）×2", "abs", 0.40),
         ("相対（年中央値倍）", "rel", 0.5), ("相対（年中央値倍）", "rel", 1.0), ("相対×2", "rel", 2.0)]
for lab, mode, c in specs:
    if mode == "abs":
        thr = np.full(len(dp_r), c)
    else:
        thr = np.array([med_y[y] for y in yr_r]) * c
    extra = (dp_r > 0) & (dp_r <= thr)
    Xc, Tc, _, _, kept = build_filt("XAU", n, drop_extra=extra)
    Sc = np.where(Xc > 0, 1.0, -1.0)
    stc = Suf(Sc); oc = Tc[:, 0] >= T_SPLIT
    vA = stc.eval(np.ones(stc.W, bool)); vI = stc.eval(~oc); vO = stc.eval(oc)
    dxe = vO["excess"] - vI["excess"]
    a6.append(dict(label=f"{lab} {c}", mode=mode, c=c, kept=kept, W=int(stc.W), rho1=vA["rho"][1],
                   kappa=vA["kappa"], markov=vA["markov"], excess=vA["excess"],
                   ex_IS=vI["excess"], ex_OOS=vO["excess"], d_excess=dxe,
                   d_kappa=vO["kappa"] - vI["kappa"]))
    say(f"| {lab} | {c} | {kept*100:.1f}% | {stc.W:,} | {vA['rho'][1]:+.5f} | {vA['kappa']:.4f} | "
        f"{vA['markov']:.4f} | **{vA['excess']:+.4f}** | {vI['excess']:+.4f} | {vO['excess']:+.4f} | "
        f"**{dxe:+.4f}** | {abs(dxe)/abs(dex0)*100:.0f}% |")
say("")
rel2 = [a for a in a6 if a["mode"] == "rel" and a["c"] == 2.0][0]
rel1 = [a for a in a6 if a["mode"] == "rel" and a["c"] == 1.0][0]
vA6 = "BROKEN" if rel2["excess"] < 0.03 else "不発"
vA6b = "BROKEN" if abs(rel2["d_excess"]) <= 0.30 * abs(dex0) else (
    "縮小要求" if abs(rel2["d_excess"]) <= 0.70 * abs(dex0) else "不発")
say(f"**A6 判定（事前固定: 相対×2 で excess<0.03 なら A を BROKEN / |Δexcess|≤0.0433 相当なら B を BROKEN）**")
say(f"→ A = **{vA6}**（相対×2 の excess {rel2['excess']:+.4f}） / B = **{vA6b}**（Δexcess {rel2['d_excess']:+.4f}）")
OUT["A6"] = dict(rows=a6, verdict_A=vA6, verdict_B=vA6b)
say("")

# ================================================================ A8 帯の切り方 + Holm
say("## A8. 帯の切り方は恣意的ではないか（c120 の 1 / 2-8 / 9-32 / 33-127 は事前固定されていたか）")
say("")
parts_sets = {"c120 の切り方 1/2-8/9-32/33-127": [(1, 1), (2, 8), (9, 32), (33, 127)],
              "代替A 1/2-4/5-16/17-127": [(1, 1), (2, 4), (5, 16), (17, 127)],
              "代替B 1/2-16/17-64/65-127": [(1, 1), (2, 16), (17, 64), (65, 127)],
              "代替C 1/2-2/3-8/9-127": [(1, 1), (2, 2), (3, 8), (9, 127)]}
say("| 切り方 | Δ(h=1) | Δ(第2帯) | Δ(第3帯) | Δ(第4帯) | h=1 が解像分に占める割合 | 第2帯の割合 |")
say("|---|---|---|---|---|---|---|")
a8 = {}
for nm, parts in parts_sets.items():
    bi = bandc(base_I["rho"], base_I["den"], n, parts)
    bo = bandc(base_O["rho"], base_O["den"], n, parts)
    db = {k: bo[k] - bi[k] for k in bi}
    ks = list(bi.keys())
    res = db[ks[0]] + db[ks[1]]
    a8[nm] = dict(delta=db, share_h1=db[ks[0]] / res, share_b2=db[ks[1]] / res)
    say(f"| {nm} | {db[ks[0]]:+.4f} | {db[ks[1]]:+.4f} | {db[ks[2]]:+.4f} | {db[ks[3]]:+.4f} | "
        f"{db[ks[0]]/res*100:.1f}% | **{db[ks[1]]/res*100:.1f}%** |")
sh2 = np.array([v["share_b2"] for v in a8.values()])
rg = (sh2.max() - sh2.min()) * 100
say("")
say(f"「第 2 帯が解像分に占める割合」の範囲 = {sh2.min()*100:.1f}% 〜 {sh2.max()*100:.1f}%（幅 **{rg:.1f} ポイント**）")
v8 = "縮小要求" if rg > 20 else "不発"
say(f"**A8 判定（事前固定: 幅 >20 ポイントで B の内訳を縮小要求）= {v8}**")
say("")
# Holm（帯ごとに iid プラセボで z を出し直す）
say("### 帯ごとの z に Holm（iid プラセボ 60 本で帯寄与の sd を実測）")
say("")
pl = {f"{a}-{b}": [] for a, b in BANDS}
W_is = int((~oos).sum()); W_o = int(oos.sum())
for _ in range(60):
    Sp = np.where(rng.random((W_is, n)) < 0.5, 1.0, -1.0)
    sp_ = Suf(Sp).eval(np.ones(W_is, bool))
    for k2, v2 in bandc(sp_["rho"], sp_["den"], n, BANDS).items(): pl[k2].append(v2)
pl2 = {f"{a}-{b}": [] for a, b in BANDS}
for _ in range(60):
    Sp = np.where(rng.random((W_o, n)) < 0.5, 1.0, -1.0)
    sp_ = Suf(Sp).eval(np.ones(W_o, bool))
    for k2, v2 in bandc(sp_["rho"], sp_["den"], n, BANDS).items(): pl2[k2].append(v2)
bi = bandc(base_I["rho"], base_I["den"], n, BANDS); bo = bandc(base_O["rho"], base_O["den"], n, BANDS)
from math import erfc, sqrt
rowsH = []
for k2 in [f"{a}-{b}" for a, b in BANDS]:
    s_ = sqrt(np.var(pl[k2], ddof=1) + np.var(pl2[k2], ddof=1))
    d_ = bo[k2] - bi[k2]; zz = d_ / s_
    p_ = erfc(abs(zz) / sqrt(2))
    rowsH.append((k2, d_, s_, zz, p_))
rowsH.sort(key=lambda r: r[4])
say("| 帯 | Δ寄与 | 合成 sd | z | 生 p | Holm 閾値 | 通過 |")
say("|---|---|---|---|---|---|---|")
mH = len(rowsH); holm = []
for i, (k2, d_, s_, zz, p_) in enumerate(rowsH):
    th = 0.05 / (mH - i)
    ok = p_ < th
    holm.append(dict(band=k2, delta=d_, sd=s_, z=zz, p=p_, thr=th, pass_=bool(ok)))
    say(f"| h={k2} | {d_:+.4f} | {s_:.4f} | {zz:+.1f} | {p_:.2e} | {th:.4f} | {'**通過**' if ok else '落ち'} |")
OUT["A8"] = dict(partitions={k: dict(share_h1=v["share_h1"], share_b2=v["share_b2"]) for k, v in a8.items()},
                 range_pts=rg, verdict=v8, holm=holm)
say("")

# ================================================================ A9 離散化プラセボ
say("## A9. 離散化プラセボ — **記憶ゼロ**の RW をグリッドに丸め、同じ splice を当てたら excess は何割出るか")
say("")
say("| δ/σ | 零率 | ρ1 | κ | κ_markov | excess | 実測比 |")
say("|---|---|---|---|---|---|---|")
a9 = []
NB_ = 6000
for nu in [0.0, 0.1, 0.25, 0.5, 1.0, 2.0]:
    sig = 1.0
    x = np.cumsum(rng.normal(0, sig, NB_ * n + 2 * n))
    q = x if nu == 0 else np.round(x / nu) * nu
    dq = np.diff(q)
    nzm = dq != 0.0
    sg = np.where(dq[nzm] > 0, 1.0, -1.0)
    Wq = len(sg) // n
    if Wq < 200: continue
    Sq = sg[:Wq * n].reshape(Wq, n)
    v = Suf(Sq).eval(np.ones(Wq, bool))
    a9.append(dict(nu=nu, zero=float(1 - nzm.mean()), rho1=v["rho"][1], kappa=v["kappa"],
                   markov=v["markov"], excess=v["excess"]))
    say(f"| {nu} | {(1-nzm.mean())*100:.1f}% | {v['rho'][1]:+.5f} | {v['kappa']:.4f} | {v['markov']:.4f} | "
        f"**{v['excess']:+.4f}** | {v['excess']/base_A['excess']*100:+.1f}% |")
say("")
say(f"XAU の実効 δ/σ: 2010 代は `最小刻み 0.001〜0.01 / med|ΔP| {med_y[2010]:.3f}` ≒ "
    f"{0.01/med_y[2010]:.4f}、2026 は {0.01/med_y[2026]:.4f}（probe 参照）＝ **表の最上段より桁で小さい**。")
mx9 = max(abs(a["excess"]) for a in a9)
v9 = "BROKEN" if mx9 >= 0.5 * base_A["excess"] else "不発"
say(f"**A9 判定（事前固定: 実データ相当の δ/σ で excess ≥ 0.0658 なら A を BROKEN）= {v9}**"
    f"（実データ相当 δ/σ≈0.03 の行でも excess ≈ {a9[1]['excess']:+.4f}）")
OUT["A9"] = dict(rows=a9, verdict=v9)
say("")

# ================================================================ A10 年ブロック置換
say("## A10. 時代勾配の p 値 — 窓ではなく**年ブロック**を置換する（依存を尊重した保守的な帰無）")
say("")
yrs_u = np.array(sorted(set(yr.tolist())))
n_is = int(len(set(yr[~oos].tolist())))
obs_d = dex0
NPM = 5000; cnt = 0; nulls = []
for _ in range(NPM):
    pick = rng.permutation(yrs_u)[:n_is]
    mi = np.isin(yr, pick); mo = ~mi
    if mi.sum() < 500 or mo.sum() < 500: continue
    dd = st.eval(mo)["excess"] - st.eval(mi)["excess"]
    nulls.append(dd)
    if abs(dd) >= abs(obs_d) - 1e-12: cnt += 1
nulls = np.array(nulls)
pval = cnt / max(len(nulls), 1)
say(f"年を {n_is}/{len(yrs_u)-n_is} にランダム二分して Δexcess を {len(nulls):,} 回。"
    f"帰無の sd = {nulls.std(ddof=1):.4f}・|Δ| の 95 パーセンタイル = {np.percentile(np.abs(nulls),95):.4f}")
say(f"**観測 Δexcess = {obs_d:+.4f} / 年ブロック置換の両側 p = {pval:.4f}**"
    f"（窓ブートストラップの z は 10 超だったが、年ブロックでは {abs(obs_d)/nulls.std(ddof=1):.1f} sd）")
v10 = "BROKEN" if pval > 0.05 else "不発"
say(f"**A10 判定 = {v10}**")
OUT["A10"] = dict(p=pval, null_sd=float(nulls.std(ddof=1)), obs=obs_d, nperm=int(len(nulls)), verdict=v10)
say("")

say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用（補遺 D2）。")
open(os.path.join(DATA, "rf120b_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf120b_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf120b_result.md")
