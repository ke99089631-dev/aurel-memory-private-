# -*- coding: utf-8 -*-
"""
[REFUTE rf125d] 2026-12-21 — Q5b（同語反復の刃を T1 が住んでいる仕様のまま当てる）
＋ Q9（別の在外分割）＋ Q10（レジーム部分集合・D2 の作法）。

Q5 のトレード水準版は年ブロック帯が広く不決に終わった。そこで**同じ刃を、T1 と完全に同一の仕様**
（四半期セル・全期間三分位・四半期ブロック ブート B=4,000）で当てる:
  κ_{q−1}（前）/ κ_q（同時）/ κ_{q+1}（後）の 3 本。
「本物の先行情報」なら前 > 0。「同じ四半期の経路を両辺から読んだだけ」なら 同時 ≫ 前・後。
「時代の共変だけ」なら 前 ≈ 同時 ≈ 後（どれも時代の代理なので）。**3 本の形が機構を一意に決める。**

事前固定 = data/rf125_prereg.md（Q5 の派生として同一の刃・同一の合否語彙を使う）。
出力: data/rf125d_leadlag_result.md / .json  （既存キャッシュのみ・読取りのみ）
"""
import os, json, time, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rf125_common as C

t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

OUT = {}
rng = np.random.default_rng(1250024)
B = 4000

d = C.load_cells()
K, NT, era, common, yrs, IS = d["K"], d["NT"].astype(float), d["era"], d["common"], d["yrs"], d["IS"]
nq = len(common)
kq = d["kq"]
cellR = C.cell_vals(d, d["R"])
cellM = C.cell_vals(d, d["MFE"])

say(f"# [rf125d] Q5b 先行/同時/後行 ＋ Q9 別の在外分割 ＋ Q10 レジーム部分集合 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定 `data/rf125_prereg.md`（Q5 の派生・同一の刃と合否語彙）。**既存キャッシュのみ・読取りのみ。**")
say("")


def terc(x):
    lab = np.full(len(x), -1)
    fin = np.flatnonzero(np.isfinite(x))
    o = fin[np.argsort(x[fin])]
    for i, grp in enumerate(np.array_split(o, 3)):
        lab[grp] = i
    return lab


def wd(cv, lab, w):
    hi = lab == 2; lo = lab == 0
    if hi.sum() == 0 or lo.sum() == 0:
        return np.nan
    return float((cv[hi] * w[hi]).sum() / w[hi].sum() - (cv[lo] * w[lo]).sum() / w[lo].sum())


def band(cv, lab, w, Bn=B):
    ok = np.flatnonzero(lab >= 0)
    out = np.empty(Bn); out[:] = np.nan
    for b in range(Bn):
        s = ok[rng.integers(0, len(ok), len(ok))]
        l2, c2, n2 = lab[s], cv[s], w[s]
        hi = l2 == 2; lo = l2 == 0
        if hi.sum() == 0 or lo.sum() == 0:
            continue
        out[b] = (c2[hi] * n2[hi]).sum() / n2[hi].sum() - (c2[lo] * n2[lo]).sum() / n2[lo].sum()
    out = out[np.isfinite(out)]
    return float(np.percentile(out, 5)), float(np.percentile(out, 95))


prev = np.array([kq.get(int(q) - 1, np.nan) for q in common])
nxt = np.array([kq.get(int(q) + 1, np.nan) for q in common])

# ================= Q5b =================
say("## Q5b ★（T1・T2）— 同語反復の刃を T1 と同一仕様で当てる（前 / 同時 / 後）")
say("")
say("κ_{q−1}・κ_q・κ_{q+1} の 3 本を、**T1 とまったく同じ仕様**（四半期セル・全期間三分位・四半期ブロック B=4,000）で。")
say("")
Q5b = {}
rows5b = []
for nm, x in (("κ_{q−1}（前・運用可能）", prev), ("**κ_q（同時・T1 の版）**", K), ("κ_{q+1}（後・ありえない）", nxt)):
    lab = terc(x)
    for ynm, cv in (("平均R", cellR), ("max(mfe)", cellM)):
        dd = wd(cv, lab, NT); lo, hi = band(cv, lab, NT)
        fin = np.isfinite(x)
        rho = C.spearman(x[fin], cv[fin])
        Q5b[f"{nm}|{ynm}"] = dict(diff=dd, lo=lo, hi=hi, half=float((hi - lo) / 2),
                                  contains0=bool(lo <= 0 <= hi), rho=rho, n_cells=int(fin.sum()))
        rows5b.append((nm, ynm, int(fin.sum()), dd, lo, hi, rho))
