# -*- coding: utf-8 -*-
"""
c139c — ★最も重大な反証（私の結論に向けて）: MDE80 は「日は交換可能」という仮定の下の数字
AURELIAN 研究レーン cycle139 / 2026-12-24 / 読取のみ

c139 の検出力は、H0 世界を **日ラベルの iid 置換**で作って測った。
もし台帳に**複数日にまたがる持続（レジーム）**があるなら、真の帰無は iid 置換より広く、
私の MDE80 は**楽観的（小さすぎる）**。
検定: H0 世界を **連続 L 日のブロック置換**で作り（ブロック内の並びは保存＝持続を残す）、
本レーンの標準検定（iid 日置換帰無）に掛けて θ=0 の棄却率を測る。
棄却率 > α なら、標準検定は持続の下で**過剰棄却**＝ 帯は狭すぎる。
"""
import os, sys, json, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import DATA, LANES
from rf138_common import load_full, make_byday, derive

T0 = time.time()
RNG = np.random.default_rng(13900)
M_REP = 300
B_NULL = 300
ALPHA = 0.10
BLOCKS = (1, 3, 5, 10)


def daylevel(D):
    days = sorted(set(D["DAY"].tolist()))
    idx = {d: i for i, d in enumerate(days)}
    nd = len(days)
    s = np.zeros(nd); c = np.zeros(nd); hb = [[] for _ in range(nd)]
    for k in range(len(D["DAY"])):
        i = idx[D["DAY"][k]]
        if np.isfinite(D["R"][k]):
            s[i] += D["R"][k]; c[i] += 1
        if np.isfinite(D["HOLD"][k]):
            hb[i].append(D["HOLD"][k])
    med = np.array([np.median(h) if h else np.nan for h in hb])
    return days, s, c, med


def block_perm(nd, L, rng):
    """連続 L 日のブロックを並べ替える（ブロック内の順序は保存）。"""
    starts = list(range(0, nd, L))
    blocks = [np.arange(a, min(a + L, nd)) for a in starts]
    o = rng.permutation(len(blocks))
    return np.concatenate([blocks[i] for i in o])


def test_iid(stat, vals, k, rng, B=B_NULL):
    nd = len(vals[0])
    P = np.argsort(rng.random((B, nd)), axis=1)
    nulls = stat([v[P][:, :k] for v in vals], [v[P][:, k:] for v in vals], axis=1)
    obs = stat([v[:k] for v in vals], [v[k:] for v in vals])
    return (np.sum(np.abs(nulls) >= abs(obs) - 1e-15) + 1) / (B + 1)


def st_mu(g1, g0, axis=None):
    if axis is None:
        return g1[0].sum() / max(g1[1].sum(), 1e-9) - g0[0].sum() / max(g0[1].sum(), 1e-9)
    return g1[0].sum(axis=axis) / np.maximum(g1[1].sum(axis=axis), 1e-9) \
        - g0[0].sum(axis=axis) / np.maximum(g0[1].sum(axis=axis), 1e-9)


def st_med(g1, g0, axis=None):
    if axis is None:
        return float(np.nanmedian(g1[0]) - np.nanmedian(g0[0]))
    return np.nanmedian(g1[0], axis=axis) - np.nanmedian(g0[0], axis=axis)


def main():
    res = {"alpha": ALPHA, "M_rep": M_REP, "B": B_NULL, "lanes": {}}
    for lane, fn in LANES:
        S, ROWS = load_full(fn, freeze="2026-12-24 12:30:00")
        D = derive(ROWS, make_byday(S))
        days, s, c, med = daylevel(D)
        nd = len(days); k = nd // 2
        row = {"n_days": nd}
        for L in BLOCKS:
            hm, hh = 0, 0
            for _ in range(M_REP):
                o = block_perm(nd, L, RNG)
                hm += (test_iid(st_mu, (s[o], c[o]), k, RNG) < ALPHA)
                hh += (test_iid(st_med, (med[o],), k, RNG) < ALPHA)
            row[f"L{L}"] = dict(muR=hm / M_REP, medHold=hh / M_REP)
            print(f"[{time.time()-T0:6.1f}s] {lane} L={L:2d} muR={hm/M_REP:.3f} medHold={hh/M_REP:.3f}",
                  flush=True)
        res["lanes"][lane] = row
    out = os.path.join(DATA, "c139c_blockdep.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1, default=str)
    print(f"[{time.time()-T0:6.1f}s] wrote {out}")


if __name__ == "__main__":
    main()
