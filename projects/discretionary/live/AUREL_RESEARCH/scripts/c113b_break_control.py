# -*- coding: utf-8 -*-
"""
[cycle113b] 自分の P1 を壊しに行く（補遺 C: 反証は文章でなくコードで）
攻撃 1: 「週末は暦時間の 3% しか分散を作らない」は、**日次ブレイク（1 時間の休場）** でも同じか。
        同じなら「非取引時間一般」の話。違うなら「週末だけ」の話。どちらでも c113a の見出しは変わる。
攻撃 2: 再開足の open は陳腐化していないか（gap が最初の 5 分足の中で実現しているなら gap は過小）。
攻撃 3: 週末ドリフトは 0 と区別できるか（分散あたりの効率が良く見えるのは分子が偶然ではないか）。
攻撃 4: 日曜再開「その瞬間」のスプレッド（22:00-22:20 UTC）— 最重大反証の実測部分。
出力: data/c113b_break_control_result.md / .json
"""
import os, json, time, collections, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); LIVE = os.path.dirname(ROOT)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c113b_break_control_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
say(f"# [cycle113b] c113a の P1 を壊しに行く（対照＝日次ブレイク）— {time.strftime('%Y-%m-%d %H:%M')}")

z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); op = z["open"].astype(float); hi = z["high"].astype(float)
lo = z["low"].astype(float); cl = z["close"].astype(float); n = len(ts)
wd = ((ts // 86400) + 3) % 7
assert dt.datetime.fromtimestamp(int(ts[0]), dt.timezone.utc).weekday() == int(wd[0])
lcl = np.log(cl); real = hi > lo; real_idx = np.flatnonzero(real)

chg = np.flatnonzero(np.diff(cl) != 0.0)
run_s = np.concatenate(([0], chg + 1)); run_e = np.concatenate((chg, [n - 1]))
dur = run_e - run_s + 1
sat12 = np.flatnonzero((wd == 5) & (ts % 86400 == 12 * 3600))
we_r = np.unique(np.searchsorted(run_s, sat12, side="right") - 1)
is_we = np.zeros(len(run_s), bool); is_we[we_r] = True

def build(sel):
    s = run_s[sel]; e = run_e[sel]
    ok = e + 1 < n; s, e = s[ok], e[ok]
    pos = np.searchsorted(real_idx, e, side="right") - 1
    lr = real_idx[np.maximum(pos, 0)]
    H = (ts[e + 1] - ts[lr]) / 3600.0
    g = lcl[e + 1] * 0 + (np.log(op[e + 1]) - lcl[lr])      # open 基準
    g_cl = lcl[e + 1] - lcl[lr]
    yr = np.array([dt.datetime.fromtimestamp(int(t), dt.timezone.utc).year for t in ts[lr]])
    return dict(s=s, e=e, lr=lr, H=H, g=g, g_cl=g_cl, yr=yr, first_bar=lcl[e + 1] - np.log(op[e + 1]))

W = build(is_we)
# 日次ブレイク = 週末でない・30分〜2時間・run 開始が UTC 20-22 時台（ブローカー 17:00 ET の休場）
h0 = ts[run_s] % 86400 // 3600
selB = (~is_we) & (dur >= 6) & (dur <= 24) & np.isin(h0, [20, 21, 22]) & (wd[run_s] <= 4)
B = build(selB)
say(f"- 週末停止 n={len(W['s'])}（H 中央値 {np.median(W['H']):.1f} h）/ 日次ブレイク n={len(B['s'])}（H 中央値 {np.median(B['H']):.2f} h）")

# 平日 1 時間分散（c113a と同じ作り）
in_we = np.zeros(n, bool)
for a, b in zip(run_s[is_we], run_e[is_we]): in_we[a + 1:b + 1] = True
idx_h = np.flatnonzero(ts % 3600 == 0)
cum = np.concatenate(([0], np.cumsum(in_we.astype(np.int64))))
i = idx_h[:-1]; j = idx_h[1:]
ok = (ts[j] - ts[i] == 3600) & (j - i == 12) & (cum[j + 1] - cum[i] == 0) & (wd[i] <= 4)
hi_i = i[ok]; r_h = lcl[j[ok]] - lcl[hi_i]
yr_h = np.array([dt.datetime.fromtimestamp(int(t), dt.timezone.utc).year for t in ts[hi_i]])
PY = {int(y): (float(np.var(r_h[yr_h == y], ddof=1)), float(np.mean(r_h[yr_h == y]))) for y in np.unique(yr_h)}

def rho_of(D, sel):
    num = float(np.var(D["g"][sel], ddof=1))
    den = float(np.mean([PY[int(y)][0] for y in D["yr"][sel]]) * np.mean(D["H"][sel]))
    return num, den, num / den, float(num / np.mean([PY[int(y)][0] for y in D["yr"][sel]]))

say("\n## 攻撃 1: 日次ブレイク（1 時間の休場）でも同じ比になるか")
say("（ρ = 停止の分散 / (平日 1 時間分散 × 停止の暦時間)。『取引時間換算の時間数』= 分散 / 平日 1 時間分散。）")
for lab, D in (("週末", W), ("日次ブレイク", B)):
    for wname, msk in (("IS 2010-2018", D["yr"] <= 2018), ("OOS 2019-2026H1", D["yr"] >= 2019)):
        num, den, rr, eqh = rho_of(D, msk)
        say(f"- {lab:<6} {wname:<16} n={int(msk.sum()):4d}・**ρ = {rr:.3f}**・停止 {np.mean(D['H'][msk]):.2f} h は"
            f" **取引時間 {eqh:.2f} 時間ぶんの分散**しか作らない")
        R[f"rho|{lab}|{wname}"] = dict(rho=rr, equiv_hours=eqh, H=float(np.mean(D["H"][msk])), n=int(msk.sum()))
say("- 判定: 日次ブレイクの ρ が週末と**同桁**なら、c113a の見出しは「週末」ではなく「**非取引時間一般**」に書き換える必要がある。")

say("\n## 攻撃 2: 再開足の open は陳腐化していないか（gap が最初の 5 分の中で実現していないか）")
for lab, D in (("週末", W), ("日次ブレイク", B)):
    v_o = float(np.var(D["g"], ddof=1)); v_c = float(np.var(D["g_cl"], ddof=1))
    v_fb = float(np.var(D["first_bar"], ddof=1))
    say(f"- {lab}: Var(open 基準) {v_o:.3e} / Var(close 基準) {v_c:.3e} = {v_c/v_o:.3f}×"
        f"・再開足の中の動き Var {v_fb:.3e}（gap 分散の {v_fb/v_o*100:.1f}%）")
    R[f"att2|{lab}"] = dict(var_open=v_o, var_close=v_c, var_firstbar=v_fb)
say("- 解釈: 再開足内の動きが gap 分散と同桁なら、『停止中に値が動かない』の一部は**vendor の open の作り方**。")

say("\n## 攻撃 3: 週末ドリフトは 0 と区別できるか（分散あたりの効率が良く見える分子の検定）")
for wname, msk in (("IS 2010-2018", W["yr"] <= 2018), ("OOS 2019-2026H1", W["yr"] >= 2019)):
    x = W["g"][msk]; m = len(x)
    t = float(np.mean(x) / (np.std(x, ddof=1) / np.sqrt(m)))
    s2w = float(np.mean([PY[int(y)][0] for y in W["yr"][msk]]))
    mw = float(np.mean([PY[int(y)][1] for y in W["yr"][msk]]))
    dr_ratio = (np.mean(x) / np.mean(W["H"][msk])) / mw if mw != 0 else np.nan
    va_ratio = np.var(x, ddof=1) / (s2w * np.mean(W["H"][msk]))
    say(f"- {wname}: 週末平均 log リターン {np.mean(x):+.6f}・**t = {t:+.2f}**（n={m}）"
        f"／暦時間比: ドリフト {dr_ratio:.3f}× ・分散 {va_ratio:.3f}× ⇒ 分散あたりの効率 **{dr_ratio/va_ratio:.2f}×**")
    R[f"att3|{wname}"] = dict(mean=float(np.mean(x)), t=t, drift_ratio=float(dr_ratio),
                              var_ratio=float(va_ratio), eff=float(dr_ratio / va_ratio))
say("- **t が 2 未満なら『分散あたり効率が高い』は分子が 0 と区別できないという意味で、優位の主張にできない。**")
# 金額換算と往復コストの比較（R では語らない・補遺 D2）
for wname, msk in (("IS", W["yr"] <= 2018), ("OOS", W["yr"] >= 2019)):
    px = float(np.mean(np.exp(lcl[W["lr"]][msk])))
    say(f"  {wname}: 平均価格 {px:.1f} USD ⇒ 週末平均ドリフトの金額 **{np.mean(W['g'][msk])*px:+.3f} USD/oz**"
        f"・片道スプレッド実測中央値 0.16 USD ⇒ **往復 0.32 USD**（金額の桁が同じかを見るため）")
    R[f"usd|{wname}"] = float(np.mean(W["g"][msk]) * px)

say("\n## 攻撃 4: 日曜再開『その瞬間』のスプレッド（最重大反証の実測部分）")
SP = os.path.join(LIVE, "spread_log.jsonl")
sts = []; ssp = []
with open(SP, "r", encoding="utf-8", errors="replace") as f:
    for line in f:
        try:
            r = json.loads(line); sts.append(int(r["ts"])); ssp.append(float(r.get("spread_pt", np.nan)))
        except Exception: pass
sts = np.array(sts, np.int64); ssp = np.array(ssp, float)
swd = ((sts // 86400) + 3) % 7; smin = sts % 86400 // 60
for lab, m in (("日曜 22:00-22:20 UTC", (swd == 6) & (smin >= 1320) & (smin < 1340)),
               ("日曜 22:00-23:00 UTC", (swd == 6) & (smin >= 1320) & (smin < 1380)),
               ("日曜 23:00 以降", (swd == 6) & (smin >= 1380)),
               ("平日 全時間", (swd <= 4))):
    k = int(m.sum())
    if k:
        say(f"- {lab:<22} n={k:6d}・中央値 {np.nanmedian(ssp[m]):.3f} pt・p90 {np.nanquantile(ssp[m],.9):.3f}・max {np.nanmax(ssp[m]):.3f}")
    else:
        say(f"- {lab:<22} n=0 ← **この時刻は我々のログに存在しない＝needs data**")
    R[f"spread|{lab}"] = dict(n=k, median=(float(np.nanmedian(ssp[m])) if k else None),
                             p90=(float(np.nanquantile(ssp[m], .9)) if k else None))
say(f"- `spread_log.jsonl` の被覆は {dt.datetime.fromtimestamp(sts.min(),dt.timezone.utc):%Y-%m-%d} 〜 "
    f"{dt.datetime.fromtimestamp(sts.max(),dt.timezone.utc):%Y-%m-%d}（{(sts.max()-sts.min())/86400:.0f} 日・日曜 {int((swd==6).sum())} 件）"
    f" ＝ **2010-2018 の日曜スプレッドは永久に不明**（反証は半分しか閉じられない）。")

say(f"\n- 実行 {time.time()-t0:.1f} s・既存キャッシュ＋spread_log の読みのみ・MT5 非接続・新規 scan なし")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(os.path.join(DATA, "c113b_break_control.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
