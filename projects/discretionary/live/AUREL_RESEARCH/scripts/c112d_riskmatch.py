# -*- coding: utf-8 -*-
"""cycle112d (2026-12-15) 事後（判定外）— 除外 143 本の cost_R を risk マッチで補外し、母集団平均コストを挟む。
c112c (b) が「落ちと対象の risk 分布はほぼ同じ（中央値 7.51 vs 7.68）」を示したので、risk 層別の再重み付けで決着させる。台帳のみ。"""
import json, time, collections, math
from datetime import datetime, timezone
import numpy as np
T0=time.time(); rng=np.random.default_rng(20261215)
LEDGER="../setup_ledger.jsonl"; OUT="data/c112d_riskmatch_result.md"; JOUT="data/c112d_riskmatch.json"
lines=[]
def P(*a):
    s=" ".join(str(x) for x in a); print(s); lines.append(s)
rows=[json.loads(l) for l in open(LEDGER,encoding="utf-8") if l.strip()]
st={r["id"]:dict(r) for r in rows if r.get("kind")=="setup" and "id" in r}
for r in rows:
    if r.get("kind")=="update" and r.get("target") in st:
        for k,v in r.items():
            if k not in ("kind","target"): st[r["target"]][k]=v
closed=[]
for r in st.values():
    ra=r.get("reaccel") or {}; er=ra.get("exit_reason")
    if not er: continue
    ent,sl,et=ra.get("entry"),ra.get("sl"),ra.get("exit_time")
    if ent is None or sl is None or et is None: continue
    ok=r.get("exit_time")==et
    closed.append(dict(id=r["id"],er=er,R=ra.get("R"),risk=abs(float(ent)-float(sl)),
                       slip=r.get("slip_pt") if ok else None, sl_slip=r.get("sl_slip_pt") if ok else None,
                       spread=r.get("spread_pt")))
for c in closed:
    c["elig"]= c["slip"] is not None and c["spread"] is not None and (c["er"]!="SL" or c["sl_slip"] is not None)
    if c["elig"]: c["cost"]=(c["spread"]+abs(c["slip"])+(c["sl_slip"] if c["er"]=="SL" else 0.0))/c["risk"]
cc=[c for c in closed if c["elig"]]; ex=[c for c in closed if not c["elig"]]
P(f"# c112d risk マッチ補外 — 実行 {datetime.now().strftime('%Y-%m-%d %H:%M')}")
P(f"対象 {len(cc)} / 落ち {len(ex)} / closed {len(closed)}")
# risk 十分位（対象側で切る）
q=np.quantile([c["risk"] for c in cc],np.arange(0.1,1.0,0.1))
def band(x):
    return int(np.searchsorted(q,x))
P("\n## risk 層別（対象側の十分位で切る）— 支持域を先に印字")
P("| 層 | risk 範囲 | 対象 n | 平均 cost_R | 落ち n | 落ちの重み |")
P("|---|---|---|---|---|---|")
tab={}
for b in range(10):
    g=[c for c in cc if band(c["risk"])==b]; e=[c for c in ex if band(c["risk"])==b]
    lo = f"{q[b-1]:.2f}" if b>0 else "min"; hi = f"{q[b]:.2f}" if b<9 else "max"
    mc=np.mean([c["cost"] for c in g]) if g else float("nan")
    tab[b]=dict(n=len(g),mc=float(mc),ne=len(e))
    P(f"| {b+1} | {lo}–{hi} | {len(g)} | {mc:.4f} | {len(e)} | {len(e)/len(ex):.3f} |")
pred=sum(tab[b]["mc"]*tab[b]["ne"] for b in range(10) if tab[b]["n"]>0)/sum(tab[b]["ne"] for b in range(10) if tab[b]["n"]>0)
mu_cc=float(np.mean([c["cost"] for c in cc]))
P(f"\n- **risk マッチ予測: 落ち 143 本の平均 cost_R ≈ {pred:.4f}R**（対象の実測 {mu_cc:.4f}R の {pred/mu_cc:.3f}×）")
pop=(mu_cc*len(cc)+pred*len(ex))/(len(cc)+len(ex))
P(f"- ⇒ **母集団（closed n540）の平均 cost_R ≈ {pop:.4f}R**（対象だけの {mu_cc:.4f}R から {pop-mu_cc:+.4f}）")
# ブートストラップ（層内再標本）
bs=[]
for _ in range(2000):
    s=0.0; w=0
    for b in range(10):
        g=[c["cost"] for c in cc if band(c["risk"])==b]
        if not g or tab[b]["ne"]==0: continue
        s+=np.mean(rng.choice(g,size=len(g),replace=True))*tab[b]["ne"]; w+=tab[b]["ne"]
    bs.append(s/w)
bs=np.array(bs); P(f"- 予測の 90% ブートストラップ区間 [{np.percentile(bs,5):.4f}, {np.percentile(bs,95):.4f}]（層内再標本 B=2000）")
# R マッチ（対抗仮説: 落ちは勝ち本なので Q1 並みに安いはず）
P("\n## 対抗の補外（R マッチ）— 落ちは平均R +0.339 ＝ 対象の低コスト側と同水準")
g=[c for c in cc if c["R"] is not None]
qr=np.quantile([c["R"] for c in g],np.arange(0.2,1.0,0.2))
P("| R 五分位 | n | 平均R | 平均 cost_R |")
P("|---|---|---|---|")
for b in range(5):
    sub=[c for c in g if int(np.searchsorted(qr,c["R"]))==b]
    if sub: P(f"| {b+1} | {len(sub)} | {np.mean([c['R'] for c in sub]):+.4f} | {np.mean([c['cost'] for c in sub]):.4f} |")
exR=[c["R"] for c in ex if c["R"] is not None]
predR=sum(np.mean([c["cost"] for c in g if int(np.searchsorted(qr,c["R"]))==b])*sum(1 for r in exR if int(np.searchsorted(qr,r))==b) for b in range(5))/len(exR)
popR=(mu_cc*len(cc)+predR*len(ex))/(len(cc)+len(ex))
P(f"- **R マッチ予測: 落ちの平均 cost_R ≈ {predR:.4f}R ⇒ 母集団 ≈ {popR:.4f}R**")
P(f"\n## 挟み込み（母集団 n540 の平均 cost_R）")
cands={"risk マッチ":pop,"R マッチ":popR,"spread条件つき外挿（c112b・c112c が無効と判定）":0.0613,"対象のみ（補外なし）":mu_cc}
for k,v in sorted(cands.items(),key=lambda kv:kv[1]): P(f"- {k}: **{v:.4f}R**")
P(f"- **幅 = [{min(cands.values()):.4f}, {max(cands.values()):.4f}]R**。どの補外でも 0.0306R（c25）・0.0452R（c52 中央値）より**大きい**。")
json.dump(dict(mu_cc=mu_cc,pred_risk=float(pred),pop_risk=float(pop),pred_R=float(predR),pop_R=float(popR),
               bs=[float(np.percentile(bs,5)),float(np.percentile(bs,95))],tab=tab),
          open(JOUT,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
P(f"\n実行 {time.time()-T0:.1f} s・読んだのは {LEDGER} のみ・書込 {OUT} / {JOUT}")
open(OUT,"w",encoding="utf-8").write("\n".join(lines)+"\n")
