# -*- coding: utf-8 -*-
"""
rf112c (2026-12-15) — 反証レーン: c112 の母集団定数 0.0576R [0.0545,0.0612] をサバイバーシップで壊しに行く
============================================================================================================
事前固定 = data/rf112_prereg.md（B5）。
c112d は落ち 143 本の cost を **risk 十分位だけ**で再重み付けして 0.0577R を得た。だが `cost_R` は
**SL のときだけ `sl_slip_pt` を足す**（rf112a: sl_slip は平均コストの 12.1%・歪み 13.76×）。
落ちは TP 偏重（c112 2-2: 落ち TP82/SL60 vs 対象 TP171/SL226）＝ 出口種別の構成が違う。
⇒ 出口種別 × risk で層別し直し、さらに仮定を一切置かない Manski 型の上下界も出す。
衛生規則は scripts/c112a_cost_constant.py L25-81 の逐語コピー。台帳のみ。seed 20261215。
"""
import json, time, collections, math
from datetime import datetime, timezone
import numpy as np

T0 = time.time()
rng = np.random.default_rng(20261215)
LEDGER = "../setup_ledger.jsonl"
OUT = "data/rf112c_survivorship_break_result.md"
JOUT = "data/rf112c_survivorship_break.json"
lines = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); lines.append(s)

rows = [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]
st = {r["id"]: dict(r) for r in rows if r.get("kind") == "setup" and "id" in r}
for r in rows:
    if r.get("kind") == "update" and r.get("target") in st:
        for k, v in r.items():
            if k not in ("kind", "target"):
                st[r["target"]][k] = v
closed = []
for r in st.values():
    ra = r.get("reaccel") or {}
    er = ra.get("exit_reason")
    if not er: continue
    ent = ra.get("entry"); sl = ra.get("sl"); et = ra.get("exit_time")
    if ent is None or sl is None or et is None: continue
    ann_ok = r.get("exit_time") == et
    closed.append(dict(id=r["id"], er=er, R=ra.get("R"), exit_time=int(et),
                       risk=abs(float(ent)-float(sl)),
                       slip=r.get("slip_pt") if ann_ok else None,
                       sl_slip=r.get("sl_slip_pt") if ann_ok else None,
                       spread=r.get("spread_pt"), ann_ok=ann_ok))
def eligible(c):
    return c["slip"] is not None and c["spread"] is not None and (c["er"] != "SL" or c["sl_slip"] is not None)
keep = [c for c in closed if eligible(c)]
drop = [c for c in closed if not eligible(c)]
for c in keep:
    c["cost"] = (c["spread"] + abs(c["slip"]) + (c["sl_slip"] if c["er"] == "SL" else 0.0)) / c["risk"]
KC = np.array([c["cost"] for c in keep])
gate = abs(len(keep)-397) <= 3 and abs(len(drop)-143) <= 3 and abs(KC.mean()-0.0575) <= 0.0010
P(f"# rf112c — サバイバーシップで壊す（B5）  実行 {datetime.now().strftime('%Y-%m-%d %H:%M')}")
P(f"- closed {len(closed)}／対象 {len(keep)}（平均 {KC.mean():.4f}）／落ち {len(drop)}  **ゲート {'PASS' if gate else 'FAIL'}**")

if not gate:
    P("\n**ゲート FAIL ⇒ 判定しない。**")
    res = dict(gate=False)
