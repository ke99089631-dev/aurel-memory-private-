# -*- coding: utf-8 -*-
"""
[REFUTE] cycle88 — 攻撃 C: 約定模型（抜けた足）・別の在外分割・恒等式の射程・先読み監査
=====================================================================================
標的 1 (T-C1・本攻撃の本命) = **バリア走査が「落とした足」の高安を見ていない**
  c84/c85/c88 は母数を `keep = (diff(ts)==300) & (diff(close)!=0)` で作り、
  以後 HI/LO/CL を **有効足だけに圧縮**してバリア走査する。
  ⇒ 圧縮配列で隣接する 2 本が、生の時間軸では **週末・日次ブレイク・stale 区間を跨ぐ**ことがあり、
     その間の足の高安（= ギャップ寄りのレンジ）は**走査から消えている**。
  バリア族の決着は高安への接触で決まるので、これは約定模型の穴である。
  検定 = **entry と σ₁ と w は c88 と逐語同一のまま、走査だけ生の全格子（1728576 本）で行う**。
         m1 が動くなら c88 の数字は約定模型の産物。
  事前固定の破壊条件: 主幾何 w/σ₁=24.1 の m1 が **25% 以上動く**、または符号が変わる。

標的 2 (T-C2) = c88 §9 保留「在/外ともに正で符号一致」
  検定 = 別の在外分割を 5 通り（等本数 2/4/6 分割・暦 2016 分割・偶奇年）。
  事前固定の破壊条件: 等本数 6 分割で **正が 4 未満**（＝符号一致は 2 分割の偶然）。

標的 3 (T-C3) = c88 §1③ 在 MID の z +2.72（H88-A の設計の出発点）
  検定 = 在の 3 帯に **step-down max-T**（巡回シフト帰無・候補 213）で多重性補正した p を与える。
  事前固定の破壊条件: 在 MID の調整 p > 0.05 ⇒ H88-A は「在で有意でなかったセル」を外に当てに行った設計。

標的 4 (T-C4) = c88 §2.2「x_t = y_t·y_(t-1) = s_t は厳密な恒等式・今後 barrier 族の事前固定には必ず付ける」
  検定 = w 格子で |y|≠1 を含むペアの割合と、恒等式からの実測乖離を印字。
  事前固定の破壊条件: 主幾何で乖離ペア > 5%、または w=48 で > 50% ⇒ 処方「必ず付ける」は射程外。

標的 5 (T-C5) = 先読み・生存者監査（壊れないことを確認する側）
  ER の known ラグ／σ₁ の過去性／三分位切り口の在限定／窓境界の y_(t-1) 漏れ を数値で監査。

------------------------------------------------------------------------------------
[母数・幾何] c88 と逐語同一。再現合格条件: 主幾何 賭け 2966・m1 +0.04036。
"""
import os, time
import numpy as np
from datetime import datetime, timezone
from math import erfc, sqrt

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
ERC = os.path.join(BASE, "data", "macro", "XAU_daily_er.csv")
OUT = os.path.join(BASE, "data", "refute_c88c_result.md")

HMAX = 1440
NROLL = 2000
NSHIFT = 2000
RNG = np.random.default_rng(8803)
WGRID = [6.0, 12.0, 24.1, 48.0]

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())

T_OOS = epoch(2021, 1, 1)
T_END = epoch(2026, 7, 1)

def se_day(x, day):
    u, inv = np.unique(day, return_inverse=True)
    s = np.bincount(inv, weights=x - x.mean(), minlength=len(u))
    return float(np.sqrt((s ** 2).sum()) / len(x))

z = np.load(NPZ)
TSR = z["ts"].astype(np.int64)
HIR, LOR, CLR = (z[k].astype(np.float64) for k in ("high", "low", "close"))
keep = np.zeros(len(TSR), dtype=bool)
keep[1:] = (np.diff(TSR) == 300) & (np.diff(CLR) != 0.0)
idx = np.flatnonzero(keep)
TS, HI, LO, CL = TSR[idx], HIR[idx], LOR[idx], CLR[idx]
assert len(idx) == 1165690, len(idx)
n = len(CL)
NRAW = len(TSR)
absd = np.abs(np.diff(CL))
cum = np.concatenate(([0.0], np.cumsum(absd)))
SIG = np.full(n, np.nan)
kk = np.arange(NROLL, n)
SIG[kk] = 1.2533 * (cum[kk] - cum[kk - NROLL]) / NROLL


