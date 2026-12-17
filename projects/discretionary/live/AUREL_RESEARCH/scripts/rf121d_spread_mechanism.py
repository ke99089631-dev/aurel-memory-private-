# -*- coding: utf-8 -*-
"""
[rf121d 反証レーン] 2026-12-18 — A5（機構の反証）＋ A7（T4 の再検査）
事前固定 = data/rf121_prereg.md A5 / A7。

A5: c121 §4 は「**広いスプレッドの tier ほど κ が低い**（seq0 3.46pt/κ0.915 vs seq1 1.49pt/κ1.046）」を
    微細構造仮説の支持とした。しかし c121 §1-3 自身が、**2025 年の US100 seq0 は時刻を固定したまま
    スプレッドが二峰に割れている**（tier0 セル内 sd 0.08→1.06）ことを見つけている。
    ⇒ **時刻を固定してスプレッドだけ動く自然実験**。ここで κ が動かなければ、tier-κ はスプレッドではない。
A7: 「2025 の半減は二峰中央値のアーティファクト」を、構成比を 2024 に固定して再計算して確かめる。

読取りと分析のみ。既存キャッシュのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf121d_spread_mechanism_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1212182)
GAP = 12; N = 128


def build(sym, n=N, gap=GAP):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    gg = grp[sel][::n]
    seq = np.zeros(W, dtype=int)
    for i in range(1, W):
        seq[i] = seq[i - 1] + 1 if gg[i] == gg[i - 1] else 0
    return dict(W=W, d=d[sel].reshape(W, n), ts=td[sel].reshape(W, n),
                dp=np.abs(np.diff(cl))[sel].reshape(W, n), seq=seq, sess=gg)


def kap_p(p, n=N):
    if p.size < 30: return float("nan")
    return float(np.var(p, ddof=1)) / (0.25 / n)


def boot_p(p, B=2000, n=N):
    if p.size < 30: return (float("nan"), float("nan"))
    v = np.array([kap_p(p[rng.integers(0, p.size, p.size)], n) for _ in range(B)])
    return float(np.percentile(v, 5)), float(np.percentile(v, 95))


say(f"# [rf121d] A5 機構の自然実験（時刻固定・スプレッドだけ動く）／ A7 T4 再検査 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定 `data/rf121_prereg.md` A5/A7。**合否固定: 低スプレッド群の κ が +0.05 以上高ければ機構仮説支持。"
    "符号逆または 90%CI が 0 を跨ぐ ⇒ c121 §4 の支持柱 1 本を取り下げ。有効 W<120/群 なら inconclusive。**")
say("")

B = build("US100")
zs = np.load(os.path.join(MAC, "US100_m5_spread.npz"))
sts = zs["ts"].astype(np.int64); smed = zs["sp_med"].astype(float); nop = zs["n_open"].astype(int)
ok = (nop > 0) & np.isfinite(smed) & (smed > 0)
look = {int(a): float(b) for a, b in zip(sts[ok], smed[ok])}
SP = np.array([[look.get(int(t), np.nan) for t in row] for row in B["ts"]], dtype=float)
use = np.isfinite(SP).mean(axis=1) >= 0.9
spread = np.nanmedian(SP[use], axis=1)
T = B["ts"][use]; p = (np.where(B["d"][use] > 0, 1.0, -1.0) > 0).mean(axis=1)
seq = B["seq"][use]; dpm = np.median(B["dp"][use], axis=1)
yr = np.array([int(time.strftime("%Y", time.gmtime(t))) for t in T[:, 0]])
hm = np.array([int(time.strftime("%H", time.gmtime(t))) for t in T[:, N // 2]])

say(f"US100 スプレッド有効窓 = {int(use.sum()):,}（2022-01〜2026-06・c121c と同一手順）")
say("")

# ===== A5-0: tier × 年 の κ とスプレッド（機構が成り立つなら両者は逆相関のはず） =====
say("## A5-0 tier × 年 のセル（κ と実測スプレッドを並べる）")
say("")
say("| 年 | tier | W | 中央スプレッド | セル内 sp sd | 中央\\|ΔP\\| | κ | κ 90%CI |")
say("|---|---|---|---|---|---|---|---|")
cells = []
for y in sorted(set(yr.tolist())):
    for s in (0, 1):
        m = (yr == y) & (seq == s)
        if m.sum() < 60: continue
        ci = boot_p(p[m], B=800)
        cells.append(dict(year=int(y), seq=int(s), W=int(m.sum()), sp=float(np.median(spread[m])),
                          sp_sd=float(np.std(spread[m])), dp=float(np.median(dpm[m])),
                          kappa=kap_p(p[m]), ci=list(ci)))
        say(f"| {y} | {s} | {m.sum():,} | {np.median(spread[m]):.2f} | {np.std(spread[m]):.4f} | "
            f"{np.median(dpm[m]):.3f} | {kap_p(p[m]):.4f} | [{ci[0]:.4f}, {ci[1]:.4f}] |")
cs = np.array([c["sp"] for c in cells]); ck = np.array([c["kappa"] for c in cells])
from scipy import stats as st
rho_cell = st.spearmanr(cs, ck)
say("")
say(f"セル水準の Spearman(中央スプレッド, κ) = **{rho_cell.statistic:+.3f}**（p={rho_cell.pvalue:.4f}・n={len(cells)} セル）"
    f" — 機構仮説（広い⇒低 κ）の予測は**負**。")
OUT["cells"] = cells; OUT["rho_cell"] = dict(rho=float(rho_cell.statistic), p=float(rho_cell.pvalue), n=len(cells))
say("")

# ===== A5 本体: seq0 内・2025 以降で、時刻を固定したままスプレッドだけ割れている窓を比較 =====
say("## A5 ★自然実験 — seq0（窓中央 03-04 UTC で固定）・スプレッドだけ二峰に割れた期間")
say("")
for label, ymask in [("2025 のみ", yr == 2025), ("2025-2026", yr >= 2025)]:
    m0 = (seq == 0) & ymask
    hi = m0 & (spread >= 3.0); lo = m0 & (spread <= 2.0)
    say(f"**{label}**: seq0 の W={int(m0.sum()):,}／高スプレッド群(≥3.0) **{int(hi.sum()):,}**"
        f"（中央 {np.median(spread[hi]) if hi.sum() else float('nan'):.2f}）／"
        f"低スプレッド群(≤2.0) **{int(lo.sum()):,}**（中央 {np.median(spread[lo]) if lo.sum() else float('nan'):.2f}）")
    if hi.sum() >= 30 and lo.sum() >= 30:
        kh, kl = kap_p(p[hi]), kap_p(p[lo])
        cih, cil = boot_p(p[hi]), boot_p(p[lo])
        # 差のブート（独立再抽出）
        vh = np.array([kap_p(p[hi][rng.integers(0, int(hi.sum()), int(hi.sum()))]) for _ in range(2000)])
        vl = np.array([kap_p(p[lo][rng.integers(0, int(lo.sum()), int(lo.sum()))]) for _ in range(2000)])
        dv = vl - vh
        ci_d = (float(np.percentile(dv, 5)), float(np.percentile(dv, 95)))
        say(f"κ(高スプレッド) **{kh:.4f}** [{cih[0]:.4f}, {cih[1]:.4f}] vs κ(低スプレッド) **{kl:.4f}** "
            f"[{cil[0]:.4f}, {cil[1]:.4f}] ⇒ **Δκ = {kl-kh:+.4f}** 90%CI [{ci_d[0]:+.4f}, {ci_d[1]:+.4f}]")
        say(f"時刻の内訳（高/低）: h=" + ", ".join(
            f"{h:02d}:{int(((hm==h)&hi).sum())}/{int(((hm==h)&lo).sum())}" for h in sorted(set(hm[m0].tolist()))))
        say(f"中央\\|ΔP\\|（高/低）= {np.median(dpm[hi]):.3f} / {np.median(dpm[lo]):.3f}")
        powr = (hi.sum() >= 120 and lo.sum() >= 120)
        if not powr:
            vd = "**inconclusive（事前固定: 群 W<120 ⇒ 検出力不足と明記）**"
        elif (kl - kh) >= 0.05 and ci_d[0] > 0:
            vd = "**機構仮説 支持（T1 強化）**"
        elif ci_d[0] <= 0 <= ci_d[1]:
            vd = "**CI が 0 を跨ぐ ⇒ c121 §4 の支持柱 1 本を取り下げ**"
        else:
            vd = "**符号逆 ⇒ c121 §4 の支持柱 1 本を取り下げ**"
        say(f"判定: {vd}")
        OUT.setdefault("natural_exp", {})[label] = dict(
            W_hi=int(hi.sum()), W_lo=int(lo.sum()), k_hi=kh, k_lo=kl, dk=kl - kh,
            ci_hi=list(cih), ci_lo=list(cil), ci_diff=list(ci_d), powered=bool(powr), verdict=vd)
    else:
        say("群が 30 本未満 ⇒ 検定不能。")
        OUT.setdefault("natural_exp", {})[label] = dict(W_hi=int(hi.sum()), W_lo=int(lo.sum()), verdict="検定不能")
    say("")

# ===== A5 副検定: 2026（両 tier が 1.15 に収束）で Δκ_tier は縮むか =====
say("## A5 副検定 — スプレッドが tier 間で等しくなった 2026 に Δκ_tier は縮むか（機構仮説の予測: 縮む）")
say("")
say("| 年 | sp(seq0) | sp(seq1) | sp 比 | κ(seq0) | κ(seq1) | **Δκ_tier** |")
say("|---|---|---|---|---|---|---|")
sub = []
for y in sorted(set(yr.tolist())):
    a = (yr == y) & (seq == 0); b = (yr == y) & (seq == 1)
    if a.sum() < 60 or b.sum() < 60: continue
    s0, s1 = float(np.median(spread[a])), float(np.median(spread[b]))
    k0, k1 = kap_p(p[a]), kap_p(p[b])
    sub.append(dict(year=int(y), sp0=s0, sp1=s1, ratio=s0 / s1, k0=k0, k1=k1, dkt=k1 - k0))
    say(f"| {y} | {s0:.2f} | {s1:.2f} | {s0/s1:.2f} | {k0:.4f} | {k1:.4f} | **{k1-k0:+.4f}** |")
if len(sub) >= 4:
    rr = np.array([s["ratio"] for s in sub]); dd = np.array([s["dkt"] for s in sub])
    r2 = st.spearmanr(rr, dd)
    say("")
    say(f"Spearman(スプレッド比 sp0/sp1, Δκ_tier) = **{r2.statistic:+.3f}**（p={r2.pvalue:.4f}・n={len(sub)} 年）"
        f" — 機構仮説の予測は**正**（スプレッド差が大きい年ほど κ 差も大きい）。")
    OUT["year_sub"] = dict(rows=sub, rho=float(r2.statistic), p=float(r2.pvalue))
say("")

# ===== A7: T4 の再検査（構成比を 2024 に固定して 2025 の中央値を引き直す） =====
say("## A7 T4 の再検査 — 「2025 の半減は二峰中央値のアーティファクト」は正しいか")
say("")
tiers = [0, 1]
w24 = np.array([float(((yr == 2024) & (seq == s)).sum()) for s in tiers]); w24 /= w24.sum()
say("| 年 | プール中央 | seq0 中央 | seq1 中央 | seq0 構成比 | **2024 構成比に固定した再計算中央** |")
say("|---|---|---|---|---|---|")
a7 = []
for y in sorted(set(yr.tolist())):
    m = yr == y
    if m.sum() < 100: continue
    v0 = spread[m & (seq == 0)]; v1 = spread[m & (seq == 1)]
    if v0.size < 20 or v1.size < 20: continue
    # 2024 の構成比で重み付けした「再構成プール」の中央値（重み付き分位数）
    vals = np.concatenate([v0, v1])
    wts = np.concatenate([np.full(v0.size, w24[0] / v0.size), np.full(v1.size, w24[1] / v1.size)])
    o = np.argsort(vals); vs = vals[o]; ws = wts[o]; cw = np.cumsum(ws) / ws.sum()
    med_fixed = float(vs[np.searchsorted(cw, 0.5)])
    sh0 = float((m & (seq == 0)).sum() / (m & np.isin(seq, tiers)).sum())
    a7.append(dict(year=int(y), pooled=float(np.median(spread[m])), m0=float(np.median(v0)),
                   m1=float(np.median(v1)), share0=sh0, med_fixed=med_fixed))
    say(f"| {y} | **{np.median(spread[m]):.2f}** | {np.median(v0):.2f} | {np.median(v1):.2f} | {sh0:.3f} | "
        f"**{med_fixed:.2f}** |")
m2025 = [r for r in a7 if r["year"] == 2025]
if m2025:
    mf = m2025[0]["med_fixed"]
    vd7 = "**T4 生存（c121 の訂正は正しい）**" if mf > 3.0 else ("**T4 も破れ**" if mf < 1.6 else "**両論併記**")
    say("")
    say(f"2025 を 2024 の tier 構成比で引き直した中央値 = **{mf:.2f}** ⇒ 事前固定の判定: {vd7}")
    OUT["a7"] = dict(rows=a7, med_fixed_2025=mf, verdict=vd7)
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・本番ファイル無変更・読取りのみ。")
open(os.path.join(DATA, "rf121d_spread_mechanism_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf121d_spread_mechanism.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf121d_spread_mechanism_result.md")
