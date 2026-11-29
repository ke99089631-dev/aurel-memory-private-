# -*- coding: utf-8 -*-
"""
[REFUTE 2026-11-30 第 2 走] 第 1 走（refute_c69b_B2_aggrowth.py）で B2 の判定規則は壊れた
（受容率 1.8-11.8%・Δ の CI が 0 を含む・プラセボ p 0.23）。だがそれは「B2 の検定が無効」までで、
**読み分けの中身（＝気配ノイズでは 15/30 分の平均回帰を作れない）が間違いとは言っていない**。
第 1 走の verdict を自分で壊しに行く第 2 走。結果を見る前に以下を固定する。

=== 発見した B2 の機構的バグ（第 1 走の数字から第 2 走を書く動機）===
B2 は φ を 0→0.9 と動かすとき、ノイズ振幅 σ_u² を**全通常日から校正した定数 0.6885 bp² に固定**していた。
しかし ρ1 = −a(1−φ)²（a = σ_u²/V、総分散を観測 RV に固定した場合の閉形式）なので、σ_u² を固定して φ を
上げると **モデルの 5 分 ρ1 が 0 に向かって縮む**。B2 の統計量は ρ1_15/ρ1_5・ρ1_30/ρ1_5 という比なので、
分母がほぼ 0 のモデルと観測の比を比べていた（第 1 走 R2a の sd が φ=0.8 で 12.5 まで爆発したのはこれ）。
正しい手順は「**各 φ でノイズ振幅を観測 5 分 ρ1 に合わせて校正し、そのうえで 15 分・30 分の水準を検定**」。

=== 閉形式（導出・第 2 走の土台）===
M_t = e_t + (u_t − u_{t−1})、e ~ iid N(0, σ_e²)、u = AR(1) with Var σ_u²・autocov σ_u²φ^k。
h 本集約 X_j について Var(X_j) = h σ_e² + 2σ_u²(1−φ^h)、Cov(X_j, X_{j−1}) = −σ_u²(1−φ^h)²。
日別の総分散を観測 V_d = b_d/59 に合わせる（σ_e² = V_d(1−2a(1−φ))、σ_u² = a V_d）と V_d が約分され
  **ρ_h(φ, a) = −a(1−φ^h)² / ( h(1−2a(1−φ)) + 2a(1−φ^h) )**、特に **ρ_1 = −a(1−φ)²**。
→ 観測 ρ1_5 に合わせる a は **a = −ρ1_obs/(1−φ)²**、σ_e² ≥ 0 の可行条件は **φ < 1 + 2·ρ1_obs**。
（持続性の高いノイズは ρ1 を作る効率が悪いので、観測 ρ1 が深いほど高 φ は総分散制約で不可行になる。
 これは「φ グリッドを 0.99 まで伸ばす」という私の当初の攻撃案が原理的に無効であることも意味する。）

=== 事前固定（判定規則・以後書き換えない）===
D1 閉形式の検証: B2 と同じ定数 σ_u² 校正のもとで、解析解 ρ_h と MC 平均（nsim=1500）の最大差が
   0.01 を超えたら私の導出が誤りなので第 2 走を撤回する。
D2 【主判定】各セルで φ を可行域内 0.001 刻みで走査し、a = −ρ1_obs/(1−φ)² と置いた解析 ρ_3・ρ_6 が
   **観測の日クラスタ bootstrap 95% CI（B=4000）に両方入る** φ が存在するかを見る。
   **在 THIN に存在し、かつ 外 THIN にも存在すれば、c69 の読み分けは中身も broken
   （bid 単系列の気配ノイズで 5/15/30 分の 3 水準すべてが再現できる）。
   在 THIN に 1 つも存在しなければ、読み分けは正しく定式化した形で survived（＝私の第 1 走の破壊は
   「B2 の検定が無効」までに留まり、c69 の結論自体は生き残る）と記録する。**
D3 在→外 の事前固定プロトコル: 在 THIN で当てた φ を**そのまま** 外 THIN・近年 THIN に適用し
   （a だけ各窓の ρ1_5 で再校正）、予測 ρ_3・ρ_6 が各窓の CI に入るかを印字。
D4 経済的もっともらしさ: 当てた φ・a が含意する σ_u（bp と、窓の中位価格での USD）を THIN と通常日で比較。
   **THIN の含意 σ_u が通常日の 5 倍を超えたら、当てたモデルは非現実的として破壊の強さを下げて記録する。**
D5 標本誤差を入れた検定: D2 で当てた φ について MC（nsim=2000・同じ日集合・同じ日別分散）を回し、
   観測 ρ1_5・ρ1_15・ρ1_30 が各 95% MC 区間に入るかを印字（CI 側だけでなくモデル側の誤差も見る）。

読むのは AUREL_RESEARCH/ 配下のみ。発注なし・デモ発注なし・本番ファイル編集なし・プロセス/執行機/
ライブサーバ接触なし・MT5 なし・プロップ参照なし・秘密なし・外部通信なし。
書き込みは AUREL_RESEARCH/data/refute_c69b_B2_aggrowth_b.md と同 _run.log のみ。seed 20261130。
"""
import os, time, math, datetime as dt
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "refute_c69b_B2_aggrowth_b.md"); L = []
NY = "America/New_York"; SEED = 20261130
def say(s=""):
    print(s, flush=True); L.append(s)
