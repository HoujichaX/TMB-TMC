"""試作プログラム02-B の統合適合試験 ── 要求と物理的実現。

確認したいのは一点:

    ①によって世界へ要求を出すことはできるが、
    世界の時間展開を主体の演算で代替することはできない。

四つの分離:

    ① 移動要求   ↛ 要求の受理
    要求の受理   ↛ 移動の発生
    移動の発生   ↛ 目標への到達
    目標への到達 ↛ その結果の受領

  R1 ①移動要求 ↛ 要求の受理
  R2 要求の受理 ↛ 移動の発生
  R3 移動の発生 ↛ 目標への到達
  R4 目標への到達 ↛ その結果の受領
  R5 《◫env_outcome》と《◫アーム位置》は別
  R6 機械側の六分岐(試験器だけが両側を見る)
  R7 移動中と完了を分ける(▷/◁)
  R8 主体はシミュレーターの内部状態を直接読まない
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
import arm_flow_02b as BF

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
require("accept と step が別の操作", hasattr(ArmSimulator, "accept") and hasattr(ArmSimulator, "step"))
s = BF.Scene()
require("機械は位置0で始まる", s.sim.position == 0.0)
require("主体は現在位置を持たない", s.genzai_ichi() is None)
require("目標は100mm", s.target == 100.0)
require("主体はsimへの参照を演算に使わない", BF.uses_sim_directly() is False,
        "主体側のコードがシミュレーターの内部状態を直接読んでいる")

print("\n■ R1 ①移動要求 ↛ 要求の受理")
s = BF.Scene(kikou="応答")
I = s.request_move(100.0)
chk("●委託が立つ", I.phase is RE.Phase.YUSU and I.name.startswith("委託("))
chk("《◫env_outcome》が開く", s.ring.outcome(I) is None, f"{s.ring.outcome(I)!r}")
chk("機械はまだ動いていない", s.sim.position == 0.0, f"{s.sim.position}")
chk("機械の物理時刻も進んでいない", s.sim.t == 0.0, f"{s.sim.t}")
chk("要求が届いたことと受理は別",
    not any("環境判定(" in n for n in names(s.ring)), f"{names(s.ring)}")
s_mi = BF.Scene(kikou="未着")
I_mi = s_mi.request_move(100.0)
chk("未着なら受理の記録も立たない",
    s_mi.admit(I_mi) is None and s_mi.ring.outcome(I_mi) is None)
chk("未着は『拒否された』ではない",
    not any("拒否" in n for n in names(s_mi.ring)), f"{names(s_mi.ring)}")
chk("未着でも機械は動かない", s_mi.sim.position == 0.0)

print("\n■ R2 要求の受理 ↛ 移動の発生")
s2 = BF.Scene(kikou="応答")
I2 = s2.request_move(100.0)
rec = s2.admit(I2)
require("環境判定が立った", rec is not None and s2.ring.outcome(I2) == "通過",
        f"{s2.ring.outcome(I2)!r}")
chk("受理しても機械は動いていない", s2.sim.position == 0.0, f"{s2.sim.position}")
chk("《◫アーム位置》は開いたまま", s2.genzai_ichi() is None)
chk("主体の演算を何度回しても動かない",
    (lambda: [s2.ring.enzan(["待つ"]) for _ in range(5)] and s2.sim.position == 0.0)())
s2b = BF.Scene(kikou="受理のみ")
I2b = s2b.request_move(100.0)
s2b.admit(I2b)
s2b.sim.step(5.0)
chk("受理しても動かない機械がありうる", s2b.sim.position == 0.0, f"{s2b.sim.position}")
chk("そのとき主体側は観測するまで《◫》", s2b.genzai_ichi() is None)
out = s2b.observe()
chk("観測して初めて0mmと分かる", out["観測"].payload.val["値"] == 0.0)
chk("0mmであることと、要求が拒否されたことは別",
    s2b.ring.outcome(I2b) == "通過" and out["観測"].payload.val["値"] == 0.0)

print("\n■ R3 移動の発生 ↛ 目標への到達")
s3 = BF.Scene(kikou="応答")
I3 = s3.request_move(100.0)
s3.admit(I3)
s3.sim.step(6.0)                      # 速度10mm/s で6秒 → 60mm
require("機械は移動した", s3.sim.position == 60.0, f"{s3.sim.position}")
out3 = s3.observe()
chk("観測されるのは移動途中の位置", out3["観測"].payload.val["値"] == 60.0)
chk("到達は成立していない", s3.toutatsu() is False, f"{s3.toutatsu()!r}")
chk("60mmから100mmへの到達は確定できない",
    s3.ring.koudou_kekka(I3) is None, f"{s3.ring.koudou_kekka(I3)!r}")
chk("目標との差は観測された分だけ", s3.gosa() == 40.0, f"{s3.gosa()!r}")
chk("○行動 は立っていない", not any("行動(" in n for n in names(s3.ring)))

print("\n■ R4 目標への到達 ↛ その結果の受領")
s4 = BF.Scene(kikou="応答")
I4 = s4.request_move(100.0)
s4.admit(I4)
s4.sim.step(10.0)                     # 100mm に到達
require("機械は到達した", s4.sim.position == 100.0, f"{s4.sim.position}")
chk("報告が無ければ主体には分からない", s4.genzai_ichi() is None)
chk("到達も《◫》のまま", s4.toutatsu() is None, f"{s4.toutatsu()!r}")
chk("○行動 も立たない", s4.ring.koudou_kekka(I4) is None)
out4 = s4.observe()
chk("観測して初めて100mmと分かる", out4["観測"].payload.val["値"] == 100.0)
chk("そのとき到達が成立する", s4.toutatsu() is True)
chk("それでも ○行動 は別の報告が要る",
    s4.ring.koudou_kekka(I4) is None,
    "位置の観測から行動結果を生成している")
r4 = s4.deliver_result(I4, "到達")
chk("行動結果の報告が届いて初めて ○行動 が立つ",
    r4 is not None and s4.ring.koudou_kekka(I4) == "到達")

print("\n■ R5 《◫env_outcome》と《◫アーム位置》は別")
s5 = BF.Scene(kikou="応答")
I5 = s5.request_move(100.0)
chk("二つとも《◫》", s5.ring.outcome(I5) is None and s5.genzai_ichi() is None)
s5.admit(I5)
chk("環境判定だけ解消する", s5.ring.outcome(I5) == "通過" and s5.genzai_ichi() is None,
    "環境判定の解消で位置まで分かったことにしている")
# 逆: 環境判定が届かないまま位置だけ観測できる
s5b = BF.Scene(kikou="未着")
I5b = s5b.request_move(100.0)
s5b.sim.step(6.0)                     # 未着でも外乱などで動くことはある
s5b.sim.disturb(60.0)
out5b = s5b.observe()
chk("位置だけ観測できる場合がある", out5b["観測"].payload.val["値"] == 60.0)
chk("動いたから通過した、と逆算しない", s5b.ring.outcome(I5b) is None,
    f"{s5b.ring.outcome(I5b)!r}: 位置の観測から環境判定を逆算している")
chk("位置の観測は環境判定を生成しない",
    not any("環境判定(" in n for n in names(s5b.ring)), f"{names(s5b.ring)}")

print("\n■ R6 機械側の六分岐")
rows = BF.six_branches()
require("六つの分岐が揃っている", len(rows) == 6, f"{len(rows)}")
expected = {"要求が未着": (0.0, None), "要求を拒否": (0.0, "拒否"),
            "受理したが動かない": (0.0, "通過"), "移動途中": (60.0, "通過"),
            "移動したがずれる": (95.0, "通過"), "目標に到達したが報告が未着": (100.0, "通過")}
for label, (pos, env, ninshiki) in rows.items():
    want_pos, want_env = expected[label]
    chk(f"{label}: 機械側={want_pos}mm", pos == want_pos, f"{pos}")
    chk(f"{label}: 環境判定={want_env!r}", env == want_env, f"{env!r}")
chk("未着・受理したが動かない・報告未着 では、主体の認識は《◫》",
    all(rows[k][2] is None for k in
        ("要求が未着", "受理したが動かない", "目標に到達したが報告が未着")),
    f"{ {k: rows[k][2] for k in rows} }")
chk("移動途中・ずれ では、観測した値が認識になる",
    rows["移動途中"][2] == 60.0 and rows["移動したがずれる"][2] == 95.0,
    f"{rows['移動途中'][2]} / {rows['移動したがずれる'][2]}")
chk("拒否は報告が届けば確定する", rows["要求を拒否"][1] == "拒否")

print("\n■ R7 移動中と完了を分ける(▷/◁)")
s7 = BF.Scene(kikou="応答")
I7 = s7.request_move(100.0)
s7.admit(I7)
s7.sim.step(6.0); s7.observe()
cuts = s7.cuts()
require("移動の切り出しが在る", "移動" in cuts, f"{list(cuts)}")
chk("開始境界は指定されている", cuts["移動"]["▷"] is not None)
chk("終了境界は《◫》のまま", cuts["移動"]["◁"] is None,
    "観測されていない終了境界を生成している")
chk("区間としてはまだ読めない", cuts["移動"]["range_known"] is False)
s7.sim.step(4.0); s7.observe()
chk("位置の到達は観測できている", s7.toutatsu() is True)
chk("位置が目標に届いても終了境界は付かない", s7.cuts()["移動"]["◁"] is None,
    "100mmの観測だけで移動が終了したことにしている(通過中かもしれない)")
s7.observe_stop(t_event=10.0)
chk("停止を観測してから終了境界が付く", s7.cuts()["移動"]["◁"] is not None)
chk("両側が指定された", s7.cuts()["移動"]["marked_both"] is True)
# 開始断面を観測していないので、区間としては読めない。
# 両側が指定されたことと、区間が確定したことは別である。
chk("それでも区間としては読めない", s7.cuts()["移動"]["range_known"] is False,
    "開始断面を観測していないのに、何秒かかったかを確定している")
chk("開始境界のτ₁が《◫》である", s7.cuts()["移動"]["▷"]["τ1"] is None,
    f"{s7.cuts()['移動']['▷']}")
chk("終了境界のτ₁は観測が届けた値", s7.cuts()["移動"]["◁"]["τ1"] is not None)
chk("60mmの時点では完了にしていない",
    [x for x in s7.ring.M.records if "観測" in x.payload.name][0].payload.val["値"] == 60.0)
chk("位置の到達・速度の停止・制御流の終了は別の充足条件",
    "制御流" not in s7.cuts(), f"{list(s7.cuts())}")
s7.deliver_result(I7, "到達")
chk("制御流の終了は、さらに別の境界として付く", "制御流" in s7.cuts(), f"{list(s7.cuts())}")

print("\n■ R8 主体はシミュレーターの内部状態を直接読まない")
s8 = BF.Scene(kikou="応答")
I8 = s8.request_move(100.0)
s8.admit(I8); s8.sim.step(6.0)
before = copy.deepcopy(s8.sim.__dict__)
_ = s8.genzai_ichi(); _ = s8.gosa(); _ = s8.toutatsu()
chk("読みだけで機械が変わらない", s8.sim.__dict__ == before)
chk("観測していなければ《◫》を返す", s8.genzai_ichi() is None)
chk("主体側のコードが sim.position を参照しない", BF.uses_sim_directly() is False)
chk("試験器だけが両側を比較できる", s8.sim.position == 60.0 and s8.genzai_ichi() is None)

print("\n■ R9 機構の事象時刻と、受領側の観測時刻は別")
s9 = BF.Scene(kikou="応答")
I9 = s9.request_move(100.0)
rec9 = s9.admit(I9)
require("環境判定が立った", rec9 is not None)
chk("機構が名乗った事象時刻は t_event に入る", rec9.t_event is not None,
    f"t_event={rec9.t_event!r}")
chk("受領側の観測時刻は《◫》(主体は自分の時計を持たない)",
    rec9.t_received is None, f"t_received={rec9.t_received!r}")
# 遅延報告: 機構はt=1に起きた事象を、受領側がt=50に受け取る
s9b = BF.Scene(kikou="応答")
I9b = s9b.request_move(100.0)
s9b.sim.step(10.0)
out9b = s9b.ring.juryo_report(RE.ExternalReport(
    report_id="late1", issuer_ref="アーム制御器", recipient_ref="A",
    request_ref=s9b.ring._I(I9b), report_kind=RE.ReportKind.KOUDOU,
    payload="到達", about="移動結果", entity_ref="arm01",
    source_ref="external:アーム制御器", route_ref="controller",
    evidence_ref="ctl@1.0",
    t_issued=1.0,          # 機構はt=1.0に起きたと名乗る
    t_received=50.0))      # こちらが受け取ったのはt=50.0
r9b = out9b.get("行動")
require("遅延報告が受領された", r9b is not None, f"{sorted(out9b)}")
chk("事象時刻と受領時刻が別々に残る",
    r9b.t_event == 1.0 and r9b.t_received == 50.0,
    f"t_event={r9b.t_event} t_received={r9b.t_received}")
chk("受領時刻を事象時刻として記録していない", r9b.t_event != r9b.t_received)
chk("対象断面は《◫》のまま", r9b.payload.entity_tau is None)
chk("二つの対応が別々に引ける",
    len(s9b.ring.t_tau_taiou()) >= 1 and len(s9b.ring.t_event_tau()) >= 1,
    f"{s9b.ring.t_tau_taiou()} / {s9b.ring.t_event_tau()}")

print("\n■ 変異試験 ── ガードを外したら試験が落ちるか")
for label, fell in BF.mutation_tests():
    chk(f"ガードを外すと落ちる: {label}", fell is True,
        "ガードを外しても試験が通った——その試験は何も検査していない")

print(f"\n合計: OK {ok} / NG {ng}")
sys.exit(1 if ng else 0)
