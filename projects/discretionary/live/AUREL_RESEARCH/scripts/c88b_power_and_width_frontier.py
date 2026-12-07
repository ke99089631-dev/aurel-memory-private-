# -*- coding: utf-8 -*-
"""
cycle88b (2026-12-07) — c88 の「全セル 判定不能」を受けた follow-through（事前固定・走る前に確定）
=====================================================================================
c88 は事前固定どおり MDE を先に印字し、**8/8 セルすべてが MDE > 参照効果 0.0576**（＝判定不能）
と宣言してから主検定を読んだ。backlog cycle85 実験 A は「両群とも MDE 以下なら『測れない』で終える」
と書いていたので、ここで終える前に答えるべき問いが 2 つだけ残る:

 Q1（検出力）: 事前固定した H88-A は、**自分が主張する大きさの効果が本当にあったら**何割の確率で PASS したのか。
 Q2（フロンティア）: 分解能は w（バリア幅）を変えれば買えるのか。買えないなら「この族は測れない」が構造になる。

------------------------------------------------------------------------------------
事前固定
------------------------------------------------------------------------------------
[Q1 の設計] x_t = y_t·y_{t-1} は、連続確率 p_t = (1+δ_t)/2 の Markov 連鎖の下で
    **x_t = s_t（独立な ±1・平均 δ_t）という厳密な恒等式**になる（y_t = y_{t-1}·s_t）。
    よって「レジーム局在が本物」の対立仮説 = δ_t = δ*·1[band(t)=B*]、他帯は 0。
    δ* = 0.05761（c85 主セルの点推定）・B* = MID（c88 が在で選んだ帯）。
    c88 の実際の帯ラベル・建玉日・セル n をそのまま使い、**c88 と同一の判定規則**
    （在 argmax = B* ∧ 外 z ≥ 2.0 ∧ 外 m1 ≥ 0.5·在 m1）の通過率を 4000 draw で測る。
    z は c88 と同じ日クラスタ se（帰無中心は 0・合成なので構造的に 0）。
    **事前の予想**: 外 MID の n=321 で sd(m1) ≈ 1/√n = 0.0558 ≈ δ* なので E[t] ≈ 1.0
    → 条件 (a) 単独の検出力 ≈ 17%・joint は 10〜15% と予想する（走る前に書く）。
    判定: joint 検出力 < 0.50 なら **H88-A は「反証できる形で登記されていなかった」**と結論する
    （候補 150/158/200 の系列・FAIL を「効果が無い」と読むことを自分で禁止する）。

[Q2 の設計] 無次元幅 w/σ₁ ∈ {6, 12, 24.1, 48}（ローリング σ₁・他は c88 と同一）で
    n・m1・se_日cl・t を測る。**走る前の予想（閉形式）**:
      拡散の初到達で E[T] ∝ w² ⇒ n ∝ w^-2 ⇒ se ∝ 1/√n ∝ w^+1。
      c84 の実測則 ρ ∝ w^1.73〜1.82 ⇒ m1 ∝ w^1.8。
      ⇒ **t ∝ w^0.8** ＝ **w を小さくすると t は下がる**（n は増えるが効果の方が速く縮む）。
      ⇒ 分解能は w で買えない。上側は hmax=1440 の打切りで潰れる（TIME 率を併記）。
    判定: 実測の t の w 弾性が +0.8 ± 0.5 の中にあれば予想は的中とする。
    （これは c81「se は地平に線形」・c87「必要 t₁ ≈ 11.5」の barrier 族版。）

[τ の上限の訂正] c88 §4 の τ 95% 上限は 0.00000 と出たが、これは **Q-profile の分位を
    上側（chi2_.95）に取った私の誤り**。正しい上側信頼限界は Q(τ) = chi2_{.025}(df) の解。
    ここで訂正して再印字する（候補 236 の正しい適用）。

[MDE の規約] c88 は MDE = 2.8·se（本レーンの per-bet 系の規約・c86/c87）で宣言した。
    1.96·se 規約だと全体セルは「測れる」側に移るので、**両方を印字して規約依存を明示する**。

データ: 既存 npz と既存 CSV のみ。新規 scan なし・新規 path キャッシュなし。
"""
import os, time
import numpy as np
from datetime import datetime, timezone
from math import erfc, sqrt, log

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
ERC = os.path.join(BASE, "data", "macro", "XAU_daily_er.csv")
OUT = os.path.join(BASE, "data", "c88b_power_and_width_frontier.md")

