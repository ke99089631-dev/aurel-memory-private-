# -*- coding: utf-8 -*-
"""
cycle97g — 残差の正体: **目標 R による打切り（censoring）**。

c97f で「相対 stop 幅」は差の 14.1% しか説明しなかった。残差の候補:
  mfe_R|SL は構造的に **その本の目標 R で上から抑えられている**
  （目標に触れば TP として記帳されるので、SL 本の mfe は目標未満しか取れない）。
  live の目標R 平均 2.289 / cache の目標R ≈ E[R|TP] 1.18 ⇒ 1.94 倍の天井差。
  ならば E[mfe_R|SL] の 2.31 倍差はほぼ天井差の写像にすぎない。

検定:
  G1 live: P(mfe_R ≥ 目標R | SL) を印字（0 なら天井は厳密に効いている）
  G2 目標R で正規化した到達率 u = mfe_R / 目標R を live と cache で比較
     （cache は目標R が記録に無いので、同年の E[R|TP] と TP 本の R 分布から代理を作る）
  G3 天井をそろえる: cache の各 SL 本に live の目標R 分布を割り当てても
     cache の裾 P(u ≥ 2/目標R) は live に届くか（打切り以外の差の有無）
  破壊条件: 正規化後の差が |MWU z| < 2 ∧ |Δu| < 0.10 なら
     「E[mfe_R|SL] の差は目標R の天井差の写像 = 比較してはいけない量」と確定。
"""
import json, os, math, collections, statistics as st

ROOT = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
RES = os.path.join(ROOT, "AUREL_RESEARCH")
L = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

SKIP = {"kind", "target", "logged_at"}
def load_fixed(path):
    state, order = {}, []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line: continue
        try: o = json.loads(line)
        except Exception: continue
        if o.get("kind") == "setup" and o.get("id"):
            state[o["id"]] = dict(o); order.append(o["id"])
        elif o.get("kind") == "update" and o.get("target") in state:
            for k, v in o.items():
                if k not in SKIP: state[o["target"]][k] = v
    rows = []
    for sid in order:
        o = state[sid]
        if o.get("status") != "closed" or o.get("R") is None or o.get("exit_reason") is None: continue
        if o.get("entry") is None or o.get("sl") is None or o.get("tp") is None: continue
        risk = abs(float(o["entry"]) - float(o["sl"]))
        if risk <= 0: continue
        rows.append(dict(R=float(o["R"]), er=o["exit_reason"], mfe=o.get("mfe_R"),
                         risk=risk, tgt=abs(float(o["tp"]) - float(o["entry"])) / risk))
    return rows

live = load_fixed(os.path.join(ROOT, "setup_ledger.jsonl"))
cache = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
T = cache["trades"]

def mwu_z(a, b):
    comb = sorted([(v, 0) for v in a] + [(v, 1) for v in b])
    n1, n2 = len(a), len(b); N = n1 + n2
    ranks = [0.0] * N; i = 0; ts = 0.0
    while i < N:
        j = i
        while j + 1 < N and comb[j + 1][0] == comb[i][0]: j += 1
        r = (i + j) / 2.0 + 1.0; c = j - i + 1; ts += c ** 3 - c
        for k in range(i, j + 1): ranks[k] = r
        i = j + 1
    R1 = sum(ranks[k] for k in range(N) if comb[k][1] == 0)
    sd = math.sqrt((n1 * n2 / 12.0) * ((N + 1) - ts / (N * (N - 1))))
    return (((R1 - n1 * (n1 + 1) / 2.0) - n1 * n2 / 2.0) / sd if sd > 0 else float('nan'))
def mean_se(xs):
    n = len(xs); return (st.mean(xs), (st.stdev(xs) / math.sqrt(n) if n > 1 else float('nan')))
def welch(a, b):
    ma, sa = mean_se(a); mb, sb = mean_se(b)
    se = math.sqrt(sa ** 2 + sb ** 2)
    return (ma - mb), se, ((ma - mb) / se if se > 0 else float('nan'))
