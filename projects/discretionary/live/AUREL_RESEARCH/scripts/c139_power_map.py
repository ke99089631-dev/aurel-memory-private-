# -*- coding: utf-8 -*-
"""
c139 — 【探索】検証台の「決着可能域」の地図: 推定量チャネル別 MDE80（注入型の陽性対照）
AURELIAN 研究レーン cycle139 / 2026-12-24 / 読取のみ・新規 scan ゼロ・既存台帳のみ

事前固定: data/c139_prereg.md（本スクリプトを書く前に保存済み）
"""
import os, sys, json, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import DATA, LANES, daybase, rankdata, pearson, spearman
from rf138_common import load_full, make_byday, derive

T0 = time.time()
FREEZE = "2026-12-24 12:30:00"
RNG = np.random.default_rng(139)
B_NULL = 300
M_REP = 120
ALPHA = 0.10
NBIN = 8

GRID = {
    "CH-rho":     [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40],
    "CH-muR":     [0.0, 0.05, 0.10, 0.20, 0.30, 0.50, 0.75],
    "CH-medHold": [0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0],
    "CH-prop":    [0.0, 2.0, 5.0, 10.0, 15.0, 20.0, 30.0],
}


# ---------------- 部分母数の構築 ----------------
def build_subsets():
    out = {}
    for lane, fn in LANES:
        S, ROWS = load_full(fn, freeze=FREEZE)
        byday = make_byday(S)
        D = derive(ROWS, byday)
        tdays = sorted(set(D["DAY"].tolist()))
        cut = (len(tdays) + 1) // 2
        isd = set(tdays[:cut])
        mIS = np.array([d in isd for d in D["DAY"]])
        # 検出側（建玉化率用）: 日 -> (検出数, 建玉数)
        det = {}
        for s in S.values():
            a = det.setdefault(s["day"], [0, 0])
            a[0] += 1
            a[1] += 1 if s["has_entry"] else 0
        specs = [(f"{lane}-full", np.ones(len(D["DAY"]), bool))]
        if lane == "M5":
            specs += [("M5-IS", mIS), ("M5-OOS", ~mIS)]
        for name, msk in specs:
            days = sorted(set(D["DAY"][msk].tolist()))
            out[name] = dict(lane=lane, days=days, D={k: (v[msk] if isinstance(v, np.ndarray) else v)
                                                      for k, v in D.items()},
                             det=np.array([det.get(d, [0, 0])[0] for d in days], float),
                             ent=np.array([det.get(d, [0, 0])[1] for d in days], float))
    return out


# ---------------- 日単位の集計（群チャネル用） ----------------
def daylevel(sub):
    D = sub["D"]; days = sub["days"]
    idx = {d: i for i, d in enumerate(days)}
    nd = len(days)
    s_R = np.zeros(nd); c_R = np.zeros(nd)
    med_h = np.full(nd, np.nan)
    hold_by_day = [[] for _ in range(nd)]
    for k in range(len(D["DAY"])):
        i = idx[D["DAY"][k]]
        if np.isfinite(D["R"][k]):
            s_R[i] += D["R"][k]; c_R[i] += 1
        if np.isfinite(D["HOLD"][k]):
            hold_by_day[i].append(D["HOLD"][k])
    for i in range(nd):
        if hold_by_day[i]:
            med_h[i] = float(np.median(hold_by_day[i]))
    return dict(days=days, s_R=s_R, c_R=c_R, med_h=med_h,
                det=sub["det"], ent=sub["ent"], hold_by_day=hold_by_day)


def perm_matrix(nd, k, B, rng):
    """B × nd の順序行列。各行の先頭 k 列が群1。"""
    return np.argsort(rng.random((B, nd)), axis=1)


def test_group(stat_fn, vals, k, rng, B=B_NULL):
    """vals = 日単位の量（tuple of arrays）。観測 = 先頭 k 日 vs 残り。"""
    nd = len(vals[0])
    obs = stat_fn([v[:k] for v in vals], [v[k:] for v in vals])
    P = perm_matrix(nd, k, B, rng)
    nulls = np.empty(B)
    pv = [v[P] for v in vals]              # B × nd
    g1 = [v[:, :k] for v in pv]
    g0 = [v[:, k:] for v in pv]
    nulls = stat_fn(g1, g0, axis=1)
    p = (np.sum(np.abs(nulls) >= abs(obs) - 1e-15) + 1) / (B + 1)
    return obs, float(p)


def st_mean_ratio(g1, g0, axis=None):
    """平均 R 差: g=(s,c)。"""
    if axis is None:
        return g1[0].sum() / max(g1[1].sum(), 1e-9) - g0[0].sum() / max(g0[1].sum(), 1e-9)
    return g1[0].sum(axis=axis) / np.maximum(g1[1].sum(axis=axis), 1e-9) \
        - g0[0].sum(axis=axis) / np.maximum(g0[1].sum(axis=axis), 1e-9)


def st_median(g1, g0, axis=None):
    if axis is None:
        return float(np.nanmedian(g1[0]) - np.nanmedian(g0[0]))
    return np.nanmedian(g1[0], axis=axis) - np.nanmedian(g0[0], axis=axis)


