# -*- coding: utf-8 -*-
"""
[rf120a 反証レーン] 2026-12-17 — c120 の採択 2 本を壊しに行く。
標的 A = 「κ<1 は 1 次マルコフでは作れない（excess +0.1315）」
標的 B = 「Δκ(OOS−IS)=+0.1733 のうち lag1 由来 16.7%・多ラグ 83.3%」
事前固定 = data/rf120_prereg.md（本スクリプトより先に保存済み）。
主攻撃 RH1 = c120 の `build()` は零足を splice するので **1 窓の実時間スパンが時代で違う**。
excess とその勾配は「記憶」でなく「窓スパン（＝相対コスト／零足率）」の関数ではないか。
既存キャッシュ data/macro/*_m5_close.npz の読みのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用。
出力: data/rf120a_result.md / .json
"""
import os, json, time, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1202220)
GAP = 12; T_SPLIT = 1577836800
YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])
BANDS = [(1, 1), (2, 8), (9, 32), (33, 127)]


# ---------------------------------------------------------------- 衛生: c120 の build() を 1 bit も変えずに複製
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


# ---------------------------------------------------------------- 十分統計（部分集合を一瞬で評価するため）
class Suf:
    """窓ごとの十分統計。任意の窓部分集合で ρ_h・den・κ・帯寄与を厳密に再計算できる。"""
    def __init__(self, S):
        W, n = S.shape
        self.W, self.n = W, n
        self.u = S.sum(1)                                  # Σ s_t
        cs = np.cumsum(S, axis=1)
        self.head = np.concatenate([np.zeros((W, 1)), cs], axis=1)          # head[:,h]=Σ_{t≤h}
        rcs = np.cumsum(S[:, ::-1], axis=1)
        self.tail = np.concatenate([np.zeros((W, 1)), rcs], axis=1)         # tail[:,h]=Σ_{t>n-h}
        P = np.empty((W, n)); P[:, 0] = float(n)
        for h in range(1, n):
            P[:, h] = (S[:, :n - h] * S[:, h:]).sum(1)      # Σ_t s_t s_{t+h}
        self.P = P

    def eval(self, mask):
        n = self.n
        u = self.u[mask]; W = len(u)
        m = float(u.sum()) / (W * n)
        den = 1.0 - m * m
        kap = float(np.var(u, ddof=1)) / n
        h = np.arange(n)
        Ps = self.P[mask].sum(0)
        Qs = 2.0 * float(u.sum()) - self.head[mask].sum(0)[:n] - self.tail[mask].sum(0)[:n]
        npair = (W * (n - h)).astype(float); npair[0] = W * n
        r = (Ps / npair - m * Qs / npair + m * m) / den
        r[0] = 1.0
        return dict(W=W, m=m, den=den, kappa=kap, rho=r)


def kmarkov(rho, n):
    """ρ_h = ρ^h の 1 次マルコフ符号過程の κ（厳密・閉形式）。c120 の 40rep 合成と同じ量。"""
    h = np.arange(1, n)
    return 1.0 + (2.0 / n) * float(np.sum((n - h) * rho ** h))


def bands(r, den, n):
    out = {}
    for a, b in BANDS:
        bb = min(b, n - 1); hh = np.arange(a, bb + 1)
        out[f"{a}-{b}"] = den * 2.0 * float(np.sum((1.0 - hh / n) * r[a:bb + 1]))
    return out


def summ(st, mask, n):
    e = st.eval(mask)
    km = kmarkov(e["rho"][1], n)
    e["markov"] = km; e["excess"] = km - e["kappa"]; e["bands"] = bands(e["rho"], e["den"], n)
    return e


say(f"# [rf120a] c120 の採択 2 本を壊しに行く — 窓スパン交絡が主攻撃 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定 `data/rf120_prereg.md`（本スクリプトより先に保存）。標的 = c120 §9 採択 A / B と H120b。")
say("")

