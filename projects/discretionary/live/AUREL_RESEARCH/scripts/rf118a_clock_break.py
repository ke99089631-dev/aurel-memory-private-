# -*- coding: utf-8 -*-
"""
[rf118 反証レーン] 2026-12-17 — 標的 = c118 §9 生存主張「金の記録不足は窓ボラとともに深まる」
事前固定 = data/rf118_prereg.md（本スクリプトより先に保存済み）
A1 = 時刻帯統制（c118 自身の★最重大反証 / H118-A）/ A2 = 交絡の直接測定 / A6 = Holm(24)
既存キャッシュ data/macro/*_m5_close.npz の読みのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用。
出力: data/rf118a_clock_result.md / .json
"""
import os, json, time, math, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(11180217)          # c118 とは別種（独立 MC 抽選が追加検算になる）
GAP = 12; T_SPLIT = 1577836800; B = 120

def sa_records(n):
    k = np.arange(1, n + 1, dtype=float)
    lp = (np.vectorize(math.lgamma)(2*k+1) - 2*np.vectorize(math.lgamma)(k+1) - 2*k*math.log(2.0))
    return float(np.exp(lp).sum())

def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)

def build(sym, N):
    """c118 の build() を 1 bit も変えずに再実装し、セッション id と slot を追加で返す"""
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
    X = d[sel].reshape(W, N); T = td[sel].reshape(W, N)
    sess = g[keep].reshape(W, N)[:, 0]
    slot = (pos[keep] // N).reshape(W, N)[:, 0]
    nslot = cnt[g[keep].reshape(W, N)[:, 0]] // N          # そのセッションの総 slot 数
    return X, T, sess, slot, nslot

def n2_mean(X, b=B):
    acc = np.zeros(X.shape[0])
    for _ in range(b):
        P = rng.random(X.shape).argsort(axis=1)
        acc += rec_count(np.take_along_axis(X, P, axis=1))
    return acc / b

def ratio(r, n2, m):
    if m.sum() == 0: return float("nan")
    return float(r[m].mean() / n2[m].mean())

def grad(r, n2, b, m):
    """T1 - T3 の勾配（マスク m の内側）"""
    return ratio(r, n2, m & (b == 0)) - ratio(r, n2, m & (b == 2))

YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])

say(f"# [rf118a] 時刻帯統制で c118 のボラ勾配は生き残るか — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定 = `data/rf118_prereg.md`。標的 = c118 §9「金の記録不足は窓ボラとともに深まる」"
    "（勾配 IS +0.0516 / OOS +0.1104）。攻撃 A1/A2/A6。")
say("")

