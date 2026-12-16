# -*- coding: utf-8 -*-
"""
[rf117d 反証レーン] 2026-12-17 — c117 のセッション規則の穴を突く
穴: セッション境界は「Δ==0 が 12 本以上連続」でしか切られない。**ts 格子の欠損（bar 自体が無い）は検出されない。**
    欠損があると (a) セッションが巨大化し (b) 窓の中に週末/休日をまたぐ 1 本の増分が混入する。
検定: 窓内の「隣接する有効手どうしの最大時間跳び」が 1 時間（= 12 bar = セッション規則の閾値）を超える窓を除外
      しても金の記録不足が残るか。年別に。
読取専用・発注ゼロ・MT5 非接続・R 不使用。出力: data/rf117d_result.md / .json
"""
import os, json, time, math, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}; rng = np.random.default_rng(1170317)
GAP = 12; T_SPLIT = 1577836800; N = 128

def sa_records(n):
    k = np.arange(1, n+1, dtype=float)
    lp = (np.vectorize(math.lgamma)(2*k+1) - 2*np.vectorize(math.lgamma)(k+1) - 2*k*math.log(2.0))
    return float(np.exp(lp).sum())
TH = sa_records(N)
def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)
def shuf(X, B=120):
    acc = np.zeros(len(X))
    for b in range(B):
        P = rng.random(X.shape).argsort(axis=1)
        acc += rec_count(np.take_along_axis(X, P, axis=1))
    return acc / B

