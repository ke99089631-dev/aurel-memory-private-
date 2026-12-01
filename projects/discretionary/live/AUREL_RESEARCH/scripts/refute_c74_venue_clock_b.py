# -*- coding: utf-8 -*-
"""
[反証レーン 2026-12-01・2 走目] 1 走目（refute_c74_venue_clock.py）の続き。

1 走目の結果:
 - B1 床の人工物: ET08–11 は rv=0 ゼロ日＝**c74 の数値は無傷**（ET12 の 0.12× だけは 1 日の全flat日が原因で
   正しくは 0.20×・t は −4.1 → −8.0 と**強くなる**）。ET13–16 の t −8〜−12 は log(1e-9) の床の産物。
 - B9 分解: ET03–12 の薄さは **ほぼ全部「値幅」側**（本数の寄与 0〜5%）＝「配信が気配を間引いている」説は死亡。c74 に有利。
 - B3: 「米休の London 朝 0.63 は英休の 0.67 より深い」は **ET03–06 すべて |t| ≤0.75 ＝区別不能（破断）**。
 - B4: 格子 max|t| 2.17 は プラセボ暦の帰無 95% 分位 2.33 **未満**（p 0.097）＝「t −2.2」は選択後に引用できない。
   ただし最薄比 0.67× は帰無 5% 分位 0.73× を下回る（p 0.003）＝**深さは選択補正後も生きる**。
 - B5: sd(z_boot) 1.183（「2 倍」は破断）・だが **z_boot の平均 −0.607**＝中心のずれは実在（c74 に有利）。
   置換は較正済み（sd 0.875・p≤0.05 が 6.0%）。
 - B6: 置換 p に Bonferroni を当てると USO×LON が **p 0.0069 → 補正後 0.041 ＝生き残る**（破断）。
 - B7: 同一セルの縮小率は 1.31〜1.62×（「2 倍」は破断）。THIN 自身の置換 p は 0.0044。

2 走目の事前固定（数字を見る前）:
C1 [非対称の公正な検定・c74 が走らせていない]: 事実 4 の中身は交差の漏れ出し
   「米休 → London 朝 −0.502」vs「英休 → 米国窓 −0.165」。この**差 −0.337 に se を付けて検定**する。
   破断条件: |t| < 2 なら非対称そのものが未検定。
C2 [比例漏れ出し（＝非対称なし）の帰無]: 双線形統計量 g = Δoth(UK)·Δown(US) − Δoth(US)·Δown(UK)。
   比例（どちらの暦も自窓効果の同じ割合を相手窓に漏らす）なら g = 0。破断条件: bootstrap 95%CI が 0 を含むなら
   「非対称は一方向」は**処置強度の差と区別できない**（c74 §5 が ρ1 検定について書いた指摘が、事実 4 にも当たる）。
C3 [レジーム部分集合]: USO を祝日種別に分解し、**欧州が完全に営業している純粋な月曜休（MLK/大統領/労働者）**と
   **季節性のある休（感謝祭/独立記念日）**で London 朝の薄さを分ける。破断条件: 純粋月曜休で薄さが消える
   （|t| <2 かつ 比 ≥0.85）なら、「米国暦が支配」は暦でなく季節・休暇の話。
C4 [look-ahead]: 対照は ±7/14/21/28 日＝**未来日を含む**。後方のみ（−7/−14/−21/−28）で再測。
   破断条件: 後方のみで符号が反転または |t| が半分以下なら、対照の構成に依存している。
C5 [コスト倍]: 唯一の経済主張 H3（π）は 1 倍コストで既に受取り不可（+0.064 bp vs 1.22 bp）。
   2 倍にしても結論は変わらない＝反証の余地なし、と明記して終える（新しい計算はしない）。

キャッシュのみ・scan 無し・外部通信なし・発注なし・書き込みは AUREL_RESEARCH 配下のみ。seed 20261201。
"""
import os, time, math, datetime as dt
import numpy as np, pandas as pd
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "refute_c74_venue_clock_b.md"); L = []
NY = "America/New_York"; SEED = 20261201; rng = np.random.default_rng(SEED)
def say(s=""):
    print(s, flush=True); L.append(s)
