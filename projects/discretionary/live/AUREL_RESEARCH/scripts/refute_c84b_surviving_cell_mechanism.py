# -*- coding: utf-8 -*-
"""
REFUTE 2026-12-04 15:30 — 第2部: X9 で**潰せなかった**セル（外 w=34 腕C・t −3.31・
符号ランダム化 family-wise p = 0.016）の正体を特定する。

第1部の結果: 多重検定では落ちなかった。ならば機構か規約で落とす。

事前固定（走る前に確定）
--------------------------------------------------------------------
Y1 **腕 C は大きい w では「直前足の符号」ではない。** 非重複チェーンは
   「決着足 = 次の建玉足」なので、建玉足のリターン符号は**直前の賭けの決着方向 y_{k−1}**
   とほぼ同一。予測: sign(R1[ent_k]) == y_{k−1} の一致率が w=34 で ≥85%（w が大きいほど高い）。
   成立すれば c84 §1.9 の「腕C = c78/c19 で唯一実在が確認された lag1 平均回帰」という**ラベルが誤り**で、
   実際に測っているのは **−(直前の賭けの決着方向)** ＝ 連続する賭けの系列依存。
   私の負け条件: 一致率 < 70%（＝本当に lag1 の情報）。

Y2 **在/外で符号が揃わない。** 腕C の平均 R を 7×3 格子で印字。
   予測: w ≥ 13 で 在 と 外 の符号が逆（c19 の「5 分 lag1 負は 2021+ で消滅」の帰結）。
   揃ってしまったら私の負け（＝在外一貫の系列依存が残る）。

Y3 **系列依存の直接推定量**: m_1 = mean(y_k · y_{k−1})（端数 TIME 込み／除外の両方）。
   t は日クラスタと「賭け index ブロック（長さ 20/100）」の 2 通り。
   プラセボ = y の巡回シフト 2000 回で |t| の分布。
   予測: w=34 外 の m_1 が プラセボ 95% を超える（＝第1部の t と同じものを見ている）。

Y4 ★**規約の決着打: 1 本ずらすと消えるか。** 建玉を「決着足の次の有効本の close」（gap=1）、
   および 12 本後（gap=12）に変えて同じ測定。
   予測（敵対的）: gap=1 で |t| が 50% 以上落ちる（＝足の端の人工物 / bid-only の
   決着足の close が極値に張り付くことの帰結）。落ちなければ w 尺度の実在。

Y5 **y=±1 記帳のオーバーシュート。** 決着足が窓を飛び越えた分
   over = max(0, open_or_high − up) 等を実測し、R = y·(1+over/w) で再採点。
   予測: w=34 で mean(over)/w ≥ 0.002（= 門 0.0047R の 40% 以上）かつ sd_R が 1 より大きくなる
   （＝c84 の A2「sd(R) は w に不変で 1.000」は記帳の帰結）。

Y6 **多重検定の正直な勘定**: 「連続する賭けは同方向に偏る」は**本サイクルでデータから発見した**仮説。
   7 (w) × 1 (推定量 m_1) の外窓族で BH q=0.10 を印字。在は IS として別に印字。
   昇格は提案しない（9 条・反証レーンに昇格の権限なし）。

安全: 読取りと分析のみ・既存 npz のみ・発注なし・本番非編集・書込は AUREL_RESEARCH 配下のみ。
"""
import os, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "refute_c84b_surviving_cell.md")
C_FIX = 0.16
HMAX = 1440
W_GRID = [34.0, 21.0, 13.0, 8.0, 5.0, 3.0, 2.0]
W_GAP = [34.0, 21.0, 13.0, 8.0, 5.0]


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


WINDOWS = [("IS 2010-2020", epoch(2010, 1, 1), epoch(2021, 1, 1)),
           ("OOS 2021-26H1", epoch(2021, 1, 1), epoch(2026, 7, 1)),
           ("recent 2024-26H1", epoch(2024, 1, 1), epoch(2026, 7, 1))]
L = []


def say(s=""):
    print(s, flush=True); L.append(s)


