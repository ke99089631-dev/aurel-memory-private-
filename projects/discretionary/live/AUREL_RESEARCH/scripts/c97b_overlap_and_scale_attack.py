# -*- coding: utf-8 -*-
"""
cycle97b — c97 で出た 3 本の乖離（hold 短い・E[R|TP] 大・mfe_R|SL 太い）に対する
自己攻撃。同一サイクル内で「最も重大な反証」をコードで実行する（憲章補遺C）。

攻撃 X1: 期間の重なり。cache が live 窓を含むなら「レジーム差」は原理的に不可能 ⇒ 定義差。
攻撃 X2: R の尺度。live の risk(=|entry−sl|) が cache より小さければ、同じ価格変動が
         大きな R に見え、hold・E[R|TP]・mfe|SL の 3 本すべてを 1 つの原因で説明できる。
攻撃 X3: cache 内の年次トレンド。live の値へ向かう単調な動きがあるならレジーム説が生きる。
攻撃 X4: 幾何（TP距離/risk = 目標 R）を直接比較。E[R|TP] の差は目標設定の差か約定の差か。
"""
import json, os, math, collections, statistics as st, datetime as dt

ROOT = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
RES = os.path.join(ROOT, "AUREL_RESEARCH")
L = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

cache = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
T = cache["trades"]

def live_rows(path):
    out = []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line: continue
        try: o = json.loads(line)
        except Exception: continue
        if o.get("kind") != "setup" or o.get("status") != "closed": continue
        if o.get("R") is None or o.get("exit_reason") is None: continue
        risk = (abs(float(o["entry"]) - float(o["sl"]))
                if o.get("entry") is not None and o.get("sl") is not None else None)
        tpd = (abs(float(o["tp"]) - float(o["entry"]))
               if o.get("tp") is not None and o.get("entry") is not None else None)
        out.append(dict(R=float(o["R"]), er=o["exit_reason"], mfe=o.get("mfe_R"), mae=o.get("mae_R"),
                        hold=o.get("hold_bars"), risk=risk, tpd=tpd, wall=o.get("wall_kind"),
                        t=o.get("entry_time") or o.get("break_time"), entry=o.get("entry")))
    out.sort(key=lambda r: r["t"] or 0)
    return out

live = live_rows(os.path.join(ROOT, "setup_ledger.jsonl"))
live15 = live_rows(os.path.join(ROOT, "setup_ledger_15m.jsonl"))

def mean_se(xs):
    n = len(xs)
    return (st.mean(xs), (st.stdev(xs)/math.sqrt(n) if n > 1 else float('nan')), n)
def welch(a, b):
    ma, sa, na = mean_se(a); mb, sb, nb = mean_se(b)
    se = math.sqrt(sa**2 + sb**2)
    return (ma-mb), se, ((ma-mb)/se if se > 0 else float('nan'))
def q(xs, qq):
    xs = sorted(xs); i = qq*(len(xs)-1)
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return xs[lo] + (xs[hi]-xs[lo])*(i-lo)

p("="*100)
p("cycle97b — c97 の 3 本の乖離に対する自己攻撃（X1 重なり / X2 R尺度 / X3 年次 / X4 目標R）")
p("="*100)

# ---------------- X1 期間の重なり
tmin, tmax = min(t["entry_time"] for t in T), max(t["entry_time"] for t in T)
lmin, lmax = min(r["t"] for r in live), max(r["t"] for r in live)
f = lambda u: dt.datetime.utcfromtimestamp(u).strftime("%Y-%m-%d %H:%M")
p("")
p("## X1 期間の重なり")
p(f"- cache entry_time 範囲 : {f(tmin)} 〜 {f(tmax)} UTC  (generated {cache['generated']})")
p(f"- live  M5  entry 範囲  : {f(lmin)} 〜 {f(lmax)} UTC   n={len(live)}")
p(f"- live  15m entry 範囲  : {f(min(r['t'] for r in live15))} 〜 {f(max(r['t'] for r in live15))} UTC"
  f"   n={len(live15)}")
overlap = max(0, min(tmax, lmax) - max(tmin, lmin))
p(f"- 重なり秒数 = {overlap}  ⇒ **重なり {'あり' if overlap>0 else 'なし'}**")
mon = collections.Counter(dt.datetime.utcfromtimestamp(t["entry_time"]).strftime("%Y-%m")
                          for t in T if t["year"] == 2026)