X, T = build("XAU", 128); n = 128
S = np.where(X > 0, 1.0, -1.0)
oos = T[:, 0] >= T_SPLIT
yr = 2008 + np.searchsorted(YB, T[:, 0], side="right") - 1
st = Suf(S)
say(f"データ: XAU n=128・W={st.W:,}（IS {int((~oos).sum()):,} / OOS {int(oos.sum()):,}）。十分統計 {time.time()-t0:.1f}s。")
say("")

# ================================================================ G0 複製ゲート
say("## G0. 複製ゲート — c120 の数字を独立実装（閉形式マルコフ）で再現できるか")
say("")
A = summ(st, np.ones(st.W, bool), n)
I = summ(st, ~oos, n)
O = summ(st, oos, n)
gate_rows = [("ALL", A, 0.8081, 0.1315), ("IS", I, 0.7368, 0.1834), ("OOS", O, 0.9101, 0.0391)]
say("| 窓集合 | κ_obs(私) | c120 | 差 | ρ1 | κ_markov 閉形式 | excess(私) | c120 | 差 |")
say("|---|---|---|---|---|---|---|---|---|")
gmax_k = gmax_e = 0.0
for lab, v, ck, ce in gate_rows:
    gmax_k = max(gmax_k, abs(v["kappa"] - ck)); gmax_e = max(gmax_e, abs(v["excess"] - ce))
    say(f"| {lab} | {v['kappa']:.4f} | {ck:.4f} | {v['kappa']-ck:+.4f} | {v['rho'][1]:+.5f} | "
        f"{v['markov']:.4f} | **{v['excess']:+.4f}** | {ce:+.4f} | {v['excess']-ce:+.4f} |")
dk = O["kappa"] - I["kappa"]; dex = O["excess"] - I["excess"]
dm = O["markov"] - I["markov"]
share = dm / dk
say("")
say(f"Δκ(OOS−IS) = **{dk:+.4f}**（c120 +0.1733・差 {dk-0.1733:+.4f}） / "
    f"lag1 share = **{share*100:.1f}%**（c120 16.7%）")
g_ok = (gmax_k < 0.002) and (gmax_e < 0.010) and (abs(dk - 0.1733) < 0.005)
say(f"**G0 = {'PASS' if g_ok else 'FAIL'}**（κ 最大差 {gmax_k:.4f}<0.002 / excess 最大差 {gmax_e:.4f}<0.010 / Δκ 差 {abs(dk-0.1733):.4f}<0.005）")
say("")
say("注: 私の `κ_markov` は 40 レプリカ合成でなく**閉形式** `1+(2/n)Σ(n−h)ρ^h`。c120 の合成値より系統的にわずかに小さい"
    "（合成の有限 W バイアス）ので、私の excess は c120 より**不利側（小さい）**に出る。")
say("")
OUT["gate"] = dict(passed=bool(g_ok), ALL=A["kappa"], IS=I["kappa"], OOS=O["kappa"],
                   ex_ALL=A["excess"], ex_IS=I["excess"], ex_OOS=O["excess"],
                   d_kappa=dk, d_excess=dex, lag1_share=share, maxdiff_k=gmax_k, maxdiff_e=gmax_e)

# ================================================================ A1 窓スパン交絡（★主攻撃）
say("## A1. ★主攻撃 — 1 窓の**実時間スパン**は時代で違うか（c120 §8-1 が次サイクルへ送った検定）")
say("")
span = (T[:, -1] - T[:, 0]) / 3600.0        # 窓の実時間スパン（h）
slots = (T[:, -1] - T[:, 0]) / 300.0 + 1.0   # 窓が覆う M5 スロット数
zrate = 1.0 - n / slots                      # 窓内の零足率（splice 前）
say("`build()` は零足を splice して**非零 128 本**で窓を切る。よって窓の実時間スパンは可変で、"
    "**零足率 = 1 − 128/スロット数** と 1 対 1。これは c120 §8-1 が「次サイクル第一候補」とした相対コスト代理そのもの。")
