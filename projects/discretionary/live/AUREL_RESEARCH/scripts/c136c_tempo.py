# -*- coding: utf-8 -*-
"""
[c136c] cycle136 — ★ 最も重大な反証（憲章 4 条 / 補遺 C）を数値で閉じにいく。
標的 = c136/c136b で生き残った唯一の所見「`hold_bars` の日次 ICC +0.0879 は同日固有で、atr14 の言い換えではない」。

反証の中身（走る前に宣言）:
  我々の検出器の**発火回数 n_i そのものが「その日のテンポ」の測度**である。
  速い日 = セットアップが多く(n_i 大)・決着も速い(hold 小)。遅い日 = その逆。
  C-A プラセボは n_i を保つが「n_i と日平均 hold の結合」を**壊す**ので、
  この結合があるだけで ICC は帯の外に出る ＝ **日次因子ではなく、自分の標本設計の同語反復**。
  **予想方向: corr(n_i, 日平均 hold) は負。崩れる（＝私の所見が消える）方が予想。**
台帳のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・読取のみ。
出力: data/c136c_tempo.md / .json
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
RES = {}; SEED = 20261223; B = 2000


def icc(y, g):
    y = np.asarray(y, float); g = np.asarray(g, int)
    k = g.max() + 1; N = len(y)
    n = np.bincount(g, minlength=k).astype(float)
    mi = np.bincount(g, weights=y, minlength=k) / n
    MSB = float((n * (mi - y.mean()) ** 2).sum() / (k - 1))
    MSW = float(((y - mi[g]) ** 2).sum() / (N - k))
    m0 = float((N - (n ** 2).sum() / N) / (k - 1))
    den = MSB + (m0 - 1.0) * MSW
    return (np.nan if den == 0 else (MSB - MSW) / den), m0


def band(y, g, b=B, seed=SEED):
    rng = np.random.default_rng(seed)
    v = np.array([icc(rng.permutation(y), g)[0] for _ in range(b)])
    return float(np.nanpercentile(v, 5)), float(np.nanpercentile(v, 95))


upd, setup = {}, {}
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
A = np.array([r["atr"] for r in rows], float)
k = len(days); ni = np.bincount(g, minlength=k).astype(float)
hbar = np.bincount(g, weights=h, minlength=k) / ni
abar = np.bincount(g, weights=A, minlength=k) / ni

say("# [c136c] ★ 最も重大な反証 — 「`hold` の日次 ICC は、自分の発火回数という標本設計の同語反復ではないか」")
say("")
say("**走る前に宣言した予想方向 = 負（＝私の所見が崩れる方）。**（憲章 1 条 10 / 補遺 C）")
say("")
say(f"N = {len(rows)} / 稼働日 k = {k}。日あたり決着本 n_i: 中央値 {np.median(ni):.0f}・範囲 {ni.min():.0f}..{ni.max():.0f}")
say("")

# ---- 1. 核心: n_i と日平均 hold の結合 ----
rp = float(np.corrcoef(ni, hbar)[0, 1])
rs = float(np.corrcoef(np.argsort(np.argsort(ni)), np.argsort(np.argsort(hbar)))[0, 1])
ra = float(np.corrcoef(ni, abar)[0, 1])
se = 1.0 / np.sqrt(max(k - 3, 1))
say("## 1. 反証の核心 — 検出器の発火回数 `n_i` と日平均 `hold` は結合しているか")
say("")
say(f"- `corr(n_i, 日平均 hold)` = **{rp:+.4f}**（Spearman **{rs:+.4f}**）／ SE ≈ {se:.3f} ⇒ MDE|r| ≈ {1.645*se:.2f}")
say(f"- `corr(n_i, 日平均 atr14)` = **{ra:+.4f}**（テンポ説が正しければ正のはず）")
RES["coupling"] = dict(k=k, corr_n_hold=round(rp, 6), spearman_n_hold=round(rs, 6),
                       corr_n_atr=round(ra, 6), mde=round(float(1.645 * se), 4),
                       ni_median=float(np.median(ni)), ni_min=float(ni.min()), ni_max=float(ni.max()))
say("")

# ---- 2. n_i を統制した hold の日次 ICC ----
say("## 2. `n_i` を取引単位で回帰して落としたあとの日次 ICC")
say("")
rows_n = ni[g]
say("| 量 | ICC | プラセボ 5%..95% | 帯の外 |")
say("|---|---|---|---|")
OUT = {}
def R1(y, *xs):
    X = np.column_stack([np.ones_like(y)] + [np.asarray(x, float) for x in xs])
    return y - X @ np.linalg.lstsq(X, y, rcond=None)[0]
cands = [("`hold` 生", h),
         ("`hold` − β·n_i", R1(h, rows_n)),
         ("`hold` − β·log(n_i)", R1(h, np.log(rows_n))),
         ("`hold` − β·(n_i, log atr14)", R1(h, rows_n, np.log(np.maximum(A, 1e-9))))]
for i, (nm, y) in enumerate(cands):
    ic = icc(y, g)[0]; lo, hi = band(y, g, B, SEED + 1100 + i)
    say(f"| {nm} | **{ic:+.4f}** | [{lo:+.4f}, {hi:+.4f}] | {'**yes**' if (ic > hi or ic < lo) else 'no'} |")
    OUT[nm] = dict(icc=round(float(ic), 6), lo=round(lo, 6), hi=round(hi, 6), outside=bool(ic > hi or ic < lo))
RES["ni_control"] = OUT
say("")

# ---- 3. n_i 一致プラセボ（結合を壊さない帰無） ----
say("## 3. ★ 結合を壊さない帰無 — `n_i` が近い日どうしでのみ取引を入れ替える")
say("")
say("C-A（全体シャッフル）は `n_i`↔`hold` の結合を壊すので、結合があるだけで「有意」に見える。")
say("そこで **`n_i` の順位が近い日（±8 日位）どうしでのみ**入れ替える帰無を作る。")
say("")
ordn = np.argsort(ni, kind="stable")          # n_i の小さい日から
rank_of_day = np.empty(k, int); rank_of_day[ordn] = np.arange(k)
rk = rank_of_day[g]                            # 各取引が属する日の n_i 順位
def perm_matched(y, half=8, b=600, seed=0):
    rng = np.random.default_rng(seed); N = len(y)
    o = np.argsort(rk, kind="stable"); rp_ = rk[o]
    out = np.empty(b)
    for t in range(b):
        yy = y[o].copy()
        for _ in range(N):
            i = rng.integers(N)
            lo = np.searchsorted(rp_, rp_[i] - half, side="left")
            hi = np.searchsorted(rp_, rp_[i] + half, side="right")
            if hi - lo < 2:
                continue
            j = lo + rng.integers(hi - lo)
            yy[i], yy[j] = yy[j], yy[i]
        inv = np.empty(N, int); inv[o] = np.arange(N)
        out[t] = icc(yy[inv], g)[0]
    return out
say("| 量 | ICC | n_i 一致帰無 5%..95% | 帯の外 |")
say("|---|---|---|---|")
MM = {}
for i, (nm, y) in enumerate((("`hold`", h), ("`R`", np.array([r["R"] for r in rows])))):
    pm = perm_matched(y, 8, 600, SEED + 1200 + i)
    lo, hi = float(np.nanpercentile(pm, 5)), float(np.nanpercentile(pm, 95))
    ic = icc(y, g)[0]
    say(f"| {nm} | **{ic:+.4f}** | [{lo:+.4f}, {hi:+.4f}] | {'**yes**' if (ic > hi or ic < lo) else 'no'} |")
    MM[nm] = dict(icc=round(float(ic), 6), lo=round(lo, 6), hi=round(hi, 6), outside=bool(ic > hi or ic < lo))
RES["matched_null"] = MM
say("")

# ---- 4. BUY 側の突出（c136b の事後所見）に多重検定の値札をつける ----
say("## 4. c136b の BUY 側突出に値札をつける（事後所見・Holm）")
say("")
say("c136b の side 別 ICC は事前固定で「印字する」とだけ書き、**閾値を書かなかった** ⇒ 事後所見。")
say("4 検定（BUY/SELL × R/hold）に Holm を当て、置換 p 値で見る。")
say("")
say("| 検定 | ICC | 置換 p（片側・上） | Holm 順位 | Holm 閾値 | 残るか |")
say("|---|---|---|---|---|---|")
tests = []
for s in ("BUY", "SELL"):
    sel = np.array([r["side"] == s for r in rows])
    u, gg = np.unique(g[sel], return_inverse=True)
    for mn, y in (("R", np.array([r["R"] for r in rows])[sel]), ("hold", h[sel])):
        ic = icc(y, gg)[0]
        rng = np.random.default_rng(SEED + 1300 + len(tests))
        nul = np.array([icc(rng.permutation(y), gg)[0] for _ in range(4000)])
        p = float((1 + (nul >= ic).sum()) / (1 + len(nul)))
        tests.append([f"{s}·{mn}", float(ic), p])
tests.sort(key=lambda t: t[2])
mtt = len(tests)
HM = {}
for i, t in enumerate(tests):
    thr = 0.05 / (mtt - i)
    keep = t[2] <= thr and all(tests[j][2] <= 0.05 / (mtt - j) for j in range(i))
    say(f"| {t[0]} | **{t[1]:+.4f}** | {t[2]:.4f} | {i+1} | {thr:.4f} | {'**yes**' if keep else 'no'} |")
    HM[t[0]] = dict(icc=round(t[1], 6), p=round(t[2], 6), holm_thr=round(thr, 6), survives=bool(keep))
RES["holm_side"] = HM
say("")
say(f"---\n経過 {time.time()-T0:.1f}s ／ 発注ゼロ・MT5 非接続・新規 scan ゼロ・台帳読取のみ・本番ファイル無改変。")

open(os.path.join(DATA, "c136c_tempo.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(RES, open(os.path.join(DATA, "c136c_tempo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n[written] data/c136c_tempo.md / .json", flush=True)
