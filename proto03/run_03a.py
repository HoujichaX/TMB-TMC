import os
HERE = os.path.dirname(os.path.abspath(__file__))
# -*- coding: utf-8 -*-
import sys, collections
sys.path.insert(0, HERE + "/../lang")
import parse_tmb as T
from prog_03a import PROGRAM

ok = collections.Counter(); ng = []
for stage, name, src in PROGRAM:
    try:
        T.parse(src); ok[stage] += 1
    except T.Fail as e:
        ng.append((stage, name, src, e.why, e.at))
    except Exception as e:
        ng.append((stage, name, src, type(e).__name__ + ": " + str(e), ""))

tot = len(PROGRAM)
print(f"03-A  式 {tot}個 / 通った {sum(ok.values())} / 落ちた {len(ng)}\n")
for stage in ["観測","問題認識","目的設定","委託","共同拘束","報告受領","評価","判断","記録"]:
    n = sum(1 for s,_,_ in [(a,b,c) for a,b,c in [(x[0],x[1],x[2]) for x in PROGRAM]] if s == stage)
    print(f"  {stage:6} {ok[stage]}/{n}")
if ng:
    print("\n=== 落ちた式(TMBの課題) ===")
    for stage, name, src, why, at in ng:
        print(f"  [{stage}] {name}")
        print(f"    {src}")
        print(f"    → {why} @{at!r}")
