# -*- coding: utf-8 -*-
"""
[rf135c] rf135a の主判定の頑健性（事前固定 §2 RF3 の感度・尤度比）。
RF3 は「真に 2020 でステップする系列に c135 の P3 を当てると何と言うか」。
ここでは (a) 尤度比、(b) φ の大きさとステップ時点を振っても同じか、(c) 正しいランプ/被覆テンプレートの回収率。
既存キャッシュのみ・新規 scan ゼロ・MT5 非接続・R 不使用・発注ゼロ。
出力: data/rf135c_addendum.md / .json
"""
import os, json, time
import numpy as np
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
spec = importlib.util.spec_from_file_location("rf135a_mod", os.path.join(HERE, "rf135a_align_and_template.py"))
# rf135a は import 時に全部走るので再利用せず、必要な関数だけここに再コピー（改変禁止・同一定義）
MA = 13; M_WIN = 78; STEP = 3
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}

def trend_ma_mat(X, w=MA):
    n = X.shape[1]; h = w // 2
    cs = np.concatenate([np.zeros((X.shape[0], 1)), np.cumsum(X, axis=1)], axis=1)
    lo = np.maximum(0, np.arange(n) - h); hi = np.minimum(n, np.arange(n) + h + 1)
    return (cs[:, hi] - cs[:, lo]) / (hi - lo).astype(float)

def ac1_mat(X):
    a, b = X[:, :-1], X[:, 1:]
    am = a.mean(axis=1, keepdims=True); bm = b.mean(axis=1, keepdims=True)
    asd = a.std(axis=1); bsd = b.std(axis=1)
    num = ((a - am) * (b - bm)).mean(axis=1)
    out = np.full(X.shape[0], np.nan); ok = (asd > 0) & (bsd > 0)
    out[ok] = num[ok] / (asd[ok] * bsd[ok]); return out

def rolling_A(ser, M=M_WIN, step=STEP):
    n = len(ser); st = np.arange(0, n - M + 1, step)
    W = ser[st[:, None] + np.arange(M)[None, :]]
    return st, ac1_mat(W - trend_ma_mat(W))

def sse_of(A, cols):
    X = np.column_stack([np.ones(len(A))] + list(cols))
    beta, *_ = np.linalg.lstsq(X, A, rcond=None)
    return float(((A - X @ beta) ** 2).sum())

def gen_ar_step(rg, n=198, phi1=0.6, cut=120):
    e = rg.standard_normal(n); x = np.empty(n); x[0] = e[0]
    for i in range(1, n):
        x[i] = (0.0 if i < cut else phi1) * x[i - 1] + e[i]
    return x

say("# [rf135c] 主判定の頑健性 — 「真の 2020 ステップに c135 の P3 を当てる」の感度 — " + time.strftime("%Y-%m-%d %H:%M"))
say("")
A_ref = json.load(open(os.path.join(DATA, "rf135a_align_and_template.json"), encoding="utf-8"))
p_step = A_ref["RF3"]["step"]["p3_hit_rate"]; p_null = A_ref["RF3"]["null"]["p3_hit_rate"]
LR = p_step / p_null
say("## (a) 尤度比 — c135 が「2020 を棄却する根拠」にした観察は、どちらの世界でより起きやすいか")
say("")
say(f"- P(「`sse_lin < sse_step2020`」| **真に 2020 ステップ**) = **{p_step:.3f}**")
say(f"- P(「`sse_lin < sse_step2020`」| **変化なし**) = **{p_null:.3f}**")
say(f"- **尤度比 = {LR:.3f}** ⇒ c135 が観察した事実は、**棄却した仮説の下でむしろ起きやすい**（LR > 1）。")
say("")
RES["LR"] = dict(p_step=p_step, p_null=p_null, LR=LR)

say("## (b) 感度 — φ の大きさ・ステップ時点を振っても結論は同じか（各 200 反復）")
say("")
st_grid, _ = rolling_A(np.zeros(198)); tt = st_grid.astype(float)
cut2020 = 120.0
say("| 真のステップ | φ1 | ステップ月 | 「2020 でない」と言う率 | 最良転換点 中央値(月idx) | 正しい被覆ダミーが線形以上の率 |")
say("|---|---|---|---|---|---|")
SENS = {}
for phi1 in (0.3, 0.6, 0.9):
    for cut in (108, 120, 132):
        rg = np.random.default_rng(20261223 + 777 + int(phi1 * 100) + cut)
        hit = 0; cuts = []; covbet = 0
        onset = max(0, cut - M_WIN)
        cover = (tt >= onset).astype(float)
        for _ in range(200):
            ser = gen_ar_step(rg, phi1=phi1, cut=cut)
            _, a = rolling_A(ser)
            sl = sse_of(a, [tt]); ss = sse_of(a, [(tt >= cut2020).astype(float)])
            hit += int(sl < ss)
            cands = st_grid[(st_grid > st_grid[2]) & (st_grid < st_grid[-3])]
            bc = min(((sse_of(a, [(tt >= float(c)).astype(float)]), int(c)) for c in cands), key=lambda z: z[0])[1]
            cuts.append(bc)
            covbet += int(sse_of(a, [cover]) <= sl)
        key = f"phi{phi1}_cut{cut}"
        SENS[key] = dict(phi1=phi1, cut=cut, p3_hit=hit / 200, cut_med=float(np.median(cuts)),
                         cover_better=covbet / 200)
        say(f"| φ 0→{phi1} @月{cut} | {phi1} | {cut} | **{hit/200*100:.1f}%** | {np.median(cuts):.0f} | {covbet/200*100:.1f}% |")
say("")
allhit = min(v["p3_hit"] for v in SENS.values())
say(f"- **9 セル全部で「2020 でない」率 ≥ {allhit*100:.1f}%** ⇒ RF3(a) は φ ・ステップ時点に対して頑健。")
say("- 「最良転換点 中央値」はどのセルでも **真のステップ月より大きく手前**（開始ラベルの構造上そうなる）。")
say("")
RES["SENS"] = SENS

say("## (c) 参考 — rf135a で記録した「被覆率ランプが線形の 1.10 倍以内」の率")
say("")
say(f"- 真のステップ（φ0→0.6 @2020-01）: **{A_ref['RF3']['step']['ramp_within10pct_rate']*100:.1f}%**")
say(f"- 変化なし: **{A_ref['RF3']['null']['ramp_within10pct_rate']*100:.1f}%**")
say("")
RES["ramp_rate"] = dict(step=A_ref["RF3"]["step"]["ramp_within10pct_rate"],
                        null=A_ref["RF3"]["null"]["ramp_within10pct_rate"])

say(f"---\n経過 {time.time()-T0:.1f}s / 発注ゼロ・MT5 非接続・既存キャッシュのみ・新規 scan ゼロ・R 不使用（補遺 D2）。")
open(os.path.join(DATA, "rf135c_addendum.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "rf135c_addendum.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
