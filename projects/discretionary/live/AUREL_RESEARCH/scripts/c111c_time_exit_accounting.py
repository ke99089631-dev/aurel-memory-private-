# -*- coding: utf-8 -*-
"""
[cycle111 研究レーン] 2026-12-15 — 事後（機構探索・仮説検定ではない）
c111a の副産物: 台帳 post-10-24 は TIME 決着が **0/305**。scan 2024-26H1 は 2.6%（期待 ≈7.9 本）。
問い: 台帳 vs scan の R 差は「地合い」でも「標本ノイズ」でもなく、**決着の記帳定義の差（TIME が台帳に現れない）**という
      第 3 の原因で説明できるか。= 憲章 4 条「同じ現象の別の原因」。
やること: 既存 scan キャッシュ（refute_c4_scan_paths_2010_2026.json・新規 scan ゼロ）で
  (1) TIME 率の二項検定（台帳 0/305・1/540 vs scan 2.6%）
  (2) scan 2024-26H1 の決着種別ごとの平均R と、**TIME を除いた**基準値の再計算
  (3) TIME 除外基準に対して c111a の P1/P3 を引き直す（基準値が動くと判定は動くか）
出力: data/c111c_time_exit_accounting_result.md / .json
"""
import os, json, math, time, collections, datetime as dt
import numpy as np
from scipy.stats import binomtest

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); LIVE = os.path.dirname(ROOT)
DATA = os.path.join(ROOT, "data"); LEDGER = os.path.join(LIVE, "setup_ledger.jsonl")
CACHE = os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json")
OUT = os.path.join(DATA, "c111c_time_exit_accounting_result.md")
t0 = time.time(); L = []
def say(s=""): print(s, flush=True); L.append(s)
say(f"# [cycle111c] TIME 決着の記帳定義差は R 差を説明するか（事後・機構探索）— {time.strftime('%Y-%m-%d %H:%M')}")
say("- **事前固定外・仮説検定ではない**（c111a の反証条項の判定は本スクリプトで一切動かさない）。")

# ---- 台帳（c25 逐語）----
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
    e, sl = float(ra["entry"]), float(ra["sl"])
    if abs(e - sl) <= 0: continue
    A.append(dict(t=int(ra["entry_time"]), R=float(ra["R"]), exit=ra.get("exit_reason"), hold=ra.get("hold_bars")))
A.sort(key=lambda d: d["t"])
CUT = int(dt.datetime(2026, 10, 24, tzinfo=dt.timezone.utc).timestamp())
C25 = int(dt.datetime(2026, 11, 9, 6, 20, tzinfo=dt.timezone.utc).timestamp())
POST = [d for d in A if d["t"] >= CUT]; P_OOS = [d for d in POST if d["t"] > C25]

# ---- scan（既存キャッシュ・新規 scan ゼロ）----
J = json.load(open(CACHE, encoding="utf-8")); tr = J["trades"]
Y = [d for d in tr if 2024 <= d["year"] <= 2026]
say(f"- scan キャッシュ generated {J.get('generated')}・trades {len(tr)}・2024-26H1 n={len(Y)}（新規 scan ゼロ）")

say("\n## (1) TIME 率の二項検定（台帳に TIME が現れない）")
cy = collections.Counter(d["exit"] for d in Y); nT = cy.get("TIME", 0); pT = nT / len(Y)
say(f"- scan 2024-26H1: TP {cy.get('TP',0)} / SL {cy.get('SL',0)} / TIME {nT} ⇒ TIME 率 {pT*100:.2f}%")
rows1 = []
for nm, X in (("台帳 post-10-24", POST), ("台帳 OOS", P_OOS), ("台帳 全体", A)):
    k = sum(1 for d in X if d["exit"] == "TIME"); n = len(X)
    bt = binomtest(k, n, pT, alternative="two-sided")
    say(f"- {nm}: TIME {k}/{n}（期待 {pT*n:.1f} 本）  二項 p = **{bt.pvalue:.2e}**")
    rows1.append(dict(sample=nm, k=k, n=n, expected=pT*n, p=float(bt.pvalue)))
hmax = max(d["hold"] for d in A if d["hold"] is not None)
say(f"- 台帳 hold の最大 {hmax} 本（MAX_HOLD=288）・hold>=288 の本数 {sum(1 for d in A if d['hold'] is not None and d['hold']>=288)}")
say("- ⇒ 台帳側は MAX_HOLD 到達の本を『TIME』として記帳していない（到達自体が起きていないか、別の出口で畳んでいる）。")

say("\n## (2) scan 2024-26H1 の決着種別ごとの平均R")
tot = np.array([d["R"] for d in Y], float)
say(f"- 全体 {tot.mean():+.4f}（n{len(tot)}・c25 の凍結参照 -0.0141 と一致するか）")
contrib = {}
for ex in ("TP", "SL", "TIME"):
    r = np.array([d["R"] for d in Y if d["exit"] == ex], float)
    if len(r) == 0: continue
    say(f"- {ex}: n{len(r)}（{len(r)/len(Y)*100:.1f}%） 平均R {r.mean():+.4f}  全体平均への寄与 {r.sum()/len(Y):+.4f}")
    contrib[ex] = dict(n=int(len(r)), mu=float(r.mean()), contrib=float(r.sum()/len(Y)))
noT = np.array([d["R"] for d in Y if d["exit"] != "TIME"], float)
say(f"- **TIME を除いた scan 基準 = {noT.mean():+.4f}（n{len(noT)}）** ／ 元の基準 {tot.mean():+.4f} ⇒ 差 {noT.mean()-tot.mean():+.4f}")

say("\n## (3) TIME 除外基準で c111a の P1/P3 を引き直す")
SC2 = float(noT.mean())
res3 = {}
for nm, X in (("post n305", POST), ("OOS", P_OOS)):
    R = np.array([d["R"] for d in X], float); sd = R.std(ddof=1)
    for bn, mu0, n0 in (("元基準 -0.0141", tot.mean(), len(tot)), ("TIME 除外基準 %+.4f" % SC2, SC2, len(noT))):
        se = math.sqrt(sd**2/len(R) + sd**2/n0); d_ = R.mean() - mu0
        say(f"- {nm} vs {bn}: 差 {d_:+.4f}  t {d_/se:+.2f}  ⇒ c25 規則 t>=2 {'PASS' if d_/se >= 2 else 'MISS'}")
        res3[f"{nm}|{bn}"] = dict(diff=float(d_), t=float(d_/se))
say("- ⇒ TIME の記帳差だけでは判定は動かない（動くなら R 差の説明として第 3 の原因が主役になる）。")

say(f"\n- 実行 {time.time()-t0:.1f} s・新規 scan ゼロ・既存キャッシュ 1 本の読みのみ")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(dict(time_rate=rows1, scan_pT=float(pT), by_exit=contrib, scan_noTIME=SC2, recheck=res3),
          open(os.path.join(DATA, "c111c_time_exit_accounting.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
