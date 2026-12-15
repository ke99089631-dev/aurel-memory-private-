# -*- coding: utf-8 -*-
"""
rf112a (2026-12-15) — 反証レーン: c112 の見出し定数 0.0575R と P2(歪み≥1.20) を「裾」で壊しに行く
==================================================================================================
事前固定 = data/rf112_prereg.md（B1 / B2 / B8 / K-g / K-m）。
衛生規則は scripts/c112a_cost_constant.py L25-81 の逐語コピー（＝ c52 L48-86/204-207）。
台帳のみ・新規 M5 scan ゼロ・新規 path cache ゼロ。seed 20261215。
"""
import json, time, collections, math
from datetime import datetime, timezone
import numpy as np

T0 = time.time()
rng = np.random.default_rng(20261215)
LEDGER = "../setup_ledger.jsonl"
OUT = "data/rf112a_tail_break_result.md"
JOUT = "data/rf112a_tail_break.json"
C52_CUT = int(datetime(2026, 11, 18, 17, 25, tzinfo=timezone.utc).timestamp())
lines = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); lines.append(s)

# ---------- 台帳復元（c112a L25-38 逐語） ----------
rows = [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]
setups = [r for r in rows if r.get("kind") == "setup" and "id" in r]
st = {r["id"]: dict(r) for r in setups}
for r in rows:
    if r.get("kind") == "update":
        tid = r.get("target")
        if tid in st:
            for k, v in r.items():
                if k not in ("kind", "target"):
                    st[tid][k] = v
fin = list(st.values())

# ---------- 母集団（c112a L42-81 逐語） ----------
closed = []
for r in fin:
    ra = r.get("reaccel") or {}
    er = ra.get("exit_reason")
    if not er:
        continue
    ent = ra.get("entry"); sl = ra.get("sl"); et = ra.get("exit_time"); en_t = ra.get("entry_time")
    if ent is None or sl is None or et is None:
        continue
    ann_ok = r.get("exit_time") == et
    closed.append(dict(id=r["id"], er=er, R=ra.get("R"), exit_time=int(et),
                       entry_time=int(en_t) if en_t else None,
                       risk=abs(float(ent) - float(sl)), side=r.get("side"),
                       slip=r.get("slip_pt") if ann_ok else None,
                       sl_slip=r.get("sl_slip_pt") if ann_ok else None,
                       spread=r.get("spread_pt"),
                       slip_src=r.get("slip_src") if ann_ok else None,
                       ann_ok=ann_ok))
def cost_of(c):
    return (c["spread"] + abs(c["slip"]) + (c["sl_slip"] if c["er"] == "SL" else 0.0)) / c["risk"]
def num_of(c):
    return c["spread"] + abs(c["slip"]) + (c["sl_slip"] if c["er"] == "SL" else 0.0)
def eligible(c):
    return c["slip"] is not None and c["spread"] is not None and (c["er"] != "SL" or c["sl_slip"] is not None)
cc = [c for c in closed if eligible(c)]
for c in cc:
    c["cost"] = cost_of(c); c["num"] = num_of(c)

P(f"# rf112a — c112 の見出し定数を裾で壊す（B1/B2/B8）  実行 {datetime.now().strftime('%Y-%m-%d %H:%M')}")
P(f"closed {len(closed)} → cost_R 対象 {len(cc)}")

# ---------- K-g 再現ゲート ----------
IS = [c for c in cc if c["exit_time"] <= C52_CUT]
OOS = [c for c in cc if c["exit_time"] > C52_CUT]
cIS = np.array([c["cost"] for c in IS]); cOOS = np.array([c["cost"] for c in OOS])
ALL = np.array([c["cost"] for c in cc])
gate = (abs(len(IS) - 282) <= 3 and abs(np.median(cIS) - 0.0452) <= 0.0010
        and abs(cIS.mean() - 0.0579) <= 0.0010)
P("\n## K-g 再現ゲート（c112a の衛生規則を逐語で再実装）")
P(f"- IS n **{len(IS)}**（282±3）  中央値 **{np.median(cIS):.4f}**（0.0452±0.0010）  平均 **{cIS.mean():.4f}**（0.0579±0.0010）")
P(f"- OOS n {len(OOS)}  中央値 {np.median(cOOS):.4f}  平均 {cOOS.mean():.4f}  ／ 全体 n {len(ALL)} 平均 **{ALL.mean():.4f}**（c112 の見出し 0.0575）")
P(f"- **ゲート: {'PASS' if gate else 'FAIL'}**")
res = dict(gate=bool(gate), n_cc=len(cc), n_IS=len(IS), n_OOS=len(OOS),
           mean_all=float(ALL.mean()), mean_IS=float(cIS.mean()), mean_OOS=float(cOOS.mean()),
           med_IS=float(np.median(cIS)), med_OOS=float(np.median(cOOS)))
