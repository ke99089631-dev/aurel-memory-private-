# -*- coding: utf-8 -*-
"""
[rf111 反証レーン] 2026-12-15 — K1/K1b/K2/K3/K6
標的 = cycle111 §1-4 / §3 H111' / §9「格上げ（新規・最重要）」= 「スワップ 0.0318 R/本 ＝ 実測コスト 0.0306 R/本と同格・
しかも勝ち本に偏る」。
K1  次元: c111d L71-72 は sw_usd(USD/lot) を risk=abs(entry-sl)(USD/oz) で割った。金 1 lot = 100 oz が抜けている疑い。
K1b 必要年率の逆算（「中庸な仮定」と呼べるか）。
K2  「勝ち本に偏る」の hold 一致プラセボ。
K3  平均 vs 中央値のすり替え。
K6  サバイバーシップ（未決済の建玉の落ち方）。
台帳 1 本の読みのみ・MT5 非接続・発注ゼロ・新規 scan ゼロ。事前固定 = data/rf111_prereg.md
出力: data/rf111a_swap_units_result.md / .json
"""
import os, json, time, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); LIVE = os.path.dirname(ROOT)
DATA = os.path.join(ROOT, "data"); LEDGER = os.path.join(LIVE, "setup_ledger.jsonl")
OUT = os.path.join(DATA, "rf111a_swap_units_result.md")
t0 = time.time(); L = []
def say(s=""): print(s, flush=True); L.append(s)

CONTRACT = 100.0          # XAUUSD 標準 1 lot = 100 oz（仮定・明示）
COST_C4  = 0.0306         # cycle4/c25 実測コスト「中央値」R/本（c111d が比較に使った値）

say(f"# [rf111a] c111 §1-4「スワップ ＝ 第 2 のコスト項」を壊す — {time.strftime('%Y-%m-%d %H:%M')}")
say(f"- 事前固定 `data/rf111_prereg.md` K1/K1b/K2/K3/K6・契約サイズ仮定 **{CONTRACT:.0f} oz/lot**")

# ---------- 台帳復元（c111d から逐語・ただし K6 のため未決済も数える） ----------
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

def pick(st, ra, key):
    for src in (ra, st):
        if isinstance(src, dict) and src.get(key) is not None: return src[key]
    return None

A = []; OPEN = []
for sid in order:
    st = state[sid]; ra = st.get("reaccel")
    if not isinstance(ra, dict): continue
    closed = ra.get("status") == "closed" and ra.get("R") is not None and ra.get("exit_time")
    if not closed:
        if ra.get("entry_time"):                        # 建玉はしたが未決済（R は読まない）
            OPEN.append(dict(t=int(ra["entry_time"]), status=ra.get("status"), hold=ra.get("hold_bars")))
        continue
    e, sl = float(ra["entry"]), float(ra["sl"]); risk = abs(e - sl)
    if risk <= 0: continue
    A.append(dict(t=int(ra["entry_time"]), te=int(ra["exit_time"]), R=float(ra["R"]), risk=risk, entry=e,
                  hold=ra.get("hold_bars"), side=st.get("side"), xr=str(ra.get("exit_reason") or ""),
                  spread=pick(st, ra, "spread_pt"), slip=pick(st, ra, "slip_pt"), slslip=pick(st, ra, "sl_slip_pt")))
A.sort(key=lambda d: d["t"])
n = len(A)
R   = np.array([d["R"] for d in A]); RK = np.array([d["risk"] for d in A])
HOLD= np.array([(d["hold"] if d["hold"] is not None else -1) for d in A], float)
say(f"- 復元: closed n={n}（c111d の 540 と一致: {'YES' if n==540 else 'NO'}）・risk 中央値 {np.median(RK):.2f} **USD/oz（価格距離）**")

# ---------- 跨ぎ回数（c111d から逐語） ----------
def crossings(roll_h):
    out = []
    for d in A:
        t0_ = dt.datetime.fromtimestamp(d["t"], dt.timezone.utc); t1_ = dt.datetime.fromtimestamp(d["te"], dt.timezone.utc)
        c = 0; cur = t0_.replace(hour=roll_h, minute=0, second=0, microsecond=0)
        if cur <= t0_: cur += dt.timedelta(days=1)
        while cur <= t1_:
            c += 1; cur += dt.timedelta(days=1)
        out.append(c)
    return np.array(out, float)
