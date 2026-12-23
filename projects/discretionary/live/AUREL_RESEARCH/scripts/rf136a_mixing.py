# -*- coding: utf-8 -*-
"""
[rf136a] 反証レーン 2026-12-23 — 標的 = c136 の自己キル装置 `n_i 一致帰無`（c136c_tempo.py / c136d_buyhold.py）
事前固定: data/rf136_prereg.md（コードを 1 行も書く前に保存済み）

G0  再現ゲート（c136c/c136d の 10 数値をビット一致で再現）
RF1 空の窓（half=k）での対照 — 帯の上昇は制約か予算か
RF2 予算掃引 — 帯は予算の関数か（既約性＝定常分布は C-A の検証）
RF3 建設的: 厳密層別置換（定常分布が定義できる条件付き帰無）
RF4 較正と検出力（人工データ）— 「帯の中」は「無い」か「見えない」か

台帳は読取のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・本番ファイル無改変。
出力: data/rf136a_mixing.md / .json
"""
import os, sys, json, time, datetime
import numpy as np

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); LIVE = os.path.dirname(ROOT)
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}
SEED = 20261223          # c136 と同じ（再現ゲート用）
RSEED = 20261223 + 7136  # 反証レーン固有
# 台帳は**動いている**: c136 は 18:38/18:42 に走った。その後に closed 行が増えている（S-0861 は 21:35 記帳）。
# 再現ゲートを成立させるため、c136 が見られたはずの行だけに凍結する（データ側の時刻カット・先読み防止と同型）。
FREEZE = "2026-12-23 18:38:00"


# ========== 1. 読込（c136c_tempo.py の規約を逐語複製＝再現ゲートのため） ==========
upd, setup = {}, {}
NDROP = 0
with open(os.path.join(LIVE, "setup_ledger.jsonl"), encoding="utf-8", errors="replace") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("kind") == "setup" and d.get("id"):
            setup[d["id"]] = d
        elif d.get("kind") == "update" and d.get("R") is not None and d.get("exit_reason") and d.get("target"):
            la = d.get("logged_at") or ""
            if la >= FREEZE:          # c136 の実行時刻より後に記帳された行は見ない（凍結）
                NDROP += 1
                continue
            if d["target"] not in upd or la >= upd[d["target"]][0]:
                upd[d["target"]] = (la, d)
rows = []
for tid, (la, d) in upd.items():
    et = d.get("exit_time")
    if not isinstance(et, (int, float)):
        continue
    s = setup.get(tid, {}); ft = d.get("features") or s.get("features") or {}
    rows.append(dict(R=float(d["R"]), hold=float(d["hold_bars"]), side=s.get("side") or "?",
                     atr=float(ft.get("atr14")) if isinstance(ft.get("atr14"), (int, float)) else np.nan,
                     day=datetime.datetime.fromtimestamp(int(et), datetime.timezone.utc).strftime("%Y-%m-%d")))
rows.sort(key=lambda r: r["day"])
days = sorted({r["day"] for r in rows}); dmap = {d: i for i, d in enumerate(days)}
g = np.array([dmap[r["day"]] for r in rows])
h = np.array([r["hold"] for r in rows], float)
Rv = np.array([r["R"] for r in rows], float)
A = np.array([r["atr"] for r in rows], float)
k = len(days); N = len(rows)
ni = np.bincount(g, minlength=k).astype(float)
hbar = np.bincount(g, weights=h, minlength=k) / ni
abar = np.bincount(g, weights=A, minlength=k) / ni


# ========== 2. 推定量（c136 の式をそのまま） ==========
def icc(y, gg):
    y = np.asarray(y, float); gg = np.asarray(gg, int)
    kk = gg.max() + 1; NN = len(y)
    n = np.bincount(gg, minlength=kk).astype(float)
    mi = np.bincount(gg, weights=y, minlength=kk) / n
    MSB = float((n * (mi - y.mean()) ** 2).sum() / (kk - 1))
    MSW = float(((y - mi[gg]) ** 2).sum() / (NN - kk))
    m0 = float((NN - (n ** 2).sum() / NN) / (kk - 1))
    den = MSB + (m0 - 1.0) * MSW
    return (np.nan if den == 0 else (MSB - MSW) / den), m0


