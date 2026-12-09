# -*- coding: utf-8 -*-
"""
cycle97e — 抽出の訂正と全面再走。

c97/c97b/c97c/c97d は台帳を `kind=='setup' and status=='closed'` で読み、n=66 を得た。
これは**誤り**: setup_ledger.jsonl は追記式で、決着は `kind=='update'`・キーは `target`
（`id` ではない）で後から書かれる。正しい抽出 = setup 行を初期状態として、
同 target の update を時刻順に畳み込み、最終状態を取る。
（c25 が n=320 を得ていたのに私が n=66 だった矛盾から発見。方法論 ㉖ の①が効いた。）

本スクリプトは c97 の主判定・分解・構成・path 幾何・複製を、訂正後の標本で引き直す。
"""
import json, os, math, collections, statistics as st, datetime as dt

ROOT = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
RES = os.path.join(ROOT, "AUREL_RESEARCH")
L = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

SKIP = {"kind", "target", "logged_at"}

def load_fixed(path):
    """setup 行 + 同 target の update 行の畳み込み ⇒ 最終状態。"""
    state = {}
    order = []
    n_setup = n_upd = n_orphan = 0
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except Exception:
            continue
        k = o.get("kind")
        if k == "setup":
            sid = o.get("id")
            if sid is None:
                continue
            state[sid] = dict(o)
            order.append(sid)
            n_setup += 1
        elif k == "update":
            tgt = o.get("target")
            if tgt is None:
                continue
            if tgt not in state:
                n_orphan += 1
                continue
            for kk, vv in o.items():
                if kk in SKIP:
                    continue
                state[tgt][kk] = vv
            n_upd += 1
    return state, order, n_setup, n_upd, n_orphan

def rows_of(state, order):
    out = []
    for sid in order:
        o = state[sid]
        if o.get("status") != "closed":
            continue
        if o.get("R") is None or o.get("exit_reason") is None:
            continue
        risk = (abs(float(o["entry"]) - float(o["sl"]))
                if o.get("entry") is not None and o.get("sl") is not None else None)
        tpd = (abs(float(o["tp"]) - float(o["entry"]))
               if o.get("tp") is not None and o.get("entry") is not None else None)
        out.append(dict(id=sid, R=float(o["R"]), er=o["exit_reason"],
                        mfe=o.get("mfe_R"), mae=o.get("mae_R"), hold=o.get("hold_bars"),
                        risk=risk, tpd=tpd, wall=o.get("wall_kind"), side=o.get("side"),
                        jh=o.get("jst_hour"), entry=o.get("entry"),
                        t=o.get("entry_time") or o.get("break_time")))
    out.sort(key=lambda r: r["t"] or 0)
    return out

def mean_se(xs):
    n = len(xs)
    return (st.mean(xs), (st.stdev(xs) / math.sqrt(n) if n > 1 else float('nan')), n)
def welch(a, b):
    ma, sa, na = mean_se(a); mb, sb, nb = mean_se(b)
    se = math.sqrt(sa ** 2 + sb ** 2)
    return (ma - mb), se, ((ma - mb) / se if se > 0 else float('nan'))
def two_prop_z(k1, n1, k2, n2):
    if min(n1, n2) == 0: return float('nan')
    pp = (k1 + k2) / (n1 + n2)
    se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    return ((k1 / n1 - k2 / n2) / se if se > 0 else float('nan'))
def norm_p(z):
    return (float('nan') if z != z else math.erfc(abs(z) / math.sqrt(2.0)))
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
    U1 = R1 - n1 * (n1 + 1) / 2.0
    sd = math.sqrt((n1 * n2 / 12.0) * ((N + 1) - ts / (N * (N - 1))))
    return ((U1 - n1 * n2 / 2.0) / sd if sd > 0 else float('nan'))
def q(xs, u):
    xs = sorted(xs); i = u * (len(xs) - 1)
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)
def jh_bucket(h):
    if h is None: return "NA"
    h = int(h)
    return ("ASIA06-14" if 6 <= h <= 14 else "EU15-20" if 15 <= h <= 20
            else "NY21-23" if 21 <= h <= 23 else "LATE00-05")

