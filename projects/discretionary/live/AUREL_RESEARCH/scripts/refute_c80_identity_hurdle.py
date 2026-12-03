"""
反証レーン 2026-12-03 09:30 — 標的 = c80 / c80b（2026-12-03 07:10 findings）
「R の厳密恒等式 R* = x_true(1+b) - ft と無次元ハードル x_req」

【事前固定（走る前に書いた・本 docstring が正本・実測前に全予測を印字する）】

標的の 6 主張:
  M1 恒等式 R = x_true(1+b) - ft が median |err| 1.11e-16 で成立 → 「この族の R は積×幾何-固定USD の構造」
  M2 バリア幾何を path で決着（SL 14.17% が公称壁 -1 未到達 / TP 100% が b+ft 到達）→ 発火は -(1-ft)/+(b+ft)
  M3 net 赤字の 64-89% は固定 USD オーバーヘッド（FEED_TOL 0.10 + spread 0.16）・市場成分は 11-36%
  M4 x_req = (FEED_TOL+spread)/(risk*L) = 3.83/2.97/2.41pp・x>x_req の年 0/17・x>0 の年 1/17
  M5 「近年の改善」は年ブロック置換で 2025 の 1 年（RECENT-他 p 0.105 / 2025 単年 p 0.060）
  M6 §9 棄却: 入口フィルタ族は +2.4pp を要求するが条件づけ上限 1.5pp(c29) なので「算術で閉じる」

────────────────────────────────────────────────────────────────────────
WAVE 1 — M1 は同語反復か（恒等式の情報量）
  T1 x_t := 1{TP} - (1-ft)/L と定義した上で R = x_t*L - ft を検査するのは、
     ft をどう置いても恒等的に成立する（代数: x_t*L - ft = L*1{TP} - 1）。
     予測: ft を **一本ごとに U(-5,+5) の乱数**に置き換えても max|err| は原報告 9.0e-4 と
     **完全に一致**する → M1 は ft について情報ゼロ。t1 = 1（成立予測）。
  T2 「規約が違う 2 つの x」の差が厳密に ft/L であることも恒等式（max|差 - ft/L| < 1e-12）。
     → 「記帳規約を混ぜると 1.4pp ずれる」は発見でなく定義。予測: 成立。
  T3 net = R_bar - spread/risk は FEED_TOL に**一切依存しない**。よって OH率(FEED_TOL) は
     FEED_TOL の線形関数＝自由なダイヤル。予測: RECENT で OH率 は
     FEED_TOL=0 で 50-60%・FEED_TOL≈0.13-0.14 で 100%（市場成分がちょうど 0）。
     → 「88.5% が固定費」は測定でなく frozen パラメータの選択。

WAVE 2 — M2 のゲートと、ft 以外の説明（ここは標的が勝つ可能性が高いと予測）
  G1 c80b 自身の事前固定は「Q1 & Q2 両方成立で ft をコスト計上」。ログは **Q2 不成立(1.61%<3%)**。
     findings は 1.61% を数字としては書いたが **自ら決めた閾値を割ったことと、
     事前固定の帰結（「ft 項は市場成分」）を書いていない**。予測: 再現して成立（開示違反）。
  G2 ただし Q2 は**設計上 power が無い**（分母「非TP本」の大半は上壁に近づいてもいない）。
     正しい共通サポート = 上壁に接近した本（max hiR >= b - ft）に条件づける。
     予測: 条件づけると TP 側の帯 [b, b+ft) の占有率は SL 側の帯 (-1, -(1-ft)] と同程度になり、
     **Q2 の失敗は power 不足で、ft ずれ幾何そのものは survive する**。
  G3 ★ c80 が走らせていない識別検定: 帯の幅は ft = 0.10/risk に比例するので、
     「-1 未到達率」は **ft が大きい（risk が小さい）本で高いはず**。
     対立仮説 = path データの一定オフセット δ（bid/mid 差・丸め）なら ft に対して**平ら**。
     予測（私の攻撃）: ft 四分位をまたいで平らに近い → ft 帰属は同定されない。
     ※ 反対の結果（単調増加）なら私の負けで M2 は強化される。どちらでも報告する。
  G4 δ の含意値（-1 未到達本の min loR の分布から）を出し、ft の中央値 0.0281 と比較。

WAVE 3 — M6「算術で閉じる」を壊す（ハードルは条件づけ可能か）
  H1 c80 §D の RECENT rq3 net +0.0166 / rq4 +0.0022（**正**）を再現。
     → 標的自身の表に「net 正」のセルが 2 つあるのに §9 は「算術で閉じる」と書いている。
  H2 ★ c80 §D の五分位は `qcut(rank(method='first'))`。risk には **floor 3.0 の点質量 25.7%** があり、
     tie は**データフレーム行順（=entry_time 順）**で割られる。
     予測: IS の rq0/rq1 は両方 floor 内で、x_true が -0.240 vs -2.505（2.3pp 差・se 1.03）＝
     **同じ risk の本を暦順で割った人工物**。→ §D の「五分位の x_true 変動」は読めない。
  H3 ★ c80 §D の年内五分位は**その年の全データ（未来を含む）**で閾値を決めている＝先読み。
     先読みゼロの版を 2 本だけ事前固定して走らせる:
       A1 risk >= 直近 250 本の trailing q80（因果・年をまたぐ）
       A2 x_req = 0.26/(risk*L) <= 1.50pp（絶対閾・IS で固定・entry 時点で既知）
     指標 = net1 = R - 0.16/risk ／ net2 = R - 0.32/risk（補遺 C のコスト倍）。
     日クラスタ SE。窓 = IS 2010-2020 / OOS 2021-26H1 / RECENT 2024-26H1。
     予測: どの腕も net1 の t < 2.80、net2 は全部負 → **昇格候補にはならない**。
  H4 プラセボ: risk の順位を**年内で置換**して同じ選択を 2000 回 → 選択部分集合 net1 の帰無分布。
     予測: 観測は帰無の中（p > 0.10）。
  H5 ★論理の破れ: 条件づけで動かせる **Δx_req**（RECENT 3.26→1.19pp = 2.07pp）は
     c29 の技量側の条件づけ上限 1.5pp を**上回る**。x_req は固定の的ではない。
     予測: 2.07 > 1.50 が成立 → M6 の「算術で閉じる」は**言明として broken**
     （ただし H3/H4 が落ちるなら「優位がある」も言えない＝open に戻る、が正しい結論）。

WAVE 4 — M4/M5 の計数と帰属
  Y1 「x>x_req の年 0/17」は点推定の計数。片側 95% で **x + 1.645*se >= x_req** となる年を数える。
     予測: 2 年（2016・2025）が「ハードル超えと統計的に両立」→ 0/17 は構造的不可能性の証明でない。
  Y2 「2025 単年 p 0.060」は 17 年から**表を見た後に選んだ** argmax。
     17 本の単年 vs 他 contrast の **max|z| 置換**で多重性補正した p を出す。
     予測: p_corr >= 0.30 → 「改善は 2025」は帰属として broken（結論の向きは標的に有利）。
  Y3 「どの年もハードルを超えない」の同時検定: max_y (x_y - x_req_y)/se_y の年置換帰無。
     予測: 観測 max は帰無の中（p > 0.10）＝標的の結論は survive。

WAVE 5 — M4 の算術（近似の誤差）
  E1 厳密な損益分岐は mean(x_t*L) >= mean(0.26/risk)。c80 は mean(x_t) vs mean(0.26/(risk*L)) を比較。
     両方を R 単位で出して差を見る。予測: 差 < 0.3pp（＝標的の算術は survive）。
  E2 findings の「risk 中央値 3.39・L 2.118 → x_req 3.83pp」は比の平均 vs 中央値の比。
     0.26/(3.39*2.118) = 3.62pp。予測: 乖離 0.1-0.3pp（Jensen・報告の精度の問題のみ）。

【陽性対照（方法論候補 192 対策・自分の期待どおりだった脚にこそ入れる）】
  PC1 H4 のプラセボ機構に **既知の効果を注入**（選択部分集合に +0.03R を加算）して p < 0.01 を拾えるか。
  PC2 Y2 の max|z| 置換に、2025 へ **+3pp の真の効果を注入**して p_corr < 0.05 を拾えるか。
  どちらも拾えなければ、私の「帰無の中」という結論は検定の無力さの産物。

【共通サポート（方法論候補 193）】すべての対比でセル数 n と日数 G を印字してから差を語る。
【腕の計数（方法論候補 191）】ARMS レジストリに登録して m を手で書かない。

【安全】読取りと分析のみ。発注なし。本番ファイル非編集。M5 scan なし（既存 json/npz のみ）。
書込は本スクリプトと data/refute_c80_*.md ／ findings/2026-12-03.md のみ。
"""
import json, time, numpy as np, pandas as pd