def ses(x, day):
    x = np.asarray(x, float); n = len(x); mu = x.mean()
    iid = x.std(ddof=1) / np.sqrt(n)
    u, inv = np.unique(day, return_inverse=True)
    g = np.bincount(inv, weights=x - mu)
    return float(iid), float(np.sqrt((g ** 2).sum()) / n)


def se_block(x, blk):
    x = np.asarray(x, float); n = len(x); mu = x.mean()
    nb = n // blk
    if nb < 5:
        return float("nan")
    g = (x[:nb * blk] - mu).reshape(nb, blk).sum(axis=1)
    return float(np.sqrt((g ** 2).sum()) / (nb * blk))


z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi_a, lo_a, cl_a, op_a = (z[k].astype(np.float64) for k in ("high", "low", "close", "open"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl_a) != 0.0)
idx = np.flatnonzero(keep)
TS = ts_all[idx]; HI = hi_a[idx]; LO = lo_a[idx]; CL = cl_a[idx]; OP = op_a[idx]
R1 = np.diff(CL, prepend=CL[0])

say("# REFUTE 第2部 — X9 で潰せなかったセル（外 w=34 腕C）の機構")
say("")
say("生成 %s ／ 有効本 %d ／ 事前固定は docstring" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), len(idx)))
say("")


def chain(w, gap=0, hmax=HMAX):
    """gap=0 は c84 と同一（決着足＝次の建玉足）。gap>0 は決着足の gap 本後に建玉。"""
    n = len(CL)
    cap = n // max(1, (1 + gap)) + 4
    ent = np.empty(cap, dtype=np.int64); ext = np.empty(cap, dtype=np.int64)
    yy = np.empty(cap); ov = np.empty(cap); istime = np.zeros(cap, bool)
    k = 0; i = 0
    chunks = (16, 64, 256, 1024)
    while i < n - 1:
        p = CL[i]; up = p + w; dn = p - w
        end = min(i + 1 + hmax, n)
        j = i + 1; hit = -1; v = 0.0; o = 0.0; ci = 0; itm = False
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1
            kk = min(j + step, end)
            bu = HI[j:kk] >= up; bl = LO[j:kk] <= dn
            bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                if bu[t] and bl[t]:
                    v = -1.0; o = 0.0
                elif bu[t]:
                    v = 1.0
                    o = max(0.0, min(OP[hit], HI[hit]) - up) if OP[hit] > up else 0.0
                else:
                    v = -1.0
                    o = max(0.0, dn - OP[hit]) if OP[hit] < dn else 0.0
                break
            j = kk
        if hit < 0:
            hit = end - 1; v = (CL[hit] - p) / w; itm = True; o = 0.0
        ent[k] = i; ext[k] = hit; yy[k] = v; ov[k] = o; istime[k] = itm
        k += 1
        i = hit + gap
        if i >= n - 1:
            break
    return ent[:k], ext[:k], yy[:k], ov[:k], istime[:k]


CH = {}
for w in W_GRID:
    CH[(w, 0)] = chain(w, 0)
for w in W_GAP:
    for g in (1, 12):
        CH[(w, g)] = chain(w, g)
say("- チェーン構築 %d 本・%.1f s" % (len(CH), time.time() - T0))
say("")

# ---------------- Y1 ----------------
say("## Y1. 腕 C は「直前足の符号」か「直前の賭けの決着方向」か")
say("")
say("| w | 窓 | 賭け n | sign(R1[ent_k]) == y_{k-1} の一致率 | 事前閾 ≥85%(w=34) |")
say("|---|---|---|---|---|")
for w in W_GRID:
    ent, ext, y, ov, itm = CH[(w, 0)]
    sg = np.sign(R1[ent])
    agree = (sg[1:] == np.sign(y[:-1]))
    for nm, a, b in WINDOWS[:2]:
        m = (TS[ent[1:]] >= a) & (TS[ent[1:]] < b)
        if m.sum() < 30:
            continue
        say("| %g | %s | %d | **%.4f** | %s |"
            % (w, nm, int(m.sum()), float(agree[m].mean()),
               ("PASS" if agree[m].mean() >= 0.85 else "—") if w == 34 else ""))