say("")
say("| 窓集合 | スパン中央値(h) | 平均(h) | p10 | p90 | 零足率中央値 |")
say("|---|---|---|---|---|---|")
for lab, msk in [("ALL", np.ones(st.W, bool)), ("IS(<2020)", ~oos), ("OOS(2020+)", oos)]:
    s_ = span[msk]; z_ = zrate[msk]
    say(f"| {lab} | {np.median(s_):.2f} | {s_.mean():.2f} | {np.percentile(s_,10):.2f} | "
        f"{np.percentile(s_,90):.2f} | {np.median(z_):.4f} |")
say("")
say("### 年別スパン（零足率）と excess の併走")
say("")
say("| 年 | W | スパン中央値(h) | 零足率 | ρ1 | κ | excess |")
say("|---|---|---|---|---|---|---|")
yrows = []
for y in sorted(set(yr.tolist())):
    msk = yr == y
    if msk.sum() < 30: continue
    v = summ(st, msk, n)
    yrows.append(dict(y=int(y), W=int(msk.sum()), span=float(np.median(span[msk])),
                      z=float(np.median(zrate[msk])), rho1=v["rho"][1], kappa=v["kappa"],
                      excess=v["excess"]))
    say(f"| {y} | {msk.sum():,} | {np.median(span[msk]):.2f} | {np.median(zrate[msk]):.4f} | "
        f"{v['rho'][1]:+.4f} | {v['kappa']:.4f} | **{v['excess']:+.4f}** |")
say("")


def spear(a, b):
    ra = np.argsort(np.argsort(a)).astype(float); rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean(); rb -= rb.mean()
    return float((ra * rb).sum() / np.sqrt((ra * ra).sum() * (rb * rb).sum()))


ys = np.array([a["y"] for a in yrows], float)
exy = np.array([a["excess"] for a in yrows], float)
spy = np.array([a["span"] for a in yrows], float)
sp_ye = spear(ys, exy); sp_se = spear(spy, exy); sp_ys = spear(ys, spy)
say(f"Spearman(暦年, excess) = **{sp_ye:+.4f}** / Spearman(**スパン**, excess) = **{sp_se:+.4f}** / "
    f"Spearman(暦年, スパン) = {sp_ys:+.4f}")
say("")
OUT["A1_years"] = yrows
OUT["A1_spear"] = dict(year_excess=sp_ye, span_excess=sp_se, year_span=sp_ys)

# --- 層別（スパン五分位・プールで切る）
say("### ★ スパン五分位の**層内**で時代勾配は残るか（c118 の教訓: 交絡の存在 ≠ 交絡が説明すること）")
say("")
qs = np.quantile(span, [0.2, 0.4, 0.6, 0.8])
strat = np.searchsorted(qs, span, side="right")
say("| 層 | スパン範囲(h) | W_IS | W_OOS | κ_IS | κ_OOS | Δκ | ex_IS | ex_OOS | **Δexcess** |")
say("|---|---|---|---|---|---|---|---|---|---|")
rowsS = []; wsum = 0.0; dex_w = 0.0; dk_w = 0.0; dm_w = 0.0
for q in range(5):
    mq = strat == q
    if mq.sum() == 0:
        say(f"| Q{q+1} | （空: スパンが離散で分位が潰れた） | 0 | 0 | — | — | — | — | — | — |")
        rowsS.append(dict(q=q + 1, W_IS=0, W_OOS=0, ok=False)); continue
    mi = mq & ~oos; mo = mq & oos
    lo, hi = span[mq].min(), span[mq].max()
    if mi.sum() < 100 or mo.sum() < 100:
        say(f"| Q{q+1} | {lo:.1f}–{hi:.1f} | {int(mi.sum()):,} | {int(mo.sum()):,} | — | — | — | — | — | "
            f"**共存不足（positivity 違反）** |")
        rowsS.append(dict(q=q + 1, lo=float(lo), hi=float(hi), W_IS=int(mi.sum()), W_OOS=int(mo.sum()), ok=False))
        continue
    vi = summ(st, mi, n); vo = summ(st, mo, n)
    w = min(mi.sum(), mo.sum())          # 調和的な重み（小さい側）
    wsum += w; dex_w += w * (vo["excess"] - vi["excess"]); dk_w += w * (vo["kappa"] - vi["kappa"])
    dm_w += w * (vo["markov"] - vi["markov"])
    rowsS.append(dict(q=q + 1, lo=float(lo), hi=float(hi), W_IS=int(mi.sum()), W_OOS=int(mo.sum()),
                      k_IS=vi["kappa"], k_OOS=vo["kappa"], ex_IS=vi["excess"], ex_OOS=vo["excess"],
                      d_kappa=vo["kappa"] - vi["kappa"], d_excess=vo["excess"] - vi["excess"], ok=True))
    say(f"| Q{q+1} | {lo:.1f}–{hi:.1f} | {int(mi.sum()):,} | {int(mo.sum()):,} | {vi['kappa']:.4f} | "
        f"{vo['kappa']:.4f} | {vo['kappa']-vi['kappa']:+.4f} | {vi['excess']:+.4f} | {vo['excess']:+.4f} | "
        f"**{vo['excess']-vi['excess']:+.4f}** |")
