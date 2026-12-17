# -*- coding: utf-8 -*-
"""
[c121 研究レーン] 2026-12-18 — H121-A: **close だけから作るコスト代理は、本物の bid/ask の代わりになるのか。**
3 サイクル連続で登記された needs data（XAU 2010-19 の bid/ask）を「環境内代理」で埋められるかを、
この環境で close と spread が両方そろう唯一の重なり＝ US100 2022-01〜2026-06 で検定する。
事前固定 = data/c121_prereg.md（本スクリプトより先に保存済み）。
既存キャッシュの読みのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用 / 本番ファイル無変更。
出力: data/c121_cost_proxy_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1202301)
GAP = 12; N = 128
BANDS = [(1, 1), (2, 8), (9, 32), (33, 127)]
T_OOS = 1711929600  # 2024-04-01 00:00 UTC（事前固定）
ALPHA = 0.05 / 12   # Bonferroni（代理4 × 判定3）


def build(sym, n=N):
    """c118 build() / c120 / c120c と 1 bit 同一の窓作り。インデックスも返す。"""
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
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    S = sel.reshape(W, n)
    return dict(W=W, sel=S, d=d[sel].reshape(W, n), ts=td[sel].reshape(W, n),
                dp=np.abs(np.diff(cl))[sel].reshape(W, n),
                px=cl[sel + 1].reshape(W, n), px0=cl[S[:, 0]])


def proxies(B):
    """close のみから作る代理（= XAU 2010-19 でも全年計算できるもの）"""
    span_slots = (B["ts"][:, -1] - B["ts"][:, 0]) / 300.0 + 1.0
    p1 = 1.0 - N / span_slots                       # 生グリッド零足率
    p2 = np.median(B["dp"], axis=1)                 # 中央|ΔP|（刻み倍率 ∝ これ）
    p3 = (B["px"] == B["px0"][:, None]).mean(axis=1)  # 零接触率（窓始値への厳密復帰・c119e）
    p4 = 1.0 / np.median(B["px"], axis=1)           # 1/価格水準（純スケール）
    return {"P1 零足率": p1, "P2 中央|ΔP|": p2, "P3 零接触率": p3, "P4 1/価格": p4}


def rk(x):
    o = np.argsort(np.argsort(x, kind="stable"), kind="stable").astype(float)
    # 同値は平均順位へ（Spearman の正統な扱い）
    u, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    if len(u) < len(x):
        start = np.concatenate(([0], np.cumsum(cnt)))[:-1]
        mean_rank = start + (cnt - 1) / 2.0
        o = mean_rank[inv]
    return o


def spearman(a, b):
    ra, rb = rk(a), rk(b)
    ra = ra - ra.mean(); rb = rb - rb.mean()
    den = np.sqrt((ra * ra).sum() * (rb * rb).sum())
    return float((ra * rb).sum() / den) if den > 0 else float("nan")


def perm_p(a, b, B=2000):
    r0 = abs(spearman(a, b)); ra, rb = rk(a), rk(b)
    ra = ra - ra.mean(); rb = rb - rb.mean()
    sa = np.sqrt((ra * ra).sum()); sb = np.sqrt((rb * rb).sum())
    hit = 0
    for _ in range(B):
        hit += abs(float((ra * rng.permutation(rb)).sum() / (sa * sb))) >= r0
    return (hit + 1) / (B + 1)


def partial_spearman(a, b, c):
    """c を統制した a-b の偏 Spearman（順位の線形残差）"""
    ra, rb, rc = rk(a), rk(b), rk(c)
    rc = rc - rc.mean()
    def resid(v):
        v = v - v.mean()
        return v - rc * (float((v * rc).sum()) / float((rc * rc).sum()))
    xa, xb = resid(ra), resid(rb)
    den = np.sqrt((xa * xa).sum() * (xb * xb).sum())
    return float((xa * xb).sum() / den) if den > 0 else float("nan")


def boot_ci(fn, nobs, B=1000, lo=2.5, hi=97.5):
    v = np.array([fn(rng.integers(0, nobs, nobs)) for _ in range(B)], dtype=float)
    v = v[np.isfinite(v)]
    if len(v) < B // 2:          # 偏相関が定義不能（代理＝統制変数そのもの）
        return float("nan"), float("nan")
    return float(np.percentile(v, lo)), float(np.percentile(v, hi))


def rho_profile(S):
    W, n = S.shape
    C = S - S.mean(); den = float((C * C).mean())
    r = np.empty(n); r[0] = 1.0
    for h in range(1, n):
        r[h] = float((C[:, :n - h] * C[:, h:]).mean()) / den
    return r, den


def bands(S):
    r, den = rho_profile(S)
    o = {}
    for a, b in BANDS:
        h = np.arange(a, b + 1)
        o[f"{a}-{b}"] = den * 2.0 * float(np.sum((1.0 - h / S.shape[1]) * r[a:b + 1]))
    return o


def kap(S):
    return float(np.var((S > 0).mean(axis=1), ddof=1)) / (0.25 / S.shape[1])


say(f"# [c121] close 由来の「コスト代理」は本物の bid/ask の代わりになるか — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定 `data/c121_prereg.md`（本スクリプトより先に保存）。標的 = `DATA_MAP` 末尾 ★恒久 needs data"
    "（XAU 2010-19 bid/ask）と backlog H120-A。**検定場所 = close と spread が両方ある唯一の重なり US100 2022-01〜2026-06。**")
say("")

# ============ 窓とスプレッドの突き合わせ（rf119d / c120c と同一） ============
B = build("US100")
zs = np.load(os.path.join(MAC, "US100_m5_spread.npz"))
sts = zs["ts"].astype(np.int64); smed = zs["sp_med"].astype(float); nop = zs["n_open"].astype(int)
ok = (nop > 0) & np.isfinite(smed) & (smed > 0)
look = {int(a): float(b) for a, b in zip(sts[ok], smed[ok])}
SP = np.array([[look.get(int(t), np.nan) for t in row] for row in B["ts"]], dtype=float)
use = np.isfinite(SP).mean(axis=1) >= 0.9

spread = np.nanmedian(SP[use], axis=1)                 # 目標 T1: 実測スプレッド水準
PX = {k: v[use] for k, v in proxies(B).items()}        # 代理
dpm = np.median(B["dp"][use], axis=1)                  # 中央|ΔP|（= P2・分子）
ratio = dpm / spread                                   # 目標 T2: c120c の相対コスト比 r
S = np.where(B["d"][use] > 0, 1.0, -1.0)
tstart = B["ts"][use][:, 0]
yr = np.array([int(time.strftime("%Y", time.gmtime(t))) for t in tstart])
is_m = tstart < T_OOS; oo_m = ~is_m

say(f"有効窓 = **{int(use.sum()):,} / {B['W']:,}**"
    f"（{time.strftime('%Y-%m', time.gmtime(tstart[0]))}〜{time.strftime('%Y-%m', time.gmtime(tstart[-1]))}）"
    f" ／ IS(<2024-04) **{int(is_m.sum()):,}** / OOS **{int(oo_m.sum()):,}**。"
    f"中央スプレッド {np.median(spread):.2f} pt・中央|ΔP| {np.median(dpm):.3f}。")
say("")
OUT["setup"] = dict(W_total=int(B["W"]), W_use=int(use.sum()), W_is=int(is_m.sum()), W_oos=int(oo_m.sum()),
                    med_spread=float(np.median(spread)), med_dp=float(np.median(dpm)))

# ============ (A1) 水準の対応 ============
say("## (A1) 水準の対応 — 代理 vs 実測スプレッド（時系列順 IS/OOS・事前固定 IS ρ≥+0.30 / OOS 同符号 ρ≥+0.20）")
say("")
say("| 代理 | ρ_IS | 置換 p_IS | ρ_OOS | 置換 p_OOS | 判定 |")
say("|---|---|---|---|---|---|")
A1 = {}
for k, v in PX.items():
    r_is = spearman(v[is_m], spread[is_m]); r_oo = spearman(v[oo_m], spread[oo_m])
    p_is = perm_p(v[is_m], spread[is_m]); p_oo = perm_p(v[oo_m], spread[oo_m])
    hit = bool(r_is >= 0.30 and np.sign(r_oo) == np.sign(r_is) and abs(r_oo) >= 0.20
               and p_is < ALPHA and p_oo < ALPHA)
    A1[k] = dict(rho_is=r_is, rho_oos=r_oo, p_is=p_is, p_oos=p_oo, hit=hit)
    say(f"| {k} | {r_is:+.4f} | {p_is:.4f} | {r_oo:+.4f} | {p_oo:.4f} | **{'HIT' if hit else 'MISS'}** |")
OUT["A1"] = A1
say("")
say(f"（Bonferroni α = {ALPHA:.5f}。置換 B=2000 の下限 p = 0.0005。）")
say("")

# ============ (A2) ★自然実験 = 2025 のスプレッド半減を検出できるか ============
say("## (A2) ★主判定・自然実験 — 2025 の中央スプレッド半減（3.45 → 1.50）を代理は検出するか")
say("")
say("| 年 | W | 中央スプレッド | " + " | ".join(PX.keys()) + " |")
say("|---|---|---|" + "---|" * len(PX))
yrow = []
for y in sorted(set(yr.tolist())):
    m = yr == y
    if m.sum() < 100: continue
    row = dict(y=int(y), W=int(m.sum()), spread=float(np.median(spread[m])),
               px={k: float(np.median(v[m])) for k, v in PX.items()})
    yrow.append(row)
    say(f"| {y} | {m.sum():,} | {row['spread']:.2f} | "
        + " | ".join(f"{row['px'][k]:.5f}" for k in PX) + " |")
say("")
blkA = (yr <= 2024); blkB = (yr >= 2025)
sp_chg = float(np.median(spread[blkB]) / np.median(spread[blkA]) - 1.0)
say(f"ブロック比較: 2022-24 中央スプレッド **{np.median(spread[blkA]):.2f}** → 2025-26 **{np.median(spread[blkB]):.2f}** "
    f"= **{sp_chg*100:+.1f}%**（= 検出すべき構造変化）")
say("")
say("| 代理 | 2022-24 中央 | 2025-26 中央 | 変化率 | 期待方向(A1 符号) | 判定（≥20% かつ方向一致） |")
say("|---|---|---|---|---|---|")
A2 = {}
for k, v in PX.items():
    a_, b_ = float(np.median(v[blkA])), float(np.median(v[blkB]))
    chg = (b_ / a_ - 1.0) if a_ != 0 else float("nan")
    sgn = np.sign(A1[k]["rho_is"])
    want = np.sign(sp_chg) * sgn   # スプレッドが下がる & 正相関 ⇒ 代理も下がるべき
    hit = bool(np.isfinite(chg) and abs(chg) >= 0.20 and np.sign(chg) == want)
    A2[k] = dict(blockA=a_, blockB=b_, change=chg, expect_sign=float(want), hit=hit)
    say(f"| {k} | {a_:.5f} | {b_:.5f} | {chg*100:+.1f}% | {'下' if want < 0 else '上'} | "
        f"**{'HIT' if hit else 'MISS'}** |")
OUT["A2"] = A2; OUT["years"] = yrow; OUT["spread_block_change"] = sp_chg
say("")

# ============ (A3) 層別の等価性（真の比 r の五分位 vs 代理の五分位） ============
say("## (A3) 層別の等価性 — 代理の五分位は、真の比 `r` と同じ h=1 帯勾配を作るか")
say("")
def quint_bands(key, s_all):
    qs = np.quantile(key, [0.2, 0.4, 0.6, 0.8]); tb = np.searchsorted(qs, key, side="right")
    out = []
    for q in range(5):
        m = tb == q
        if m.sum() < 30:      # 層が潰れた（代理が離散・退化）＝ 層別不能
            out.append(dict(q=q + 1, W=int(m.sum()), kappa=float("nan"),
                            bands={f"{a}-{b}": float("nan") for a, b in BANDS},
                            med_key=float("nan"), med_spread=float("nan")))
            continue
        out.append(dict(q=q + 1, W=int(m.sum()), kappa=kap(s_all[m]), bands=bands(s_all[m]),
                        med_key=float(np.median(key[m])), med_spread=float(np.median(spread[m]))))
    return out

# プラセボ sd（iid 公平コイン・同じ五分位サイズ）
nq = int(use.sum() // 5)
pl = {f"{a}-{b}": [] for a, b in BANDS}
for _ in range(30):
    Sp = np.where(rng.random((nq, N)) < 0.5, 1.0, -1.0)
    bb = bands(Sp)
    for k2 in pl: pl[k2].append(bb[k2])
sd1 = float(np.std(pl["1-1"], ddof=1)); sd28 = float(np.std(pl["2-8"], ddof=1))

truth = quint_bands(ratio, S)
tru_grad = truth[4]["bands"]["1-1"] - truth[0]["bands"]["1-1"]
say(f"**真の比 `r = 中央|ΔP|/中央スプレッド` の五分位（本サイクルの再実装）**: "
    f"h=1 が Q1 {truth[0]['bands']['1-1']:+.4f} → Q5 {truth[4]['bands']['1-1']:+.4f}（勾配 **{tru_grad:+.4f}**）"
    f"／κ Q1 {truth[0]['kappa']:.4f} → Q5 {truth[4]['kappa']:.4f}。"
    f"c120c の勾配 +0.0559 と照合（窓集合が IS+OOS 全体なので一致は近似）。")
say("")
say(f"プラセボ sd（iid・W={nq:,}・30 本）: h=1 **{sd1:.4f}** / h=2-8 {sd28:.4f}")
say("")
say("| 層別キー | 層の W（Q1..Q5） | Q1 h=1 | Q5 h=1 | 勾配(Q5−Q1) | 真の勾配比 | κ Q1→Q5 | 判定（符号一致・50%以上・sd 超） |")
say("|---|---|---|---|---|---|---|---|")
A3 = {}
for k, v in [("真の比 r（基準）", ratio)] + list(PX.items()):
    qb = quint_bands(v, S)
    g = qb[4]["bands"]["1-1"] - qb[0]["bands"]["1-1"]
    frac = g / tru_grad if tru_grad != 0 else float("nan")
    degen = sum(1 for q in qb if q["W"] < 30)
    hit = bool(np.isfinite(g) and np.sign(g) == np.sign(tru_grad)
               and abs(g) >= 0.5 * abs(tru_grad) and abs(g) > sd1)
    A3[k] = dict(q1=qb[0]["bands"]["1-1"], q5=qb[4]["bands"]["1-1"], grad=g, frac_of_truth=frac,
                 k1=qb[0]["kappa"], k5=qb[4]["kappa"], hit=hit, degenerate_bins=degen, quints=qb)
    tag = "**層別不能（層が潰れた）**" if degen else ("**HIT**" if hit else "**MISS**")
    say(f"| {k} | {'/'.join(str(q['W']) for q in qb)} | {qb[0]['bands']['1-1']:+.4f} | {qb[4]['bands']['1-1']:+.4f} | "
        f"{g:+.4f} | {frac:+.2f} | {qb[0]['kappa']:.4f}→{qb[4]['kappa']:.4f} | {tag} |")
OUT["A3"] = {k: {kk: vv for kk, vv in v.items() if kk != "quints"} for k, v in A3.items()}
OUT["A3_quints"] = {k: v["quints"] for k, v in A3.items()}
OUT["placebo_sd"] = dict(b1=sd1, b28=sd28)
say("")

# ============ (C1) ★殺し手 — 代理は「分母」を見ているか、「分子の言い換え」か ============
say("## (C1) ★最重大反証をコードで — 代理は**分母（スプレッド）**の情報を持つか、**分子（中央|ΔP|）の言い換え**か")
say("")
say("中央|ΔP| を統制した偏 Spearman。**95%CI が 0 を含めば、その代理は XAU 2010-19 で「スプレッド一定」を暗に仮定する＝不適格。**")
say("")
say("| 代理 | 生 ρ(代理, スプレッド) | ρ(代理, 中央\\|ΔP\\|) | **偏 ρ（\\|ΔP\\| 統制）** | ブート 95%CI | 0 を含む？ |")
say("|---|---|---|---|---|---|")
C1 = {}
for k, v in PX.items():
    raw = spearman(v, spread); withnum = spearman(v, dpm)
    par = partial_spearman(v, spread, dpm)
    ci = boot_ci(lambda ix: partial_spearman(v[ix], spread[ix], dpm[ix]), len(spread), B=600)
    undef = not np.isfinite(ci[0])
    zero_in = True if undef else bool(ci[0] <= 0 <= ci[1])   # 定義不能＝分母情報ゼロ（代理＝分子そのもの）
    C1[k] = dict(raw=raw, with_numer=withnum, partial=par, ci=list(ci),
                 zero_in_ci=zero_in, undefined=undef)
    cis = "定義不能（代理＝統制変数）" if undef else f"[{ci[0]:+.4f}, {ci[1]:+.4f}]"
    tag = "**定義不能＝分母情報ゼロ**" if undef else ("**YES=不適格**" if zero_in else "**NO**")
    say(f"| {k} | {raw:+.4f} | {withnum:+.4f} | **{par:+.4f}** | {cis} | {tag} |")
OUT["C1"] = C1
say("")

# ベースライン比較: 暦年を統制しても残るか（= 代理は「暦年ダミー」より情報を足すか）
say("### ベースライン（事前固定）— 「代理を使わない＝暦年ダミー」より情報を足すか")
say("")
say("| 代理 | 年内平均 ρ(代理, スプレッド)（W 加重） | 年を統制した偏 ρ |")
say("|---|---|---|")
BL = {}
for k, v in PX.items():
    num = 0.0; den = 0.0
    for y in sorted(set(yr.tolist())):
        m = yr == y
        if m.sum() < 100: continue
        rr = spearman(v[m], spread[m])
        if np.isfinite(rr): num += rr * m.sum(); den += m.sum()
    wavg = num / den if den else float("nan")
    pay = partial_spearman(v, spread, yr.astype(float))
    BL[k] = dict(within_year_rho=wavg, partial_year=pay)
    say(f"| {k} | {wavg:+.4f} | {pay:+.4f} |")
OUT["baseline"] = BL
say("")

# ============ 外挿先 XAU での分解能（退化チェック） ============
say("## (D) 外挿先 XAU 2010-2026 で代理は**分解能を持つか**（退化チェック・事前固定の反証条件 3）")
say("")
BX = build("XAU")
PXG = proxies(BX)
yrx = np.array([int(time.strftime("%Y", time.gmtime(t))) for t in BX["ts"][:, 0]])
say(f"XAU n=128 窓 = **{BX['W']:,}**（IS<2020 {int((BX['ts'][:,0] < 1577836800).sum()):,} / OOS {int((BX['ts'][:,0] >= 1577836800).sum()):,}）")
say("")
say("| 代理 | 中央値 | 相異値数 | 最頻値の占有率 | p10 | p90 | 分解能判定 |")
say("|---|---|---|---|---|---|---|")
DD = {}
for k, v in PXG.items():
    u, c = np.unique(np.round(v, 10), return_counts=True)
    top = float(c.max() / len(v))
    ok_res = bool(len(u) >= 20 and top < 0.50)
    DD[k] = dict(median=float(np.median(v)), nuniq=int(len(u)), top_share=top,
                 p10=float(np.percentile(v, 10)), p90=float(np.percentile(v, 90)), resolved=ok_res)
    say(f"| {k} | {np.median(v):.5f} | {len(u):,} | {top:.3f} | {np.percentile(v,10):.5f} | "
        f"{np.percentile(v,90):.5f} | **{'OK' if ok_res else '退化'}** |")
OUT["XAU_resolution"] = DD
say("")
say("### XAU の年別（代理が「2010-19 のコスト」について何を主張するか）")
say("")
say("| 年 | W | " + " | ".join(PXG.keys()) + " |")
say("|---|---|" + "---|" * len(PXG))
xrow = []
for y in sorted(set(yrx.tolist())):
    m = yrx == y
    if m.sum() < 100: continue
    row = dict(y=int(y), W=int(m.sum()), px={k: float(np.median(v[m])) for k, v in PXG.items()})
    xrow.append(row)
    say(f"| {y} | {m.sum():,} | " + " | ".join(f"{row['px'][k]:.5f}" for k in PXG) + " |")
OUT["XAU_years"] = xrow
say("")

# ============ 総合判定 ============
say("## 総合判定（事前固定の合否表のみで判断・数字を見てから閾値は変えていない）")
say("")
say("| 代理 | (A1) 水準 | (A2) 自然実験 | (A3) 層別等価 | (C1) 分母情報 | XAU 分解能 | **結論** |")
say("|---|---|---|---|---|---|---|")
VER = {}
for k in PX:
    a1 = A1[k]["hit"]; a2 = A2[k]["hit"]; a3 = A3[k]["hit"]; c1 = not C1[k]["zero_in_ci"]
    res = DD[k]["resolved"]
    adequate = bool(a1 and a2 and a3 and c1 and res)
    VER[k] = dict(A1=a1, A2=a2, A3=a3, C1_has_denominator=c1, XAU_resolved=res, adequate=adequate)
    say(f"| {k} | {'HIT' if a1 else 'MISS'} | {'HIT' if a2 else 'MISS'} | {'HIT' if a3 else 'MISS'} | "
        f"{'YES' if c1 else 'NO'} | {'OK' if res else '退化'} | **{'適格' if adequate else '不適格'}** |")
OUT["verdict"] = VER
say("")
n_ok = sum(v["adequate"] for v in VER.values())
say(f"**適格な代理 = {n_ok} / {len(VER)}**")
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用（補遺 D2）・本番ファイル無変更。")
open(os.path.join(DATA, "c121_cost_proxy_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c121_cost_proxy.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c121_cost_proxy_result.md")
