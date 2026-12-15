# -*- coding: utf-8 -*-
"""
[rf111 反証レーン] 2026-12-15 — K4/K5/K7 ＋ K2b（自分の K2 の支持域診断）＋ K3b（コスト定数の帰結）
K4  c111 が ★★ H111-A として先送りした宿題を反証レーンで**先に**納品: 判定規則 `t>=2` の**帰無**での誤検出率を
    fat tail 下で校正（標本を中心化 → 差 0 の下で再標本・iid と週ブロックの両方）。
K5  C-α の算術: 「3 通りのうち 2 つが PASS」の 3 通りは入れ子（併合 = pre ∪ post）＝ 独立セルは 2 つ。
    さらに pre が c25 の見出しの生成窓そのもの（in-sample）であることを本数で示す。
K7  憲章補遺 C のコスト倍。
K3b c52 が既に測っていた cost_R 中央値 0.0452R（c111 が使った定数は 0.0306R）で net と n* を引き直す
    ＝ c111 §8 H111-C が**新規に事前固定した前向きゲート**（n*=750）の発火点が動くか。
検定関数 `t_vs_scan` と `nstar` は `c111b_power_equivalence.py` から**逐語コピー**。台帳 1 本の読みのみ。
出力: data/rf111b_tnull_result.md / .json
"""
import os, json, time, math, datetime as dt, collections
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); LIVE = os.path.dirname(ROOT)
DATA = os.path.join(ROOT, "data"); LEDGER = os.path.join(LIVE, "setup_ledger.jsonl")
OUT = os.path.join(DATA, "rf111b_tnull_result.md")
t0 = time.time(); L = []
def say(s=""): print(s, flush=True); L.append(s)

SCAN_MU, SCAN_N = -0.0141, 4005          # c25 凍結参照値（c111b 逐語）
C25_HEAD = 0.179
COST_C111, COST_C52, COST_C52_MEAN = 0.0306, 0.0452, 0.0579
rng = np.random.default_rng(20261215)

say(f"# [rf111b] `t>=2` の帰無較正（c111 の ★★ H111-A を先に納品）＋ C-α の算術 — {time.strftime('%Y-%m-%d %H:%M')}")
say("- 事前固定 `data/rf111_prereg.md` K4/K5/K7（＋ K2b/K3b は自己診断・従属）")
say(f"- **公称値を先に印字（事前固定の要求）**: 片側 `t>=2.0` の正規近似での誤検出率 = **2.28%**・臨界値 t*(95%) = **1.645**")

# ---------- 台帳復元（c111b から逐語） ----------
state = {}; order = []
with open(LEDGER, "r", encoding="utf-8", errors="replace") as f:
    for line in f:
        line = line.strip()
        if not line: continue
        r = json.loads(line); k = r.get("kind")
        if k == "setup" and r.get("id"):
            if r["id"] not in state: order.append(r["id"])
            state[r["id"]] = dict(r)
        elif k == "update" and r.get("target"):
            st = state.setdefault(r["target"], {"id": r["target"]})
            for kk, vv in r.items():
                if kk in ("kind", "logged_at", "target"): continue
                st[kk] = vv
A = []
for sid in order:
    st = state[sid]; ra = st.get("reaccel")
    if not (isinstance(ra, dict) and ra.get("status") == "closed" and ra.get("R") is not None): continue
    e, sl = float(ra["entry"]), float(ra["sl"]); risk = abs(e - sl)
    if risk <= 0: continue
    A.append(dict(t=int(ra["entry_time"]), R=float(ra["R"]), risk=risk, hold=ra.get("hold_bars"),
                  te=int(ra["exit_time"]) if ra.get("exit_time") else None))
