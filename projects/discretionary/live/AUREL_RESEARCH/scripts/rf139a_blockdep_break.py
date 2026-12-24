# -*- coding: utf-8 -*-
"""
rf139a — 反証レーン / 標的 = c139 §5「5 日ブロック帰無で実現サイズ 0.218 ＝ 日は交換可能でない」
AURELIAN 反証レーン rf139 / 2026-12-24 / 読取のみ・AUREL_RESEARCH 配下にのみ書く

攻撃の骨子（コードで壊す）:
  G0  独立実装で c139c/c139d の母数と L プロファイルを再現する。
  A1  ★ c139c 自身の L グリッドは単調でない（L1 .130 / L3 .087 / L5 .187 / L10 .063）。
      c139d は L∈{1,5} だけを M=600 で測り直した ＝ 4 点中もっとも差が開く 2 点の事後選択。
      持続（レジーム）が機構なら L を上げてサイズは落ちてはならない。全 L を高精度で測る。
  A2  ★ 精度の底上げ: iid 日置換帰無の分布は **データの並び順に依存しない**（値の多重集合のみの関数）。
      ⇒ 帰無分位点は 1 度だけ大 B で求めればよく、各 replicate は obs の計算だけでよい。
      これで M=20000・B=200000 相当の精度が数秒で出る（c139d は M=600 ⇒ ±0.012 を主張）。
  A3  replicate 間は同一データを共有する ⇒ 二項 SE は不確かさを過小評価する。
      ブロック単位 jackknife（1 ブロック落とし）で「0.218」のデータ依存性を測る。
  A4  代替機構: 末尾の打切り（freeze 直前の建玉は未決済 ＝ 後半の日が構造的に薄い）。
      末尾 W 日を落として同じ測定をし、非交換性が「市場の持続」でなく「打切り」かを切り分ける。
  A5  単一外れ値（|R| = 29.6・kurt 69.6）依存性。
"""
import os, sys, json, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import DATA, LANES
from rf138_common import load_full, make_byday, derive

T0 = time.time()
FREEZE = "2026-12-24 12:30:00"
ALPHA = 0.10
RNG = np.random.default_rng(1390001)
OUT = {}


# ---------------- 独立実装の日次集計（c139c.daylevel と同じ量・別コード） ----------------
def daylevel_mine(D):
    days = sorted(set(D["DAY"].tolist()))
    idx = {d: i for i, d in enumerate(days)}
    nd = len(days)
    s = np.zeros(nd)          # 日合計 R
    sw = np.zeros(nd)         # 日合計 winsor(±2R) R
    c = np.zeros(nd)          # 日の本数（R が有限）
    hb = [[] for _ in range(nd)]
    for k in range(len(D["DAY"])):
        i = idx[D["DAY"][k]]
        r = D["R"][k]
        if np.isfinite(r):
            s[i] += r
            sw[i] += float(np.clip(r, -2.0, 2.0))
            c[i] += 1
        if np.isfinite(D["HOLD"][k]):
            hb[i].append(D["HOLD"][k])
    med = np.array([np.median(h) if h else np.nan for h in hb])
    dm = np.where(c > 0, s / np.maximum(c, 1e-9), np.nan)
    return days, s, sw, c, med, dm


# ---------------- 統計量（c139c/c139d と同一定義） ----------------
def T_pooled(num, den, O, k):
    """プール平均差。num/den は日次ベクトル、O は (M,nd) の並べ替え添字。"""
    a = num[O]; b = den[O]
    g1 = a[:, :k].sum(1) / np.maximum(b[:, :k].sum(1), 1e-9)
    g0 = a[:, k:].sum(1) / np.maximum(b[:, k:].sum(1), 1e-9)
    return g1 - g0


def T_daymean(v, O, k):
    a = v[O]
    return np.nanmean(a[:, :k], axis=1) - np.nanmean(a[:, k:], axis=1)


def T_daymed(v, O, k):
    a = v[O]
    return np.nanmedian(a[:, :k], axis=1) - np.nanmedian(a[:, k:], axis=1)


STAT_KINDS = {
    "raw":     lambda d, O, k: T_pooled(d["s"], d["c"], O, k),      # c139d raw   (= c139c muR)
    "winsor":  lambda d, O, k: T_pooled(d["sw"], d["c"], O, k),     # c139d winsor
    "daymean": lambda d, O, k: T_daymean(d["dm"], O, k),            # c139d daymean
    "medHold": lambda d, O, k: T_daymed(d["med"], O, k),            # c139c medHold
}


# ---------------- 並べ替えの作り方 ----------------
def iid_perm_mat(nd, B, rng, chunk=20000):
    for a in range(0, B, chunk):
        b = min(a + chunk, B)
        yield np.argsort(rng.random((b - a, nd)), axis=1)