say("| 計器 | 使えたセル | 指標 | T3−T1 | 90%帯 | 半幅 | 0 を含むか | 同時比 | ρ_all |")
say("|---|---|---|---|---|---|---|---|---|")
for nm, ynm, nc, dd, lo, hi, rho in rows5b:
    denom = Q5b[f"**κ_q（同時・T1 の版）**|{ynm}"]["diff"]
    say(f"| {nm} | {nc} | {ynm} | **{dd:+.4f}** | [{lo:+.4f}, {hi:+.4f}] | {(hi-lo)/2:.4f} | "
        f"{'**はい**' if lo <= 0 <= hi else 'いいえ'} | {dd/denom:.2f}x | {rho:+.4f} |")
say("")
same = Q5b["**κ_q（同時・T1 の版）**|平均R"]
pre = Q5b["κ_{q−1}（前・運用可能）|平均R"]
post = Q5b["κ_{q+1}（後・ありえない）|平均R"]
say(f"- **形の読み**: 前 {pre['diff']:+.4f} / 同時 {same['diff']:+.4f} / 後 {post['diff']:+.4f}"
    f"（前の半幅 {pre['half']:.4f}・同時の点推定 {same['diff']:+.4f} ⇒ 検出力 "
    f"{'あり' if pre['half'] < abs(same['diff']) else '**不足**'}）")
# 機構の判定
if pre["contains0"] and post["contains0"] and not same["contains0"] and pre["half"] < abs(same["diff"]):
    mech = "**同語反復（同時だけが効く）**"
elif (not pre["contains0"]) and (not post["contains0"]) and abs(pre["diff"] - post["diff"]) < 0.5 * abs(same["diff"]):
    mech = "**時代の共変（前も後も同じだけ効く＝方向性なし）**"
elif not pre["contains0"]:
    mech = "**先行情報あり（前が 0 を除外）**"
else:
    mech = "**不決（前の検出力不足）**"
marg = abs(same["diff"]) - pre["half"]
say(f"- **機構の判定（機械適用）: {mech}** — ただし検出力判定の余裕は **{marg:+.5f}**"
    f"（前の半幅 {pre['half']:.4f} 対 同時の点推定 {abs(same['diff']):.4f}）。"
    f"{'**余裕が 0.002 未満 ＝ 紙一重の判定であり、前と同時を分離できたとは言えない。**' if marg < 0.002 else ''}")
say(f"- 前と同時の点推定の差 = **{same['diff']-pre['diff']:+.4f}**（同時の {(same['diff']-pre['diff'])/abs(same['diff']):.0%}）")
OUT["Q5b"] = dict(res=Q5b, mech=mech)
say("")

# 後行が効くなら「時代の代理」である証拠。前後の対称性を数値で
say("| 対比 | 平均R の T3−T1 | 差（前−後） | 同時に対する比 |")
say("|---|---|---|---|")
say(f"| 前 κ_{{q−1}} | {pre['diff']:+.4f} | — | {pre['diff']/same['diff']:.2f}x |")
say(f"| 後 κ_{{q+1}} | {post['diff']:+.4f} | {pre['diff']-post['diff']:+.4f} | {post['diff']/same['diff']:.2f}x |")
say("")

# ================= Q9: 別の在外分割 =================
say("## Q9（T1）— 別の在外分割（c125 は 2019 の 1 本しか切っていない）")
say("")
say("各分割の各側で、**その側のセルだけ**で三分位を引き直して T3−T1(平均R) を計算（分割ごとに独立）。")
say("")
splits = {}
splits["2019 前/後（c125 と同じ）"] = (IS, ~IS)
splits["2014 前/後"] = (yrs < 2014, yrs >= 2014)
splits["2022 前/後"] = (yrs < 2022, yrs >= 2022)
splits["偶数四半期/奇数四半期"] = (np.arange(nq) % 2 == 0, np.arange(nq) % 2 == 1)
splits["偶数年/奇数年"] = (yrs % 2 == 0, yrs % 2 == 1)
say("| 分割 | 側 | セル | T3−T1 | 90%帯 | 0 を含むか | 符号一致 |")
say("|---|---|---|---|---|---|---|")
Q9 = {}
for nm, (ma, mb) in splits.items():
    vals = []
    for side, m in (("A", ma), ("B", mb)):
        Ks, cvs, ws = K[m], cellR[m], NT[m]
        lab = terc(Ks)
        dd = wd(cvs, lab, ws)
        out = np.empty(B); out[:] = np.nan
        for b in range(B):
            s = rng.integers(0, m.sum(), m.sum())
            l2, c2, n2 = lab[s], cvs[s], ws[s]
            hi = l2 == 2; lo = l2 == 0
            if hi.sum() and lo.sum():
                out[b] = (c2[hi] * n2[hi]).sum() / n2[hi].sum() - (c2[lo] * n2[lo]).sum() / n2[lo].sum()
        out = out[np.isfinite(out)]
        lo_, hi_ = np.percentile(out, [5, 95])
        vals.append(dd)
        Q9[f"{nm}|{side}"] = dict(n=int(m.sum()), diff=dd, lo=float(lo_), hi=float(hi_),
                                  contains0=bool(lo_ <= 0 <= hi_))
    agree = bool(np.sign(vals[0]) == np.sign(vals[1]))
    for i, (side, m) in enumerate((("A", ma), ("B", mb))):
        r_ = Q9[f"{nm}|{side}"]
        say(f"| {nm} | {side}({'前/偶' if side=='A' else '後/奇'}) | {r_['n']} | **{r_['diff']:+.4f}** | "
            f"[{r_['lo']:+.4f}, {r_['hi']:+.4f}] | {'**はい**' if r_['contains0'] else 'いいえ'} | "
            f"{('**はい**' if agree else '**いいえ**') if i == 1 else '—'} |")