A.sort(key=lambda d: d["t"])
CUT = int(dt.datetime(2026, 10, 24, tzinfo=dt.timezone.utc).timestamp())
C25 = int(dt.datetime(2026, 11, 9, 6, 20, tzinfo=dt.timezone.utc).timestamp())
PRE  = [d for d in A if d["t"] < CUT]; POST = [d for d in A if d["t"] >= CUT]; P_OOS = [d for d in POST if d["t"] > C25]
R_all = np.array([d["R"] for d in A]); R_pre = np.array([d["R"] for d in PRE])
R_post = np.array([d["R"] for d in POST]); R_oos = np.array([d["R"] for d in P_OOS])
risk_all = np.array([d["risk"] for d in A]); risk_post = np.array([d["risk"] for d in POST])
WK_all = np.array([dt.datetime.fromtimestamp(d["t"], dt.timezone.utc).isocalendar()[1] for d in A])
say(f"- 復元 n={len(A)}（pre {len(PRE)} / post {len(POST)} / OOS {len(P_OOS)}）— c111 の 540/235/305/220 と一致: "
    f"{'YES' if (len(A),len(PRE),len(POST),len(P_OOS))==(540,235,305,220) else 'NO'}")

def t_vs_scan(R):                                   # c111b L53-55 逐語
    sd = R.std(ddof=1); se = math.sqrt(sd**2/len(R) + sd**2/SCAN_N)
    return (R.mean() - SCAN_MU)/se, se
res = {}

# ================= K4: 帰無較正 =================
say("\n## K4 — 判定規則 `t>=2` の帰無での誤検出率（fat tail 下・c111 §5 の自己減点への回答）")
say("方法: 標本を**中心化**（`R - mean`）してから `+SCAN_MU` を足す ⇒ 真の差 0・sd と fat tail は保存。B=20000。")
say("\n| セル | n | 歪度 | 尖度 | **iid 帰無 P(t>=2)** | **t*(95%)** | 週ブロック帰無 P(t>=2) | 週 t*(95%) |")
say("|---|---|---|---|---|---|---|---|")
k4 = {}
B = 20000
for nm, Rc, idx in (("台帳全体", R_all, np.arange(len(A))), ("pre n235", R_pre, np.arange(len(PRE))),
                    ("post n305", R_post, np.arange(len(PRE), len(A))), ("OOS n220", R_oos, None)):
    cen = Rc - Rc.mean()
    sk = float(((cen/cen.std())**3).mean()); ku = float(((cen/cen.std())**4).mean())
    ts = np.empty(B)
    for b in range(B):
        s = rng.choice(cen, size=len(cen), replace=True) + SCAN_MU
        ts[b] = t_vs_scan(s)[0]
    fpr = float((ts >= 2.0).mean()); tstar = float(np.percentile(ts, 95))
    # 週ブロック版（同じ中心化標本を ISO 週ブロックで再標本）
    if nm == "台帳全体": wk = WK_all
    elif nm == "pre n235": wk = WK_all[:len(PRE)]
    elif nm == "post n305": wk = WK_all[len(PRE):]
    else: wk = np.array([dt.datetime.fromtimestamp(d["t"], dt.timezone.utc).isocalendar()[1] for d in P_OOS])
    blocks = [cen[wk == w] for w in np.unique(wk)]
    tw = np.empty(4000)
    for b in range(4000):
        pick = [blocks[i] for i in rng.integers(0, len(blocks), len(blocks))]
        s = np.concatenate(pick) + SCAN_MU
        tw[b] = t_vs_scan(s)[0]
    fprw = float((tw >= 2.0).mean()); tstarw = float(np.percentile(tw, 95))
    say(f"| {nm} | {len(Rc)} | {sk:+.2f} | {ku:.1f} | **{fpr*100:.2f}%** | **{tstar:.2f}** | {fprw*100:.2f}% | {tstarw:.2f} |")
    k4[nm] = dict(n=int(len(Rc)), skew=sk, kurt=ku, fpr_iid=fpr, tstar_iid=tstar, fpr_week=fprw, tstar_week=tstarw)
