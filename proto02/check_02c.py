"""試作プログラム02-C の統合適合試験 ── 差分・充足・比例補正。

確認したいのは一点:

    差を認識すること、差を問題と判断すること、差を解消しようと作用することは、
    それぞれ別である。

  S1 《◫》から差分を生成しない
  S2 観測分解能以下の差分を確定しない
  S3 単位の違うものを直接減算しない
  S4 未対応の別個体の値を比較しない
  S5 古い観測を現在の誤差として使わない
  S6 代表値だけで許容範囲への収まりを確定しない(三値)
  S7 用途を変更しても過去の観測や判断は変わらない
  S8 ②の補正演算によって機械は動かない
  S9 補正要求から補正成功を生成しない
  S10 同一観測の再読込を新しい観測として扱わない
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
import arm_flow_02c as CF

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
require("Difference が在る", hasattr(CF, "Difference"))
require("充足の三値が在る", hasattr(CF, "Jusoku")
        and {m.name for m in CF.Jusoku} == {"JUSOKU", "MIJUSOKU", "KUI"},
        f"{[m.name for m in CF.Jusoku] if hasattr(CF, 'Jusoku') else None}")
require("普遍コアに補正方針が入っていない",
        not any("hosei" in n.lower() or "kp" in n.lower() for n in dir(RE)),
        f"{[n for n in dir(RE) if 'hosei' in n.lower() or 'kp' in n.lower()]}")
s = CF.Scene()
require("目標は100mm", s.target == 100.0)
require("許容誤差は±1.0mm", s.tolerance == 1.0)

print("\n■ S1 《◫》から差分を生成しない")
s = CF.Scene()
chk("観測前の差分は《◫》", s.sabun() is None, f"{s.sabun()!r}")
s.sim.disturb(95.0)
chk("機械が動いても、観測していなければ《◫》", s.sabun() is None)
chk("《◫》を0として差を取らない",
    CF.rejects(lambda: CF.subtract(CF.quantity(100.0, 1.0, "mm", "目標"), None)))
s.observe()
chk("観測して初めて差分が立つ", s.sabun() is not None)

print("\n■ S2 観測分解能以下の差分を確定しない")
s2 = CF.Scene(sensor_resolution=1.0)
s2.sim.disturb(95.0)
s2.observe()
d = s2.sabun()
require("差分が得られた", d is not None)
chk("代表差分は5.0mm", d.nominal == 5.0, f"{d.nominal}")
chk("条件付き差分区間は4.5〜5.5mm", (d.lower, d.upper) == (4.5, 5.5),
    f"({d.lower}, {d.upper})")
chk("区間幅は観測分解能と一致する", abs((d.upper - d.lower) - 1.0) < 1e-9)
chk("分解能以下の精度を求めると拒否される",
    CF.rejects(lambda: d.at_resolution(0.1)),
    "届いていない桁の差分を確定できることにしている")
chk("分解能の範囲なら答える", d.at_resolution(1.0) == 5.0)
chk("目標側は分解能を持たない値として扱われる",
    d.frame_ref is not None and "目標" in str(d.operand_refs), f"{d.operand_refs}")

print("\n■ S3 単位の違うものを直接減算しない")
mm = CF.quantity(100.0, 1.0, "mm", "目標位置")
deg = CF.quantity(95.0, 1.0, "度", "関節角度")
chk("mmと度を減算すると拒否される", CF.rejects(lambda: CF.subtract(mm, deg)))
chk("同じ単位なら通る",
    CF.subtract(mm, CF.quantity(95.0, 1.0, "mm", "観測位置")).nominal == 5.0)
chk("差分は単位を持つ", CF.subtract(mm, CF.quantity(95.0, 1.0, "mm", "x")).unit == "mm")

print("\n■ S4 未対応の別個体の値を比較しない")
s4 = CF.Scene(arm_id="arm01")
s4.sim.disturb(95.0); s4.observe()
chk("同じ個体なら差分が立つ", s4.sabun() is not None)
s4.observe(entity_ref="arm02")
chk("別個体の観測を混ぜて差分を取ると拒否される",
    CF.rejects(lambda: s4.sabun(entity_ref="arm02", target_entity="arm01")),
    "対応の宣言が無い別個体の値を比較している")
s4.declare_same("arm01", "arm02", "同じ治具に固定されている")
# 宣言そのものが②であり、τが進む。いまの断面では観測していないので《◫》。
chk("宣言しても『いまの断面』では《◫》のまま",
    s4.sabun(entity_ref="arm02", target_entity="arm01") is None)
_d4 = s4.sabun_last(entity_ref="arm02", target_entity="arm01")
chk("観測した断面でなら比較できる", _d4 is not None, f"{_d4!r}")
chk("宣言が記録に残る", any("同一視(" in n for n in names(s4.ring)), f"{names(s4.ring)}")

print("\n■ S5 古い観測を現在の誤差として使わない")
s5 = CF.Scene()
s5.sim.disturb(95.0); s5.observe()
require("差分が立っている", s5.sabun() is not None)
tau_obs = s5.ring.section()
s5.sim.step(1.0); s5.sim.disturb(3.0)
s5.ring.advance(); s5.ring.advance()
chk("後の断面では差分が《◫》", s5.sabun() is None,
    f"{s5.sabun()!r}: 古い観測を現在の誤差として使っている")
chk("観測断面を指定すれば読める", s5.sabun_at(tau_obs) is not None)
chk("断面が別であることが分かる",
    RE.match_section(tau_obs, s5.ring.section()) is RE.Match.FUICCHI)

print("\n■ S6 代表値だけで許容範囲への収まりを確定しない")
s6 = CF.Scene(tolerance=1.0)
s6.sim.disturb(99.0); s6.observe()
d6 = s6.sabun()
require("差分区間が得られた", d6 is not None and d6.lower is not None)
chk("代表差分は1.0mm", d6.nominal == 1.0, f"{d6.nominal}")
chk("差分区間は0.5〜1.5mm", (d6.lower, d6.upper) == (0.5, 1.5), f"({d6.lower}, {d6.upper})")
chk("代表値は許容範囲以内", abs(d6.nominal) <= 1.0)
chk("それでも充足は《◫未確定》", s6.jusoku() is CF.Jusoku.KUI,
    f"{s6.jusoku()}: 区間が境界をまたぐのに充足を確定している")
chk("観測した断面での充足も《◫未確定》", s6.jusoku_last() is CF.Jusoku.KUI)
# 範囲内
s6b = CF.Scene(tolerance=1.0); s6b.sim.disturb(100.0); s6b.observe()
chk("区間が完全に範囲内なら充足", s6b.jusoku() is CF.Jusoku.JUSOKU, f"{s6b.jusoku()}")
# 範囲外
s6c = CF.Scene(tolerance=1.0); s6c.sim.disturb(95.0); s6c.observe()
chk("区間が完全に範囲外なら未充足", s6c.jusoku() is CF.Jusoku.MIJUSOKU, f"{s6c.jusoku()}")
chk("観測前の充足は《◫》", CF.Scene().jusoku() is CF.Jusoku.KUI)
_neg = CF._jusoku_of(CF.quantity_diff(-5.0, -5.5, -4.5, "mm"), 1.0)
chk("負の差分でも同じ判定になる", _neg is CF.Jusoku.MIJUSOKU, f"{_neg}")
_neg_edge = CF._jusoku_of(CF.quantity_diff(-1.0, -1.5, -0.5, "mm"), 1.0)
chk("負の側でも境界をまたげば《◫》", _neg_edge is CF.Jusoku.KUI, f"{_neg_edge}")
chk("差分区間が0を含む場合も扱える",
    CF._jusoku_of(CF.quantity_diff(0.0, -0.5, 0.5, "mm"), 1.0) is CF.Jusoku.JUSOKU)

print("\n■ S7 用途を変更しても過去の観測や判断は変わらない")
s7 = CF.Scene(tolerance=1.0)
s7.sim.disturb(99.0); s7.observe()
before = [repr(x) for x in s7.ring.M.records]
j_before = s7.jusoku_last()
s7.set_tolerance(2.0, note="用途の許容誤差を緩めた")
after = [repr(x) for x in s7.ring.M.records]
chk("既存の記録が一つも変わらない", after[:len(before)] == before)
chk("用途の変更が追記として入る", len(after) > len(before))
chk("充足判定は変わる", s7.jusoku_last() is not j_before,
    f"{j_before} → {s7.jusoku_last()}")
chk("『いま』の充足と『最後に観測した断面』の充足は別",
    s7.jusoku() is CF.Jusoku.KUI and s7.jusoku_last() is CF.Jusoku.JUSOKU,
    f"いま={s7.jusoku()} 最後={s7.jusoku_last()}")
chk("観測記録そのものは同じ値のまま",
    [x.payload.val for x in s7.ring.M.records if "観測" in x.payload.name][0]["値"] == 99.0)
chk("変更が主体の記録として残る",
    any("用途変更(" in n for n in names(s7.ring)), f"{names(s7.ring)}")

print("\n■ S8 ②の補正演算によって機械は動かない")
s8 = CF.Scene()
s8.sim.disturb(95.0); s8.observe()
before_sim = copy.deepcopy(s8.sim.__dict__)
cands = s8.hosei_kouho()
require("補正候補が形成された", len(cands) >= 2, f"{cands}")
chk("候補の形成では機械が変わらない", s8.sim.__dict__ == before_sim)
h = s8.handan_hosei()
chk("判断でも機械が変わらない", s8.sim.__dict__ == before_sim)
chk("判断は○として記録される", h.payload.phase is RE.Phase.KYOSU)
chk("充足未確定から行動が自動的に導かれない",
    set(cands) >= {"補正", "再観測", "保留", "別経路", "停止要求"}, f"{sorted(cands)}")
chk("比例補正は制御ドメインの方針として記録される",
    "Kp" in str(h.payload.val) or "比例" in str(h.payload.val), f"{h.payload.val}")
chk("何を基にした補正かが候補に残る",
    cands["補正"]["基にした断面"] is not None, f"{cands['補正']}")
chk("『いま』ではなく『最後に観測した断面』を基にする",
    cands["補正"]["要求量"] == 5.0, f"{cands['補正']['要求量']}")

print("\n■ S9 補正要求から補正成功を生成しない")
s9 = CF.Scene()
s9.sim.disturb(95.0); s9.observe()
s9.handan_hosei()
I9 = s9.request_hosei()
require("●委託が立った", I9 is not None and I9.name.startswith("委託("))
chk("《◫env_outcome》が開く", s9.ring.outcome(I9) is None)
chk("機械はまだ動いていない", s9.sim.position == 95.0, f"{s9.sim.position}")
chk("○行動 は立たない", s9.ring.koudou_kekka(I9) is None)
s9.admit(I9)
chk("受理しても補正は成立しない", s9.ring.koudou_kekka(I9) is None)
chk("受理しても機械は動いていない", s9.sim.position == 95.0)
s9.sim.step(1.0)
chk("物理時間が進んで初めて動く", s9.sim.position > 95.0, f"{s9.sim.position}")
chk("動いても観測するまで差分は《◫》", s9.sabun() is None)
chk("補正は観測値から計算されている(0からではない)",
    abs(s9.sim.position - 100.0) < 1e-9, f"{s9.sim.position}: 《◫》を0として要求量を足している")
s9b = CF.Scene()
s9b._hosei = {"要求量": 5.0, "基にした断面": None}
chk("基準位置が《◫》なら補正要求を拒否する",
    CF.rejects(lambda: s9b.request_hosei()),
    "観測していない位置を0として要求量を足している")

print("\n■ S10 同一観測の再読込を新しい観測として扱わない")
s10 = CF.Scene()
s10.sim.disturb(95.0)
out = s10.observe()
ev = out["観測"].evidence_ref
s10.ring.declare_root(ev)
n1 = s10.ring.konkyo_su("観測(アーム位置)")
for _ in range(3):
    s10.reread(out["観測"])
n2 = s10.ring.konkyo_su("観測(アーム位置)")
chk("再読込で独立根拠数が増えない", n1 == n2 == (1, True), f"{n1} → {n2}")
chk("記録事象は増える", s10.ring.M.kiroku_su("観測(アーム位置)") == 4,
    f"{s10.ring.M.kiroku_su('観測(アーム位置)')}")
chk("再読込は route_ref で区別できる",
    any(x.route_ref == "reread" for x in s10.ring.M.records))
chk("再読込から新しい差分断面を作らない", s10.sabun() is None,
    "再読込を新しい観測として、現在の差分にしている")

print("\n■ 変異試験 ── ガードを外したら試験が落ちるか")
for label, fell in CF.mutation_tests():
    chk(f"ガードを外すと落ちる: {label}", fell is True,
        "ガードを外しても試験が通った——その試験は何も検査していない")

print(f"\n合計: OK {ok} / NG {ng}")
sys.exit(1 if ng else 0)
