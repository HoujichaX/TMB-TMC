# -*- coding: utf-8 -*-
"""
battle_levels_demo.py — 同じ1戦を「残すレベル」を変えて記録し、サイズ・復元力・読み物を比べる。

  L1 集計だけ      : 勝敗・ターン数・技の使用回数(細部は最初から入れない)
  L2 出来事の列    : 誰がどの技を出し、どうなったか(順序は残る)
  L3 完全な軌跡    : + 命中/急所/ダメージ/乱数の種 → 種と入力からリプレイできる
  L4 思考の時間まで: + プレイヤーが各ターンに迷った時間

最後に、L4を明示的に畳む(fold)とどう小さくなり、何が残るかも見せる。
"""
import json, os, random
from collections import Counter
from tm_state import Store

# ---------------------------------------------------------------- 戦闘シミュレータ(決定的)
MOVES = {  # 名前: (威力, 命中率)
    "ひっかく": (10, 95), "ほのお": (16, 80), "かいふく": (-12, 100),
    "たいあたり": (11, 90), "つるのむち": (14, 85),
}
ENEMY_MOVES = ["たいあたり", "つるのむち"]


def run_battle(seed: int, inputs: list[str]):
    """seed と プレイヤーの入力列から、戦闘の出来事列を決定的に生成する。"""
    rng = random.Random(seed)
    hp = {"player": 50, "enemy": 55}
    events, turn = [], 0
    while hp["player"] > 0 and hp["enemy"] > 0 and turn < 20:
        turn += 1
        picks = [("player", inputs[min(turn - 1, len(inputs) - 1)]),
                 ("enemy", rng.choice(ENEMY_MOVES))]
        for actor, move in picks:
            if hp["player"] <= 0 or hp["enemy"] <= 0:
                break
            target = "enemy" if actor == "player" else "player"
            power, acc = MOVES[move]
            hit = rng.random() * 100 < acc
            crit = hit and power > 0 and rng.random() < 0.1
            dmg = 0
            if hit:
                dmg = power + (rng.randint(-2, 2) if power > 0 else 0)
                if crit:
                    dmg = int(dmg * 1.5)
                if power < 0:   # 回復は自分に
                    hp[actor] = min(50 if actor == "player" else 55, hp[actor] - dmg)
                else:
                    hp[target] -= dmg
            events.append({"turn": turn, "actor": actor, "move": move, "hit": hit,
                           "crit": crit, "dmg": dmg, "hp": dict(hp)})
    return events, hp


SEED = 20261211
INPUTS = ["ひっかく", "ほのお", "ほのお", "かいふく", "ほのお", "ほのお", "ひっかく", "ほのお"]
# プレイヤーの迷い時間(ミリ秒)。ターンごとに1つ。「かいふく」の所で長く迷っている。
THINK_MS = [800, 1200, 900, 6400, 1500, 700, 2100, 600, 600, 600, 600, 600]

TRUTH, FINAL_HP = run_battle(SEED, INPUTS)
for ev in TRUTH:
    if ev["actor"] == "player":
        ev["think_ms"] = THINK_MS[ev["turn"] - 1]


# ---------------------------------------------------------------- レベル別の記録
def record(level: int, name="battle_001") -> Store:
    s = Store(subject="player1")
    s.begin_chapter("バトル")
    s.invent(name, value={"level": level, **({"seed": SEED} if level >= 3 else {})})
    e = s.get(name)
    moves = Counter(ev["move"] for ev in TRUTH if ev["actor"] == "player")
    if level >= 2:
        for ev in TRUTH:
            if level == 2:
                p = {"t": ev["turn"], "who": ev["actor"], "move": ev["move"],
                     "res": "急所" if ev["crit"] else ("命中" if ev["hit"] else "外れ")}
            else:
                p = {k: v for k, v in ev.items()}
                if level == 3:
                    p.pop("think_ms", None)
            e._log("turn", json.dumps(p, ensure_ascii=False), None, None)
    winner = "player" if FINAL_HP["enemy"] <= 0 else "enemy"
    e._log("summary", json.dumps({"winner": winner, "turns": TRUTH[-1]["turn"],
                                  "player_moves": dict(moves)}, ensure_ascii=False), None, None)
    s.recede(name, note="バトル終了(○として記録が残る)")
    return s


def size(s: Store, path: str) -> int:
    s.save(path)
    return os.path.getsize(path)


def turns(s: Store, name="battle_001"):
    return [json.loads(h.note) for h in s.get(name).history if h.op == "turn"]


# ---------------------------------------------------------------- 実行
print(f"対戦結果(真実): 勝者={'player' if FINAL_HP['enemy'] <= 0 else 'enemy'}, "
      f"{TRUTH[-1]['turn']}ターン, 最終HP={FINAL_HP}\n")

stores = {lv: record(lv) for lv in (1, 2, 3, 4)}
print("【保存サイズと履歴の件数】")
base = None
for lv, s in stores.items():
    n = size(s, f"battle_L{lv}.json")
    base = base or n
    print(f"  L{lv}: {n:5d} bytes  履歴{len(s.get('battle_001').history):3d}件")

print("\n【L2: 読み物(順序は残るが、再現はできない)】")
for p in turns(stores[2])[:6]:
    who = "あなた" if p["who"] == "player" else "相手"
    print(f"  {p['t']}T {who}: {p['move']} → {p['res']}")
print("  …")

print("\n【リプレイ検証: 種と入力だけから、記録された結果を再現できるか】")
for lv in (2, 3, 4):
    s = stores[lv]
    seed = s.get("battle_001").value.get("seed")
    if seed is None:
        print(f"  L{lv}: 種が記録されていない → 再現できない(出来事の読み物までは可能)")
        continue
    rec = turns(s)
    inputs = [p["move"] for p in rec if p["actor"] == "player"]
    replay, hp = run_battle(seed, inputs)
    ok = all(r["hit"] == p["hit"] and r["crit"] == p["crit"] and r["dmg"] == p["dmg"]
             for r, p in zip(replay, rec)) and len(replay) == len(rec)
    print(f"  L{lv}: {len(rec)}手を再実行 → 完全一致: {ok}")

print("\n【L4だけが答えられる質問: 一番迷ったのはどこ？】")
t4 = [p for p in turns(stores[4]) if p["actor"] == "player"]
worst = max(t4, key=lambda p: p["think_ms"])
avg = sum(p["think_ms"] for p in t4) / len(t4)
print(f"  平均{avg:.0f}ms、最長は{worst['turn']}ターン目の{worst['move']}({worst['think_ms']}ms)")
print("  → L3以下では、迷ったという事実そのものが残っていない")

print("\n【L4を、あとから明示的に畳む(fold): 細部は去るが、去った痕跡は残る】")
s4 = stores[4]
before = size(s4, "battle_L4_before_fold.json")
n = s4.fold("battle_001", "turn", "各ターンの詳細。集計はsummaryに保持")
after = size(s4, "battle_L4_folded.json")
print(f"  {n}件を畳んだ: {before} → {after} bytes ({after / before:.0%})")
for h in s4.get("battle_001").history:
    if h.op in ("fold", "summary"):
        print(f"    - {h.op:8s} {h.note}")
print(f"  畳んだあとのリプレイ: 種は残っているが入力が無いので再現不能(圧縮と引き換え)")