say("")

# ---------------- Y2 ----------------
say("## Y2. 腕 C（= −sign(直前足)）の平均 R と t: 在/外/近年の符号一貫性")
say("")
say("| w | 在 mean | 在 t | 外 mean | 外 t | 近年 mean | 近年 t | 在外 同符号 |")
say("|---|---|---|---|---|---|---|---|")
ARMC = {}
for w in W_GRID:
    ent, ext, y, ov, itm = CH[(w, 0)]
    s = -np.sign(R1[ent])
    row = []
    for nm, a, b in WINDOWS:
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 30:
            row.append((float("nan"), float("nan"))); continue
        x = s[m] * y[m]
        iid, clu = ses(x, TS[ent[m]] // 86400)
        ARMC[(w, nm)] = (float(x.mean()), float(x.mean() / clu), int(m.sum()), x, TS[ent[m]] // 86400)
        row.append((float(x.mean()), float(x.mean() / clu)))
    same = np.sign(row[0][0]) == np.sign(row[1][0])
    say("| %g | %+.5f | %+.2f | %+.5f | %+.2f | %+.5f | %+.2f | %s |"
        % (w, row[0][0], row[0][1], row[1][0], row[1][1], row[2][0], row[2][1],
           "**同**" if same else "逆"))
say("")

# ---------------- Y3 ----------------
say("## Y3. 系列依存の直接推定量 m1 = mean(y_k·y_{k-1})")
say("")
say("| w | 窓 | n 対 | m1 | se_日cl | se_blk20 | se_blk100 | t(日cl) | P(y_k=y_{k-1}) | 巡回プラセボ P(\\|t\\|≥実測) |")
say("|---|---|---|---|---|---|---|---|---|---|")
rng = np.random.default_rng(20261204)
M1 = {}
for w in W_GRID:
    ent, ext, y, ov, itm = CH[(w, 0)]
    prod = y[1:] * y[:-1]
    for nm, a, b in WINDOWS[:2]:
        m = (TS[ent[1:]] >= a) & (TS[ent[1:]] < b)
        if m.sum() < 30:
            continue
        x = prod[m]; day = TS[ent[1:][m]] // 86400
        iid, clu = ses(x, day)
        t = x.mean() / clu
        # 巡回プラセボ: y を回して同じ窓で再計算
        yw = y[1:][m]; ypw = y[:-1][m]
        n2 = len(yw)
        shifts = rng.integers(1, n2 - 1, size=1500)
        pl = np.empty(len(shifts))
        for q, sh in enumerate(shifts):
            xx = yw * np.roll(ypw, sh)
            pl[q] = xx.mean() / (xx.std(ddof=1) / np.sqrt(n2))
        M1[(w, nm)] = (float(x.mean()), float(t), int(n2))
        say("| %g | %s | %d | **%+.5f** | %.5f | %.5f | %.5f | **%+.2f** | %.4f | **%.4f** |"
            % (w, nm, n2, x.mean(), clu, se_block(x, 20), se_block(x, 100), t,
               float((np.sign(yw) == np.sign(ypw)).mean()),
               float((np.abs(pl) >= abs(x.mean() / iid)).mean())))
say("")

# ---------------- Y4 ----------------
say("## Y4. ★建玉を 1 本／12 本ずらすと消えるか（規約の決着打）")
say("")
say("| w | 窓 | gap=0 腕C t | gap=1 腕C t | gap=12 腕C t | gap=0 m1 t | gap=1 m1 t | gap=12 m1 t | 事前閾 gap1 で \\|t\\| −50% |")
say("|---|---|---|---|---|---|---|---|---|")
for w in W_GAP:
    for nm, a, b in WINDOWS[:2]:
        rowC = []; rowM = []
        for g in (0, 1, 12):
            ent, ext, y, ov, itm = CH[(w, g)]
            s = -np.sign(R1[ent])
            m = (TS[ent] >= a) & (TS[ent] < b)
            if m.sum() < 30:
                rowC.append(float("nan")); rowM.append(float("nan")); continue
            x = s[m] * y[m]
            iid, clu = ses(x, TS[ent[m]] // 86400)
            rowC.append(x.mean() / clu)
            prod = y[1:] * y[:-1]
            m2 = (TS[ent[1:]] >= a) & (TS[ent[1:]] < b)
            x2 = prod[m2]
            iid2, clu2 = ses(x2, TS[ent[1:][m2]] // 86400)
            rowM.append(x2.mean() / clu2)
        drop = abs(rowC[1]) / abs(rowC[0]) - 1 if rowC[0] == rowC[0] else float("nan")
        say("| %g | %s | %+.2f | %+.2f | %+.2f | %+.2f | %+.2f | %+.2f | %s（%.0f%%） |"
            % (w, nm, rowC[0], rowC[1], rowC[2], rowM[0], rowM[1], rowM[2],
               "**PASS(消えた)**" if abs(rowC[1]) <= 0.5 * abs(rowC[0]) else "残る", 100 * drop))
say("")

# ---------------- Y5 ----------------
say("## Y5. y=±1 記帳のオーバーシュート（決着足が窓を飛び越えた分）")
say("")
say("| w | 窓 | 飛び越え率 | mean over USD | mean over / w [R] | 門 0.16/w [R] | 比 | sd_R (y) | sd_R (y(1+o/w)) |")
say("|---|---|---|---|---|---|---|---|---|")
for w in W_GRID:
    ent, ext, y, ov, itm = CH[(w, 0)]
    for nm, a, b in WINDOWS[:2]:
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 30:
            continue
        o = ov[m]; yy = y[m]
        g = C_FIX / w
        say("| %g | %s | %.4f%% | %.5f | %.6f | %.6f | **%.2f** | %.4f | %.4f |"
            % (w, nm, 100.0 * (o > 0).mean(), o.mean(), o.mean() / w, g,
               (o.mean() / w) / g, yy.std(ddof=1), (yy * (1 + o / w)).std(ddof=1)))
say("")
say("### 外 w=34 腕C をオーバーシュート込み・TIME 除外で再採点")
say("")
for w in (34.0, 21.0, 13.0):
    ent, ext, y, ov, itm = CH[(w, 0)]
    s = -np.sign(R1[ent])
    for nm, a, b in WINDOWS[:2]:
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 30:
            continue
        day = TS[ent[m]] // 86400
        base = s[m] * y[m]
        full = s[m] * y[m] * (1 + ov[m] / w)
        i1, c1 = ses(base, day); i2, c2 = ses(full, day)
        say("- w=%g %s: 素 %+.5f (t %+.2f) → over 込み %+.5f (t %+.2f) ／ 門 %.5f ／ "
            "net 素 %+.5f ・over 込み %+.5f ・コスト倍(0.32) %+.5f"
            % (w, nm, base.mean(), base.mean() / c1, full.mean(), full.mean() / c2,
               C_FIX / w, base.mean() - C_FIX / w, full.mean() - C_FIX / w,
               full.mean() - 2 * C_FIX / w))
say("")

# ---------------- Y6 ----------------
say("## Y6. 多重検定の正直な勘定（m1 の外窓族 7 セル・BH）")
say("")
from math import erfc, sqrt
ps = []
for w in W_GRID:
    if (w, "OOS 2021-26H1") in M1:
        mu, t, n2 = M1[(w, "OOS 2021-26H1")]
        p = erfc(abs(t) / sqrt(2.0))
        ps.append((w, t, p))
ps.sort(key=lambda r: r[2])
m = len(ps)
say("| 順位 | w | t | 両側 p | BH 閾 (q=0.10) | 棄却 |")
say("|---|---|---|---|---|---|")
rej = 0
for i, (w, t, p) in enumerate(ps, 1):
    thr = 0.10 * i / m
    ok = p <= thr
    rej += ok
    say("| %d | %g | %+.2f | %.2e | %.4f | %s |" % (i, w, t, p, thr, "**棄却**" if ok else "—"))
say("")
say("- 外窓 m1 族 %d セル中 BH q=0.10 で棄却 **%d**。在（IS）は別表 Y3 を参照。" % (m, rej))
say("")
say("経過 %.1f s" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE", OUT)
