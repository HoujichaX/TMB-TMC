# -*- coding: utf-8 -*-
"""
agent_loop.py — tm_state.py を、実際のエージェントのツール呼び出しループに組み込んだデモ。

シナリオ:デプロイ監視エージェントが、3ラウンドにわたって複数の監視ツールを呼び出す。
ツールは時々矛盾する報告をする。エージェントは:
  - 確信差が無いうちは行動せず、待つ(◫のまま保持)
  - ソースごとの過去の的中率(track record)を、確信②の一条件として重みに反映する
  - 決着したら行動ログ(action log)に理由付きで記録する
  - 状態が○に落ちたら、原因(軟い/硬いか)に応じて「自動リトライ」か「人間へのエスカレーション」かを分岐する

これは「多主体協調と条件集合の構成」で書いた、
  情報源ごとの過去の的中率を確信②の一条件として加える
という方針の、実際に動くコードでの実演である。
"""
import random
from typing import Optional
from tm_state import Store, TMError, Phase

random.seed(7)

AGENT = Store(subject="deploy_watcher")
AGENT.invent("payment_service")

# ソースごとの track record(事後検証が通った回数/全報告数)。確信②の一部として使う。
track_record: dict[str, list[int]] = {  # [的中, 総数]
    "monitor_A": [8, 10],   # 過去10回中8回当たっている
    "monitor_B": [3, 10],   # 過去10回中3回しか当たっていない(ノイズが多いセンサー)
}


def source_confidence(source: str, raw_signal_strength: float) -> float:
    """確信②(記録構造側の条件=過去の的中率)を、確信①(センサー由来の信号強度)に掛け合わせる。
    連続的なベイズ事後確率ではなく、「離散的な的中回数の記録」をそのまま重みに使う、
    という時間数学的な立場(多主体協調 補記)を反映する。
    """
    hits, total = track_record[source]
    hit_rate = hits / total
    return raw_signal_strength * hit_rate


def monitor_A_check() -> tuple[Phase, float]:
    """信頼できるソース。基本的に●(稼働中)だが、ラウンド2でだけ○(落ちた)と報告する。"""
    return (Phase.KYOSU, 0.9) if ROUND == 2 else (Phase.YUSU, 0.9)


def monitor_B_check() -> tuple[Phase, float]:
    """ノイズの多いソース。ラウンド1・3で誤って○(落ちた)と報告する。"""
    return (Phase.KYOSU, 0.8) if ROUND in (1, 3) else (Phase.YUSU, 0.8)


def act_on_resolution(name: str, phase: Optional[Phase] = None):
    e = AGENT.get(name)
    if phase is None:
        print(f"  [行動] まだ◫のまま未解決。何もしない(平均も取らない、様子見を継続)。")
        return
    if phase == Phase.YUSU:
        print(f"  [行動] {name}は稼働中と確定。何もしない。")
    elif phase == Phase.KYOSU:
        print(f"  [行動] {name}は停止と確定。軟い/硬いを判定して対応を分岐する。")
        # 自動リトライを1回試みる。それでも戻らなければ硬い不在として人間へ。
        try:
            AGENT.echo(name, f"{name}_retry", value="自動リトライで再起動を試みた")
            print(f"  [行動] 自動リトライで {name}_retry を起動(軟い不在として処理)。")
        except TMError as err:
            print(f"  [行動] リトライ不可 → {err}")


for ROUND in (1, 2, 3):
    print(f"\n========== ラウンド{ROUND} ==========")
    AGENT._pending.pop("payment_service", None)  # 前ラウンドの決着済み仮説はクリア(デモ簡略化)

    phase_a, raw_a = monitor_A_check()
    phase_b, raw_b = monitor_B_check()
    conf_a = source_confidence("monitor_A", raw_a)
    conf_b = source_confidence("monitor_B", raw_b)

    print(f"  monitor_A: {phase_a.value} (raw={raw_a}, track_record込み確信={conf_a:.2f})")
    print(f"  monitor_B: {phase_b.value} (raw={raw_b}, track_record込み確信={conf_b:.2f})")

    AGENT.report("payment_service", "monitor_A", phase_a, conf_a)
    AGENT.report("payment_service", "monitor_B", phase_b, conf_b)
    result = AGENT.resolve("payment_service", margin=0.15)

    # payment_serviceは前ラウンドで○化している場合があるので、
    # 再度●として扱いたい場合はここでinvent代わりに手動で●へ戻す(デモの都合、実運用ならecho経由)
    if result == Phase.YUSU and AGENT.get("payment_service").phase != Phase.YUSU:
        AGENT.get("payment_service").phase = Phase.YUSU

    act_on_resolution("payment_service", result)

print("\n========== 最終監査ログ(何も削除されていない) ==========")
print(AGENT.dump())

print("""
---
この実演が示したこと:
  3ラウンドとも monitor_A と monitor_B は報告が食い違っている(どちらかが必ず逆を言う)。
  だが track_record(的中率 A=80%, B=30%)により確信②込みの重みがA優位(0.72 vs 0.24)に
  固定されるため、3ラウンドとも一貫してAの報告が採用される——ラウンド2ではAが
  「停止」と報告し、それに基づいて自動リトライが実行されている。
  → 単純な多数決・直近値の上書きでは、Bの報告が混ざるたびに判断がぶれるが、
    確信②(過去の的中率という離散的な記録)を条件に含めることで、
    信頼できるソースの報告が一貫して優先される。
  → かつ、却下されたBの報告も監査ログには残っており、"無かったこと"にはしていない。
""")
