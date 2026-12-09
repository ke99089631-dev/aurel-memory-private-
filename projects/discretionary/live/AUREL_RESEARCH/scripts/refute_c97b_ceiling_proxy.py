# -*- coding: utf-8 -*-
"""
refute c97 / B — 本サイクルの中心主張「R 単位の path 統計は市場の性質ではない:
裾比 4.81 倍のうち 4.58 倍（95%）は天井（目標R ≥ 2 を許す本の比）の差」を壊しにいく。

攻撃対象（findings 2026-12-10 §1-4 / §2 / §4 / §9・c97g G3）:
  「無条件の裾比 live/cache2024+ = 4.81 倍のうち、4.58 倍(95%)は天井の差
     ＝『目標R ≥ 2 を許す本の比』(live 0.685 / cache 0.149)」
  「天井の説明力 95% は live 側の本ごとの実測目標だけで計算されており、**代理に依存しない**」（§4 支持）
  「R 単位の path 分布では使えない は **確定**（天井 4.58 倍）」（§9）

攻撃 B1 条件付け集合の不一致: 4.58 = 0.6849 / 0.1494 の分子は「全 549 本の無条件」、
        分母は「cache の **TP 本に条件付けた** 代理」。裾 P(mfe≥2|SL) を分解する正しい因子は
        **SL 本に条件付けた** P(目標R ≥ 2 | SL)。3 つの異なる条件付けを 1 つの比にしている。
攻撃 B2 恒等式で分解し直す（live 側は本ごとの実測目標があるので厳密に書ける）。
攻撃 B3 代理の選択バイアスを live で校正する（live だけが真の目標を持つ ＝ 校正標本）。
        P(tgt≥2|SL) / P(tgt≥2|TP) は構造的に ≥ 1（大きい目標は TP になりにくい）。
        この係数を cache の代理に当てて天井比を引き直す。
攻撃 B4 天井仮説は**平均**では自分の予測を 2 倍以上外す（裾だけ当たる）。
攻撃 B5 同じ代理を、支持する向き（裾）では「代理に依存しない」と使い、
        反対する向き（正規化到達率 u）では「代理の偏り」で判定不能にしている ＝ 非対称な使用。
攻撃 B6 識別可能性: cache の本ごとの目標は復元不能。SL 本については tgt > max(mfe) という
        下限しか立たず、その下限は空虚（0.036）。§8-3 が「この 3 点が無いと問いは成立しない」と
        書いた当の量に、§1-4/§9 が「確定」を与えている。

読取のみ。書込は AUREL_RESEARCH/{scripts,data} のみ。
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
        ent, sl, tp = o.get("entry"), o.get("sl"), o.get("tp")
        if ent is None or sl is None or tp is None:
            continue
        risk = abs(float(ent) - float(sl))
        if risk <= 0:
            continue
        rows.append(dict(R=float(o["R"]), er=o["exit_reason"], mfe=o.get("mfe_R"),
                         risk=risk, tgt=abs(float(tp) - float(ent)) / risk,
                         t=o.get("entry_time") or o.get("break_time")))
    rows.sort(key=lambda r: r["t"] or 0)
    return rows

live_all = fold(os.path.join(ROOT, "setup_ledger.jsonl"))
live = live_all[:549]          # c97 の標本に凍結
cache = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
T = cache["trades"]
c24 = [t for t in T if t["year"] >= 2024]

sl = [r for r in live if r["er"] == "SL" and r["mfe"] is not None]
tp = [r for r in live if r["er"] == "TP"]
csl = [t for t in c24 if t["exit_reason"] == "SL" and t["mfe"]]
ctp = [t for t in c24 if t["exit_reason"] == "TP"]
cmfe = np.array([max(t["mfe"]) for t in csl], float)
lmfe = np.array([float(r["mfe"]) for r in sl], float)
ltgt = np.array([r["tgt"] for r in sl], float)

def two_prop_z(k1, n1, k2, n2):
    pp = (k1 + k2) / (n1 + n2)
    se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    return (k1 / n1 - k2 / n2) / se

p("=" * 100)
p("refute c97 / B — 「裾比の 95% は天井の差」を壊す")
p("=" * 100)

# ------------------------------------------------------------------ B1
p("")
p("## B1 再現と、条件付け集合の不一致")
K = 2.0
live_tail = (lmfe >= K).mean(); cache_tail = (cmfe >= K).mean()
share_live_uncond = np.mean([r["tgt"] >= K for r in live])
share_live_SL = (ltgt >= K).mean()
share_live_TP = np.mean([r["tgt"] >= K for r in tp])
share_live_TP_byR = np.mean([r["R"] >= K for r in tp])
share_cache_proxy = np.mean([t["R"] >= K for t in ctp])
p(f"- 裾: P(mfe_R ≥ 2 | SL) live {live_tail:.4f} (n {len(sl)}) / cache2024+ {cache_tail:.4f} (n {len(csl)}) "
  f"⇒ 比 **{live_tail/cache_tail:.3f} 倍**（c97: 4.81）")
p(f"- c97 の天井比 = {share_live_uncond:.4f} / {share_cache_proxy:.4f} = "
  f"**{share_live_uncond/share_cache_proxy:.3f} 倍**（c97: 4.58）⇒ 再現")
p(f"- 説明率（比ベース）{100*(share_live_uncond/share_cache_proxy)/(live_tail/cache_tail):.1f}% / "
  f"（log ベース）{100*math.log(share_live_uncond/share_cache_proxy)/math.log(live_tail/cache_tail):.1f}%（c97: 95%）")
p("")
p("**不一致**: この比の分子と分母は別の集合に条件付けられている。")
p(f"- 分子 live {share_live_uncond:.4f} = P(目標R ≥ 2) を **全 {len(live)} 本**で（SL 本では "
  f"**{share_live_SL:.4f}**、TP 本では **{share_live_TP:.4f}**）")
p(f"- 分母 cache {share_cache_proxy:.4f} = P(R ≥ 2 \\| **TP 本**) ＝ 代理")
p(f"- だが分解すべき量は P(mfe_R ≥ 2 \\| **SL**)。正しい因子は P(目標R ≥ 2 \\| SL)。")
p(f"- live で 3 つの条件付けは同じではない: SL {share_live_SL:.4f} > 無条件 {share_live_uncond:.4f} "
  f"> TP {share_live_TP:.4f}（TP 本の R で測っても {share_live_TP_byR:.4f}）"
  f" ⇒ 比は条件付けの選び方だけで {share_live_SL/share_live_TP:.2f} 倍動く。")

# ------------------------------------------------------------------ B2
p("")
p("## B2 live 側の厳密な恒等式（本ごとの実測目標があるので書ける）")
hi = [r for r in sl if r["tgt"] >= K]; lo = [r for r in sl if r["tgt"] < K]
ph = len(hi) / len(sl)
th = np.mean([r["mfe"] >= K for r in hi]); tl = np.mean([r["mfe"] >= K for r in lo])
p(f"- P(mfe≥2|SL) = P(tgt≥2|SL)·P(mfe≥2|SL,tgt≥2) + P(tgt<2|SL)·P(mfe≥2|SL,tgt<2)")
p(f"  = {ph:.4f}·{th:.4f} + {1-ph:.4f}·{tl:.4f} = {ph*th+(1-ph)*tl:.4f}（実測 {live_tail:.4f}・残差 "
  f"{ph*th+(1-ph)*tl-live_tail:+.2e}）")
p(f"- ⇒ **天井の『説明』は P(mfe≥2|SL,tgt≥2) が族間で等しいことを前提にして初めて成り立つ。"
  f"その前提＝まさに『市場の性質』の部分で、cache 側で測れていない。**")
p(f"- live の条件付き裾 P(mfe≥2|SL,tgt≥2) = **{th:.4f}**（n {len(hi)}）vs "
  f"cache の無条件裾 {cache_tail:.4f} ⇒ {th/cache_tail:.2f} 倍。"
  f"天井話が成立するには cache の条件付き裾も {th:.4f} 近辺でなければならない。")

# ------------------------------------------------------------------ B3
p("")
p("## B3 代理の選択バイアスを live で校正する（live だけが真の目標を持つ）")
p("  代理 = 「TP 本の R」。TP で決着するのは目標が近い本に偏る ⇒ P(tgt≥k|TP) は P(tgt≥k|SL) を下に外す。")
p("")
p("| k | live P(tgt≥k\\|SL) | live P(tgt≥k\\|TP) | 係数 f = SL/TP | live P(tgt≥k) 無条件 | 無条件/TP |")
p("|---|---|---|---|---|---|")
fk = {}
for k in (1.0, 1.5, 2.0, 2.5, 3.0):
    a = np.mean([r["tgt"] >= k for r in sl]); b = np.mean([r["tgt"] >= k for r in tp])
    c = np.mean([r["tgt"] >= k for r in live])
    fk[k] = (a / b if b > 0 else float("nan"))
    p(f"| {k} | {a:.4f} | {b:.4f} | **{fk[k]:.3f}** | {c:.4f} | {c/b:.3f} |")
f2 = fk[2.0]
p("")
p(f"- k=2 の校正係数 **f = {f2:.3f}**（live で実測）。これを cache の代理に当てる:")
p("")
p("| 仮定する f | cache P(tgt≥2\\|SL) | 天井比 (live SL {:.4f} / cache) | 残差倍率 = 裾比/天井比 | 説明率(log) |".format(share_live_SL))
p("|---|---|---|---|---|")
rows = []
for f_ in (1.0, 1.2, f2, 1.8, 2.2, 2.6):
    cs = share_cache_proxy * f_
    ceil_ratio = share_live_SL / cs
    resid = (live_tail / cache_tail) / ceil_ratio
    expl = 100 * math.log(ceil_ratio) / math.log(live_tail / cache_tail)
    rows.append(dict(f=f_, cache_share=cs, ceil=ceil_ratio, resid=resid, expl=expl))
    tagv = " ← c97 の暗黙の仮定（選択バイアス 0）" if f_ == 1.0 else (" ← live 実測の校正" if f_ == f2 else "")
    p(f"| {f_:.3f}{tagv} | {cs:.4f} | {ceil_ratio:.3f} | **{resid:.3f}** | {expl:.1f}% |")
p("")
base = [r for r in rows if r["f"] == 1.0][0]
cal = [r for r in rows if r["f"] == f2][0]
p(f"- **c97 の 4.58 倍／95% は f = 1.0（選択バイアスが無い）という最も有利な角での値。**")
p(f"  live で実測できる唯一の校正 f = {f2:.3f} を当てると 天井比 {cal['ceil']:.2f} 倍・説明率 "
  f"**{cal['expl']:.1f}%**・残差倍率は {base['resid']:.3f} → **{cal['resid']:.3f} 倍**"
  f"（残差は {cal['resid']/base['resid']:.1f} 倍に拡大）。")
p(f"- 向きは一方的: f ≥ 1 は構造的（大きい目標は TP になりにくい）。live で f(k) は "
  f"{min(fk.values()):.2f}〜{max(fk.values()):.2f} の範囲、k=2 で {f2:.2f}。"
  f"**f < 1 になる機構は無い ⇒ 4.58 倍は上限、95% は上限。**")

# live 側の量の bootstrap CI（説明率の不確実性）
rng = np.random.default_rng(971)
B = 4000
tails_l = (lmfe >= K).astype(float)
tgt_sl = (ltgt >= K).astype(float)
tgt_tp = np.array([r["tgt"] >= K for r in tp], float)
tails_c = (cmfe >= K).astype(float)
exps = np.empty(B); resids = np.empty(B)
for i in range(B):
    a = tails_l[rng.integers(0, len(tails_l), len(tails_l))].mean()
    b = tails_c[rng.integers(0, len(tails_c), len(tails_c))].mean()
    s_sl = tgt_sl[rng.integers(0, len(tgt_sl), len(tgt_sl))].mean()
    s_tp = tgt_tp[rng.integers(0, len(tgt_tp), len(tgt_tp))].mean()
    cp = np.mean(np.array([t["R"] >= K for t in ctp], float)[rng.integers(0, len(ctp), len(ctp))])
    f_ = s_sl / s_tp if s_tp > 0 else np.nan
    cs = cp * f_
    if b <= 0 or cs <= 0:
        exps[i] = np.nan; resids[i] = np.nan; continue
    cr = s_sl / cs
    exps[i] = 100 * math.log(cr) / math.log(a / b) if a / b > 1 and cr > 1 else np.nan
    resids[i] = (a / b) / cr
ok = ~np.isnan(exps)
p(f"- bootstrap（B {B}・live/cache 両側）: 校正後の説明率 95% 区間 "
  f"[{np.nanquantile(exps,0.025):.1f}%, {np.nanquantile(exps,0.975):.1f}%] / "
  f"残差倍率 [{np.nanquantile(resids,0.025):.2f}, {np.nanquantile(resids,0.975):.2f}] "
  f"（P(残差倍率 ≥ 1.2) = {np.nanmean(resids>=1.2):.3f}）")

# ------------------------------------------------------------------ B4
p("")
p("## B4 天井仮説は平均では自分の予測を外す（裾だけ当たる）")
lm, cm = lmfe.mean(), cmfe.mean()
E_tgt_sl_live = ltgt.mean()
E_tgt_proxy = np.mean([t["R"] for t in ctp])
p(f"- 実測比 E[mfe|SL]: live {lm:.4f} / cache {cm:.4f} = **{lm/cm:.3f} 倍**")
p(f"- 天井仮説（mfe = u·tgt・u は族不変）の予測比 = E[tgt|SL]_live / E[tgt]_cache代理 = "
  f"{E_tgt_sl_live:.4f} / {E_tgt_proxy:.4f} = **{E_tgt_sl_live/E_tgt_proxy:.3f} 倍**")
p(f"- ⇒ 天井仮説は平均比を **{(E_tgt_sl_live/E_tgt_proxy)/(lm/cm):.2f} 倍 過大予測**。")
p(f"- 同じことを u = mfe/tgt で見ると live u 平均 {np.mean(lmfe/ltgt):.4f} ＜ cache u（代理）0.835 "
  f"⇒ u は族不変ではなく **live の方が目標に対して到達しない**。"
  f"**裾（95% 説明）と平均（2.2 倍の過大予測）は同じ代理から逆の結論を出す。**")

# ------------------------------------------------------------------ B5
p("")
p("## B5 同じ代理の非対称な使用（c97 の内部不整合）")
p(f"- 裾の分解（§1-4）: 分母に代理 {share_cache_proxy:.4f} を使い、§4 で「代理に依存しない」と明記。")
p(f"  → 事実: 4.58 の分母はその代理そのもの（c97g 行 154 `share2` ＝ ctp24 の R≥2 比）。**この記述は誤り。**")
p(f"- 正規化到達率 u（§5-2・c97g G2）: 同じ代理で Δu −0.566・MWU z −8.68 が出たが、"
  f"「代理の偏りが結果と同じ向き」として主張にしない ＝ 判定不能に格下げ。")
p(f"- **支持する向きでは代理を信じ、反対する向きでは代理を疑う。偏りの向き（f ≥ 1）は "
  f"どちらの場でも同じで、裾の側でも 4.58 を上限に押し上げている。**")

# ------------------------------------------------------------------ B6
p("")
p("## B6 識別可能性 — cache の本ごとの目標は復元できない")
lbound = (cmfe >= K).mean()
p(f"- cache SL 本について立つ唯一の制約は tgt > max(mfe)（打切り）⇒ "
  f"P(tgt ≥ 2 | SL) ≥ P(mfe ≥ 2 | SL) = {lbound:.4f} ＝ **空虚な下限**（裾そのもの）。")
p(f"- cache の frozen パラメータは {cache['frozen']} で **TP 規則が無い** ⇒ 目標の復元は不可能。")
p(f"- c97 §8-3 は「(a) 本ごとの TP 距離を記録 … この 3 点が無いと問いとして成立しない」と書いている。"
  f"**その当の量について §1-4/§9 は「確定（天井 4.58 倍）」と宣言しており、同一サイクル内で矛盾。**")

# TIME 本の扱い（天井の第 3 の経路）
p("")
p(f"- 付随: cache は TIME が {np.mean([t['exit_reason']=='TIME' for t in c24]):.4f}（MAX_HOLD 288）、"
  f"live は {np.mean([r['er']=='TIME' for r in live]):.4f}（1/549）。"
  f"大きい目標の本は cache では TIME に流れて SL 標本から抜ける ⇒ "
  f"P(tgt≥2|SL) の代理バイアスは TIME 経路でもさらに下向き。")

out = dict(
    reproduce=dict(live_tail=float(live_tail), cache_tail=float(cache_tail),
                   tail_ratio=float(live_tail / cache_tail),
                   c97_ceiling_ratio=float(share_live_uncond / share_cache_proxy),
                   share_live_uncond=float(share_live_uncond), share_cache_proxy=float(share_cache_proxy)),
    conditioning=dict(live_SL=float(share_live_SL), live_uncond=float(share_live_uncond),
                      live_TP=float(share_live_TP), live_TP_byR=float(share_live_TP_byR)),
    identity=dict(p_hi=float(ph), tail_hi=float(th), tail_lo=float(tl)),
    calibration=dict(f_by_k={str(k): float(v) for k, v in fk.items()}, f2=float(f2), rows=rows,
                     expl_ci=[float(np.nanquantile(exps, 0.025)), float(np.nanquantile(exps, 0.975))],
                     resid_ci=[float(np.nanquantile(resids, 0.025)), float(np.nanquantile(resids, 0.975))]),
    means=dict(live=float(lm), cache=float(cm), ratio=float(lm / cm),
               predicted_ratio=float(E_tgt_sl_live / E_tgt_proxy),
               overprediction=float((E_tgt_sl_live / E_tgt_proxy) / (lm / cm)),
               u_live=float(np.mean(lmfe / ltgt))),
    identifiability=dict(lower_bound=float(lbound), frozen=cache["frozen"]))
json.dump(out, open(os.path.join(RES, "data", "refute_c97b.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
open(os.path.join(RES, "data", "refute_c97b_result.md"), "w", encoding="utf-8").write("\n".join(L))
p("")
p("- 書込: data/refute_c97b.json / data/refute_c97b_result.md")