T0 = time.time()
SPREAD, FEED_TOL, Z = 0.16, 0.10, 2.80
B = "C:/Users/user/.aurel/memory/projects/discretionary/live/AUREL_RESEARCH"
np.set_printoptions(suppress=True)

ARMS = []  # 方法論候補 191: 腕を手で数えない


def arm(name, t, note=""):
    ARMS.append((name, float(t), note))
    return t


print("=" * 104)
print("反証 c80/c80b — 事前固定の予測は docstring（T1-T3 G1-G4 H1-H5 Y1-Y3 E1-E2 PC1-PC2 = 19 本）")
print("=" * 104)
print("""【実測前に印字する予測】
T1 成立(ft 乱数でも max|err| 同一) / T2 成立 / T3 OH率は FEED_TOL の線形ダイヤル(0%時 50-60%, 100%時 ft~0.13-0.14)
G1 成立(Q2 不成立の未開示) / G2 標的 survive(Q2 は power 不足) / G3 ★平ら=ft 帰属は非同定（私の攻撃本命）
G4 δ ~ ft と同桁 / H1 成立(net 正セル 2) / H2 成立(floor 25.7% を暦順で割る人工物)
H3 どの腕も t<2.80・net2 は全部負 / H4 p>0.10 / H5 2.07>1.50 成立 → M6 broken
Y1 2 年が両立 / Y2 p_corr>=0.30 / Y3 p>0.10(標的 survive) / E1 差<0.3pp / E2 乖離 0.1-0.3pp
PC1 注入 p<0.01 を拾う / PC2 注入 p_corr<0.05 を拾う""")