def R1(y, *xs):
    X = np.column_stack([np.ones_like(y)] + [np.asarray(x, float) for x in xs])
    return y - X @ np.linalg.lstsq(X, y, rcond=None)[0]


# ---- バッチ版 ICC（g が昇順ソート済みであることを使う） ----
assert np.all(np.diff(g) >= 0), "g must be sorted (rows are day-sorted)"
STARTS = np.searchsorted(g, np.arange(k))
NI = ni.copy()
M0 = float((N - (NI ** 2).sum() / N) / (k - 1))


def icc_batch(Y):
    """Y: (B, N) 日順。返り値 (B,)"""
    S = np.add.reduceat(Y, STARTS, axis=1)
    mi = S / NI
    gm = Y.mean(axis=1)
    MSB = ((NI * (mi - gm[:, None]) ** 2).sum(axis=1)) / (k - 1)
    SSW = (Y ** 2).sum(axis=1) - (S ** 2 / NI).sum(axis=1)
    MSW = SSW / (N - k)
    return (MSB - MSW) / (MSB + (M0 - 1.0) * MSW)


# 検算: バッチ版とスカラ版の一致（方法論 449 の系）
_chk = float(icc_batch(h[None, :])[0]) - icc(h, g)[0]
assert abs(_chk) < 1e-9, f"icc_batch mismatch {_chk}"

say("# [rf136a] 反証レーン — 標的 = c136 の `n_i` 一致帰無（自己キル装置）")
say("")
say("事前固定: `data/rf136_prereg.md`（コードを書く前に保存）。**台帳読取のみ・発注ゼロ・MT5 非接続・本番無改変。**")
say("")
say(f"読込: N = **{N}** / 稼働日 k = **{k}** / m0 = {M0:.4f} / n_i {ni.min():.0f}..{ni.max():.0f}（中央 {np.median(ni):.0f}）")
say(f"**台帳凍結**: `logged_at >= {FREEZE}` の closed 行 **{NDROP} 本**を除外（c136 実行後に台帳が増えたため。凍結しないと N=576 になり再現ゲートが落ちる）。")
say(f"バッチ ICC とスカラ ICC の差 = {_chk:.2e}（検算 PASS）")
say("")


# ========== G0 再現ゲート ==========
say("## G0 再現ゲート（c136 の数値を独立実装で再現・許容 ±0.0005）")
say("")
ic_h, _ = icc(h, g); ic_R, _ = icc(Rv, g)
c_nh = float(np.corrcoef(ni, hbar)[0, 1]); c_na = float(np.corrcoef(ni, abar)[0, 1])
ic_hn = icc(R1(h, ni[g]), g)[0]
sel_b = np.array([r["side"] == "BUY" for r in rows])
ub, gb = np.unique(g[sel_b], return_inverse=True)
ic_bh = icc(h[sel_b], gb)[0]
c_nh_b = float(np.corrcoef(np.bincount(gb).astype(float),
                           np.bincount(gb, weights=h[sel_b]) / np.bincount(gb))[0, 1])

# c136c の perm_matched を逐語複製（同じ seed → ビット一致を狙う）
ordn = np.argsort(ni, kind="stable")
rank_of_day = np.empty(k, int); rank_of_day[ordn] = np.arange(k)
rk = rank_of_day[g]


def perm_matched_orig(y, half=8, b=600, seed=0):
    """c136c_tempo.py L134-150 の逐語複製"""
    rng = np.random.default_rng(seed); NN = len(y)
    o = np.argsort(rk, kind="stable"); rp_ = rk[o]
    out = np.empty(b)
    for t in range(b):
        yy = y[o].copy()
        for _ in range(NN):
            i = rng.integers(NN)
            lo = np.searchsorted(rp_, rp_[i] - half, side="left")
            hi = np.searchsorted(rp_, rp_[i] + half, side="right")
            if hi - lo < 2:
                continue
            j = lo + rng.integers(hi - lo)
            yy[i], yy[j] = yy[j], yy[i]
        inv = np.empty(NN, int); inv[o] = np.arange(NN)
        out[t] = icc(yy[inv], g)[0]
    return out


