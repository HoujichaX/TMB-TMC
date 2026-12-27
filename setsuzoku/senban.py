# -*- coding: utf-8 -*-
"""旋盤。訳せる ○ と訳せない ○ を、同じ書き方で試す。使い方: senban.py 帳簿の書き先 [辞書]"""
import sys
from tmc import *
ki = lambda x: isinstance(x, Todoita)
a = Shutai("A", "R1", sys.argv[1])
if len(sys.argv) > 2: a.jisho_yomu(sys.argv[2])
a.danmen(); x = a.miru()
if ki(x):
    a.kaku(f"③ 『{x.siki}』_A")
    a.kaku(a.nagare("切削流AB") + " ￠(Layer3)")            # 辞書の流れを展開して見る
a.danmen(); y = a.miru()
if ki(y):
    a.kaku(f"③ 『{y.siki}』_A")
    a.yakusu("○切粉", "h", "質量")                          # 物理実体。対応があれば訳せる
    a.yakusu("○切粉", "h", "体積")
a.danmen(); z = a.miru()
if ki(z):
    a.kaku(f"③ 『{z.siki}』_A")
    a.kaku("●稼働 → ○稼働 ; ●停止")
    a.yakusu("○停止", "h", "時刻")                          # 履歴上の位相。対応が無ければ空復帰
a.atsumeru(); a.owaru()