say("")
if wsum > 0:
    dex_s = dex_w / wsum; dk_s = dk_w / wsum; dm_s = dm_w / wsum
    ratio = abs(dex_s) / abs(dex) if dex != 0 else float("nan")
    say(f"**層内加重 Δexcess = {dex_s:+.4f}** vs 無条件 {dex:+.4f} → **残存 {ratio*100:.1f}%**")
    say(f"層内加重 Δκ = {dk_s:+.4f} / そのうち lag1 由来 {dm_s:+.4f} = **{dm_s/dk_s*100:.1f}%**（無条件 {share*100:.1f}%）")
    verdict = "BROKEN" if abs(dex_s) <= 0.30 * abs(dex) else ("縮小要求" if abs(dex_s) <= 0.70 * abs(dex) else "不発")
    say(f"**A1 判定（事前固定: 残存 ≤30% で B を BROKEN）= {verdict}**")
    OUT["A1_strat"] = dict(rows=rowsS, d_excess_within=dex_s, d_excess_uncond=dex, ratio=ratio,
                           d_kappa_within=dk_s, lag1_share_within=dm_s / dk_s if dk_s else None, verdict=verdict)
else:
    say("**A1 = 全層で共存不足 ＝ スパン統制後は時代差が識別不能**")
    OUT["A1_strat"] = dict(rows=rowsS, verdict="identification_failure")
say("")

# ================================================================ A2 実時間固定窓で作り直す
say("## A2. 実時間を固定して窓を作り直す（壁時計 128 スロット = 10.67h 固定・零足は中で数える）")
say("")
z = np.load(os.path.join(MAC, "XAU_m5_close.npz"))
ts_r = z["ts"].astype(np.int64); cl_r = z["close"].astype(float)
d_r = np.diff(np.log(cl_r)); td_r = ts_r[1:]
cont = np.flatnonzero(np.diff(td_r) != 300) + 1
runs = np.concatenate(([0], cont, [len(td_r)]))
SLOT = 128; MINNZ = 40
b_t0, b_nz, b_u, b_p1 = [], [], [], []
for i in range(len(runs) - 1):
    a_, b_ = runs[i], runs[i + 1]
    nb = (b_ - a_) // SLOT
    for j in range(nb):
        s0 = a_ + j * SLOT
        dd = d_r[s0:s0 + SLOT]
        nzm = dd != 0.0
        k = int(nzm.sum())
        if k < MINNZ: continue
        sg = np.where(dd[nzm] > 0, 1.0, -1.0)
        b_t0.append(td_r[s0]); b_nz.append(k); b_u.append(float(sg.sum()))
        b_p1.append(float((sg[:-1] * sg[1:]).sum()))
