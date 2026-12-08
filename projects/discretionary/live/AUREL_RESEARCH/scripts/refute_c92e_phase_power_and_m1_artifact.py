# -*- coding: utf-8 -*-
"""
[REFUTE cycle92 / E] 位相平均による検出力回復（c92 §8 実験 2 = H92-D・未実施）＋ m1(h=1)「情報は実在する」の人工物検定

標的（c92 = findings/2026-12-08.md の [研究 cycle92]）:
  ③「E[y|short] ≤ −門/2 を満たす唯一のセル XAU h=1152 は **外で符号が反転して死ぬ**」
  ④「主判定 = 3 銘柄すべて R2 CLOSED」
  ⑥「5 分の反転は**実在**する情報（XAU m1 −0.00804 t −4.05 / US500 −0.00937 t −4.20・族 FW p 0.000）」
  §7-1「1 位相の非重複ブロックしか使っていない。長地平側は**検出力が原理的に無い**ので、
        ③の『外で死んだ』は『死んだ』ではなく『測れていない』可能性が残る」（c92 自身の自白）
  §5「ドリフト中立版は外 7/36 で符号が正しいが |t| ≤ 0.70 ＝ **検出力ゼロ**」

先行する refute レーン（15:30 の refute_c92a〜d）は B1〜B15/D1〜D3 を走らせたが
**H92-D（位相平均）は一度も走っていない**。c92 自身が「死んだ/測れていない」の分離手段として
指名した実験なので、ここを埋めるのが本サイクルの第一攻撃。

────────────────────────────── 事前固定（走る前に全文・候補 259 準拠）

E1. 位相平均（H92-D）
  c92 は位相 0 のみ（b = NROLL + arange(nb)·h）。本機は位相 p = round(j·h/P), j=0..P-1,
  P = min(h, 24) を全部使い、賭けをプールする。統計量・門・R 単位・採択規則・σ₁ は c92 と逐語同一
  （d_j = y_j·(s_j − 1) − 定額門_j ／ rr = σ₁(建玉足)·√h ／ S は窓ごとの scalar）。
  **se_day は使えない**（位相間の賭けは重複する＝建玉日クラスタでは重複を捕まえない）。
  代わりに **ブロック bootstrap**: ブロック = (建玉足 − NROLL) // Lb, Lb = 4h 足（保有 h 足の 4 倍）。
  ブロック単位の (cnt, Σd, Σy, cnt_short, Σy_short) を復元抽出（2000 draw）→ d と d_dm を再集計。
  感度として Lb = 2h / 8h も本命セルで印字。h ∈ {32,64,128,288,576,1152,2304}（長地平側＝検出力が問題の領域）。
  d_dm = −2·P(short)·(E[y|short] − E[y])（refute_c92a B7 の恒等式・一致回転率コインとの差）。

  破壊条件（どれか 1 つでも成立すれば c92 の該当主張は破壊）:
    E1-BREAK-A【主判定】外のセルに d > 0 かつ t_boot ≥ 2.0 かつ 95% CI が 0 を除外 ⇒ ④ R2 CLOSED が破壊。
    E1-BREAK-B【③の資格】XAU h=1152 外 の位相平均 |t_boot| < 1.0 ⇒ 「外で死んだ」は言えず
                          「測れていない」＝ ③ の『死ぬ』は破壊（UNDECIDED へ格下げ）。
    E1-BREAK-C【§5 の退け方】外のセルに d_dm > 0 かつ t_boot ≥ 2.0 かつ CI が 0 を除外
                          ⇒ 「検出力ゼロだから退ける」が破壊（位相平均で検出力は回復した）。
  生存条件: 外の位相平均 d が負で t_boot ≤ −2.0 のセルが 1 つ以上あり、かつ A/B/C すべて不成立。
  （注: Lb = 4h ブロックは位相間の重複を保守的に吸収する。n は P 倍になるが独立ブロック数は増えない。
    SE が √P で落ちたら**それは重複を無視した誤り**なので、単一位相 SE に対する縮小率も必ず印字する。）

E2. m1(h=1)「情報は実在する」の人工物検定
  c92 の採択規則は `keep = (diff(ts)==300) & (diff(close)!=0)` ＝ **動いた足だけを残す**
  （refute_c92a B14 実測: XAU 33.2% / US500 42.8% / US100 41.1% の足を落としている）。
  落とした後の「隣の足」は時間的に隣でない場合がある ⇒ 1 ラグの符号統計量に選択由来の負相関が入り得る。
  B14 は d（h=1 では門 0.29R に支配される）でしか見ておらず、**m1 では一度も見ていない**。
    (a) 緩い採択（diff(ts)==300 のみ・Δclose==0 も残す）で m1(h=1) を引き直す。
    (b) 厳格採択のうち**本当に時間的に隣接している賭けだけ**（3 足とも 300 秒刻み）に絞って m1 を引き直す。
    (c) ラグ減衰: s を 1/2/3 本前の賭けの符号にして m1 を引き直す（真の平均回帰は滑らかに減衰、
        1 ラグの測定人工物は即死）。
    (d) Roll 推定: 時間的に連続な足対の γ₁ = cov(Δp_t, Δp_{t+1}) から含意される往復スプレッド
        2√(−γ₁) を実クオート（XAU 0.16 USD / 米株 1.634bp×価格）と比べる。

  破壊条件（3 銘柄のうち 2 つ以上で成立すれば ⑥ の「情報は実在する」は破壊）:
    E2-BREAK-1 |m1_loose| < 0.3·|m1_strict| もしくは符号反転 ⇒ 採択規則由来の人工物。
    E2-BREAK-2 |m1_clean| < 0.3·|m1_strict| ⇒ 時間ギャップ由来の人工物。
    E2-BREAK-3 Roll 含意往復 ≥ 0.5 × 実クオート往復 ⇒ bid-ask bounce で説明され情報ではない。
  （どの結果でも c92 の運用結論「テイカーには取れない/【読むだけ】」は動かない。争点は
    ⑥ が §4 で「族検定には検出力がある」の証拠として使われている点＝人工物ならその証拠が消える。）

出力 = data/refute_c92e_<銘柄>.json（scalar のみ）→ 集計は refute_c92f_report.py。
安全: 読取り・分析のみ。既存 npz のみ・新規 M5 scan ゼロ・発注なし・デモ発注なし。
     執行機 / ライブサーバ 8793 / schtask / プロセス 不触。本番ファイル・プロップ 未読。
     秘密 非参照。MT5 非接続・外部通信なし。書込は AUREL_RESEARCH/ 配下のみ。
     c92 の罠 270 に従い銘柄ごとに別プロセス（本実行時の空きは潤沢だが規約を踏む）。
"""
import os, gc, sys, json, time
import numpy as np

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(_HERE, "c89_barrier_family_crosssection.py")
with open(_SRC, encoding="utf-8") as _f:
    _code = _f.read().split("\n# ================================================================ run")[0]