say(f"# [rf117d] セッション規則の穴（flat は見るが欠損 bar を見ない） — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
OUT = {}
for ASSET in ["XAU", "US500", "US100"]:
    z = np.load(os.path.join(MAC, f"{ASSET}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    dt = np.diff(ts)                       # 各増分が張る実時間（= 300 なら隙間なし）
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1]+1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    keep = (np.arange(len(idx)) - first) < (cnt[g] // N) * N
    sel = idx[keep]; W = len(sel) // N
    X = d[sel].reshape(W, N); TT = td[sel].reshape(W, N); t0w = TT[:, 0]
    # 窓内の最大時間跳び（隣接する有効手の時刻差）。圧縮で最大 12 bar(=3600s) までは正当。
    jump = np.diff(TT, axis=1).max(axis=1)
    YB = np.array([calendar.timegm((y,1,1,0,0,0)) for y in range(2008, 2030)])
    yr = 2008 + np.searchsorted(YB, t0w, side="right") - 1
    r = rec_count(X).astype(float); n2 = shuf(X)
    # 欠損 bar の監査
    miss = float((dt > 300).mean()); miss_is = float((dt[td < T_SPLIT] > 300).mean())
    miss_os = float((dt[td >= T_SPLIT] > 300).mean())
    clean = jump <= 3600
    o = dict(W=W, miss=miss, miss_is=miss_is, miss_os=miss_os, clean=float(clean.mean()))
    for era, mk in [("IS", t0w < T_SPLIT), ("OOS", t0w >= T_SPLIT)]:
        o[f"all|{era}"] = float(r[mk].mean()/n2[mk].mean())
        m2 = mk & clean
        o[f"clean|{era}"] = float(r[m2].mean()/n2[m2].mean()) if m2.sum() >= 30 else float("nan")
        o[f"cleanW|{era}"] = int(m2.sum())
        m3 = mk & ~clean
        o[f"dirty|{era}"] = float(r[m3].mean()/n2[m3].mean()) if m3.sum() >= 30 else float("nan")
        o[f"dirtyW|{era}"] = int(m3.sum())
    OUT[ASSET] = o
    if ASSET == "XAU":
        XSAVE = dict(yr=yr, r=r, n2=n2, clean=clean, t0w=t0w, cnt=cnt, g=g, grp=grp, td=td,
                     idx=idx, jump=jump, dt=dt, ts=ts)

say("## D1 — 欠損 bar の監査（`ts` の差が 300 秒を超える割合）と、窓内に 1 時間超の跳びを含む割合")
say("")
say("| 資産 | 欠損率 全体 | IS | OOS | 窓 W | **跳び ≤1h の窓（clean）率** |")
say("|---|---|---|---|---|---|")
for a, o in OUT.items():
    say(f"| {a} | {o['miss']:.4f} | {o['miss_is']:.4f} | {o['miss_os']:.4f} | {o['W']:,} | {o['clean']:.4f} |")
say("")
say("## D2 — clean 窓（欠損跨ぎなし）だけで記録不足は残るか（obs/N2）")
say("")
say("| 資産 | 時代 | 全窓 obs/N2 | clean 窓 W | **clean obs/N2** | dirty 窓 W | dirty obs/N2 |")
say("|---|---|---|---|---|---|---|")
for a, o in OUT.items():
    for era in ["IS", "OOS"]:
        say(f"| {a} | {era} | {o[f'all|{era}']:.4f} | {o[f'cleanW|{era}']:,} | **{o[f'clean|{era}']:.4f}** | "
            f"{o[f'dirtyW|{era}']:,} | {o[f'dirty|{era}']:.4f} |")
R["D"] = OUT
say("")
say("## D3 — XAU 年別: セッション数・最大セッション長・clean 率・clean obs/N2")
say("")
S = XSAVE
first_t = np.full(len(S["cnt"]), -1, dtype=np.int64)
uq, pp = np.unique(S["g"], return_index=True); first_t[uq] = S["td"][S["idx"][pp]]
YB = np.array([calendar.timegm((y,1,1,0,0,0)) for y in range(2008, 2030)])
syr = np.where(first_t > 0, 2008 + np.searchsorted(YB, first_t, side="right") - 1, -1)
say("| 年 | セッション数 | 有効手/セッション 中央 | 最大 | 窓 W | clean 率 | 全 obs/N2 | **clean obs/N2** |")
say("|---|---|---|---|---|---|---|---|")
YRT = {}
for y in range(2010, 2027):
    sm = syr == y; m = S["yr"] == y
    if m.sum() < 20: continue
    mc = m & S["clean"]
    a_ = S["r"][m].mean()/S["n2"][m].mean()
    c_ = (S["r"][mc].mean()/S["n2"][mc].mean()) if mc.sum() >= 30 else float("nan")
    YRT[str(y)] = dict(sess=int(sm.sum()), med=float(np.median(S["cnt"][sm])) if sm.sum() else float("nan"),
                       mx=int(S["cnt"][sm].max()) if sm.sum() else -1, W=int(m.sum()),
                       clean=float(mc.sum()/m.sum()), all=float(a_), cleanr=float(c_))
    t_ = YRT[str(y)]
    say(f"| {y} | {t_['sess']:,} | {t_['med']:.0f} | {t_['mx']:,} | {t_['W']:,} | {t_['clean']:.3f} | "
        f"{a_:.4f} | **{c_:.4f}** |")
R["year_clean"] = YRT
say("")
# clean 窓だけでのトレンド vs ステップ
yy = [int(k) for k in YRT if YRT[k]["cleanr"] == YRT[k]["cleanr"]]
xs = np.array(yy, float); vs = np.array([YRT[str(y)]["cleanr"] for y in yy])
ws = np.array([YRT[str(y)]["W"]*YRT[str(y)]["clean"] for y in yy], float)
def fit(xs, vs, ws, kind, cut=2020):
    A = (np.vstack([np.ones_like(xs), xs-xs.mean()]).T if kind == "trend"
         else np.vstack([np.ones_like(xs), (xs >= cut).astype(float)]).T)
    cf = np.linalg.lstsq(A*np.sqrt(ws)[:, None], vs*np.sqrt(ws), rcond=None)[0]
    return float((((vs - A@cf)**2)*ws).sum()), cf
rt, cft = fit(xs, vs, ws, "trend"); rs2, cfs = fit(xs, vs, ws, "step", 2020)
best = min(((fit(xs, vs, ws, "step", c)[0], c) for c in range(2012, 2025)))
say(f"- **clean 窓だけ**のトレンド残差 {rt:.5f}（傾き {cft[1]:+.5f}/年） vs 2020 ステップ {rs2:.5f}"
    f"（段差 {cfs[1]:+.4f}） ⇒ 勝者 **{'トレンド' if rt < rs2 else 'ステップ'}** / 最良ブレーク点 {best[1]}")
R["clean_trend"] = dict(trend=rt, step=rs2, slope=float(cft[1]), stepsize=float(cfs[1]), best=int(best[1]))
say("")
say(f"---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存キャッシュの読みのみ・R 不使用。")
open(os.path.join(DATA, "rf117d_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(R, open(os.path.join(DATA, "rf117d_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
