# -*- coding: utf-8 -*-
"""
cycle112 (2026-12-15) — 【会計・深化＋メタ】本レーンの net-R が 1 年間乗ってきた 1 個のコスト定数を測り直す
==========================================================================================================
事前固定の正本 = data/c112_prereg.md（本スクリプトを書く前に執筆・以後未編集）。
rf111 §4 ★★ H111-E の実行。衛生規則は scripts/c52_sl_slip_clock_map.py L48-60 / L64-86 / L204-207 の逐語コピー。
台帳のみ。新規 M5 scan ゼロ・新規 path cache ゼロ。seed 20261215。
"""
import json, time, collections, math
from datetime import datetime, timezone
import numpy as np

T0 = time.time()
rng = np.random.default_rng(20261215)
LEDGER = "../setup_ledger.jsonl"
OUT = "data/c112a_cost_constant_result.md"
JOUT = "data/c112a_cost_constant.json"
C52_CUT = int(datetime(2026, 11, 18, 17, 25, tzinfo=timezone.utc).timestamp())   # c52 の最終 exit_time
C25_CUT = int(datetime(2026, 11,  9, 23, 59, tzinfo=timezone.utc).timestamp())   # c25/c52 の pre/post 切り
C111_POST_NET = 0.0392   # c111 が公表した post net（gross +0.0698 − 0.0306）
lines = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); lines.append(s)

# ---------- 台帳復元（c52 L48-60 逐語） ----------
rows = [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]
setups = [r for r in rows if r.get("kind") == "setup" and "id" in r]
st = {r["id"]: dict(r) for r in setups}
n_upd = 0
for r in rows:
    if r.get("kind") == "update":
        tid = r.get("target")
        if tid in st:
            n_upd += 1
            for k, v in r.items():
                if k not in ("kind", "target"):
                    st[tid][k] = v
fin = list(st.values())
P(f"# c112 コスト定数の測り直し（rf111 ★★ H111-E）— 実行 {datetime.now().strftime('%Y-%m-%d %H:%M')}")
P(f"rows {len(rows)} setup {len(setups)} update 適用 {n_upd}")

# ---------- 母集団（c52 L64-86 逐語） ----------
closed = []; n_top_only = 0; n_mismatch = 0; n_noann = 0
for r in fin:
    ra = r.get("reaccel") or {}
    if r.get("exit_reason") and not ra.get("exit_reason"):
        n_top_only += 1
    er = ra.get("exit_reason")
    if not er:
        continue
    ent = ra.get("entry"); sl = ra.get("sl"); et = ra.get("exit_time"); en_t = ra.get("entry_time")
    if ent is None or sl is None or et is None:
        continue
    ann_ok = r.get("exit_time") == et
    if r.get("exit_time") is None: n_noann += 1
    elif not ann_ok: n_mismatch += 1
    closed.append(dict(id=r["id"], er=er, R=ra.get("R"), exit_time=int(et),
                       entry_time=int(en_t) if en_t else None,
                       risk=abs(float(ent) - float(sl)), side=r.get("side"),
                       atr14=(r.get("features") or {}).get("atr14"),
                       slip=r.get("slip_pt") if ann_ok else None,
                       sl_slip=r.get("sl_slip_pt") if ann_ok else None,
                       spread=r.get("spread_pt"),
                       slip_src=r.get("slip_src") if ann_ok else None,
                       hold=ra.get("hold_bars"), ann_ok=ann_ok))
P(f"reaccel closed {len(closed)} 内訳 {dict(collections.Counter(c['er'] for c in closed))}")
P(f"衛生: top-level exit_reason のみ（chase の出口・除外） {n_top_only}／注釈なし {n_noann}・不一致（無効化） {n_mismatch}")
ts = [c["exit_time"] for c in closed]
P("exit_time 範囲 " + datetime.fromtimestamp(min(ts), timezone.utc).strftime("%Y-%m-%d %H:%M")
  + " → " + datetime.fromtimestamp(max(ts), timezone.utc).strftime("%Y-%m-%d %H:%M") + " UTC")

def cost_of(c):
    return (c["spread"] + abs(c["slip"]) + (c["sl_slip"] if c["er"] == "SL" else 0.0)) / c["risk"]
