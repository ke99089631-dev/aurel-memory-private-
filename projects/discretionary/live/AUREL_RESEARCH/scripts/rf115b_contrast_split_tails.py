# -*- coding: utf-8 -*-
"""
[rf115 反証レーン・第2弾] 2026-12-16
rf115a で唯一生き残った柱（A2 = 「閉場 vs 対照」の対比）を、汚染年を除いて叩き直す。
あわせて T2（金が 2〜3× 静か）を別の在外分割で（A8）、T3 の裾（P3）を 1 点落とし/CI/頑健尖度で（A9）壊しに行く。
事前固定 = data/rf115_prereg.md。読取のみ・発注ゼロ・R 不使用（補遺 D2）。
出力: data/rf115b_contrast_split_tails_result.md / .json
"""
import os, json, time, datetime as dt
import numpy as np
from math import comb, atanh, tanh, log

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "rf115b_contrast_split_tails_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
say(f"# [rf115b] 生き残った柱（対比）を汚染年抜きで叩く ＋ A8 別分割 ＋ A9 裾 — {time.strftime('%Y-%m-%d %H:%M')}")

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
wmap = {a: dict(zip(CL[a]["wid"].tolist(), np.log(CL[a]["P_o"]/CL[a]["P_f"]).tolist())) for a in ASSETS}
tfmap = {a: dict(zip(CL[a]["wid"].tolist(), CL[a]["ts_f"].tolist())) for a in ASSETS}
tomap = {a: dict(zip(CL[a]["wid"].tolist(), CL[a]["ts_o"].tolist())) for a in ASSETS}
common = sorted(set(wmap["XAU"]) & set(wmap["US500"]) & set(wmap["US100"]))
common = [i for i in common if T14 <= tfmap["XAU"][i] < TEND]      # 窓規則どおり 2014+（A11）
def yr_of(w): return dt.datetime.fromtimestamp(int(w)*86400, dt.timezone.utc).year
def pear(x, y): return float(np.corrcoef(x, y)[0, 1])
def binom_p(k, n): return sum(comb(n, j) for j in range(k, n+1)) / 2**n
say(f"- 共通週末（2014+ に限定）= **{len(common)}** 本（rf115a A11 の通り c115d の 732 から窓外を除いた）")

