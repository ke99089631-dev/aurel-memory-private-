# -*- coding: utf-8 -*-
"""
[rf117b 反証レーン] 2026-12-17 — rf117a の続き
B0 同値（タイ）の正直な数え直し: 生の価格空間で厳密一致を数える（rf117a は 0.01 丸め＝上界）
B1 窓格子の錨: 窓は「セッション開始」に固定して敷かれている ⇒ 開場直後の跳ねが常に窓頭に来る人工物か
   - セッション内 窓番号別 / 位相ずらし / セッションごとランダム位相
B2 ★依存の時間スケール: 符号列を長さ L のブロックで置換する梯子（L=1 → L=n）。
   不足が L いくつで閉じるかで「1 ラグ（気配のバウンス）」か「数時間のレンジ束縛(H117')」かが決まる。
B3 staleness（実時間/有効手）で層別し、在/外差が残るか（c117b の枠一致で消えなかった 59% の正体）
読取専用・発注ゼロ・MT5 非接続・R 不使用。出力: data/rf117b_result.md / .json
"""
import os, json, time, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
rng = np.random.default_rng(1170117)

GAP = 12; T_SPLIT = 1577836800
ASSETS = {"XAU": "XAU_m5_close.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}

def sa_records(n):
    k = np.arange(1, n + 1, dtype=float)
    lp = (np.vectorize(math.lgamma)(2*k+1) - 2*np.vectorize(math.lgamma)(k+1) - 2*k*math.log(2.0))
    return float(np.exp(lp).sum())

def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)

