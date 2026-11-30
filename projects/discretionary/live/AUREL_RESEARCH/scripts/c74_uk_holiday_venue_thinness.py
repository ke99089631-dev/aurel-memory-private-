# -*- coding: utf-8 -*-
"""
[cycle74 研究レーン 2026-12-01] 【探索・マイクロストラクチャー／流動性供給リターンの「会場」による識別
  — 自然実験: 英国 bank holiday（ロンドンが閉まり、米国は開いている日）】

源泉（憲章 3 条）: 流動性供給者は在庫リスクの対価として短期の負の自己相関を受け取る（Grossman–Miller 1988・
Nagel 2012）。対価は「需要側の参加者が制度的に抜けた時」に上がる。c69（米国祝日 THIN）はこの予測を金 M5 で
測って D_ρ1 在 −0.082 (z −3.6)／外 −0.111 を出したが、**自分のプラセボ窓 PL（ロンドン時間）も 在 −0.091
(z −3.2) で立ち、PL 自体の RV も 0.56×** だった ＝「**識別は窓でなく日**」で止まり void→記述に落ちた。
さらに c69b で「金の 5 分 ρ1 は窓 RV に単調依存（通常平日でも Q1 −0.057 → Q5 −0.003）」＝薄くなれば機械的に
ρ1 は負に出る。したがって c69 の設計では「参加者の欠落の対価」と「静かな日一般」を分離できない。

本サイクルの新しい識別: **会場（venue）を変える。** 金の OTC スポットの本拠はロンドン（LBMA）である。
英国 bank holiday のうち**米国市場が開いている日**（イースター・マンデー／5 月初旬 BH／8 月末 BH 等）は、
「ロンドンの機関参加者だけが抜け、米国の参加者は居る」日＝c69 の THIN（米国だけ抜ける）と**処置の会場が逆**。
これで 2×2（処置の会場 × 観測窓）の交差設計が作れる。機構（会場固有の参加者欠落）が正しければ効果は
**窓に局在して交差**するはずで、「日全体が静か」説なら両窓に同符号で乗る。c69 の最大の未解決点
（識別は窓でなく日）に、既存キャッシュだけで答える。

入口フィルタではない・本番とは独立の市場記述。既存キャッシュのみ（XAU_m5_close.npz・US500_m5_close.npz・
暦 csv・refute_c4 json）・scan 無し・M5 読込なし・MT5 無し・外部通信無し。道具は c69 を逐語再利用。

=== 事前固定（この docstring を書いてから数字を見る）===
暦（規則導出・England & Wales の bank holiday）:
  Easter Monday（復活祭 +1 日）／Early May BH（5 月第 1 月）／Summer BH（8 月最終月）／Boxing Day observed
  ／New Year・Good Friday・Christmas（= 米国と重複）／Spring BH（5 月最終月 = 米 戦没者追悼と同日）。
  一時的な移動・追加（規則外・公式に記憶）: 2011-04-29 Royal Wedding／2012-06-04 Spring BH 移動・2012-06-05
  Diamond Jubilee／2020-05-08 Early May BH 移動（VE Day 75）／2022-06-02 Spring BH 移動・2022-06-03
  Platinum Jubilee／2022-09-19 女王国葬／2023-05-08 戴冠式。
  **UKO（主・処置）= 英国休 ∧ 米国非休（THIN/FULL/BOND いずれでもない）∧ クリスマス週でない**
    → Easter Monday・Early May BH（移動年込み）・Summer BH・移動した Spring BH・一時休 5 日。
  **USO（対になる処置・c69 THIN の清浄版）= 米国 THIN ∧ 英国非休** → 戦没者追悼（= UK Spring BH 同日）を
    **除外**することで初めて「米国だけ抜ける日」になる（c69 はこれを混ぜていた）。
  BOTH（記述）= 両方休（元日・Good Friday・クリスマス・戦没者追悼）／BOX（記述）= Boxing Day observed。
  対照 C = 同曜日 D±7/14/21/28（最大 8）∧ 英米いずれの暦にも無い ∧ 非 NFP/FOMC/CPI ∧ 適格。
  暦の検査（米国が開いていることの確認）= UKO 日の US500 CASH 09:30→16:00 ET 非 flat 比率 ≥0.8（2012+）。
    破れ >10% なら「米国も休んでいる」＝交差設計が成立せず void。
    ★限界（事前に明記）: 英国側の休場を独立に確認する系列（FTSE・LSE）は**無い**（§7）。英国休の確認は
    規則（公式暦の記憶）のみで、循環論を避けるため PC_UK は「仮説の一部」として扱い、判定を分ける。
窓（ET・5 分 bid close の対数差・bp・c69 と同一）:
  **LON = 03:00→08:00 ET（60 本）= London 08:00–13:00** ＝ロンドンの機関時間（UKO の処置窓・USO のプラセボ窓）
  **USW = 08:00→13:00 ET（60 本）** ＝米国朝〜COMEX 早引け前（USO の処置窓・UKO のプラセボ窓）
統計（c69 と同一・群レベル・日クラスタ bootstrap B=2000・seed 20261201）: ρ1 = Σa/Σb・ρ1_15（3 本和）・
  VR6・契約回帰 π_d = mean(−sign(r_{j−1})·r_j)・log RV 差（Welch t）。差 D = 処置 − 対照（独立に日再抽出）。
  **c69b の教訓を事前に組み込む**: 生の D_ρ1 に加え、必ず**日レベル回帰 ρ1_d ~ 1 + log RV_d + 1{treat}（HC1）**
  の γ_treat を併記する。γ が 0 なら「薄さの単調性（LeBaron 型）で全部説明」＝会場の機構は不要。
判定（在 2010-20 で決め 外 2021-26H1 で確認・近年 2024-26H1 は記述・補遺 D2）:
  PC_UK（会場の薄さ）: UKO の LON 窓 log RV 差 在 <0 ∧ t ≤ −2。**不成立ならそれ自体が本サイクルの結論**
    （「ロンドンの機関休場は金の板を薄くしない」＝c69 の薄さは米国側に固有）→ H1/H2 は void と記す。
  H1（会場局在）PASS = D_ρ1(UKO, LON) 在 <0 ∧ z ≤ −2 ∧ 外 同符号 ∧ z ≤ −1.5 ∧ **γ_treat(LON) < 0 ∧ t ≤ −2**。
  H2（交差・本サイクルの中核）PASS = 在で
    ① Δ_UK = D_ρ1(UKO, LON) − D_ρ1(UKO, USW) < 0（UKO の効果はロンドン窓に局在）
    ② Δ_US = D_ρ1(USO, USW) − D_ρ1(USO, LON) < 0（USO の効果は米国窓に局在）
    ③ ①②の和（交差統計 X = Δ_UK + Δ_US）の bootstrap z ≤ −2。
    FAIL の読み分け（事前）: Δ_UK ≈ 0 ∧ Δ_US ≈ 0 なら「効果は日の属性＝c69 の識別の限界は設計で埋まらない」。
    符号が逆なら「ρ1 は会場でなく米国時間の板の薄さだけで決まる」。
  H3（経済）: π(UKO, LON) が往復コスト（口座 0.16 USD ÷ 03:00 ET 価格・bp）を上回る在/外。事前の期待 =
    上回らない（c69 の π 0.24〜0.40 bp/本 < 0.5〜1.2 bp）。
  プラセボ: ① 偽 UK 暦（各 UKO を ±7 日ずらす・同曜日 Monday・非暦・非事象） ② UKO の USW 窓（H2 ① の片脚）
    ③ BOX／BOTH 腕（記述・勾配）。
  決着可能性（数字を見る前・候補 121/93）: UKO ≈ 55 日（在 ≈36／外 ≈19）× 59 対 → se(ρ1) ≈ 0.021（在）・
    対照 ≈ 8 倍 → se(D) ≈ 0.023・**MDE(2se) ≈ 0.046（在）／≈ 0.065（外）**。c69 の THIN 効果 −0.082 級なら
    在では見えるが、**外は文献級の半分（−0.05）を排除できない**。交差統計 X は 4 つの D の和なので
    se(X) ≈ 0.045・**MDE ≈ 0.09** ＝「会場局在が c69 の効果と同じ大きさで在る」ことしか判定できない。
ゲート ㉛（本番接続・在 2010-20 のみ印字）: scan 本（refute_c4）で建玉 entry_time が UKO 日の LON 窓にある本
  vs 対照日の LON 窓の Δμ(R*)・Welch・MDE・x0 look-ahead 対照。在 |Δμ| <0.048R → 決着不能・外は走らせない。
事前の最重大反証（走る前に書く）: **「英国 bank holiday」は「ロンドンだけが閉まる日」ではない。** Easter Monday
  は欧州大陸のほぼ全域（独仏瑞）の休日であり、Summer BH も英国以外の金融センターで薄い日と相関する。
  さらに全 UKO 日は（一時休を除き）**月曜**で、週末明けの固有性（c28 の再開・c36 の月曜）と分離していない。
  したがって PC_UK が立っても「ロンドン（LBMA）の参加者」への帰属はできず、言えるのは「**欧州の機関時間の
  参加者欠落**」まで。加えて c69b の RV 単調性があるため、γ_treat（RV 統制後）が 0 なら会場の機構は不要になる。
昇格候補・入口/出口規則の提案ではない。seed 20261201。
"""
import os, time, math, json, datetime as dt
import numpy as np, pandas as pd
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "c74_uk_holiday_venue_result.md"); L = []
NY = "America/New_York"; SEED = 20261201; rng = np.random.default_rng(SEED); NB = 2000
def say(s=""): print(s, flush=True); L.append(s)
say(f"# [cycle74] 英国 bank holiday（ロンドン休・米国開）× 窓の交差 — 流動性供給リターンの会場識別 — {time.strftime('%Y-%m-%d %H:%M')} (scripts/c74_uk_holiday_venue_thinness.py)")

