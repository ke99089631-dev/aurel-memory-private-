# -*- coding: utf-8 -*-
"""
[rf123a] 2026-12-18 — c123 の★看板「κ の時代上昇が外で 3/3 再現（+0.1986）」を壊しにいく。

事前固定 = data/rf123_prereg.md（数字を見る前に保存済み）。

P1 基準点の自由度: Δκ = mean(κ_OOS) − mean(κ_IS末尾 k 年), k=1..5 を床_q と比べる
P2 外の帯の内部の傾き（「上昇が続いた」のか「水準が高いまま留まった」のか）
P3 在の開始位置を動かす（C 定数モデルを“既に高い水準”で較正したら C はまだ負けるか）
P4 在/外の分割位置を動かす（在末 2019Q4/2020Q4/2021Q4/2024Q4）
P5 プラセボ（四半期順序の完全置換）

読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf123a_anchor_split_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

OUT = {}
ASSETS = ["XAU", "US500", "US100"]
FLOOR_Q = {"XAU": 0.1740, "US500": 0.1242, "US100": 0.1355}   # c123 P2 の実測床（そのまま使う）
IS_END = 2023.0
STEP_AT = 2020.0
rng = np.random.default_rng(1230123)


# ---------------- 窓構成（c123 と同一コード） ----------------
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


def ols(X, y):
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ b; dof = len(y) - X.shape[1]
    s2 = float(r @ r) / dof
    cov = s2 * np.linalg.inv(X.T @ X)
    return b, np.sqrt(np.diag(cov)), float(r @ r), dof


def blk_idx(n, bl, rng):
    nbl = int(np.ceil(n / bl))
    st = rng.integers(0, n, size=nbl)
    return (st[:, None] + np.arange(bl)[None, :]).ravel()[:n] % n


Q = {s: quarters(s) for s in ASSETS}

say(f"# [rf123a] c123 の★看板を壊す — 基準点・外内部の傾き・別分割 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定: `data/rf123_prereg.md`。床_q は c123 の実測値をそのまま使用（XAU 0.1740 / US500 0.1242 / US100 0.1355）。")
say("")
say("| 資産 | 四半期数 | 期間 | 在(<2023) n | 外(≥2023) n |")
say("|---|---|---|---|---|")
for s in ASSETS:
    t, k, w = Q[s]
    say(f"| {s} | {len(k)} | {t.min():.2f}–{t.max():.2f} | {int((t<IS_END).sum())} | {int((t>=IS_END).sum())} |")
say("")

# ============================================================
say("## P1. 基準点の自由度 — 「+0.1986」は在の 13 年グランド平均を基準に選んだから出たのか")
say("")
say("Δκ(k) = mean(κ, 外 2023Q1-2026Q2) − mean(κ, 在の末尾 k 年)。k=全 は c123 が使った在グランド平均。")
say("")
say("| 資産 | 床_q | **Δκ(在グランド) = c123 の数字** | Δκ(末尾5年) | Δκ(末尾4年) | **Δκ(末尾3年)** | Δκ(末尾2年) | Δκ(末尾1年) |")
say("|---|---|---|---|---|---|---|---|")
P1 = {}
for s in ASSETS:
    t, k, w = Q[s]
    mo = t >= IS_END
    ko = k[mo].mean()
    row = {}
    g = ko - k[~mo].mean()
    row["grand"] = float(g)
    cells = []
    for kk in (5, 4, 3, 2, 1):
        m = (t < IS_END) & (t >= IS_END - kk)
        d = ko - k[m].mean()
        row[f"last{kk}"] = float(d); row[f"n_last{kk}"] = int(m.sum())
        cells.append(d)
    P1[s] = row
    fl = FLOOR_Q[s]
    def mk(v):
        return f"**{v:+.4f}**" if abs(v) > fl else f"{v:+.4f}"
    say(f"| {s} | {fl:.4f} | {mk(g)} | {mk(cells[0])} | {mk(cells[1])} | {mk(cells[2])} | {mk(cells[3])} | {mk(cells[4])} |")
say("")
say("（**太字** = 床_q を超えている＝「有意な差」と c123 自身の基準で呼べるもの）")
say("")
k3 = np.array([abs(P1[s]["last3"]) for s in ASSETS])
fl3 = np.array([FLOOR_Q[s] for s in ASSETS])
n_pass = int((k3 > fl3).sum())
OUT["P1"] = P1
OUT["P1_k3_over_floor"] = n_pass
say(f"**事前固定 P1 の判定**: k=3（在末尾 2020Q1-2022Q4）で床超えの資産数 = **{n_pass}/3**")
say(f"⇒ **{'T1 生存（末尾基準でも上昇は残る）' if n_pass >= 2 else 'T1 の「上昇」は BROKEN — +0.1986 は基準点の選択で作られている'}**")
say("")

# ============================================================
say("## P2. 外の帯の内部に傾きはあるか（「上昇が続いた」vs「水準が高いまま留まった」）")
say("")
NB = 2000; BL = 4
say("| 資産 | 外 n | 外内部の傾き（κ/年） | ブロック・ブート 95%CI | CI が 0 を除く | 参考: 在内部の傾き | 在 CI |")
say("|---|---|---|---|---|---|---|")
P2 = {}
for s in ASSETS:
    t, k, w = Q[s]
    res = {}
    for lab, m in (("oos", t >= IS_END), ("is", t < IS_END)):
        tt, kk = t[m], k[m]
        X = np.column_stack([np.ones(len(tt)), tt - tt.mean()])
        b, se, _, _ = ols(X, kk)
        n = len(kk)
        bs = np.empty(NB)
        for i in range(NB):
            ix = blk_idx(n, BL, rng)
            bb, *_ = ols(X, kk[ix])
            bs[i] = bb[1]
        # 残差ブートでなく値のブロック・ブート（帰無は傾き 0 に近づく）→ 実測傾きを中心に CI を作る
        lo, hi = np.percentile(bs - bs.mean() + b[1], [2.5, 97.5])
        res[lab] = dict(slope=float(b[1]), se=float(se[1]), lo=float(lo), hi=float(hi),
                        excl0=bool(lo > 0 or hi < 0), n=int(n))
    P2[s] = res
    o, i_ = res["oos"], res["is"]
    say(f"| {s} | {o['n']} | **{o['slope']:+.4f}** | [{o['lo']:+.4f}, {o['hi']:+.4f}] | "
        f"**{'はい' if o['excl0'] else 'いいえ'}** | {i_['slope']:+.4f} | [{i_['lo']:+.4f}, {i_['hi']:+.4f}] |")
OUT["P2"] = P2
pos = int(sum(1 for s in ASSETS if P2[s]["oos"]["slope"] > 0 and P2[s]["oos"]["excl0"]))
OUT["P2_pos_signif"] = pos
say("")
say(f"**事前固定 P2 の判定**: 外内部の傾きが正かつ CI が 0 を除く資産数 = **{pos}/3**")
say(f"⇒ **{'「上昇が続いた」は生存' if pos >= 2 else '「上昇が続いた」は外で支持されない — 外で再現したのは“水準”であって“上昇”ではない'}**")
say("")

# ============================================================
say("## P3. 在の開始位置を動かす — 定数モデル C を“既に高い水準”で較正したら、C はまだ A に負けるか")
say("")
say("c123 §1-1 の「p=0.0000/0.0005/0.0015」は、C を **2010（US は 2013）からの 13 年平均**で較正して出た。")
say("在の開始を遅らせる＝ C の水準を上げる。**上昇が外で再現しているなら、C はそれでも負け続けるはず。**")
say("")
say("| 資産 | 在開始 | 在 n | C 予測水準 | RMSE_A | RMSE_C | **RMSE_C − RMSE_A** | ブート p（C が A 以上に悪い） | p<0.05 |")
say("|---|---|---|---|---|---|---|---|---|")
P3 = {}
NB3 = 2000
for s in ASSETS:
    t, k, w = Q[s]
    P3[s] = {}
    for start in (0.0, 2016.0, 2018.0):
        mi = (t < IS_END) & (t >= start); mo = t >= IS_END
        ti, ki = t[mi], k[mi]; to, ko = t[mo], k[mo]
        tbar = ti.mean()
        XA = np.column_stack([np.ones(len(ti)), ti - tbar])
        bA, *_ = ols(XA, ki)
        pa = np.column_stack([np.ones(len(to)), to - tbar]) @ bA
        pc = np.full(len(to), ki.mean())
        rA = float(np.sqrt(np.mean((ko - pa) ** 2)))
        rC = float(np.sqrt(np.mean((ko - pc) ** 2)))
        obs = rC - rA
        # 帰無: 在の κ 順序を壊す（ブロック置換）→ トレンドの情報を消す
        n = len(ki); nul = np.empty(NB3)
        for i in range(NB3):
            ix = blk_idx(n, BL, rng)
            ks = ki[ix]
            bb, *_ = ols(XA, ks)
            p_a = np.column_stack([np.ones(len(to)), to - tbar]) @ bb
            p_c = np.full(len(to), ks.mean())
            nul[i] = float(np.sqrt(np.mean((ko - p_c) ** 2)) - np.sqrt(np.mean((ko - p_a) ** 2)))
        p = float((nul >= obs).mean())
        P3[s][str(start)] = dict(n_is=int(mi.sum()), c_level=float(ki.mean()),
                                 rmse_A=rA, rmse_C=rC, diff=float(obs), p=p)
        lab = "原(全期間)" if start == 0.0 else f"{int(start)}Q1"
        say(f"| {s} | {lab} | {int(mi.sum())} | {ki.mean():.4f} | {rA:.4f} | {rC:.4f} | "
            f"**{obs:+.4f}** | **{p:.4f}** | {'はい' if p < 0.05 else '**いいえ**'} |")
OUT["P3"] = P3
n18 = int(sum(1 for s in ASSETS if P3[s]["2018.0"]["p"] < 0.05))
OUT["P3_2018_pass"] = n18
say("")
say(f"**事前固定 P3 の判定**: 在開始 2018Q1 で C が A に負ける（p<0.05）資産数 = **{n18}/3**")
say(f"⇒ **{'T1 生存' if n18 >= 2 else '「OOS 確認」は在のトレンドの言い換え — 在を近年に限ると C は A に負けない'}**")
say("")

# ============================================================
say("## P4. 在/外の分割位置を動かす")
say("")
say("| 資産 | 在末 | 在 n / 外 n | 在平均 | 外平均 | **Δκ** | 床_q 超え |")
say("|---|---|---|---|---|---|---|")
P4 = {}
for s in ASSETS:
    t, k, w = Q[s]
    P4[s] = {}
    for end in (2020.0, 2021.0, 2022.0, 2025.0):
        mi = t < end; mo = t >= end
        if mi.sum() < 8 or mo.sum() < 4:
            continue
        d = float(k[mo].mean() - k[mi].mean())
        over = bool(abs(d) > FLOOR_Q[s])
        P4[s][str(end)] = dict(n_is=int(mi.sum()), n_oos=int(mo.sum()),
                               is_mean=float(k[mi].mean()), oos_mean=float(k[mo].mean()),
                               d=d, over=over)
        say(f"| {s} | {int(end)-1}Q4 | {int(mi.sum())} / {int(mo.sum())} | {k[mi].mean():.4f} | "
            f"{k[mo].mean():.4f} | **{d:+.4f}** | {'はい' if over else 'いいえ'} |")
OUT["P4"] = P4
allpos = all(P4[s][e]["d"] > 0 for s in ASSETS for e in P4[s])
cnt_over = {e: sum(1 for s in ASSETS if P4[s].get(e, {}).get("over")) for e in ("2020.0", "2021.0", "2022.0", "2025.0")}
OUT["P4_all_positive"] = bool(allpos); OUT["P4_over_counts"] = cnt_over
say("")
say(f"**事前固定 P4 の判定**: 全分割で Δκ>0 か = **{allpos}** ／ 床超え資産数（在末別）= {cnt_over}")
say("")

# ============================================================
say("## P5. プラセボ（四半期順序の完全ランダム置換・2000 回）")
say("")
say("時間構造を壊した上で Δκ(外−在グランド) を測る。c123 の統計量に時間情報が入っているかの確認（攻撃ではない）。")
say("")
say("| 資産 | 実測 Δκ | プラセボ 中央 | プラセボ 95pct | プラセボ p | 時間情報あり |")
say("|---|---|---|---|---|---|")
P5 = {}
NB5 = 2000
for s in ASSETS:
    t, k, w = Q[s]
    mo = t >= IS_END
    obs = float(k[mo].mean() - k[~mo].mean())
    n = len(k); nul = np.empty(NB5)
    for i in range(NB5):
        ks = rng.permutation(k)
        nul[i] = ks[mo].mean() - ks[~mo].mean()
    p = float((np.abs(nul) >= abs(obs)).mean())
    P5[s] = dict(obs=obs, med=float(np.median(nul)), p95=float(np.percentile(np.abs(nul), 95)), p=p)
    say(f"| {s} | {obs:+.4f} | {np.median(nul):+.4f} | {np.percentile(np.abs(nul),95):.4f} | "
        f"**{p:.4f}** | {'はい' if p < 0.05 else 'いいえ'} |")
OUT["P5"] = P5
say("")

# ============================================================
say("## 参考: 年平均 κ（基準点の自由度を目で見る）")
say("")
for s in ASSETS:
    t, k, w = Q[s]
    yr = np.floor(t).astype(int)
    say(f"- **{s}**: " + " ".join(f"{y}:{k[yr==y].mean():.3f}" for y in np.unique(yr)))
say("")
say(f"（所要 {time.time()-t0:.1f}s）")

with open(os.path.join(DATA, "rf123a_anchor_split_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "rf123a_anchor_split.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf123a_anchor_split_result.md")
