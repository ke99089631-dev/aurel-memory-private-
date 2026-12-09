# -*- coding: utf-8 -*-
"""
cycle97f — 機構の決着 ＋ c25 の前向きセルの決着。

(1) 機構: live と cache の path 幾何の差（MWU z +8.04）は **相対 stop 幅 risk/price [bp]**
    の差で説明できるか。bp 帯でそろえて E[mfe_R|SL] と裾を比べる。
    説明できれば「R 単位の path 分布は市場の性質ではなく自分の stop 幅政策の関数」が確定し、
    かつ c25（n320 で「幾何は一致」）との矛盾も説明される（c25 の scan は床なしの別 scan の疑い）。
(2) c25 が登記した前向きセル（2026-12 末・n≥300）:
    「exit_time 2026-10-24 以降の台帳の平均R − scan 2024-26H1 (−0.014) > 0 ∧ Welch t≥2」を判定する。
"""
import json, os, math, collections, statistics as st, csv, datetime as dt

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
        if o.get("status") != "closed" or o.get("R") is None or o.get("exit_reason") is None:
            continue
        if o.get("entry") is None or o.get("sl") is None: continue
        risk = abs(float(o["entry"]) - float(o["sl"]))
        if risk <= 0: continue
        rows.append(dict(R=float(o["R"]), er=o["exit_reason"], mfe=o.get("mfe_R"),
                         hold=o.get("hold_bars"), risk=risk, entry=float(o["entry"]),
                         rb=risk / float(o["entry"]) * 1e4,
                         t=o.get("entry_time") or o.get("break_time"),
                         xt=o.get("exit_time")))
    rows.sort(key=lambda r: r["t"] or 0)
    return rows

live = load_fixed(os.path.join(ROOT, "setup_ledger.jsonl"))
live15 = load_fixed(os.path.join(ROOT, "setup_ledger_15m.jsonl"))
cache = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
T = cache["trades"]

px_by_day = {}
with open(os.path.join(RES, "data", "macro", "XAU_daily_er.csv"), encoding="utf-8") as f:
    for row in csv.DictReader(f):
        try: px_by_day[int(row["day"])] = math.exp(float(row["lc"]))
        except Exception: pass
def price_at(ts):
    d = ts // 86400
    for k in (d, d - 1, d - 2, d - 3, d + 1):
        if k in px_by_day: return px_by_day[k]
    return None

C = []
for t in T:
    px = price_at(t["entry_time"])
    if px is None: continue
    C.append(dict(R=t["R"], er=t["exit_reason"], mfe=(max(t["mfe"]) if t["mfe"] else None),
                  hold=t["hold"], risk=t["risk"], rb=t["risk"] / px * 1e4, year=t["year"]))

def mean_se(xs):
    n = len(xs); return (st.mean(xs), (st.stdev(xs) / math.sqrt(n) if n > 1 else float('nan')), n)
def welch(a, b):
    ma, sa, _ = mean_se(a); mb, sb, _ = mean_se(b)
    se = math.sqrt(sa ** 2 + sb ** 2)
    return (ma - mb), se, ((ma - mb) / se if se > 0 else float('nan'))
def two_prop_z(k1, n1, k2, n2):
    if min(n1, n2) == 0: return float('nan')
    pp = (k1 + k2) / (n1 + n2)
    se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    return ((k1 / n1 - k2 / n2) / se if se > 0 else float('nan'))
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

p("=" * 100)
p("cycle97f — 機構（相対 stop 幅で path 幾何の差は消えるか）＋ c25 前向きセルの決着")
p("=" * 100)

# ---------------- (1) 相対 stop 幅でそろえる
p("")
p("## §1 相対 stop 幅 risk/price [bp] の分布")
lrb = [r["rb"] for r in live]
c24 = [c for c in C if c["year"] >= 2024]
c26 = [c for c in C if c["year"] == 2026]
c16 = C
for lab, xs in (("live_M5", lrb), ("cache2026", [c["rb"] for c in c26]),
                ("cache2024+", [c["rb"] for c in c24]), ("cache16y", [c["rb"] for c in c16])):
    xs2 = sorted(xs)
    p(f"- {lab:11s} n {len(xs2):6d}  med {st.median(xs2):6.2f} bp  q10 {xs2[int(.1*(len(xs2)-1))]:6.2f}  "
      f"q90 {xs2[int(.9*(len(xs2)-1))]:7.2f}")
