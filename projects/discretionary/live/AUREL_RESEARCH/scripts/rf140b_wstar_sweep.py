# -*- coding: utf-8 -*-
"""
[rf140b] T2: c140 の見出し「連続集中で scan は標準の 0.509 倍（P2 HIT）」を壊す
事前固定: data/rf140_prereg.md B2

攻撃点: c140 の形 B は `w* = round(0.10*K) = 7`。事前固定の窓集合 W={3,7,14,30} に
**ちょうど w*=7 が入っている**。これは「真の幅を当てている」状態で、scan はほぼ oracle になる。
⇒ w_true を W の内外に掃引して、合格線 0.70 が窓集合依存かを測る。

付随: H190（W'={4,5,7,10,14,21,30}）/ 非自己正規化・分布自由な符号検定が
      集中注入で劣化するか（c140「自己正規化を使う限り」の限定句の検査）。

読取のみ・発注ゼロ・MT5 非接続・書込は AUREL_RESEARCH/data のみ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, DATA, LANES

FREEZE = "2026-12-24 12:30:00"
SEED = 20261225
W_C140 = (3, 7, 14, 30)          # c140 の事前固定
W_H190 = (4, 5, 7, 10, 14, 21, 30)
CGRID = (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0)   # c140 の格子 + 3.5/5.0（未到達を減らす）
M_REP = 300                      # ★c140 は 200（prereg は 240）。本レーンは 300 に上げる（申告）
B_NULL = 400
ALPHA = 0.10

t0 = time.time()


def win_max(Sfl, N, widths):
    Z = np.concatenate([np.zeros((Sfl.shape[0], 1)), np.cumsum(Sfl, axis=1)], axis=1)
    best = None
    for w in widths:
        if w > Sfl.shape[1]:
            continue
        d = Z[:, w:] - Z[:, :-w]
        m = d.max(axis=1)
        best = m if best is None else np.maximum(best, m)
    return best / N


def lane_days(tag, fn):
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    R, DAYS = o["R"], o["DAY"]
    ok = np.isfinite(R); R, DAYS = R[ok], DAYS[ok]
    tdays = sorted(set(DAYS.tolist())); idx = {d: i for i, d in enumerate(tdays)}
    g = np.array([idx[d] for d in DAYS], int); K = len(tdays)
    S = np.zeros(K); nd = np.zeros(K)
    np.add.at(S, g, R); np.add.at(nd, g, 1.0)
    return dict(tag=tag, n=len(R), K=K, S=S, nd=nd, tdays=tdays,
                N=float(np.sqrt((S ** 2).sum())), meanR=float(R.mean()))


LANE = {t: lane_days(t, f) for t, f in LANES}
L = LANE["M5"]
print(f"[G0] M5 n={L['n']} K={L['K']} N={L['N']:.4f}")


def inject_B(L, theta, wstar, rng):
    K, nd = L["K"], L["nd"]
    d = np.zeros(K); mask = np.zeros(K, bool)
    p = rng.integers(0, K - wstar + 1)
    sel = np.arange(p, p + wstar)
    nw = nd[sel].sum()
    if nw > 0:
        d[sel] = theta * nd[sel] / nw
    mask[sel] = True
    return d, mask


def pval(obs, null):
    return (np.sum(null >= obs) + 1.0) / (len(null) + 1.0)


def power_cell(L, c, wstar, widths, M, B, rng):
    S0 = L["S"]; K = L["K"]; theta = c * L["N"]
    hit = dict(mean=0, scan=0, oracle=0, sign=0)
    for _ in range(M):
        eta = rng.integers(0, 2, size=K) * 2 - 1
        Sh = eta * S0
        d, mask = inject_B(L, theta, wstar, rng)
        Sh = Sh + d
        N = float(np.sqrt((Sh ** 2).sum()))
        eps = rng.integers(0, 2, size=(B, K)) * 2 - 1
        Sfl = eps * Sh[None, :]
        o = dict(mean=Sh.sum() / N, scan=float(win_max(Sh[None, :], N, widths)[0]),
                 oracle=Sh[mask].sum() / N, sign=float(np.sign(Sh).sum()))
        nu = dict(mean=Sfl.sum(axis=1) / N, scan=win_max(Sfl, N, widths),
                  oracle=Sfl[:, mask].sum(axis=1) / N, sign=np.sign(Sfl).sum(axis=1))
        for k in hit:
            if pval(o[k], nu[k]) < ALPHA:
                hit[k] += 1
    return {k: hit[k] / M for k in hit}


def mde80(cs, rates):
    for i, r in enumerate(rates):
        if r >= 0.80:
            if i == 0:
                return float(cs[0])
            r0, r1 = rates[i - 1], r
            if r1 == r0:
                return float(cs[i])
            return float(cs[i - 1] + (cs[i] - cs[i - 1]) * (0.80 - r0) / (r1 - r0))
    return None


# ---------------- B2 本体: w_true 掃引（W は c140 のまま固定） ----------------
print("\n=== B2: w_true 掃引（M5・形 B・W={3,7,14,30} 固定・M=300） ===")
WT = (3, 4, 5, 6, 7, 8, 10, 14, 21, 30)
SWEEP = {}
for wt in WT:
    rng = np.random.default_rng(SEED + wt)
    rows = []
    for c in CGRID:
        r = power_cell(L, c, wt, W_C140, M_REP, B_NULL, rng)
        rows.append(dict(c=c, **r))
    md = {k: mde80(CGRID, [x[k] for x in rows]) for k in ("mean", "scan", "oracle", "sign")}
    rat = (md["scan"] / md["mean"]) if (md["scan"] and md["mean"]) else None
    rao = (md["scan"] / md["oracle"]) if (md["scan"] and md["oracle"]) else None
    SWEEP[wt] = dict(grid=rows, mde80_c=md, ratio_scan_mean=rat, ratio_scan_oracle=rao,
                     in_W=(wt in W_C140))
    print(f"  w_true={wt:2d} {'[W内]' if wt in W_C140 else '[W外]'}  "
          f"mean={md['mean']} scan={md['scan']} oracle={md['oracle']}  "
          f"scan/mean={('%.3f' % rat) if rat else 'n/a'}  "
          f"scan/oracle={('%.3f' % rao) if rao else 'n/a'}   [{time.time()-t0:.1f}s]")

inW = [SWEEP[w]["ratio_scan_mean"] for w in WT if w in W_C140]
outW = [SWEEP[w]["ratio_scan_mean"] for w in WT if w not in W_C140]
inW_v = [x for x in inW if x is not None]; outW_v = [x for x in outW if x is not None]
# 未到達(None)の扱い: scan が未到達なら比は +∞（= 0.70 超え）として数える
out_fail = sum(1 for w in WT if w not in W_C140
               and (SWEEP[w]["ratio_scan_mean"] is None or SWEEP[w]["ratio_scan_mean"] > 0.70))
out_n = len([w for w in WT if w not in W_C140])
B2_verdict = ("BROKEN(窓集合依存)" if out_fail > out_n / 2
              else ("SURVIVED" if out_fail <= 0.2 * out_n else "INCONCLUSIVE"))
print(f"  => W内 中央値 {np.median(inW_v):.3f} (n={len(inW_v)}) / W外 中央値 "
      f"{np.median(outW_v):.3f} (n={len(outW_v)}) | W外で 0.70 超え {out_fail}/{out_n} -> {B2_verdict}")

# ---------------- H190: 窓集合を 2^(-minW) < α に直す ----------------
print("\n=== H190: W'={4,5,7,10,14,21,30}（w=3 を外す）で P2/P4 を測り直す ===")
H190 = {}
for label, widths in (("W_c140", W_C140), ("W_h190", W_H190)):
    rng = np.random.default_rng(SEED + 7)
    rows = []
    for c in CGRID:
        r = power_cell(L, c, 7, widths, M_REP, B_NULL, rng)
        rows.append(dict(c=c, **r))
    md = {k: mde80(CGRID, [x[k] for x in rows]) for k in ("mean", "scan", "oracle", "sign")}
    H190[label] = dict(widths=list(widths), grid=rows, mde80_c=md,
                       P2_ratio=(md["scan"] / md["mean"]) if (md["scan"] and md["mean"]) else None,
                       P4_ratio=(md["scan"] / md["oracle"]) if (md["scan"] and md["oracle"]) else None)
    print(f"  {label}: scan={md['scan']} mean={md['mean']} oracle={md['oracle']} | "
          f"P2={H190[label]['P2_ratio']} P4={H190[label]['P4_ratio']}  [{time.time()-t0:.1f}s]")

# ---------------- 付随: 符号検定（非自己正規化・分布自由）も集中で劣化するか ----------------
print("\n=== 付随: 「自己正規化を使う限り」の限定句の検査（符号検定 Σsign(S_d)） ===")
SIGN = {}
for shape in ("A", "B", "C"):
    rng = np.random.default_rng(SEED + 99)
    rows = []
    for c in CGRID:
        S0 = L["S"]; K = L["K"]; theta = c * L["N"]
        hit_m = hit_s = 0
        for _ in range(M_REP):
            eta = rng.integers(0, 2, size=K) * 2 - 1
            Sh = eta * S0
            if shape == "A":
                d = theta * L["nd"] / L["n"]
            elif shape == "B":
                d, _m = inject_B(L, theta, 7, rng)
            else:
                sel = rng.choice(K, size=7, replace=False)
                d = np.zeros(K); nw = L["nd"][sel].sum()
                if nw > 0:
                    d[sel] = theta * L["nd"][sel] / nw
            Sh = Sh + d
            N = float(np.sqrt((Sh ** 2).sum()))
            eps = rng.integers(0, 2, size=(B_NULL, K)) * 2 - 1
            Sfl = eps * Sh[None, :]
            if pval(Sh.sum() / N, Sfl.sum(axis=1) / N) < ALPHA:
                hit_m += 1
            if pval(float(np.sign(Sh).sum()), np.sign(Sfl).sum(axis=1)) < ALPHA:
                hit_s += 1
        rows.append(dict(c=c, mean=hit_m / M_REP, sign=hit_s / M_REP))
    md = {k: mde80(CGRID, [x[k] for x in rows]) for k in ("mean", "sign")}
    SIGN[shape] = dict(grid=rows, mde80_c=md)
    print(f"  shape {shape}: T_mean MDE80={md['mean']} | 符号検定 MDE80={md['sign']}  [{time.time()-t0:.1f}s]")

out = dict(meta=dict(freeze=FREEZE, seed=SEED, M=M_REP, B=B_NULL, cgrid=list(CGRID),
                     W_c140=list(W_C140), W_h190=list(W_H190), alpha=ALPHA,
                     secs=round(time.time() - t0, 1)),
           lane=dict(n=L["n"], K=L["K"], N=L["N"]),
           B2=dict(sweep={str(k): v for k, v in SWEEP.items()},
                   median_inW=float(np.median(inW_v)) if inW_v else None,
                   median_outW=float(np.median(outW_v)) if outW_v else None,
                   out_fail=out_fail, out_n=out_n, verdict=B2_verdict),
           H190=H190, SIGN=SIGN)
with open(os.path.join(DATA, "rf140b_wstar_sweep.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {time.time()-t0:.1f}s -> data/rf140b_wstar_sweep.json")
