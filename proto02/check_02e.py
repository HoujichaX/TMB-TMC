"""試作プログラム02-E の統合適合試験 ── 主体の断絶と世界の連続。

    主体の時間には断絶があり、世界の時間には主体の断絶を理由とする停止はない。
    記録は、その二つを限定的に接続する。

01-Cとの最大の違いは、主体が消失しても、主体が以前に起こした作用が外在世界で
継続し得ること。

  U1 主体の停止によって機械の時間は停止しない
  U2 後継主体の生成によって機械は初期化されない
  U3 主体不在中の物理変化はMへ自動記録されない
  U4 旧主体の最後の位置観測を現在値として使わない
  U5 旧主体のCapabilityを自動継承しない
  U6 観測経路の故障から作用経路の故障を導かない
  U7 別経路の構築要求から経路成立を生成しない
  U8 旧主体のPID積分値を無条件に再採用しない
  U9 主体不在中の誤差を0として積分しない
  U10 旧主体宛の報告を新主体の命令結果として処理しない
  U11 新しい観測によって旧主体の判断を書き換えない
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os, copy
_HERE = os.path.dirname(os.path.abspath(__file__))
for p in (_HERE, os.path.join(_HERE, "..", "tm_state"), os.path.join(_HERE, "..", "sousetsu"),
          os.path.join(_HERE, "..", "proto")):
    sys.path.insert(0, p)

import tm_state as TS
import ring_engine as RE
from arm_simulator import ArmSimulator
import arm_flow_02d as DF
import arm_flow_02e as EF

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
require("Capability が在る", hasattr(EF, "Capability"))
require("経路を独立に故障させられる",
        hasattr(EF.Scene, "break_path") and hasattr(ArmSimulator, "path_state"))
require("再生成の経路が在る",
        hasattr(EF, "restart") and hasattr(RE.Ring, "successor"))
require("world_only が主体を動かさない",
        hasattr(EF, "world_only"))
s = EF.Scene()
require("両経路とも正常で始まる",
        s.sim.path_state("観測") == "正常" and s.sim.path_state("作用") == "正常")

print("\n■ U1 主体の停止によって機械の時間は停止しない")
s = EF.Scene()
I = s.request_move(100.0); s.admit(I)
s.sim.step(4.0)
s.sample_from_sim()
require("40mmを観測した", s.sabun_history()[-1].diff.nominal == 60.0,
        f"{s.sabun_history()[-1].diff.nominal}")
stopped_at = s.sim.position
blob = s.save()                       # 主体はここで止まる
EF.world_only(s.sim, 4.0)             # 主体を一切動かさず、世界だけ進める
chk("主体が止まっても機械は動く", s.sim.position > stopped_at,
    f"{stopped_at} → {s.sim.position}")
chk("物理時刻も進む", s.sim.t == 8.0, f"{s.sim.t}")
chk("主体のτは進んでいない", s.ring.tau == RE.Ring.from_dict(blob["ring"]).tau)

print("\n■ U2 後継主体の生成によって機械は初期化されない")
before = copy.deepcopy(s.sim.__dict__)
succ = EF.restart(blob, "A'", s.sim)
chk("機械の状態が一つも変わらない", s.sim.__dict__ == before,
    f"{ {k: (before[k], s.sim.__dict__[k]) for k in before if before[k] != s.sim.__dict__[k]} }")
chk("位置は80mmのまま", s.sim.position == 80.0, f"{s.sim.position}")
chk("受理済みの目標も残っている", s.sim._goal == 100.0, f"{s.sim._goal}")
chk("後継主体は別系列", succ.ring.section().series_ref == "subject:A'")
chk("旧主体への参照を持つ", succ.ring.predecessor == "A")

print("\n■ U3 主体不在中の物理変化はMへ自動記録されない")
n_inherited = len([x for x in succ.ring.M.records if x.subject_ref == "A"])
own = [x for x in succ.ring.M.records if x.subject_ref == "A'"]
chk("継承した記録は旧主体のもの", n_inherited > 0)
chk("後継主体自身の記録は継承の一件だけ", len(own) == 1, f"{[x.payload.name for x in own]}")
chk("不在中の40mm→80mmが記録されていない",
    not any(x.payload.val and isinstance(x.payload.val, dict)
            and x.payload.val.get("値") == 80.0
            for x in succ.ring.M.records), f"{names(succ.ring)}")
s2 = EF.Scene()
n0 = len(s2.ring.M.records)
EF.world_only(s2.sim, 5.0)
chk("世界だけ進めてもMは増えない", len(s2.ring.M.records) == n0, f"{len(s2.ring.M.records)}")
chk("誤差履歴も増えない", s2.sabun_history() == [])

print("\n■ U4 旧主体の最後の位置観測を現在値として使わない")
chk("後継主体の現在位置は《◫》", succ.genzai_ichi() is None, f"{succ.genzai_ichi()!r}")
chk("現在断面の差分も《◫》", succ.sabun() is None)
h = succ.inherited_history()
require("継承した誤差履歴が読める", len(h) >= 1, f"{h}")
chk("継承したのは『40mmを観測したという記録』",
    h[-1].diff.nominal == 60.0, f"{h[-1].diff.nominal}")
chk("それを現在値として扱わない", succ.genzai_ichi() is None)
chk("実際の機械は80mm(主体は知らない)", s.sim.position == 80.0)
chk("sabun_last も継承分には遡らない", succ.sabun_last() is None,
    f"{succ.sabun_last()!r}: 旧主体の観測を自分の最後の観測にしている")

print("\n■ U5 旧主体のCapabilityを自動継承しない")
cap_old = EF.Scene()
cap_old.declare_capability("アーム位置", "観測", "センサー経路", "経路が正常であること")
require("旧主体がCapabilityを宣言した", len(cap_old.capabilities) == 1)
b2 = cap_old.save()
succ2 = EF.restart(b2, "A'", cap_old.sim)
chk("Capabilityは継承されない", succ2.capabilities == [], f"{succ2.capabilities}")
chk("宣言したという記録は読める",
    any("能力(" in n for n in names(succ2.ring)), f"{names(succ2.ring)}")
chk("独立性宣言も継承されない", succ2.ring.yurai == {})
chk("PID設定は記述として継承できるが、採用は別",
    succ2.inherited_pid() is not None and succ2.adopted_pid() is None,
    f"記述={succ2.inherited_pid()} 採用={succ2.adopted_pid()}")
chk("採用すると判断が記録される",
    (lambda: (succ2.adopt_pid("旧設定をそのまま使う"),
              succ2.adopted_pid() is not None)[1])())

print("\n■ U6 観測経路の故障から作用経路の故障を導かない")
s6 = EF.Scene()
s6.break_path("観測")
chk("観測経路が故障している", s6.sim.path_state("観測") == "故障")
chk("作用経路は正常のまま", s6.sim.path_state("作用") == "正常")
chk("主体は観測経路の故障を即座には知らない", s6.path_ninshiki("観測") is None,
    f"{s6.path_ninshiki('観測')!r}")
out = s6.sample_from_sim()
chk("観測が返らない", out.get("観測") is None, f"{sorted(out)}")
chk("観測できないことから作用経路の故障を導かない",
    s6.path_ninshiki("作用") is None,
    "観測の故障から作用の故障を確定している")
I6 = s6.request_move(100.0)
chk("要求は出せる", I6 is not None)
r6 = s6.admit(I6)
chk("受理もされる", s6.ring.outcome(I6) == "通過", f"{s6.ring.outcome(I6)!r}")
s6.sim.step(10.0)
chk("機械は動く", s6.sim.position == 100.0, f"{s6.sim.position}")
chk("しかし結果を確認できない", s6.genzai_ichi() is None)
s7 = EF.Scene(); s7.break_path("作用")
chk("逆は逆で、状態は認識できても変更できない",
    s7.sample_from_sim().get("観測") is not None
    and s7.admit(s7.request_move(100.0)) is None,
    "作用経路の故障で観測まで止まっている")

print("\n■ U7 別経路の構築要求から経路成立を生成しない")
s8 = EF.Scene(); s8.break_path("観測")
I8 = s8.request_path("観測", "予備センサー")
require("●委託が立った", I8 is not None and I8.name.startswith("委託("))
chk("経路はまだ成立していない", s8.sim.path_state("観測") == "故障",
    f"{s8.sim.path_state('観測')}")
chk("《◫env_outcome》が開く", s8.ring.outcome(I8) is None)
chk("主体の認識も《◫》", s8.path_ninshiki("観測") is None)
s8.admit(I8)
chk("受理しても経路は成立しない", s8.sim.path_state("観測") == "故障")
chk("○行動 は立たない", s8.ring.koudou_kekka(I8) is None)
s8.establish_path("観測", "予備センサー")       # 外在側で経路が立つ
chk("外在側で立ってから、観測が返る",
    s8.sample_from_sim().get("観測") is not None)
chk("それでも報告が届くまで ○行動 は《◫》", s8.ring.koudou_kekka(I8) is None)

print("\n■ U8 旧主体のPID積分値を無条件に再採用しない")
s9 = EF.Scene(ki=1.0)
for pos, t in ((95.0, 0.0), (97.0, 1.0), (98.0, 2.0), (99.0, 3.0)):
    s9.sample(pos, t_event=t)
i_old = s9.term_i().nominal
require("旧主体の積分値が立った", abs(i_old - 8.0) < 1e-9, f"{i_old}")
b9 = s9.save()
succ9 = EF.restart(b9, "A'", s9.sim)
chk("継承した履歴から再計算はできる",
    abs(succ9.recompute_inherited_i() - 8.0) < 1e-9,
    f"{succ9.recompute_inherited_i()}")
chk("しかし新しい制御流のI項としては未採用",
    succ9.term_i() is None, f"{succ9.term_i()!r}")
chk("採用可否は未判断として残る",
    succ9.integral_policy() is None, f"{succ9.integral_policy()!r}")
for pol in ("過去の積分材料を再採用", "積分を新しい区間から開始",
            "P項だけで制御", "制御を保留"):
    chk(f"方針『{pol}』を選べる", pol in EF.INTEGRAL_POLICIES)
rec9 = succ9.choose_integral_policy("積分を新しい区間から開始",
                                    reason="断絶中の誤差が《◫》である")
chk("選択が判断として記録される",
    rec9.payload.name.startswith("判断(積分方針"), f"{rec9!r}")
chk("初期化しても旧履歴は残る", len(succ9.inherited_history()) == 4,
    f"{len(succ9.inherited_history())}")
chk("初期化は『過去の誤差が無かった』ではない",
    "無かった" not in str(rec9.payload.val)
    and succ9.inherited_history()[-1].diff.nominal == 1.0)

print("\n■ U9 主体不在中の誤差を0として積分しない")
s10 = EF.Scene(ki=1.0)
s10.sample(90.0, t_event=0.0)
b10 = s10.save()
EF.world_only(s10.sim, 10.0)
succ10 = EF.restart(b10, "A'", s10.sim)
succ10.choose_integral_policy("過去の積分材料を再採用", reason="試験")
succ10.sample(98.0, t_event=20.0)      # 断絶を挟んだ次の観測
i10 = succ10.term_i()
chk("断絶区間を0として積まない", i10 is None or i10.nominal is None
    or "断絶" in str(i10.unresolved) or "断絶" in str(i10.assumption_refs),
    f"{i10!r}: 不在中の誤差を0として積分している")
chk("断絶があったことが記録に在る",
    any("継承(" in n for n in names(succ10.ring)), f"{names(succ10.ring)}")
chk("不在中の観測が無いことは『誤差が無かった』ではない",
    len([x for x in succ10.sabun_history() if 0.0 < (x.t_event or 0) < 20.0]) == 0)

print("\n■ U10 旧主体宛の報告を新主体の命令結果として処理しない")
s11 = EF.Scene()
I11 = s11.request_move(100.0); s11.admit(I11)
old_I = s11.ring._I(I11)
b11 = s11.save()
succ11 = EF.restart(b11, "A'", s11.sim)
out11 = succ11.deliver_result_for(old_I, "到達")
chk("○受領 は立つ", out11["受領"] is not None)
chk("○行動 は立たない", out11.get("行動") is None, f"{sorted(out11)}")
chk("宛先が自分でないことが記録に残る",
    "宛先" in str(out11["適合検査"].payload.val)
    or "委託ではない" in str(out11["適合検査"].payload.val),
    f"{out11['適合検査'].payload.val}")
chk("旧委託の効力は無い", old_I not in succ11.ring.gaizai, f"{list(succ11.ring.gaizai)}")
v11 = succ11.jigo_kenshou_kansoku(old_I, out11)
chk("観測者としての事後検証は立つ", v11 is not None and "事後検証" in v11.payload.name)
chk("当事者ではないと記録される", v11.payload.val["当事者か"] is False)

print("\n■ U11 新しい観測によって旧主体の判断を書き換えない")
s12 = EF.Scene()
s12.sim.disturb(95.0); s12.sample_from_sim()
h12 = s12.handan_hosei()
b12 = s12.save()
succ12 = EF.restart(b12, "A'", s12.sim)
snap = [repr(x) for x in succ12.ring.M.records]
EF.world_only(succ12.sim, 1.0)
succ12.sample_from_sim()
now = [repr(x) for x in succ12.ring.M.records]
chk("継承した記録が一つも変わらない", now[:len(snap)] == snap)
chk("新しい観測は追記として入る", len(now) > len(snap))
chk("旧主体の補正方針がそのまま残る",
    [x for x in succ12.ring.M.records if x.payload.name.startswith("補正方針(")][0]
        .payload.val == h12.payload.val)
chk("旧主体の記録として残る",
    all(x.subject_ref == "A" for x in succ12.ring.M.records
        if x.payload.name.startswith("補正方針(")))

print("\n■ 正常系 ── 再生成後に機械が動いている / 既に停止している")
for label, dt, expect_moving in (("動いている", 2.0, True), ("既に停止", 20.0, False)):
    sx = EF.Scene()
    Ix = sx.request_move(100.0); sx.admit(Ix)
    sx.sim.step(2.0)
    bx = sx.save()
    EF.world_only(sx.sim, dt)
    sc = EF.restart(bx, "A'", sx.sim)
    sc.choose_integral_policy("積分を新しい区間から開始", reason="試験")
    outx = sc.sample_from_sim()
    moving = sx.sim.position < 100.0
    chk(f"{label}: 観測できる", outx.get("観測") is not None)
    chk(f"{label}: 観測して初めて位置が分かる",
        sc.genzai_ichi() is not None and sc.genzai_ichi().nominal == sx.sim.position,
        f"{sc.genzai_ichi()} vs {sx.sim.position}")
    # 位置が目標に届いていても、移動が終わったことにはならない(02-B で確認済み)。
    # ここでは、位置の充足と『動いているか』が別であることだけを見る。
    chk(f"{label}: 位置の充足は読める", sc.jusoku_last() is not None)
    chk(f"{label}: 位置だけでは動いているかは決まらない",
        sc.path_ninshiki("観測") is None,
        "位置の観測から経路や運動の状態を導いている")

print("\n■ 変異試験 ── ガードを外したら試験が落ちるか")
for label, fell in EF.mutation_tests():
    chk(f"ガードを外すと落ちる: {label}", fell is True,
        "ガードを外しても試験が通った——その試験は何も検査していない")

print(f"\n合計: OK {ok} / NG {ng}")
sys.exit(1 if ng else 0)