def q(xs, u):
    xs = sorted(xs); i = u * (len(xs) - 1)
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)

p("=" * 100)
p("cycle97g — 残差の正体の検定: 目標 R による打切り（censoring）")
p("=" * 100)

# ---- G1 天井は厳密に効いているか
sl = [r for r in live if r["er"] == "SL" and r["mfe"] is not None]
tp = [r for r in live if r["er"] == "TP"]
viol = sum(1 for r in sl if r["mfe"] >= r["tgt"])
p("")
p("## G1 天井の厳密性（live）")
p(f"- live SL 本 n {len(sl)} / そのうち mfe_R ≥ 自分の目標R の本 = **{viol}**（比率 {viol/len(sl):.4f}）")
p(f"  ⇒ 天井は{'厳密に効いている（打切りは構造的）' if viol==0 else '厳密ではない'}")
p(f"- live 目標R: 全体 mean {st.mean([r['tgt'] for r in live]):.4f} med {st.median([r['tgt'] for r in live]):.4f}"
  f" / SL 本 mean {st.mean([r['tgt'] for r in sl]):.4f} med {st.median([r['tgt'] for r in sl]):.4f}"
  f" / TP 本 mean {st.mean([r['tgt'] for r in tp]):.4f}")
# cache の目標R 代理 = TP 本の R（TP で決着した本の R はそのまま目標R）
for lo, lab in ((2024, "cache2024+"), (2026, "cache2026"), (2010, "cache16y")):
    ctp = [t["R"] for t in T if t["year"] >= lo and t["exit_reason"] == "TP"]
    p(f"- {lab} の目標R 代理（TP 本の R）: mean {st.mean(ctp):.4f} med {st.median(ctp):.4f} "
      f"q90 {q(ctp,0.9):.3f}  P(目標R ≥ 2) {sum(1 for v in ctp if v>=2)/len(ctp):.4f}")
p(f"- live  TP 本の R: P(≥2) {sum(1 for r in tp if r['R']>=2)/len(tp):.4f}")

# ---- G2 正規化到達率 u = mfe/目標
p("")
p("## G2 目標R で正規化した到達率 u = mfe_R / 目標R（SL 本のみ）")
u_live = [r["mfe"] / r["tgt"] for r in sl if r["tgt"] > 0]
# cache: 本ごとの目標R は無い ⇒ 同年の TP 本の R からブートストラップで割り当て（10 反復の平均）
import random
random.seed(97)
cs = [t for t in T if t["year"] >= 2024 and t["exit_reason"] == "SL" and t["mfe"]]
ctp_by_year = collections.defaultdict(list)
for t in T:
    if t["year"] >= 2024 and t["exit_reason"] == "TP":
        ctp_by_year[t["year"]].append(t["R"])
res = []
for rep in range(10):
    u_c = []
    for t in cs:
        pool = ctp_by_year.get(t["year"]) or ctp_by_year[2024]
        tg = random.choice(pool)
        if tg > 0:
            u_c.append(min(max(t["mfe"]) / tg, 1.0) if False else max(t["mfe"]) / tg)
    res.append(u_c)
u_cache = res[0]
means = [st.mean(r) for r in res]
p(f"- live  u: n {len(u_live)}  mean {st.mean(u_live):.4f}  med {st.median(u_live):.4f}  "
  f"q75 {q(u_live,0.75):.4f}  q90 {q(u_live,0.9):.4f}")
p(f"- cache u（同年 TP 本の R を目標R として割当・10 反復）: n {len(u_cache)}  "
  f"mean {st.mean(means):.4f} (反復 sd {st.pstdev(means):.4f})  med {st.median(u_cache):.4f}  "
  f"q75 {q(u_cache,0.75):.4f}  q90 {q(u_cache,0.9):.4f}")
