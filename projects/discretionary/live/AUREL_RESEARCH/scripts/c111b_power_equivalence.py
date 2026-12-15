# -*- coding: utf-8 -*-
"""
[cycle111 研究レーン] 2026-12-15 — c111a の「null」を壊しに行く（憲章 C・方法論 ⑦ の MDE/陽性対照）
問い: c111a は「post/OOS は scan 近年と区別できない」と結論した。だがそれは**本当に効果が無い**のか、
      **検出力が無い**だけなのか。後者なら c111a の null は何も言っていない。
やること（すべて c111a が作った同じ標本・同じ復元規則・新規データ取得ゼロ）:
  (i) 陽性対照: OOS に既知の効果（+0.18R / +0.10R / +0.05R）を注入し、c111a の判定規則（t>=2）の検出率を測る。
  (ii) 等価性（対称な反証）: 観測値は c25 の見出し「+0.18R」を**棄却できるか**。片側 t と TOST 的な区間で判定。
  (iii) 併合 n540 の感度: c25 が事前固定した「post だけ」でなく台帳全体で見たら判定は動くか（＝判定の解析選択依存性）。
  (iv) 観測 net 水準で符号を 95% 確信するのに要る本数 n*（iid bootstrap・c3/c25 と同じ grid）。
出力: data/c111b_power_equivalence_result.md / .json
"""
import os, json, math, time, collections, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); LIVE = os.path.dirname(ROOT)
DATA = os.path.join(ROOT, "data"); LEDGER = os.path.join(LIVE, "setup_ledger.jsonl")
OUT = os.path.join(DATA, "c111b_power_equivalence_result.md")
rng = np.random.default_rng(1110002); t0 = time.time(); L = []
def say(s=""): print(s, flush=True); L.append(s)
SCAN_MU = -0.0141; SCAN_N = 4005; C25_HEAD = 0.1794   # c25 の見出し差（台帳 +0.1653 − scan -0.0141）

say(f"# [cycle111b] c111a の null を壊す（検出力・等価性・解析選択）— {time.strftime('%Y-%m-%d %H:%M')}")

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
    A.append(dict(t=int(ra["entry_time"]), R=float(ra["R"]), risk=risk))
A.sort(key=lambda d: d["t"])
CUT = int(dt.datetime(2026, 10, 24, tzinfo=dt.timezone.utc).timestamp())
C25 = int(dt.datetime(2026, 11, 9, 6, 20, tzinfo=dt.timezone.utc).timestamp())
POST = [d for d in A if d["t"] >= CUT]; P_OOS = [d for d in POST if d["t"] > C25]
R_all = np.array([d["R"] for d in A]); R_post = np.array([d["R"] for d in POST]); R_oos = np.array([d["R"] for d in P_OOS])
risk_all = np.array([d["risk"] for d in A]); risk_post = np.array([d["risk"] for d in POST])

def t_vs_scan(R):
    sd = R.std(ddof=1); se = math.sqrt(sd**2/len(R) + sd**2/SCAN_N)
    return (R.mean() - SCAN_MU)/se, se

say("\n## (i) 陽性対照 — 既知の効果を注入したときの c111a の判定規則（t>=2）の検出率（B=4000 本の再標本）")
say("- 方法: OOS（n220）から復元抽出して同サイズの標本を作り、定数 delta を全本に足して t>=2 になる割合。")
rows = []
for delta in (0.0, 0.05, 0.10, 0.18, 0.25, 0.30):
    B = 4000; hit = 0
    for b in range(B):
        s = rng.choice(R_oos, size=len(R_oos), replace=True) + delta
        tt, _ = t_vs_scan(s)
        if tt >= 2.0: hit += 1
    pw = hit / B
    say(f"- delta {delta:+.2f}R → 検出率 **{pw*100:.1f}%**")
    rows.append(dict(delta=delta, power=pw))
say("- ⇒ 検出率 80% に届く delta は上表から読む。c25 の見出し差 +0.179R ですら検出率はこの水準。")

say("\n## (ii) 等価性 — 観測値は c25 の見出し『+0.179R』を棄却できるか（対称な反証）")
for nm, R in (("post n305", R_post), ("OOS n220", R_oos)):
    sd = R.std(ddof=1); se = math.sqrt(sd**2/len(R) + sd**2/SCAN_N); d = R.mean() - SCAN_MU
    t_lo = (d - C25_HEAD)/se
    say(f"- {nm}: 差 {d:+.4f} (se {se:.3f})・95% 区間 [{d-1.96*se:+.4f}, {d+1.96*se:+.4f}]  "
        f"H0'=+{C25_HEAD:.3f} に対する t = **{t_lo:+.2f}** ⇒ 棄却 {'YES' if t_lo < -1.96 else '**NO**'}"
        f" ／ H0=0 に対する t = {d/se:+.2f} ⇒ 棄却 {'YES' if d/se > 1.96 else 'NO'}")
