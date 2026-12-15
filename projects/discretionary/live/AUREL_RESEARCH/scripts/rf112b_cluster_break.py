# -*- coding: utf-8 -*-
"""
rf112b (2026-12-15) — 反証レーン: c112 の CI とドリフト不在を「独立性」で壊しに行く
====================================================================================
事前固定 = data/rf112_prereg.md（B3 / B4 / K-p / K-m）。
c112 は 397 本を独立標本として扱った（iid bootstrap・Welch t）。だが cost_R の分子は
同一日・同一セッションで共有される spread スナップショット（96% が 0.15/0.16 の 2 値）に乗る。
日/週クラスタ bootstrap と日ブロック置換で引き直す。
衛生規則は scripts/c112a_cost_constant.py L25-81 の逐語コピー。台帳のみ。seed 20261215。
"""
import json, time, collections, math
from datetime import datetime, timezone
import numpy as np

T0 = time.time()
rng = np.random.default_rng(20261215)
LEDGER = "../setup_ledger.jsonl"
OUT = "data/rf112b_cluster_break_result.md"
JOUT = "data/rf112b_cluster_break.json"
C52_CUT = int(datetime(2026, 11, 18, 17, 25, tzinfo=timezone.utc).timestamp())
C25_CUT = int(datetime(2026, 11,  9, 23, 59, tzinfo=timezone.utc).timestamp())
lines = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); lines.append(s)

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
closed = []
for r in st.values():
    ra = r.get("reaccel") or {}
    er = ra.get("exit_reason")
    if not er: continue
    ent = ra.get("entry"); sl = ra.get("sl"); et = ra.get("exit_time"); en_t = ra.get("entry_time")
    if ent is None or sl is None or et is None: continue
    ann_ok = r.get("exit_time") == et
    closed.append(dict(id=r["id"], er=er, R=ra.get("R"), exit_time=int(et),
                       entry_time=int(en_t) if en_t else None,
                       risk=abs(float(ent)-float(sl)),
                       slip=r.get("slip_pt") if ann_ok else None,
                       sl_slip=r.get("sl_slip_pt") if ann_ok else None,
                       spread=r.get("spread_pt"), ann_ok=ann_ok))
def eligible(c):
    return c["slip"] is not None and c["spread"] is not None and (c["er"] != "SL" or c["sl_slip"] is not None)
cc = [c for c in closed if eligible(c)]
for c in cc:
    c["cost"] = (c["spread"] + abs(c["slip"]) + (c["sl_slip"] if c["er"] == "SL" else 0.0)) / c["risk"]
    t = c["entry_time"] or c["exit_time"]
    c["day"] = datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d")
    c["week"] = datetime.fromtimestamp(t, timezone.utc).strftime("%G-W%V")

ALL = np.array([c["cost"] for c in cc])
gate = abs(len(cc) - 397) <= 3 and abs(ALL.mean() - 0.0575) <= 0.0010
P(f"# rf112b — 独立性で壊す（B3/B4・K-p）  実行 {datetime.now().strftime('%Y-%m-%d %H:%M')}")
P(f"- cost_R 対象 n {len(cc)}  平均 {ALL.mean():.4f}  **ゲート {'PASS' if gate else 'FAIL'}**")

days = collections.defaultdict(list); weeks = collections.defaultdict(list)
for i, c in enumerate(cc):
    days[c["day"]].append(i); weeks[c["week"]].append(i)
P(f"- クラスタ: 日 **{len(days)}** 個（1 日あたり中央値 {np.median([len(v) for v in days.values()]):.0f} 本・最大 {max(len(v) for v in days.values())} 本）"
  f"／ 週 **{len(weeks)}** 個（中央値 {np.median([len(v) for v in weeks.values()]):.0f} 本）")

def icc(groups, x):
    """1元配置 ANOVA 型の ICC（クラスタ内相関）"""
    gs = [np.asarray([x[i] for i in v], float) for v in groups.values() if len(v) >= 1]
    k = len(gs); n = sum(len(g) for g in gs)
    gm = x.mean()
    msb = sum(len(g)*(g.mean()-gm)**2 for g in gs) / (k-1)
    msw = sum(((g-g.mean())**2).sum() for g in gs) / (n-k)
    n0 = (n - sum(len(g)**2 for g in gs)/n) / (k-1)
    return (msb - msw) / (msb + (n0-1)*msw), n0

def cluster_boot(groups, x, B=4000):
    keys = list(groups.keys())
    idx = [np.asarray(groups[k]) for k in keys]
    out = np.empty(B)
    for b in range(B):
        pick = rng.integers(0, len(idx), len(idx))
        sel = np.concatenate([idx[p] for p in pick])
        out[b] = x[sel].mean()
    return out

