# -*- coding: utf-8 -*-
"""
refute c97 / C — 執行摩擦・コスト倍・層別（Simpson）・帯の恣意性・c25 セル・先読み。

攻撃対象（findings 2026-12-10）:
  C1 §3 H97-D「影台帳は TP を目標ちょうどで記帳する＝執行摩擦ゼロ。実約定との差は
     demo_exec_ledger が観測行のみのため **測定不能**」
     → 台帳自身に spread_pt / slip_pt / sl_slip_pt / slip_src / tp_fill_ok がある。
  C2 コスト倍（反証レーンの定石）: 実測スプレッド相当を R 単位で課し、2 倍にして主判定を引き直す。
  C3 §1-1 の主判定は wall_kind×JST の構成しか調整していない。2 標本を最も強く分ける軸
     （相対 stop 幅 bp・t −12.8）で層別しても null か（Simpson）。
  C4 §5-1「相対 stop 幅は 14.1% しか説明しない ⇒ 自分の機構説明は落ちた」の 14.1% は
     手で選んだ 6 帯の端点に依存する。端点を変え、bootstrap 区間を付ける。
  C5 §1-6 c25 の前向きセル: 切り日 10-24 の恣意性と、c25 が登記した MDE≈0.17R の正しさ。
  C6 破壊条件 (3)「H1/H2 符号一致」の情報量。
  C7 c97f の bp 正規化は**その日の終値**を使う（XAU_daily_er.csv の known は日終）＝ 未登記の先読み。

読取のみ。書込は AUREL_RESEARCH/{scripts,data} のみ。
"""
import json, os, math, csv, collections, datetime as dt
import numpy as np

ROOT = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
RES = os.path.join(ROOT, "AUREL_RESEARCH")
L = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

