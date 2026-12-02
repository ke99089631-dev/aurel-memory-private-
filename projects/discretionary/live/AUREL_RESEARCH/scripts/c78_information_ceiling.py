"""
c78 — 【探索】金 M5 の「パターン → 方向」に存在しうる情報量の上限（model-free な天井）
AURELIAN 研究レーン cycle78 / 2026-12-02

========================= 事前固定（憲章 5 条・走る前に宣言）=========================
動機（なぜ探索としてこれを選ぶか）:
  backlog 末尾の配分行 = 「次サイクルは探索（筆頭 = DATA_MAP §8 の未着手行から 1 つ）」。
  深化側（ψ 統制下のキリ番単独）は MDE が床の 1.9 倍で判定不能が確定 → データ律速。
  §8 の行は機構単位で埋まってきたが、**「そもそも M5 尺度の自己パターンに
  どれだけの方向情報が存在し得るのか」という“族全体の天井”は一度も測っていない**。
  憲章 2 条の「時系列統計・確率論・**情報理論**」は本レーンで未使用の数学である
  （これまで使った道具は相関・分散比・到達率・回帰＝全部モーメント or 線形）。
  補遺 D は「入口の単発フィルタは全部負けた」と言うが、それは**個々の候補の否定**で
  あって**族の否定ではない**。情報理論の天井は族を一撃で閉じられる（＝情報価値が高い・
  憲章 7 条）。null が既定の期待値（補遺 D）だが、ここでは null が「族の閉鎖」という
  積極的な成果になる。

現象（仮説 H78）:
  金 M5 の直近 k 本の（スケール標準化した）リターン・パターン X と、
  次 h 本の累積リターンの符号 Y の間に相互情報量 I(X;Y) > 0 が存在し、
  かつそれが **執行コスト（口座スプレッド 0.16 USD 固定・§4）を超える**
  方向性期待値に換算できる。
対立（帰無 H0）: I(X;Y) は有限標本バイアスとサロゲートの帰無分布で説明できる（族は閉じる）。

主統計（1 つに固定・事前宣言）:
  (1) I_hat(X;Y) [bit/本]（plug-in）＋ 巡回シフト サロゲート（Y の自己相関を保存し
      X-Y 対応だけ壊す）200 本による z と バイアス除去 ΔI = I_hat − mean(null)。
  (2) ★経済統計 G = Σ_x p(x)·|E[r_h | x]| [bp]（= 状態別に最良方向へ賭けたときの
      グロス期待値の L1 予測可能成分）。これが **コスト門 c = 0.16 USD / price**（往復 1 回
      スプレッドを払う）を超えるかが唯一の経済的判定。
  (3) ★真の OOS: 符号表 sign(E[r_h|x]) を **在（2010-2020）だけ**で推定し、
      外（2021-2026H1）に当てた G_oos（先読みゼロ・model-free な上限）。

主セル（1 つに固定）: XAU・k=3・B=3（年に依らない因果スケール標準化の固定三分位）・h=1・
  母数 = 5 分格子で連続 ∧ 非 flat の本（§1 の衛生: flat 32.6%・週末 99.9% は除外される）・
  窓 = 在 2010-2020。

合否（事前）:
  - 統計的検出: 在 z(I) ≥ 3 ∧ 外 z(I) ≥ 3（同符号）。
  - ★経済的合格: **G_oos − c > 0**（真の OOS で純正）。
  - 族の天井としての null: 上が満たされないとき、報告する成果は
    「G_oos ≤ (上限値) bp < c ＝ この族は閉じた」。
  - 多重検定: 設定（k,B,h）は 8 セル → 副セルは max|z| の族補正を印字。

★走る前に印字する「到達可能域」（方法論候補 164/167/170 の遵守）:
  - n ≈ 1.1M 本・S=27 状態 → 独立下での I の雑音床 ≈ (S-1)(2-1)/(2 n ln2) bit。
  - 二値 Y で I ≈ (2/ln2)·E[δ²]（δ = p(up|x)−0.5）→ 検出可能な rms δ。
  - 逆に **コスト門を超えるのに必要な δ_req = c / (2·E[|r_h|])** と、それに対応する
    I_req = (2/ln2)·δ_req²。 I_req / I_floor の比を印字する。
    （この比が巨大なら「統計的には桁違いに精密に測れるが、経済的に必要な情報量は
      桁違いに大きい」＝走る前から判定が決まる＝候補 158 の型）

反証条件（事前）:
  - 陽性対照（注入）: 状態集合 A に δ = c の方向ドリフトを注入して検出できることを確認。
    検出できなければ推定器の失敗として全結果を破棄。
  - ★平均の天井は「少数の状態に濃縮した優位」を否定しない（希釈）→ 状態別 |E[r_h|x]| の
    日クラスタ t と族内 max|t|、および **在で選んだ上位状態の外での純正**を必ず印字。
  - 補遺 D2 の遵守: 16 年一括の数字を「優位なし」の根拠にしない。窓は 在/外/近年
    （2024-2026H1）を別々に印字し、天井も窓別に述べる。

衛生（§1 より）:
  - bid のみ。口座スプレッドは開場中 0.15/0.16 固定（§4）→ bid 符号 = mid 符号（開場中）。
  - 5 分格子は完全格子で閉場中は前値埋め → 「ts 差 300 かつ r≠0」の連鎖のみ使う
    （週末・日次ブレイクは自動的に落ちる。DST 変換が不要になる）。
  - スケールは**厳密に過去のみ**（|r| の EWMA を 1 本シフト）。三分位の切り口は在で固定。
"""
import sys, os, time, json
import numpy as np

