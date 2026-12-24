# -*- coding: utf-8 -*-
"""
c139b — ★事前固定の反証 C1（注入の形への依存）＋ ★事前固定外・探索: Δρ チャネル
AURELIAN 研究レーン cycle139 / 2026-12-24 / 読取のみ

C1（事前固定・prereg §6）: 同じ「平均 θ」でも、(a) 一様 / (b) 取引の 10% に 10θ /
  (c) 日の 10% に 10θ では MDE80 が変わるか。変わるなら MDE80 は注入モデルの関数。
C2（★事前固定外・探索・結果を見てから足した。確認ではなく記述として読む）:
  **Δρ チャネル** ＝ 2 群間の ρ(gap,hold) の差。本レーンが「在で出た・外で消えた」と
  言うときに実際に使っている推定量。rf138 はこれが α=1 でも不発だと実測した。
"""
import os, sys, json, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import DATA, LANES, rankdata, pearson, spearman
from rf138_common import load_full, make_byday, derive
from c139_power_map import ndtri, mde80, FREEZE, ALPHA, NBIN

T0 = time.time()
RNG = np.random.default_rng(1390)
M_REP = 120
B_NULL = 300
B_NULL_RHO = 200
COST_GATE_R = 0.0732   # c80: 固定 USD オーバーヘッド (spread 0.16 + FEED_TOL 0.10) の R 換算


def rank_fast(a):
    """rf137_common.rankdata と数値的に同一（同点は平均順位）だが完全ベクトル化。"""
    a = np.asarray(a, float); n = len(a)
    o = np.argsort(a, kind="mergesort"); r = np.empty(n); r[o] = np.arange(1, n + 1, dtype=float)
    u, inv, cnt = np.unique(a, return_inverse=True, return_counts=True)
    s = np.zeros(len(u)); np.add.at(s, inv, r)
    return (s / cnt)[inv]


def sp_fast(x, y):
    rx, ry = rank_fast(x), rank_fast(y)
    cx, cy = rx - rx.mean(), ry - ry.mean()
    d = np.sqrt((cx * cx).sum() * (cy * cy).sum())
    return 0.0 if d == 0 else float((cx * cy).sum() / d)


def load(lane_name):
    for lane, fn in LANES:
        if lane != lane_name:
            continue
        S, ROWS = load_full(fn, freeze=FREEZE)
        D = derive(ROWS, make_byday(S))
        return D
    raise KeyError(lane_name)


# ================= C1: 注入の形 =================
def c1_shape(D, rng):
    """CH-muR を 3 つの注入形で。θ は常に『処置群の平均シフト』で測る。"""
    days = sorted(set(D["DAY"].tolist()))
    didx = np.array([days.index(d) for d in D["DAY"]], int)
    R = D["R"].copy()
    ok = np.isfinite(R)
    R = R[ok]; didx = didx[ok]
    nd = len(days); k = nd // 2
    grid = [0.0, 0.05, 0.10, 0.20, 0.30, 0.50, 0.75, 1.00]
    out = {}
    for shape in ("uniform", "trade10", "day10"):
        rates = []
        for th in grid:
            hit = 0
            for _ in range(M_REP):
                o = rng.permutation(nd)
                newpos = np.empty(nd, int); newpos[o] = np.arange(nd)
                pos = newpos[didx]                 # 置換後の日の位置
                treated = pos < k
                r2 = R.copy()
                if th > 0 and treated.sum() > 0:
                    if shape == "uniform":
                        r2[treated] += th
                    elif shape == "trade10":
                        ti = np.where(treated)[0]
                        m = max(1, int(round(0.10 * len(ti))))
                        pick = rng.choice(ti, size=m, replace=False)
                        r2[pick] += th * len(ti) / m          # 処置群の平均シフトを θ に揃える
                    else:
                        tdpos = np.unique(pos[treated])
                        m = max(1, int(round(0.10 * len(tdpos))))
                        pick = set(rng.choice(tdpos, size=m, replace=False).tolist())
                        sel = np.array([p in pick for p in pos], bool) & treated
                        if sel.sum() == 0:
                            continue
                        r2[sel] += th * treated.sum() / sel.sum()
                # 日単位集計 → 日ラベル置換検定
                s = np.zeros(nd); c = np.zeros(nd)
                np.add.at(s, pos, r2); np.add.at(c, pos, 1.0)
                obs = s[:k].sum() / max(c[:k].sum(), 1e-9) - s[k:].sum() / max(c[k:].sum(), 1e-9)
                P = np.argsort(rng.random((B_NULL, nd)), axis=1)
                sp, cp = s[P], c[P]
                nulls = sp[:, :k].sum(1) / np.maximum(cp[:, :k].sum(1), 1e-9) \
                    - sp[:, k:].sum(1) / np.maximum(cp[:, k:].sum(1), 1e-9)
                p = (np.sum(np.abs(nulls) >= abs(obs) - 1e-15) + 1) / (B_NULL + 1)
                hit += (p < ALPHA)
            rates.append(hit / M_REP)
        out[shape] = dict(grid=grid, rates=rates, mde80=mde80(grid, rates))
        print(f"[{time.time()-T0:6.1f}s] C1 {shape:8s} rates={[round(x,2) for x in rates]} "
              f"MDE80={out[shape]['mde80']}", flush=True)
    return out


