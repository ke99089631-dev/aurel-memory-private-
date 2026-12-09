# -*- coding: utf-8 -*-
"""
cycle97 / H97-A : 探索 — 「16年の履歴生成器(c1 path cache)は、前向きライブ台帳の
                  検証台として校正されているか」= シミュレータ vs 現実の校正検定。

AUREL_RESEARCH 配下のみ書込。読取は履歴キャッシュ + 本番台帳(読取専用)。
発注なし・MT5非接続・新規scanゼロ（既存キャッシュ c1_reaccel_paths_2010_2026.json のみ）。

事前固定（走る前に宣言・§0 でそのまま印字）。
"""
import json, os, math, collections, statistics as st

ROOT = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
RES  = os.path.join(ROOT, "AUREL_RESEARCH")
CACHE = os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json")
LED_M5 = os.path.join(ROOT, "setup_ledger.jsonl")
LED_15 = os.path.join(ROOT, "setup_ledger_15m.jsonl")
OUT_JSON = os.path.join(RES, "data", "c97_calibration_cells.json")
OUT_MD   = os.path.join(RES, "data", "c97_sim_vs_live_result.md")

L = []
def p(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    L.append(s)

# ---------------------------------------------------------------- §0 事前固定
PREREG = """
## §0 事前固定（走る前に宣言／方法論283: 期待値の桁も書く／287: 符号と検出力を式に入れる）

仮説 H97-A: 2010-2026 の履歴 path キャッシュ(c1・19,404本)が生成する成績分布は、
  前向きライブ影台帳(setup_ledger・2026-09〜12)と「同じ族の同じ分布」である。
  = 96サイクル分の研究がこのキャッシュを検証台に使ってきたが、
    その検証台が現実と合っているかは 一度も検定されていない（§8に行が無い次元）。

測る量と判定規則:
  主判定量 d = E[R]_live − E[R]_cache(近年窓)。 憲章D2に従い基準は16年一括でなく近年窓(2024-2026 / 2026)。
  **破壊条件（符号つき・検出力つき）**: H97-A が破壊される（= キャッシュは校正されていない）のは
     |d| ≥ MDE  かつ |t_d| ≥ 2  かつ live の前半/後半で d の符号が一致  かつ 構成再重み付け後も残る。
     そのいずれかが欠ければ判定は null（= 「我々の検出力では誤校正は検出できない」）とし、
     その場合 MDE を明示して「この前向き標本で何が言えないか」を DATA_MAP に書く。

既に見てしまった量（正直に申告・盲目の予想ではない）:
  プロファイル段階で E[R]_live(M5)=+0.2264 (n=66, sd 1.789)、E[R]_15m=−0.1684 (n=37)、
  キャッシュの年別平均(16y −0.0461 / 2024+ −0.0141 / 2025+ −0.0111 / 2026 −0.0737)、
  exit構成(live 27TP/39SL/0TIME, cache 8873TP/9659SL/872TIME) を印字済み。
  ⇒ P2/P3/P6 は半盲（構成と平均は見たが検定統計量・分解・再重み付けは未見）。
     完全に盲目な予想は P1(検出力)・P4(TP払い出し)・P5(構成効果)・P7(path幾何)・P8(複製)。

事前の予想（外れても記録する）:
  P1 : live(M5) の E[R] の MDE ≥ 0.50R（= この前向き標本は平均Rを検定できない）。予想値 0.55〜0.70R。
  P2 : |d| < MDE（誤校正は検出されない）。d ∈ [−0.30, +0.50]。
  P3 : |p_TP_live − p_TP_cache(2024+)| < 0.12 かつ 二標本比率 z の |z| < 2。
  P4 : E[R|TP]_live は cache(2024+) の ±0.35R 以内。
  P5 : 構成（wall_kind × JST時間帯）をライブに再重み付けしても cache の E[R] の移動は < 0.10R。
  P6 : live の TIME 決着 0/66 は cache の TIME 比率と整合（二項片側 p > 0.05）。
  P7 : path幾何 = E[mfe_R | SL]（負け玉が死ぬ前に見せた含み益）は live と cache で ±0.30R 以内、
       Mann-Whitney |z| < 2。※ これが外れると「出口の深化研究が使っている path 分布そのものが現実と違う」。
  P8 : d の符号は live 前半/後半で一致しない（n 33/33 で雑音が支配する）と予想する。

多重性: 主判定は d の 1 本。副次は P3〜P8 の 6 本 ＋ 構成セル。族として max|z| の
  Holm と、副次には Bonferroni(7) を併記する（登記には使わない・本サイクルは昇格候補を出さない設計）。
"""

# ---------------------------------------------------------------- 読み込み
def load_live(path, label):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("kind") != "setup":
                continue
            if o.get("status") != "closed":
                continue
            if o.get("R") is None or o.get("exit_reason") is None:
                continue
            rows.append(dict(
                R=float(o["R"]),
                exit_reason=o["exit_reason"],
                mfe=(None if o.get("mfe_R") is None else float(o["mfe_R"])),
                mae=(None if o.get("mae_R") is None else float(o["mae_R"])),
                hold=(None if o.get("hold_bars") is None else float(o["hold_bars"])),
                wall=o.get("wall_kind"),
                side=o.get("side"),
                jh=o.get("jst_hour"),
                t=o.get("entry_time") or o.get("break_time"),
                risk=(abs(float(o["entry"]) - float(o["sl"]))
                      if (o.get("entry") is not None and o.get("sl") is not None) else None),
            ))
    rows.sort(key=lambda r: (r["t"] or 0))
    return rows

def mean_se(xs):
    n = len(xs)
    if n < 2:
        return (float("nan"), float("nan"), n)
    m = st.mean(xs)
    sd = st.stdev(xs)
    return (m, sd / math.sqrt(n), n)

def mde(xs, k=2.80):          # α=.05 両側, power .80 => (1.96+0.84)
    m, se, n = mean_se(xs)
    return k * se

def two_prop_z(k1, n1, k2, n2):
    p1, p2 = k1 / n1, k2 / n2
    pp = (k1 + k2) / (n1 + n2)
    se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    return ((p1 - p2) / se if se > 0 else float("nan")), p1, p2

def welch(a, b):
    ma, sea, na = mean_se(a)
    mb, seb, nb = mean_se(b)
    se = math.sqrt(sea ** 2 + seb ** 2)
    return (ma - mb), se, ((ma - mb) / se if se > 0 else float("nan")), na, nb

def mwu_z(a, b):
    """Mann-Whitney U の正規近似 z（tie 補正あり）。"""
    comb = sorted([(v, 0) for v in a] + [(v, 1) for v in b])
    n1, n2 = len(a), len(b)
    N = n1 + n2
    ranks = [0.0] * N
    i = 0
    tie_sum = 0.0
    while i < N:
        j = i
        while j + 1 < N and comb[j + 1][0] == comb[i][0]:
            j += 1
        r = (i + j) / 2.0 + 1.0
        tcount = j - i + 1
        tie_sum += tcount ** 3 - tcount
        for k in range(i, j + 1):
            ranks[k] = r
        i = j + 1
    R1 = sum(ranks[k] for k in range(N) if comb[k][1] == 0)
    U1 = R1 - n1 * (n1 + 1) / 2.0
    mu = n1 * n2 / 2.0
    sd = math.sqrt((n1 * n2 / 12.0) * ((N + 1) - tie_sum / (N * (N - 1))))
    return ((U1 - mu) / sd if sd > 0 else float("nan"))

def ks2(a, b):
    """二標本 KS 統計量と漸近 p。"""
    a2, b2 = sorted(a), sorted(b)
    n1, n2 = len(a2), len(b2)
    i = j = 0
    d = 0.0
    while i < n1 and j < n2:
        if a2[i] <= b2[j]:
            i += 1
        else:
            j += 1
        d = max(d, abs(i / n1 - j / n2))
    en = math.sqrt(n1 * n2 / (n1 + n2))
    lam = (en + 0.12 + 0.11 / en) * d
    pv = 2.0 * sum((-1) ** (k - 1) * math.exp(-2.0 * k * k * lam * lam) for k in range(1, 101))
    return d, max(0.0, min(1.0, pv))

def norm_p(z):
    if z != z:
        return float("nan")
    return 2.0 * 0.5 * math.erfc(abs(z) / math.sqrt(2.0))

def jh_bucket(h):
    if h is None:
        return "NA"
    h = int(h)
    if 6 <= h <= 14:   return "ASIA06-14"
    if 15 <= h <= 20:  return "EU15-20"
    if 21 <= h <= 23:  return "NY21-23"
    return "LATE00-05"

# ================================================================ main
p("=" * 100)
p("cycle97 / H97-A  シミュレータ(16年 path cache) vs ライブ前向き台帳 の校正検定")
p("=" * 100)
p(PREREG)

p("## §1 データと検出力（判定の前に印字・方法論281/283）")
cache = json.load(open(CACHE, encoding="utf-8"))
T = cache["trades"]
p(f"- cache: {CACHE}  generated={cache['generated']}  bars={cache['bars']}  setups={cache['setups']}  trades={len(T)}")
p(f"- cache frozen = {json.dumps(cache['frozen'], ensure_ascii=False)}")

live = load_live(LED_M5, "M5")
live15 = load_live(LED_15, "15m")
p(f"- live M5  : {LED_M5}  closed setups n={len(live)}")
p(f"- live 15m : {LED_15} closed setups n={len(live15)}")

def win(lo, hi=9999):
    return [t for t in T if lo <= t["year"] <= hi]

WIN = {
    "cache_16y_2010_2026": win(2010),
    "cache_IS_2010_2023":  win(2010, 2023),
    "cache_OOS_2024_2026": win(2024),
    "cache_2026":          win(2026, 2026),
}

p("")
p("| 標本 | n | E[R] | sd | SE | MDE(2.80SE) | p_TP | p_SL | p_TIME |")
p("|---|---|---|---|---|---|---|---|---|")
def rowstat(name, rows, Rkey="R"):
    Rs = [r[Rkey] for r in rows]
    m, se, n = mean_se(Rs)
    c = collections.Counter(r["exit_reason"] for r in rows)
    tot = sum(c.values())
    p(f"| {name} | {n} | {m:+.4f} | {st.stdev(Rs):.4f} | {se:.4f} | {2.80*se:.4f} | "
      f"{c.get('TP',0)/tot:.4f} | {c.get('SL',0)/tot:.4f} | {c.get('TIME',0)/tot:.4f} |")
    return dict(n=n, mean=m, sd=st.stdev(Rs), se=se, mde=2.80 * se,
                p_tp=c.get("TP", 0) / tot, p_sl=c.get("SL", 0) / tot,
                p_time=c.get("TIME", 0) / tot,
                k_tp=c.get("TP", 0), k_sl=c.get("SL", 0), k_time=c.get("TIME", 0))

S = {}
for k, v in WIN.items():
    S[k] = rowstat(k, v)
S["live_M5"] = rowstat("live_M5_2026-09..12", live)
S["live_15m"] = rowstat("live_15m_2026-10..12", live15)
half = len(live) // 2
S["live_M5_H1"] = rowstat("live_M5 前半(H1)", live[:half])
S["live_M5_H2"] = rowstat("live_M5 後半(H2)", live[half:])

p("")
p(f"**P1 判定**: live M5 の MDE = {S['live_M5']['mde']:.4f} R  "
  f"⇒ 予想 (≥0.50R, 0.55〜0.70) は {'的中' if S['live_M5']['mde']>=0.50 else '外れ'}"
  f"{'（かつ予想レンジ内）' if 0.55<=S['live_M5']['mde']<=0.70 else '（予想レンジ外）'}")
p(f"  意味: この前向き標本で検出できるのは |ΔE[R]| ≥ {S['live_M5']['mde']:.2f}R のみ。"
  f"  本番の主張(+40R 規模)は 1本あたり換算で {S['live_M5']['mde']:.2f}R 未満の差を区別できない。")

# ---------------------------------------------------------------- §2 主判定
p("")
p("## §2 主判定量 d = E[R]_live − E[R]_cache(近年窓)")
p("")
p("| 比較 | d | SE_d | t_d | MDE_d | 破壊条件(\\|d\\|≥MDE ∧ \\|t\\|≥2) |")
p("|---|---|---|---|---|---|")
MAIN = {}
for ref in ("cache_OOS_2024_2026", "cache_2026", "cache_16y_2010_2026"):
    a = [r["R"] for r in live]
    b = [t["R"] for t in WIN[ref]]
    d, se, t, na, nb = welch(a, b)
    MAIN[ref] = dict(d=d, se=se, t=t, mde=2.80 * se, na=na, nb=nb)
    broke = (abs(d) >= 2.80 * se) and (abs(t) >= 2)
    p(f"| live_M5 vs {ref} | {d:+.4f} | {se:.4f} | {t:+.3f} | {2.80*se:.4f} | {'YES' if broke else 'no'} |")
for ref in ("cache_OOS_2024_2026",):
    a = [r["R"] for r in live15]
    b = [t["R"] for t in WIN[ref]]
    d, se, t, na, nb = welch(a, b)
    MAIN["15m_vs_" + ref] = dict(d=d, se=se, t=t, mde=2.80 * se, na=na, nb=nb)
    p(f"| live_15m vs {ref} | {d:+.4f} | {se:.4f} | {t:+.3f} | {2.80*se:.4f} | "
      f"{'YES' if (abs(d)>=2.80*se and abs(t)>=2) else 'no'} |")

mm = MAIN["cache_OOS_2024_2026"]
p("")
p(f"**P2 判定**: d(vs 2024-2026) = {mm['d']:+.4f} / MDE {mm['mde']:.4f} / t {mm['t']:+.3f} "
  f"⇒ |d| < MDE は {'成立' if abs(mm['d'])<mm['mde'] else '不成立'}、"
  f"予想レンジ[-0.30,+0.50] は {'的中' if -0.30<=mm['d']<=0.50 else '外れ'}")

# ---------------------------------------------------------------- §3 分解
p("")
p("## §3 d の 3 チャネル分解（恒等式 E[R] = p_TP·E[R|TP] + p_SL·(−1) + p_TIME·E[R|TIME]）")
def chan(rows):
    tp = [r["R"] for r in rows if r["exit_reason"] == "TP"]
    sl = [r["R"] for r in rows if r["exit_reason"] == "SL"]
    tm = [r["R"] for r in rows if r["exit_reason"] == "TIME"]
    n = len(rows)
    return dict(
        p_tp=len(tp) / n, p_sl=len(sl) / n, p_tm=len(tm) / n,
        e_tp=(st.mean(tp) if tp else float("nan")),
        e_sl=(st.mean(sl) if sl else float("nan")),
        e_tm=(st.mean(tm) if tm else float("nan")),
        n_tp=len(tp), n_sl=len(sl), n_tm=len(tm),
        se_tp=(st.stdev(tp) / math.sqrt(len(tp)) if len(tp) > 1 else float("nan")),
        tp_vals=tp,
    )
CL = chan(live)
CC = chan(WIN["cache_OOS_2024_2026"])
CC26 = chan(WIN["cache_2026"])
p("")
p("| 量 | live_M5 | cache 2024-2026 | cache 2026 | Δ(live−2024+) |")
p("|---|---|---|---|---|")
for key, lab in (("p_tp", "p(TP)"), ("p_sl", "p(SL)"), ("p_tm", "p(TIME)"),
                 ("e_tp", "E[R|TP]"), ("e_sl", "E[R|SL]"), ("e_tm", "E[R|TIME]")):
    p(f"| {lab} | {CL[key]:+.4f} | {CC[key]:+.4f} | {CC26[key]:+.4f} | {CL[key]-CC[key]:+.4f} |")

# 加法分解（基準 = cache 2024+）
ident_live = CL["p_tp"] * CL["e_tp"] + CL["p_sl"] * CL["e_sl"] + (0.0 if CL["n_tm"] == 0 else CL["p_tm"] * CL["e_tm"])
ident_cache = CC["p_tp"] * CC["e_tp"] + CC["p_sl"] * CC["e_sl"] + CC["p_tm"] * CC["e_tm"]
p("")
p(f"- 恒等式検算: live 再構成 {ident_live:+.6f} vs 実測 {S['live_M5']['mean']:+.6f} "
  f"(残差 {ident_live-S['live_M5']['mean']:+.2e}) / cache 再構成 {ident_cache:+.6f} vs 実測 {S['cache_OOS_2024_2026']['mean']:+.6f} "
  f"(残差 {ident_cache-S['cache_OOS_2024_2026']['mean']:+.2e})")
ch_prob = (CL["p_tp"] - CC["p_tp"]) * CC["e_tp"] + (CL["p_sl"] - CC["p_sl"]) * CC["e_sl"] \
          + (CL["p_tm"] - CC["p_tm"]) * CC["e_tm"]
ch_size = CL["p_tp"] * (CL["e_tp"] - CC["e_tp"]) + CL["p_sl"] * (CL["e_sl"] - CC["e_sl"]) \
          + (0.0 if CL["n_tm"] == 0 else CL["p_tm"] * (CL["e_tm"] - CC["e_tm"]))
p(f"- チャネル① 決着確率の差（払い出しは cache 基準）: {ch_prob:+.4f} R")
p(f"- チャネル② 払い出しの差（確率は live 基準）    : {ch_size:+.4f} R")
p(f"- 合計 {ch_prob+ch_size:+.4f} vs d(実測) {mm['d']:+.4f}  (残差 {ch_prob+ch_size-mm['d']:+.2e})")

z_tp, p1t, p2t = two_prop_z(CL["n_tp"], len(live), CC["n_tp"], len(WIN["cache_OOS_2024_2026"]))
p("")
p(f"**P3 判定**: p_TP live {p1t:.4f} vs cache2024+ {p2t:.4f}  Δ {p1t-p2t:+.4f}  z {z_tp:+.3f} (p {norm_p(z_tp):.4f}) "
  f"⇒ 予想(|Δ|<0.12 ∧ |z|<2) は {'的中' if (abs(p1t-p2t)<0.12 and abs(z_tp)<2) else '外れ'}")
d4, se4, t4, n4a, n4b = welch(CL["tp_vals"], CC["tp_vals"])
p(f"**P4 判定**: E[R|TP] live {CL['e_tp']:+.4f} (n {CL['n_tp']}) vs cache2024+ {CC['e_tp']:+.4f} (n {CC['n_tp']}) "
  f" Δ {d4:+.4f}  t {t4:+.3f}  ⇒ 予想(±0.35R 以内) は {'的中' if abs(d4)<=0.35 else '外れ'}")

# P6: TIME 0/66
ptime = CC["p_tm"]
p6_p = (1 - ptime) ** len(live)
p(f"**P6 判定**: live TIME 0/{len(live)} 本。cache2024+ の p(TIME)={ptime:.4f} の下で 0 本となる確率 = {p6_p:.4f} "
  f"⇒ 予想(p>0.05 で整合) は {'的中' if p6_p>0.05 else '外れ'}")
p(f"  （期待本数 {ptime*len(live):.2f} 本。MAX_HOLD の規約差があり得る ⇒ §7 で扱う）")

# ---------------------------------------------------------------- §4 構成
p("")
p("## §4 構成シフト（wall_kind × JST時間帯 の混合を live に再重み付け）")
def cells(rows, wk, jk):
    c = collections.Counter()
    for r in rows:
        c[(r[wk], jh_bucket(r[jk]))] += 1
    return c
cl_cells = cells(live, "wall", "jh")
cc_rows = WIN["cache_OOS_2024_2026"]
cc_cells = cells(cc_rows, "wall_kind", "jh")
cc_R = collections.defaultdict(list)
for r in cc_rows:
    cc_R[(r["wall_kind"], jh_bucket(r["jh"]))].append(r["R"])
n_live = len(live)
tot_cc = sum(cc_cells.values())
p("")
p("| セル | live n | live share | cache n | cache share | cache E[R] | cache SE |")
p("|---|---|---|---|---|---|---|")
rw_num = 0.0; rw_w = 0.0; support_ok = 0
for cell in sorted(set(list(cl_cells.keys()) + list(cc_cells.keys()))):
    ln = cl_cells.get(cell, 0); cn = cc_cells.get(cell, 0)
    vals = cc_R.get(cell, [])
    em = (st.mean(vals) if vals else float("nan"))
    es = (st.stdev(vals) / math.sqrt(len(vals)) if len(vals) > 1 else float("nan"))
    p(f"| {cell[0]}/{cell[1]} | {ln} | {ln/n_live:.4f} | {cn} | {cn/tot_cc:.4f} | {em:+.4f} | {es:.4f} |")
    if ln > 0 and len(vals) >= 30:
        support_ok += ln
        rw_num += (ln / n_live) * em
        rw_w += (ln / n_live)
rw = rw_num / rw_w if rw_w > 0 else float("nan")
p("")
p(f"- live のうち cache 支持 n≥30 のセルに入る割合 = {support_ok}/{n_live} = {support_ok/n_live:.4f}")
p(f"- cache 2024-2026 の生 E[R] = {S['cache_OOS_2024_2026']['mean']:+.4f}")
p(f"- live 構成へ再重み付けした cache E[R] = {rw:+.4f}  ⇒ 構成効果 {rw-S['cache_OOS_2024_2026']['mean']:+.4f} R")
d_adj = S["live_M5"]["mean"] - rw
p(f"- 構成調整後の d_adj = E[R]_live − E[R]_cache(live構成) = {d_adj:+.4f} R （生 d {mm['d']:+.4f}）")
p(f"**P5 判定**: 構成効果 |{rw-S['cache_OOS_2024_2026']['mean']:+.4f}| ⇒ 予想(<0.10R) は "
  f"{'的中' if abs(rw-S['cache_OOS_2024_2026']['mean'])<0.10 else '外れ'}")

# ---------------------------------------------------------------- §5 path 幾何
p("")
p("## §5 path 幾何（深化トラック直撃）: 負け玉が死ぬ前に見せた含み益 E[mfe_R | SL]")
p("  ※ 出口研究（建値SL・TP短縮・部分利確）が全部この分布の上に乗っている。")
def mfe_sl(rows, exitkey="exit_reason"):
    out = []
    for r in rows:
        if r[exitkey] != "SL":
            continue
        v = r.get("mfe")
        if v is None:
            continue
        out.append(float(v))
    return out
live_mfe_sl = mfe_sl(live)
def cache_mfe_sl(rows):
    out = []
    for t in rows:
        if t["exit_reason"] != "SL":
            continue
        a = t["mfe"]
        if not a:
            continue
        out.append(float(max(a)))
    return out
cc_mfe_sl = cache_mfe_sl(WIN["cache_OOS_2024_2026"])
cc_mfe_sl_16 = cache_mfe_sl(WIN["cache_16y_2010_2026"])
d7, se7, t7, n7a, n7b = welch(live_mfe_sl, cc_mfe_sl)
z7 = mwu_z(live_mfe_sl, cc_mfe_sl)
ks_d, ks_p = ks2(live_mfe_sl, cc_mfe_sl)
p("")
p(f"- live  E[mfe_R|SL] = {st.mean(live_mfe_sl):+.4f} (n {len(live_mfe_sl)}, sd {st.stdev(live_mfe_sl):.4f}, "
  f"median {st.median(live_mfe_sl):.4f})")
p(f"- cache2024+ E[mfe_R|SL] = {st.mean(cc_mfe_sl):+.4f} (n {len(cc_mfe_sl)}, sd {st.stdev(cc_mfe_sl):.4f}, "
  f"median {st.median(cc_mfe_sl):.4f})")
p(f"- cache16y   E[mfe_R|SL] = {st.mean(cc_mfe_sl_16):+.4f} (n {len(cc_mfe_sl_16)}, "
  f"median {st.median(cc_mfe_sl_16):.4f})")
p(f"- Δ {d7:+.4f}  SE {se7:.4f}  t {t7:+.3f}  MDE {2.80*se7:.4f} | Mann-Whitney z {z7:+.3f} (p {norm_p(z7):.4f}) "
  f"| KS D {ks_d:.4f} (p {ks_p:.4f})")
p(f"**P7 判定**: 予想(|Δ|≤0.30 ∧ |MWU z|<2) は "
  f"{'的中' if (abs(d7)<=0.30 and abs(z7)<2) else '外れ'}")
# 分位の比較（分布の形）
qs = [0.1, 0.25, 0.5, 0.75, 0.9]
def quant(xs, q):
    xs = sorted(xs)
    if not xs: return float('nan')
    i = q * (len(xs) - 1)
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)
p("")
p("| 分位 | live mfe_R\\|SL | cache2024+ | cache16y |")
p("|---|---|---|---|")
for q in qs:
    p(f"| q{int(q*100)} | {quant(live_mfe_sl,q):.4f} | {quant(cc_mfe_sl,q):.4f} | {quant(cc_mfe_sl_16,q):.4f} |")