b_t0 = np.array(b_t0); b_nz = np.array(b_nz, float); b_u = np.array(b_u); b_p1 = np.array(b_p1)
b_oos = b_t0 >= T_SPLIT
say(f"ブロック数 = {len(b_t0):,}（IS {int((~b_oos).sum()):,} / OOS {int(b_oos.sum()):,}）・"
    f"必要非零足 ≥{MINNZ}。**壁時計スパンは全ブロックで同一（10.67h）**。")
say("")
say("| 窓集合 | 非零足数 中央値 | κ' = Var(Σs/√n) | ρ1 | κ'_markov | excess' |")
say("|---|---|---|---|---|---|")
wc = {}
for lab, msk in [("ALL", np.ones(len(b_t0), bool)), ("IS(<2020)", ~b_oos), ("OOS(2020+)", b_oos)]:
    uu = b_u[msk]; nn = b_nz[msk]
    zz = uu / np.sqrt(nn)
    kp = float(np.var(zz, ddof=1))
    m_ = float(uu.sum() / nn.sum())
    rho1 = (b_p1[msk].sum() / (nn - 1).sum() - m_ * m_) / (1 - m_ * m_)
    uq, cts = np.unique(nn, return_counts=True)
    km = float(np.sum(cts * np.array([kmarkov(rho1, int(x)) for x in uq])) / cts.sum())
    wc[lab] = dict(W=int(msk.sum()), nz=float(np.median(nn)), kappa=kp, rho1=float(rho1), markov=km,
                   excess=km - kp)
    say(f"| {lab} | {np.median(nn):.0f} | {kp:.4f} | {rho1:+.5f} | {km:.4f} | **{km-kp:+.4f}** |")
dk_wc = wc["OOS(2020+)"]["kappa"] - wc["IS(<2020)"]["kappa"]
dex_wc = wc["OOS(2020+)"]["excess"] - wc["IS(<2020)"]["excess"]
say("")
say(f"**Δκ'(OOS−IS) = {dk_wc:+.4f}** vs c120 の Δκ = +0.1733 → **残存 {abs(dk_wc)/0.1733*100:.1f}%**")
say(f"Δexcess'(OOS−IS) = {dex_wc:+.4f}")
v2 = "BROKEN" if abs(dk_wc) <= 0.30 * 0.1733 else ("縮小要求" if abs(dk_wc) <= 0.70 * 0.1733 else "不発")
say(f"**A2 判定（事前固定: |Δκ'| ≤ 0.0520 で B を BROKEN）= {v2}**")
OUT["A2"] = dict(rows=wc, d_kappa=dk_wc, d_excess=dex_wc, verdict=v2, SLOT=SLOT, MINNZ=MINNZ)
say("")

# ================================================================ A4 分割日 sweep + 年ジャックナイフ
say("## A4. 「lag1 由来 16.7%」は分割日に依存しないか")
say("")
say("| 分割年 | W_IS | W_OOS | Δκ | Δκ_markov | **lag1 share** |")
say("|---|---|---|---|---|---|")
sw = []
for ysp in range(2014, 2025):
    tsp = calendar.timegm((ysp, 1, 1, 0, 0, 0))
    mo = T[:, 0] >= tsp; mi = ~mo
    if mi.sum() < 300 or mo.sum() < 300: continue
    vi = summ(st, mi, n); vo = summ(st, mo, n)
    dkx = vo["kappa"] - vi["kappa"]; dmx = vo["markov"] - vi["markov"]
    sh = dmx / dkx if dkx != 0 else float("nan")
    sw.append(dict(y=ysp, W_IS=int(mi.sum()), W_OOS=int(mo.sum()), d_kappa=dkx, d_markov=dmx, share=sh))
    say(f"| {ysp} | {int(mi.sum()):,} | {int(mo.sum()):,} | {dkx:+.4f} | {dmx:+.4f} | **{sh*100:+.1f}%** |")