def block_perm_mat(nd, L, M, rng):
    """c139c.block_perm と同一規約（非重複・復元なし・ブロック内順序保存）を M 本まとめて作る。"""
    starts = list(range(0, nd, L))
    blocks = [np.arange(a, min(a + L, nd)) for a in starts]
    nb = len(blocks)
    O = np.empty((M, nd), dtype=np.int64)
    order = np.argsort(rng.random((M, nb)), axis=1)
    for i in range(M):
        O[i] = np.concatenate([blocks[j] for j in order[i]])
    return O


def null_threshold(d, kind, nd, k, B, rng):
    """iid 日置換帰無の |T| 分布は並び順に依らない ⇒ 1 度だけ大 B で分位点を取る。
    判定は c139c と同じ『(#{|null|>=|obs|-1e-15}+1)/(B_c+1) < 0.10』を、B_c=300 の
    実効閾値（= 上側 29/300 点）で再現する。"""
    vals = []
    for P in iid_perm_mat(nd, B, rng):
        vals.append(np.abs(STAT_KINDS[kind](d, P, k)))
    v = np.concatenate(vals)
    v = v[np.isfinite(v)]
    v.sort()
    # c139c の規則: 棄却 <=> |null| >= |obs| の個数 <= 29 （B=300, +1 補正, alpha=.10）
    q = float(np.quantile(v, 1.0 - 29.0 / 300.0))
    return q, v


def realized_size(d, kind, nd, k, L, M, thr, rng):
    O = block_perm_mat(nd, L, M, rng)
    t = np.abs(STAT_KINDS[kind](d, O, k))
    ok = np.isfinite(t)
    return float(np.mean(t[ok] >= thr)), int(ok.sum())


# ---------------- 診断: 交換可能性の直接検定 ----------------
def acf(v, lag):
    x = v[np.isfinite(v)]
    x = x - x.mean()
    if len(x) <= lag + 2:
        return np.nan
    return float((x[:-lag] * x[lag:]).mean() / (x * x).mean())


def variance_ratio(v, L):
    """VR(L) = Var(連続 L 日の和) / (L * Var(日)). 交換可能なら 1。"""
    x = v[np.isfinite(v)]
    n = len(x) // L * L
    if n < 2 * L:
        return np.nan
    blocks = x[:n].reshape(-1, L).sum(1)
    if blocks.var(ddof=1) == 0 or x.var(ddof=1) == 0:
        return np.nan
    return float(blocks.var(ddof=1) / (L * x.var(ddof=1)))


def vr_perm_p(v, L, B, rng):
    x = v[np.isfinite(v)]
    obs = variance_ratio(x, L)
    nulls = np.empty(B)
    for i in range(B):
        nulls[i] = variance_ratio(rng.permutation(x), L)
    return obs, float((np.sum(nulls >= obs) + 1) / (B + 1)), float(np.nanmean(nulls))


