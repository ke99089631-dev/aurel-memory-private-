# -*- coding: utf-8 -*-
"""
[c134b] 2026-12-23 cycle134 — 事前固定 C/P3（前向き 1 期先予測）＋ 主表で壊れた 2 つの道具の診断。
  (1) P3: walk-forward（拡大窓・学習は過去のみ・**因果**な trailing MA のみ使用）で AR(1) が MA12 を超えるか。
  (2) 診断 D1: 主表の split-half R が指数で **負（SB 補正で −2.8〜−4.6 ＝ 不可能値）**。
      奇/偶 分割が**セッション内の窓位置**と alias しているのでは? ランダム分割と比べて決める（散文でなくコードで）。
  (3) 診断 D2: P2 の `ac6/ac1^6` は ac1 が小さいと発散する**私の設計ミス**。生の ac(k) を k=1..8 で出し直す（繕わず記録）。
既存 npz / c134 の delta キャッシュのみ。新規 scan ゼロ・R(損益) 不使用・発注ゼロ。
出力: data/c134b_forward.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}

GAP = 12; N_WIN = 128; MIN_W = 20; MA = 13
T2020 = 1577836800; T2023 = 1672531200
ASSETS = ["XAU", "US500", "US100"]
FILES = {"XAU": "XAU_m5_close.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}


def ac(v, k=1):
    v = np.asarray(v, float)
    if len(v) < k + 8: return np.nan
    a, b = v[:-k], v[k:]
    if a.std() == 0 or b.std() == 0: return np.nan
    return float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std()))


def trend_ma(ser, w=MA):
    n = len(ser); h = w // 2; out = np.empty(n)
    for i in range(n):
        lo, hi = max(0, i - h), min(n, i + h + 1)
        out[i] = ser[lo:hi].mean()
    return out


# ---- c134 の delta キャッシュを読む（再計算しない） ----
Z = np.load(os.path.join(DATA, "c134_delta_cache.npz"))
CA = {a: dict(delta=Z[f"{a}_delta"], t0=Z[f"{a}_t0"]) for a in ASSETS}

say("# [c134b] P3 前向き予測 ＋ 壊れた 2 つの道具の診断 — " + time.strftime('%Y-%m-%d %H:%M'))
say("")
say("c134 の delta キャッシュを再利用（再計算なし）。既存 npz のみ・新規 scan ゼロ。")
say("")

# ===================== (1) P3: walk-forward =====================
say("## P3 — walk-forward 1 期先予測（拡大窓・学習は過去のみ・因果な trailing 量だけ使用）")
say("")
say("`skill = 1 − MSE_model / MSE_MA12`（> 0 でベースライン超え）。MA12 ＝ 直近 12 か月の trailing 平均 ＝ 『トレンド追随』。")
say("")
say("| 資産 | 評価期間 | 予測回数 | MSE(MA12) | skill(RW) | **skill(AR1)** | skill(過去全平均) | P3? |")
say("|---|---|---|---|---|---|---|---|")
FWD = {}
for a in ASSETS:
    C = CA[a]
    mo = np.asarray(C["t0"], dtype="datetime64[s]").astype("datetime64[M]").astype(int)
    um = np.unique(mo); ser = []; keys = []
    for k in um:
        s = (mo == k)
        if s.sum() >= MIN_W:
            ser.append(float(C["delta"][s].mean())); keys.append(int(k))
    ser = np.asarray(ser); keys = np.asarray(keys)
    # 評価窓: XAU は 2020+ を外、指数は 2023+ を外'（主表と同じ分割）
    cut = np.datetime64("2020-01", "M").astype(int) if a == "XAU" else np.datetime64("2023-01", "M").astype(int)
    lab = "OOS 2020-2026H1" if a == "XAU" else "OOS' 2023-2026H1"
    P = {m: [] for m in ("rw", "ma12", "ar1", "pm")}; Y = []
    for i in range(24, len(ser) - 1):
        if keys[i + 1] < cut: continue           # 学習は過去のみ・評価は外のみ
        past = ser[:i + 1]
        x, y = past[:-1], past[1:]
        if x.std() > 0:
            b1 = float(((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum())
            b0 = float(y.mean() - b1 * x.mean())
        else:
            b1, b0 = 0.0, float(y.mean())
        P["rw"].append(past[-1]); P["ma12"].append(float(past[-12:].mean()))
        P["ar1"].append(b0 + b1 * past[-1]); P["pm"].append(float(past.mean()))
        Y.append(ser[i + 1])
    Y = np.asarray(Y)
    if len(Y) < 12:
        say(f"| {a} | {lab} | {len(Y)} | — | — | — | — | n/a(回数不足) |"); continue
    mse = {m: float(np.mean((np.asarray(v) - Y) ** 2)) for m, v in P.items()}
    sk = {m: 1 - mse[m] / mse["ma12"] for m in mse}
    FWD[f"{a}|{lab}"] = dict(n=int(len(Y)), mse=mse, skill=sk, p3=bool(sk["ar1"] > 0))
    say(f"| {a} | {lab} | {len(Y)} | {mse['ma12']:.4f} | {sk['rw']:+.3f} | **{sk['ar1']:+.3f}** | "
        f"{sk['pm']:+.3f} | {'HIT' if sk['ar1'] > 0 else 'MISS'} |")
RES["P3_forward"] = FWD
say("")

# ===================== (2) 診断 D1: split-half が壊れた理由 =====================
say("## 診断 D1 — 主表の split-half R が指数で負（SB 補正 −2.8〜−4.6 ＝ 相関係数として不可能）。原因はどちらか")
say("")
say("仮説: **奇/偶 分割がセッション内の窓位置と alias**（c132: 位置 0 の |D| は 1 桁大きい）。")
say("1 セッション = 2 窓の月が多いなら、奇 ≡ 位置0 / 偶 ≡ 位置1 になり、2 つの半分は**別の量**を測る。")
say("検定: 同じ月を **ランダム分割**（50 反復・固定 seed）した R と比べる。alias なら ランダム分割の方が明確に高い。")
say("")


def load_pos(a):
    """窓ごとの『セッション内の位置』を復元（c133 と同じ窓作り）。"""
    z = np.load(os.path.join(MAC, FILES[a]))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0]))
    e = np.flatnonzero(np.diff(f) != 0); rs, re = e[0::2], e[1::2]
    brk = rs[(re - rs) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    keep = (np.arange(len(idx)) - first) < (cnt[g] // N_WIN) * N_WIN
    sel = idx[keep]; W = len(sel) // N_WIN
    gw = grp[sel].reshape(W, N_WIN)[:, 0]
    pos = np.zeros(W, dtype=np.int64)
    chg = np.flatnonzero(np.diff(gw) != 0) + 1
    starts = np.concatenate(([0], chg))
    for s, e2 in zip(starts, np.concatenate((chg, [W]))):
        pos[s:e2] = np.arange(e2 - s)
    return pos, gw


def sb(r):
    return (2 * r / (1 + r)) if (r == r and r > -0.999) else np.nan


say("| 資産 | 期間 | 月数 | **奇/偶 R(SB)** | **ランダム分割 R(SB)** | セッションあたり窓数 中央値 | 位置0 の割合 |")
say("|---|---|---|---|---|---|---|")
D1 = {}
for a in ASSETS:
    C = CA[a]; pos, gw = load_pos(a)
    assert len(pos) == len(C["delta"]), f"{a}: 窓数不一致 {len(pos)} vs {len(C['delta'])}"
    mo = np.asarray(C["t0"], dtype="datetime64[s]").astype("datetime64[M]").astype(int)
    eras = ([("IS 2010-2019", C["t0"] < T2020), ("OOS 2020-2026H1", C["t0"] >= T2020)] if a == "XAU"
            else [("IS' 2020-2022", (C["t0"] >= T2020) & (C["t0"] < T2023)), ("OOS' 2023-2026H1", C["t0"] >= T2023)])
    for name, m in eras:
        um = np.unique(mo[m]); ks = [k for k in um if (m & (mo == k)).sum() >= MIN_W]
        if len(ks) < 8: continue
        oe = []; rnd = []
        rg = np.random.default_rng(424242)
        for k in ks:
            v = C["delta"][m & (mo == k)]
            oe.append((v[0::2].mean(), v[1::2].mean()))
        oe = np.asarray(oe)
        r_oe = float(np.corrcoef(oe[:, 0], oe[:, 1])[0, 1])
        rr = []
        for _ in range(50):
            h = []
            for k in ks:
                v = C["delta"][m & (mo == k)]
                p = rg.permutation(len(v)); half = len(v) // 2
                h.append((v[p[:half]].mean(), v[p[half:2 * half]].mean()))
            h = np.asarray(h)
            rr.append(float(np.corrcoef(h[:, 0], h[:, 1])[0, 1]))
        r_rn = float(np.mean(rr))
        spw = float(np.median(np.bincount(gw[m])[np.bincount(gw[m]) > 0]))
        p0 = float((pos[m] == 0).mean())
        D1[f"{a}|{name}"] = dict(months=len(ks), r_oe=r_oe, sb_oe=float(sb(r_oe)),
                                 r_rand=r_rn, sb_rand=float(sb(r_rn)),
                                 win_per_session_med=spw, frac_pos0=p0)
        say(f"| {a} | {name} | {len(ks)} | {sb(r_oe):+.3f} | **{sb(r_rn):+.3f}** | {spw:.0f} | {p0:.0%} |")
RES["D1_reliability"] = D1
say("")

# ===================== (3) 診断 D2: P2 の統計量を繕わず出し直す =====================
say("## 診断 D2 — P2 `ac6/ac1^6` は ac1≈0 で発散する**私の設計ミス**。繕わず、生の ACF を出し直す")
say("")
say("| 資産 | 期間 | ac1 | ac2 | ac3 | ac4 | ac6 | ac8 |（すべて MA13 残差）")
say("|---|---|---|---|---|---|---|---|")
D2 = {}
for a in ASSETS:
    C = CA[a]
    mo = np.asarray(C["t0"], dtype="datetime64[s]").astype("datetime64[M]").astype(int)
    eras = ([("IS 2010-2019", C["t0"] < T2020), ("OOS 2020-2026H1", C["t0"] >= T2020)] if a == "XAU"
            else [("IS' 2020-2022", (C["t0"] >= T2020) & (C["t0"] < T2023)), ("OOS' 2023-2026H1", C["t0"] >= T2023)])
    for name, m in eras:
        um = np.unique(mo[m]); ser = np.asarray([float(C["delta"][m & (mo == k)].mean())
                                                 for k in um if (m & (mo == k)).sum() >= MIN_W])
        if len(ser) < 16: continue
        r = ser - trend_ma(ser)
        row = {f"ac{k}": ac(r, k) for k in (1, 2, 3, 4, 6, 8)}
        D2[f"{a}|{name}"] = row
        say(f"| {a} | {name} | " + " | ".join((f"{row[f'ac{k}']:+.3f}" if row[f'ac{k}'] == row[f'ac{k}'] else "n/a")
                                              for k in (1, 2, 3, 4, 6, 8)) + " |")
RES["D2_acf"] = D2
say("")
say("**読み方の注意**: MA13 を抜いた残差の ACF は、フィルタ自身が ~13 か月で負の肩を作る。")
say("絶対値でなく『帰無（主表の再推定置換帯）との差』だけが解釈可能。")
say("")

say(f"---\n経過 {time.time()-T0:.1f}s / 発注ゼロ・MT5 非接続・既存キャッシュのみ・新規 scan ゼロ・R(損益) 不使用。")
open(os.path.join(DATA, "c134b_forward.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "c134b_forward.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