pm = perm_matched_orig(h, 8, 600, SEED + 1200 + 0)
mlo, mhi = float(np.nanpercentile(pm, 5)), float(np.nanpercentile(pm, 95))
mmed = float(np.nanmedian(pm))

G0 = [("N", N, 575), ("k", k, 72), ("ICC(hold)", ic_h, 0.087939), ("ICC(R)", ic_R, 0.032572),
      ("corr(n_i,h̄)", c_nh, -0.413595), ("corr(n_i,ā)", c_na, -0.218145),
      ("ICC(hold−β·n_i)", ic_hn, 0.047236), ("BUY N", int(sel_b.sum()), 254),
      ("BUY k", len(ub), 68), ("ICC(hold|BUY)", ic_bh, 0.423065),
      ("corr(n_i,h̄)|BUY", c_nh_b, -0.287996),
      ("n_i 一致帰無 5%", mlo, 0.06245), ("n_i 一致帰無 95%", mhi, 0.241982)]
say("| 量 | 本レーン | c136 公表 | 差 | PASS |")
say("|---|---|---|---|---|")
npass = 0
for nm, mine, pub in G0:
    d = float(mine) - float(pub)
    ok = abs(d) <= 5e-4
    npass += ok
    say(f"| {nm} | {mine:+.6f} | {pub:+.6f} | {d:+.2e} | {'PASS' if ok else '**FAIL**'} |")
say("")
say(f"**ゲート {npass}/{len(G0)} PASS**" + ("（以下の攻撃は有効）" if npass == len(G0) else "（**再現できていない。以下は無効**）"))
say("")
RES["G0"] = dict(n_pass=int(npass), n_total=len(G0),
                 items=[dict(name=nm, mine=float(mine), pub=float(pub)) for nm, mine, pub in G0],
                 matched_median=round(mmed, 6))
say(f"※ c136 が印字しなかった `n_i` 一致帰無の**中央値 = {mmed:+.4f}**（観測 {ic_h:+.4f} より**上**。方法論 456 の実例）。")
say("")


# ========== 共通: ベクトル化した近傍スワップ連鎖 ==========
o_rk = np.argsort(rk, kind="stable")
rp_s = rk[o_rk]
inv_rk = np.empty(N, int); inv_rk[o_rk] = np.arange(N)
day_rank = g[o_rk]          # rank 順の各位置の日 id


def chain(y, half, budget, B, seed):
    """近傍スワップ連鎖をベクトル化（B 本同時）。返り値 (icc配列, 元の日に残った率)"""
    rng = np.random.default_rng(seed)
    LO = np.searchsorted(rp_s, rp_s - half, side="left")
    HI = np.searchsorted(rp_s, rp_s + half, side="right")
    W = (HI - LO).astype(np.int64)
    P = np.tile(np.arange(N), (B, 1))
    br = np.arange(B)
    for _ in range(budget):
        i = rng.integers(0, N, size=B)
        j = LO[i] + (rng.random(B) * W[i]).astype(np.int64)
        a = P[br, i].copy(); P[br, i] = P[br, j]; P[br, j] = a
    keep = float((day_rank[P] == day_rank[None, :]).mean())
    Y = y[o_rk][P][:, inv_rk]
    return icc_batch(Y), keep


def ca_band(y, B, seed):
    rng = np.random.default_rng(seed)
    Y = rng.permuted(np.tile(y, (B, 1)), axis=1)
    return icc_batch(Y)


cab = ca_band(h, 2000, RSEED + 1)
ca_lo, ca_hi, ca_med = (float(np.percentile(cab, 5)), float(np.percentile(cab, 95)), float(np.median(cab)))
say(f"参照 C-A 帯（`hold`・B=2000・本レーン再計算）= [{ca_lo:+.4f}, {ca_hi:+.4f}]・中央値 {ca_med:+.4f}"
    f"（c136 公表 [−0.0425, +0.0621]）")
say("")


