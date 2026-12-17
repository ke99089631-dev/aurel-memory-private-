# -*- coding: utf-8 -*-
"""
[rf118 反証レーン] 2026-12-17 — A8/A10
A8 = 副標的（c118 §1-3「金と指数で符号反転」の指数側）を位置 p で統制（c118 §5 第 3 の返済）
A10 =【追加・事前固定外】窓内の |Δ| 分散／クラスタリングで統制
      c118c C2 は「最大 bar への集中度 c = max/Σ」だけを統制した。
      「中央値が低いが散らばりが大きい窓」（= T1 に偏りうる）は統制されていない。
      cv = std|Δ|/mean|Δ| は**スケール免疫**なのでボラ水準の交絡にならない。
読みのみ / 新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用。
出力: data/rf118c_result.md / .json
"""
import os, json, time, math, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(11180217)
GAP = 12; T_SPLIT = 1577836800; B = 120

def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)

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

def n2_mean(X, b=B):
    acc = np.zeros(X.shape[0])
    for _ in range(b):
        P = rng.random(X.shape).argsort(axis=1)
        acc += rec_count(np.take_along_axis(X, P, axis=1))
    return acc / b

def ratio(r, n2, m):
    if m.sum() == 0: return float("nan")
    return float(r[m].mean() / n2[m].mean())

def tert(x, m=None):
    if m is None: m = np.ones(len(x), bool)
    qq = np.quantile(x[m], [1/3, 2/3])
    out = np.full(len(x), -1)
    out[m] = np.searchsorted(qq, x[m], side="right")
    return out

YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])

say(f"# [rf118c] 位置統制（指数側）と窓内分散統制 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("A1/A3/A4/A5/A7 は標的を壊せなかった。残る 2 本: **A8**（副標的 = 指数側の符号反転）と "
    "**A10**（c118c が統制していない窓内 |Δ| 分散）。")
say("")

S = {}
for sym in ["XAU", "US500", "US100"]:
    X, T = build(sym, 128)
    r = rec_count(X).astype(float); n2 = n2_mean(X)
    aX = np.abs(X)
    v = np.median(aX, axis=1)
    p = np.argmax(aX, axis=1) / 128.0                        # 最大 bar の位置
    cv = aX.std(axis=1) / np.maximum(aX.mean(axis=1), 1e-18)  # 窓内分散（スケール免疫）
    conc = aX.max(axis=1) / np.maximum(aX.sum(axis=1), 1e-18) # c118c の集中度（再現）
    am = aX - aX.mean(axis=1, keepdims=True)
    ac1 = ((am[:, :-1] * am[:, 1:]).sum(axis=1) /
           np.maximum((am**2).sum(axis=1), 1e-30))            # |Δ| の lag-1 自己相関
    oos = T[:, 0] >= T_SPLIT
    S[sym] = dict(r=r, n2=n2, v=v, p=p, cv=cv, conc=conc, ac1=ac1, oos=oos,
                  b=np.searchsorted(np.quantile(v, [1/3, 2/3]), v, side="right"), W=len(r))
    say(f"- {sym}: W = {len(r):,} / 無条件勾配 IS "
        f"{ratio(r,n2,(~oos)&(S[sym]['b']==0))-ratio(r,n2,(~oos)&(S[sym]['b']==2)):+.4f} / OOS "
        f"{ratio(r,n2,oos&(S[sym]['b']==0))-ratio(r,n2,oos&(S[sym]['b']==2)):+.4f}")
say("")

def grad_in(d, m):
    b = d["b"]
    return ratio(d["r"], d["n2"], m & (b == 0)) - ratio(d["r"], d["n2"], m & (b == 2))

# ================================================================= A8: 位置統制
say("## 1. A8 — 位置 `p = argmax|Δ|/n` の四分位で統制して符号反転を再測")
say("")
say("c118 §5 第 3 の自己申告: 「US100 の位置効果は IS で **−0.3174** と巨大なので、"
    "指数の負の勾配は相当部分が位置効果で生成され得る。C4 は集中度は揃えたが**位置は揃えていない**」。")
