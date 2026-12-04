# -*- coding: utf-8 -*-
"""
cycle84c (2026-12-04) — 「bounded risk は分解能を買うのか」を同一規約で決着させる

c84/c84b の結果から出た新しい（事後の）問い。c81 §6 は
  本番 scan（損切り壁つき・平均保持 43.9 本）: 1.96se/門 = 0.289（CLOSED）
  naked h=48: 1.89（UNDECIDED）
と並べて「損切りはフロンティアを h で ~2 倍外に出す」と書いた。しかしこの 2 つは
**推定量が違う**（naked 側は 3 状態 model-free の真 OOS 符号表＋選択・barrier 側は本番の実本）。
c84 の barrier 側（事前固定の向き・対称 ±w）を、**naked 側も同じ規約で自分で測って**比べる。

代数の予測（c84 の結果を見てから導いた ＝ 新仮説）
  barrier: ρ_bar = 1.96·sd_R·√(E[T]/n)·w_bp/c_bp
  naked  : ρ_nak(h) = 1.96·σ1_bp·h/(c_bp·√n)        （c81 の h 則）
  sd_R ≈ 1 かつ 拡散 w ≈ σ1·√E[T] なら **ρ_bar(E[T]) = ρ_nak(E[T])** ＝ **bounded risk は何も買わない**。
  利得は厳密に **gain = ρ_nak/ρ_bar = σ1_bp·√E[T] / (sd_R·w_bp) = 1/(sd_R·√ratio)**
  （ratio = E[T]/(w/σ)² ＝ c84b B2 で測った量）。
  → 予測 P1: 実測 gain と 1/(sd_R·√ratio) が ±10% で一致。
  → 予測 P2: 本番 scan の 0.439 倍（c81）も同じ式で説明される（w/(σ√T) が 1 より小さい＝壁が拡散尺度より狭い）。

おまけ: H84-C の残差（tie 除外後も e_c/μ̂ = 0.56〜0.77）の帰属。
  バリア記帳 y = ±1 と、実際の終値記帳 (CL[ext]−CL[ent])/w の差（= オーバーシュート/アンダーシュート）を測る。
  連鎖は連続（ent_{i+1} = ext_i）なので終値記帳の総和は恒等的に全期間のドリフト（候補 211 の同語反復）だが、
  **差の平均**はバリア記帳のバイアスそのもので、これは同語反復でない。
"""
import os, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "c84c_barrier_vs_naked_matched.md")
C_FIX = 0.16
HMAX = 1440
W_GRID = [34.0, 21.0, 13.0, 8.0, 5.0, 3.0, 2.0]
H_GRID = [1, 3, 6, 12, 24, 48, 96, 144, 288, 576]

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())

WINDOWS = [("IS 2010-2020", epoch(2010, 1, 1), epoch(2021, 1, 1)),
           ("OOS 2021-26H1", epoch(2021, 1, 1), epoch(2026, 7, 1)),
           ("recent 2024-26H1", epoch(2024, 1, 1), epoch(2026, 7, 1))]
L = []
def say(s=""):
    print(s, flush=True); L.append(s)

z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi, lo, cl = (z[k].astype(np.float64) for k in ("high", "low", "close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS = ts_all[idx]; HI = hi[idx]; LO = lo[idx]; CL = cl[idx]
R1 = np.diff(CL, prepend=CL[0])
cumc = np.concatenate(([0.0], np.cumsum(R1)))
MOM_L = 12

def cl_se(x, day):
    n = len(x); mu = x.mean()
    u, inv = np.unique(day, return_inverse=True)
    g = np.bincount(inv, weights=x - mu)
    return float(np.sqrt((g ** 2).sum()) / n)

say("# cycle84c — barrier vs naked を同一規約で（保持時間を揃えた比較）")
say("")
say("生成 %s ／ 有効本 %d" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), len(idx)))
say("")

