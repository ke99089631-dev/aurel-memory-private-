# -*- coding: utf-8 -*-
"""
[rf117c 反証レーン] 2026-12-17 — 自分の最強の破壊（「2020 の断層ではなく単調トレンド」）を自分で壊しに行く
C1 トレンド vs ステップの頑健性: 2026 スタブ除外・無加重・obs/N1 版・ブレーク点を全年で走査
C2 年別の不足が「年」ではなく「活動量（有効手/セッション・flat 率）」で説明されるか
C3 年ラベル置換によるプラセボ（トレンドの見かけがどれだけ偶然で出るか）
読取専用・発注ゼロ・MT5 非接続・R 不使用。出力: data/rf117c_result.md / .json
"""
import os, json, time, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
rng = np.random.default_rng(1170217)
GAP = 12; T_SPLIT = 1577836800; N = 128

def sa_records(n):
    k = np.arange(1, n + 1, dtype=float)
    lp = (np.vectorize(math.lgamma)(2*k+1) - 2*np.vectorize(math.lgamma)(k+1) - 2*k*math.log(2.0))
    return float(np.exp(lp).sum())
def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)
z = np.load(os.path.join(MAC, "XAU_m5_close.npz"))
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
X = d[sel].reshape(W, N); T = td[sel].reshape(W, N)
t0w = T[:, 0]
yr = np.array([time.gmtime(int(t))[0] for t in t0w])
r = rec_count(X).astype(float)
acc = np.zeros(W)
B = 120
for b in range(B):
    P = rng.random(X.shape).argsort(axis=1)
    acc += rec_count(np.take_along_axis(X, P, axis=1))
n2 = acc / B
say(f"# [rf117c] 自分の最強の破壊を自分で壊す — {time.strftime('%Y-%m-%d %H:%M')}")
say(f"XAU n={N} / W={W:,} / 帰無 N2 は B={B} 回。")
say("")

ys = sorted(set(yr.tolist()))
tab = {}
for y in ys:
    m = yr == y
    if m.sum() < 20: continue
    tab[y] = dict(W=int(m.sum()), obs=float(r[m].mean()), n2=float(n2[m].mean()),
                  ratio=float(r[m].mean()/n2[m].mean()),
                  flat=float(zero[(td >= time.mktime((y,1,1,0,0,0,0,1,0)))].mean()) if False else 0.0)
# 年別の活動量（有効手/セッション中央値）と flat 率
first_t = np.full(len(cnt), -1, dtype=np.int64)
uq, pp = np.unique(g, return_index=True); first_t[uq] = td[idx[pp]]
syr = np.array([time.gmtime(int(t))[0] if t > 0 else -1 for t in first_t])
YB = np.array([int(time.mktime((y, 1, 1, 0, 0, 0, 0, 1, 0))) for y in range(2008, 2030)])
YB = np.array([int(__import__("calendar").timegm((y, 1, 1, 0, 0, 0))) for y in range(2008, 2030)])
dyr = 2008 + np.searchsorted(YB, td, side="right") - 1
for y in tab:
    sm = syr == y
    tab[y]["moves_per_sess"] = float(np.median(cnt[sm])) if sm.sum() else float("nan")
    dm = dyr == y
    tab[y]["flat"] = float(zero[dm].mean())
    tab[y]["abs_med"] = float(np.median(np.abs(d[dm & ~zero])))

say("## C1 — トレンド vs 2020 ステップ: 頑健性")
say("")
say("| 年 | W | obs/N2 | 有効手/セッション(中央) | flat 率 | 中央 |Δlog| |")
say("|---|---|---|---|---|---|")
for y in sorted(tab):
    t_ = tab[y]
    say(f"| {y} | {t_['W']:,} | **{t_['ratio']:.4f}** | {t_['moves_per_sess']:.0f} | {t_['flat']:.4f} | "
        f"{t_['abs_med']*1e4:.2f} bp |")
R["year_tab"] = {str(k): v for k, v in tab.items()}
say("")

def fit(xs, vs, ws, kind, cut=2020):
    xs = np.asarray(xs, float); vs = np.asarray(vs, float); ws = np.asarray(ws, float)
    A = (np.vstack([np.ones_like(xs), xs - xs.mean()]).T if kind == "trend"
         else np.vstack([np.ones_like(xs), (xs >= cut).astype(float)]).T)
    cf = np.linalg.lstsq(A * np.sqrt(ws)[:, None], vs * np.sqrt(ws), rcond=None)[0]
    return float((((vs - A @ cf) ** 2) * ws).sum()), cf