if not gate:
    P("\n**ゲート FAIL ⇒ 判定しない。**")
    res = dict(gate=False)
else:
    # ---------- iid 基準 ----------
    B = 4000
    bs_iid = rng.choice(ALL, size=(B, len(ALL)), replace=True).mean(axis=1)
    lo_i, hi_i = np.percentile(bs_iid, [5, 95])

    P("\n## B3 クラスタ bootstrap（c112 の iid CI と比べる）")
    P("| 再標本単位 | クラスタ数 | ICC | 90% CI | 幅 | iid 比（幅） | 0.0452 を含む | 0.0545 以下か |")
    P("|---|---|---|---|---|---|---|---|")
    P(f"| 本（iid・c112 と同じ） | {len(ALL)} | — | [{lo_i:.4f}, {hi_i:.4f}] | {hi_i-lo_i:.4f} | 1.00× | "
      f"{'YES' if lo_i<=0.0452<=hi_i else 'no'} | {'YES' if lo_i<=0.0545 else 'no'} |")
    out = dict(iid=[float(lo_i), float(hi_i)])
    for nm, g in (("日", days), ("週", weeks)):
        r_icc, n0 = icc(g, ALL)
        bs = cluster_boot(g, ALL, B)
        lo, hi = np.percentile(bs, [5, 95])
        deff = ((hi-lo)/(hi_i-lo_i))**2
        P(f"| **{nm}クラスタ** | {len(g)} | {r_icc:+.3f} | **[{lo:.4f}, {hi:.4f}]** | {hi-lo:.4f} | "
          f"**{(hi-lo)/(hi_i-lo_i):.2f}×** | **{'YES' if lo<=0.0452<=hi else 'no'}** | {'YES' if lo<=0.0545 else 'no'} |")
        out[nm] = dict(k=len(g), icc=float(r_icc), ci=[float(lo), float(hi)],
                       deff_var=float(deff), contains_0452=bool(lo <= 0.0452 <= hi))
    b3_broken = out["日"]["contains_0452"] or out["週"]["contains_0452"]
    P(f"- **B3 判定**: 日/週クラスタ CI が 0.0452 を含むか ⇒ "
      f"**{'BROKEN' if b3_broken else 'SURVIVED（0.0575 と 0.0452 はクラスタ補正後も区別できる）'}**")
    P(f"- 参考: c112 公表 CI [0.0545, 0.0612]（`c112d` の層内 bootstrap）は iid 版 [{lo_i:.4f}, {hi_i:.4f}] より "
      f"**{((hi_i-lo_i)/(0.0612-0.0545)):.2f}× 狭い** ＝ 層内再標本は層の割付を固定するぶん分散を落としている。")

    # ---------- K-p プラセボ ----------
    P("\n## K-p プラセボ（クラスタ推定のコードが正しいかの検査）")
    sh = ALL.copy(); rng.shuffle(sh)
    r_icc_s, _ = icc(days, sh)
    bs_s = cluster_boot(days, sh, 2000)
    lo_s, hi_s = np.percentile(bs_s, [5, 95])
    P(f"- cost_R を本間でランダム置換（日クラスタの中身を無作為化）: ICC **{r_icc_s:+.3f}**（素 {out['日']['icc']:+.3f}）"
      f"／ CI 幅比 **{(hi_s-lo_s)/(hi_i-lo_i):.2f}×**（素 {(out['日']['ci'][1]-out['日']['ci'][0])/(hi_i-lo_i):.2f}×）")
    ok_p = abs((hi_s-lo_s)/(hi_i-lo_i) - 1.0) <= 0.15
    P(f"- **K-p: {'PASS（置換で design effect が 1 に戻る ⇒ B3 の判定は有効）' if ok_p else 'FAIL（クラスタ推定が壊れている ⇒ B3 は INCONCLUSIVE）'}**")

    # ---------- B4 日ブロック置換でドリフト再検定 ----------
    P("\n## B4 ドリフト不在（c112 の P1: Δ −0.0015R・Welch t −0.26）を日ブロック置換で引き直す")
    day_of = {k: (1 if max(cc[i]["exit_time"] for i in v) > C52_CUT else 0) for k, v in days.items()}
    dk = list(days.keys())
    n_oos_days = sum(day_of.values())
    obs = (ALL[np.concatenate([days[k] for k in dk if day_of[k] == 1])].mean()
           - ALL[np.concatenate([days[k] for k in dk if day_of[k] == 0])].mean())
    cnt = 0; sims = np.empty(4000)
    for b in range(4000):
        pm = rng.permutation(len(dk))
        g1 = [dk[i] for i in pm[:n_oos_days]]; g0 = [dk[i] for i in pm[n_oos_days:]]
        d = (ALL[np.concatenate([days[k] for k in g1])].mean()
             - ALL[np.concatenate([days[k] for k in g0])].mean())
        sims[b] = d; cnt += abs(d) >= abs(obs)
    pperm = (cnt+1)/4001
    lo_p, hi_p = np.percentile(sims, [5, 95])
    P(f"- 観測 Δ(OOS−IS) **{obs:+.4f}R**（日単位で窓に割付・OOS 日 {n_oos_days}/{len(dk)}）")
    P(f"- 日ブロック置換 B=4000: 両側 p **{pperm:.4f}**・帰無の 90% 区間 [{lo_p:+.4f}, {hi_p:+.4f}]"
      f"・帰無 sd {sims.std(ddof=1):.4f}（＝ 日ブロック MDE(2se) **{2*sims.std(ddof=1):.4f}**。c112 の iid MDE は 0.0115）")
    b4_broken = pperm <= 0.10
    P(f"- **B4 判定**: **{'BROKEN（ドリフトあり）' if b4_broken else 'SURVIVED（ドリフトは検出されない）'}** "
      f"— ただし分解能は iid 版の {2*sims.std(ddof=1)/0.0115:.2f}× に悪化しており、"
      f"**「動いていない」と言える範囲は ±{2*sims.std(ddof=1):.4f}R（定数の {100*2*sims.std(ddof=1)/0.0575:.0f}%）まで**。")

    # ---------- C4 の検査（時間切りは risk と無相関か） ----------
    P("\n## C4 の検査（c112「時間切りは risk と無相関だから定数控除でよい」）")
    P("| セル | n | 平均 cost | risk 中央値 | SL 比 | 平均/中央値 |")
    P("|---|---|---|---|---|---|")
    cells = dict(pre=[c for c in cc if c["exit_time"] <= C25_CUT],
                 mid=[c for c in cc if C25_CUT < c["exit_time"] <= C52_CUT],
                 OOS=[c for c in cc if c["exit_time"] > C52_CUT])
    assert sum(len(v) for v in cells.values()) == len(cc)
    c4 = {}
    for k, g in cells.items():
        x = np.array([c["cost"] for c in g])
        P(f"| {k} | {len(g)} | {x.mean():.4f} | {np.median([c['risk'] for c in g]):.2f} | "
          f"{np.mean([c['er']=='SL' for c in g]):.2f} | {x.mean()/np.median(x):.2f}× |")
        c4[k] = dict(n=len(g), mean=float(x.mean()), risk_med=float(np.median([c['risk'] for c in g])),
                     sl=float(np.mean([c['er']=='SL' for c in g])))
    # risk の窓間差の検定（Kruskal 代替＝置換）
    rk = np.array([c["risk"] for c in cc], float)
    lab = np.concatenate([np.full(len(cells[k]), i) for i, k in enumerate(("pre","mid","OOS"))])
    rk_ord = np.array([c["risk"] for k in ("pre","mid","OOS") for c in cells[k]], float)
    obs_r = max(rk_ord[lab==i].mean() for i in range(3)) / min(rk_ord[lab==i].mean() for i in range(3))
    cnt = 0
    for _ in range(4000):
        pm = rng.permutation(rk_ord)
        v = max(pm[lab==i].mean() for i in range(3)) / min(pm[lab==i].mean() for i in range(3))
        cnt += v >= obs_r
    p_rk = (cnt+1)/4001
    P(f"- **時間セル間の risk 平均 max/min = {obs_r:.3f}×・置換 p {p_rk:.4f}** ⇒ "
      f"{'**時間切りは risk と無相関ではない ⇒ C4 の前提が崩れる**' if p_rk <= 0.10 else '時間切りと risk の関連は検出されない ⇒ C4 の前提は保つ'}")

    res = dict(gate=True, n=len(cc), mean=float(ALL.mean()), ci=out, b3=bool(b3_broken),
               kp_ok=bool(ok_p), b4=dict(obs=float(obs), p=float(pperm), null_sd=float(sims.std(ddof=1)),
                                         mde=float(2*sims.std(ddof=1)), broken=bool(b4_broken)),
               c4=dict(cells=c4, risk_maxmin=float(obs_r), risk_p=float(p_rk)),
               clusters=dict(days=len(days), weeks=len(weeks)))

P(f"\n実行 {time.time()-T0:.1f} s・読んだのは {LEDGER} のみ・書込 {OUT} / {JOUT}")
open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
json.dump(res, open(JOUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
