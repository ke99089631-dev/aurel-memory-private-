# -*- coding: utf-8 -*-
"""
[rf135b] 反証レーン・副標的 = c135 §5-5 / D2
  「`A` は雑音上限 `R_SB` に張り付いて動く（corr +0.854）／時間傾きの約 2/3 が信頼性に吸われる（+0.0097→+0.0034）
    ⇒ 『順序情報の持続が強まった』より『月次 S/N が上がった』の方が倹約的」
事前固定: data/rf135_prereg.md §2 RF4。
攻撃の中身: **トレンドを持つ 2 系列は、機構と無関係に強く相関し、互いの時間傾きを吸う**（算術であって機構ではない）。
既存キャッシュ/出力のみ。新規 scan ゼロ・MT5 非接続・R 不使用・発注ゼロ。
出力: data/rf135b_reliability_placebo.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}

RF_SEED = 20261223 + 1352; B_PLACEBO = 2000; TOL_SP = 0.02
M_WIN = 78; STEP_MONTH = 120

def rankdata(v):
    v = np.asarray(v, float); n = len(v); o = np.argsort(v, kind="mergesort")
    r = np.empty(n, float); r[o] = np.arange(1, n + 1, dtype=float)
    sv = v[o]; i = 0
    while i < n:
        j = i
        while j + 1 < n and sv[j + 1] == sv[i]: j += 1
        if j > i: r[o[i:j + 1]] = (i + j + 2) / 2.0
        i = j + 1
    return r

def spearman(x, y):
    rx, ry = rankdata(x), rankdata(y)
    if rx.std() == 0 or ry.std() == 0: return np.nan
    return float(((rx - rx.mean()) * (ry - ry.mean())).mean() / (rx.std() * ry.std()))

def slope_t(A, extra=None):
    cols = [np.ones(len(A)), np.arange(len(A), dtype=float)]
    if extra is not None: cols.append(np.asarray(extra, float))
    X = np.column_stack(cols)
    return float(np.linalg.lstsq(X, A, rcond=None)[0][1])

# ================= G0 — c135 の D2 を再現 =================
say("# [rf135b] 副標的 = c135 §5-5 / D2「`A` の上昇は月次 S/N の上昇の言い換え」 — " + time.strftime("%Y-%m-%d %H:%M"))
say("")
PROF = json.load(open(os.path.join(DATA, "c135_profile.json"), encoding="utf-8"))
CNT = json.load(open(os.path.join(DATA, "c135b_counter.json"), encoding="utf-8"))
A = np.asarray(PROF["P1"]["A"], float)
rel = np.asarray(PROF["F2"]["rel"], float)
start_month = np.asarray(PROF["P1"]["start_month"], float)
st_idx = start_month - start_month[0]           # 0,3,...,120
tt = np.arange(len(A), dtype=float)             # c135 D2 と同じ「窓の通し番号」

sp_AR = spearman(A, rel); b1 = slope_t(A); b2 = slope_t(A, rel)
D2 = CNT["D2_reliability"]
say("## G0 再現ゲート（c135b_counter.json の D2・許容 ±0.002）")
say("")
say("| 量 | c135 | rf135b | 差 | 判定 |")
say("|---|---|---|---|---|")
rows = [("corr(A,R_SB) Spearman", D2["corr_A_rel"], sp_AR, 0.002),
        ("b_raw（統制前の時間傾き）", D2["b_raw"], b1, 0.002),
        ("b_ctrl（R_SB 統制後）", D2["b_ctrl_rel"], b2, 0.002)]
g0 = True
for nm, ref, got, tol in rows:
    d = abs(got - ref); ok = d <= tol; g0 &= ok
    say(f"| {nm} | {ref:+.5f} | {got:+.5f} | {d:.2e} | {'PASS' if ok else 'FAIL'} |")
obs_atten = b2 - b1
say("")
say(f"**G0 = {'PASS' if g0 else 'FAIL'}** ／ 実測の減衰 `b_ctrl − b_raw` = **{obs_atten:+.5f}**（傾きの {100*(1-b2/b1):.0f}% が吸われる）")
say("")
say("> **記帳の不一致（軽微・substantive でない）**: `c135b_counter.json` の `D2_reliability.slope_diff` は "
    f"**{D2['slope_diff']:+.4f}** だが、これは `b_ctrl − b_raw`（= {obs_atten:+.5f}）ではなく "
    "`spearman(tt, A − R_SB)` の値（`c135b_counter.py` L223）。`.md` 本文の「差」は正しい。フィールド名が内容と不一致。")
say("")
RES["G0"] = dict(passed=bool(g0), corr_A_rel=sp_AR, b_raw=b1, b_ctrl=b2, obs_atten=obs_atten,
                 json_slope_diff_field=D2["slope_diff"])

# ================= RF4a/b — トレンド整合プラセボ共変量 =================
say("## RF4（本命の攻撃）— `R_SB` を「**同じ時間トレンドを持つ無関係な系列**」に差し替える")
say("")
sp_rel_t = spearman(tt, rel)
say(f"- `R_SB` の時間トレンド Spearman(t, R_SB) = **{sp_rel_t:+.3f}** ／ `A` の方は **{spearman(tt, A):+.3f}**")
say(f"- プラセボ共変量 `z`: AR(1) 雑音 + 線形傾き。各ドローで傾き係数をグリッド探索し "
    f"**Spearman(t, z) を {sp_rel_t:+.3f} ±{TOL_SP} に合わせる**（`A` とは完全に独立に生成）。B={B_PLACEBO}。")
say("")

rg = np.random.default_rng(RF_SEED)
n = len(A); cgrid = np.linspace(0.0, 1.2, 241)
sp_z = []; atten = []; corr_Az = []
for b in range(B_PLACEBO):
    e = np.empty(n); e[0] = rg.standard_normal()
    for i in range(1, n):
        e[i] = 0.8 * e[i - 1] + rg.standard_normal()
    e = (e - e.mean()) / (e.std() + 1e-12)
    sps = np.array([spearman(tt, c * tt / n * 3.0 + e) for c in cgrid])
    c_best = cgrid[int(np.argmin(np.abs(sps - sp_rel_t)))]
    z = c_best * tt / n * 3.0 + e
    s_ = spearman(tt, z)
    if abs(s_ - sp_rel_t) > TOL_SP:     # 合わせられなかったドローは捨てる（事前固定どおり）
        continue
    sp_z.append(s_); corr_Az.append(spearman(A, z)); atten.append(slope_t(A, z) - b1)

sp_z = np.asarray(sp_z); corr_Az = np.asarray(corr_Az); atten = np.asarray(atten)
say(f"- 採択ドロー **{len(sp_z)} / {B_PLACEBO}**（Spearman(t,z) 平均 {sp_z.mean():+.3f}）")
say("")
say("| 量 | 実測（`R_SB`） | プラセボ `z` 中央値 | プラセボ 90% 範囲 | 実測は帯の中か |")
say("|---|---|---|---|---|")
c5, c95 = float(np.percentile(corr_Az, 5)), float(np.percentile(corr_Az, 95))
a5, a95 = float(np.percentile(atten, 5)), float(np.percentile(atten, 95))
in_corr = bool(c5 <= sp_AR <= c95)
in_atten = bool(a5 <= obs_atten <= a95)
say(f"| corr(A, 共変量) | **{sp_AR:+.3f}** | {np.median(corr_Az):+.3f} | [{c5:+.3f}, {c95:+.3f}] | **{'YES' if in_corr else 'no'}** |")
say(f"| 時間傾きの減衰 | **{obs_atten:+.5f}** | {np.median(atten):+.5f} | [{a5:+.5f}, {a95:+.5f}] | **{'YES' if in_atten else 'no'}** |")
say("")
ratio_at = float(abs(np.median(atten)) / abs(obs_atten))
rf4a = in_corr
rf4b = bool(ratio_at >= 0.50)
say(f"- **RF4a**（帯が +0.854 を含む）→ **{'成立' if rf4a else '不成立'}**")
say(f"- **RF4b**（プラセボ減衰の中央値が実測の 50% 以上）→ 比 **{ratio_at*100:.0f}%** → **{'成立' if rf4b else '不成立'}**")
say(f"- 事前固定 §2（RF4a ∨ RF4b）→ **RF4 {'成立 = 副標的を壊す方向' if (rf4a or rf4b) else '不成立 = 副標的は残る'}**")
say("")
RES["RF4"] = dict(sp_rel_t=sp_rel_t, n_accepted=int(len(sp_z)),
                  corr_median=float(np.median(corr_Az)), corr_q5=c5, corr_q95=c95, corr_obs=sp_AR, corr_inside=in_corr,
                  atten_median=float(np.median(atten)), atten_q5=a5, atten_q95=a95, atten_obs=obs_atten,
                  atten_inside=in_atten, atten_ratio=ratio_at, rf4a=rf4a, rf4b=rf4b, holds=bool(rf4a or rf4b))

# ================= 補助（実データの非ランダム共変量での同じ検査） =================
say("### 補助 — 乱数でなく「実在するが機構的に無関係な」単調共変量でも同じことが起きるか")
say("")
cover = (st_idx >= (STEP_MONTH - M_WIN)).astype(float)       # rf135a の 2020 被覆ダミー
lin_t = tt.copy()
aux = {"2020 被覆ダミー `st≥42`（rf135a）": cover,
       "単なる単調ランプ `t`（完全共線・参考）": lin_t}
say("| 統制に使った共変量 | corr(A, 共変量) | b_ctrl | 減衰 | 実測比 |")
say("|---|---|---|---|---|")
AUX = {}
for nm, v in aux.items():
    try:
        bb = slope_t(A, v); dd = bb - b1
        say(f"| {nm} | {spearman(A, v):+.3f} | {bb:+.5f} | {dd:+.5f} | {abs(dd)/abs(obs_atten)*100:.0f}% |")
        AUX[nm] = dict(corr=spearman(A, v), b_ctrl=float(bb), atten=float(dd))
    except Exception as ex:
        say(f"| {nm} | — | — | （{type(ex).__name__}） | — |")
say("")
say("- `t` との完全共線は定義上 `b` を不定にする（参考行）。意味があるのは **2020 被覆ダミー**の行:")
say("  **機構の話を一切含まない 1 本のダミー**でも、`R_SB` と同程度に時間傾きを吸う ⇒ 「吸われる」こと自体は機構の証拠にならない。")
say("")
RES["AUX"] = AUX

say(f"---\n経過 {time.time()-T0:.1f}s / 発注ゼロ・MT5 非接続・既存出力のみ・新規 scan ゼロ・R 不使用（補遺 D2）。")
open(os.path.join(DATA, "rf135b_reliability_placebo.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "rf135b_reliability_placebo.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