# 実務的な読み: 建値SL/部分利確が触る領域
for thr in (0.5, 1.0, 1.5, 2.0):
    a = sum(1 for v in live_mfe_sl if v >= thr) / len(live_mfe_sl)
    b = sum(1 for v in cc_mfe_sl if v >= thr) / len(cc_mfe_sl)
    zz, _, _ = two_prop_z(sum(1 for v in live_mfe_sl if v >= thr), len(live_mfe_sl),
                          sum(1 for v in cc_mfe_sl if v >= thr), len(cc_mfe_sl))
    p(f"- P(mfe_R ≥ {thr} | SL): live {a:.4f} vs cache2024+ {b:.4f}  z {zz:+.3f}")

# 勝ち玉側も（TP の mae）
def mae_tp(rows):
    return [float(r["mae"]) for r in rows if r["exit_reason"] == "TP" and r.get("mae") is not None]
def cache_mae_tp(rows):
    out = []
    for t in rows:
        if t["exit_reason"] != "TP": continue
        a = t["mae"]
        if not a: continue
        out.append(float(max(a)))
    return out
l_mt, c_mt = mae_tp(live), cache_mae_tp(WIN["cache_OOS_2024_2026"])
d8, se8, t8, _, _ = welch(l_mt, c_mt)
z8 = mwu_z(l_mt, c_mt)
p(f"- 対照（勝ち玉の逆行）E[mae_R|TP]: live {st.mean(l_mt):+.4f} (n {len(l_mt)}) vs "
  f"cache2024+ {st.mean(c_mt):+.4f} (n {len(c_mt)})  Δ {d8:+.4f} t {t8:+.3f} MWU z {z8:+.3f}")

