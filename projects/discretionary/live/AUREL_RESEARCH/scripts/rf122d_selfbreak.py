# -*- coding: utf-8 -*-
"""
[rf122 反証レーン・自己反証] 2026-12-18 — rf122c Q4（「段差ではなくトレンド」）を**自分で壊しにいく**

Q4 は「線形トレンドを入れると 2020 段差ダミーの t が XAU -0.68 / US100 +1.14 に落ちる」と主張した。
だが 17 点しかない年次系列で、**トレンドと 10/7 分割の段差ダミーはほぼ共線**のはずで、
その場合 t が落ちるのは「段差が無い」証拠ではなく「分離できない」証拠にすぎない。

S1 共線性を実測（相関・VIF・分散膨張）
S2 κ の時代トレンドは測定の人工物ではないか — **ゼロ収益率(同値 close)の割合**の年次推移と κ の関係
S3 トレンドを保存した帰無の下での段差検定（既に Q2 の回転検定 p≈0.06 ＝ 到達可能な最小値）の検出力

読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf122d_selfbreak_result.md / .json
"""
import os, json, time, calendar, datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
ASSETS = ["XAU", "US500", "US100"]
rng = np.random.default_rng(122234)


def raw(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl))
    return ts[1:], d


def build(sym, n=128, gap=12):
    td, d = raw(sym); zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; Wn = len(sel) // n
    dd = d[sel].reshape(Wn, n)
    return td[sel].reshape(Wn, n)[:, 0], (dd > 0).sum(axis=1) / n


def kappa(u, n=128):
    return float(np.var(u, ddof=1) / (0.25 / n))


def yk(sym, minw=200):
    t, u = build(sym)
    yr = np.array([datetime.datetime.fromtimestamp(int(x), datetime.timezone.utc).year for x in t])
    return [(int(y), int((yr == y).sum()), kappa(u[yr == y]))
            for y in sorted(set(yr.tolist())) if (yr == y).sum() >= minw]


