# -*- coding: utf-8 -*-
"""B 原因の分析。第三引数で B 自身の振る舞いを変える: 通常 / 分析中 / 辞退 / 落ちる"""
import sys
from tmc import *
b = Shutai("B", "R2", sys.argv[1]); mode = sys.argv[2]
while True:
    x = b.matsu()
    if isinstance(x, Mado): break
    if not isinstance(x, Todoita): continue
    if x.shubetsu != "報告":                      # 届いたことは残す。中身は使わない
        b.danmen(); b.kaku(f"③ 『●{x.shubetsu}の受領({x.id})』_B"); continue
    if x.siki.startswith("●委託_"):
        t = b.danmen(); b.kaku(f"③ 『{x.siki}』_B")
        b.kaku(f"『{x.siki}』_B + ○先行履歴_B ↺ ⇒ ●判断_B(受諾 ∣ ◫, {t})")
        b.dasu("A", "●受諾_{B→A}(原因分析)")
        if mode == "落ちる": sys.exit(1)           # 帳簿を残さずに終わる
        t = b.danmen(); y = b.miru()
        if mode == "辞退" or isinstance(y, Michaku):
            b.kaku("《◫波形》_B"); b.kaku(f"《◫波形》_B ⇒ ●判断_B(辞退 ∣ ◫波形, {t})"); b.dasu("A", "●辞退_{B→A}(原因分析)")
        elif mode == "分析中":
            b.kaku(f"③ 『{y.siki}』_B"); b.kaku("《◫原因》_B")
        else:
            b.kaku(f"③ 『{y.siki}』_B"); mi = "《●軸受摩耗[0.7] ●緩み[0.3]》"
            b.kaku(f"『{y.siki}』_B ⟹ {mi}_B"); b.dasu("A", f"●report_{{B→A}}({mi} ∣ R2)")
    elif x.siki.startswith("●再送要求_"):
        t = b.danmen(); b.kaku(f"③ 『{x.siki}』_B")
        if mode == "分析中": b.kaku(f"《◫原因》_B ⇒ ●判断_B(保留 ∣ ◫原因, {t})")
    else:                                         # 使い道の無いものも、届いたことは残す
        b.danmen(); b.kaku(f"③ 『{x.siki}』_B")
b.owaru()
