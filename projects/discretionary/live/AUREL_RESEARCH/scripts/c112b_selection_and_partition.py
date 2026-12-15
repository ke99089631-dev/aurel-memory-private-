# -*- coding: utf-8 -*-
"""
cycle112b (2026-12-15) — c112a が自分で発火させた 2 つの宿題の完遂
=================================================================
(1) **K-g が発火した**（事前固定 §5 K-g: 「欠落が高R／低R に偏っていれば cost_R 標本自体が選択バイアスを持つ」）
    ⇒ 落ちた 143 本（平均R +0.3386）vs 対象 397 本（平均R +0.0412）。事前固定が指定した診断を完遂する。
(2) **c112a の K-d プラセボは無効だった（自己発見・自己減点）**: 判定 3 セル IS/pre/post は**互いに排反でない**
    （IS は pre をほぼ含み、post は IS と OOS に跨る）。置換の slice が配列長 397 を超え、3 群目が空 → nan。
    Python の max()/min() は nan を黙って読み飛ばすので、実際には「282 vs 115 の 2 群」を検定していた。
    ⇒ **排反な分割（pre / mid / OOS）で引き直す**。これは事前固定の「P3 の帰無を置換で壊す」の正しい実装。
    なお「入れ子を独立セルとして数える」は rf110 K3・rf111 K5 が 2 サイクル連続で登記した欠陥と**同型**で、
    本サイクルは**自分の事前固定の中で三度目をやった**。これを §4 に登記する。
(3) 付随して、c111/rf111 の会計が乗る「台帳全体 gross にセル定数を引く」形の正しい数字と n* を出す。
台帳のみ。新規 M5 scan ゼロ・新規 path cache ゼロ。seed 20261215。判定外の探索は「事後」と明記する。
"""
import json, time, collections, math
from datetime import datetime, timezone
import numpy as np

T0 = time.time()
rng = np.random.default_rng(20261215)
LEDGER = "../setup_ledger.jsonl"
OUT = "data/c112b_selection_and_partition_result.md"
JOUT = "data/c112b_selection_and_partition.json"
C52_CUT = int(datetime(2026, 11, 18, 17, 25, tzinfo=timezone.utc).timestamp())
C25_CUT = int(datetime(2026, 11,  9, 23, 59, tzinfo=timezone.utc).timestamp())
lines = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); lines.append(s)

rows = [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]
st = {r["id"]: dict(r) for r in rows if r.get("kind") == "setup" and "id" in r}
for r in rows:
    if r.get("kind") == "update" and r.get("target") in st:
        for k, v in r.items():
            if k not in ("kind", "target"): st[r["target"]][k] = v
fin = list(st.values())
P(f"# c112b 選択バイアスと排反分割（c112a の自己減点の修復）— 実行 {datetime.now().strftime('%Y-%m-%d %H:%M')}")

closed = []
for r in fin:
    ra = r.get("reaccel") or {}
    er = ra.get("exit_reason")
    if not er: continue
    ent, sl, et = ra.get("entry"), ra.get("sl"), ra.get("exit_time")
    if ent is None or sl is None or et is None: continue
    ann_ok = r.get("exit_time") == et
    closed.append(dict(id=r["id"], er=er, R=ra.get("R"), exit_time=int(et),
                       entry_time=int(ra.get("entry_time")) if ra.get("entry_time") else None,
                       risk=abs(float(ent)-float(sl)), side=r.get("side"),
                       slip=r.get("slip_pt") if ann_ok else None,
                       sl_slip=r.get("sl_slip_pt") if ann_ok else None,
                       spread=r.get("spread_pt"), ann_ok=ann_ok,
                       top_er=r.get("exit_reason"), chase=bool(r.get("chase")),
                       mfe=ra.get("mfe_R"), mae=ra.get("mae_R"), hold=ra.get("hold_bars")))
def eligible(c):
    return c["slip"] is not None and c["spread"] is not None and (c["er"] != "SL" or c["sl_slip"] is not None)
for c in closed:
    c["elig"] = eligible(c)
    if c["elig"]:
        c["cost"] = (c["spread"] + abs(c["slip"]) + (c["sl_slip"] if c["er"] == "SL" else 0.0)) / c["risk"]
