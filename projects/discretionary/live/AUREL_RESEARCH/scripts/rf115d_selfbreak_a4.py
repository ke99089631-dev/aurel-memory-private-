# -*- coding: utf-8 -*-
"""
[rf115 反証レーン・自己破壊] 2026-12-16
rf115a で最も重い破壊だった A4（「閉場相関も遅れて反転している」）を、自分で壊しに行く。
疑い: A4 の破壊条件を発火させた「直近 3 年プール = +0.0357」は、
      2026 が半年・n=23 しかない stub（c115 §7-4 が自分で『n=23 では切れない』と書いた年）に依存していないか。
破壊条件（数字を見る前に固定）:
  - **自己破壊 X1**: 2026 を除いた 2024-2025 プール閉場相関が ≤ −0.10 なら、A4 の「直近 3 年 > −0.10」条件は
    2026 stub 由来 ⇒ **A4 を BROKEN から INCONCLUSIVE に格下げする。**
  - **自己破壊 X2**: 2026 を除いた年次 Fisher z の傾きの片側順列 p ≥ 0.10 なら、傾きも stub 由来 ⇒ 同じく格下げ。
  - 2 件とも不発なら A4 は BROKEN のまま。
読取のみ・発注ゼロ・R 不使用。出力: data/rf115d_selfbreak_a4_result.md / .json
"""
import os, json, time, datetime as dt
import numpy as np
from math import atanh, log

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "rf115d_selfbreak_a4_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
say(f"# [rf115d] 自分の最重の破壊（A4）を自分で壊しに行く — {time.strftime('%Y-%m-%d %H:%M')}")