p("=" * 100)
p("cycle97e — 抽出の訂正（update 畳み込み）後の全面再走")
p("=" * 100)

st5, o5, ns5, nu5, no5 = load_fixed(os.path.join(ROOT, "setup_ledger.jsonl"))
st15, o15, ns15, nu15, no15 = load_fixed(os.path.join(ROOT, "setup_ledger_15m.jsonl"))
live = rows_of(st5, o5)
live15 = rows_of(st15, o15)
p("")
p("## §A 抽出の訂正")
p(f"- M5 : setup 行 {ns5} / update 行 {nu5}（孤児 {no5}）⇒ 畳み込み後 status=closed かつ R 有り = **n {len(live)}**")
p(f"  （誤った抽出での n = 66 ＝ setup 行自身に closed が書かれた分のみ。取りこぼし {len(live)-66} 本 = "
  f"{(len(live)-66)/len(live)*100:.1f}%）")
p(f"- 15m: setup {ns15} / update {nu15} ⇒ **n {len(live15)}**（誤 37）")
st_all = collections.Counter(st5[s].get("status") for s in o5)
p(f"- M5 最終状態の内訳: {st_all.most_common()}")
f = lambda u: dt.datetime.utcfromtimestamp(u).strftime("%Y-%m-%d")
p(f"- M5 期間 {f(min(r['t'] for r in live))} 〜 {f(max(r['t'] for r in live))}")

cache = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
T = cache["trades"]
WIN = {"cache_16y": T,
       "cache_IS_2010_2023": [t for t in T if t["year"] <= 2023],
       "cache_OOS_2024_2026": [t for t in T if t["year"] >= 2024],
       "cache_2026": [t for t in T if t["year"] == 2026]}

p("")
p("## §B 検出力（訂正後）")
p("")
p("| 標本 | n | E[R] | sd | SE | MDE(2.80SE) | p_TP | p_SL | p_TIME |")
p("|---|---|---|---|---|---|---|---|---|")
S = {}
def rowstat(name, Rs, ers):
    m, se, n = mean_se(Rs)
    c = collections.Counter(ers); tot = len(ers)
    p(f"| {name} | {n} | {m:+.4f} | {st.stdev(Rs):.4f} | {se:.4f} | {2.80*se:.4f} | "
      f"{c.get('TP',0)/tot:.4f} | {c.get('SL',0)/tot:.4f} | {c.get('TIME',0)/tot:.4f} |")
    return dict(n=n, mean=m, sd=st.stdev(Rs), se=se, mde=2.80 * se,
                p_tp=c.get('TP', 0) / tot, k_tp=c.get('TP', 0),
                p_sl=c.get('SL', 0) / tot, p_time=c.get('TIME', 0) / tot, k_time=c.get('TIME', 0))
for k, v in WIN.items():
    S[k] = rowstat(k, [t["R"] for t in v], [t["exit_reason"] for t in v])
S["live_M5"] = rowstat("live_M5(訂正)", [r["R"] for r in live], [r["er"] for r in live])
S["live_15m"] = rowstat("live_15m(訂正)", [r["R"] for r in live15], [r["er"] for r in live15])
h = len(live) // 2
S["H1"] = rowstat("live_M5 H1", [r["R"] for r in live[:h]], [r["er"] for r in live[:h]])
S["H2"] = rowstat("live_M5 H2", [r["R"] for r in live[h:]], [r["er"] for r in live[h:]])
p("")
p(f"- **MDE は 0.6214R → {S['live_M5']['mde']:.4f}R に縮んだ（{0.6214/S['live_M5']['mde']:.2f} 倍の検出力改善）**")