CR = {h: crossings(h) for h in (21, 22)}
say(f"- 跨ぎ再現: roll21 本 {int((CR[21]>0).sum())}/{n}・泊 {int(CR[21].sum())}（c111d: 51 / 71）")

res = {"n": n, "contract": CONTRACT, "risk_med_price": float(np.median(RK))}

# ================= K1: 次元 =================
say("\n## K1 — 次元（c111d は USD/lot を USD/oz で割った）")
say("`R` は無次元: `R = (価格差 USD/oz)/(risk USD/oz)`。したがって金額のコストを R にするには **金額 / (risk を金額にしたもの)**。")
say(f"risk_money = lots × contract × risk_price ⇒ `swap_R/泊 = sw_usd×lots /(lots×contract×risk_price) = sw_usd/(contract×risk_price)`"
    f" ⇒ **lots は約分され不要**（c111d が lot を仮定した事自体は無害だが、分母に contract={CONTRACT:.0f} が無いのが誤り）。")
say(f"\n| sw USD/lot/泊 | c111d（= sw×泊/n / risk_med） | **正（本ごと risk・contract込み）** | 比 | 0.0306 R/本 との比 |")
say("|---|---|---|---|---|")
k1 = {}
for sw in (0.5, 2.0, 5.0):
    wrong = CR[21].sum() * sw / n / np.median(RK)                 # c111d の式を逐語で再現
    per   = sw * CR[21] / (CONTRACT * RK)                         # 正: 本ごと
    right = per.mean()
    say(f"| {sw:.1f} | {wrong:.5f} R/本 | **{right:.6f} R/本** | **{wrong/right:.1f}×** | {right/COST_C4*100:.2f}% |")
    k1[f"sw{sw}"] = dict(c111d=float(wrong), correct=float(right), ratio=float(wrong/right), pct_of_cost=float(right/COST_C4*100))
say(f"\n**誤差倍率 = {k1['sw2.0']['ratio']:.1f}× ≈ contract {CONTRACT:.0f}**（本ごと risk 使用による微差のみ）。")
say(f"c111 の中庸仮定 2 USD/lot/泊 の正値 = **{k1['sw2.0']['correct']:.6f} R/本 = 実測コスト 0.0306 R/本の {k1['sw2.0']['pct_of_cost']:.2f}%**"
    f" ⇒ 事前固定の基準「1/10 未満なら BROKEN」に対し **{'BROKEN' if k1['sw2.0']['pct_of_cost'] < 10 else ('弱化' if k1['sw2.0']['pct_of_cost'] < 50 else 'SURVIVED')}**")
# 跨いだ本だけに効く見方（c111 の「効くのは跨いだ本だけ」の正しい版）
m = CR[21] > 0
per2 = 2.0 * CR[21] / (CONTRACT * RK)
say(f"- 跨いだ 51 本に限った負担（2 USD 仮定）= 平均 **{per2[m].mean():.5f} R/本**・最大 {per2.max():.5f} R/本"
    f"（最大の本でも実測コストの {per2.max()/COST_C4*100:.1f}%）")
res["K1"] = k1; res["K1_crossed_only_mean_R_sw2"] = float(per2[m].mean()); res["K1_max_R_sw2"] = float(per2.max())

# ================= K1b: 必要年率 =================
say("\n## K1b — 「0.0306 R/本と同格」に必要なスワップの逆算")
nights_per_trade = CR[21].sum() / n
sw_need = COST_C4 * CONTRACT * np.median(RK) / nights_per_trade     # USD/lot/泊
price_med = float(np.median([d["entry"] for d in A]))
notional = price_med * CONTRACT
ann = sw_need * 360.0 / notional * 100.0
say(f"- 1 本あたり平均 {nights_per_trade:.4f} 泊・risk 中央値 {np.median(RK):.2f} USD/oz ⇒ risk_money/lot = {CONTRACT*np.median(RK):.0f} USD")
say(f"- 必要 sw = **{sw_need:.1f} USD/lot/泊**。建玉 notional = {price_med:.0f}×{CONTRACT:.0f} = **{notional:,.0f} USD** ⇒ **年率 {ann:.1f}%**")
say(f"- 参考: 同じ式で c111 の仮定幅 0.5〜5 USD は年率 {0.5*360/notional*100:.3f}%〜{5*360/notional*100:.3f}% ＝ "
    f"**実際の金の調達コスト（USD 金利 ≈ 4〜5%/年 ⇒ 1 lot あたり概ね 40〜55 USD/泊 相当）より 1〜2 桁小さい**"
    f" ⇒ c111 の「中庸な仮定」は**下に外れている**（K1 と逆向きの誤り）。")
