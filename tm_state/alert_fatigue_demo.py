# -*- coding: utf-8 -*-
"""
alert_fatigue_demo.py — Layer4(P1・M1・S1・S2・S3・S4)を使った「アラート疲れ」の実演。

シナリオ:監視エージェントに、同じ種類の軽微なアラート(disk_usage_warning)が
繰り返し来る。最初は観測(observe)して有意味(＊)に扱うが、毎回人間に報告すると
アラート疲れを起こす。注視(attend)されないまま時間が経つと、法則S2により
自動的に希薄化(？)し、以後はエージェントが「もう個別報告は不要」と判断できる。

一方、全く新しい種類のアラート(disk_usage_warningとは別の実体)が来たときは、
記憶に無い新規のものなので、ちゃんと＊として立ち上がり、報告対象になる
——「アラート自体を無視するようになる」のではなく、「同じパターンの繰り返しだけ
希薄化する」という区別がついている点がポイント。
"""
from tm_state import Store, Meaning

watcher = Store(subject="disk_watcher")


def report_if_significant(store: Store, name: str, round_no: int):
    e = store.get(name)
    if e.meaning == Meaning.SIGNIFICANT:
        print(f"  [ラウンド{round_no}] {name}: ＊(有意味) → 人間に報告する")
    elif e.meaning == Meaning.DILUTED:
        print(f"  [ラウンド{round_no}] {name}: ？(希薄化) → 報告せず、ログにのみ残す(アラート疲れ対策)")
    else:
        print(f"  [ラウンド{round_no}] {name}: 未観測")


print("## 同じ軽微なアラートが6ラウンド繰り返す")
watcher.invent("disk_usage_warning")
watcher.remember("disk_usage_warning")  # 以後、同種の繰り返しはS4(記憶残響)経路に乗る

for r in range(1, 7):
    if r == 1:
        watcher.observe("disk_usage_warning")  # 初回だけ、律儀にP1→S1で観測する
    report_if_significant(watcher, "disk_usage_warning", r)
    watcher.tick(dilution_threshold=2)  # 注視(attend)を一度も呼ばないので、S2が無抵抗に進行する

print("\n## 一方、全く新しい種類のアラート(disk_io_error)が来た場合")
watcher.invent("disk_io_error")
watcher.observe("disk_io_error")
report_if_significant(watcher, "disk_io_error", 7)

print("\n## もし途中でオペレータがdisk_usage_warningに注視(attend)していたら?")
watcher2 = Store(subject="disk_watcher_2")
watcher2.invent("disk_usage_warning")
watcher2.observe("disk_usage_warning")
for r in range(1, 7):
    if r == 3:
        watcher2.attend("disk_usage_warning")  # ラウンド3でオペレータが改めて中身を確認した
        print(f"  [ラウンド{r}] オペレータが注視(attend)した → 希薄化がリセットされる")
    report_if_significant(watcher2, "disk_usage_warning", r) if r != 3 else None
    watcher2.tick(dilution_threshold=2)

print("\n## 最終ログ")
print(watcher.dump())