# hold
l_h = [r["hold"] for r in live if r["hold"] is not None]
c_h = [float(t["hold"]) for t in WIN["cache_OOS_2024_2026"]]
d9, se9, t9, _, _ = welch(l_h, c_h)
p(f"- 保有本数 hold: live median {st.median(l_h):.1f} mean {st.mean(l_h):.2f} (n {len(l_h)}) vs "
  f"cache2024+ median {st.median(c_h):.1f} mean {st.mean(c_h):.2f}  Δ {d9:+.3f} t {t9:+.3f}")

# ---------------------------------------------------------------- §6 複製
p("")
p("## §6 複製（live 前半/後半 ＋ 独立な 15m レーン）")
a1 = [r["R"] for r in live[:half]]; a2 = [r["R"] for r in live[half:]]
b = [t["R"] for t in WIN["cache_OOS_2024_2026"]]
for lab, aa in (("H1", a1), ("H2", a2)):
    dd, ss, tt, na, nb = welch(aa, b)
    p(f"- live_M5 {lab}: n {na}  E[R] {st.mean(aa):+.4f}  d {dd:+.4f}  t {tt:+.3f}  MDE {2.80*ss:.4f}")
sign_ok = (st.mean(a1) - st.mean(b)) * (st.mean(a2) - st.mean(b)) > 0
p(f"- d の符号一致（H1/H2）= {sign_ok}  ⇒ **P8 予想(一致しない) は {'的中' if not sign_ok else '外れ'}**")
d15, se15, t15, _, _ = welch([r["R"] for r in live15], b)
p(f"- 独立レーン 15m: n {len(live15)}  E[R] {S['live_15m']['mean']:+.4f}  d {d15:+.4f}  t {t15:+.3f}  MDE {2.80*se15:.4f}")
p(f"- M5 と 15m の d は符号{'一致' if (mm['d']*d15)>0 else '不一致'}（同一レシピ族・別時間足の 2 標本）")
# 15m の path 幾何も
l15_mfe = mfe_sl(live15)
if len(l15_mfe) > 2:
    dd, ss, tt, _, _ = welch(l15_mfe, cc_mfe_sl)
    zz = mwu_z(l15_mfe, cc_mfe_sl)
    p(f"- 15m E[mfe_R|SL] = {st.mean(l15_mfe):+.4f} (n {len(l15_mfe)}) vs cache2024+ {st.mean(cc_mfe_sl):+.4f} "
      f" Δ {dd:+.4f} t {tt:+.3f} MWU z {zz:+.3f}")