say("- ⇒ 両方 NO なら『0 とも +0.18 とも区別できない』＝ c111a の null は**効果の不在の証拠ではない**（これが本サイクル最重大の反証）。")

say("\n## (iii) 解析選択の感度 — 併合 n540（c25 の事前固定では post のみが主）")
for nm, R in (("台帳 全体 n540", R_all), ("pre-10-24 n235", np.array([d["R"] for d in A if d["t"] < CUT])),
              ("post-10-24 n305", R_post), ("OOS n220", R_oos)):
    tt, se = t_vs_scan(R)
    say(f"- {nm}: 平均 {R.mean():+.4f}  差 {R.mean()-SCAN_MU:+.4f}  t {tt:+.2f}  ⇒ c25 規則 t>=2 {'PASS' if tt>=2 else 'MISS'}")
say("- ⇒ 同じ台帳・同じ参照値でも『どこで切るか』だけで PASS/MISS が替わるなら、この判定は標本でなく**解析選択**に依存している。")

say("\n## (iv) 観測 net 水準で ΣR>0 を 95% 確信するのに要る本数 n*（iid bootstrap・c3/c25 と同じ grid）")
GRID = [100, 200, 300, 500, 750, 1000, 1500, 2000, 3000, 5000, 7500, 10000]
def nstar(R):
    m, sd = R.mean(), R.std(ddof=1); found = None; out = []
    for n in GRID:
        B = 3000 if n <= 2000 else 800
        p = float((rng.choice(R, size=(B, n), replace=True).sum(axis=1) > 0).mean()); out.append((n, p))
        if found is None and p >= 0.95: found = n
    return m, sd, ((1.645*sd/m)**2 if m > 0 else float("inf")), found, out
res_n = {}
for nm, R in (("post gross", R_post), ("post net -0.0306R", R_post - 0.0306), ("post net -0.21/risk", R_post - 0.21/risk_post),
              ("台帳全体 net -0.0306R", R_all - 0.0306)):
    m, sd, ap, fd, out = nstar(R)
    say(f"- {nm}: 平均 {m:+.4f} sd {sd:.3f} → n*(95%) **{fd if fd else '>10000'}**（解析近似 {ap:.0f}）  " +
        " ".join(f"{n}:{p:.2f}" for n, p in out[:8]))
    res_n[nm] = dict(mu=float(m), sd=float(sd), approx=float(ap), nstar=fd)
say("- 週あたり建玉 ≈38 本（post 305 本 / 8 週）⇒ n* を週数・年数に直して記す。")

say("\n## (v) 記述: 水準の時系列（判定に使わない・単調減衰かノイズか）")
g = collections.defaultdict(list)
for d in A:
    iso = dt.datetime.fromtimestamp(d["t"], dt.timezone.utc).isocalendar(); g[(iso[0], iso[1])].append(d["R"])
ks = sorted(g); mus = np.array([np.mean(g[k]) for k in ks]); ns = np.array([len(g[k]) for k in ks])
say("- 週別平均R: " + " ".join(f"{k[1]}:{m:+.2f}(n{n})" for k, m, n in zip(ks, mus, ns)))
xi = np.arange(len(mus)); w = ns/ns.sum()
b1 = np.polyfit(xi, mus, 1)[0]
perm = np.array([np.polyfit(xi, rng.permutation(mus), 1)[0] for _ in range(4000)])
say(f"- 週平均R の線形傾き {b1:+.4f} R/週・置換 p(両側) {float((np.abs(perm) >= abs(b1)).mean()):.3f}・週平均の sd {mus.std(ddof=1):.3f}"
    f" ⇒ {'単調減衰の証拠なし' if (np.abs(perm) >= abs(b1)).mean() > 0.05 else '減衰あり'}")

say(f"\n- 実行 {time.time()-t0:.1f} s・新規 scan ゼロ・新規 path cache ゼロ・台帳 1 本の読みのみ")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(dict(power=rows, nstar=res_n, slope=float(b1), slope_p=float((np.abs(perm) >= abs(b1)).mean())),
          open(os.path.join(DATA, "c111b_power_equivalence.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
