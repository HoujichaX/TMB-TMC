import os
HERE = os.path.dirname(os.path.abspath(__file__))
# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, HERE + "/../lang")
import parse_tmb as T
from prog_03a import PROGRAM

def sh(n, d=0):
    pad = "  " * d
    if isinstance(n, tuple):
        head = n[0]
        rest = n[1:]
        if all(not isinstance(x, (tuple, list)) for x in rest):
            return f"{pad}({head} {' '.join(repr(x) for x in rest)})"
        out = [f"{pad}({head}"]
        for x in rest:
            if isinstance(x, (tuple, list)):
                out.append(sh(x, d+1))
            else:
                out.append(f"{pad}  {x!r}")
        out.append(f"{pad})")
        return "\n".join(out)
    if isinstance(n, list):
        return "\n".join(sh(x, d) for x in n)
    return f"{pad}{n!r}"

pick = [int(a) for a in sys.argv[1:]] if len(sys.argv) > 1 else range(len(PROGRAM))
for i in pick:
    stage, name, src = PROGRAM[i]
    print(f"--- [{i}] {stage}/{name}")
    print(f"    {src}")
    print(sh(T.parse(src), 1))