WD = ['月','火','水','木','金','土','日']
def load(sym):
    zz = np.load(os.path.join(MAC, f"{sym}_m5_close.npz")); ts = zz["ts"].astype(np.int64); cl = zz["close"].astype(float)
    t = pd.to_datetime(ts, unit="s", utc=True)
    r = np.zeros(len(cl)); r[1:] = np.diff(np.log(cl)) * 1e4; fl = r == 0
    say(f"- {sym}: {len(ts)} 本 {t[0]}〜{t[-1]} UTC（⑩）・格子の穴 {(np.diff(ts)!=300).sum()}・flat 全体 {fl.mean()*100:.1f}%（⑪）")
    return ts, cl, r
def epoch_et(dates, hour, minute):
    naive = pd.DatetimeIndex(dates) + pd.Timedelta(hours=hour, minutes=minute)
    loc = naive.tz_localize(NY, nonexistent="NaT", ambiguous="NaT")
    utc = loc.tz_convert("UTC").tz_localize(None)
    return np.asarray((utc - pd.Timestamp("1970-01-01")) / pd.Timedelta(seconds=1), dtype=float)

# ---------------- 暦（米国 = c69 と同一規則／英国 = 公式規則） ----------------
def easter(y):
    a = y % 19; b = y // 100; c = y % 100; d = b // 4; e = b % 4; f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30; i = c // 4; k = c % 4; l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451; month = (h + l - 7 * m + 114) // 31; day = ((h + l - 7 * m + 114) % 31) + 1
    return dt.date(y, month, day)
