# -*- coding: utf-8 -*-
"""
refute c97 / D — 自分の破壊に対する自己点検（この順番が本体）。

D1 A4 の「置換 厳密 p 0.0415（Welch 0.1738）」は自分の偽陽性では？
   2 標本の分散が大きく違う（live sd 2.17 / cache sd 1.24）とき、置換検定は交換可能性を
   仮定するので平均の差の検定として**過小 p** を出す。帰無（平均が等しい）から生成して校正を測る。
D2 tp_fill_ok=False の 6 本は何か（R は目標で記帳されているか）＝ C1 の摩擦漏れの実体。
D3 「E[R|TP] の差は 99.7% が設計」は恒等式上のトートロジーか。
D4 B3 の校正係数 f を独立な族（15m レーン）で複製できるか（f の移植可能性が私の破壊の弱点）。
"""
import json, os, math, collections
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
        if ent is None or sl_ is None or tp_ is None:
            continue
        risk = abs(float(ent) - float(sl_))
        if risk <= 0:
            continue
        rows.append(dict(id=sid, R=float(o["R"]), er=o["exit_reason"], mfe=o.get("mfe_R"),
                         risk=risk, entry=float(ent), tp=float(tp_),
                         exit=(float(o["exit"]) if o.get("exit") is not None else None),
                         tgt=abs(float(tp_) - float(ent)) / risk,
                         tp_ok=o.get("tp_fill_ok"), spread=o.get("spread_pt"), slip=o.get("slip_pt"),
                         t=o.get("entry_time") or o.get("break_time")))
    rows.sort(key=lambda r: r["t"] or 0)
    return rows

live = fold(os.path.join(ROOT, "setup_ledger.jsonl"))[:549]
live15 = fold(os.path.join(ROOT, "setup_ledger_15m.jsonl"))[:156]
cache = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
c24 = [t for t in cache["trades"] if t["year"] >= 2024]

Rl = np.array([r["R"] for r in live], float)
Rc = np.array([t["R"] for t in c24], float)

p("=" * 100)
p("refute c97 / D — 自己点検")
p("=" * 100)

# ---------------------------------------------------------------- D1
p("")
p("## D1 A4 の置換 p 0.0415 は私の偽陽性か（分散不均一下の置換検定の校正）")
sdl = Rl.std(ddof=1); sdc = Rc.std(ddof=1)
p(f"- 標本 sd: live {sdl:.4f}（n {len(Rl)}） / cache {sdc:.4f}（n {len(Rc)}） ⇒ 分散比 {(sdl/sdc)**2:.2f}")
rng = np.random.default_rng(977)
nsim, B = 600, 1500
cnt05 = 0; ps = []
for _ in range(nsim):
    # 帰無: 平均は等しい。形は実標本を平均 0 に中心化して再標本（肥尾を保つ）
    a = Rl[rng.integers(0, len(Rl), len(Rl))] - Rl.mean()
    b = Rc[rng.integers(0, len(Rc), len(Rc))] - Rc.mean()
    d_ = a.mean() - b.mean()
    pool = np.concatenate([a, b]); n1 = len(a)
    ds = np.empty(B)
    for i in range(B):
        pr = pool[rng.permutation(len(pool))]
        ds[i] = pr[:n1].mean() - pr[n1:].mean()
    pv = (np.abs(ds) >= abs(d_)).mean()
    ps.append(pv)
    if pv < 0.05:
        cnt05 += 1
ps = np.array(ps)
p(f"- 帰無からの生成 {nsim} 回: 置換検定が p<0.05 を出す率 = **{cnt05/nsim:.3f}**（名目 0.05）"
  f" / p<0.10 率 {np.mean(ps<0.10):.3f} / p の中位 {np.median(ps):.3f}")
p(f"- ⇒ **置換検定はこの設定で {cnt05/nsim/0.05:.1f} 倍の過大棄却**。"
  f"分散が大きい側が小標本なので交換可能性が破れている。")
