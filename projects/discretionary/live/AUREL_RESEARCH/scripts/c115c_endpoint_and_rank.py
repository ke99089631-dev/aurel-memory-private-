# -*- coding: utf-8 -*-
"""
[cycle115c] 2026-12-16 — c115b が出した 2 つの結果の正体を確かめる（どちらも「先に問いを書いてから測る」）
C1: B2 が BROKEN（カレンダー端で IS の順序が反転）になった原因は、指数が 2014-2019 に日曜中に再開していないせいか？
    ⇒ `r_cal == 0`（再開プリントが前値のまま）の割合を資産 × 窓で数える。
    **判定規則（先に固定）**: 指数 IS の r_cal==0 率が XAU の 3 倍以上なら、カレンダー版は指数 IS で退化しており、
    B2 の「順序反転」は閉場の性質ではなく測定の退化。3 倍未満なら B2 の BROKEN をそのまま受け入れる。
C2: B4（閉場の XAU–US500 相関が 12/13 年で負）は裾の数本が作っているのか？
    ⇒ 年次 Spearman と 5% トリム Pearson で符号を数え直す。
    **判定規則（先に固定）**: 順位ベースでも負が 10/13 年以上なら「裾だけではない」。9 年以下なら「裾主導」と書く。
既存キャッシュのみ・新規 scan なし・外部通信なし・発注なし・R 不使用。
出力: data/c115c_endpoint_and_rank_result.md / .json
"""
import os, json, time, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "c115c_endpoint_and_rank_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
say(f"# [cycle115c] 端点の退化と順位相関 — {time.strftime('%Y-%m-%d %H:%M')}")
say(__doc__.strip().split("出力")[0].split('"""')[-1])