p("")
p("## §C 主判定 d = E[R]_live − E[R]_cache")
p("")
p("| 比較 | d | SE | t | MDE | 破壊(\\|d\\|≥MDE ∧ \\|t\\|≥2) |")
p("|---|---|---|---|---|---|")
MAIN = {}
for ref in ("cache_OOS_2024_2026", "cache_2026", "cache_16y"):
    d, se, t = welch([r["R"] for r in live], [x["R"] for x in WIN[ref]])
    MAIN[ref] = dict(d=d, se=se, t=t, mde=2.80 * se)
    p(f"| live_M5 vs {ref} | {d:+.4f} | {se:.4f} | {t:+.3f} | {2.80*se:.4f} | "
      f"{'YES' if (abs(d)>=2.80*se and abs(t)>=2) else 'no'} |")
d15, se15, t15 = welch([r["R"] for r in live15], [x["R"] for x in WIN["cache_OOS_2024_2026"]])
MAIN["live15_vs_2024"] = dict(d=d15, se=se15, t=t15, mde=2.80 * se15)
p(f"| live_15m vs cache_OOS_2024_2026 | {d15:+.4f} | {se15:.4f} | {t15:+.3f} | {2.80*se15:.4f} | "
  f"{'YES' if (abs(d15)>=2.80*se15 and abs(t15)>=2) else 'no'} |")
mm = MAIN["cache_OOS_2024_2026"]

p("")
p("## §D 3 チャネル分解")
def chan(Rs, ers):
    n = len(Rs)
    tp = [Rs[i] for i in range(n) if ers[i] == "TP"]
    sl = [Rs[i] for i in range(n) if ers[i] == "SL"]
    tm = [Rs[i] for i in range(n) if ers[i] == "TIME"]
    return dict(p_tp=len(tp) / n, p_sl=len(sl) / n, p_tm=len(tm) / n,
                e_tp=(st.mean(tp) if tp else 0.0), e_sl=(st.mean(sl) if sl else 0.0),
                e_tm=(st.mean(tm) if tm else 0.0), n_tp=len(tp), n_tm=len(tm), tp_vals=tp)
CL = chan([r["R"] for r in live], [r["er"] for r in live])
CC = chan([t["R"] for t in WIN["cache_OOS_2024_2026"]], [t["exit_reason"] for t in WIN["cache_OOS_2024_2026"]])
p("")
p("| 量 | live_M5 | cache 2024-2026 | Δ |")
p("|---|---|---|---|")
for k2, lab in (("p_tp", "p(TP)"), ("p_sl", "p(SL)"), ("p_tm", "p(TIME)"),
                ("e_tp", "E[R|TP]"), ("e_sl", "E[R|SL]"), ("e_tm", "E[R|TIME]")):
    p(f"| {lab} | {CL[k2]:+.4f} | {CC[k2]:+.4f} | {CL[k2]-CC[k2]:+.4f} |")
ch_prob = (CL["p_tp"]-CC["p_tp"])*CC["e_tp"] + (CL["p_sl"]-CC["p_sl"])*CC["e_sl"] + (CL["p_tm"]-CC["p_tm"])*CC["e_tm"]
ch_size = CL["p_tp"]*(CL["e_tp"]-CC["e_tp"]) + CL["p_sl"]*(CL["e_sl"]-CC["e_sl"]) + CL["p_tm"]*(CL["e_tm"]-CC["e_tm"])
p("")
p(f"- チャネル① 決着確率の差 {ch_prob:+.4f}R / ② 払い出しの差 {ch_size:+.4f}R / 合計 {ch_prob+ch_size:+.4f} "
  f"vs d {mm['d']:+.4f}（残差 {ch_prob+ch_size-mm['d']:+.2e}）")
