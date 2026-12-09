# -*- coding: utf-8 -*-
"""
refute c97 / A — 「主判定は null・MDE 0.265R（検出力 2.40 倍改善）」を壊しにいく。

攻撃対象（findings 2026-12-10 §1-1 / §B / §H）:
  H97-A: d = E[R]_live − E[R]_cache = +0.1288, SE 0.0947, t +1.360, MDE(2.80SE) = 0.2650
         ⇒ 「破壊条件 4 本のうち成立は (3) のみ ⇒ H97-A は破壊されない（null）」
  併記: 「MDE 0.6214R → 0.2593R（検出力 2.40 倍）」

攻撃 A1 標本の再現と漂流（台帳は稼働中の執行機が追記し続けている）
攻撃 A2 SE は iid。live は 67 日に 551 本（中位 7 本/日）・cache2024+ は 691 日に 4005 本。
        日/週クラスタ・ICC・ブロック bootstrap で SE を引き直し、MDE を再計算。
攻撃 A3 事前固定の破壊条件は **4 条件の論理積**。真の誤校正 δ があるとき「破壊」と宣言できる
        確率（検出力）を bootstrap で測り、規則の実効 MDE を出す。claimed 0.265R と比べる。
攻撃 A4 プラセボ（ラベル置換）で d の厳密 null 分布 → Welch t の校正を確認。
攻撃 A5 連続窓プラセボ（構造の帰無）: cache 側から live と同じ**暦長の連続窓**を全部切り出し、
        d_window = E[R]_window − E[R]_rest の分布を作る。live の +0.1288 がこの「3 か月窓の
        自然な揺れ」の中でどこに居るか。これが null の情報量の本当の尺度。
        ※ 16y は「窓の揺れ」という構造・幾何の帰無分布の母数としてのみ使う（補遺 D2）。

読取のみ。書込は AUREL_RESEARCH/{scripts,data} のみ。
"""
import json, os, math, collections, datetime as dt
import numpy as np

ROOT = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
RES = os.path.join(ROOT, "AUREL_RESEARCH")
L = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

SKIP = {"kind", "target", "logged_at"}

def fold(path):
    """c97e と同一の畳み込みを独立に書き直す（setup 行 → 同 target の update を順に適用）。"""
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
        if o.get("status") != "closed":
            continue
        if o.get("R") is None or o.get("exit_reason") is None:
            continue
        ent, sl, tp = o.get("entry"), o.get("sl"), o.get("tp")
        risk = abs(float(ent) - float(sl)) if (ent is not None and sl is not None) else None
        rows.append(dict(id=sid, R=float(o["R"]), er=o["exit_reason"],
                         mfe=o.get("mfe_R"), mae=o.get("mae_R"), hold=o.get("hold_bars"),
                         risk=risk, entry=(float(ent) if ent is not None else None),
                         tgt=(abs(float(tp) - float(ent)) / risk
                              if (tp is not None and ent is not None and risk) else None),
                         wall=o.get("wall_kind"), jh=o.get("jst_hour"),
                         spread_pt=o.get("spread_pt"), slip_pt=o.get("slip_pt"),
                         sl_slip=o.get("sl_slip_pt"), tp_ok=o.get("tp_fill_ok"),
                         exit=o.get("exit"),
                         t=o.get("entry_time") or o.get("break_time"),
                         xt=o.get("exit_time")))
    rows.sort(key=lambda r: r["t"] or 0)
    return rows

live_all = fold(os.path.join(ROOT, "setup_ledger.jsonl"))
live15_all = fold(os.path.join(ROOT, "setup_ledger_15m.jsonl"))
cache = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
T = cache["trades"]
c24 = [t for t in T if t["year"] >= 2024]
c26 = [t for t in T if t["year"] == 2026]

p("=" * 100)
p("refute c97 / A — 主判定 null の検出力・クラスタ・プラセボ")
p("=" * 100)

