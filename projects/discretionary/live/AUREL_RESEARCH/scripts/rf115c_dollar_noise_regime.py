# -*- coding: utf-8 -*-
"""
[rf115 反証レーン・第3弾] 2026-12-16
A7  ドル残差化（c115 §8 の H115-A を反証として先取り）
A10 端点に気配幅ノイズを乗せる（「コスト倍」の代替）
A12 レジーム部分集合（VIX 三分位）— **事前固定 rf115_prereg.md には無い追加攻撃。
    A1〜A6 の結果を見た後に足したので、下の破壊条件を数字を見る前にここへ書いてから走らせた（開示）。**
    A12 破壊条件: 閉場相関が VIX 上位三分位でだけ負で、かつ同じ三分位で対照も負なら、
    「閉場でだけ生き残る」はリスクオフ時に両窓で起きる現象 ⇒ T1 の「閉場固有」は BROKEN。
    3 三分位すべてで閉場が負なら A12 は外れ（標的強化）。
読取のみ・発注ゼロ・R 不使用（補遺 D2）。出力: data/rf115c_dollar_noise_regime_result.md / .json
"""
import os, json, time, csv, datetime as dt
import numpy as np
from math import comb, atanh, tanh, log

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "rf115c_dollar_noise_regime_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
say(f"# [rf115c] A7 ドル残差化 / A10 気配ノイズ / A12 レジーム — {time.strftime('%Y-%m-%d %H:%M')}")