res["K4"] = k4
tmax = max(v["tstar_iid"] for v in k4.values())
say(f"\n- 公称 2.28% / t*=1.645 に対し、実測の iid 帰無は上表。**最大 t*(95%) = {tmax:.2f}**")
say(f"- 事前固定の基準: `t* > 2.28` ⇒ C-α の 2 PASS は**どちらも PASS でない** ／ `2.12 < t* <= 2.28` ⇒ **半分 BROKEN** ／ `t* <= 2.12` ⇒ この軸では SURVIVED")
verdict_k4 = "BROKEN" if tmax > 2.28 else ("半分 BROKEN" if tmax > 2.12 else "SURVIVED")
say(f"- ⇒ **K4 判定 = {verdict_k4}**")
res["K4_verdict"] = verdict_k4

# ================= K5: C-α の算術 =================
say("\n## K5 — C-α「3 通りのうち 2 つが PASS」の算術")
t_all, _ = t_vs_scan(R_all); t_pre, _ = t_vs_scan(R_pre); t_post, _ = t_vs_scan(R_post); t_oos, _ = t_vs_scan(R_oos)
say(f"- 再現: 全体 t {t_all:+.2f}・pre t {t_pre:+.2f}・post t {t_post:+.2f}・OOS t {t_oos:+.2f}（c111: +2.12 / +2.28 / +0.98 / +0.75）")
say(f"- **入れ子**: 併合 n540 = pre {len(PRE)} ∪ post {len(POST)}（重なり 0・和 {len(PRE)+len(POST)}）⇒ **独立セルは 2 つ**。"
    f"併合は新しい証拠ではなく pre と post の加重平均: "
    f"({len(PRE)}×{R_pre.mean():+.4f} + {len(POST)}×{R_post.mean():+.4f})/{len(A)} = {(len(PRE)*R_pre.mean()+len(POST)*R_post.mean())/len(A):+.4f} = {R_all.mean():+.4f} ✔")
say(f"- pre の寄与份 = {len(PRE)/len(A)*100:.1f}% の本数で、併合平均の "
    f"**{len(PRE)*R_pre.mean()/(len(PRE)*R_pre.mean()+len(POST)*R_post.mean())*100:.1f}%** を占める ⇒ 併合の PASS は pre の PASS の再掲。")
n_pre_in_c25 = sum(1 for d in PRE if d["t"] <= C25)
say(f"- **in-sample 性**: pre の {n_pre_in_c25}/{len(PRE)} 本（**{n_pre_in_c25/len(PRE)*100:.0f}%**）が c25 が見出し `+0.18R` を出した時の標本（n320・entry ≤ 2026-11-09 06:20）に含まれる"
    f" ⇒ 「pre が PASS」は**見出しの生成窓で見出しを再確認した**だけ。")
say(f"- c111 自身の事前固定 §2 の多重性規則（Bonferroni(2) ⇒ |t|>2.24 を『強い』と呼ぶ）を 3 通りに当てると: "
    f"全体 {t_all:+.2f} ⇒ {'強い' if abs(t_all)>2.24 else '**強くない**'}・pre {t_pre:+.2f} ⇒ {'強い' if abs(t_pre)>2.24 else '強くない'}")
say(f"- 3 通りを試した分の Bonferroni(3) ⇒ |t| > 2.39 が必要 ⇒ **PASS 本数 = {sum(1 for x in (t_all,t_pre,t_post) if abs(x)>2.39)}/3**")
say(f"- K4 の較正臨界値 t*={tmax:.2f} を使うと ⇒ **PASS 本数 = {sum(1 for x in (t_all,t_pre,t_post) if x>tmax)}/3**")
indep_pass = sum(1 for x in (t_pre, t_post) if x >= 2.0)
say(f"- ⇒ **正しい言い方 = 「独立セル 2 つのうち、c25 の見出しを生んだ in-sample 側 1 つが PASS、前向き側は MISS」**"
    f"（独立 PASS {indep_pass}/2）。「3 通りのうち 2 つ」は入れ子を 1 票として数えた結果 ⇒ **K5 = BROKEN**")
