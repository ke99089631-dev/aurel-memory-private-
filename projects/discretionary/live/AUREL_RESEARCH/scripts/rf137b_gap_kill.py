# -*- coding: utf-8 -*-
"""
[rf137b] 主標的 T1 = c137d `gap`→`hold`（H175 候補）を壊しにいく。
RF1 ドナー日帰無 / RF2 時計統制の解像度 / RF4 日クラスタ SE / RF5 機械的天井 / RF9 レジーム部分集合
事前固定: data/rf137_prereg.md  読取のみ。出力: data/rf137b_gap_kill.md / .json
"""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import (DATA, LANES, load_lane, build, day_clock_arrays, daybase,
                          spearman, partial, rankdata, pearson, clockbins, bucket_null, pct)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

SEED = 20261224
FREEZE = "2026-12-24 00:33:00"       # rf137a で確定（G0 90/90 PASS）
B_DONOR = 2000; B_N1 = 5000; B_BOOT = 2000
RES = {"freeze": FREEZE, "seed": SEED}

say("# [rf137b] T1 `gap`→`hold` を壊す（RF1 / RF2 / RF4 / RF5 / RF9）")
say("")
say("事前固定 `data/rf137_prereg.md`・凍結 `%s`（G0 90/90 ビット一致）。" % FREEZE)
say("")


def donor_gap_null(arrs, g, clk, y, rng, B=B_DONOR):
    """RF1: 日ラベル置換。gap* = clk − (ドナー日で clk 未満の最後の検出 clock)。無ければ除外。"""
    nd = len(arrs)
    gs = [np.where(g == i)[0] for i in range(nd)]
    out = []; ns = []
    for _ in range(B):
        pi = rng.permutation(nd)
        X = np.full(len(y), np.nan)
        for i in range(nd):
            idx = gs[i]
            if not len(idx):
                continue
            a = arrs[pi[i]]
            k = np.searchsorted(a, clk[idx], side="left")
            ok = k > 0
            X[idx[ok]] = clk[idx[ok]] - a[k[ok] - 1]
        m = np.isfinite(X) & np.isfinite(y)
        if m.sum() >= 30 and np.std(X[m]) > 0:
            out.append(spearman(X[m], y[m])); ns.append(int(m.sum()))
    return np.array(out), float(np.mean(ns))


def dayblock_boot(day_of, X, y, rng, B=B_BOOT, stat=None):
    """RF4: 日を復元抽出して ρ を作り直す（建玉は日でクラスタしている）。"""
    days = sorted(set(day_of.tolist()))
    idx_by = {d: np.where(day_of == d)[0] for d in days}
    nd = len(days); out = []
    for _ in range(B):
        pick = rng.integers(0, nd, nd)
        idx = np.concatenate([idx_by[days[p]] for p in pick])
        xx, yy = X[idx], y[idx]
        m = np.isfinite(xx) & np.isfinite(yy)
        if m.sum() >= 30 and np.std(xx[m]) > 0 and np.std(yy[m]) > 0:
            out.append(spearman(xx[m], yy[m]) if stat is None else stat(xx[m], yy[m], idx[m]))
    return np.array(out)