# ========== RF1 空の窓（half=k）での対照 ==========
say("## RF1（主）— **窓を空にした（half = k = 72）対照**。制約が消えても帯は上がるか")
say("")
say("`half=k` では「`n_i` が近い日どうし」という制約は**完全に消える**（全日が窓に入る）。")
say("それでも帯が C-A から離れるなら、帯を作っているのは**制約ではなく予算**。")
say("")
say("| 設定 | 予算 | ICC 帯 5%..95% | 中央値 | 元の日に残った率 | C-A からの差(5%/95%) |")
say("|---|---|---|---|---|---|")
RF1 = {}
for tag, half in (("half=8（c136）", 8), ("**half=72（空の窓）**", k)):
    v, keep = chain(h, half, N, 600, RSEED + 10 + half)
    lo, hi, med = float(np.percentile(v, 5)), float(np.percentile(v, 95)), float(np.median(v))
    say(f"| {tag} | N={N} | [{lo:+.4f}, {hi:+.4f}] | {med:+.4f} | {keep:.3f} | {lo-ca_lo:+.4f} / {hi-ca_hi:+.4f} |")
    RF1[tag] = dict(half=int(half), budget=N, lo=round(lo, 6), hi=round(hi, 6), med=round(med, 6),
                    keep=round(keep, 4), d_lo=round(lo - ca_lo, 6), d_hi=round(hi - ca_hi, 6))
RES["RF1"] = dict(bands=RF1, ca=dict(lo=ca_lo, hi=ca_hi, med=ca_med))
brk1 = (abs(RF1["**half=72（空の窓）**"]["d_lo"]) >= 0.02) or (abs(RF1["**half=72（空の窓）**"]["d_hi"]) >= 0.02)
say("")
say(f"**RF1 判定 = {'c136 の道具は BROKEN（帯は予算が作っている）' if brk1 else '私の攻撃は失敗（混合は十分）'}**")
RES["RF1"]["verdict_broken"] = bool(brk1)
say("")


# ========== RF2 予算掃引 ==========
say("## RF2（収束）— 帯は予算の関数か（既約性 ⇒ 定常分布は C-A のはず）")
say("")
say("| half | 予算 | 5% | 中央値 | 95% | 元の日に残った率 |")
say("|---|---|---|---|---|---|")
RF2 = {}
for half in (8, k):
    for mult in (1, 2, 5, 10, 20, 50):
        v, keep = chain(h, half, mult * N, 400, RSEED + 100 + half * 7 + mult)
        lo, hi, med = float(np.percentile(v, 5)), float(np.percentile(v, 95)), float(np.median(v))
        say(f"| {half} | {mult}N | {lo:+.4f} | **{med:+.4f}** | {hi:+.4f} | {keep:.3f} |")
        RF2[f"h{half}_x{mult}"] = dict(half=int(half), mult=mult, lo=round(lo, 6), med=round(med, 6),
                                       hi=round(hi, 6), keep=round(keep, 4))
RES["RF2"] = RF2
m50 = RF2[f"h8_x50"]["med"]
say("")
say(f"C-A 中央値 = {ca_med:+.4f}。half=8 の中央値は 1N {RF2['h8_x1']['med']:+.4f} → 50N **{m50:+.4f}**。")
say(f"**RF2 判定 = {'予算の関数（定常分布は C-A）＝ BROKEN' if m50 <= 0.10 else '私の既約性主張が実測で否定された'}**")
RES["RF2_verdict_broken"] = bool(m50 <= 0.10)
say("")


# ========== RF3 厳密層別置換 ==========
say("## RF3（建設的）— 定常分布が定義できる条件付き帰無＝**厳密層別置換**")
say("")
say("日を `n_i` 順位で**重ならない**ブロック（幅 w 日）に切り、**ブロック内で値を完全置換**。")
say("これは `n_i` 水準を保ったまま日構造だけを壊す、**目標分布が明確な**帰無（連鎖ではない）。")
say("")