p(f"- cache 2026 の月別本数: {sorted(mon.items())}")
in_ov = [t for t in T if t["entry_time"] >= lmin]
p(f"- cache のうち live 窓以降（≥{f(lmin)}）の本数 = {len(in_ov)}")
if len(in_ov) >= 20:
    p(f"  同窓 cache: E[R] {st.mean([t['R'] for t in in_ov]):+.4f}  hold med {st.median([t['hold'] for t in in_ov]):.1f}")

# ---------------- X2 R の尺度（risk 幅）
p("")
p("## X2 R の尺度 — live の risk(=|entry−sl|) は cache より小さいか")
lr = [r["risk"] for r in live if r["risk"]]
cr24 = [t["risk"] for t in T if t["year"] >= 2024]
cr26 = [t["risk"] for t in T if t["year"] == 2026]
cr16 = [t["risk"] for t in T]
for lab, xs in (("live_M5", lr), ("cache2026", cr26), ("cache2024+", cr24), ("cache16y", cr16)):
    p(f"- {lab:11s} n {len(xs):6d}  mean {st.mean(xs):7.3f}  med {st.median(xs):7.3f}  "
      f"q10 {q(xs,0.1):6.3f}  q90 {q(xs,0.9):7.3f}  min {min(xs):.3f}  max {max(xs):.3f}")
d, se, t_ = welch(lr, cr26)
p(f"- Δrisk(live − cache2026) = {d:+.4f} USD  SE {se:.4f}  t {t_:+.3f}")
p(f"- **MIN_SL_W=3.0 の床を割る本**: live {sum(1 for v in lr if v < 2.999)}/{len(lr)} "
  f"({sum(1 for v in lr if v < 2.999)/len(lr):.3f}) vs cache2026 "
  f"{sum(1 for v in cr26 if v < 2.999)}/{len(cr26)}")
# 価格水準で正規化（risk/price = 相対リスク）
lp = [r["entry"] for r in live if r.get("entry")]
p(f"- live 価格水準 med {st.median(lp):.1f} / risk/price med {st.median([r['risk']/r['entry'] for r in live if r['risk'] and r.get('entry')])*1e4:.2f} bp")

# ---------------- X3 cache 内の年次トレンド（レジーム説の検査）
p("")
p("## X3 cache 内の年次トレンド（hold・E[R|TP]・mfe|SL が live の値へ向かっているか）")
p("")
p("| year | n | hold med | E[R|TP] | n_TP | E[mfe_R\\|SL] | med mfe\\|SL | P(mfe≥2\\|SL) | risk med |")
p("|---|---|---|---|---|---|---|---|---|")
yrs = sorted(set(t["year"] for t in T))
trend = {}
for y in yrs:
    sub = [t for t in T if t["year"] == y]
    tp = [t["R"] for t in sub if t["exit_reason"] == "TP"]
    sl = [max(t["mfe"]) for t in sub if t["exit_reason"] == "SL" and t["mfe"]]
    trend[y] = dict(n=len(sub), hold=st.median([t["hold"] for t in sub]),
                    etp=(st.mean(tp) if tp else float('nan')), ntp=len(tp),
                    mfesl=(st.mean(sl) if sl else float('nan')),
                    medmfesl=(st.median(sl) if sl else float('nan')),
                    tail=(sum(1 for v in sl if v >= 2)/len(sl) if sl else float('nan')),
                    risk=st.median([t["risk"] for t in sub]))
    d_ = trend[y]
    p(f"| {y} | {d_['n']} | {d_['hold']:.1f} | {d_['etp']:+.4f} | {d_['ntp']} | {d_['mfesl']:+.4f} | "
      f"{d_['medmfesl']:.4f} | {d_['tail']:.4f} | {d_['risk']:.3f} |")
p(f"| **live M5** | {len(live)} | {st.median([r['hold'] for r in live]):.1f} | "
  f"{st.mean([r['R'] for r in live if r['er']=='TP']):+.4f} | "
  f"{sum(1 for r in live if r['er']=='TP')} | "
  f"{st.mean([r['mfe'] for r in live if r['er']=='SL' and r['mfe'] is not None]):+.4f} | "
  f"{st.median([r['mfe'] for r in live if r['er']=='SL' and r['mfe'] is not None]):.4f} | "
  f"{sum(1 for r in live if r['er']=='SL' and r['mfe'] is not None and r['mfe']>=2)/sum(1 for r in live if r['er']=='SL' and r['mfe'] is not None):.4f} | "
  f"{st.median(lr):.3f} |")