res["K5"] = dict(t_all=float(t_all), t_pre=float(t_pre), t_post=float(t_post), t_oos=float(t_oos),
                 pre_in_c25=int(n_pre_in_c25), pre_n=len(PRE), indep_pass=int(indep_pass),
                 bonf3_pass=int(sum(1 for x in (t_all, t_pre, t_post) if abs(x) > 2.39)),
                 calib_pass=int(sum(1 for x in (t_all, t_pre, t_post) if x > tmax)))

# ================= K7 + K3b: コスト倍と、コスト定数の訂正 =================
say("\n## K7/K3b — コスト倍（補遺 C）と、c52 が既に測っていたコスト定数での引き直し")
say(f"- c111 は全ての net を **{COST_C111}R** で計算した。だが**同じレーンの c52** は本ごと `cost_R` を実測し "
    f"**中央値 {COST_C52}R・平均 {COST_C52_MEAN}R**（n282・`(c25: 0.0306R)` と並べて印字済み）。**{COST_C52/COST_C111:.2f}× の差が既に登記されていた。**")
say("\n| 切り方 | n | gross 平均 | net −0.0306(c111) | **net −0.0452(c52 中央値)** | net −0.0579(c52 平均) | net コスト倍 −0.0904 | gross t |")
say("|---|---|---|---|---|---|---|---|")
k7 = {}
for nm, Rx, tx in (("全体 n540", R_all, t_all), ("pre n235", R_pre, t_pre), ("post n305", R_post, t_post), ("OOS n220", R_oos, t_oos)):
    row = [Rx.mean(), Rx.mean()-COST_C111, Rx.mean()-COST_C52, Rx.mean()-COST_C52_MEAN, Rx.mean()-2*COST_C52]
    say(f"| {nm} | {len(Rx)} | {row[0]:+.4f} | {row[1]:+.4f} | **{row[2]:+.4f}** | {row[3]:+.4f} | {row[4]:+.4f} | {tx:+.2f} |")
    k7[nm] = dict(gross=float(row[0]), net_c111=float(row[1]), net_c52med=float(row[2]),
                  net_c52mean=float(row[3]), net_double=float(row[4]))
say(f"- コスト倍（2×c52 中央値 = {2*COST_C52:.4f}R）で符号が正のまま残るのは "
    f"**{sum(1 for v in k7.values() if v['net_double']>0)}/4 セル**。")
res["K7"] = k7

say("\n### K3b — c111 §8 H111-C が**新規に事前固定した前向きゲート**（n*=750・『≈5.5 週後 2027-01 下旬』）は動くか")
GRID = [100, 200, 300, 500, 750, 1000, 1500, 2000, 3000, 5000, 7500, 10000]
def nstar(R):                                        # c111b L89-95 逐語
    m, sd = R.mean(), R.std(ddof=1); found = None
    for n in GRID:
        Bn = 3000 if n <= 2000 else 800
        p = float((rng.choice(R, size=(Bn, n), replace=True).sum(axis=1) > 0).mean())
        if found is None and p >= 0.95: found = n
    return m, sd, ((1.645*sd/m)**2 if m > 0 else float("inf")), found
say("\n| 標本 | 平均 | n*(95%) | 解析近似 | 週38本換算 |")
say("|---|---|---|---|---|")
k3b = {}
for nm, Rx in (("台帳全体 net −0.0306（c111 の H111-C 入力）", R_all - COST_C111),
               ("**台帳全体 net −0.0452（c52 実測中央値）**", R_all - COST_C52),
               ("台帳全体 net −0.0579（c52 実測平均）", R_all - COST_C52_MEAN),
               ("台帳全体 net −0.21/risk", R_all - 0.21/risk_all),
               ("post net −0.0452", R_post - COST_C52)):
    m, sd, ap, fd = nstar(Rx)
    say(f"| {nm} | {m:+.4f} | **{fd if fd else '>10000'}** | {ap:.0f} | {(fd-540)/38:.1f} 週 |" if fd and fd > 540
        else f"| {nm} | {m:+.4f} | **{fd if fd else '>10000'}** | {ap:.0f} | — |")
    k3b[nm] = dict(mu=float(m), nstar=fd, approx=float(ap))
