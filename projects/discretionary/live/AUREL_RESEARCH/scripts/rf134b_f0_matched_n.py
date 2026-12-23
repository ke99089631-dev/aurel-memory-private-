# -*- coding: utf-8 -*-
"""
[rf134b] 2026-12-23 反証レーン — RF1（本命）: c134 の F0 検出不能帯は **月数 78 で校正されていない**。

c134 の F0 は nmo=120（在の月数）/ nper=43 / **20 反復** で 2*sd=0.1715 を得て、
それを **外（78 か月）** のセル判定にも流用した。月数が少なければ A の反復間 sd は大きくなる。

本スクリプトは c134 と **同じパイプライン全体**（delta_of -> 月平均 -> stat_resid_ac1）を
(nmo=78, nper=42) と (nmo=120, nper=43) の両方で **120 反復** 回す。

関数の出典（方法論 448: 再利用する推定量は出典を書く）:
  rec_count / Ntot / delta_of / trend_ma / stat_resid_ac1 / ac
  = scripts/c134_monthly_state.py L27-35, L67-86（ビット単位でコピー・改変禁止）
事前固定: data/rf134_prereg.md §2 RF1
出力: data/rf134b_f0_matched_n.json / .md
既存データのみ・新規 scan ゼロ・MT5 非接続・R 不使用・発注ゼロ。
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

B_PERM = 40; N_WIN = 128; MA = 13
REPS = 120


# ---------- c134_monthly_state.py L27-35 と同一（改変禁止） ----------
def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)


def Ntot(X):
    return rec_count(X).astype(np.float64) + rec_count(-X).astype(np.float64)


# ---------- c134_monthly_state.py L58-86 と同一（改変禁止） ----------
def ac(v, k=1):
    v = np.asarray(v, float)
    if len(v) < k + 8: return np.nan
    a, b = v[:-k], v[k:]
    if a.std() == 0 or b.std() == 0: return np.nan
    return float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std()))


def delta_of(X, seed, B=B_PERM):
    rg = np.random.default_rng(seed)
    acc = np.zeros(X.shape[0])
    for _ in range(B):
        P = rg.random(X.shape).argsort(axis=1)
        acc += Ntot(np.take_along_axis(X, P, axis=1))
    return Ntot(X) - acc / B


def trend_ma(ser, w=MA):
    n = len(ser); h = w // 2; out = np.empty(n)
    for i in range(n):
        lo, hi = max(0, i - h), min(n, i + h + 1)
        out[i] = ser[lo:hi].mean()
    return out


def stat_resid_ac1(ser):
    return ac(ser - trend_ma(ser), 1)


# ---------- RF1 ----------
say("# [rf134b] RF1 — F0 検出不能帯を**月数一致**で校正し直す — " + time.strftime('%Y-%m-%d %H:%M'))
say("")
say("事前固定: `data/rf134_prereg.md` §2 RF1。c134 と同じパイプライン全体・固定 seed・R 不使用。")
say("")

CONF = [("OOS相当", 78, 42), ("IS相当(c134のF0と同条件)", 120, 43)]
RES = {"reps": REPS, "configs": {}}

for label, nmo, nper in CONF:
    accA = []
    t1 = time.time()
    for rep in range(REPS):
        rg = np.random.default_rng(700000 + 1000 * nmo + rep)   # 固定整数 seed
        Xs = rg.normal(0.0002, 0.01, size=(nmo * nper, N_WIN))  # ドリフトつきガウス iid = 交換可能
        ds = delta_of(Xs, 800000 + 1000 * nmo + rep, B=B_PERM)
        sersyn = ds.reshape(nmo, nper).mean(axis=1)
        accA.append(stat_resid_ac1(sersyn))
    a = np.asarray(accA, float)
    m, s = float(np.nanmean(a)), float(np.nanstd(a, ddof=1))
    q = {p: float(np.nanpercentile(a, p)) for p in (5, 50, 90, 95, 99, 100)}
    # sd 自身の不確かさ（chi 近似）
    sd_rel = 1.0 / np.sqrt(2.0 * (len(a) - 1))
    RES["configs"][label] = dict(nmo=nmo, nper=nper, mean=m, sd=s, thr_2sd=2 * s,
                                 sd_rel_err=float(sd_rel), q=q,
                                 frac_ge_0232=float(np.mean(a >= 0.232)),
                                 vals=[float(x) for x in a], secs=round(time.time() - t1, 1))
    say(f"## 合成（交換可能）: {label} — nmo={nmo} / nper={nper} / 反復={REPS}")
    say("")
    say(f"- `A` 平均 **{m:+.4f}** / 反復間 sd **{s:.4f}**（sd の相対誤差 ±{sd_rel:.1%}）→ `2*sd` = **{2*s:.4f}**")
    say(f"- パーセンタイル: p50 {q[50]:+.4f} / **p90 {q[90]:+.4f}** / **p95 {q[95]:+.4f}** / **p99 {q[99]:+.4f}** / max {q[100]:+.4f}")
    say(f"- 合成が **A >= +0.232 を出した割合**: **{np.mean(a >= 0.232):.1%}**")
    say(f"- 所要 {time.time()-t1:.1f}s")
    say("")

# 判定（事前固定 §2 RF1）
o = RES["configs"]["OOS相当"]
broken = bool(o["thr_2sd"] >= 0.232 or o["q"][95] >= 0.232)
survived = bool(o["q"][99] < 0.232)
RES["verdict_RF1"] = "BROKEN" if broken else ("SURVIVED" if survived else "INCONCLUSIVE")
RES["claim"] = 0.232
say("## RF1 判定（事前固定どおり）")
say("")
say(f"- BROKEN 条件（`2*sd >= 0.232` **または** `p95 >= 0.232`）: `2*sd`={o['thr_2sd']:.4f} / `p95`={o['q'][95]:+.4f} → **{'満たす' if broken else '満たさない'}**")
say(f"- SURVIVED 条件（`p99 < 0.232`）: `p99`={o['q'][99]:+.4f} → **{'満たす' if survived else '満たさない'}**")
say(f"- **RF1 = {RES['verdict_RF1']}**")
say("")
i120 = RES["configs"]["IS相当(c134のF0と同条件)"]
say(f"- 参考（c134 の 20 反復再現性）: nmo=120 を 120 反復で回すと 平均 {i120['mean']:+.4f} / sd {i120['sd']:.4f} / `2*sd` {i120['thr_2sd']:.4f}（c134 は 平均 −0.0670 / sd 0.0858 / 2sd 0.1715）")
say(f"- **月数効果**: sd(78か月) / sd(120か月) = **{o['sd']/i120['sd']:.3f}** 倍（素朴な √(120/78)={np.sqrt(120/78):.3f} 倍の予測と比較）")
say("")
say(f"---\n経過 {time.time()-T0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用。")

open(os.path.join(DATA, "rf134b_f0_matched_n.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "rf134b_f0_matched_n.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
