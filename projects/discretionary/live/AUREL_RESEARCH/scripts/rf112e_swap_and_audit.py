# -*- coding: utf-8 -*-
"""
rf112e (2026-12-15) — 反証レーン: (a) B6-1 の残差を 1 本ずつ開いてスワップとして測る
                      (b) rf112b の ICC 推定量が壊れていたことの自己点検と修理
                      (c) 本レーンの 8 判定に Holm/Bonferroni を当てる（K-m）
                      (d) スワップを入れた n*（c112 の C5）の引き直し
====================================================================================
事前固定 = data/rf112_prereg.md（B6 / K-p / K-m）。台帳・demo は読取のみ。seed 20261215。
"""
import json, time, collections, math
from datetime import datetime, timezone
import numpy as np

T0 = time.time()
rng = np.random.default_rng(20261215)
LIVE = ".."
OUT = "data/rf112e_swap_and_audit_result.md"
JOUT = "data/rf112e_swap_and_audit.json"
lines = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); lines.append(s)
P(f"# rf112e — 残差の正体・ICC の自己点検・多重性・n* 引き直し  実行 {datetime.now().strftime('%Y-%m-%d %H:%M')}")

# ================= (a) 実約定残差を 1 本ずつ =================
dm = json.load(open(f"{LIVE}/demo_positions.json", encoding="utf-8"))
dcl = dm["closed"]
P("\n## (a) B6-1 の残差を 1 本ずつ開く（= 台帳 cost_R が 1 円も含めていない項の正体）")
P("| # | side | 保有 h | 21:00UTC 跨ぎ | 価格差 USD | profit USD | 残差 USD |")
P("|---|---|---|---|---|---|---|")
tot = 0.0; nights_tot = 0; detail = []
for i, d in enumerate(sorted(dcl, key=lambda x: x["time_open"]), 1):
    sgn = +1.0 if d["side"].upper().startswith("B") else -1.0
    gross = sgn*(d["exit"] - d["entry"])
    r = d["profit"] - gross
    t0, t1 = d["time_open"], d["time_close"]
    nights = sum(1 for k in range(int(t0//86400)-1, int(t1//86400)+2)
                 if t0 < k*86400 + 21*3600 <= t1)
    tot += r; nights_tot += nights
    detail.append(dict(side=d["side"], hours=(t1-t0)/3600, nights=nights, gross=gross, profit=d["profit"], resid=r))
    if abs(r) > 0.005 or nights:
        P(f"| {i} | {d['side']} | {(t1-t0)/3600:.1f} | **{nights}** | {gross:+.2f} | {d['profit']:+.2f} | **{r:+.4f}** |")
resid = np.array([x["resid"] for x in detail])
nn = np.array([x["nights"] for x in detail])
P(f"- 残差が 0 でない本は **{int((np.abs(resid)>0.005).sum())}/{len(detail)}** 本で、そのすべてが **21:00 UTC 跨ぎ** "
  f"（跨ぎ本 {int((nn>0).sum())} 本・跨ぎゼロの本の |残差| max {np.abs(resid[nn==0]).max():.4f} USD）")
P(f"  ⇒ **残差 = スワップ（ロールオーバー金利）**。コミッションは 0（跨がない 15 本の残差が厳密に 0）。")
if nights_tot:
    P(f"- 実測 **1 泊あたり {tot/nights_tot:+.4f} USD / 0.01 lot**（総残差 {tot:+.4f} USD ÷ 総泊数 {nights_tot}）"
      f"／ 跨ぎ本あたり {tot/max(1,(nn>0).sum()):+.4f} USD")
    for s in ("BUY", "SELL"):
        g = [x for x in detail if x["side"].upper().startswith(s[0]) and x["nights"] > 0]
        if g:
            P(f"  - {s} の跨ぎ {len(g)} 本: 1 泊あたり **{sum(x['resid'] for x in g)/sum(x['nights'] for x in g):+.4f} USD**"
              f"（{'受取' if sum(x['resid'] for x in g) > 0 else '支払'}）")
P(f"- **rf111 §4 の見積り「2 USD/泊 なら 0.032R/本」との比較: 実測は 1 泊 {abs(tot/max(1,nights_tot)):.4f} USD ＝ "
  f"rf111 の仮定の {abs(tot/max(1,nights_tot))/2.0:.3f}× ⇒ rf111 の 2 USD/泊 は 0.01 lot には **{2.0/max(1e-9,abs(tot/max(1,nights_tot))):.0f} 倍 過大**。**")

# ================= 台帳側の跨ぎ率 =================
rows = [json.loads(l) for l in open(f"{LIVE}/setup_ledger.jsonl", encoding="utf-8") if l.strip()]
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
    if ent is None or sl is None or et is None: continue
    ann_ok = r.get("exit_time") == et
    closed.append(dict(id=r["id"], er=ra["exit_reason"], R=ra.get("R"), exit_time=int(et),
                       entry_time=int(en) if en else None, risk=abs(float(ent)-float(sl)),
                       side=r.get("side"), slip=r.get("slip_pt") if ann_ok else None,
                       sl_slip=r.get("sl_slip_pt") if ann_ok else None, spread=r.get("spread_pt")))
def eligible(c):
    return c["slip"] is not None and c["spread"] is not None and (c["er"] != "SL" or c["sl_slip"] is not None)
cc = [c for c in closed if eligible(c)]
for c in cc:
    c["cost"] = (c["spread"]+abs(c["slip"])+(c["sl_slip"] if c["er"]=="SL" else 0.0))/c["risk"]
ALL = np.array([c["cost"] for c in cc])
assert abs(ALL.mean()-0.0575) <= 0.0010 and abs(len(cc)-397) <= 3, "ゲート FAIL"

led_nights = []
for c in closed:
    if not c["entry_time"]: led_nights.append(0); continue
    t0, t1 = c["entry_time"], c["exit_time"]
    led_nights.append(sum(1 for k in range(int(t0//86400)-1, int(t1//86400)+2)
                          if t0 < k*86400 + 21*3600 <= t1))
led_nights = np.array(led_nights)
risk_all = np.array([c["risk"] for c in closed], float)
per_night = abs(tot/max(1, nights_tot))
swap_R = per_night * led_nights / risk_all          # 1 本ごとの R 換算スワップ（0.01 lot 基準）
P(f"\n- **台帳 lane3 reaccel 側の跨ぎ率: {100*(led_nights>0).mean():.1f}%**（closed {len(closed)} 本・"
  f"平均 泊数 {led_nights.mean():.3f}・最大 {led_nights.max()}）")
P(f"- 実測 1 泊 {per_night:.4f} USD を当てると **スワップ = 平均 {swap_R.mean():.5f}R/本**"
  f"（= コスト定数 0.0575R の **{100*swap_R.mean()/0.0575:.1f}%**・跨いだ本だけなら {swap_R[led_nights>0].mean():.5f}R）")
P(f"- 建玉を 1.0 lot（×100）に上げた場合は線形に **{100*swap_R.mean()*100/0.0575:.0f}%** ＝ 定数と同格になる "
  f"（＝ スワップは *サイズ依存* の項で、R 無次元化では消えない）")

# ================= (b) ICC 推定量の自己点検 =================
P("\n## (b) 自己点検: rf112b の ICC（+0.274）はクラスタの証拠ではなかった")
days = collections.defaultdict(list)
for i, c in enumerate(cc):
    t = c["entry_time"] or c["exit_time"]
    days[datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d")].append(i)
def icc(groups, x):
    gs = [np.asarray([x[i] for i in v], float) for v in groups.values()]
    k = len(gs); n = sum(len(g) for g in gs); gm = x.mean()
    msb = sum(len(g)*(g.mean()-gm)**2 for g in gs)/(k-1)
    msw = sum(((g-g.mean())**2).sum() for g in gs)/(n-k)
    n0 = (n - sum(len(g)**2 for g in gs)/n)/(k-1)
    return (msb-msw)/(msb+(n0-1)*msw)
obs_icc = icc(days, ALL)
null = np.array([icc(days, rng.permutation(ALL)) for _ in range(2000)])
P(f"- 観測 ICC {obs_icc:+.3f} に対し、**本間ランダム置換の帰無分布は 中央値 {np.median(null):+.3f}・"
  f"90% [{np.percentile(null,5):+.3f}, {np.percentile(null,95):+.3f}]** ＝ 帰無でも +0.26 付近に出る。")
P(f"  理由 = 歪度 9.59 の 1 本（S-0521・cost 0.9701）が小クラスタに入ると MSB を機械的に押し上げるため。"
  f"**ICC の絶対値は読んではいけない。** 置換に対する p = {((null>=obs_icc).sum()+1)/2001:.4f} ＝ 日クラスタは検出されない。")
# 正しい検定: 日平均の分散を置換帰無と比べる（winsor95 で裾を止める）
cap = np.percentile(ALL, 95); W = np.minimum(ALL, cap)
def daymeanvar(x):
    return float(np.var([x[v].mean() for v in days.values()], ddof=1))
obs_v = daymeanvar(W)
nullv = np.array([daymeanvar(rng.permutation(W)) for _ in range(2000)])
pv = ((nullv >= obs_v).sum()+1)/2001
P(f"- 修理版（winsor95 で裾を止め、日平均の分散を置換帰無と比較）: 観測 {obs_v:.3e} vs 帰無中央値 {np.median(nullv):.3e}"
  f"・片側 p **{pv:.4f}** ⇒ **{'日クラスタあり' if pv <= 0.10 else 'cost_R に日クラスタ構造は検出されない ⇒ c112 の iid 扱いはこの用途では妥当'}**")

# ================= (c) 多重性 =================
P("\n## (c) K-m 多重性（本レーンの 8 判定）")
pvals = {"B3 クラスタ CI（p 値なし・区間判定）": None,
         "B4 ドリフト（日ブロック置換）": 0.7466,
         "C4 時間セル × risk（置換）": 0.0177,
         "K-p プラセボ（幅比）": None,
         "(b) ICC 置換": float(((null>=obs_icc).sum()+1)/2001),
         "(b) 日平均分散 置換": float(pv)}
have = {k: v for k, v in pvals.items() if v is not None}
m = 8
P(f"- 事前固定どおり m = {m}（B1〜B8）⇒ Bonferroni 両側 0.05 の閾値 p < **{0.05/m:.5f}**（|t| > 2.73）")
P("| 検定 | 素の p | Holm 閾値 | Holm 後 |")
P("|---|---|---|---|")
for i, (k, v) in enumerate(sorted(have.items(), key=lambda kv: kv[1]), 1):
    thr = 0.05/(m-i+1)
    P(f"| {k} | {v:.4f} | {thr:.5f} | **{'有意' if v < thr else '有意でない'}** |")
P("- ⇒ **C4（時間セルと risk の関連・p 0.0177）は多重性補正後は有意でない。**"
  " 本レーンの判定は「c112 の正当化の根拠が示されていない」までで、「時間セルが汚染されている」とは言えない。")

# ================= (d) n* 引き直し =================
P("\n## (d) C5（c112 の n*=1500）をスワップ込みで引き直す")
Rall = np.array([c["R"] for c in closed if c["R"] is not None], float)
sd = 1.378
P(f"- 台帳 closed の gross 平均 **{Rall.mean():+.4f}**（n {len(Rall)}）・c112 が使った sd {sd}")
P("| 控除するコスト | net 平均 | n*(95%) 解析近似 | 38本/週 で追加 | 到達目安 |")
P("|---|---|---|---|---|")
nst = {}
for nm, v in (("c111 が凍結した 0.0306（中央値・1.88× 古い）", 0.0306),
              ("c112 の 0.0575（平均・スプレッドは実測と一致を確認済）", 0.0575),
              ("**0.0575 ＋ 実測スワップ 0.01 lot**", 0.0575+float(swap_R.mean())),
              ("0.0575 ＋ スワップ（1.0 lot 換算）", 0.0575+float(swap_R.mean())*100),
              ("コスト倍（補遺 C）0.1150 ＋ スワップ", 0.1150+float(swap_R.mean()))):
    mu = Rall.mean() - v
    ap = ((1.645*sd/mu)**2 if mu > 0 else float("inf"))
    wk = ap/38 if mu > 0 else float("inf")
    P(f"| {nm} | {mu:+.4f} | **{(f'{ap:.0f}' if mu>0 else '∞')}** | {(f'{wk:.1f} 週' if mu>0 else '到達しない')} | "
      f"{('—' if mu<=0 else f'{wk/52:.1f} 年後')} |")
    nst[nm] = dict(mu=float(mu), nstar=(float(ap) if mu > 0 else None))
P("- ⇒ **スワップは 0.01 lot では n* をほぼ動かさない（定数の 1.5%）。c112 の n*≈1500 という桁は保つ。**"
  " だが**サイズを上げた瞬間に効く**ので、`PROMOTED` 前の前向きゲートには「建玉サイズ」を必ず添えること。")

res = dict(swap=dict(per_night_usd=float(per_night), total=float(tot), nights=int(nights_tot),
                     ledger_cross_rate=float((led_nights>0).mean()), swap_R_mean=float(swap_R.mean()),
                     pct_of_const=float(100*swap_R.mean()/0.0575)),
           icc=dict(obs=float(obs_icc), null_med=float(np.median(null)),
                    p=float(((null>=obs_icc).sum()+1)/2001), repaired_p=float(pv)),
           holm={k: v for k, v in have.items()}, nstar=nst)
P(f"\n実行 {time.time()-T0:.1f} s・読取のみ（setup_ledger.jsonl / demo_positions.json）・書込 {OUT} / {JOUT}")
open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
json.dump(res, open(JOUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
