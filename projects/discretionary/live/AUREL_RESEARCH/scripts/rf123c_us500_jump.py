# -*- coding: utf-8 -*-
"""
[rf123c] 2026-12-18 — c123 §5 の「保留」= US500 の J(2020Q1) 素点 p=0.0060 を壊しにいく。

c123 の主張: 2020Q1 はレーン正本の分割として κ を見る前から固定されていた事前指定点だから、
素点 p=0.0060 が正しい数字で、最大統計量補正は過大補正の疑いが濃い。

私の攻撃（事前固定 = data/rf123_prereg.md）:
P8  LOO: J の前後 8 四半期から 1 つずつ落として素点 p を再計算（US500 2019Q4=0.362 が作っていないか）
P9  h の自由度: h ∈ {2,3,4,5,6,8} で J(2020Q1) の素点 p
P10 多重性: 「事前指定 1 点」を認めても残る 3 資産 × 6 個の h に Šidák 補正
P11 頑健 J: 平均でなく中央値で J を作り直す

読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf123c_us500_jump_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

OUT = {}; ASSETS = ["XAU", "US500", "US100"]
rng = np.random.default_rng(1230323)
NB = 4000; BL = 4


def quarters(sym, n=128, gap=12, minw=60):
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
    keep = (np.arange(len(idx)) - first) < (cnt[g] // n) * n
    sel = idx[keep]; Wn = len(sel) // n
    u = (d[sel].reshape(Wn, n) > 0).sum(axis=1) / n
    t = td[sel].reshape(Wn, n)[:, 0]
    dt = t.astype("datetime64[s]")
    yr = dt.astype("datetime64[Y]").astype(int) + 1970
    mo = dt.astype("datetime64[M]").astype(int) % 12
    key = yr * 4 + (mo // 3)
    out = []
    for k in np.unique(key):
        m = key == k
        if m.sum() < minw:
            continue
        out.append((k / 4.0 + 0.125, float(np.var(u[m], ddof=1) / (0.25 / n)), int(m.sum())))
    a = np.array(out, float)
    return a[:, 0], a[:, 1], a[:, 2].astype(int)


def qlabel(tv):
    return f"{int(tv)}Q{int(round((tv % 1 - 0.125) * 4)) + 1}"


def J_at(k, i, h, agg=np.mean):
    """k の添字 i を境に、前 h 個と後 h 個の agg の差。範囲外なら nan"""
    if i - h < 0 or i + h > len(k):
        return float("nan")
    return float(agg(k[i:i + h]) - agg(k[i - h:i]))


def boot_p(k, i, h, obs, agg=np.mean, nb=NB, bl=BL):
    n = len(k); nbl = int(np.ceil(n / bl))
    c = 0
    for _ in range(nb):
        st = rng.integers(0, n, size=nbl)
        ix = (st[:, None] + np.arange(bl)[None, :]).ravel()[:n] % n
        v = J_at(k[ix], i, h, agg)
        if abs(v) >= abs(obs):
            c += 1
    return c / nb


Q = {s: quarters(s) for s in ASSETS}
I20 = {}
for s in ASSETS:
    t = Q[s][0]
    I20[s] = int(np.argmin(np.abs(t - 2020.125)))

say(f"# [rf123c] US500 の「2020Q1 段差（素点 p=0.0060）」を壊す — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("| 資産 | 2020Q1 の添字 | その四半期 | 前 4 四半期の κ | 後 4 四半期の κ | J(2020Q1,h=4) |")
say("|---|---|---|---|---|---|")
for s in ASSETS:
    t, k, w = Q[s]; i = I20[s]
    say(f"| {s} | {i} | {qlabel(t[i])} | " + " ".join(f"{v:.3f}" for v in k[i-4:i]) + " | "
        + " ".join(f"{v:.3f}" for v in k[i:i+4]) + f" | **{J_at(k,i,4):+.4f}** |")
say("")

# ============================================================
say("## P8. LOO — J の窓（前後 8 四半期）から 1 つ落とすと何が起きるか")
say("")
say("落とした四半期の位置を詰めて h=4 の J を再計算（前側を落とせば前側 3 点平均・後側なら後側 3 点平均）。")
say("")
P8 = {}
for s in ASSETS:
    t, k, w = Q[s]; i = I20[s]
    base = J_at(k, i, 4)
    pb = boot_p(k, i, 4, base)
    rows = []
    for j in range(i - 4, i + 4):
        kk = np.delete(k, j)
        ii = i - 1 if j < i else i
        # 落とした側は 3 点、反対側は 4 点になるので、両側 min(3,4)=3 点で揃えて比較する
        pre = kk[ii - 3:ii]; post = kk[ii:ii + 3]
        v = float(post.mean() - pre.mean())
        rows.append((qlabel(t[j]), float(k[j]), v))
    vals = np.array([r[2] for r in rows])
    # 各 LOO 値の素点 p（h=3 の帰無で）
    ps = []
    for j, (lab, kv, v) in zip(range(i - 4, i + 4), rows):
        kk = np.delete(k, j); ii = i - 1 if j < i else i
        ps.append(boot_p(kk, ii, 3, v, nb=1500))
    P8[s] = dict(base=base, base_p=pb, rows=[list(r) + [p] for r, p in zip(rows, ps)],
                 min_abs=float(np.min(np.abs(vals))), max_p=float(np.max(ps)),
                 all_sig=bool(np.max(ps) < 0.05))
    say(f"**{s}** — 基準 J(h=4) = {base:+.4f}（素点 p={pb:.4f}）")
    say("")
    say("| 落とした四半期 | その κ | LOO 後の J(3v3) | 素点 p |")
    say("|---|---|---|---|")
    for (lab, kv, v), p in zip(rows, ps):
        say(f"| {lab} | {kv:.3f} | **{v:+.4f}** | {p:.4f} |")
    say("")
    say(f"⇒ LOO 8 通りの最大 p = **{np.max(ps):.4f}** / 全て p<0.05 か: **{np.max(ps) < 0.05}**")
    say("")
OUT["P8"] = P8
n8 = int(sum(1 for s in ASSETS if P8[s]["all_sig"]))
say(f"**事前固定 P8 の判定**: LOO 全 8 通りで p<0.05 の資産 = **{n8}/3**"
    f"（US500: {P8['US500']['all_sig']}）⇒ "
    f"**{'T3 生存' if P8['US500']['all_sig'] else 'T3 は単一四半期依存＝ BROKEN'}**")
OUT["P8_us500_allsig"] = P8["US500"]["all_sig"]
say("")

# ============================================================
say("## P9/P10. h の自由度と多重性")
say("")
HS = (2, 3, 4, 5, 6, 8)
say("| 資産 | " + " | ".join(f"h={h}: J / p" for h in HS) + " |")
say("|---|" + "---|" * len(HS))
P9 = {}
best = (None, None, 1.0)
for s in ASSETS:
    t, k, w = Q[s]; i = I20[s]
    cells = []; d = {}
    for h in HS:
        v = J_at(k, i, h)
        if np.isnan(v):
            cells.append("—"); d[h] = None; continue
        p = boot_p(k, i, h, v, nb=3000)
        d[h] = dict(J=v, p=p)
        cells.append(f"{v:+.3f} / **{p:.4f}**" if p < 0.05 else f"{v:+.3f} / {p:.4f}")
        if p < best[2]:
            best = (s, h, p)
    P9[s] = d
    say(f"| {s} | " + " | ".join(cells) + " |")
OUT["P9"] = P9
us = [P9["US500"][h]["p"] for h in HS if P9["US500"][h]]
n_sig = int(sum(1 for p in us if p < 0.05))
say("")
say(f"**事前固定 P9 の判定**: US500 で p<0.05 の h の数 = **{n_sig}/{len(us)}**"
    f" ⇒ **{'T3 生存' if n_sig >= 4 else 'T3 は h=4 固有＝ BROKEN'}**")
OUT["P9_us500_nsig"] = n_sig
say("")
m = sum(1 for s in ASSETS for h in HS if P9[s].get(h))
sid = 1.0 - (1.0 - best[2]) ** m
bonf = min(1.0, best[2] * m)
OUT["P10"] = dict(best_asset=best[0], best_h=best[1], best_p=best[2], m=m, sidak=sid, bonf=bonf)
say(f"**事前固定 P10 の判定**: 最良素点 p = {best[2]:.4f}（{best[0]} h={best[1]}）／ 検定数 m = {m}"
    f"（3 資産 × {len(HS)} 個の h）")
say(f"⇒ Šidák 補正 p = **{sid:.4f}** ／ Bonferroni p = **{bonf:.4f}** ⇒ "
    f"**{'T3 生存' if sid < 0.05 else 'T3 は補正後 BROKEN'}**")
say("")
say("※ c123 の反論「2020Q1 は事前指定点だから素点でよい」を**全面的に認めた上で**、"
    "なお残る自由度（h の選択・3 資産の選択）だけを数えている。c123 が批判した「44 四半期の走査」は数えていない。")
say("")

# ============================================================
say("## P11. 頑健 J（平均 → 中央値）")
say("")
say("| 資産 | J_mean(h=4) | **J_med(h=4)** | J_med の素点 p | J_med / J_mean |")
say("|---|---|---|---|---|")
P11 = {}
for s in ASSETS:
    t, k, w = Q[s]; i = I20[s]
    vm = J_at(k, i, 4, np.mean)
    vd = J_at(k, i, 4, np.median)
    p = boot_p(k, i, 4, vd, np.median, nb=3000)
    P11[s] = dict(J_mean=vm, J_med=vd, p=p, ratio=float(vd / vm) if vm else None)
    say(f"| {s} | {vm:+.4f} | **{vd:+.4f}** | **{p:.4f}** | {vd/vm:.2f}x |")
OUT["P11"] = P11
say("")
say(f"**事前固定 P11 の判定**: US500 の J_med 素点 p = **{P11['US500']['p']:.4f}** ⇒ "
    f"**{'T3 生存' if P11['US500']['p'] < 0.05 else 'T3 は平均依存＝ BROKEN'}**")
say("")

# ============================================================
say("## 補足: US500 2019Q4 の素性（外れ値か、データの薄い四半期か）")
say("")
say("| 資産 | 四半期 | κ | 窓数 W | 系列内の κ 順位（下から） | 系列内の W 順位（下から） |")
say("|---|---|---|---|---|---|")
for s in ASSETS:
    t, k, w = Q[s]
    j = int(np.argmin(np.abs(t - 2019.875)))
    rk = int((k <= k[j]).sum()); rw = int((w <= w[j]).sum())
    say(f"| {s} | {qlabel(t[j])} | **{k[j]:.4f}** | {w[j]} | {rk}/{len(k)} | {rw}/{len(w)} |")
say("")
for s in ASSETS:
    t, k, w = Q[s]
    say(f"- **{s}** κ 最小 5 四半期: " + " ".join(f"{qlabel(t[j])}:{k[j]:.3f}(W={w[j]})"
                                                 for j in np.argsort(k)[:5]))
say("")
say(f"（所要 {time.time()-t0:.1f}s）")

with open(os.path.join(DATA, "rf123c_us500_jump_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "rf123c_us500_jump.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf123c_us500_jump_result.md")