_NS = {"__name__": "c89_prefix", "__file__": _SRC}
exec(compile(_code, _SRC, "exec"), _NS)
sigma1, se_day = _NS["sigma1"], _NS["se_day"]
T_BEG, T_END, T_OOS, NROLL = _NS["T_BEG"], _NS["T_END"], _NS["T_OOS"], _NS["NROLL"]

BASE = os.path.dirname(_HERE)
MAC = os.path.join(BASE, "data", "macro")
SPREAD_BP = {"US500": 1.634, "US100": 1.634}
M_DAY = 0.03 / 365.0
MDE_K = 2.80
NDRAW = 2000
HS_E1 = [32, 64, 128, 288, 576, 1152, 2304]
PMAX = 24
FILES = {"XAU": "XAU_m5_ohlc", "US500": "US500_m5_close", "US100": "US100_m5_close"}


def load_raw(name):
    with np.load(os.path.join(MAC, "%s.npz" % name)) as z:
        ts = z["ts"].astype(np.int64)
        cl = z["close"].astype(np.float64)
    return ts, cl


def apply_keep(ts, cl, strict):
    keep = np.zeros(len(ts), dtype=bool)
    if strict:
        keep[1:] = (np.diff(ts) == 300) & (np.diff(cl) != 0.0)
    else:
        keep[1:] = (np.diff(ts) == 300)
    keep &= (ts >= T_BEG) & (ts < T_END)
    i = np.flatnonzero(keep)
    return ts[i].copy(), cl[i].copy()


# ------------------------------------------------------------------ E1
def phase_bets(TS, CL, SG, h, p):
    """c92 worker と逐語同一の賭け構成に位相 p を入れただけ"""
    n = len(CL)
    nb = (n - NROLL - p - 1) // h
    if nb < 5:
        return None
    b = NROLL + p + np.arange(nb, dtype=np.int64) * h
    sg_all = SG[b]
    ok = np.isfinite(sg_all) & (sg_all > 0)
    y_all = (CL[b + h] - CL[b]) / (sg_all * np.sqrt(h))
    sp_all = np.sign(y_all[:-1]); sp_all[sp_all == 0] = 1.0
    k = np.flatnonzero(ok[1:] & ok[:-1]) + 1
    if len(k) < 5:
        return None
    out = dict(bi=b[k], ts=TS[b[k]], y=y_all[k], s=sp_all[k - 1],
               sg=sg_all[k], px=CL[b[k]], cal=(TS[b[k] + h] - TS[b[k]]) / 86400.0)
    del b, sg_all, ok, y_all, sp_all, k
    return out


