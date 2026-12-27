import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + "/../tm_state")
# -*- coding: utf-8 -*-
import sys; sys.path.insert(0, HERE + "/../tm_state")
from tm_state import Store, Phase, TMError
import json, tempfile, os

def t(label, fn):
    try:
        fn(); print(f"  素通り: {label}")
    except TMError as e:
        print(f"  拒否  : {label}\n          → {str(e)[:78]}")

print("【1】稼働中の機械に、途中から観測を始める")
s = Store("B")
s.invent("機械", "稼働中")
s.begin_event("機械", "観測区間1", "ここから見始めた")
print("  位相:", s.get("機械").phase.value, " ← ▷で位相は変わらない")
print("  切り出し:", {k: {"▷": bool(v["▷"]), "◁": bool(v["◁"]), "範囲確定": v["range_known"]}
                      for k, v in s.cuts("機械").items()})
print("  → 稼働開始境界は《◫》のまま。▷観測開始は、機械の生成を意味しない")

print("\n【2】同じ対象に、複数の粒度で切り出す")
s.begin_event("機械", "工程A"); s.end_event("機械", "工程A")
s.begin_event("機械", "工程B")
for k, v in s.cuts("機械").items():
    print(f"  {k:10s} ▷={'有' if v['▷'] else '◫'} ◁={'有' if v['◁'] else '◫'} 範囲確定={v['range_known']}")

print("\n【3】終了だけを観測した場合(▷が無くても◁は書ける)")
s.end_event("機械", "誰かが止めた", "停止報告だけ届いた")
v = s.cuts("機械")["誰かが止めた"]
print(f"  ▷={'有' if v['▷'] else '◫'} ◁={'有' if v['◁'] else '◫'} → 開始境界は未確定のまま")

print("\n【4】禁止されること")
t("◫の対象に ▷ を指定(境界指定で実体を立てる)", lambda: s.begin_event("未観測の何か", "x"))
s.seal("封印", hard=True, reason="テスト")
t("⊘の対象に ▷ を指定", lambda: s.begin_event("封印", "x"))
t("同じ切り出しに ▷ を二度(過去の境界の上書き)", lambda: s.begin_event("機械", "工程A"))

print("\n【5】境界は○になっても残る")
s.recede("機械", "停止")
print("  位相:", s.get("機械").phase.value, "/ 切り出し数:", len(s.cuts("機械")))
s.begin_event("機械", "停止後の点検")
print("  ○に対する▷も可能(去ったものの区間を後から切り出す):", "停止後の点検" in s.cuts("機械"))

print("\n【6】保存と復元")
fd, tmp = tempfile.mkstemp(suffix=".json"); os.close(fd)
s.save(tmp); s2 = Store.load(tmp)
print("  復元後の切り出し:", sorted(s2.cuts("機械").keys()))
os.unlink(tmp)

print("\n【dump】")
for l in s.dump().split("\n"):
    if l.startswith(("●","○","◫","⊘")): print(" ", l.strip())