def num_of(c):   # 分子（USD）
    return c["spread"] + abs(c["slip"]) + (c["sl_slip"] if c["er"] == "SL" else 0.0)
def eligible(c):  # c52 L205 逐語
    return c["slip"] is not None and c["spread"] is not None and (c["er"] != "SL" or c["sl_slip"] is not None)

cc = [c for c in closed if eligible(c)]
for c in cc:
    c["cost"] = cost_of(c); c["num"] = num_of(c)

# ---------- K-g 落ちた本の理由別内訳 ----------
P("\n## K-g 母集団の中身（cost_R 対象から落ちた本の理由別・rf111 K6 の再発防止）")
drop = collections.Counter(); dropR = collections.defaultdict(list)
for c in closed:
    if eligible(c): continue
    if not c["ann_ok"]:
        k = "注釈不一致/なし（top-level exit_time ≠ reaccel）"
    elif c["spread"] is None:
        k = "spread_pt 欠落"
    elif c["slip"] is None:
        k = "slip_pt 欠落"
    else:
        k = "SL なのに sl_slip_pt 欠落"
    drop[k] += 1
    if c["R"] is not None: dropR[k].append(c["R"])
P(f"- closed {len(closed)} → cost_R 対象 **{len(cc)}**（落ち {len(closed)-len(cc)}）")
for k, v in drop.most_common():
    arr = dropR[k]
    P(f"  - {k}: n {v}  平均R {np.mean(arr):+.3f}" if arr else f"  - {k}: n {v}  （R なし）")
Rin = [c["R"] for c in cc if c["R"] is not None]
Rout = [c["R"] for c in closed if not eligible(c) and c["R"] is not None]
P(f"- **選択バイアス診断**: 対象 平均R {np.mean(Rin):+.4f} (n{len(Rin)}) vs 落ち 平均R {np.mean(Rout):+.4f} (n{len(Rout)})"
  f"  Δ {np.mean(Rin)-np.mean(Rout):+.4f}  MDE(2se) {2*math.sqrt(np.var(Rin,ddof=1)/len(Rin)+np.var(Rout,ddof=1)/len(Rout)):.4f}")

# ---------- §6 自己反証: slip_src と spread_pt の正体 ----------
P("\n## §6 自己反証の事前印字（この定数は測定値かモデル出力か）")
P(f"- slip_src 内訳（cost_R 対象）: {dict(collections.Counter(str(c['slip_src']) for c in cc))}")
sp = np.array([c["spread"] for c in cc], float)
P(f"- spread_pt の離散値: 種類 {len(set(np.round(sp,4)))} 個 / n {len(sp)}  上位: "
  + ", ".join(f"{v}:{n}" for v, n in collections.Counter(np.round(sp,3)).most_common(8)))
P(f"- spread_pt 中央値 {np.median(sp):.3f} 平均 {sp.mean():.3f} min {sp.min():.3f} max {sp.max():.3f} USD")

# ---------- 再現ゲート（K-a） ----------
IS = [c for c in cc if c["exit_time"] <= C52_CUT]
OOS = [c for c in cc if c["exit_time"] > C52_CUT]
cIS = np.array([c["cost"] for c in IS]); cOOS = np.array([c["cost"] for c in OOS])
P("\n## K-a 再現ゲート（c52 の n282・中央値 0.0452 を逐語コピーで再現できるか）")
P(f"- IS（exit_time ≤ 2026-11-18 17:25 UTC）n **{len(IS)}**（c52: 282・許容 ±3）"
  f"  中央値 **{np.median(cIS):.4f}**（c52: 0.0452・許容 ±0.0010）  平均 **{cIS.mean():.4f}**（c52: 0.0579）  p90 {np.percentile(cIS,90):.4f}")
gate = abs(len(IS) - 282) <= 3 and abs(np.median(cIS) - 0.0452) <= 0.0010
P(f"- **再現ゲート: {'PASS' if gate else 'FAIL'}**")

res = dict(gate=bool(gate), n_closed=len(closed), n_cc=len(cc),
           IS=dict(n=len(IS), med=float(np.median(cIS)), mean=float(cIS.mean())))