say(f"# [REFUTE 第 2 走] 自分の verdict を壊す — ノイズ振幅を 5 分 ρ1 に校正すると φ≈? で 3 水準が再現できるか — {time.strftime('%Y-%m-%d %H:%M')} (scripts/refute_c69b_B2_aggrowth_b.py)")
say("")

exec(open(os.path.join(HERE, "_c69b_common.py"), encoding="utf-8").read())

def rho_cf(phi, a, h):
    """閉形式。総分散を観測 V_d に固定した場合、V_d は約分されて消える。"""
    ph = phi**h
    return -a*(1-ph)**2 / (h*(1 - 2*a*(1-phi)) + 2*a*(1-ph))

OBS = {}; CI = {}
for key, gname, nm, wm, idx in CELLS:
    OBS[key] = tuple(rho_of(idx, h) for h in HS)
    g = np.random.default_rng(SEED + 31337 + len(key)); n = len(idx)
    draw = g.integers(0, n, size=(4000, n)); c = {}
    for h in HS:
        nu = NUM[h][idx][draw].sum(1); de = DEN[h][idx][draw].sum(1)
        v = np.where(de > 0, nu/np.maximum(de, 1e-300), np.nan)
        c[h] = (np.nanpercentile(v, 2.5), np.nanpercentile(v, 97.5))
    CI[key] = c

# ====================================================================== D1
say("## D1 閉形式の検証 — B2 と同じ定数 σ_u² 校正のもとで 解析解 vs MC（nsim=1500）")
say(f"- σ_u² = {sig_u2:.4f} bp²（B2 と同一）")
say("")
say("| セル | φ | a = σ_u²/V̄ | 解析 ρ_1 / MC | 解析 ρ_3 / MC | 解析 ρ_6 / MC | 最大差 |")
say("|---|---|---|---|---|---|---|")
d1max = 0.0
for key in ("THIN 在 2010-20", "THIN 近年 2024-26H1", "Q1 在 2010-20"):
    idx = CMAP[key]; Vb = float(np.mean(b_d[idx]/59.0)); aa = sig_u2/Vb
    for phi in (0.0, 0.3, 0.5, 0.8):
        mc = sim_rhos(idx, phi, 1500, np.random.default_rng(SEED+11+int(phi*100)), su2=sig_u2).mean(0)
        cf = [rho_cf(phi, aa, h) for h in HS]
        d = max(abs(cf[t]-mc[t]) for t in range(3)); d1max = max(d1max, d)
        say(f"| {key} | {phi:.1f} | {aa:.4f} | {cf[0]:+.4f} / {mc[0]:+.4f} | {cf[1]:+.4f} / {mc[1]:+.4f} | {cf[2]:+.4f} / {mc[2]:+.4f} | {d:.4f} |")
say("")
say(f"- **最大差 {d1max:.4f}**（事前固定の閾値 0.01）→ {'導出は正しい' if d1max <= 0.01 else '**導出が誤り — 第 2 走を撤回**'}")
if d1max > 0.01:
    open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n"); raise SystemExit(0)
say("")
say("- 注: a は日別 V_d の平均で近似した 1 本の値なので MC（日別に σ_e² が変わる）と完全一致はしない。閾値 0.01 はそのための余裕。")
say("")