cc = [c for c in closed if c["elig"]]; ex = [c for c in closed if not c["elig"]]
P(f"closed {len(closed)} / cost_R 対象 {len(cc)} / 落ち {len(ex)}")

def welch(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    se = math.sqrt(a.var(ddof=1)/len(a) + b.var(ddof=1)/len(b))
    return a.mean()-b.mean(), (a.mean()-b.mean())/se if se > 0 else float("nan"), 2*se
def spearman(x, y):
    rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(y)); return float(np.corrcoef(rx, ry)[0,1])

# ============ (1) K-g の完遂: 落ちた本は何者か ============
P("\n## 1. K-g の完遂 — 落ちた 143 本の正体と、それが定数に入れるバイアス")
P(f"- 落ちた本の exit_reason（reaccel 側）: {dict(collections.Counter(c['er'] for c in ex))}")
P(f"- 落ちた本の top-level exit_reason: {dict(collections.Counter(str(c['top_er']) for c in ex))}")
P(f"- 落ちた本の chase フラグ: {dict(collections.Counter(c['chase'] for c in ex))}  ／ 対象側: {dict(collections.Counter(c['chase'] for c in cc))}")
P(f"- 対象の exit_reason: {dict(collections.Counter(c['er'] for c in cc))}")
for nm, g in (("対象 n%d" % len(cc), cc), ("落ち n%d" % len(ex), ex)):
    R = np.array([c["R"] for c in g if c["R"] is not None], float)
    P(f"- {nm}: 平均R {R.mean():+.4f} 中央値R {np.median(R):+.4f} 勝率(R>0) {np.mean(R>0):.3f} "
      f"max {R.max():+.2f} hold 中央値 {np.median([c['hold'] for c in g if c['hold'] is not None]):.0f} risk 中央値 {np.median([c['risk'] for c in g]):.2f}")
d, t, m = welch([c["R"] for c in cc if c["R"] is not None], [c["R"] for c in ex if c["R"] is not None])
P(f"- **Δ平均R(対象 − 落ち) {d:+.4f}  Welch t {t:+.2f}  MDE(2se) {m:.4f}** ⇒ "
  f"{'|Δ|>MDE ＝ 選択は R に関して非ランダム' if abs(d) > m else '|Δ|<MDE ＝ 判別できない'}（K-e: 強いと書けるのは |t|>2.64）")

# ★ 落ちた本にも測れる唯一の成分 = spread/risk（spread_pt は ann_ok と無関係に top-level にある）
P("\n### 1-2. 落ちた本にも測れる成分（spread/risk）で選択バイアスを直接検定する")
a = [c["spread"]/c["risk"] for c in cc if c["spread"] is not None]
b = [c["spread"]/c["risk"] for c in ex if c["spread"] is not None]
P(f"- spread_pt あり: 対象 {len(a)} / 落ち {len(b)}")
if len(b) >= 10:
    d2, t2, m2 = welch(a, b)
    P(f"- spread/risk 平均: 対象 **{np.mean(a):.4f}R** vs 落ち **{np.mean(b):.4f}R**  Δ {d2:+.4f}  t {t2:+.2f}  MDE {m2:.4f}")
    P(f"  中央値: 対象 {np.median(a):.4f} vs 落ち {np.median(b):.4f}／risk 中央値 対象 {np.median([c['risk'] for c in cc]):.2f} vs 落ち {np.median([c['risk'] for c in ex if c['spread'] is not None]):.2f}")
    bias_ratio = np.mean(b)/np.mean(a)
    P(f"- ⇒ **落ちた本の spread 成分は対象の {bias_ratio:.3f}×**。cost_R 全体が同じ比で歪むと仮定すると、"
      f"台帳全体に当てるべき平均コストは {np.mean([c['cost'] for c in cc]):.4f} → **{np.mean([c['cost'] for c in cc])*(len(a)+len(b)*bias_ratio)/(len(a)+len(b)):.4f}R**（加重）")
else:
    bias_ratio = float("nan"); P("- 落ち側に spread_pt が足りず検定不能")