if not gate:
    P("\n**再現できないので事前固定どおり判定しない。**")
else:
    # ---------- 裾の形 ----------
    P("\n## 裾の形（なぜ平均が中央値の 1.26〜1.28× になるのか）")
    srt = np.sort(ALL)[::-1]
    tot = ALL.sum()
    P(f"- n {len(ALL)}  平均 {ALL.mean():.4f}  中央値 {np.median(ALL):.4f}  sd {ALL.std(ddof=1):.4f}  歪度 "
      f"{float(((ALL-ALL.mean())**3).mean()/ALL.std()**3):.2f}  max {srt[0]:.4f}")
    for k in (1, 2, 5, 10, 20):
        P(f"  - 上位 {k} 本（{100*k/len(ALL):.1f}%）が総コストの **{100*srt[:k].sum()/tot:.1f}%**")
    # jackknife 影響
    jk = np.array([(tot - v) / (len(ALL) - 1) for v in ALL])
    P(f"- jackknife: 1 本抜きで平均が動く最大幅 **{abs(jk - ALL.mean()).max():.5f}R**"
      f"（= {100*abs(jk-ALL.mean()).max()/ALL.mean():.1f}%・該当 id "
      f"{[c['id'] for c in cc if c['cost']==srt[0]][0]}）")

    # ---------- B1 / B2 頑健化した推定量 ----------
    def wins(x, q):
        cap = np.percentile(x, q); y = x.copy(); y[y > cap] = cap; return y, cap
    def trim(x, q):
        cap = np.percentile(x, 100 - q); return x[x <= cap]
    P("\n## B1・B2 c112 が P3 を殺したのと同じ処置を、自分が PASS させた P2 と見出し定数に当てる")
    P("| 処置 | 全体 平均 | 見出し 0.0575 からの乖離 | IS 平均/中央値 | **OOS 平均/中央値** | P2(≥1.20) |")
    P("|---|---|---|---|---|---|")
    variants = {}
    def row(label, aall, ais, aoos, cap=None):
        rI = ais.mean()/np.median(ais); rO = aoos.mean()/np.median(aoos)
        dev = (aall.mean() - 0.0575) / 0.0575
        P(f"| {label} | **{aall.mean():.4f}** | {dev*100:+.1f}% | {rI:.3f}× | **{rO:.3f}×** | "
          f"**{'PASS' if rO >= 1.20 else 'MISS'}** |")
        variants[label] = dict(mean=float(aall.mean()), dev=float(dev), ratio_IS=float(rI),
                               ratio_OOS=float(rO), p2=bool(rO >= 1.20),
                               cap=(float(cap) if cap is not None else None), n=int(len(aall)))
        return rO
    row("素（c112 の値）", ALL, cIS, cOOS)
    for q in (99, 95, 90):
        aw, cap = wins(ALL, q)
        iw = np.minimum(cIS, cap); ow = np.minimum(cOOS, cap)
        row(f"winsor {q}%（全体 cap {cap:.4f}）", aw, iw, ow, cap)
    for k in (1, 2, 3, 5):
        thr = srt[k-1]
        aall = ALL[ALL < thr]
        # 同じ閾値で各窓からも除外（上位 k 本がどちらの窓にあっても整合）
        ais = cIS[cIS < thr]; aoos = cOOS[cOOS < thr]
        row(f"上位 {k} 本除外（cost ≥ {thr:.4f} を除く）", aall, ais, aoos, thr)
    for q in (5, 10):
        row(f"{q}% トリム（上側のみ）", trim(ALL, q), trim(cIS, q), trim(cOOS, q))

    b1_broken = any(not v["p2"] for k, v in variants.items() if k != "素（c112 の値）")
    worst = max((abs(v["dev"]) for k, v in variants.items()
                 if k.startswith("winsor 95") or k.startswith("上位 5")), default=0.0)
    b2_broken = worst > 0.10
    P(f"\n- **B1 判定**: winsor/除外のどれかで OOS 歪み比が 1.20 未満 ⇒ "
      f"**{'BROKEN（P2 の PASS は裾依存）' if b1_broken else 'SURVIVED（P2 は裾に依らない）'}**")
    P(f"- **B2 判定**: winsor95 / 上位 5 本除外での見出し平均の乖離 最大 **{worst*100:.1f}%**（閾値 10%） ⇒ "
      f"**{'BROKEN' if b2_broken else 'SURVIVED'}**")

    # ---------- 歪みの出所（spread は定数か） ----------
    P("\n## 歪みの出所（c112 §4 の自己反証を数値で詰める: 歪みはスプレッドでなくシミュレーション部分か）")
    sp = np.array([c["spread"] for c in cc]); rk = np.array([c["risk"] for c in cc])
    slp = np.array([abs(c["slip"]) for c in cc])
    sls = np.array([(c["sl_slip"] if c["er"] == "SL" else 0.0) for c in cc])
    for nm, comp in (("spread/risk", sp/rk), ("|slip|/risk", slp/rk), ("sl_slip/risk(SLのみ加算)", sls/rk)):
        P(f"- {nm}: 平均 {comp.mean():.4f}  中央値 {np.median(comp):.4f}  平均/中央値 "
          f"{(comp.mean()/np.median(comp) if np.median(comp)>0 else float('nan')):.3f}×  "
          f"総コストへの寄与 **{100*comp.sum()/ALL.sum():.1f}%**")
    P(f"- 平均 cost の内訳: spread {100*(sp/rk).mean()/ALL.mean():.1f}% / slip {100*(slp/rk).mean()/ALL.mean():.1f}% "
      f"/ sl_slip {100*(sls/rk).mean()/ALL.mean():.1f}%")

    # ---------- B8 別の在外分割 ----------
    P("\n## B8 別の在外分割（c52 の最終 exit_time ではなく本数で切る）")
    order = sorted(cc, key=lambda c: c["exit_time"])
    P("| 分割 | 窓 | n | 平均 | 中央値 | 平均/中央値 | P2(≥1.20) |")
    P("|---|---|---|---|---|---|---|")
    b8 = {}
    for nsp in (2, 3, 4):
        idx = np.array_split(np.arange(len(order)), nsp)
        for j, ii in enumerate(idx):
            x = np.array([order[i]["cost"] for i in ii])
            r_ = x.mean()/np.median(x)
            P(f"| {nsp}分割 | W{j+1} | {len(x)} | {x.mean():.4f} | {np.median(x):.4f} | **{r_:.3f}×** | "
              f"**{'PASS' if r_>=1.20 else 'MISS'}** |")
            b8[f"{nsp}-{j+1}"] = dict(n=int(len(x)), mean=float(x.mean()), med=float(np.median(x)), ratio=float(r_))
    b8_broken = any(v["ratio"] < 1.20 for v in b8.values())
    P(f"- **B8 判定**: 等本数分割のどれかの窓で歪み比 < 1.20 ⇒ "
      f"**{'BROKEN（「両窓で安定」は c52 の切り方に依存）' if b8_broken else 'SURVIVED'}**")

    # ---------- iid bootstrap（B3 の比較対象） ----------
    B = 4000
    bs = rng.choice(ALL, size=(B, len(ALL)), replace=True).mean(axis=1)
    lo, hi = np.percentile(bs, [5, 95])
    P(f"\n## iid bootstrap（B3 のクラスタ版と比較するための基準）")
    P(f"- 平均 cost_R の 90% CI（iid・B={B}）= **[{lo:.4f}, {hi:.4f}]**（c112 公表 [0.0545, 0.0612] と整合: "
      f"{'YES' if abs(lo-0.0545)<0.002 and abs(hi-0.0612)<0.002 else 'NO'}）")
    P(f"- 0.0452（rf111 の申し送り＝中央値）は iid CI の {'内側' if lo <= 0.0452 <= hi else '**外側**'}")

    res.update(variants=variants, b1=bool(b1_broken), b2=bool(b2_broken), b2_worst=float(worst),
               b8=b8, b8_broken=bool(b8_broken), iid_ci=[float(lo), float(hi)],
               top_share={str(k): float(100*np.sort(ALL)[::-1][:k].sum()/ALL.sum()) for k in (1,2,5,10,20)},
               comp={"spread": float((sp/rk).mean()), "slip": float((slp/rk).mean()), "sl_slip": float((sls/rk).mean())})

P(f"\n実行 {time.time()-T0:.1f} s・読んだのは {LEDGER} のみ・書込 {OUT} / {JOUT}")
open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
json.dump(res, open(JOUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