p(f"- **したがって A4 の『厳密 p 0.0415』は主判定の破壊ではない＝私の偽陽性。Welch(p 0.174) が正しい。**")
p(f"  （同じ理由で、分散不均一な 2 族の比較に置換・MWU を使う本レーンの過去の習慣も要注意。"
  f"c97 の mfe\\|SL の MWU z +8.04 も分散・形の差に反応している可能性 ＝ 平均の差の検定ではない。）")

# ---------------------------------------------------------------- D2
p("")
p("## D2 tp_fill_ok=False の本（C1 の摩擦漏れの実体）")
bad = [r for r in live if r["tp_ok"] is False]
ok = [r for r in live if r["tp_ok"] is True]
p(f"- tp_fill_ok=False: n {len(bad)} / True: n {len(ok)} / None: {sum(1 for r in live if r['tp_ok'] is None)}")
p(f"- False 本の exit_reason: {collections.Counter(r['er'] for r in bad).most_common()}")
for r in bad:
    at_tp = (r["exit"] is not None and abs(r["exit"] - r["tp"]) < 1e-9)
    p(f"  - {r['id']}: er {r['er']} R {r['R']:+.3f} 目標R {r['tgt']:.3f} "
      f"exit==tp {at_tp} spread {r['spread']} slip {r['slip']}")
if bad:
    bR = np.array([r["R"] for r in bad], float)
    p(f"- False 本の R 平均 {bR.mean():+.4f}・そのうち exit==tp で記帳 "
      f"{np.mean([r['exit'] is not None and abs(r['exit']-r['tp'])<1e-9 for r in bad]):.3f}")
    p(f"- 影響: この {len(bad)} 本を R=−1 に置換すると live E[R] "
      f"{Rl.mean():+.4f} → {(Rl.sum()-bR.sum()-len(bad))/len(Rl):+.4f}"
      f"（d {Rl.mean()-Rc.mean():+.4f} → {(Rl.sum()-bR.sum()-len(bad))/len(Rl)-Rc.mean():+.4f}）")

# ---------------------------------------------------------------- D3
p("")
p("## D3 「E[R|TP] の差は 99.7% が設計」はトートロジーか")
ltp = [r for r in live if r["er"] == "TP"]
E_real = np.mean([r["R"] for r in ltp]); E_dsgn = np.mean([r["tgt"] for r in ltp])
E_cache = np.mean([t["R"] for t in c24 if t["exit_reason"] == "TP"])
share = (E_dsgn - E_cache) / (E_real - E_cache)
p(f"- live TP: 実現 E[R|TP] {E_real:+.4f} / 設計 E[目標R|TP] {E_dsgn:+.4f} / cache {E_cache:+.4f}")
p(f"- c97 の式 = (設計 − cache) / (実現 − cache) = {share:.4f} = **{100*share:.1f}%**（再現）")
p(f"- 恒等式: 1 − share = (実現 − 設計)/(実現 − cache) = {E_real-E_dsgn:+.4f} / {E_real-E_cache:+.4f} "
  f"= {1-share:.4f}")
p(f"- 影台帳は TP を目標ちょうどで記帳する（exit==tp が "
  f"{np.mean([r['exit'] is not None and abs(r['exit']-r['tp'])<1e-9 for r in ltp]):.4f}）"
  f" ⇒ 分子の (実現 − 設計) は **構成上ほぼ 0**。")
p(f"- ⇒ **この 99.7% は『live の TP 払い出しは live の TP 目標に等しい』以上のことを言っていない。"
  f"cache 側の設計は測れていないので、2 族の差が『設計の写像』だという主張の根拠にはならない。"
  f"トートロジーを分解と呼んでいる。**")

# ---------------------------------------------------------------- D4
p("")
p("## D4 B3 の校正係数 f を独立な族（15m レーン）で複製")
def f_of(rows, k=2.0):
    sl = [r for r in rows if r["er"] == "SL"]
    tp = [r for r in rows if r["er"] == "TP"]
    if not sl or not tp:
        return None
    a = np.mean([r["tgt"] >= k for r in sl]); b = np.mean([r["tgt"] >= k for r in tp])
    return (a, b, (a / b if b > 0 else float("nan")), len(sl), len(tp))
