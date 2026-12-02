"""
refute_c79 (第1波) — c79 の「族の閉鎖（同値性）」を**検出力の穴**から壊しにいく
AURELIAN 反証レーン / 2026-12-02

攻撃対象（c79 findings の主張）:
  事実2「5 腕すべてで同値性（閉鎖）を達成＝本レーン初」（外 ΔG 95% 上限 ≤ +0.027 bp = 門の 3.4%）
  事実3「per-bet でも閉じる（15 腕すべて上限 ÷ c ≤ 0.454・f 0.27% まで）」
  §9「棄却: M5 の 5 分地平で、自己 ＋ 非自己の状態 → 次足方向に 門の 3.4% を超える経済的情報は存在しない」

★攻撃の論理（走る前に宣言）:
  c79 の閉鎖は 2 本足で立っている。
    足1 = per-bar ΔG の 95% 上限 < Δ_equiv(0.10 bp)
    足2 = f ≥ 1% の per-bet 腕の 95% 上限 < c
  足1 は **per-bar** の量なので、f の割合にしか乗らない優位は 1/f に薄まる:
    上限 U = 0.021〜0.027 bp は「f·δ ≤ U」しか言っていない → δ ≤ U/f。
    f = 1% なら δ ≤ 2.1〜2.7 bp = **門の 2.6〜3.4 倍** が許される。足1 は濃い優位を排除しない。
  足2 は c79 §4 の実装で **在の状態 cnt ≥ 200 の状態にしか t を与えない**
    （c79 l.417 `for x in np.where(cnt >= 200)[0]` → それ以外は tv = 0 ＝ θ を下げても**永久に選ばれない**）。
  ⇒ 「在 cnt < 200 の状態に濃縮した優位」は **足1 も足2 も通り抜ける**。これを注入で実証する。

走る前の予測（的中率を記録する・5 本）:
  P1: Z_ALL(S1=1296) の 外 の本のうち **≥10%** が「在 cnt < 200 ＝ 構造的に選択不能」な状態にある。
  P2: 在 cnt ∈ [40,200) の状態だけに δ = 2·c を注入して f ≈ 1% にすると、
      c79 の判定はそのまま「**全腕 閉**・経済的 PASS NO」を出す（＝ 注入した優位を見逃す）。
  P3: 同じ δ・同じ f を **在 cnt ≥ 200** の状態に注入すると、per-bet 腕のどれかが掴む（t ≥ 3）。
      ＝ 穴は「優位の大きさ」ではなく「選択可能性」の問題だと示せる。
  P4: Z_C θ=2 腕（f 51.6%・t +4.71・c79 が族内 max|t| として挙げた腕）の 外 の張った本の
      **≥90% が zC = 0**（＝暦の情報を一切使っていない自己のみの選択）。
      ⇒ 「per-bet でも**非自己**は閉じる」は非自己について何も検定していない。
  P5: 週/月クラスタ se・日ブロック bootstrap に替えても 5 腕の per-bar 上限は Δ_equiv を跨がない
      （＝ 足1 の se 自体は頑健。私はここでは負ける見込み）。
  P6: 盲点を**実データで**覗く（cnt ≥ 30・在 |t| ≥ 3・正しい Bonferroni）と、
      外で 95% 下限 > c の腕は出ない（＝ 穴は理論上の穴で、実データでは埋まっていない）。

安全: 読取り専用・既存 npz/csv のみ・MT5 非接続・発注なし・本番非編集・書込は AUREL_RESEARCH のみ。
seed 7901。
"""
import os, time
import numpy as np
import pandas as pd

t0 = time.time()
np.random.seed(7901)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
MAC = os.path.join(OUT, "macro")
LN2 = np.log(2.0)
COST_USD = 0.16
NY = "America/New_York"
DELTA_EQUIV = 0.10
LINES = []


def P(s=""):
    print(s)
    LINES.append(s)


def clus_se(v, day):
    ud, dc = np.unique(day, return_inverse=True)
    ds = np.bincount(dc, weights=v - v.mean(), minlength=len(ud))
    return float(np.sqrt((ds ** 2).sum()) / len(v))


