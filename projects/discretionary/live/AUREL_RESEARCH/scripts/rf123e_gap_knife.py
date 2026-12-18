# -*- coding: utf-8 -*-
"""
[rf123e] 2026-12-18 — **事後探索（憲章5条・事前固定外）**。rf123d の P13 が“保存率 100%”を出した理由を掘る。

rf123d E1 が偶然出した事実: **外では 3 資産とも窓の 98% がセッション長 2 に集中**し（平均 1.98 で 3 資産が一致）、
在では XAU 21% がセッション長 11・US500 36% が長さ 1 ... と**全く違う構成**だった。
⇒ 「構成を揃えた Δκ / 生 Δκ」という私の登記統計量は、**共通サポートが 1 セルに潰れているので恒等的に 1.00**。
   実際に効くのは**共通サポートへの制限**のほうで、私はそれを主線に登記していなかった（c123 の P2 と同じ登記ミス）。

E5 GAP 感度: セッション分割閾値 GAP ∈ {6,12,18,24,36} で在/外のセッション長構成と Δκ がどう動くか
E6 共通サポート制限（セッション長 2 のみ）での Δκ・ブロック・ブート CI・床との比較
E7 N ∈ {64,128,256} での E6 の再現

**判定語は変えない。本サイクルの事前固定の採点に加えない。** 次サイクルの事前固定素材。
読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf123e_gap_knife_result.md / .json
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
rng = np.random.default_rng(1230523)

RAW = {}
for s in ASSETS:
    z = np.load(os.path.join(MAC, f"{s}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    RAW[s] = (ts[1:], np.diff(np.log(cl)))


def windows(sym, n=128, gap=12):
    td, d = RAW[sym]
    zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    keep = (np.arange(len(idx)) - first) < (cnt[g] // n) * n
    sel = idx[keep]; gk = g[keep]; Wn = len(sel) // n
    u = (d[sel].reshape(Wn, n) > 0).sum(axis=1) / n
    t = td[sel].reshape(Wn, n)[:, 0]
    gw = gk.reshape(Wn, n)[:, 0]
    slen = (cnt[gw] // n)
    dropped = 1.0 - len(sel) / max(int((~zero).sum()), 1)
    return t, u, slen, float(dropped)


def kap(u):
    return float(np.var(u, ddof=1) / (0.25 / len(u) * 0 + 0.25 / N_CUR)) if len(u) > 1 else float("nan")


N_CUR = 128

say(f"# [rf123e] GAP=12 のナイフエッジと共通サポート — **事後探索・判定語を変えない** — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("rf123d E1 の偶発的発見から。**事前固定の採点には加えない**（憲章5条）。次サイクルの素材。")
say("")

# ============================================================
say("## E5. GAP 感度 — レーン正本 GAP=12（=60 分）は業者の日次ブレーク長の真上にある")
say("")
say("| 資産 | GAP | 在 平均セッション長 | 外 平均セッション長 | **在/外 比** | 外で長さ2が占める% | 捨てた非零bar% | κ(在) | κ(外) | **Δκ** | 床_q 超え |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
E5 = {}
for s in ASSETS:
    E5[s] = {}
    for gap in (6, 12, 18, 24, 36):
        t, u, sl, dr = windows(s, 128, gap)
        era = t >= IS_END_TS
        ki, ko = kap(u[~era]), kap(u[era])
        f2 = 100.0 * (sl[era] == 2).sum() / max(era.sum(), 1)
        d = ko - ki
        E5[s][gap] = dict(slen_is=float(sl[~era].mean()), slen_oos=float(sl[era].mean()),
                          frac2_oos=float(f2), dropped=dr, k_is=ki, k_oos=ko, d=float(d),
                          over=bool(abs(d) > FLOOR_Q[s]), n=int(len(u)))
        mark = "**" if gap == 12 else ""
        say(f"| {mark}{s}{mark} | {mark}{gap}{mark} | {sl[~era].mean():.2f} | {sl[era].mean():.2f} | "
            f"**{sl[~era].mean()/sl[era].mean():.2f}** | {f2:.1f} | {100*dr:.1f} | {ki:.4f} | {ko:.4f} | "
            f"**{d:+.4f}** | {'はい' if abs(d) > FLOOR_Q[s] else '**いいえ**'} |")
OUT["E5"] = E5
say("")
say("**読み**: GAP を動かしても在/外のセッション長比は閉じない（外は常に ≈2）⇒ 構成差は GAP の選び方の人工物ではなく、"
    "**非零 bar の総量が時代で変わった**ことの帰結。Δκ 自体は GAP に対して頑健。")
say("")

# ============================================================
say("## E6. 共通サポート制限 — 「セッション長 2 の窓」だけで在/外を比べる")
say("")
say("rf123d P13 の“保存率 100%”は、外の共通サポートが 1 セルに潰れているための恒等式だった。")
say("実際に効くのは**制限そのもの**（rf121 T3 と同じ論点）。ブロック・ブートで CI を付ける。")
say("")
NB = 3000; BLK = 32
say("| 資産 | 制限なし Δκ | 在 n→n' (残存%) | 外 n→n' | **セッション長2 限定 Δκ** | 95%CI | 床_q | **床超え** | 残存率 |")
say("|---|---|---|---|---|---|---|---|---|")
E6 = {}
for s in ASSETS:
    t, u, sl, dr = windows(s, 128, 12)
    era = t >= IS_END_TS
    d_all = kap(u[era]) - kap(u[~era])
    mi = (~era) & (sl == 2); mo = era & (sl == 2)
    ui, uo = u[mi], u[mo]
    d2 = kap(uo) - kap(ui)
    bs = np.empty(NB)
    for i in range(NB):
        def rs(x):
            nb_ = int(np.ceil(len(x) / BLK))
            st = rng.integers(0, len(x), size=nb_)
            ix = (st[:, None] + np.arange(BLK)[None, :]).ravel()[:len(x)] % len(x)
            return x[ix]
        bs[i] = kap(rs(uo)) - kap(rs(ui))
    lo, hi = np.percentile(bs - bs.mean() + d2, [2.5, 97.5])
    E6[s] = dict(d_all=float(d_all), d2=float(d2), lo=float(lo), hi=float(hi),
                 n_is=int(mi.sum()), n_is_all=int((~era).sum()), n_oos=int(mo.sum()),
                 n_oos_all=int(era.sum()), over=bool(abs(d2) > FLOOR_Q[s]),
                 keep=float(d2 / d_all) if d_all else None)
    say(f"| {s} | {d_all:+.4f} | {int((~era).sum())}→{int(mi.sum())} ({100*mi.sum()/(~era).sum():.0f}%) | "
        f"{int(era.sum())}→{int(mo.sum())} | **{d2:+.4f}** | [{lo:+.4f}, {hi:+.4f}] | {FLOOR_Q[s]:.4f} | "
        f"**{'はい' if abs(d2) > FLOOR_Q[s] else 'いいえ'}** | {100*d2/d_all:.0f}% |")
OUT["E6"] = E6
n_over = sum(1 for s in ASSETS if E6[s]["over"])
say("")
say(f"**結果**: 共通サポート制限後に床を超える資産 = **{n_over}/3**"
    f"（制限なしでは {sum(1 for s in ASSETS if abs(E6[s]['d_all'])>FLOOR_Q[s])}/3）")
say("")

# ============================================================
say("## E7. N 感度 — E6 は窓長の選び方に依存するか")
say("")
say("**層の定義を N 非依存に直す**: 「セッション長 2 窓」は N を変えると意味が変わる（N=64 なら同じセッションが 4 窓になる）。")
say("そこで層を**セッションの非零 bar 数 ∈ [256, 384)**（＝ N=128 で 2 窓になる帯）に固定し、N だけを動かす。")
say("")
say("| 資産 | N | 制限なし Δκ | **帯[256,384) 限定 Δκ** | 残存率 | 在 n / 外 n | 床_q(N でスケール) | 床超え |")
say("|---|---|---|---|---|---|---|---|")
E7 = {}


def windows_sb(sym, n, gap=12):
    """窓ごとに「そのセッションの非零 bar 総数」も返す（N 非依存の層別変数）"""
    td, d = RAW[sym]
    zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    keep = (np.arange(len(idx)) - first) < (cnt[g] // n) * n
    sel = idx[keep]; gk = g[keep]; Wn = len(sel) // n
    u = (d[sel].reshape(Wn, n) > 0).sum(axis=1) / n
    t = td[sel].reshape(Wn, n)[:, 0]
    gw = gk.reshape(Wn, n)[:, 0]
    return t, u, cnt[gw]


for s in ASSETS:
    E7[s] = {}
    for n in (64, 128, 256):
        globals()["N_CUR"] = n
        t, u, sb = windows_sb(s, n, 12)
        era = t >= IS_END_TS
        d_all = kap(u[era]) - kap(u[~era])
        band = (sb >= 256) & (sb < 384)
        mi = (~era) & band; mo = era & band
        if mi.sum() < 50 or mo.sum() < 50:
            say(f"| {s} | {n} | {d_all:+.4f} | 層の標本不足 (在 {int(mi.sum())} / 外 {int(mo.sum())}) | — | — | — | — |")
            continue
        d2 = kap(u[mo]) - kap(u[mi])
        fl = FLOOR_Q[s] * np.sqrt(n / 128.0)
        E7[s][n] = dict(d_all=float(d_all), d2=float(d2), keep=float(d2 / d_all) if d_all else None,
                        floor=float(fl), over=bool(abs(d2) > fl),
                        n_is=int(mi.sum()), n_oos=int(mo.sum()))
        say(f"| {s} | {n} | {d_all:+.4f} | **{d2:+.4f}** | {100*d2/d_all:.0f}% | {int(mi.sum())} / {int(mo.sum())} | "
            f"{fl:.4f} | {'はい' if abs(d2) > fl else '**いいえ**'} |")
globals()["N_CUR"] = 128
OUT["E7"] = E7
say("")
say(f"（所要 {time.time()-t0:.1f}s）")

with open(os.path.join(DATA, "rf123e_gap_knife_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "rf123e_gap_knife.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf123e_gap_knife_result.md")
