# -*- coding: utf-8 -*-
"""
rpg_save_demo.py — tm_state.py を「RPGのセーブデータ」として使う最小デモ。

ふつうのセーブデータ:
    met_elder = True
    bridge_broken = False
    companion_lyra_alive = True
    rumor_hero_died = None  # or True/False

これだと、「なぜそうなったか」「どのくらい印象に残っているか」
「一時的に無いのか、もう二度と戻らないのか」が全部消えてしまう。

同じ状況を、時間数学の語彙(●○◫⊘・↻↺✧・軟硬不在・＊？・≟)で
セーブするとどうなるかを、1本の寸劇として動かす。
"""
from tm_state import Store, Phase, TMError

save = Store(subject="player1")

print("### 第1章: 村に入る ###")
save.begin_chapter("第1章: 村に入る")
save.invent("npc_elder", value="村長。最初の案内役")
save.observe("npc_elder")          # 初対面で＊(有意味)
save.remember("npc_elder")         # ずっと記憶される=重要NPC

save.invent("npc_merchant_A", value="通りすがりの行商人")
save.observe("npc_merchant_A")     # 一応＊にはなるが…

save.invent("companion_lyra", value="仲間。HP30")
save.observe("companion_lyra")
save.remember("companion_lyra")

print(save.dump())
print()

print("### 第2〜4章: 村長と仲間には毎回会うが、行商人とはもう会わない ###")
save.begin_chapter("第2〜4章: 村長と仲間には毎回会うが、行商人とはもう会わない")
for chapter in range(3):
    save.tick(dilution_threshold=2)
    save.attend("npc_elder")        # 毎回会うので注視(S3)→希薄化を阻止
    save.attend("companion_lyra")
    # npc_merchant_A は二度と出てこない → attend()されない → tickだけ進む

print(save.dump())
print()

print("### 第5章: 行商人の噂が割れる(二人の村人からの矛盾情報) ###")
save.begin_chapter("第5章: 行商人の噂が割れる(二人の村人からの矛盾情報)")
save.report("npc_merchant_A", source="村人A", claimed_phase=Phase.KYOSU, confidence=0.55)
save.report("npc_merchant_A", source="村人B", claimed_phase=Phase.YUSU, confidence=0.50)
result = save.resolve("npc_merchant_A", margin=0.2)
print(f"  解決結果: {result} (確信差0.05 < margin0.2 → 未解決のまま保持)")
print()

print("### 第6章: 地震で古井戸が崩落(@外生事象、硬い不在=もう自力では戻れない) ###")
save.begin_chapter("第6章: 地震で古井戸が崩落(@外生事象、硬い不在=もう自力では戻れない)")
save.invent("old_well_shortcut", value="近道として使えた古井戸")
save.seal("old_well_shortcut", hard=True, reason="地震による崩落")
try:
    save.unseal("old_well_shortcut")
except TMError as err:
    print(f"  [意図通りの失敗] {err}")
print()

print("### 第7章: 嵐で北の橋が流される(軟い不在=直せば戻れる) ###")
save.begin_chapter("第7章: 嵐で北の橋が流される(軟い不在=直せば戻れる)")
save.invent("north_bridge", value="北の村への橋")
save.seal("north_bridge", hard=False, reason="嵐による損傷")
save.unseal("north_bridge", value="修復された橋")
print(f"  橋の状態: {save.get('north_bridge')} (absence={save.get('north_bridge').absence.value})")
print()

print("### 第8章: 仲間ライラが戦闘で倒れる(消滅ではなく○化) ###")
save.begin_chapter("第8章: 仲間ライラが戦闘で倒れる(消滅ではなく○化)")
save.decay("companion_lyra", n=3)       # ダメージの蓄積(崩壊圧)
save.recede("companion_lyra", note="ボス戦で戦闘不能、○として退場(死亡ではない記録)")
print(save.get("companion_lyra"))
print()

print("### 第9章: 蘇生魔法で生き返る(↺残響、記憶済みなのでS4経由=即＊で復活) ###")
save.begin_chapter("第9章: 蘇生魔法で生き返る(↺残響、記憶済みなのでS4経由=即＊で復活)")
# 同じ名前へは戻せない。非可逆則により、蘇生したのは元のライラではなく ライラ' である。
# (総論エンジンの saiseisei も ○x↺⇒◫✧→●x' と、名前にプライムを付けている)
save.echo("companion_lyra", "companion_lyra'", value="蘇生魔法で復活。HP1")
lyra = save.get("companion_lyra'")
print(f"  {lyra}  意味位相={lyra.meaning.value}  (S4: 記憶があるので観測を経ずに即＊)")
anc = sorted(save.lineage("companion_lyra'")[0])
print(f"  系譜={anc} ——元のライラは○のまま残っている")
print()

print("### 最終セーブデータ全体(何も削除されていない監査ログ) ###")
print(save.dump())