FILES = {"XAU": "XAU_m5_ohlc.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}
ASSETS = ["XAU", "US500", "US100"]
WIN = {"IS": (dt.datetime(2014,1,1,tzinfo=dt.timezone.utc).timestamp(),
              dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp()),
       "OOS": (dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp(),
               dt.datetime(2026,6,10,tzinfo=dt.timezone.utc).timestamp())}
D = {}
for a, f in FILES.items():
    z = np.load(os.path.join(MAC, f))
    D[a] = dict(ts=z["ts"].astype(np.int64), cl=z["close"].astype(float))
    D[a]["wd"] = ((D[a]["ts"] // 86400) + 3) % 7; D[a]["n"] = len(D[a]["ts"])

def closures(a):
    ts, cl, wd, n = D[a]["ts"], D[a]["cl"], D[a]["wd"], D[a]["n"]
    chg = np.flatnonzero(np.diff(cl) != 0.0)
    run_s = np.concatenate(([0], chg + 1)); run_e = np.concatenate((chg, [n - 1]))
    sat12 = np.flatnonzero((wd == 5) & (ts % 86400 == 12 * 3600))
    sid = np.searchsorted(run_s, sat12, side="right") - 1
    m = {}
    for s_, sat_ in zip(sid, sat12): m.setdefault(s_, ts[sat_] // 86400)
    ridx = np.unique(sid); ridx = ridx[run_e[ridx] + 1 < n]
    wid = np.array([m[r] for r in ridx], dtype=np.int64)
    i_f = run_s[ridx]; i_o = run_e[ridx] + 1
    jf = np.searchsorted(ts, wid * 86400, side="left") - 1
    jo = np.minimum(np.searchsorted(ts, (wid + 1) * 86400 + 23 * 3600, side="left"), n - 1)
    return dict(wid=wid, ts_f=ts[i_f], r_run=np.log(cl[i_o] / cl[i_f]),
                r_cal=np.log(cl[jo] / cl[jf]),
                h_open_run=(ts[i_o] % 86400) // 3600,
                dow_open_run=((ts[i_o] // 86400) + 3) % 7)
CL = {a: closures(a) for a in ASSETS}

say("\n## C1 — カレンダー端（日曜 23:00 UTC）は指数 IS で退化しているか")
say("| 資産 | 窓 | n | r_cal==0 率 | r_run==0 率 | run 版の再開が月曜以降 | 再開足 UTC 時 中央値 |")
say("|---|---|---|---|---|---|---|")
C1 = {}
for a in ASSETS:
    c = CL[a]
    for w, (t0_, t1_) in WIN.items():
        sel = (c["ts_f"] >= t0_) & (c["ts_f"] < t1_)
        z_cal = float(np.mean(c["r_cal"][sel] == 0.0)); z_run = float(np.mean(c["r_run"][sel] == 0.0))
        mon = float(np.mean(c["dow_open_run"][sel] == 0))
        C1[(a, w)] = dict(z_cal=z_cal, z_run=z_run, mon=mon, n=int(sel.sum()))
        say(f"| {a} | {w} | {int(sel.sum())} | **{z_cal:.3f}** | {z_run:.3f} | {mon:.3f} | "
            f"{int(np.median(c['h_open_run'][sel]))} |")
ratio_is = min(C1[("US500","IS")]["z_cal"], C1[("US100","IS")]["z_cal"]) / max(1e-9, C1[("XAU","IS")]["z_cal"])
say(f"\n- 指数 IS の `r_cal==0` 率 / XAU IS = **{ratio_is:.1f}×**"
    f" ⇒ **{'カレンダー版は指数 IS で退化 ⇒ B2 の順序反転は測定の退化（閉場の性質ではない）' if ratio_is >= 3 else 'B2 の BROKEN をそのまま受け入れる'}**")
R["C1"] = {f"{a}|{w}": C1[(a, w)] for a in ASSETS for w in WIN}; R["C1_ratio_IS"] = float(ratio_is)

say("\n## C2 — B4 の符号安定性は裾の数本が作っているか（年次 Spearman / 5% トリム）")
wmap = {a: dict(zip(CL[a]["wid"].tolist(), CL[a]["r_run"].tolist())) for a in ASSETS}
tmap = dict(zip(CL["XAU"]["wid"].tolist(), CL["XAU"]["ts_f"].tolist()))
common = sorted(set(wmap["XAU"]) & set(wmap["US500"]) & set(wmap["US100"]))
def pear(x, y): return float(np.corrcoef(x, y)[0, 1])
def spear(x, y):
    return pear(np.argsort(np.argsort(x)).astype(float), np.argsort(np.argsort(y)).astype(float))
def trimmed(x, y, q=0.05):
    d = np.maximum(np.abs(x - x.mean()) / x.std(), np.abs(y - y.mean()) / y.std())
    k = np.argsort(d)[:max(3, int(round(len(x) * (1 - q))))]
    return pear(x[k], y[k])

say("| 年 | n | Pearson | **Spearman** | 5% トリム Pearson | 符号 P/S/T |")
say("|---|---|---|---|---|---|")
sp = []; pp = []; tt = []
for y in range(2014, 2027):
    ta = dt.datetime(y,1,1,tzinfo=dt.timezone.utc).timestamp()
    tb = dt.datetime(y+1,1,1,tzinfo=dt.timezone.utc).timestamp() if y < 2026 else WIN["OOS"][1]
    ids = [i for i in common if ta <= tmap[i] < tb]
    if len(ids) < 20: continue
    x = np.array([wmap["XAU"][i] for i in ids]); yv = np.array([wmap["US500"][i] for i in ids])
    p_, s_, t_ = pear(x, yv), spear(x, yv), trimmed(x, yv)
    pp.append(p_); sp.append(s_); tt.append(t_)
    say(f"| {y} | {len(ids)} | {p_:+.3f} | **{s_:+.3f}** | {t_:+.3f} | "
        f"{'−' if p_<0 else '+'}/{'−' if s_<0 else '+'}/{'−' if t_<0 else '+'} |")
sp = np.array(sp); pp = np.array(pp); tt = np.array(tt)
from math import comb
def binom(k, n): return sum(comb(n, j) for j in range(k, n + 1)) / 2 ** n
ns = len(sp)
say(f"\n| 指標 | 負だった年 | 片側二項 p |")
say("|---|---|---|")
for lab, v in [("Pearson", pp), ("**Spearman**", sp), ("5% トリム", tt)]:
    k = int((v < 0).sum()); say(f"| {lab} | {k}/{ns} | {binom(k, ns):.4f} |")
ks = int((sp < 0).sum())
say(f"\n- **C2 判定**: 順位ベースで負 {ks}/{ns} 年 ⇒ "
    f"**{'裾だけではない（順位でも安定）' if ks >= 10 else '裾主導と書く'}**")
say(f"- プール値（共通標本 {len(common)} 本）: Pearson "
    f"{pear(np.array([wmap['XAU'][i] for i in common]), np.array([wmap['US500'][i] for i in common])):+.4f}"
    f" / Spearman "
    f"{spear(np.array([wmap['XAU'][i] for i in common]), np.array([wmap['US500'][i] for i in common])):+.4f}")
R["C2"] = dict(n_years=ns, neg_pearson=int((pp < 0).sum()), neg_spearman=ks,
               neg_trim=int((tt < 0).sum()), p_spearman=binom(ks, ns))

say(f"\n**実行 {time.time()-t0:.1f} 秒。既存キャッシュの読みのみ・新規 scan なし・外部通信なし・発注なし・R 不使用。**")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(OUT.replace(".md", ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("\nwrote", OUT)