# cost_R と R は独立か（独立なら「全体 gross − 平均コスト」は正当）
P("\n### 1-3. cost_R は R と独立か（独立でなければ『全体 gross − 定数』が壊れる）")
g = [c for c in cc if c["R"] is not None]
co = np.array([c["cost"] for c in g]); R = np.array([c["R"] for c in g], float)
P(f"- ρ_s(cost_R, R) = **{spearman(co, R):+.3f}** (n {len(g)})／Pearson {np.corrcoef(co, R)[0,1]:+.3f}")
qs = np.quantile(co, [0.2, 0.4, 0.6, 0.8])
P("| cost_R 五分位 | n | 平均 cost_R | 平均R | 平均 net(本ごと) |")
P("|---|---|---|---|---|")
for i in range(5):
    lo = -1e9 if i == 0 else qs[i-1]; hi = 1e9 if i == 4 else qs[i]
    sub = [c for c in g if lo <= c["cost"] < hi] if i < 4 else [c for c in g if c["cost"] >= qs[3]]
    if i == 0: sub = [c for c in g if c["cost"] < qs[0]]
    if not sub: continue
    x = np.array([c["cost"] for c in sub]); y = np.array([c["R"] for c in sub], float)
    P(f"| Q{i+1} | {len(sub)} | {x.mean():.4f} | {y.mean():+.4f} | {(y-x).mean():+.4f} |")

# ============ (2) 排反分割で P3 を引き直す ============
P("\n## 2. P3 の引き直し（**排反**な 3 分割 pre / mid / OOS）— c112a の K-d は無効だった")
pre = [c for c in cc if c["exit_time"] <= C25_CUT]
mid = [c for c in cc if C25_CUT < c["exit_time"] <= C52_CUT]
oos = [c for c in cc if c["exit_time"] > C52_CUT]
part = dict(pre=pre, mid=mid, OOS=oos)
P(f"- 排反性の確認: {len(pre)}+{len(mid)}+{len(oos)} = {len(pre)+len(mid)+len(oos)} （cost_R 対象 {len(cc)}）")
P("| セル | n | 平均 cost_R | 中央値 | 平均/中央値 | risk 中央値 | 分子USD 平均 | SL 比 |")
P("|---|---|---|---|---|---|---|---|")
for k, gg in part.items():
    x = np.array([c["cost"] for c in gg])
    nu = np.array([c["spread"]+abs(c["slip"])+(c["sl_slip"] if c["er"]=="SL" else 0.0) for c in gg])
    P(f"| {k} | {len(gg)} | **{x.mean():.4f}** | {np.median(x):.4f} | {x.mean()/np.median(x):.2f}× "
      f"| {np.median([c['risk'] for c in gg]):.2f} | {nu.mean():.3f} | {np.mean([c['er']=='SL' for c in gg]):.2f} |")
means = [np.mean([c["cost"] for c in gg]) for gg in part.values()]
obs = max(means)/min(means)
sizes = [len(gg) for gg in part.values()]
allc = np.array([c["cost"] for c in cc])
assert sum(sizes) == len(allc), "排反分割になっていない"
sims = []
for _ in range(4000):
    pm = rng.permutation(allc); i = 0; ms = []
    for s in sizes:
        ms.append(pm[i:i+s].mean()); i += s
    sims.append(max(ms)/min(ms))
sims = np.array(sims); lo, hi = np.percentile(sims, [5, 95]); pperm = (np.sum(sims >= obs)+1)/4001
P(f"- **K-d'（正しい置換・B=4000・排反 3 群・slice は全長を使い切る）**: 観測 max/min **{obs:.3f}×** "
  f"／置換 90% 区間 [{lo:.3f}, {hi:.3f}]・中央値 {np.median(sims):.3f}・置換 p(片側) **{pperm:.4f}**")
p3b = obs >= 1.15 and not (lo <= obs <= hi)
P(f"- 事前固定の基準（max/min ≥ 1.15 ∧ 置換区間の外側）⇒ **P3（引き直し） = {'PASS' if p3b else 'MISS'}**")
for a_, b_ in (("mid", "pre"), ("OOS", "pre"), ("OOS", "mid")):
    d3, t3, m3 = welch([c["cost"] for c in part[a_]], [c["cost"] for c in part[b_]])
    P(f"  - {a_} − {b_}: Δ {d3:+.4f}  t {t3:+.2f}  MDE {m3:.4f}  {'（|t|>2.64 ＝ 強い）' if abs(t3)>2.64 else ''}")