def mde(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    return 2*math.sqrt(a.var(ddof=1)/len(a) + b.var(ddof=1)/len(b))
def welch_t(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    se = math.sqrt(a.var(ddof=1)/len(a) + b.var(ddof=1)/len(b))
    return (a.mean()-b.mean())/se if se > 0 else float("nan")
def spearman(x, y):
    rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(y)); return float(np.corrcoef(rx, ry)[0,1])

if not gate:
    P("\n**再現に失敗したので事前固定 §3 に従い P1〜P6 の判定は行わない。**")
else:
    # ---------- P1 / P2 ----------
    P("\n## P1・P2 OOS（c52 が走った時点で存在しなかった本）")
    P(f"- OOS n **{len(OOS)}**  中央値 **{np.median(cOOS):.4f}R**  平均 **{cOOS.mean():.4f}R**  p90 {np.percentile(cOOS,90):.4f}  sd {cOOS.std(ddof=1):.4f}")
    P(f"- OOS exit_time 範囲 " + datetime.fromtimestamp(min(c['exit_time'] for c in OOS), timezone.utc).strftime("%Y-%m-%d")
      + " → " + datetime.fromtimestamp(max(c['exit_time'] for c in OOS), timezone.utc).strftime("%Y-%m-%d"))
    p1 = np.median(cOOS) >= 0.0452
    ratio_oos = cOOS.mean()/np.median(cOOS)
    p2 = ratio_oos >= 1.20
    P(f"- **P1**（OOS 中央値 ≥ 0.0452）: {np.median(cOOS):.4f} ⇒ **{'PASS' if p1 else 'MISS'}**")
    P(f"- **P2**（OOS 平均/中央値 ≥ 1.20）: {ratio_oos:.3f}×（IS は {cIS.mean()/np.median(cIS):.3f}×） ⇒ **{'PASS' if p2 else 'MISS'}**")
    P(f"- Δ(OOS−IS) 平均 {cOOS.mean()-cIS.mean():+.4f}R  Welch t {welch_t(cOOS,cIS):+.2f}  MDE(2se) {mde(cOOS,cIS):.4f}"
      f"  ／ K-b 検出力: OOS n {len(OOS)} {'≥60 ⇒ 判定可' if len(OOS)>=60 else '<60 ⇒ INCONCLUSIVE'}")
    P(f"- K-e 多重性(6 検定・Bonferroni 両側 0.05) ⇒ 「強い」と書けるのは |t| > **2.64**")

    # ---------- P3 / P4 セル依存 ----------
    PRE = [c for c in cc if c["exit_time"] <= C25_CUT]
    POST = [c for c in cc if c["exit_time"] > C25_CUT]
    cells = dict(IS=cIS, pre=np.array([c["cost"] for c in PRE]), post=np.array([c["cost"] for c in POST]), OOS=cOOS)
    P("\n## P3・P4 セル依存（定数 1 個で足りるか）")
    P("| セル | n | 平均 cost_R | 中央値 | 平均/中央値 | risk 中央値 | SL 比 |")
    P("|---|---|---|---|---|---|---|")
    grp = dict(IS=IS, pre=PRE, post=POST, OOS=OOS)
    for k in ("IS", "pre", "post", "OOS"):
        g = grp[k]; x = cells[k]
        P(f"| {k} | {len(g)} | **{x.mean():.4f}** | {np.median(x):.4f} | {x.mean()/np.median(x):.2f}× "
          f"| {np.median([c['risk'] for c in g]):.2f} | {np.mean([c['er']=='SL' for c in g]):.2f} |")
    jud = [cells[k].mean() for k in ("IS", "pre", "post") if len(cells[k]) >= 10]
    mm = max(jud)/min(jud)
    p3 = mm >= 1.15
    p4 = cells["post"].mean() > cells["pre"].mean()
    P(f"- **P3**（判定 3 セル IS/pre/post の平均 max/min ≥ 1.15）: **{mm:.3f}×** ⇒ **{'PASS' if p3 else 'MISS'}**")
    P(f"- **P4**（post > pre）: {cells['post'].mean():.4f} vs {cells['pre'].mean():.4f}  Δ {cells['post'].mean()-cells['pre'].mean():+.4f}"
      f"  Welch t {welch_t(cells['post'],cells['pre']):+.2f}  MDE {mde(cells['post'],cells['pre']):.4f} ⇒ **{'PASS' if p4 else 'MISS'}**")

    # ---------- K-d プラセボ ----------
    allc = np.array([c["cost"] for c in cc]); sizes = [len(cells[k]) for k in ("IS","pre","post")]
    obs = mm; cnt = 0; sims = []
    for _ in range(4000):
        pm = rng.permutation(allc); i = 0; ms = []
        for s in sizes:
            ms.append(pm[i:i+s].mean()); i += s
        v = max(ms)/min(ms); sims.append(v); cnt += v >= obs
    sims = np.array(sims); lo, hi = np.percentile(sims, [5, 95])
    pperm = (cnt+1)/4001
    inside = lo <= obs <= hi
    P(f"- **K-d プラセボ**（cost_R を本間でランダム置換 B=4000・同サイズ 3 群の max/min）: 観測 {obs:.3f}× "
      f"／置換 90% 区間 [{lo:.3f}, {hi:.3f}]・中央値 {np.median(sims):.3f}  置換 p(片側) **{pperm:.4f}** "
      f"⇒ {'**区間の内側 ⇒ P3 はノイズに降格**' if inside else '区間の外側 ⇒ P3 は置換帰無で説明されない'}")
    if inside: p3 = False

    # ---------- P5 機構 ----------
    P("\n## P5 機構（変動は分母 risk か分子 USD か）")
    co = np.array([c["cost"] for c in cc]); rk = np.array([c["risk"] for c in cc]); nu = np.array([c["num"] for c in cc])
    r_inv = spearman(co, 1.0/rk); r_num = spearman(co, nu)
    p5 = abs(r_inv) > abs(r_num)
    P(f"- ρ_s(cost_R, 1/risk) = **{r_inv:+.3f}**  ／ ρ_s(cost_R, 分子USD) = **{r_num:+.3f}**  (n {len(cc)}) ⇒ **{'PASS' if p5 else 'MISS'}**")
    P(f"- 参考: ρ_s(risk, 分子USD) {spearman(rk, nu):+.3f}／分子USD の変動係数 {nu.std(ddof=1)/nu.mean():.3f} vs risk の変動係数 {rk.std(ddof=1)/rk.mean():.3f}")
    P(f"- risk 中央値 IS {np.median([c['risk'] for c in IS]):.2f} → OOS {np.median([c['risk'] for c in OOS]):.2f} USD／"
      f"分子USD 中央値 IS {np.median([c['num'] for c in IS]):.3f} → OOS {np.median([c['num'] for c in OOS]):.3f}")
    # 分解: Δmean(cost) を分子寄与と分母寄与へ
    dn_ = (np.mean([c['num'] for c in OOS]) - np.mean([c['num'] for c in IS])) / np.mean([c['risk'] for c in IS])
    P(f"- 粗い分解（Δ平均cost ≈ Δ分子/risk_IS + 分母効果）: Δ分子寄与 {dn_:+.4f}R・残差（分母効果） {cOOS.mean()-cIS.mean()-dn_:+.4f}R")

    # ---------- P6 帰結・net 会計 ----------
    P("\n## P6・K-c 帰結（本ごとコストで引き直した net ＋ コスト倍）")
    # 台帳全体（cost_R 対象外も含む）の R は c111 のセル定義（gross）
    def netrow(g, label):
        x = np.array([c["cost"] for c in g]); R = np.array([c["R"] for c in g if c["R"] is not None], float)
        gg = [c for c in g if c["R"] is not None]
        per = np.array([c["R"] - c["cost"] for c in gg], float)
        per2 = np.array([c["R"] - 2*c["cost"] for c in gg], float)
        P(f"| {label} | {len(gg)} | {R.mean():+.4f} | {R.mean()-0.0306:+.4f} | {R.mean()-0.0452:+.4f} | "
          f"**{per.mean():+.4f}** | **{per2.mean():+.4f}** | {x.mean():.4f} |")
        return dict(n=len(gg), gross=float(R.mean()), net_0306=float(R.mean()-0.0306),
                    net_0452=float(R.mean()-0.0452), net_per=float(per.mean()), net_per2=float(per2.mean()),
                    cost_mean=float(x.mean()), per=per)
    P("| セル | n | gross | net −0.0306(c111) | net −0.0452(rf111 の申し送り=中央値) | **net 本ごと 1×** | **net 本ごと 2×** | セル平均cost |")
    P("|---|---|---|---|---|---|---|---|")
    rr = {}
    for k in ("IS", "pre", "post", "OOS"):
        rr[k] = netrow(grp[k], k)
    rr["all"] = netrow(cc, "cost_R 対象 全体")
    p6 = rr["post"]["net_per"] < C111_POST_NET
    P(f"- **P6**（post の本ごと net < c111 の +0.0392）: **{rr['post']['net_per']:+.4f}** ⇒ **{'PASS' if p6 else 'MISS'}**")
    P(f"  （補助・c111 の会計の直接の置換: post 全母集団の gross にセル平均 cost を引く形は上表 net 欄を参照）")

    # ---------- H111-C の n* 引き直し ----------
    P("\n## H111-C（c111 が凍結した前向きゲート）の n* を正しい定数で引き直す")
    GRID = [100, 200, 300, 500, 750, 1000, 1500, 2000, 3000, 5000, 7500, 10000]
    def nstar(R):
        m, sd = R.mean(), R.std(ddof=1); found = None
        for n in GRID:
            B = 2000 if n <= 2000 else 600
            p = float((rng.choice(R, size=(B, n), replace=True).sum(axis=1) > 0).mean())
            if found is None and p >= 0.95: found = n
        return m, sd, ((1.645*sd/m)**2 if m > 0 else float("inf")), found
    P("| 入力 | 平均 | sd | n*(95%) | 解析近似 | 週38本換算 |")
    P("|---|---|---|---|---|---|")
    nst = {}
    Rall_cc = np.array([c["R"] for c in cc if c["R"] is not None], float)
    for nm, arr in (("cost_R 対象全体 net −0.0306（c111 が凍結した定数）", Rall_cc - 0.0306),
                    ("cost_R 対象全体 net −0.0452（rf111 申し送り＝中央値）", Rall_cc - 0.0452),
                    ("**cost_R 対象全体 net 本ごと（＝正しい推定量）**", rr["all"]["per"]),
                    ("post net 本ごと", rr["post"]["per"])):
        m, sd, ap, fd = nstar(np.asarray(arr, float))
        wk = (fd/38 if fd else float('nan'))
        P(f"| {nm} | {m:+.4f} | {sd:.3f} | **{fd if fd else '>10000'}** | {ap:.0f} | {wk:.1f} 週 |")
        nst[nm] = dict(mu=float(m), sd=float(sd), approx=float(ap), nstar=fd)

    # ---------- 複合判定 ----------
    H = p2 and p3 and (p1 or p4)
    P("\n## 複合判定（事前固定 §4 の規則をそのまま適用）")
    P(f"- P1 {'PASS' if p1 else 'MISS'} / P2 {'PASS' if p2 else 'MISS'} / P3 {'PASS' if p3 else 'MISS'} / "
      f"P4 {'PASS' if p4 else 'MISS'} / P5 {'PASS' if p5 else 'MISS'} / P6 {'PASS' if p6 else 'MISS'}  ⇒ 的中 {sum([p1,p2,p3,p4,p5,p6])}/6")
    P(f"- **H112 = P2 ∧ P3 ∧ (P1 ∨ P4) = {'成立（TRUE）' if H else 'FALSE'}**")
    res.update(P1=bool(p1), P2=bool(p2), P3=bool(p3), P4=bool(p4), P5=bool(p5), P6=bool(p6), H112=bool(H),
               OOS=dict(n=len(OOS), med=float(np.median(cOOS)), mean=float(cOOS.mean()), ratio=float(ratio_oos)),
               cells={k: dict(n=len(grp[k]), mean=float(cells[k].mean()), med=float(np.median(cells[k]))) for k in cells},
               maxmin=float(mm), perm=dict(p=float(pperm), lo=float(lo), hi=float(hi), inside=bool(inside)),
               rho=dict(inv_risk=r_inv, num=r_num),
               net={k: {kk: vv for kk, vv in v.items() if kk != "per"} for k, v in rr.items()},
               nstar=nst)

P(f"\n実行 {time.time()-T0:.1f} s・読んだのは {LEDGER} のみ・書込 {OUT} / {JOUT}")
open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
json.dump(res, open(JOUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