res["K3b"] = k3b
say(f"- ⇒ ゲートの発火本数が {k3b['台帳全体 net −0.0306（c111 の H111-C 入力）']['nstar']} → "
    f"{k3b['**台帳全体 net −0.0452（c52 実測中央値）**']['nstar']} に動くなら、**H111-C は凍結した時点で既に誤った定数で書かれている**"
    f"（まだ発火していないので訂正可能＝反証レーンが今これを言う価値）。")

# ================= K2b: 自分の K2 の支持域診断（自己減点） =================
say("\n## K2b — 自分の K2（hold 一致プラセボ）の支持域診断（rf109 の自己減点①の再発防止）")
A2 = [d for d in A if d["te"] is not None]
HOLD = np.array([(d["hold"] if d["hold"] is not None else -1) for d in A2], float)
R2 = np.array([d["R"] for d in A2])
cr = []
for d in A2:
    t0_ = dt.datetime.fromtimestamp(d["t"], dt.timezone.utc); t1_ = dt.datetime.fromtimestamp(d["te"], dt.timezone.utc)
    c = 0; cur = t0_.replace(hour=21, minute=0, second=0, microsecond=0)
    if cur <= t0_: cur += dt.timedelta(days=1)
    while cur <= t1_: c += 1; cur += dt.timedelta(days=1)
    cr.append(c)
cr = np.array(cr); m = cr > 0
hc, hn = HOLD[m], HOLD[~m]
off = int((hc > hn.max()).sum())
say(f"- 跨ぎ本の hold max {hc.max():.0f} vs 非跨ぎ hold max {hn.max():.0f} ⇒ **支持域外の跨ぎ本 {off}/{int(m.sum())} = {off/m.sum()*100:.0f}%**")
say("| hold 帯 | 跨ぎ n | 非跨ぎ n（＝対照の在庫） | 跨ぎ平均R | 非跨ぎ平均R |")
say("|---|---|---|---|---|")
for a_, b_ in ((0, 20), (20, 50), (50, 100), (100, 200), (200, 10**9)):
    s = (HOLD >= a_) & (HOLD < b_)
    sc, sn = s & m, s & (~m)
    say(f"| {a_}–{b_ if b_<10**8 else '∞'} | {int(sc.sum())} | **{int(sn.sum())}** | "
        f"{R2[sc].mean():+.3f} | {R2[sn].mean():+.3f} |" if sc.sum() and sn.sum() else
        f"| {a_}–{b_ if b_<10**8 else '∞'} | {int(sc.sum())} | **{int(sn.sum())}** | "
        f"{R2[sc].mean():+.3f} | {'—' if sn.sum()==0 else f'{R2[sn].mean():+.3f}'} |")
say("- ⇒ 対照の在庫が尽きる帯があるなら、rf111a の K2（一致対照 +1.423）は**支持域外の外挿**であり、"
    "「hold 以外の情報あり = SURVIVED」という私の判定は**信用できない**。自己減点として記録する。")
res["K2b"] = dict(off_support=off, crossed_n=int(m.sum()), hold_max_crossed=float(hc.max()), hold_max_non=float(hn.max()))

say(f"\n- 実行 {time.time()-t0:.1f} s・台帳 1 本の読みのみ・MT5 非接続・発注ゼロ・新規 scan ゼロ・外部通信なし")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(res, open(os.path.join(DATA, "rf111b_tnull.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
