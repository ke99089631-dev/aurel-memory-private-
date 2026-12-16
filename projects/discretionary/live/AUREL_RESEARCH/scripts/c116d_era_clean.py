# -*- coding: utf-8 -*-
"""
[cycle116d] 2026-12-16 — 見出しに使う前の衛生検査（(S2)/供.C 370 の適用）
c116a の S2 表は「IS の閉場窓で US500 の r==0 率 = 0.572」を示した。
したがって IS の閉場相関 −0.2771 は 57% ゼロの汚染標本の上の数字であり、
「閉場相関は時代を跨いで安定」という読みをこのまま見出しにしてはならない。
⇒ US500 の閉場リターンが 0 でない週末だけに限定して測り直す。
出力: data/c116d_era_clean_result.md / .json
"""
import os, json, time, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "c116d_era_clean_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}

say(f"# [cycle116d] 時代比較を見出しにする前の衛生検査 — {time.strftime('%Y-%m-%d %H:%M')}")

FILES = {"XAU": "XAU_m5_ohlc.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}
D = {}
for a, f in FILES.items():
    z = np.load(os.path.join(MAC, f))
    D[a] = dict(ts=z["ts"].astype(np.int64), cl=z["close"].astype(float))
    D[a]["wd"] = ((D[a]["ts"] // 86400) + 3) % 7; D[a]["n"] = len(D[a]["ts"])
WIN = {"IS": (dt.datetime(2014,1,1,tzinfo=dt.timezone.utc).timestamp(),
              dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp()),
       "OOS": (dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp(),
               dt.datetime(2026,6,10,tzinfo=dt.timezone.utc).timestamp())}

def closures(a):
    ts, cl, wd, n = D[a]["ts"], D[a]["cl"], D[a]["wd"], D[a]["n"]
    chg = np.flatnonzero(np.diff(cl) != 0.0)
    run_s = np.concatenate(([0], chg + 1)); run_e = np.concatenate((chg, [n - 1]))
    sat12 = np.flatnonzero((wd == 5) & (ts % 86400 == 12 * 3600))
    ridx = np.unique(np.searchsorted(run_s, sat12, side="right") - 1)
    ridx = ridx[run_e[ridx] + 1 < n]
    sid = np.searchsorted(run_s, sat12, side="right") - 1
    m = {}
    for s_, sat_ in zip(sid, sat12): m.setdefault(s_, ts[sat_] // 86400)
    wid = np.array([m[r] for r in ridx], dtype=np.int64)
    return dict(wid=wid, ts_f=ts[run_s[ridx]], ts_o=ts[run_e[ridx] + 1])
CL = {a: closures(a) for a in FILES}
common = np.intersect1d(np.intersect1d(CL["XAU"]["wid"], CL["US500"]["wid"]), CL["US100"]["wid"])
ax = np.searchsorted(CL["XAU"]["wid"], common)
t_f = CL["XAU"]["ts_f"][ax].astype(np.int64); t_o = CL["XAU"]["ts_o"][ax].astype(np.int64)
satts = common * 86400
m_is = (satts >= WIN["IS"][0]) & (satts < WIN["IS"][1])
m_oos = (satts >= WIN["OOS"][0]) & (satts < WIN["OOS"][1])

def px_at(a, t):
    T = D[a]["ts"]; C = D[a]["cl"]; t = np.asarray(t)
    j = np.searchsorted(T, t, side="right") - 1
    out = np.where(j >= 0, C[np.clip(j, 0, len(T)-1)], np.nan)
    return np.where(t > T[-1], np.nan, out)
def seg(a, t1, t2):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.log(px_at(a, t2) / px_at(a, t1))

clo_x = seg("XAU", t_f, t_o); clo_5 = seg("US500", t_f, t_o)
pl_x  = seg("XAU", t_f-3*86400, t_o-3*86400); pl_5 = seg("US500", t_f-3*86400, t_o-3*86400)

def pear(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 8: return float("nan"), int(m.sum())
    return float(np.corrcoef(x[m], y[m])[0,1]), int(m.sum())

say("\n## 閉場窓 vs 時計一致の週中 49h 窓（placebo）を、**US500 の閉場リターンが 0 でない週末だけ**に限定")
say("| 標本 | 窓 | n | corr(閉場) | corr(placebo 49h) | 差（閉場 − placebo） |")
say("|---|---|---|---|---|---|")
RES = {}
for lab, extra in (("全週末（c116a と同じ）", np.ones(len(common), bool)),
                   ("US500 の閉場 r≠0 のみ", clo_5 != 0.0)):
    for wk, msk0 in (("IS 2014-19", m_is), ("OOS 2020-26H1", m_oos)):
        msk = msk0 & extra
        c1, n1 = pear(clo_x[msk], clo_5[msk]); c2, _ = pear(pl_x[msk], pl_5[msk])
        RES[f"{lab}|{wk}"] = {"n": n1, "corr_clo": round(c1,4), "corr_placebo": round(c2,4),
                              "diff": round(c1-c2,4)}
        say(f"| {lab} | {wk} | {n1} | **{c1:+.4f}** | {c2:+.4f} | **{c1-c2:+.4f}** |")
R["table"] = RES

a = RES["US500 の閉場 r≠0 のみ|IS 2014-19"]; b = RES["US500 の閉場 r≠0 のみ|OOS 2020-26H1"]
say(f"\n- **汚染を除いた後の時代変化**: 閉場 {a['corr_clo']:+.4f}(IS, n={a['n']}) → "
    f"{b['corr_clo']:+.4f}(OOS, n={b['n']}) = Δ {b['corr_clo']-a['corr_clo']:+.4f}／"
    f"placebo {a['corr_placebo']:+.4f} → {b['corr_placebo']:+.4f} = Δ {b['corr_placebo']-a['corr_placebo']:+.4f}")
ratio = abs(b['corr_placebo']-a['corr_placebo']) / max(abs(b['corr_clo']-a['corr_clo']), 1e-9)
say(f"- **時代変化の比（取引窓 / 閉場窓）= {ratio:.2f}×**"
    f"（c116a の汚染込みの値では 7.8× だった）")
R["era_shift_ratio_clean"] = round(float(ratio), 3)
say(f"\n- **見出しに使ってよい形**: 「閉場窓の相関は IS/OOS で "
    f"{a['corr_clo']:+.3f}→{b['corr_clo']:+.3f}、同じ時計の取引窓は {a['corr_placebo']:+.3f}→{b['corr_placebo']:+.3f}"
    f"（汚染除去後 n={a['n']}/{b['n']}）」まで。**n が小さいので CI は広い。**")

say(f"\n---\n実行 {time.time()-t0:.1f} 秒。既存キャッシュの読みのみ・発注ゼロ・R 不使用。")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(OUT.replace(".md", ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(f"\n[written] {OUT}")