z_tp = two_prop_z(CL["n_tp"], len(live), CC["n_tp"], len(WIN["cache_OOS_2024_2026"]))
p(f"- p(TP): live {CL['p_tp']:.4f} vs cache {CC['p_tp']:.4f}  z {z_tp:+.3f} (p {norm_p(z_tp):.4g})")
d4, se4, t4 = welch(CL["tp_vals"], CC["tp_vals"])
p(f"- E[R|TP]: Δ {d4:+.4f}  SE {se4:.4f}  t {t4:+.3f}")
# 目標R（設計）との比較
ltr_tp = [r["tpd"]/r["risk"] for r in live if r["er"] == "TP" and r["tpd"] and r["risk"]]
p(f"- live TP 本の 目標R(=TP距離/risk) mean {st.mean(ltr_tp):.4f} vs 実現 E[R|TP] {CL['e_tp']:+.4f} "
  f"⇒ 差 {CL['e_tp']-st.mean(ltr_tp):+.4f}（設計で説明される割合 "
  f"{100*(st.mean(ltr_tp)-CC['e_tp'])/(CL['e_tp']-CC['e_tp']):.1f}%）")
# TIME
p6 = (1 - CC["p_tm"]) ** len(live)
p(f"- TIME: live {CL['p_tm']*len(live):.0f}/{len(live)} ({CL['p_tm']:.4f}) vs cache {CC['p_tm']:.4f}  "
  f"z {two_prop_z(int(CL['p_tm']*len(live)), len(live), S['cache_OOS_2024_2026']['k_time'], len(WIN['cache_OOS_2024_2026'])):+.3f}"
  f"（全 0 本なら二項 p {p6:.4g}）")

p("")
p("## §E 構成シフト（wall_kind × JST 時間帯）")
cc_R = collections.defaultdict(list)
for t in WIN["cache_OOS_2024_2026"]:
    cc_R[(t["wall_kind"], jh_bucket(t["jh"]))].append(t["R"])
lc = collections.Counter((r["wall"], jh_bucket(r["jh"])) for r in live)
nL = len(live); rw_n = 0.0; rw_w = 0.0; sup = 0
p("")
p("| セル | live n | live share | cache n | cache E[R] |")
p("|---|---|---|---|---|")
for cell in sorted(set(list(lc) + list(cc_R))):
    ln = lc.get(cell, 0); vals = cc_R.get(cell, [])
    p(f"| {cell[0]}/{cell[1]} | {ln} | {ln/nL:.4f} | {len(vals)} | "
      f"{(st.mean(vals) if vals else float('nan')):+.4f} |")
    if ln > 0 and len(vals) >= 30:
        sup += ln; rw_n += (ln/nL)*st.mean(vals); rw_w += ln/nL
rw = rw_n/rw_w
d_adj = S["live_M5"]["mean"] - rw
p("")
p(f"- 支持 n≥30 の被覆 {sup}/{nL} = {sup/nL:.4f} / 再重み付け cache E[R] {rw:+.4f} "
  f"（生 {S['cache_OOS_2024_2026']['mean']:+.4f}・構成効果 {rw-S['cache_OOS_2024_2026']['mean']:+.4f}）")
p(f"- 構成調整後 d_adj = {d_adj:+.4f}R  / MDE {mm['mde']:.4f} ⇒ "
  f"{'MDE 超' if abs(d_adj)>=mm['mde'] else 'MDE 未満'}")

p("")
p("## §F path 幾何 E[mfe_R|SL]（訂正後）")
lm = [float(r["mfe"]) for r in live if r["er"] == "SL" and r["mfe"] is not None]
cm = [max(t["mfe"]) for t in WIN["cache_OOS_2024_2026"] if t["exit_reason"] == "SL" and t["mfe"]]
cm16 = [max(t["mfe"]) for t in T if t["exit_reason"] == "SL" and t["mfe"]]
d7, se7, t7 = welch(lm, cm); z7 = mwu_z(lm, cm)
p("")
p(f"- live E[mfe_R|SL] {st.mean(lm):+.4f} (n {len(lm)}, med {st.median(lm):.4f}) vs "
  f"cache2024+ {st.mean(cm):+.4f} (n {len(cm)}, med {st.median(cm):.4f}) / cache16y {st.mean(cm16):+.4f}")