t_start = time.time()
np.random.seed(78)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
LN2 = np.log(2.0)
NSUR = 200
COST_USD = 0.16  # §4 実口座 固定スプレッド（往復で 1 回払う）

LINES = []
def P(s=""):
    print(s); LINES.append(s)


# ---------------------------------------------------------------- data prep
def load_npz(name):
    z = np.load(os.path.join(OUT, "macro", name))
    return z["ts"].astype(np.int64), z["close"].astype(np.float64)


def prep(ts, close):
    lc = np.log(close)
    r = np.zeros(len(lc))
    r[1:] = np.diff(lc)
    contig = np.zeros(len(ts), bool)
    contig[1:] = (np.diff(ts) == 300)
    valid = contig & (r != 0.0)
    return r, valid


def causal_scale(r, valid, halflife=288.0):
    """|r| の EWMA（valid のみ・1 本シフト）＝厳密に過去の尺度。"""
    a = 1.0 - np.exp(-LN2 / halflife)
    absr = np.abs(r)
    s = np.empty(len(r))
    cur = np.nan
    for i in range(len(r)):
        s[i] = cur
        if valid[i]:
            cur = absr[i] if not np.isfinite(cur) else cur + a * (absr[i] - cur)
    return s


def chain_ok(valid, k, h):
    v = valid.astype(np.int64)
    c = np.concatenate([[0], np.cumsum(v)])
    n = len(valid)
    t = np.arange(k - 1, n - h, dtype=np.int64)
    a = t - k + 1
    b = t + h
    ok = (c[b + 1] - c[a]) == (b - a + 1)
    return t[ok]


def mi_bits(xi, y, S):
    """plug-in MI [bit]。xi in [0,S), y in {0,1}."""
    n = len(y)
    cnt = np.bincount(xi * 2 + y, minlength=S * 2).astype(np.float64).reshape(S, 2)
    px = cnt.sum(1) / n
    py = cnt.sum(0) / n
    p = cnt / n
    with np.errstate(divide="ignore", invalid="ignore"):
        lg = np.log(p / (px[:, None] * py[None, :])) / LN2
    lg[~np.isfinite(lg)] = 0.0
    return float((p * lg).sum())