def strat_band(y, w, B, seed, gg=None, rk_=None, starts=None, nn=None, kk=None, m0=None):
    """n_i 順位の連続ブロック内で完全置換。rank 順では同一ブロックの取引は連続している。"""
    rng = np.random.default_rng(seed)
    if gg is None:
        gg, rk_, starts, nn, kk, m0 = g, rk, STARTS, NI, k, M0
    o = np.argsort(rk_, kind="stable"); rps = rk_[o]
    inv = np.empty(len(y), int); inv[o] = np.arange(len(y))
    P = np.tile(np.arange(len(y)), (B, 1))
    blocks = []
    for b0 in range(0, kk, w):
        lo = int(np.searchsorted(rps, b0, side="left"))
        hi = int(np.searchsorted(rps, min(b0 + w, kk) - 1, side="right"))
        if hi - lo >= 2:
            blocks.append((lo, hi))
    for lo, hi in blocks:
        key = rng.random((B, hi - lo))
        P[:, lo:hi] = lo + np.argsort(key, axis=1)
    Y = y[o][P][:, inv]
    if gg is g:
        return icc_batch(Y), len(blocks)
    S = np.add.reduceat(Y, starts, axis=1); mi = S / nn
    MSB = ((nn * (mi - Y.mean(axis=1)[:, None]) ** 2).sum(axis=1)) / (kk - 1)
    SSW = (Y ** 2).sum(axis=1) - (S ** 2 / nn).sum(axis=1)
    MSW = SSW / (len(y) - kk)
    return (MSB - MSW) / (MSB + (m0 - 1.0) * MSW), len(blocks)


say("| 量 | 観測 ICC | w | ブロック数 | 層別帰無 5% | 中央値 | 95% | 片側 p | 帯の外 |")
say("|---|---|---|---|---|---|---|---|---|")
RF3 = {}
for nm, y, ic0 in (("`hold`", h, ic_h), ("`R`", Rv, ic_R)):
    for w in (5, 9, 17):
        v, nb = strat_band(y, w, 2000, RSEED + 200 + w)
        lo, hi, med = float(np.percentile(v, 5)), float(np.percentile(v, 95)), float(np.median(v))
        p = float((1 + (v >= ic0).sum()) / (1 + len(v)))
        out = ic0 > hi
        say(f"| {nm} | {ic0:+.4f} | {w} | {nb} | {lo:+.4f} | {med:+.4f} | {hi:+.4f} | {p:.4f} | {'**yes**' if out else 'no'} |")
        RF3[f"{nm}_w{w}"] = dict(icc=round(float(ic0), 6), w=w, blocks=nb, lo=round(lo, 6), med=round(med, 6),
                                 hi=round(hi, 6), p=round(p, 6), outside=bool(out))
RES["RF3"] = RF3
hold_out = [RF3[f"`hold`_w{w}"]["outside"] for w in (5, 9, 17)]
say("")
say(f"**RF3 判定（`hold`）= "
    f"{'全 w で帯の外 ⇒ c136 の自己キルは BROKEN' if all(hold_out) else ('全 w で帯の中 ⇒ c136 の結論は道具を直しても SURVIVED' if not any(hold_out) else 'w で割れる ⇒ inconclusive')}**")
RES["RF3_verdict"] = ("broken" if all(hold_out) else ("survived" if not any(hold_out) else "inconclusive"))
say("")

# BUY セル（c136d の標的）
say("### RF3b — `hold | BUY`（c136d が殺したセル）")
say("")
hb = h[sel_b]
nib = np.bincount(gb).astype(float); kb = len(ub); Nb = len(hb)
ordb = np.argsort(nib, kind="stable"); rkb_day = np.empty(kb, int); rkb_day[ordb] = np.arange(kb)
rkb = rkb_day[gb]
ordrows = np.argsort(gb, kind="stable")   # 日順に並べ替えてから batch icc
gb_s = gb[ordrows]; hb_s = hb[ordrows]; rkb_s = rkb[ordrows]
STARTSb = np.searchsorted(gb_s, np.arange(kb)); M0b = float((Nb - (nib ** 2).sum() / Nb) / (kb - 1))
say("| w | ブロック数 | 観測 | 層別帰無 5% | 中央値 | 95% | 片側 p | 帯の外 |")
say("|---|---|---|---|---|---|---|---|")
RF3b = {}
for w in (5, 9, 17):
    v, nb = strat_band(hb_s, w, 2000, RSEED + 300 + w, gg=gb_s, rk_=rkb_s, starts=STARTSb,
                       nn=nib, kk=kb, m0=M0b)
    lo, hi, med = float(np.percentile(v, 5)), float(np.percentile(v, 95)), float(np.median(v))
    p = float((1 + (v >= ic_bh).sum()) / (1 + len(v)))
    say(f"| {w} | {nb} | {ic_bh:+.4f} | {lo:+.4f} | {med:+.4f} | {hi:+.4f} | {p:.4f} | {'**yes**' if ic_bh > hi else 'no'} |")
    RF3b[f"w{w}"] = dict(w=w, blocks=nb, icc=round(float(ic_bh), 6), lo=round(lo, 6), med=round(med, 6),
                         hi=round(hi, 6), p=round(p, 6), outside=bool(ic_bh > hi))
