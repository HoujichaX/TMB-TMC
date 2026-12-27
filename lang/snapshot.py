# -*- coding: utf-8 -*-
"""原典・仕様の全式について、切り出した式と検査報告を書き出す(修正前後の差分用)。"""
import sys, json
import measure as m, parse_tmb as T
CH = ["check_operator_args","check_juxtaposition","check_ninshiki","check_hitsubushi","check_oufuku"]
out = {"式": [], "報告": {c: [] for c in CH}, "PM": []}
for g, pat in m.GROUPS.items():
    for v, i, e in m.run(pat)[0]:
        t = T.parse(e); out["式"].append(f"{v}:{i} {e}")
        for c in CH:
            for r in getattr(T, c)(t): out["報告"][c].append(f"{v}:{i} {r}")
        for a, b, h, _ in T.classify_pm(t): out["PM"].append(f"{v}:{i} {a}({b}) {h}")
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
print(len(out["式"]), {c: len(x) for c, x in out["報告"].items()}, "PM", len(out["PM"]))
