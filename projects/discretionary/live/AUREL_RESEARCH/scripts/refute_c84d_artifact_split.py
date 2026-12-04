# -*- coding: utf-8 -*-
"""
REFUTE 2026-12-04 15:30 — 第4部: 生き残ったセルを**規約と人工物**で割りに行く最後の一手。

第3部でドリフト仮説（share 0.01）とプラセボ（巡回 95% 超え）は潰せなかった。残る候補は 3 つ。

事前固定
--------------------------------------------------------------------
W1 **ウィック人工物**: 建玉足（＝直前の賭けの決着足）が壁の外で引けたか、戻って引けたかで分割。
   bid-only の瞬間的な外れ値（スプレッド拡大）は「ヒゲで触って戻る」型なので、
   優位がこの部分集合に偏るなら価格データの人工物。
   予測（敵対的）: 外 w=34 の |mean| の **70% 以上**が「戻って引けた」側から来る、
   かつ「外で引けた」側は |t| < 1.5。
W2 **tie 規約の自己相関**: 同足両抜けを全部 y=−1 に倒すと、tie が時間的に固まるため
   **m1 = mean(y_k y_{k−1}) が機械的に正へ**ずれる。
   予測: 外 w=2 の m1（+0.0359・t +8.34）は tie を含む対を除くと **50% 以上**落ちる。
   予測: 外 w=34（tie 率 0.24%）は **10% 未満**しか動かない（＝w=34 は tie 人工物でない）。
W3 **レジーム部分集合**（補遺 D2・憲章 4 条）: 外を 2021-22 / 2023-24 / 2025-26H1 に 3 分割。
   予測: 3 期間のうち符号が一致するのは 2 以下（＝近年の 1 期間に宿るだけ）。
W4 衛生: 決着足の高安幅（HI−LO）/σ₁ の分布を全足と比較（決着足は構造的に広い足）。

安全: 読取り・既存 npz のみ・発注なし・書込は AUREL_RESEARCH 配下のみ。
"""
import os, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "refute_c84d_artifact_split.md")
C_FIX = 0.16
HMAX = 1440
W_GRID = [34.0, 21.0, 13.0, 8.0, 5.0, 3.0, 2.0]


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


WINDOWS = [("IS 2010-2020", epoch(2010, 1, 1), epoch(2021, 1, 1)),
           ("OOS 2021-26H1", epoch(2021, 1, 1), epoch(2026, 7, 1)),
           ("recent 2024-26H1", epoch(2024, 1, 1), epoch(2026, 7, 1))]
SUB = [("2021-22", epoch(2021, 1, 1), epoch(2023, 1, 1)),
       ("2023-24", epoch(2023, 1, 1), epoch(2025, 1, 1)),
       ("2025-26H1", epoch(2025, 1, 1), epoch(2026, 7, 1))]
L = []


def say(s=""):
    print(s, flush=True); L.append(s)


def ses(x, day):
    x = np.asarray(x, float); n = len(x); mu = x.mean()
    u, inv = np.unique(day, return_inverse=True)
    g = np.bincount(inv, weights=x - mu)
    return float(x.std(ddof=1) / np.sqrt(n)), float(np.sqrt((g ** 2).sum()) / n)


z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi_a, lo_a, cl_a = (z[k].astype(np.float64) for k in ("high", "low", "close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl_a) != 0.0)
idx = np.flatnonzero(keep)
TS = ts_all[idx]; HI = hi_a[idx]; LO = lo_a[idx]; CL = cl_a[idx]
R1 = np.diff(CL, prepend=CL[0])
SIG1 = float(R1[1:].std(ddof=1))

say("# REFUTE 第4部 — 生き残ったセルを規約と人工物で割る")
say("")
say("生成 %s ／ 有効本 %d ／ σ₁(全) %.4f USD" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), len(idx), SIG1))
say("")