RES["RF3b"] = RF3b
say("")


# ========== RF4 較正と検出力 ==========
say("## RF4（較正と検出力）— 「帯の中」は「無い」か「見えない」か")
say("")
say("生成: `y_ij = α + β·n_i + τ·u_i + ε_ij`（β は実データの取引単位回帰、ε は**実データの日内残差**からブートストラップ）。")
say("")
X = np.column_stack([np.ones(N), ni[g]])
beta = np.linalg.lstsq(X, h, rcond=None)[0]
fit = X @ beta
resid = h - fit
rmean = np.bincount(g, weights=resid, minlength=k) / NI
eps_pool = resid - rmean[g]          # 日内残差（日平均を抜いた）
say(f"実データ: β(n_i) = **{beta[1]:+.4f}** 足/本・日内残差 SD = {eps_pool.std():.3f}・日平均残差 SD = {rmean.std():.3f}")
say("")


# 日ごとの残差 SD（不等分散の実測）— 事後診断セル N2 用
sd_day = np.array([eps_pool[g == i].std(ddof=0) if (g == i).sum() > 1 else eps_pool.std() for i in range(k)])
sd_day = sd_day / eps_pool.std()


def simulate(tau, beta1, rng, het=False):
    mu = beta[0] + beta1 * ni + tau * rng.standard_normal(k)
    e = eps_pool[rng.integers(0, N, size=N)]
    if het:
        e = e * sd_day[g]
    return mu[g] + e


# τ の較正（人工データの全体 ICC が実測 +0.0879 になる大きさを探す）
# 解析値: σ_w = {:.1f} ⇒ ICC 0.088 には σ_b ≈ 8.3 が要る（τ=0 の n_i 由来は σ_b ≈ 6.0）⇒ τ ≈ 5.6
rngc = np.random.default_rng(RSEED + 400)
cand = [0.0, 2.0, 4.0, 5.5, 7.0, 9.0]
means = []
for t in cand:
    vals = [icc(simulate(t, beta[1], rngc), g)[0] for _ in range(100)]
    means.append(float(np.mean(vals)))
tau_star = float(cand[int(np.argmin([abs(m - ic_h) for m in means]))])
say("| τ | 人工データの平均 ICC |")
say("|---|---|")
for t, m in zip(cand, means):
    say(f"| {t:.1f} | {m:+.4f} |")
say("")
say(f"⇒ 検出力セルの **τ\\* = {tau_star:.1f}**（平均 ICC が実測 {ic_h:+.4f} に最も近い）")
say("")

CELLS = [("N0 日構造なし（β=0, τ=0）", 0.0, 0.0, False),
         ("N1 `n_i` 結合のみ（β=実測, τ=0）", beta[1], 0.0, False),
         (f"P1 真の日効果あり（β=実測, τ={tau_star:.1f}）", beta[1], tau_star, False),
         ("[事後] N2 `n_i` 結合＋**日ごとの不等分散**（τ=0）", beta[1], 0.0, True)]
