# -*- coding: utf-8 -*-
"""
[REFUTE c86 / 2026-12-07 反証レーン] 標的 = cycle86「US100/US500 対数比の 5 分平均回帰」
c86 の結論は null（閉鎖）だが、**壊しに行く主張は 3 つ**:
  T-A 「真 OOS G_pair = +0.0446 bp・先読みゼロ・model-free」（§1-5・§4 の支持根拠）
  T-B 「閉鎖（CLOSED）: 95% 上限が門の 3.5%・MDE が門の 1.0% ＝ 検出力不足ではない」（§6 の判定）
  T-C 「H-A: 5 分格子の真 OOS per-bet G の上限は ≈0.04 bp・賭ける次元に依存しない」（反証条件 = 0.08 bp 超）

=== 事前固定（数字を見る前・seed 20261207R） ===
データ: c86 と同一（data/macro/US100_m5_close.npz・US500_m5_close.npz・US100_m5_spread.npz）。読取専用・既存キャッシュのみ。
T0 再現: c86 の主セル（外 G +0.0446・se 0.0061・t +7.35・n 338561・cuts・符号表・c_lb 1.634）を独立実装で一致させる。
         不一致なら以降の破壊は無効（自分の実装を疑う）。許容 = G で 1e-4 bp、n で完全一致。

T-A 破壊仮説（**賭け集合の先読み**）: c86 の賭け集合は E_t ∧ E_{t+1}（両脚 非 flat を **t+1 でも**要求）。
  t 時点で t+1 が flat か否かは**知り得ない**。stale 気配が疑われている族で「次足が両脚とも更新する」を条件に
  入れることは、戻りが現れた足だけを選ぶ生存者選択になり得る。
  破壊の予測（事前に書く）: 執行可能な賭け集合（E_t のみ・target は前値埋めの実マーク）に直すと G は下がる。
  破壊の基準: G_tradable < 0.5 · G_c86 なら T-A は**破壊**（c86 の数字は執行不能な部分集合の数字）。
  0.5〜0.9 なら**部分的破壊**（数字は過大だが符号は残る）。≥0.9 なら T-A は**生存**。
  符号表と切り口は c86 の在固定のものを**そのまま**使う（変えると比較にならない）。
  併せて 除外群（E_t ∧ ¬E_{t+1}）の G を印字する（ここが 0 近傍なら「選んでいた」ことの直接証拠）。

T-B/T-C 破壊仮説（**張率 f の自由度**）: per-bet G は per-bet 門 c と比べる量なので、賭けを選ぶ自由（f）は
  使ってよい。c86 は f=1（全ビン）の平均で「門の 3.5%」と書いたが、自分の表で f=0.4 は +0.0738 = **1.65 倍**。
  |dy_t| の裾へ f を絞れば G は単調に増える見込み（線形回帰の予測 G(band) ≈ |β|·E[|dy| | band]）。
  破壊の基準: (i) どこかの帯で真 OOS G ≥ 0.08 bp なら **T-C（H-A の床）は破壊**。
             (ii) どこかの帯で G ≥ c（その帯の条件つき門）なら **T-B（閉鎖）は破壊**。
             (iii) G/c が f=1 の 2.7% から大きく動くなら「門の 3.5%」は f=1 限定の数字＝**見出しの訂正**。
  帯の閾値は**在（2014-20）の |dy| 分位で固定**（外で再推定しない＝真 OOS を保つ）。
  門も帯ごとに条件つきで測る（c86 は無条件中央値 1.634 bp を使った。裾では気配が開くはずで、
  これは c86 に**有利に**働く可能性がある＝自分の破壊を自分で潰す検査を同時に入れる）。
出力: data/refute_c86a_result.md。発注なし・本番編集なし・MT5 なし・外部通信なし。
"""
import os, time, datetime as dt
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro"); OUT = os.path.join(ROOT, "data", "refute_c86a_result.md")
L = []; NY = "America/New_York"; KBIN = 5
def say(s=""):
    print(s, flush=True); L.append(s)
def el(): return f"{time.time()-T0:.1f}s"

say(f"# [REFUTE c86a] 賭け集合の先読み と 裾（張率 f）  {dt.datetime.now():%Y-%m-%d %H:%M}")
say("")

