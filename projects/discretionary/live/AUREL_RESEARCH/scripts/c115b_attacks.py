# -*- coding: utf-8 -*-
"""
[cycle115b 同サイクル内の自己破壊] 2026-12-16
c115a の結論（P2 MISS ＝「金は閉場中、指数より静か」／P4 MISS だが XAU–US500 の閉場相関は符号が安定して負）を壊しに行く。
破壊基準 B1〜B5 は数字を 1 つも見る前にこのファイル冒頭に書いた（下記 GATE）。閾値は後から動かさない。
既存キャッシュのみ・新規 scan なし・MT5 非接続・外部通信なし・発注なし・R 不使用（補遺 D2）。
出力: data/c115b_attacks_result.md / .json
"""
import os, json, time, collections, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "c115b_attacks_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}

GATE = """
## 0. 破壊基準（数字を 1 つも見る前に固定）

- **B1（分母の人工物）**: ρ の分母 `σ²_1h` は、指数のほうが flat 足が多い（金 0.326 / 指数 0.45-0.46）ぶん小さく出る ⇒ 指数の ρ は自動的に大きくなる。
  分母を一切使わない `ρ* = Var(閉場リターン) / Var(同じ暦長・同資産の平日窓リターン)` で測り直す。
  **破壊条件: ρ* で「XAU < US500 かつ XAU < US100」が両窓で成り立たなければ、c115a の P2 MISS（＝金は閉場中に静か）は分母の人工物。**
- **B2（端点・(S3) の修復）**: c115a の (S3) が 3 セルで発火（指数 IS は run 版 P_o が月曜 06:00 UTC に流れた）。
  カレンダー固定版（`P_f` = 土曜 00:00 UTC 直前の足 / `P_o` = 日曜 23:00 UTC 以降の最初の足）で 6 セル全部を測り直す。
  **破壊条件: カレンダー版で順序（XAU 最小）が崩れたら、順序は端点検出の副産物。**
- **B3（活動率の整合）**: flat 足を落とした「実質 1 時間」で分母を作り直す（cycle101/102 の活動率 φ）。
  **破壊条件: φ 整合後に金と指数の ρ 比が 1.3× 未満に縮んだら、差は「配信の密度差」であって閉場の性質ではない。**
- **B4（P4 の残骸＝符号の安定性）**: c115a は |corr| では MISS だったが、XAU–US500 の閉場相関は IS −0.489 / OOS −0.257 と**符号が安定**、対照は −0.129 / +0.321 と**反転**した。
  年次相関で符号一致率を数える。**破壊条件: 閉場の符号一致率が対照以下なら、符号の安定性は偶然。**
- **B5（多重検定）**: 本サイクルで評価したセル数を全部数え、Holm/BH に相当する素朴な補正を明記する。**破壊条件なし（開示義務）。**
"""
say(f"# [cycle115b] c115a を壊しに行く — {time.strftime('%Y-%m-%d %H:%M')}")
say(GATE)

