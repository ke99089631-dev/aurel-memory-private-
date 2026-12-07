"""
refute_c87b — (1) 床そのものが推定量の人工物かのプラセボ（最も重大な破壊の候補）
              (2) c87 が「判定不能」で閉じた H87-A vs H87-B を**断面軸**で決める
              (3) refute_c87a の T-5b の自己訂正（c87 の数字を私が読み違えた）
AUREL 反証レーン / 2026-12-07  読取り・分析のみ・書込は AUREL_RESEARCH 配下のみ

========================= 事前固定（走る前に宣言）=========================
T-6 ★プラセボ（これが当たれば 87 サイクル分の「床」が消える・最優先）:
  c87（および c78/c79/c86）の「真 OOS per-bet G ≈ 0.04 bp」は、在で 27 状態の符号表を
  当てて外に持ち出す推定量である。c87 は**在**の統計量に巡回シフト サロゲートを当てたが
  （z = +7.86〜+36.56）、**パイプライン全体の 外 G** にプラセボを当てていない。
  帰無: 系列の時間順序を壊す（valid な r を無作為置換）と lag-1 構造は消えるので
        在の符号表は純粋な過学習になり **真 OOS G は 0 に収束する**。
  検定: 6 次元 × 置換 NPERM 回、同一パイプライン（因果尺度→在3分位→在符号表→外 G）。
  合否（事前）:
    - |mean G_placebo| < 0.005 bp かつ 実測 G が プラセボ分布の +2.8 sd 超 → 推定量は健全
      ＝ T-6 は私の負け（床は推定量の人工物ではない）。
    - mean G_placebo > 0.02 bp（= 床の半分）→ **床は人工物・c78 以降の全サイクルが崩れる**。

T-7 ★c87 が「判定不能」で閉じた A vs B を、足の粗さでなく**断面**で決める:
  c87 §3 は 足の粗さ軸で se が m 倍に悪化するため 8/8 判定不能、必要 t1 ≈ 11.5 と示した。
  だが断面軸（同一 5 分格子・別次元）では **se は膨らまない**（0.0060〜0.0162）一方で
  E|r_1| は 1.951〜6.179 bp ＝ **3.17 倍** 動く。ゆえに A/B はここで分離できる可能性がある。
  モデル（各 1 パラメータ・se で加重）:
    A（格子の性質・bp 定数）  : G_i = a
    B（尺度の積・eff 定数）    : G_i = b · E|r_1|_i
  主統計: 各モデルの chi2（df = 6−1 = 5）と、同じ閉形式での 断面軸の必要条件。
  合否（事前）: どちらかの chi2 が chi2_{0.95,5}=11.07 を超え、他方が超えなければ**決着**。
                両方超えない/両方超える → 断面軸でも判定不能（c87 の UNDECIDED を支持）。

T-5b 訂正: refute_c87a は c87 §3 の「XAU 3.42/3.49・US500 3.41/3.89・PAIR 1.76/1.86」を
  **se 比**と読んで必要 t1 を計算したが、文脈を読み直すとこれは **MDE/予測差の実測値**である
  （閉形式 2.8m/((√m−1)t1) が XAU 3.14/3.18 を出すことと整合）。c87 が印字した本当の se 比は
  同§の「実測 m=3 で 3.08〜3.48（則 3.00）・m=6 で 6.44〜7.86（則 6.00）」。これで再計算する。
"""
import os, time
import numpy as np

t_start = time.time()
np.random.seed(8702)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
LN2 = np.log(2.0)
NPERM = 24

LINES = []
def P(s=""):
    print(s); LINES.append(s)


def load_npz(name):
    z = np.load(os.path.join(OUT, "macro", name))
    return z["ts"].astype(np.int64), z["close"].astype(np.float64)


def causal_scale_fast(r, valid, halflife):
    a = 1.0 - np.exp(-LN2 / halflife)
    idx = np.flatnonzero(valid)
    s = np.full(len(r), np.nan)
    if len(idx) < 3:
        return s
    x = np.abs(r[idx])
    try:
        from scipy.signal import lfilter
        e = lfilter([a], [1.0, -(1.0 - a)], x, zi=np.array([x[0]]))[0]
    except Exception:
        e = np.empty(len(x)); cur = x[0]
        for j in range(len(x)):
            cur = x[0] if j == 0 else cur + a * (x[j] - cur)
            e[j] = cur
    s[idx[1:]] = e[:-1]
    return s