def control_idx(a, t0_, t1_, Lb, hour=None):
    ts, cl, wd, n = D[a]["ts"], D[a]["cl"], D[a]["wd"], D[a]["n"]
    cs = np.concatenate(([0], np.cumsum(wd >= 5)))
    i = np.arange(0, n - Lb - 1)
    sel = (ts[i] >= t0_) & (ts[i] < t1_) & (wd[i] <= 3)
    if hour is not None: sel &= ((ts[i] % 86400) // 3600 == hour)
    i = i[sel]
    ok = (ts[i + Lb] - ts[i] == Lb * 300) & ((cs[i + Lb] - cs[i]) == 0)
    i = i[ok]; out = []; last = -10**9
    for k in i:
        if k >= last + Lb: out.append(k); last = k
    return np.array(out, dtype=np.int64)

def common_ctrl(t0_, t1_, Lb=588, hour=None):
    ts0 = D["XAU"]["ts"]; rows = []
    for k in control_idx("XAU", t0_, t1_, Lb, hour):
        ta, tb = int(ts0[k]), int(ts0[k]) + Lb * 300; rr = []
        for a in ASSETS:
            ts, cl = D[a]["ts"], D[a]["cl"]
            ia = np.searchsorted(ts, ta); ib = np.searchsorted(ts, tb)
            if ia >= len(ts) or ib >= len(ts) or ts[ia] != ta or ts[ib] != tb:
                rr = None; break
            rr.append(np.log(cl[ib] / cl[ia]))
        if rr: rows.append(rr)
    return np.array(rows) if rows else np.zeros((0, 3))

def price_at(a, t):
    ts, cl = D[a]["ts"], D[a]["cl"]
    j = np.searchsorted(ts, t, side="right") - 1
    return float(cl[max(0, min(j, len(cl)-1))])

def sync_rows(mode):
    rows = {}
    for i in common:
        tf = (min if mode == "union" else max)(tfmap["XAU"][i], tfmap["US500"][i])
        to = (max if mode == "union" else min)(tomap["XAU"][i], tomap["US500"][i])
        if to <= tf: continue
        rows[i] = (log(price_at("XAU", to)/price_at("XAU", tf)),
                   log(price_at("US500", to)/price_at("US500", tf)))
    return rows
SYNC = {m: sync_rows(m) for m in ("union", "inter")}

def exact_perm_p(dz):
    n = len(dz); obs = float(np.mean(dz)); hit = 0
    for m in range(2**n):
        s = np.array([1.0 if (m >> j) & 1 == 0 else -1.0 for j in range(n)])
        if float((dz*s).mean()) <= obs: hit += 1
    return obs, hit/2**n, 2**n

# =====================================================================
# A2b/A2c/A2d — 対比を 3 方向から叩く
# =====================================================================
say("\n## A2b/A2c/A2d — rf115a で唯一生き残った「対比」を、汚染年・同期窓・日内構成で叩き直す")
say("| 変種 | 年 | 平均差 z | 相関換算 | 差<0 の年 | 完全順列 片側 p | 到達可能な最小 p |")
say("|---|---|---|---|---|---|---|")
VAR = {}
def run_variant(lab, closure_src, yrs, hour=None):
    dz = []; used = []
    for y in yrs:
        ids = [i for i in common if yr_of(i) == y]
        if len(ids) < 20: continue
        if closure_src == "raw":
            x = np.array([wmap["XAU"][i] for i in ids]); v = np.array([wmap["US500"][i] for i in ids])
        else:
            ids = [i for i in ids if i in SYNC[closure_src]]
            if len(ids) < 20: continue
            x = np.array([SYNC[closure_src][i][0] for i in ids])
            v = np.array([SYNC[closure_src][i][1] for i in ids])
        if np.std(x) == 0 or np.std(v) == 0: continue
        ta = dt.datetime(y,1,1,tzinfo=dt.timezone.utc).timestamp()
        tb = dt.datetime(y+1,1,1,tzinfo=dt.timezone.utc).timestamp() if y < 2026 else TEND
        cm = common_ctrl(ta, tb, 588, hour)
        if len(cm) < 6: continue
        cw, cc = pear(x, v), pear(cm[:, 0], cm[:, 1])
        dz.append(atanh(cw) - atanh(cc)); used.append(y)
    dz = np.array(dz)
    obs, p, npm = exact_perm_p(dz)
    VAR[lab] = dict(years=used, mean_dz=obs, p=p, n_neg=int((dz < 0).sum()), nyr=len(dz),
                    min_p=1.0/npm)
    say(f"| {lab} | {len(dz)} | **{obs:+.4f}** | {tanh(obs):+.4f} | {int((dz<0).sum())}/{len(dz)} | "
        f"**{p:.5f}** | {1.0/npm:.5f} |")

run_variant("A2 再現（raw 閉場・13 年・対照は任意時刻）", "raw", YEARS)
run_variant("**A2b** OOS のみ（汚染 IS を除く・2020+）", "raw", [y for y in YEARS if y >= 2020])
run_variant("**A2c** inter 同期窓（両方が確実に閉じている区間・13 年）", "inter", YEARS)
run_variant("A2c-OOS inter 同期窓 ∧ 2020+", "inter", [y for y in YEARS if y >= 2020])
run_variant("A2d 対照を金曜停止と同じ UTC 21 時に揃える（13 年）", "raw", YEARS, hour=21)
run_variant("A2d-OOS 同上 ∧ 2020+", "raw", [y for y in YEARS if y >= 2020], hour=21)
R["A2_variants"] = {k: {kk: (vv if not isinstance(vv, float) else round(vv, 6))
                        for kk, vv in v.items()} for k, v in VAR.items()}
a2b = VAR.get("**A2b** OOS のみ（汚染 IS を除く・2020+）", {})
say(f"\n- **A2b 判定**: OOS だけ（{a2b.get('nyr')} 年）でも 片側 p = **{a2b.get('p'):.5f}**"
    f"（この標本で到達できる最小 p = {a2b.get('min_p'):.5f}）⇒ "
    f"{'**対比は汚染 IS 抜きでも生き残る**' if a2b.get('p', 1) < 0.05 else '**BROKEN**（OOS だけでは有意でない）'}")
say("- 注: 7 年しかないので完全順列の下限は 1/128 = 0.0078。**p が小さくても「年 7 個の符号」以上の情報は無い。**")

# =====================================================================
# A8 — 別の在外分割（T2「金が最も静か」）
# =====================================================================
say("\n## A8 — T2（金が 2〜3× 静か）を別の在外分割で測り直す（ρ\\* ＝ 分母なし）")
def rho_star(a, t0_, t1_):
    c = CL[a]
    sel = (c["ts_f"] >= t0_) & (c["ts_f"] < t1_)
    if sel.sum() < 20: return float("nan"), 0, 0
    rw = np.log(c["P_o"][sel] / c["P_f"][sel]); Hm = float(np.median(c["H"][sel]))
    Lb = int(round(Hm * 12))
    idx = control_idx(a, t0_, t1_, Lb)
    ts, cl = D[a]["ts"], D[a]["cl"]
    rc = np.log(cl[idx + Lb] / cl[idx])
    if len(rc) < 20: return float("nan"), int(sel.sum()), len(rc)
    return float(np.var(rw, ddof=1) / np.var(rc, ddof=1)), int(sel.sum()), len(rc)

def yr_mask_split(name, pick):
    """pick(y)->bool を満たす年だけで ρ* を測る（年ごとに測って n 加重平均）"""
    out = {}
    for a in ASSETS:
        num = []; wts = []
        for y in YEARS:
            if not pick(y): continue
            ta = dt.datetime(y,1,1,tzinfo=dt.timezone.utc).timestamp()
            tb = dt.datetime(y+1,1,1,tzinfo=dt.timezone.utc).timestamp() if y < 2026 else TEND
            v, nw, nc = rho_star(a, ta, tb)
            if np.isfinite(v) and nw >= 20: num.append(v); wts.append(nw)
        out[a] = float(np.average(num, weights=wts)) if num else float("nan")
    return out

SPLITS = [("c115 の IS 2014-19", lambda y: 2014 <= y <= 2019),
          ("c115 の OOS 2020-26H1", lambda y: y >= 2020),
          ("奇数年", lambda y: y % 2 == 1),
          ("偶数年", lambda y: y % 2 == 0),
          ("fold1 2014-17", lambda y: 2014 <= y <= 2017),
          ("fold2 2018-21", lambda y: 2018 <= y <= 2021),
          ("fold3 2022-26H1", lambda y: y >= 2022),
          ("2018 で切る・前半", lambda y: y < 2018),
          ("2018 で切る・後半", lambda y: y >= 2018)]
say("| 分割 | XAU | US500 | US100 | XAU が最小か | 指数平均 / XAU |")
say("|---|---|---|---|---|---|")
A8 = {}
for lab, f in SPLITS:
    o = yr_mask_split(lab, f)
    mn = min(o, key=lambda a: o[a]) if all(np.isfinite(v) for v in o.values()) else None
    rat = np.mean([o["US500"], o["US100"]]) / o["XAU"] if np.isfinite(o["XAU"]) else float("nan")
    A8[lab] = dict(rho_star=o, xau_min=(mn == "XAU"), ratio=float(rat))
    say(f"| {lab} | **{o['XAU']:.4f}** | {o['US500']:.4f} | {o['US100']:.4f} | "
        f"**{'YES' if mn=='XAU' else 'NO ('+str(mn)+')'}** | {rat:.2f}× |")
folds = ["fold1 2014-17", "fold2 2018-21", "fold3 2022-26H1"]
a8_fold_break = any(not A8[f]["xau_min"] for f in folds)
a8_oddeven_break = (not A8["奇数年"]["xau_min"]) or (not A8["偶数年"]["xau_min"])
say(f"\n- **A8 判定**: 3 分割 fold で XAU 最小が崩れた fold = "
    f"{[f for f in folds if not A8[f]['xau_min']] or 'なし'} ⇒ "
    f"{'**格下げ（分割依存）**' if a8_fold_break else '崩れず'} / 奇数偶数 ⇒ "
    f"{'**BROKEN**' if a8_oddeven_break else '崩れず'}")
say(f"- 比の幅: {min(A8[l]['ratio'] for l,_ in SPLITS):.2f}× 〜 {max(A8[l]['ratio'] for l,_ in SPLITS):.2f}× "
    f"（c115 が見出しに書いた「2〜3×」の外に出る分割が "
    f"{sum(1 for l,_ in SPLITS if not (2.0 <= A8[l]['ratio'] <= 3.0))}/{len(SPLITS)} ある）")
R["A8"] = {k: dict(rho_star={a: round(v, 5) for a, v in d["rho_star"].items()},
                   xau_min=bool(d["xau_min"]), ratio=round(d["ratio"], 3)) for k, d in A8.items()}

# =====================================================================
# A9 — 裾（P3）の頑健性
# =====================================================================
say("\n## A9 — P3（閉場の裾 > 2× 対照・5/6）を 1 点落とし / CI / 頑健尖度で叩く")
def exkurt(x):
    x = np.asarray(x, float); s = x.std(ddof=0)
    return float(np.mean((x - x.mean())**4)/s**4 - 3.0) if s > 0 else float("nan")
def drop_max(x):
    x = np.asarray(x, float); j = int(np.argmax(np.abs(x - x.mean())))
    return np.delete(x, j)
def oct_kurt(x):
    """オクタイル基準の頑健尖度代理（Moors 1988 型・正規で ≈1.233 を 0 に揃える）"""
    q = np.quantile(np.asarray(x, float), [0.125, 0.25, 0.375, 0.625, 0.75, 0.875])
    e1, e2, e3, e5, e6, e7 = q
    return float(((e7 - e5) + (e3 - e1)) / (e6 - e2) - 1.2330) if (e6 - e2) > 0 else float("nan")

WIN2 = {"IS": (T14, T20), "OOS": (T20, TEND)}
say("| 資産 | 窓 | 比(c115 再現) | **1 点落とし後の比** | 比の 90% CI (B=2000) | CI が 1.0 を跨ぐ | オクタイル尖度 閉場/対照 |")
say("|---|---|---|---|---|---|---|")
rng = np.random.default_rng(11511)
hit0 = 0; hit1 = 0; cross = 0; A9 = {}
for a in ASSETS:
    c = CL[a]
    for w, (ta, tb) in WIN2.items():
        sel = (c["ts_f"] >= ta) & (c["ts_f"] < tb)
        rw = np.log(c["P_o"][sel] / c["P_f"][sel])
        Lb = int(round(float(np.median(c["H"][sel])) * 12))
        idx = control_idx(a, ta, tb, Lb)
        ts, cl = D[a]["ts"], D[a]["cl"]
        rc = np.log(cl[idx + Lb] / cl[idx])
        k1, k2 = exkurt(rw), exkurt(rc)
        r0 = k1/k2 if k2 > 0 else float("inf")
        d1, d2 = exkurt(drop_max(rw)), exkurt(drop_max(rc))
        r1 = d1/d2 if d2 > 0 else float("inf")
        bs = np.empty(2000)
        for b in range(2000):
            aa = exkurt(rw[rng.integers(0, len(rw), len(rw))])
            bb = exkurt(rc[rng.integers(0, len(rc), len(rc))])
            bs[b] = aa/bb if bb > 0 else np.nan
        bs = bs[np.isfinite(bs)]
        lo, hi = float(np.quantile(bs, .05)), float(np.quantile(bs, .95))
        ok0 = k1 > 2*k2; ok1 = d1 > 2*d2; cr = (lo <= 1.0 <= hi)
        hit0 += ok0; hit1 += ok1; cross += cr
        A9[f"{a}|{w}"] = dict(ratio=r0, ratio_dropmax=r1, ci=[lo, hi], cross1=bool(cr),
                              ok=bool(ok0), ok_dropmax=bool(ok1),
                              k_closure=k1, k_closure_dropmax=d1,
                              oct_closure=oct_kurt(rw), oct_control=oct_kurt(rc))
        say(f"| {a} | {w} | {r0:.2f}× {'(HIT)' if ok0 else '(miss)'} | **{r1:.2f}× "
            f"{'(HIT)' if ok1 else '(miss)'}** | [{lo:.2f}, {hi:.2f}] | "
            f"{'**YES**' if cr else 'no'} | {oct_kurt(rw):+.3f} / {oct_kurt(rc):+.3f} |")
say(f"\n- 「比 > 2×」のセル数: 元 **{hit0}/6**（c115 は 5/6）→ **最大 1 点を落とすと {hit1}/6**")
say(f"- 比の 90% CI が 1.0 を跨ぐセル = **{cross}/6**")
a9_broken = hit1 <= 3
a9_flag = cross >= 4
say(f"- **A9 判定 = {'**BROKEN**（P3 HIT は単一点が作っている）' if a9_broken else '外れ（1 点落としでも持ちこたえる）'}**"
    f" / CI 欠陥フラグ = {'**発火**（点推定のみで 5/6 と書いた）' if a9_flag else '不発'}")
R["A9"] = dict(cells=A9, hit_orig=int(hit0), hit_dropmax=int(hit1), cross1=int(cross),
               broken=bool(a9_broken), ci_flag=bool(a9_flag))

say(f"\n**実行 {time.time()-t0:.1f} 秒。既存キャッシュの読みのみ・新規 scan なし・MT5 非接続・外部通信なし・発注なし・R 不使用。**")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(OUT.replace(".md", ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("\nwrote", OUT)