def chain(wvec, H, Lw, Cc, hmax=HMAX, i0=NROLL, nn=None):
    """c88 と逐語同一の連鎖。H/Lw/Cc の配列と同じ添字空間で動く。"""
    nn = len(Cc) if nn is None else nn
    cap = nn // 2 + 8
    ent = np.empty(cap, dtype=np.int64); ext = np.empty(cap, dtype=np.int64)
    yy = np.empty(cap); kd = np.empty(cap, dtype=np.int8); ww = np.empty(cap)
    kc = 0; i = i0; chunks = (16, 64, 256, 1024)
    while i < nn - 1:
        w = wvec[i]
        if not np.isfinite(w) or w <= 0:
            i += 1; continue
        P = Cc[i]; up = P + w; dn = P - w; end = min(i + 1 + hmax, nn)
        j = i + 1; hit = -1; yv = 0.0; kd_ = 1; ci = 0
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1; ke = min(j + step, end)
            bu = H[j:ke] >= up; bl = Lw[j:ke] <= dn; bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                if bu[t] and bl[t]:
                    yv = -1.0; kd_ = 2
                else:
                    yv = 1.0 if bu[t] else -1.0
                break
            j = ke
        if hit < 0:
            hit = end - 1; yv = (Cc[hit] - P) / w; kd_ = 0
        ent[kc] = i; ext[kc] = hit; yy[kc] = yv; kd[kc] = kd_; ww[kc] = w; kc += 1
        i = hit
        if i >= nn - 1:
            break
    return ent[:kc], ext[:kc], yy[:kc], kd[:kc], ww[:kc]