def state_stats(x, v, day, S, min_cnt=200):
    """c79 §4 と同一定義の 在 状態別 (mu, se, t, n)。cnt < min_cnt は t = 0（＝選択不能）。"""
    ud, di = np.unique(day, return_inverse=True)
    ND = len(ud)
    key = x.astype(np.int64) * ND + di
    M = S * ND
    sxd = np.bincount(key, weights=v, minlength=M).reshape(S, ND)
    nxd = np.bincount(key, minlength=M).reshape(S, ND).astype(np.float64)
    n_x = nxd.sum(1)
    mu = np.where(n_x > 0, sxd.sum(1) / np.maximum(n_x, 1.0), 0.0)
    dev = sxd - nxd * mu[:, None]
    se = np.sqrt((dev ** 2).sum(1)) / np.maximum(n_x, 1.0)
    tv = np.where((n_x >= min_cnt) & (se > 0), mu / np.where(se > 0, se, 1.0), 0.0)
    return mu, se, tv, n_x


# ============================================================ データ（c79 と同一手順）
P("# refute_c79 第1波 — 「族の閉鎖」の検出力の穴（per-bar の希釈 × per-bet の cnt≥200 門）")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 7901  Δ_equiv = {DELTA_EQUIV:.2f} bp（c79 の事前固定を流用）")
P("")

z = np.load(os.path.join(MAC, "XAU_m5_close.npz"))
ts = z["ts"].astype(np.int64)
close = z["close"].astype(np.float64)
r = np.zeros(len(close))
r[1:] = np.diff(np.log(close))
contig = np.zeros(len(ts), bool)
contig[1:] = (np.diff(ts) == 300)
valid = contig & (r != 0.0)
a = 1.0 - np.exp(-LN2 / 288.0)
sc = np.empty(len(r))
cur = np.nan
for i in range(len(r)):
    sc[i] = cur
    if valid[i]:
        cur = abs(r[i]) if not np.isfinite(cur) else cur + a * (abs(r[i]) - cur)
