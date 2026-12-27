# -*- coding: utf-8 -*-
"""rpg_saveload_demo.py — RPGセーブをJSONに書き出し→読み戻し→続きを遊ぶ。"""
import os, runpy, io, contextlib
from tm_state import Store, Phase

# 前のデモを黙って実行し、その終了時点のsaveを取得
with contextlib.redirect_stdout(io.StringIO()):
    ns = runpy.run_path("rpg_save_demo.py")
save = ns["save"]

path = "savedata.json"
save.save(path)
print(f"書き出し: {path} ({os.path.getsize(path)} bytes)")

loaded = Store.load(path)
same = save.dump() == loaded.dump()
print(f"ロード後のdump()が完全一致: {same}")

print("\n--- ロードしたセーブで続きを遊ぶ ---")
# 未解決だった行商人の噂が、新しい証言で決着する
loaded.report("npc_merchant_A", source="旅の吟遊詩人", claimed_phase=Phase.YUSU, confidence=0.90)
r = loaded.resolve("npc_merchant_A", margin=0.2)
print(f"吟遊詩人(確信0.90)の証言で決着: {r}")
# 希薄化していた行商人に再会 → 注視で＊に復帰
loaded.attend("npc_merchant_A")
m = loaded.get("npc_merchant_A")
print(f"再会: {m} 意味位相={m.meaning.value}")
print("\n行商人の完全な履歴(ロード前の分も含めて残っている):")
for h in m.history:
    print(f"  - {h.op:8s} {h.note[:90]}")