def blockstats(bi, d, y, s, Lb):
    """ブロックごとの (cnt, Σd, Σy, cnt_short, Σy_short)"""
    g = ((bi - NROLL) // Lb).astype(np.int64)
    _, inv = np.unique(g, return_inverse=True)
    nb = int(inv.max()) + 1
    sh = (s < 0).astype(np.float64)
    cnt = np.bincount(inv, minlength=nb).astype(np.float64)
    sd = np.bincount(inv, weights=d, minlength=nb)
    sy = np.bincount(inv, weights=y, minlength=nb)
    cs = np.bincount(inv, weights=sh, minlength=nb)
    sys_ = np.bincount(inv, weights=y * sh, minlength=nb)
    return cnt, sd, sy, cs, sys_


def boot_block(cnt, sd, sy, cs, sys_, rng, ndraw=NDRAW):
    nb = len(cnt)
    pick = rng.integers(0, nb, size=(ndraw, nb))
    C = cnt[pick].sum(1)
    D = sd[pick].sum(1)
    Y = sy[pick].sum(1)
    CS = cs[pick].sum(1)
    YS = sys_[pick].sum(1)
    good = (C > 0) & (CS > 0)
    dstar = np.where(good, D / np.where(C > 0, C, 1), np.nan)
    dmstar = np.where(good, -2.0 * (YS / np.where(C > 0, C, 1)
                                    - CS * Y / np.where(C > 0, C, 1) ** 2), np.nan)
    return dstar, dmstar


def e1_symbol(nm, TS, CL, SG, meta):
    pxf, sgf, pxo, sgo, Sf, So, n = meta
    rng = np.random.default_rng(920_000 + abs(hash(nm)) % 1000)
    res = {}
    for h in HS_E1:
        P = min(h, PMAX)
        ph = sorted(set(int(round(j * h / float(P))) % h for j in range(P)))
        acc = {t: dict(bi=[], y=[], s=[], d=[]) for t in ("ins", "oos")}
        nph_ok = 0
        for p in ph:
            bt = phase_bets(TS, CL, SG, h, p)
            if bt is None:
                continue
            nph_ok += 1
            ins = bt["ts"] < T_OOS
            for tag, m, S in (("ins", ins, Sf), ("oos", ~ins, So)):
                if m.sum() < 3:
                    continue
                rr = bt["sg"][m] * np.sqrt(h)
                gf = S / rr
                dd = bt["y"][m] * (bt["s"][m] - 1.0) - gf
                acc[tag]["bi"].append(bt["bi"][m])
                acc[tag]["y"].append(bt["y"][m])
                acc[tag]["s"].append(bt["s"][m])
                acc[tag]["d"].append(dd)
            del bt
        gc.collect()
        for tag in ("ins", "oos"):
            if not acc[tag]["d"]:
                continue
            bi = np.concatenate(acc[tag]["bi"]); dv = np.concatenate(acc[tag]["d"])
            yv = np.concatenate(acc[tag]["y"]); sv = np.concatenate(acc[tag]["s"])
            o = dict(h=h, nph=nph_ok, n=int(len(dv)), d=float(dv.mean()),
                     ey=float(yv.mean()), pshort=float((sv < 0).mean()))
            sh = sv < 0
            o["eyshort"] = float(yv[sh].mean()) if sh.any() else float("nan")
            o["d_dm"] = float(-2.0 * sh.mean() * (o["eyshort"] - o["ey"])) if sh.any() else float("nan")
            for mult, key in ((2, "L2"), (4, "L4"), (8, "L8")):
                cnt, sd, sy, cs, sys_ = blockstats(bi, dv, yv, sv, mult * h)
                ds, dms = boot_block(cnt, sd, sy, cs, sys_, rng)
                o["%s_nblk" % key] = int(len(cnt))
                o["%s_se_d" % key] = float(np.nanstd(ds, ddof=1))
                o["%s_ci_d" % key] = [float(x) for x in np.nanquantile(ds, [0.025, 0.975])]
                o["%s_se_dm" % key] = float(np.nanstd(dms, ddof=1))
                o["%s_ci_dm" % key] = [float(x) for x in np.nanquantile(dms, [0.025, 0.975])]
                del cnt, sd, sy, cs, sys_, ds, dms
            res["%s|%d" % (tag, h)] = o
            del bi, dv, yv, sv
        del acc
        gc.collect()
    return res


# ------------------------------------------------------------------ E2
def m1_h1(TS, CL, SG, S, lagk=1, clean=False, window="oos"):
    n = len(CL)
    nb = n - NROLL - 1
    b = NROLL + np.arange(nb, dtype=np.int64)
    sg_all = SG[b]
    ok = np.isfinite(sg_all) & (sg_all > 0)
    y_all = (CL[b + 1] - CL[b]) / sg_all
    sp_all = np.sign(y_all); sp_all[sp_all == 0] = 1.0
    k = np.flatnonzero(ok[lagk:] & ok[:-lagk]) + lagk
    if clean:
        # 賭け i の足 b[i]-? : 現在の賭け（b[i], b[i]+1）と ラグ元の賭け（b[i-lagk], b[i-lagk]+1）
        # の 4 足すべてが 300 秒刻みで連続していること
        bi = b[k]; bj = b[k - lagk]
        good = ((TS[bi + 1] - TS[bi]) == 300) & ((TS[bj + 1] - TS[bj]) == 300)
        good &= (TS[bi] - TS[bi - 1] == 300)
        k = k[good]
    ts_e = TS[b[k]]
    m = (ts_e >= T_OOS) if window == "oos" else (ts_e < T_OOS)
    if m.sum() < 10:
        return None
    y = y_all[k][m]; s = sp_all[k - lagk][m]; sg = sg_all[k][m]
    sr = y * s
    _, inv = np.unique(ts_e[m] // 86400, return_inverse=True)
    inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    se = se_day(sr, inv, nu)
    gf = S / sg
    return dict(n=int(len(y)), m1=float(sr.mean()), se_m1=float(se),
                t_m1=float(sr.mean() / se) if se > 0 else 0.0,
                gf=float(gf.mean()), ey=float(y.mean()), pshort=float((s < 0).mean()))


def roll_gamma(ts, cl):
    """時間的に連続な 3 足組だけで γ₁ = E[Δp_t·Δp_{t+1}]（価格単位）"""
    g = (np.diff(ts) == 300)
    dp = np.diff(cl)
    ok = g[:-1] & g[1:]
    a = dp[:-1][ok]; b2 = dp[1:][ok]
    g1 = float((a * b2).mean())
    return g1, int(ok.sum())


def worker(nm):
    out = {"sym": nm}
    ts_r, cl_r = load_raw(FILES[nm])
    # --- E2 (d) Roll は生系列（時間連続対）で
    g1, npair = roll_gamma(ts_r, cl_r)
    out["roll_gamma1"] = g1
    out["roll_npair"] = npair
    out["roll_implied_rt"] = float(2.0 * np.sqrt(-g1)) if g1 < 0 else float("nan")

    for strict in (True, False):
        TS, CL = apply_keep(ts_r, cl_r, strict)
        SG = sigma1(CL)
        n = len(CL)
        mo = TS >= T_OOS
        pxf = float(np.median(CL)); sgf = float(np.nanmedian(SG))
        pxo = float(np.median(CL[mo])); sgo = float(np.nanmedian(SG[mo]))
        Sf = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxf
        So = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo
        cal_per_bar = float(np.median(np.diff(TS)) / 86400.0)
        meta = (pxf, sgf, pxo, sgo, Sf, So, n)
        tag = "strict" if strict else "loose"
        out[tag] = dict(n=n, pxo=pxo, sgo=sgo, So=So, pxf=pxf, sgf=sgf, Sf=Sf,
                        quoted_rt=So, beta=float(86400.0 / (np.median(np.diff(TS)))))
        del mo
        # E2 (a)(b)(c)
        e2 = {}
        for lg in (1, 2, 3):
            for cl_flag in (False, True):
                r = m1_h1(TS, CL, SG, So, lagk=lg, clean=cl_flag, window="oos")
                if r:
                    e2["lag%d%s" % (lg, "_clean" if cl_flag else "")] = r
            r = m1_h1(TS, CL, SG, Sf, lagk=lg, clean=False, window="ins")
            if r:
                e2["lag%d_ins" % lg] = r
        out[tag]["m1"] = e2
        # E1 は厳格採択のみ（c92 と同じ母数）
        if strict:
            out["e1"] = e1_symbol(nm, TS, CL, SG, meta)
        del TS, CL, SG
        gc.collect()
    del ts_r, cl_r
    gc.collect()
    out["secs"] = time.time() - T0
    p = os.path.join(BASE, "data", "refute_c92e_%s.json" % nm)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f)
    print("[%s] wrote %s  (%.1f s)" % (nm, p, out["secs"]), flush=True)


if __name__ == "__main__":
    worker(sys.argv[1])