say(f"- ★ 両方を直すと: sw = 50 USD/lot/泊（年率 {50*360/notional*100:.1f}%・USD 金利相当）なら "
    f"**{(50.0*CR[21]/(CONTRACT*RK)).mean():.5f} R/本 = 実測コストの {(50.0*CR[21]/(CONTRACT*RK)).mean()/COST_C4*100:.1f}%**")
say(f"- 判定基準（必要年率 > 10%/年 なら BROKEN）⇒ **{'BROKEN' if ann > 10 else 'SURVIVED'}**")
res["K1b"] = dict(nights_per_trade=float(nights_per_trade), sw_need_usd=float(sw_need), notional=float(notional),
                  ann_pct=float(ann), at_50usd=float((50.0*CR[21]/(CONTRACT*RK)).mean()),
                  at_50usd_pct_of_cost=float((50.0*CR[21]/(CONTRACT*RK)).mean()/COST_C4*100))

# ================= K2: hold 一致プラセボ =================
say("\n## K2 — 「スワップは勝ち本に偏る」の hold 一致プラセボ")
cr_idx = np.where(m)[0]; nc_idx = np.where(~m)[0]
hc = HOLD[cr_idx]; hn = HOLD[nc_idx]
say(f"- 跨ぎ n{len(cr_idx)} 平均R **{R[cr_idx].mean():+.3f}**（c111: +0.514）・非跨ぎ n{len(nc_idx)} 平均R {R[nc_idx].mean():+.3f}・全体 {R.mean():+.3f}")
say(f"- hold（本）: 跨ぎ p25/50/75/max = {np.quantile(hc,.25):.0f}/{np.quantile(hc,.5):.0f}/{np.quantile(hc,.75):.0f}/{hc.max():.0f}"
    f"・非跨ぎ = {np.quantile(hn,.25):.0f}/{np.quantile(hn,.5):.0f}/{np.quantile(hn,.75):.0f}/{hn.max():.0f}")
# 共通サポート（跨ぎ hold の最小以上の非跨ぎ本）
lo = hc.min(); sub = nc_idx[hn >= lo]
say(f"- 共通サポート（hold ≥ {lo:.0f}）の非跨ぎ n{len(sub)} 平均R **{R[sub].mean():+.3f}**")
# 復元抽出で hold 分位に一致させる（最近傍 hold・B seed）
rng_master = np.random.default_rng(20261215)
boot = []
pool_h = HOLD[nc_idx]
for b in range(4000):
    rng = np.random.default_rng(int(rng_master.integers(1 << 62)))
    pickix = []
    for h in hc:
        d = np.abs(pool_h - h); w = np.where(d <= max(2.0, 0.15 * h))[0]
        if len(w) == 0: w = np.argsort(d)[:5]
        pickix.append(nc_idx[rng.choice(w)])
    boot.append(R[np.array(pickix)].mean())
boot = np.array(boot)
ci = (np.percentile(boot, 2.5), np.percentile(boot, 97.5))
inside = ci[0] <= R[cr_idx].mean() <= ci[1]
say(f"- **hold 一致対照（非跨ぎから最近傍 hold で復元抽出・B4000）平均R = {boot.mean():+.3f}・95% 区間 [{ci[0]:+.3f}, {ci[1]:+.3f}]**")
say(f"- 跨ぎの実測 {R[cr_idx].mean():+.3f} はこの区間に **{'入る ⇒ 「勝ち本に偏る」は hold の情報しか持たない = BROKEN' if inside else '入らない ⇒ hold 以外の情報あり = SURVIVED'}**")
# hold 階級別の単調性（跨ぎは hold の関数であることの直接提示）
say("\n| hold 帯 | n | 平均R | うち跨ぎ本 |")
say("|---|---|---|---|")
edges = [0, 3, 8, 19, 50, 10**9]
for a_, b_ in zip(edges[:-1], edges[1:]):
    s = (HOLD >= a_) & (HOLD < b_)
    if s.sum() == 0: continue
    say(f"| {a_}–{b_ if b_<10**8 else '∞'} | {int(s.sum())} | {R[s].mean():+.3f} | {int((s & m).sum())} |")