p(f"- Δ {d7:+.4f}  SE {se7:.4f}  t {t7:+.3f}  MDE {2.80*se7:.4f} | MWU z {z7:+.3f} (p {norm_p(z7):.4g})")
p("")
p("| 分位 | live | cache2024+ | cache16y |")
p("|---|---|---|---|")
for u in (0.1, 0.25, 0.5, 0.75, 0.9):
    p(f"| q{int(u*100)} | {q(lm,u):.4f} | {q(cm,u):.4f} | {q(cm16,u):.4f} |")
tails = {}
for thr in (0.5, 1.0, 1.5, 2.0):
    a = sum(1 for v in lm if v >= thr); b = sum(1 for v in cm if v >= thr)
    b16 = sum(1 for v in cm16 if v >= thr)
    zz = two_prop_z(a, len(lm), b, len(cm))
    tails[thr] = dict(live=a/len(lm), c24=b/len(cm), c16=b16/len(cm16), z=zz)
    p(f"- P(mfe_R ≥ {thr} | SL): live {a/len(lm):.4f} / cache2024+ {b/len(cm):.4f} / cache16y {b16/len(cm16):.4f}"
      f"  z(live vs 2024+) {zz:+.3f}")
lmt = [float(r["mae"]) for r in live if r["er"] == "TP" and r["mae"] is not None]
cmt = [max(t["mae"]) for t in WIN["cache_OOS_2024_2026"] if t["exit_reason"] == "TP" and t["mae"]]
d8, se8, t8 = welch(lmt, cmt); z8 = mwu_z(lmt, cmt)
p(f"- 対照 E[mae_R|TP]: live {st.mean(lmt):+.4f} (n {len(lmt)}) vs cache {st.mean(cmt):+.4f} "
  f"Δ {d8:+.4f} t {t8:+.3f} MWU z {z8:+.3f}")
lh = [r["hold"] for r in live if r["hold"] is not None]
chh = [float(t["hold"]) for t in WIN["cache_OOS_2024_2026"]]
d9, se9, t9 = welch(lh, chh)
p(f"- hold: live med {st.median(lh):.1f} mean {st.mean(lh):.2f} vs cache med {st.median(chh):.1f} "
  f"mean {st.mean(chh):.2f}  Δ {d9:+.3f} t {t9:+.3f}")
lr = [r["risk"] for r in live if r["risk"]]
cr26 = [t["risk"] for t in WIN["cache_2026"]]
d10, se10, t10 = welch(lr, cr26)
p(f"- risk[USD]: live med {st.median(lr):.3f} mean {st.mean(lr):.3f} vs cache2026 med {st.median(cr26):.3f} "
  f" Δ {d10:+.3f} t {t10:+.3f} | 床(3.0)割れ live {sum(1 for v in lr if v<2.999)}/{len(lr)} "
  f"({sum(1 for v in lr if v<2.999)/len(lr):.4f}) vs cache2026 0/{len(cr26)}")
lpx = [r["entry"] for r in live if r.get("entry")]
rb_live = st.median([r["risk"]/r["entry"]*1e4 for r in live if r["risk"] and r.get("entry")])
p(f"- 相対 stop 幅 risk/price: live med {rb_live:.2f} bp（cache 2026 は 20.93 bp / 2010-2019 は 23.8〜28.6 bp）")

p("")
p("## §G 複製（前半/後半・独立 15m レーン）")
a1 = [r["R"] for r in live[:h]]; a2 = [r["R"] for r in live[h:]]
b = [t["R"] for t in WIN["cache_OOS_2024_2026"]]
for lab, aa in (("H1", a1), ("H2", a2)):
    dd, ss, tt = welch(aa, b)
    p(f"- {lab}: n {len(aa)} E[R] {st.mean(aa):+.4f} d {dd:+.4f} t {tt:+.3f} MDE {2.80*ss:.4f}")