shs = np.array([a["share"] for a in sw if np.isfinite(a["share"])])
rng_sh = (shs.max() - shs.min()) * 100
say("")
say(f"share の範囲 = **{shs.min()*100:+.1f}% 〜 {shs.max()*100:+.1f}%（幅 {rng_sh:.1f} ポイント）**")
v4 = "BROKEN(精度)" if (rng_sh > 25 or shs.min() < 0 or shs.max() > 0.5) else "不発"
say(f"**A4 判定（事前固定: 幅 >25 ポイント、または [0,50%] の外を含むなら「16.7%」の精度を BROKEN）= {v4}**")
say("")
# 年ジャックナイフ
say("### 年ジャックナイフ（1 年落として share を引き直す・2020 分割）")
say("")
jk = []
for y in sorted(set(yr.tolist())):
    msk = yr != y
    if (msk & ~oos).sum() < 300 or (msk & oos).sum() < 300: continue
    vi = summ(st, msk & ~oos, n); vo = summ(st, msk & oos, n)
    dkx = vo["kappa"] - vi["kappa"]; dmx = vo["markov"] - vi["markov"]
    jk.append(dict(drop=int(y), share=dmx / dkx, d_kappa=dkx))
js = np.array([a["share"] for a in jk])
worst = jk[int(np.argmax(np.abs(js - share)))]
say(f"share 範囲 {js.min()*100:+.1f}% 〜 {js.max()*100:+.1f}%（基準 {share*100:.1f}%）。"
    f"最大の動き = **{worst['drop']} を落とすと {worst['share']*100:+.1f}%（{(worst['share']-share)*100:+.1f} ポイント）**")
say(f"単年で 15 ポイント超動く = **{'YES（脆弱）' if abs(worst['share']-share)*100 > 15 else 'NO'}**")
say("")
OUT["A4"] = dict(sweep=sw, range_pts=rng_sh, verdict=v4, jackknife=jk,
                 jk_worst=worst, jk_range=[float(js.min()), float(js.max())])

# ================================================================ A5 グリッド汚染年の除去
say("## A5. グリッド汚染年を落とす（c120 §7-5 が未点検のまま残した穴）")
say("")
cl_all = z["close"].astype(float)
ts_all = z["ts"].astype(np.int64)
yr_all = 2008 + np.searchsorted(YB, ts_all, side="right") - 1
say("| 年 | close が 0.10 の倍数の率 | 判定(>5%) |")
say("|---|---|---|")
bad = []
for y in sorted(set(yr.tolist())):
    mm = yr_all == y
    if mm.sum() < 1000: continue
    frac = float(np.mean(np.abs(cl_all[mm] / 0.10 - np.round(cl_all[mm] / 0.10)) < 1e-6))
    if frac > 0.05: bad.append(int(y))
    say(f"| {y} | {frac*100:.2f}% | {'**汚染**' if frac > 0.05 else '—'} |")
say("")
say(f"汚染年 = {bad}")
keep = ~np.isin(yr, bad)
vA = summ(st, keep, n); vI = summ(st, keep & ~oos, n); vO = summ(st, keep & oos, n)
say(f"除去後: excess_ALL = **{vA['excess']:+.4f}**（元 {A['excess']:+.4f}） / "
    f"Δκ = {vO['kappa']-vI['kappa']:+.4f} / lag1 share = {(vO['markov']-vI['markov'])/(vO['kappa']-vI['kappa'])*100:.1f}%")
ys2 = np.array([a["y"] for a in yrows if a["y"] not in bad], float)
ex2 = np.array([a["excess"] for a in yrows if a["y"] not in bad], float)
sp2 = spear(ys2, ex2)
cnt = 0; NP = 20000
for _ in range(NP):
    if abs(spear(ys2, rng.permutation(ex2))) >= abs(sp2) - 1e-12: cnt += 1
