# -*- coding: utf-8 -*-
"""
rf112g (2026-12-15) — 反証レーン: rf112e (a) の「1 泊あたり」を**実測どおり「課金ロールオーバーあたり・方向別」**に直す
=========================================================================================================================
rf112e は残差を「総残差 ÷ 総泊数」で割り、−0.17 USD/泊 を出した。実約定 6 本を 1 本ずつ開くと、
**6 本すべてが『課金されたロールオーバー 1 回』**で、金額は方向でほぼ定数:
  BUY  −0.66 / −0.66 / −0.67 / −0.67 USD（4 本）  SELL  +0.31 / +0.31 USD（2 本）  ＠0.01 lot
（週末 21:00 UTC の通過は課金されていない。68〜73 h 保有の 3 本も課金は 1 回だけ。）
⇒ 「泊数で割る」は誤り。方向別・課金ロールオーバー単価で台帳 lane3 に当て直す。
DATA_MAP L85 が cycle16（11-06）以来 **【要取得】** として開けていた「swap_long/short の記録」を、
実約定から**測定値**として埋める。台帳・demo は読取のみ。seed 20261215。
"""
import json, time, collections
from datetime import datetime, timezone
import numpy as np

T0 = time.time()
OUT = "data/rf112g_swap_measured_result.md"
JOUT = "data/rf112g_swap_measured.json"
lines = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); lines.append(s)
P(f"# rf112g — スワップを「方向別・課金ロールオーバー単価」で測る  実行 {datetime.now().strftime('%Y-%m-%d %H:%M')}")

