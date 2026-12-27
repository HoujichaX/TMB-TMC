import os
HERE = os.path.dirname(os.path.abspath(__file__))
# -*- coding: utf-8 -*-
import sys; sys.path.insert(0,HERE + "/../lang")
import parse_tmb as T
from prog_03a import PROGRAM
from expect_03a import EXPECT
assert len(PROGRAM)==len(EXPECT),(len(PROGRAM),len(EXPECT))
ng=0
for (st,nm,s),(m,b) in zip(PROGRAM,EXPECT):
    try: g=T.parse(s)
    except T.Fail as e: g=f"拒否 {e}"
    if g!=("式",m,b): ng+=1; print("NG",st,nm,s,"\n  期待",("式",m,b),"\n  実際",g)
    for c in ("check_operator_args","check_juxtaposition","check_ninshiki","check_hitsubushi"):
        if not isinstance(g,str):
            for x in getattr(T,c)(g): print("  報告",c,x)
print(f"03-A 構造照合: OK {len(PROGRAM)-ng} / NG {ng}"); sys.exit(bool(ng))
