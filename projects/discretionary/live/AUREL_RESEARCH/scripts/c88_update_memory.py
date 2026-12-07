# -*- coding: utf-8 -*-
"""cycle88 — backlog の壊れた追記を取り除いて正しいブロックを入れ、DATA_MAP の索引に 1 行足す。
研究記憶（backlog.md / DATA_MAP.md）の更新のみ。AUREL_RESEARCH 配下だけを書く。"""
import io, os, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BL = os.path.join(BASE, "backlog.md")
DM = os.path.join(BASE, "DATA_MAP.md")
BLK = os.path.join(BASE, "data", "c88_backlog_block.md")

t = io.open(BL, encoding="utf-8").read()
i = t.rindex(u"\n## cycle88")
before = t[:i]
assert u"cycle88" not in before, "cycle88 が複数ある"
blk = io.open(BLK, encoding="utf-8").read()
io.open(BL, "w", encoding="utf-8").write(before.rstrip(u"\n") + u"\n" + blk)
print("backlog: removed %d chars of broken block, wrote %d chars" % (len(t) - i, len(blk)))

# DATA_MAP: 索引（1 行目）に追記 + §1 に道具の 1 行
d = io.open(DM, encoding="utf-8").read()
lines = d.split(u"\n")
add = (u"／12-07 cycle88 §1 **barrier 族の分解能フロンティア（ローリング σ₁ で w/σ₁ 固定・無次元幅 格子）の道具**"
       u"（t は w に ^+0.33〜0.37 でしか伸びない・w/σ₁ 6→12 で m1 の符号が反転・**全 w で n_req/n ≈ 1.6〜2.6 倍 標本不足**"
       u"・条件つき 三分位は 6.81 倍＝年 180 本で約 10 年）＋ **c84 の ρ ∝ w^1.73〜1.82 を訂正**"
       u"（ローリング σ₁ 下の clean 区間は +1.30〜+1.60・w/σ₁<12 では符号反転で法則が適用できない・"
       u"w/σ₁=48 の hmax=1440 打切り 39.6% は m1 を 3 倍 **薄める**＝作らない）＋ **恒等式 x_t = y_t·y_(t−1) = s_t**"
       u"（barrier 連鎖の継続統計は独立 ±1 の平均 → 検出力/サイズ/プラセボが 1 秒で出る）"
       u"・§6 XAU_daily_er.csv の known 列での厳密に過去な突合（searchsorted・pandas の単位の罠 c70 を回避）"
       u"・方法論候補 238（事前固定に検出力を書け＝複合判定規則は MDE だけでは過小評価）/239（弾性は clean 区間で fit）/240（k 分位の攻撃には暦ずらし偽メーター）")
assert u"cycle88" not in lines[0]
lines[0] = lines[0] + add
io.open(DM, "w", encoding="utf-8").write(u"\n".join(lines))
print("DATA_MAP: index line %d -> %d chars" % (len(d.split(u"\n")[0]), len(lines[0])))
