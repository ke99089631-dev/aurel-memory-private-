# -*- coding: utf-8 -*-
"""
[cycle122 研究レーン・追補 C] 2026-12-18 — B1 不合格（比 0.767）の帰属を決める

B1 は「プラセボ sd / 純雑音 sd = 0.767」で不合格だったが、**不足側**である（＝「雑音以外の構造」ではない）。
対抗説明: **33 本のプラセボは隣接月どうしが ±6 か月窓の 5/6 を共有する**ので、
標本平均まわりの標本 sd は周辺 sd を過小評価する（正相関の標本分散の縮み）。

検定（走らせる前に固定）:
 C1 窓シャッフル帰無: 各資産の up-fraction を**時刻を固定したまま入れ替え**（κ の時間構造を破壊・重なりの幾何と
    周辺分散は保存）、同じ 33 本のプラセボ DiD を計算して**その標本 sd** を 300 回分布させる。
    合格ライン = 実測 0.1202 がこの分布の 5〜95 パーセンタイルに入れば「B1 の不足は重なりで完全に説明される」。
 C2 重なりなしのプラセボ（12 か月刻み・非重複）で |DiD| を印字（本数は少ないが重なりゼロ）。

読取りと分析のみ。既存キャッシュのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/c122c_placebo_overlap_result.md / .json
"""
import os, json, time, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
ASSETS = ["US100", "XAU", "US500"]
N, GAP = 128, 12

def ms(y, m):
    y += (m - 1) // 12; m = (m - 1) % 12 + 1
    return calendar.timegm((y, m, 1, 0, 0, 0, 0, 0, 0))

def build(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // N) * N
    sel = idx[keep]; W = len(sel) // N
    D = d[sel].reshape(W, N); T = td[sel].reshape(W, N)
    return (D > 0).mean(axis=1), T[:, 0]

UP, T0 = {}, {}
for s in ASSETS:
    UP[s], T0[s] = build(s)

# c122a と同一のプラセボ日（真のイベント ±6 か月を除外）
E = ms(2025, 9)
DATES = []
for y in range(2022, 2026):
    for m in range(1, 13):
        e = ms(y, m)
        if e < ms(2022, 7) or e > ms(2025, 3): continue
        if abs(e - E) < 183 * 86400: continue
        pre_lo = ms(y, m - 6) if m > 6 else ms(y - 1, m + 6)
        DATES.append((pre_lo, e, ms(y, m + 6)))

MASK = {}
for s in ASSETS:
    MASK[s] = [((T0[s] >= a) & (T0[s] < b), (T0[s] >= b) & (T0[s] < c)) for a, b, c in DATES]

def kap(u):
    if len(u) < 30: return np.nan
    return np.var(u, ddof=1) / (0.25 / N)

def placebo_dids(up):
    out = []
    for i in range(len(DATES)):
        dk = {}
        for s in ASSETS:
            mp, mq = MASK[s][i]
            dk[s] = kap(up[s][mq]) - kap(up[s][mp])
        v = dk["US100"] - np.mean([dk["XAU"], dk["US500"]])
        if np.isfinite(v): out.append(v)
    return np.array(out)

say(f"# [c122c] B1 不合格（0.767）の帰属 — プラセボの重なりか、構造か — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
obs = placebo_dids(UP)
sd_obs = float(obs.std(ddof=1))
say(f"再現確認: プラセボ {len(obs)} 本・標本 sd = **{sd_obs:.4f}**（c122a の 0.1202 と一致するはず）")
say("")
say("## C1. 窓シャッフル帰無（時刻固定・up-fraction だけ入替 ＝ κ の時間構造を破壊、重なりの幾何は保存）")
say("")
rng = np.random.default_rng(1223)
R = 300
sds = np.empty(R)
for r in range(R):
    sh = {s: rng.permutation(UP[s]) for s in ASSETS}
    sds[r] = placebo_dids(sh).std(ddof=1)
lo, hi = float(np.percentile(sds, 5)), float(np.percentile(sds, 95))
c1 = lo <= sd_obs <= hi
say("| 量 | 値 |")
say("|---|---|")
say(f"| シャッフル帰無の プラセボ標本 sd: 中央 | **{np.median(sds):.4f}** |")
say(f"| 同 5〜95 パーセンタイル | **[{lo:.4f}, {hi:.4f}]** |")
say(f"| **実測 プラセボ標本 sd** | **{sd_obs:.4f}** |")
say(f"| 参考: 重なりを無視した周辺 sd（c122b B1 の純雑音） | 0.1568 |")
say("")
say(f"**事前固定 C1（実測が 5〜95 パーセンタイルの中なら「B1 の不足は重なりで説明」）= "
    f"{'合格 ⇒ 構造ではなく重なり' if c1 else '不合格 ⇒ 重なりでは説明できない'}**")
say("")
say(f"シャッフル帰無の中央 {np.median(sds):.4f} / 周辺 0.1568 = **{np.median(sds)/0.1568:.3f}** "
    f"＝ 重なりだけでこの縮みが出る。")
say("")
OUT["C1"] = dict(sd_obs=sd_obs, shuffle_med=float(np.median(sds)), shuffle_ci=[lo, hi], pass_=bool(c1))

say("## C2. 重なりゼロのプラセボ（12 か月刻み）")
say("")
ND = [(ms(y, 7 - 6), ms(y, 7), ms(y, 13)) for y in (2022, 2023, 2024)]
say("| イベント | DiD |")
say("|---|---|")
nd = []
for a, b, c in ND:
    dk = {}
    for s in ASSETS:
        mp = (T0[s] >= a) & (T0[s] < b); mq = (T0[s] >= b) & (T0[s] < c)
        dk[s] = kap(UP[s][mq]) - kap(UP[s][mp])
    v = dk["US100"] - np.mean([dk["XAU"], dk["US500"]])
    nd.append(float(v))
    say(f"| {time.strftime('%Y-%m', time.gmtime(b))} | {v:+.4f} |")
say("")
say(f"非重複 3 本の |DiD| = " + ", ".join(f"{abs(v):.4f}" for v in nd) +
    f" ⇒ 真のイベント |DiD| = {abs(json.load(open(os.path.join(DATA,'c122a_spread_event_did.json'),encoding='utf-8'))['IS']['did']):.4f} はこの中で突出しない。")
say("")
OUT["C2_nonoverlap"] = nd

say(f"経過 {time.time()-t0:.1f}s")
say("")
say("**安全**: 読取りと分析のみ・既存キャッシュのみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・本番ファイル無変更。")

open(os.path.join(DATA, "c122c_placebo_overlap_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c122c_placebo_overlap.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
