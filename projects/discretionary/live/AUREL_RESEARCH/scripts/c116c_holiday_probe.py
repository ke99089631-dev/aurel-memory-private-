# -*- coding: utf-8 -*-
"""
[cycle116c **探索プローブ・検定ではない**] 2026-12-16
目的: c115 §8 の H115-B / rf115 §6 が「独立標本が無い ⇒ needs data」とした問題に対し、
      **週末以外の長時間閉場（祝日休場）が既存キャッシュの中に何本あるか**を数える。
憲章 5 条・自己拘束 (S7): 本サイクルのデータで見つけた形を本サイクルで検定し直さない。
  ⇒ ここで出る相関は **記述であって H116 の検定ではない**。cycle117 の事前固定材料として置く。
出力: data/c116c_holiday_probe_result.md / .json
"""
import os, json, time, collections, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "c116c_holiday_probe_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}

say(f"# [cycle116c] 探索プローブ — 週末以外の長時間閉場は既存キャッシュに何本あるか（**検定ではない**） — {time.strftime('%Y-%m-%d %H:%M')}")
say("(S7) 本サイクルのデータで見つけた形を本サイクルで検定し直さない。以下は**記述のみ**。")

FILES = {"XAU": "XAU_m5_ohlc.npz", "US500": "US500_m5_close.npz"}
D = {}
for a, f in FILES.items():
    z = np.load(os.path.join(MAC, f))
    D[a] = dict(ts=z["ts"].astype(np.int64), cl=z["close"].astype(float))
    D[a]["wd"] = ((D[a]["ts"] // 86400) + 3) % 7
    D[a]["n"] = len(D[a]["ts"])

ts, cl, wd, n = D["XAU"]["ts"], D["XAU"]["cl"], D["XAU"]["wd"], D["XAU"]["n"]
chg = np.flatnonzero(np.diff(cl) != 0.0)
run_s = np.concatenate(([0], chg + 1)); run_e = np.concatenate((chg, [n - 1]))
run_h = (ts[np.minimum(run_e + 1, n - 1)] - ts[run_s]) / 3600.0
ok = (run_e + 1 < n)

# 週末 run の識別（土曜 12:00 UTC を含むもの）
sat12 = np.flatnonzero((wd == 5) & (ts % 86400 == 12 * 3600))
wk_runs = set((np.searchsorted(run_s, sat12, side="right") - 1).tolist())

MINH = 12.0
cand = np.flatnonzero(ok & (run_h >= MINH))
hol = [int(i) for i in cand if int(i) not in wk_runs]
say(f"\n- XAU の同値 run のうち **{MINH:.0f} h 以上** = {len(cand)} 本／うち土曜 12:00 UTC を含まない"
    f"（＝週末でない）= **{len(hol)} 本**")

rows = []
for i in hol:
    a, b = int(run_s[i]), int(run_e[i]) + 1
    t1, t2 = int(ts[a]), int(ts[b])
    d1 = dt.datetime.fromtimestamp(t1, dt.timezone.utc)
    rows.append(dict(i=i, t1=t1, t2=t2, h=(t2 - t1)/3600.0, start=d1.strftime("%Y-%m-%d %a %H:%M"),
                     year=d1.year, md=d1.strftime("%m-%d")))
rows.sort(key=lambda r: r["t1"])
say(f"\n## 検出した非週末の長時間閉場（開始日時 UTC・長さ h）")
say("| # | 開始 (UTC) | 長さ h | 月日 |")
say("|---|---|---|---|")
for k, r_ in enumerate(rows, 1):
    say(f"| {k} | {r_['start']} | {r_['h']:.2f} | {r_['md']} |")
cnt_md = collections.Counter(r_["md"] for r_ in rows)
say(f"\n- 月日の分布（上位）: {cnt_md.most_common(8)}")
cnt_yr = collections.Counter(r_["year"] for r_ in rows)
say(f"- 年の分布: {dict(sorted(cnt_yr.items()))}")
R["n_nonweekend_closures"] = len(rows)
R["rows"] = [{k: v for k, v in r_.items() if k != "i"} for r_ in rows]
R["by_month_day"] = cnt_md.most_common()
R["by_year"] = dict(sorted(cnt_yr.items()))

# ---- 記述: 同じ窓で XAU と US500 がどう動いたか（検定ではない） ----
def px_at(a, t):
    T = D[a]["ts"]; C = D[a]["cl"]; t = np.asarray(t)
    j = np.searchsorted(T, t, side="right") - 1
    out = np.where(j >= 0, C[np.clip(j, 0, len(T)-1)], np.nan)
    return np.where(t > T[-1], np.nan, out)

t1 = np.array([r_["t1"] for r_ in rows], dtype=np.int64)
t2 = np.array([r_["t2"] for r_ in rows], dtype=np.int64)
yrs = np.array([r_["year"] for r_ in rows])
with np.errstate(divide="ignore", invalid="ignore"):
    gx = np.log(px_at("XAU", t2) / px_at("XAU", t1))
    g5 = np.log(px_at("US500", t2) / px_at("US500", t1))
    # 対照: 直前の同じ暦長の窓
    cx = np.log(px_at("XAU", t1) / px_at("XAU", t1 - (t2 - t1)))
    c5 = np.log(px_at("US500", t1) / px_at("US500", t1 - (t2 - t1)))
m = np.isfinite(gx) & np.isfinite(g5) & np.isfinite(cx) & np.isfinite(c5)
m_oos = m & (yrs >= 2020)
say(f"\n## 記述（**検定ではない**・S7）: 非週末閉場での XAU–US500")
say("| 標本 | n | corr（非週末閉場） | corr（直前の同長窓・対照） | US500 の r==0 率 |")
say("|---|---|---|---|---|")
for lab, msk in (("全期間 2010-2026", m), ("2020+ のみ", m_oos)):
    if msk.sum() >= 8:
        c1 = float(np.corrcoef(gx[msk], g5[msk])[0,1])
        c2 = float(np.corrcoef(cx[msk], c5[msk])[0,1])
        z0 = float(np.mean(g5[msk] == 0.0))
        say(f"| {lab} | {int(msk.sum())} | **{c1:+.4f}** | {c2:+.4f} | {z0:.3f} |")
        R[f"desc_{lab}"] = {"n": int(msk.sum()), "corr_closure": round(c1,4),
                           "corr_control": round(c2,4), "us500_zero_rate": round(z0,4)}
    else:
        say(f"| {lab} | {int(msk.sum())} | 標本不足 | — | — |")
say("\n- **この相関は H116 の検定ではない**（本サイクルのデータ・事後に作った標本）。"
    "cycle117 で**事前固定してから**使うべき独立標本の候補として登記する。")
say(f"- **検出力の目安**: n={int(m_oos.sum())} では相関 0.3 を 5% 片側で検出する検出力は "
    f"約 {'低い（n<50）' if m_oos.sum() < 50 else '中程度'}。独立標本としての価値は**本数次第**。")

say(f"\n---\n実行 {time.time()-t0:.1f} 秒。既存キャッシュの読みのみ・新規 scan なし・発注ゼロ。R 不使用。")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(OUT.replace(".md", ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(f"\n[written] {OUT}")