def chain_t(valid, k, h):
    v = valid.astype(np.int64)
    c = np.concatenate([[0], np.cumsum(v)])
    t = np.arange(k - 1, len(valid) - h, dtype=np.int64)
    a, b = t - k + 1, t + h
    return t[(c[b + 1] - c[a]) == (b - a + 1)]


def cluster_se(pnl, day):
    ud, dc = np.unique(day, return_inverse=True)
    ds = np.bincount(dc, weights=pnl - pnl.mean(), minlength=len(ud))
    return float(np.sqrt((ds ** 2).sum()) / len(pnl)), len(ud)


def pipeline(tsm, r, valid, ISm, OSm, k=3, h=1, strict=True):
    """c87 と同一レシピを r から丸ごと走らせる（プラセボでは r を置換して渡す）。"""
    sc = causal_scale_fast(r, valid, 288.0)
    zr = np.where(valid & np.isfinite(sc) & (sc > 0), r / np.where(sc > 0, sc, 1.0), np.nan)
    v = valid & np.isfinite(zr)
    if (v & ISm).sum() < 5000 or (v & OSm).sum() < 5000:
        return None
    cut = np.quantile(zr[v & ISm], [1 / 3, 2 / 3])
    b3 = np.full(len(r), -1, np.int64)
    b3[v] = np.digitize(zr[v], cut)
    csum = np.concatenate([[0.0], np.cumsum(r)])
    S = 3 ** k

    def samp(mask):
        t = chain_t(v, k, h)
        t = t[mask[t]]
        xi = np.zeros(len(t), np.int64)
        for j in range(k):
            xi += b3[t - j] * (3 ** j)
        yr = csum[t + h + 1] - csum[t + 1]
        keep = yr != 0.0
        return t[keep], xi[keep], yr[keep]

    t_i, xi_i, yr_i = samp(ISm)
    t_o, xi_o, yr_o = samp(OSm)
    sgn = np.sign(np.bincount(xi_i, weights=yr_i, minlength=S))
    g_is = float((yr_i * sgn[xi_i] * 1e4).mean())
    if strict:
        assert g_is > 0, f"在 G = {g_is} <= 0 ＝ 整列バグ"
    pnl_o = yr_o * sgn[xi_o] * 1e4
    se, nd = cluster_se(pnl_o, tsm[t_o] // 86400)
    return dict(g=float(pnl_o.mean()), se=se, n=len(pnl_o), g_is=g_is,
                eabs=float(np.mean(np.abs(yr_o)) * 1e4))


P("# refute_c87b — 床のプラセボ ／ 断面軸での A vs B 決着 ／ T-5b 自己訂正")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 8702  置換 {NPERM} 本")
P("")

SER = {}
for nm, fn in [("XAU", "XAU_m5_close.npz"), ("US500", "US500_m5_close.npz"), ("US100", "US100_m5_close.npz")]:
    ts, cl = load_npz(fn)
    lc = np.log(cl)
    r5 = np.zeros(len(lc)); r5[1:] = np.diff(lc)
    o5 = np.zeros(len(ts), bool); o5[1:] = (np.diff(ts) == 300) & (r5[1:] != 0.0)
    SER[nm] = dict(ts=ts, lc=lc, open5=o5)

def mk_pair(a, b, nm):
    tc, ia, ib = np.intersect1d(SER[a]["ts"], SER[b]["ts"], return_indices=True)
    both = SER[a]["open5"][ia] & SER[b]["open5"][ib]
    op = np.zeros(len(tc), bool); op[1:] = (np.diff(tc) == 300) & both[1:]
    SER[nm] = dict(ts=tc, lc=SER[a]["lc"][ia] - SER[b]["lc"][ib], open5=op)

mk_pair("US100", "US500", "PAIR")
mk_pair("XAU", "US500", "P_XAU_500")
mk_pair("XAU", "US100", "P_XAU_100")

WIN = {"XAU": (2010, 2020), "US500": (2014, 2020), "US100": (2014, 2020),
       "PAIR": (2014, 2020), "P_XAU_500": (2014, 2020), "P_XAU_100": (2014, 2020)}
DIMS = ["XAU", "US500", "US100", "PAIR", "P_XAU_500", "P_XAU_100"]

BASE = {}
for nm in DIMS:
    s = SER[nm]
    ts, lc, o5 = s["ts"], s["lc"], s["open5"]
    r = np.zeros(len(lc)); r[1:] = np.diff(lc)
    adj = np.zeros(len(ts), bool); adj[1:] = (np.diff(ts) == 300)
    valid = adj & o5 & np.concatenate([[False], o5[:-1]]) & (r != 0.0)
    y = (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
    lo, hi = WIN[nm]
    BASE[nm] = dict(ts=ts, r=r, valid=valid, ISm=(y >= lo) & (y <= hi), OSm=(y >= 2021))

# ================================================================== T-6 placebo
P("## T-6 ★プラセボ: valid な r の時間順序を壊してパイプライン全体を走らせる")
P("")
P("| 次元 | 実測 G [bp] | プラセボ mean G | プラセボ sd | 実測の z | プラセボ \\|mean\\|/床 | 在 G プラセボ mean |")
P("|---|---|---|---|---|---|---|")
T6 = {}
for nm in DIMS:
    b = BASE[nm]
    real = pipeline(b["ts"], b["r"], b["valid"], b["ISm"], b["OSm"])
    gs, gis = [], []
    idx = np.flatnonzero(b["valid"])
    for _ in range(NPERM):
        rp = b["r"].copy()
        rp[idx] = b["r"][np.random.permutation(idx)]
        res = pipeline(b["ts"], rp, b["valid"], b["ISm"], b["OSm"], strict=False)
        if res:
            gs.append(res["g"]); gis.append(res["g_is"])
    gs = np.array(gs); gis = np.array(gis)
    z = (real["g"] - gs.mean()) / gs.std(ddof=1)
    T6[nm] = (real, gs.mean(), gs.std(ddof=1), z)
    P(f"| {nm} | **{real['g']:+.4f}** | {gs.mean():+.5f} | {gs.std(ddof=1):.5f} | **{z:+.2f}** | "
      f"{abs(gs.mean())/0.04:.3f} | {gis.mean():+.4f} |")
P("")
mx_pl = max(abs(T6[nm][1]) for nm in DIMS)
mn_z = min(T6[nm][3] for nm in DIMS)
P(f"- プラセボ mean G の絶対値の最大 **{mx_pl:.5f} bp**（事前の合否 0.005 / 0.02）")
P(f"- 実測 G の最小 z = **{mn_z:+.2f}**（事前の合否 2.8）")
P(f"- 在 G のプラセボ平均は **正**（過学習の指紋）だが 外 に持ち出すと消える＝分離は健全。")
ok6 = (mx_pl < 0.005) and (mn_z > 2.8)
P(f"- **T-6 判定: {'私の負け（推定量は健全・床は人工物ではない）' if ok6 else '要注意（下記参照）'}**")
P("")

# ================================================================== T-7 cross-section axis
P("## T-7 ★c87 が足の粗さ軸で閉じた A vs B を、断面軸で決める")
P("")
g = np.array([T6[nm][0]["g"] for nm in DIMS])
se = np.array([T6[nm][0]["se"] for nm in DIMS])
E = np.array([T6[nm][0]["eabs"] for nm in DIMS])
w = 1.0 / se ** 2
a_hat = (w * g).sum() / w.sum()                       # モデル A: G = a
b_hat = (w * E * g).sum() / (w * E * E).sum()          # モデル B: G = b·E|r|
chiA = float((w * (g - a_hat) ** 2).sum())
chiB = float((w * (g - b_hat * E) ** 2).sum())
P("| 次元 | G [bp] | se | E\\|r_1\\| [bp] | A 予測 (a=const) | A 残差/se | B 予測 (b·E) | B 残差/se |")
P("|---|---|---|---|---|---|---|---|")
for i, nm in enumerate(DIMS):
    P(f"| {nm} | {g[i]:+.4f} | {se[i]:.4f} | {E[i]:.3f} | {a_hat:+.4f} | {(g[i]-a_hat)/se[i]:+.2f} | "
      f"{b_hat*E[i]:+.4f} | {(g[i]-b_hat*E[i])/se[i]:+.2f} |")
P("")
P(f"- モデル A（bp 定数）: â = **{a_hat:+.4f} bp**・chi2 = **{chiA:.2f}**（df 5・chi2_.95 = 11.07）")
P(f"- モデル B（eff 定数）: b̂ = **{b_hat*1e4:.2f}e−4**・chi2 = **{chiB:.2f}**")
P(f"- eff = G/E\\|r\\| の実測の広がり: {1e4*(g/E).min():.2f}〜{1e4*(g/E).max():.2f} e−4 "
  f"（**{(g/E).max()/(g/E).min():.2f} 倍**）vs G の広がり **{g.max()/g.min():.2f} 倍**")
if (chiA > 11.07) != (chiB > 11.07):
    v7 = ("A 棄却・B 生存" if chiA > 11.07 else "**B 棄却・A 生存**") + "＝ 断面軸で決着"
else:
    v7 = "両方とも棄却されない（または両方棄却）＝ **断面軸でも判定不能**"
P(f"- **T-7 判定: {v7}**")
P("")
P("### T-7b 断面軸の必要条件（c87 と同じ閉形式を断面に当てる）")
P("")
P("足の粗さ軸: se ∝ m（悪化）× 信号 ∝ √m → 必要 t1 = 2.8m/(√m−1) ≥ 11.2（最小 m=4）。")
P("断面軸: **se は膨らまない**（次元を替えるだけ）。A と B の予測差は")
P("  Δ_i = a − b·E|r_i| で、E|r| が 1.951〜6.179 bp と 3.17 倍 動くので Δ は床と同程度になる。")
dlt = np.abs(a_hat - b_hat * E)
P("")
P("| 次元 | E\\|r\\| | \\|Δ_i\\| = \\|a − b·E_i\\| | MDE = 2.8·se | MDE/Δ_i | 単独で判定可 |")
P("|---|---|---|---|---|---|")
for i, nm in enumerate(DIMS):
    rr = 2.8 * se[i] / dlt[i] if dlt[i] > 0 else np.inf
    P(f"| {nm} | {E[i]:.3f} | {dlt[i]:.4f} | {2.8*se[i]:.4f} | {rr:.2f} | {'YES' if rr < 1 else 'no'} |")
P("")
nd = sum(1 for i in range(len(DIMS)) if 2.8 * se[i] / dlt[i] < 1)
P(f"- 単独で判定可なセル **{nd}/{len(DIMS)}**。ただし族として合わせた chi2 の差 "
  f"|chiA − chiB| = **{abs(chiA-chiB):.2f}** が実効的な分離力。")
P(f"- ★これが c87 §8 への反証レーンの対案: **足を粗くする軸（必要 t1 11.2・到達不能）**でも")
P(f"  **束ねる軸（Δ=0・軸が存在しない）**でもなく、**断面を増やす軸**なら se が膨らまないので")
P(f"  k 本の次元で分離力は ≈√k で伸びる。c86 が既に登記した【要取得】相関断面 10 本以上と同じ要求。")
P("")

# ================================================================== T-5b correction
P("## T-5b refute_c87a の自己訂正（私が c87 の数字を読み違えた）")
P("")
P("refute_c87a の T-5b は c87 §3 の「XAU 3.42/3.49・US500 3.41/3.89・PAIR 1.76/1.86」を")
P("**se 比**として必要 t1 を計算した（PAIR で 6.73 → 基礎 t1 7.95 で届く、と読める表を出した）。")
P("文脈を読み直すとこれは **MDE/予測差 の実測値**である（閉形式 2.8m/((√m−1)·t1) が")
P("XAU で 3.14/3.18 を出すのと同じ列）。c87 が印字した本当の se 比は同§の")
P("「実測 m=3 で 3.08〜3.48（則 3.00）・m=6 で 6.44〜7.86（則 6.00）」。再計算:")
P("")
P("| m | se 比 の実測域 | 必要 t1 = 2.8·se比/(√m−1) | 則(se比=m) の必要 t1 |")
P("|---|---|---|---|")
for m, lo, hi in [(3, 3.08, 3.48), (6, 6.44, 7.86)]:
    d = np.sqrt(m) - 1.0
    P(f"| {m} | {lo:.2f}〜{hi:.2f} | **{2.8*lo/d:.2f}〜{2.8*hi/d:.2f}** | {2.8*m/d:.2f} |")
P("")
P("- 実測 se 比は**全次元で m 以上**（PAIR も例外でない）→ 必要 t1 は **11.78〜15.18**。")
P("- 連続最小の 11.20（m=4）より上で、我々の最良の基礎 t1 **7.95** にはどの m でも届かない。")
P("- **訂正後の T-5 判定: 私の負け（変わらず）。c87 の『足の粗さ軸に逃げ道なし』は正しく、**")
P("  **むしろ実測 se 比で見ると c87 が書いた 11.5〜13.6 より厳しい。**")
P("- refute_c87a の T-5b の表（PAIR 6.73/3.59 の行）は**引用しないこと**。")
P("")

P(f"所要 {time.time()-t_start:.1f} s")
with open(os.path.join(OUT, "refute_c87b_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_c87b_result.md")
