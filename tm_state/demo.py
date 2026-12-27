# -*- coding: utf-8 -*-
"""
demo.py — tm_state.py の実演。

想定シナリオ:複数のツールを使うタスク管理エージェントが、
  1. あるリソース(deploy_server)の状態について、2つの監視ツールから矛盾する報告を受ける
  2. そのリソースが実際に落ちる(軟い不在: リトライで戻る可能性がある)
  3. 別のリソース(api_key)が完全に失効する(硬い不在: 人間の再発行が無いと戻らない)
  4. 非合法な操作(⊘からの創発、○への零落、●への残響)がちゃんと弾かれることを確認する
"""
from tm_state import Store, TMError, Phase

agent = Store(subject="agent_1")

print("## 1. リソースの実存化")
agent.invent("deploy_server", value={"region": "us-east"})
print(agent.dump())

print("\n## 2. 二つの監視ツールから矛盾する報告(即採用しない)")
agent.report("deploy_server", source="monitor_A", claimed_phase=Phase.YUSU, confidence=0.55)
agent.report("deploy_server", source="monitor_B", claimed_phase=Phase.KYOSU, confidence=0.50)
result = agent.resolve("deploy_server", margin=0.2)
print(f"resolve結果: {result} (拮抗のため未解決のまま保持されたはず)")
print(agent.dump())

print("\n## 3. 確信差が開いたら採用される")
agent.report("deploy_server", source="monitor_C", claimed_phase=Phase.KYOSU, confidence=0.9)
result = agent.resolve("deploy_server", margin=0.2)
print(f"resolve結果: {result}")

print("\n## 4. 崩壊圧の蓄積→零落→残響で新しい候補が立つ")
agent.invent("deploy_server_v2")
agent.decay("deploy_server_v2", n=2)
agent.recede("deploy_server_v2", note="メモリリークにより停止")
agent.echo("deploy_server_v2", "deploy_server_v3", value={"region": "us-east", "note": "再起動後の新インスタンス"})
print(agent.dump())

print("\n## 5. 軟い不在 vs 硬い不在")
agent.invent("rate_limited_endpoint")
agent.seal("rate_limited_endpoint", hard=False, reason="レート制限、時間が経てば自力で再試行可能")
print("rate_limited_endpointの状態:", agent.get("rate_limited_endpoint"))

agent.invent("api_key")
agent.seal("api_key", hard=True, reason="キー失効。再発行は人間の①であり、エージェント自身の手段ではない")
print("api_keyの状態:", agent.get("api_key"))

try:
    agent.unseal("api_key")
except TMError as err:
    print(f"api_keyの自力回復を試みた結果 → 想定通り拒否: {err}")

print("\n## 6. 非合法構文が弾かれることの確認")
for label, fn in [
    ("⊘からの創発", lambda: agent.invent("api_key")),           # api_keyは今⊘
    ("○への零落", lambda: agent.recede("deploy_server")),       # deploy_serverは今○のはず
    ("●への残響", lambda: agent.echo("deploy_server_v3", "x")), # v3は●のはず、↺は○にしか効かない
]:
    try:
        fn()
        print(f"  [NG] {label}: エラーにならなかった(バグ)")
    except TMError as err:
        print(f"  [OK] {label}: 正しく拒否 → {err}")

print("\n## 最終状態ダンプ(何も削除されていないことを確認)")
print(agent.dump())