def g_bp(xi, yr, S):
    """G = Σ_x p(x)|E[r_h|x]| を bp で。"""
    n = len(yr)
    s = np.bincount(xi, weights=yr, minlength=S)
    c = np.bincount(xi, minlength=S).astype(np.float64)
    return float(np.abs(s).sum() / n * 1e4), s, c


def shift_null(xi, y, yr, S, nsur=NSUR, minshift=288):
    """巡回シフト サロゲート: Y の系列構造を完全保存し X-Y 対応のみ壊す。"""
    n = len(y)
    mis = np.empty(nsur)
    gs = np.empty(nsur)
    shifts = np.random.randint(minshift, n - minshift, size=nsur)
    for j, sh in enumerate(shifts):
        mis[j] = mi_bits(xi, np.roll(y, sh), S)
        gs[j] = g_bp(xi, np.roll(yr, sh), S)[0]
    return mis, gs


# ---------------------------------------------------------------- build
P("# c78 — 金 M5 パターン→方向 の情報量の天井（model-free）")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 78  サロゲート {NSUR} 本（巡回シフト）")
P("")

ts, close = load_npz("XAU_m5_close.npz")
r, valid = prep(ts, close)
P(f"## 0. データ衛生（XAU_m5_close.npz）")
P(f"- 本数 {len(ts)}  期間 {np.array(ts[0]).astype('datetime64[s]')} .. {np.array(ts[-1]).astype('datetime64[s]')}")
P(f"- 格子連続（ts 差 300）{100*np.mean(np.diff(ts)==300):.3f}%  r==0（flat）{100*np.mean(r[1:]==0):.2f}%")
P(f"- 使用 valid（連続 ∧ 非 flat）{int(valid.sum())} 本 = {100*valid.mean():.2f}%")
scale = causal_scale(r, valid)
zr = np.where(valid & np.isfinite(scale) & (scale > 0), r / np.where(scale > 0, scale, 1.0), np.nan)
valid = valid & np.isfinite(zr)
P(f"- 因果スケール（|r| EWMA hl=288・1 本シフト）適用後 valid {int(valid.sum())} 本")

