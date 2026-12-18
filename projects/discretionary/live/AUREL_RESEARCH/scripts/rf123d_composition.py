# -*- coding: utf-8 -*-
"""
[rf123d] 2026-12-18 — c123 が §8 H124-D へ先送りした穴を、本サイクルの看板に対して今当てる。

c121/rf121 が既に確定させたこと: κ は**セッション長に強く依存**する（XAU 11 窓 0.6806 vs 2 窓 0.7959）。
c123 の看板「在→外で κ が +0.14〜0.20」は、**セッション長／時刻帯の構成比が時代で変わっただけ**かもしれない。
c123 はこれを自分で次サイクルに送った＝**看板は未検査のまま採択されている**。

事前固定 = data/rf123_prereg.md。
P13 構成比: 窓を (a) セッション長 (b) 時刻帯（UTC 時） (c) 窓の暦スパン でビン化し、
    外の構成比を在の構成比に合わせて Δκ を再計算。生の Δκ の何 % が残るか。
P14 層内 Δκ: 最大 2 ビン内での在→外 Δκ。
E4  データ衛生: 四半期ごとの bar 数・零足率・窓数（rf123c が見つけた US500 2019Q4 の素性）。

**制約（事前固定 §3 に記載済み）**: セッション長と暦スパンは窓の開始時点では未知＝先読み。
よって P13/P14 は**診断にしかならない**。時刻帯（UTC 時）だけは窓開始時点で既知＝先読みなし。

読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf123d_composition_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

OUT = {}; ASSETS = ["XAU", "US500", "US100"]
FLOOR_Q = {"XAU": 0.1740, "US500": 0.1242, "US100": 0.1355}
IS_END_TS = np.datetime64("2023-01-01").astype("datetime64[s]").astype(np.int64)
rng = np.random.default_rng(1230423)
N = 128


def windows(sym, n=N, gap=12):
    """窓ごとに: 開始 ts / u / セッション長（窓数）/ セッション内順番 / 暦スパン（分）"""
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
    sel = idx[keep]; gk = g[keep]
    Wn = len(sel) // n
    dd = d[sel].reshape(Wn, n)
    tt = td[sel].reshape(Wn, n)
    u = (dd > 0).sum(axis=1) / n
    t0_ = tt[:, 0]; t1_ = tt[:, -1]
    span = (t1_ - t0_) / 60.0                       # 分
    gw = gk.reshape(Wn, n)[:, 0]                    # 窓のセッション id
    slen = (cnt[gw] // n)                           # そのセッションの窓数
    seq = np.concatenate([np.arange(v) for v in np.bincount(gw)[np.unique(gw)]]) if Wn else np.array([])
    # seq は gw が昇順である前提（構成上そうなる）
    hour = (t0_.astype("datetime64[s]").astype("datetime64[h]").astype(int) % 24)
    return dict(t=t0_, u=u, slen=slen, seq=seq, span=span, hour=hour)


def kappa(u):
    return float(np.var(u, ddof=1) / (0.25 / N)) if len(u) > 1 else float("nan")


def reweight(u, era, strat, min_cell=40):
    """外の層別 κ を、在の層構成比で加重し直す。戻り: 生Δ, 再重みΔ, 内訳"""
    cats = np.unique(strat)
    kin, kout, win, wout = {}, {}, {}, {}
    for c in cats:
        mi = (~era) & (strat == c); mo = era & (strat == c)
        if mi.sum() >= min_cell and mo.sum() >= min_cell:
            kin[c] = kappa(u[mi]); kout[c] = kappa(u[mo])
            win[c] = int(mi.sum()); wout[c] = int(mo.sum())
    if not kin:
        return None
    tot_i = sum(win.values()); tot_o = sum(wout.values())
    # 共通サポート内での生の差（構成はそれぞれ自前）
    k_i = sum(kin[c] * win[c] / tot_i for c in kin)
    k_o = sum(kout[c] * wout[c] / tot_o for c in kin)
    # 外の層別 κ を在の構成比で加重（＝構成を揃えた差）
    k_o_rw = sum(kout[c] * win[c] / tot_i for c in kin)
    return dict(cells=sorted(int(c) if np.isscalar(c) else c for c in kin),
                k_is=float(k_i), k_oos=float(k_o), k_oos_rw=float(k_o_rw),
                d_raw=float(k_o - k_i), d_rw=float(k_o_rw - k_i),
                n_is=tot_i, n_oos=tot_o,
                detail={str(c): dict(k_is=kin[c], k_oos=kout[c], n_is=win[c], n_oos=wout[c],
                                     w_is=win[c] / tot_i, w_oos=wout[c] / tot_o) for c in kin})


W = {s: windows(s) for s in ASSETS}

say(f"# [rf123d] 看板 Δκ は「セッション長／時刻帯の構成比の変化」で説明できるか — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("**c123 §8 の H124-D を、c123 の看板に対して今当てる。** 事前固定: `data/rf123_prereg.md` P13/P14。")
say("")
say("| 資産 | 総窓数 | 在窓数 | 外窓数 | 全体 κ(在) | 全体 κ(外) | **生 Δκ（窓ベース）** | 床_q |")
say("|---|---|---|---|---|---|---|---|")
BASE = {}
for s in ASSETS:
    w = W[s]; era = w["t"] >= IS_END_TS
    ki, ko = kappa(w["u"][~era]), kappa(w["u"][era])
    BASE[s] = dict(n=len(w["u"]), n_is=int((~era).sum()), n_oos=int(era.sum()),
                   k_is=ki, k_oos=ko, d=float(ko - ki))
    say(f"| {s} | {len(w['u'])} | {int((~era).sum())} | {int(era.sum())} | {ki:.4f} | {ko:.4f} | "
        f"**{ko-ki:+.4f}** | {FLOOR_Q[s]:.4f} |")
OUT["BASE"] = BASE
say("")
say("（四半期平均ベースの c123 の数字 +0.1986/+0.1421/+0.1762 とは定義が違う＝ここは窓を直接プールした κ）")
say("")

# ============================================================
say("## E1. 構成比は時代で動いたか")
say("")
say("### (a) セッション長（そのセッションに入る窓数）")
say("")
for s in ASSETS:
    w = W[s]; era = w["t"] >= IS_END_TS
    sl = np.clip(w["slen"], 1, 12)
    say(f"**{s}** 在→外の構成比（セッション長 1..11+）:")
    say("")
    say("| セッション長 | " + " | ".join(str(v) for v in range(1, 12)) + " | 平均 |")
    say("|---|" + "---|" * 12)
    for lab, m in (("在 %", ~era), ("外 %", era)):
        fr = [100.0 * ((sl == v) & m).sum() / max(m.sum(), 1) for v in range(1, 12)]
        say(f"| {lab} | " + " | ".join(f"{v:.1f}" for v in fr) + f" | {w['slen'][m].mean():.2f} |")
    say("")

say("### (b) 時刻帯（窓開始の UTC 時・**先読みなし**）と (c) 窓の暦スパン（分）")
say("")
say("| 資産 | 在 平均スパン | 外 平均スパン | スパン比 | 在 中央 UTC 時 | 外 中央 UTC 時 | 在 平均セッション長 | 外 平均セッション長 |")
say("|---|---|---|---|---|---|---|---|")
E1 = {}
for s in ASSETS:
    w = W[s]; era = w["t"] >= IS_END_TS
    si, so = float(w["span"][~era].mean()), float(w["span"][era].mean())
    E1[s] = dict(span_is=si, span_oos=so, ratio=so / si,
                 hour_is=float(np.median(w["hour"][~era])), hour_oos=float(np.median(w["hour"][era])),
                 slen_is=float(w["slen"][~era].mean()), slen_oos=float(w["slen"][era].mean()))
    say(f"| {s} | {si:.1f} | {so:.1f} | **{so/si:.3f}** | {np.median(w['hour'][~era]):.0f} | "
        f"{np.median(w['hour'][era]):.0f} | {w['slen'][~era].mean():.2f} | {w['slen'][era].mean():.2f} |")
OUT["E1"] = E1
say("")

# ============================================================
say("## P13. 構成を揃えたら Δκ は残るか（外の層別 κ を在の構成比で加重）")
say("")
STRATS = [("セッション長", lambda w: np.clip(w["slen"], 1, 12)),
          ("時刻帯(UTC 時・先読みなし)", lambda w: w["hour"]),
          ("暦スパン 5 分位", lambda w: np.digitize(w["span"], np.percentile(w["span"], [20, 40, 60, 80])))]
say("| 資産 | 層別変数 | 共通サポート内 κ(在) | κ(外) | **生 Δκ** | **構成を揃えた Δκ** | **保存率** |")
say("|---|---|---|---|---|---|---|")
P13 = {}
for s in ASSETS:
    w = W[s]; era = w["t"] >= IS_END_TS
    P13[s] = {}
    for nm, fn in STRATS:
        r = reweight(w["u"], era, fn(w))
        if r is None:
            continue
        keep = r["d_rw"] / r["d_raw"] if r["d_raw"] else float("nan")
        r["keep"] = float(keep)
        P13[s][nm] = r
        say(f"| {s} | {nm} | {r['k_is']:.4f} | {r['k_oos']:.4f} | **{r['d_raw']:+.4f}** | "
            f"**{r['d_rw']:+.4f}** | **{100*keep:.1f}%** |")
OUT["P13"] = P13
say("")
keeps = {nm: [P13[s][nm]["keep"] for s in ASSETS if nm in P13[s]] for nm, _ in STRATS}
say("**事前固定 P13 の判定**（保存率 ≥70% が 2/3 以上なら T1 生存 / <50% が 2/3 以上なら構成アーティファクト）:")
say("")
for nm, _ in STRATS:
    v = np.array(keeps[nm])
    n70 = int((v >= 0.70).sum()); n50 = int((v < 0.50).sum())
    verdict = "T1 生存" if n70 >= 2 else ("構成アーティファクト＝ BROKEN" if n50 >= 2 else "inconclusive")
    say(f"- **{nm}**: 保存率 = {np.round(100*v,1).tolist()}% ⇒ ≥70% が {n70}/3・<50% が {n50}/3 ⇒ **{verdict}**")
    OUT.setdefault("P13_verdict", {})[nm] = verdict
say("")

# ============================================================
say("## P14. 層内 Δκ（検出力のある最大 2 ビン）")
say("")
say("| 資産 | 層別変数 | ビン | 在 n / 外 n | κ(在) | κ(外) | **層内 Δκ** |")
say("|---|---|---|---|---|---|---|")
P14 = {}
for s in ASSETS:
    w = W[s]
    for nm, fn in STRATS[:2]:
        if nm not in P13[s]:
            continue
        det = P13[s][nm]["detail"]
        top = sorted(det, key=lambda c: -(det[c]["n_is"] + det[c]["n_oos"]))[:2]
        for c in top:
            dd = det[c]
            P14.setdefault(s, {}).setdefault(nm, {})[c] = float(dd["k_oos"] - dd["k_is"])
            say(f"| {s} | {nm} | {c} | {dd['n_is']} / {dd['n_oos']} | {dd['k_is']:.4f} | "
                f"{dd['k_oos']:.4f} | **{dd['k_oos']-dd['k_is']:+.4f}** |")
OUT["P14"] = P14
say("")

# ============================================================
say("## E4. データ衛生 — rf123c が見つけた US500 2019Q4（系列最小 κ・W=64）の素性")
say("")
say("| 資産 | 四半期 | 窓数 W | 非零 bar 数 | **全 bar 数** | **零足率** | 1 窓あたり暦スパン(分) | κ |")
say("|---|---|---|---|---|---|---|---|")
E4 = {}
for s in ASSETS:
    z = np.load(os.path.join(MAC, f"{s}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]
    dt = td.astype("datetime64[s]")
    yr = dt.astype("datetime64[Y]").astype(int) + 1970
    mo = dt.astype("datetime64[M]").astype(int) % 12
    key = yr * 4 + (mo // 3)
    w = W[s]
    dtw = w["t"].astype("datetime64[s]")
    keyw = ((dtw.astype("datetime64[Y]").astype(int) + 1970) * 4
            + (dtw.astype("datetime64[M]").astype(int) % 12) // 3)
    E4[s] = {}
    for q in (2019 * 4 + 3, 2019 * 4 + 0, 2020 * 4 + 0, 2022 * 4 + 3, 2024 * 4 + 0):
        mb = key == q; mw = keyw == q
        if mb.sum() == 0 or mw.sum() < 2:
            continue
        nz = int((d[mb] != 0).sum())
        zr = 1.0 - nz / int(mb.sum())
        kq = kappa(w["u"][mw])
        lab = f"{q//4}Q{q%4+1}"
        E4[s][lab] = dict(W=int(mw.sum()), nonzero=nz, bars=int(mb.sum()), zero_rate=float(zr),
                          span=float(w["span"][mw].mean()), kappa=kq)
        say(f"| {s} | {lab} | {int(mw.sum())} | {nz} | {int(mb.sum())} | **{zr:.3f}** | "
            f"{w['span'][mw].mean():.1f} | {kq:.4f} |")
OUT["E4"] = E4
say("")
say(f"（所要 {time.time()-t0:.1f}s）")

with open(os.path.join(DATA, "rf123d_composition_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "rf123d_composition.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf123d_composition_result.md")