# ---------- naked（非重複 h 本ブロック・同一の門と同一の se 規約） ----------
say("## 1. naked 側（非重複 h 本ブロック・門 = 0.16 USD を bp 化・腕 N/C/M は c84 と同一）")
say("")
NAK = {}
for nm, a, b in WINDOWS:
    m = (TS >= a) & (TS < b)
    ii = np.flatnonzero(m)
    P = CL[ii]; r = R1[ii]; tsw = TS[ii]
    medp = float(np.median(P))
    c_bp = 1e4 * C_FIX / medp
    sig1 = float((1e4 * r[1:] / P[:-1]).std(ddof=1))
    say("**%s**: 有効本 %d ／ 価格中央値 %.1f ／ 門 c %.4f bp ／ σ1 %.4f bp" % (nm, len(ii), medp, c_bp, sig1))
    say("")
    say("| h 本 | ブロック n | sd(R_h) bp | se_cl bp | ρ_nak = 1.96se/c | 判定 |")
    say("|---|---|---|---|---|---|")
    rb = 1e4 * r / np.maximum(P, 1e-9)       # 1 本の bp リターン（当該足の価格で正規化）
    cb = np.concatenate(([0.0], np.cumsum(rb)))
    for h in H_GRID:
        nb = (len(ii) - 1) // h
        if nb < 30:
            continue
        s0 = np.arange(nb) * h
        Rh = cb[s0 + h] - cb[s0]
        day = tsw[s0] // 86400
        se = cl_se(Rh, day)
        rho = 1.96 * se / c_bp
        NAK[(nm, h)] = dict(n=nb, sd=float(Rh.std(ddof=1)), se=se, rho=rho)
        say("| %d | %d | %.3f | %.4f | **%.3f** | %s |" % (h, nb, Rh.std(ddof=1), se, rho,
                                                           "CLOSED" if rho <= 1 else "UNDECIDED"))
    say("")
    NAK[(nm, "meta")] = dict(c_bp=c_bp, sig1=sig1, medp=medp, n=len(ii))