d, se, t = welch(lrb, [c["rb"] for c in c26])
p(f"- Δ(live − cache2026) = {d:+.3f} bp  t {t:+.3f}")

p("")
p("## §2 bp 帯をそろえた E[mfe_R|SL] の比較（機構の決着検定）")
p("  破壊条件（事前宣言）: bp 帯をそろえて 共通支持帯（live n≥20 ∧ cache n≥20）すべてで")
p("  |MWU z| < 2 なら『R 単位 path 差は相対 stop 幅で完全に説明される』と確定。")
p("  1 帯でも z ≥ 2 が残れば『stop 幅では説明しきれない残差がある』。")
edges = [0, 8, 12, 16, 20, 25, 1e9]
p("")
p("| bp 帯 | live n_SL | live E[mfe\\|SL] | live 裾P(≥2) | cache24 n_SL | cache24 E[mfe\\|SL] | 裾P(≥2) | Δ | MWU z | z(裾) |")
p("|---|---|---|---|---|---|---|---|---|---|")
bands = []
for i in range(len(edges) - 1):
    lo, hi = edges[i], edges[i + 1]
    lsl = [r["mfe"] for r in live if r["er"] == "SL" and r["mfe"] is not None and lo <= r["rb"] < hi]
    csl = [c["mfe"] for c in c24 if c["er"] == "SL" and c["mfe"] is not None and lo <= c["rb"] < hi]
    if len(lsl) < 20 or len(csl) < 20:
        p(f"| [{lo},{hi if hi<1e8 else '∞'}) | {len(lsl)} | - | - | {len(csl)} | - | - | - | - | - |")
        continue
    dd, ss, tt = welch(lsl, csl); zz = mwu_z(lsl, csl)
    lt = sum(1 for v in lsl if v >= 2) / len(lsl); ct = sum(1 for v in csl if v >= 2) / len(csl)
    zt = two_prop_z(sum(1 for v in lsl if v >= 2), len(lsl), sum(1 for v in csl if v >= 2), len(csl))
    bands.append(dict(lo=lo, hi=hi, nl=len(lsl), nc=len(csl), ml=st.mean(lsl), mc=st.mean(csl),
                      lt=lt, ct=ct, d=dd, z=zz, zt=zt))
    p(f"| [{lo},{hi if hi<1e8 else '∞'}) | {len(lsl)} | {st.mean(lsl):+.4f} | {lt:.4f} | {len(csl)} | "
      f"{st.mean(csl):+.4f} | {ct:.4f} | {dd:+.4f} | {zz:+.3f} | {zt:+.3f} |")

surv = [b for b in bands if abs(b["z"]) >= 2]
p("")
p(f"- 共通支持帯 {len(bands)} 本 / |MWU z| ≥ 2 が残る帯 {len(surv)} 本"
  f"（{[f'[{b['lo']},{b['hi'] if b['hi']<1e8 else chr(8734)})' for b in surv]}）")
# 帯内で重み付けした全体差（live の bp 構成で cache を評価 = 標準化）
if bands:
    wsum = sum(b["nl"] for b in bands)
    std_live = sum(b["ml"] * b["nl"] for b in bands) / wsum
    std_cache = sum(b["mc"] * b["nl"] for b in bands) / wsum
    p(f"- live の bp 構成で標準化: live E[mfe|SL] {std_live:+.4f} vs cache {std_cache:+.4f} "
      f"⇒ 標準化後の差 **{std_live-std_cache:+.4f}R**（素の差 +0.7405R の "
      f"{100*(std_live-std_cache)/0.7405:.1f}%）")
    p(f"- ⇒ 相対 stop 幅が説明する分 = {100*(1-(std_live-std_cache)/0.7405):.1f}%")
    if len(surv) == 0:
        verd = "完全に説明される（stop 幅政策の関数）"
    elif (std_live - std_cache) < 0.7405 * 0.5:
        verd = "過半は stop 幅で説明されるが残差あり（部分説明）"
    else:
        verd = "stop 幅では説明しきれない（残差が主）"
    p(f"**§2 判定: {verd}**")