def nth_weekday(y, m, wd, n):
    d = dt.date(y, m, 1); return d + dt.timedelta(days=(wd - d.weekday()) % 7 + 7 * (n - 1))
def last_weekday(y, m, wd):
    d = dt.date(y, 12, 31) if m == 12 else dt.date(y, m + 1, 1) - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() - wd) % 7)
def observed(d, sat_to_fri=True):
    if d.weekday() == 5: return d - dt.timedelta(days=1) if sat_to_fri else None
    if d.weekday() == 6: return d + dt.timedelta(days=1)
    return d
def uk_obs(d):  # 英国は土日の祝日を翌営業日に振替（substitute day）
    while d.weekday() >= 5: d = d + dt.timedelta(days=1)
    return d

US_THIN, US_FULL, US_BOND, US_HALF = {}, set(), set(), set()
UK = {}
UK_MOVED_SPRING = {2012: dt.date(2012, 6, 4), 2022: dt.date(2022, 6, 2)}
UK_MOVED_MAY = {2020: dt.date(2020, 5, 8)}
UK_ONEOFF = {dt.date(2011, 4, 29): "RoyalWedding", dt.date(2012, 6, 5): "DiamondJubilee",
             dt.date(2022, 6, 3): "PlatinumJubilee", dt.date(2022, 9, 19): "QueenFuneral",
             dt.date(2023, 5, 8): "Coronation"}
for y in range(2010, 2027):
    US_THIN[nth_weekday(y, 1, 0, 3)] = "MLK"; US_THIN[nth_weekday(y, 2, 0, 3)] = "大統領"
    US_THIN[last_weekday(y, 5, 0)] = "戦没者"
    if y >= 2022: US_THIN[observed(dt.date(y, 6, 19))] = "Juneteenth"
    US_THIN[observed(dt.date(y, 7, 4))] = "独立"; US_THIN[nth_weekday(y, 9, 0, 1)] = "労働者"
    US_THIN[nth_weekday(y, 11, 3, 4)] = "感謝祭"
    for h in (observed(dt.date(y, 1, 1), sat_to_fri=False), easter(y) - dt.timedelta(days=2), observed(dt.date(y, 12, 25))):
        if h is not None: US_FULL.add(h)
    US_BOND.add(nth_weekday(y, 10, 0, 2)); US_BOND.add(observed(dt.date(y, 11, 11)))
    US_HALF.add(nth_weekday(y, 11, 3, 4) + dt.timedelta(days=1))
    for d in (dt.date(y, 7, 3), dt.date(y, 12, 24)):
        if d.weekday() < 5 and d not in US_FULL and d not in US_THIN: US_HALF.add(d)
    # --- 英国 ---
    UK[uk_obs(dt.date(y, 1, 1))] = "NewYear"
    UK[easter(y) - dt.timedelta(days=2)] = "GoodFriday"
    UK[easter(y) + dt.timedelta(days=1)] = "EasterMonday"
    UK[UK_MOVED_MAY.get(y, nth_weekday(y, 5, 0, 1))] = "EarlyMayBH"
    UK[UK_MOVED_SPRING.get(y, last_weekday(y, 5, 0))] = "SpringBH"
    UK[last_weekday(y, 8, 0)] = "SummerBH"
    UK[uk_obs(dt.date(y, 12, 25))] = "Christmas"
    UK[uk_obs(dt.date(y, 12, 26))] = "BoxingDay"
