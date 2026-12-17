# -*- coding: utf-8 -*-
"""
[c121b 研究レーン] 2026-12-18 — c121 の 2 つの意外な数字を追う。
(1) 「ボラ↑⇒スプレッド↑」という事前固定の予測が**逆**に出た（ρ = -0.73 IS / -0.45 OOS）。
    年を統制しても -0.58 で残る ⇒ スプレッドは**ボラでなくセッション（時刻帯）の関数**ではないか。
    時刻帯は `ts` から全年計算できる（DATA_MAP「最大の未使用資産」H118-A）。IS で当てはめ → OOS で評価。
(2) ★構造的な反証: **断面で当たる代理は、時代の水準シフト（共通モード）には原理的に盲目**。
    c121 の P2 は年内 ρ = -0.50 と強い断面情報を持つのに、2025 の半減を +42.8% と**逆**に答えた。
    これを「年中央値 n=5 の完全置換検定（5! = 120 通り・厳密）」で数値化する。
既存キャッシュのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用 / 本番ファイル無変更。
出力: data/c121b_clock_level_result.md / .json
"""
import os, json, time, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1202302)
GAP = 12; N = 128; T_OOS = 1711929600
BANDS = [(1, 1), (2, 8), (9, 32), (33, 127)]
import importlib.util
spec = importlib.util.spec_from_file_location("c121", os.path.join(HERE, "c121_cost_proxy.py"))

# --- c121 と同一の窓作り（コピーで 1 bit 同一・副作用を避けるため import しない） ---
def build(sym, n=N):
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
    return dict(W=W, d=d[sel].reshape(W, n), ts=td[sel].reshape(W, n),
                dp=np.abs(np.diff(cl))[sel].reshape(W, n), px=cl[sel + 1].reshape(W, n))


def rk(x):
    u, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    start = np.concatenate(([0], np.cumsum(cnt)))[:-1]
    return (start + (cnt - 1) / 2.0)[inv]


def spearman(a, b):
    ra, rb = rk(a) - rk(a).mean(), rk(b) - rk(b).mean()
    den = np.sqrt((ra * ra).sum() * (rb * rb).sum())
    return float((ra * rb).sum() / den) if den > 0 else float("nan")


def partial_spearman(a, b, c):
    ra, rb, rc = rk(a), rk(b), rk(c) - rk(c).mean()
    def res(v):
        v = v - v.mean(); return v - rc * (float((v * rc).sum()) / float((rc * rc).sum()))
    xa, xb = res(ra), res(rb)
    den = np.sqrt((xa * xa).sum() * (xb * xb).sum())
    return float((xa * xb).sum() / den) if den > 0 else float("nan")


def rho_profile(S):
    W, n = S.shape
    C = S - S.mean(); den = float((C * C).mean())
    r = np.empty(n); r[0] = 1.0
    for h in range(1, n):
        r[h] = float((C[:, :n - h] * C[:, h:]).mean()) / den
    return r, den


def bands(S):
    r, den = rho_profile(S)
    return {f"{a}-{b}": den * 2.0 * float(np.sum((1.0 - np.arange(a, b + 1) / S.shape[1]) * r[a:b + 1]))
            for a, b in BANDS}


def kap(S):
    return float(np.var((S > 0).mean(axis=1), ddof=1)) / (0.25 / S.shape[1])


say(f"# [c121b] スプレッドは「ボラ」でなく「時計」の関数か／断面の当たりは時代の水準に使えるか — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("c121 の派生（事前固定 `data/c121_prereg.md` の §5 反証条件 1-2 を受けた追補）。"
    "**(2) は本サイクルの★最重大反証を数値化するための検定**であり、c121 の合否表は書き換えていない。")
say("")