def main():
    B_NULL = 200000
    M_REP = 20000
    LGRID = [1, 2, 3, 4, 5, 6, 7, 8, 10, 12]

    for lane, fn in LANES:
        S, ROWS = load_full(fn, freeze=FREEZE)
        D = derive(ROWS, make_byday(S))
        days, s, sw, c, med, dm = daylevel_mine(D)
        nd = len(days); k = nd // 2
        d = dict(s=s, sw=sw, c=c, med=med, dm=dm)

        R = D["R"][np.isfinite(D["R"])]
        g0 = dict(
            n_closed=int(len(ROWS)), n_days=nd, k=k,
            n_gap=int(np.isfinite(D["GAP"]).sum()),
            n_detect=int(len(S)),
            sd_R=float(R.std(ddof=1)), mean_R=float(R.mean()),
            med_hold=float(np.nanmedian(D["HOLD"])),
            kurt=float(((R - R.mean()) ** 4).mean() / (R.var() ** 2)),
            max_absR=float(np.abs(R).max()),
            acf_dayMeanR={f"lag{L}": acf(dm, L) for L in (1, 2, 3, 5)},
            acf_dayMedHold={f"lag{L}": acf(med, L) for L in (1, 2, 3, 5)},
            acf_floor=float(2.0 / np.sqrt(nd)),
        )
        print(f"[{time.time()-T0:6.1f}s] === {lane} G0 === closed={g0['n_closed']} days={nd} "
              f"gap={g0['n_gap']} detect={g0['n_detect']} sdR={g0['sd_R']:.3f} "
              f"meanR={g0['mean_R']:+.4f} medHold={g0['med_hold']:.1f} kurt={g0['kurt']:.1f}", flush=True)

        # ---- A1/A2: 高精度 L プロファイル ----
        prof = {}
        for kind in ("raw", "winsor", "daymean", "medHold"):
            thr, v = null_threshold(d, kind, nd, k, B_NULL, RNG)
            row = {}
            for L in LGRID:
                sz, nok = realized_size(d, kind, nd, k, L, M_REP, thr, RNG)
                row[f"L{L}"] = sz
            prof[kind] = dict(thr=thr, size=row)
            print(f"[{time.time()-T0:6.1f}s] {lane} {kind:8s} thr={thr:.5f} " +
                  " ".join(f"L{L}={row[f'L{L}']:.3f}" for L in LGRID), flush=True)

        # ---- A3: ブロック単位 jackknife（L=5・raw） ----
        jk = []
        nb5 = int(np.ceil(nd / 5))
        for j in range(nb5):
            keep = np.ones(nd, bool)
            keep[5 * j: min(5 * j + 5, nd)] = False
            dj = {kk: vv[keep] for kk, vv in d.items()}
            ndj = int(keep.sum()); kj = ndj // 2
            thrj, _ = null_threshold(dj, "raw", ndj, kj, 40000, RNG)
            szj, _ = realized_size(dj, "raw", ndj, kj, 5, 4000, thrj, RNG)
            jk.append(szj)
        print(f"[{time.time()-T0:6.1f}s] {lane} jackknife(L=5,raw) n={len(jk)} "
              f"min={min(jk):.3f} med={np.median(jk):.3f} max={max(jk):.3f}", flush=True)

        # ---- A4: 末尾打切りの切り分け（最後 W 日を落とす） ----
        trim = {}
        for W in (0, 3, 5, 8):
            if nd - W < 20:
                continue
            keep = np.ones(nd, bool); keep[nd - W:] = False if W else True
            dj = {kk: vv[keep] for kk, vv in d.items()}
            ndj = int(keep.sum()); kj = ndj // 2
            thrj, _ = null_threshold(dj, "raw", ndj, kj, 60000, RNG)
            tw = {}
            for L in (1, 5, 10):
                tw[f"L{L}"], _ = realized_size(dj, "raw", ndj, kj, L, 8000, thrj, RNG)
            trim[f"drop_last{W}"] = dict(n_days=ndj, **tw)
            print(f"[{time.time()-T0:6.1f}s] {lane} trim{W:2d} nd={ndj} " +
                  " ".join(f"{a}={b:.3f}" for a, b in tw.items()), flush=True)

        # ---- A5: 単一外れ値依存性（|R| 最大の取引を含む日を落とす） ----
        jmax = int(np.argmax(np.abs(np.where(np.isfinite(D["R"]), D["R"], 0.0))))
        bad_day = D["DAY"][jmax]
        keep = np.array([dd != bad_day for dd in days])
        dj = {kk: vv[keep] for kk, vv in d.items()}
        ndj = int(keep.sum()); kj = ndj // 2
        thrj, _ = null_threshold(dj, "raw", ndj, kj, 60000, RNG)
        out5 = {}
        for L in (1, 5, 10):
            out5[f"L{L}"], _ = realized_size(dj, "raw", ndj, kj, L, 8000, thrj, RNG)
        print(f"[{time.time()-T0:6.1f}s] {lane} drop_maxday({bad_day}, R={D['R'][jmax]:+.2f}) " +
              " ".join(f"{a}={b:.3f}" for a, b in out5.items()), flush=True)

        # ---- 直接の交換可能性検定（ACF ではなく VR） ----
        vr = {}
        for L in (2, 3, 5, 10):
            o, p, mn = vr_perm_p(dm, L, 2000, RNG)
            vr[f"VR{L}_dayMeanR"] = dict(obs=o, p=p, null_mean=mn)
            o2, p2, mn2 = vr_perm_p(s, L, 2000, RNG)
            vr[f"VR{L}_daySumR"] = dict(obs=o2, p=p2, null_mean=mn2)
        print(f"[{time.time()-T0:6.1f}s] {lane} VR(dayMeanR): " +
              " ".join(f"L{L}={vr[f'VR{L}_dayMeanR']['obs']:.3f}(p={vr[f'VR{L}_dayMeanR']['p']:.3f})"
                       for L in (2, 3, 5, 10)), flush=True)

        OUT[lane] = dict(G0=g0, Lprofile=prof, jackknife_L5_raw=jk,
                         trim=trim, drop_maxday=dict(day=str(bad_day), R=float(D["R"][jmax]), size=out5),
                         varratio=vr)

    path = os.path.join(DATA, "rf139a_blockdep_break.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(dict(freeze=FREEZE, alpha=ALPHA, B_null=B_NULL, M_rep=M_REP,
                       Lgrid=LGRID, lanes=OUT), f, ensure_ascii=False, indent=1, default=str)
    print(f"[{time.time()-T0:6.1f}s] wrote {path}")


if __name__ == "__main__":
    main()
