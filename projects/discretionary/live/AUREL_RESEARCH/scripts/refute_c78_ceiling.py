"""
refute_c78 — 反証レーン 2026-12-02（c78「M5 自己パターン→方向 の情報量の天井」を壊しに行く）

対象（c78 の主張のうち、昇格候補でなく **positive な主張**を狙う）:
  C1「方向情報は実在し外でも再現する（真 OOS G +0.0371 bp・t +3.56・先読みゼロ）」
  C2「非線形の利得もゼロ＝丸ごと lag-1 平均回帰」「2 つの独立な経路が同じ結論を支える」(§4)
  C3「人工物でない（再開後 30 本を落として 1.10×）」(§1 事実 4)
  C4「真の OOS = model-free な上限（先読みゼロ）」(主統計 3)
  C5「天井 0.04 bp ≈ スプレッドの 4.6%」＝ 族の閉鎖の根拠（null 側・壊れても結論は強まる向き）

★攻撃の設計方針: null（族の閉鎖）を壊すのは R9（細かい分割での濃縮）だけ。
  R1-R6 は「c78 が **残した positive** は本当に price process の予測可能性か」を壊す。
  これは null を**強める**方向の破壊だが、c78 §4/§9/§5（maker の抜け道）と
  backlog の【確定・記述】行、方法論候補 176/178 の根拠を直接書き換える。

★走る前の予測（憲章 5 条・的中率を findings に記録する）:
  P-R1（因果母数）: c78 は t+1 の **非 flat（= 未来）** を母数条件にしている。flat を
      0 として戻すと G は valid 率ぶん希釈され **0.023〜0.027 bp**（×0.62〜0.73）、
      t は 2.5 以上を保つ。→「天井」の数字は 1.4 倍ほど甘い。確信度 高。
  P-R2（執行タイミング）: 足 t の close 印字では約定できない。entry=open[t+1]・
      exit=open[t+2] に 1 tick ずらすと **G は半分以下（|t| < 2）**。確信度 中。
      ★これが通れば C1 は「印字の性質」になり、maker の抜け道（§5）も閉じる。
  P-R3（印字ノイズ分解）: 信号・結果を (H+L)/2 に替えると lag-1 反転は **50% 以上縮む**。
      ρ1 = −0.0167 から含意される印字ノイズ σ_ε ≈ 0.13·σ_r は **スプレッド未満**。確信度 中。
  P-R4（独立 2 経路）: 27 状態表と「−sign(r_t)」の pnl 相関 **ρ ≥ 0.90**・質量一致 ≥ 0.90。
      → §4 の「2 つの独立な経路」は **1 つの経路**。確信度 高。
  P-R6（se の較正）: 符号表をランダム化（±1 を 27 個）した帰無の sd は日クラスタ se
      0.0104 bp より **大きい**（符号パターンの選択自由度が入るため）→ z < 3.56。確信度 中。

安全: 読取り専用・既存 npz のみ（M5 scan なし）・発注なし・本番ファイル非編集。
      書込は AUREL_RESEARCH/data, AUREL_RESEARCH/findings のみ。
"""
import os, time
import numpy as np

t0 = time.time()
np.random.seed(7802)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
LN2 = np.log(2.0)
COST_USD = 0.16
LINES = []


def P(s=""):
    print(s)
    LINES.append(s)


# ------------------------------------------------------------------ load
zc = np.load(os.path.join(OUT, "macro", "XAU_m5_close.npz"))
ts = zc["ts"].astype(np.int64)
close = zc["close"].astype(np.float64)
zo = np.load(os.path.join(OUT, "macro", "XAU_m5_ohlc.npz"))
assert np.array_equal(zo["ts"].astype(np.int64), ts), "ohlc/close の格子が不一致"
op = zo["open"].astype(np.float64)
hi = zo["high"].astype(np.float64)
lo = zo["low"].astype(np.float64)