UK.update(UK_ONEOFF)
US_ALL = set(US_THIN) | US_FULL | US_BOND | US_HALF
HOL_ALL = US_ALL | set(UK)
# 群の定義
XMASW = lambda d: (d.month == 12 and d.day >= 20) or (d.month == 1 and d.day <= 2)
UKO = {d: k for d, k in UK.items() if d not in US_ALL and d.weekday() < 5 and not XMASW(d) and k != "BoxingDay"}
USO = {d: k for d, k in US_THIN.items() if d not in UK}       # 米国だけ抜ける（戦没者追悼 = UK SpringBH を除外）
BOTH = {d: k for d, k in UK.items() if d in US_ALL and d.weekday() < 5}
BOX = {d: k for d, k in UK.items() if k == "BoxingDay" and d.weekday() < 5}
def tally(D): return "・".join(f"{k} {sum(1 for v in D.values() if v==k)}" for k in dict.fromkeys(D.values()))
say(f"- 暦: UKO（英休・米開）**{len(UKO)}**（{tally(UKO)}）・曜日 " + " ".join(f"{WD[w]}{sum(1 for d in UKO if d.weekday()==w)}" for w in range(5)))
say(f"- 暦: USO（米休・英開 = c69 THIN から戦没者追悼を除いた清浄版）**{len(USO)}**（{tally(USO)}）・c69 THIN {len(US_THIN)} → 除外 {len(US_THIN)-len(USO)}")
say(f"- 暦: BOTH（両方休・記述）{len(BOTH)}（{tally(BOTH)}）・BOX（Boxing Day・記述）{len(BOX)}")
def nfp_dates_v2(y0=2009, y1=2026):
    out = []
    for y in range(y0, y1 + 1):
        for mth in range(1, 13):
            d12 = pd.Timestamp(year=y, month=mth, day=12); sat = d12 + pd.Timedelta(days=(5 - d12.weekday()) % 7)
            rel = sat + pd.Timedelta(days=20)
            if rel.month == 1 and rel.day == 1: rel += pd.Timedelta(days=7)
            if rel.month == 7 and rel.day == 4: rel -= pd.Timedelta(days=1)
            out.append(rel)
    return pd.DatetimeIndex(out)
EV = set(d.date() for d in nfp_dates_v2()) | set(pd.to_datetime(pd.read_csv(os.path.join(MAC, "FOMC_dates.csv")).date).dt.date) | set(pd.to_datetime(pd.read_csv(os.path.join(MAC, "CPI_dates.csv")).date).dt.date)
say(f"- 事象日（NFP/FOMC/CPI）{len(EV)}・UKO のうち事象日と重なる {sum(1 for d in UKO if d in EV)}／USO {sum(1 for d in USO if d in EV)}")

# ---------------- 日 × 窓の行列 ----------------
dates = pd.date_range("2010-01-04", "2026-06-30", freq="D"); dates = dates[dates.weekday <= 4]; N = len(dates)
ddate = np.array([d.date() for d in dates]); yr = dates.year.to_numpy()
def win_matrix(ts, r, h0, m0, h1, m1):
    T0_ = epoch_et(dates, h0, m0); T1_ = epoch_et(dates, h1, m1); nb = int(round(np.nanmedian((T1_ - T0_) / 300)))
    M = np.full((N, nb), np.nan); ok = np.isfinite(T0_) & np.isfinite(T1_) & ((T1_ - T0_) == nb * 300)
    i0 = np.searchsorted(ts, T0_[ok].astype(np.int64)); i0 = np.clip(i0, 0, len(ts) - nb)
    good = (ts[i0] == T0_[ok].astype(np.int64)) & (ts[np.minimum(i0 + nb - 1, len(ts) - 1)] == T0_[ok].astype(np.int64) + (nb - 1) * 300)
    idx = i0[good][:, None] + np.arange(nb)[None, :]
    rows = np.where(ok)[0][good]; M[rows] = r[idx]
    return M, nb
tsX, clX, rX = load("XAU"); tsS, clS, rS = load("US500")
LON, nLON = win_matrix(tsX, rX, 3, 0, 8, 0); USW, nUSW = win_matrix(tsX, rX, 8, 0, 13, 0)
CASH_S, nCS = win_matrix(tsS, rS, 9, 30, 16, 0)
def price_at(h, m):
    p = np.full(N, np.nan); T_ = epoch_et(dates, h, m); okp = np.isfinite(T_)
    pos = np.clip(np.searchsorted(tsX, (T_[okp] - 300).astype(np.int64)), 0, len(tsX) - 1)
    p[okp] = np.where(tsX[pos] == (T_[okp] - 300).astype(np.int64), clX[pos], np.nan); return p
p03, p08 = price_at(3, 0), price_at(8, 0)
nfa = lambda M: np.where(np.isfinite(M).all(1), np.mean(M != 0, axis=1), np.nan)
nfLON, nfUSW, nfCS = nfa(LON), nfa(USW), nfa(CASH_S)
inset = lambda D: np.array([d in D for d in ddate])
is_uko, is_uso, is_both, is_box = inset(UKO), inset(USO), inset(BOTH), inset(BOX)
is_hol, is_ev = inset(HOL_ALL), inset(EV)
say(f"- 日格子 {N} 平日（2010-01-04〜2026-06-30）・LON {nLON} 本／USW {nUSW}／US500 CASH {nCS}・LON 行が揃った日 {np.isfinite(LON).all(1).sum()}／USW {np.isfinite(USW).all(1).sum()}")
say(f"- 配信（金 非 flat 比率 中央値）: 通常平日 LON {np.nanmedian(nfLON[~is_hol]):.3f}／USW {np.nanmedian(nfUSW[~is_hol]):.3f}；UKO LON {np.nanmedian(nfLON[is_uko]):.3f}／USW {np.nanmedian(nfUSW[is_uko]):.3f}；USO LON {np.nanmedian(nfLON[is_uso]):.3f}／USW {np.nanmedian(nfUSW[is_uso]):.3f}；BOTH LON {np.nanmedian(nfLON[is_both]):.3f}")
# 暦の検査: UKO 日に米国は開いているか（US500 CASH 非 flat ≥0.8・2012+）
m12 = (yr >= 2012) & is_uko & np.isfinite(nfCS); bad = m12 & (nfCS < 0.8)
say(f"- 暦の検査（UKO 日に米国は開いているか: US500 CASH 09:30–16:00 ET 非 flat ≥0.8・2012+）: {m12.sum()} 日中 破れ {bad.sum()}（{bad.sum()/max(m12.sum(),1)*100:.1f}%）" + ("" if bad.sum()==0 else "・破れ日 " + " ".join(str(ddate[i]) for i in np.where(bad)[0][:10])) + f"；参照 通常平日 {np.nanmedian(nfCS[(yr>=2012)&~is_hol]):.3f}・USO 日 {np.nanmedian(nfCS[(yr>=2012)&is_uso]):.3f}（米休の確認）")
CAL_OK = bad.sum() / max(m12.sum(), 1) <= 0.10

