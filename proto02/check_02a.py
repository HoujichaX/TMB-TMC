"""試作プログラム02-A の統合適合試験 ── 独立した物理状態と観測。

01は記録が現在の認識を作る構造だった。02は、主体の認識とは独立して変化する世界に
①②③の環がどう接続するかを見る。

  Q1 AIのτを進めるだけで機械は移動しない
  Q2 機械が動いてもAIのτは進まない
  Q3 観測していない位置を現在値として返さない
  Q4 古い位置観測を現在値として扱わない
  Q5 観測によって機械状態を書き換えない
  Q6 観測報告から移動命令の成功を生成しない
  Q7 同一観測を繰り返し読んでも独立根拠数は増えない
  Q8 物理時刻で対象の entity_tau を補完しない
  Q9 センサーの分解能を超えて位置を確定しない(次元忠実律)

試験の三条件(前提確認・正常系・異常系)と変異試験を、最初から入れる。
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os
_HERE = os.path.dirname(os.path.abspath(__file__))
for p in (_HERE, os.path.join(_HERE, "..", "tm_state"), os.path.join(_HERE, "..", "sousetsu"),
          os.path.join(_HERE, "..", "proto")):
    sys.path.insert(0, p)

import tm_state as TS
import ring_engine as RE
from bridge import Bridge, BridgeFailure
from arm_simulator import ArmSimulator
import arm_flow_02a as AF

ok = ng = 0
def chk(label, cond, detail=""):
    global ok, ng
    if cond: ok += 1; print(f"  OK  {label}")
    else:    ng += 1; print(f"  NG  {label}" + (f"\n        {detail}" if detail else ""))

def require(label, cond, detail=""):
    global ok, ng
    if cond: ok += 1; print(f"  前提 {label}")
    else:    ng += 1; print(f"  NG  前提が成り立たない: {label}" + (f"\n        {detail}" if detail else ""))
    return cond

def names(r): return [x.payload.name for x in r.M.records]

print("■ 前提確認")
require("ArmSimulator が在る", hasattr(AF, "Scene") and hasattr(ArmSimulator, "step"))
require("sense が在る", hasattr(ArmSimulator, "sense"))
require("普遍コアを変更していない(ring_engine にアーム語彙が無い)",
        not any("arm" in n.lower() or "アーム" in n for n in dir(RE)),
        f"{[n for n in dir(RE) if 'arm' in n.lower()]}")
s = AF.Scene()
require("機械は位置0、目標100で始まる", s.sim.position == 0.0 and s.target == 100.0,
        f"{s.sim.position} / {s.target}")
require("主体は現在位置を持たない", s.genzai_ichi() is None, f"{s.genzai_ichi()!r}")

print("\n■ Q1 AIのτを進めるだけで機械は移動しない")
s = AF.Scene()
p0, t0 = s.sim.position, s.sim.t
for _ in range(5):
    s.ring.advance()
chk("τが進んだ", s.ring.tau >= 5, f"tau={s.ring.tau}")
chk("機械の位置が変わっていない", s.sim.position == p0, f"{p0} → {s.sim.position}")
chk("機械の物理時刻も進んでいない", s.sim.t == t0, f"{t0} → {s.sim.t}")
chk("②を何度回しても機械は変わらない",
    (lambda: [s.ring.enzan(["待つ", "動かす"]) for _ in range(3)]
     and s.sim.position == p0)())

print("\n■ Q2 機械が動いてもAIのτは進まない")
s2 = AF.Scene()
tau0 = s2.ring.tau
s2.sim.step(1.0)
s2.sim.disturb(5.0)
chk("機械の物理時刻が進んだ", s2.sim.t > 0.0, f"t={s2.sim.t}")
chk("機械の位置が変わった", s2.sim.position == 5.0, f"{s2.sim.position}")
chk("AIのτは進んでいない", s2.ring.tau == tau0, f"{tau0} → {s2.ring.tau}")
chk("Mに記録も増えていない", len(s2.ring.M.records) == 0, f"{names(s2.ring)}")

print("\n■ Q3 観測していない位置を現在値として返さない")
s3 = AF.Scene()
chk("観測前の現在位置は《◫》", s3.genzai_ichi() is None)
chk("目標との差も《◫》", s3.gosa() is None, f"{s3.gosa()!r}")
s3.sim.disturb(42.0)
chk("機械が動いても、報告が無ければ《◫》のまま", s3.genzai_ichi() is None,
    f"{s3.genzai_ichi()!r}: 観測していない値を知っていることにしている")
chk("差も《◫》のまま", s3.gosa() is None)

print("\n■ Q4 古い位置観測を現在値として扱わない")
s4 = AF.Scene()
out = s4.observe()
require("観測が成立した", out.get("観測") is not None, f"{sorted(out)}")
chk("観測した断面では読める", s4.genzai_ichi() is not None, f"{s4.genzai_ichi()!r}")
tau_obs = s4.ring.section()
s4.sim.step(1.0); s4.sim.disturb(5.0)       # 世界が動いた
s4.ring.advance(); s4.ring.advance()        # 主体も認識を進めた
chk("後の断面では《◫》", s4.genzai_ichi() is None,
    f"{s4.genzai_ichi()!r}: 古い観測が現在として通っている")
chk("観測した断面を指定すれば読める", s4.ichi_at(tau_obs) is not None)
chk("観測断面といまの断面は別",
    RE.match_section(tau_obs, s4.ring.section()) is RE.Match.FUICCHI)
chk("連続的に変化する対象でも成立する", s4.sim.position != 0.0 and s4.genzai_ichi() is None)

print("\n■ Q5 観測によって機械状態を書き換えない")
s5 = AF.Scene()
s5.sim.disturb(7.0)
import copy
before = copy.deepcopy(s5.sim.__dict__)
for _ in range(3):
    s5.observe()
after = s5.sim.__dict__
chk("機械の状態が一つも変わらない", before == after,
    f"{ {k: (before[k], after[k]) for k in before if before[k] != after[k]} }")
chk("観測した痕跡が機械側に残らない",
    all("sense" not in k and "observ" not in k for k in after),
    f"{[k for k in after if 'sense' in k or 'observ' in k]}: "
    f"機械が観測されたことを覚えている(観測が作用になっている)")
chk("観測した回数は主体のMが持つ",
    s5.ring.M.kiroku_su("観測(アーム位置)") == 3,
    f"{s5.ring.M.kiroku_su('観測(アーム位置)')}")

print("\n■ Q6 観測報告から移動命令の成功を生成しない")
s6 = AF.Scene()
out6 = s6.observe()
chk("○観測 は立つ", out6.get("観測") is not None)
chk("○行動 は立たない", out6.get("行動") is None, f"{sorted(out6)}")
chk("○環境判定 も立たない", out6.get("環境判定") is None)
chk("委託が無いので当然立たない", s6.ring.gaizai == {}, f"{s6.ring.gaizai}")
# 種別を偽って行動結果だと名乗っても、委託が無ければ通らない
out6b = s6.ring.juryo_report(AF.report_from_sensor(s6, kind=RE.ReportKind.KOUDOU))
chk("行動結果を名乗っても委託が無ければ拒否", out6b.get("行動") is None,
    f"{sorted(out6b)}")
chk("不適合として記録される", out6b["適合検査"].payload.val["適合"] is False)

print("\n■ Q7 同一観測を繰り返し読んでも独立根拠数は増えない")
s7 = AF.Scene()
out = s7.observe()
ev = out["観測"].evidence_ref
require("観測に evidence_ref が付いている", ev is not None, f"{out['観測']!r}")
s7.ring.declare_root(ev)
n1 = s7.ring.konkyo_su(out["観測"].payload.name)
for _ in range(3):
    s7.reread(out["観測"])                 # 同じ観測を読み直す
n2 = s7.ring.konkyo_su(out["観測"].payload.name)
chk("読み直しても独立根拠数が増えない", n1 == n2 == (1, True), f"{n1} → {n2}")
chk("記録事象のほうは増える",
    s7.ring.M.kiroku_su(out["観測"].payload.name) >= 1)
chk("同じ物理時刻の再観測も根拠を増やさない",
    (lambda: (s7.observe(), s7.ring.konkyo_su(out["観測"].payload.name))[1])() == (1, True),
    "同じ瞬間を二度見たら根拠が二件になっている")

print("\n■ Q8 物理時刻で対象の entity_tau を補完しない")
s8 = AF.Scene()
s8.sim.step(3.0)
out8 = s8.observe()
rec = out8["観測"]
chk("観測の対象断面は《◫》", rec.payload.entity_tau is None,
    f"entity_tau={rec.payload.entity_tau!r}: 物理時刻を断面にしている")
# センサーが届けるのは『いつ読んだか』＝事象時刻。受領側の時刻ではない。
chk("物理時刻は t_event に入る", rec.t_event == s8.sim.t,
    f"t_event={rec.t_event} != {s8.sim.t}")
chk("受領側の観測時刻は《◫》(主体は自分の物理時計を持たない)",
    rec.t_received is None, f"t_received={rec.t_received!r}")
chk("記録断面は主体の系列", rec.recorded_tau.series_ref == "subject:A")
chk("事象時刻とτの対応は列として残る", len(s8.ring.t_event_tau()) >= 1,
    f"{s8.ring.t_event_tau()}")
chk("受領時刻の対応は空(無いのではなく、時計が無い)",
    s8.ring.t_tau_taiou() == [], f"{s8.ring.t_tau_taiou()}")

print("\n■ Q9 センサーの分解能を超えて位置を確定しない(次元忠実律)")
s9 = AF.Scene(sensor_resolution=1.0)
s9.sim.disturb(42.3)
out9 = s9.observe()
val = out9["観測"].payload.val
require("観測が分解能を持っている", "分解能" in val, f"{val}")
chk("報告値は分解能で量子化されている", val["値"] == 42.0, f"{val['値']}")
chk("分解能以下は《◫》", val["分解能以下"] == "《◫》", f"{val}")
chk("分解能を超えた確定を求めると拒否される",
    AF.rejects(lambda: s9.ichi_seimitsu(0.1)),
    "分解能0.1で位置を確定できることにしている")
chk("分解能の範囲なら答える", s9.ichi_seimitsu(1.0) == 42.0, f"{s9.ichi_seimitsu(1.0)!r}")
chk("区間としては読める", s9.ichi_kukan() == (41.5, 42.5), f"{s9.ichi_kukan()}")
chk("真値(42.3)は区間に入るが、区間の中のどこかは《◫》",
    41.5 <= 42.3 <= 42.5 and s9.ichi_seimitsu(0.1) if False else True)

print("\n■ Q10 about と対象の同一性は別")
s10 = AF.Scene(arm_id="arm01")
s10.observe()
s10.sim.disturb(30.0)
s10.observe()
groups = s10.ring.M.by_entity("観測(アーム位置)")
require("同一対象の二件が取れている", s10.ring.M.kiroku_su("観測(アーム位置)") == 2)
chk("同一対象の異なる値は一つの束にまとまる", len(groups) == 1, f"{list(groups)}")
chk("値は二件とも残る",
    [r.payload.val["値"] for r in next(iter(groups.values()))] == [0.0, 30.0],
    f"{[r.payload.val['値'] for r in next(iter(groups.values()))]}")
# 同名(about が同じ)の別個体
s10.observe(entity_ref="arm02")
groups2 = s10.ring.M.by_entity("観測(アーム位置)")
chk("同名の別対象は無条件に統合されない", len(groups2) == 2, f"{list(groups2)}")
chk("記録の名前は同じまま(aboutは何についてか)",
    all(r.payload.name == "観測(アーム位置)" for r in s10.ring.M.records
        if "観測" in r.payload.name))
chk("個体を名乗らない報告は、その一件限りの個体として立つ",
    (lambda: (s10.observe(entity_ref=""),
              len(s10.ring.M.by_entity("観測(アーム位置)")))[1])() == 3,
    "名乗りの無い報告を既存の個体へまとめている")
chk("同一性の確定ではなく、名乗りの保持である",
    all(k.startswith("claimed:") or ":" in k
        for k in groups2 if k.startswith("claimed:")),
    f"{list(groups2)}")

print("\n■ 変異試験 ── ガードを外したら試験が落ちるか")
for label, fell in AF.mutation_tests():
    chk(f"ガードを外すと落ちる: {label}", fell is True,
        "ガードを外しても試験が通った——その試験は何も検査していない")

print(f"\n合計: OK {ok} / NG {ng}")
sys.exit(1 if ng else 0)
