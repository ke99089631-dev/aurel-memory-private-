# -*- coding: utf-8 -*-
"""
[cycle111 研究レーン] 2026-12-15 — cycle25 が凍結した「前向き 1 セル」の 1 回限りの発火
事前固定 = data/c111_prereg.md（本スクリプトを走らせる前に執筆・以後未編集）。
台帳復元規則・切り日は scripts/c25_ledger_vs_scan_geometry.py から逐語コピー。
凍結参照値（c25 の結果ファイルから・再計算しない）: scan 2024-26H1 平均R -0.0141 (n4005)・TP 率 44.6%。
入力: setup_ledger.jsonl（読取のみ）。scan なし・M5 なし・MT5 なし・外部通信なし。
出力: data/c111a_forward_cell_result.md / .json
"""
import os, json, math, time, collections, datetime as dt
import numpy as np
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); LIVE = os.path.dirname(ROOT)
DATA = os.path.join(ROOT, "data"); LEDGER = os.path.join(LIVE, "setup_ledger.jsonl")
OUT = os.path.join(DATA, "c111a_forward_cell_result.md")
rng = np.random.default_rng(1110001); t0 = time.time(); L = []
def say(s=""): print(s, flush=True); L.append(s)

# ---- 凍結参照値（c25・結果ファイルに既に印字済み）----
SCAN_MU, SCAN_N, SCAN_SD, SCAN_TP, SCAN_NTP, SCAN_NSL = -0.0141, 4005, None, 0.446, 1786, 2219
C25_POST_MU, C25_POST_N, C25_POST_TP = 0.1108, 85, 0.388

say(f"# [cycle111] cycle25 凍結の前向き 1 セル — {time.strftime('%Y-%m-%d %H:%M')} (scripts/c111a_forward_cell.py)")
say("- 事前固定: data/c111_prereg.md（R を見る前に執筆）。凍結参照 scan 2024-26H1 平均R -0.0141 (n4005)・TP 率 44.6%。")

# ---- 台帳復元（c25 逐語）----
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
    e, sl, tp = float(ra["entry"]), float(ra["sl"]), float(ra["tp"]); risk = abs(e - sl)
    if risk <= 0: continue
    A.append(dict(t=int(ra["entry_time"]), te=ra.get("exit_time"), R=float(ra["R"]), exit=ra.get("exit_reason"),
                  hold=ra.get("hold_bars"), mfe=ra.get("mfe_R"), mae=ra.get("mae_R"), risk=risk, b=abs(tp - e) / risk,
                  jh=st.get("jst_hour"), side=st.get("side"), wk=st.get("wall_kind")))