zr = np.where(valid & np.isfinite(sc) & (sc > 0), r / np.where(sc > 0, sc, 1.0), np.nan)
valid = valid & np.isfinite(zr)
year = (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
IS = (year >= 2010) & (year <= 2020)
OS = (year >= 2021)
RE = (year >= 2024)
CUT = np.quantile(zr[valid & IS], [1 / 3, 2 / 3])
bin3 = np.full(len(r), -1, np.int64)
bin3[valid] = np.digitize(zr[valid], CUT)
cost_bp = {k: COST_USD / float(np.median(close[valid & m])) * 1e4
           for k, m in [("in", IS), ("out", OS), ("recent", RE)]}

# Z_S
z2 = np.load(os.path.join(MAC, "US500_m5_close.npz"))
ts2 = z2["ts"].astype(np.int64)
c2 = z2["close"].astype(np.float64)
r2 = np.zeros(len(c2))
r2[1:] = np.diff(np.log(c2))
cg2 = np.zeros(len(ts2), bool)
cg2[1:] = (np.diff(ts2) == 300)
v2 = cg2 & (r2 != 0.0)
s2 = np.empty(len(r2))
cur = np.nan
for i in range(len(r2)):
    s2[i] = cur
    if v2[i]:
        cur = abs(r2[i]) if not np.isfinite(cur) else cur + a * (abs(r2[i]) - cur)
zr2 = np.where(v2 & np.isfinite(s2) & (s2 > 0), r2 / np.where(s2 > 0, s2, 1.0), np.nan)
v2 = v2 & np.isfinite(zr2)
y2 = (ts2.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
IS2 = (y2 >= 2010) & (y2 <= 2020)
cut2 = np.quantile(zr2[v2 & IS2], [1 / 3, 2 / 3])
b2 = np.where(v2, 1 + np.digitize(zr2, cut2), 0).astype(np.int64)
pos2 = np.searchsorted(ts2, ts)
hit = (pos2 < len(ts2)) & (ts2[np.clip(pos2, 0, len(ts2) - 1)] == ts)
zS = np.where(hit, b2[np.clip(pos2, 0, len(ts2) - 1)], -1).astype(np.int64)

# Z_V
g = pd.read_csv(os.path.join(MAC, "GVZCLS.csv"))
g["d"] = pd.to_datetime(g["observation_date"])
g = g[np.isfinite(pd.to_numeric(g["GVZCLS"], errors="coerce"))]
gd = np.asarray((g["d"] - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1), dtype=np.int64)
gv = np.asarray(pd.to_numeric(g["GVZCLS"]), dtype=np.float64)
bar_day = ts // 86400
pos = np.searchsorted(gd, bar_day - 1, side="right") - 1
gvz_bar = np.where(pos >= 0, gv[np.clip(pos, 0, len(gv) - 1)], np.nan)
qv = np.nanquantile(gvz_bar[valid & IS], [1 / 3, 2 / 3])
zV = np.where(np.isfinite(gvz_bar), np.digitize(gvz_bar, qv), -1).astype(np.int64)


def nfp_dates_v2(y0=2009, y1=2026):
    out = []
    for yy in range(y0, y1 + 1):
        for mth in range(1, 13):
            d12 = pd.Timestamp(year=yy, month=mth, day=12)
            sat = d12 + pd.Timedelta(days=(5 - d12.weekday()) % 7)
            rel = sat + pd.Timedelta(days=20)
            if rel.month == 1 and rel.day == 1:
                rel += pd.Timedelta(days=7)
            if rel.month == 7 and rel.day == 4:
                rel -= pd.Timedelta(days=1)
            out.append(rel)
    return pd.DatetimeIndex(out)


cpi = pd.DatetimeIndex(pd.read_csv(os.path.join(MAC, "CPI_dates.csv"))["date"].map(pd.Timestamp))
fom = pd.read_csv(os.path.join(MAC, "FOMC_dates.csv"))
fom = pd.DatetimeIndex(fom.loc[fom["scheduled"] == 1, "date"].map(pd.Timestamp))
nfp = nfp_dates_v2()
et = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
et_day = pd.DatetimeIndex(et.date)
et_min = np.asarray(et.hour * 60 + et.minute, dtype=np.int64)
d830 = pd.DatetimeIndex(sorted(set(nfp.normalize()) | set(cpi.normalize())))
is830 = np.isin(et_day.values.astype("datetime64[D]"), d830.values.astype("datetime64[D]"))
isfom = np.isin(et_day.values.astype("datetime64[D]"), fom.normalize().values.astype("datetime64[D]"))
zC = np.zeros(len(r), np.int64)
zC[is830 & (et_min >= 480) & (et_min < 510)] = 1
zC[is830 & (et_min >= 510) & (et_min < 750)] = 2
zC[isfom & (et_min >= 840) & (et_min < 1080)] = 3

csum = np.concatenate([[0.0], np.cumsum(r)])
K, H = 3, 1
cv = np.concatenate([[0], np.cumsum(valid.astype(np.int64))])
tall = np.arange(K - 1, len(valid) - H, dtype=np.int64)
ok = (cv[tall + H + 1] - cv[tall - K + 1]) == (H + K)
tall = tall[ok]
yr0 = csum[tall + H + 1] - csum[tall + 1]
tall = tall[yr0 != 0.0]
yr_all = csum[tall + H + 1] - csum[tall + 1]
x0_all = bin3[tall] + 3 * bin3[tall - 1] + 9 * bin3[tall - 2]
day_all = ts[tall] // 86400
mon_all = ts[tall].astype("datetime64[s]").astype("datetime64[M]").astype(np.int64)

ARMS = [("Z_S 他資産(US500)", zS, 4), ("Z_V ボラ(GVZ)", zV, 3), ("Z_C 暦", zC, 4),
        ("Z_ALL 3 族", None, 48), ("Z のみ(自己なし)", None, 48)]
WIN = {"in": IS, "out": OS, "recent": RE}
wmask_idx = {w: np.where(m[tall])[0] for w, m in WIN.items()}


def arm_states(name, zarr, L, idx):
    bi = tall[idx]
    if name.startswith("Z_ALL") or name.startswith("Z のみ"):
        za = np.maximum(zS[bi], 0) * 12 + np.maximum(zV[bi], 0) * 4 + zC[bi]
        keep = (zV[bi] >= 0) & (zS[bi] >= 0)
        if name.startswith("Z_ALL"):
            return x0_all[idx], x0_all[idx] + 27 * za, 27, 27 * 48, keep
        return np.zeros(len(idx), np.int64), za, 1, 48, keep
    zz = zarr[bi]
    keep = zz >= 0
    return x0_all[idx], x0_all[idx] + 27 * np.maximum(zz, 0), 27, 27 * L, keep


P("## 0. 再現の確認（c79 §2/§4 の数字を別実装で再計算できているか）")
P("")
P(f"- 母数 {len(tall)}・在 {len(wmask_idx['in'])}・外 {len(wmask_idx['out'])}"
  f"・門 c = 在 {cost_bp['in']:.3f} / 外 {cost_bp['out']:.3f} / 近年 {cost_bp['recent']:.3f} bp")


# ============================================================ c79 の判定を関数化
def run_criteria(yr_use, arms=ARMS, min_cnt=200, thetas=(2.0, 3.0, 4.0), verbose=True):
    """c79 §2 の per-bar ΔG と §4 の per-bet 腕を、与えた yr（注入後でも）で再計算。"""
    rows = []
    for (name, zarr, L) in arms:
        i_in = wmask_idx["in"]
        x0i, x1i, S0, S1, kin = arm_states(name, zarr, L, i_in)
        x0i, x1i = x0i[kin], x1i[kin]
        yri = yr_use[i_in][kin]
        dayi = day_all[i_in][kin]
        sg0 = np.sign(np.bincount(x0i, weights=yri, minlength=S0))
        sg1 = np.sign(np.bincount(x1i, weights=yri, minlength=S1))
        mu, se_s, tv, n_x = state_stats(x1i, yri * 1e4, dayi, S1, min_cnt)
        idx = wmask_idx["out"]
        x0o, x1o, _, _, ko = arm_states(name, zarr, L, idx)
        x0o, x1o = x0o[ko], x1o[ko]
        yro = yr_use[idx][ko]
        dayo = day_all[idx][ko]
        g0 = yro * sg0[x0o] * 1e4 if S0 > 1 else np.zeros(len(yro))
        g1 = yro * sg1[x1o] * 1e4
        d = g1 - g0
        se_d = clus_se(d, dayo)
        legs = []
        for th in thetas:
            sel = np.abs(tv) >= th
            pick = sel[x1o]
            f = float(pick.mean())
            if pick.sum() < 200:
                legs.append((th, int(sel.sum()), f, None))
                continue
            v = yro[pick] * np.sign(mu[x1o[pick]]) * 1e4
            se = clus_se(v, dayo[pick])
            legs.append((th, int(sel.sum()), f, (float(v.mean()), se,
                                                 float(v.mean() + 1.96 * se), float(v.mean() - 1.96 * se))))
        rows.append(dict(name=name, S1=S1, n_out=len(yro), perbar=(float(d.mean()), se_d,
                                                                   float(d.mean() + 1.96 * se_d)),
                         legs=legs, n_x=n_x, tv=tv, mu=mu, x1o=x1o, dayo=dayo, yro=yro))
    return rows


base = run_criteria(yr_all)
P("")
P("| 腕 | S1 | 外 n | ΔG | se | 95% 上限 | c79 の値（上限） | 一致 |")
P("|---|---|---|---|---|---|---|---|")
C79_REF = {"Z_S 他資産(US500)": +0.0080, "Z_V ボラ(GVZ)": +0.0247, "Z_C 暦": +0.0115,
           "Z_ALL 3 族": +0.0210, "Z のみ(自己なし)": +0.0272}
for R in base:
    hi = R["perbar"][2]
    ref = C79_REF[R["name"]]
    P(f"| {R['name']} | {R['S1']} | {R['n_out']} | {R['perbar'][0]:+.4f} | {R['perbar'][1]:.4f} | "
      f"{hi:+.4f} | {ref:+.4f} | {'OK' if abs(hi-ref) < 5e-4 else '★差あり'} |")
P("")
P("| 腕 | θ | 選択状態数 | 外 f | per-bet G | se | 95% 上限 | 上限÷c |")
P("|---|---|---|---|---|---|---|---|")
for R in base:
    for (th, ns, f, st) in R["legs"]:
        if st is None:
            P(f"| {R['name']} | {th:.0f} | {ns} | {100*f:.2f}% | n<200 | | | |")
        else:
            P(f"| {R['name']} | {th:.0f} | {ns} | {100*f:.2f}% | {st[0]:+.4f} | {st[1]:.4f} | "
              f"{st[2]:+.4f} | {st[2]/cost_bp['out']:.3f} |")
P("")

# ============================================================ §1 希釈のフロンティア（算術）
P("## 1. 足1（per-bar 上限）が許す「濃い優位」の大きさ — 希釈のフロンティア")
P("")
P("per-bar 上限 U は f·δ ≤ U しか言わない。f の割合にしか乗らない優位は δ ≤ U/f まで許される。")
P("")
P("| 腕 | U = 95% 上限 [bp] | U/c | f=50% | f=10% | f=3% | f=1% | f=0.3% | **δ=c が排除される最小 f** |")
P("|---|---|---|---|---|---|---|---|---|")
for R in base:
    U = R["perbar"][2]
    cc = cost_bp["out"]
    cells = " | ".join(f"{U/f/cc:.2f}·c" for f in [0.5, 0.1, 0.03, 0.01, 0.003])
    P(f"| {R['name']} | {U:+.4f} | {U/cc:.3f} | {cells} | **f > {100*U/cc:.1f}%** |")
P("")
P("→ Δ_equiv = 0.10 bp を基準にすると、同値性が排除できるのは "
  f"**f > {100*DELTA_EQUIV/cost_bp['out']:.1f}% の優位だけ**（0.10/0.806）。"
  "c79 事実2 の「門の 1.0〜3.4%」は **per-bar の 1.0〜3.4%** であって、"
  "「どんな優位も門の 3.4% 以下」ではない。")
P("")

# ============================================================ §2 選択可能性の監査（P1・P4）
P("## 2. 足2（per-bet）の構造的な盲点 — 在 cnt < 200 の状態は θ をいくら下げても選べない")
P("")
P("| 腕 | S1 | 在に出現した状態 | cnt<200 の状態 | **外の本のうち cnt<200 状態にある割合** | cnt≥200 かつ 在\\|t\\|<2 の本の割合 | θ=2 で選ばれる本の割合 |")
P("|---|---|---|---|---|---|---|")
blind_report = {}
for R in base:
    n_x, tv, x1o = R["n_x"], R["tv"], R["x1o"]
    occ = int((n_x > 0).sum())
    small = int(((n_x > 0) & (n_x < 200)).sum())
    is_small = (n_x < 200)
    f_blind = float(is_small[x1o].mean())
    f_lowt = float(((n_x >= 200) & (np.abs(tv) < 2.0))[x1o].mean())
    f_sel = float((np.abs(tv) >= 2.0)[x1o].mean())
    blind_report[R["name"]] = (f_blind, f_lowt, f_sel)
    P(f"| {R['name']} | {R['S1']} | {occ} | {small} | **{100*f_blind:.2f}%** | {100*f_lowt:.2f}% | {100*f_sel:.2f}% |")
P("")
fb = blind_report["Z_ALL 3 族"][0]
P(f"- **P1 の判定**: Z_ALL の 外 の本のうち 在 cnt<200 の状態にあるのは **{100*fb:.2f}%** "
  f"→ 予測（≥10%）は {'**的中**' if fb >= 0.10 else '外れ'}。")
P("")

P("### P4: Z_C θ=2 腕（c79 の族内 max\\|t\\| = 4.71）は**暦を使っていない**")
P("")
P("| 腕 | θ | 張った本 | うち zC=0（暦ラベル無し） | うち zS=0（US500 stale） | 解釈 |")
P("|---|---|---|---|---|---|")
for (name, zarr, L) in ARMS:
    R = [x for x in base if x["name"] == name][0]
    idx = wmask_idx["out"]
    _, x1o_, _, _, ko = arm_states(name, zarr, L, idx)
    bi = tall[idx][ko]
    pick = (np.abs(R["tv"]) >= 2.0)[R["x1o"]]
    if pick.sum() < 200:
        P(f"| {name} | 2 | {int(pick.sum())} | — | — | n<200 |")
        continue
    sh_zc0 = float(np.mean(zC[bi][pick] == 0))
    sh_zs0 = float(np.mean(zS[bi][pick] == 0))
    P(f"| {name} | 2 | {int(pick.sum())} | **{100*sh_zc0:.2f}%** | {100*sh_zs0:.2f}% | "
      f"{'非自己ラベルは実質未使用' if sh_zc0 > 0.9 else '非自己ラベルが効いている'} |")
P("")

# 自己のみ per-bet のベンチマーク（同じ選択手続きを x0 だけに当てる）
i_in = wmask_idx["in"]
x0i = x0_all[i_in]
mu0, se0, tv0, n0 = state_stats(x0i, yr_all[i_in] * 1e4, day_all[i_in], 27, 200)
idx = wmask_idx["out"]
x0o = x0_all[idx]
pick0 = (np.abs(tv0) >= 2.0)[x0o]
v0 = yr_all[idx][pick0] * np.sign(mu0[x0o[pick0]]) * 1e4
se_v0 = clus_se(v0, day_all[idx][pick0])
P(f"- **自己のみ（X0 の 27 状態・同じ θ=2 手続き）の per-bet ベンチマーク**: "
  f"f {100*pick0.mean():.2f}%・外 per-bet G {v0.mean():+.4f} ± {se_v0:.4f} bp"
  f"（95% 上限 {v0.mean()+1.96*se_v0:+.4f} = 門の {(v0.mean()+1.96*se_v0)/cost_bp['out']:.3f}）")
P("  → c79 §4 の「非自己の腕」の per-bet はこの自己のみの数字と同じ土俵にある。"
  "非自己の**増分**を per-bet で測った腕は c79 には 1 本も無い（対標本の差を取っていない）。")
P("")

# ============================================================ §3 se の頑健性（P5）
P("## 3. 足1 の se を替える（週/月クラスタ・日ブロック bootstrap）— 私の攻撃が負ける見込みの脚")
P("")
P("| 腕 | ΔG | se 日 | se 週 | se 月 | bootstrap se | 95% 上限（最大） | Δ_equiv 超え |")
P("|---|---|---|---|---|---|---|---|")
for (name, zarr, L) in ARMS:
    R = [x for x in base if x["name"] == name][0]
    i_in = wmask_idx["in"]
    x0i, x1i, S0, S1, kin = arm_states(name, zarr, L, i_in)
    x0i, x1i = x0i[kin], x1i[kin]
    yri = yr_all[i_in][kin]
    sg0 = np.sign(np.bincount(x0i, weights=yri, minlength=S0))
    sg1 = np.sign(np.bincount(x1i, weights=yri, minlength=S1))
    idx = wmask_idx["out"]
    x0o, x1o, _, _, ko = arm_states(name, zarr, L, idx)
    x0o, x1o = x0o[ko], x1o[ko]
    yro = yr_all[idx][ko]
    dayo, mono = day_all[idx][ko], mon_all[idx][ko]
    g0 = yro * sg0[x0o] * 1e4 if S0 > 1 else np.zeros(len(yro))
    d = yro * sg1[x1o] * 1e4 - g0
    se_d = clus_se(d, dayo)
    se_w = clus_se(d, dayo // 7)
    se_m = clus_se(d, mono)
    ud, di = np.unique(dayo, return_inverse=True)
    Sd = np.bincount(di, weights=d, minlength=len(ud))
    Nd = np.bincount(di, minlength=len(ud)).astype(np.float64)
    NB = 2000
    draw = np.random.randint(0, len(ud), size=(NB, len(ud)))
    bs = Sd[draw].sum(1) / Nd[draw].sum(1)
    se_b = float(bs.std(ddof=1))
    hi_max = d.mean() + 1.96 * max(se_d, se_w, se_m, se_b)
    P(f"| {name} | {d.mean():+.4f} | {se_d:.4f} | {se_w:.4f} | {se_m:.4f} | {se_b:.4f} | "
      f"{hi_max:+.4f} | {'★YES' if hi_max > DELTA_EQUIV else 'no'} |")
P("")

# ============================================================ §4 ★注入（P2・P3）
P("## 4. ★決着: 盲点に優位を注入して c79 の判定をそのまま回す")
P("")
P("設計: 搬送腕 = Z_ALL（S1=1296・c79 が「f 0.27% まで閉じた」と書いた腕）。"
  "状態ごとに固定した符号 s_x（seed 7901）で、次足リターンに δ を足す。"
  "在/外の両方に同じ注入（＝本当に存在する優位）。注入後に **符号表・t・選択・評価のすべてを再計算**。")
P("")

# Z_ALL の全 tall 本について x1 と keep
idx_all = np.arange(len(tall))
_, x1_full, _, S1_full, keep_full = arm_states("Z_ALL 3 族", None, 48, idx_all)
in_mask_all = np.zeros(len(tall), bool)
in_mask_all[wmask_idx["in"]] = True
out_mask_all = np.zeros(len(tall), bool)
out_mask_all[wmask_idx["out"]] = True
n_is_state = np.bincount(x1_full[keep_full & in_mask_all], minlength=S1_full)
n_os_state = np.bincount(x1_full[keep_full & out_mask_all], minlength=S1_full)
n_out_tot = int(n_os_state.sum())


def pick_states(lo, hi, f_target):
    """在 cnt ∈ [lo,hi) の状態を 外 本数の多い順に f_target まで集める。"""
    cand = np.where((n_is_state >= lo) & (n_is_state < hi) & (n_os_state > 0))[0]
    order = cand[np.argsort(-n_os_state[cand])]
    tgt = f_target * n_out_tot
    acc, sel = 0, []
    for s in order:
        if acc >= tgt:
            break
        sel.append(int(s))
        acc += int(n_os_state[s])
    return np.array(sel, np.int64), acc / n_out_tot


SCEN = [("盲点(在 cnt 40-199)", 40, 200, 0.01, 2.0),
        ("盲点(在 cnt 40-199)", 40, 200, 0.03, 2.0),
        ("盲点(在 cnt 40-199)", 40, 200, 0.01, 4.0),
        ("対照: 可視(在 cnt ≥ 200)", 200, 10 ** 9, 0.01, 2.0)]

P("| シナリオ | 注入 δ | 状態数 | 外 注入本 | 外 f | 注入の正味経済（δ−c）×本 | 全腕 per-bar 上限 < Δ_equiv | per-bet 最大 上限÷c | **c79 の判定** | 掴んだ腕 |")
P("|---|---|---|---|---|---|---|---|---|---|")
scen_rows = []
for (lab, lo, hi, ftgt, dmult) in SCEN:
    sel, fact = pick_states(lo, hi, ftgt)
    delta = dmult * cost_bp["out"] / 1e4
    sgn = np.where(np.random.rand(S1_full) < 0.5, -1.0, 1.0)
    inj = np.zeros(len(tall))
    m_inj = keep_full & np.isin(x1_full, sel)
    inj[m_inj] = sgn[x1_full[m_inj]] * delta
    yr_inj = yr_all + inj
    rows = run_criteria(yr_inj)
    hi_all = max(R["perbar"][2] for R in rows)
    closed_bar = all(R["perbar"][2] < DELTA_EQUIV for R in rows)
    ratios, caught, econ_pass = [], [], False
    for R in rows:
        for (th, ns, f, st) in R["legs"]:
            if st is None:
                continue
            ratios.append(st[2] / cost_bp["out"])
            if st[3] > cost_bp["out"]:
                econ_pass = True
                caught.append(f"{R['name']} θ{th:.0f}（下限>c）")
            elif st[0] / st[1] >= 3.0 and f >= 0.001:
                caught.append(f"{R['name']} θ{th:.0f}（t {st[0]/st[1]:+.1f}）")
    n_inj_out = int(n_os_state[sel].sum())
    net_bp = (dmult - 1.0) * cost_bp["out"]
    verdict = "閉（＝見逃し）" if (closed_bar and not econ_pass) else "★掴んだ"
    scen_rows.append((lab, dmult, len(sel), n_inj_out, fact, closed_bar, max(ratios), econ_pass, caught, hi_all))
    P(f"| {lab} | {dmult:.0f}·c = {dmult*cost_bp['out']:.3f} bp | {len(sel)} | {n_inj_out} | {100*fact:.2f}% | "
      f"{net_bp:+.3f} bp × {n_inj_out} 本 = {net_bp*n_inj_out:+.0f} bp | "
      f"{'YES（最大 ' + f'{hi_all:+.4f}' + '）' if closed_bar else 'NO'} | {max(ratios):.3f} | "
      f"**{verdict}** | {('・'.join(caught[:3]) if caught else 'なし')} |")
P("")

# ============================================================ §5 盲点を実データで覗く（P6）
P("## 5. 盲点を**実データ**で覗く — cnt 門を 200 → 30 に下げ、正しい多重検定で評価")
P("")
P("| 腕 | min_cnt | θ | 選択状態数 | 外 f | per-bet G | se | t | 95% 下限 | 下限 > c |")
P("|---|---|---|---|---|---|---|---|---|---|")
ntest = 0
tmax = 0.0
best = None
for mc in [30, 50, 100]:
    rows = run_criteria(yr_all, min_cnt=mc, thetas=(2.0, 3.0, 4.0))
    for R in rows:
        for (th, ns, f, st) in R["legs"]:
            if st is None:
                continue
            ntest += 1
            if abs(st[0] / st[1]) > tmax:
                tmax = abs(st[0] / st[1])
                best = (R["name"], mc, th, f, st)
            if mc == 30:
                P(f"| {R['name']} | {mc} | {th:.0f} | {ns} | {100*f:.2f}% | {st[0]:+.4f} | {st[1]:.4f} | "
                  f"{st[0]/st[1]:+.2f} | {st[3]:+.4f} | {'★YES' if st[3] > cost_bp['out'] else 'no'} |")
P("")
from math import erf, sqrt


def norm_ppf(p):
    lo, hi_ = -10.0, 10.0
    for _ in range(200):
        mid = 0.5 * (lo + hi_)
        if 0.5 * (1 + erf(mid / sqrt(2.0))) < p:
            lo = mid
        else:
            hi_ = mid
    return 0.5 * (lo + hi_)


P(f"- 検定本数 {ntest}・族内 max|t| = {tmax:.2f}（{best[0]} min_cnt {best[1]} θ{best[2]:.0f} f {100*best[3]:.2f}%）")
P(f"- **P6 の判定**: 95% 下限 > c の腕 = "
  f"{'あり' if best and best[4][3] > cost_bp['out'] else 'なし'} → 予測は "
  f"{'**的中**' if not (best and best[4][3] > cost_bp['out']) else '外れ'}")
P("")

# ============================================================ §6 Bonferroni 臨界値の誤り
P("## 6. 付随して見つけた道具のバグ — c79 l.445 の Bonferroni 臨界値の近似式")
P("")
P("c79 は `2.0 + 0.5·ln(m)` を「Bonferroni 両側 5% 臨界」として印字している（m=15 → 3.35）。"
  "正しくは Φ⁻¹(1 − 0.025/m)。")
P("")
P("| 検定数 m | c79 の式 2.0+0.5·ln m | 正しい Φ⁻¹(1−0.025/m) | 差 | 向き |")
P("|---|---|---|---|---|")
for m in [3, 5, 15, 30, 50, 100, 1000]:
    approx = 2.0 + 0.5 * np.log(m)
    true = norm_ppf(1 - 0.025 / m)
    P(f"| {m} | {approx:.3f} | {true:.3f} | {approx-true:+.3f} | "
      f"{'過度に保守的（帰無を採択しやすい）' if approx > true else '緩すぎる'} |")
P("")
P("→ m = 15 で +0.42 の上振れ。**過度に保守的 = 「優位なし」と言いやすくなる方向の誤り**で、"
  "null を量産するレーンでは系統誤差になる。c79 の結論自体は max|t| 4.71 > 2.935 なので変わらない"
  "（＝有意性の宣言はむしろ**正しい方向に**変わる）。")
P("")

P(f"所要 {time.time()-t0:.1f} s")
with open(os.path.join(OUT, "refute_c79_closure_blindspot.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_c79_closure_blindspot.md")
