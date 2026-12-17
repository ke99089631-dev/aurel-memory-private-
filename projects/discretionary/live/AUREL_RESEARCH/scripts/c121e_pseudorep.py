# -*- coding: utf-8 -*-
"""
[c121e 研究レーン] 2026-12-18 — ★本サイクルの最重大反証を**コードで**（補遺 C）。
標的 = 本サイクル自身の看板「close 由来のコスト代理は 0/4 で不適格 ⇒ needs data 確定」。
反証: **US100 のスプレッドは (tier × 年) でほぼ決定的**（c121c の表が示唆）。ならば私の 2,226 窓は
独立観測ではなく、実効標本は**セル数（2 tier × 5 年 = 10）程度**。
その場合「代理が追随しない」は**検出力が無いだけ**で、不適格の証明になっていない。
級内相関 ICC と design effect で実効 n を出す。既存キャッシュのみ・新規 scan ゼロ・発注ゼロ。
出力: data/c121e_pseudorep_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
GAP = 12; N = 128


def build(sym, n=N):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= GAP]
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
    return dict(W=W, ts=td[sel].reshape(W, n), dp=np.abs(np.diff(cl))[sel].reshape(W, n), seq=seq)


B = build("US100")
zs = np.load(os.path.join(MAC, "US100_m5_spread.npz"))
sts = zs["ts"].astype(np.int64); smed = zs["sp_med"].astype(float); nop = zs["n_open"].astype(int)
ok = (nop > 0) & np.isfinite(smed) & (smed > 0)
look = {int(a): float(b) for a, b in zip(sts[ok], smed[ok])}
SP = np.array([[look.get(int(t), np.nan) for t in row] for row in B["ts"]], dtype=float)
use = np.isfinite(SP).mean(axis=1) >= 0.9
spread = np.nanmedian(SP[use], axis=1); dpm = np.median(B["dp"][use], axis=1)
T = B["ts"][use]; seq = B["seq"][use]
yr = np.array([int(time.strftime("%Y", time.gmtime(t))) for t in T[:, 0]])
cell = np.array([f"{s}|{y}" for s, y in zip(seq, yr)])

say(f"# [c121e] ★最重大反証をコードで — 私の 2,226 窓は何個の独立観測か — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("標的 = **本サイクル自身の結論**「代理 0/4 で不適格 ⇒ needs data 確定」。"
    "スプレッドが (tier × 年) でほぼ決定的なら、ρ の分母にある n は水増しで、"
    "「追随しない」は**検出力不足**かもしれない。")
say("")


def icc(vals, grp):
    u = np.unique(grp)
    gm = vals.mean()
    wss = 0.0; bss = 0.0; ns = []
    for g in u:
        m = grp == g
        v = vals[m]; ns.append(m.sum())
        wss += float(((v - v.mean()) ** 2).sum())
        bss += m.sum() * (v.mean() - gm) ** 2
    k = len(u); n_tot = len(vals)
    msw = wss / max(n_tot - k, 1); msb = bss / max(k - 1, 1)
    n0 = (n_tot - sum(x * x for x in ns) / n_tot) / max(k - 1, 1)
    ic = (msb - msw) / (msb + (n0 - 1) * msw) if (msb + (n0 - 1) * msw) != 0 else float("nan")
    return dict(k=int(k), n=int(n_tot), msw=msw, msb=msb, icc=float(max(min(ic, 1.0), -1.0)),
                n0=float(n0), within_sd=float(np.sqrt(msw)), total_sd=float(vals.std(ddof=1)))


say("## 1. 分散分解 — セル内に情報は残っているか")
say("")
say("| 変数 | 群 | セル数 k | 全体 sd | セル内 sd | **ICC** | design effect | **実効 n** |")
say("|---|---|---|---|---|---|---|---|")
rows = []
for nm, vals, grp, gl in [("スプレッド", spread, cell, "tier×年"),
                          ("スプレッド", spread, seq.astype(str), "tier のみ"),
                          ("中央|ΔP|", dpm, cell, "tier×年"),
                          ("中央|ΔP|", dpm, seq.astype(str), "tier のみ")]:
    r = icc(vals, grp)
    deff = 1 + (r["n0"] - 1) * r["icc"]
    neff = r["n"] / deff if deff > 0 else float("nan")
    rows.append(dict(var=nm, group=gl, **r, deff=float(deff), n_eff=float(neff)))
    say(f"| {nm} | {gl} | {r['k']} | {r['total_sd']:.4f} | {r['within_sd']:.4f} | **{r['icc']:.4f}** | "
        f"{deff:.1f} | **{neff:.1f}** |")
OUT["icc"] = rows
say("")

say("## 2. セル内にスプレッドの相異値はいくつあるか（決定性の直接確認）")
say("")
say("| tier | 年 | W | 相異スプレッド値 | 最頻値の占有率 | 中央 | セル内 sd |")
say("|---|---|---|---|---|---|---|")
det = []
for s in sorted(set(seq.tolist())):
    for y in sorted(set(yr.tolist())):
        m = (seq == s) & (yr == y)
        if m.sum() < 50: continue
        v = spread[m]; u, c = np.unique(np.round(v, 4), return_counts=True)
        det.append(dict(tier=int(s), year=int(y), W=int(m.sum()), nuniq=int(len(u)),
                        top=float(c.max() / len(v)), med=float(np.median(v)), sd=float(v.std(ddof=1))))
        say(f"| {s} | {y} | {m.sum():,} | {len(u):,} | {c.max()/len(v):.3f} | {np.median(v):.3f} | {v.std(ddof=1):.4f} |")
OUT["cell_determinism"] = det
say("")

# セル内だけで代理 vs スプレッドの相関（＝水増しを除いた本当の断面情報）
def rk(x):
    u, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    start = np.concatenate(([0], np.cumsum(cnt)))[:-1]
    return (start + (cnt - 1) / 2.0)[inv]


def spearman(a, b):
    ra, rb = rk(a) - rk(a).mean(), rk(b) - rk(b).mean()
    den = np.sqrt((ra * ra).sum() * (rb * rb).sum())
    return float((ra * rb).sum() / den) if den > 0 else float("nan")


say("## 3. セル内（tier×年）だけで引いた ρ(中央|ΔP|, スプレッド) — 水増しを除いた断面情報")
say("")
say("| tier | 年 | W | ρ（セル内） |")
say("|---|---|---|---|")
num = den = 0.0; cr = []
for d_ in det:
    m = (seq == d_["tier"]) & (yr == d_["year"])
    r = spearman(dpm[m], spread[m])
    cr.append(dict(tier=d_["tier"], year=d_["year"], W=d_["W"], rho=r))
    say(f"| {d_['tier']} | {d_['year']} | {d_['W']:,} | " + (f"{r:+.4f}" if np.isfinite(r) else "定義不能（スプレッド一定）") + " |")
    if np.isfinite(r): num += r * d_["W"]; den += d_["W"]
wavg = num / den if den else float("nan")
OUT["within_cell_rho"] = dict(cells=cr, weighted=float(wavg) if den else None,
                              n_defined=int(sum(np.isfinite(x["rho"]) for x in cr)), n_cells=len(cr))
say("")
say(f"**セル内 ρ が定義できたセル = {sum(np.isfinite(x['rho']) for x in cr)} / {len(cr)}**"
    + (f"・W 加重平均 = **{wavg:+.4f}**" if den else "・加重平均は定義不能"))
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用・本番ファイル無変更。")
open(os.path.join(DATA, "c121e_pseudorep_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c121e_pseudorep.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c121e_pseudorep_result.md")