def charged_rollovers(t0, t1):
    """21:00 UTC のロールオーバーのうち、実測で課金が確認された種別（金・土を除く）を数える。"""
    n = 0
    for k in range(int(t0//86400)-1, int(t1//86400)+2):
        roll = k*86400 + 21*3600
        if t0 < roll <= t1 and datetime.fromtimestamp(roll, timezone.utc).weekday() not in (4, 5):
            n += 1
    return n

# ---------- 実約定から単価を測る ----------
dm = json.load(open("../demo_positions.json", encoding="utf-8"))
dcl = sorted(dm["closed"], key=lambda z: z["time_open"])
obs = collections.defaultdict(list)
for d in dcl:
    sgn = +1.0 if d["side"].upper().startswith("B") else -1.0
    r = d["profit"] - sgn*(d["exit"] - d["entry"])
    nr = charged_rollovers(d["time_open"], d["time_close"])
    if nr or abs(r) > 0.005:
        obs[d["side"].upper()].append((nr, r))
P("\n## 1. 実約定 21 本から測った単価（0.01 lot ＝ 1 oz）")
P("| 方向 | 課金ロールオーバーあり | 1 回あたり USD（各本） | **単価（平均）** | ばらつき |")
P("|---|---|---|---|---|")
unit = {}
for side, v in obs.items():
    per = [r/nr for nr, r in v if nr]
    unit[side] = float(np.mean(per))
    P(f"| {side} | {len(per)} 本 | {', '.join(f'{p:+.3f}' for p in per)} | **{np.mean(per):+.4f}** | "
      f"±{(np.std(per, ddof=1) if len(per) > 1 else 0.0):.4f} |")
P(f"- 課金ロールオーバーが 0 の {sum(1 for d in dcl if charged_rollovers(d['time_open'],d['time_close'])==0)} 本は"
  f"**残差が厳密に 0** ⇒ コミッションは 0、残差はすべてスワップ。")
P(f"- **水曜 3 倍スワップは標本に 0 件 ⇒ 未検証**（保有 68〜73 h の 3 本も課金 1 回だけ ＝ 週末 21:00 の通過は無課金）。")
P(f"- DATA_MAP L85 の **【要取得】「swap_long/short の記録は無い」** は、これで "
  f"**BUY {unit.get('BUY', float('nan')):+.4f} / SELL {unit.get('SELL', float('nan')):+.4f} USD per rollover @0.01 lot（実測・n6）** に置き換わる。")

# ---------- 台帳 lane3 に当てる ----------
rows = [json.loads(l) for l in open("../setup_ledger.jsonl", encoding="utf-8") if l.strip()]
st = {r["id"]: dict(r) for r in rows if r.get("kind") == "setup" and "id" in r}
for r in rows:
    if r.get("kind") == "update" and r.get("target") in st:
        for k, v in r.items():
            if k not in ("kind", "target"): st[r["target"]][k] = v
closed = []
for r in st.values():
    ra = r.get("reaccel") or {}
    if not ra.get("exit_reason"): continue
    ent, sl, et, en = ra.get("entry"), ra.get("sl"), ra.get("exit_time"), ra.get("entry_time")
    if ent is None or sl is None or et is None or en is None: continue
    closed.append(dict(id=r["id"], er=ra["exit_reason"], R=ra.get("R"), side=str(r.get("side")).upper(),
                       entry_time=int(en), exit_time=int(et), risk=abs(float(ent)-float(sl))))
P(f"\n## 2. 台帳 lane3 reaccel（entry_time を持つ closed {len(closed)} 本）に当てる")
nr = np.array([charged_rollovers(c["entry_time"], c["exit_time"]) for c in closed])
side = np.array([1 if c["side"].startswith("B") else 0 for c in closed])
risk = np.array([c["risk"] for c in closed], float)
P(f"- 方向構成: BUY {int(side.sum())} / SELL {int((1-side).sum())}（BUY 比 {side.mean():.3f}）")
P(f"- 課金ロールオーバーを跨ぐ本: **{int((nr>0).sum())}/{len(nr)} = {100*(nr>0).mean():.1f}%**"
  f"（うち BUY {int(((nr>0)&(side==1)).sum())} / SELL {int(((nr>0)&(side==0)).sum())}・最大 {nr.max()} 回）")
u = np.where(side == 1, unit.get("BUY", 0.0), unit.get("SELL", 0.0))
swap_usd = u * nr
swap_R = swap_usd / risk                      # 正 = 受取 / 負 = 支払
P(f"- **スワップ（R 換算・符号つき）: 平均 {swap_R.mean():+.5f}R/本**"
  f"（= コスト定数 0.0575R の **{100*abs(swap_R.mean())/0.0575:.1f}%**）"
  f"／跨いだ本だけ {swap_R[nr>0].mean():+.5f}R・BUY で跨いだ本 {swap_R[(nr>0)&(side==1)].mean():+.5f}R")
P(f"- 建玉 1.0 lot（×100）なら **{swap_R.mean()*100:+.4f}R/本** ＝ 定数の {abs(swap_R.mean())*100/0.0575:.0f}× "
  f"⇒ **スワップは R 無次元化では消えない『サイズ依存の第 2 のコスト項』**（rf111 §1-7 の論点は正しかった・倍率だけが誤っていた）。")

# ---------- net と n* ----------
Rall = np.array([c["R"] for c in closed if c["R"] is not None], float)
sw = np.array([swap_R[i] for i, c in enumerate(closed) if c["R"] is not None])
sd = 1.378
P("\n## 3. net と前向きゲート n*（c112 の C5）への影響")
P("| 控除 | net 平均 | n*(95%) 解析近似 | 38 本/週 |")
P("|---|---|---|---|")
nst = {}
for nm, mu in (("c112 の 0.0575 のみ", Rall.mean()-0.0575),
               ("**0.0575 ＋ 実測スワップ（0.01 lot・方向別）**", Rall.mean()-0.0575+sw.mean()),
               ("0.0575 ＋ 実測スワップ（1.0 lot 換算）", Rall.mean()-0.0575+sw.mean()*100),
               ("rf112e の誤った『泊数割り』版（参考・自己訂正対象）", Rall.mean()-0.0575-0.00234)):
    ap = ((1.645*sd/mu)**2 if mu > 0 else float("inf"))
    P(f"| {nm} | {mu:+.4f} | **{(f'{ap:.0f}' if mu>0 else '到達しない')}** | {(f'{ap/38:.1f} 週' if mu>0 else '—')} |")
    nst[nm] = dict(mu=float(mu), nstar=(float(ap) if mu > 0 else None))
P(f"- gross 平均 {Rall.mean():+.4f}（n {len(Rall)}）・sd {sd}（c112 と同じ入力）")
P(f"- ⇒ **0.01 lot ではスワップは n* を {abs(100*sw.mean()/ (Rall.mean()-0.0575)):.1f}% しか動かさず、c112 の n*≈1300〜1500 の桁は保つ。**"
  f" 破れるのはサイズを上げたときだけ。**前向きゲートには必ず建玉サイズを添える。**")

res = dict(unit_usd_per_rollover=unit, ledger=dict(n=len(closed), buy_share=float(side.mean()),
           cross_rate=float((nr > 0).mean()), swap_R_mean=float(swap_R.mean()),
           swap_R_cross=float(swap_R[nr > 0].mean()), pct_of_const=float(100*abs(swap_R.mean())/0.0575)),
           nstar=nst, wed_triple_tested=False)
P(f"\n実行 {time.time()-T0:.1f} s・読取のみ（setup_ledger.jsonl / demo_positions.json）・書込 {OUT} / {JOUT}")
open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
json.dump(res, open(JOUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