n_agree = sum(1 for nm in splits if np.sign(Q9[f"{nm}|A"]["diff"]) == np.sign(Q9[f"{nm}|B"]["diff"]))
n_excl = sum(1 for k in Q9 if not Q9[k]["contains0"])
say("")
say(f"- **符号が両側で一致した分割: {n_agree} / {len(splits)}** ／ **帯が 0 を除外した側: {n_excl} / {2*len(splits)}**")
q9v = ("**生存**" if n_agree >= 4 else ("**BROKEN（分割を変えると符号が揃わない）**" if n_agree <= 2 else "**部分的**"))
say(f"- **Q9 判定: {q9v}**")
OUT["Q9"] = dict(res=Q9, n_agree=n_agree, n_split=len(splits), n_excl0=n_excl, verdict=q9v)
say("")

# ================= Q10: レジーム部分集合（D2） =================
say("## Q10（T1）— レジーム部分集合（補遺 D2: 優位は近年の窓で測る）")
say("")
say("| 部分集合 | セル | トレード | T3−T1(平均R) | 90%帯 | 0 を含むか | max(mfe) の T3−T1 |")
say("|---|---|---|---|---|---|---|")
Q10 = {}
subs = [(f"era{i+1} {a}-{b}", era == i) for i, (a, b) in enumerate(C.ERAS)]
subs.append(("★近年のみ 2022-2026", yrs >= 2022))
subs.append(("★近年のみ 2024-2026", yrs >= 2024))
for nm, m in subs:
    if m.sum() < 6:
        say(f"| {nm} | {int(m.sum())} | — | **セル不足** | — | — | — |")
        continue
    Ks, cvs, ws, cms = K[m], cellR[m], NT[m], cellM[m]
    lab = terc(Ks)
    dd = wd(cvs, lab, ws); dm = wd(cms, lab, ws)
    out = np.empty(B); out[:] = np.nan
    for b in range(B):
        s = rng.integers(0, m.sum(), m.sum())
        l2, c2, n2 = lab[s], cvs[s], ws[s]
        hi = l2 == 2; lo = l2 == 0
        if hi.sum() and lo.sum():
            out[b] = (c2[hi] * n2[hi]).sum() / n2[hi].sum() - (c2[lo] * n2[lo]).sum() / n2[lo].sum()
    out = out[np.isfinite(out)]
    lo_, hi_ = np.percentile(out, [5, 95])
    Q10[nm] = dict(n_q=int(m.sum()), n_tr=int(ws.sum()), diff=dd, lo=float(lo_), hi=float(hi_),
                   contains0=bool(lo_ <= 0 <= hi_), diff_mfe=dm)
    say(f"| {nm} | {int(m.sum())} | {int(ws.sum()):,} | **{dd:+.4f}** | [{lo_:+.4f}, {hi_:+.4f}] | "
        f"{'**はい**' if lo_ <= 0 <= hi_ else 'いいえ'} | {dm:+.4f} |")
pos = sum(1 for v in Q10.values() if v["diff"] > 0)
say("")
say(f"- 部分集合で符号が正: **{pos} / {len(Q10)}** ／ 帯が 0 を除外: **{sum(1 for v in Q10.values() if not v['contains0'])} / {len(Q10)}**")
say(f"- **D2 の作法で読むと**: 近年窓（2022-2026）で {Q10['★近年のみ 2022-2026']['diff']:+.4f}"
    f"（帯 [{Q10['★近年のみ 2022-2026']['lo']:+.4f}, {Q10['★近年のみ 2022-2026']['hi']:+.4f}]）")
OUT["Q10"] = Q10
say("")
say(f"所要 {time.time()-t0:.1f}s。読取りと分析のみ・新規 scan ゼロ・発注ゼロ・本番無変更。")

open(os.path.join(C.DATA, "rf125d_leadlag_result.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(OUT, open(os.path.join(C.DATA, "rf125d_leadlag.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