# 多重性（副次 7 本の max|z|）
sec = {
    "P3_pTP": z_tp, "P4_E[R|TP]": t4, "P7_mfe|SL(MWU)": z7,
    "P7b_mfe|SL(welch)": t7, "mae|TP(MWU)": z8, "hold": t9, "15m_d": t15,
}
mx = max(sec.items(), key=lambda kv: abs(kv[1]) if kv[1] == kv[1] else -1)
p("")
p(f"- 副次 7 本の max|z| = {mx[0]} {mx[1]:+.3f}  素 p {norm_p(mx[1]):.4g}  Bonferroni(7) p "
  f"{min(1.0, norm_p(mx[1])*7):.4g}  Holm 第1段の閾 {0.05/7:.4g}")

# ---------------------------------------------------------------- §7 判定
p("")
p("## §7 判定（事前固定の破壊条件に照らす）")
cond1 = abs(mm["d"]) >= mm["mde"]
cond2 = abs(mm["t"]) >= 2
cond3 = sign_ok
cond4 = abs(d_adj) >= mm["mde"]
p(f"- (1) |d| ≥ MDE          : {abs(mm['d']):.4f} ≥ {mm['mde']:.4f} → {cond1}")
p(f"- (2) |t_d| ≥ 2          : {abs(mm['t']):.3f} → {cond2}")
p(f"- (3) H1/H2 符号一致     : {cond3}")
p(f"- (4) 構成調整後も残る   : |d_adj| {abs(d_adj):.4f} ≥ MDE {mm['mde']:.4f} → {cond4}")
broken = cond1 and cond2 and cond3 and cond4
p("")
p(f"**H97-A は {'破壊（キャッシュは校正されていない）' if broken else '破壊されない ⇒ 判定 = null（我々の検出力では誤校正は検出できない）'}**")
p(f"  言えること: 平均Rについては |ΔE[R]| ≥ {mm['mde']:.2f}R の誤校正のみ検出可能で、それは無い。")
p(f"  言えないこと: {mm['mde']:.2f}R 未満の誤校正（= 本番レシピの実効優位の大半の範囲）。")

