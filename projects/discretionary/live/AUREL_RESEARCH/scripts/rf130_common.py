# -*- coding: utf-8 -*-
"""rf130 common - shared loaders / estimators for the refutation of cycle130.
PRE-REGISTERED in data/rf130_prereg.md.  READ-ONLY.  No orders.  No MT5.  Existing cache only.
"""
import json, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")
BURNIN = 1000
TRIG_SPREAD = 0.22          # frozen in the cache
IS_Y, OOS_Y, REC_Y = (2010, 2017), (2018, 2026), (2022, 2026)
SEED = 20261222
INF = 10 ** 9
PATH_CAP = 49               # cached path length cap


def load():
    d = json.load(open(CACHE, "r", encoding="utf-8"))
    tr = d["trades"]
    tr.sort(key=lambda t: t["entry_time"])
    n = len(tr)
    o = {
        "tr": tr, "n": n,
        "R":    np.array([t["R"] for t in tr], float),
        "year": np.array([t["year"] for t in tr], int),
        "risk": np.array([t["risk"] for t in tr], float),
        "hold": np.array([t["hold"] for t in tr], int),
        "jh":   np.array([t["jh"] for t in tr], int),
        "entry": np.array([t["entry_time"] for t in tr], float),
        "exit_reason": np.array([t["exit_reason"] for t in tr]),
        "wall_kind":   np.array([t["wall_kind"] for t in tr]),
        "side":        np.array([t["side"] for t in tr]),
    }
    o["plen"] = np.array([len(t["mfe"]) for t in tr], int)
    # the cache stores bars 0..hold inclusive, capped at 49 entries => plen == min(hold+1, 49).
    # So the whole path is known only when hold <= 48; a trade with hold == 49 is already
    # missing its final bar. (rf130: c130/§7 used `hold <= 49`, which lets 30 trades whose
    # realised R exceeds every cached mfe value through as "full path".)
    o["full_path"] = o["plen"] == (o["hold"] + 1)
    ok = np.arange(n) >= BURNIN
    o["ok"] = ok
    o["m_is"]  = ok & (o["year"] >= IS_Y[0])  & (o["year"] <= IS_Y[1])
    o["m_oos"] = ok & (o["year"] >= OOS_Y[0]) & (o["year"] <= OOS_Y[1])
    o["m_rec"] = ok & (o["year"] >= REC_Y[0]) & (o["year"] <= REC_Y[1])
    return o


def trailing_mean(a, K):
    """mean of a over trade indices i-K .. i-1 (strictly past). NaN before index K."""
    n = len(a)
    cum = np.concatenate([[0.0], np.cumsum(a)])
    s = np.full(n, np.nan)
    idx = np.arange(K, n)
    s[idx] = (cum[idx] - cum[idx - K]) / K
    return s


def causal_ma(x, W):
    """mean of x over indices i-W .. i-1 (strictly past), expanding until W is available."""
    n = len(x)
    cum = np.concatenate([[0.0], np.cumsum(x)])
    out = np.full(n, np.nan)
    i = np.arange(1, n)
    lo = np.maximum(i - W, 0)
    out[i] = (cum[i] - cum[lo]) / (i - lo)
    return out


def paths(tr):
    """monotone running mfe / mae / per-bar close, as c130 built them."""
    MFE, MAE, CL = [], [], []
    for t in tr:
        mfe = np.asarray(t["mfe"], float); np.maximum.accumulate(mfe, out=mfe)
        mae = np.asarray(t["mae"], float); np.maximum.accumulate(mae, out=mae)
        MFE.append(mfe); MAE.append(mae); CL.append(np.asarray(t["cl"], float))
    return MFE, MAE, CL


def first_cross(arr, lvl):
    k = int(np.searchsorted(arr, lvl))
    return k if k < len(arr) else INF


# ---------------- regression helpers ----------------
def _ssr(X, y):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ beta
    return float((r * r).sum()), beta


def inc_r2(y, ctrl_cols, extra, mask):
    """R2 of controls, R2 with `extra` added, incremental R2, coefficient of `extra`."""
    m = int(mask.sum())
    X1 = np.column_stack([np.ones(m)] + [c[mask] for c in ctrl_cols])
    X2 = np.column_stack([X1, extra[mask]])
    yy = y[mask]
    sst = float(((yy - yy.mean()) ** 2).sum())
    s1, _ = _ssr(X1, yy)
    s2, b2 = _ssr(X2, yy)
    return {"R2_ctrl": 1 - s1 / sst, "R2_both": 1 - s2 / sst,
            "inc_R2": (s1 - s2) / sst, "coef": float(b2[-1]), "n": m}


def shift_null_inc_r2(y, ctrl_cols, extra, mask, nperm=2000):
    """circular shift of `extra` inside the window (keeps its autocorrelation)."""
    idx = np.where(mask)[0]; m = len(idx)
    yy = y[idx]; ex = extra[idx]
    X1 = np.column_stack([np.ones(m)] + [c[idx] for c in ctrl_cols])
    sst = float(((yy - yy.mean()) ** 2).sum())
    s1, _ = _ssr(X1, yy)
    shifts = np.unique(np.linspace(1, m - 1, min(nperm, m - 1)).astype(int))
    out = np.empty(len(shifts))
    for j, k in enumerate(shifts):
        X2 = np.column_stack([X1, np.roll(ex, k)])
        s2, _ = _ssr(X2, yy)
        out[j] = (s1 - s2) / sst
    return out


# ---------------- block bootstrap ----------------
def block_boot_mean(x, n_boot=4000, L=50, seed=SEED):
    """circular block bootstrap of mean(x); returns mean, sd, z, two-sided p."""
    rng = np.random.default_rng(seed)
    m = len(x)
    nb = int(np.ceil(m / L))
    starts = rng.integers(0, m, size=(n_boot, nb))
    offs = np.arange(L)
    means = np.empty(n_boot)
    xx = np.concatenate([x, x])                     # circular
    for b in range(n_boot):
        idx = (starts[b][:, None] + offs[None, :]).ravel()[:m]
        means[b] = xx[idx % m].mean()
    obs = float(x.mean())
    sd = float(means.std(ddof=1))
    z = obs / sd if sd > 0 else 0.0
    p = float(2 * min((means - means.mean() >= abs(obs)).mean(),
                      (means - means.mean() <= -abs(obs)).mean()))
    return {"mean": obs, "boot_sd": sd, "z": float(z), "p_two": p, "n": m, "L": L}


def acf_block_len(x, max_lag=400, cap=200):
    """first lag where |acf| drops under 2/sqrt(n); used as the bootstrap block length."""
    x = x - x.mean()
    n = len(x)
    denom = float((x * x).sum())
    if denom == 0:
        return 1
    thr = 2.0 / np.sqrt(n)
    for k in range(1, min(max_lag, n - 1)):
        a = float((x[:-k] * x[k:]).sum()) / denom
        if abs(a) < thr:
            return min(max(k, 1), cap)
    return cap


def save(obj, name, log_lines):
    json.dump(obj, open(os.path.join(ROOT, "data", name + ".json"), "w", encoding="utf-8"),
              indent=1, ensure_ascii=False, default=float)
    open(os.path.join(ROOT, "data", name + "_log.txt"), "w", encoding="utf-8").write(
        "\n".join(str(x) for x in log_lines))
