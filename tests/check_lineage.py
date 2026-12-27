import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + "/../tm_state")
# -*- coding: utf-8 -*-
import sys; sys.path.insert(0, HERE + "/../tm_state")
from tm_state import Store, Phase, TMError
import json, tempfile, os

print("【犬の例】dogA → dogB → dogC の鎖が、集合として溜まるか")
s = Store("girl")
s.invent("dogA", "初代")
s.recede("dogA", "死んだ")
s.echo("dogA", "dogB", "二代目")
s.recede("dogB", "死んだ")
s.echo("dogB", "dogC", "三代目")
for n in ("dogA", "dogB", "dogC"):
    lin, complete = s.lineage(n)
    cnt, _ = s.lineage_count(n)
    print(f"  {s.get(n)!r:28s} 系譜={sorted(lin)} 完全={complete} ゝ{cnt}")

print("\n【集合なので、二重に入れても増えない】")
s.recede("dogC"); s.echo("dogC", "dogD")
s.recede("dogA") if s.get("dogA").phase is Phase.YUSU else None
s.echo("dogA", "dogE")          # dogA からもう一本分岐
print(f"  dogD: {sorted(s.lineage('dogD')[0])}")
print(f"  dogE: {sorted(s.lineage('dogE')[0])}  ← 分岐しても、それぞれの鎖だけを持つ")

print("\n【◫系譜: 祖先が無いことと、祖先が分からないことは別】")
s2 = Store("x"); s2.invent("atom")
lin, comp = s2.lineage("atom")
print(f"  invent した実体      : 系譜={sorted(lin)} 完全={comp}  ← 空集合だが、確定している")

print("\n【旧形式(tm_state/1)の保存データを読むと、系譜は◫になる】")
old = json.load(open(HERE + "/../tm_state/sample_saves/savedata.json", encoding="utf-8"))
print("  読む形式:", old["format"])
st = Store.from_dict(old)
name = next(iter(st._entities))
lin, comp = st.lineage(name)
cnt, comp2 = st.lineage_count(name)
print(f"  {name}: 系譜={sorted(lin)} 完全={comp}  ゝ{cnt}(完全={comp2} → 下限)")

print("\n【新形式(tm_state/2)で往復すると、系譜が保たれる】")
fd, tmp = tempfile.mkstemp(suffix=".json"); os.close(fd)
s.save(tmp)
d = json.load(open(tmp, encoding="utf-8"))
print("  書いた形式:", d["format"])
s3 = Store.load(tmp)
for n in ("dogC", "dogD"):
    lin, comp = s3.lineage(n)
    print(f"  {n}: 系譜={sorted(lin)} 完全={comp}")
os.unlink(tmp)

print("\n【dump の表示】")
print("\n".join(l for l in s.dump().split("\n") if l.startswith(("●","○","◫","⊘","===")))[:400])