# ================================================================= 複製ゲート
X, T, sess, slot, nslot = build("XAU", 128)
r = rec_count(X).astype(float); n2 = n2_mean(X)
v = np.median(np.abs(X), axis=1)
t0w = T[:, 0]
yr = 2008 + np.searchsorted(YB, t0w, side="right") - 1
oos = t0w >= T_SPLIT
uh = ((t0w // 3600) % 24).astype(int)
span = (T[:, -1] - T[:, 0]) / 300.0 + 1.0
Wn = len(r)

q = np.quantile(v, np.linspace(0, 1, 4)[1:-1])
b = np.searchsorted(q, v, side="right")

g1 = (Wn == 8500)
exp = {2013: 0.7759, 2021: 0.9879, 2023: 1.0011, 2026: 0.8677}
yrep = {y: ratio(r, n2, yr == y) for y in exp}
g2 = all(abs(yrep[y] - exp[y]) < 0.006 for y in exp)
gi = grad(r, n2, b, ~oos); go = grad(r, n2, b, oos)
g3 = (abs(gi - 0.0516) < 0.010) and (abs(go - 0.1104) < 0.010)
sa128 = sa_records(128)

say("## 0. 複製ゲート (G1)(G2)(G3)")
say("")
say(f"- **(G1)** W = **{Wn:,}**（期待 8,500） → {'PASS' if g1 else 'FAIL'}")
say(f"- **(G2)** 年別 obs/N2: " + " / ".join(f"{y} {yrep[y]:.4f}(期待 {exp[y]:.4f})" for y in exp)
    + f" → {'PASS' if g2 else 'FAIL'}")
say(f"- **(G3)** 無条件勾配 IS **{gi:+.4f}**（期待 +0.0516）/ OOS **{go:+.4f}**（期待 +0.1104）"
    f" → {'PASS' if g3 else 'FAIL'}")
say(f"- 解析 `<R_128>` = {sa128:.4f} / 三分位境界 = {q[0]*1e4:.3f}bp, {q[1]*1e4:.3f}bp")
say("")
OUT["gate"] = dict(W=int(Wn), year_rep={str(k): val for k, val in yrep.items()},
                   grad_IS=gi, grad_OOS=go, G1=bool(g1), G2=bool(g2), G3=bool(g3), sa128=sa128)
if not (g1 and g2 and g3):
    say("**ゲート FAIL ⇒ 事前固定 §1 により以降の数字は報告しない。**")
    open(os.path.join(DATA, "rf118a_clock_result.md"), "w", encoding="utf-8").write("\n".join(L))
    json.dump(OUT, open(os.path.join(DATA, "rf118a_clock_result.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1, default=float)
    raise SystemExit(0)
say(f"**ゲート 3/3 PASS**（c118 とは別種の乱数で N2 を引き直して一致 ＝ 追加検算）。")
say("")

# ================================================================= 窓の実時間構造（A1 の前提の確認）
say("## 1. 窓は実時間で何を覆っているか（A1 の前提）")
say("")
say(f"- 窓 1 本が覆う実時間 bar 数: 中央値 **{np.median(span):.1f}**（= {np.median(span)*5/60:.1f} 時間）")
say(f"- 1 セッションあたり slot 数の分布: " +
    ", ".join(f"{k}→{int((nslot == k).sum()):,}窓" for k in sorted(set(nslot.tolist()))[:8]))
say(f"- セッション数 = {len(set(sess.tolist())):,} / slot=0 の窓 {int((slot == 0).sum()):,} / "
    f"slot=1 {int((slot == 1).sum()):,} / slot>=2 {int((slot >= 2).sum()):,}")
say("")
say("| slot | W | 中央開始UTC時 | 中央\\|Δlog\\| | obs/N2 |")
say("|---|---|---|---|---|")
for s in range(0, 3):
    m = (slot == s) if s < 2 else (slot >= 2)
    if m.sum() == 0: continue
    say(f"| {s if s < 2 else '>=2'} | {int(m.sum()):,} | {np.median(uh[m]):.0f} | "
        f"{np.median(v[m])*1e4:.2f}bp | {ratio(r, n2, m):.4f} |")
say("")
OUT["structure"] = dict(span_med=float(np.median(span)), n_sess=len(set(sess.tolist())),
                        slot_counts={str(s): int((slot == s).sum()) for s in sorted(set(slot.tolist()))[:10]},
                        nslot_counts={str(k): int((nslot == k).sum()) for k in sorted(set(nslot.tolist()))[:10]})

# ================================================================= A2: 交絡の直接測定
say("## 2. A2 — ボラ三分位は開始時刻の別名か（分割表・Cramér's V）")
say("")
ct = np.zeros((24, 3))
for h in range(24):
    for i in range(3):
        ct[h, i] = ((uh == h) & (b == i)).sum()
n = ct.sum(); rowm = ct.sum(1, keepdims=True); colm = ct.sum(0, keepdims=True)
expct = rowm @ colm / n
chi2 = float(((ct - expct)**2 / np.maximum(expct, 1e-9)).sum())
cv = float(np.sqrt(chi2 / (n * min(ct.shape[0]-1, ct.shape[1]-1))))
# T1 が上位何時間に集中するか
t1_by_h = ct[:, 0]; order = np.argsort(-t1_by_h)
top6 = float(t1_by_h[order[:6]].sum() / max(t1_by_h.sum(), 1))
t3_by_h = ct[:, 2]; order3 = np.argsort(-t3_by_h)
top6_3 = float(t3_by_h[order3[:6]].sum() / max(t3_by_h.sum(), 1))
say(f"- **Cramér's V(開始UTC時 × ボラ三分位) = {cv:.4f}** (chi2 = {chi2:,.0f}, df = 46)")
say(f"- **T1 窓の {top6*100:.1f}%** が上位 6 時間（{sorted(order[:6].tolist())}）に入る")
say(f"- **T3 窓の {top6_3*100:.1f}%** が上位 6 時間（{sorted(order3[:6].tolist())}）に入る")
say("")
say("| 開始UTC時 | W | T1 | T2 | T3 | T1比率 | 中央\\|Δlog\\| | obs/N2 |")
say("|---|---|---|---|---|---|---|---|")
for h in range(24):
    m = uh == h
    if m.sum() == 0: continue
    say(f"| {h:02d} | {int(m.sum()):,} | {int(ct[h,0]):,} | {int(ct[h,1]):,} | {int(ct[h,2]):,} | "
        f"{ct[h,0]/m.sum()*100:.0f}% | {np.median(v[m])*1e4:.2f}bp | {ratio(r, n2, m):.4f} |")
say("")
OUT["A2"] = dict(cramers_v=cv, chi2=chi2, t1_top6_share=top6, t3_top6_share=top6_3,
                 table={str(h): ct[h].tolist() for h in range(24)})

# ================================================================= A1: 時刻帯統制
say("## 3. A1（主攻撃）— 同一開始UTC時の内側でボラ勾配は残るか")
say("")
say("**判定は 24 セル固定**（帯の境界を自分で選ばない＝ rf116/rf117 で断罪した自由度を看板に入れない）。")
say("")

def hour_controlled(mask_era, label, min_sup=50, use_rel=False):
    rows = []; gs = []; ws = []
    for h in range(24):
        cell = (uh == h) & mask_era
        if cell.sum() == 0: continue
        if use_rel:
            vv = v[cell]
            if len(vv) < 9: continue
            qq = np.quantile(vv, [1/3, 2/3])
            bl = np.full(Wn, -1); bl[cell] = np.searchsorted(qq, v[cell], side="right")
        else:
            bl = np.where(cell, b, -1)
        w1 = int(((bl == 0) & cell).sum()); w3 = int(((bl == 2) & cell).sum())
        sup = (w1 >= min_sup) and (w3 >= min_sup)
        gg = (ratio(r, n2, cell & (bl == 0)) - ratio(r, n2, cell & (bl == 2))) if (w1 and w3) else float("nan")
        rows.append(dict(h=h, W=int(cell.sum()), W1=w1, W3=w3, grad=gg, support=bool(sup),
                         r1=ratio(r, n2, cell & (bl == 0)) if w1 else float("nan"),
                         r3=ratio(r, n2, cell & (bl == 2)) if w3 else float("nan")))
        if sup and np.isfinite(gg):
            gs.append(gg); ws.append(w1 + w3)
    wavg = float(np.average(gs, weights=ws)) if gs else float("nan")
    pos = sum(1 for x in gs if x > 0)
    return rows, wavg, pos, len(gs)

A1 = {}
for era, mask_era, uncond in [("IS", ~oos, gi), ("OOS", oos, go)]:
    rows, wavg, pos, ncell = hour_controlled(mask_era, era)
    rows_rel, wavg_rel, pos_rel, ncell_rel = hour_controlled(mask_era, era, use_rel=True)
    ret = wavg / uncond if uncond else float("nan")
    ret_rel = wavg_rel / uncond if uncond else float("nan")
    A1[era] = dict(uncond=uncond, wavg=wavg, retained=ret, pos=pos, ncell=ncell,
                   wavg_rel=wavg_rel, retained_rel=ret_rel, pos_rel=pos_rel, ncell_rel=ncell_rel,
                   rows=rows, rows_rel=rows_rel)
    say(f"### {era}（無条件勾配 {uncond:+.4f}）")
    say("")
    say("| 開始UTC時 | W | W(T1) | W(T3) | obs/N2 T1 | obs/N2 T3 | 勾配 T1−T3 | 支持 |")
    say("|---|---|---|---|---|---|---|---|")
    for z_ in rows:
        say(f"| {z_['h']:02d} | {z_['W']:,} | {z_['W1']:,} | {z_['W3']:,} | "
            f"{z_['r1']:.4f} | {z_['r3']:.4f} | {z_['grad']:+.4f} | {'o' if z_['support'] else 'x'} |")
    say("")
    say(f"**時刻統制後 W 重み付き勾配 = {wavg:+.4f}（無条件の {ret*100:.1f}% 残存）** / "
        f"符号が正のセル {pos}/{ncell}")
    say(f"セル内**相対**三分位版: **{wavg_rel:+.4f}**（{ret_rel*100:.1f}% 残存）/ 正 {pos_rel}/{ncell_rel}")
    say("")

# 4 帯版（副次・可読性のためだけ）
BANDS = [("Asia 22-07", lambda h: (h >= 22) | (h < 7)), ("London 07-12", lambda h: (h >= 7) & (h < 12)),
         ("NYovl 12-17", lambda h: (h >= 12) & (h < 17)), ("NYlate 17-22", lambda h: (h >= 17) & (h < 22))]
say("### 副次（可読性のみ・判定には使わない）: 4 帯")
say("")
say("| 帯 | W | 中央\\|Δlog\\| | 勾配(IS) | 勾配(OOS) | obs/N2(IS) | obs/N2(OOS) |")
say("|---|---|---|---|---|---|---|")
OUT["A1_bands"] = {}
for nm, fn in BANDS:
    mb = np.array([fn(h) for h in uh])
    gI = grad(r, n2, b, mb & ~oos); gO = grad(r, n2, b, mb & oos)
    OUT["A1_bands"][nm] = dict(W=int(mb.sum()), grad_IS=gI, grad_OOS=gO,
                               med_v=float(np.median(v[mb])),
                               ratio_IS=ratio(r, n2, mb & ~oos), ratio_OOS=ratio(r, n2, mb & oos))
    say(f"| {nm} | {int(mb.sum()):,} | {np.median(v[mb])*1e4:.2f}bp | {gI:+.4f} | {gO:+.4f} | "
        f"{ratio(r, n2, mb & ~oos):.4f} | {ratio(r, n2, mb & oos):.4f} |")
say("")

# slot 統制（A1 の双子）
say("### slot 統制（セッション内の何本目か）")
say("")
say("| slot | W | 勾配(IS) | 勾配(OOS) |")
say("|---|---|---|---|")
OUT["A1_slot"] = {}
for s in sorted(set(slot.tolist()))[:4]:
    ms = slot == s
    gI = grad(r, n2, b, ms & ~oos); gO = grad(r, n2, b, ms & oos)
    OUT["A1_slot"][str(s)] = dict(W=int(ms.sum()), grad_IS=gI, grad_OOS=gO)
    say(f"| {s} | {int(ms.sum()):,} | {gI:+.4f} | {gO:+.4f} |")
say("")

# ================================================================= A6: Holm(24)
say("## 4. A6 — 時刻セル別勾配に Holm 補正（セル内でボララベルを置換・1,000 本）")
say("")
NP = 1000
OUT["A6"] = {}
for era, mask_era in [("IS", ~oos), ("OOS", oos)]:
    pv = []
    for z_ in A1[era]["rows"]:
        if not z_["support"]:
            continue
        h = z_["h"]; cell = np.flatnonzero((uh == h) & mask_era)
        bc = b[cell]; rc = r[cell]; nc = n2[cell]
        m1 = bc == 0; m3 = bc == 2
        obs = rc[m1].mean()/nc[m1].mean() - rc[m3].mean()/nc[m3].mean()
        k1 = m1.sum(); k3 = m3.sum()
        sim = np.empty(NP)
        for it in range(NP):
            p_ = rng.permutation(len(cell))
            bb = bc[p_]
            a1 = bb == 0; a3 = bb == 2
            sim[it] = rc[a1].mean()/nc[a1].mean() - rc[a3].mean()/nc[a3].mean()
        pv.append((h, obs, float((sim >= obs).mean()), int(k1), int(k3)))
    pv.sort(key=lambda x: x[2])
    mcell = len(pv); holm = []
    thr_hit = True
    for i, (h, obs, p, k1, k3) in enumerate(pv):
        thr = 0.05 / (mcell - i)
        ok = (p < thr) and thr_hit
        if not ok: thr_hit = False
        holm.append(dict(h=h, grad=obs, p=p, thr=thr, pass_=bool(ok), W1=k1, W3=k3))
    npass = sum(1 for x in holm if x["pass_"])
    OUT["A6"][era] = dict(m=mcell, n_pass=npass, cells=holm)
    say(f"### {era} — 支持セル {mcell} 本、Holm 通過 **{npass}**")
    say("")
    say("| 開始UTC時 | 勾配 | 置換 p(片側) | Holm 閾値 | 通過 |")
    say("|---|---|---|---|---|")
    for x in holm:
        say(f"| {x['h']:02d} | {x['grad']:+.4f} | {x['p']:.4f} | {x['thr']:.5f} | "
            f"{'o' if x['pass_'] else 'x'} |")
    say("")

# ================================================================= 判定
say("## 5. A1 の事前固定判定")
say("")
retI = A1["IS"]["retained"]; retO = A1["OOS"]["retained"]
posI = A1["IS"]["pos"] / max(A1["IS"]["ncell"], 1); posO = A1["OOS"]["pos"] / max(A1["OOS"]["ncell"], 1)
A1_break = (retI <= 0.50) and (retO <= 0.50)
A1_break_b = (posI < 2/3) or (posO < 2/3)
A1_survive = (retI >= 0.80) and (retO >= 0.80) and (posI >= 2/3) and (posO >= 2/3)
if A1_break or A1_break_b:
    verdict = "BROKEN"
elif A1_survive:
    verdict = "SURVIVED(A1)"
else:
    verdict = "PARTIAL"
say(f"- 残存: IS **{retI*100:.1f}%** / OOS **{retO*100:.1f}%**（(A1-BREAK) は両方 50% 以下）"
    f" ⇒ {'FIRED' if A1_break else 'not fired'}")
say(f"- 符号が正のセル比率: IS **{posI*100:.0f}%**({A1['IS']['pos']}/{A1['IS']['ncell']}) / "
    f"OOS **{posO*100:.0f}%**({A1['OOS']['pos']}/{A1['OOS']['ncell']})"
    f"（(A1-BREAK-b) は負が 1/3 以上） ⇒ {'FIRED' if A1_break_b else 'not fired'}")
say("")
say(f"### **A1 判定 = {verdict}**")
OUT["A1"] = {k: {kk: vv for kk, vv in val.items()} for k, val in A1.items()}
OUT["verdict_A1"] = dict(retained_IS=retI, retained_OOS=retO, pos_share_IS=posI, pos_share_OOS=posO,
                         A1_break=bool(A1_break), A1_break_b=bool(A1_break_b),
                         A1_survive=bool(A1_survive), verdict=verdict)
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用・書込は AUREL_RESEARCH 配下のみ。")

open(os.path.join(DATA, "rf118a_clock_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf118a_clock_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf118a_clock_result.md")
