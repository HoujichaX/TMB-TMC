# -*- coding: utf-8 -*-
"""journal.py — savedata.json(tm_state/1)だけを読み、冒険の振り返りを物語として出力する。
Storeのコードには触れない: 保存された history が十分な情報を持っている、という確認でもある。"""
import json, sys, re

path = sys.argv[1] if len(sys.argv) > 1 else "savedata.json"
d = json.load(open(path, encoding="utf-8"))

# 全実体のhistoryを時系列に1本へ畳む(同時刻は出現順を保つ安定ソート)
events = []
for ent in d["entities"]:
    for i, h in enumerate(ent["history"]):
        events.append((h["t"], len(events), ent, h))
events.sort(key=lambda x: (x[0], x[1]))

def say(ent, h):
    n, op, note = ent["name"], h["op"], h["note"]
    if op == "✧":            return f"{n} が現れた。"
    if op == "P1+S1":        return f"{n} が印象に残った(＊)。"
    if op == "M1":           return f"{n} を、忘れないものとして記憶した。"
    if op == "S3":           return f"{n} に目を向け続けた。印象は保たれている。"
    if op == "S2":           return f"{n} への印象が薄れた(＊→？)。"
    if op.startswith("⤋"):   return f"{n} が傷んだ({note})。"
    if op.startswith("⤊"):   return f"{n} が育った({note})。"
    if op == "↻":            return f"{n} は去った(消えたのではなく、○として残る)。"
    if op == "S4":           return f"{n} が戻ってきた。覚えていた分、最初から強く印象に残っている。"
    if op == "↺":            return f"{n} が、{note}。"
    if op == "↺⇒":           return None   # S4/↺側で語り済み
    if op == "↭":            return f"{n} が結ばれた({note})。"
    if op == "unseal":       return f"{n} が元に戻った({note})。"
    if op.startswith("@"):   return f"{n} に外から出来事が起きた: {note}。"
    if op.startswith("≟(未解決)"): return f"{n} について証言が割れ、決められないまま置いた。"
    if op.startswith("≟(採用)"):
        m = re.search(r"却下: (.*?)\(履歴", note)
        who = note.split("の報告")[0]
        return f"{n} について {who} の証言を採用した。退けた証言も記録に残る: {m.group(1) if m else '-'}"
    if op.startswith("≟(報告更新)"): return f"{n} の証言が更新された({note})。"
    return f"{n}: {op} {note}"

import bisect
chs = d.get("chapters", [])
starts = [t for t, _ in chs]
print(f"【{d['subject']} の冒険の記録】")
cur = object()
for k, (_, _, ent, h) in enumerate(events, 1):
    s = say(ent, h)
    if not s:
        continue
    i = bisect.bisect_right(starts, h["t"]) - 1
    label = chs[i][1] if i >= 0 else "(章なし)"
    if label != cur:
        print(f"\n■ {label}")
        cur = label
    print(f"  {s}")

print("\n【いまの状態】")
group = {"●": [], "○": [], "◫": [], "⊘": []}
for e in d["entities"]:
    group[e["phase"]].append(e)
for e in group["●"]:
    tag = {"＊": "印象に残っている", "？": "印象が薄れた", "n/a": ""}[e["meaning"]]
    mem = "・記憶済み" if e["in_memory"] else ""
    print(f"  ● {e['name']:20s} {tag}{mem}")
for e in group["○"]:
    print(f"  ○ {e['name']:20s} 去ったが、痕跡は残っている")
for e in group["⊘"]:
    print(f"  ⊘ {e['name']:20s} {e['absence']}: 自力では戻せない")
if d["pending"]:
    print("\n【決まっていないこと】")
    for n, r in d["pending"].items():
        print(f"  {n}: " + " / ".join(f"{s}={ph}({c})" for s, (ph, c) in r.items()))
else:
    print("\n【決まっていないこと】なし")