d, se, t_ = welch(u_live, u_cache); z = mwu_z(u_live, u_cache)
p(f"- Δu {d:+.4f}  SE {se:.4f}  t {t_:+.3f} | MWU z {z:+.3f}")
p(f"- 素の E[mfe_R|SL] 差 +0.7405R（2.31 倍）→ 正規化後 Δu {d:+.4f}"
  f"（倍率 {st.mean(u_live)/st.mean(means):.3f} 倍）")
shrink = 1 - abs(d) / abs(st.mean(u_live) - st.mean(u_cache)) if False else None
p(f"- 打切りで説明される割合（倍率ベース）= "
  f"{100*(1 - (st.mean(u_live)/st.mean(means) - 1)/(1.3077/0.5672 - 1)):.1f}%")

broken = (abs(z) < 2) and (abs(d) < 0.10)
p("")
p(f"**G2 判定: {'打切りの写像と確定（この量は族間で比較してはいけない）' if broken else '打切りだけでは説明しきれない残差あり'}**")
p(f"  （事前宣言の破壊条件 |MWU z| < 2 ∧ |Δu| < 0.10 ⇒ z {z:+.3f} / Δu {d:+.4f}）")

# ---- G3 天井をそろえた裾
p("")
p("## G3 裾 P(mfe_R ≥ 2 | SL) を天井で条件付ける")
p("")
p("| 標本 | 目標R ≥ 2 の本の割合 | その部分集合での P(mfe_R≥2\\|SL) | 無条件 P(mfe_R≥2\\|SL) |")
p("|---|---|---|---|")
sub = [r for r in sl if r["tgt"] >= 2]
p(f"| live | {sum(1 for r in live if r['tgt']>=2)/len(live):.4f} | "
  f"{(sum(1 for r in sub if r['mfe']>=2)/len(sub) if sub else float('nan')):.4f} (n {len(sub)}) | "
  f"{sum(1 for r in sl if r['mfe']>=2)/len(sl):.4f} |")
ctp24 = [t["R"] for t in T if t["year"] >= 2024 and t["exit_reason"] == "TP"]
share2 = sum(1 for v in ctp24 if v >= 2) / len(ctp24)
p(f"| cache2024+ | {share2:.4f}（TP 本の R から推定） | "
  f"— (目標R が本ごとに無く部分集合を作れない ⇒ needs data) | "
  f"{sum(1 for t in cs if max(t['mfe'])>=2)/len(cs):.4f} |")
p("")
p(f"- **live で目標R ≥ 2 の本は {sum(1 for r in live if r['tgt']>=2)/len(live):.1%}・"
  f"cache では {share2:.1%}** ⇒ 無条件の裾比 "
  f"{(sum(1 for r in sl if r['mfe']>=2)/len(sl))/(sum(1 for t in cs if max(t['mfe'])>=2)/len(cs)):.2f} 倍のうち、"
  f"天井が 2R を許す本の比 {(sum(1 for r in live if r['tgt']>=2)/len(live))/share2:.2f} 倍が機械的に含まれる。")

out = dict(G1=dict(n_sl=len(sl), violations=viol,
                   live_tgt_mean=st.mean([r["tgt"] for r in live]),
                   live_tgt_sl_mean=st.mean([r["tgt"] for r in sl])),
           G2=dict(u_live_mean=st.mean(u_live), u_cache_mean=st.mean(means),
                   delta=d, t=t_, mwu_z=z, n_live=len(u_live), n_cache=len(u_cache),
                   verdict=("CENSORING" if broken else "RESIDUAL")),
           G3=dict(live_share_tgt_ge2=sum(1 for r in live if r["tgt"] >= 2) / len(live),
                   cache_share_tgt_ge2=share2,
                   live_tail=sum(1 for r in sl if r["mfe"] >= 2) / len(sl),
                   cache_tail=sum(1 for t in cs if max(t["mfe"]) >= 2) / len(cs)))
json.dump(out, open(os.path.join(RES, "data", "c97g_censoring.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
open(os.path.join(RES, "data", "c97g_censoring_result.md"), "w", encoding="utf-8").write("\n".join(L))
p("")
p("- 書込: data/c97g_censoring.json / data/c97g_censoring_result.md")