FILES = {"XAU": "XAU_m5_ohlc.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}
ASSETS = ["XAU", "US500", "US100"]
WIN = {"IS": (dt.datetime(2014,1,1,tzinfo=dt.timezone.utc).timestamp(),
              dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp()),
       "OOS": (dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp(),
               dt.datetime(2026,6,10,tzinfo=dt.timezone.utc).timestamp())}
D = {}
for a, f in FILES.items():
    z = np.load(os.path.join(MAC, f))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    wd = ((ts // 86400) + 3) % 7
    assert dt.datetime.fromtimestamp(int(ts[0]), dt.timezone.utc).weekday() == int(wd[0])
    D[a] = dict(ts=ts, cl=cl, wd=wd, n=len(ts),
                flat=float(np.mean(np.r_[False, np.diff(cl) == 0.0])))
say("- flat 足の割合: " + " / ".join(f"{a} {D[a]['flat']:.3f}" for a in ASSETS))

# ---------- 閉場リターン 2 定義 ----------
def closures(a):
    ts, cl, wd, n = D[a]["ts"], D[a]["cl"], D[a]["wd"], D[a]["n"]
    chg = np.flatnonzero(np.diff(cl) != 0.0)
    run_s = np.concatenate(([0], chg + 1)); run_e = np.concatenate((chg, [n - 1]))
    sat12 = np.flatnonzero((wd == 5) & (ts % 86400 == 12 * 3600))
    sid = np.searchsorted(run_s, sat12, side="right") - 1
    m = {}
    for s_, sat_ in zip(sid, sat12):
        m.setdefault(s_, ts[sat_] // 86400)
    ridx = np.unique(sid); ridx = ridx[run_e[ridx] + 1 < n]
    wid = np.array([m[r] for r in ridx], dtype=np.int64)
    i_f = run_s[ridx]; i_o = run_e[ridx] + 1
    # カレンダー版（B2）: P_f = 土曜 00:00 UTC 直前の足 / P_o = 日曜 23:00 UTC 以降の最初の足
    jf = np.searchsorted(ts, wid * 86400, side="left") - 1
    jo = np.minimum(np.searchsorted(ts, (wid + 1) * 86400 + 23 * 3600, side="left"), n - 1)
    return dict(wid=wid, ts_f=ts[i_f],
                r_run=np.log(cl[i_o] / cl[i_f]), H_run=(ts[i_o] - ts[i_f]) / 3600.0,
                r_cal=np.log(cl[jo] / cl[jf]), H_cal=(ts[jo] - ts[jf]) / 3600.0)
CL = {a: closures(a) for a in ASSETS}

def control(a, t0_, t1_, Lbars):
    ts, cl, wd, n = D[a]["ts"], D[a]["cl"], D[a]["wd"], D[a]["n"]
    cs = np.concatenate(([0], np.cumsum(wd >= 5)))
    i = np.arange(0, n - Lbars - 1)
    i = i[(ts[i] >= t0_) & (ts[i] < t1_) & (wd[i] <= 3)]
    i = i[(ts[i + Lbars] - ts[i] == Lbars * 300) & ((cs[i + Lbars] - cs[i]) == 0)]
    out = []; last = -10**9
    for k in i:
        if k >= last + Lbars:
            out.append(k); last = k
    idx = np.array(out, dtype=np.int64)
    return idx, np.log(cl[idx + Lbars] / cl[idx])

def sig2_1h(a, t0_, t1_, mode):
    """mode: 'raw' = 素の 12 足 / 'phi' = flat 足を落とした実質 12 足ぶん（活動率整合）"""
    ts, cl, wd, n = D[a]["ts"], D[a]["cl"], D[a]["wd"], D[a]["n"]
    cs = np.concatenate(([0], np.cumsum(wd >= 5)))
    i = np.arange(0, n - 12, 12)
    i = i[(ts[i] >= t0_) & (ts[i] < t1_)]
    i = i[(ts[i + 12] - ts[i] == 3600) & ((cs[i + 12] - cs[i]) == 0)]
    if mode == "raw":
        r = np.log(cl[i + 12] / cl[i]); return float(np.var(r, ddof=1)), len(r), 1.0
    # phi: 平日コアの 5 分リターンのうち非 flat の割合 φ を測り、
    # 「活動している 12 足ぶん」= per-active-bar 分散 × 12 で分母を作る
    m = (ts >= t0_) & (ts < t1_) & (wd <= 4)
    r5 = np.diff(np.log(cl))[m[1:]]
    act = r5[r5 != 0.0]
    phi = len(act) / max(1, len(r5))
    return float(np.var(act, ddof=1) * 12.0), len(act), phi

# ---------- B1 / B2 / B3 ----------
say("\n## B1・B2・B3 — ρ を 4 通りで測り直す（順序が保たれるか）")
say("| 資産 | 窓 | ρ(c115a: run端・raw分母) | **ρ\\*(分母なし)** = Var(閉場)/Var(同長平日) | ρ(カレンダー端・raw分母) | ρ(run端・φ整合分母) | n(閉場) | n(対照) |")
say("|---|---|---|---|---|---|---|---|")
TAB = {}
for a in ASSETS:
    c = CL[a]
    for w, (t0_, t1_) in WIN.items():
        sel = (c["ts_f"] >= t0_) & (c["ts_f"] < t1_)
        rr = c["r_run"][sel]; rc_ = c["r_cal"][sel]
        Hr = float(np.median(c["H_run"][sel])); Hc = float(np.median(c["H_cal"][sel]))
        Lb = int(round(Hr * 12))
        _, rctrl = control(a, t0_, t1_, Lb)
        s2r, nr, _ = sig2_1h(a, t0_, t1_, "raw")
        s2p, npn, phi = sig2_1h(a, t0_, t1_, "phi")
        rho_a = float(np.var(rr, ddof=1)) / (s2r * Hr)
        rho_star = float(np.var(rr, ddof=1)) / float(np.var(rctrl, ddof=1))
        rho_cal = float(np.var(rc_, ddof=1)) / (s2r * Hc)
        rho_phi = float(np.var(rr, ddof=1)) / (s2p * Hr)
        TAB[(a, w)] = dict(rho=rho_a, rho_star=rho_star, rho_cal=rho_cal, rho_phi=rho_phi,
                           phi=phi, n=int(sel.sum()), nctrl=len(rctrl), Lb=Lb,
                           rw=rr, rctrl=rctrl, H_cal=Hc)
        say(f"| {a} | {w} | {rho_a:.4f} | **{rho_star:.4f}** | {rho_cal:.4f} | {rho_phi:.4f} "
            f"(φ={phi:.3f}) | {int(sel.sum())} | {len(rctrl)} |")
R["tab"] = {f"{a}|{w}": {k: round(float(v), 5) for k, v in TAB[(a, w)].items()
                         if k not in ("rw", "rctrl")} for a in ASSETS for w in WIN}

say("\n### 順序の検査（c115a の P2 MISS ＝「金が最小」が各測り方で保たれるか）")
say("| 測り方 | IS 順序 | OOS 順序 | XAU が両窓で最小か | 金 vs 指数平均の比 IS/OOS |")
say("|---|---|---|---|---|")
verdict = {}
for key, lab in [("rho", "c115a（run端・raw）"), ("rho_star", "**ρ\\*（分母なし）**"),
                 ("rho_cal", "カレンダー端・raw"), ("rho_phi", "run端・φ整合")]:
    rows = {}
    for w in WIN:
        v = {a: TAB[(a, w)][key] for a in ASSETS}
        rows[w] = sorted(v, key=lambda a: v[a])
    minboth = all(rows[w][0] == "XAU" for w in WIN)
    rat = []
    for w in WIN:
        idx = np.mean([TAB[("US500", w)][key], TAB[("US100", w)][key]]) / TAB[("XAU", w)][key]
        rat.append(idx)
    verdict[key] = dict(minboth=bool(minboth), ratios=[round(float(x), 2) for x in rat])
    say(f"| {lab} | {' < '.join(rows['IS'])} | {' < '.join(rows['OOS'])} | "
        f"**{'YES' if minboth else 'NO'}** | {rat[0]:.2f}× / {rat[1]:.2f}× |")
R["order"] = verdict

b1 = verdict["rho_star"]["minboth"]
b3_ratio = verdict["rho_phi"]["ratios"]
say(f"\n- **B1 判定**: ρ*（分母を一切使わない）で金が両窓最小 = {'YES ⇒ B1 は外れ（c115a 強化）' if b1 else 'NO ⇒ **BROKEN**（差は分母の人工物）'}")
say(f"- **B2 判定**: カレンダー端で金が両窓最小 = {'YES ⇒ B2 は外れ' if verdict['rho_cal']['minboth'] else 'NO ⇒ **BROKEN**'}")
say(f"- **B3 判定**: φ 整合後の 金 vs 指数 比 = {b3_ratio[0]:.2f}× / {b3_ratio[1]:.2f}× "
    f"⇒ {'**BROKEN**（1.3× 未満に縮んだ）' if min(b3_ratio) < 1.3 else '1.3× 以上を保持 ⇒ B3 は外れ'}")

# ρ* のブートストラップ CI（資産差）
say("\n### ρ\\* の 90% ブートストラップ CI（B=2000・週末と対照を独立に再抽出）")
say("| 資産 | 窓 | ρ\\* | 90% CI |")
say("|---|---|---|---|")
rng = np.random.default_rng(1151)
CI = {}
for a in ASSETS:
    for w in WIN:
        rw = TAB[(a, w)]["rw"]; rc_ = TAB[(a, w)]["rctrl"]
        b = np.empty(2000)
        for k in range(2000):
            b[k] = (np.var(rw[rng.integers(0, len(rw), len(rw))], ddof=1) /
                    np.var(rc_[rng.integers(0, len(rc_), len(rc_))], ddof=1))
        CI[(a, w)] = (float(np.quantile(b, .05)), float(np.quantile(b, .95)))
        say(f"| {a} | {w} | {TAB[(a,w)]['rho_star']:.4f} | [{CI[(a,w)][0]:.4f}, {CI[(a,w)][1]:.4f}] |")
R["rho_star_CI"] = {f"{a}|{w}": [round(x, 5) for x in CI[(a, w)]] for a in ASSETS for w in WIN}
ovl = {w: (CI[("XAU", w)][1] < min(CI[("US500", w)][0], CI[("US100", w)][0])) for w in WIN}
say(f"\n- 金の CI 上端 < 指数 2 本の CI 下端: IS {ovl['IS']} / OOS {ovl['OOS']}"
    f" ⇒ 「金が静か」は {'両窓で CI 非重複' if all(ovl.values()) else '片窓のみ／重複あり（点推定の順序だけ）'}")

# ---------- B4 符号の安定性 ----------
say("\n## B4 — XAU–US500 閉場相関の「符号の安定性」は偶然か")
wmap = {a: dict(zip(CL[a]["wid"].tolist(), CL[a]["r_run"].tolist())) for a in ASSETS}
tmap = dict(zip(CL["XAU"]["wid"].tolist(), CL["XAU"]["ts_f"].tolist()))
common = sorted(set(wmap["XAU"]) & set(wmap["US500"]) & set(wmap["US100"]))

def pear(x, y): return float(np.corrcoef(x, y)[0, 1])

# 年次: 閉場 vs 対照（共通 ts の対照窓）
ts0, cl0 = D["XAU"]["ts"], D["XAU"]["cl"]
def common_ctrl(t0_, t1_, Lb):
    idx, _ = control("XAU", t0_, t1_, Lb); rows = []; stamps = []
    for k in idx:
        ta, tb = int(ts0[k]), int(ts0[k]) + Lb * 300; rr = []
        for a in ASSETS:
            ts, cl = D[a]["ts"], D[a]["cl"]
            ia = np.searchsorted(ts, ta); ib = np.searchsorted(ts, tb)
            if ia >= len(ts) or ib >= len(ts) or ts[ia] != ta or ts[ib] != tb:
                rr = None; break
            rr.append(np.log(cl[ib] / cl[ia]))
        if rr: rows.append(rr); stamps.append(ta)
    return np.array(rows) if rows else np.zeros((0, 3)), np.array(stamps, dtype=np.int64)

say("| 年 | n(閉場) | corr(閉場) XAU–US500 | n(対照) | corr(対照) | 符号 閉場/対照 |")
say("|---|---|---|---|---|---|")
sg_w = []; sg_c = []
for y in range(2014, 2027):
    ta = dt.datetime(y,1,1,tzinfo=dt.timezone.utc).timestamp()
    tb = dt.datetime(y+1,1,1,tzinfo=dt.timezone.utc).timestamp() if y < 2026 else WIN["OOS"][1]
    ids = [i for i in common if ta <= tmap[i] < tb]
    if len(ids) < 20: continue
    x = np.array([wmap["XAU"][i] for i in ids]); yv = np.array([wmap["US500"][i] for i in ids])
    cw = pear(x, yv)
    cmat, _ = common_ctrl(ta, tb, 588)
    cc = pear(cmat[:, 0], cmat[:, 1]) if len(cmat) > 5 else float("nan")
    sg_w.append(np.sign(cw)); sg_c.append(np.sign(cc) if np.isfinite(cc) else 0)
    say(f"| {y} | {len(ids)} | **{cw:+.3f}** | {len(cmat)} | {cc:+.3f} | "
        f"{'−' if cw<0 else '+'} / {('−' if cc<0 else '+') if np.isfinite(cc) else '—'} |")
sg_w = np.array(sg_w); sg_c = np.array(sg_c)
neg_w = float(np.mean(sg_w < 0)); neg_c = float(np.mean(sg_c < 0))
say(f"\n- 年次で負だった割合: **閉場 {neg_w:.2f}（{int((sg_w<0).sum())}/{len(sg_w)} 年）** vs "
    f"対照 {neg_c:.2f}（{int((sg_c<0).sum())}/{len(sg_c)} 年）")
# 二項検定（片側・p=0.5）
from math import comb
k_ = int((sg_w < 0).sum()); n_ = len(sg_w)
pbin = sum(comb(n_, j) for j in range(k_, n_ + 1)) / 2 ** n_
say(f"- 二項検定（片側・帰無 p=0.5）: 閉場 p = **{pbin:.4f}**")
b4_broken = neg_w <= neg_c
say(f"- **B4 判定**: {'**BROKEN**（閉場の符号一致率が対照以下）' if b4_broken else '外れ（閉場のほうが符号が安定）'}")
R["sign"] = dict(neg_weekend=neg_w, neg_control=neg_c, n_years=n_, p_binom=pbin,
                 broken=bool(b4_broken))

# ---------- B5 多重検定 ----------
say("\n## B5 — 多重検定の開示")
say(f"- 本サイクルで評価した「セル」: ρ 6 + 年次 ρ 39 + 裾 6 + 相関 4 + ρ* 6 + カレンダー ρ 6 + φρ 6 + 年次相関 {n_}×2 "
    f"= **{6+39+6+4+6+6+6+n_*2} 個**。")
say(f"- 明示的な p 値を出したのは B4 の二項検定 1 本のみ（p={pbin:.4f}）。**他は点推定と CI で報告し、有意とは呼ばない。**")
say("- P1〜P4 の 4 予測に素朴な Holm を当てるなら、2 HIT / 2 MISS という結果はどの補正でも「混在」であり、**本サイクルは単一の主張に収束していない**。")

say(f"\n**実行 {time.time()-t0:.1f} 秒。既存キャッシュの読みのみ・新規 scan なし・MT5 非接続・外部通信なし・発注なし・R 不使用。**")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(OUT.replace(".md", ".json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=str)
print("\nwrote", OUT)