B = build("US100")
zs = np.load(os.path.join(MAC, "US100_m5_spread.npz"))
sts = zs["ts"].astype(np.int64); smed = zs["sp_med"].astype(float); nop = zs["n_open"].astype(int)
ok = (nop > 0) & np.isfinite(smed) & (smed > 0)
look = {int(a): float(b) for a, b in zip(sts[ok], smed[ok])}
SP = np.array([[look.get(int(t), np.nan) for t in row] for row in B["ts"]], dtype=float)
use = np.isfinite(SP).mean(axis=1) >= 0.9
spread = np.nanmedian(SP[use], axis=1)
dpm = np.median(B["dp"][use], axis=1)
px = np.median(B["px"][use], axis=1)
T = B["ts"][use]; tstart = T[:, 0]
S = np.where(B["d"][use] > 0, 1.0, -1.0)
yr = np.array([int(time.strftime("%Y", time.gmtime(t))) for t in tstart])
hr = np.array([int(time.strftime("%H", time.gmtime(t))) for t in tstart])
hr_mid = np.array([int(time.strftime("%H", time.gmtime(t))) for t in T[:, N // 2]])
is_m = tstart < T_OOS; oo_m = ~is_m
say(f"窓 = {int(use.sum()):,}（IS {int(is_m.sum()):,} / OOS {int(oo_m.sum()):,}）。"
    f"窓は非零 128 本（中央スパン 10.7h）なので、**窓開始 UTC 時刻**と**窓中央 UTC 時刻**の 2 通りで時計を定義する。")
say("")

# ===== (1) 時計プロキシ: IS で「時刻→中央スプレッド」表を作り、OOS で評価 =====
say("## 1. 時計プロキシ — IS で当てはめ、OOS で評価（当てはめ先を見ずに作る）")
say("")
res1 = {}
for lab, clock in [("窓開始 UTC 時", hr), ("窓中央 UTC 時", hr_mid)]:
    tab = {}
    for h in range(24):
        m = is_m & (clock == h)
        if m.sum() >= 10: tab[h] = float(np.median(spread[m]))
    gl = float(np.median(spread[is_m]))
    pred = np.array([tab.get(int(h), gl) for h in clock])
    r_is = spearman(pred[is_m], spread[is_m]); r_oo = spearman(pred[oo_m], spread[oo_m])
    res1[lab] = dict(rho_is=r_is, rho_oos=r_oo, n_hours=len(tab),
                     table={str(k): v for k, v in sorted(tab.items())})
    say(f"- **{lab}**: IS で埋まった時刻 {len(tab)}/24 ⇒ ρ_IS = **{r_is:+.4f}** / **ρ_OOS = {r_oo:+.4f}**")
say("")
say("### 比較（同じ OOS 窓・同じ指標）— c121 の価格由来代理との競走")
say("")
say("| 予測子 | ρ_IS | **ρ_OOS** | 種別 |")
say("|---|---|---|---|")
rows = [(f"時計({lab})", res1[lab]["rho_is"], res1[lab]["rho_oos"], "IS 当てはめ・全年計算可") for lab in res1]
rows += [("中央|ΔP|（c121 P2）", spearman(dpm[is_m], spread[is_m]), spearman(dpm[oo_m], spread[oo_m]), "価格由来"),
         ("1/価格（c121 P4）", spearman(1/px[is_m], spread[is_m]), spearman(1/px[oo_m], spread[oo_m]), "価格由来")]
for a, b, c, d in rows:
    say(f"| {a} | {b:+.4f} | **{c:+.4f}** | {d} |")
OUT["clock"] = res1; OUT["race"] = [dict(name=a, rho_is=b, rho_oos=c) for a, b, c, d in rows]
say("")

best = max(res1, key=lambda k: abs(res1[k]["rho_oos"]))
clock_best = hr if best == "窓開始 UTC 時" else hr_mid
tabb = {int(k): v for k, v in res1[best]["table"].items()} if False else \
    {int(k): v for k, v in ((int(k), v) for k, v in res1[best]["table"].items())}
predb = np.array([tabb.get(int(h), float(np.median(spread[is_m]))) for h in clock_best])

# 時計はボラの言い換えか（c121 C1 と同型の偏相関）
say(f"**時計は「ボラの言い換え」か**（最良 = {best}）: 生 ρ(時計予測, スプレッド) = {spearman(predb, spread):+.4f}、"
    f"中央|ΔP| を統制した偏 ρ = **{partial_spearman(predb, spread, dpm):+.4f}**、"
    f"逆に時計を統制した 偏 ρ(中央|ΔP|, スプレッド) = **{partial_spearman(dpm, spread, predb):+.4f}**")
OUT["clock_vs_vol"] = dict(raw=spearman(predb, spread),
                           partial_clock_given_vol=partial_spearman(predb, spread, dpm),
                           partial_vol_given_clock=partial_spearman(dpm, spread, predb))
say("")

# 時計で層別した帯勾配（c121 A3 と同じ物差し）
qs = np.quantile(predb, [0.2, 0.4, 0.6, 0.8]); tb = np.searchsorted(qs, predb, side="right")
nq = int(use.sum() // 5)
pl = []
for _ in range(30):
    pl.append(bands(np.where(rng.random((nq, N)) < 0.5, 1.0, -1.0))["1-1"])
sd1 = float(np.std(pl, ddof=1))
say("### 時計プロキシで層別した h=1 帯勾配（c121 A3 と同じ物差し・真の比の勾配 +0.0559 が基準）")
say("")
say("| 層 | W | 予測スプレッド中央 | 実測スプレッド中央 | κ | h=1 | h=2-8 |")
say("|---|---|---|---|---|---|---|")
qrow = []
for q in range(5):
    m = tb == q
    if m.sum() < 30:
        say(f"| Q{q+1} | {m.sum()} | — | — | — | — | — |"); continue
    bb = bands(S[m])
    qrow.append(dict(q=q + 1, W=int(m.sum()), pred=float(np.median(predb[m])), act=float(np.median(spread[m])),
                     kappa=kap(S[m]), b1=bb["1-1"], b28=bb["2-8"]))
    say(f"| Q{q+1} | {m.sum():,} | {np.median(predb[m]):.2f} | {np.median(spread[m]):.2f} | "
        f"{kap(S[m]):.4f} | {bb['1-1']:+.4f} | {bb['2-8']:+.4f} |")
if len(qrow) >= 2:
    g = qrow[-1]["b1"] - qrow[0]["b1"]
    say("")
    say(f"勾配(Q5−Q1) h=1 = **{g:+.4f}**（プラセボ sd {sd1:.4f}）。"
        f"**注: 時計は「高コスト→低コスト」の向きが逆**（予測スプレッドが高い層 = Q5）なので、"
        f"真の比 `r` の勾配 +0.0559 とは**符号が反転していれば整合**する。")
    OUT["clock_bands"] = dict(quints=qrow, grad_b1=g, placebo_sd=sd1)
say("")

# ===== (2) ★断面 vs 水準の乖離（年中央値 n=5 の厳密置換検定） =====
say("## 2. ★最重大反証の数値化 — 「断面で当たる代理」は「時代の水準シフト」に使えるのか")
say("")
say("年中央値（n=5）の Spearman を**完全置換（5! = 120 通り・厳密 p）**で検定し、年内断面 ρ と並べる。")
say("")
years = sorted(set(yr.tolist()))
years = [y for y in years if (yr == y).sum() >= 100]
sp_y = np.array([np.median(spread[yr == y]) for y in years])
cands = {"中央|ΔP|（P2）": dpm, "1/価格（P4）": 1 / px, f"時計({best})": predb}
say("| 代理 | 年内断面 ρ（W 加重） | 年中央値 ρ（n=5） | 厳密置換 p（120 通り） | 乖離 |")
say("|---|---|---|---|---|")
A2b = {}
for k, v in cands.items():
    num = den = 0.0
    for y in years:
        m = yr == y
        rr = spearman(v[m], spread[m])
        if np.isfinite(rr): num += rr * m.sum(); den += m.sum()
    wavg = num / den
    vy = np.array([np.median(v[yr == y]) for y in years])
    r_y = spearman(vy, sp_y)
    allp = [spearman(np.array(p), sp_y) for p in itertools.permutations(vy)]
    pex = float(np.mean([abs(x) >= abs(r_y) - 1e-12 for x in allp]))
    A2b[k] = dict(within_year=wavg, year_level=r_y, exact_p=pex, year_vals=vy.tolist())
    say(f"| {k} | {wavg:+.4f} | {r_y:+.4f} | {pex:.4f} | "
        f"**{'符号反転' if np.sign(wavg) != np.sign(r_y) else '同符号'}** |")
OUT["level_vs_cross"] = A2b; OUT["years"] = years; OUT["spread_year"] = sp_y.tolist()
say("")
say(f"（参考: 実測スプレッドの年中央値 = {' / '.join(f'{y}:{s:.2f}' for y, s in zip(years, sp_y))}）")
say("")

# XAU 側: 時計プロキシは全年計算できるか（= needs data の着地点）
BX = build("XAU")
hx = np.array([int(time.strftime("%H", time.gmtime(t))) for t in BX["ts"][:, N // 2]])
yx = np.array([int(time.strftime("%Y", time.gmtime(t))) for t in BX["ts"][:, 0]])
say("## 3. 外挿先 XAU — 時計は全年計算できるが、**水準の較正はできない**")
say("")
cov = {}
for y in sorted(set(yx.tolist())):
    m = yx == y
    if m.sum() < 100: continue
    cov[int(y)] = int(len(set(hx[m].tolist())))
say(f"XAU n=128 窓 {BX['W']:,} 本の「窓中央 UTC 時」は全年で "
    f"**{min(cov.values())}〜{max(cov.values())} 時刻帯**をカバー（年ごとの相異時刻数: "
    + " / ".join(f"{y}:{c}" for y, c in sorted(cov.items())) + f"）。κ_時刻帯の層別は**追加データゼロで可能**。")
say("")
say("**ただし**: 時計プロキシが与えるのは**日内の断面順序**であり、**年をまたぐスプレッド水準**ではない。"
    "§2 の結果が示すとおり、断面順序は水準シフトの符号すら当てない。"
    "⇒ **XAU 2010-19 の bid/ask は依然 needs data（代理不能）**。")
OUT["XAU_clock_coverage"] = cov
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用・本番ファイル無変更。")
open(os.path.join(DATA, "c121b_clock_level_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c121b_clock_level.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c121b_clock_level_result.md")