sign_ok = (st.mean(a1)-st.mean(b))*(st.mean(a2)-st.mean(b)) > 0
p(f"- d の符号一致 H1/H2 = {sign_ok}")
l15m = [float(r["mfe"]) for r in live15 if r["er"] == "SL" and r["mfe"] is not None]
dd, ss, tt = welch(l15m, cm); zz = mwu_z(l15m, cm)
p(f"- 15m: n {len(live15)} E[R] {S['live_15m']['mean']:+.4f} d {d15:+.4f} t {t15:+.3f} | "
  f"E[mfe_R|SL] {st.mean(l15m):+.4f} (n {len(l15m)}) Δ {dd:+.4f} t {tt:+.3f} MWU z {zz:+.3f}")
lr15 = [r["risk"] for r in live15 if r["risk"]]
p(f"- 15m risk med {st.median(lr15):.3f} USD / 床割れ {sum(1 for v in lr15 if v<2.999)}/{len(lr15)}")

sec = {"p_TP": z_tp, "E[R|TP]": t4, "mfe|SL_MWU": z7, "mfe|SL_welch": t7,
       "mae|TP_MWU": z8, "hold": t9, "15m_d": t15, "risk": t10}
mx = max(sec.items(), key=lambda kv: abs(kv[1]) if kv[1] == kv[1] else -1)
p("")
p(f"- 副次 8 本の max|z| = {mx[0]} {mx[1]:+.3f}  素 p {norm_p(mx[1]):.4g}  Bonferroni(8) "
  f"{min(1.0, norm_p(mx[1])*8):.4g}")

p("")
p("## §H 判定（訂正後・事前固定の破壊条件）")
c1 = abs(mm["d"]) >= mm["mde"]; c2 = abs(mm["t"]) >= 2; c3 = sign_ok
c4 = abs(d_adj) >= mm["mde"]
p(f"- (1) |d| ≥ MDE : {abs(mm['d']):.4f} ≥ {mm['mde']:.4f} → {c1}")
p(f"- (2) |t| ≥ 2   : {abs(mm['t']):.3f} → {c2}")
p(f"- (3) H1/H2 符号: {c3}")
p(f"- (4) 構成調整後: |{d_adj:.4f}| ≥ {mm['mde']:.4f} → {c4}")
broken = c1 and c2 and c3 and c4
p("")
p(f"**H97-A: {'破壊（キャッシュは校正されていない）' if broken else '破壊されない ⇒ null'}**")

out = dict(n_live=len(live), n_live15=len(live15), windows=S, main=MAIN,
           decomp=dict(ch_prob=ch_prob, ch_size=ch_size, z_tp=z_tp, d_ER_TP=d4, t_ER_TP=t4,
                       target_R_mean=st.mean(ltr_tp), design_share=(st.mean(ltr_tp)-CC['e_tp'])/(CL['e_tp']-CC['e_tp'])),
           composition=dict(rw=rw, d_adj=d_adj, support=sup/nL),
           path=dict(live_mfe_sl=st.mean(lm), n=len(lm), cache24=st.mean(cm), cache16=st.mean(cm16),
                     delta=d7, t=t7, mwu_z=z7, tails=tails,
                     mae_tp=dict(live=st.mean(lmt), cache=st.mean(cmt), t=t8, z=z8),
                     hold=dict(live_med=st.median(lh), cache_med=st.median(chh), t=t9),
                     risk=dict(live_med=st.median(lr), cache26_med=st.median(cr26), t=t10,
                               below_floor=sum(1 for v in lr if v < 2.999)/len(lr), rb_live=rb_live)),
           replication=dict(H1=st.mean(a1), H2=st.mean(a2), sign=sign_ok,
                            d15=d15, t15=t15, mfe15=st.mean(l15m), z15=zz),
           secondary_max=dict(name=mx[0], z=mx[1], p_bonf8=min(1.0, norm_p(mx[1])*8)),
           verdict=("BROKEN" if broken else "NULL"))
json.dump(out, open(os.path.join(RES, "data", "c97e_fixed_cells.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
open(os.path.join(RES, "data", "c97e_fixed_result.md"), "w", encoding="utf-8").write("\n".join(L))
p("")
p("- 書込: data/c97e_fixed_cells.json / data/c97e_fixed_result.md")
