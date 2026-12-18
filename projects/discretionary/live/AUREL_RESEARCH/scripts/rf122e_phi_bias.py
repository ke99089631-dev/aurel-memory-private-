# -*- coding: utf-8 -*-
"""
[rf122 反証レーン・追補 3] 2026-12-18 — S3 の AR(1) 帰無が依存する φ̂ 自体を検査する

S3 は「US500 のみ p=0.0033 で生存」と出した。だが帰無の幅を決めるのは φ̂ であり、
 - φ̂ は n=14〜17 点から推定 ⇒ SE(φ̂) ≈ √((1-φ²)/n) ≈ 0.19〜0.26
 - 短い系列の OLS φ̂ は **下方バイアス**（Kendall: bias ≈ -(1+3φ)/n）
⇒ **生存した資産が「最も φ̂ が小さい資産」だったのは、発見ではなく推定誤差かもしれない。**
φ をバイアス補正し、さらに φ の不確実性を積分（parametric bootstrap）して p を引き直す。

読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf122e_phi_bias_result.md / .json
"""
import os, json, time, datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
ASSETS = ["XAU", "US500", "US100"]
rng = np.random.default_rng(122245)


def build(sym, n=128, gap=12):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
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
    return [(int(y), kappa(u[yr == y])) for y in sorted(set(yr.tolist())) if (yr == y).sum() >= minw]


say(f"# [rf122e] S3 の AR(1) 帰無が乗っている φ̂ を検査する — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("| 資産 | n | φ̂(OLS) | SE(φ̂) | Kendall バイアス | **φ̂ 補正後** | 段差 t(実測) |")
say("|---|---|---|---|---|---|---|")
S = {}
for s in ASSETS:
    rec = yk(s)
    y = np.array([r[0] for r in rec], float); k = np.array([r[1] for r in rec]); n = len(k)
    km = k - k.mean()
    phi = float((km[1:] * km[:-1]).sum() / (km[:-1] ** 2).sum())
    se_phi = float(np.sqrt(max(1e-9, (1 - phi ** 2) / n)))
    bias = -(1 + 3 * phi) / n
    phi_c = float(min(0.95, phi - bias))
    sig = float(np.sqrt(max(1e-12, (km ** 2).mean() * (1 - phi_c ** 2))))
    st = (y >= 2020).astype(float); X = np.column_stack([np.ones(n), st])
    def tstep(kk):
        b, *_ = np.linalg.lstsq(X, kk, rcond=None)
        r = kk - X @ b; s2 = float(r @ r) / (n - 2)
        return float(b[1] / np.sqrt((s2 * np.linalg.inv(X.T @ X))[1, 1]))
    t_obs = tstep(k)
    S[s] = dict(n=n, phi_ols=phi, se_phi=se_phi, bias=float(bias), phi_corr=phi_c,
                sigma=sig, t_obs=t_obs)
    say(f"| {s} | {n} | {phi:+.3f} | {se_phi:.3f} | {bias:+.3f} | **{phi_c:+.3f}** | **{t_obs:+.2f}** |")
say("")

say("## 補正 φ、および φ の不確実性を積分した帰無での p")
say("")
say("| 資産 | p（φ̂ そのまま・S3 再掲） | **p（バイアス補正 φ）** | **p（φ を N(φ̂c, SE) で積分）** | Bonferroni 3 資産 α=0.0167 で生存 |")
say("|---|---|---|---|---|")
R = 20000
OUTP = {}
for s in ASSETS:
    rec = yk(s)
    y = np.array([r[0] for r in rec], float); k = np.array([r[1] for r in rec]); n = len(k)
    km = k - k.mean()
    st = (y >= 2020).astype(float); X = np.column_stack([np.ones(n), st])
    def tstep(kk):
        b, *_ = np.linalg.lstsq(X, kk, rcond=None)
        r = kk - X @ b; s2 = float(r @ r) / (n - 2)
        return float(b[1] / np.sqrt((s2 * np.linalg.inv(X.T @ X))[1, 1]))
    t_obs = S[s]["t_obs"]

    def pval(phi_draws):
        tn = np.empty(len(phi_draws))
        for i, ph in enumerate(phi_draws):
            ph = float(np.clip(ph, -0.95, 0.95))
            sg = float(np.sqrt(max(1e-12, (km ** 2).mean() * (1 - ph ** 2))))
            e = rng.normal(0, sg, n + 200); x = np.zeros(n + 200)
            for j in range(1, n + 200):
                x[j] = ph * x[j - 1] + e[j]
            tn[i] = tstep(x[200:])
        return float(((tn >= t_obs).sum() + 1) / (len(tn) + 1))

    p_plain = pval(np.full(R, S[s]["phi_ols"]))
    p_corr = pval(np.full(R, S[s]["phi_corr"]))
    p_int = pval(rng.normal(S[s]["phi_corr"], S[s]["se_phi"], R))
    OUTP[s] = dict(p_phi_ols=p_plain, p_phi_corr=p_corr, p_phi_integrated=p_int,
                   survives_bonf=bool(p_int < 0.0167))
    say(f"| {s} | {p_plain:.4f} | **{p_corr:.4f}** | **{p_int:.4f}** | "
        f"**{'はい' if p_int < 0.0167 else 'いいえ'}** |")
say("")
surv = [s for s in ASSETS if OUTP[s]["survives_bonf"]]
say(f"**持続（AR1）帰無 ＋ φ バイアス補正 ＋ φ 不確実性の積分 ＋ 3 資産 Bonferroni を全部通る資産 = "
    f"{surv if surv else '**なし**'}**")
say("")
say("補足: φ̂ の SE は 0.19〜0.26 で、3 資産の φ̂（+0.30 / +0.63 / +0.68）は**互いに区別できない**。")
say("⇒ 「US500 だけ生存」は資産の性質ではなく φ̂ の推定誤差で入れ替わりうる。")
say("")
OUT["phi"] = S; OUT["pvals"] = OUTP; OUT["survivors_bonferroni"] = surv

say(f"経過 {time.time()-t0:.1f}s")
say("")
say("**安全**: 読取りと分析のみ・既存 npz のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・本番ファイル無変更。")

open(os.path.join(DATA, "rf122e_phi_bias_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf122e_phi_bias.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
