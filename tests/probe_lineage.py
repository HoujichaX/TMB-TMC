import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + "/../tm_state")
import sys; sys.path.insert(0, HERE + "/../tm_state")
from tm_state import Store, TMError

def show(t): print("\n--- " + t)

s = Store(subject="probe")
show("1. 不完全な系譜からの派生")
s.invent("x0"); s.recede("x0")
s._entities["x0"].lineage_complete = False          # 旧形式から読んだ想定
s.echo("x0", "x1"); s.recede("x1")
s.echo("x1", "x2")
for n in ("x0","x1","x2"):
    print(f"  {n}: 系譜={sorted(s.lineage(n)[0])} 完全={s.lineage(n)[1]}")

show("2. 同じ祖先を複数経路から継承")
t = Store(subject="probe")
t.invent("anc"); t.recede("anc")
t.echo("anc", "pA"); t.echo_src = None
t.recede("anc") if t._entities["anc"].phase.name != "KYOSU" else None
print("  ancの位相:", t._entities["anc"].phase.value)
t.echo("anc", "pB")
print(f"  pA: {sorted(t.lineage('pA')[0])}  pB: {sorted(t.lineage('pB')[0])}")
try:
    t.combine("pA", "pB", "merged")
    print(f"  merged: 系譜={sorted(t.lineage('merged')[0])} 完全={t.lineage('merged')[1]}")
except TMError as e:
    print("  TMError:", e)

show("3. 自己参照 / 循環")
u = Store(subject="probe")
u.invent("a"); u.recede("a")
try:
    u.echo("a", "a"); print(f"  素通り: echo('a','a') → 系譜={sorted(u.lineage('a')[0])} 位相={u._entities['a'].phase.value}")
except TMError as e:
    print("  TMError:", e)
v = Store(subject="probe")
v.invent("p"); v.recede("p"); v.echo("p","q"); v.recede("q"); v.recede("p") if False else None
print("  pの位相:", v._entities["p"].phase.value, " qの位相:", v._entities["q"].phase.value)
try:
    v.echo("q", "p"); print(f"  素通り: 循環 q→p → p系譜={sorted(v.lineage('p')[0])}")
except TMError as e:
    print("  TMError:", e)

show("4. 保存・再読込")
w = Store(subject="probe")
w.invent("k"); w.recede("k"); w.echo("k","m")
w._entities["m"].lineage_complete = False
w.invent("solo")
import json
d = json.loads(json.dumps(w.to_dict()))
w2 = Store.from_dict(d)
for n in ("m","solo"):
    print(f"  {n}: 前={w.lineage(n)}  後={w2.lineage(n)}")