RESULT = dict(
    cycle=97, hypothesis="H97-A sim(16y path cache) vs live forward ledger calibration",
    windows={k: S[k] for k in S},
    main=MAIN, channels=dict(live=dict((k, v) for k, v in CL.items() if k != "tp_vals"),
                             cache_2024_2026=dict((k, v) for k, v in CC.items() if k != "tp_vals"),
                             cache_2026=dict((k, v) for k, v in CC26.items() if k != "tp_vals")),
    decomp=dict(channel_prob=ch_prob, channel_size=ch_size, d=mm["d"]),
    composition=dict(reweighted_cache_ER=rw, raw_cache_ER=S["cache_OOS_2024_2026"]["mean"],
                     composition_effect=rw - S["cache_OOS_2024_2026"]["mean"], d_adj=d_adj,
                     support_share=support_ok / n_live),
    path=dict(live_mfe_sl_mean=st.mean(live_mfe_sl), live_mfe_sl_n=len(live_mfe_sl),
              cache24_mfe_sl_mean=st.mean(cc_mfe_sl), cache24_mfe_sl_n=len(cc_mfe_sl),
              cache16_mfe_sl_mean=st.mean(cc_mfe_sl_16),
              delta=d7, t=t7, mwu_z=z7, ks_D=ks_d, ks_p=ks_p,
              live_quantiles={f"q{int(q*100)}": quant(live_mfe_sl, q) for q in qs},
              cache24_quantiles={f"q{int(q*100)}": quant(cc_mfe_sl, q) for q in qs},
              mae_tp=dict(live=st.mean(l_mt), cache24=st.mean(c_mt), delta=d8, t=t8, mwu_z=z8),
              hold=dict(live_median=st.median(l_h), cache24_median=st.median(c_h), delta=d9, t=t9)),
    replication=dict(H1_mean=st.mean(a1), H2_mean=st.mean(a2), sign_agree=sign_ok,
                     d15=d15, t15=t15),
    secondary_max=dict(name=mx[0], z=mx[1], p_raw=norm_p(mx[1]), p_bonf7=min(1.0, norm_p(mx[1]) * 7)),
    verdict=("BROKEN" if broken else "NULL_UNDERPOWERED"),
    prereg_hits=dict(P1=bool(S['live_M5']['mde'] >= 0.50),
                     P2=bool(abs(mm['d']) < mm['mde'] and -0.30 <= mm['d'] <= 0.50),
                     P3=bool(abs(p1t - p2t) < 0.12 and abs(z_tp) < 2),
                     P4=bool(abs(d4) <= 0.35),
                     P5=bool(abs(rw - S['cache_OOS_2024_2026']['mean']) < 0.10),
                     P6=bool(p6_p > 0.05),
                     P7=bool(abs(d7) <= 0.30 and abs(z7) < 2),
                     P8=bool(not sign_ok)),
)
json.dump(RESULT, open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(OUT_MD, "w", encoding="utf-8").write("\n".join(L))
p("")
p(f"- 事前固定の的中: {sum(1 for v in RESULT['prereg_hits'].values() if v)}/8  詳細 {RESULT['prereg_hits']}")
p(f"- 書込: {OUT_JSON} / {OUT_MD}")