# ====================================================================== D2
say("## D2 【主判定】各 φ でノイズ振幅を観測 ρ1_5 に合わせて校正 → 15 分・30 分の水準が観測 CI に入る φ はあるか")
say("- a = −ρ1_obs/(1−φ)²（これで解析 ρ_1 は観測と**厳密に**一致）・可行条件 φ < 1 + 2ρ1_obs（σ_e² ≥ 0）")
say("")
say("| セル | 観測 ρ1_5 | 可行 φ 上限 | 観測 ρ1_15 CI | 観測 ρ1_30 CI | **両方に入る φ** | 最良 φ | 最良 φ の ρ_3 / ρ_6 |")
say("|---|---|---|---|---|---|---|---|")
FIT = {}
for key, gname, nm, wm, idx in CELLS:
    o1, o3, o6 = OBS[key]; c3, c6 = CI[key][3], CI[key][6]
    if o1 >= 0:
        say(f"| {key} | {o1:+.4f} | — | — | — | （ρ1_5 ≥ 0 のため適用外） | — | — |"); FIT[key] = None; continue
    phimax = 1 + 2*o1
    grid = np.arange(0.0, max(phimax - 1e-6, 0.0), 0.001)
    hit, best, bestloss = [], None, np.inf
    for phi in grid:
        a = -o1/(1-phi)**2
        p3, p6 = rho_cf(phi, a, 3), rho_cf(phi, a, 6)
        if c3[0] <= p3 <= c3[1] and c6[0] <= p6 <= c6[1]: hit.append(phi)
        loss = ((p3-o3)/max(abs(o3), 1e-6))**2 + ((p6-o6)/max(abs(o6), 1e-6))**2
        if loss < bestloss: bestloss, best = loss, phi
    a_b = -o1/(1-best)**2; p3b, p6b = rho_cf(best, a_b, 3), rho_cf(best, a_b, 6)
    FIT[key] = dict(phimax=phimax, hit=hit, best=best, a=a_b, p3=p3b, p6=p6b)
    hs = f"**{min(hit):.3f}–{max(hit):.3f}**（{len(hit)} 点）" if hit else "**なし**"
    say(f"| {key} | {o1:+.4f} | {phimax:.3f} | [{c3[0]:+.4f},{c3[1]:+.4f}] | [{c6[0]:+.4f},{c6[1]:+.4f}] | {hs} | {best:.3f} | {p3b:+.4f} / {p6b:+.4f} （観測 {o3:+.4f} / {o6:+.4f}） |")
say("")
zai = FIT["THIN 在 2010-20"]; soto = FIT["THIN 外 2021-26H1"]
d2_break = bool(zai and zai["hit"]) and bool(soto and soto["hit"])
say(f"- 事前固定の判定: 在 THIN に入る φ = {'あり' if zai and zai['hit'] else 'なし'}・外 THIN = {'あり' if soto and soto['hit'] else 'なし'} → "
    + ("**読み分けは中身も broken — bid 単系列の気配ノイズ 1 本で 5/15/30 分の 3 水準すべてが再現できる**" if d2_break
       else "**読み分けは正しく定式化した形で survived（第 1 走の破壊は「B2 の検定が無効」までに留まる）**"))
say("")

# ====================================================================== D3
say("## D3 在→外 の事前固定プロトコル — 在 THIN で当てた φ を**そのまま**他窓に適用（a だけ各窓の ρ1_5 で再校正）")
say("")
if zai:
    phi0 = zai["best"]
    say(f"- 在 THIN の最良 φ = **{phi0:.3f}**（半減期 {math.log(0.5)/math.log(phi0)*5:.1f} 分）")
    say("")
    say("| 適用先 | 観測 ρ1_5 | a | 予測 ρ_3 | 観測 ρ1_15 [CI] | 入る? | 予測 ρ_6 | 観測 ρ1_30 [CI] | 入る? |")
    say("|---|---|---|---|---|---|---|---|---|")
    for key, gname, nm, wm, idx in CELLS:
        o1, o3, o6 = OBS[key]
        if o1 >= 0 or phi0 >= 1 + 2*o1:
            say(f"| {key} | {o1:+.4f} | — | — | — | （可行域外） | — | — | — |"); continue
        a = -o1/(1-phi0)**2; p3, p6 = rho_cf(phi0, a, 3), rho_cf(phi0, a, 6)
        c3, c6 = CI[key][3], CI[key][6]
        say(f"| {key} | {o1:+.4f} | {a:.3f} | {p3:+.4f} | {o3:+.4f} [{c3[0]:+.4f},{c3[1]:+.4f}] | {'YES' if c3[0] <= p3 <= c3[1] else 'no'} | {p6:+.4f} | {o6:+.4f} [{c6[0]:+.4f},{c6[1]:+.4f}] | {'YES' if c6[0] <= p6 <= c6[1] else 'no'} |")