def st_prop(g1, g0, axis=None):
    if axis is None:
        return 100.0 * (g1[0].sum() / max(g1[1].sum(), 1e-9) - g0[0].sum() / max(g0[1].sum(), 1e-9))
    return 100.0 * (g1[0].sum(axis=axis) / np.maximum(g1[1].sum(axis=axis), 1e-9)
                    - g0[0].sum(axis=axis) / np.maximum(g0[1].sum(axis=axis), 1e-9))


# ---------------- CH-rho ----------------
def ndtri(u):
    """標準正規の分位点（Acklam 有理近似・|err| < 1.15e-9）。scipy 非依存。"""
    u = np.asarray(u, float)
    a = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00)
    b = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00)
    pl, ph = 0.02425, 1 - 0.02425
    out = np.empty_like(u)
    lo = u < pl; hi = u > ph; mid = ~(lo | hi)
    q = np.sqrt(-2 * np.log(np.clip(u[lo], 1e-300, None)))
    out[lo] = (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = np.sqrt(-2 * np.log(np.clip(1 - u[hi], 1e-300, None)))
    out[hi] = -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = u[mid] - 0.5; r = q * q
    out[mid] = (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / \
               (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)
    return out


def rho_setup(sub):
    D = sub["D"]
    m = np.isfinite(D["GAP"]) & np.isfinite(D["HOLD"]) & np.isfinite(D["CLK"])
    x = D["GAP"][m]; y = D["HOLD"][m]; c = D["CLK"][m]
    b = np.minimum((c / (86400.0 / NBIN)).astype(int), NBIN - 1)
    bins = [np.where(b == bb)[0] for bb in np.unique(b)]
    n = len(x)
    rx = rankdata(x)
    zx = ndtri(rx / (n + 1.0))
    return dict(x=x, y=y, rx=rx, zx=zx, bins=bins, n=n)


def rho_power(rs, lam, rng, B=B_NULL):
    """1 replicate: コピュラ注入 → 本レーンの clock ビン内シャッフル帰無で両側 p。"""
    n = rs["n"]
    eps = rng.standard_normal(n)
    zy = lam * rs["zx"] + np.sqrt(max(1.0 - lam * lam, 0.0)) * eps
    order = np.argsort(zy)
    ynew = np.empty(n)
    ynew[order] = np.sort(rs["y"])          # 周辺分布を厳密保存（tie 込み）
    ry = rankdata(ynew)
    cx = rs["rx"] - rs["rx"].mean()
    obs = float((cx * (ry - ry.mean())).sum() / np.sqrt((cx ** 2).sum() * ((ry - ry.mean()) ** 2).sum()))
    # 帰無: ビン内で ry をシャッフル
    idx = np.tile(np.arange(n), (B, 1))
    for ib in rs["bins"]:
        if len(ib) > 1:
            o = np.argsort(rng.random((B, len(ib))), axis=1)
            idx[:, ib] = ib[o]
    RY = ry[idx]
    RYc = RY - RY.mean(axis=1, keepdims=True)
    num = RYc @ cx
    den = np.sqrt((RYc ** 2).sum(axis=1) * (cx ** 2).sum())
    nulls = num / np.maximum(den, 1e-12)
    p = (np.sum(np.abs(nulls) >= abs(obs) - 1e-15) + 1) / (B + 1)
    return obs, float(p)


# ---------------- MDE80 ----------------
def mde80(thetas, rates):
    for i in range(1, len(thetas)):
        if rates[i] >= 0.80:
            t0, t1, r0, r1 = thetas[i - 1], thetas[i], rates[i - 1], rates[i]
            if r1 == r0:
                return float(t1)
            return float(t0 + (0.80 - r0) * (t1 - t0) / (r1 - r0))
    return None


def main():
    subs = build_subsets()
    res = {"freeze": FREEZE, "B_null": B_NULL, "M_rep": M_REP, "alpha": ALPHA, "subsets": {}, "observed": {}}

    # ---- 実データの観測効果（参照用） ----
    for name, sub in subs.items():
        D = sub["D"]
        dl = daylevel(sub)
        k = len(dl["days"]) // 2
        ob = {}
        m = np.isfinite(D["GAP"]) & np.isfinite(D["HOLD"])
        ob["rho_gap_hold"] = float(spearman(D["GAP"][m], D["HOLD"][m])) if m.sum() > 30 else None
        m2 = np.isfinite(D["N"]) & np.isfinite(D["HOLD"])
        ob["rho_N_hold"] = float(spearman(D["N"][m2], D["HOLD"][m2])) if m2.sum() > 30 else None
        ob["muR_half_diff"] = float(st_mean_ratio([dl["s_R"][:k], dl["c_R"][:k]], [dl["s_R"][k:], dl["c_R"][k:]]))
        ob["medHold_half_diff"] = float(st_median([dl["med_h"][:k]], [dl["med_h"][k:]]))
        ob["prop_half_diff_pp"] = float(st_prop([dl["ent"][:k], dl["det"][:k]], [dl["ent"][k:], dl["det"][k:]]))
        ob["n_trades"] = int(np.isfinite(D["R"]).sum())
        ob["n_days"] = int(len(dl["days"]))
        ob["n_det"] = int(dl["det"].sum())
        ob["mean_R"] = float(np.nanmean(D["R"]))
        ob["sd_R"] = float(np.nanstd(D["R"], ddof=1))
        ob["med_hold"] = float(np.nanmedian(D["HOLD"]))
        res["observed"][name] = ob

    # ---- 検出力曲線 ----
    for name, sub in subs.items():
        dl = daylevel(sub)
        nd = len(dl["days"]); k = nd // 2
        rs = rho_setup(sub)
        cell = {"n_trades": res["observed"][name]["n_trades"], "n_days": nd,
                "n_det": int(dl["det"].sum()), "n_rho": rs["n"], "curves": {}, "mde80": {},
                "realized_theta": {}}

        # CH-rho
        rates, realized = [], []
        for lam in GRID["CH-rho"]:
            r = RNG.spawn(1)[0]
            hit = 0; rr = []
            for _ in range(M_REP):
                obs, p = rho_power(rs, lam, r)
                rr.append(obs)
                hit += (p < ALPHA)
            rates.append(hit / M_REP); realized.append(float(np.mean(np.abs(rr))))
        cell["curves"]["CH-rho"] = rates
        cell["realized_theta"]["CH-rho"] = realized
        cell["mde80"]["CH-rho"] = mde80(realized, rates)
        cell["mde80_lambda"] = mde80(GRID["CH-rho"], rates)

        # 群チャネル（日単位）
        for ch in ("CH-muR", "CH-medHold", "CH-prop"):
            rates = []
            for th in GRID[ch]:
                r = RNG.spawn(1)[0]
                hit = 0
                for _ in range(M_REP):
                    o = r.permutation(nd)               # H0 の世界を作る（日ラベルを崩す）
                    if ch == "CH-muR":
                        s = dl["s_R"][o].copy(); c = dl["c_R"][o].copy()
                        s[:k] += th * c[:k]
                        _, p = test_group(st_mean_ratio, (s, c), k, r)
                    elif ch == "CH-medHold":
                        mh = dl["med_h"][o].copy()
                        mh[:k] += th
                        _, p = test_group(st_median, (mh,), k, r)
                    else:
                        e = dl["ent"][o].copy(); n_ = dl["det"][o].copy()
                        e[:k] = np.clip(np.round(e[:k] + th / 100.0 * n_[:k]), 0, n_[:k])
                        _, p = test_group(st_prop, (e, n_), k, r)
                    hit += (p < ALPHA)
                rates.append(hit / M_REP)
            cell["curves"][ch] = rates
            cell["mde80"][ch] = mde80(GRID[ch], rates)

        res["subsets"][name] = cell
        print(f"[{time.time()-T0:6.1f}s] {name:9s} n={cell['n_trades']:4d} d={nd:3d} "
              f"rho={cell['mde80']['CH-rho']} muR={cell['mde80']['CH-muR']} "
              f"medH={cell['mde80']['CH-medHold']} prop={cell['mde80']['CH-prop']}", flush=True)

    # ---- P1: べき乗則の外挿 ----
    base = res["subsets"]["M5-full"]
    p1 = {}
    for name in ("M5-IS", "M5-OOS", "M15-full"):
        c = res["subsets"][name]
        row = {}
        for ch in ("CH-rho", "CH-muR", "CH-medHold", "CH-prop"):
            b, o = base["mde80"][ch], c["mde80"][ch]
            if b is None or o is None:
                row[ch] = dict(obs=o, pred_a=None, pred_b=None, hit=False, note="MDE80 未到達")
                continue
            na = base["n_trades"] if ch != "CH-prop" else base["n_det"]
            nb = c["n_trades"] if ch != "CH-prop" else c["n_det"]
            pa = b * np.sqrt(na / max(nb, 1))
            pb = b * np.sqrt(base["n_days"] / max(c["n_days"], 1))
            ra, rb = pa / o, pb / o
            row[ch] = dict(obs=o, pred_a=float(pa), pred_b=float(pb), ratio_a=float(ra), ratio_b=float(rb),
                           hit_a=bool(0.75 <= ra <= 1.333), hit_b=bool(0.75 <= rb <= 1.333),
                           hit=bool(0.75 <= ra <= 1.333 or 0.75 <= rb <= 1.333))
        p1[name] = row
    res["P1"] = p1
    nh = sum(1 for nm in p1 for ch in p1[nm] if p1[nm][ch].get("hit"))
    res["P1_hits"] = nh
    res["P1_verdict"] = "PASS" if nh >= 9 else "FAIL"

    # ---- P2: 校正カナリア（θ=0 の棄却率） ----
    res["P2"] = {nm: {ch: res["subsets"][nm]["curves"][ch][0] for ch in res["subsets"][nm]["curves"]}
                 for nm in res["subsets"]}

    out = os.path.join(DATA, "c139_power_map.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1, default=str)
    print(f"[{time.time()-T0:6.1f}s] wrote {out}  P1 hits={nh}/12 -> {res['P1_verdict']}")


if __name__ == "__main__":
    main()
