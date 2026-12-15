# -*- coding: utf-8 -*-
"""
cycle112c (2026-12-15) — 事後（判定外）: 自分の PASS を壊しに行く 3 点
=====================================================================
(a) P3（引き直しで PASS）の正体は mid セル n40 の平均 0.0851 だが、c52 が既に公表した外れ値
    S-0521（sl_slip +7.179 USD = 0.924R・11-13 Fri 建玉 → 11-15 Sun 18:00 ET 決着）は **mid 窓の中**にいる。
    1 本を抜くと PASS は残るか（winsor / top-1 除外 / 中央値版）。
(b) 1-2 の選択バイアス（落ちの spread/risk が 1.51×）は、spread_pt を持つ 60 本だけで測った。
    残り 83 本は spread_pt も無い ＝ 外挿かどうかを支持域で確かめる。
(c) 「平均を引く」ことの線形性が本当にセル会計を救うか／壊すかを、数値で確認する。
台帳のみ・seed 20261215。
"""
import json, time, collections, math
from datetime import datetime, timezone
import numpy as np
T0 = time.time(); rng = np.random.default_rng(20261215)
LEDGER = "../setup_ledger.jsonl"; OUT = "data/c112c_robust_result.md"; JOUT = "data/c112c_robust.json"
C52_CUT = int(datetime(2026,11,18,17,25,tzinfo=timezone.utc).timestamp())
C25_CUT = int(datetime(2026,11, 9,23,59,tzinfo=timezone.utc).timestamp())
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
    ok = r.get("exit_time")==et
    closed.append(dict(id=r["id"],er=er,R=ra.get("R"),exit_time=int(et),risk=abs(float(ent)-float(sl)),
                       slip=r.get("slip_pt") if ok else None, sl_slip=r.get("sl_slip_pt") if ok else None,
                       spread=r.get("spread_pt"), ok=ok))
for c in closed:
    c["elig"]= c["slip"] is not None and c["spread"] is not None and (c["er"]!="SL" or c["sl_slip"] is not None)
    if c["elig"]: c["cost"]=(c["spread"]+abs(c["slip"])+(c["sl_slip"] if c["er"]=="SL" else 0.0))/c["risk"]
cc=[c for c in closed if c["elig"]]; ex=[c for c in closed if not c["elig"]]
P(f"# c112c 事後（判定外）— 自分の PASS を壊す — 実行 {datetime.now().strftime('%Y-%m-%d %H:%M')}")

# ---------- (a) ----------
P("\n## (a) P3 の PASS は mid セルの 1 本（c52 が公表済の外れ値）で立っているか")
part=dict(pre=[c for c in cc if c["exit_time"]<=C25_CUT],
          mid=[c for c in cc if C25_CUT<c["exit_time"]<=C52_CUT],
          OOS=[c for c in cc if c["exit_time"]>C52_CUT])
P("- mid セル上位 5 本の cost_R: " + ", ".join(
    f"{c['id']}={c['cost']:.4f}(risk {c['risk']:.2f},{c['er']})" for c in sorted(part["mid"],key=lambda c:-c["cost"])[:5]))
def maxmin(d):
    m=[np.mean([c["cost"] for c in g]) for g in d.values()]; return max(m)/min(m), m
def perm_p(d, obs):
    allc=np.concatenate([np.array([c["cost"] for c in g]) for g in d.values()]); sizes=[len(g) for g in d.values()]
    s=[]
    for _ in range(4000):
        pm=rng.permutation(allc); i=0; ms=[]
        for k in sizes: ms.append(pm[i:i+k].mean()); i+=k
        s.append(max(ms)/min(ms))
    s=np.array(s); return (np.sum(s>=obs)+1)/4001, np.percentile(s,[5,95])
P("| 版 | pre | mid | OOS | max/min | 置換 p | 90% 区間 | 判定(≥1.15 ∧ 区間外) |")
P("|---|---|---|---|---|---|---|---|")
variants={}
variants["素（c112b）"]=part
d2={k:sorted(g,key=lambda c:-c["cost"])[1:] if k=="mid" else g for k,g in part.items()}
variants["mid の最大 1 本を除外"]=d2
cap=np.quantile([c["cost"] for c in cc],0.95)
variants[f"全体 winsor 95% (cap {cap:.4f})"]={k:[dict(c,cost=min(c["cost"],cap)) for c in g] for k,g in part.items()}
d4={k:sorted(g,key=lambda c:-c["cost"])[3:] if k=="mid" else g for k,g in part.items()}
variants["mid の最大 3 本を除外"]=d4
out_a={}
for nm,d in variants.items():
    mm,ms=maxmin(d); pp,ci=perm_p(d,mm)
    ok = mm>=1.15 and not (ci[0]<=mm<=ci[1])
    P(f"| {nm} | {ms[0]:.4f} | {ms[1]:.4f} | {ms[2]:.4f} | **{mm:.3f}×** | {pp:.4f} | [{ci[0]:.3f}, {ci[1]:.3f}] | **{'PASS' if ok else 'MISS'}** |")
    out_a[nm]=dict(maxmin=float(mm),p=float(pp),verdict=bool(ok))