say(f"# [rf122d] rf122c Q4「段差ではなくトレンド」を自分で壊す — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
YK = {s: yk(s) for s in ASSETS}

# ============================================================
# S1: 共線性
# ============================================================
say("## S1. トレンド項と 2020 段差ダミーは分離できるのか（＝ Q4 の t はそもそも読めるのか）")
say("")
say("| 資産 | n年 | corr(トレンド, 段差ダミー) | VIF(段差) | 段差 単独の t | トレンド込みの t | t の縮み |")
say("|---|---|---|---|---|---|---|")
S1 = {}
for s in ASSETS:
    rec = YK[s]
    y = np.array([r[0] for r in rec], float); k = np.array([r[2] for r in rec]); n = len(k)
    tr = y - y.mean(); st = (y >= 2020).astype(float); st_c = st - st.mean()
    c = float(np.corrcoef(tr, st_c)[0, 1])
    vif = 1.0 / (1.0 - c ** 2)

    def tstat(X):
        b, *_ = np.linalg.lstsq(X, k, rcond=None)
        r = k - X @ b; s2 = float(r @ r) / (len(k) - X.shape[1])
        cv = s2 * np.linalg.inv(X.T @ X)
        return float(b[-1] / np.sqrt(cv[-1, -1])), float(b[-1])
    t_alone, b_alone = tstat(np.column_stack([np.ones(n), st]))
    t_both, b_both = tstat(np.column_stack([np.ones(n), tr, st]))
    S1[s] = dict(n=n, corr=c, vif=vif, t_step_alone=t_alone, t_step_with_trend=t_both,
                 b_alone=b_alone, b_with_trend=b_both)
    say(f"| {s} | {n} | **{c:+.3f}** | **{vif:.2f}** | {t_alone:+.2f} | {t_both:+.2f} | "
        f"{abs(t_both)/abs(t_alone):.2f}x |")
say("")
mx = max(abs(v["corr"]) for v in S1.values())
say(f"**最大 |corr| = {mx:.3f}（VIF {max(v['vif'] for v in S1.values()):.2f}）**")
if mx >= 0.85:
    s1v = ("**S1 = 私の Q4 は過剰主張。** トレンドと段差は実質同一の回帰子なので、"
           "「トレンドを入れたら段差が消えた」は **「2 つを分離する検出力が無い」** としか読めない。")
else:
    s1v = "**S1 = Q4 は読める（共線性は許容範囲）。**"
say(s1v)
say("")
OUT["S1_collinearity"] = dict(table=S1, max_abs_corr=mx)

# ============================================================
# S2: 測定の人工物か（ゼロ収益率の割合）
# ============================================================
say("## S2. κ の上昇トレンドは測定の人工物ではないか — ゼロ収益率(同値 close)割合の年次推移")
say("")
say("窓生成はゼロ収益率 bar を**落とす**。もし同値 close の割合が時代とともに減っていれば、")
say("残った bar の性質自体が変わり、κ の上昇は市場構造でなく**刻み・配信の変化**で説明されうる。")
say("")
say("| 資産 | corr(年, ゼロ割合) | corr(ゼロ割合, κ) | ゼロ割合 最初の年 | 最後の年 | ゼロ割合で回帰した後の 年係数 | 元の 年係数 |")
say("|---|---|---|---|---|---|---|")
S2 = {}
for s in ASSETS:
    ts, d = raw(s)
    yr_all = np.array([datetime.datetime.fromtimestamp(int(x), datetime.timezone.utc).year for x in ts])
    rec = YK[s]; ys = [r[0] for r in rec]
    zf = []
    for y in ys:
        m = yr_all == y
        zf.append(float((d[m] == 0.0).mean()))
    zf = np.array(zf); kk = np.array([r[2] for r in rec]); yy = np.array(ys, float)
    c_yz = float(np.corrcoef(yy, zf)[0, 1]); c_zk = float(np.corrcoef(zf, kk)[0, 1])
    b_plain, *_ = np.linalg.lstsq(np.column_stack([np.ones(len(yy)), yy - yy.mean()]), kk, rcond=None)
    b_ctrl, *_ = np.linalg.lstsq(np.column_stack([np.ones(len(yy)), yy - yy.mean(), zf - zf.mean()]),
                                 kk, rcond=None)
    S2[s] = dict(corr_year_zero=c_yz, corr_zero_kappa=c_zk, zero_first=float(zf[0]),
                 zero_last=float(zf[-1]), beta_year_plain=float(b_plain[1]),
                 beta_year_ctrl=float(b_ctrl[1]), zero_by_year=dict(zip(map(str, ys), map(float, zf))))
    say(f"| {s} | {c_yz:+.3f} | {c_zk:+.3f} | {zf[0]:.4f} | {zf[-1]:.4f} | "
        f"**{b_ctrl[1]:+.5f}** | {b_plain[1]:+.5f} |")
say("")
kill = [s for s in ASSETS if abs(S2[s]["beta_year_ctrl"]) < 0.5 * abs(S2[s]["beta_year_plain"])]
say(f"**ゼロ割合を統制してもトレンド係数が半分以下に落ちる資産 = {kill if kill else 'なし'}**")
say(f"⇒ **{'トレンドは測定の人工物の可能性あり' if kill else 'トレンドはゼロ割合の変化では説明されない（人工物説は不発）'}**")
say("")
OUT["S2_zero_return_artifact"] = S2

# ============================================================
# S3: トレンド保存帰無での段差検定の検出力
# ============================================================
say("## S3. 「トレンドを保存したまま段差を検定する」ことの到達可能な上限")
say("")
say("Q2 の巡回回転検定は 3 資産とも**順位 1 位**（＝可能な限り最良）だったが、"
    "回転本数が n 年しかないので **p は 1/n より小さくできない**。")
say("")
say("| 資産 | n年 | 回転 p（実測・最良） | AR(1) 帰無での段差 t の 95pct | 実測 t(段差単独) | AR(1) 帰無で有意か |")
say("|---|---|---|---|---|---|")
S3 = {}
for s in ASSETS:
    rec = YK[s]
    y = np.array([r[0] for r in rec], float); k = np.array([r[2] for r in rec]); n = len(k)
    # AR(1) を年次 κ に当て、段差ゼロの合成系列を作る（トレンドなし・持続のみ）
    km = k - k.mean()
    phi = float((km[1:] * km[:-1]).sum() / (km[:-1] ** 2).sum())
    sig = float(np.sqrt(max(1e-12, (km ** 2).mean() * (1 - phi ** 2))))
    st = (y >= 2020).astype(float)
    X = np.column_stack([np.ones(n), st])
    def tstep(kk):
        b, *_ = np.linalg.lstsq(X, kk, rcond=None)
        r = kk - X @ b; s2 = float(r @ r) / (n - 2)
        cv = s2 * np.linalg.inv(X.T @ X)
        return float(b[1] / np.sqrt(cv[1, 1]))
    R = 20000
    tn = np.empty(R)
    for b_ in range(R):
        e = rng.normal(0, sig, n + 200); x = np.zeros(n + 200)
        for i in range(1, n + 200):
            x[i] = phi * x[i - 1] + e[i]
        tn[b_] = tstep(x[200:])
    t_obs = tstep(k)
    p95 = float(np.percentile(tn, 95))
    S3[s] = dict(phi=phi, t_obs=t_obs, t_null_p95=p95, significant=bool(t_obs > p95),
                 p_emp=float(((tn >= t_obs).sum() + 1) / (R + 1)))
    say(f"| {s} | {n} | {1/n:.3f} | {p95:+.2f} | **{t_obs:+.2f}** | "
        f"**{'はい' if t_obs > p95 else 'いいえ'}**（p={S3[s]['p_emp']:.4f}・φ={phi:+.2f}） |")
say("")
say("**AR(1) 帰無 = 「段差もトレンドも無いが κ は持続する」。** これを越えられなければ、"
    "2020 の段差は『持続する雑音がたまたま高いところで切れた』と区別できない。")
say("")
OUT["S3_ar1_null"] = S3

say(f"経過 {time.time()-t0:.1f}s")
say("")
say("**安全**: 読取りと分析のみ・既存 npz のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・本番ファイル無変更。")

open(os.path.join(DATA, "rf122d_selfbreak_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf122d_selfbreak.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