FILES = {"XAU": "XAU_m5_ohlc.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}
ASSETS = ["XAU", "US500", "US100"]
T14 = dt.datetime(2014,1,1,tzinfo=dt.timezone.utc).timestamp()
T20 = dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp()
TEND = dt.datetime(2026,6,10,tzinfo=dt.timezone.utc).timestamp()
YEARS = list(range(2014, 2027))

D = {}
for a, f in FILES.items():
    z = np.load(os.path.join(MAC, f))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    wd = ((ts // 86400) + 3) % 7
    for k in (0, len(ts)//3, len(ts)//2, len(ts)-1):
        assert dt.datetime.fromtimestamp(int(ts[k]), dt.timezone.utc).weekday() == int(wd[k])
    D[a] = dict(ts=ts, cl=cl, wd=wd, n=len(ts))

def closures(a):
    ts, cl, wd, n = D[a]["ts"], D[a]["cl"], D[a]["wd"], D[a]["n"]
    chg = np.flatnonzero(np.diff(cl) != 0.0)
    run_s = np.concatenate(([0], chg + 1)); run_e = np.concatenate((chg, [n - 1]))
    sat12 = np.flatnonzero((wd == 5) & (ts % 86400 == 12 * 3600))
    ridx = np.unique(np.searchsorted(run_s, sat12, side="right") - 1)
    ridx = ridx[run_e[ridx] + 1 < n]
    i_f = run_s[ridx]; i_o = run_e[ridx] + 1
    sid = np.searchsorted(run_s, sat12, side="right") - 1
    m = {}
    for s_, sat_ in zip(sid, sat12): m.setdefault(s_, ts[sat_] // 86400)
    wid = np.array([m[r] for r in ridx], dtype=np.int64)
    return dict(wid=wid, P_f=cl[i_f], P_o=cl[i_o], ts_f=ts[i_f], ts_o=ts[i_o],
                H=(ts[i_o] - ts[i_f]) / 3600.0)
CL = {a: closures(a) for a in ASSETS}
Pf = {a: dict(zip(CL[a]["wid"].tolist(), CL[a]["P_f"].tolist())) for a in ASSETS}
Po = {a: dict(zip(CL[a]["wid"].tolist(), CL[a]["P_o"].tolist())) for a in ASSETS}
wmap = {a: {w: log(Po[a][w]/Pf[a][w]) for w in Pf[a]} for a in ASSETS}
tfmap = dict(zip(CL["XAU"]["wid"].tolist(), CL["XAU"]["ts_f"].tolist()))
common = sorted(set(wmap["XAU"]) & set(wmap["US500"]) & set(wmap["US100"]))
common = [i for i in common if T14 <= tfmap[i] < TEND]
def yr_of(w): return dt.datetime.fromtimestamp(int(w)*86400, dt.timezone.utc).year
def pear(x, y): return float(np.corrcoef(x, y)[0, 1])
def binom_p(k, n): return sum(comb(n, j) for j in range(k, n+1)) / 2**n
say(f"- 共通週末（2014+）= **{len(common)}** 本")

# ---------- 日次外部系列（最終値を日付に紐づけ・前営業日補完） ----------
def load_daily(fn, col=1):
    out = {}
    with open(os.path.join(MAC, fn), newline="", encoding="utf-8") as fh:
        for i, row in enumerate(csv.reader(fh)):
            if i == 0 or len(row) <= col: continue
            try: v = float(row[col])
            except ValueError: continue
            d = dt.datetime.strptime(row[0], "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
            out[int(d.timestamp() // 86400)] = v
    return out
USD = load_daily("DTWEXBGS.csv"); VIX = load_daily("VIXCLS.csv")
say(f"- `DTWEXBGS.csv` {len(USD)} 日 / `VIXCLS.csv` {len(VIX)} 日 を読み込み（どちらも既存キャッシュ）")

def last_on_or_before(series, day, back=5):
    for k in range(back + 1):
        if day - k in series: return series[day - k]
    return None
def first_on_or_after(series, day, fwd=5):
    for k in range(fwd + 1):
        if day + k in series: return series[day + k]
    return None

# =====================================================================
# A7 — ドル残差化
# =====================================================================
say("\n## A7 — ドルの週末改定で残差化すると符号は残るか")
say("定義: 週末 ID = 土曜日付 d ⇒ 金曜 = d−1、月曜 = d+2。`dUSD = log(DTWEXBGS[月曜] / DTWEXBGS[金曜])`。")
say("**事前に登記した非対称性**: `DTWEXBGS` の月曜値は月曜 NY 引け（≈ 月曜 21:00 UTC）であり、"
    "日曜 22:00 UTC の再開より **約 23 時間先の情報を含む** ⇒ この回帰は窓外の情報で**過剰に除去する**。"
    "よって **生き延びたら強い証拠／壊れたら示唆にとどまる**（決定打として扱わない）。")

ok_ids = []; dus = []
for i in common:
    f_ = last_on_or_before(USD, i - 1); m_ = first_on_or_after(USD, i + 2)
    if f_ is None or m_ is None or f_ <= 0 or m_ <= 0: continue
    ok_ids.append(i); dus.append(log(m_ / f_))
dus = np.array(dus)
say(f"\n- ドル変化が作れた週末 = **{len(ok_ids)} / {len(common)}**（欠損は祝日・前後 5 日で補完できなかったもの）")

def resid(y, x):
    b = float(np.cov(x, y, ddof=1)[0, 1] / np.var(x, ddof=1))
    return y - b * x, b

rx = np.array([wmap["XAU"][i] for i in ok_ids]); rs = np.array([wmap["US500"][i] for i in ok_ids])
yrs = np.array([yr_of(i) for i in ok_ids])
ex, bx = resid(rx, dus); es, bs_ = resid(rs, dus)
say(f"- 全標本 1 本回帰の係数: XAU β={bx:+.3f}（R²={np.corrcoef(rx,dus)[0,1]**2:.3f}） / "
    f"US500 β={bs_:+.3f}（R²={np.corrcoef(rs,dus)[0,1]**2:.3f}）")
say("\n| 版 | プール corr | 負の年 | 片側二項 p |")
say("|---|---|---|---|")
A7 = {}
def count_years(x, y, yv, lab):
    k = 0; n = 0
    for yy in YEARS:
        s = yv == yy
        if s.sum() < 20: continue
        if np.std(x[s]) == 0 or np.std(y[s]) == 0: n += 1; continue
        k += int(pear(x[s], y[s]) < 0); n += 1
    A7[lab] = dict(pool=pear(x, y), kneg=k, nyr=n, p=binom_p(k, n))
    say(f"| {lab} | **{pear(x,y):+.4f}** | **{k}/{n}** | {binom_p(k,n):.4f} |")
    return k, n
count_years(rx, rs, yrs, "残差化なし（ドル標本に揃えた対照）")
k7, n7 = count_years(ex, es, yrs, "**全標本 1 本回帰で残差化**")
# 年ごと回帰（より攻撃的）
ex2 = ex.copy(); es2 = es.copy()
for yy in YEARS:
    s = yrs == yy
    if s.sum() < 20 or np.var(dus[s], ddof=1) == 0: continue
    ex2[s], _ = resid(rx[s], dus[s]); es2[s], _ = resid(rs[s], dus[s])
k7b, n7b = count_years(ex2, es2, yrs, "**年ごとに回帰して残差化（より攻撃的）**")
a7_broken = (k7 <= 9) or (k7b <= 9)
say(f"\n- **A7 判定 = {'**BROKEN**（示唆どまり）' if a7_broken else '外れ ⇒ ドルでは説明しきれない（標的強化）'}** "
    f"（破壊条件: 残差化後の負の年 ≤ 9/13）")
R["A7"] = dict(n_usable=len(ok_ids), beta_xau=bx, beta_us500=bs_, variants=A7, broken=bool(a7_broken))

# =====================================================================
# A10 — 端点に気配幅ノイズ
# =====================================================================
say("\n## A10 — 端点価格に気配幅ノイズを乗せる（「コスト 2 倍」の代替・B=500）")
say("仮定（実測ではない・明記）: 片側 半値幅 = 金 0.35 USD / US500 1.0 pt。4 端点すべてに独立な一様ノイズ。")
rng = np.random.default_rng(11521)
pf_x = np.array([Pf["XAU"][i] for i in common]); po_x = np.array([Po["XAU"][i] for i in common])
pf_s = np.array([Pf["US500"][i] for i in common]); po_s = np.array([Po["US500"][i] for i in common])
yrc = np.array([yr_of(i) for i in common])
HX, HS = 0.35, 1.0
cnt = np.empty(500, dtype=int); pools = np.empty(500)
for b in range(500):
    u = lambda n: rng.uniform(-1, 1, n)
    x = np.log((po_x + HX*u(len(po_x))) / (pf_x + HX*u(len(pf_x))))
    s = np.log((po_s + HS*u(len(po_s))) / (pf_s + HS*u(len(pf_s))))
    k = 0
    for yy in YEARS:
        m = yrc == yy
        if m.sum() < 20: continue
        k += int(pear(x[m], s[m]) < 0)
    cnt[b] = k; pools[b] = pear(x, s)
say(f"- 負の年の分布: 中央値 **{int(np.median(cnt))}/13** / 5%分位 {int(np.quantile(cnt,.05))} / "
    f"最小 {int(cnt.min())} / P(=12 以上) = {float(np.mean(cnt>=12)):.3f}")
say(f"- プール corr: 中央値 {float(np.median(pools)):+.4f}（ノイズなし −0.3230）")
a10_broken = int(np.median(cnt)) <= 10
say(f"- **A10 判定 = {'**BROKEN**（端点価格の精度に依存）' if a10_broken else '外れ（週末ギャップは気配幅より 1 桁以上大きい）'}**")
R["A10"] = dict(median_kneg=int(np.median(cnt)), q05=int(np.quantile(cnt,.05)),
                pool_median=float(np.median(pools)), broken=bool(a10_broken))

# =====================================================================
# A12 — レジーム部分集合（VIX 三分位）
# =====================================================================
say("\n## A12 — レジーム部分集合（金曜 VIX の三分位）※事前固定外・破壊条件はスクリプト冒頭に先に書いた")
def control_idx(a, t0_, t1_, Lb):
    ts, cl, wd, n = D[a]["ts"], D[a]["cl"], D[a]["wd"], D[a]["n"]
    cs = np.concatenate(([0], np.cumsum(wd >= 5)))
    i = np.arange(0, n - Lb - 1)
    i = i[(ts[i] >= t0_) & (ts[i] < t1_) & (wd[i] <= 3)]
    ok = (ts[i + Lb] - ts[i] == Lb * 300) & ((cs[i + Lb] - cs[i]) == 0)
    i = i[ok]; out = []; last = -10**9
    for k in i:
        if k >= last + Lb: out.append(k); last = k
    return np.array(out, dtype=np.int64)

vids = []; vv = []
for i in common:
    v = last_on_or_before(VIX, i - 1)
    if v is None: continue
    vids.append(i); vv.append(v)
vv = np.array(vv)
q1, q2 = np.quantile(vv, [1/3, 2/3])
say(f"- VIX が引けた週末 = **{len(vids)} / {len(common)}**・三分位の境界 = {q1:.2f} / {q2:.2f}")
# 対照の VIX（窓開始日の前営業日）
ts0 = D["XAU"]["ts"]
cidx = control_idx("XAU", T14, TEND, 588)
crow = []; cvix = []
for k in cidx:
    ta, tb = int(ts0[k]), int(ts0[k]) + 588*300
    rr = []
    for a in ("XAU", "US500"):
        ts, cl = D[a]["ts"], D[a]["cl"]
        ia = np.searchsorted(ts, ta); ib = np.searchsorted(ts, tb)
        if ia >= len(ts) or ib >= len(ts) or ts[ia] != ta or ts[ib] != tb: rr = None; break
        rr.append(log(cl[ib]/cl[ia]))
    if rr is None: continue
    v = last_on_or_before(VIX, ta // 86400)
    if v is None: continue
    crow.append(rr); cvix.append(v)
crow = np.array(crow); cvix = np.array(cvix)
say("\n| VIX 三分位 | n(閉場) | corr(閉場) | n(対照) | corr(対照) | 差 Fisher z |")
say("|---|---|---|---|---|---|")
A12 = {}
for lab, lo, hi in [("低 (<%.1f)" % q1, -1e9, q1), ("中", q1, q2), ("高 (≥%.1f)" % q2, q2, 1e9)]:
    m = (vv >= lo) & (vv < hi)
    ids = [vids[j] for j in range(len(vids)) if m[j]]
    x = np.array([wmap["XAU"][i] for i in ids]); s = np.array([wmap["US500"][i] for i in ids])
    cm = (cvix >= lo) & (cvix < hi)
    cw = pear(x, s); cc = pear(crow[cm, 0], crow[cm, 1]) if cm.sum() > 5 else float("nan")
    A12[lab] = dict(n=len(ids), corr=cw, nctrl=int(cm.sum()), corr_ctrl=float(cc),
                    dz=atanh(cw)-atanh(cc))
    say(f"| {lab} | {len(ids)} | **{cw:+.4f}** | {int(cm.sum())} | {cc:+.4f} | {atanh(cw)-atanh(cc):+.4f} |")
allneg = all(A12[k]["corr"] < 0 for k in A12)
top = [k for k in A12 if k.startswith("高")][0]
a12_broken = (not allneg) and (A12[top]["corr"] < 0) and (A12[top]["corr_ctrl"] < 0)
say(f"\n- 3 三分位すべてで閉場 corr < 0: **{allneg}**")
say(f"- **A12 判定 = {'**BROKEN**（リスクオフ時に両窓で起きる現象）' if a12_broken else '外れ（VIX 条件つきではない ⇒ 標的強化）'}**")
R["A12"] = dict(cells=A12, all_negative=bool(allneg), broken=bool(a12_broken),
                q=[float(q1), float(q2)])

say(f"\n**実行 {time.time()-t0:.1f} 秒。既存キャッシュの読みのみ・新規 scan なし・MT5 非接続・外部通信なし・発注なし・R 不使用。**")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(OUT.replace(".md", ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("\nwrote", OUT)