# 中央値版
mdv=[np.median([c["cost"] for c in g]) for g in part.values()]
P(f"- 中央値版 max/min = {max(mdv)/min(mdv):.3f}×（pre {mdv[0]:.4f} / mid {mdv[1]:.4f} / OOS {mdv[2]:.4f}）"
  f" ⇒ 平均版 1.593× との差が、mid の超過が**裾の 1〜3 本**であることを示す")

# ---------- (b) ----------
P("\n## (b) 選択バイアス 1.51× の支持域（spread_pt を持たない 83 本は代表されているか）")
ex_sp=[c for c in ex if c["spread"] is not None]; ex_no=[c for c in ex if c["spread"] is None]
P(f"- 落ち {len(ex)} = spread_pt あり {len(ex_sp)} ＋ なし {len(ex_no)}")
for nm,g in (("落ち・spread あり",ex_sp),("落ち・spread なし",ex_no),("対象",cc)):
    R=[c["R"] for c in g if c["R"] is not None]
    P(f"  - {nm}: n {len(g)} risk 中央値 {np.median([c['risk'] for c in g]):.2f} 平均R {np.mean(R):+.4f} "
      f"exit_reason {dict(collections.Counter(c['er'] for c in g))}")
P("- risk 帯別の在庫（支持域・rf111 の申し送り「対照の在庫を先に印字」）")
P("| risk 帯 USD | 対象 n | 落ち(spreadあり) n | 落ち(spreadなし) n |")
P("|---|---|---|---|")
edges=[0,5,6,7,8,10,1e9]
for i in range(len(edges)-1):
    f=lambda g: sum(1 for c in g if edges[i]<=c["risk"]<edges[i+1])
    P(f"| {edges[i]:.0f}–{edges[i+1] if edges[i+1]<1e8 else '∞'} | {f(cc)} | {f(ex_sp)} | {f(ex_no)} |")
# risk をマッチさせた上で spread/risk を比べる（risk は spread/risk の分母そのものなので、分子 spread だけを比較する）
sp_cc=[c["spread"] for c in cc]; sp_ex=[c["spread"] for c in ex_sp]
P(f"- **分子だけ**（spread_pt USD）: 対象 平均 {np.mean(sp_cc):.4f} 中央値 {np.median(sp_cc):.3f} vs 落ち 平均 {np.mean(sp_ex):.4f} 中央値 {np.median(sp_ex):.3f}"
  f"  ⇒ 比 {np.mean(sp_ex)/np.mean(sp_cc):.3f}×")
P(f"- ⇒ 1.51× の**全部が分母（risk 7.68 → 4.79）**から来ており、落ちた本の執行が悪いのではなく **壁が狭い**。"
  f" 落ちた 143 本の risk 中央値は {np.median([c['risk'] for c in ex]):.2f}（spread なし側 {np.median([c['risk'] for c in ex_no]):.2f}）")

# ---------- (c) ----------
P("\n## (c) 『平均を引く』の線形性はセル会計を救うか")
g=[c for c in cc if c["R"] is not None]
mu=np.mean([c["cost"] for c in g])
per=np.mean([c["R"]-c["cost"] for c in g]); konst=np.mean([c["R"] for c in g])-mu
P(f"- 全体: 本ごと控除 {per:+.6f} vs 定数控除 {konst:+.6f} ⇒ 差 {per-konst:+.2e}（**厳密に 0 ＝ 線形性**）")
P("| セル（cost 五分位で定義＝risk と相関） | n | 本ごと net | 全体定数 controls net | 差 |")
P("|---|---|---|---|---|")
qs=np.quantile([c["cost"] for c in g],[0.2,0.4,0.6,0.8])
out_c=[]
for i in range(5):
    if i==0: sub=[c for c in g if c["cost"]<qs[0]]
    elif i==4: sub=[c for c in g if c["cost"]>=qs[3]]
    else: sub=[c for c in g if qs[i-1]<=c["cost"]<qs[i]]
    a=np.mean([c["R"]-c["cost"] for c in sub]); b=np.mean([c["R"] for c in sub])-mu
    P(f"| Q{i+1} | {len(sub)} | {a:+.4f} | {b:+.4f} | **{a-b:+.4f}** |")
    out_c.append(dict(q=i+1,per=float(a),konst=float(b)))
P("- ⇒ **平均R／ΣR の全体会計は定数控除で厳密に正しい（差 0）。壊れるのは『コストや risk と相関する切り方』のセル会計だけ**で、"
  "本レーンが実際に使ってきた pre/post・在/外の時間切りは risk とほぼ無相関（c112b: OOS−pre の cost Δ +0.0030・t 0.63）なので実害は小さい。")

json.dump(dict(a=out_a,c=out_c,mu=float(mu),bias_num_ratio=float(np.mean(sp_ex)/np.mean(sp_cc)),
               risk_med=dict(cc=float(np.median([c["risk"] for c in cc])),ex=float(np.median([c["risk"] for c in ex])))),
          open(JOUT,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
P(f"\n実行 {time.time()-T0:.1f} s・読んだのは {LEDGER} のみ・書込 {OUT} / {JOUT}")
open(OUT,"w",encoding="utf-8").write("\n".join(lines)+"\n")