say("")
OUT["A8"] = {}
for sym in ["XAU", "US500", "US100"]:
    d = S[sym]; pq = np.quantile(d["p"], [0.25, 0.5, 0.75])
    pb = np.searchsorted(pq, d["p"], side="right")
    say(f"### {sym}")
    say("")
    say("| 位置四分位 | W | 中央 p | 勾配(IS) | 勾配(OOS) | obs/N2 |")
    say("|---|---|---|---|---|---|")
    rows = []; gsI = []; wsI = []; gsO = []; wsO = []
    for k in range(4):
        m = pb == k
        gI = grad_in(d, m & ~d["oos"]); gO = grad_in(d, m & d["oos"])
        w1I = int((m & ~d["oos"] & (d["b"] == 0)).sum()); w3I = int((m & ~d["oos"] & (d["b"] == 2)).sum())
        w1O = int((m & d["oos"] & (d["b"] == 0)).sum()); w3O = int((m & d["oos"] & (d["b"] == 2)).sum())
        rows.append(dict(k=k, W=int(m.sum()), med_p=float(np.median(d["p"][m])), gI=gI, gO=gO,
                         W1_IS=w1I, W3_IS=w3I, W1_OOS=w1O, W3_OOS=w3O))
        if min(w1I, w3I) >= 50 and np.isfinite(gI): gsI.append(gI); wsI.append(w1I + w3I)
        if min(w1O, w3O) >= 50 and np.isfinite(gO): gsO.append(gO); wsO.append(w1O + w3O)
        say(f"| Q{k+1} | {int(m.sum()):,} | {np.median(d['p'][m]):.3f} | {gI:+.4f} | {gO:+.4f} | "
            f"{ratio(d['r'], d['n2'], m):.4f} |")
    wI = float(np.average(gsI, weights=wsI)) if gsI else float("nan")
    wO = float(np.average(gsO, weights=wsO)) if gsO else float("nan")
    uI = grad_in(d, ~d["oos"]); uO = grad_in(d, d["oos"])
    say("")
    say(f"**位置統制後 W 重み付き勾配: IS {wI:+.4f}（無条件 {uI:+.4f} / 残存 {wI/uI*100:.1f}%）"
        f" / OOS {wO:+.4f}（無条件 {uO:+.4f} / 残存 {wO/uO*100:.1f}%）**")
    say("")
    OUT["A8"][sym] = dict(rows=rows, wavg_IS=wI, wavg_OOS=wO, uncond_IS=uI, uncond_OOS=uO,
                          retained_IS=wI/uI if uI else float("nan"),
                          retained_OOS=wO/uO if uO else float("nan"))
idx_break = all(abs(OUT["A8"][s]["retained_IS"]) <= 0.50 for s in ["US500", "US100"])
say(f"**(A8-BREAK)（指数側の負勾配が位置統制で 50% 以下） = "
    f"{'FIRED ⇒ 「符号反転」の指数側は BROKEN' if idx_break else 'not fired'}**")
say("")
OUT["A8_break"] = bool(idx_break)

# ================================================================= A10: 窓内分散統制
say("## 2. A10【事前固定外・追加】— 窓内 |Δ| 分散 `cv` で統制")
say("")
d = S["XAU"]
say(f"- `corr(log v, cv)` 全窓 = **{np.corrcoef(np.log(d['v']), d['cv'])[0,1]:+.4f}** "
    f"/ `corr(log v, conc)` = {np.corrcoef(np.log(d['v']), d['conc'])[0,1]:+.4f} "
    f"/ `corr(log v, ac1)` = {np.corrcoef(np.log(d['v']), d['ac1'])[0,1]:+.4f}")
say("")
say("| ボラ三分位 | 中央 cv | 中央 conc | 中央 ac1 |")
say("|---|---|---|---|")
for i in range(3):
    m = d["b"] == i
    say(f"| T{i+1} | {np.median(d['cv'][m]):.4f} | {np.median(d['conc'][m]):.4f} | "
        f"{np.median(d['ac1'][m]):+.4f} |")
