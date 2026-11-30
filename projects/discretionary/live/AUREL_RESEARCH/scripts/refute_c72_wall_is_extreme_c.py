# -*- coding: utf-8 -*-
"""
[REFUTE c72 c 走] 2026-11-30 — **自分の verdict への最重大の反証を走らせる**

b 走は「超過は mid に集中（+27.8）、outer は負（−3.69）」を出し、それを C4 BROKEN の根拠にした。
しかし私の帰無（窓レンジ内一様点）には**支持集合の穴**がある:
  outer では tp = wall ± pool ＝ **窓レンジの外に出得る**（壁の先への射影）。
  一様点帰無は [Lx, Hx] の中にしか置けないので、T が窓外にある本では
  「真 < 帰無」が**幾何的に自動**で起きる。つまり outer の負の超過は
  **同定の不在の証拠ではなく、私の帰無の支持集合の産物**かもしれない。
これが私の verdict への最重大の反証であり、ここで決着させる。

事前固定（走る前）:
  C1c 支持集合の測定: T ∉ [Lx,Hx] の割合を kind 別に出す。
  C2c **支持集合を揃えた再検定**: T ∈ [Lx,Hx] の本だけに絞って kind 別の超過を取り直す。
       **私の「outer は負」が BROKEN ⇔ 絞った後 outer の超過が 在/外 で ≥ 0 になる。**
  C3c **支持集合に依存しない帰無での再検定** = b 置換帰無（P + s·b_perm·risk）。
       b_perm は同年の実在の b なので、T と**同じ支持集合**を持つ（窓外にも出る）。
       **私の結論が survived ⇔ b 置換帰無でも mid ≫ outer（mid が outer の 2 倍以上）。**
  C4c mid の恒等性の直接確認: mid なら tp = up/dn（反対側の外壁）＝ setup_engine.py:382。
       mid 群で b·risk（= |T−P|）と「P から反対側の帯極値までの距離」の一致を測る。

読取専用・発注なし・本番非編集。seed 20261130。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
SEED = 20261130
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c72_wall_is_extreme_c.md")
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")

d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"]; HI = z["high"]; LO = z["low"]
te = tr["entry_time"].values.astype(np.int64)
ix = np.searchsorted(ts, te); assert (ts[ix] == te).all()
risk = tr["risk"].values; b = tr["b"].values
s = np.where(tr["side"].values == "BUY", 1.0, -1.0)
P1 = np.where(s > 0, LO[ix] + tr["mae_bar0"].values * risk, HI[ix] - tr["mae_bar0"].values * risk)
P2 = np.where(s > 0, HI[ix] - tr["mfe_bar0"].values * risk, LO[ix] + tr["mfe_bar0"].values * risk)
P = 0.5 * (P1 + P2); T = P + s * b * risk
day = te // 86400; yr = tr["year"].values; kind = tr["wall_kind"].values
W = {"在 2010-2020": (yr >= 2010) & (yr <= 2020), "外 2021-26H1": (yr >= 2021), "近年 2024-26H1": (yr >= 2024)}
dv = 0.25 * risk
rng = np.random.default_rng(SEED); DRAW = 20

def clus_mean(y, cl, msk):
    yy = y[msk].astype(float); cc = cl[msk]; n = len(yy)
    if n < 30: return np.nan, np.nan, 0
    m = yy.mean(); _, inv = np.unique(cc, return_inverse=True)
    h = np.bincount(inv, weights=yy - m)
    return m, np.sqrt((h ** 2).sum()) / n, len(h)

sh = pd.Series(HI); sl = pd.Series(LO)
Hx = sh.rolling(72).max().to_numpy()[ix - 1]; Lx = sl.rolling(72).min().to_numpy()[ix - 1]
ok = np.isfinite(Hx) & np.isfinite(Lx)
def hit(lv): return ((np.minimum(np.abs(lv - Hx), np.abs(lv - Lx)) <= dv) & ok).astype(float)
truT = hit(T)
uni = np.zeros(len(tr))
for _ in range(DRAW):
    u = rng.random(len(tr)); uni += hit(Lx + u * (Hx - Lx))
uni /= DRAW
bp_acc = np.zeros(len(tr))
for _ in range(DRAW):
    bp = b.copy()
    for y in np.unique(yr):
        m = yr == y; bp[m] = rng.permutation(b[m])
    bp_acc += hit(P + s * bp * risk)
bp_acc /= DRAW

say(f"# [REFUTE c72 c 走] 自分の verdict への最重大反証 — 帰無の支持集合 — {time.strftime('%Y-%m-%d %H:%M')}")

# ---------- C1c 支持集合 ----------
inside = (T >= Lx) & (T <= Hx)
say("")
say("## C1c 支持集合の測定（T は窓レンジ [Lx,Hx] の中にあるか）")
say("| 窓 | kind | n | T が窓内の割合 | T が窓外の割合 |")
say("|---|---|---|---|---|")
for wn, wm in W.items():
    for kn in ("outer", "mid"):
        m = wm & ok & (kind == kn)
        say(f"| {wn} | {kn} | {int(m.sum())} | {100*inside[m].mean():.1f}% | **{100*(~inside[m]).mean():.1f}%** |")
say("")
say("→ outer で T が窓外に出る割合が高いなら、一様点帰無との比較は outer に不利に偏る（私の帰無の穴）。")

# ---------- C2c 支持集合を揃えた再検定 ----------
say("")
say("## C2c 支持集合を揃えた再検定（T ∈ [Lx,Hx] の本だけ・一様点帰無）")
say("| 窓 | kind | n | 真 | 一様点帰無 | 超過 (pp) | t |")
say("|---|---|---|---|---|---|---|")
e2 = {}
for wn, wm in W.items():
    for kn in ("outer", "mid"):
        m = wm & ok & inside & (kind == kn)
        mm, se, nd = clus_mean(truT - uni, day, m)
        e2[(wn, kn)] = 100 * mm
        say(f"| {wn} | {kn} | {int(m.sum())} | {100*truT[m].mean():.2f}% | {100*uni[m].mean():.2f}% | "
            f"**{100*mm:+.2f}** | {mm/se:+.1f} |")
outer_ge0 = all(e2[(w, "outer")] >= 0 for w in ("在 2010-2020", "外 2021-26H1"))
say("")
say(f"- 事前固定: 絞った後 outer の超過が 在/外 で ≥ 0 なら **私の『outer は負』は BROKEN**")
say(f"- 実測 outer 超過 = 在 {e2[('在 2010-2020','outer')]:+.2f}／外 {e2[('外 2021-26H1','outer')]:+.2f} pp"
    f" → **{'私の主張 BROKEN' if outer_ge0 else '私の主張 survived'}**")

# ---------- C3c 支持集合に依存しない帰無 ----------
say("")
say("## C3c 支持集合を共有する帰無（b 置換・T と同じ窓外率を持つ）")
say("| 窓 | kind | n | 真 | b 置換帰無 | 超過 (pp) | t | 比 mid/outer |")
say("|---|---|---|---|---|---|---|---|")
e3 = {}
for wn, wm in W.items():
    for kn in ("outer", "mid"):
        m = wm & ok & (kind == kn)
        mm, se, nd = clus_mean(truT - bp_acc, day, m)
        e3[(wn, kn)] = 100 * mm
        rr = (e3[(wn, "mid")] / e3[(wn, "outer")]) if kn == "mid" and e3[(wn, "outer")] != 0 else float("nan")
        say(f"| {wn} | {kn} | {int(m.sum())} | {100*truT[m].mean():.2f}% | {100*bp_acc[m].mean():.2f}% | "
            f"**{100*mm:+.2f}** | {mm/se:+.1f} | {rr if kn=='mid' else ''} |")
mine_ok = all(e3[(w, "mid")] >= 2.0 * max(e3[(w, "outer")], 0.01) for w in ("在 2010-2020", "外 2021-26H1"))
say("")
say(f"- 実測: 在 mid {e3[('在 2010-2020','mid')]:+.2f} vs outer {e3[('在 2010-2020','outer')]:+.2f}"
    f"／外 mid {e3[('外 2021-26H1','mid')]:+.2f} vs outer {e3[('外 2021-26H1','outer')]:+.2f} pp")
say(f"- **C3c 判定 = {'私の結論 survived（mid ≫ outer は帰無の支持集合に依らない）' if mine_ok else '私の結論 BROKEN'}**")

# ---------- C4c mid の恒等性 ----------
say("")
say("## C4c mid の恒等性の直接確認（setup_engine.py:382: mid なら tp = 反対側の外壁）")
r48h = sh.rolling(48).max().to_numpy()[ix - 1]; r48l = sl.rolling(48).min().to_numpy()[ix - 1]
span = np.where(r48h > r48l, r48h - r48l, 1.0); pad = 0.45 * span
bhi = r48h + pad; blo = r48l - pad
tgt_band = np.where(s > 0, bhi, blo)          # 方向側の帯の端
dT_band = np.abs(T - tgt_band) / risk
say("| 窓 | kind | n | \\|T − 方向側 帯端\\|/risk 中位 | ≤0.25 の割合 |")
say("|---|---|---|---|---|")
for wn, wm in W.items():
    for kn in ("outer", "mid"):
        m = wm & ok & (kind == kn)
        say(f"| {wn} | {kn} | {int(m.sum())} | {np.median(dT_band[m]):.3f} | {100*np.mean(dT_band[m] <= 0.25):.1f}% |")
say("")
say("## 補足: mid 群の『真の率』を N 別に（mid で 6h が特別か）")
say("| N | mid 在 | mid 外 | outer 在 | outer 外 |")
say("|---|---|---|---|---|")
for N in (24, 36, 48, 72, 96, 144, 200, 288):
    hh = sh.rolling(N).max().to_numpy()[ix - 1]; ll = sl.rolling(N).min().to_numpy()[ix - 1]
    okn = np.isfinite(hh) & np.isfinite(ll)
    h_ = ((np.minimum(np.abs(T - hh), np.abs(T - ll)) <= dv) & okn).astype(float)
    row = []
    for kn in ("mid", "outer"):
        for wn in ("在 2010-2020", "外 2021-26H1"):
            m = W[wn] & okn & (kind == kn); row.append(100 * h_[m].mean())
    say(f"| {N} | {row[0]:.2f}% | {row[1]:.2f}% | {row[2]:.2f}% | {row[3]:.2f}% |")
say("")
say(f"総時間 {time.time()-t0:.1f} s")
