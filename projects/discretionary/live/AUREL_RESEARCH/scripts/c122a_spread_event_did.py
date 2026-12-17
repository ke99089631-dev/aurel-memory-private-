# -*- coding: utf-8 -*-
"""
[cycle122 研究レーン] 2026-12-18 — H122-A' : 「広いスプレッド ⇒ 低 κ」を検出力のある自然実験で直接当てる
事前固定 = data/c122_prereg.md（数字を見る前に保存済み・閾値変更禁止）

イベント = 2025-09-01（rf121e がスプレッド系列**のみ**から同定・κ を見ずに決まった日付）
処置 = US100（スプレッド −67%）/ 対照 = XAU, US500（同一暦日）
主判定 = DiD = Δκ_US100 − mean(Δκ_XAU, Δκ_US500)

読取りと分析のみ。既存キャッシュのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/c122a_spread_event_did_result.md / .json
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
TREAT, CTRL = "US100", ["XAU", "US500"]

def ms(y, m):
    y += (m - 1) // 12; m = (m - 1) % 12 + 1
    return calendar.timegm((y, m, 1, 0, 0, 0, 0, 0, 0))

E = ms(2025, 9)   # 事前固定・変更禁止

_RAW = {}
def raw(sym):
    if sym not in _RAW:
        z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
        _RAW[sym] = (z["ts"].astype(np.int64), z["close"].astype(float))
    return _RAW[sym]

_W = {}
def build(sym, n=128, gap=12):
    """c119-c121 と同一の窓構成（零足 gap 連でセッション分割・非零 bar を n 本ずつ）"""
    key = (sym, n, gap)
    if key in _W: return _W[key]
    ts, cl = raw(sym)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    D = d[sel].reshape(W, n); T = td[sel].reshape(W, n)
    gg = grp[sel][::n]
    seq = np.zeros(W, dtype=np.int64)
    for i in range(1, W):
        seq[i] = seq[i - 1] + 1 if gg[i] == gg[i - 1] else 0
    r = dict(up=(D > 0).mean(axis=1), t0=T[:, 0], sess=gg, seq=seq, n=n, W=W)
    _W[key] = r
    return r


def kap(u, n):
    if len(u) < 30: return float("nan")
    return float(np.var(u, ddof=1)) / (0.25 / n)


def pick(b, lo, hi):
    return (b["t0"] >= lo) & (b["t0"] < hi)


def dkap(sym, pre, post, n=128):
    b = build(sym, n)
    mp, mq = pick(b, *pre), pick(b, *post)
    kp, kq = kap(b["up"][mp], n), kap(b["up"][mq], n)
    return kq - kp, kp, kq, int(mp.sum()), int(mq.sum())


def did(pre, post, n=128):
    r = {}
    for s in ASSETS:
        r[s] = dkap(s, pre, post, n)
    dt = r[TREAT][0]
    dc = [r[c][0] for c in CTRL]
    return dt - float(np.mean(dc)), r


# ---------- セッション・ブロック ブートストラップ ----------
def sess_groups(sym, lo, hi, n=128):
    b = build(sym, n); m = pick(b, lo, hi)
    u = b["up"][m]; s = b["sess"][m]
    o = np.argsort(s, kind="stable"); u = u[o]; s = s[o]
    cut = np.flatnonzero(np.diff(s)) + 1
    return np.split(u, cut)


def boot_did(pre, post, n=128, B=2000, seed=122):
    rng = np.random.default_rng(seed)
    G = {}
    for s in ASSETS:
        G[(s, 0)] = sess_groups(s, *pre, n); G[(s, 1)] = sess_groups(s, *post, n)
    out = np.empty(B)
    for b in range(B):
        k = {}
        for key, gl in G.items():
            S = len(gl)
            ii = rng.integers(0, S, S)
            k[key] = kap(np.concatenate([gl[i] for i in ii]), n)
        dt = k[(TREAT, 1)] - k[(TREAT, 0)]
        dc = np.mean([k[(c, 1)] - k[(c, 0)] for c in CTRL])
        out[b] = dt - dc
    return out


say(f"# [c122a] H122-A' — スプレッド段差 2025-09 の事象研究（DiD）— {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定 `data/c122_prereg.md`。**イベント日 2025-09-01 は rf121e がスプレッド系列のみから同定（κ 未参照）。**")
say("")

IS_PRE, IS_POST = (ms(2025, 3), ms(2025, 9)), (ms(2025, 9), ms(2026, 3))
OOS_PRE, OOS_POST = (ms(2024, 9), ms(2025, 3)), (ms(2026, 3), ms(2026, 7))

# ---------- A8: 構成の釣り合い（先に印字・結果に依存しない） ----------
say("## A8. 構成の釣り合い（pre/post・N=128）")
say("")
say("| 資産 | 窓 pre | 窓 post | hour 構成 L1 距離 | seq0 比 pre | seq0 比 post |")
say("|---|---|---|---|---|---|")
BAL = {}
for s in ASSETS:
    b = build(s, 128)
    mp, mq = pick(b, *IS_PRE), pick(b, *IS_POST)
    hp = np.bincount((b["t0"][mp] // 3600) % 24, minlength=24).astype(float); hp /= max(hp.sum(), 1)
    hq = np.bincount((b["t0"][mq] // 3600) % 24, minlength=24).astype(float); hq /= max(hq.sum(), 1)
    l1 = float(np.abs(hp - hq).sum())
    z0p = float((b["seq"][mp] == 0).mean()); z0q = float((b["seq"][mq] == 0).mean())
    BAL[s] = dict(w_pre=int(mp.sum()), w_post=int(mq.sum()), hour_l1=l1, seq0_pre=z0p, seq0_post=z0q)
    say(f"| {s} | {int(mp.sum())} | {int(mq.sum())} | {l1:.4f} | {z0p:.3f} | {z0q:.3f} |")
say("")
say(f"**事前固定 A8 = hour 構成 L1 > 0.20 で「揃っていない」。** 判定: " +
    ", ".join(f"{s} {'NG' if BAL[s]['hour_l1'] > 0.20 else 'OK'}" for s in ASSETS))
say("")
OUT["A8_balance"] = BAL

# ---------- A7: 対抗仮説（配信仕様）の直接検査 ----------
say("## A7. ★対抗仮説の直接検査 — 2025-09 に動いたのは実効コストか配信仕様か")
say("")
zs = np.load(os.path.join(MAC, "US100_m5_spread.npz"))
sts = zs["ts"].astype(np.int64); smed = zs["sp_med"].astype(float); nop = zs["n_open"].astype(float)
SPR = {}
say("| 期間 | 有効 bar | 中央 | 平均 | 相異値数 | 最頻値 | 最頻シェア | n_open 中央 |")
say("|---|---|---|---|---|---|---|---|")
for lab, (lo, hi) in [("IS pre 2025-03..08", IS_PRE), ("IS post 2025-09..2026-02", IS_POST),
                      ("OOS pre 2024-09..2025-02", OOS_PRE), ("OOS post 2026-03..06", OOS_POST)]:
    m = (sts >= lo) & (sts < hi) & (nop > 0) & np.isfinite(smed)
    v = smed[m]
    if len(v) == 0:
        say(f"| {lab} | 0 | - | - | - | - | - | - |"); continue
    vv, cc = np.unique(np.round(v, 3), return_counts=True)
    mode = float(vv[np.argmax(cc)]); share = float(cc.max() / cc.sum())
    SPR[lab] = dict(nbar=int(len(v)), med=float(np.median(v)), mean=float(v.mean()),
                    nuniq=int(len(vv)), mode=mode, mode_share=share, nopen_med=float(np.median(nop[m])))
    say(f"| {lab} | {len(v)} | {np.median(v):.3f} | {v.mean():.3f} | {len(vv)} | {mode:.3f} | {share:.3f} | {np.median(nop[m]):.1f} |")
OUT["A7_spread"] = SPR
a7_fire = (SPR.get("IS post 2025-09..2026-02", {}).get("nuniq", 99) < 10 or
           SPR.get("IS post 2025-09..2026-02", {}).get("mode_share", 0) > 0.80) and not (
           SPR.get("IS pre 2025-03..08", {}).get("nuniq", 99) < 10 or
           SPR.get("IS pre 2025-03..08", {}).get("mode_share", 0) > 0.80)
say("")
say(f"**事前固定 A7 判定 = {'FIRED（処置の同定が未解決・支持を 1 段下げる）' if a7_fire else '不発'}**")
say("")
OUT["A7_fired"] = bool(a7_fire)

# ---------- 主判定 ----------
say("## A1/A2. 主判定 — IS（±6 か月・N=128）")
say("")
d_is, r_is = did(IS_PRE, IS_POST, 128)
say("| 資産 | 役割 | κ(pre) | κ(post) | Δκ | 窓 pre | 窓 post |")
say("|---|---|---|---|---|---|---|")
for s in ASSETS:
    dk, kp, kq, wp, wq = r_is[s]
    say(f"| {s} | {'**処置**' if s == TREAT else '対照'} | {kp:.4f} | {kq:.4f} | **{dk:+.4f}** | {wp} | {wq} |")
say("")
say(f"**ベースライン B0（対照なしの前後差）= Δκ_US100 {r_is[TREAT][0]:+.4f}**")
say(f"**DiD(IS) = {d_is:+.4f}**（= Δκ_US100 − mean(Δκ_XAU, Δκ_US500)）")
say("")
bd = boot_did(IS_PRE, IS_POST, 128, B=2000, seed=122)
lo90, hi90 = float(np.percentile(bd, 5)), float(np.percentile(bd, 95))
half = (hi90 - lo90) / 2
say(f"セッション・ブロック ブート（B=2000）: **90%CI [{lo90:+.4f}, {hi90:+.4f}]**・半幅 **{half:.4f}**・"
    f"0 を含む = {'はい' if lo90 <= 0 <= hi90 else 'いいえ'}")
say("")
OUT["IS"] = dict(did=d_is, per_asset={s: dict(dk=r_is[s][0], k_pre=r_is[s][1], k_post=r_is[s][2],
                                             w_pre=r_is[s][3], w_post=r_is[s][4]) for s in ASSETS},
                 ci90=[lo90, hi90], half_width=half)

a1 = r_is[TREAT][0] > 0
if d_is > 0 and lo90 > 0: a2 = "支持"
elif d_is < 0 and hi90 < 0: a2 = "符号つき反証"
else: a2 = "inconclusive"
a5 = half > 0.10
say(f"**A1（方向）= {'合格' if a1 else '不合格（Δκ_US100 ≤ 0）'}** / **A2 = {a2}** / "
    f"**A5（検出力）= {'検出力不足（半幅 > 0.10）' if a5 else '十分（半幅 ≤ 0.10）'}**")
say("")

# ---------- A6: N 感度 ----------
say("## A6. N 感度（N=64・GAP=12）")
say("")
d_is64, r64 = did(IS_PRE, IS_POST, 64)
say("| 資産 | κ(pre) | κ(post) | Δκ | 窓 pre | 窓 post |")
say("|---|---|---|---|---|---|")
for s in ASSETS:
    dk, kp, kq, wp, wq = r64[s]
    say(f"| {s} | {kp:.4f} | {kq:.4f} | {dk:+.4f} | {wp} | {wq} |")
say("")
a6 = (np.sign(d_is64) == np.sign(d_is))
say(f"**DiD(IS, N=64) = {d_is64:+.4f}** ⇒ A6 符号一致 = **{'はい' if a6 else 'いいえ（N=128 固有）'}**")
say("")
OUT["A6_n64"] = dict(did=d_is64, per_asset={s: r64[s][0] for s in ASSETS}, sign_match=bool(a6))

# ---------- A4: OOS ----------
say("## A4. OOS（外輪・IS と bar の重複ゼロ）")
say("")
d_oos, r_oos = did(OOS_PRE, OOS_POST, 128)
say("| 資産 | κ(pre 2024-09..2025-02) | κ(post 2026-03..06) | Δκ | 窓 pre | 窓 post |")
say("|---|---|---|---|---|---|")
for s in ASSETS:
    dk, kp, kq, wp, wq = r_oos[s]
    say(f"| {s} | {kp:.4f} | {kq:.4f} | **{dk:+.4f}** | {wp} | {wq} |")
bo = boot_did(OOS_PRE, OOS_POST, 128, B=2000, seed=1222)
olo, ohi = float(np.percentile(bo, 5)), float(np.percentile(bo, 95))
say("")
say(f"**DiD(OOS) = {d_oos:+.4f}**・90%CI [{olo:+.4f}, {ohi:+.4f}]・半幅 {(ohi-olo)/2:.4f}")
a4 = (np.sign(d_oos) == np.sign(d_is))
say(f"⇒ **A4 符号一致 = {'はい' if a4 else 'いいえ（分割固有）'}**")
say("")
OUT["OOS"] = dict(did=d_oos, ci90=[olo, ohi],
                  per_asset={s: dict(dk=r_oos[s][0], k_pre=r_oos[s][1], k_post=r_oos[s][2],
                                     w_pre=r_oos[s][3], w_post=r_oos[s][4]) for s in ASSETS},
                  sign_match=bool(a4))

# ---------- A3: プラセボ・イベント日 ----------
say("## A3. プラセボ・イベント日（真のイベント ±6 か月は除外）")
say("")
PL = []
for y in range(2022, 2026):
    for m in range(1, 13):
        e = ms(y, m)
        if e < ms(2022, 7) or e > ms(2025, 3): continue
        if abs(e - E) < 183 * 86400: continue
        pre = (ms(y, m - 6) if m > 6 else ms(y - 1, m + 6), e)
        post = (e, ms(y, m + 6))
        try:
            dd, rr = did(pre, post, 128)
        except Exception:
            continue
        if not np.isfinite(dd): continue
        PL.append((time.strftime("%Y-%m", time.gmtime(e)), float(dd)))
pv = np.array([p[1] for p in PL])
q90 = float(np.percentile(np.abs(pv), 90))
say(f"プラセボ本数 **{len(PL)}**（事前固定 ≥20 = {'充足' if len(PL) >= 20 else '不足'}）")
say(f"|DiD| のプラセボ分布: 中央 {np.median(np.abs(pv)):.4f} / 90pct **{q90:.4f}** / 最大 {np.abs(pv).max():.4f}")
say(f"符号つき DiD: 平均 {pv.mean():+.4f} / sd {pv.std(ddof=1):.4f} / 範囲 [{pv.min():+.4f}, {pv.max():+.4f}]")
rank = float((np.abs(pv) >= abs(d_is)).mean())
a3 = abs(d_is) > q90
say(f"**|DiD_IS| = {abs(d_is):.4f}** ⇒ プラセボ 90pct 超え = **{'はい' if a3 else 'いいえ'}**・"
    f"経験 p（両側）= **{rank:.4f}**")
say("")
say("| プラセボ月 | DiD |")
say("|---|---|")
for lab, v in sorted(PL, key=lambda x: -abs(x[1]))[:8]:
    say(f"| {lab} | {v:+.4f} |")
say("")
OUT["A3_placebo"] = dict(n=len(PL), q90=q90, emp_p=rank, pass_=bool(a3),
                         values={k: v for k, v in PL})

# ---------- 総括 ----------
say("## 事前固定の採点")
say("")
say("| ID | 合格ライン | 結果 | 判定 |")
say("|---|---|---|---|")
say(f"| A1 方向 | Δκ_US100 > 0 | {r_is[TREAT][0]:+.4f} | **{'合格' if a1 else '不合格'}** |")
say(f"| A2 DiD | CI が 0 を除外 | {d_is:+.4f} [{lo90:+.4f}, {hi90:+.4f}] | **{a2}** |")
say(f"| A3 プラセボ | \\|DiD\\| > 90pct | {abs(d_is):.4f} vs {q90:.4f} (n={len(PL)}) | **{'合格' if a3 else '不合格'}** |")
say(f"| A4 OOS 符号 | 一致 | {d_oos:+.4f} | **{'合格' if a4 else '不合格'}** |")
say(f"| A5 検出力 | 半幅 ≤ 0.10 | {half:.4f} | **{'不足' if a5 else '十分'}** |")
say(f"| A6 N=64 符号 | 一致 | {d_is64:+.4f} | **{'合格' if a6 else '不合格'}** |")
say(f"| A7 配信仕様 | 不発 | post 相異値 {SPR.get('IS post 2025-09..2026-02',{}).get('nuniq')} / 最頻シェア {SPR.get('IS post 2025-09..2026-02',{}).get('mode_share',0):.3f} | **{'FIRED' if a7_fire else '不発'}** |")
say(f"| A8 構成 | hour L1 ≤ 0.20 | " + " / ".join(f"{s} {BAL[s]['hour_l1']:.3f}" for s in ASSETS) + " | **" +
    ("NG あり" if any(BAL[s]['hour_l1'] > 0.20 for s in ASSETS) else "OK") + "** |")
say("")
OUT["verdict"] = dict(A1=bool(a1), A2=a2, A3=bool(a3), A4=bool(a4), A5_underpowered=bool(a5),
                      A6=bool(a6), A7_fired=bool(a7_fire))
say(f"経過 {time.time()-t0:.1f}s")
say("")
say("**安全**: 読取りと分析のみ・既存キャッシュのみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・本番ファイル無変更。")

open(os.path.join(DATA, "c122a_spread_event_did_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c122a_spread_event_did.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