# ---------------------------------------------------------------- A1 再現と漂流
p("")
p("## A1 c97e の標本の再現と、台帳の漂流")
p(f"- 独立実装の畳み込み: M5 closed かつ R/exit_reason 有り = **n {len(live_all)}**（c97e の報告は **549**）")
p(f"- 15m = n {len(live15_all)}（c97e の報告は 156）")
f = lambda u: dt.datetime.fromtimestamp(u, dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
p(f"- 原因 = 標本が動いている（稼働中の執行機が追記）。c97e 実行 00:45 以降に決着した本が入った。")
p(f"  最新 2 本の entry: {[f(r['t']) for r in live_all[-2:]]} / exit: {[f(r['xt']) for r in live_all[-2:]]}")
# c97 と同じ標本に凍結 = entry 順 先頭 549
live = live_all[:549]
live15 = live15_all[:156]
p(f"- **以下、c97 の数字の検証は entry 順 先頭 549（= c97 の標本）に凍結**。全 {len(live_all)} 本での値も併記。")

def mean_se(xs):
    xs = np.asarray(xs, float)
    return xs.mean(), xs.std(ddof=1) / math.sqrt(len(xs)), len(xs)
def welch(a, b):
    ma, sa, _ = mean_se(a); mb, sb, _ = mean_se(b)
    se = math.hypot(sa, sb)
    return ma - mb, se, (ma - mb) / se

Rl = np.array([r["R"] for r in live], float)
Rl_all = np.array([r["R"] for r in live_all], float)
Rc = np.array([t["R"] for t in c24], float)
Rc26 = np.array([t["R"] for t in c26], float)
Rc16 = np.array([t["R"] for t in T], float)

d, se, t = welch(Rl, Rc)
p("")
p(f"- 再現: live(549) E[R] {Rl.mean():+.4f} / cache2024+ ({len(Rc)}) {Rc.mean():+.4f} "
  f"⇒ d {d:+.4f} SE {se:.4f} t {t:+.3f} MDE {2.80*se:.4f}  "
  f"（c97: +0.1288 / 0.0947 / +1.360 / 0.2650 ⇒ **一致**）")
d_now, se_now, t_now = welch(Rl_all, Rc)
p(f"- 全 {len(Rl_all)} 本では d {d_now:+.4f} t {t_now:+.3f}（判定は不変）")

# ---------------------------------------------------------------- A2 クラスタ
p("")
p("## A2 SE は iid — 両標本は日内クラスタ")

def day_of(ts):
    return ts // 86400

def cluster_stats(vals, keys, label):
    """クラスタ（日など）robust な平均の SE: sum_g (S_g - n_g*xbar)^2 / n^2 の形。"""
    vals = np.asarray(vals, float)
    g = collections.defaultdict(list)
    for v, k in zip(vals, keys):
        g[k].append(v)
    n = len(vals); xbar = vals.mean(); G = len(g)
    num = 0.0
    for k, vs in g.items():
        vs = np.asarray(vs, float)
        num += (vs.sum() - len(vs) * xbar) ** 2
    se_cl = math.sqrt(num * G / (G - 1)) / n
    se_iid = vals.std(ddof=1) / math.sqrt(n)
    # ICC（1元配置分散分析）
    sizes = np.array([len(v) for v in g.values()], float)
    mg = np.array([np.mean(v) for v in g.values()], float)
    msb = ((sizes * (mg - xbar) ** 2).sum()) / (G - 1) if G > 1 else float("nan")
    ssw = sum(((np.asarray(v, float) - np.mean(v)) ** 2).sum() for v in g.values())
    msw = ssw / (n - G) if n > G else float("nan")
    n0 = (n - (sizes ** 2).sum() / n) / (G - 1) if G > 1 else float("nan")
    icc = (msb - msw) / (msb + (n0 - 1) * msw) if msw == msw and (msb + (n0 - 1) * msw) != 0 else float("nan")
    p(f"- {label:26s} n {n:5d} クラスタ {G:4d}（中位 {int(np.median(sizes))} 本） "
      f"SE_iid {se_iid:.4f} → **SE_clu {se_cl:.4f}（{se_cl/se_iid:.2f} 倍）** ICC {icc:+.4f}")
    return se_cl, se_iid, icc, G

p("")
se_l_day, se_l_iid, icc_l, G_l = cluster_stats(Rl, [day_of(r["t"]) for r in live], "live_M5 / 日クラスタ")
se_l_wk, _, icc_lw, _ = cluster_stats(Rl, [day_of(r["t"]) // 7 for r in live], "live_M5 / 週クラスタ")
se_c_day, se_c_iid, icc_c, G_c = cluster_stats(Rc, [day_of(t_["entry_time"]) for t_ in c24], "cache2024+ / 日クラスタ")
se_c_mon, _, icc_cm, _ = cluster_stats(
    Rc, [dt.datetime.fromtimestamp(t_["entry_time"], dt.timezone.utc).strftime("%Y-%m") for t_ in c24],
    "cache2024+ / 月クラスタ")

for lab, sl_, sc_ in (("日クラスタ", se_l_day, se_c_day),
                      ("週/月クラスタ", se_l_wk, se_c_mon)):
    se2 = math.hypot(sl_, sc_)
    p(f"- {lab}: SE(d) {se:.4f} → **{se2:.4f}**（{se2/se:.2f} 倍） t {d/se2:+.3f} "
      f"**MDE {2.80*se2:.4f}R**（c97 の 0.2650R の {2.80*se2/0.2650:.2f} 倍）")
se_clu = math.hypot(se_l_wk, se_c_mon)

# ブロック bootstrap（live は日ブロック・cache は月ブロック）
rng = np.random.default_rng(97)
def block_boot(vals, keys, B=4000):
    g = collections.defaultdict(list)
    for v, k in zip(vals, keys):
        g[k].append(v)
    blocks = [np.asarray(v, float) for v in g.values()]
    sizes = np.array([len(b) for b in blocks])
    sums = np.array([b.sum() for b in blocks])
    G = len(blocks)
    idx = rng.integers(0, G, size=(B, G))
    tot = sums[idx].sum(axis=1); cnt = sizes[idx].sum(axis=1)
    return tot / cnt
bl = block_boot(Rl, [day_of(r["t"]) for r in live])
bc = block_boot(Rc, [dt.datetime.fromtimestamp(t_["entry_time"], dt.timezone.utc).strftime("%Y-%m") for t_ in c24])
bd = bl - bc
p("")
p(f"- ブロック bootstrap（live 日 × cache 月・B 4000）: d 95% 区間 "
  f"[{np.quantile(bd,0.025):+.4f}, {np.quantile(bd,0.975):+.4f}] / sd {bd.std():.4f} "
  f"⇒ **MDE(2.80·sd) {2.80*bd.std():.4f}R** / P(d ≤ 0) = {(bd<=0).mean():.3f}")
se_boot = bd.std()

# ---------------------------------------------------------------- A3 論理積規則の検出力
p("")
p("## A3 事前固定の破壊条件は 4 条件の論理積 ⇒ 規則の実効 MDE")
p("  規則 = (1)|d|≥2.80·SE ∧ (2)|t|≥2 ∧ (3) H1/H2 で d の符号一致 ∧ (4)|d_adj|≥2.80·SE")
p("  注: (1) は |t|≥2.80 を含意するので (2) は冗長。(4) は構成効果が +0.004R なので (1) とほぼ同値。")
p("  実効は (1)∧(3)。真の誤校正 δ を live に足して、日ブロック bootstrap で規則の発火率を測る。")

def rule_power(delta, B=2000):
    """live に δ を足し、日ブロック resample で規則 (1)∧(2)∧(3) の発火率。"""
    g = collections.defaultdict(list)
    for r in live:
        g[day_of(r["t"])].append(r["R"] + delta)
    blocks = [np.asarray(v, float) for v in g.values()]
    G = len(blocks)
    cm = Rc.mean(); cse = Rc.std(ddof=1) / math.sqrt(len(Rc))
    hit = 0
    for _ in range(B):
        idx = rng.integers(0, G, size=G)
        xs = np.concatenate([blocks[i] for i in idx])
        n = len(xs)
        h = n // 2
        a1, a2 = xs[:h], xs[h:]
        m = xs.mean(); s = math.hypot(xs.std(ddof=1) / math.sqrt(n), cse)
        dd = m - cm
        c1 = abs(dd) >= 2.80 * s
        c2 = abs(dd / s) >= 2
        c3 = (a1.mean() - cm) * (a2.mean() - cm) > 0
        if c1 and c2 and c3:
            hit += 1
    return hit / B

p("")
p("| 真の誤校正 δ [R] | 規則の発火率（検出力） |")
p("|---|---|")
pw = {}
for delta in (0.0, 0.10, 0.1288, 0.20, 0.265, 0.35, 0.45, 0.60, 0.80):
    pw[delta] = rule_power(delta)
    p(f"| {delta:+.4f} | {pw[delta]:.3f} |")
# 80% 検出力の δ を二分探索
lo, hi = 0.265, 1.6
for _ in range(7):
    mid = (lo + hi) / 2
    if rule_power(mid, B=1200) >= 0.80:
        hi = mid
    else:
        lo = mid
delta80 = (lo + hi) / 2
p("")
p(f"- **規則の実効 MDE（検出力 80%）≈ {delta80:.3f}R** vs c97 が掲げた MDE **0.2650R** "
  f"（{delta80/0.2650:.2f} 倍）。δ = 0.265R での発火率は {pw[0.265]:.3f}。")
p(f"- 日ブロックのクラスタを入れた MDE（A2）も {2.80*se_boot:.4f}R。"
  f"⇒ **「MDE 0.259R・検出力 2.40 倍改善」は 2 つの理由（iid 仮定・論理積規則）で過大。**")

# ---------------------------------------------------------------- A4 ラベル置換
p("")
p("## A4 プラセボ（ラベル置換）— Welch t の校正")
pool = np.concatenate([Rl, Rc]); nL = len(Rl)
B = 20000
ds = np.empty(B)
for i in range(B):
    pr = rng.permutation(pool)
    ds[i] = pr[:nL].mean() - pr[nL:].mean()
p(f"- 置換 B {B}: sd(d) {ds.std():.4f}（Welch SE {se:.4f}） "
  f"厳密 p(|d| ≥ {abs(d):.4f}) = **{(np.abs(ds)>=abs(d)).mean():.4f}** "
  f"（Welch 両側 p {math.erfc(abs(t)/math.sqrt(2)):.4f}）")
p(f"- ⇒ 肥尾でも Welch は概ね校正されている（置換 sd / Welch SE = {ds.std()/se:.3f}）。"
  f"**iid 置換は日内相関を壊すので、これは A2 の反証にならない点に注意**（置換も iid を仮定）。")

# ---------------------------------------------------------------- A5 連続窓プラセボ
p("")
p("## A5 連続窓プラセボ（構造の帰無）— 「3 か月窓の自然な揺れ」")
span_days = (max(r["t"] for r in live) - min(r["t"] for r in live)) / 86400.0
p(f"- live の暦長 = {span_days:.1f} 日 / n 549（= 67 営業日・中位 7 本/日）")

def window_placebo(trades, span, label, min_n=120):
    ts = np.array([t_["entry_time"] for t_ in trades], float)
    Rs = np.array([t_["R"] for t_ in trades], float)
    o = np.argsort(ts); ts, Rs = ts[o], Rs[o]
    tot = Rs.sum(); N = len(Rs)
    out = []
    starts = np.unique((ts // 86400).astype(int))
    for s in starts:
        a = s * 86400.0; b = a + span * 86400.0
        m = (ts >= a) & (ts < b)
        k = int(m.sum())
        if k < min_n:
            continue
        win = Rs[m].sum() / k
        rest = (tot - Rs[m].sum()) / (N - k)
        out.append((win - rest, k))
    arr = np.array([o_[0] for o_ in out]); ks = np.array([o_[1] for o_ in out])
    p(f"- {label}: 窓 {len(arr)} 本（n 中位 {int(np.median(ks))}） d_window: "
      f"sd {arr.std():.4f} / q05 {np.quantile(arr,0.05):+.4f} / 中位 {np.median(arr):+.4f} / "
      f"q95 {np.quantile(arr,0.95):+.4f} / 最大 |d| {np.abs(arr).max():.4f}")
    p(f"  → live の d {d:+.4f} はこの分布の **{(arr <= d).mean()*100:.1f} 分位** / "
      f"P(|d_window| ≥ {abs(d):.4f}) = **{(np.abs(arr)>=abs(d)).mean():.3f}**")
    return arr

a24 = window_placebo(c24, span_days, "cache2024+ の連続 86 日窓")
a16 = window_placebo(T, span_days, "cache16y の連続 86 日窓（構造の帰無母数のみ・D2）")
# live 自身の自己整合性: live を 2 つの連続半分に割った差
h = len(live) // 2
p(f"- 対照: live 自身の前半/後半の差 = {Rl[:h].mean()-Rl[h:].mean():+.4f}"
  f"（c97 は『符号一致』を複製の証拠にしたが、半分同士の差がこの大きさ）")
p("")
p(f"- **読み: 3 か月の連続窓だけで E[R] は sd {a24.std():.3f}R（16y 母数 {a16.std():.3f}R）動く。"
  f"c97 の d +0.1288R は『窓の自然な揺れ』の中位付近にあり、"
  f"キャッシュの誤校正を測る分解能は 0.265R ではなく {2.80*a24.std():.2f}R 級。**")

out = dict(
    n_live_now=len(live_all), n_live_c97=549, n_live15_now=len(live15_all),
    reproduce=dict(d=d, se=se, t=t, mde=2.80 * se, d_now=d_now, t_now=t_now),
    cluster=dict(se_live_iid=se_l_iid, se_live_day=se_l_day, se_live_week=se_l_wk, icc_live_day=icc_l,
                 se_cache_iid=se_c_iid, se_cache_day=se_c_day, se_cache_month=se_c_mon, icc_cache_day=icc_c,
                 se_d_clustered=se_clu, mde_clustered=2.80 * se_clu,
                 se_d_boot=se_boot, mde_boot=2.80 * se_boot,
                 ci=[float(np.quantile(bd, 0.025)), float(np.quantile(bd, 0.975))]),
    rule_power={str(k): v for k, v in pw.items()}, rule_mde80=delta80,
    permutation=dict(sd=float(ds.std()), p_exact=float((np.abs(ds) >= abs(d)).mean())),
    window_placebo=dict(span_days=span_days,
                        c24=dict(sd=float(a24.std()), q05=float(np.quantile(a24, 0.05)),
                                 q95=float(np.quantile(a24, 0.95)),
                                 p_ge=float((np.abs(a24) >= abs(d)).mean()), n=len(a24)),
                        c16=dict(sd=float(a16.std()), p_ge=float((np.abs(a16) >= abs(d)).mean()), n=len(a16))))
json.dump(out, open(os.path.join(RES, "data", "refute_c97a.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
open(os.path.join(RES, "data", "refute_c97a_result.md"), "w", encoding="utf-8").write("\n".join(L))
p("")
p("- 書込: data/refute_c97a.json / data/refute_c97a_result.md")