def chain(w, hmax=HMAX):
    n = len(CL)
    ent = np.empty(n // 2 + 2, dtype=np.int64); ext = np.empty_like(ent)
    yy = np.empty(len(ent)); tie = np.zeros(len(ent), bool); itm = np.zeros(len(ent), bool)
    outside = np.zeros(len(ent), bool)      # 決着足が壁の外で引けたか
    k = 0; i = 0
    chunks = (16, 64, 256, 1024)
    while i < n - 1:
        p = CL[i]; up = p + w; dn = p - w
        end = min(i + 1 + hmax, n)
        j = i + 1; hit = -1; v = 0.0; ci = 0; tf = False; it = False
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1
            kk = min(j + step, end)
            bu = HI[j:kk] >= up; bl = LO[j:kk] <= dn
            bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                if bu[t] and bl[t]:
                    tf = True; v = -1.0
                elif bu[t]:
                    v = 1.0
                else:
                    v = -1.0
                break
            j = kk
        if hit < 0:
            hit = end - 1; v = (CL[hit] - p) / w; it = True
        if not it:
            outside[k] = (CL[hit] >= up) if v > 0 else (CL[hit] <= dn)
        ent[k] = i; ext[k] = hit; yy[k] = v; tie[k] = tf; itm[k] = it
        k += 1; i = hit
        if i >= n - 1:
            break
    return ent[:k], ext[:k], yy[:k], tie[:k], itm[:k], outside[:k]


CH = {w: chain(w) for w in W_GRID}
say("- チェーン %d 本・%.1f s" % (len(CH), time.time() - T0))
say("")

# ---------------- W1 ----------------
say("## W1. 建玉足（＝直前の決着足）が壁の外で引けたか／戻って引けたか")
say("")
say("> 分割は **直前の賭けの outside フラグ**（建玉足の性格）。bid-only のヒゲ人工物は「戻って引けた」側に出る。")
say("")
say("| w | 窓 | 全 n | 全 mean | 全 t | 外で引けた n | mean | t | 戻って引けた n | mean | t | 戻り側の寄与 |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|")
for w in (34.0, 21.0, 13.0):
    ent, ext, y, tie, itm, outs = CH[w]
    s = -np.sign(R1[ent])
    prev_out = np.zeros(len(ent), bool); prev_out[1:] = outs[:-1]
    prev_time = np.zeros(len(ent), bool); prev_time[1:] = itm[:-1]
    for nm, a, b in WINDOWS:
        m = (TS[ent] >= a) & (TS[ent] < b)
        m[0] = False
        if m.sum() < 30:
            continue
        x = s[m] * y[m]; day = TS[ent[m]] // 86400
        i0, c0 = ses(x, day)
        tot = x.mean() * m.sum()
        parts = []
        for lbl, sel in (("out", prev_out[m] & ~prev_time[m]), ("back", ~prev_out[m] & ~prev_time[m])):
            xx = x[sel]
            if len(xx) < 10:
                parts.append((len(xx), float("nan"), float("nan"), 0.0)); continue
            ii, cc = ses(xx, day[sel])
            parts.append((len(xx), float(xx.mean()), float(xx.mean() / cc), float(xx.sum())))
        contrib = parts[1][3] / tot if tot != 0 else float("nan")
        say("| %g | %s | %d | %+.5f | %+.2f | %d | %+.5f | %+.2f | %d | %+.5f | %+.2f | **%+.2f** |"
            % (w, nm, int(m.sum()), x.mean(), x.mean() / c0,
               parts[0][0], parts[0][1], parts[0][2], parts[1][0], parts[1][1], parts[1][2], contrib))
say("")

# ---------------- W2 ----------------
say("## W2. tie 規約（同足両抜け → y=−1）が m1 を機械的に正へずらしているか")
say("")
say("| w | 窓 | tie 率 | 対のうち tie 含む率 | m1 全対 | t | m1 tie 対 除外 | t | 変化 | 事前予測 |")
say("|---|---|---|---|---|---|---|---|---|---|")
for w in W_GRID:
    ent, ext, y, tie, itm, outs = CH[w]
    prod = y[1:] * y[:-1]
    tp = tie[1:] | tie[:-1]
    for nm, a, b in WINDOWS[:2]:
        m = (TS[ent[1:]] >= a) & (TS[ent[1:]] < b)
        if m.sum() < 30:
            continue
        x = prod[m]; day = TS[ent[1:][m]] // 86400
        i0, c0 = ses(x, day)
        sel = ~tp[m]
        x2 = x[sel]
        i2, c2 = ses(x2, day[sel])
        ch = x2.mean() / x.mean() - 1 if x.mean() != 0 else float("nan")
        pr = ""
        if w == 2.0 and nm.startswith("OOS"):
            pr = "**PASS(−50%超)**" if ch <= -0.50 else "**FAIL**"
        if w == 34.0 and nm.startswith("OOS"):
            pr = "**PASS(−10%未満)**" if abs(ch) < 0.10 else "**FAIL**"
        say("| %g | %s | %.3f%% | %.3f%% | %+.5f | %+.2f | %+.5f | %+.2f | %+.0f%% | %s |"
            % (w, nm, 100.0 * float(tie[1:][m].mean()), 100.0 * tp[m].mean(),
               x.mean(), x.mean() / c0, x2.mean(), x2.mean() / c2, 100.0 * ch, pr))
say("")
say("### 同じ tie 除外を 腕C に当てる（c84 §1.9 の表の tie 感度）")
say("")
say("| w | 窓 | 腕C 全 | t | 腕C tie 除外 | t | 変化 |")
say("|---|---|---|---|---|---|---|")
for w in W_GRID:
    ent, ext, y, tie, itm, outs = CH[w]
    s = -np.sign(R1[ent])
    for nm, a, b in WINDOWS[:2]:
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 30:
            continue
        x = s[m] * y[m]; day = TS[ent[m]] // 86400
        i0, c0 = ses(x, day)
        sel = ~tie[m]
        x2 = x[sel]; i2, c2 = ses(x2, day[sel])
        say("| %g | %s | %+.5f | %+.2f | %+.5f | %+.2f | %+.0f%% |"
            % (w, nm, x.mean(), x.mean() / c0, x2.mean(), x2.mean() / c2,
               100.0 * (x2.mean() / x.mean() - 1) if x.mean() != 0 else float("nan")))
say("")

# ---------------- W3 ----------------
say("## W3. レジーム部分集合（外を 3 分割）")
say("")
say("| w | 期間 | n | 腕C mean | t | m1 | t |")
say("|---|---|---|---|---|---|---|")
for w in (34.0, 21.0, 13.0):
    ent, ext, y, tie, itm, outs = CH[w]
    s = -np.sign(R1[ent])
    prod = y[1:] * y[:-1]
    for nm, a, b in SUB:
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 30:
            say("| %g | %s | %d | — | — | — | — |" % (w, nm, int(m.sum()))); continue
        x = s[m] * y[m]; day = TS[ent[m]] // 86400
        i0, c0 = ses(x, day)
        m2 = (TS[ent[1:]] >= a) & (TS[ent[1:]] < b)
        x2 = prod[m2]; i2, c2 = ses(x2, TS[ent[1:][m2]] // 86400)
        say("| %g | %s | %d | %+.5f | %+.2f | %+.5f | %+.2f |"
            % (w, nm, int(m.sum()), x.mean(), x.mean() / c0, x2.mean(), x2.mean() / c2))
say("")

# ---------------- W4 ----------------
say("## W4. 衛生: 決着足の高安幅")
say("")
rng_all = (HI - LO) / SIG1
say("| w | 決着足 幅/σ₁ 中央値 | 全足 中央値 | 決着足 p99 | 全足 p99 |")
say("|---|---|---|---|---|")
for w in (34.0, 13.0, 2.0):
    ent, ext, y, tie, itm, outs = CH[w]
    r = rng_all[ext[~itm]]
    say("| %g | %.2f | %.2f | %.2f | %.2f |"
        % (w, float(np.median(r)), float(np.median(rng_all)),
           float(np.percentile(r, 99)), float(np.percentile(rng_all, 99))))
say("")
say("経過 %.1f s" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE", OUT)