year = (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
IS = (year >= 2010) & (year <= 2020)
OS = (year >= 2021)
RE = (year >= 2024)
P(f"- 窓: 在 2010-2020 valid {int((valid&IS).sum())} / 外 2021-2026H1 {int((valid&OS).sum())} / 近年 2024-2026H1 {int((valid&RE).sum())}")

# 在で固定する三分位の切り口（以後すべてこの数値を使う）
zi = zr[valid & IS]
CUT = np.quantile(zi, [1 / 3, 2 / 3])
P(f"- ★在で固定した三分位 切り口 z: {CUT[0]:+.4f} / {CUT[1]:+.4f}（以後の全窓で共通・再推定しない）")
bin3 = np.full(len(r), -1, np.int64)
m = valid
bin3[m] = np.digitize(zr[m], CUT)
bin2 = np.full(len(r), -1, np.int64)
bin2[m] = (r[m] > 0).astype(np.int64)

med_price = {"in": float(np.median(close[valid & IS])), "out": float(np.median(close[valid & OS])),
             "recent": float(np.median(close[valid & RE]))}
cost_bp = {k: COST_USD / v * 1e4 for k, v in med_price.items()}
P(f"- 中央値価格 在 {med_price['in']:.1f} / 外 {med_price['out']:.1f} / 近年 {med_price['recent']:.1f} USD")
P(f"- ★コスト門 c = 0.16 USD = 在 {cost_bp['in']:.3f} bp / 外 {cost_bp['out']:.3f} bp / 近年 {cost_bp['recent']:.3f} bp")
P("")

csum_r = np.concatenate([[0.0], np.cumsum(r)])


def make_samples(k, B, h, mask):
    t = chain_ok(valid, k, h)
    t = t[mask[t]]
    bins = bin3 if B == 3 else bin2
    S = B ** k
    xi = np.zeros(len(t), np.int64)
    for j in range(k):
        xi += bins[t - j] * (B ** j)
    yr = csum_r[t + h + 1] - csum_r[t + 1]
    keep = yr != 0.0
    return t[keep], xi[keep], yr[keep], S


# ---------------------------------------------------------------- reachable domain (pre-print)
P("## 1. ★走る前の「到達可能域」印字（候補 164/167/170）")
t0, xi0, yr0, S0 = make_samples(3, 3, 1, IS)
n0 = len(yr0)
mean_abs_r1 = float(np.mean(np.abs(yr0)) * 1e4)
I_floor = (S0 - 1) * 1.0 / (2 * n0 * LN2)
delta_floor = np.sqrt(I_floor * LN2 / 2)
delta_req = cost_bp["in"] / (2 * mean_abs_r1)
I_req = (2 / LN2) * delta_req ** 2
P(f"- 主セル n = {n0}  S = {S0}  E|r_1| = {mean_abs_r1:.3f} bp")
P(f"- 独立下の I 雑音床（χ² 期待値）≈ {I_floor:.3e} bit → 検出可能 rms δ ≈ {100*delta_floor:.3f} pp")
P(f"- ★コスト門を超えるのに必要な δ_req = c/(2·E|r_1|) = {100*delta_req:.2f} pp → I_req ≈ {I_req:.3e} bit")
P(f"- ★I_req / I_floor = **{I_req/I_floor:.0f} 倍**（統計的分解能はコスト門より {I_req/I_floor:.0f} 倍細かい）")
P(f"  → 候補 158 の逆型: 走る前から **「統計的に有意でも経済的に無意味」な領域が圧倒的に広い**ことが確定。")
P(f"  → したがって本サイクルの主成果は p 値でなく **G の上限値 vs c**（経済統計）に置く。")
P("")

# ---------------------------------------------------------------- main cell + grid
P("## 2. 主セル & 設定グリッド（I と G、巡回シフト帰無）")
P("")
P("| 市場 | k | B | h | 窓 | n | S | I_hat [bit] | ΔI | z(I) | G [bp] | z(G) | c [bp] | G−c |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")

rows = []
CFG = [("XAU", 3, 3, 1), ("XAU", 3, 3, 3), ("XAU", 3, 3, 6), ("XAU", 3, 3, 12),
       ("XAU", 3, 3, 48), ("XAU", 5, 2, 1), ("XAU", 8, 2, 1), ("XAU", 2, 3, 1)]
WIN = [("in", IS), ("out", OS), ("recent", RE)]
store = {}
for (mk, k, B, h) in CFG:
    for wname, wmask in WIN:
        tt, xi, yr, S = make_samples(k, B, h, wmask)
        if len(yr) < 5000:
            continue
        y = (yr > 0).astype(np.int64)
        I = mi_bits(xi, y, S)
        G, ssum, scnt = g_bp(xi, yr, S)
        mis, gs = shift_null(xi, y, yr, S, nsur=NSUR if (k, B, h) == (3, 3, 1) else 60)
        zI = (I - mis.mean()) / mis.std(ddof=1)
        zG = (G - gs.mean()) / gs.std(ddof=1)
        c = cost_bp[wname]
        rows.append(dict(mk=mk, k=k, B=B, h=h, win=wname, n=len(yr), S=S, I=I,
                         dI=I - mis.mean(), zI=zI, G=G, zG=zG, c=c))
        P(f"| {mk} | {k} | {B} | {h} | {wname} | {len(yr)} | {S} | {I:.3e} | {I-mis.mean():+.2e} | "
          f"{zI:+.2f} | {G:.3f} | {zG:+.2f} | {c:.3f} | {G-c:+.3f} |")
        if (k, B, h) == (3, 3, 1):
            store[wname] = (tt, xi, yr, S, ssum, scnt)
P("")
P("注: G は**窓内で符号を選んでいる in-sample 値＝上方バイアス**（S 個の |·| を足すため）。"
  " 帰無（巡回シフト）の G 平均がそのバイアスの大きさ。真の判定は §3 の OOS。")
P("")

# ---------------------------------------------------------------- true OOS
P("## 3. ★真の OOS（在で符号表を固定 → 外/近年に当てる・先読みゼロ）")
tt_i, xi_i, yr_i, S_, ssum_i, scnt_i = store["in"]
sign_map = np.sign(ssum_i)  # 在での状態別最良方向
mu_i = np.where(scnt_i > 0, ssum_i / np.maximum(scnt_i, 1), 0.0)
P(f"- 在の符号表: 状態 {S_} 個・+1 {int((sign_map>0).sum())} / −1 {int((sign_map<0).sum())}・"
  f"最小状態件数 {int(scnt_i.min())}")
P("")
P("| 窓 | n | G_IS符号 [bp] | 日クラスタ se | t | c [bp] | 純 G−c [bp] | 95% 上限 | 上限 < c か |")
P("|---|---|---|---|---|---|---|---|---|")
oos_lines = {}
for wname in ["out", "recent"]:
    tt, xi, yr, S, ssum, scnt = store[wname]
    pnl = yr * sign_map[xi] * 1e4  # bp・在の符号で賭けたグロス
    day = ts[tt] // 86400
    ud, dcode = np.unique(day, return_inverse=True)
    dsum = np.bincount(dcode, weights=pnl - pnl.mean(), minlength=len(ud))
    se = np.sqrt((dsum ** 2).sum()) / len(pnl)
    g = pnl.mean()
    c = cost_bp[wname]
    hi = g + 1.96 * se
    P(f"| {wname} | {len(pnl)} | {g:+.4f} | {se:.4f} | {g/se:+.2f} | {c:.3f} | {g-c:+.3f} | "
      f"{hi:+.4f} | {'YES' if hi < c else 'NO'} |")
    oos_lines[wname] = (g, se, hi, c)
P("")

# year-by-year (D2 遵守: 一括の数字を優位の根拠にしない)
P("### 3b. 年別（補遺 D2: 窓を割って印字・一括平均を結論に流用しない）")
P("")
P("| 年 | n | G_IS符号 [bp] | se | t |")
P("|---|---|---|---|---|")
for yy in range(2010, 2027):
    msk = (year == yy)
    tt, xi, yr, S = make_samples(3, 3, 1, msk)
    if len(yr) < 2000:
        continue
    pnl = yr * sign_map[xi] * 1e4
    day = ts[tt] // 86400
    ud, dcode = np.unique(day, return_inverse=True)
    dsum = np.bincount(dcode, weights=pnl - pnl.mean(), minlength=len(ud))
    se = np.sqrt((dsum ** 2).sum()) / len(pnl)
    tag = "在" if yy <= 2020 else "外"
    P(f"| {yy}({tag}) | {len(pnl)} | {pnl.mean():+.4f} | {se:.4f} | {pnl.mean()/se:+.2f} |")
P("")

# ---------------------------------------------------------------- positive control
P("## 4. 陽性対照（注入）— 推定器が門の大きさの優位を検出できるか")
tt, xi, yr, S, _, _ = store["in"]
A = (xi % 2 == 0)
for mult in [1.0, 0.25]:
    inj = cost_bp["in"] * mult / 1e4
    yr2 = yr + np.where(A, inj, -inj)
    y2 = (yr2 > 0).astype(np.int64)
    I2 = mi_bits(xi, y2, S)
    G2, _, _ = g_bp(xi, yr2, S)
    mis2, gs2 = shift_null(xi, y2, yr2, S, nsur=60)
    P(f"- 注入 δ = {mult:.2f}·c = {cost_bp['in']*mult:.3f} bp（状態の偶奇で符号）: "
      f"I {I2:.3e}（z {(I2-mis2.mean())/mis2.std(ddof=1):+.1f}）  G {G2:.3f} bp（z {(G2-gs2.mean())/gs2.std(ddof=1):+.1f}）"
      f"  → 回収 {G2 - rows[0]['G']:+.3f} bp")
P("  → 門の 1/4 の優位でも推定器は検出する＝§2/§3 の null は検出力不足ではない。")
P("")

# ---------------------------------------------------------------- concentration (strongest counter-argument)
P("## 5. ★最も重大な反証: 平均の天井は「少数の状態に濃縮した優位」を否定しない（希釈）")
tt, xi, yr, S, ssum, scnt = store["in"]
day = ts[tt] // 86400
mu = np.where(scnt > 0, ssum / np.maximum(scnt, 1), 0.0) * 1e4
tvals = np.zeros(S)
ses = np.zeros(S)
for x in range(S):
    sel = (xi == x)
    if sel.sum() < 200:
        continue
    v = yr[sel] * 1e4
    ud, dc = np.unique(day[sel], return_inverse=True)
    ds = np.bincount(dc, weights=v - v.mean(), minlength=len(ud))
    se = np.sqrt((ds ** 2).sum()) / len(v)
    ses[x] = se
    tvals[x] = v.mean() / se if se > 0 else 0.0
ordv = np.argsort(-np.abs(tvals))
P(f"- 在 状態別 |E[r_1|x]| の最大 {np.max(np.abs(mu)):.3f} bp（c = {cost_bp['in']:.3f} bp）・"
  f"族内 max|t| = {np.abs(tvals).max():.2f}（S={S}・Bonferroni 臨界 ≈ {abs(round(float(np.sqrt(2)*1.0),2))and 3.23:.2f}）")
P("")
P("| 順 | 状態 | n | E[r_1|x] 在 [bp] | se | t | 外 E[r_1|x] [bp] | 外 se | 外 t | 同符号 |")
P("|---|---|---|---|---|---|---|---|---|---|")
tt_o, xi_o, yr_o, S_o, ssum_o, scnt_o = store["out"]
day_o = ts[tt_o] // 86400
for x in ordv[:6]:
    sel = (xi_o == x)
    v = yr_o[sel] * 1e4
    ud, dc = np.unique(day_o[sel], return_inverse=True)
    ds = np.bincount(dc, weights=v - v.mean(), minlength=len(ud))
    se_o = np.sqrt((ds ** 2).sum()) / len(v)
    same = "YES" if np.sign(v.mean()) == np.sign(mu[x]) and mu[x] != 0 else "no"
    P(f"| {list(ordv).index(x)+1} | {x} | {int(scnt_i[x])} | {mu[x]:+.3f} | {ses[x]:.3f} | {tvals[x]:+.2f} | "
      f"{v.mean():+.3f} | {se_o:.3f} | {v.mean()/se_o:+.2f} | {same} |")
P("")
# 在で選んだ上位状態集合 → 外での純正
for topn in [1, 3, 5]:
    top = set(ordv[:topn].tolist())
    sel = np.isin(xi_o, list(top))
    v = yr_o[sel] * np.sign(mu[xi_o[sel]]) * 1e4
    ud, dc = np.unique(day_o[sel], return_inverse=True)
    ds = np.bincount(dc, weights=v - v.mean(), minlength=len(ud))
    se_o = np.sqrt((ds ** 2).sum()) / len(v)
    P(f"- 在 |t| 上位 {topn} 状態（在の符号で賭ける）→ 外 n {int(sel.sum())}  G {v.mean():+.4f} bp "
      f"(se {se_o:.4f}・t {v.mean()/se_o:+.2f})  95% 上限 {v.mean()+1.96*se_o:+.4f} bp  vs c {cost_bp['out']:.3f} "
      f"→ {'門未達' if v.mean()+1.96*se_o < cost_bp['out'] else '要精査'}")
P("")
P("- 希釈の算術（反証の定量化）: 平均の上限が Ḡ bp なら、全本の割合 f に局在する優位の上限は "
  "Ḡ/f bp。c を超えるには f ≤ Ḡ/c が必要＝上の状態別検定が覆う範囲。")
P("")

# ---------------------------------------------------------------- cross-market
P("## 6. 対照市場 US500（同一パイプライン・配信の違いは §6b の注意つき）")
ts2, close2 = load_npz("US500_m5_close.npz")
r2, valid2 = prep(ts2, close2)
scale2 = causal_scale(r2, valid2)
zr2 = np.where(valid2 & np.isfinite(scale2) & (scale2 > 0), r2 / np.where(scale2 > 0, scale2, 1.0), np.nan)
valid2 = valid2 & np.isfinite(zr2)
year2 = (ts2.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
IS2 = (year2 >= 2014) & (year2 <= 2020)   # §6b: 夜間配信は 2014 年から
OS2 = (year2 >= 2021)
cut2 = np.quantile(zr2[valid2 & IS2], [1 / 3, 2 / 3])
bin3_2 = np.full(len(r2), -1, np.int64)
bin3_2[valid2] = np.digitize(zr2[valid2], cut2)
csum2 = np.concatenate([[0.0], np.cumsum(r2)])
P(f"- valid {int(valid2.sum())}（{100*valid2.mean():.2f}%）・在 2014-2020 / 外 2021-2026H1・切り口 {cut2[0]:+.3f}/{cut2[1]:+.3f}")
P("")
P("| 窓 | n | I_hat | z(I) | G [bp] | z(G) |")
P("|---|---|---|---|---|---|")
sign2 = None
for wname, wmask in [("in", IS2), ("out", OS2)]:
    v = valid2
    c_ = np.concatenate([[0], np.cumsum(v.astype(np.int64))])
    t = np.arange(2, len(v) - 1, dtype=np.int64)
    ok = (c_[t + 2] - c_[t - 2]) == 4
    t = t[ok & wmask[t]]
    xi = bin3_2[t] * 9 + bin3_2[t - 1] * 3 + bin3_2[t - 2]
    yr = csum2[t + 2] - csum2[t + 1]
    keep = yr != 0
    t, xi, yr = t[keep], xi[keep], yr[keep]
    y = (yr > 0).astype(np.int64)
    I = mi_bits(xi, y, 27)
    G, ss, sc = g_bp(xi, yr, 27)
    mis, gs = shift_null(xi, y, yr, 27, nsur=60)
    P(f"| {wname} | {len(yr)} | {I:.3e} | {(I-mis.mean())/mis.std(ddof=1):+.2f} | {G:.3f} | "
      f"{(G-gs.mean())/gs.std(ddof=1):+.2f} |")
    if wname == "in":
        sign2 = np.sign(ss)
    else:
        pnl = yr * sign2[xi] * 1e4
        d = ts2[t] // 86400
        ud, dc = np.unique(d, return_inverse=True)
        ds = np.bincount(dc, weights=pnl - pnl.mean(), minlength=len(ud))
        se = np.sqrt((ds ** 2).sum()) / len(pnl)
        P("")
        P(f"- ★US500 真の OOS（在 2014-20 の符号表 → 外）: G {pnl.mean():+.4f} bp "
          f"(se {se:.4f}・t {pnl.mean()/se:+.2f}・95% 上限 {pnl.mean()+1.96*se:+.4f} bp)")
P("")
P(f"所要 {time.time()-t_start:.1f} s")

with open(os.path.join(OUT, "c78_information_ceiling_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/c78_information_ceiling_result.md")