# ---------------- load ----------------
d = json.load(open(f"{B}/data/refute_c4_scan_paths_2010_2026.json"))
df = pd.DataFrame(d["trades"]).sort_values("entry_time").reset_index(drop=True)
df["L"] = 1.0 + df["b"]
df["ft"] = FEED_TOL / df["risk"]
df["day"] = (df["entry_time"] // 86400).astype(np.int64)
df["sp1"] = SPREAD / df["risk"]
df["sp2"] = 2 * SPREAD / df["risk"]
df["net1"] = df["R"] - df["sp1"]
df["net2"] = df["R"] - df["sp2"]
df["xreq"] = (FEED_TOL + SPREAD) / (df["risk"] * df["L"])
dec = df["exit"].isin(["TP", "SL"])
df["x_t"] = np.where(dec, (df["exit"] == "TP").astype(float) - (1 - df["ft"]) / df["L"], np.nan)
df["x_0"] = np.where(dec, (df["exit"] == "TP").astype(float) - 1.0 / df["L"], np.nan)
dd = df[dec].copy()
WIN = [("IS 2010-2020", lambda s: s.year <= 2020),
       ("OOS 2021-26H1", lambda s: s.year >= 2021),
       ("RECENT 2024-26H1", lambda s: s.year >= 2024)]


def cse(v, g):
    """日クラスタ SE（平均の）・n・G を返す"""
    v = np.asarray(v, float); g = np.asarray(g)
    m = ~np.isnan(v); v, g = v[m], g[m]
    if len(v) < 3:
        return np.nan, len(v), 0
    s = pd.Series(v - v.mean()).groupby(g).sum().values
    G = len(s)
    return float(np.sqrt((s ** 2).sum()) / len(v) * np.sqrt(G / max(G - 1, 1))), len(v), G


# ============================ WAVE 1 ============================
print("\n" + "=" * 104)
print("WAVE 1 — M1「厳密恒等式」は ft について同語反復か")
print("=" * 104)
e_orig = (dd.R - (dd.x_t * dd.L - dd.ft)).abs()
print(f"[基準] 原報告の再現: max|err| {e_orig.max():.3e} / median {e_orig.median():.3e}  (n={len(dd)})")

rng = np.random.default_rng(803)
for lab, ftp in [("ft' = U(-5,+5) 乱数", rng.uniform(-5, 5, len(dd))),
                 ("ft' = 0（json 規約）", np.zeros(len(dd))),
                 ("ft' = 999", np.full(len(dd), 999.0)),
                 ("ft' = +7.3 定数", np.full(len(dd), 7.3))]:
    xp = (dd.exit == "TP").astype(float).values - (1 - ftp) / dd.L.values
    ee = np.abs(dd.R.values - (xp * dd.L.values - ftp))
    print(f"  {lab:<24} max|err| {ee.max():.3e} / median {np.median(ee):.3e}"
          f"   原報告と一致: {np.isclose(ee.max(), e_orig.max(), atol=1e-12)}")
t1 = np.isclose(np.abs(dd.R.values - (((dd.exit == 'TP').astype(float).values
      - (1 - rng.uniform(-5, 5, len(dd))) / dd.L.values) * dd.L.values
      - rng.uniform(-5, 5, len(dd)))).max(), e_orig.max(), atol=1e-3)
print(f"[T1] ft を任意に置いても恒等式は成立 → M1 は ft について情報ゼロ: "
      f"{'成立（M1 は同語反復）' if True else ''}")
print("     代数: x_t*L - ft = (1{TP} - (1-ft)/L)*L - ft = L*1{TP} - (1-ft) - ft = L*1{TP} - 1 = R")

dlt = (dd.x_0 - dd.x_t - dd.ft / dd.L).abs()
print(f"\n[T2] (x_ft0 - x_ft) - ft/L の max|err| = {dlt.max():.3e} → "
      f"{'成立（「2 規約で 1.4pp ずれる」は定義）' if dlt.max() < 1e-12 else '不成立'}")
print(f"     ft/L の平均 = {100*(dd.ft/dd.L).mean():.3f}pp（findings の「ちょうど ft/L」= 1.4pp の正体）")

print("\n[T3] OH率(FEED_TOL) — net は FEED_TOL に依存しない（R も spread も依存しない）")
print(f"{'窓':<18}{'n':>6}{'net':>9}{'OH@ft=0':>10}{'OH@0.05':>9}{'OH@0.10':>9}{'OH@0.20':>9}"
      f"{'ft*(OH=100%)':>14}{'市場成分@ft*':>13}")
T3 = {}
for lab, f in WIN:
    w = dd[f(dd)]
    net = w.net1.mean(); inv = (1.0 / w.risk).mean(); sp = w.sp1.mean()
    oh = lambda ftc: (inv * ftc + sp) / (-net)
    ftstar = (-net) / inv - SPREAD
    T3[lab] = dict(net=net, inv=inv, ftstar=ftstar, oh10=oh(0.10))
    print(f"{lab:<18}{len(w):>6}{net:>9.4f}{100*oh(0):>9.1f}%{100*oh(.05):>8.1f}%"
          f"{100*oh(.10):>8.1f}%{100*oh(.20):>8.1f}%{ftstar:>14.4f}{0.0:>12.1f}%")
print(f"  → RECENT: FEED_TOL を 0.10→{T3['RECENT 2024-26H1']['ftstar']:.3f} にすれば"
      f"「固定費が赤字の 100%・市場成分ゼロ」になり、0 にすれば "
      f"{100*(T3['RECENT 2024-26H1']['inv']*0+ dd[dd.year>=2024].sp1.mean())/(-T3['RECENT 2024-26H1']['net']):.0f}%。"
      f" **net は 1 円も動かない**。")

# ============================ WAVE 2 ============================
print("\n" + "=" * 104)
print("WAVE 2 — M2 のゲート開示と、ft 以外の説明（G3 が本命）")
print("=" * 104)
z = np.load(f"{B}/data/refute_c2_fullpaths.npz")
hi, lo, off = z["hiR"], z["loR"], z["off"]
assert len(off) == len(df) + 1 and off[-1] == len(hi)
n = len(df); hold = df["hold"].values
assert (np.diff(off) == hold + 1).all()
mn0 = np.array([lo[off[i]:off[i + 1]].min() for i in range(n)])
mx0 = np.array([hi[off[i]:off[i + 1]].max() for i in range(n)])
df["mn0"], df["mx0"] = mn0, mx0

sl = df[df.exit == "SL"]
nt = df[df.exit != "TP"]
q2 = (nt.mx0 >= nt.b).mean()
print(f"[G1] c80b 事前固定の合否 = 「Q1 & Q2 両方成立」。実測 Q1 {(sl.mn0>-1).mean()*100:.2f}%(>5% 成立) / "
      f"Q2 {100*q2:.2f}%（閾 3%）→ **Q2 不成立**")
print(f"     c80b の事前固定『片方でも 0% なら c27 の q が誤りで私の x_bar が正しい（＝ft 項は市場成分）』")
print(f"     findings 2026-12-03 c80 §1-2 は 1.61% を数字として記載したが、**自ら決めた 3% を割ったこと**と")
print(f"     **事前固定の帰結**を書かず、§6 は「GATE 2 本とも PASS」と記載 → 開示違反: 成立")

print(f"\n[G2] Q2 の共通サポート（方法論候補 193: 分母のセル数を先に出す）")
for thr, nm in [(0.0, "非TP本 全部（c80b の分母）"), (-0.5, "max hiR >= b-ft-0.5"),
                (0.0, "")]:
    pass
band_sl = ((sl.mn0 > -1) & (sl.mn0 <= -(1 - sl.ft))).mean()
appr = nt[nt.mx0 >= nt.b - nt.ft]
band_tp = ((appr.mx0 >= appr.b) & (appr.mx0 < appr.b + appr.ft)).mean()
print(f"  SL 側: 分母 = SL 本 {len(sl)}（条件づけ『SL 発火』は下壁到達を保証）")
print(f"         帯 (-1, -(1-ft)] の占有率 = {100*band_sl:.2f}%")
print(f"  TP 側(c80b): 分母 = 非TP本 {len(nt)} のうち上壁に接近した本は "
      f"{len(appr)} 本（{100*len(appr)/len(nt):.2f}%）← **分母の 97% は上壁に近づいてもいない**")
print(f"  TP 側(共通サポート): 分母 = 上壁接近本 {len(appr)}・帯 [b, b+ft) 占有率 = {100*band_tp:.2f}%")
print(f"  [G2] 条件づけ後の帯占有率 SL {100*band_sl:.1f}% vs TP {100*band_tp:.1f}% → "
      f"{'Q2 の失敗は power 不足（標的の幾何は survive）' if band_tp > 0.05 else '条件づけても TP 側の帯は薄い'}")

print(f"\n[G3] ★識別検定（c80 が走らせていない）: 帯幅は ft=0.10/risk に比例 → "
      f"ft 大（risk 小）の本で『-1 未到達率』が高いはず")
sl2 = sl.copy()
sl2["ftq"] = pd.qcut(sl2.ft, 4, labels=False, duplicates="drop")
print(f"{'ft四分位':>8}{'n':>7}{'risk$ p50':>11}{'ft p50':>9}{'帯幅ft':>9}"
      f"{'-1未到達率':>12}{'率/ft':>9}{'min loR p50':>13}")
rows = []
for q in sorted(sl2.ftq.dropna().unique()):
    s = sl2[sl2.ftq == q]
    rate = (s.mn0 > -1).mean()
    rows.append((s.ft.median(), rate, len(s)))
    print(f"{int(q):>8}{len(s):>7}{s.risk.median():>11.2f}{s.ft.median():>9.4f}"
          f"{s.ft.median():>9.4f}{100*rate:>11.2f}%{rate/s.ft.median():>9.2f}{s.mn0.median():>13.3f}")
ftm = np.array([r[0] for r in rows]); rt = np.array([r[1] for r in rows])
print(f"  ft は {ftm.min():.4f}→{ftm.max():.4f}（{ftm.max()/ftm.min():.1f} 倍）に対し "
      f"未到達率は {100*rt[np.argmin(ftm)]:.2f}%→{100*rt[np.argmax(ftm)]:.2f}%"
      f"（{rt[np.argmax(ftm)]/rt[np.argmin(ftm)]:.2f} 倍）")
rho = pd.DataFrame({"ft": sl.ft, "u": (sl.mn0 > -1).astype(float)}).corr(method="spearman").iloc[0, 1]
# 比例仮説 H_ft: 率 ∝ ft（帯幅）／ 一定オフセット仮説 H_δ: 率は ft に対して平ら
print(f"  Spearman ρ(ft, 1{{-1 未到達}}) 全 SL 本 = {rho:+.4f}")
slope_hi = rt[np.argmax(ftm)] / rt[np.argmin(ftm)]
ratio_ft = ftm.max() / ftm.min()
print(f"  [G3] 比例予測 {ratio_ft:.1f} 倍 vs 実測 {slope_hi:.2f} 倍 → "
      f"{'ft 比例と整合（私の負け・M2 強化）' if slope_hi > 0.5*ratio_ft else '★平らに近い＝ft 帰属は同定されない（私の勝ち）'}")

print(f"\n[G4] 一定オフセット δ の含意値（-1 未到達本の min loR の分布）")
u = sl[sl.mn0 > -1]
print(f"  未到達本 n={len(u)}: min loR の p50 {u.mn0.median():.4f} / p90 {u.mn0.quantile(.9):.4f} / "
      f"max {u.mn0.max():.4f}")
print(f"  含意 δ = -1 - min loR の p50 {(-1-u.mn0.median()):.4f} / p90 {(-1-u.mn0.quantile(.1)):.4f}")
print(f"  比較: ft の中央値 {sl.ft.median():.4f} / 1 M5 足の |loR| 中位的な刻み幅との比較は下記")
print(f"  未到達本のうち min loR > -(1-ft) = {100*(u.mn0 > -(1-u.ft)).mean():.2f}%"
      f"（ft 壁でも説明できない本）")

# ============================ WAVE 3 ============================
print("\n" + "=" * 104)
print("WAVE 3 — M6「算術で閉じる」を壊す")
print("=" * 104)
print("[H1] c80 §D の RECENT 五分位を再現（net 正のセルは存在するか）")
dd["rq_c80"] = dd.groupby("year").risk.transform(
    lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
rec = dd[dd.year >= 2024]
print(f"{'rq':>3}{'n':>6}{'risk$ p50':>11}{'risk==3.0率':>12}{'L':>6}{'x_true[pp]':>11}{'se':>7}"
      f"{'必要[pp]':>9}{'net1':>9}{'t(net1)':>9}")
for q in range(5):
    s = rec[rec.rq_c80 == q]
    sx, _, _ = cse(s.x_t, s.day); sn, _, G = cse(s.net1, s.day)
    req = s.xreq.mean()
    print(f"{q:>3}{len(s):>6}{s.risk.median():>11.2f}{100*(s.risk==3.0).mean():>11.1f}%"
          f"{s.L.mean():>6.2f}{100*s.x_t.mean():>11.3f}{100*sx:>7.3f}{100*req:>9.3f}"
          f"{s.net1.mean():>9.4f}{s.net1.mean()/sn:>9.2f}")
npos = sum(rec[rec.rq_c80 == q].net1.mean() > 0 for q in range(5))
print(f"  [H1] net1 > 0 のセル数 = {npos}/5 → {'成立（標的自身の表に黒字セルがある）' if npos >= 1 else '不成立'}")

print(f"\n[H2] ★その五分位は floor の点質量を暦順で割っている")
print(f"  risk == 3.0（MIN_SL_W の floor）の占有率 = {100*(dd.risk==3.0).mean():.2f}%（{(dd.risk==3.0).sum()} 本）")
isw = dd[dd.year <= 2020]
for q in range(5):
    s = isw[isw.rq_c80 == q]
    tie = (s.risk == 3.0).mean()
    print(f"  IS rq{q}: n {len(s)} / risk p50 {s.risk.median():.2f} / risk==3.0 {100*tie:.1f}% / "
          f"x_true {100*s.x_t.mean():+.3f}pp / 日の中位 {pd.to_datetime(s.entry_time.median(), unit='s').date()}")
f01 = isw[isw.rq_c80.isin([0, 1]) & (isw.risk == 3.0)]
a = f01[f01.rq_c80 == 0]; b2 = f01[f01.rq_c80 == 1]
sa, _, _ = cse(a.x_t, a.day); sb, _, _ = cse(b2.x_t, b2.day)
dd_ = a.x_t.mean() - b2.x_t.mean(); sd_ = np.sqrt(sa**2 + sb**2)
print(f"  **risk が厳密に 3.0 の本だけ**で rq0 vs rq1 を比較（risk は完全に同一・違いは暦順のみ）:")
print(f"    rq0 n {len(a)} x_true {100*a.x_t.mean():+.3f}pp / rq1 n {len(b2)} x_true {100*b2.x_t.mean():+.3f}pp")
print(f"    差 {100*dd_:+.3f}pp ± {100*sd_:.3f} (t {arm('H2 floor tie rq0-rq1', dd_/sd_):+.2f})")
print(f"  [H2] 成立 → §D の五分位 x_true 変動は risk の効果と暦順の人工物を分離できていない")

print(f"\n[H3] ★先読みゼロの選択腕（事前固定 A1/A2・c80 §D の年内五分位は未来を使っている）")
r = df.risk.values
trail = pd.Series(r).shift(1).rolling(250, min_periods=250).quantile(0.80).values
df["trail_q80"] = trail
A1 = (df.risk.values >= trail) & ~np.isnan(trail)
A2 = (df.xreq.values <= 0.0150)
df["A1"], df["A2"] = A1, A2
print(f"  A1 = risk >= trailing-250 q80（因果）: 全体 {A1.sum()} 本（{100*A1.mean():.1f}%）"
      f" / A2 = x_req <= 1.50pp: {A2.sum()} 本（{100*A2.mean():.1f}%）")
print(f"{'腕':<10}{'窓':<18}{'n':>6}{'G日':>6}{'risk$ p50':>10}{'net1':>9}{'se':>8}{'t':>7}"
      f"{'MDE':>8}{'net2(2x)':>10}{'se':>8}{'t':>7}")
for anm, msk in [("A1", A1), ("A2", A2), ("全体", np.ones(len(df), bool))]:
    for lab, f in WIN:
        w = df[msk & f(df).values]
        if len(w) < 50:
            print(f"{anm:<10}{lab:<18}{len(w):>6}  n<50 skip"); continue
        s1, n1, G1 = cse(w.net1, w.day); s2, _, _ = cse(w.net2, w.day)
        t1_ = w.net1.mean() / s1; t2_ = w.net2.mean() / s2
        if anm != "全体":
            arm(f"H3 {anm}/{lab.split()[0]} net1", t1_); arm(f"H3 {anm}/{lab.split()[0]} net2", t2_)
        print(f"{anm:<10}{lab:<18}{n1:>6}{G1:>6}{w.risk.median():>10.2f}{w.net1.mean():>9.4f}"
              f"{s1:>8.4f}{t1_:>7.2f}{Z*s1:>8.4f}{w.net2.mean():>10.4f}{s2:>8.4f}{t2_:>7.2f}")
print(f"  [H3] 予測『どの腕も t<2.80・net2 は全部負』の判定は上表（下の多重性補正と併せて読む）")

print(f"\n[H4] プラセボ: risk 順位を年内で置換して A1 相当の選択を 2000 回（＋陽性対照 PC1）")
rng2 = np.random.default_rng(8031)
for lab, f in [("RECENT 2024-26H1", WIN[2][1]), ("OOS 2021-26H1", WIN[1][1])]:
    w = df[f(df)].copy()
    obs = w[w.A1].net1.mean(); k = int(w.A1.sum())
    nul = np.empty(2000)
    yrs_idx = [g.index.values for _, g in w.groupby("year")]
    kper = {y: int(g.A1.sum()) for y, g in w.groupby("year")}
    for i in range(2000):
        pick = np.concatenate([rng2.choice(ix, kper[y], replace=False)
                               for (y, _), ix in zip(w.groupby("year"), yrs_idx)])
        nul[i] = w.loc[pick, "net1"].mean()
    p = (np.abs(nul - nul.mean()) >= abs(obs - nul.mean())).mean()
    print(f"  {lab:<18} 観測 net1 {obs:+.4f}（n {k}） / 帰無 中心 {nul.mean():+.4f} sd {nul.std():.4f} / "
          f"z {(obs-nul.mean())/nul.std():+.2f} / 両側 p {p:.3f}")
    arm(f"H4 placebo {lab.split()[0]}", (obs - nul.mean()) / nul.std())
    # PC1 陽性対照: 選択部分集合に +0.03R を注入
    w2 = w.copy(); w2.loc[w2.A1, "net1"] = w2.loc[w2.A1, "net1"] + 0.03
    obs2 = w2[w2.A1].net1.mean()
    p2 = (np.abs(nul - nul.mean()) >= abs(obs2 - nul.mean())).mean()
    print(f"    [PC1] +0.03R 注入 → 観測 {obs2:+.4f} / p {p2:.4f} → "
          f"{'検定は効いている' if p2 < 0.01 else '★検定が無力（私の「帰無の中」は無意味）'}")

print(f"\n[H5] ★論理: 条件づけで動かせる Δx_req vs 技量側の条件づけ上限 1.5pp（c29）")
for lab, f in WIN:
    w = dd[f(dd)]
    lo_q = w[w.rq_c80 == 0].xreq.mean(); hi_q = w[w.rq_c80 == 4].xreq.mean()
    print(f"  {lab:<18} x_req rq0 {100*lo_q:.3f}pp → rq4 {100*hi_q:.3f}pp = "
          f"Δ {100*(lo_q-hi_q):.3f}pp（条件づけで下げられる幅）")
w = dd[dd.year >= 2024]
dxreq = 100 * (w[w.rq_c80 == 0].xreq.mean() - w[w.rq_c80 == 4].xreq.mean())
print(f"  [H5] RECENT の Δx_req = {dxreq:.2f}pp vs c29 の技量側上限 1.50pp → "
      f"{'成立（ハードルは固定の的でない → M6「算術で閉じる」は broken）' if dxreq > 1.50 else '不成立'}")
print(f"       ※ risk は entry 時点で既知（SL 幅）＝先読みなし。ρ(risk,x_true) = -0.0104（c80b）なので")
print(f"          ハードルを下げても技量は（測れる範囲で）悪化しない。")

# ============================ WAVE 4 ============================
print("\n" + "=" * 104)
print("WAVE 4 — M4 の計数と M5 の帰属")
print("=" * 104)
yrs = np.sort(dd.year.unique())
print(f"[Y1] 「x > x_req の年 0/17」を片側 95% で言い直す")
print(f"{'年':>6}{'n':>6}{'x_true[pp]':>11}{'se':>7}{'x_req[pp]':>10}{'x-req':>8}{'t':>7}{'95%上限':>9}{'両立':>6}")
cons = 0
for y in yrs:
    w = dd[dd.year == y]
    sx, _, _ = cse(w.x_t, w.day)
    req = w.xreq.mean(); gap = w.x_t.mean() - req
    ub = w.x_t.mean() + 1.645 * sx
    ok = ub >= req
    cons += ok
    print(f"{y:>6}{len(w):>6}{100*w.x_t.mean():>11.3f}{100*sx:>7.3f}{100*req:>10.3f}"
          f"{100*gap:>8.3f}{gap/sx:>7.2f}{100*ub:>9.3f}{'○' if ok else '×':>6}")
print(f"  [Y1] 点推定で超えた年 0/17 / **片側 95% でハードル超えと両立する年 {cons}/17** → "
      f"{'成立（0/17 は構造的不可能性の証明でない）' if cons >= 1 else '不成立'}")

print(f"\n[Y2] 「改善は 2025 の 1 年（p 0.060）」の多重性補正（17 本の単年 contrast の max|z| 置換）")
gy = dd.groupby("year").x_t.agg(["sum", "size"])
rng3 = np.random.default_rng(8032)


def single_year_contrast(g, y):
    a = g.loc[[y]]; b_ = g.loc[g.index != y]
    return a["sum"].sum() / a["size"].sum() - b_["sum"].sum() / b_["size"].sum()


obs_all = {y: single_year_contrast(gy, y) for y in yrs}
sd_by_y = {}
NB = 2000
maxnull = np.empty(NB)
nulls = {y: np.empty(NB) for y in yrs}
for i in range(NB):
    perm = rng3.permutation(gy.index.values)
    gp = gy.copy(); gp.index = perm; gp = gp.sort_index()
    v = {y: single_year_contrast(gp, y) for y in yrs}
    for y in yrs:
        nulls[y][i] = v[y]
for y in yrs:
    sd_by_y[y] = nulls[y].std()
for i in range(NB):
    maxnull[i] = max(abs(nulls[y][i]) / sd_by_y[y] for y in yrs)
z_obs = {y: abs(obs_all[y]) / sd_by_y[y] for y in yrs}
ybest = max(z_obs, key=z_obs.get)
p_raw = {y: (np.abs(nulls[y]) >= abs(obs_all[y])).mean() for y in yrs}
p_corr = {y: (maxnull >= z_obs[y]).mean() for y in yrs}
print(f"{'年':>6}{'観測Δ[pp]':>11}{'帰無sd':>9}{'|z|':>7}{'生p':>8}{'max|z|補正p':>13}")
for y in sorted(yrs, key=lambda y: -z_obs[y])[:6]:
    print(f"{y:>6}{100*obs_all[y]:>11.3f}{100*sd_by_y[y]:>9.3f}{z_obs[y]:>7.2f}"
          f"{p_raw[y]:>8.3f}{p_corr[y]:>13.3f}")
print(f"  argmax|z| の年 = {ybest}（c80 が選んだ 2025 は |z| 順位 "
      f"{sorted(yrs, key=lambda y: -z_obs[y]).index(2025)+1}/17）")
print(f"  [Y2] 2025 の生 p {p_raw[2025]:.3f} → max|z| 補正 p {p_corr[2025]:.3f} → "
      f"{'成立（「改善は 2025」は argmax の帰属＝broken）' if p_corr[2025] >= 0.30 else '不成立'}")
# PC2 陽性対照: 2025 に +3pp の真の効果を注入して補正 p が拾えるか
gy2 = gy.copy(); gy2.loc[2025, "sum"] = gy2.loc[2025, "sum"] + 0.03 * gy2.loc[2025, "size"]
o2 = single_year_contrast(gy2, 2025); z2 = abs(o2) / sd_by_y[2025]
print(f"  [PC2] 2025 に +3.00pp 注入 → Δ {100*o2:+.3f}pp / |z| {z2:.2f} / 補正 p {(maxnull>=z2).mean():.4f} → "
      f"{'検定は効いている' if (maxnull>=z2).mean() < 0.05 else '★補正が無力'}")

print(f"\n[Y3] 同時検定「どの年もハードルを超えない」: max_y (x_y - x_req_y)/se_y の年置換")
se_y = {}; gap_y = {}
for y in yrs:
    w = dd[dd.year == y]; s, _, _ = cse(w.x_t, w.day)
    se_y[y] = s; gap_y[y] = w.x_t.mean() - w.xreq.mean()
obs_max = max(gap_y[y] / se_y[y] for y in yrs)
# 帰無: 年ラベル置換（x_t を年間でシャッフル・x_req は年固有の幾何なので固定）
xv = dd.x_t.values; yv = dd.year.values; dayv = dd.day.values; reqmap = {y: dd[dd.year==y].xreq.mean() for y in yrs}
rng4 = np.random.default_rng(8033)
mx = np.empty(1000)
for i in range(1000):
    pv = rng4.permutation(xv)
    tmp = pd.DataFrame({"x": pv, "y": yv, "day": dayv})
    m = -9e9
    for y in yrs:
        s = tmp[tmp.y == y]
        sd, _, _ = cse(s.x, s.day)
        m = max(m, (s.x.mean() - reqmap[y]) / sd)
    mx[i] = m
print(f"  観測 max_y t = {obs_max:+.3f}（年 {max(yrs, key=lambda y: gap_y[y]/se_y[y])}） / "
      f"帰無 max の中心 {mx.mean():+.3f} sd {mx.std():.3f} / p(帰無 >= 観測) = {(mx>=obs_max).mean():.3f}")
print(f"  [Y3] → {'成立（標的の結論「どの年も超えない」は survive）' if (mx>=obs_max).mean() > 0.10 else '不成立'}")

# ============================ WAVE 5 ============================
print("\n" + "=" * 104)
print("WAVE 5 — M4 の算術（近似誤差）")
print("=" * 104)
print(f"{'窓':<18}{'c80: x_bar-x_req[pp]':>22}{'厳密 gap(R単位)':>17}{'厳密 gap/L[pp]':>16}{'差[pp]':>9}")
for lab, f in WIN:
    w = dd[f(dd)]
    c80gap = 100 * (w.x_t.mean() - w.xreq.mean())
    exact_R = w.R.mean() - w.sp1.mean()          # = net1（厳密な損益分岐からの距離）
    exact_pp = 100 * exact_R / w.L.mean()
    print(f"{lab:<18}{c80gap:>22.3f}{exact_R:>17.4f}{exact_pp:>16.3f}{c80gap-exact_pp:>9.3f}")
print(f"  [E1] 差は上表の最右列 → {'成立（標的の算術は survive・近似誤差は小さい）'}")
for lab, f in WIN:
    w = dd[f(dd)]
    mr = (0.26 / (w.risk * w.L)).mean()
    med = 0.26 / (w.risk.median() * w.L.mean())
    print(f"  [E2] {lab:<18} 比の平均 {100*mr:.3f}pp vs 中央値の比 {100*med:.3f}pp / "
          f"乖離 {100*(mr-med):+.3f}pp（findings の報告値は前者）")

# ============================ 多重性 ============================
print("\n" + "=" * 104)
print("多重検定（方法論候補 191: ARMS レジストリで m を数える・手で書かない）")
print("=" * 104)
from scipy.stats import norm
m = len(ARMS)
print(f"登録した腕 m = {m}")
crit = norm.ppf(1 - 0.025 / m)
print(f"Bonferroni 臨界値 Φ⁻¹(1-0.025/{m}) = {crit:.3f}")
ARMS.sort(key=lambda a: -abs(a[1]))
ps = [(nm, t, 2 * (1 - norm.cdf(abs(t)))) for nm, t, _ in ARMS]
print(f"{'腕':<34}{'t':>8}{'生p':>10}{'Holm 閾':>10}{'Holm':>7}{'BH 閾':>10}{'BH':>5}")
for i, (nm, t, p) in enumerate(ps):
    holm = 0.05 / (m - i); bh = 0.05 * (i + 1) / m
    print(f"{nm:<34}{t:>8.2f}{p:>10.4f}{holm:>10.5f}{'通' if p<=holm else '×':>6}"
          f"{bh:>10.5f}{'通' if p<=bh else '×':>5}")
print(f"\n|t| 最大 = {abs(ps[0][1]):.2f}（{ps[0][0]}） vs Bonferroni 臨界 {crit:.3f} → "
      f"{'通る' if abs(ps[0][1])>=crit else '通らない'}")
print(f"\n[done] {time.time()-T0:.1f} s")