# ---------------- 群・統計（c69 の道具を逐語再利用） ----------------
elig = lambda nfw: np.isfinite(nfw) & (nfw >= 0.5)
def controls_for(i, elig_mask):
    out = []
    for k in (7, 14, 21, 28):
        for s in (-1, 1):
            j = i + s * (k // 7) * 5
            if 0 <= j < N and ddate[j] == ddate[i] + dt.timedelta(days=s * k) and not is_hol[j] and not is_ev[j] and elig_mask[j]: out.append(j)
    return out
def groups(treat_mask, nfw):
    e = elig(nfw); hs = np.where(treat_mask & e & ~is_ev)[0]
    cs = sorted(set(j for i in hs for j in controls_for(i, e)))
    return hs, np.array(cs, int)
def day_sums(M, rows):
    X = M[rows]; a = np.nansum(X[:, 1:] * X[:, :-1], axis=1); b = np.nansum(X[:, 1:] ** 2, axis=1)
    nb = X.shape[1]; k = nb // 3; X3 = X[:, :3*k].reshape(len(rows), k, 3).sum(2)
    a15 = np.sum(X3[:, 1:] * X3[:, :-1], axis=1); b15 = np.sum(X3[:, 1:] ** 2, axis=1)
    k6 = nb // 6; X6 = X[:, :6*k6].reshape(len(rows), k6, 6).sum(2); v30 = np.sum(X6 ** 2, axis=1); b5 = np.sum(X ** 2, axis=1)
    prev = X[:, :-1]; nxt = X[:, 1:]; mk = prev != 0
    pi = np.where(mk.sum(1) > 0, np.sum(np.where(mk, -np.sign(prev) * nxt, 0), axis=1) / np.maximum(mk.sum(1), 1), np.nan)
    return dict(a=a, b=b, a15=a15, b15=b15, v30=v30, b5=b5, n30=k6, n5=nb, pi=pi, rv=np.sum(X**2, axis=1), mean=np.sum(X, axis=1), n=len(rows))
def ratios(S, idx=None):
    g = (lambda v: v if idx is None else v[idx])
    rho = g(S["a"]).sum() / g(S["b"]).sum(); rho15 = g(S["a15"]).sum() / g(S["b15"]).sum()
    vr6 = (g(S["v30"]).sum() / (len(g(S["v30"])) * S["n30"])) / (6 * g(S["b5"]).sum() / (len(g(S["b5"])) * S["n5"]))
    return rho, rho15, vr6, np.nanmean(g(S["pi"]))
def boot_mats(SH, SC):
    oh = np.array(ratios(SH)); oc = np.array(ratios(SC))
    ih = rng.integers(0, SH["n"], size=(NB, SH["n"])); ic = rng.integers(0, SC["n"], size=(NB, SC["n"]))
    bh = np.array([ratios(SH, ih[k]) for k in range(NB)]); bc = np.array([ratios(SC, ic[k]) for k in range(NB)])
    return oh, oc, bh, bc
def welch(a, b):
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    d_ = a.mean() - b.mean(); se = math.sqrt(a.var(ddof=1)/len(a) + b.var(ddof=1)/len(b)); return d_, d_/se, se
def hc1(y, X):
    X = np.asarray(X, float); y = np.asarray(y, float)
    bt = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ bt
    XtXi = np.linalg.pinv(X.T @ X); n, kk = X.shape
    V = XtXi @ (X.T @ np.diag(e**2) @ X) @ XtXi * (n / max(n - kk, 1))
    return bt, np.sqrt(np.diag(V))
def rv_reg(M, hs, cs):
    """c69b の教訓: 日レベル ρ1_d ~ 1 + log RV_d + 1{treat}（HC1）の γ_treat。"""
    rows = np.concatenate([hs, cs]); S = day_sums(M, rows)
    rho_d = S["a"] / np.maximum(S["b"], 1e-12); lrv = np.log(np.maximum(S["rv"], 1e-9))
    tr = np.concatenate([np.ones(len(hs)), np.zeros(len(cs))])
    ok = np.isfinite(rho_d) & np.isfinite(lrv)
    X = np.c_[np.ones(ok.sum()), lrv[ok], tr[ok]]; bt, se = hc1(rho_d[ok], X)
    return bt[2], bt[2]/se[2], bt[1], bt[1]/se[1], int(ok.sum())

ERAS = [("在 2010-20", 2010, 2020), ("外 2021-26H1", 2021, 2026), ("近年 2024-26H1", 2024, 2026)]
RES, BOOT = {}, {}
def run_arm(name, treat_mask, M, nfw, label_win, pxw):
    say(f"\n### {name} — 窓 {label_win}")
    hs_all, cs_all = groups(treat_mask, nfw)
    say(f"- 適格 処置日 {len(hs_all)}（候補 {int((treat_mask & ~is_ev).sum())}・非 flat<0.5/行欠けで落ち {int((treat_mask & ~is_ev).sum())-len(hs_all)}）・対照日 {len(cs_all)}（処置日あたり {len(cs_all)/max(len(hs_all),1):.1f}）")
    say("\n| 期間 | n_HS/n_C | log RV 差 (Welch t)＝薄さ | RV 比 | ρ1 HS／C | **D_ρ1 (z・MDE)** | **γ_treat RV 統制 (t)** | D_ρ1_15 (z) | D_VR6 (z) | π_HS bp/本／コスト bp | 平均 bp/窓 HS／C (t) |")
    say("|---|---|---|---|---|---|---|---|---|---|---|")
    for lab, lo, hi in ERAS:
        hs = hs_all[(yr[hs_all] >= lo) & (yr[hs_all] <= hi)]; cs = cs_all[(yr[cs_all] >= lo) & (yr[cs_all] <= hi)]
        if len(hs) < 5 or len(cs) < 10: say(f"| {lab} | {len(hs)}/{len(cs)} | n 不足 | | | | | | | | |"); continue
        SH, SC = day_sums(M, hs), day_sums(M, cs)
        oh, oc, bh, bc = boot_mats(SH, SC); D = oh - oc; se = np.std(bh - bc, axis=0, ddof=1); se_h = np.std(bh, axis=0, ddof=1)
        lrv, tl, _ = welch(np.log(np.maximum(SH["rv"], 1e-9)), np.log(np.maximum(SC["rv"], 1e-9)))
        g, tg, bl, tbl, nreg = rv_reg(M, hs, cs)
        cost = np.nanmedian(0.16 / pxw[hs] * 1e4); mh, th, _ = welch(SH["mean"], SC["mean"])
        RES[(name, lab)] = dict(n_hs=len(hs), n_c=len(cs), lrv=lrv, tl=tl, D=D, se=se, oh=oh, oc=oc, cost=cost,
                                g=g, tg=tg, bl=bl, tbl=tbl, se_h=se_h)
        BOOT[(name, lab)] = bh[:, 0] - bc[:, 0]
        say(f"| {lab} | {len(hs)}/{len(cs)} | {lrv:+.3f} (t {tl:+.2f}) | {math.exp(lrv):.2f}× | {oh[0]:+.3f}／{oc[0]:+.3f} | **{D[0]:+.3f} (z {D[0]/se[0]:+.2f}・MDE {2*se[0]:.3f})** | **{g:+.4f} (t {tg:+.2f})** | {D[1]:+.3f} ({D[1]/se[1]:+.2f}) | {D[2]:+.3f} ({D[2]/se[2]:+.2f}) | {oh[3]:+.3f}／{cost:.2f} | {SH['mean'].mean():+.1f}／{SC['mean'].mean():+.1f} ({th:+.2f}) |")
    say(f"- RV 単調性の係数（c69b・同回帰の log RV 項）: " + "；".join(f"{lab} β {RES[(name,lab)]['bl']:+.4f} (t {RES[(name,lab)]['tbl']:+.2f}・n {0})".replace("・n 0","") for lab,_,_ in ERAS if (name,lab) in RES))
    return hs_all, cs_all

say("\n## A. 2×2 交差設計（処置の会場 × 観測窓）")
hsUL, csUL = run_arm("A1 UKO（英休・米開）", is_uko, LON, nfLON, "LON 03:00→08:00 ET = London 08–13", p03)
hsUU, csUU = run_arm("A2 UKO・プラセボ窓", is_uko, USW, nfUSW, "USW 08:00→13:00 ET", p08)
hsSU, csSU = run_arm("A3 USO（米休・英開・清浄版）", is_uso, USW, nfUSW, "USW 08:00→13:00 ET", p08)
hsSL, csSL = run_arm("A4 USO・プラセボ窓", is_uso, LON, nfLON, "LON 03:00→08:00 ET", p03)

say("\n## B. 交差統計 X = [D_ρ1(UKO,LON) − D_ρ1(UKO,USW)] + [D_ρ1(USO,USW) − D_ρ1(USO,LON)]")
say("| 期間 | Δ_UK | Δ_US | **X** | se(X) | **z(X)** | MDE(2se) |")
say("|---|---|---|---|---|---|---|")
XR = {}
for lab, _, _ in ERAS:
    ks = [("A1 UKO（英休・米開）", lab), ("A2 UKO・プラセボ窓", lab), ("A3 USO（米休・英開・清浄版）", lab), ("A4 USO・プラセボ窓", lab)]
    if not all(k in RES for k in ks): say(f"| {lab} | n 不足 | | | | | |"); continue
    d1, d2, d3, d4 = [RES[k]["D"][0] for k in ks]
    b1, b2, b3, b4 = [BOOT[k] for k in ks]
    dU, dS = d1 - d2, d3 - d4; X = dU + dS
    bX = (b1 - b2) + (b3 - b4); seX = float(np.std(bX, ddof=1))
    XR[lab] = dict(dU=dU, dS=dS, X=X, se=seX, z=X/seX)
    say(f"| {lab} | {dU:+.3f} | {dS:+.3f} | **{X:+.3f}** | {seX:.3f} | **{X/seX:+.2f}** | {2*seX:.3f} |")
say("- 注: 4 本の bootstrap は同じ seed の独立再抽出なので se(X) は処置/対照の重複（UKO と USO の対照日は別集合・窓は同日）を完全には吸収しない → 保守側に 4 本の se の二乗和（独立近似）も併記: " + "；".join(f"{lab} {math.sqrt(sum(RES[(n,lab)]['se'][0]**2 for n in ['A1 UKO（英休・米開）','A2 UKO・プラセボ窓','A3 USO（米休・英開・清浄版）','A4 USO・プラセボ窓'])):.3f}" for lab,_,_ in ERAS if (("A4 USO・プラセボ窓", lab) in RES)))

say("\n## C. プラセボ・勾配腕（記述）")
# 偽 UK 暦（±7 日ずらし・同曜日）
fake = set()
for d in UKO:
    for s in (-7, 7):
        e = d + dt.timedelta(days=s)
        if e.weekday() < 5 and e not in HOL_ALL and e not in EV: fake.add(e)
is_fake = inset(fake)
say(f"- 偽 UK 暦（±7 日ずらし・同曜日・非暦・非事象）{int(is_fake.sum())} 日")
run_arm("C1 偽 UKO（±7 日）", is_fake, LON, nfLON, "LON 03:00→08:00 ET", p03)
run_arm("C2 BOTH（両方休）", is_both, LON, nfLON, "LON 03:00→08:00 ET", p03)

say("\n## D. UKO の種別・年別（記述）")
say("| 種別 | n_HS | ρ1 HS | ρ1 C | D_ρ1 (z) | log RV 差 (t) | RV 比 |"); say("|---|---|---|---|---|---|---|")
kinds = {}
for i in hsUL: kinds.setdefault(UKO[ddate[i]], []).append(i)
e_lon = elig(nfLON)
for k, rows in kinds.items():
    rows = np.array(rows); cs = np.array(sorted(set(j for i in rows for j in controls_for(i, e_lon))), int)
    if len(rows) < 4 or len(cs) < 8: say(f"| {k} | {len(rows)} | n 不足 | | | | |"); continue
    SH, SC = day_sums(LON, rows), day_sums(LON, cs); oh, oc, bh, bc = boot_mats(SH, SC)
    D = oh - oc; se = np.std(bh - bc, axis=0, ddof=1); lrv, tl, _ = welch(np.log(SH["rv"]), np.log(SC["rv"]))
    say(f"| {k} | {len(rows)} | {oh[0]:+.3f} | {oc[0]:+.3f} | {D[0]:+.3f} ({D[0]/se[0]:+.2f}) | {lrv:+.3f} ({tl:+.2f}) | {math.exp(lrv):.2f}× |")
say("- 年別 D_ρ1（UKO・LON・同年の対照）: " + " ".join(
    f"{y}:" + (f"{ratios(day_sums(LON, hsUL[yr[hsUL]==y]))[0]-ratios(day_sums(LON, csUL[yr[csUL]==y]))[0]:+.3f}" if (yr[hsUL]==y).sum() >= 2 and (yr[csUL]==y).sum() >= 6 else "—") for y in range(2010, 2027)))

# ---------------- ゲート ㉛ ----------------
say("\n## E. ゲート ㉛（本番接続・在 2010-20 のみ印字）")
d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8")); FT = d["frozen"]["FEED_TOL"]
tr = pd.DataFrame(d["trades"]); tr["dec"] = tr["exit"].isin(["SL", "TP"]); tr["ft"] = FT / tr["risk"]; tr["Rs"] = tr["R"] + tr["ft"] * tr["dec"]
et_ = tr["entry_time"].to_numpy(float); T0_l = epoch_et(dates, 3, 0); T1_l = epoch_et(dates, 8, 0)
pos = np.clip(np.searchsorted(T0_l, et_, side="right") - 1, 0, N - 1)
in_l = (et_ >= T0_l[pos]) & (et_ < T1_l[pos]); day_of = np.where(in_l, pos, -1)
hs_set, cs_set = set(hsUL.tolist()), set(csUL.tolist())
tr["grp"] = ["HS" if dd in hs_set else ("C" if dd in cs_set else "") for dd in day_of]
ins = tr[(tr.grp != "") & (tr.year >= 2010) & (tr.year <= 2020)]; A, B = ins[ins.grp == "HS"], ins[ins.grp == "C"]
if len(A) >= 10 and len(B) >= 10:
    dm, tm, sem = welch(A.Rs.to_numpy(float), B.Rs.to_numpy(float)); d0, t0, _ = welch(A.x0.to_numpy(float), B.x0.to_numpy(float))
    say(f"- 在 2010-20・LON 窓 建玉の scan 本: UKO 日 {len(A)}（TP 率 {(A.exit=='TP').mean()*100:.0f}%）／対照日 {len(B)}（{(B.exit=='TP').mean()*100:.0f}%）・Δμ(R*) **{dm:+.3f}R (t {tm:+.2f}・MDE {2*sem:.3f})**・x0 look-ahead 対照 Δ {d0:+.3f} (t {t0:+.2f})")
    gate = "通過（外を印字）" if abs(dm) >= 0.048 else "**不通過（在 |Δμ| <0.048R → 決着不能・外は走らせない）**"
    if abs(dm) >= 0.048 and 2 * sem > 0.2: gate += "（ただし MDE >0.2R＝通過は雑音・決着不能）"
    say(f"- ゲート ㉛: {gate}")
else: say(f"- 在 LON 窓 建玉の scan 本 UKO {len(A)}／対照 {len(B)}＝母数不足（ゲート n/a）")

# ---------------- 判定 ----------------
say("\n## F. 判定（事前固定の規則で機械的に）")
I, O, Y = RES.get(("A1 UKO（英休・米開）", "在 2010-20")), RES.get(("A1 UKO（英休・米開）", "外 2021-26H1")), RES.get(("A1 UKO（英休・米開）", "近年 2024-26H1"))
say(f"- 暦の検査（UKO 日に米国が開いている）: {'OK' if CAL_OK else '**破れ >10% → 交差設計 void**'}")
pc = (I is not None) and I["lrv"] < 0 and I["tl"] <= -2
say(f"- **PC_UK（会場の薄さ）**: UKO の LON 窓 log RV 差 在 {I['lrv']:+.3f} (t {I['tl']:+.2f}・{math.exp(I['lrv']):.2f}×)／外 {O['lrv']:+.3f} (t {O['tl']:+.2f}・{math.exp(O['lrv']):.2f}×) → **{'PASS（ロンドン休は金の板を薄くする）' if pc else 'FAIL（ロンドンの機関休場は金の板を薄くしない）→ H1/H2 は void'}**")
say(f"  - 対照として USO の USW 窓（c69 の再現）: " + (f"在 {RES[('A3 USO（米休・英開・清浄版）','在 2010-20')]['lrv']:+.3f} (t {RES[('A3 USO（米休・英開・清浄版）','在 2010-20')]['tl']:+.2f}・{math.exp(RES[('A3 USO（米休・英開・清浄版）','在 2010-20')]['lrv']):.2f}×)" if ("A3 USO（米休・英開・清浄版）","在 2010-20") in RES else "n/a"))
zi = I["D"][0] / I["se"][0]; zo = O["D"][0] / O["se"][0]
h1 = bool(CAL_OK and pc and I["D"][0] < 0 and zi <= -2 and O["D"][0] < 0 and zo <= -1.5 and I["g"] < 0 and I["tg"] <= -2)
say(f"- **H1（会場局在 D_ρ1）**: 在 {I['D'][0]:+.3f} (z {zi:+.2f}・MDE {2*I['se'][0]:.3f})／外 {O['D'][0]:+.3f} (z {zo:+.2f}・MDE {2*O['se'][0]:.3f})・γ_treat 在 {I['g']:+.4f} (t {I['tg']:+.2f})／外 {O['g']:+.4f} (t {O['tg']:+.2f}) → **{'PASS' if h1 else 'FAIL → null'}**")
xi = XR.get("在 2010-20"); xo = XR.get("外 2021-26H1")
h2 = bool(xi is not None and xi["dU"] < 0 and xi["dS"] < 0 and xi["z"] <= -2)
if xi: say(f"- **H2（交差 X）**: 在 Δ_UK {xi['dU']:+.3f}・Δ_US {xi['dS']:+.3f}・X {xi['X']:+.3f} (z {xi['z']:+.2f}・MDE {2*xi['se']:.3f}) → **{'PASS' if h2 else 'FAIL → null'}**" + (f"；外 Δ_UK {xo['dU']:+.3f}・Δ_US {xo['dS']:+.3f}・X {xo['X']:+.3f} (z {xo['z']:+.2f})" if xo else ""))
say(f"- **H3（経済）**: π(UKO,LON) 在 {I['oh'][3]:+.3f} bp/本 vs 往復コスト {I['cost']:.2f} bp／外 {O['oh'][3]:+.3f} vs {O['cost']:.2f} → {'受取り可の形' if (I['oh'][3] > I['cost'] and O['oh'][3] > O['cost']) else '**受取り不可**'}")
say(f"- 読み分け: D_ρ1_15 在 {I['D'][1]:+.3f} (z {I['D'][1]/I['se'][1]:+.2f})・D_VR6 在 {I['D'][2]:+.3f} (z {I['D'][2]/I['se'][2]:+.2f})／外 {O['D'][2]:+.3f} (z {O['D'][2]/O['se'][2]:+.2f})（15 分・30 分で消えれば気配フリッカー）")
if ("C1 偽 UKO（±7 日）", "在 2010-20") in RES:
    F = RES[("C1 偽 UKO（±7 日）", "在 2010-20")]; say(f"- プラセボ（偽 UK 暦 ±7 日・LON）: 在 D_ρ1 {F['D'][0]:+.3f} (z {F['D'][0]/F['se'][0]:+.2f})・log RV 差 {F['lrv']:+.3f} (t {F['tl']:+.2f})")
say(f"\n_実行 {time.time()-T0:.1f} s・seed {SEED}・NB {NB}・書き込みは AUREL_RESEARCH 配下のみ_")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n"); print("saved", OUT)