say("")
OUT["A10"] = {}
for nm, key in [("cv（窓内分散）", "cv"), ("conc（c118c 再現）", "conc"), ("ac1（|Δ| 自己相関）", "ac1")]:
    xb = tert(d[key])
    say(f"### {nm} 三分位の内側でボラ勾配")
    say("")
    say("| 層 | W(IS) | W(OOS) | 勾配(IS) | 勾配(OOS) |")
    say("|---|---|---|---|---|")
    gsI = []; wsI = []; gsO = []; wsO = []
    rows = []
    for k in range(3):
        m = xb == k
        gI = grad_in(d, m & ~d["oos"]); gO = grad_in(d, m & d["oos"])
        w1I = int((m & ~d["oos"] & (d["b"] == 0)).sum()); w3I = int((m & ~d["oos"] & (d["b"] == 2)).sum())
        w1O = int((m & d["oos"] & (d["b"] == 0)).sum()); w3O = int((m & d["oos"] & (d["b"] == 2)).sum())
        rows.append(dict(k=k, gI=gI, gO=gO, W1_IS=w1I, W3_IS=w3I, W1_OOS=w1O, W3_OOS=w3O))
        if min(w1I, w3I) >= 50 and np.isfinite(gI): gsI.append(gI); wsI.append(w1I + w3I)
        if min(w1O, w3O) >= 50 and np.isfinite(gO): gsO.append(gO); wsO.append(w1O + w3O)
        say(f"| L{k+1} | {w1I+w3I:,} | {w1O+w3O:,} | {gI:+.4f} | {gO:+.4f} |")
    wI = float(np.average(gsI, weights=wsI)) if gsI else float("nan")
    wO = float(np.average(gsO, weights=wsO)) if gsO else float("nan")
    uI = grad_in(d, ~d["oos"]); uO = grad_in(d, d["oos"])
    say("")
    say(f"**統制後: IS {wI:+.4f}（残存 {wI/uI*100:.1f}%・正の層 {sum(1 for x in gsI if x>0)}/{len(gsI)}）"
        f" / OOS {wO:+.4f}（残存 {wO/uO*100:.1f}%・正の層 {sum(1 for x in gsO if x>0)}/{len(gsO)}）**")
    say("")
    OUT["A10"][key] = dict(rows=rows, wavg_IS=wI, wavg_OOS=wO,
                           retained_IS=wI/uI if uI else float("nan"),
                           retained_OOS=wO/uO if uO else float("nan"),
                           pos_IS=sum(1 for x in gsI if x > 0), n_IS=len(gsI),
                           pos_OOS=sum(1 for x in gsO if x > 0), n_OOS=len(gsO))

# 二元: cv x 位置 を同時に揃える（最も厳しい統制）
say("### 最も厳しい統制: `cv` 三分位 × 位置四分位（12 セル）を同時に揃える")
say("")
pq = np.quantile(d["p"], [0.25, 0.5, 0.75]); pb = np.searchsorted(pq, d["p"], side="right")
cvb = tert(d["cv"])
for era, em in [("IS", ~d["oos"]), ("OOS", d["oos"])]:
    gs = []; ws = []; neg = 0
    for a in range(3):
        for c_ in range(4):
            m = (cvb == a) & (pb == c_) & em
            w1 = int((m & (d["b"] == 0)).sum()); w3 = int((m & (d["b"] == 2)).sum())
            if min(w1, w3) < 50: continue
            gg = grad_in(d, m)
            if not np.isfinite(gg): continue
            gs.append(gg); ws.append(w1 + w3)
            if gg <= 0: neg += 1
    wavg = float(np.average(gs, weights=ws)) if gs else float("nan")
    u = grad_in(d, em)
    say(f"- **{era}**: 支持セル {len(gs)}/12 ・ W 重み付き勾配 **{wavg:+.4f}**"
        f"（無条件 {u:+.4f} / 残存 {wavg/u*100:.1f}%）・負のセル {neg}/{len(gs)}")
    OUT["A10"][f"cv_x_pos_{era}"] = dict(n_cells=len(gs), wavg=wavg, uncond=u,
                                         retained=wavg/u if u else float("nan"), n_neg=neg)
say("")

say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用・書込は AUREL_RESEARCH 配下のみ。")
open(os.path.join(DATA, "rf118c_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf118c_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf118c_result.md")
