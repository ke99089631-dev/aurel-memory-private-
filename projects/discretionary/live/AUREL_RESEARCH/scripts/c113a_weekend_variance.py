# -*- coding: utf-8 -*-
"""
[cycle113 研究レーン・純探索] 2026-12-16
週末という「取引のない時間」に、金のリスクは暦時間の速さで溜まるのか（French-Roll 1986 の非取引時間分散）。
事前固定 = data/c113_prereg.md（本スクリプトを書く前に保存済み）。
既存キャッシュのみ: data/macro/XAU_m5_ohlc.npz。新規 scan なし・MT5 非接続・外部通信なし。
出力: data/c113a_weekend_variance_result.md / .json
"""
import os, json, time, collections, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); LIVE = os.path.dirname(ROOT)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c113a_weekend_variance_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}

say(f"# [cycle113a] 週末＝非取引時間の分散（探索）— {time.strftime('%Y-%m-%d %H:%M')}")
say("事前固定: `data/c113_prereg.md`（実行前に保存）。使用データ = 既存キャッシュのみ。")

z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); op = z["open"].astype(float); hi = z["high"].astype(float)
lo = z["low"].astype(float); cl = z["close"].astype(float)
n = len(ts)
say(f"\n- キャッシュ {n:,} 本 / {dt.datetime.fromtimestamp(ts[0],dt.timezone.utc):%Y-%m-%d} 〜 "
    f"{dt.datetime.fromtimestamp(ts[-1],dt.timezone.utc):%Y-%m-%d}・読込 {time.time()-t0:.1f}s")

