# -*- coding: utf-8 -*-
"""
[cycle86 研究レーン / 2026-12-07]【探索・相対価値（ペア／統計的裁定）: 2 つの重複株指数の対数比の 5 分平均回帰】
§8 源泉マップには行が無い次元（85 サイクル全部が単一資産の方向/幾何）。相対価値 = 「どちらが上がるか」ではなく
「2 つの重なり合うバスケットの相対価格が戻るか」。源泉（憲章 3 条）: US100(NDX) の構成銘柄は US500(SPX) の
大型株と大きく重なる → 対数比 y = ln P100 − ln P500 は「メガテックの相対評価」で、遅い成分（セクター回転）＋
速い成分（どちらかの先物/バスケットに大口が先に当たる非同時性・ETF 創設解消のフロー）に分解できる。
参加者 = 指数裁定・バスケット執行のブローカー・流動性供給者（安い脚を買い高い脚を売って在庫で戻りを待つ）。
なぜ完全には解消されないか = **ペアは 2 脚でスプレッドを 2 回払う**（片道の方向賭けは 1 回）＝構造的なコスト門が
2 倍で、5 分尺度の比の雑音に対して門が高い。既定の期待値（補遺D）＝「優位なし／門に届かない」。

=== 事前固定（数字を見る前・この docstring が正本・seed 20261207） ===
データ: data/macro/US100_m5_close.npz・US500_m5_close.npz（Dukascopy bid・暦時刻の完全格子・前値埋め・同一ベンダー
  ＝時計共通）＋ data/macro/US100_m5_spread.npz（コスト門・2022-01〜）。M5 scan 無し・MT5 無し・外部通信無し・
  発注無し・本番編集無し。読取専用。書き込みは AUREL_RESEARCH/data のみ。
衛生（既知の罠を先に適用）: ①格子は銘柄で違う（§6b・候補 185）→ ts 突合（np.intersect1d）必須・index 整列禁止。
  ②夜間配信は 2014+（㉒）→ 母数は 2014 年以降。③flat 足（前値埋め）は除く（⑪）: 両脚とも r≠0 を要求。
  ④ET 月〜金・17:00–18:10 ET の日次ブレイクを除く。⑤ts 差 300 s の連鎖のみ（週末・穴が自動で落ちる・c78 の作法）。
窓: 在 2014-2020 ／ 外 2021-2026H1（c67/c47 と同じ分割・事後に動かさない）。D2 遵守（優位の大きさは窓別に読む）。
定義: a_t = 1e4·Δln P100・b_t = 1e4·Δln P500（bp）・**dy_t = a_t − b_t**（等名目ペアの 1 本損益 [bp]）。
  適格 E_t = 両脚 非 flat ∧ ET 平日 ∧ ブレイク外。対 (t,t+1) は E_t ∧ E_{t+1} ∧ ts 差 300。
主統計（経済・真 OOS）: 在で dy_t の**5 分位切り口を固定** → 在で各ビンの sign(E[dy_{t+1}|bin]) を**符号表**に固定 →
  外で per-bet G_pair = mean( sign_IS[bin(dy_t)] · dy_{t+1} ) [bp]・ET 日クラスタ se（先読みゼロ・model-free 上限）。
  張率 f（primary f=1 全ビン・副 f=0.4 両端 2 ビン）。
補助統計（統計）: ρ1(dy) と 日クラスタ CRVE の回帰 dy_{t+1} = α + β dy_t（β<0 が平均回帰）。
コスト門（走る前に印字・候補 176/200/195）: 1 脚の往復 = そのスプレッド [bp]。ペアは 2 脚 → c_pair = sp100 + sp500。
  **sp500 はキャッシュが無い（【要取得】）** → 判定には下限 c_lb = sp100（US100 片脚のみ・sp500 ≥ 0 を使う最も甘い門）と
  参考 c_est = 2·sp100（同程度と仮定）を併記。sp100 は US100_m5_spread.npz の中央値（期間別）から実測する。
判定（主セル 1・名目両側 0.05）:
  H86 PASS = 外 G_pair ≥ c_lb ∧ t ≥ 2 ∧ **G_skip ≥ 0.5·G_pair**（1 本飛ばし＝隣接足の stale/微細構造でないこと）
    ∧ **G_pair ≥ max(G_a, G_b)**（ペアは安い片脚の賭けに勝たねば意味が無い）。
  いずれか欠ければ null。null は**閉鎖**（外 G_pair の 95% 上限 < c_lb）と**判定不能**（上限 ≥ c_lb）に分ける（c81 の規則）。
  MDE（= 2.8·se）を判定の前に印字する（候補 150/200）。
予測方向: β < 0・G_pair > 0（平均回帰）。大きさの事前の予想: |ρ1| 0.02〜0.10、G_pair 0.05〜0.5 bp
  ＝ **事前に c_lb（実測前の見込み 1〜2 bp）に届かない見込みが濃厚**と宣言しておく（候補 158: 走る前に到達可能性を書く）。
対照: ①陽性 = dy_t のビンの偶奇に ±δ（δ = 0.25·c_lb）を注入し G で回収できるか。
  ②巡回シフト サロゲート帰無（目標側を 288 の整数倍 roll・k=200・退化オフセット除外＝候補 178/184/201/213）
    → 帰無の**中心と sd を別々に**印字（中心は 0 でない）。
  ③片脚の G_a・G_b（同じ符号表の作り方・比較の相手）。④lag-1 自己共分散の恒等式分解
    Cov(dy_t,dy_{t+1}) = C_aa + C_bb − C_ab − C_ba（比の平均回帰が「各脚自身の反転」の寄せ集めか）。
  ⑤地平 h=6（30 分）の per-bet（c81: se は h に線形で悪化 → 上限/門 を印字するだけ）。
事前の最重大反証: **同一ベンダーの bid 系列の stale 気配**。どちらかの脚が 1 本だけ更新を取りこぼすと、比に
  機械的な負の自己相関が出る（経済的な戻りではない）。しかもその価格では約定できない（約定可能なのは更新後）。
  判別 = (i) 1 本飛ばし G_skip（隣接足だけなら微細構造）(ii) 両脚 非 flat 要求（最も素朴な stale は既に落ちている）
  (iii) 現物時間（09:30–16:00 ET）と夜間の分割（夜間 CFD は薄く stale が濃い）。
出力: data/c86_relative_value_pair_result.md・data/c86_run.log。
"""
import os, time, datetime as dt
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "c86_relative_value_pair_result.md"); LOG = os.path.join(DATA, "c86_run.log"); L = []
NY = "America/New_York"; SEED = 20261207; rng = np.random.default_rng(SEED)
KBIN = 5; NSHIFT = 200
ERAS = [("在 2014-20", 2014, 2020), ("外 2021-26H1", 2021, 2026), ("近年 2024-26H1", 2024, 2026)]

