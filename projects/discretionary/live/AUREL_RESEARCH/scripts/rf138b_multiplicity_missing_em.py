# -*- coding: utf-8 -*-
"""
[rf138b] RF3 多重性 / RF4 欠測 vs 事象 / RF5 EM で境界をデータに決めさせる / RF6 entry_time 分布
事前固定: data/rf138_prereg.md    読取のみ
出力: data/rf138b_multiplicity_missing_em.md / .json
"""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf138_common import (DATA, LANES, load_full, make_byday, derive, rho_safe, spearman, pearson, pct)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

SEED = 20261224
FREEZE = "2026-12-24 06:00:00"
B_PERM = 2000
RES = {"freeze": FREEZE, "seed": SEED}

say("# [rf138b] RF3 多重性 / RF4 欠測 vs 事象 / RF5 EM / RF6 entry_time 分布")
say("")
say("事前固定 `data/rf138_prereg.md`・凍結 `%s`・seed %d・読取のみ" % (FREEZE, SEED))
say("")

LANE = {}
for lname, fn in LANES:
    LANE[lname] = load_full(fn, FREEZE)


# ---------------- RF3 多重性 ----------------
def holm(ps):
    o = np.argsort(ps); m = len(ps); adj = np.empty(m)
    run = 0.0
    for r, i in enumerate(o):
        v = (m - r) * ps[i]
        run = max(run, v); adj[i] = min(1.0, run)
    return adj


def bh(ps):
    o = np.argsort(ps); m = len(ps); adj = np.empty(m)
    run = 1.0
    for r in range(m - 1, -1, -1):
        i = o[r]
        v = m * ps[i] / (r + 1)
        run = min(run, v); adj[i] = min(1.0, run)
    return adj


say("## RF3 — 多重性（c138 §11-5 が自分で「手落ち」と認めた箇所）")
say("")
say("c138 が報告した **18 セル（ρ × {R,hold,mfe} × {在,外,全} × 2車線）** と **4 群比較** の p を一式に入れ、")
say("Holm と BH(FDR 0.10) を当てる。p は c138 と同じ量を私が引き直す（ドナー日帰無ではなく**日ブロック置換**")
say("＝ 日ラベルを保ったまま y を日内で入替える保守的版。c138 の p と厳密一致はしないが順序は保つ）。")
say("")

rng = np.random.default_rng(SEED)
cells = []
for lname, fn in LANES:
    S, ROWS = LANE[lname]
    bd = make_byday(S); D = derive(ROWS, bd)
    dl = D["DLOG"]
    X = np.log1p(np.maximum(dl, 0))
    tdays = sorted(set(D["DAY"].tolist()))
    cut = (len(tdays) + 1) // 2
    isd = set(tdays[:cut])
    mIS = np.array([d in isd for d in D["DAY"]])
    for yname in ("R", "HOLD", "MFE"):
        y = D[yname]
        for wname, mw in (("在", mIS), ("外", ~mIS), ("全", np.ones(len(y), bool))):
            m = mw & np.isfinite(X) & np.isfinite(y)
            if m.sum() < 30:
                continue
            r = spearman(X[m], y[m])
            # 置換: 日内で y を入替え（日クラスタを保存）
            days = D["DAY"][m]; xx = X[m]; yy = y[m]
            idx_by = {d: np.where(days == d)[0] for d in set(days.tolist())}
            null = np.empty(B_PERM)
            for b in range(B_PERM):
                y2 = yy.copy()
                for dd, ii in idx_by.items():
                    if len(ii) > 1:
                        y2[ii] = yy[rng.permutation(ii)]
                null[b] = spearman(xx, y2)
            p = float((np.sum(np.abs(null) >= abs(r)) + 1) / (B_PERM + 1))
            cells.append(dict(lane=lname, test="rho(log1p dlog,%s)" % yname, window=wname,
                              stat=r, n=int(m.sum()), p=p))

# 4 群比較: 家族 B − A の平均 R 差（2 車線）と T2 バックフィル再構成（c138 の 4 件）
for lname, fn in LANES:
    S, ROWS = LANE[lname]
    rA = np.array([r["R"] for r in ROWS if r["fam"] == "A"], float)
    rB = np.array([r["R"] for r in ROWS if r["fam"] == "B"], float)
    rC = np.array([r["R"] for r in ROWS if r["fam"] == "C"], float)
    for gn, g in (("B-A", rB), ("C-A", rC)):
        if len(g) < 10 or len(rA) < 10:
            continue
        obs = float(np.mean(g) - np.mean(rA))
        pool = np.concatenate([rA, g]); nb = len(g)
        null = np.empty(B_PERM)
        for b in range(B_PERM):
            pm = rng.permutation(len(pool))
            null[b] = float(np.mean(pool[pm[:nb]]) - np.mean(pool[pm[nb:]]))
        p = float((np.sum(np.abs(null) >= abs(obs)) + 1) / (B_PERM + 1))
        cells.append(dict(lane=lname, test="mean R diff %s" % gn, window="全",
                          stat=obs, n=int(len(g) + len(rA)), p=p))