say("")

# ====================================================================== D4
say("## D4 経済的もっともらしさ — 当てた φ・a が含意する気配ノイズ sd")
say("")
say("| セル | n | V̄ (bp²/足) | 当てた φ | a | **含意 σ_u (bp)** | 中位価格 | **含意 σ_u (USD)** | リターン分散のノイズ share 2a(1−φ) |")
say("|---|---|---|---|---|---|---|---|---|")
sig_norm_bp = None
for key, gname, nm, wm, idx in CELLS:
    f = FIT[key]
    if f is None: continue
    Vb = float(np.mean(b_d[idx]/59.0)); su = math.sqrt(f["a"]*Vb); px = float(np.nanmedian(PX[idx]))
    share = 2*f["a"]*(1-f["best"])
    if key == "Q1 在 2010-20": sig_norm_bp = su
    say(f"| {key} | {len(idx)} | {Vb:.2f} | {f['best']:.3f} | {f['a']:.3f} | **{su:.2f}** | {px:.1f} | **{su*1e-4*px:.3f}** | {share:.3f} |")
ixn = np.where(norm)[0]; Vn = float(np.mean(b_d[ixn]/59.0))
a_n = -rho_all; su_n = math.sqrt(max(a_n, 0)*Vn); px_n = float(np.nanmedian(PX[ixn]))
say(f"| （参照）通常日 全体 | {len(ixn)} | {Vn:.2f} | φ=0 校正 | {a_n:.3f} | **{su_n:.2f}** | {px_n:.1f} | **{su_n*1e-4*px_n:.3f}** | {2*a_n:.3f} |")
say("")
zf = FIT["THIN 在 2010-20"]
if zf:
    Vb = float(np.mean(b_d[CMAP["THIN 在 2010-20"]]/59.0)); su_t = math.sqrt(zf["a"]*Vb)
    ratio = su_t/su_n if su_n > 0 else float("inf")
    say(f"- 在 THIN の含意 σ_u / 通常日の含意 σ_u = **{ratio:.2f}×** → {'**5 倍超＝非現実的。破壊の強さを下げる**' if ratio > 5 else '5 倍以内＝薄商い日に気配が広がることと整合（破壊は維持）'}")
say("")

# ====================================================================== D5
say("## D5 標本誤差を入れた検定 — 当てた φ・a で MC（nsim=2000・同じ日集合・日別分散を観測 V_d に固定）")
say("")
say("| セル | φ | a | MC ρ_1 95% | 観測 ρ1_5 入る? | MC ρ_3 95% | 観測 ρ1_15 入る? | MC ρ_6 95% | 観測 ρ1_30 入る? |")
say("|---|---|---|---|---|---|---|---|---|")
for key in ("THIN 在 2010-20", "THIN 外 2021-26H1", "THIN 近年 2024-26H1", "Q1 在 2010-20"):
    f = FIT[key]
    if f is None: continue
    idx = CMAP[key]; o = OBS[key]
    v = sim_rhos(idx, f["best"], 2000, np.random.default_rng(SEED+777+len(key)), prop_a=f["a"])
    cells = []
    for t, h in enumerate(HS):
        lo, hi = np.percentile(v[:, t], [2.5, 97.5])
        cells.append(f"[{lo:+.4f},{hi:+.4f}] | {'YES' if lo <= o[t] <= hi else '**no**'}")
    say(f"| {key} | {f['best']:.3f} | {f['a']:.3f} | " + " | ".join(cells) + " |")
say("")
say(f"（実行 {time.time()-T0:.1f}s・seed {SEED}）")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\nwrote", OUT)
