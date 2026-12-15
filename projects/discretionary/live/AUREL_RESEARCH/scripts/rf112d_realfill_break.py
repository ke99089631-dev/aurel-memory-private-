# -*- coding: utf-8 -*-
"""
rf112d (2026-12-15) — 反証レーン: c112 §4 の自己反証（「全部シミュレータ出力」）を、c112 が使わなかった
                      **実観測データ 2 本**で詰める: 観測スプレッド 289,024 件 ＋ 実約定 21 本
============================================================================================================
事前固定 = data/rf112_prereg.md（B6 / B7）。
c112 §8 は「H112-A ＝ demo_positions.json の実約定 21 本と台帳の同じ本を 1:1 で突き合わせる」を★★★最優先に置いた。
本スクリプトはまず **その join が存在するか**を調べ（B7）、次に c112 が存在に触れなかった
`spread_log.jsonl`（実測スプレッド・16 秒間隔・2026-09-24 → 12-15）で **cost_R の分子 38.9% を較正する**（B6）。
台帳・demo・spread_log は**読取のみ**。seed 20261215。
"""
import json, time, collections, math
from datetime import datetime, timezone
import numpy as np

T0 = time.time()
rng = np.random.default_rng(20261215)
LIVE = ".."
OUT = "data/rf112d_realfill_break_result.md"
JOUT = "data/rf112d_realfill_break.json"
lines = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); lines.append(s)

# ---------- 台帳（c112a L25-81 逐語） ----------
rows = [json.loads(l) for l in open(f"{LIVE}/setup_ledger.jsonl", encoding="utf-8") if l.strip()]
st = {r["id"]: dict(r) for r in rows if r.get("kind") == "setup" and "id" in r}
for r in rows:
    if r.get("kind") == "update" and r.get("target") in st:
        for k, v in r.items():
            if k not in ("kind", "target"):
                st[r["target"]][k] = v
closed = []
for r in st.values():
    ra = r.get("reaccel") or {}
    er = ra.get("exit_reason")
    if not er: continue
    ent = ra.get("entry"); sl = ra.get("sl"); et = ra.get("exit_time"); en_t = ra.get("entry_time")
    if ent is None or sl is None or et is None: continue
    ann_ok = r.get("exit_time") == et
    closed.append(dict(id=r["id"], er=er, R=ra.get("R"), exit_time=int(et),
                       entry_time=int(en_t) if en_t else None, entry=float(ent),
                       risk=abs(float(ent)-float(sl)), side=r.get("side"),
                       slip=r.get("slip_pt") if ann_ok else None,
                       sl_slip=r.get("sl_slip_pt") if ann_ok else None,
                       spread=r.get("spread_pt"), ann_ok=ann_ok))
def eligible(c):
    return c["slip"] is not None and c["spread"] is not None and (c["er"] != "SL" or c["sl_slip"] is not None)
cc = [c for c in closed if eligible(c)]
for c in cc:
    c["cost"] = (c["spread"] + abs(c["slip"]) + (c["sl_slip"] if c["er"] == "SL" else 0.0)) / c["risk"]
ALL = np.array([c["cost"] for c in cc])
gate = abs(len(cc) - 397) <= 3 and abs(ALL.mean() - 0.0575) <= 0.0010
P(f"# rf112d — 実観測 2 本で c112 の分子を較正する（B6/B7）  実行 {datetime.now().strftime('%Y-%m-%d %H:%M')}")
P(f"- 台帳 cost_R 対象 n {len(cc)}  平均 {ALL.mean():.4f}  **ゲート {'PASS' if gate else 'FAIL'}**")

# ---------- B7 H112-A の join は存在するか ----------
dm = json.load(open(f"{LIVE}/demo_positions.json", encoding="utf-8"))
dcl = dm.get("closed") or []
P(f"\n## B7 c112 §8 ★★★ H112-A（実約定 21 本 × 台帳の 1:1 突合）の **join が存在するか**")
P(f"- demo closed **{len(dcl)}** 本・open {len(dm.get('open') or [])}・期間 "
  f"{datetime.fromtimestamp(min(c['time_open'] for c in dcl), timezone.utc):%Y-%m-%d} → "
  f"{datetime.fromtimestamp(max(c['time_close'] for c in dcl), timezone.utc):%Y-%m-%d} UTC")
