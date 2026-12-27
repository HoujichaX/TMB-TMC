import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + "/../tm_state")
import sys, json; sys.path.insert(0, HERE + "/../tm_state")
from tm_state import Store, TMError
import time

s = Store(subject="検査員")
s.invent("機械", value="稼働中")
now = time.time()
# 過去の稼働開始を、いま特定する。τ₁は3600秒前、τ₂はいま。
s.begin_event("機械", "稼働区間", "ログから開始時刻を特定", at=now - 3600)
# 終了だけ観測。開始はいつか分からない切り出し。
s.end_event("機械", "停止事案", "止まっているのを発見", at=now)
# 指定はしたが、どの断面かは分からない切り出し。
s.begin_event("機械", "異音期間", "いつからか不明だが異音が始まっている")
# 予告: これから始める点検
s.begin_event("機械", "点検", "明日やる", at=now + 86400)

for label, c in s.cuts("機械").items():
    def f(x): return "—" if x is None else (f"{x-now:+.0f}s" if x else "?")
    b, e = c["▷"], c["◁"]
    print(f"  [{label}]")
    print(f"     ▷ " + ("未指定" if b is None else f"τ₁={f(b['τ1'])}  τ₂={f(b['τ2'])}"))
    print(f"     ◁ " + ("未指定" if e is None else f"τ₁={f(e['τ1'])}  τ₂={f(e['τ2'])}"))
    print(f"     両側指定={c['marked_both']}  区間として読める={c['range_known']}")

print("\n  dump:", [l for l in s.dump().splitlines() if "機械" in l][0].split("  ")[0])

print("\n--- 保存・再読込")
s2 = Store.from_dict(json.loads(json.dumps(s.to_dict())))
same = s.cuts("機械") == s2.cuts("機械")
print("  cuts 一致:", same)

print("\n--- 旧形式(τ₂のみ)からの読み込み")
d = s.to_dict()
for x in d["entities"]:
    for b in x.get("boundaries", ()):
        b["t"] = b.pop("t_marked"); b.pop("t_target")
s3 = Store.from_dict(d)
c = s3.cuts("機械")["稼働区間"]
print(f"  稼働区間 ▷: τ₁={c['▷']['τ1']} τ₂={'有' if c['▷']['τ2'] else '無'}  区間として読める={c['range_known']}")