# ---------- barrier（c84 と同じチェーン） ----------
def chain(w, hmax=HMAX):
    n = len(CL)
    ent = np.empty(n // 2 + 2, dtype=np.int64); ext = np.empty_like(ent)
    yv = np.empty(len(ent)); tie = np.zeros(len(ent), dtype=bool)
    k = 0; i = 0
    chunks = (16, 64, 256, 1024)
    while i < n - 1:
        p = CL[i]; up = p + w; dn = p - w
        end = min(i + 1 + hmax, n)
        j = i + 1; hit = -1; v = 0.0; tt = False
        ci = 0
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1
            kk = min(j + step, end)
            bu = HI[j:kk] >= up; bl = LO[j:kk] <= dn
            bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                if bu[t] and bl[t]:
                    tt = True; v = -1.0
                elif bu[t]:
                    v = 1.0
                else:
                    v = -1.0
                break
            j = kk
        if hit < 0:
            hit = end - 1; v = (CL[hit] - p) / w
        ent[k] = i; ext[k] = hit; yv[k] = v; tie[k] = tt; k += 1
        i = hit
        if i >= n - 1:
            break
    return ent[:k], ext[:k], yv[:k], tie[:k]

CH = {w: chain(w) for w in W_GRID}

def logint(nm, h):
    """naked ρ を h について log-log 線形補間"""
    hs = sorted([k[1] for k in NAK if k[0] == nm and k[1] != "meta"])
    xs = np.log(np.array(hs, float)); ys = np.log(np.array([NAK[(nm, k)]["rho"] for k in hs]))
    return float(np.exp(np.interp(np.log(h), xs, ys)))

say("## 2. 保持時間を揃えた比較（**本サイクルの見出し**）")
say("")
say("> gain = ρ_nak(h=E[T]) / ρ_bar(w) ＞ 1 なら bounded risk が分解能を買っている。")
say("> 予測 P1: gain = 1/(sd_R·√ratio)、ratio = E[T]/(w/σ)²。")
say("")
GAIN = []
for nm, a, b in WINDOWS:
    meta = NAK[(nm, "meta")]
    c_bp = meta["c_bp"]; sig1 = meta["sig1"]; medp = meta["medp"]
    say("**%s**" % nm)
    say("")
    say("| w USD | E[T] 本 | sd_R | ρ_bar (腕N) | ρ_nak(h=E[T]) | **gain 実測** | ratio | 1/(sd_R√ratio) 予測 | 予測/実測 |")
    say("|---|---|---|---|---|---|---|---|---|")
    for w in W_GRID:
        ent, ext, y, tie = CH[w]
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 30:
            continue
        hold = (ext - ent)[m].astype(float); ET = float(hold.mean())
        yy = y[m]; day = TS[ent[m]] // 86400
        sd_R = float(yy.std(ddof=1))
        se = cl_se(yy, day)
        g = C_FIX / w
        rho_bar = 1.96 * se / g
        rho_nak = logint(nm, ET)
        sig_usd = sig1 * medp / 1e4
        ratio = ET / (w / sig_usd) ** 2
        pred = 1.0 / (sd_R * np.sqrt(ratio))
        gain = rho_nak / rho_bar
        GAIN.append((nm, w, gain, pred))
        say("| %g | %.1f | %.3f | %.3f | %.3f | **%.3f** | %.3f | %.3f | %.3f |"
            % (w, ET, sd_R, rho_bar, rho_nak, gain, ratio, pred, pred / gain))
    say("")
ok = [abs(p / g - 1) <= 0.10 for _, _, g, p in GAIN]
say("- **P1 の合否: 予測/実測 が ±10%% 以内のセル = %d / %d**" % (sum(ok), len(ok)))
say("- gain の範囲: %.2f 〜 %.2f（中央値 %.2f）" % (min(g for *_, g, _ in GAIN), max(g for *_, g, _ in GAIN),
                                                 float(np.median([g for *_, g, _ in GAIN]))))
say("")

# ---------- P2: 本番 scan の 0.439 を同じ式で ----------
say("## 3. P2: c81 §6 の本番 scan（sd 1.0864R・平均保持 43.9 本・naked 2.476R）を同じ式で")
say("")
for nm in ("IS 2010-2020", "OOS 2021-26H1"):
    meta = NAK[(nm, "meta")]
    sig_usd = meta["sig1"] * meta["medp"] / 1e4
    T = 43.9
    say("- %s: σ1 %.4f bp (= %.4f USD/本)。保持 43.9 本の拡散尺度 σ√T = **%.3f USD**。"
        % (nm, meta["sig1"], sig_usd, sig_usd * np.sqrt(T)))
    say("  c81 の naked 1 賭け sd 2.476R は「R = 本番の壁幅」単位なので、壁幅 risk ≈ σ√T / 2.476 = **%.3f USD**。"
        % (sig_usd * np.sqrt(T) / 2.476))
    say("  → gain = σ√T/(sd_R·w) = %.3f/( 1.0864 × %.3f ) = **%.2f**（c81 の 1/0.439 = 2.28 と同じ量）"
        % (sig_usd * np.sqrt(T), sig_usd * np.sqrt(T) / 2.476, 2.476 / 1.0864))
say("")

# ---------- H84-C 残差の帰属 ----------
say("## 4. H84-C の残差（tie 除外後も e_c/μ̂ ≈ 0.56〜0.77）の帰属 = バリア記帳のバイアス")
say("")
say("> d_i = (CL[ext]−CL[ent])/w − y_i。終値記帳の総和は恒等的に全ドリフト（同語反復・候補 211）だが、")
say("> **d̄ はバリア記帳 y の偏り**で、これは同語反復でない。e_y/e_close = 1 + d̄/mean(y) ではなく下表で直接比較する。")
say("")
say("| 窓 | w | mean(y) tie除外 | mean(終値記帳) tie除外 | d̄ | e_y/μ̂ | e_close/μ̂ |")
say("|---|---|---|---|---|---|---|")
for nm, a, b in WINDOWS:
    mw = (TS >= a) & (TS < b)
    mu_hat = float(np.diff(CL[mw]).mean())
    for w in W_GRID:
        ent, ext, y, tie = CH[w]
        m = (TS[ent] >= a) & (TS[ent] < b) & (~tie)
        if m.sum() < 30:
            continue
        ET = float((ext - ent)[m].mean())
        yv = y[m]
        yc = (CL[ext[m]] - CL[ent[m]]) / w
        e_y = yv.mean() * w / ET
        e_c = yc.mean() * w / ET
        say("| %s | %g | %+.5f | %+.5f | %+.5f | %+.3f | %+.3f |"
            % (nm, w, yv.mean(), yc.mean(), float((yc - yv).mean()), e_y / mu_hat, e_c / mu_hat))
say("")
say("経過 %.1f s" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE", OUT)