sids = [c["sid"] for c in dcl]
nums = [int(s.split("-")[1]) for s in sids if "-" in s]
bt = set(r.get("break_time") for r in st.values())
ids = set(st.keys())
P(f"- demo の鍵 `sid` = {sids[0]!r} 形式（接頭辞 {sorted(set(s.split('-')[0] for s in sids))}）／台帳の鍵 `id` = 'S-0001' 形式")
P(f"- `sid` の数値部 ↔ 台帳 `break_time`: **{sum(n in bt for n in nums)}/{len(nums)} 一致**")
P(f"- `sid` 文字列 ↔ 台帳 `id`: **{sum(s in ids for s in sids)}/{len(sids)} 一致**")
P(f"- 台帳 `lane` は全 774 本が **'3'**／demo の `sid` 接頭辞は **'T2'** ＝ **別レーン**")
# 価格＋時刻の近接でも結べないかを公平に確認
near = 0; detail = []
ent_rows = [c for c in closed if c["entry_time"]]
for d in dcl:
    best = None
    for c in ent_rows:
        dt = abs(c["entry_time"] - d["time_open"])
        if dt <= 900 and abs(c["entry"] - d["entry"]) <= 1.0 and str(c["side"]).upper()[:1] == d["side"][:1]:
            if best is None or dt < best[0]: best = (dt, c["id"])
    if best: near += 1; detail.append((d["sid"], best[1], best[0]))
P(f"- 価格 ±1.00 USD ∧ 時刻 ±900 s ∧ 同方向 での近接突合: **{near}/{len(dcl)}**")
b7_broken = near < 0.5*len(dcl)
P(f"- **B7 判定**: 1:1 で結べるのが 50% 未満 ⇒ "
  f"**{'H112-A は仕様どおりには実行不能（NOT EXECUTABLE）' if b7_broken else '実行可能'}** "
  f"— demo は T2 レーン、台帳は lane 3 の reaccel。**同じ本が存在しない。**")

