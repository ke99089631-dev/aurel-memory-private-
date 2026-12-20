# -*- coding: utf-8 -*-
"""
[REFUTE rf125] 共通部品 — c118〜c125 と 1 bit 同一の窓構築 ＋ 窓の「終了時刻」追加。

c125 は窓の**開始**時刻しか使っていない（T[:,0]）。Q5（同語反復の切り分け）は
「entry より厳密に前の窓」を定義する必要があるため、**終了**時刻も返す。
それ以外（非零足の抽出・GAP=12 のセッション分割・N=128・余り捨て・κ の定義）は c125 と同一。

読取りのみ。新規 scan ゼロ・MT5 非接続。
"""
import os, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
MAC = os.path.join(DATA, "macro")

N = 128
GAP = 12
MINW = 40
MINT = 30
ERAS = [(2010, 2014), (2014, 2018), (2018, 2022), (2022, 2027)]
T_SPLIT = np.datetime64("2019-01-01").astype("datetime64[s]").astype(np.int64)
TRIG_SPREAD = 0.22      # frozen レシピ（c1_reaccel_paths の "frozen"）


def build(sym, n=N, gap=GAP):
    """c125 の build() と同一の窓選択。戻り値に窓終了時刻 T_end を追加。"""
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]
    zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    D = d[sel].reshape(W, n)
    TT = td[sel].reshape(W, n)
    u = (D > 0).sum(axis=1) / n
    return TT[:, 0], TT[:, -1], u


def qid_of(ts):
    t = np.asarray(ts, dtype="int64").astype("datetime64[s]")
    y = t.astype("datetime64[Y]").astype(int) + 1970
    m = t.astype("datetime64[M]").astype(int) % 12
    return y * 4 + (m // 3), y


def kap(u):
    return float(np.var(u, ddof=1) / (0.25 / N))


def kap_prefix(u):
    """連続する窓区間 [i, j) の κ を O(1) で返すための prefix 和。"""
    s1 = np.concatenate(([0.0], np.cumsum(u)))
    s2 = np.concatenate(([0.0], np.cumsum(u * u)))
    def f(i, j):
        i = np.asarray(i); j = np.asarray(j)
        m = (j - i).astype(float)
        a = s1[j] - s1[i]; b = s2[j] - s2[i]
        var = np.where(m > 1, (b - a * a / np.maximum(m, 1)) / np.maximum(m - 1, 1), np.nan)
        return var / (0.25 / N)
    return f


# ---------------- 順位統計（c125 と同一） ----------------
def rk(x):
    u_, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    start = np.concatenate(([0], np.cumsum(cnt)))[:-1]
    return (start + (cnt - 1) / 2.0)[inv].astype(float)


def spearman(a, b):
    ra, rb = rk(a), rk(b)
    ra = ra - ra.mean(); rb = rb - rb.mean()
    den = np.sqrt((ra * ra).sum() * (rb * rb).sum())
    return float((ra * rb).sum() / den) if den > 0 else float("nan")


def load_cells():
    """c125 §1-3 と同一のセル集合（W>=40 かつ n>=30）を再現して返す。"""
    T0, T1_, u = build("XAU")
    q_w, _ = qid_of(T0)
    kq, wq, tq0 = {}, {}, {}
    for q in np.unique(q_w):
        m = q_w == q
        if m.sum() < MINW:
            continue
        kq[int(q)] = kap(u[m]); wq[int(q)] = int(m.sum()); tq0[int(q)] = int(T0[m][0])

    cache = json.load(open(os.path.join(DATA, "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
    tr = cache["trades"]
    et = np.array([t["entry_time"] for t in tr], dtype=np.int64)
    Rv = np.array([t["R"] for t in tr], dtype=float)
    tp = np.array([t["exit_reason"] == "TP" for t in tr], dtype=float)
    mx = np.array([(max(t["mfe"]) if t["mfe"] else 0.0) for t in tr], dtype=float)
    risk = np.array([t["risk"] for t in tr], dtype=float)
    q_t, y_t = qid_of(et)

    cntq = {}
    for q in np.unique(q_t):
        cntq[int(q)] = int((q_t == q).sum())
    common = sorted([q for q in kq if cntq.get(q, 0) >= MINT])

    K = np.array([kq[q] for q in common])
    TS = np.array([tq0[q] for q in common])
    yrs = np.array([int(str(np.int64(t).astype("datetime64[s]"))[:4]) for t in TS])
    era = np.full(len(common), -1)
    for i, (a, b) in enumerate(ERAS):
        era[(yrs >= a) & (yrs < b)] = i
    NT = np.array([cntq[q] for q in common])
    IS = TS < T_SPLIT
    sel_tr = np.isin(q_t, np.array(common))
    return dict(T0=T0, Tend=T1_, u=u, kq=kq, wq=wq, tq0=tq0, common=np.array(common),
                K=K, TS=TS, yrs=yrs, era=era, NT=NT, IS=IS,
                et=et, R=Rv, TP=tp, MFE=mx, risk=risk, q_t=q_t, y_t=y_t, sel_tr=sel_tr,
                frozen=cache["frozen"], n_trades=len(tr))


def cell_vals(d, v, stat="mean"):
    """common 四半期ごとのトレード集計値（c125b の cellv と同じ）。"""
    out = np.empty(len(d["common"]))
    for i, q in enumerate(d["common"]):
        m = d["q_t"] == q
        out[i] = v[m].mean() if stat == "mean" else np.median(v[m])
    return out