ps = np.array([c["p"] for c in cells])
ha, ba = holm(ps), bh(ps)
say("検定数 **m = %d**（c138 の 18 + 4 に相当する枠）" % len(cells))
say("")
say("| 車線 | 検定 | 窓 | n | 統計量 | 生 p | Holm p | BH p | Holm(0.10) | BH(0.10) |")
say("|---|---|---|---|---|---|---|---|---|---|")
order = np.argsort(ps)
for i in order:
    c = cells[i]
    say("| %s | %s | %s | %d | %+.4f | %.4f | %.4f | %.4f | %s | %s |" % (
        c["lane"], c["test"], c["window"], c["n"], c["stat"], c["p"], ha[i], ba[i],
        "通過" if ha[i] < 0.10 else "不通過", "通過" if ba[i] < 0.10 else "不通過"))
    c["holm"] = float(ha[i]); c["bh"] = float(ba[i])
say("")
nh = int(np.sum(ha < 0.10)); nbh = int(np.sum(ba < 0.10))
say("**生存: Holm %d / %d ・ BH(0.10) %d / %d**" % (nh, len(cells), nbh, len(cells)))
say("")
RES["RF3"] = dict(m=len(cells), cells=cells, n_holm=nh, n_bh=nbh)


# ---------------- RF4 欠測 vs 事象 ----------------
say("## RF4 — ★建玉化率 15pt 差は「事象」か「欠測」か（c138 §11-4）")
say("")
say("非建玉 setup（`entry_time` 無し）のうち、**決済後フィールド**（R / exit_reason / exit_time / mfe_R / mae_R /")
say("hold_bars / outcome）を**1 つ以上持つ**行を数える。持っていれば「建玉になったが `entry_time` が書かれなかった」。")
say("")
say("| 車線 | 家族 | setup n | 建玉化率 | 非建玉 n | うち決済後フィールドあり | 率 | 片側置換 p vs A |")
say("|---|---|---|---|---|---|---|---|")
RES["RF4"] = {}
for lname, fn in LANES:
    S, ROWS = LANE[lname]
    byfam = {}
    for s in S.values():
        byfam.setdefault(s["fam"], []).append(s)
    base = None
    o = {}
    for fam in ("A", "B", "C", "mid"):
        lst = byfam.get(fam, [])
        if not lst:
            continue
        ent = sum(1 for s in lst if s["has_entry"])
        non = [s for s in lst if not s["has_entry"]]
        ghost = [s for s in non if len(s["post"]) > 0]
        rate = (len(ghost) / len(non)) if non else np.nan
        if fam == "A":
            base = (len(non), len(ghost))
        p = ""
        if fam != "A" and base and base[0] >= 5 and len(non) >= 5:
            a = np.concatenate([np.ones(base[1]), np.zeros(base[0] - base[1])])
            b = np.concatenate([np.ones(len(ghost)), np.zeros(len(non) - len(ghost))])
            pool = np.concatenate([a, b]); nb = len(b)
            obs = b.mean() - a.mean()
            null = np.empty(B_PERM)
            for t in range(B_PERM):
                pm = rng.permutation(len(pool))
                null[t] = pool[pm[:nb]].mean() - pool[pm[nb:]].mean()
            p = "%.4f" % ((np.sum(null >= obs) + 1) / (B_PERM + 1))
        say("| %s | %s | %d | %.1f%% | %d | %d | %s | %s |" % (
            lname, fam, len(lst), 100.0 * ent / len(lst), len(non), len(ghost),
            ("%.1f%%" % (100 * rate)) if np.isfinite(rate) else "—", p))
        o[fam] = dict(n=len(lst), entry_rate=ent / len(lst), n_non=len(non), n_ghost=len(ghost),
                      ghost_rate=(float(rate) if np.isfinite(rate) else None), p_vs_A=p)
    RES["RF4"][lname] = o
say("")
# どのフィールドが幽霊を作っているか
say("非建玉なのに存在するフィールドの内訳（幽霊の正体）:")
say("")
say("| 車線 | 家族 | フィールド | 件数 |")
say("|---|---|---|---|")
for lname, fn in LANES:
    S, ROWS = LANE[lname]
    for fam in ("A", "B", "C"):
        cnt = {}
        for s in S.values():
            if s["fam"] != fam or s["has_entry"]:
                continue
            for q in s["post"]:
                cnt[q] = cnt.get(q, 0) + 1
        for q, v in sorted(cnt.items(), key=lambda kv: -kv[1])[:4]:
            say("| %s | %s | `%s` | %d |" % (lname, fam, q, v))