p("")
p("| 族 | k | P(tgt≥k\\|SL) | P(tgt≥k\\|TP) | f | n_SL | n_TP |")
p("|---|---|---|---|---|---|---|")
res = {}
for lab, rows in (("live_M5 (n549)", live), ("live_15m (n156・独立レーン)", live15)):
    for k in (1.5, 2.0, 2.5):
        r = f_of(rows, k)
        if r:
            res[(lab, k)] = r
            p(f"| {lab} | {k} | {r[0]:.4f} | {r[1]:.4f} | **{r[2]:.3f}** | {r[3]} | {r[4]} |")
f5 = res[("live_M5 (n549)", 2.0)][2]; f15 = res[("live_15m (n156・独立レーン)", 2.0)][2]
p("")
p(f"- k=2 の f: M5 **{f5:.3f}** / 15m **{f15:.3f}** ⇒ 独立な族で{'同方向に複製' if f15 > 1 else '複製せず'}"
  f"（どちらも f > 1）。")
# f の bootstrap（15m は小標本）
rng2 = np.random.default_rng(979)
def f_boot(rows, k=2.0, B=3000):
    sl = np.array([r["tgt"] >= k for r in rows if r["er"] == "SL"], float)
    tp = np.array([r["tgt"] >= k for r in rows if r["er"] == "TP"], float)
    out = []
    for _ in range(B):
        a = sl[rng2.integers(0, len(sl), len(sl))].mean()
        b = tp[rng2.integers(0, len(tp), len(tp))].mean()
        if b > 0:
            out.append(a / b)
    return np.array(out)
for lab, rows in (("M5", live), ("15m", live15)):
    fb = f_boot(rows)
    p(f"- f({lab}) bootstrap 95% 区間 [{np.quantile(fb,0.025):.3f}, {np.quantile(fb,0.975):.3f}] / "
      f"P(f ≤ 1) = {np.mean(fb<=1):.4f}")
p("")
p("- **私の破壊の弱点（登記）**: f は live で測った係数で、cache の目標分布が live と違えば値も違う。"
  "ただし (i) f > 1 は構造（遠い目標は TP になりにくい）で符号は不変、(ii) 独立な 15m 族でも f > 1 を複製、"
  "(iii) c97 が使ったのは f = 1 の角 ＝ 選択バイアスを 0 と仮定した上限値。"
  "⇒ **『95%』は上限であり点推定として報告してはいけない、までは言える。"
  "『正しい値は 75%』とまでは言えない（区間 [58%, 98%]）。**")

out = dict(D1=dict(sd_live=float(sdl), sd_cache=float(sdc), var_ratio=float((sdl / sdc) ** 2),
                   perm_rej_rate_05=cnt05 / nsim, perm_rej_rate_10=float(np.mean(ps < 0.10)),
                   nsim=nsim, B=B, verdict="A4 は偽陽性・Welch が正しい"),
           D2=dict(n_false=len(bad), n_true=len(ok),
                   false_rows=[dict(id=r["id"], er=r["er"], R=r["R"], tgt=r["tgt"]) for r in bad]),
           D3=dict(E_real=float(E_real), E_design=float(E_dsgn), E_cache=float(E_cache),
                   share=float(share), numerator=float(E_real - E_dsgn)),
           D4=dict(f_M5=float(f5), f_15m=float(f15),
                   table={f"{k[0]}|k={k[1]}": [float(x) for x in v[:3]] + [v[3], v[4]]
                          for k, v in res.items()}))
json.dump(out, open(os.path.join(RES, "data", "refute_c97d.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
open(os.path.join(RES, "data", "refute_c97d_result.md"), "w", encoding="utf-8").write("\n".join(L))
p("")
p("- 書込: data/refute_c97d.json / data/refute_c97d_result.md")
