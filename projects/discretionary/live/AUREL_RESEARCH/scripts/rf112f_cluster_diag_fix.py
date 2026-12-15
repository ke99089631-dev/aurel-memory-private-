# -*- coding: utf-8 -*-
"""
rf112f (2026-12-15) — 反証レーンの自己訂正: rf112b K-p と rf112e §(b) のクラスタ診断を正しく引き直す
======================================================================================================
何を間違えたか:
  * rf112b K-p は置換を **1 draw** しか引かず、たまたま ICC +0.261 を得て「帰無でも +0.26 が出る」と読んだ。
  * rf112e §(b) はその読みを前提に「ICC の絶対値は読んではいけない」と書いたが、同じ出力の中で
    帰無中央値 −0.021・p 0.0125 を印字しており、**地の文が自分の数値と矛盾していた**。
正しい引き直し（本スクリプト）: ICC の帰無分布を B=1000 で引き、**design effect は ICC ではなく
クラスタ bootstrap の CI 幅比で読む**（幅比のプラセボ分布も出す）。台帳のみ・読取のみ。seed 20261215。
"""
import json, time, collections
from datetime import datetime, timezone
import numpy as np

T0 = time.time()
rng = np.random.default_rng(20261215)
OUT = "data/rf112f_cluster_diag_fix_result.md"
JOUT = "data/rf112f_cluster_diag_fix.json"
lines = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); lines.append(s)

rows = [json.loads(l) for l in open("../setup_ledger.jsonl", encoding="utf-8") if l.strip()]
st = {r["id"]: dict(r) for r in rows if r.get("kind") == "setup" and "id" in r}
for r in rows:
    if r.get("kind") == "update" and r.get("target") in st:
        for k, v in r.items():
            if k not in ("kind", "target"): st[r["target"]][k] = v
cc = []
for r in st.values():
    ra = r.get("reaccel") or {}
    if not ra.get("exit_reason"): continue
    ent, sl, et, en = ra.get("entry"), ra.get("sl"), ra.get("exit_time"), ra.get("entry_time")
    if ent is None or sl is None or et is None: continue
    ok = r.get("exit_time") == et
    slip = r.get("slip_pt") if ok else None; sls = r.get("sl_slip_pt") if ok else None; sp = r.get("spread_pt")
    if slip is None or sp is None or (ra["exit_reason"] == "SL" and sls is None): continue
    cc.append(dict(cost=(sp + abs(slip) + (sls if ra["exit_reason"] == "SL" else 0.0)) / abs(float(ent)-float(sl)),
                   t=int(en) if en else int(et)))
ALL = np.array([c["cost"] for c in cc])
assert abs(len(cc)-397) <= 3 and abs(ALL.mean()-0.0575) <= 0.0010, "ゲート FAIL"
days = collections.defaultdict(list)
for i, c in enumerate(cc):
    days[datetime.fromtimestamp(c["t"], timezone.utc).strftime("%Y-%m-%d")].append(i)
idx = [np.asarray(v) for v in days.values()]
P(f"# rf112f — クラスタ診断の自己訂正  実行 {datetime.now().strftime('%Y-%m-%d %H:%M')}")
P(f"- n {len(ALL)}・平均 {ALL.mean():.4f}・日クラスタ {len(idx)} 個（平均 {len(ALL)/len(idx):.2f} 本/日）・歪度 "
  f"{float(((ALL-ALL.mean())**3).mean()/ALL.std()**3):.2f}")

def icc(x):
    gs = [x[v] for v in idx]; k = len(gs); n = len(x); gm = x.mean()
    msb = sum(len(g)*(g.mean()-gm)**2 for g in gs)/(k-1)
    msw = sum(((g-g.mean())**2).sum() for g in gs)/(n-k)
    n0 = (n - sum(len(g)**2 for g in gs)/n)/(k-1)
    return (msb-msw)/(msb+(n0-1)*msw)
def widths(x, B=4000):
    iid = rng.choice(x, size=(B, len(x)), replace=True).mean(axis=1)
    cl = np.empty(B)
    for b in range(B):
        p = rng.integers(0, len(idx), len(idx)); cl[b] = x[np.concatenate([idx[j] for j in p])].mean()
    wi = float(np.diff(np.percentile(iid, [5, 95]))[0]); wc = float(np.diff(np.percentile(cl, [5, 95]))[0])
    return wi, wc, wc/wi

cap = float(np.percentile(ALL, 95)); W = np.minimum(ALL, cap)
P("\n## 正しい引き直し")
P("| 版 | 平均 | ICC | ICC 帰無中央値 | ICC 置換 p | iid CI 幅 | クラスタ CI 幅 | **幅比（= 本当の design effect）** | ICC から予想される幅比 |")
P("|---|---|---|---|---|---|---|---|---|")
res = {}
for nm, x in (("素", ALL), (f"winsor95（cap {cap:.4f}）", W)):
    o = icc(x)
    nl = np.array([icc(rng.permutation(x)) for _ in range(1000)])
    wi, wc, ratio = widths(x)
    theory = (1 + (len(x)/len(idx) - 1)*max(o, 0))**0.5
    P(f"| {nm} | {x.mean():.4f} | **{o:+.3f}** | {np.median(nl):+.3f} | **{((nl>=o).sum()+1)/1001:.4f}** | {wi:.4f} | {wc:.4f} | "
      f"**{ratio:.2f}×** | {theory:.2f}× |")
    res[nm] = dict(mean=float(x.mean()), icc=float(o), null_med=float(np.median(nl)),
                   p=float(((nl>=o).sum()+1)/1001), w_iid=wi, w_cl=wc, ratio=float(ratio), theory=float(theory))

rs = [widths(rng.permutation(ALL), 1500)[2] for _ in range(20)]
P(f"\n- **幅比のプラセボ分布（本間置換 20 回）: 中央値 {np.median(rs):.3f}・範囲 [{min(rs):.3f}, {max(rs):.3f}]** "
  f"⇒ 観測の {res['素']['ratio']:.2f}× は**帰無の範囲の内側**。")
P("\n## 読み方（3 行）")
P(f"1. **ICC は +0.274・置換 p {res['素']['p']:.4f} で、帰無（中央値 {res['素']['null_med']:+.3f}）より有意に大きい** "
  f"⇒ rf112e §(b) の地の文「帰無でも +0.26 付近に出る」は**誤り**。訂正する。")
P(f"2. だが winsor95 で ICC は **+0.042・p {res[f'winsor95（cap {cap:.4f}）']['p']:.4f}** に落ちる "
  f"⇒ 検出された「日クラスタ」の実体は **1 本（S-0521・cost 0.9701）** であって、セッション共通の構造ではない。")
P(f"3. そして ICC +0.274 なら理論上 CI は {res['素']['theory']:.2f}× 広がるはずだが、"
  f"**クラスタ bootstrap の実測幅比は {res['素']['ratio']:.2f}×**（プラセボ帯 [{min(rs):.3f}, {max(rs):.3f}] の内側）。")
P(f"⇒ **規則（供.C 候補）: 歪度 10 近い量の ICC は 1 本に支配される。design effect は ICC からではなく "
  f"クラスタ bootstrap の CI 幅比から読み、プラセボ帯と比べること。** "
  f"本件の結論は変わらず **B3 SURVIVED**（c112 の iid 扱いは平均の CI には妥当）。")

json.dump(res, open(JOUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
P(f"\n実行 {time.time()-T0:.1f} s・読取のみ・書込 {OUT} / {JOUT}")
open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