# ============ (3) 正しい会計: 台帳全体 gross に平均コストを当てる ============
P("\n## 3. 会計の正本（事後・判定外）— 台帳全体 n540 の gross に『平均』コストを当てる")
allR = [c["R"] for c in closed if c["R"] is not None]
P(f"- 台帳 reaccel closed n {len(allR)} gross 平均R **{np.mean(allR):+.4f}**（rf111 の +0.1200 と照合）")
MEANC = float(np.mean([c["cost"] for c in cc]))
P("| 引く定数 | 由来 | 推定量 | 台帳全体 net | post(≤/>11-09 の post) net |")
P("|---|---|---|---|---|")
postR = [c["R"] for c in closed if c["R"] is not None and c["exit_time"] > C25_CUT]
preR = [c["R"] for c in closed if c["R"] is not None and c["exit_time"] <= C25_CUT]
for nm, src, est, v in (("0.0306", "c25", "中央値", 0.0306), ("0.0452", "c52/rf111 申し送り", "中央値", 0.0452),
                        ("0.0579", "c52", "**平均**", 0.0579), (f"{MEANC:.4f}", "c112（n397・IS+OOS）", "**平均**", MEANC),
                        (f"{2*MEANC:.4f}", "c112 ×2（補遺 C）", "平均", 2*MEANC)):
    P(f"| {nm}R | {src} | {est} | {np.mean(allR)-v:+.4f} | {np.mean(postR)-v:+.4f} |")
P(f"- 参考: pre net（{MEANC:.4f} 控除） {np.mean(preR)-MEANC:+.4f}（n {len(preR)}）")
P(f"- **0.0306 → {MEANC:.4f} は {MEANC/0.0306:.2f}×**（rf111 の 1.48× ＝ 中央値への更新 ＋ 本サイクルの 1.26× ＝ 中央値→平均）")

GRID = [100, 200, 300, 500, 750, 1000, 1500, 2000, 3000, 5000, 7500, 10000, 20000, 50000]
def nstar(Rv):
    Rv = np.asarray(Rv, float); m, sd = Rv.mean(), Rv.std(ddof=1); found = None
    for n in GRID:
        B = 1500 if n <= 2000 else 400
        p = float((rng.choice(Rv, size=(B, n), replace=True).sum(axis=1) > 0).mean())
        if found is None and p >= 0.95: found = n
    return m, sd, ((1.645*sd/m)**2 if m > 0 else float("inf")), found
P("\n### 3-2. H111-C の前向きゲートを正しい推定量で引き直す（c111 版は定数誤りで無効）")
P("| 入力（台帳全体 n540） | 平均 | sd | n*(95%) | 解析近似 | 週38本換算 |")
P("|---|---|---|---|---|---|")
nst = {}
for nm, v in (("net −0.0306（c111 が凍結）", 0.0306), ("net −0.0452（rf111 申し送り・中央値）", 0.0452),
              (f"**net −{MEANC:.4f}（c112・平均＝正しい推定量）**", MEANC), (f"net −{2*MEANC:.4f}（コスト倍）", 2*MEANC)):
    m, sd, ap, fd = nstar(np.array(allR, float) - v)
    P(f"| {nm} | {m:+.4f} | {sd:.3f} | **{fd if fd else '>50000'}** | {ap:.0f} | {(fd/38 if fd else float('nan')):.1f} 週 |")
    nst[nm] = dict(mu=float(m), sd=float(sd), approx=float(ap), nstar=fd)

res = dict(n_closed=len(closed), n_cc=len(cc), n_ex=len(ex),
           kg=dict(dR=float(d), t=float(t), mde=float(m), bias_ratio=float(bias_ratio)),
           rho_cost_R=spearman(co, R),
           partition={k: dict(n=len(gg), mean=float(np.mean([c["cost"] for c in gg])),
                              med=float(np.median([c["cost"] for c in gg]))) for k, gg in part.items()},
           p3b=dict(obs=float(obs), lo=float(lo), hi=float(hi), p=float(pperm), verdict=bool(p3b)),
           mean_cost=MEANC, gross_all=float(np.mean(allR)), nstar=nst)
P(f"\n実行 {time.time()-T0:.1f} s・読んだのは {LEDGER} のみ・書込 {OUT} / {JOUT}")
open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
json.dump(res, open(JOUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