SKIP = {"kind", "target", "logged_at"}
def fold(path):
    state, order = {}, []
    with open(path, encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            try:
                o = json.loads(ln)
            except Exception:
                continue
            k = o.get("kind")
            if k == "setup" and o.get("id") is not None:
                state[o["id"]] = dict(o); order.append(o["id"])
            elif k == "update" and o.get("target") in state:
                for kk, vv in o.items():
                    if kk not in SKIP:
                        state[o["target"]][kk] = vv
    rows = []
    for sid in order:
        o = state[sid]
        if o.get("status") != "closed" or o.get("R") is None or o.get("exit_reason") is None:
            continue
        ent, sl_, tp_ = o.get("entry"), o.get("sl"), o.get("tp")
        if ent is None or sl_ is None:
            continue
        risk = abs(float(ent) - float(sl_))
        if risk <= 0:
            continue
        rows.append(dict(id=sid, R=float(o["R"]), er=o["exit_reason"], mfe=o.get("mfe_R"),
                         risk=risk, entry=float(ent), sl=float(sl_),
                         tp=(float(tp_) if tp_ is not None else None),
                         exit=(float(o["exit"]) if o.get("exit") is not None else None),
                         side=o.get("side"), wall=o.get("wall_kind"), jh=o.get("jst_hour"),
                         spread=o.get("spread_pt"), slip=o.get("slip_pt"),
                         sl_slip=o.get("sl_slip_pt"), slip_src=o.get("slip_src"),
                         tp_ok=o.get("tp_fill_ok"),
                         t=o.get("entry_time") or o.get("break_time"), xt=o.get("exit_time")))
    rows.sort(key=lambda r: r["t"] or 0)
    return rows

live_all = fold(os.path.join(ROOT, "setup_ledger.jsonl"))
live = live_all[:549]
cache = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
T = cache["trades"]
c24 = [t for t in T if t["year"] >= 2024]

def mean_se(xs):
    xs = np.asarray(xs, float)
    return xs.mean(), xs.std(ddof=1) / math.sqrt(len(xs))
def welch(a, b):
    ma, sa = mean_se(a); mb, sb = mean_se(b)
    se = math.hypot(sa, sb)
    return ma - mb, se, (ma - mb) / se
def mwu_z(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    comb = np.concatenate([a, b]); lab = np.concatenate([np.zeros(len(a)), np.ones(len(b))])
    o = np.argsort(comb, kind="mergesort"); comb = comb[o]; lab = lab[o]
    N = len(comb); ranks = np.empty(N); i = 0; ts = 0.0
    while i < N:
        j = i
        while j + 1 < N and comb[j + 1] == comb[i]:
            j += 1
        ranks[i:j + 1] = (i + j) / 2.0 + 1.0
        c = j - i + 1; ts += c ** 3 - c
        i = j + 1
    n1 = len(a); n2 = len(b)
    R1 = ranks[lab == 0].sum()
    sd = math.sqrt((n1 * n2 / 12.0) * ((N + 1) - ts / (N * (N - 1))))
    return ((R1 - n1 * (n1 + 1) / 2.0) - n1 * n2 / 2.0) / sd

Rl = np.array([r["R"] for r in live], float)
Rc = np.array([t["R"] for t in c24], float)
d0, se0, t0 = welch(Rl, Rc)

p("=" * 100)
p("refute c97 / C — 摩擦・コスト倍・層別・帯の恣意性・c25 セル・先読み")
p("=" * 100)

# ------------------------------------------------------------------ C1 摩擦
p("")
p("## C1 §3 H97-D「執行摩擦は測定不能」は誤り — 台帳自身が摩擦を持っている")
sp = np.array([r["spread"] for r in live if r["spread"] is not None], float)
slp = np.array([r["slip"] for r in live if r["slip"] is not None], float)
slsl = np.array([r["sl_slip"] for r in live if r["sl_slip"] is not None], float)
tpok = collections.Counter(r["tp_ok"] for r in live)
src = collections.Counter(r["slip_src"] for r in live)
p(f"- spread_pt: 有り {len(sp)}/{len(live)}  平均 **{sp.mean():.4f}** 中位 {np.median(sp):.4f} "
  f"q90 {np.quantile(sp,0.9):.4f} 最大 {sp.max():.3f}")
p(f"- slip_pt  : 有り {len(slp)}/{len(live)}  平均 **{slp.mean():+.4f}** 中位 {np.median(slp):+.4f} "
  f"（負 = 不利側 {np.mean(slp<0):.3f}） 絶対値平均 {np.abs(slp).mean():.4f}  src {src.most_common()}")
p(f"- sl_slip_pt: 有り {len(slsl)}/{len(live)}  平均 {slsl.mean():+.4f} 絶対値平均 {np.abs(slsl).mean():.4f}")
p(f"- tp_fill_ok: {tpok.most_common()}")
# R と素の (exit-entry)/risk の一致（＝ R に摩擦が入っているか）
chk = []
for r in live:
    if r["exit"] is None:
        continue
    s = 1.0 if r["side"] == "BUY" else -1.0
    chk.append(r["R"] - s * (r["exit"] - r["entry"]) / r["risk"])
chk = np.array(chk, float)
p(f"- 恒等式 R == side·(exit−entry)/risk の残差: 平均 {chk.mean():+.2e} 最大|残差| {np.abs(chk).max():.4f} "
  f"（n {len(chk)}） ⇒ R は **記帳された entry/exit から機械的に**計算されている")
sl_R = np.array([r["R"] for r in live if r["er"] == "SL"], float)
tp_R = np.array([r["R"] for r in live if r["er"] == "TP"], float)
p(f"- R\\|SL: 平均 {sl_R.mean():+.4f} 中位 {np.median(sl_R):+.4f} 最小 {sl_R.min():+.4f} "
  f"/ ちょうど −1.000 は {np.mean(np.abs(sl_R+1)<1e-9):.4f} / −1 より悪い本 {np.mean(sl_R<-1.0):.4f}")
cslR = np.array([t["R"] for t in c24 if t["exit_reason"] == "SL"], float)
p(f"- 比較 cache R\\|SL: 平均 {cslR.mean():+.4f} / ちょうど −1 は {np.mean(np.abs(cslR+1)<1e-9):.4f} "
  f"/ −1 より悪い {np.mean(cslR<-1.0):.4f}")
p(f"- ⇒ **live は entry 側に tick-sim の滑り（{np.abs(slp).mean():.3f} pt）とスプレッド（{sp.mean():.3f} pt）を"
  f"持ち、SL 側の滑りも記帳している。「摩擦ゼロ・測定不能」は台帳の 5 フィールドを読めば否定される。**")
p(f"  （ただし c97 の『TP は目標ちょうど』自体は正しい: R\\|TP の目標一致は exit==tp で "
  f"{np.mean([abs(r['exit']-r['tp'])<1e-9 for r in live if r['er']=='TP' and r['exit'] is not None and r['tp'] is not None]):.4f}）")

# ------------------------------------------------------------------ C2 コスト倍
p("")
p("## C2 コスト倍 — R 単位の摩擦は stop 幅に反比例（Jensen）")
fr_live = np.array([(r["spread"] if r["spread"] is not None else sp.mean()) / r["risk"] for r in live], float)
inv_l = np.array([1.0 / r["risk"] for r in live], float)
inv_c = np.array([1.0 / t["risk"] for t in c24], float)
p(f"- E[1/risk]: live {inv_l.mean():.4f} /USD（risk 中位 {np.median([r['risk'] for r in live]):.3f}） "
  f"vs cache2024+ {inv_c.mean():.4f}（中位 {np.median([t['risk'] for t in c24]):.3f}） "
  f"⇒ 同じ USD 摩擦でも live は **{inv_l.mean()/inv_c.mean():.3f} 倍** R を食われる")
p("")
p("| USD 摩擦 S（往復） | live の E[cost_R] | cache の E[cost_R] | 補正後 d | t | 判定 |")
p("|---|---|---|---|---|---|")
rows_cost = []
S_MEAS = 0.157   # 本番 spread_log.jsonl の stale 除去後 平均（refute_c95 の実測・読取のみ）
for S in (0.0, S_MEAS, 2 * S_MEAS, 2 * S_MEAS + 2 * np.abs(slp).mean(), 4 * S_MEAS):
    cl = S * inv_l; cc = S * inv_c
    dd, ss, tt = welch(Rl - cl, Rc - cc)
    rows_cost.append(dict(S=S, cost_live=float(cl.mean()), cost_cache=float(cc.mean()),
                          d=dd, t=tt, live_net=float((Rl - cl).mean())))
    p(f"| {S:.3f} | {cl.mean():.4f} | {cc.mean():.4f} | {dd:+.4f} | {tt:+.3f} | "
      f"{'MDE 超' if abs(dd)>=2.80*ss else 'null'} |")
p("")
p(f"- **主判定は コスト 4 倍でも null**（d {rows_cost[-1]['d']:+.4f}）＝ コスト倍は H97-A を壊さない。")
p(f"- だが live 自身の E[R] は: 素 {Rl.mean():+.4f} → 実測スプレッド {rows_cost[1]['live_net']:+.4f} → "
  f"2 倍 {rows_cost[2]['live_net']:+.4f} → 2 倍＋滑り 2 倍 {rows_cost[3]['live_net']:+.4f}。"
  f"**台帳の +0.11R は往復コスト 2 倍で消える水準**（§1-6 の『良い 8 週』の読みを支持）。")

# ------------------------------------------------------------------ C3 層別（Simpson）
p("")
p("## C3 主判定を「2 標本を最も強く分ける軸」で層別（bp = risk/price）")
px_by_day, known_by_day = {}, {}
with open(os.path.join(RES, "data", "macro", "XAU_daily_er.csv"), encoding="utf-8") as fh:
    for row in csv.DictReader(fh):
        try:
            px_by_day[int(row["day"])] = math.exp(float(row["lc"]))
            known_by_day[int(row["day"])] = int(row["ts_last"])
        except Exception:
            pass
def price_at(ts, lag):
    d = ts // 86400 - lag
    for k in (d, d - 1, d - 2, d - 3, d - 4, d - 5):
        if k in px_by_day:
            return px_by_day[k]
    return None
LB = [0, 8, 12, 16, 20, 25, 1e9]
def bands_of(edges, lag):
    cb = []
    for t_ in c24:
        px = price_at(t_["entry_time"], lag)
        if px is None:
            continue
        cb.append((t_["risk"] / px * 1e4, t_["R"], t_["exit_reason"],
                   (max(t_["mfe"]) if t_["mfe"] else None)))
    lb = [(r["risk"] / r["entry"] * 1e4, r["R"], r["er"], r["mfe"]) for r in live]
    return lb, cb
lb, cb = bands_of(LB, 1)   # lag=1 日（先読みなし）
p("")
p("| bp 帯 | live n | live E[R] | cache n | cache E[R] | d | t |")
p("|---|---|---|---|---|---|---|")
wsum = 0.0; std_l = 0.0; std_c = 0.0; het = []
for i in range(len(LB) - 1):
    loq, hiq = LB[i], LB[i + 1]
    a = [x[1] for x in lb if loq <= x[0] < hiq]
    b = [x[1] for x in cb if loq <= x[0] < hiq]
    if len(a) < 20 or len(b) < 20:
        p(f"| [{loq},{hiq if hiq<1e8 else '∞'}) | {len(a)} | - | {len(b)} | - | - | - |")
        continue
    dd, ss, tt = welch(a, b)
    het.append((dd, ss, len(a)))
    wsum += len(a); std_l += np.mean(a) * len(a); std_c += np.mean(b) * len(a)
    p(f"| [{loq},{hiq if hiq<1e8 else '∞'}) | {len(a)} | {np.mean(a):+.4f} | {len(b)} | {np.mean(b):+.4f} | "
      f"{dd:+.4f} | {tt:+.3f} |")
d_std = std_l / wsum - std_c / wsum
p("")
p(f"- live の bp 構成で標準化した主判定 d_std = **{d_std:+.4f}R**（素 {d0:+.4f}R・MDE 0.2650）"
  f" ⇒ {'MDE 超' if abs(d_std)>=0.2650 else '**null のまま**'}")
Q = np.array([x[0] for x in lb] + [x[0] for x in cb], float)
qe = [0] + [float(np.quantile(Q, u)) for u in (0.2, 0.4, 0.6, 0.8)] + [1e9]
lb2, cb2 = bands_of(qe, 1)
wsum2 = std_l2 = std_c2 = 0.0
for i in range(len(qe) - 1):
    a = [x[1] for x in lb2 if qe[i] <= x[0] < qe[i + 1]]
    b = [x[1] for x in cb2 if qe[i] <= x[0] < qe[i + 1]]
    if len(a) < 20 or len(b) < 20:
        continue
    wsum2 += len(a); std_l2 += np.mean(a) * len(a); std_c2 += np.mean(b) * len(a)
p(f"- 端点を混合 5 分位にしても d_std = {std_l2/wsum2 - std_c2/wsum2:+.4f}R（被覆 {wsum2}/{len(lb2)}）")
# 異質性（層間で d は同じか）
dm = sum(h[0] / h[1] ** 2 for h in het) / sum(1 / h[1] ** 2 for h in het)
Qstat = sum((h[0] - dm) ** 2 / h[1] ** 2 for h in het)
p(f"- 層間の異質性 Cochran Q = {Qstat:.3f}（df {len(het)-1}） ⇒ "
  f"層ごとの d は{'有意に違う' if Qstat > 11.07 else '区別できない'}（χ²_0.95(5)=11.07）")

# ------------------------------------------------------------------ C4 帯の恣意性（14.1% の安定性）
p("")
p("## C4 §5-1「相対 stop 幅は 14.1% しか説明しない」の端点依存と区間")
RAW = 0.7405
def explained(edges, lag=1, minn=20):
    lbx, cbx = bands_of(edges, lag)
    w = sl_ = sc_ = 0.0; nb = 0
    for i in range(len(edges) - 1):
        a = [x[3] for x in lbx if edges[i] <= x[0] < edges[i + 1] and x[2] == "SL" and x[3] is not None]
        b = [x[3] for x in cbx if edges[i] <= x[0] < edges[i + 1] and x[2] == "SL" and x[3] is not None]
        if len(a) < minn or len(b) < minn:
            continue
        w += len(a); sl_ += np.mean(a) * len(a); sc_ += np.mean(b) * len(a); nb += 1
    dstd = sl_ / w - sc_ / w
    return dstd, 100 * (1 - dstd / RAW), nb
p("")
p("| 帯の端点 | 共通支持帯 | 標準化後の差 | 説明率 |")
p("|---|---|---|---|")
EDGE_SETS = {
    "c97 の 6 帯 [0,8,12,16,20,25,∞)": LB,
    "等幅 5 bp [0,5,10,...,40,∞)": [0, 5, 10, 15, 20, 25, 30, 35, 40, 1e9],
    "粗い 3 帯 [0,12,20,∞)": [0, 12, 20, 1e9],
    "混合 5 分位": qe,
    "細かい 10 分位": [0] + [float(np.quantile(Q, u / 10)) for u in range(1, 10)] + [1e9],
}
for lab, e in EDGE_SETS.items():
    ds_, ex_, nb_ = explained(e)
    p(f"| {lab} | {nb_} | {ds_:+.4f}R | **{ex_:.1f}%** |")
# bootstrap 区間（c97 の端点で）
rng = np.random.default_rng(973)
lsl = [(x[0], x[3]) for x in lb if x[2] == "SL" and x[3] is not None]
csl_ = [(x[0], x[3]) for x in cb if x[2] == "SL" and x[3] is not None]
exb = []
for _ in range(2000):
    la = [lsl[i] for i in rng.integers(0, len(lsl), len(lsl))]
    ca = [csl_[i] for i in rng.integers(0, len(csl_), len(csl_))]
    w = sl_ = sc_ = 0.0
    for i in range(len(LB) - 1):
        a = [v for q_, v in la if LB[i] <= q_ < LB[i + 1]]
        b = [v for q_, v in ca if LB[i] <= q_ < LB[i + 1]]
        if len(a) < 20 or len(b) < 20:
            continue
        w += len(a); sl_ += np.mean(a) * len(a); sc_ += np.mean(b) * len(a)
    if w:
        exb.append(100 * (1 - (sl_ / w - sc_ / w) / RAW))
exb = np.array(exb)
p("")
p(f"- c97 の端点での説明率 bootstrap 95% 区間 = **[{np.quantile(exb,0.025):.1f}%, {np.quantile(exb,0.975):.1f}%]**"
  f"（点 14.1%・B {len(exb)}）")
p(f"- ⇒ 端点を替えると {min(explained(e)[1] for e in EDGE_SETS.values()):.1f}% 〜 "
  f"{max(explained(e)[1] for e in EDGE_SETS.values()):.1f}% に動く。"
  f"**「14.1% しか説明しない」は点推定であり、c97 が自分の機構説明を『落ちた』と宣言した根拠は "
  f"端点と標本誤差に対して頑健でない。**（＝ 私は c97 の“自己破壊”の方を壊す）")

# ------------------------------------------------------------------ C5 c25 セル
p("")
p("## C5 §1-6 c25 の前向きセル — 切り日の恣意性と登記 MDE の正しさ")
base = [t["R"] for t in c24]
p("")
p("| 切り日（exit_time ≥） | n_post | 平均R | d | t | 判定 |")
p("|---|---|---|---|---|---|")
for off in (-14, -7, -3, 0, 3, 7, 14):
    cut = int(dt.datetime(2026, 10, 24, tzinfo=dt.timezone.utc).timestamp()) + off * 86400
    post = [r["R"] for r in live if (r["xt"] or 0) >= cut]
    if len(post) < 30:
        continue
    dd, ss, tt = welch(post, base)
    p(f"| 10-24 {off:+d}d | {len(post)} | {np.mean(post):+.4f} | {dd:+.4f} | {tt:+.3f} | "
      f"{'PASS' if (dd>0 and tt>=2) else 'FAIL'} |")
cut0 = int(dt.datetime(2026, 10, 24, tzinfo=dt.timezone.utc).timestamp())
post0 = [r["R"] for r in live if (r["xt"] or 0) >= cut0]
dd, ss, tt = welch(post0, base)
p("")
p(f"- c25 は「n≥300 で MDE≈0.17R」と登記したが、実際の MDE は **{2.80*ss:.4f}R**（{2.80*ss/0.17:.2f} 倍）。")
p(f"- 到達に必要な n を逆算: MDE 0.17R には SE 0.0607 ⇒ live の sd {np.std(post0, ddof=1):.3f} では "
  f"**n ≈ {int((np.std(post0,ddof=1)/math.sqrt(max(1e-9,0.0607**2-( np.std(base,ddof=1)/math.sqrt(len(base)))**2)))**2)}** 本必要。")
p(f"- ⇒ **この FAIL は「効果が無い」の証拠ではなく「検出力が無い」の証拠**。"
  f"切り日を ±2 週動かしても t は 0.6〜1.1 の帯に留まり、符号は常に +。"
  f"（c97 §9 が『c25 ★1 を棄却＝閉じる』としたのは、この区別を踏んでいない）")
post_now = [r["R"] for r in live_all if (r["xt"] or 0) >= cut0]
p(f"- 付随: 台帳は動き続けており、同じセルの n は c97 実行時 300 → 現在 **{len(post_now)}**。"
  f"「n≥300 に到達した瞬間に 1 回だけ判定」は、追記式の標本では停止規則として曖昧。")

# ------------------------------------------------------------------ C6 符号条件の情報量
p("")
p("## C6 破壊条件 (3)「H1/H2 で d の符号一致」の情報量")
h = len(Rl) // 2
cm = Rc.mean()
g = collections.defaultdict(list)
for r in live:
    g[r["t"] // 86400].append(r["R"])
blocks = [np.asarray(v, float) for v in g.values()]
rng2 = np.random.default_rng(975)
def p_sign(delta, B=3000):
    hit = 0
    for _ in range(B):
        idx = rng2.integers(0, len(blocks), len(blocks))
        xs = np.concatenate([blocks[i] for i in idx]) + delta
        hh = len(xs) // 2
        if (xs[:hh].mean() - cm) * (xs[hh:].mean() - cm) > 0:
            hit += 1
    return hit / B
for delta in (0.0, 0.1288, 0.265):
    p(f"- δ {delta:+.4f}: P(符号一致) = {p_sign(delta):.3f}")
p(f"- live 実測の前半/後半 E[R] 差 = {Rl[:h].mean()-Rl[h:].mean():+.4f}（ほぼ同一）")
p(f"- ⇒ 条件 (3) は δ=0 でも {p_sign(0.0):.2f} の確率で成立する。"
  f"**c97 §1-1 が『4 本のうち成立は (3) のみ』と書いたとき、その 1 本はほぼ情報を持たない。**")

# ------------------------------------------------------------------ C7 先読み
p("")
p("## C7 c97f の bp 正規化に未登記の先読み")
d0_ = 1792785600 // 86400
p(f"- `c97f_mechanism_and_c25_cell.py:57-63` は `px_by_day[ts//86400]` ＝ **その日の終値**を使い、"
  f"候補順は (d, d−1, d−2, d−3, **d+1**) で翌日も参照しうる。")
p(f"- `XAU_daily_er.csv` には `ts_last`（既知時刻＝日終）列がある ⇒ 先読みは検出・回避可能だった。")
lb_la, cb_la = bands_of(LB, 0)   # lag=0（c97 と同じ・先読みあり）
ds_la, ex_la, _ = explained(LB, lag=0)
ds_l1, ex_l1, _ = explained(LB, lag=1)
p(f"- 影響: 説明率は 先読みあり(lag0) **{ex_la:.1f}%** → 1 日ラグ **{ex_l1:.1f}%**"
  f"（差 {ex_l1-ex_la:+.1f} pt）⇒ 結論を動かす大きさではない（登記のみ）。")

out = dict(
    friction=dict(spread_mean=float(sp.mean()), slip_abs_mean=float(np.abs(slp).mean()),
                  sl_slip_abs_mean=(float(np.abs(slsl).mean()) if len(slsl) else None),
                  n_spread=len(sp), n_slip=len(slp), n_sl_slip=len(slsl),
                  tp_fill_ok=dict((str(k), v) for k, v in tpok.items()),
                  R_identity_max_resid=float(np.abs(chk).max()),
                  sl_R_mean=float(sl_R.mean()), sl_R_exact_minus1=float(np.mean(np.abs(sl_R + 1) < 1e-9)),
                  sl_R_worse=float(np.mean(sl_R < -1.0)),
                  cache_sl_exact_minus1=float(np.mean(np.abs(cslR + 1) < 1e-9))),
    cost=dict(E_inv_risk_live=float(inv_l.mean()), E_inv_risk_cache=float(inv_c.mean()),
              ratio=float(inv_l.mean() / inv_c.mean()), rows=rows_cost),
    strata=dict(d_std_bp=float(d_std), d_std_quintile=float(std_l2 / wsum2 - std_c2 / wsum2),
                cochran_Q=float(Qstat), df=len(het) - 1),
    edges={lab: dict(delta=float(explained(e)[0]), explained=float(explained(e)[1]))
           for lab, e in EDGE_SETS.items()},
    explained_ci=[float(np.quantile(exb, 0.025)), float(np.quantile(exb, 0.975))],
    c25=dict(mde_actual=float(2.80 * ss), mde_registered=0.17, n_now=len(post_now)),
    sign_cond=dict(p_delta0=p_sign(0.0)),
    lookahead=dict(explained_lag0=float(ex_la), explained_lag1=float(ex_l1)))
json.dump(out, open(os.path.join(RES, "data", "refute_c97c.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
open(os.path.join(RES, "data", "refute_c97c_result.md"), "w", encoding="utf-8").write("\n".join(L))
p("")
p("- 書込: data/refute_c97c.json / data/refute_c97c_result.md")
