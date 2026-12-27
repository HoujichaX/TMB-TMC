# -*- coding: utf-8 -*-
"""応用実装§10.5が報告する3つのバグが、この版に存在するかを実行で確かめる。"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + "/../tm_state")
import sys; sys.path.insert(0, HERE + "/../tm_state")
from tm_state import Store, Phase, TMError

def t(label, fn):
    try:
        r = fn()
        print(f"  素通り: {label}  → {r}")
    except TMError as e:
        print(f"  拒否  : {label}  → TMError")

print("【1】invent() に ○ からの再発明ガードがあるか")
s = Store("x")
s.invent("A"); s.recede("A")
print("   A の位相:", s.get("A").phase.value)
t("invent('A') を ○A に対して呼ぶ", lambda: s.invent("A", "再発明").phase.value)
print("   呼んだ後の A:", s.get("A").phase.value)

print("\n【2】combine() に new_name 上書きガードがあるか")
s2 = Store("y")
s2.invent("P", "元の値"); s2.invent("Q"); s2.invent("R")
t("combine('Q','R', new_name='P')", lambda: s2.combine("Q", "R", "P", value="OVERWRITTEN").value)
print("   P の値:", repr(s2.get("P").value))

print("\n【3】materialize_risk() に flag_risk チェックと ○ ガードがあるか")
s3 = Store("z")
t("flag_risk 未登録のまま materialize_risk('N')", lambda: s3.materialize_risk("N").phase.value)
print("   N:", s3.get("N").phase.value, "risk_p =", s3.get("N").risk_p)
s3.invent("K"); s3.recede("K")
t("○K に materialize_risk", lambda: s3.materialize_risk("K").phase.value)
print("   K:", s3.get("K").phase.value)

print("\n【参考】▽ がログタグに残っているか")
s4 = Store("w")
s4.report("V", "sensorA", Phase.YUSU, 0.80)
s4.report("V", "sensorB", Phase.KYOSU, 0.65)
s4.resolve("V")
for h in s4.get("V").history:
    print("   ", h.op, "|", h.note[:46])
