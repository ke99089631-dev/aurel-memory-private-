# -*- coding: utf-8 -*-
"""
[rf140a] G0 母数ゲート + T1: c140 §5「原因は分母（自己正規化子）」を壊す
事前固定: data/rf140_prereg.md

主張（代数）: p = (#{null >= obs} + 1)/(B+1) で obs も null も**同じ N** で割られる。
さらに Σ S_d^2 は符号反転群の下で不変 ⇒ N は帰無再抽出で動きもしない。
⇒ N は p 値に対して恒等的に無効。c140 §5 の「分母が注入を吸うから T_mean が弱くなる」は機構として誤り。

読取のみ・発注ゼロ・MT5 非接続・書込は AUREL_RESEARCH/data のみ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, DATA, LANES, daybase  # 改変せず使う（G0 規約）

FREEZE = "2026-12-24 12:30:00"      # c140 と同一
SEED = 20261225                      # c140(20261224) と別 seed
W = (3, 7, 14, 30)
CGRID = (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0)
M_REP = 200
B_NULL = 400
B_REAL = 4000
ALPHA = 0.10
EXPECT = {"M5": (584, 71), "M15": (186, 39)}

t0 = time.time()
OUT = {}


# ---------------- c140 と同一の推定量（独立に書き直すが定義は同じ） ----------------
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


def stats_all(S, N, widths, mask):
    S2 = S[None, :]
    return dict(mean=float(S.sum() / N), scan=float(win_max(S2, N, widths)[0]),
                max1=float(S.max() / N), oracle=float(S[mask].sum() / N))


def null_all(S, N, widths, mask, B, rng):
    eps = rng.integers(0, 2, size=(B, S.shape[0])) * 2 - 1
    Sfl = eps * S[None, :]
    return dict(mean=Sfl.sum(axis=1) / N, scan=win_max(Sfl, N, widths),
                max1=Sfl.max(axis=1) / N, oracle=Sfl[:, mask].sum(axis=1) / N)


def pval(obs, null):
    return (np.sum(null >= obs) + 1.0) / (len(null) + 1.0)


# ---------------- 台帳 ----------------
def lane_days(tag, fn):
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    R, DAYS = o["R"], o["DAY"]
    ok = np.isfinite(R)
    R, DAYS = R[ok], DAYS[ok]
    tdays = sorted(set(DAYS.tolist()))
    idx = {d: i for i, d in enumerate(tdays)}
    g = np.array([idx[d] for d in DAYS], int)
    K = len(tdays)
    S = np.zeros(K); nd = np.zeros(K)
    np.add.at(S, g, R); np.add.at(nd, g, 1.0)
    return dict(tag=tag, n=len(R), K=K, S=S, nd=nd, R=R, DAYS=DAYS, tdays=tdays,
                N=float(np.sqrt((S ** 2).sum())), meanR=float(R.mean()), sdR=float(R.std(ddof=1)))


LANE = {}
for tag, fn in LANES:
    LANE[tag] = lane_days(tag, fn)

# ---------- G0 ----------
g0 = {}
EXPN = {"M5": 57.994, "M15": 23.170}
EXPM = {"M5": 0.04758, "M15": 0.07663}
for tag in ("M5", "M15"):
    L = LANE[tag]
    g0[tag] = dict(n=L["n"], K=L["K"], expect=list(EXPECT[tag]),
                   N=L["N"], N_expect=EXPN[tag], meanR=L["meanR"], meanR_expect=EXPM[tag],
                   sdR=L["sdR"],
                   pass_n=(L["n"], L["K"]) == EXPECT[tag],
                   pass_N=abs(L["N"] - EXPN[tag]) < 5e-3,
                   pass_m=abs(L["meanR"] - EXPM[tag]) < 5e-5)
    print(f"[G0] {tag}: n={L['n']} K={L['K']} (expect {EXPECT[tag]}) N={L['N']:.4f} "
          f"(expect {EXPN[tag]}) meanR={L['meanR']:+.5f} (expect {EXPM[tag]:+.5f}) "
          f"pass={g0[tag]['pass_n'] and g0[tag]['pass_N'] and g0[tag]['pass_m']}")

# ---------- G0b: 実データの最良窓を独立に再現 ----------
rngR = np.random.default_rng(SEED)
real = {}
for tag in ("M5", "M15"):
    L = LANE[tag]
    S, N, K = L["S"], L["N"], L["K"]
    mask = np.ones(K, bool)
    obs = stats_all(S, N, W, mask)
    nul = null_all(S, N, W, mask, B_REAL, rngR)
    ps = {k: pval(obs[k], nul[k]) for k in ("mean", "scan", "max1")}
    Z = np.concatenate([[0.0], np.cumsum(S)])
    bw, bp, bv = None, None, -1e18
    for w in W:
        if w > K:
            continue
        d = Z[w:] - Z[:-w]
        j = int(np.argmax(d))
        if d[j] > bv:
            bw, bp, bv = w, j, float(d[j])
    inmask = np.zeros(K, bool); inmask[bp:bp + bw] = True
    nin = int(L["nd"][inmask].sum()); nout = int(L["nd"][~inmask].sum())
    real[tag] = dict(obs=obs, p=ps, best_w=bw, start=L["tdays"][bp], end=L["tdays"][bp + bw - 1],
                     sumR_in=float(S[inmask].sum()), sumR_out=float(S[~inmask].sum()),
                     n_in=nin, n_out=nout,
                     meanR_in=float(S[inmask].sum() / max(nin, 1)),
                     meanR_out=float(S[~inmask].sum() / max(nout, 1)),
                     start_idx=bp)
    print(f"[G0b] {tag}: best w={bw} {real[tag]['start']}..{real[tag]['end']} "
          f"sumR_in={real[tag]['sumR_in']:+.2f} ({nin} 本) / out={real[tag]['sumR_out']:+.2f} ({nout} 本) "
          f"| T_mean p={ps['mean']:.4f} T_scan p={ps['scan']:.4f}")

OUT["G0"] = g0
OUT["G0b_real"] = real

# ---------------- T1: 正規化子は p 値に対して無効か ----------------
print("\n=== T1: 自己正規化子 N の寄与（B1） ===")

# (i) 代数チェック: Σ S^2 は符号反転群で不変
rngc = np.random.default_rng(12345)
S5 = LANE["M5"]["S"]
eps = rngc.integers(0, 2, size=(1000, len(S5))) * 2 - 1
ss = ((eps * S5[None, :]) ** 2).sum(axis=1)
inv_max_dev = float(np.max(np.abs(ss - (S5 ** 2).sum())))
print(f"  [代数] ΣS^2 の符号反転不変性: max|Δ| = {inv_max_dev:.3e}  (0 なら N は帰無再抽出で不動)")


def inject_delta(L, shape, theta, wstar, rng):
    K, nd, n = L["K"], L["nd"], L["n"]
    d = np.zeros(K); mask = np.zeros(K, bool)
    if shape == "A":
        d = theta * nd / n
        mask[:] = True
    else:
        if shape == "B":
            p = rng.integers(0, K - wstar + 1)
            sel = np.arange(p, p + wstar)
        else:
            sel = rng.choice(K, size=wstar, replace=False)
        nw = nd[sel].sum()
        if nw > 0:
            d[sel] = theta * nd[sel] / nw
        mask[sel] = True
    return d, mask


def power_cell(L, shape, c, wstar, M, B, rng, norm="self", widths=W):
    """norm: self = sqrt(ΣSh^2)（c140 と同じ） / one = 1 / h0fixed = H0 世界（注入前）の sqrt(ΣS0^2）"""
    S0 = L["S"]; K = L["K"]
    theta = c * L["N"]
    hit = {k: 0 for k in ("mean", "scan", "max1", "oracle")}
    for _ in range(M):
        eta = rng.integers(0, 2, size=K) * 2 - 1
        Sh0 = eta * S0
        delta, mask = inject_delta(L, shape, theta, wstar, rng)
        Sh = Sh0 + delta
        if norm == "self":
            N = float(np.sqrt((Sh ** 2).sum()))
        elif norm == "one":
            N = 1.0
        else:
            N = float(np.sqrt((Sh0 ** 2).sum()))     # 注入を含まない＝H0 世界で固定（H191 の設計）
        obs = stats_all(Sh, N, widths, mask)
        nul = null_all(Sh, N, widths, mask, B, rng)
        for k in hit:
            if pval(obs[k], nul[k]) < ALPHA:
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


# (ii) 3 版を同一 seed・同一 rng 呼出順で
NORMS = ("self", "one", "h0fixed")
T1 = {}
L = LANE["M5"]; wstar = int(round(0.10 * L["K"]))
for shape in ("A", "B", "C"):
    T1[shape] = {}
    for norm in NORMS:
        rng = np.random.default_rng(SEED)          # ★3 版で同一 seed
        rows = []
        for c in CGRID:
            r = power_cell(L, shape, c, wstar, M_REP, B_NULL, rng, norm=norm)
            rows.append(dict(c=c, **r))
        T1[shape][norm] = dict(grid=rows,
                               mde80_c={k: mde80(CGRID, [x[k] for x in rows])
                                        for k in ("mean", "scan", "max1", "oracle")})
    base = T1[shape]["self"]["grid"]
    devs = {}
    for norm in NORMS[1:]:
        g = T1[shape][norm]["grid"]
        devs[norm] = max(abs(g[i][k] - base[i][k]) for i in range(len(CGRID))
                         for k in ("mean", "scan", "max1", "oracle"))
    T1[shape]["max_abs_dev_vs_self"] = devs
    print(f"  shape {shape}: MDE80 self mean={T1[shape]['self']['mde80_c']['mean']} "
          f"scan={T1[shape]['self']['mde80_c']['scan']} | "
          f"one mean={T1[shape]['one']['mde80_c']['mean']} scan={T1[shape]['one']['mde80_c']['scan']} | "
          f"h0fixed mean={T1[shape]['h0fixed']['mde80_c']['mean']} "
          f"scan={T1[shape]['h0fixed']['mde80_c']['scan']} | max|Δrate|={devs}  [{time.time()-t0:.1f}s]")

maxdev = max(max(T1[s]["max_abs_dev_vs_self"].values()) for s in ("A", "B", "C"))
T1_verdict = ("BROKEN(機構)" if maxdev <= 0.005 else ("SURVIVED" if maxdev >= 0.02 else "INCONCLUSIVE"))
print(f"  => max|Δrate| over all cells/norms = {maxdev:.4f}  -> c140 §5 機構 = {T1_verdict}")

# (iii) では 34% はどこから来るのか: 帰無分布の尺度 sqrt(ΣSh^2) と obs 分子
rng2 = np.random.default_rng(SEED + 1)
diag = {}
for shape in ("A", "B", "C"):
    theta = 2.181 * L["N"]        # c140 の形 A MDE80 を共通予算として固定（形間の比較用）
    num, sc, pv = [], [], []
    for _ in range(400):
        eta = rng2.integers(0, 2, size=L["K"]) * 2 - 1
        Sh0 = eta * L["S"]
        d, m = inject_delta(L, shape, theta, wstar, rng2)
        Sh = Sh0 + d
        num.append(float(Sh.sum()))
        sc.append(float(np.sqrt((Sh ** 2).sum())))
        pv.append(float(Sh.sum() / np.sqrt((Sh ** 2).sum())))
    diag[shape] = dict(obs_numerator_mean=float(np.mean(num)), obs_numerator_sd=float(np.std(num)),
                       null_scale_mean=float(np.mean(sc)), null_scale_sd=float(np.std(sc)),
                       z_like_mean=float(np.mean(pv)))
    print(f"  [診断] shape {shape} @Θ=2.181N: 分子 E={np.mean(num):8.2f} (sd {np.std(num):6.2f}) | "
          f"帰無尺度 sqrt(ΣSh²) E={np.mean(sc):7.3f} | z 様 E={np.mean(pv):.4f}")

OUT["T1"] = dict(sign_flip_invariance_max_dev=inv_max_dev, norms=list(NORMS),
                 cells=T1, max_abs_dev=maxdev, verdict=T1_verdict, diag=diag,
                 note="N は obs と帰無の両方を同じ値で割る。さらに ΣS^2 は符号反転不変 ⇒ 帰無再抽出でも N は不動。")

OUT["meta"] = dict(freeze=FREEZE, seed=SEED, W=list(W), M=M_REP, B=B_NULL,
                   alpha=ALPHA, secs=round(time.time() - t0, 1))
with open(os.path.join(DATA, "rf140a_g0_normalizer.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {time.time()-t0:.1f}s -> data/rf140a_g0_normalizer.json")