# ---------------- load (c86 と同一手順) ----------------
def load(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    r = np.r_[np.nan, np.diff(np.log(cl))] * 1e4
    return ts, cl, r, np.isfinite(r) & (r != 0)

tsA, clA, rA, nfA = load("US100"); tsB, clB, rB, nfB = load("US500")
ts, iA, iB = np.intersect1d(tsA, tsB, assume_unique=True, return_indices=True)
clA, rA, nfA = clA[iA], rA[iA], nfA[iA]; clB, rB, nfB = clB[iB], rB[iB], nfB[iB]
N = len(ts)
tny = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
hr = tny.hour.to_numpy(); mn = tny.minute.to_numpy(); wd = tny.weekday.to_numpy(); yr = tny.year.to_numpy()
dayid = pd.DatetimeIndex(tny.tz_localize(None).normalize()).to_numpy().astype("datetime64[D]").astype(np.int64)
trading = (wd <= 4) & ~(hr == 17) & ~((hr == 18) & (mn < 10))
cash = ((hr * 60 + mn) >= 9 * 60 + 30) & ((hr * 60 + mn) < 16 * 60)
dy = rA - rB
# 目標側は前値埋めの実マーク（flat は 0 bp = 実際の損益）。予測子側は c86 と同じ非 flat。
dy_mark = np.where(np.isfinite(dy), dy, np.nan)
Eok = nfA & nfB & trading & (yr >= 2014) & np.isfinite(dy)          # c86 の適格（予測子にも目標にも課す）
Pok = trading & (yr >= 2014) & np.isfinite(dy)                       # 暦だけ（flat 要求なし）
cont = np.r_[np.diff(ts) == 300, False]                              # t→t+1 が連続（暦・事前に既知）
say(f"- 共通格子 {N} 本・適格 E {int(Eok.sum())}（{Eok.mean()*100:.1f}%）  ({el()})")

def cluster_mean(u, g):
    u = np.asarray(u, float); n = len(u)
    if n < 20: return np.nan, np.nan, np.nan, n, 0
    m = u.mean(); _, inv = np.unique(g, return_inverse=True)
    S = np.bincount(inv, weights=u - m); se = np.sqrt((S ** 2).sum()) / n
    return m, se, (m / se if se > 0 else np.nan), n, len(S)

# ---------------- cost gate (c86 と同一) ----------------
zs = np.load(os.path.join(MAC, "US100_m5_spread.npz"))
sts = zs["ts"].astype(np.int64); spm = zs["sp_med"].astype(float); nop = zs["n_open"].astype(int)
syr = pd.to_datetime(sts, unit="s", utc=True).year.to_numpy()
pos = np.clip(np.searchsorted(ts, sts), 0, N - 1); hit = ts[pos] == sts
spb_s = spm / np.where(hit, clA[pos], np.nan) * 1e4
gsp = np.isfinite(spb_s) & (nop > 0) & (spb_s > 0)
C_LB = float(np.median(spb_s[gsp & (syr >= 2021) & (syr <= 2026)]))
# 格子に貼る（帯ごとの条件つき門に使う）
sp_grid = np.full(N, np.nan)
ok_map = gsp & hit
sp_grid[pos[ok_map]] = spb_s[ok_map]
say(f"- c_lb（無条件中央値 2021-26H1）= {C_LB:.3f} bp ／ 格子に貼れた本数 {int(np.isfinite(sp_grid).sum())}"
    f"（{np.isfinite(sp_grid).mean()*100:.1f}%・2022+ のみ）")
say("")

# ---------------- T0. 再現 ----------------
i1 = np.where(Eok & np.r_[Eok[1:], False] & cont)[0]
IS = i1[(yr[i1] >= 2014) & (yr[i1] <= 2020)]
OS = i1[(yr[i1] >= 2021) & (yr[i1] <= 2026)]
cuts = np.quantile(dy[IS], np.arange(1, KBIN) / KBIN)
sgIS = np.array([np.sign(dy[IS + 1][np.digitize(dy[IS], cuts) == k].mean()) for k in range(KBIN)])
G0, SE0, T_0, n0, nc0 = cluster_mean(sgIS[np.digitize(dy[OS], cuts)] * dy[OS + 1], dayid[OS])
GI, SEI, TI, nI, _ = cluster_mean(sgIS[np.digitize(dy[IS], cuts)] * dy[IS + 1], dayid[IS])
assert GI > 0, "在 G は定義上 正（候補 231）"
say("## T0. 独立実装での再現（一致しなければ以降は無効）")
say("")
say("| 量 | c86 の値 | 本レーンの再実装 | 一致 |")
say("|---|---|---|---|")
rep = [("外 G_pair [bp]", 0.0446, G0, 1e-3), ("外 se", 0.0061, SE0, 1e-3), ("外 t", 7.35, T_0, 0.05),
       ("外 n", 338561, n0, 0), ("在 G [bp]", 0.1483, GI, 1e-3), ("c_lb [bp]", 1.634, C_LB, 1e-2)]
for nm, want, got, tol in rep:
    okk = (got == want) if tol == 0 else (abs(got - want) <= tol)
    say(f"| {nm} | {want} | {got:.4f} | {'OK' if okk else '**NG**'} |")
say(f"- 在 5 分位 切り口: " + " / ".join(f"{c:+.3f}" for c in cuts) + " bp（c86: −1.539 / −0.382 / +0.410 / +1.585）")
say(f"- 在 符号表: " + " ".join(f"{int(v):+d}" for v in sgIS) + "（c86: +1 +1 +1 −1 −1）")
say("")

# ---------------- T-A. 賭け集合の先読み ----------------
say("## T-A. 賭け集合の先読み（E_{t+1} を要求することは t 時点で不可能）")
say("")
say("| 変種 | 賭け集合の定義 | n | G [bp] | se | t | G/G_c86 |")
say("|---|---|---|---|---|---|---|")
VARS = [
    ("V0 = c86", Eok & np.r_[Eok[1:], False] & cont, "E_t ∧ **E_{t+1}** ∧ 連続"),
    ("V1 執行可能", Eok & cont & np.r_[Pok[1:], False], "E_t ∧ 連続（**t+1 の flat を許す**・target は前値埋めの実マーク）"),
    ("V2 flat 要求なし", Pok & cont & np.r_[Pok[1:], False], "暦のみ（予測子の非 flat も外す）"),
    ("V3 除外群のみ", Eok & cont & np.r_[Pok[1:], False] & ~np.r_[Eok[1:], False], "E_t ∧ 連続 ∧ **¬E_{t+1}**（c86 が捨てた足）"),
]
vres = {}
for lab, mask, desc in VARS:
    s = np.where(mask)[0]; s = s[(yr[s] >= 2021) & (yr[s] <= 2026)]
    tgt = np.nan_to_num(dy_mark[s + 1], nan=0.0)
    m, se, t, n, _ = cluster_mean(sgIS[np.digitize(dy[s], cuts)] * tgt, dayid[s])
    vres[lab] = (m, se, t, n)
    say(f"| {lab} | {desc} | {n} | {m:+.4f} | {se:.4f} | {t:+.2f} | {m/G0:+.3f} |")
say("")
G1 = vres["V1 執行可能"][0]; ratio_la = G1 / G0
# 在側も同じ変種で（符号表の由来の健全性）
sIS1 = np.where(Eok & cont & np.r_[Pok[1:], False])[0]; sIS1 = sIS1[(yr[sIS1] >= 2014) & (yr[sIS1] <= 2020)]
mi, sei, ti, ni, _ = cluster_mean(sgIS[np.digitize(dy[sIS1], cuts)] * np.nan_to_num(dy_mark[sIS1 + 1], nan=0.0), dayid[sIS1])
say(f"- 参考: 在も V1 で測ると G {mi:+.4f}（c86 の在 {GI:+.4f} の {mi/GI:.2f} 倍）＝ 先読みの効果は在でも同じ向き。")
say(f"- **V1/V0 = {ratio_la:.3f}** → 事前基準: <0.5 破壊 / 0.5-0.9 部分破壊 / ≥0.9 生存 → "
    f"**{'破壊' if ratio_la < 0.5 else ('部分的破壊' if ratio_la < 0.9 else '生存')}**")
# 除外群の寄与の算術（恒等式）
sV1 = np.where(Eok & cont & np.r_[Pok[1:], False])[0]; sV1 = sV1[(yr[sV1] >= 2021) & (yr[sV1] <= 2026)]
sV0 = OS
nV1 = len(sV1); nV0 = len(sV0)
say(f"- 算術の確認: V1 の n {nV1} = V0 {nV0} + 除外群 {vres['V3 除外群のみ'][3]} → 残差 {nV1-nV0-vres['V3 除外群のみ'][3]}")
say(f"  加重平均の恒等式: ({nV0}·{G0:+.4f} + {vres['V3 除外群のみ'][3]}·{vres['V3 除外群のみ'][0]:+.4f})/{nV1} "
    f"= {(nV0*G0+vres['V3 除外群のみ'][3]*vres['V3 除外群のみ'][0])/max(nV1,1):+.4f} vs V1 {G1:+.4f}")
say("")

# ---------------- T-B/T-C. 裾（張率 f）と条件つき門 ----------------
say("## T-B / T-C. 裾へ f を絞る（閾値は**在の |dy| 分位で固定** = 真 OOS を保つ）")
say("")
say("| 帯（在の |dy| 分位） | 閾値 [bp] | n | f（外での張率） | G [bp] | se | t | 95%上限 | 条件つき門 c_band [bp] | G/c_band | 上限/c_band |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
QS = [0.0, 0.5, 0.80, 0.90, 0.95, 0.99, 0.999]
adx = np.abs(dy)
best = None
for q in QS:
    thr = np.quantile(adx[IS], q) if q > 0 else -1.0
    sel = OS[adx[OS] >= thr]
    if len(sel) < 30: continue
    m, se, t, n, _ = cluster_mean(sgIS[np.digitize(dy[sel], cuts)] * dy[sel + 1], dayid[sel])
    spc = sp_grid[sel]; cb = np.nanmedian(spc) if np.isfinite(spc).sum() > 100 else np.nan
    up = m + 1.96 * se
    say(f"| |dy| ≥ Q{q*100:g} | {max(thr,0):.3f} | {n} | {n/len(OS)*100:.1f}% | {m:+.4f} | {se:.4f} | {t:+.2f} | {up:+.4f} "
        f"| {cb:.3f} | {m/cb:+.4f} | {up/cb:+.4f} |")
    if best is None or m > best[1]: best = (q, m, se, up, cb, n)
say("")
q_b, m_b, se_b, up_b, cb_b, n_b = best
say(f"- 最大の帯: |dy| ≥ Q{q_b*100:g} → G {m_b:+.4f} bp・n {n_b}。")
say(f"- **T-C（H-A の床 0.04 bp・反証条件 0.08 bp）**: 最大 G {m_b:.4f} bp → "
    f"**{'破壊（0.08 bp 超）' if m_b > 0.08 else '生存'}**")
say(f"- **T-B（閉鎖）**: 最大の帯で G {m_b:+.4f} vs 条件つき門 {cb_b:.3f} bp（G/c = {m_b/cb_b*100:.1f}%）・"
    f"95% 上限/門 {up_b/cb_b*100:.1f}% → **{'破壊' if up_b >= cb_b else '閉鎖は生存（ただし門は f=1 の 3.5% ではない）'}**")
say(f"- 自分の破壊を自分で潰す検査: 裾では気配が開くか → 帯ごとの条件つき門を上の表に印字した"
    f"（無条件 c_lb {C_LB:.3f} bp との比を読む）。")
say("")

# ---------------- おまけ: 裾の線形予測との一致（機構の整合性） ----------------
xb = dy[OS]; yb = dy[OS + 1]
beta = np.polyfit(xb, yb, 1)[0]
say("### 裾の G は「線形の戻り」で説明できるか（G(band) ≈ |β|·E[|dy| | band]）")
say("")
say("| 帯 | 実測 G | |β|·E[|dy|] の予測 | 比 |")
say("|---|---|---|---|")
for q in QS:
    thr = np.quantile(adx[IS], q) if q > 0 else -1.0
    sel = OS[adx[OS] >= thr]
    if len(sel) < 30: continue
    m, se, t, n, _ = cluster_mean(sgIS[np.digitize(dy[sel], cuts)] * dy[sel + 1], dayid[sel])
    pred = abs(beta) * np.mean(np.abs(dy[sel]))
    say(f"| Q{q*100:g} | {m:+.4f} | {pred:+.4f} | {m/pred:.2f} |")
say("")
say(f"- 外の β = {beta:+.5f}（c86 の日クラスタ β −0.0157 と同じ量）。比が 1 近傍なら裾の G は"
    f"**新しい情報ではなく同じ 1 本の線形の戻りの言い換え**＝「次元の床」ではなく「賭けの選び方」の帰結。")
say("")
say(f"（所要 {el()}）")
with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
print("WROTE", OUT)