def say(s=""):
    print(s, flush=True); L.append(s)
def el(): return f"{time.time()-T0:.1f}s"

say(f"# AUREL [cycle86 研究レーン] 相対価値ペア US100/US500 対数比の 5 分平均回帰  {dt.datetime.now():%Y-%m-%d %H:%M}")
say(f"- 事前固定 = docstring（seed {SEED}）・主セル = 外 per-bet G_pair（在固定 符号表）・判定は コスト門 c_lb に対して")
say("")

# ---------------- load ----------------
def load(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    r = np.r_[np.nan, np.diff(np.log(cl))] * 1e4
    nf = np.isfinite(r) & (r != 0)
    tt = pd.to_datetime(ts, unit="s", utc=True)
    say(f"- {sym}_m5_close: {len(ts)} 本 {tt[0]:%Y-%m-%d}〜{tt[-1]:%Y-%m-%d} UTC（⑩）・flat {(~nf).mean()*100:.1f}%（⑪）")
    return ts, cl, r, nf

tsA, clA, rA, nfA = load("US100"); tsB, clB, rB, nfB = load("US500")
ts, iA, iB = np.intersect1d(tsA, tsB, assume_unique=True, return_indices=True)
clA, rA, nfA = clA[iA], rA[iA], nfA[iA]; clB, rB, nfB = clB[iB], rB[iB], nfB[iB]
N = len(ts)
say(f"- 共通格子 {N} 本（US100 側 落ち {len(tsA)-N}・US500 側 落ち {len(tsB)-N}）  ({el()})")

tt = pd.to_datetime(ts, unit="s", utc=True); tny = tt.tz_convert(NY)
hr = tny.hour.to_numpy(); mn = tny.minute.to_numpy(); wd = tny.weekday.to_numpy(); yr = tny.year.to_numpy()
etdate = pd.DatetimeIndex(tny.tz_localize(None).normalize())
dayid = etdate.to_numpy().astype("datetime64[D]").astype(np.int64)
assert len(np.unique(dayid)) > 1000, "dayid 退化"
trading = (wd <= 4) & ~(hr == 17) & ~((hr == 18) & (mn < 10))
cash = ((hr * 60 + mn) >= 9 * 60 + 30) & ((hr * 60 + mn) < 16 * 60)
dy = rA - rB
Eok = nfA & nfB & trading & (yr >= 2014) & np.isfinite(dy)
say(f"- 適格足 E（両脚 非 flat ∧ ET 平日 ∧ ブレイク外 ∧ 2014+）: {int(Eok.sum())} 本（{Eok.mean()*100:.1f}%）"
    f"・うち現物時間 {int((Eok&cash).sum())}（{(Eok&cash).sum()/max(Eok.sum(),1)*100:.1f}%）")
say(f"- sd(dy) 全体 {np.std(dy[Eok]):.2f} bp ／ sd(a) {np.std(rA[Eok]):.2f} ／ sd(b) {np.std(rB[Eok]):.2f}"
    f" ／ corr(a,b) {np.corrcoef(rA[Eok], rB[Eok])[0,1]:.3f}")
say("")

# ---------------- cost gate (before any verdict) ----------------
zs = np.load(os.path.join(MAC, "US100_m5_spread.npz"))
sts = zs["ts"].astype(np.int64); spm = zs["sp_med"].astype(float); nop = zs["n_open"].astype(int)
stt = pd.to_datetime(sts, unit="s", utc=True); syr = stt.year.to_numpy()
pos = np.searchsorted(ts, sts); pos = np.clip(pos, 0, N - 1); hit = ts[pos] == sts
pxA = np.where(hit, clA[pos], np.nan)
spb = spm / pxA * 1e4  # US100 スプレッド [bp]（往復 1 脚ぶん）
good = np.isfinite(spb) & (nop > 0) & (spb > 0)
say("## 0. コスト門（走る前・候補 176/200/195）")
say("")
say("| 期間 | US100 sp 中央値 [bp] | 片脚往復 | ペア下限 c_lb | ペア参考 c_est=2× |")
say("|---|---|---|---|---|")
sp_era = {}
for lab, y0, y1 in [("2022-2025-08", 2022, 2025), ("2021-26H1 全体", 2021, 2026), ("近年 2024-26H1", 2024, 2026)]:
    m = good & (syr >= y0) & (syr <= y1)
    if lab == "2022-2025-08":
        m &= (sts < int(pd.Timestamp("2025-09-01", tz="UTC").timestamp()))
    v = np.median(spb[m]) if m.sum() > 100 else np.nan
    sp_era[lab] = v
    say(f"| {lab} | {v:.3f} | {v:.3f} | {v:.3f} | {2*v:.3f} |")
C_LB = float(sp_era["2021-26H1 全体"]); C_EST = 2 * C_LB
say("")
say(f"- **判定に使う門 c_lb = {C_LB:.3f} bp**（US100 片脚の往復だけ・US500 のスプレッドは【要取得】のため 0 と置く最も甘い門）"
    f"／参考 c_est = {C_EST:.3f} bp。")
say(f"- 事前の予想（docstring）: G_pair 0.05〜0.5 bp → **走る前から c_lb の {0.5/max(C_LB,1e-9)*100:.0f}% 以下**"
    f"が上限の見込み＝候補 158 の宣言（到達不能の可能性が高いことを先に書く）。")
say("")

# ---------------- tools ----------------
def cluster_mean(u, g):
    """mean, se(cluster), t, n, nclust"""
    u = np.asarray(u, float); g = np.asarray(g)
    n = len(u)
    if n < 20: return np.nan, np.nan, np.nan, n, 0
    m = u.mean()
    _, inv = np.unique(g, return_inverse=True)
    S = np.bincount(inv, weights=u - m)
    se = np.sqrt((S ** 2).sum()) / n
    return m, se, (m / se if se > 0 else np.nan), n, len(S)

def cluster_beta(x, y, g):
    x = np.asarray(x, float); y = np.asarray(y, float); g = np.asarray(g)
    xc = x - x.mean(); yc = y - y.mean()
    sxx = (xc * xc).sum()
    b = (xc * yc).sum() / sxx
    e = yc - b * xc
    _, inv = np.unique(g, return_inverse=True)
    S = np.bincount(inv, weights=xc * e)
    se = np.sqrt((S ** 2).sum()) / sxx
    return b, se, (b / se if se > 0 else np.nan)

# consecutive pair index (predictor t, target t+1), horizon h via t..t+h
def chain_idx(h):
    ok = Eok.copy()
    for k in range(1, h + 1):
        ok &= np.r_[Eok[k:], np.zeros(k, bool)]
        ok &= np.r_[(np.diff(ts) == 300)[k - 1:], np.zeros(k, bool)]
    return np.where(ok)[0]

# ---------------- A. statistics: mean reversion of the ratio ----------------
say("## 1. 統計: 比の 5 分平均回帰（補助統計・日クラスタ CRVE）")
say("")
say("| 窓 | n 対 | 日 | ρ1(dy) | β | 日クラスタ t | ρ1(a)=US100 | ρ1(b)=US500 |")
say("|---|---|---|---|---|---|---|---|")
i1 = chain_idx(1)
era_idx = {}
for lab, y0, y1 in ERAS:
    s = i1[(yr[i1] >= y0) & (yr[i1] <= y1)]
    era_idx[lab] = s
    x = dy[s]; y = dy[s + 1]
    b, se, t = cluster_beta(x, y, dayid[s])
    r1 = np.corrcoef(x, y)[0, 1]
    r1a = np.corrcoef(rA[s], rA[s + 1])[0, 1]; r1b = np.corrcoef(rB[s], rB[s + 1])[0, 1]
    say(f"| {lab} | {len(s)} | {len(np.unique(dayid[s]))} | {r1:+.4f} | {b:+.4f} | {t:+.2f} | {r1a:+.4f} | {r1b:+.4f} |")
say("")

# identity decomposition of lag-1 autocovariance
say("### 1b. lag-1 自己共分散の恒等式分解  Cov(dy_t,dy_{t+1}) = C_aa + C_bb − C_ab − C_ba")
say("")
say("| 窓 | Cov(dy) | C_aa | C_bb | −C_ab | −C_ba | 恒等式 残差 |")
say("|---|---|---|---|---|---|---|")
for lab, _, _ in ERAS:
    s = era_idx[lab]
    def cv(u, v): return float(np.cov(u, v)[0, 1])
    Caa = cv(rA[s], rA[s + 1]); Cbb = cv(rB[s], rB[s + 1])
    Cab = cv(rA[s], rB[s + 1]); Cba = cv(rB[s], rA[s + 1])
    tot = cv(dy[s], dy[s + 1])
    say(f"| {lab} | {tot:+.3f} | {Caa:+.3f} | {Cbb:+.3f} | {-Cab:+.3f} | {-Cba:+.3f} | {tot-(Caa+Cbb-Cab-Cba):+.2e} |")
say("")

# ---------------- B. economic: true-OOS sign table ----------------
IS = era_idx["在 2014-20"]; OS = era_idx["外 2021-26H1"]; RC = era_idx["近年 2024-26H1"]
cuts = np.quantile(dy[IS], np.arange(1, KBIN) / KBIN)
say("## 2. 経済: 真 OOS 符号表 per-bet G（在で切り口と符号を固定 → 外で当てる）")
say("")
say(f"- 在 {KBIN} 分位 切り口（**外でも再推定しない**）: " + " / ".join(f"{c:+.3f}" for c in cuts) + " bp")

def signtable(x_src, y_src, cuts):
    bb = np.digitize(x_src, cuts)
    sg = np.zeros(KBIN)
    for k in range(KBIN):
        m = bb == k
        sg[k] = np.sign(y_src[m].mean()) if m.sum() > 0 else 0.0
    return sg

def perbet(sel, xv, yv, sg, cuts, only_ext=False, lead=1):
    """xv[sel] で状態 → yv[sel+lead] を当てる（lead=1 が次足）。在では定義上 G>0 になる（健全性の検査）。"""
    bb = np.digitize(xv[sel], cuts)
    u = sg[bb] * yv[sel + lead]
    if only_ext:
        m = (bb == 0) | (bb == KBIN - 1)
        u = u[m]; g = dayid[sel][m]
    else:
        g = dayid[sel]
    return cluster_mean(u, g)

sgIS = signtable(dy[IS], dy[IS + 1], cuts)
say(f"- 在の符号表（ビン 0..{KBIN-1}）: " + " ".join(f"{int(v):+d}" for v in sgIS)
    + "  ／ 在のビン別平均 dy_{t+1} [bp]: "
    + " ".join(f"{dy[IS+1][np.digitize(dy[IS],cuts)==k].mean():+.4f}" for k in range(KBIN)))
say("")
say("| セル | n | per-bet G [bp] | 日クラスタ se | t | MDE(2.8se) | G/c_lb | 95%上限/c_lb |")
say("|---|---|---|---|---|---|---|---|")
rows = {}
for lab, sel in [("在 2014-20 (in-sample)", IS), ("**外 2021-26H1（主セル）**", OS), ("近年 2024-26H1", RC)]:
    m, se, t, n, nc = perbet(sel, dy, dy, sgIS, cuts)
    rows[lab] = (m, se, t, n)
    say(f"| {lab} | {n} | {m:+.4f} | {se:.4f} | {t:+.2f} | {2.8*se:.4f} | {m/C_LB:+.4f} | {(m+1.96*se)/C_LB:+.4f} |")
assert rows["在 2014-20 (in-sample)"][0] > 0, "在 G は符号表の作り方から必ず正（負なら目標の整列バグ）"
G_OS, SE_OS, T_OS, N_OS = rows["**外 2021-26H1（主セル）**"]
# extreme bins only
m2, se2, t2, n2, _ = perbet(OS, dy, dy, sgIS, cuts, only_ext=True)
say(f"| 外・両端 2 ビンのみ (f=0.4) | {n2} | {m2:+.4f} | {se2:.4f} | {t2:+.2f} | {2.8*se2:.4f} | {m2/C_LB:+.4f} | {(m2+1.96*se2)/C_LB:+.4f} |")
say("")

# single-leg comparators (same recipe)
say("### 2b. 比較の相手: 片脚の方向賭け（同じ符号表の作り方・片脚はスプレッドを 1 回だけ払う）")
say("")
say("| 系列 | 在 符号表 | 外 per-bet G [bp] | se | t | G/c_lb |")
say("|---|---|---|---|---|---|")
legG = {}
for nm, rr in [("a = US100", rA), ("b = US500", rB), ("dy = 比", dy)]:
    cu = np.quantile(rr[IS], np.arange(1, KBIN) / KBIN)
    sgl = signtable(rr[IS], rr[IS + 1], cu)
    mm, ss, tt_, nn, _ = perbet(OS, rr, rr, sgl, cu)
    legG[nm] = mm
    say(f"| {nm} | {' '.join(f'{int(v):+d}' for v in sgl)} | {mm:+.4f} | {ss:.4f} | {tt_:+.2f} | {mm/C_LB:+.4f} |")
say("")

# ---------------- C. skip-one-bar (artifact discriminator) ----------------
say("## 3. 1 本飛ばし（最重大反証の判別: stale 気配なら隣接足だけに宿る）")
say("")
i2 = chain_idx(2)
say("| セル | n | G_skip [bp]（dy_t → dy_{t+2}） | se | t | G_skip/G_pair |")
say("|---|---|---|---|---|---|")
G_SKIP = np.nan
for lab, y0, y1 in ERAS:
    s = i2[(yr[i2] >= y0) & (yr[i2] <= y1)]
    bb = np.digitize(dy[s], cuts)
    u = sgIS[bb] * dy[s + 2]
    m, se, t, n, _ = cluster_mean(u, dayid[s])
    if lab == "外 2021-26H1": G_SKIP = m
    ratio = m / G_OS if abs(G_OS) > 1e-12 else np.nan
    say(f"| {lab} | {n} | {m:+.4f} | {se:.4f} | {t:+.2f} | {ratio:+.3f} |")
say("")

# session split
say("### 3b. 現物時間 vs それ以外（夜間 CFD は薄く stale が濃い）")
say("")
say("| セル | n | G_pair [bp] | se | t |")
say("|---|---|---|---|---|")
for lab, sel in [("外・現物 09:30-16:00 ET", OS[cash[OS]]), ("外・現物外", OS[~cash[OS]])]:
    m, se, t, n, _ = perbet(sel, dy, dy, sgIS, cuts)
    say(f"| {lab} | {n} | {m:+.4f} | {se:.4f} | {t:+.2f} |")
say("")

# ---------------- D. surrogate null (center and sd separately) ----------------
say("## 4. 巡回シフト サロゲート帰無（候補 178/184/201/213: 中心と sd を別々に）")
say("")
offs = (np.arange(3, 3 + NSHIFT) * 288) % N   # 1 日の整数倍・退化オフセット(0 近傍)を除く
null_v = np.empty(NSHIFT)
bbOS = np.digitize(dy[OS], cuts); sgOS = sgIS[bbOS]
for j, o in enumerate(offs):
    yroll = np.roll(dy, int(o))
    null_v[j] = float(np.mean(sgOS * yroll[OS + 1]))
say(f"- k={NSHIFT} draw（roll は 288 の整数倍・o=0 と n−1 近傍を除外）: 帰無の**中心** {null_v.mean():+.5f} bp"
    f"・**sd** {null_v.std(ddof=1):.5f} bp ／ 実測 G_pair {G_OS:+.5f} → z_surr {(G_OS-null_v.mean())/null_v.std(ddof=1):+.2f}"
    f"（日クラスタ t は {T_OS:+.2f}・se 比 {SE_OS/null_v.std(ddof=1):.2f}）")
say("")

# ---------------- E. positive control ----------------
DELTA = 0.25 * C_LB
say("## 5. 陽性対照（注入 δ = 0.25·c_lb = " + f"{DELTA:.4f} bp・ビンの偶奇で ±δ）")
say("")
inj = dy.copy()
bb_all = np.digitize(dy, cuts)
inj_t1 = dy.copy()
inj_t1[1:] = dy[1:] + DELTA * np.where(bb_all[:-1] % 2 == 0, 1.0, -1.0)
sg_inj = np.where(np.arange(KBIN) % 2 == 0, 1.0, -1.0)
bbO = np.digitize(dy[OS], cuts)
m, se, t, n, _ = cluster_mean(sg_inj[bbO] * inj_t1[OS + 1], dayid[OS])
say(f"- 注入後の回収: G = {m:+.4f} bp（期待 {DELTA:+.4f}・比 {m/DELTA:.3f}）・t {t:+.1f}・n {n}"
    f" → 推定子と符号表の経路は動いている。")
say("")

# ---------------- F. horizon h=6 ----------------
say("## 6. 地平 h=6（30 分）の per-bet（c81: se は h に線形で悪化・上限/門 を印字するだけ）")
say("")
i6 = chain_idx(6)
s = i6[(yr[i6] >= 2014) & (yr[i6] <= 2020)]
cum6 = np.cumsum(np.r_[0.0, np.nan_to_num(dy)])
def fwd6(idx): return cum6[idx + 7] - cum6[idx + 1]
sg6 = signtable(dy[s], fwd6(s), cuts)
so = i6[(yr[i6] >= 2021)]
m, se, t, n, _ = cluster_mean(sg6[np.digitize(dy[so], cuts)] * fwd6(so), dayid[so])
say(f"- 外 h=6: G {m:+.4f} bp・se {se:.4f}・t {t:+.2f}・n {n}・95% 上限 {m+1.96*se:+.4f}"
    f" → 上限/c_lb {(m+1.96*se)/C_LB:+.3f}（h=1 の {(G_OS+1.96*SE_OS)/C_LB:+.3f} と比較）")
say("")

# ---------------- verdict ----------------
say("## 7. 判定（事前固定の規則に機械的に当てる）")
say("")
c1 = (G_OS >= C_LB); c2 = (T_OS >= 2.0)
c3 = (G_SKIP >= 0.5 * G_OS) if G_OS > 0 else False
c4 = (G_OS >= max(legG["a = US100"], legG["b = US500"]))
up95 = G_OS + 1.96 * SE_OS
say(f"- 条件1 G_pair({G_OS:+.4f}) ≥ c_lb({C_LB:.3f}): **{'PASS' if c1 else 'FAIL'}**")
say(f"- 条件2 t ≥ 2: {T_OS:+.2f} → **{'PASS' if c2 else 'FAIL'}**")
say(f"- 条件3 G_skip ≥ 0.5·G_pair: {G_SKIP:+.4f} vs {0.5*G_OS:+.4f} → **{'PASS' if c3 else 'FAIL'}**")
say(f"- 条件4 G_pair ≥ max(片脚): {G_OS:+.4f} vs {max(legG['a = US100'], legG['b = US500']):+.4f} → **{'PASS' if c4 else 'FAIL'}**")
verdict = "PASS（昇格候補）" if (c1 and c2 and c3 and c4) else "null"
cls = "閉鎖（CLOSED: 95% 上限 < c_lb）" if up95 < C_LB else "判定不能（UNDECIDED: 95% 上限 ≥ c_lb）"
say(f"- **結論: {verdict}** ／ null の種類 = **{cls}**（上限 {up95:+.4f} bp vs c_lb {C_LB:.3f} bp = 門の {up95/C_LB*100:.1f}%）")
say(f"- MDE(2.8·se) = {2.8*SE_OS:.4f} bp = 門の {2.8*SE_OS/C_LB*100:.1f}% ＝ **分解能は門より細かい**" if 2.8*SE_OS < C_LB
    else f"- MDE(2.8·se) = {2.8*SE_OS:.4f} bp ≥ 門 → 検出力不足")
say("")
say(f"（所要 {el()}）")

with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
with open(LOG, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
print("WROTE", OUT)