# Spearman の年トレンド
def spearman(xs, ys):
    def rk(v):
        s_ = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0]*len(v)
        for pos, i in enumerate(s_): r[i] = pos + 1.0
        return r
    a, b = rk(xs), rk(ys); n = len(xs)
    ma, mb = st.mean(a), st.mean(b)
    num = sum((a[i]-ma)*(b[i]-mb) for i in range(n))
    den = math.sqrt(sum((x-ma)**2 for x in a)*sum((x-mb)**2 for x in b))
    return num/den if den > 0 else float('nan')
for key in ("hold", "etp", "mfesl", "tail", "risk"):
    v = [trend[y][key] for y in yrs]
    p(f"- Spearman(year, {key}) = {spearman(list(map(float,yrs)), v):+.4f}")

# ---------------- X4 目標 R（TP距離/risk）
p("")
p("## X4 目標 R（TP距離 / risk）— E[R|TP] の差は「目標設定」か「約定の上振れ」か")
ltr = [r["tpd"]/r["risk"] for r in live if r["tpd"] and r["risk"]]
p(f"- live 目標R = TP距離/risk : n {len(ltr)} mean {st.mean(ltr):.4f} med {st.median(ltr):.4f} "
  f"q10 {q(ltr,0.1):.3f} q90 {q(ltr,0.9):.3f}")
ltr_tp = [r["tpd"]/r["risk"] for r in live if r["er"] == "TP" and r["tpd"] and r["risk"]]
lR_tp = [r["R"] for r in live if r["er"] == "TP"]
p(f"- live TP 決着本の 目標R mean {st.mean(ltr_tp):.4f} med {st.median(ltr_tp):.4f} vs 実現 E[R|TP] "
  f"{st.mean(lR_tp):+.4f}  （差 {st.mean(lR_tp)-st.mean(ltr_tp):+.4f} = 約定の上振れ/部分決済等）")
ctp = [t["R"] for t in T if t["year"] >= 2024 and t["exit_reason"] == "TP"]
p(f"- cache2024+ E[R|TP] {st.mean(ctp):+.4f} med {st.median(ctp):.4f} q90 {q(ctp,0.9):.3f}")
p(f"- cache16y   E[R|TP] {st.mean([t['R'] for t in T if t['exit_reason']=='TP']):+.4f}")
p("")
p(f"⇒ **E[R|TP] の差 {st.mean(lR_tp)-st.mean(ctp):+.4f}R のうち、目標設定の差で説明される分 = "
  f"{st.mean(ltr_tp)-st.mean(ctp):+.4f}R（{100*(st.mean(ltr_tp)-st.mean(ctp))/(st.mean(lR_tp)-st.mean(ctp)):.1f}%）**")

# ---------------- hold の正規化（目標Rで割る）
p("")
p("## X5 hold の正規化 — 「速い」のは目標が近いからか")
lh = [r["hold"] for r in live if r["hold"] is not None]
ch = [float(t["hold"]) for t in T if t["year"] >= 2024]
p(f"- 生 hold: live med {st.median(lh):.1f} mean {st.mean(lh):.2f} / cache2024+ med {st.median(ch):.1f} "
  f"mean {st.mean(ch):.2f}")
lhn = [r["hold"]/(r["tpd"]/r["risk"]) for r in live if r["hold"] and r["tpd"] and r["risk"]]
p(f"- 目標Rで割った hold: live med {st.median(lhn):.2f}（cache は TP距離が記録に無いため比較不能 ⇒ needs data）")
# live の mfe|SL を 目標R で正規化（「SL で死ぬ前に目標の何割まで行ったか」）
rel = [r["mfe"]/(r["tpd"]/r["risk"]) for r in live
       if r["er"] == "SL" and r["mfe"] is not None and r["tpd"] and r["risk"]]
p(f"- live SL 玉が目標の何割まで到達したか: med {st.median(rel):.3f} / P(≥1.0) "
  f"{sum(1 for v in rel if v>=1.0)/len(rel):.4f} "
  f"（≥1.0 = TP 価格に触ったのに SL で死んだ本 ⇒ 記録/約定の整合性検査）")

out = os.path.join(RES, "data", "c97b_attack_result.md")
open(out, "w", encoding="utf-8").write("\n".join(L))
p("")
p(f"- 書込: {out}")