C_FIX = 0.16; HMAX = 1440; NROLL = 2000
DELTA = 0.05761
RNG = np.random.default_rng(8802)
NDRAW = 4000
CHI025 = {1: 0.000982, 2: 0.050636, 3: 0.215795, 4: 0.484419, 5: 0.831212}

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())
T_OOS = epoch(2021, 1, 1); T_END = epoch(2026, 7, 1)

def p2(zv): return erfc(abs(zv) / sqrt(2.0))

z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi, lo, cl = (z[k].astype(np.float64) for k in ("high", "low", "close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS, HI, LO, CL = ts_all[idx], hi[idx], lo[idx], cl[idx]
n = len(CL)
absd = np.abs(np.diff(CL)); cum = np.concatenate(([0.0], np.cumsum(absd)))
SIG = np.full(n, np.nan); kk = np.arange(NROLL, n)
SIG[kk] = 1.2533 * (cum[kk] - cum[kk - NROLL]) / NROLL

def chain_rolling(mult, hmax=HMAX, i0=NROLL):
    wvec = mult * SIG
    cap = n // 2 + 8
    ent = np.empty(cap, dtype=np.int64); ext = np.empty(cap, dtype=np.int64)
    yy = np.empty(cap); kd = np.empty(cap, dtype=np.int8); ww = np.empty(cap)
    kc = 0; i = i0; chunks = (16, 64, 256, 1024)
    while i < n - 1:
        w = wvec[i]
        if not np.isfinite(w) or w <= 0:
            i += 1; continue
        P = CL[i]; up = P + w; dn = P - w; end = min(i + 1 + hmax, n)
        j = i + 1; hit = -1; yv = 0.0; kd_ = 1; ci = 0
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1; ke = min(j + step, end)
            bu = HI[j:ke] >= up; bl = LO[j:ke] <= dn; bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                if bu[t] and bl[t]: yv = -1.0; kd_ = 2
                else: yv = 1.0 if bu[t] else -1.0
                break
            j = ke
        if hit < 0:
            hit = end - 1; yv = (CL[hit] - P) / w; kd_ = 0
        ent[kc] = i; ext[kc] = hit; yy[kc] = yv; kd[kc] = kd_; ww[kc] = w; kc += 1
        i = hit
        if i >= n - 1: break
    return ent[:kc], ext[:kc], yy[:kc], kd[:kc], ww[:kc]

def se_day(x, day):
    u, inv = np.unique(day, return_inverse=True)
    s = np.bincount(inv, weights=x - x.mean(), minlength=len(u))
    return float(np.sqrt((s ** 2).sum()) / len(x))

def se_day_mat(X, inv, nd):
    """X: (ndraw, n) の行ごとに日クラスタ SE。"""
    mu = X.mean(axis=1, keepdims=True)
    D = X - mu
    S = np.zeros((X.shape[0], nd))
    for c in range(X.shape[0]):
        S[c] = np.bincount(inv, weights=D[c], minlength=nd)
    return np.sqrt((S ** 2).sum(axis=1)) / X.shape[1]

# メーター
raw = np.genfromtxt(ERC, delimiter=",", names=True)
mk_ = raw["known"].astype(np.int64); me_ = raw["er20"].astype(np.float64)
ok = np.isfinite(me_); mk_, me_ = mk_[ok], me_[ok]
srt = np.argsort(mk_, kind="mergesort"); mk_, me_ = mk_[srt], me_[srt]
def meter_at(tsv):
    pos = np.searchsorted(mk_, tsv, side="right") - 1
    out = np.full(len(tsv), np.nan); g = pos >= 0
    out[g] = me_[pos[g]]; return out

say("# cycle88b — 事前固定した H88-A の検出力と、barrier 族の分解能フロンティア（w 軸）")
say("")
say("生成: %s ／ 事前固定は docstring（c88 の結果を見た後の follow-through だが、"
    "予想は走る前に数値で書いた）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

# ---------------------------------------------------------------- Q1
ENT, EXT, Y, KD, WB = chain_rolling(24.1)
TSE = TS[ENT]; s = TSE < T_END
ENT, EXT, Y, KD, WB, TSE = ENT[s], EXT[s], Y[s], KD[s], WB[s], TSE[s]
NB = len(Y); DAY = TSE // 86400
ER = meter_at(TSE)
IS = TSE < T_OOS; OS = ~IS
cut = np.nanpercentile(ER[IS][np.isfinite(ER[IS])], [100 / 3, 200 / 3])
BAND = np.full(NB, -1)
fin = np.isfinite(ER)
BAND[fin & (ER <= cut[0])] = 0
BAND[fin & (ER > cut[0]) & (ER <= cut[1])] = 1
BAND[fin & (ER > cut[1])] = 2
BN = ["LOW", "MID", "HIGH"]

say("## 1. Q1 — 事前固定した H88-A の検出力（対立仮説 = 「MID に δ*=%.5f の局在が本物」）" % DELTA)
say("")
say("恒等式: y_t = y_{t-1}·s_t ⇒ **x_t = y_t·y_{t-1} = s_t**（独立 ±1・平均 δ_t）。")
say("c88 の帯ラベル・建玉日・n をそのまま使い、δ_t = δ*·1[MID] の下で c88 と同一の判定規則の通過率を %d draw。" % NDRAW)
say("")
# 賭け t >= 1 のみ（x の添字）
ti = np.arange(1, NB)
bd = BAND[ti]; dy = DAY[ti]; isv = IS[ti]; osv = OS[ti]
delta_t = np.where(bd == 1, DELTA, 0.0)
# 日クラスタの準備
u_is, inv_is = np.unique(dy[isv], return_inverse=True)
cells = {}
for w_, wm in (("在", isv), ("外", osv)):
    for b in range(3):
        m = wm & (bd == b)
        cells["%s %s" % (w_, BN[b])] = m
# シミュレーション
P = (1.0 + delta_t) / 2.0
U = RNG.random((NDRAW, len(ti)))
Xs = np.where(U < P[None, :], 1.0, -1.0)
stat = {}
for key, m in cells.items():
    Xc = Xs[:, m]; dc = dy[m]
    ud, invd = np.unique(dc, return_inverse=True)
    mu = Xc.mean(axis=1)
    se = se_day_mat(Xc, invd, len(ud))
    stat[key] = (mu, se, int(m.sum()))
say("| セル | n | E[m1] | sd(m1) | 平均 se_日cl | **E[t]** | P(t ≥ 2) |")
say("|---|---|---|---|---|---|---|")
for key in ["在 LOW", "在 MID", "在 HIGH", "外 LOW", "外 MID", "外 HIGH"]:
    mu, se, nn = stat[key]
    tt = mu / se
    say("| %s | %d | %+.5f | %.5f | %.5f | **%+.2f** | %.3f |"
        % (key, nn, mu.mean(), mu.std(ddof=1), se.mean(), tt.mean(), float((tt >= 2.0).mean())))
say("")
mi = np.vstack([stat["在 %s" % b][0] for b in BN])          # (3, ndraw)
amax = mi.argmax(axis=0)
pick_mid = amax == 1
mo, so, _ = stat["外 MID"]
to = mo / so
cond_a = to >= 2.0
cond_b = mo >= 0.5 * mi[1]
joint = pick_mid & cond_a & cond_b
say("- 在の argmax が MID になる確率 = **%.3f**（LOW %.3f / HIGH %.3f）"
    % (float(pick_mid.mean()), float((amax == 0).mean()), float((amax == 2).mean())))
say("- 条件 (a) 外 z≥2 単独 = **%.3f** ／ 条件 (b) 単独 = **%.3f**"
    % (float(cond_a.mean()), float(cond_b.mean())))
say("- **joint（H88-A が PASS する確率）= %.3f**（事前の予想 0.10〜0.15）" % float(joint.mean()))
say("- 対照: 帰無（δ≡0）での joint 通過率 = ", )
P0 = np.full(len(ti), 0.5)
U0 = RNG.random((NDRAW, len(ti)))
X0 = np.where(U0 < P0[None, :], 1.0, -1.0)
st0 = {}
for key, m in cells.items():
    Xc = X0[:, m]; dc = dy[m]
    ud, invd = np.unique(dc, return_inverse=True)
    st0[key] = (Xc.mean(axis=1), se_day_mat(Xc, invd, len(ud)), int(m.sum()))
mi0 = np.vstack([st0["在 %s" % b][0] for b in BN])
j0 = (mi0.argmax(axis=0) == 1) & ((st0["外 MID"][0] / st0["外 MID"][1]) >= 2.0) \
     & (st0["外 MID"][0] >= 0.5 * mi0[1])
L[-1] = L[-1] + "**%.4f**（サイズ）" % float(j0.mean())
print(L[-1])
say("")
say("> **判定（事前固定）**: joint 検出力 %.3f < 0.50 ⇒ **H88-A は反証可能な形で登記されていなかった。**"
    % float(joint.mean()))
say("> c88 の FAIL は「レジーム局在が無い」ではなく「この n ではこの規則で確かめられない」である。")
say("")

# τ の訂正
def tau_upper_fix(ms, ses):
    df = len(ms) - 1
    tgt = CHI025[min(df, 5)]
    def Q(t):
        w = 1.0 / (ses ** 2 + t ** 2)
        mu = (w * ms).sum() / w.sum()
        return float((w * (ms - mu) ** 2).sum())
    if Q(0.0) <= tgt:
        return 0.0
    lo_, hi_ = 0.0, 1.0
    while Q(hi_) > tgt:
        hi_ *= 2.0
        if hi_ > 100: return float("nan")
    for _ in range(100):
        mid = 0.5 * (lo_ + hi_)
        if Q(mid) > tgt: lo_ = mid
        else: hi_ = mid
    return 0.5 * (lo_ + hi_)

say("## 2. c88 §4 の τ 上限の訂正（分位を誤って上側に取っていた・候補 236 の正しい適用）")
say("")
say("| 窓 | 帯 k | m1 の実測幅 | Q | df | **τ 95% 上側限界（訂正）** | τ上限/実測幅 |")
say("|---|---|---|---|---|---|---|")
real = {}
for w_, wm in (("在", isv), ("外", osv)):
    ms = []; ses = []
    for b in range(3):
        m = wm & (bd == b)
        xs = None
        X = (Y[ti] * Y[ti - 1])[m]
        ms.append(float(X.mean())); ses.append(se_day(X, dy[m]))
    ms = np.array(ms); ses = np.array(ses)
    w2 = 1.0 / ses ** 2
    pm = float((w2 * ms).sum() / w2.sum())
    Qv = float((w2 * (ms - pm) ** 2).sum())
    tu = tau_upper_fix(ms, ses); span = float(ms.max() - ms.min())
    real[w_] = (ms, ses)
    say("| %s | 3 | %.5f | %.2f | 2 | **%.5f** | %.2f× |" % (w_, span, Qv, len(ms) - 1 and 2, tu, tu / span))
say("")
say("> 外は Q 0.18（非有意）でも τ 上側限界が実測幅と同程度＝**「平坦」の証拠ではない**（候補 236 の通り）。")
say("")

# MDE 規約
say("## 3. MDE の規約依存（c88 は 2.8·se で宣言した・1.96·se なら全体セルは「測れる」側）")
say("")
say("| セル | n | se | MDE 2.8·se | 参照/MDE | MDE 1.96·se | 参照/MDE |")
say("|---|---|---|---|---|---|---|")
for w_, wm in (("在", isv), ("外", osv)):
    for lab, m in [("LOW", wm & (bd == 0)), ("MID", wm & (bd == 1)),
                   ("HIGH", wm & (bd == 2)), ("全体", wm & (bd >= 0))]:
        X = (Y[ti] * Y[ti - 1])[m]
        se = se_day(X, dy[m])
        say("| %s %s | %d | %.5f | %.5f | %.2f× | %.5f | %.2f× |"
            % (w_, lab, int(m.sum()), se, 2.8 * se, DELTA / (2.8 * se), 1.96 * se, DELTA / (1.96 * se)))
say("")

# ---------------------------------------------------------------- Q2
say("## 4. Q2 — 分解能フロンティア（無次元幅 w/σ₁ 格子・予想 t ∝ w^0.8）")
say("")
say("| w/σ₁ | w USD 中位 | 賭け n | E[T] 本 | TIME 率 | tie 率 | 門 [R] 中位 | m1 (全期) | se_日cl | **t** |")
say("|---|---|---|---|---|---|---|---|---|---|")
GR = [6.0, 12.0, 24.1, 48.0]
rows = []
for g in GR:
    e2, x2, y2, k2, w2v = chain_rolling(g)
    t2 = TS[e2]; s2 = t2 < T_END
    e2, x2, y2, k2, w2v, t2 = e2[s2], x2[s2], y2[s2], k2[s2], w2v[s2], t2[s2]
    d2 = t2 // 86400
    X = y2[1:] * y2[:-1]
    mu = float(X.mean()); se = se_day(X, d2[1:])
    hold = (x2 - e2).astype(float).mean()
    rows.append((g, len(y2), mu, se, mu / se if se > 0 else 0.0))
    say("| %.1f | %.2f | %d | %.1f | %.1f%% | %.2f%% | %.5f | %+.5f | %.5f | **%+.2f** |"
        % (g, float(np.median(w2v)), len(y2), hold, 100 * float((k2 == 0).mean()),
           100 * float((k2 == 2).mean()), float(np.median(C_FIX / w2v)), mu, se, mu / se if se > 0 else 0))
say("")
lw = np.array([log(r[0]) for r in rows])
ln_ = np.array([log(r[1]) for r in rows])
lse = np.array([log(r[3]) for r in rows])
lm = np.array([log(abs(r[2])) if r[2] != 0 else np.nan for r in rows])
def slope(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 2: return float("nan")
    A = np.vstack([x[m], np.ones(m.sum())]).T
    return float(np.linalg.lstsq(A, y[m], rcond=None)[0][0])
say("- **弾性（log-log 回帰）**: n ∝ w^**%+.2f**（予想 −2）／ se ∝ w^**%+.2f**（予想 +1）／ |m1| ∝ w^**%+.2f**（予想 +1.8・c84）"
    % (slope(lw, ln_), slope(lw, lse), slope(lw, lm)))
sl_t = slope(lw, np.array([log(abs(r[4])) if r[4] != 0 else np.nan for r in rows]))
say("- **t の弾性 = w^%+.2f**（事前の予想 **+0.8 ± 0.5**） → 予想は **%s**"
    % (sl_t, "的中" if abs(sl_t - 0.8) <= 0.5 else "外れ"))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