def load(a, gap=GAP):
    z = np.load(os.path.join(MAC, ASSETS[a]))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]
    zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0]))
    e = np.flatnonzero(np.diff(f) != 0); rs, re = e[0::2], e[1::2]
    brk = rs[(re - rs) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    return dict(ts=ts, cl=cl, d=d, td=td, zero=zero, grp=grp, n_brk=len(brk))

def windows(D, n, phase=0):
    """phase: int（全セッション共通）または group 長の配列（セッション別）"""
    idx = np.flatnonzero(~D["zero"]); g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    ph = (phase[g] if isinstance(phase, np.ndarray) else np.full(len(g), phase, dtype=np.int64))
    pos = np.arange(len(idx)) - first - ph
    avail = (cnt[g] - ph).clip(0)
    keep = (pos >= 0) & (pos < (avail // n) * n)
    sel = idx[keep]
    if len(sel) < n: return None
    W = len(sel) // n
    X = D["d"][sel].reshape(W, n); T = D["td"][sel].reshape(W, n); I = sel.reshape(W, n)
    gg = g[keep].reshape(W, n); wg = gg[:, 0]
    wcnt = np.bincount(wg, minlength=int(wg.max()) + 1)
    widx = np.arange(W) - np.concatenate(([0], np.cumsum(wcnt)))[wg]
    return dict(X=X, I=I, t0=T[:, 0], W=W, wg=wg, widx=widx, nwin=wcnt[wg],
                raw_bars=((T[:, -1] - T[:, 0]) // 300 + 1).astype(float),
                bad_span=int((gg[:, 0] != gg[:, -1]).sum()), bad_zero=int((X == 0.0).sum()))

DD = {a: load(a) for a in ASSETS}
N = 128; TH = sa_records(N)
say(f"# [rf117b] 錨・依存スケール・staleness — {time.strftime('%Y-%m-%d %H:%M')}")
say(f"基準: XAU n={N}（c117 の看板セル）。⟨R_n⟩_SA = {TH:.4f}。")
say("")

def shuf(X, B=60):
    acc = np.zeros(len(X))
    for b in range(B):
        P = rng.random(X.shape).argsort(axis=1)
        acc += rec_count(np.take_along_axis(X, P, axis=1))
    return acc / B

# ---------------------------------------------------------------- B0 正直なタイ
say("## B0 — 同値（タイ）の正直な数え直し: **生の価格**で厳密一致を数える")
say("")
say("rf117a の A2-b は価格を 0.01 に丸めた（＝存在しないタイを作る **上界**）。金は IS で 0.01 の倍数率 9.3%・")
say("OOS で 0.2% なので実際の格子はもっと細かい。ここでは丸めずに close の厳密一致で数える。")
say("")
say("| 資産 | 時代 | W | 厳密記録 | 弱記録 `≥` | **真のタイ** | 不足 (N2−obs) | タイ/不足 |")
say("|---|---|---|---|---|---|---|---|")
B0 = {}
for a in ASSETS:
    w = windows(DD[a], N); cl = DD[a]["cl"]
    nz = shuf(w["X"])
    for era, mk in [("IS", w["t0"] < T_SPLIT), ("OOS", w["t0"] >= T_SPLIT)]:
        I = w["I"][mk]
        P = cl[I + 1]                        # 窓内の各時点の価格（生）
        P0 = cl[I[:, 0]][:, None]
        A = np.maximum.accumulate(P, axis=1)
        prev = np.empty_like(P); prev[:, 0] = P0[:, 0]; prev[:, 1:] = A[:, :-1]
        np.maximum(prev, P0, out=prev)
        rs = (P > prev).sum(axis=1).mean(); rw = (P >= prev).sum(axis=1).mean()
        short = nz[mk].mean() - rec_count(w["X"][mk]).mean()
        B0[f"{a}|{era}"] = dict(W=int(mk.sum()), strict=float(rs), weak=float(rw),
                                tie=float(rw-rs), short=float(short))
        say(f"| {a} | {era} | {int(mk.sum()):,} | {rs:.3f} | {rw:.3f} | **{rw-rs:.3f}** | {short:.3f} | "
            f"{(rw-rs)/short:.3f} |")
R["B0_tie"] = B0
say("")

# ---------------------------------------------------------------- B1 錨
say("## B1 — 窓格子の「錨」: 窓はセッション開始に固定して敷かれている")
say("")
say("c117 の `windows()` は各セッションの**先頭から** n 個ずつ敷く。セッション先頭 = 1 時間以上の flat 明け")
say("＝ **開場/再開直後の跳ね**が必ず窓の頭に来る。大きい手が窓の前半にあると、走行最高値が早く高くなり")
say("記録は機械的に減る。これが効いているなら看板は「市場の構造」ではなく「窓の敷き方」。")
say("")
w = windows(DD["XAU"], N)
r = rec_count(w["X"]).astype(float); nz = shuf(w["X"])
say("### B1-a セッション内の窓番号別（0 = 開場直後）")
say("| 時代 | 窓番号 | W | R̄_obs | R̄_N2 | obs/N2 |")
say("|---|---|---|---|---|---|")
B1a = {}
for era, mk in [("IS", w["t0"] < T_SPLIT), ("OOS", w["t0"] >= T_SPLIT)]:
    for lab, sub in [("0", w["widx"] == 0), ("1", w["widx"] == 1), ("≥2", w["widx"] >= 2)]:
        m = mk & sub
        if m.sum() < 30: continue
        B1a[f"{era}|{lab}"] = dict(W=int(m.sum()), obs=float(r[m].mean()), n2=float(nz[m].mean()),
                                   ratio=float(r[m].mean()/nz[m].mean()))
        say(f"| {era} | {lab} | {int(m.sum()):,} | {r[m].mean():.3f} | {nz[m].mean():.3f} | "
            f"**{r[m].mean()/nz[m].mean():.4f}** |")
R["B1a_widx"] = B1a
say("")
say("### B1-b 位相ずらし（窓格子をセッション頭から ph 手ずらす）＋セッション別ランダム位相")
say("| 位相 | W(IS) | obs/N2 (IS) | W(OOS) | obs/N2 (OOS) | 在外差 |")
say("|---|---|---|---|---|---|")
B1b = {}
cases = [("0", 0), ("n/4=32", 32), ("n/2=64", 64), ("3n/4=96", 96)]
ng = DD["XAU"]["grp"][-1] + 1
for lab, ph in cases + [("random", None)]:
    if ph is None:
        phs = rng.integers(0, N, ng).astype(np.int64)
        ww = windows(DD["XAU"], N, phase=phs)
    else:
        ww = windows(DD["XAU"], N, phase=ph)
    rr = rec_count(ww["X"]).astype(float); zz = shuf(ww["X"])
    row = {}
    for era, mk in [("IS", ww["t0"] < T_SPLIT), ("OOS", ww["t0"] >= T_SPLIT)]:
        row[era] = dict(W=int(mk.sum()), ratio=float(rr[mk].mean()/zz[mk].mean()))
    B1b[lab] = row
    say(f"| {lab} | {row['IS']['W']:,} | **{row['IS']['ratio']:.4f}** | {row['OOS']['W']:,} | "
        f"{row['OOS']['ratio']:.4f} | {row['OOS']['ratio']-row['IS']['ratio']:+.4f} |")
R["B1b_phase"] = B1b
say("")

# ---------------------------------------------------------------- B2 依存の時間スケール
say("## B2 — ★依存の時間スケール: 符号列をブロック長 L で置換する梯子")
say("")
say("手続き: **|Δ| は位置に固定**したまま、観測**符号列**を長さ L のブロックに切って並べ替える。")
say("`L=1` = 符号を 1 個ずつ置換（依存ゼロ）／`L=n` = 観測そのもの。")
say("不足が閉じる L が、依存の**時間スケール**。金の有効手は 1 手 ≈ "
    f"{1/(1-DD['XAU']['zero'].mean())*5:.1f} 分なので、L=8 ≈ 1 時間。")
say("")
def sign_block_perm(X, Lb, B=40):
    """|Δ| を固定し、符号列を長さ Lb のブロック単位で置換"""
    W, n = X.shape
    aX = np.abs(X); sg = np.sign(X)
    nb = n // Lb
    acc = np.zeros(W)
    for b in range(B):
        P = rng.random((W, nb)).argsort(axis=1)
        s2 = sg[:, :nb*Lb].reshape(W, nb, Lb)
        s2 = np.take_along_axis(s2, P[:, :, None], axis=1).reshape(W, nb*Lb)
        if nb*Lb < n: s2 = np.concatenate([s2, sg[:, nb*Lb:]], axis=1)
        acc += rec_count(aX * s2)
    return acc / B
say("| 時代 | L (有効手) | ≈分 | R̄ | obs との差 | **不足の回復率** |")
say("|---|---|---|---|---|---|")
B2 = {}
mins = 5/(1-DD['XAU']['zero'].mean())
for era, mk in [("IS", w["t0"] < T_SPLIT), ("OOS", w["t0"] >= T_SPLIT)]:
    Xm = w["X"][mk]; r_obs = rec_count(Xm).mean()
    base = None; rows = []
    for Lb in [1, 2, 4, 8, 16, 32, 64, 128]:
        v = sign_block_perm(Xm, Lb).mean() if Lb < N else float(r_obs)
        rows.append((Lb, v))
    base = rows[0][1]                                   # L=1（依存ゼロ）
    gap = base - r_obs
    for Lb, v in rows:
        rec = (base - v) / gap if gap else float("nan")
        B2[f"{era}|{Lb}"] = dict(R=float(v), recovered=float(rec))
        say(f"| {era} | {Lb} | {Lb*mins:.0f} | {v:.3f} | {v-r_obs:+.3f} | **{rec:.3f}** |")
R["B2_blockL"] = B2
say("")
say("### B2-b 符号の自己相関（同符号率 − 0.5）: lag 1..24")
say("| 時代 | " + " | ".join(f"l{l}" for l in [1,2,3,4,6,8,12,16,24]) + " |")
say("|---|" + "---|"*9)
AC = {}
for era, mk in [("IS", w["t0"] < T_SPLIT), ("OOS", w["t0"] >= T_SPLIT)]:
    sg = np.sign(w["X"][mk]); vals = []
    for l in [1,2,3,4,6,8,12,16,24]:
        c = float((sg[:, :-l] * sg[:, l:]).mean())
        AC[f"{era}|{l}"] = c; vals.append(f"{c:+.4f}")
    say(f"| {era} | " + " | ".join(vals) + " |")
R["B2b_signac"] = AC
say("")

# ---------------------------------------------------------------- B3 staleness 層別
say("## B3 — staleness 層別（窓の実時間 bar 数 / n）: 在/外差は「配信密度」で説明されるか")
say("")
st = w["raw_bars"] / N
say(f"- staleness 中央値: IS {np.median(st[w['t0']<T_SPLIT]):.3f} / OOS {np.median(st[w['t0']>=T_SPLIT]):.3f}")
qs = np.quantile(st, [0, .2, .4, .6, .8, 1.0])
say("")
say("| staleness 帯 | W(IS) | obs/N2 (IS) | W(OOS) | obs/N2 (OOS) | 在外差 |")
say("|---|---|---|---|---|---|")
B3 = {}
for i in range(5):
    lo, hi = qs[i], qs[i+1]
    band = (st >= lo) & (st <= hi if i == 4 else st < hi)
    row = {}
    for era, mk in [("IS", w["t0"] < T_SPLIT), ("OOS", w["t0"] >= T_SPLIT)]:
        m = mk & band
        row[era] = dict(W=int(m.sum()),
                        ratio=float(r[m].mean()/nz[m].mean()) if m.sum() >= 30 else float("nan"))
    B3[f"{lo:.2f}-{hi:.2f}"] = row
    say(f"| {lo:.2f}–{hi:.2f} | {row['IS']['W']:,} | {row['IS']['ratio']:.4f} | {row['OOS']['W']:,} | "
        f"{row['OOS']['ratio']:.4f} | {row['OOS']['ratio']-row['IS']['ratio']:+.4f} |")
R["B3_stale"] = B3
# 共通支持域（両時代に十分な W がある帯）で再集計
ok = (st >= qs[1]) & (st < qs[4])
agg = {}
for era, mk in [("IS", w["t0"] < T_SPLIT), ("OOS", w["t0"] >= T_SPLIT)]:
    m = mk & ok
    agg[era] = float(r[m].mean()/nz[m].mean())
say(f"\n- **共通支持域（staleness 20〜80%ile）で再集計**: IS {agg['IS']:.4f} / OOS {agg['OOS']:.4f} ⇒ "
    f"差 **{agg['OOS']-agg['IS']:+.4f}**（全体 {B1b['0']['OOS']['ratio']-B1b['0']['IS']['ratio']:+.4f}）")
R["B3_common"] = agg

say(f"\n---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存キャッシュの読みのみ・R 不使用・書込は AUREL_RESEARCH 配下のみ。")
open(os.path.join(DATA, "rf117b_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(R, open(os.path.join(DATA, "rf117b_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
