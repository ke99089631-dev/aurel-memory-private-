# -*- coding: utf-8 -*-
"""
cycle84d (2026-12-04) — c84c の P1 FAIL（予測/実測 3/21）の機構を特定し、c81 §6 を同一規約で再採点

c84c の算術をやり直すと gain = ρ_nak(E[T])/ρ_bar = σ1·√E[T]/(sd_R·w) = **√ratio / sd_R**
（c84c はこれを 1/(sd_R·√ratio) と書き間違えた＝符号の取り違え。本スクリプトで訂正して検定する）。
ただしこの式は **賭けが互いに独立** を仮定している。barrier 族は小さい w で 1 日に数十本建つので、
日クラスタ se と iid se が乖離するはず。

検定
 D1 両族の iid se と 日クラスタ se の比を印字。
 D2 **iid se で測った gain** が 訂正式 √ratio/sd_R と一致するか（予測 ±10%）。
 D3 **日クラスタ se で測った gain**（= c84c の実測）との差が、クラスタ比の差で説明できるか。
 D4 **c81 §6 の本番 scan 族（19404 本・既存 path キャッシュ）を同じ 2 通りの se で再採点。**
    c81 は iid se（c81e のコードは std/√n）で 1.96se/門 = 0.289（CLOSED）と書いた。
    日クラスタ se でも CLOSED か。門は c80 の固定 USD オーバーヘッド 0.26 USD ÷ risk。
"""
import os, json, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
SCAN = os.path.join(BASE, "data", "refute_c4_scan_paths_2010_2026.json")
OUT = os.path.join(BASE, "data", "c84d_clustering_mechanism.md")
C_FIX = 0.16
OVERHEAD = 0.26          # c80: spread 0.16 + FEED_TOL 0.10
HMAX = 1440
W_GRID = [34.0, 21.0, 13.0, 8.0, 5.0, 3.0, 2.0]
H_GRID = [1, 3, 6, 12, 24, 48, 96, 144, 288]

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())
WINDOWS = [("IS 2010-2020", epoch(2010, 1, 1), epoch(2021, 1, 1)),
           ("OOS 2021-26H1", epoch(2021, 1, 1), epoch(2026, 7, 1))]
L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def ses(x, day):
    x = np.asarray(x, float); n = len(x); mu = x.mean()
    iid = x.std(ddof=1) / np.sqrt(n)
    u, inv = np.unique(day, return_inverse=True)
    g = np.bincount(inv, weights=x - mu)
    clu = float(np.sqrt((g ** 2).sum()) / n)
    return float(iid), clu, len(u)

z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi, lo, cl = (z[k].astype(np.float64) for k in ("high", "low", "close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS = ts_all[idx]; HI = hi[idx]; LO = lo[idx]; CL = cl[idx]
R1 = np.diff(CL, prepend=CL[0])

say("# cycle84d — 「bounded risk が分解能を買う」の正体は **日内クラスタ** だった")
say("")
say("生成 %s ／ 有効本 %d" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), len(idx)))
say("")