rng = np.random.default_rng(SEED)
OUT = {}
for lname, fn in LANES:
    rows, byday = load_lane(fn, FREEZE)
    D = build(rows, byday)
    days, arrs = day_clock_arrays(byday)
    didx = {d: i for i, d in enumerate(days)}
    g_all = np.array([didx[d] for d in D["DAY"]], int)
    GAP, HOLD, CLK, ORD, DAY = D["GAP"], D["HOLD"], D["CLK"], D["ORD"], D["DAY"]
    m = np.isfinite(GAP) & np.isfinite(HOLD)
    rho = spearman(GAP[m], HOLD[m])
    o = {}
    say("---")
    say("")
    say("## %s 車線 — 観測 ρ(`gap`,`hold`) = **%+.4f**（n=%d / %d 日）" % (lname, rho, int(m.sum()), len(set(DAY[m].tolist()))))
    say("")

    # ---------- RF1 ドナー日帰無 ----------
    nl, nbar = donor_gap_null(arrs, g_all, CLK, HOLD, rng)
    lo, md, hi = pct(nl)
    p_one = float((nl >= rho).mean())
    inside = (rho >= lo) and (rho <= hi)
    o["RF1"] = dict(rho=rho, lo=lo, med=md, hi=hi, p_one=p_one, inside=bool(inside),
                    B=len(nl), n_mean=nbar)
    say("### RF1 — 帰無の取り替え（ドナー日帰無・c137 本体が主帰無に使ったのと同じ道具）")
    say("")
    say("| 帰無 | 5% | 中央 | 95% | 観測 | 片側 p | 判定 |")
    say("|---|---|---|---|---|---|---|")
    say("| N1 3時間ビン内シャッフル（c137d が使った唯一の帰無） | %+.4f | %+.4f | %+.4f | %+.4f | — | — |"
        % (0, 0, 0, rho))   # 下で埋め直す
    L.pop()
    n1 = bucket_null(CLK[m], GAP[m], HOLD[m], np.random.default_rng(SEED + 1), nbin=8, B=B_N1)
    l1, m1, h1 = pct(n1)
    p1 = float((n1 >= rho).mean())
    say("| N1 3時間ビン内シャッフル（c137d の唯一の帰無・B=%d） | %+.4f | **%+.4f** | %+.4f | **%+.4f** | **%.4f** | %s |"
        % (B_N1, l1, m1, h1, rho, p1, "帯の外" if (rho < l1 or rho > h1) else "**帯の中**"))
    say("| **N2 ドナー日帰無（RF1・B=%d・平均 n=%.0f）** | %+.4f | **%+.4f** | %+.4f | **%+.4f** | **%.4f** | %s |"
        % (len(nl), nbar, lo, md, hi, rho, p_one, "帯の外" if not inside else "**帯の中 ⇒ BROKEN**"))
    o["N1"] = dict(lo=l1, med=m1, hi=h1, p_one=p1, B=B_N1)
    say("")

    # ---------- RF2 時計統制の解像度 ----------
    say("### RF2 — 時計統制の解像度（c137d は 3 時間ビン 1 点しか見ていない）")
    say("")
    say("| ビン幅 | 偏ρ(gap,hold\\|clock) | 生ρ の帯（同ビン内シャッフル） | 帯中央 | 生ρ 片側p | 偏ρ の帯 | 偏ρ 片側p |")
    say("|---|---|---|---|---|---|---|")
    rf2 = {}
    for label, nbin in [("3h（c137d）", 8), ("1h", 24), ("30min", 48)]:
        pr = partial(GAP[m], HOLD[m], CLK[m], nbin=nbin)
        rr = np.random.default_rng(SEED + 7 + nbin)
        # 同一リサンプルで「生ρ」と「偏ρ」の両方の帰無を作る
        b = clockbins(CLK[m], nbin)
        gs = [np.where(b == bb)[0] for bb in np.unique(b)]
        raw = np.empty(B_N1); par = np.empty(B_N1)
        Xm, Ym = GAP[m], HOLD[m]; Cm = CLK[m]
        for i in range(B_N1):
            yy = Ym.copy()
            for idx in gs:
                yy[idx] = Ym[rr.permutation(idx)]
            raw[i] = spearman(Xm, yy)
            par[i] = partial(Xm, yy, Cm, nbin=nbin)
        rl, rm_, rh = pct(raw); pl, pm_, ph = pct(par)
        praw = float((raw >= rho).mean()); ppar = float((par >= pr).mean())
        say("| %s | %+.4f | [%+.4f, %+.4f] | %+.4f | %.4f | [%+.4f, %+.4f] | %.4f |"
            % (label, pr, rl, rh, rm_, praw, pl, ph, ppar))
        rf2[label] = dict(nbin=nbin, partial=pr, raw_lo=rl, raw_med=rm_, raw_hi=rh,
                          raw_p=praw, par_lo=pl, par_med=pm_, par_hi=ph, par_p=ppar)
    o["RF2"] = rf2
    say("")

    # ---------- RF4 日クラスタ SE ----------
    bt = dayblock_boot(DAY, GAP, HOLD, np.random.default_rng(SEED + 2))
    bl, bm, bh = pct(bt)
    naive = 1.0 / np.sqrt(int(m.sum()) - 3)
    boot_sd = float(np.std(bt))
    o["RF4"] = dict(lo=bl, med=bm, hi=bh, sd=boot_sd, naive_se=float(naive),
                    ratio=boot_sd / float(naive), covers0=bool(bl <= 0 <= bh))
    say("### RF4 — 日クラスタ SE（c137 §7 の MDE は独立標本を仮定している）")
    say("")
    say("- 日ブロック・ブートストラップ（B=%d・日を復元抽出） **90%% CI = [%+.4f, %+.4f]**（中央 %+.4f）"
        % (len(bt), bl, bh, bm))
    say("- ブートストラップ SD **%.4f** vs 素朴 SE `1/√(n−3)` = %.4f ⇒ **膨張率 ×%.2f**" % (boot_sd, naive, boot_sd / naive))
    say("- **0 を含むか: %s**" % ("**はい ⇒ BROKEN**" if o["RF4"]["covers0"] else "いいえ"))
    say("")

    # ---------- RF5 機械的天井 ----------
    say("### RF5 — 構成上の天井 `gap ≤ clock`（同一 UTC 日の直前検出までの距離だから）")
    say("")
    viol = int((GAP[m] > CLK[m] + 1e-9).sum())
    cgc = spearman(GAP[m], CLK[m]); chc = spearman(HOLD[m], CLK[m]); cuse = float(np.mean(GAP[m] / np.maximum(CLK[m], 1)))
    say("- `gap > clock` の違反件数 = **%d / %d**（恒等式の確認）・`corr(gap, clock)` = **%+.4f**・`corr(hold, clock)` = **%+.4f**・平均 `gap/clock` = %.3f"
        % (viol, int(m.sum()), cgc, chc, cuse))
    # 日内順位 / 比 / 先頭除去
    rank_in_day = np.full(len(GAP), np.nan)
    for d in set(DAY.tolist()):
        s = (DAY == d) & np.isfinite(GAP)
        if s.sum() >= 2:
            rank_in_day[s] = (rankdata(GAP[s]) - 0.5) / s.sum()
    ratio = GAP / np.maximum(CLK, 1.0)
    say("")
    say("| 再特定 | n | ρ | 元(+%.4f)比 | 日ブロック 90%% CI | 0 を含む |" % rho)
    say("|---|---|---|---|---|---|")
    rf5 = {}
    specs = [("(a) 日内順位版 `gap`", rank_in_day, np.ones(len(GAP), bool)),
             ("(b) 比版 `gap/clock`", ratio, np.ones(len(GAP), bool))]
    for K in (1, 2, 3):
        specs.append(("(c) 先頭 K=%d 除去" % K, GAP, ORD >= K))
    for tag, X, keep in specs:
        mm = np.isfinite(X) & np.isfinite(HOLD) & keep
        if mm.sum() < 30:
            continue
        rr2 = spearman(X[mm], HOLD[mm])
        bb = dayblock_boot(DAY[mm], X[mm], HOLD[mm], np.random.default_rng(SEED + 3))
        q = pct(bb)
        rf5[tag] = dict(n=int(mm.sum()), rho=rr2, frac=rr2 / rho if rho else np.nan,
                        lo=q[0], hi=q[2], covers0=bool(q[0] <= 0 <= q[2]))
        say("| %s | %d | **%+.4f** | %.2f× | [%+.4f, %+.4f] | %s |"
            % (tag, int(mm.sum()), rr2, rr2 / rho, q[0], q[2], "**はい**" if q[0] <= 0 <= q[2] else "いいえ"))
    o["RF5"] = dict(violations=viol, corr_gap_clock=cgc, corr_hold_clock=chc, specs=rf5)
    say("")

    # ---------- RF9 レジーム部分集合 ----------
    jst_h = ((CLK / 3600.0) + 9.0) % 24.0
    sess = np.where((jst_h >= 8) & (jst_h < 16), "東京",
                    np.where((jst_h >= 16) & (jst_h < 22), "ロンドン", "NY"))
    say("### RF9 — レジーム部分集合（JST セッション・1 セッション除去）")
    say("")
    say("| 部分集合 | n | ρ | 元比 |")
    say("|---|---|---|---|")
    rf9 = {}
    for s in ["東京", "ロンドン", "NY"]:
        for mode, mask in [("のみ", sess == s), ("を除く", sess != s)]:
            mm = m & mask
            if mm.sum() < 30:
                continue
            rr2 = spearman(GAP[mm], HOLD[mm])
            rf9["%s%s" % (s, mode)] = dict(n=int(mm.sum()), rho=rr2, frac=rr2 / rho)
            say("| %s%s | %d | %+.4f | %.2f× |" % (s, mode, int(mm.sum()), rr2, rr2 / rho))
    o["RF9"] = rf9
    say("")
    OUT[lname] = o

RES["lanes"] = OUT
RES["elapsed_sec"] = round(time.time() - T0, 1)
say("---")
say("実行 %.1f 秒 ・ seed %d ・ 読取のみ ・ 発注ゼロ ・ MT5 非接続 ・ 新規 scan ゼロ" % (RES["elapsed_sec"], SEED))
with open(os.path.join(DATA, "rf137b_gap_kill.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "rf137b_gap_kill.json"), "w", encoding="utf-8") as f:
    json.dump(RES, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf137b_gap_kill.md / .json")