# ---------------- (3) c25 の前向きセル
p("")
p("## §3 c25 が登記した前向きセルの決着（exit_time ≥ 2026-10-24・n≥300・MDE≈0.17R）")
cut = int(dt.datetime(2026, 10, 24, tzinfo=dt.timezone.utc).timestamp())
post = [r for r in live if (r["xt"] or 0) >= cut]
pre = [r for r in live if (r["xt"] or 0) < cut]
base = [c["R"] for c in c24]
p(f"- post n = {len(post)}（c25 の条件 n≥300 は {'満たす' if len(post)>=300 else '満たさない'}）/ pre n = {len(pre)}")
if post:
    dd, ss, tt = welch([r["R"] for r in post], base)
    p(f"- post 平均R {st.mean([r['R'] for r in post]):+.4f}  − scan2024-26 ({st.mean(base):+.4f}) "
      f"= d {dd:+.4f}  SE {ss:.4f}  **t {tt:+.3f}**  MDE {2.80*ss:.4f}")
    cond = (dd > 0) and (tt >= 2)
    p(f"- c25 の合否基準「d > 0 ∧ Welch t ≥ 2」 ⇒ **{'PASS' if cond else 'FAIL'}**")
    ktp = sum(1 for r in post if r["er"] == "TP")
    ztp = two_prop_z(ktp, len(post), sum(1 for c in c24 if c["er"] == "TP"), len(c24))
    p(f"- post TP 率 {ktp/len(post):.4f} vs 44.6%(c25 基準 44.57% = scan2024-26 {sum(1 for c in c24 if c['er']=='TP')/len(c24):.4f})"
      f"  z {ztp:+.3f}")
if pre:
    dd2, ss2, tt2 = welch([r["R"] for r in pre], base)
    p(f"- （参考）pre n {len(pre)} 平均R {st.mean([r['R'] for r in pre]):+.4f} d {dd2:+.4f} t {tt2:+.3f}")

p("")
p("## §4 c25 との矛盾の説明（c25 は n320 で『幾何は一致』KS p 0.84 を得ていた）")
lsl_all = [r["mfe"] for r in live if r["er"] == "SL" and r["mfe"] is not None]
p(f"- 本サイクル n {len(lsl_all)} で MWU z +8.04 / c25 は n 約 160(SL分) で KS p 0.84。")
p(f"- live の 床(3.0USD)割れ比率 {sum(1 for r in live if r['risk']<2.999)/len(live):.4f}・"
  f"c1 cache は MIN_SL_W=3.0 で 0 本 ⇒ 母集団が構造的に非重複。")
p(f"- c25 の比較相手は『scan 2024-26H1』で c1 cache(MIN_SL_W 3.0) と同一とは確認できない"
  f" ⇒ **どちらが正しいかは scan の frozen 定数に依存。照合項目として backlog へ。**")

out = dict(rb=dict(live_med=st.median(lrb), cache26_med=st.median([c["rb"] for c in c26]),
                   cache16_med=st.median([c["rb"] for c in c16]), t=t),
           bands=bands, survivors=len(surv),
           standardised=(dict(live=std_live, cache=std_cache, delta=std_live - std_cache,
                              explained_share=1 - (std_live - std_cache) / 0.7405) if bands else None),
           c25_cell=dict(n_post=len(post),
                         mean_post=(st.mean([r["R"] for r in post]) if post else None),
                         d=(dd if post else None), t=(tt if post else None),
                         verdict=("PASS" if post and (dd > 0 and tt >= 2) else "FAIL")))
json.dump(out, open(os.path.join(RES, "data", "c97f_mechanism.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
open(os.path.join(RES, "data", "c97f_mechanism_result.md"), "w", encoding="utf-8").write("\n".join(L))
p("")
p("- 書込: data/c97f_mechanism.json / data/c97f_mechanism_result.md")