p2 = cnt / NP
say(f"H120b 再検定（汚染年除去）: Spearman = **{sp2:+.4f}** / 置換 p = **{p2:.4f}**")
v5 = "BROKEN" if vA["excess"] < 0.03 else "不発"
v5b = "BROKEN" if p2 > 0.05 else "不発"
say(f"**A5 判定: A = {v5}（excess {vA['excess']:+.4f} vs 閾値 0.03） / H120b = {v5b}**")
say("")
OUT["A5"] = dict(bad_years=bad, excess_clean=vA["excess"], d_kappa_clean=vO["kappa"] - vI["kappa"],
                 spearman_clean=sp2, p_clean=p2, verdict_A=v5, verdict_H120b=v5b)

# ================================================================ A7 窓ブートストラップで excess の CI
say("## A7. z=9.2 は正しいか — κ_obs 自身の標本揺れ（窓ブートストラップ 4,000 本）で引き直す")
say("")
NB = 4000
def boot(mask, label):
    idx = np.flatnonzero(mask); W = len(idx)
    u = st.u[idx]; P1 = st.P[idx, 1]; hd = st.head[idx, 1]; tl = st.tail[idx, 1]
    ex = np.empty(NB)
    for b in range(NB):
        j = rng.integers(0, W, W)
        uu = u[j]; m_ = uu.sum() / (W * n); den_ = 1 - m_ * m_
        kap = uu.var(ddof=1) / n
        Ps = P1[j].sum(); Qs = 2 * uu.sum() - hd[j].sum() - tl[j].sum()
        np_ = W * (n - 1)
        r1 = (Ps / np_ - m_ * Qs / np_ + m_ * m_) / den_
        ex[b] = kmarkov(r1, n) - kap
    lo, hi = np.percentile(ex, [5, 95])
    sd = ex.std(ddof=1)
    return dict(label=label, mean=float(ex.mean()), sd=float(sd), lo=float(lo), hi=float(hi),
                z=float(ex.mean() / sd), samples=ex)
say("| 窓集合 | excess 点推定 | ブート sd | 90%CI | z_boot | c120 の z |")
say("|---|---|---|---|---|---|")
bres = {}
for lab, msk, cz in [("ALL", np.ones(st.W, bool), 9.2), ("IS", ~oos, 10.7), ("OOS", oos, 2.0)]:
    r_ = boot(msk, lab); bres[lab] = r_
    say(f"| {lab} | {r_['mean']:+.4f} | {r_['sd']:.4f} | [{r_['lo']:+.4f}, {r_['hi']:+.4f}] | "
        f"**{r_['z']:+.1f}** | {cz:+.1f} |")
ci0 = bres["ALL"]["lo"] <= 0 <= bres["ALL"]["hi"]
v7 = "BROKEN" if ci0 else ("縮小要求" if bres["ALL"]["z"] < 3 else "不発")
say("")
say(f"**A7 判定（90%CI が 0 を含めば A を BROKEN / z_boot<3 で縮小要求）= {v7}**")
# Δexcess の CI（IS/OOS 独立ブート）
dd = bres["OOS"]["samples"] - bres["IS"]["samples"]
say(f"Δexcess(OOS−IS) のブート 90%CI = [{np.percentile(dd,5):+.4f}, {np.percentile(dd,95):+.4f}]"
    f"（点 {dex:+.4f}）→ 0 を{'含む' if np.percentile(dd,5)<=0<=np.percentile(dd,95) else '除外'}")
OUT["A7"] = {k: {kk: vv for kk, vv in v.items() if kk != "samples"} for k, v in bres.items()}
OUT["A7"]["d_excess_ci"] = [float(np.percentile(dd, 5)), float(np.percentile(dd, 95))]
OUT["A7"]["verdict"] = v7
say("")

say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用（補遺 D2）。")
open(os.path.join(DATA, "rf120a_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf120a_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf120a_result.md")