# ================= C2: Δρ チャネル（事前固定外） =================
def c2_drho(D, rng, tag):
    m = np.isfinite(D["GAP"]) & np.isfinite(D["HOLD"])
    gap, hold, day = D["GAP"][m], D["HOLD"][m], D["DAY"][m]
    days = sorted(set(day.tolist()))
    didx = np.array([days.index(d) for d in day], int)
    nd = len(days); k = nd // 2
    n = len(gap)
    zx = ndtri(rankdata(gap) / (n + 1.0))
    ysort = np.sort(hold)
    grid = [0.0, 0.10, 0.20, 0.30, 0.40, 0.55, 0.70, 0.85]
    rates, realized = [], []
    for lam in grid:
        hit = 0; dd = []
        for _ in range(M_REP):
            o = rng.permutation(nd)
            newpos = np.empty(nd, int); newpos[o] = np.arange(nd)
            pos = newpos[didx]
            treated = pos < k
            # 全体を無情報にしてから、処置群にだけ λ の依存を注入
            zy = rng.standard_normal(n)
            if lam > 0:
                zy[treated] = lam * zx[treated] + np.sqrt(1 - lam * lam) * rng.standard_normal(treated.sum())
            order = np.argsort(zy)
            y2 = np.empty(n); y2[order] = ysort
            g1, g0 = treated, ~treated
            obs = sp_fast(gap[g1], y2[g1]) - sp_fast(gap[g0], y2[g0])
            dd.append(obs)
            nulls = np.empty(B_NULL_RHO)
            for b in range(B_NULL_RHO):
                pp = rng.permutation(nd)
                np2 = np.empty(nd, int); np2[pp] = np.arange(nd)
                q = np2[didx] < k
                nulls[b] = sp_fast(gap[q], y2[q]) - sp_fast(gap[~q], y2[~q])
            p = (np.sum(np.abs(nulls) >= abs(obs) - 1e-15) + 1) / (B_NULL_RHO + 1)
            hit += (p < ALPHA)
        rates.append(hit / M_REP); realized.append(float(np.mean(np.abs(dd))))
        print(f"[{time.time()-T0:6.1f}s] C2 {tag} lam={lam:.2f} |dRho|={realized[-1]:.3f} "
              f"rate={rates[-1]:.2f}", flush=True)
    return dict(grid=grid, rates=rates, realized_dRho=realized,
                mde80_dRho=mde80(realized, rates), mde80_lambda=mde80(grid, rates))


def main():
    res = {"freeze": FREEZE, "cost_gate_R": COST_GATE_R, "M_rep": M_REP}
    D5 = load("M5")
    res["C1_M5full"] = c1_shape(D5, RNG)
    res["C2_dRho_M5full"] = c2_drho(D5, RNG, "M5")
    D15 = load("M15")
    res["C2_dRho_M15full"] = c2_drho(D15, RNG, "M15")
    out = os.path.join(DATA, "c139b_shape_and_drho.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1, default=str)
    print(f"[{time.time()-T0:6.1f}s] wrote {out}")


if __name__ == "__main__":
    main()