# ---------- 1. 停止区間（週末）の同定 = close 同値の極大 run のうち土曜 12:00 UTC を含むもの ----------
chg = np.flatnonzero(np.diff(cl) != 0.0)           # cl[k] != cl[k+1]
run_s = np.concatenate(([0], chg + 1))             # run 開始 index（その値が立った足＝真の最終値）
run_e = np.concatenate((chg, [n - 1]))             # run 終了 index
# 土曜 12:00 UTC の足を探す
wd = ((ts // 86400) + 3) % 7                       # 1970-01-01=木(=3) → 0=月..5=土,6=日
assert dt.datetime.fromtimestamp(int(ts[0]), dt.timezone.utc).weekday() == int(wd[0]), "weekday 変換が壊れている"
say(f"- 曜日変換の自己点検 OK（先頭 {dt.datetime.fromtimestamp(int(ts[0]),dt.timezone.utc):%Y-%m-%d} = wd {int(wd[0])}）")
sat12 = np.flatnonzero((wd == 5) & (ts % 86400 == 12 * 3600))
say(f"- 格子内の土曜 12:00 UTC 足 = {len(sat12)} 本（＝カレンダー上の週末数の上限）")
ridx = np.searchsorted(run_s, sat12, side="right") - 1
ridx = np.unique(ridx)
# 再開足が存在する run のみ
ridx = ridx[run_e[ridx] + 1 < n]
s_i = run_s[ridx]; e_i = run_e[ridx]
# 「最後の本物の気配」= 高安が付いている直近の足（前値埋め足は hi==lo==close）。H を過大にしないための保守処置。
real = hi > lo
real_idx = np.flatnonzero(real)
pos = np.searchsorted(real_idx, e_i, side="right") - 1
last_real = real_idx[np.maximum(pos, 0)]
P_f = cl[np.minimum(last_real, s_i)] * 0 + cl[last_real]   # 最後の本物の足の終値
P_o_open = op[e_i + 1]; P_o_close = cl[e_i + 1]
H_run = (ts[e_i + 1] - ts[s_i]) / 3600.0           # run 起点（＝埋めの先頭）からの上界
H = (ts[e_i + 1] - ts[last_real]) / 3600.0         # 最後の本物の気配から再開まで（保守＝小さいほど P1 に不利）
n_we = len(s_i)
say(f"- 埋め足の判定: 週末 run 内で hi==lo の足の割合 "
    f"{np.mean([np.mean(~real[a:b+1]) for a,b in zip(s_i[:50],e_i[:50])]):.3f}（先頭 50 週末）"
    f"／再開足の open == 金曜終値 となる週末 {int((P_o_open==P_f).sum())}/{n_we}")
say(f"- H（最後の本物の気配→再開）中央値 {np.median(H):.1f} h vs H_run（run 起点→再開）中央値 {np.median(H_run):.1f} h"
    f" → **保守側の H を正に採る**")
say(f"- 検出した週末停止区間 **n = {n_we}**（反証条項 (a): 700〜900 の外なら検出器 BROKEN）")
broken_a = not (700 <= n_we <= 900)
say(f"  → 条項 (a): {'**BROKEN**' if broken_a else 'OK（検出器は合格）'}")
R["n_weekends"] = int(n_we); R["cond_a_broken"] = bool(broken_a)

# 停止開始/再開の UTC 時刻の最頻値（台帳へ移すカレンダー規則の根拠）
h_start = collections.Counter((ts[s_i] % 86400 // 3600).tolist())
h_open = collections.Counter((ts[e_i + 1] % 86400 // 3600).tolist())
wd_open = collections.Counter(((((ts[e_i+1] // 86400) + 4) % 7)).tolist())
say(f"- 停止開始（金曜最終値）の UTC 時 最頻 {h_start.most_common(3)} / 再開足の UTC 時 最頻 {h_open.most_common(3)}"
    f" / 再開の曜日 {dict(wd_open)}（0=月,6=日）")
say(f"- 停止時間 H（h）分位 p1/25/50/75/99/max = " +
    "/".join(f"{np.quantile(H,q):.1f}" for q in (.01, .25, .5, .75, .99)) + f"/{H.max():.1f}"
    + f"  ← 条項 (d) の印字。H>80h の週末 = {int((H>80).sum())} 本")
R["H_median"] = float(np.median(H)); R["H_gt80"] = int((H > 80).sum())

r_w_open = np.log(P_o_open / P_f)
r_w_close = np.log(P_o_close / P_f)
v_open = float(np.var(r_w_open, ddof=1)); v_close = float(np.var(r_w_close, ddof=1))
ratio_b = max(v_open, v_close) / min(v_open, v_close)
say(f"\n- 条項 (b) 測り方依存: Var(r_w) open 版 {v_open:.3e} / close 版 {v_close:.3e} ＝ **{ratio_b:.3f}×**"
    f" → {'**INCONCLUSIVE 格下げ**' if ratio_b >= 1.30 else 'OK（1.30× 未満）'}")
R["cond_b_ratio"] = ratio_b
r_w = r_w_open                                      # 事前固定どおり open を正

# ---------- 2. 平日・取引時間の 1 時間分散（年ごと） ----------
in_we = np.zeros(n, bool)
for a, b in zip(s_i, e_i): in_we[a + 1:b + 1] = True          # 埋め足のみ（真の金曜終値は残す）
long_flat = np.zeros(n, bool)
dur = run_e - run_s + 1
for a, b in zip(run_s[dur >= 24], run_e[dur >= 24]): long_flat[a + 1:b + 1] = True

idx_h = np.flatnonzero(ts % 3600 == 0)
lcl = np.log(cl)
def hourly(mask_excl):
    cum = np.concatenate(([0], np.cumsum(mask_excl.astype(np.int64))))
    i = idx_h[:-1]; j = idx_h[1:]
    ok = (ts[j] - ts[i] == 3600) & (j - i == 12) & (cum[j + 1] - cum[i] == 0) & (wd[i] <= 4)
    return i[ok], lcl[j[ok]] - lcl[i[ok]]
hi_i, r_h1 = hourly(in_we)            # 版(i) 週末のみ除外（保守的＝P1 に不利）
hi_i2, r_h2 = hourly(in_we | long_flat)  # 版(ii) 長い flat も除外
say(f"\n- 平日 非重複 1 時間リターン: 版(i) 週末のみ除外 n={len(r_h1):,} / 版(ii) 長 flat も除外 n={len(r_h2):,}")
R["n_hourly_i"] = int(len(r_h1)); R["n_hourly_ii"] = int(len(r_h2))

yr_h = np.array([dt.datetime.fromtimestamp(int(t), dt.timezone.utc).year for t in ts[hi_i]])
yr_h2 = np.array([dt.datetime.fromtimestamp(int(t), dt.timezone.utc).year for t in ts[hi_i2]])
yr_w = np.array([dt.datetime.fromtimestamp(int(t), dt.timezone.utc).year for t in ts[s_i]])
def per_year(yarr, rarr):
    d = {}
    for y in np.unique(yarr):
        m = yarr == y
        d[int(y)] = (float(np.var(rarr[m], ddof=1)), float(np.mean(rarr[m])), int(m.sum()))
    return d
PY1 = per_year(yr_h, r_h1); PY2 = per_year(yr_h2, r_h2)

# ---------- 3. ρ（French-Roll 比）— IS / OOS ----------
def rho(sel, PY):
    num = float(np.var(r_w[sel], ddof=1))
    den = float(np.mean([PY[int(y)][0] for y in yr_w[sel]]) * np.mean(H[sel]))
    return num, den, num / den
IS = yr_w <= 2018; OOS = yr_w >= 2019
say("\n## P1（主）: ρ = Var(週末リターン) / (σ²_1h,平日 × H)   ← 暦時間どおり=1・取引が分散を作る=≪1")
rows = {}
for name, sel in (("IS 2010-2018", IS), ("OOS 2019-2026H1", OOS), ("全窓(参考)", np.ones(n_we, bool))):
    for vn, PY in (("i", PY1), ("ii", PY2)):
        num, den, rr = rho(sel, PY)
        say(f"- {name:<16} 版({vn}): n={int(sel.sum()):3d}・Var(r_w)={num:.3e}・σ²1h×H={den:.3e} ⇒ **ρ = {rr:.3f}**"
            f"（週末 1 時間あたり分散は平日の {rr*100:.1f}%）")
        rows[f"{name}|{vn}"] = dict(n=int(sel.sum()), var_w=num, den=den, rho=rr)
# 条項 (d) 感度: H<=80h
sel80 = H <= 80
for name, sel in (("IS", IS & sel80), ("OOS", OOS & sel80)):
    num, den, rr = rho(sel, PY1)
    say(f"- 条項(d) 感度 H≤80h {name}: n={int(sel.sum())} ⇒ ρ = {rr:.3f}")
    rows[f"H<=80|{name}"] = dict(n=int(sel.sum()), rho=rr)
rho_is = rows["IS 2010-2018|i"]["rho"]; rho_oos = rows["OOS 2019-2026H1|i"]["rho"]
p1 = (rho_is < 0.5) and (rho_oos < 0.5)
rej = (rho_is > 1.0) or (rho_oos > 1.0)
cond_c = max(rho_is, rho_oos) / min(rho_is, rho_oos) >= 2.0
say(f"\n- **P1 判定（版(i)・事前固定）: {'PASS' if p1 else 'MISS'}**（ρ_IS {rho_is:.3f} / ρ_OOS {rho_oos:.3f}・しきい 0.5）"
    f"／反証条項 ρ>1.0 = {'**発火＝H113 棄却**' if rej else '不発'}")
say(f"- 条項 (c) IS/OOS 2× 乖離: {max(rho_is,rho_oos)/min(rho_is,rho_oos):.2f}× → {'**単一 ρ を主張しない**' if cond_c else 'OK'}")
R["rho"] = rows; R["P1"] = bool(p1); R["P1_reject"] = bool(rej); R["cond_c"] = bool(cond_c)

# ブートストラップ CI（週末は独立標本として扱う・ブロック不要だが念のため年ブロックも）
rng = np.random.default_rng(1113)
def boot_rho(sel, B=2000):
    ii = np.flatnonzero(sel); out = np.empty(B)
    s2 = np.array([PY1[int(y)][0] for y in yr_w]);
    for b in range(B):
        k = rng.choice(ii, len(ii), replace=True)
        out[b] = np.var(r_w[k], ddof=1) / (np.mean(s2[k]) * np.mean(H[k]))
    return np.quantile(out, [.05, .95])
ci_is = boot_rho(IS); ci_oos = boot_rho(OOS)
say(f"- ρ の 90% bootstrap CI（B=2000）: IS [{ci_is[0]:.3f}, {ci_is[1]:.3f}] / OOS [{ci_oos[0]:.3f}, {ci_oos[1]:.3f}]")
R["rho_ci"] = dict(IS=[float(x) for x in ci_is], OOS=[float(x) for x in ci_oos])

# ---------- 4. P2 実務的な大きさ ----------
day = ts // 86400
uday, first = np.unique(day, return_index=True)
dhi = np.maximum.reduceat(hi, first); dlo = np.minimum.reduceat(lo, first)
drange = dhi - dlo
dwd = ((uday + 4) % 7); trad = dwd <= 4
# 各週末の直前 5 営業日の平均レンジ
dpos = np.searchsorted(uday, day[s_i])
mr = np.empty(n_we)
for k, p in enumerate(dpos):
    w = [drange[q] for q in range(max(0, p - 7), p + 1) if trad[q] and drange[q] > 0][-5:]
    mr[k] = np.mean(w) if w else np.nan
gap_abs = np.abs(P_o_open - P_f)
ratio_p2 = gap_abs / mr
med_p2 = float(np.nanmedian(ratio_p2))
say("\n## P2: |gap| の実務的な大きさ（直前 5 営業日の平均日中レンジ比）")
say(f"- |gap|（USD）分位 p50/75/90/99/max = " + "/".join(f"{np.nanquantile(gap_abs,q):.2f}" for q in (.5,.75,.9,.99)) + f"/{gap_abs.max():.2f}")
say(f"- |gap|/平均日中レンジ 分位 p50/75/90/99/max = " + "/".join(f"{np.nanquantile(ratio_p2,q):.3f}" for q in (.5,.75,.9,.99)) + f"/{np.nanmax(ratio_p2):.3f}")
say(f"- **P2 判定: {'PASS' if med_p2 < 0.35 else 'MISS'}**（median = {med_p2:.3f}・しきい 0.35）")
for name, sel in (("IS", IS), ("OOS", OOS)):
    say(f"  {name}: median {np.nanmedian(ratio_p2[sel]):.3f} / p90 {np.nanquantile(ratio_p2[sel],.9):.3f} / |gap| median {np.median(gap_abs[sel]):.2f} USD")
R["P2_median_ratio"] = med_p2; R["P2"] = bool(med_p2 < 0.35)

# ---------- 5. P3 週末プレミアム（1 時間あたりドリフト） ----------
say("\n## P3: 週末の 1 時間あたりドリフト vs 平日の 1 時間あたりドリフト")
for name, sel in (("IS", IS), ("OOS", OOS)):
    x = r_w[sel] / H[sel]
    mh = np.array([PY1[int(y)][1] for y in yr_w[sel]])
    d = x - mh
    t = float(np.mean(d) / (np.std(d, ddof=1) / np.sqrt(len(d))))
    say(f"- {name}: 週末 drift/h {np.mean(x):+.3e}・平日 drift/h {np.mean(mh):+.3e}・差 {np.mean(d):+.3e}・**t = {t:+.2f}**"
        f"（n={len(d)}）→ {'区別できない' if abs(t)<2 else '**有意差**'}")
    R[f"P3_t_{name}"] = t
    R[f"P3_{name}"] = bool(abs(t) < 2)
say(f"- 週末リターンの符号: 上 {int((r_w>0).sum())} / 下 {int((r_w<0).sum())} / ゼロ {int((r_w==0).sum())}"
    f"・平均 {np.mean(r_w):+.5f}・中央値 {np.median(r_w):+.5f}")

# ---------- 6. P4 条件つき予測可能性 ----------
say("\n## P4: 週末リターンは直前の動きで予測できるか（戦略化はしない・9 条）")
# 金曜セッション = 金曜 00:00 UTC → 停止開始
fr0 = np.searchsorted(ts, (ts[s_i] // 86400) * 86400)
r_fri = lcl[s_i] - lcl[fr0]
pw0 = np.searchsorted(ts, ts[s_i] - 5 * 86400)
r_pw = lcl[s_i] - lcl[pw0]
def corr_t(a, b):
    c = float(np.corrcoef(a, b)[0, 1]); m = len(a)
    t = c * np.sqrt((m - 2) / max(1e-12, 1 - c * c))
    from math import erfc, sqrt
    p = erfc(abs(t) / sqrt(2))   # 正規近似
    return c, t, p
res_p4 = {}
for name, sel in (("IS", IS), ("OOS", OOS)):
    ps = []
    for lab, x in (("r_friday", r_fri), ("r_prev_week", r_pw)):
        c, t, p = corr_t(x[sel], r_w[sel])
        ps.append((lab, c, t, p)); res_p4[f"{name}|{lab}"] = dict(corr=c, t=t, p=p, n=int(sel.sum()))
    ps_sorted = sorted(ps, key=lambda q: q[3])
    holm = []
    for rank, (lab, c, t, p) in enumerate(ps_sorted):
        thr = 0.05 / (len(ps) - rank); holm.append((lab, c, t, p, p < thr))
    for lab, c, t, p, sig in holm:
        say(f"- {name} corr(r_w, {lab:<12}) = **{c:+.4f}**・t {t:+.2f}・p {p:.4f}・Holm 5% {'**有意**' if sig else '非有意'}（n={int(sel.sum())}）")
    if name == "OOS":
        viol = any((abs(c) >= 0.10 and sig) for _, c, _, _, sig in holm)
        say(f"- **P4 判定（OOS・事前固定）: {'MISS → 新仮説として backlog へ登記' if viol else 'PASS（予測可能性なし）'}**")
        R["P4_OOS_violation"] = bool(viol)
R["P4"] = res_p4

# ---------- 7. P5 我々の露出（台帳・記述のみ） ----------
say("\n## P5: 台帳 reaccel closed の週末跨ぎ（記述のみ・事前固定で n<20 なら検定しない）")
say(f"- 台帳の期間はキャッシュ終端 2026-06-30 より後なので、**キャッシュから求めた最頻の停止窓**をカレンダー規則として移す"
    f"（停止開始 金曜 {h_start.most_common(1)[0][0]}:00 UTC 台 → 再開 {h_open.most_common(1)[0][0]}:00 UTC 台）。")
LED = os.path.join(LIVE, "setup_ledger.jsonl")
state = {}; order = []
with open(LED, "r", encoding="utf-8", errors="replace") as f:
    for line in f:
        line = line.strip()
        if not line: continue
        r = json.loads(line); k = r.get("kind")
        if k == "setup" and r.get("id"):
            if r["id"] not in state: order.append(r["id"])
            state[r["id"]] = dict(r)
        elif k == "update" and r.get("target"):
            st = state.setdefault(r["target"], {"id": r["target"]})
            for kk, vv in r.items():
                if kk in ("kind", "logged_at", "target"): continue
                st[kk] = vv
A = []
for sid in order:
    st = state[sid]; ra = st.get("reaccel")
    if not (isinstance(ra, dict) and ra.get("status") == "closed" and ra.get("R") is not None): continue
    if not ra.get("exit_time"): continue
    A.append(dict(t=int(ra["entry_time"]), te=int(ra["exit_time"]), Rv=float(ra["R"]), side=st.get("side")))
A.sort(key=lambda d: d["t"])
h_cl = h_start.most_common(1)[0][0]; h_op = h_open.most_common(1)[0][0]
def crosses_weekend(a, b):
    d0 = a // 86400
    for k in range(-1, int((b - a) // 86400) + 2):
        dd = d0 + k
        if ((dd + 3) % 7) != 4: continue          # 金曜
        cs = dd * 86400 + h_cl * 3600 + 3600      # 金曜の停止開始（最頻時の終わり）
        ce = (dd + 2) * 86400 + h_op * 3600       # 日曜の再開
        if a < ce and b > cs: return True
    return False
cross = np.array([crosses_weekend(d["t"], d["te"]) for d in A])
Rv = np.array([d["Rv"] for d in A])
k = int(cross.sum())
say(f"- 台帳 reaccel closed n={len(A)}・**週末停止を跨いだ本 {k} 本 = {k/len(A)*100:.2f}%**")
say(f"- 跨ぎ本の平均R {Rv[cross].mean():+.4f}（n{k}）/ 非跨ぎ {Rv[~cross].mean():+.4f}（n{int((~cross).sum())}）"
    f"・跨ぎ本の中央値R {np.median(Rv[cross]):+.4f} / 非跨ぎ {np.median(Rv[~cross]):+.4f}")
if k >= 20:
    from math import sqrt
    a1, a2 = Rv[cross], Rv[~cross]
    tt = (a1.mean() - a2.mean()) / sqrt(a1.var(ddof=1) / len(a1) + a2.var(ddof=1) / len(a2))
    say(f"- 事前固定どおり n≥20 なので Welch t = **{tt:+.2f}**（R は優位の大きさの主張に使わない・補遺 D2）")
    R["P5_welch_t"] = float(tt)
else:
    say("- n<20 ＝ 事前固定どおり検定しない（記述のみ）")
R["P5_cross"] = k; R["P5_n"] = len(A)

# ---------- 8. 最重大反証の測れる部分: spread_log は日曜再開を被覆しているか ----------
say("\n## 最重大反証の測れる部分（§5）: 日曜再開スプレッドは我々のデータにあるか")
SP = os.path.join(LIVE, "spread_log.jsonl")
sts = []; ssp = []
with open(SP, "r", encoding="utf-8", errors="replace") as f:
    for line in f:
        try:
            r = json.loads(line)
            sts.append(int(r["ts"])); ssp.append(float(r.get("spread_pt", np.nan)))
        except Exception: pass
sts = np.array(sts, np.int64); ssp = np.array(ssp, float)
swd = ((sts // 86400) + 3) % 7; shr = sts % 86400 // 3600
say(f"- `spread_log.jsonl` n={len(sts):,}・{dt.datetime.fromtimestamp(sts.min(),dt.timezone.utc):%Y-%m-%d} 〜 "
    f"{dt.datetime.fromtimestamp(sts.max(),dt.timezone.utc):%Y-%m-%d}")
sun_open = (swd == 6) & (shr >= h_op) | (swd == 0) & (shr < 1)
say(f"- 曜日別の件数 {dict(collections.Counter(swd.tolist()))}（0=月..6=日）")
say(f"- **日曜 {h_op}:00 UTC 以降の記録 = {int(sun_open.sum())} 件**"
    + (f"・そのスプレッド中央値 {np.nanmedian(ssp[sun_open]):.3f} pt / p90 {np.nanquantile(ssp[sun_open],.9):.3f}" if sun_open.sum() else ""))
say(f"- 比較: 全体のスプレッド中央値 {np.nanmedian(ssp):.3f} pt / p90 {np.nanquantile(ssp,.9):.3f} pt")
R["spread_sunday_n"] = int(sun_open.sum())
R["spread_median_all"] = float(np.nanmedian(ssp))
if sun_open.sum(): R["spread_median_sunday"] = float(np.nanmedian(ssp[sun_open]))

say(f"\n- 実行 {time.time()-t0:.1f} s・既存キャッシュ＋台帳＋spread_log の読みのみ・MT5 非接続・新規 scan なし")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(os.path.join(DATA, "c113a_weekend_variance.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