FILES = {"XAU": "XAU_m5_ohlc.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}
ASSETS = ["XAU", "US500", "US100"]
T14 = dt.datetime(2014,1,1,tzinfo=dt.timezone.utc).timestamp()
TEND = dt.datetime(2026,6,10,tzinfo=dt.timezone.utc).timestamp()
D = {}
for a, f in FILES.items():
    z = np.load(os.path.join(MAC, f))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    D[a] = dict(ts=ts, cl=cl, wd=((ts // 86400) + 3) % 7, n=len(ts))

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
    return dict(wid=np.array([m[r] for r in ridx], dtype=np.int64),
                r=np.log(cl[i_o] / cl[i_f]), ts_f=ts[i_f])
CL = {a: closures(a) for a in ASSETS}
wmap = {a: dict(zip(CL[a]["wid"].tolist(), CL[a]["r"].tolist())) for a in ASSETS}
tf = dict(zip(CL["XAU"]["wid"].tolist(), CL["XAU"]["ts_f"].tolist()))
common = [i for i in sorted(set(wmap["XAU"]) & set(wmap["US500"]) & set(wmap["US100"]))
          if T14 <= tf[i] < TEND]
def yr(w): return dt.datetime.fromtimestamp(int(w)*86400, dt.timezone.utc).year
def pear(x, y): return float(np.corrcoef(x, y)[0, 1])
def pool(yrs):
    ids = [i for i in common if yr(i) in yrs]
    return pear(np.array([wmap["XAU"][i] for i in ids]),
                np.array([wmap["US500"][i] for i in ids])), len(ids)

YEARS = list(range(2014, 2027))
YZ = {}
for y in YEARS:
    c, n = pool([y])
    if n >= 20: YZ[y] = (c, n)

say("\n## X1 — 「直近 3 年プール > −0.10」は 2026 stub 由来か")
say("| 区間 | プール閉場相関 | n |")
say("|---|---|---|")
for lab, ys in [("2024-2026H1（rf115a の A4 が使った窓）", [2024, 2025, 2026]),
                ("**2024-2025（2026 stub を除く）**", [2024, 2025]),
                ("2023-2025", [2023, 2024, 2025]),
                ("2022-2025", [2022, 2023, 2024, 2025]),
                ("2026H1 のみ", [2026])]:
    c, n = pool(ys); say(f"| {lab} | **{c:+.4f}** | {n} |")
c2425, n2425 = pool([2024, 2025]); c3, n3 = pool([2024, 2025, 2026])
x1 = c2425 <= -0.10
say(f"\n- **自己破壊 X1 = {'**発火**' if x1 else '不発'}**（2024-2025 プール {c2425:+.4f} {'≤' if x1 else '>'} −0.10）")

say("\n## X2 — 年次 Fisher z の傾きは 2026 を抜いても有意か")
rng = np.random.default_rng(11531)
say("| 標本 | 年数 | OLS 傾き /年 | 片側順列 p (B=20000) | Spearman |")
say("|---|---|---|---|---|")
X2 = {}
for lab, drop in [("全 13 年（rf115a A4）", []), ("**2026 を除く 12 年**", [2026]),
                  ("2026 と 2020 を除く 11 年", [2026, 2020])]:
    ys = [y for y in YZ if y not in drop]
    zz = np.array([atanh(YZ[y][0]) for y in ys]); yy = np.array(ys, dtype=float)
    sl = float(np.polyfit(yy, zz, 1)[0])
    B = 20000; hit = 0
    for b in range(B):
        if float(np.polyfit(yy, rng.permutation(zz), 1)[0]) >= sl: hit += 1
    rx = np.argsort(np.argsort(yy)).astype(float); ry = np.argsort(np.argsort(zz)).astype(float)
    sp = pear(rx, ry)
    X2[lab] = dict(n_years=len(ys), slope=sl, p=hit/B, spearman=sp)
    say(f"| {lab} | {len(ys)} | **{sl:+.5f}** | **{hit/B:.4f}** | {sp:+.3f} |")
x2 = X2["**2026 を除く 12 年**"]["p"] >= 0.10
say(f"\n- **自己破壊 X2 = {'**発火**' if x2 else '不発'}**"
    f"（2026 抜きの傾き片側 p = {X2['**2026 を除く 12 年**']['p']:.4f}）")

verdict = "INCONCLUSIVE（格下げ）" if (x1 or x2) else "BROKEN のまま"
say(f"\n## A4 の最終的な扱い = **{verdict}**")
if x1 or x2:
    say(f"- rf115a の A4 は破壊条件を 3 つの連言（傾き>0 ∧ p<0.10 ∧ 直近3年>−0.10）で書いたが、"
        f"そのうち {'「直近3年>−0.10」' if x1 else ''}{' と ' if (x1 and x2) else ''}{'「傾き p<0.10」' if x2 else ''}"
        f" は **2026H1（n={YZ.get(2026,(0,0))[1]}・半年 stub）に依存している**。"
        f"c115 §7-4 は『2026 が唯一の符号例外・n=23 では切れない』と**自分で先に書いていた**ので、"
        f"**この格下げは c115 の側の自己申告が正しかったことを意味する。**")
    say(f"- 言えるのは「2014→2025 で閉場相関は **{atanh(YZ[2014][0]):+.3f} → {atanh(YZ[2025][0]):+.3f}**（Fisher z）へ"
        f"**減衰している**」までで、「反転した」は 2026 の 23 週末でしか支持されない。")
say("\n### 参考: 2 年ローリングのプール閉場相関（反転か減衰かを目で見る）")
say("| 中心 | 区間 | プール corr | n |")
say("|---|---|---|---|")
for y in range(2015, 2026):
    c, n = pool([y - 1, y, y + 1] if y < 2026 else [y - 1, y])
    say(f"| {y} | {y-1}-{y+1} | **{c:+.4f}** | {n} |")
R = dict(by_year={str(y): dict(corr=round(YZ[y][0], 5), n=YZ[y][1]) for y in YZ},
         pool_2024_2026=round(c3, 5), n_2024_2026=n3,
         pool_2024_2025=round(c2425, 5), n_2024_2025=n2425,
         X1_fired=bool(x1), X2=X2, X2_fired=bool(x2), A4_final=verdict)
say(f"\n**実行 {time.time()-t0:.1f} 秒。既存キャッシュの読みのみ・発注なし・R 不使用。**")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(OUT.replace(".md", ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("\nwrote", OUT)