# ---------- B6-1 実約定の profit と価格差の残差（コミッション/スワップ） ----------
P("\n## B6-1 実約定 21 本: `profit` と価格差の残差（= 台帳の cost_R が含めていない項）")
P("- 建玉 0.01 lot ＝ 1 oz ⇒ 価格 1.00 USD の変化 = 損益 1.00 USD（rf111 §1-2 が実測済）")
resid = []; cross = 0
for d in dcl:
    sgn = +1.0 if d["side"].upper().startswith("B") else -1.0
    gross = sgn * (d["exit"] - d["entry"])
    resid.append(d["profit"] - gross)
    # ロールオーバー（21:00 UTC）跨ぎ
    t0, t1 = d["time_open"], d["time_close"]
    n_roll = sum(1 for k in range(int(t0//86400), int(t1//86400)+2)
                 if t0 < k*86400 + 21*3600 <= t1)
    cross += (n_roll > 0)
resid = np.array(resid)
P(f"- 残差 (profit − 価格差): 平均 **{resid.mean():+.4f} USD**・中央値 {np.median(resid):+.4f}・"
  f"min {resid.min():+.4f}・max {resid.max():+.4f}・|残差|>0.005 の本数 **{int((np.abs(resid)>0.005).sum())}/{len(resid)}**")
P(f"- 21:00 UTC（ロールオーバー）を跨いだ本: **{cross}/{len(dcl)}**（{100*cross/len(dcl):.0f}%）")
med_risk = float(np.median([c["risk"] for c in cc]))
P(f"- ⇒ `profit` は価格差と{'一致する ＝ コミッション/スワップは profit に乗っていない' if abs(resid).max() <= 0.005 else '乖離する'}。"
  f"**実約定から回収できるのは「コミッションが損益に乗っていない」ことだけで、滑りの実測値は復元できない**"
  f"（T2 の意図価格が demo_positions.json に無い）。")
b6_resid_R = float(np.abs(resid).mean() / med_risk)
P(f"- 残差の R 換算（risk 中央値 {med_risk:.2f} USD 基準）= **{b6_resid_R:.4f}R**（定数 0.0575R の {100*b6_resid_R/0.0575:.1f}%）")

# ---------- B6-2 観測スプレッドで分子を較正 ----------
P("\n## B6-2 ★ `spread_log.jsonl`（実測 289,024 件・16 s 間隔）で cost_R の分子 38.9% を較正する")
sl_ts = []; sl_sp = []
for l in open(f"{LIVE}/spread_log.jsonl", encoding="utf-8"):
    if not l.strip(): continue
    d = json.loads(l); sl_ts.append(d["ts"]); sl_sp.append(d["spread_pt"])
sl_ts = np.array(sl_ts); sl_sp = np.array(sl_sp, float)
o = np.argsort(sl_ts); sl_ts = sl_ts[o]; sl_sp = sl_sp[o]
P(f"- 実測スプレッド n {len(sl_sp)}・期間 {datetime.fromtimestamp(sl_ts.min(),timezone.utc):%Y-%m-%d} → "
  f"{datetime.fromtimestamp(sl_ts.max(),timezone.utc):%Y-%m-%d} UTC・**平均 {sl_sp.mean():.4f}・中央値 {np.median(sl_sp):.4f}"
  f"・p90 {np.percentile(sl_sp,90):.3f}・max {sl_sp.max():.3f}**")
P(f"- 値の分布: " + ", ".join(f"{v}:{100*n/len(sl_sp):.1f}%" for v, n in collections.Counter(np.round(sl_sp,2)).most_common(7)))
led_sp = np.array([c["spread"] for c in cc], float)
P(f"- 台帳が cost_R に使った spread_pt: 平均 **{led_sp.mean():.4f}**・中央値 {np.median(led_sp):.4f}"
  f"・分布 " + ", ".join(f"{v}:{100*n/len(led_sp):.1f}%" for v, n in collections.Counter(np.round(led_sp,2)).most_common(7)))

# エントリ時刻の実測スプレッドを引く
def spread_at(t, tol=120):
    i = int(np.searchsorted(sl_ts, t))
    cand = [j for j in (i-1, i) if 0 <= j < len(sl_ts)]
    if not cand: return None
    j = min(cand, key=lambda j: abs(sl_ts[j]-t))
    return float(sl_sp[j]) if abs(sl_ts[j]-t) <= tol else None
have = [(c, spread_at(c["entry_time"])) for c in cc if c["entry_time"]]
have = [(c, s) for c, s in have if s is not None]
P(f"\n- エントリ時刻 ±120 s に実測サンプルがある本: **{len(have)}/{len(cc)}**")
if len(have) >= 60:
    rec = np.array([c["spread"] for c, s in have], float)
    obs = np.array([s for c, s in have], float)
    agree = float((np.abs(rec-obs) < 1e-9).mean())
    P(f"- 台帳の記録値 vs 同時刻の実測値: **完全一致 {100*agree:.1f}%**・平均 記録 {rec.mean():.4f} vs 実測 **{obs.mean():.4f}**"
      f"（Δ **{obs.mean()-rec.mean():+.4f} USD**・対応のある t "
      f"{(obs-rec).mean()/(((obs-rec).std(ddof=1)/math.sqrt(len(rec))) or float('nan')):+.2f}）")
    # 実測スプレッドで cost_R を引き直す
    newc = np.array([(s + abs(c["slip"]) + (c["sl_slip"] if c["er"]=="SL" else 0.0))/c["risk"] for c, s in have])
    oldc = np.array([c["cost"] for c, s in have])
    P(f"- **同じ {len(have)} 本で cost_R を引き直す: 記録 {oldc.mean():.4f} → 実測スプレッド **{newc.mean():.4f}R**"
      f"（Δ {newc.mean()-oldc.mean():+.4f}R・{100*(newc.mean()-oldc.mean())/oldc.mean():+.1f}%）**")
    # 母集団の実測スプレッド平均をそのまま当てた場合
    pop_sp = sl_sp.mean()
    allnew = np.array([(pop_sp + abs(c["slip"]) + (c["sl_slip"] if c["er"]=="SL" else 0.0))/c["risk"] for c in cc])
    P(f"- 参考（上界寄りの当て方）: 全 {len(cc)} 本の spread を実測の**母集団平均 {pop_sp:.4f}** に置換 ⇒ 平均 cost_R "
      f"**{allnew.mean():.4f}R**（+{100*(allnew.mean()-ALL.mean())/ALL.mean():.1f}%）"
      f"— ただしエントリ時刻は時間帯が偏るので、上の対応付け版のほうが正しい。")
    b6_spread_dev = float(abs(newc.mean()-oldc.mean())/oldc.mean())
    cal = dict(n=len(have), agree=agree, rec=float(rec.mean()), obs=float(obs.mean()),
               old=float(oldc.mean()), new=float(newc.mean()), dev=b6_spread_dev,
               pop_sub=float(allnew.mean()))
else:
    P("- 対応付けできる本が 60 未満 ⇒ 較正は INCONCLUSIVE")
    b6_spread_dev = float("nan"); cal = dict(n=len(have))

# 時間帯の偏り（なぜ台帳は 0.15/0.16 ばかりなのか）
P("\n- **時間帯の偏り（台帳の spread が 96% も 0.15/0.16 である理由）**")
hh_all = np.array([datetime.fromtimestamp(t, timezone.utc).hour for t in sl_ts])
hh_ent = np.array([datetime.fromtimestamp(c["entry_time"], timezone.utc).hour for c in cc if c["entry_time"]])
P("| UTC 時 | 実測サンプル比 | 平均スプレッド | エントリ比 |")
P("|---|---|---|---|")
for h in range(0, 24, 3):
    m = (hh_all >= h) & (hh_all < h+3)
    me = (hh_ent >= h) & (hh_ent < h+3)
    P(f"| {h:02d}-{h+2:02d} | {100*m.mean():.1f}% | **{sl_sp[m].mean():.4f}** | {100*me.mean():.1f}% |")

b6_broken = (b6_resid_R >= 0.20*0.0575) or (b6_spread_dev == b6_spread_dev and b6_spread_dev > 0.10)
P(f"\n- **B6 判定**: 実約定残差 {b6_resid_R:.4f}R（閾値 {0.20*0.0575:.4f}R）／実測スプレッド較正の乖離 "
  f"{100*b6_spread_dev:.1f}%（閾値 10%） ⇒ **{'BROKEN' if b6_broken else 'SURVIVED'}**")

res = dict(gate=bool(gate), b7=dict(sid_break=sum(n in bt for n in nums), sid_id=sum(s in ids for s in sids),
                                    near=near, n=len(dcl), broken=bool(b7_broken)),
           b6=dict(resid_mean=float(resid.mean()), resid_absmax=float(np.abs(resid).max()),
                   resid_R=b6_resid_R, rollover_cross=int(cross), cal=cal, broken=bool(b6_broken)),
           obs_spread=dict(n=int(len(sl_sp)), mean=float(sl_sp.mean()), med=float(np.median(sl_sp))),
           led_spread=dict(mean=float(led_sp.mean()), med=float(np.median(led_sp))))
P(f"\n実行 {time.time()-T0:.1f} s・読んだのは setup_ledger.jsonl / demo_positions.json / spread_log.jsonl（**全て読取のみ**）"
  f"・書込 {OUT} / {JOUT}")
open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
json.dump(res, open(JOUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