res["K2"] = dict(crossed_meanR=float(R[cr_idx].mean()), noncrossed_meanR=float(R[nc_idx].mean()),
                 matched_meanR=float(boot.mean()), ci=[float(ci[0]), float(ci[1])], inside=bool(inside),
                 common_support_n=int(len(sub)), common_support_meanR=float(R[sub].mean()))

# ================= K3: 平均 vs 中央値 =================
say("\n## K3 — 比較の土台（0.0318=平均 vs 0.0306=中央値）")
cst = []
for d in A:
    sp = d["spread"]; sl_ = d["slip"]; ss = d["slslip"]
    if sp is None: continue
    c = float(sp) + abs(float(sl_ or 0.0)) + (abs(float(ss or 0.0)) if "SL" in d["xr"].upper() else 0.0)
    cst.append(c / d["risk"])
cst = np.array(cst)
if len(cst):
    say(f"- 本ごと `cost_R = (spread_pt+|slip|+sl_slip·1{{SL}})/risk` n={len(cst)}: **中央値 {np.median(cst):.4f}R・平均 {cst.mean():.4f}R**"
        f"・p90 {np.percentile(cst,90):.4f}R（平均/中央値 = {cst.mean()/np.median(cst):.2f}×）")
    say(f"- ⇒ c111d は**平均で算出したスワップ**を**中央値のコスト**と並べた。同じ統計量に揃えると比較対象は "
        f"**{cst.mean():.4f}R（平均）** ＝ スワップ側がさらに不利。")
    res["K3"] = dict(n=int(len(cst)), med=float(np.median(cst)), mean=float(cst.mean()),
                     p90=float(np.percentile(cst, 90)), ratio=float(cst.mean()/np.median(cst)))
else:
    say("- コスト列が台帳に無く復元不能（K3 は測定不能）"); res["K3"] = None

# ================= K6: サバイバーシップ =================
say("\n## K6 — サバイバーシップ（未決済はどう落ちているか・R は読まない）")
now = max(d["te"] for d in A)
say(f"- 最終状態で reaccel が closed でない（= 540 に入っていない）本: **n={len(OPEN)}**")
if OPEN:
    st_c = {}
    for o in OPEN: st_c[str(o["status"])] = st_c.get(str(o["status"]), 0) + 1
    el = np.array([(now - o["t"]) / 300.0 for o in OPEN], float)   # M5 本換算の経過
    say(f"  status 内訳 {st_c}・経過（M5 本換算）中央値 {np.median(el):.0f}・max {el.max():.0f}")
    say(f"  closed 本の hold p75 = {np.quantile(HOLD,.75):.0f} ⇒ 未決済の経過中央値がこれを "
        f"**{'超える（上方バイアスの経路あり）' if np.median(el) > np.quantile(HOLD,.75) else '超えない'}**")
    res["K6"] = dict(n_open=len(OPEN), status=st_c, elapsed_med_bars=float(np.median(el)),
                     closed_hold_p75=float(np.quantile(HOLD, .75)))
else:
    say("  ⇒ 未決済ゼロ。この軸ではバイアス経路なし（ただし『最後の数日の本が未成熟』の軸は別）。")
    res["K6"] = dict(n_open=0)
# 末尾切り落とし感度（直近 N 日を落としても跨ぎ率と +0.514 が動くか）
say("\n| 末尾を落とす日数 | n | 全体平均R | 跨ぎ n | 跨ぎ平均R |")
say("|---|---|---|---|---|")
tm = np.array([d["t"] for d in A], float)
for dd in (0, 3, 7, 14):
    cut = now - dd * 86400
    s = tm <= cut
    mm = m & s
    say(f"| {dd} | {int(s.sum())} | {R[s].mean():+.4f} | {int(mm.sum())} | {R[mm].mean():+.3f} |")

say(f"\n- 実行 {time.time()-t0:.1f} s・台帳 1 本の読みのみ・MT5 非接続・発注ゼロ・新規 scan ゼロ・外部通信なし")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(res, open(os.path.join(DATA, "rf111a_swap_units.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