say("")


# ---------------- RF5 EM ----------------
def gmm1d(x, k, rng, iters=300, restarts=10):
    best = None
    for _ in range(restarts):
        mu = rng.choice(x, k, replace=False).astype(float)
        sd = np.full(k, max(np.std(x) / k, 1e-3))
        w = np.full(k, 1.0 / k)
        ll_prev = -np.inf
        for _it in range(iters):
            lp = np.log(np.maximum(w, 1e-300))[None, :] - 0.5 * np.log(2 * np.pi * np.maximum(sd, 1e-6) ** 2)[None, :] \
                 - 0.5 * ((x[:, None] - mu[None, :]) / np.maximum(sd, 1e-6)[None, :]) ** 2
            mx = lp.max(1, keepdims=True)
            lse = mx[:, 0] + np.log(np.exp(lp - mx).sum(1))
            ll = float(lse.sum())
            g = np.exp(lp - lse[:, None])
            nk = g.sum(0) + 1e-12
            w = nk / len(x)
            mu = (g * x[:, None]).sum(0) / nk
            sd = np.sqrt(np.maximum((g * (x[:, None] - mu[None, :]) ** 2).sum(0) / nk, 1e-6))
            if ll - ll_prev < 1e-7:
                break
            ll_prev = ll
        if best is None or ll > best[0]:
            best = (ll, mu.copy(), sd.copy(), w.copy(), g.copy())
    ll, mu, sd, w, g = best
    npar = 3 * k - 1
    return dict(ll=ll, bic=-2 * ll + npar * np.log(len(x)), aic=-2 * ll + 2 * npar,
                mu=mu, sd=sd, w=w, resp=g, k=k)


say("## RF5 — 家族境界をデータに決めさせる（EM・c138 §11-2）")
say("")
say("`log(δ_log)` に 1 次元ガウス混合（k=1..5・10 ランダム初期化・BIC/AIC で選択）。")
say("")
say("| 車線 | k | logL | BIC | AIC | 成分の中心 exp(μ) 秒 | 重み |")
say("|---|---|---|---|---|---|---|")
RES["RF5"] = {}
for lname, fn in LANES:
    S, ROWS = LANE[lname]
    d = np.array([s["dlog"] for s in S.values() if np.isfinite(s["dlog"]) and s["dlog"] > 0], float)
    x = np.log(d)
    fits = {}
    for k in range(1, 6):
        f = gmm1d(x, k, np.random.default_rng(SEED + k))
        fits[k] = f
        om = np.argsort(f["mu"])
        say("| %s | %d | %.1f | **%.1f** | %.1f | %s | %s |" % (
            lname, k, f["ll"], f["bic"], f["aic"],
            " / ".join("%.0f" % np.exp(f["mu"][i]) for i in om),
            " / ".join("%.2f" % f["w"][i] for i in om)))
    kbest_bic = min(fits, key=lambda k: fits[k]["bic"])
    kbest_aic = min(fits, key=lambda k: fits[k]["aic"])
    say("| %s | **BIC 最良 k=%d / AIC 最良 k=%d** | | | | | |" % (lname, kbest_bic, kbest_aic))
    RES["RF5"][lname] = dict(k_bic=kbest_bic, k_aic=kbest_aic, n=len(x),
                             fits={str(k): dict(ll=f["ll"], bic=f["bic"], aic=f["aic"],
                                                mu=f["mu"].tolist(), sd=f["sd"].tolist(), w=f["w"].tolist())
                                   for k, f in fits.items()})
say("")