A.sort(key=lambda d: d["t"])
f_ = lambda x: dt.datetime.fromtimestamp(int(x), dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
CUT = int(dt.datetime(2026, 10, 24, tzinfo=dt.timezone.utc).timestamp())
C25 = int(dt.datetime(2026, 11, 9, 6, 20, tzinfo=dt.timezone.utc).timestamp())
PRE  = [d for d in A if d["t"] <  CUT]
POST = [d for d in A if d["t"] >= CUT]
P_IS  = [d for d in POST if d["t"] <= C25]
P_OOS = [d for d in POST if d["t"] >  C25]
arr = lambda X, k: np.array([X_[k] for X_ in X], float)

def welch_vs_const(R, mu0, n0, sd0):
    """台帳標本 vs 凍結された scan の平均（scan 側 sd は c25 が印字していないので保守的に台帳 sd を流用して se を作る版と、
       scan 側分散を無視した片側版の両方を出す）。主判定は『scan 側分散込み』の保守版。"""
    m = R.mean(); sd = R.std(ddof=1); n = len(R)
    se_cons = math.sqrt(sd**2 / n + (sd0 if sd0 else sd)**2 / n0)   # scan sd 未知 → 台帳 sd を代用（保守）
    se_only = sd / math.sqrt(n)
    d = m - mu0
    return m, sd, n, d, d / se_cons, se_cons, d / se_only, se_only

def two_prop_z(k1, n1, p2, n2):
    p1 = k1 / n1; p = (k1 + p2 * n2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return p1, (p1 - p2) / se, se

def tp_rate(X):
    c = collections.Counter(d["exit"] for d in X)
    return c.get("TP", 0), c.get("SL", 0), c.get("TIME", 0)

say(f"- 台帳 再加速 closed n={len(A)}  entry {f_(A[0]['t'])} 〜 {f_(A[-1]['t'])} UTC（probe と一致確認）")
say(f"- 分割: pre-10-24 n{len(PRE)} / post-10-24 n{len(POST)}（発火条件 n>=300 ⇒ {'発火' if len(POST)>=300 else '未発火'}） "
    f"内訳 IS(〜c25) n{len(P_IS)} / **OOS(c25 以降・未見) n{len(P_OOS)}**")
say(f"- MDE（事前固定で宣言した値の実測版）: post se {arr(POST,'R').std(ddof=1)/math.sqrt(len(POST)):.4f} ⇒ t=2 に要する差 "
    f"{2*arr(POST,'R').std(ddof=1)/math.sqrt(len(POST)):.3f}R ／ OOS se {arr(P_OOS,'R').std(ddof=1)/math.sqrt(len(P_OOS)):.4f} ⇒ "
    f"{2*arr(P_OOS,'R').std(ddof=1)/math.sqrt(len(P_OOS)):.3f}R")

res = {}
say("\n## P1（主・c25 の文言）台帳 post-10-24 平均R vs scan 2024-26H1 (-0.0141)")
R = arr(POST, "R"); m, sd, n, d, t_c, se_c, t_o, se_o = welch_vs_const(R, SCAN_MU, SCAN_N, SCAN_SD)
say(f"- 台帳 post {m:+.4f} (n{n}, sd {sd:.3f}) − scan {SCAN_MU:+.4f} = **{d:+.4f}**  Welch t(scan 分散込み・保守) **{t_c:+.2f}** (se {se_c:.3f})"
    f" ／ 台帳分散のみ t {t_o:+.2f} (se {se_o:.3f})・勝率 {(R>0).mean()*100:.1f}%・ΣR {R.sum():+.1f}")
P1 = bool(d > 0 and t_c >= 2.0)
say(f"- **P1 判定 = {'PASS' if P1 else 'MISS'}**（基準 d>0 ∧ t>=2.0）")
res["P1"] = dict(mu=m, sd=sd, n=n, diff=d, t_cons=t_c, t_only=t_o, win=float((R>0).mean()), sumR=float(R.sum()), passed=P1)

say("\n## P2（主・c25 の文言）post TP 率 vs 44.6%")
tp, sl, tm = tp_rate(POST); p1, z, se = two_prop_z(tp, tp + sl, SCAN_TP, SCAN_NTP + SCAN_NSL)
say(f"- post TP {tp} / SL {sl} / TIME {tm} ⇒ TP 率 **{p1*100:.1f}%** vs 44.6%  z **{z:+.2f}**  p {2*(1-norm.cdf(abs(z))):.4f}")
res["P2"] = dict(tp=tp, sl=sl, time=tm, rate=p1, z=z, p=float(2*(1-norm.cdf(abs(z)))))

say("\n## P3（★ OOS・c25 が一度も見ていない 2026-11-09 以降のみ）")
Ro = arr(P_OOS, "R"); m3, sd3, n3, d3, t3c, se3c, t3o, se3o = welch_vs_const(Ro, SCAN_MU, SCAN_N, SCAN_SD)
say(f"- 台帳 OOS {m3:+.4f} (n{n3}, sd {sd3:.3f}) − scan {SCAN_MU:+.4f} = **{d3:+.4f}**  t(保守) **{t3c:+.2f}** ／ 台帳分散のみ {t3o:+.2f}"
    f"・勝率 {(Ro>0).mean()*100:.1f}%・ΣR {Ro.sum():+.1f}")
tpo, slo, tmo = tp_rate(P_OOS); p1o, zo, _ = two_prop_z(tpo, tpo + slo, SCAN_TP, SCAN_NTP + SCAN_NSL)
say(f"- OOS TP {tpo} / SL {slo} / TIME {tmo} ⇒ TP 率 {p1o*100:.1f}% vs 44.6%  z {zo:+.2f}")
P3 = bool(d3 > 0 and t3c >= 2.0)
say(f"- **P3 判定 = {'PASS' if P3 else 'MISS'}**（基準 d>0 ∧ t>=2.0）")
res["P3"] = dict(mu=m3, sd=sd3, n=n3, diff=d3, t_cons=t3c, t_only=t3o, win=float((Ro>0).mean()), sumR=float(Ro.sum()),
                 tp=tpo, sl=slo, time=tmo, tp_rate=p1o, tp_z=zo, passed=P3)

say("\n## P4（コスト控除・cycle4 実測）")
risk = arr(POST, "risk"); risk_o = arr(P_OOS, "risk")
rows4 = []
for nm, Rn, Rl in (("post n305", R, risk), ("OOS n%d" % n3, Ro, risk_o)):
    for cn, Rc in (("gross", Rn), ("net -0.0306R", Rn - 0.0306), ("net -0.21/risk", Rn - 0.21 / Rl)):
        mm = Rc.mean(); tt = mm / (Rc.std(ddof=1) / math.sqrt(len(Rc)))
        say(f"- {nm} {cn}: 平均 {mm:+.4f}  ΣR {Rc.sum():+.1f}  t(vs 0) {tt:+.2f}")
        rows4.append(dict(sample=nm, cost=cn, mu=float(mm), sumR=float(Rc.sum()), t=float(tt)))
net_post = (R - 0.0306).mean(); net_oos = (Ro - 0.0306).mean()
P4 = bool(net_post > 0 and net_oos > 0)
say(f"- 0.21/risk の実額 = {np.median(0.21/risk):.4f}R（risk 中央値 {np.median(risk):.2f} USD・c25 時点 6.87 から上昇）")
say(f"- **P4 判定 = {'PASS' if P4 else 'MISS'}**（基準 post・OOS とも net 平均 > 0）")
res["P4"] = dict(rows=rows4, passed=P4)

say("\n## P5（週ブロック bootstrap・B=4000）")
def wk(d):
    iso = dt.datetime.fromtimestamp(d["t"], dt.timezone.utc).isocalendar(); return (iso[0], iso[1])
for nm, X in (("post n305", POST), ("OOS n%d" % n3, P_OOS)):
    g = collections.defaultdict(list)
    for d in X: g[wk(d)].append(d["R"])
    keys = sorted(g); blocks = [np.array(g[k], float) for k in keys]
    B = 4000; mus = np.empty(B)
    for b in range(B):
        idx = rng.integers(0, len(blocks), len(blocks))
        mus[b] = np.concatenate([blocks[i] for i in idx]).mean()
    lo, hi = np.quantile(mus, [0.025, 0.975])
    say(f"- {nm}: 週 {len(blocks)} 本・週別平均R " + " ".join(f"{k[1]}:{bk.mean():+.2f}(n{len(bk)})" for k, bk in zip(keys, blocks)))
    say(f"  95% 区間 [{lo:+.4f}, {hi:+.4f}]  下限 > -0.0141 ? **{'YES' if lo > SCAN_MU else 'NO'}**")
    res.setdefault("P5", {})[nm] = dict(nweeks=len(blocks), lo=float(lo), hi=float(hi), above=bool(lo > SCAN_MU),
                                        weekly={str(k): [float(bk.mean()), int(len(bk))] for k, bk in zip(keys, blocks)})
P5 = res["P5"]["post n305"]["above"]
say(f"- **P5 判定 = {'PASS' if P5 else 'MISS'}**（基準 post の 95% 下限 > -0.0141）")

say("\n## P6（台帳内部・母集団交絡フリー）OOS vs IS")
Ri = arr(P_IS, "R")
m6 = Ro.mean() - Ri.mean(); se6 = math.sqrt(Ro.var(ddof=1)/len(Ro) + Ri.var(ddof=1)/len(Ri)); t6 = m6/se6
tpi, sli, _ = tp_rate(P_IS); p1i, z6, _ = two_prop_z(tpo, tpo+slo, tpi/(tpi+sli), tpi+sli)
say(f"- OOS {Ro.mean():+.4f} (n{len(Ro)}) − IS {Ri.mean():+.4f} (n{len(Ri)}) = {m6:+.4f}  Welch t {t6:+.2f} (se {se6:.3f})")
say(f"- TP 率 OOS {p1o*100:.1f}% vs IS {tpi/(tpi+sli)*100:.1f}%  z {z6:+.2f}")
say(f"- 参考 pre-10-24 n{len(PRE)} 平均R {arr(PRE,'R').mean():+.4f}（c25 の +0.1850 と一致するか）")
P6 = bool(abs(t6) < 2.0)
say(f"- **P6 判定 = {'PASS' if P6 else 'MISS'}**（基準 |t| < 2.0 ＝ 前向きに安定）")
res["P6"] = dict(oos=float(Ro.mean()), is_=float(Ri.mean()), diff=float(m6), t=float(t6), pre=float(arr(PRE,'R').mean()), passed=P6)

say("\n## 反証条項（事前固定 §3）")
a = bool(m3 < 0); b = bool(t3c < 1.0); c = bool(not P4); dd = bool(not P5)
say(f"- (a) OOS 平均R < 0 : {a}\n- (b) OOS t < 1.0 : {b}\n- (c) net 平均 <= 0 : {c}\n- (d) 95% 下限 <= -0.0141 : {dd}")
TRIG = a or b or c or dd
say(f"- **反証条項 = {'TRIGGERED ⇒ H111 FALSE' if TRIG else '発動せず ⇒ H111 生存（ただし PROMOTED にしない）'}**")
say(f"- 的中: P1 {'HIT' if P1 else 'MISS'} / P3 {'HIT' if P3 else 'MISS'} / P4 {'HIT' if P4 else 'MISS'} / P5 {'HIT' if P5 else 'MISS'} / P6 {'HIT' if P6 else 'MISS'}")
res["verdict"] = dict(trigger=TRIG, a=a, b=b, c=c, d=dd, P1=P1, P3=P3, P4=P4, P5=P5, P6=P6)

say("\n## 感度（判定に使わない）")
Xe = [d for d in A if d["te"] is not None and int(d["te"]) >= CUT]
Re = arr(Xe, "R"); say(f"- exit_time で切った場合 n{len(Re)} 平均R {Re.mean():+.4f}（entry_time 版 {m:+.4f}・backlog 本文の表記差）")
say(f"- post hold 中央値 {np.median(arr(POST,'hold')):.0f}・b 中央値 {np.median(arr(POST,'b')):.2f}・BUY {sum(1 for d in POST if d['side']=='BUY')/len(POST)*100:.0f}%・outer {sum(1 for d in POST if d['wk']=='outer')/len(POST)*100:.0f}%")
say(f"- 上位 1 本が post の ΣR に占める割合 {np.sort(R)[-1]/R.sum()*100 if R.sum()>0 else float('nan'):.1f}%・上位 10% 本 = 正R合計の {np.sort(R)[-max(1,len(R)//10):].sum()/R[R>0].sum()*100:.1f}%")
say(f"\n- 実行 {time.time()-t0:.1f} s・新規 scan ゼロ・新規 path cache ゼロ・台帳 1 本の読みのみ")

open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(res, open(os.path.join(DATA, "c111a_forward_cell.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