NSIM = 100; BN = 400
say("| セル | 平均 ICC | 層別(w=9) 帰無の中央値 | C-A で「帯の外」率 | 層別(w=17) | 層別(w=9) |")
say("|---|---|---|---|---|---|")
RF4 = {}
for nm, b1, tau, het in CELLS:
    rng = np.random.default_rng(RSEED + 500 + int(tau * 10) + int(b1 * 100) + (77 if het else 0))
    ics, rej_ca, rej_s17, rej_s9, med9 = [], 0, 0, 0, []
    for s in range(NSIM):
        y = simulate(tau, b1, rng, het)
        i0 = icc(y, g)[0]; ics.append(i0)
        vca = ca_band(y, BN, RSEED + 600 + s)
        if i0 > np.percentile(vca, 95):
            rej_ca += 1
        v17, _ = strat_band(y, 17, BN, RSEED + 700 + s)
        if i0 > np.percentile(v17, 95):
            rej_s17 += 1
        v9, _ = strat_band(y, 9, BN, RSEED + 800 + s)
        med9.append(float(np.median(v9)))
        if i0 > np.percentile(v9, 95):
            rej_s9 += 1
    say(f"| {nm} | {np.mean(ics):+.4f} | {np.mean(med9):+.4f} | **{rej_ca/NSIM:.0%}** | **{rej_s17/NSIM:.0%}** | {rej_s9/NSIM:.0%} |")
    RF4[nm] = dict(mean_icc=round(float(np.mean(ics)), 6), rej_ca=rej_ca / NSIM, med_strat9=round(float(np.mean(med9)), 6),
                   rej_strat17=rej_s17 / NSIM, rej_strat9=rej_s9 / NSIM, nsim=NSIM)
RES["RF4"] = RF4
say("")
pw = RF4[CELLS[2][0]]["rej_strat17"]
fp = RF4[CELLS[1][0]]["rej_ca"]
say(f"**RF4 判定**: 層別帰無の検出力（真の日効果・全体 ICC ≈ 実測）= **{pw:.0%}** "
    f"⇒ {'「帯の中」は「無い」ではなく「見えない」＝ c136 の「ひとつ残らず消えた」は inconclusive の言い換え' if pw < 0.50 else '検出力は十分（「帯の中」は実質的に「無い」と読んでよい）'}")
say(f"　　c136 §5-1 の主張（`n_i` 結合があると教科書帰無が過剰棄却）: 較正セル N1 の C-A 棄却率 = **{fp:.0%}** "
    f"⇒ {'CONFIRMED' if fp > 0.20 else 'この生成では再現せず'}（N0 の C-A 棄却率 = {RF4[CELLS[0][0]]['rej_ca']:.0%}＝名目 5% の検算）")
RES["RF4_verdict"] = dict(power_strat17=pw, rej_ca_N1=fp, rej_ca_N0=RF4[CELLS[0][0]]["rej_ca"],
                          power_lt_50=bool(pw < 0.50), ca_overreject=bool(fp > 0.20))
say("")
say("### [事後・主判定に使わない] 実データの層別帰無が観測より**上**に出る理由")
say("")
_sd = np.array([h[g == i].std(ddof=0) if (g == i).sum() > 1 else np.nan for i in range(k)])
_ok = np.isfinite(_sd)
cms = float(np.corrcoef(hbar[_ok], _sd[_ok])[0, 1])
say(f"- 実データ: `corr(日平均 hold, 日内 SD)` = **{cms:+.4f}** ＝ **強い不等分散**（遅い日は散らばりも大きい）。")
say(f"- 層別帰無の中央値: 実データ **{RF3['`hold`_w9']['med']:+.4f}** vs 等分散シミュ N1 **{RF4[CELLS[1][0]]['med_strat9']:+.4f}** "
    f"vs 不等分散シミュ N2 **{RF4[CELLS[3][0]]['med_strat9']:+.4f}**")
say("- ⇒ 置換は値を日をまたいで撒くので、**日ごとの分散差があると帰無の ICC が持ち上がる**。")
say("  実データの観測値が帰無の**下側**（p ≈ 0.89）に来るのはこのため。**帯の中＝効果なし、ではない。**")
RES["posthoc_het"] = dict(corr_mean_sd=round(cms, 6), med_real=RF3['`hold`_w9']['med'],
                          med_sim_homo=RF4[CELLS[1][0]]['med_strat9'], med_sim_het=RF4[CELLS[3][0]]['med_strat9'])
say("")

say(f"---\n経過 {time.time()-T0:.1f}s ／ 発注ゼロ・MT5 非接続・新規 scan ゼロ・台帳読取のみ・本番ファイル無改変。")
open(os.path.join(DATA, "rf136a_mixing.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(RES, open(os.path.join(DATA, "rf136a_mixing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n[written] data/rf136a_mixing.md / .json", flush=True)