# EM ラベル（BIC 最良）での B−A 相当の R 差
say("EM(BIC最良) の事後ラベルで群を切り直し、c138 の「家族 B − A の平均 R 差」を引き直す:")
say("")
say("| 車線 | k | 群（中心秒） | 閉じた建玉 n | 平均 R | vs 最速群の差 | 置換 p |")
say("|---|---|---|---|---|---|---|")
RES["RF5_R"] = {}
for lname, fn in LANES:
    S, ROWS = LANE[lname]
    ids = [s["id"] for s in S.values() if np.isfinite(s["dlog"]) and s["dlog"] > 0]
    d = np.array([S[i]["dlog"] for i in ids], float)
    x = np.log(d)
    k = RES["RF5"][lname]["k_bic"]
    f = gmm1d(x, k, np.random.default_rng(SEED + k))
    lab = f["resp"].argmax(1)
    om = list(np.argsort(f["mu"]))
    lab2idx = {c: om.index(c) for c in range(k)}
    labsorted = np.array([lab2idx[c] for c in lab])
    Rby = {}
    rmap = {r["id"]: r["R"] for r in ROWS}
    for i, tid in enumerate(ids):
        if tid in rmap:
            Rby.setdefault(int(labsorted[i]), []).append(rmap[tid])
    g0 = np.array(Rby.get(0, []), float)
    o = {}
    for gi in sorted(Rby):
        g = np.array(Rby[gi], float)
        if len(g) < 3:
            continue
        diff = float(np.mean(g) - np.mean(g0)) if gi > 0 else 0.0
        p = ""
        if gi > 0 and len(g0) >= 10 and len(g) >= 5:
            pool = np.concatenate([g0, g]); nb = len(g)
            null = np.empty(B_PERM)
            for t in range(B_PERM):
                pm = rng.permutation(len(pool))
                null[t] = float(np.mean(pool[pm[:nb]]) - np.mean(pool[pm[nb:]]))
            p = "%.4f" % ((np.sum(np.abs(null) >= abs(diff)) + 1) / (B_PERM + 1))
        say("| %s | %d | 群%d (%.0f s) | %d | %+.4f | %s | %s |" % (
            lname, k, gi, np.exp(f["mu"][om[gi]]), len(g), float(np.mean(g)),
            ("%+.4f" % diff) if gi > 0 else "—", p))
        o[str(gi)] = dict(center_s=float(np.exp(f["mu"][om[gi]])), n=len(g), meanR=float(np.mean(g)),
                          diff=diff, p=p)
    RES["RF5_R"][lname] = o
say("")


# ---------------- RF6 entry_time 分布 ----------------
say("## RF6 — 「家族はエントリのタイミングから独立」は中央値だけの話か（c138 §11-3）")
say("")
say("`entry_time − break_time` を家族別に分布で比較（2 標本 KS + 置換 p・B=%d）。" % B_PERM)
say("")
say("| 車線 | 家族 | n | p25 | p50 | p75 | IQR | ユニーク値数 | KS vs A | 置換 p |")
say("|---|---|---|---|---|---|---|---|---|---|")
RES["RF6"] = {}


def ks2(a, b):
    aa = np.sort(a); bb = np.sort(b)
    allv = np.concatenate([aa, bb])
    ca = np.searchsorted(aa, allv, side="right") / len(aa)
    cb = np.searchsorted(bb, allv, side="right") / len(bb)
    return float(np.max(np.abs(ca - cb)))


for lname, fn in LANES:
    S, ROWS = LANE[lname]
    byfam = {}
    for s in S.values():
        if s["has_entry"] and s["et"] is not None:
            byfam.setdefault(s["fam"], []).append(float(s["et"] - s["bt"]))
    A = np.array(byfam.get("A", []), float)
    o = {}
    for fam in ("A", "B", "C", "mid"):
        v = np.array(byfam.get(fam, []), float)
        if len(v) < 3:
            continue
        q = np.percentile(v, [25, 50, 75])
        ksv = ""; p = ""
        if fam != "A" and len(A) >= 10 and len(v) >= 5:
            k0 = ks2(A, v)
            pool = np.concatenate([A, v]); nb = len(v)
            null = np.empty(B_PERM)
            for t in range(B_PERM):
                pm = rng.permutation(len(pool))
                null[t] = ks2(pool[pm[nb:]], pool[pm[:nb]])
            ksv = "%.4f" % k0
            p = "%.4f" % ((np.sum(null >= k0) + 1) / (B_PERM + 1))
        say("| %s | %s | %d | %.0f | **%.0f** | %.0f | %.0f | %d | %s | %s |" % (
            lname, fam, len(v), q[0], q[1], q[2], q[2] - q[0], len(np.unique(v)), ksv, p))
        o[fam] = dict(n=len(v), p25=float(q[0]), p50=float(q[1]), p75=float(q[2]),
                      iqr=float(q[2] - q[0]), nuniq=int(len(np.unique(v))), ks=ksv, p=p)
    RES["RF6"][lname] = o
say("")

say("_実行 %.1f 秒・発注ゼロ・本番ファイル無改変・新規 scan ゼロ_" % (time.time() - T0))
open(os.path.join(DATA, "rf138b_multiplicity_missing_em.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


def _clean(o):
    if isinstance(o, float):
        return None if not np.isfinite(o) else o
    if isinstance(o, (np.floating, np.integer)):
        return _clean(float(o))
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    return o


json.dump(_clean(RES), open(os.path.join(DATA, "rf138b_multiplicity_missing_em.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\nwrote data/rf138b_multiplicity_missing_em.{md,json}")