def chain(w, hmax=HMAX):
    n = len(CL)
    ent = np.empty(n // 2 + 2, dtype=np.int64); ext = np.empty_like(ent); yv = np.empty(len(ent))
    k = 0; i = 0; chunks = (16, 64, 256, 1024)
    while i < n - 1:
        p = CL[i]; up = p + w; dn = p - w
        end = min(i + 1 + hmax, n); j = i + 1; hit = -1; v = 0.0; ci = 0
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1; kk = min(j + step, end)
            bu = HI[j:kk] >= up; bl = LO[j:kk] <= dn; bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                v = 1.0 if (bu[t] and not bl[t]) else -1.0
                break
            j = kk
        if hit < 0:
            hit = end - 1; v = (CL[hit] - p) / w
        ent[k] = i; ext[k] = hit; yv[k] = v; k += 1; i = hit
        if i >= n - 1:
            break
    return ent[:k], ext[:k], yv[:k]
CH = {w: chain(w) for w in W_GRID}

say("## D1. 両族の se（iid vs 日クラスタ）")
say("")
NAK = {}
for nm, a, b in WINDOWS:
    m = (TS >= a) & (TS < b); ii = np.flatnonzero(m)
    P = CL[ii]; r = R1[ii]; tsw = TS[ii]
    medp = float(np.median(P)); c_bp = 1e4 * C_FIX / medp
    rb = 1e4 * r / np.maximum(P, 1e-9)
    cb = np.concatenate(([0.0], np.cumsum(rb)))
    sig1 = float(rb[1:].std(ddof=1))
    NAK[(nm, "meta")] = (c_bp, sig1, medp, len(ii))
    say("**naked %s**（門 %.4f bp・σ1 %.4f bp）" % (nm, c_bp, sig1))
    say("")
    say("| h | ブロック n | 日数 | se_iid | se_cl | se_cl/se_iid | ρ_iid | ρ_cl |")
    say("|---|---|---|---|---|---|---|---|")
    for h in H_GRID:
        nb = (len(ii) - 1) // h
        if nb < 30:
            continue
        s0 = np.arange(nb) * h
        Rh = cb[s0 + h] - cb[s0]
        iid, clu, nd = ses(Rh, tsw[s0] // 86400)
        NAK[(nm, h)] = (iid, clu)
        say("| %d | %d | %d | %.4f | %.4f | **%.3f** | %.3f | %.3f |"
            % (h, nb, nd, iid, clu, clu / iid, 1.96 * iid / c_bp, 1.96 * clu / c_bp))
    say("")

BAR = {}
for nm, a, b in WINDOWS:
    say("**barrier %s**（腕 N = 常に買い）" % nm)
    say("")
    say("| w | 賭け n | 日数 | 1 日あたり本数 | sd_R | se_iid | se_cl | se_cl/se_iid | ρ_iid | ρ_cl |")
    say("|---|---|---|---|---|---|---|---|---|---|")
    for w in W_GRID:
        ent, ext, y = CH[w]
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 30:
            continue
        yy = y[m]; day = TS[ent[m]] // 86400
        iid, clu, nd = ses(yy, day)
        g = C_FIX / w
        ET = float((ext - ent)[m].mean()); sd_R = float(yy.std(ddof=1))
        BAR[(nm, w)] = (iid, clu, ET, sd_R)
        say("| %g | %d | %d | %.1f | %.3f | %.5f | %.5f | **%.3f** | %.3f | %.3f |"
            % (w, m.sum(), nd, m.sum() / nd, sd_R, iid, clu, clu / iid,
               1.96 * iid / g, 1.96 * clu / g))
    say("")

say("## D2/D3. 訂正式 gain = √ratio / sd_R の検定（iid と クラスタで別々に）")
say("")
say("> ratio = E[T]/(w/σ1_usd)²（c84b B2）。gain = ρ_nak(h=E[T]) / ρ_bar。")
say("")
def logint(nm, h, which):
    hs = [k[1] for k in NAK if k[0] == nm and k[1] != "meta"]
    hs = sorted(hs)
    xs = np.log(np.array(hs, float))
    ys = np.log(np.array([NAK[(nm, k)][which] for k in hs]))
    return float(np.exp(np.interp(np.log(h), xs, ys)))

okI = okC = tot = 0
for nm, a, b in WINDOWS:
    c_bp, sig1, medp, nvalid = NAK[(nm, "meta")]
    sig_usd = sig1 * medp / 1e4
    say("**%s**（σ1 %.4f USD/本）" % (nm, sig_usd))
    say("")
    say("| w | E[T] | ratio | 予測 √ratio/sd_R | gain_iid | 予測/gain_iid | gain_cl | 予測/gain_cl |")
    say("|---|---|---|---|---|---|---|---|")
    for w in W_GRID:
        if (nm, w) not in BAR:
            continue
        iid, clu, ET, sd_R = BAR[(nm, w)]
        g = C_FIX / w
        rb_i = 1.96 * iid / g; rb_c = 1.96 * clu / g
        rn_i = 1.96 * logint(nm, ET, 0) / c_bp
        rn_c = 1.96 * logint(nm, ET, 1) / c_bp
        ratio = ET / (w / sig_usd) ** 2
        pred = np.sqrt(ratio) / sd_R
        gi = rn_i / rb_i; gc = rn_c / rb_c
        tot += 1
        okI += abs(pred / gi - 1) <= 0.10
        okC += abs(pred / gc - 1) <= 0.10
        say("| %g | %.1f | %.3f | **%.3f** | %.3f | %.3f | %.3f | %.3f |"
            % (w, ET, ratio, pred, gi, pred / gi, gc, pred / gc))
    say("")
say("- **D2: 訂正式が ±10%% に入るセル — iid se で %d/%d ／ 日クラスタ se で %d/%d**" % (okI, tot, okC, tot))
say("")

say("## D4. c81 §6 の本番 scan 族を同一規約で再採点（既存 path キャッシュのみ・新規 scan なし）")
say("")
d = json.load(open(SCAN, "r", encoding="utf-8"))
tr = d["trades"]
Rv = np.array([t["R"] for t in tr], float)
risk = np.array([t["risk"] for t in tr], float)
et = np.array([t["entry_time"] for t in tr], np.int64)
hold = np.array([t["hold"] for t in tr], float)
say("- 本数 %d ／ 平均保持 %.1f 本（c81 報告 43.9）／ 1 賭け sd **%.4f R**（c81 報告 1.0864）"
    % (len(Rv), hold.mean(), Rv.std(ddof=1)))
say("")
say("| 窓 | n | 日数 | 1 日あたり | sd_R | 門 g (0.26USD/risk) | se_iid | se_cl | se_cl/se_iid | **ρ_iid** | **ρ_cl** | 判定(iid→cl) |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|")
for nm, a, b in [("全 2010-26H1", 0, 2 ** 62)] + WINDOWS:
    m = (et >= a) & (et < b)
    if m.sum() < 30:
        continue
    x = Rv[m]; day = et[m] // 86400
    iid, clu, nd = ses(x, day)
    g = float(np.mean(OVERHEAD / risk[m]))
    say("| %s | %d | %d | %.2f | %.4f | %.4f | %.5f | %.5f | **%.3f** | **%.3f** | **%.3f** | %s → %s |"
        % (nm, m.sum(), nd, m.sum() / nd, x.std(ddof=1), g, iid, clu, clu / iid,
           1.96 * iid / g, 1.96 * clu / g,
           "CLOSED" if 1.96 * iid / g <= 1 else "UNDECIDED",
           "CLOSED" if 1.96 * clu / g <= 1 else "UNDECIDED"))
say("")
# 同地平 naked との比較（本番族の壁幅を実測で）
say("### 本番 scan vs 同保持時間の naked（両方 日クラスタ se・門は両方 0.26 USD に揃える）")
say("")
say("> 一般化した式: **gain = (√ratio / sd_R) × √coverage**、coverage = n_bets·E[T]/n_valid（族が時間を")
say("> 敷き詰める割合）。私の対称チェーンは coverage ≡ 1 なので D2 の式で足りたが、本番族は")
say("> 選抜された setup なので coverage < 1。c81 はこれを √0.73 として別勘定していた。")
say("")
for nm, a, b in WINDOWS:
    m = (et >= a) & (et < b)
    if m.sum() < 30:
        continue
    c_bp, sig1, medp, nvalid = NAK[(nm, "meta")]
    sig_usd = sig1 * medp / 1e4
    x = Rv[m]; day = et[m] // 86400
    iid, clu, nd = ses(x, day)
    g = float(np.mean(OVERHEAD / risk[m]))
    T = float(hold[m].mean()); wbar = float(np.median(risk[m]))
    ratio = T / (wbar / sig_usd) ** 2
    cov = m.sum() * T / nvalid
    rb_i = 1.96 * iid / g; rb_c = 1.96 * clu / g
    gb = c_bp * (OVERHEAD / C_FIX)                 # 門を 0.26 USD に揃える（bp）
    rn_i = 1.96 * logint(nm, T, 0) / gb
    rn_c = 1.96 * logint(nm, T, 1) / gb
    pred = np.sqrt(ratio) / x.std(ddof=1) * np.sqrt(cov)
    # c81 が使った「per-trade の σ√h/risk」を再現してみる
    per_trade = float(np.mean(sig_usd * np.sqrt(hold[m]) / risk[m]))
    say("- **%s**: 保持 %.1f 本・壁幅 中央値 %.2f USD・σ√T %.2f USD → ratio %.3f・coverage %.3f"
        % (nm, T, wbar, sig_usd * np.sqrt(T), ratio, cov))
    say("  ρ_scan iid **%.3f** / cl **%.3f** ／ ρ_naked(同保持・同門) iid %.3f / cl %.3f"
        % (rb_i, rb_c, rn_i, rn_c))
    say("  → **gain 実測 iid %.2f ／ クラスタ %.2f** vs 一般化式の予測 **%.2f**（√ratio %.2f ÷ sd_R %.3f × √cov %.3f）"
        % (rn_i / rb_i, rn_c / rb_c, pred, np.sqrt(ratio), x.std(ddof=1), np.sqrt(cov)))
    say("  c81 の「naked 1 賭け sd 2.476R」= per-trade 平均 σ·√hold_i/risk_i を再現 → **%.3f**"
        % per_trade)
    say("  （集計版 √ratio %.2f との差は per-trade の Jensen。ρ は族全体の 1 つの se なので集計版が正しい。）"
        % np.sqrt(ratio))
say("")
say("経過 %.1f s" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE", OUT)