n_all = len(ts)
lc = np.log(close)
r = np.zeros(n_all)
r[1:] = np.diff(lc)
contig = np.zeros(n_all, bool)
contig[1:] = (np.diff(ts) == 300)
valid = contig & (r != 0.0)          # ← c78 の母数（t+1 側にも課されるので未来条件）

year = (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
IS = (year >= 2010) & (year <= 2020)
OS = (year >= 2021)
RE = (year >= 2024)


def causal_scale(rr, vv, halflife=288.0):
    a = 1.0 - np.exp(-LN2 / halflife)
    absr = np.abs(rr)
    s = np.empty(len(rr))
    cur = np.nan
    for i in range(len(rr)):
        s[i] = cur
        if vv[i]:
            cur = absr[i] if not np.isfinite(cur) else cur + a * (absr[i] - cur)
    return s


scale = causal_scale(r, valid)
zr = np.where(valid & np.isfinite(scale) & (scale > 0), r / np.where(scale > 0, scale, 1.0), np.nan)
valid = valid & np.isfinite(zr)
CUT = np.quantile(zr[valid & IS], [1 / 3, 2 / 3])
b3 = np.full(n_all, -1, np.int64)
b3[valid] = np.digitize(zr[valid], CUT)
csum = np.concatenate([[0.0], np.cumsum(r)])
cv = np.concatenate([[0], np.cumsum(valid.astype(np.int64))])
med_out = float(np.median(close[valid & OS]))
cost_out = COST_USD / med_out * 1e4
cost_re = COST_USD / float(np.median(close[valid & RE])) * 1e4

P("# refute_c78 — 情報量の天井の positive 側を壊す（反証レーン 2026-12-02）")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 7802  既存 npz のみ")
P(f"- 母数（c78 同一）valid {int(valid.sum())} / {n_all}・切り口 {CUT[0]:+.4f}/{CUT[1]:+.4f}")
P(f"- コスト門 外 c = {cost_out:.3f} bp（中央値価格 {med_out:.1f} USD）／近年 {cost_re:.3f} bp")
P("")


def cluster(pnl, day):
    if len(pnl) == 0:
        return 0.0, np.nan
    ud, dc = np.unique(day, return_inverse=True)
    ds = np.bincount(dc, weights=pnl - pnl.mean(), minlength=len(ud))
    return float(pnl.mean()), float(np.sqrt((ds ** 2).sum()) / len(pnl))


def samples(k, h, mask, vv=None, cvv=None):
    """c78 と同一の母数（未来側 valid も要求）。"""
    vv = valid if vv is None else vv
    cvv = cv if cvv is None else cvv
    t = np.arange(k - 1, n_all - h, dtype=np.int64)
    ok = (cvv[t + h + 1] - cvv[t - k + 1]) == (k + h)
    t = t[ok & mask[t]]
    xi = np.zeros(len(t), np.int64)
    for j in range(k):
        xi += b3[t - j] * (3 ** j)
    yr = csum[t + h + 1] - csum[t + 1]
    keep = yr != 0.0
    return t[keep], xi[keep], yr[keep]


# ------------------------------------------------------------------ baseline reproduction
P("## 0. 再現（私の実装が c78 と一致するかの確認）")
ti, xii, yri = samples(3, 1, IS)
ssum_i = np.bincount(xii, weights=yri, minlength=27)
scnt_i = np.bincount(xii, minlength=27).astype(float)
sign_map = np.sign(ssum_i)
to, xio, yro = samples(3, 1, OS)
pnl0 = yro * sign_map[xio] * 1e4
g0, se0 = cluster(pnl0, ts[to] // 86400)
P(f"- 在 n {len(yri)} / 外 n {len(yro)}  真 OOS G {g0:+.4f} bp (se {se0:.4f}・t {g0/se0:+.2f})")
P(f"  → c78 の +0.0371 / se 0.0104 / t +3.56 と一致 = {'YES' if abs(g0-0.0371)<2e-3 else 'NO'}")
occ = np.bincount(xio, minlength=27) / len(xio)
occ_i = scnt_i / scnt_i.sum()
P(f"- c78 自己申告の弱点 (iii) 外の bin 占有: 在の最大/最小 {occ_i.max()*100:.2f}/{occ_i.min()*100:.2f}% → "
  f"外 {occ.max()*100:.2f}/{occ.min()*100:.2f}%（χ² 的な偏りは小・在の切り口は外でも概ね機能）")
P("")

# ------------------------------------------------------------------ R1 causal universe
P("## R1. ★先読み: c78 の母数は **t+1 が非 flat（未来）** を条件にしている")
P("")
P("c78 の母数 = `valid = (ts 差 300) ∧ (r≠0)` を **t−2..t+1 の全部**に課す（chain_ok）。")
P("t 時点で既知なのは t−2..t までで、**r[t+1]≠0（次足が flat でない）は未来の情報**。")
P("flat は 32.6% あり、しかも直前の |r| と相関する（ボラ条件づけ）→ 実運用では")
P("「次足が動く足だけ張る」ことはできない。因果母数で測り直す。")
P("")
nxt300 = np.zeros(n_all, bool)
nxt300[:-1] = (np.diff(ts) == 300)        # ts[t+1]-ts[t]==300（暦から既知とみなす）
past_ok = np.zeros(n_all, bool)
pv = cv
tt = np.arange(2, n_all - 1, dtype=np.int64)
ok_past = (pv[tt + 1] - pv[tt - 2]) == 3   # valid[t-2..t]（全部過去）
rows_r1 = []
for wn, wm in [("外 2021-26H1", OS), ("近年 2024-26H1", RE)]:
    t1 = tt[ok_past & nxt300[tt] & wm[tt]]
    xi1 = b3[t1] + b3[t1 - 1] * 3 + b3[t1 - 2] * 9
    y1 = r[t1 + 1]                        # flat(0) も残す・将来条件を課さない
    pnl1 = y1 * sign_map[xi1] * 1e4
    g1, se1 = cluster(pnl1, ts[t1] // 86400)
    share = float(np.mean(y1 != 0.0))
    rows_r1.append((wn, len(y1), g1, se1, share))
    P(f"- {wn}: 因果母数 n {len(y1)}（うち次足が非 flat {100*share:.2f}%）"
      f"  G {g1:+.4f} bp (se {se1:.4f}・t {g1/se1:+.2f})")
P("")
P(f"- c78 の外 G {g0:+.4f} → 因果母数 {rows_r1[0][2]:+.4f} bp = **×{rows_r1[0][2]/g0:.2f}**"
  f"（希釈率の予測 {rows_r1[0][4]:.3f} と比較）")
P(f"- 「天井」として報告すべき数字は 95% 上限 {rows_r1[0][2]+1.96*rows_r1[0][3]:+.4f} bp = 門の "
  f"{100*(rows_r1[0][2]+1.96*rows_r1[0][3])/cost_out:.1f}%（c78 の報告 7.1%）")
P("")

# ------------------------------------------------------------------ R2 executable timing
P("## R2. ★★執行タイミング: 足 t の close 印字では約定できない（1 tick ずらす）")
P("")
P("c78 の結果は「t の close を見て t の close で入り t+1 の close で出る」という")
P("**同時刻約定**を仮定している。taker は t の close 印字を見た後にしか発注できないので")
P("実際の建玉は **t+1 の open 近傍**。entry=open[t+1]・exit=open[t+2] に替える（グロス・コスト無視）。")
P("")
lo_op = np.log(op)
nxt2 = np.zeros(n_all, bool)
nxt2[:-2] = (np.diff(ts)[:-1] == 300) & (np.diff(ts)[1:] == 300)
P("| 版 | 信号 | entry→exit | 外 n | G [bp] | se | t | c 比 |")
P("|---|---|---|---|---|---|---|---|")
# (a) 公表ルールをそのまま 1 tick 遅れで執行
t2 = tt[ok_past & nxt2[tt] & OS[tt]]
xi2 = b3[t2] + b3[t2 - 1] * 3 + b3[t2 - 2] * 9
y2 = lo_op[t2 + 2] - lo_op[t2 + 1]
pnl2 = y2 * sign_map[xi2] * 1e4
g2, se2 = cluster(pnl2, ts[t2] // 86400)
P(f"| (a) 公表符号表 | close z (t) | open[t+1]→open[t+2] | {len(y2)} | {g2:+.4f} | {se2:.4f} | "
  f"{g2/se2:+.2f} | {g2/cost_out:.3f} |")
# (b) 同じ執行タイミングで符号表を在で再推定（執行可能な世界での天井）
t2i = tt[ok_past & nxt2[tt] & IS[tt]]
xi2i = b3[t2i] + b3[t2i - 1] * 3 + b3[t2i - 2] * 9
y2i = lo_op[t2i + 2] - lo_op[t2i + 1]
sgn2 = np.sign(np.bincount(xi2i, weights=y2i, minlength=27))
pnl2b = y2 * sgn2[xi2] * 1e4
g2b, se2b = cluster(pnl2b, ts[t2] // 86400)
P(f"| (b) 符号表も再推定 | close z (t) | open[t+1]→open[t+2] | {len(y2)} | {g2b:+.4f} | {se2b:.4f} | "
  f"{g2b/se2b:+.2f} | {g2b/cost_out:.3f} |")
# (c) 対照: 同一母数で c78 の同時刻約定（母数差ではなくタイミング差だと示す）
y2c = csum[t2 + 2] - csum[t2 + 1]
pnl2c = y2c * sign_map[xi2] * 1e4
g2c, se2c = cluster(pnl2c, ts[t2] // 86400)
P(f"| (c) 対照 同時刻約定 | close z (t) | close[t]→close[t+1] | {len(y2c)} | {g2c:+.4f} | {se2c:.4f} | "
  f"{g2c/se2c:+.2f} | {g2c/cost_out:.3f} |")
P("")
P(f"- タイミング効果: (c) 同時刻 {g2c:+.4f} → (a) 1 tick 遅れ {g2:+.4f} bp = "
  f"**×{g2/g2c if g2c != 0 else float('nan'):.2f}**（同一母数 n {len(y2)} で比較）")
P(f"- 執行可能な世界で符号表を最適化し直しても {g2b:+.4f} bp（t {g2b/se2b:+.2f}）= 門の "
  f"{100*g2b/cost_out:.1f}%")
P("")

# ------------------------------------------------------------------ R3 print-noise decomposition
P("## R3. ★印字ノイズ分解: close 印字の反転か、価格過程の反転か")
P("")
mid = 0.5 * (hi + lo)
typ = (hi + lo + close) / 3.0
series = {"close": close, "(H+L)/2": mid, "(H+L+C)/3": typ, "open": op}
P("### (i) 系列別 lag-1 自己相関（在・同一 valid 連鎖上）")
P("")
P("| 価格系列 | 在 ρ(r_t, r_t+1) | 含意 σ_ε [bp] | σ_ε [USD@在中央値] | スプレッド比 |")
P("|---|---|---|---|---|")
med_in = float(np.median(close[valid & IS]))
rho_tbl = {}
for nm, px in series.items():
    lp = np.log(px)
    rr = np.zeros(n_all)
    rr[1:] = np.diff(lp)
    t_ = tt[ok_past & nxt300[tt] & IS[tt]]
    a_ = rr[t_]
    b_ = rr[t_ + 1]
    good = np.isfinite(a_) & np.isfinite(b_)
    rho = float(np.corrcoef(a_[good], b_[good])[0, 1])
    sd = float(np.std(np.concatenate([a_[good], b_[good]])))
    rho_tbl[nm] = rho
    sig_eps = np.sqrt(max(-rho, 0.0) * sd ** 2) * 1e4
    P(f"| {nm} | {rho:+.5f} | {sig_eps:.3f} | {sig_eps/1e4*med_in:.4f} | "
      f"{sig_eps/1e4*med_in/COST_USD:.2f}× |")
P("")
P("注: C_t = P_t + ε_t（独立印字ノイズ）なら cov(r_t,r_t+1) = −Var(ε)。")
P("    σ_ε がスプレッドと同桁なら、反転は**サブスプレッドの印字ジッタ**と区別できない。")
P("")
P("### (ii) 2×2: 信号の価格系列 × 結果の価格系列（符号表は各組で在から再推定）")
P("")
P("| 信号 | 結果 | 外 n | G [bp] | se | t | c 比 |")
P("|---|---|---|---|---|---|---|")


def z_of(px):
    lp = np.log(px)
    rr = np.zeros(n_all)
    rr[1:] = np.diff(lp)
    vv = contig & np.isfinite(rr) & (rr != 0.0)
    sc = causal_scale(rr, vv)
    zz = np.where(vv & np.isfinite(sc) & (sc > 0), rr / np.where(sc > 0, sc, 1.0), np.nan)
    vv = vv & np.isfinite(zz)
    cut = np.quantile(zz[vv & IS], [1 / 3, 2 / 3])
    bb = np.full(n_all, -1, np.int64)
    bb[vv] = np.digitize(zz[vv], cut)
    return rr, vv, bb


R3 = {}
for snm in ["close", "(H+L)/2"]:
    rr_s, vv_s, bb_s = z_of(series[snm])
    for onm in ["close", "(H+L)/2"]:
        lp = np.log(series[onm])
        rr_o = np.zeros(n_all)
        rr_o[1:] = np.diff(lp)
        cvs = np.concatenate([[0], np.cumsum(vv_s.astype(np.int64))])
        t_ = np.arange(2, n_all - 1, dtype=np.int64)
        okp = (cvs[t_ + 1] - cvs[t_ - 2]) == 3
        base = okp & nxt300[t_] & np.isfinite(rr_o[t_ + 1])
        ti_ = t_[base & IS[t_]]
        xi_ = bb_s[ti_] + bb_s[ti_ - 1] * 3 + bb_s[ti_ - 2] * 9
        sg = np.sign(np.bincount(xi_, weights=rr_o[ti_ + 1], minlength=27))
        to_ = t_[base & OS[t_]]
        xo_ = bb_s[to_] + bb_s[to_ - 1] * 3 + bb_s[to_ - 2] * 9
        pn = rr_o[to_ + 1] * sg[xo_] * 1e4
        g_, s_ = cluster(pn, ts[to_] // 86400)
        R3[(snm, onm)] = (g_, s_)
        P(f"| {snm} | {onm} | {len(pn)} | {g_:+.4f} | {s_:.4f} | {g_/s_:+.2f} | {g_/cost_out:.3f} |")
P("")
gcc = R3[("close", "close")][0]
gmm = R3[("(H+L)/2", "(H+L)/2")][0]
P(f"- (close,close) {gcc:+.4f} → (mid,mid) {gmm:+.4f} bp = **×{gmm/gcc if gcc else float('nan'):.2f}**")
P("")

# ------------------------------------------------------------------ R4 two routes = one route
P("## R4. §4「2 つの独立な経路」= 1 つの経路（27 状態表 ≡ 直前足の逆張り）")
P("")
rule_lag1 = -np.sign(r[to])
pnl_l1 = yro * rule_lag1 * 1e4
g_l1, se_l1 = cluster(pnl_l1, ts[to] // 86400)
agree = float(np.mean(sign_map[xio] == rule_lag1))
rho_pnl = float(np.corrcoef(pnl0, pnl_l1)[0, 1])
d = pnl0 - pnl_l1
gd, sed = cluster(d, ts[to] // 86400)
decisive = [x for x in range(27) if x % 3 != 1]   # 最新 bin が上/下（中位 bin は方向を含まない）
n_agree_states = int(sum(1 for x in decisive if sign_map[x] == np.sign(1.0 - (x % 3))))
P(f"- 27 状態表の pnl と「−sign(r_t)」の pnl: **ρ = {rho_pnl:+.4f}**・質量一致率 **{100*agree:.2f}%**")
P(f"- G: 27 状態 {g0:+.4f} vs lag-1 逆張り {g_l1:+.4f} bp・差 {gd:+.4f}（se {sed:.4f}・t {gd/sed:+.2f}）")
P(f"- 27 状態の符号表のうち、最新 bin の逆張りと一致 = **{n_agree_states}/{len(decisive)}**"
  f"（最新 bin が上下の状態のみ・中位 bin の 9 状態は方向を含まないので除外）")
P("")
P("→ c78 §4 は「27 状態の非母数表」と「線形 AR(1)」の一致（0.0003 bp 差）を")
P("  **2 つの独立な経路**と書いたが、両者は同じ建玉を張る同一戦略に近い。")
P("  一致は結論の**独立な支持ではなく恒等式に近い**（c76 の『建玉位相と 81% 共有』と同型）。")
P("")

# ------------------------------------------------------------------ R6 se calibration / placebo signal
P("## R6. ★符号表のランダム化（プラセボ）— t +3.56 は「符号パターンの選択」を較正しているか")
P("")
Sout = np.bincount(xio, weights=yro, minlength=27) / len(yro) * 1e4
sd_rand = float(np.sqrt((Sout ** 2).sum()))
P(f"- 解析的: 符号を iid ±1 でランダム化した G_oos の帰無 sd = sqrt(Σ_x (Σyr_x/n)²) = **{sd_rand:.4f} bp**")
P(f"  （c78 の日クラスタ se {se0:.4f} bp との比 {sd_rand/se0:.2f}×）")
P(f"- 観測 G {g0:+.4f} bp → **ランダム符号帰無に対する z = {g0/sd_rand:+.2f}**（c78 の t {g0/se0:+.2f}）")
nrep = 20000
rs = np.random.choice([-1.0, 1.0], size=(nrep, 27))
gs = rs @ Sout
P(f"- 数値確認 {nrep} 本: sd {gs.std(ddof=1):.4f}・P(G_rand ≥ 観測) = {float(np.mean(gs >= g0)):.4f}")
day_o = ts[to] // 86400
ud, dc = np.unique(day_o, return_inverse=True)
P("")
P("- 日クラスタ se のブロック長感度（自己相関がブロックを跨いでいないか）")
for blk in [1, 5, 20, 60]:
    key = dc // blk
    uk, kc = np.unique(key, return_inverse=True)
    ds = np.bincount(kc, weights=pnl0 - pnl0.mean(), minlength=len(uk))
    se_b = float(np.sqrt((ds ** 2).sum()) / len(pnl0))
    P(f"  - {blk:>2d} 日ブロック（{len(uk)} 個）: se {se_b:.4f}・t {g0/se_b:+.2f}")
P("")

# ------------------------------------------------------------------ R5 regime / recent
P("## R5. レジーム（補遺 D2 準拠・positive の主張を近年で測る）")
P("")
P("| 窓 | n | G [bp] | se | t | c [bp] | G/c | 95% 上限/c |")
P("|---|---|---|---|---|---|---|---|")
for wn, lo_y, hi_y in [("2021-2022", 2021, 2022), ("2023-2026H1", 2023, 2026),
                       ("2024-2026H1", 2024, 2026), ("2025-2026H1", 2025, 2026)]:
    m = (year >= lo_y) & (year <= hi_y)
    t_, x_, y_ = samples(3, 1, m)
    pn = y_ * sign_map[x_] * 1e4
    g_, s_ = cluster(pn, ts[t_] // 86400)
    cc = COST_USD / float(np.median(close[valid & m])) * 1e4
    P(f"| {wn} | {len(pn)} | {g_:+.4f} | {s_:.4f} | {g_/s_:+.2f} | {cc:.3f} | {g_/cc:.3f} | "
      f"{(g_+1.96*s_)/cc:.3f} |")
P("")

P(f"所要 {time.time()-t0:.1f} s")
with open(os.path.join(OUT, "refute_c78_ceiling.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_c78_ceiling.md")