def pack(ENT, EXT, Y, KD, WB, tsv):
    TSE = tsv[ENT]
    s = TSE < T_END
    ENT, EXT, Y, KD, WB, TSE = ENT[s], EXT[s], Y[s], KD[s], WB[s], TSE[s]
    x = Y[1:] * Y[:-1]
    d = (TSE // 86400)[1:]
    se = se_day(x, d)
    return dict(ENT=ENT, EXT=EXT, Y=Y, KD=KD, WB=WB, TSE=TSE, x=x, day=d,
                n=len(x), m=float(x.mean()), se=se, t=float(x.mean() / se),
                time_rate=float((KD == 0).mean()))


say("# [REFUTE] cycle88 攻撃 C — 約定模型・別分割・恒等式の射程・先読み監査")
say("")
say("生成: %s ／ 事前固定は本スクリプト docstring" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

# ---------------------------------------------------------------- 再現
BASE_C = {}
for w in WGRID:
    BASE_C[w] = pack(*chain(w * SIG, HI, LO, CL), tsv=TS)
say("## 0. 再現")
say("")
say("- 主幾何 賭け **%d**（c88: 2966）・m1 **%+.5f**（c88: +0.04036）・t %+.2f"
    % (len(BASE_C[24.1]["Y"]), BASE_C[24.1]["m"], BASE_C[24.1]["t"]))
say("")

# ---------------------------------------------------------------- T-C1 約定模型
say("## 1. ★T-C1（本命）: バリア走査が「落とした足」の高安を見ていない")
say("")
gap = np.diff(TS)
nseam = int((gap != 300).sum())
say("- 生格子 **%d 本**／有効足 **%d 本**（%.1f%%）。**圧縮後に隣接する有効足のうち、生の時間軸で 300 s でない継ぎ目は %d 箇所（%.2f%%）**"
    % (NRAW, n, 100.0 * n / NRAW, nseam, 100.0 * nseam / (n - 1)))
say("- 継ぎ目の時間差: 中位 **%.0f s**・95 分位 %.0f s・最大 %.0f s（= %.1f 日）"
    % (float(np.median(gap[gap != 300])), float(np.percentile(gap[gap != 300], 95)),
       float(gap[gap != 300].max()), float(gap[gap != 300].max()) / 86400.0))
# 継ぎ目に消えた生足のレンジが w に対してどれだけ大きいか
seam_pos = np.flatnonzero(gap != 300)
say("- 継ぎ目に飛ばされた生足の本数: 合計 **%d 本**（= 走査から消えた高安の本数）"
    % int(((idx[1:] - idx[:-1] - 1)[seam_pos]).sum()))
say("")
say("検定: **entry・σ₁・w は c88 と逐語同一のまま、走査だけ生の全格子で行う**（entry 添字を生格子に写す）。")
say("")
# 生格子版: entry は有効足のみ、走査は生格子の全足
W_RAW = np.full(NRAW, np.nan)
W_RAW[idx] = 24.1 * SIG
SIGRAW = np.full(NRAW, np.nan)
SIGRAW[idx] = SIG


def chain_rawscan(wsig, hmax_raw):
    """entry = 有効足（c88 と同じ w_i）、走査 = 生格子の全足。hmax は生足本数で与える。"""
    wr = np.full(NRAW, np.nan)
    wr[idx] = wsig * SIG
    # 有効足でない位置は entry 不可 → chain 内の isfinite(w) 判定で自動スキップ
    return chain(wr, HIR, LOR, CLR, hmax=hmax_raw, i0=int(idx[NROLL]), nn=NRAW)


say("| 走査格子 | hmax | 賭け n | TIME 率 | m1 | se | t | c88 比 |")
say("|---|---|---|---|---|---|---|---|")
say("| 有効足のみ（c88） | 1440 有効足 | %d | %.1f%% | %+.5f | %.5f | %+.2f | 1.00× |"
    % (BASE_C[24.1]["n"] + 1, 100 * BASE_C[24.1]["time_rate"], BASE_C[24.1]["m"],
       BASE_C[24.1]["se"], BASE_C[24.1]["t"]))
RAWRES = {}
for hr in (1440, 2135):      # 2135 ≈ 1440 / 0.6744（有効足率）で保有時間を揃えた版
    r = pack(*chain_rawscan(24.1, hr), tsv=TSR)
    RAWRES[hr] = r
    say("| **生の全格子** | %d 生足 | %d | %.1f%% | **%+.5f** | %.5f | **%+.2f** | **%.2f×** |"
        % (hr, r["n"] + 1, 100 * r["time_rate"], r["m"], r["se"], r["t"],
           r["m"] / BASE_C[24.1]["m"]))
say("")
rel = min(abs(RAWRES[h]["m"] / BASE_C[24.1]["m"] - 1.0) for h in RAWRES)
sgn_ok = all(np.sign(RAWRES[h]["m"]) == np.sign(BASE_C[24.1]["m"]) for h in RAWRES)
say("- 最小の相対変化 = **%.1f%%**・符号 %s" % (100 * rel, "不変" if sgn_ok else "**反転**"))
say("- **T-C1 判定: %s**（事前固定: 25%% 以上の変化 または 符号反転で破壊）"
    % ("**破壊 BROKEN**" if (rel >= 0.25 or not sgn_ok) else "非破壊"))
say("")

# ---------------------------------------------------------------- T-C2 別分割
say("## 2. T-C2: 別の在外分割 5 通り（c88 §9「在/外ともに正で符号一致」）")
say("")
b = BASE_C[24.1]
x = b["x"]; d = b["day"]; tse = b["TSE"][1:]
yr = np.array([datetime.fromtimestamp(int(t), tz=timezone.utc).year for t in tse])


def blk(labels, names):
    out = []
    for lab, nm in zip(labels, names):
        if lab.sum() < 40:
            out.append((nm, int(lab.sum()), float("nan"), float("nan"), float("nan")))
            continue
        xx = x[lab]; se = se_day(xx, d[lab])
        out.append((nm, int(lab.sum()), float(xx.mean()), se, float(xx.mean() / se)))
    return out


SPLITS = []
# 等本数 K 分割
for K in (2, 4, 6):
    edges = np.linspace(0, len(x), K + 1).astype(int)
    labs = [np.zeros(len(x), dtype=bool) for _ in range(K)]
    for q in range(K):
        labs[q][edges[q]:edges[q + 1]] = True
    SPLITS.append(("等本数 %d 分割" % K, blk(labs, ["B%d" % (q + 1) for q in range(K)])))
# 暦 2016 分割
t16 = epoch(2016, 1, 1)
SPLITS.append(("暦 2016 分割", blk([tse < t16, tse >= t16], ["〜2015", "2016〜"])))
# 偶奇年
SPLITS.append(("偶奇年", blk([(yr % 2) == 0, (yr % 2) == 1], ["偶数年", "奇数年"])))
# c88 の分割（参照）
SPLITS.insert(0, ("c88 の分割（参照）", blk([tse < T_OOS, tse >= T_OOS], ["在", "外"])))

say("| 分割 | ブロック | n | m1 | se | t |")
say("|---|---|---|---|---|---|")
POS6 = None
for nm, rows in SPLITS:
    for (bn, nn_, mm, ss, tt) in rows:
        say("| %s | %s | %d | %+.5f | %.5f | %+.2f |" % (nm, bn, nn_, mm, ss, tt))
    if nm == "等本数 6 分割":
        POS6 = sum(1 for r in rows if r[2] > 0)
say("")
allpos = {}
for nm, rows in SPLITS:
    k = sum(1 for r in rows if r[2] > 0)
    allpos[nm] = (k, len(rows))
    say("- %s: 正 **%d/%d**" % (nm, k, len(rows)))
say("")
say("- **T-C2 判定: %s**（事前固定: 等本数 6 分割で正が 4 未満なら破壊）"
    % ("**破壊 BROKEN**" if POS6 is not None and POS6 < 4 else "非破壊"))
say("- 参考: 帰無（符号がコイン）での「6/6 正」確率 = 1.6%%・「5 以上」= 10.9%%・「4 以上」= 34.4%%")
say("")

# ---------------------------------------------------------------- T-C3 step-down
say("## 3. T-C3: 在の 3 帯に step-down max-T 多重性補正（巡回シフト帰無 %d draw）" % NSHIFT)
say("")
raw = np.genfromtxt(ERC, delimiter=",", names=True)
m_known = raw["known"].astype(np.int64); m_er20 = raw["er20"].astype(np.float64)
ok = np.isfinite(m_er20)
m_known, m_er20 = m_known[ok], m_er20[ok]
srt = np.argsort(m_known, kind="mergesort")
m_known, m_er20 = m_known[srt], m_er20[srt]
pos = np.searchsorted(m_known, b["TSE"], side="right") - 1
ER = np.where(pos >= 0, m_er20[np.clip(pos, 0, len(m_er20) - 1)], np.nan)
IS = b["TSE"] < T_OOS
er_is = ER[IS]
cut = np.nanpercentile(er_is[np.isfinite(er_is)], [100.0 / 3.0, 200.0 / 3.0])
BANDS = [("LOW", ER <= cut[0]), ("MID", (ER > cut[0]) & (ER <= cut[1])), ("HIGH", ER > cut[1])]
Y = b["Y"]
NB = len(Y)
obs = {}
for nm, msk in BANDS:
    mk = msk & np.isfinite(ER) & IS
    sub = np.flatnonzero(mk)[1:] if mk[0] else np.flatnonzero(mk)
    sub = sub[sub >= 1]
    xx = Y[sub] * Y[sub - 1]
    se = se_day(xx, (b["TSE"] // 86400)[sub])
    obs[nm] = dict(n=len(sub), m=float(xx.mean()), se=se, t=float(xx.mean() / se), sub=sub)
NUL = {nm: np.empty(NSHIFT) for nm, _ in BANDS}
pool = np.arange(3, NB - 3)
offs = RNG.choice(pool, size=min(NSHIFT, len(pool)), replace=False)
for q, off in enumerate(offs):
    Yr = np.roll(Y, int(off))
    for nm, _ in BANDS:
        sub = obs[nm]["sub"]
        xx = Y[sub] * Yr[sub - 1]
        se = se_day(xx, (b["TSE"] // 86400)[sub])
        NUL[nm][q] = xx.mean() / se if se > 0 else 0.0
order = sorted(obs.keys(), key=lambda k: -abs(obs[k]["t"]))
say("| 在 帯 | n | m1 | t | 単独 p | **step-down 調整 p** |")
say("|---|---|---|---|---|---|")
remaining = list(order)
adj_prev = 0.0
ADJ = {}
for nm in order:
    mx = np.max(np.abs(np.column_stack([NUL[k] for k in remaining])), axis=1)
    praw = float((np.abs(NUL[nm]) >= abs(obs[nm]["t"])).mean())
    padj = max(adj_prev, float((mx >= abs(obs[nm]["t"])).mean()))
    adj_prev = padj
    ADJ[nm] = padj
    say("| %s | %d | %+.5f | %+.2f | %.4f | **%.4f** |"
        % (nm, obs[nm]["n"], obs[nm]["m"], obs[nm]["t"], praw, padj))
    remaining.remove(nm)
say("")
say("- 在 MID の調整 p = **%.4f**（c88 は z +2.72 と印字したが多重性補正は未適用）" % ADJ["MID"])
say("- **T-C3 判定: %s**（事前固定: 在 MID の調整 p > 0.05 で破壊）"
    % ("**破壊 BROKEN**" if ADJ["MID"] > 0.05 else "非破壊"))
say("")

# ---------------------------------------------------------------- T-C4 恒等式の射程
say("## 4. T-C4: 「x_t = s_t は厳密な恒等式」の射程（|y|≠1 を含むペアの割合）")
say("")
say("| w/σ₁ | ペア n | TIME 決着の賭け | **|y|≠1 を含むペア** | 割合 | 恒等式が偽の寄与 |")
say("|---|---|---|---|---|---|")
C4 = {}
for w in WGRID:
    bb = BASE_C[w]
    yv = bb["Y"]
    bad = (np.abs(yv[1:]) != 1.0) | (np.abs(yv[:-1]) != 1.0)
    frac = float(bad.mean())
    C4[w] = frac
    contrib = float(bb["x"][bad].sum() / len(bb["x"])) if bad.any() else 0.0
    say("| %.1f | %d | %.1f%% | **%d** | **%.1f%%** | %+.5f（m1 の %.0f%%） |"
        % (w, bb["n"], 100 * bb["time_rate"], int(bad.sum()), 100 * frac, contrib,
           100 * contrib / bb["m"] if bb["m"] != 0 else float("nan")))
say("")
say("- **T-C4 判定: %s**（事前固定: 主幾何 > 5%% または w=48 > 50%% で処方は射程外）"
    % ("**破壊 BROKEN**" if (C4[24.1] > 0.05 or C4[48.0] > 0.50) else "非破壊"))
say("")

# ---------------------------------------------------------------- T-C5 監査
say("## 5. T-C5: 先読み・生存者監査（壊れないことを確認する側・c88 の衛生は正しいか）")
say("")
lag = m_known - raw["ts_last"].astype(np.int64)[ok][srt]
say("| 監査項目 | 結果 | 判定 |")
say("|---|---|---|")
say("| ER の known − ts_last | 最小 **%d s**・中位 %d s・最大 %d s | %s |"
    % (int(lag.min()), int(np.median(lag)), int(lag.max()),
       "**先読みなし**" if lag.min() >= 300 else "**先読み**"))
# σ₁ の過去性: SIG[k] が CL[k] までしか使っていないことを数値で（k+1 を変えても SIG[k] 不変）
CL2 = CL.copy(); CL2[500000:] += 7.0
a2 = np.abs(np.diff(CL2)); c2 = np.concatenate(([0.0], np.cumsum(a2)))
S2 = np.full(n, np.nan); S2[kk] = 1.2533 * (c2[kk] - c2[kk - NROLL]) / NROLL
same = np.allclose(SIG[NROLL:499999], S2[NROLL:499999], equal_nan=True)
say("| σ₁ の過去性（将来を +7 USD ずらしても σ₁(i<500000) 不変か） | %s | %s |"
    % ("不変" if same else "**変化**", "**先読みなし**" if same else "**先読み**"))
say("| 三分位切り口 | 在のみ %.4f / %.4f（外で再推定なし・c88 の実装どおり） | **正** |" % (cut[0], cut[1]))
# 窓境界の y_(t-1) 漏れ
first_os = int(np.flatnonzero(~IS)[0])
say("| 窓境界 | 外の第 1 賭け（添字 %d）の y_(t−1) は在の最終賭け ＝ 1 本だけ在の情報を含む | 影響 1/%d = %.2f%% |"
    % (first_os, int((~IS).sum()), 100.0 / int((~IS).sum())))
say("| 生存者バイアス | 単一銘柄（XAU）・銘柄選択なし | **該当なし** |")
say("| bid のみ | c78 §4 のスプレッド固定 0.15/0.16 を前提。高安は bid の高安 | **ask 側の接触は未検証** |")
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