say("| 設定 | トレンド残差 | ステップ残差(2020) | 勝者 | 最良ブレーク点 | その残差 |")
say("|---|---|---|---|---|---|")
C1 = {}
variants = [
    ("全年・加重 (rf117a と同じ)", sorted(tab), "ratio", True),
    ("2026 スタブ除外・加重", [y for y in sorted(tab) if y != 2026], "ratio", True),
    ("全年・無加重", sorted(tab), "ratio", False),
    ("2026 除外・無加重", [y for y in sorted(tab) if y != 2026], "ratio", False),
]
for lab, yy, key, wgt in variants:
    xs = list(yy); vs = [tab[y][key] for y in yy]
    ws = [tab[y]["W"] for y in yy] if wgt else [1.0]*len(yy)
    rt, cft = fit(xs, vs, ws, "trend")
    rsq, cfs = fit(xs, vs, ws, "step", 2020)
    best = min(((fit(xs, vs, ws, "step", c)[0], c) for c in range(min(xs)+2, max(xs)-1)))
    C1[lab] = dict(trend=rt, step2020=rsq, slope=float(cft[1]), step=float(cfs[1]),
                   best_cut=int(best[1]), best_res=float(best[0]))
    say(f"| {lab} | {rt:.5f} | {rsq:.5f} | **{'トレンド' if rt < rsq else 'ステップ'}** | "
        f"{best[1]} | {best[0]:.5f} |")
R["C1"] = C1
say("")

say("## C2 — 年別の不足は「年」ではなく「活動量」で説明されるか")
say("")
yy = sorted(tab)
v = np.array([tab[y]["ratio"] for y in yy]); xw = np.array([tab[y]["W"] for y in yy], float)
mv = np.array([tab[y]["moves_per_sess"] for y in yy]); fl = np.array([tab[y]["flat"] for y in yy])
ab = np.array([tab[y]["abs_med"] for y in yy]); yrn = np.array(yy, float)
def wcorr(a, b, w):
    am = np.average(a, weights=w); bm = np.average(b, weights=w)
    return float((w*(a-am)*(b-bm)).sum() / math.sqrt((w*(a-am)**2).sum() * (w*(b-bm)**2).sum()))
say("| 共変量 | obs/N2 との加重相関 | 年との加重相関 |")
say("|---|---|---|")
for nm, arr in [("有効手/セッション", mv), ("flat 率", fl), ("中央 |Δlog|", ab), ("年", yrn)]:
    say(f"| {nm} | {wcorr(v, arr, xw):+.4f} | {wcorr(yrn, arr, xw):+.4f} |")
    R.setdefault("C2", {})[nm] = dict(with_ratio=wcorr(v, arr, xw), with_year=wcorr(yrn, arr, xw))
# 年を入れた後で活動量に残る説明力（偏回帰）
A = np.vstack([np.ones_like(yrn), yrn - yrn.mean()]).T
res_v = v - A @ np.linalg.lstsq(A*np.sqrt(xw)[:,None], v*np.sqrt(xw), rcond=None)[0]
for nm, arr in [("有効手/セッション", mv), ("中央 |Δlog|", ab)]:
    res_a = arr - A @ np.linalg.lstsq(A*np.sqrt(xw)[:,None], arr*np.sqrt(xw), rcond=None)[0]
    say(f"- 年を除去した後の偏相関（{nm}）= **{wcorr(res_v, res_a, xw):+.4f}**")
    R.setdefault("C2_partial", {})[nm] = wcorr(res_v, res_a, xw)
say("")

say("## C3 — プラセボ: 年ラベルを置換したとき「トレンドがステップに勝つ」のはどれくらい偶然で起きるか")
say("")
xs = np.array(sorted(tab), float); vs = np.array([tab[y]["ratio"] for y in sorted(tab)])
ws = np.array([tab[y]["W"] for y in sorted(tab)], float)
rt0, _ = fit(xs, vs, ws, "trend"); rs0, _ = fit(xs, vs, ws, "step", 2020)
obs_stat = rs0 - rt0
cnt_ = 0; NP = 20000
for b in range(NP):
    p = rng.permutation(len(xs))
    a_, _ = fit(xs, vs[p], ws[p], "trend"); b_, _ = fit(xs, vs[p], ws[p], "step", 2020)
    cnt_ += (b_ - a_) >= obs_stat
say(f"- 観測の「ステップ残差 − トレンド残差」= **{obs_stat:+.5f}**（正 ＝ トレンド優位）")
say(f"- 年ラベル置換 {NP:,} 本で同等以上になった割合 = **{cnt_/NP:.4f}**")
R["C3"] = dict(stat=float(obs_stat), p=float(cnt_/NP))
say("")
say(f"---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存キャッシュの読みのみ・R 不使用。")
open(os.path.join(DATA, "rf117c_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(R, open(os.path.join(DATA, "rf117c_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