say(f"# [REFUTE c74 / 2 走目] 非対称の公正な検定・比例帰無・レジーム分解・look-ahead — {time.strftime('%Y-%m-%d %H:%M')} (scripts/refute_c74_venue_clock_b.py)")

_KEEP_OUT, _KEEP_L = OUT, L
exec(open(os.path.join(HERE,"refute_c74_venue_clock.py"),encoding="utf-8").read().split("# ================= S1")[0].split('"""')[2])
OUT, L = _KEEP_OUT, _KEEP_L   # 1 走目の出力ファイルを絶対に上書きしない
def say(s=""):
    print(s, flush=True); L.append(s)

say(f"\n_UKO {len(UKO)} 日・USO {len(USO)} 日・在 2010-20_")

def grp(mask,nfw,lo=2010,hi=2020,back_only=False):
    global controls_for
    if back_only:
        def cf(i,e):
            out=[]
            for k in (7,14,21,28):
                j=i-(k//7)*5
                if 0<=j<N and ddate[j]==ddate[i]-dt.timedelta(days=k) and not is_hol[j] and not is_ev[j] and e[j]: out.append(j)
            return out
        e=np.isfinite(nfw)&(nfw>=0.5); hs=np.where(mask&e&~is_ev)[0]
        cs=np.array(sorted(set(j for i in hs for j in cf(i,e))),int)
    else:
        hs,cs=groups(mask,nfw)
    return hs[(yr[hs]>=lo)&(yr[hs]<=hi)], cs[(yr[cs]>=lo)&(yr[cs]<=hi)]
def lrv(M,rows):
    v=day_sums(M,rows)["rv"]; v=v[np.isfinite(v)&(v>0)]; return np.log(v)

# ================= C1: 交差の漏れ出しの差を検定 =================
say("\n## C1 事実 4 の中身＝交差の漏れ出し。その差に se を付ける（c74 はこの検定を走らせていない）")
hsK,csK = grp(inset(UKO),nfLON); hsU,csU = grp(inset(USO),nfTW)
A=lrv(TWM,hsK); B=lrv(TWM,csK)       # 英休 → 米国窓（相手窓）
C=lrv(LONM,hsU); D=lrv(LONM,csU)     # 米休 → London 朝（相手窓）
dUKonUS=A.mean()-B.mean(); dUSonLON=C.mean()-D.mean()
se=math.sqrt(A.var(ddof=1)/len(A)+B.var(ddof=1)/len(B)+C.var(ddof=1)/len(C)+D.var(ddof=1)/len(D))
tt=(dUSonLON-dUKonUS)/se
ovl=len(set(csK.tolist())&set(csU.tolist()))
say(f"- 英休 → 米国窓 (USW): **{dUKonUS:+.3f}**（{math.exp(dUKonUS):.2f}×・n {len(A)}/{len(B)}）")
say(f"- 米休 → London 朝 (LON): **{dUSonLON:+.3f}**（{math.exp(dUSonLON):.2f}×・n {len(C)}/{len(D)}）")
say(f"- **差 = {dUSonLON-dUKonUS:+.3f}・se {se:.3f}・t {tt:+.2f}** → " + ("**非対称は絶対値としては実在（C1 では壊れない）**" if abs(tt)>=2 else "**非対称は未検定（C1 破断成立）**"))
say(f"- 対照日の重なり {ovl} 日（独立性の目安・両群の対照は季節が違うのでほぼ別集合）")

# ================= C2: 比例漏れ出し（非対称なし）の帰無 =================
say("\n## C2 比例漏れ出しの帰無 g = Δoth(UK)·Δown(US) − Δoth(US)·Δown(UK) = 0（処置強度で割らずに検定）")
ownK=lrv(LONM,hsK).mean()-lrv(LONM,csK).mean(); ownU=lrv(TWM,hsU).mean()-lrv(TWM,csU).mean()
g=dUKonUS*ownU-dUSonLON*ownK
def bs_g(Bn=4000):
    pk_o=lrv(LONM,hsK); pk_oc=lrv(LONM,csK); pk_t=lrv(TWM,hsK); pk_tc=lrv(TWM,csK)
    pu_o=lrv(TWM,hsU); pu_oc=lrv(TWM,csU); pu_t=lrv(LONM,hsU); pu_tc=lrv(LONM,csU)
    out=np.empty(Bn)
    for j in range(Bn):
        f=lambda x: x[rng.integers(0,len(x),len(x))].mean()
        ok_=f(pk_o)-f(pk_oc); ot_=f(pk_t)-f(pk_tc); ou_=f(pu_o)-f(pu_oc); ut_=f(pu_t)-f(pu_tc)
        out[j]=ot_*ou_-ut_*ok_
    return out
bg=bs_g()
lo,hi=np.percentile(bg,[2.5,97.5])
say(f"- Δown(UK) {ownK:+.3f}・Δown(US) {ownU:+.3f}・Δoth(UK) {dUKonUS:+.3f}・Δoth(US) {dUSonLON:+.3f}")
say(f"- **g = {g:+.4f}・bootstrap 95%CI [{lo:+.4f}, {hi:+.4f}]・片側 p(g≥0) = {np.mean(bg<=0):.3f}**")
say(f"- 漏れ出し率 s_UK = {dUKonUS/ownK:.3f}／s_US = {dUSonLON/ownU:.3f}（点推定では**英休の方が割合として大きく漏れる**＝c74 の向きと逆）")
say("- 判定: " + ("**CI が 0 を含む → 比例漏れ出し（非対称なし）を棄却できない＝『非対称は一方向』は処置強度の差と区別不能（C2 破断成立）**" if lo<=0<=hi else "比例帰無は棄却＝非対称は正規化後も残る"))

# ================= C3: USO の祝日種別（レジーム部分集合） =================
say("\n## C3 USO を種別に分解 — 「米国暦が支配」は純粋な月曜休でも成立するか（欧州は完全に営業）")
say("| 種別 | 曜日 | n_HS/n_C | London 朝 Δlog RV (t) | 比 | 米国窓 Δlog RV (t) | 比 |")
say("|---|---|---|---|---|---|---|")
PURE=("MLK","Presidents","Labor"); SEAS=("Thanksgiving","July4","Juneteenth")
agg={}
for kind in PURE+SEAS:
    dd={d for d,k in USO.items() if k==kind}
    if not dd: continue
    hs,cs=grp(inset(dd),nfLON)
    if len(hs)<4: say(f"| {kind} | | {len(hs)} | n 不足 | | | |"); continue
    a,b=lrv(LONM,hs),lrv(LONM,cs); d1,t1=welch(a,b)
    hs2,cs2=grp(inset(dd),nfTW); a2,b2=lrv(TWM,hs2),lrv(TWM,cs2); d2,t2=welch(a2,b2)
    wd=sorted(set(d.weekday() for d in dd)); agg[kind]=(d1,t1,len(hs))
    say(f"| {kind} | {','.join('月火水木金'[w] for w in wd)} | {len(hs)}/{len(cs)} | **{d1:+.3f} ({t1:+.2f})** | {math.exp(d1):.2f}× | {d2:+.3f} ({t2:+.2f}) | {math.exp(d2):.2f}× |")
for lab,ks in (("純粋月曜休 (MLK/大統領/労働者)",PURE),("季節性 (感謝祭/独立/Juneteenth)",SEAS)):
    dd={d for d,k in USO.items() if k in ks}
    hs,cs=grp(inset(dd),nfLON); a,b=lrv(LONM,hs),lrv(LONM,cs); d1,t1=welch(a,b)
    hs2,cs2=grp(inset(dd),nfTW); d2,t2=welch(lrv(TWM,hs2),lrv(TWM,cs2))
    say(f"| **{lab}** | | {len(hs)}/{len(cs)} | **{d1:+.3f} ({t1:+.2f})** | **{math.exp(d1):.2f}×** | {d2:+.3f} ({t2:+.2f}) | {math.exp(d2):.2f}× |")
    if ks is PURE: pure_res=(d1,t1,math.exp(d1))
say("- 判定（C3）: " + ("**純粋月曜休でも London 朝は薄い → レジーム分解では壊れない**" if (abs(pure_res[1])>=2 and pure_res[2]<0.85) else "**純粋月曜休では消える＝季節の話（C3 破断成立）**") + f"（純粋月曜休 {pure_res[2]:.2f}× t {pure_res[1]:+.2f}）")

# ================= C4: look-ahead（後方のみ対照） =================
say("\n## C4 look-ahead 検査 — 対照の ±k 週は未来日を含む。後方のみ（−7/−14/−21/−28）で再測")
say("| セル | 対照 | n_HS/n_C | Δlog RV (t) | 比 |")
say("|---|---|---|---|---|")
for nm,mask,M,nfw in (("PC_UK（UKO×LON）",inset(UKO),LONM,nfLON),("USO×LON",inset(USO),LONM,nfLON),("USO×USW",inset(USO),TWM,nfTW)):
    for lab,bo in (("±両側（c74 原型）",False),("後方のみ",True)):
        hs,cs=grp(mask,nfw,back_only=bo)
        d,t=welch(lrv(M,hs),lrv(M,cs))
        say(f"| {nm} | {lab} | {len(hs)}/{len(cs)} | {d:+.3f} ({t:+.2f}) | {math.exp(d):.2f}× |")

# ================= C2b: D_ρ1 の後方のみ（念のため ρ1 側も） =================
say("\n### C4b ρ1 側も後方のみで（置換 p 付き）")
rho=lambda a,b: a.sum()/b.sum()
def dperm2(M,hs,cs,B=20000):
    pool=np.concatenate([hs,cs]); k=len(hs); S=day_sums(M,pool); a,b=S["a"],S["b"]; out=np.empty(B)
    for j in range(B):
        idx=rng.permutation(len(pool)); out[j]=rho(a[idx[:k]],b[idx[:k]])-rho(a[idx[k:]],b[idx[k:]])
    return out
say("| セル | 対照 | n_HS/n_C | D_ρ1 | 置換 平均／sd | 置換 p |")
say("|---|---|---|---|---|---|")
for nm,mask,M,nfw in (("UKO×LON",inset(UKO),LONM,nfLON),("USO×LON",inset(USO),LONM,nfLON),("THIN×USW（c69）",inset(set(US_THIN)),TWM,nfTW)):
    for lab,bo in (("±両側",False),("後方のみ",True)):
        hs,cs=grp(mask,nfw,back_only=bo)
        S1=day_sums(M,hs); S2=day_sums(M,cs); Dv=rho(S1["a"],S1["b"])-rho(S2["a"],S2["b"])
        nl=dperm2(M,hs,cs,B=8000); p=(np.sum(nl<=Dv)+1)/(len(nl)+1)
        say(f"| {nm} | {lab} | {len(hs)}/{len(cs)} | {Dv:+.4f} | {nl.mean():+.4f}／{nl.std(ddof=1):.4f} | **{p:.4f}** |")

say(f"\n## C5 コスト倍: 唯一の経済主張 H3 は π 在 +0.064 bp/本 vs 往復 1.22 bp＝**1 倍で既に受取り不可**。2 倍にしても符号は変わらず、反証の余地なし（新計算なし）。ゲート㉛ も n 26・MDE 0.355R で c74 自身が決着不能と宣言済み。")
say(f"\n_実行 {time.time()-T0:.1f} s・seed {SEED}・キャッシュのみ・scan 無し・発注なし・書き込みは AUREL_RESEARCH 配下のみ_")
open(OUT,"w",encoding="utf-8").write("\n".join(L)+"\n"); print("saved",OUT)