else:
    # ---------- 構成差 ----------
    P("\n## 1. 対象と落ちの構成差（c112d が補正していない次元を探す）")
    P("| 群 | n | SL 比 | TP 比 | その他出口 | risk 中央値 | risk 平均 | 平均R |")
    P("|---|---|---|---|---|---|---|---|")
    comp = {}
    for nm, g in (("対象（cost_R あり）", keep), ("落ち（cost_R なし）", drop)):
        rr = [c["R"] for c in g if c["R"] is not None]
        P(f"| {nm} | {len(g)} | {np.mean([c['er']=='SL' for c in g]):.3f} | {np.mean([c['er']=='TP' for c in g]):.3f} "
          f"| {np.mean([c['er'] not in ('SL','TP') for c in g]):.3f} | {np.median([c['risk'] for c in g]):.2f} "
          f"| {np.mean([c['risk'] for c in g]):.2f} | {np.mean(rr):+.4f} |")
        comp[nm] = dict(n=len(g), sl=float(np.mean([c['er']=='SL' for c in g])),
                        tp=float(np.mean([c['er']=='TP' for c in g])),
                        risk_med=float(np.median([c['risk'] for c in g])), meanR=float(np.mean(rr)))
    P(f"- 出口種別の内訳: 対象 {dict(collections.Counter(c['er'] for c in keep))}／落ち {dict(collections.Counter(c['er'] for c in drop))}")

    # ---------- 対象側で cost が出口種別にどれだけ依存するか ----------
    P("\n## 2. なぜ出口種別が効くのか（cost_R は SL のときだけ sl_slip を足す）")
    P("| 出口 | n | 平均 cost_R | 中央値 | risk 中央値 |")
    P("|---|---|---|---|---|")
    for er in ("SL", "TP"):
        g = [c for c in keep if c["er"] == er]
        x = np.array([c["cost"] for c in g])
        P(f"| {er} | {len(g)} | **{x.mean():.4f}** | {np.median(x):.4f} | {np.median([c['risk'] for c in g]):.2f} |")
    g = [c for c in keep if c["er"] not in ("SL","TP")]
    if g:
        x = np.array([c["cost"] for c in g])
        P(f"| その他 | {len(g)} | **{x.mean():.4f}** | {np.median(x):.4f} | {np.median([c['risk'] for c in g]):.2f} |")
    slm = np.array([c["cost"] for c in keep if c["er"]=="SL"]).mean()
    nsm = np.array([c["cost"] for c in keep if c["er"]!="SL"]).mean()
    P(f"- **SL − 非SL = {slm-nsm:+.4f}R**（{slm/nsm:.2f}×）⇒ 出口構成が 0.57 → 0.42 に下がる落ち群では、"
      f"単純には {(0.42*slm+0.58*nsm) - (0.57*slm+0.43*nsm):+.4f}R だけ低く出るはず。")

    # ---------- B5 層別再重み付け ----------
    def strat_predict(keys_fn, nq):
        """keys_fn(c) -> 層キー。対象側の層平均を落ち側の層分布で重み付け。"""
        rk = np.array([c["risk"] for c in keep], float)
        qs = np.percentile(rk, np.linspace(0, 100, nq+1))[1:-1]
        def qidx(c): return int(np.searchsorted(qs, c["risk"]))
        cellmean = collections.defaultdict(list)
        for c in keep:
            cellmean[(keys_fn(c), qidx(c))].append(c["cost"])
        num = 0.0; den = 0; miss = 0
        for c in drop:
            k = (keys_fn(c), qidx(c))
            if k in cellmean and len(cellmean[k]) >= 3:
                num += float(np.mean(cellmean[k])); den += 1
            else:                                      # 層が空 ⇒ risk 層のみに後退
                k2 = qidx(c)
                pool = [v for (kk, q), vs in cellmean.items() if q == k2 for v in vs]
                if pool: num += float(np.mean(pool)); den += 1
                else: miss += 1
        return (num/den if den else float("nan")), den, miss

    P("\n## 3. B5 層別の付け替え（c112d の risk 十分位だけ → 出口種別 × risk）")
    P("| 層 | 落ちの予測平均 cost_R | 母集団 n540 の平均 | c112 の [0.0545, 0.0612] の中か |")
    P("|---|---|---|---|")
    preds = {}
    for nm, fn, nq in (("risk 十分位のみ（c112d の再現）", lambda c: 0, 10),
                       ("**出口種別（SL/非SL）× risk 五分位**", lambda c: c["er"] == "SL", 5),
                       ("出口種別（SL/TP/その他）× risk 五分位", lambda c: c["er"], 5),
                       ("出口種別のみ（risk 無視）", lambda c: c["er"] == "SL", 1)):
        pred, den, miss = strat_predict(fn, nq)
        pop = (len(keep)*KC.mean() + len(drop)*pred) / (len(keep)+len(drop))
        inside = 0.0545 <= pop <= 0.0612
        P(f"| {nm} | **{pred:.4f}**（付け {den}/{len(drop)}・層欠 {miss}） | **{pop:.4f}** | {'YES' if inside else '**NO**'} |")
        preds[nm] = dict(pred=float(pred), pop=float(pop), inside=bool(inside), matched=den, miss=miss)

    # ---------- 層内 bootstrap（出口種別込み） ----------
    key = lambda c: c["er"] == "SL"
    rk = np.array([c["risk"] for c in keep], float)
    qs = np.percentile(rk, np.linspace(0, 100, 6))[1:-1]
    cell = collections.defaultdict(list)
    for c in keep:
        cell[(key(c), int(np.searchsorted(qs, c["risk"])))].append(c["cost"])
    dropk = [(key(c), int(np.searchsorted(qs, c["risk"]))) for c in drop]
    B = 2000; bs = np.empty(B)
    cellarr = {k: np.array(v) for k, v in cell.items()}
    pools = {q: np.array([v for (kk, qq), vs in cell.items() if qq == q for v in vs]) for q in range(5)}
    for b in range(B):
        rs = {k: rng.choice(v, size=len(v), replace=True) for k, v in cellarr.items()}
        kept_mean = np.concatenate(list(rs.values())).mean()
        tot = 0.0; n = 0
        for k in dropk:
            if k in rs and len(rs[k]) >= 3: tot += rs[k].mean(); n += 1
            else:
                pl = pools[k[1]]
                tot += rng.choice(pl, size=len(pl), replace=True).mean(); n += 1
        bs[b] = (len(keep)*kept_mean + len(drop)*(tot/n)) / (len(keep)+len(drop))
    lo, hi = np.percentile(bs, [5, 95])
    P(f"\n- 出口種別 × risk 五分位・層内 bootstrap B={B}: 母集団平均 **{bs.mean():.4f}R・90% [{lo:.4f}, {hi:.4f}]**")
    P(f"  （c112d の公表 **0.0576R [0.0545, 0.0612]** と比較: 点推定 Δ **{bs.mean()-0.0576:+.4f}R**・"
      f"区間は {'重なる' if not (hi < 0.0545 or lo > 0.0612) else '**重ならない**'}）")

    # ---------- Manski 型の上下界（仮定ゼロ） ----------
    P("\n## 4. 仮定を置かない上下界（落ち 143 本の cost は一切観測されていない）")
    P("| 落ち 143 本の cost に置く仮定 | 母集団 n540 の平均 |")
    P("|---|---|")
    bnds = {}
    for nm, v in (("対象の p10", np.percentile(KC, 10)), ("対象の p25", np.percentile(KC, 25)),
                  ("対象の中央値", np.median(KC)), ("対象の平均（= c112d の答えとほぼ同じ）", KC.mean()),
                  ("対象の p75", np.percentile(KC, 75)), ("対象の p90", np.percentile(KC, 90)),
                  ("対象の最小", KC.min()), ("対象の最大", KC.max())):
        pop = (len(keep)*KC.mean() + len(drop)*v)/(len(keep)+len(drop))
        P(f"| {nm} = {v:.4f} | **{pop:.4f}** |")
        bnds[nm] = float(pop)
    P(f"- **仮定ゼロの区間（落ちが対象の min〜max のどこかにある）= [{bnds['対象の最小']:.4f}, {bnds['対象の最大']:.4f}]R** "
      f"＝ c112 の公表 CI [0.0545, 0.0612] の **{(bnds['対象の最大']-bnds['対象の最小'])/(0.0612-0.0545):.0f}× 幅**。")
    P(f"- 現実的な帯（落ちが p25〜p75）= [{bnds['対象の p25']:.4f}, {bnds['対象の p75']:.4f}]R。")

    # ---------- 判定 ----------
    b5_broken = (not preds["**出口種別（SL/非SL）× risk 五分位**"]["inside"]) or (hi < 0.0545 or lo > 0.0612)
    P(f"\n- **B5 判定**: 出口種別込みの母集団推定が c112 の [0.0545, 0.0612] の外か ⇒ "
      f"**{'BROKEN' if b5_broken else 'SURVIVED（出口構成を補正しても母集団定数は動かない）'}**")

    res = dict(gate=True, comp=comp, sl_mean=float(slm), nonsl_mean=float(nsm), preds=preds,
               boot=dict(mean=float(bs.mean()), ci=[float(lo), float(hi)]), bounds=bnds, b5=bool(b5_broken))

P(f"\n実行 {time.time()-T0:.1f} s・読んだのは {LEDGER} のみ・書込 {OUT} / {JOUT}")
open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
json.dump(res, open(JOUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
