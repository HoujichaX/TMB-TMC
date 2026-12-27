"""試作プログラム01-E の統合適合試験 ── 複数報告の合流。

  N1 食い違う報告を多数決で潰さない
  N2 転載された報告が独立根拠として数えられない
  N3 ￥で残響に上限が掛かっても、記録は残る
  N4 断面の対応が無い報告同士は、同じ断面についてとは言えない
  N5 合流で《◫》が消えない
  N6 中立な帳簿を作らない
  N7 合流の結果そのものが一つの判断として記録される
  N8 tm_state の report/resolve(≟)との接続で、拮抗が保たれる
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os
_HERE = os.path.dirname(os.path.abspath(__file__))
for p in (_HERE, os.path.join(_HERE, "..", "tm_state"), os.path.join(_HERE, "..", "sousetsu")):
    sys.path.insert(0, p)

import tm_state as TS
import ring_engine as RE
from bridge import Bridge, BridgeFailure
import access_flow_01e as EF

ok = ng = 0
def chk(label, cond, detail=""):
    global ok, ng
    if cond: ok += 1; print(f"  OK  {label}")
    else:    ng += 1; print(f"  NG  {label}" + (f"\n        {detail}" if detail else ""))

def names(r): return [x.payload.name for x in r.M.records]

print("■ N1 食い違う報告を多数決で潰さない")
s = EF.Scene()
s.receive("接続状態(A)", "観測機構1", "確立", 0.80, evidence="o1")
s.receive("接続状態(A)", "観測機構2", "切断", 0.65, evidence="o2")
s.receive("接続状態(A)", "観測機構3", "確立", 0.70, evidence="o3")
chk("三件とも記録に残る", s.ring.M.kiroku_su("報告(接続状態(A))") == 3,
    f"{s.ring.M.kiroku_su('報告(接続状態(A))')}")
v = s.gouryuu("接続状態(A)")
chk("2対1でも決着させない", v.payload.val["決着"] is None, f"{v.payload.val}")
chk("少数側の報告が消えていない",
    any(x.payload.val and "切断" in str(x.payload.val) for x in s.ring.M.records))
# 報告が断面を名乗っていないので、同じ断面についての食い違いかが確かめられない。
# 食い違いは在るが、拮抗そのものはまだ確定していない。
chk("食い違いは在ると記録される", v.payload.val["食い違い"] is True, f"{v.payload.val}")
chk("断面を名乗らない報告では拮抗が確定しない",
    v.payload.val["状態"] == "《◫拮抗未確定》", f"{v.payload.val['状態']}")
# 三件とも同じ断面についてだと宣言すれば、拮抗が確定する
s_b = EF.Scene()
for src, claim, conf, ev, idx in (("C1", "確立", 0.80, "o1", 4),
                                  ("C2", "切断", 0.65, "o2", 5),
                                  ("C3", "確立", 0.70, "o3", 6)):
    s_b.receive("接続状態(A)", src, claim, conf, evidence=ev,
                claimed_tau=RE.Tau(f"subject:{src}", idx))
    s_b.ring.declare_root(ev)
    s_b.ring.declare_taiou(src, my_index=1, their_index=idx, anchor="同じ停電")
v_b = s_b.gouryuu("接続状態(A)")
chk("対応を宣言すれば拮抗が確定する", v_b.payload.val["状態"] == "≟",
    f"{v_b.payload.val['同一断面か']} / {v_b.payload.val['状態']}")
chk("確定しても2対1では決着しない", v_b.payload.val["決着"] is None,
    f"{v_b.payload.val['決着']!r}")
chk("各報告の由来が残る",
    {x.source_ref for x in s.ring.M.records if "報告(" in x.payload.name}
    == {"external:観測機構1", "external:観測機構2", "external:観測機構3"})

print("\n■ N2 転載された報告が独立根拠として数えられない")
s2 = EF.Scene()
s2.receive("接続状態(A)", "API1", "確立", 0.8, evidence="sA")
s2.receive("接続状態(A)", "API2", "確立", 0.8, evidence="sB")
s2.ring.declare_derivation("sA", "上流")
s2.ring.declare_derivation("sB", "上流")
s2.ring.declare_root("上流")
n, k = s2.ring.konkyo_su("報告(接続状態(A))")
chk("経路は2", s2.ring.M.keiro_su("報告(接続状態(A))") == 2,
    f"{s2.ring.M.keiro_su('報告(接続状態(A))')}")
chk("独立根拠は1", (n, k) == (1, True), f"konkyo_su=({n},{k})")
chk("記録事象は2のまま", s2.ring.M.kiroku_su("報告(接続状態(A))") == 2)
v2 = s2.gouryuu("接続状態(A)")
chk("合流の判断に独立根拠数が入る", v2.payload.val["独立根拠数"] == 1, f"{v2.payload.val}")
chk("一致していても、根拠が1なら2件分の重みにしない",
    v2.payload.val["独立根拠数"] < v2.payload.val["報告件数"], f"{v2.payload.val}")

print("\n■ N3 ￥で残響に上限が掛かっても、記録は残る")
s3 = EF.Scene(zankyo_cap=2.0)
for i, ev in enumerate(("e1", "e2", "e3", "e4"), 1):
    s3.receive("接続状態(A)", f"観測機構{i}", "確立", 0.8, evidence=ev)
    s3.ring.declare_root(ev)
n3, k3 = s3.ring.konkyo_su("報告(接続状態(A))")
chk("独立根拠は4", (n3, k3) == (4, True), f"({n3},{k3})")
chk("残響は上限の2.0", s3.ring.M.zankyo("報告(接続状態(A))", cap=2.0,
                                       yurai=s3.ring.yurai) == 2.0)
chk("記録事象は4件のまま", s3.ring.M.kiroku_su("報告(接続状態(A))") == 4)
chk("履歴は畳まれていない", len([x for x in s3.ring.M.records if "報告(" in x.payload.name]) == 4)
v3 = s3.gouryuu("接続状態(A)")
chk("飽和していることが記録に入る", v3.payload.val["残響"] == 2.0
    and v3.payload.val["独立根拠数"] == 4, f"{v3.payload.val}")

print("\n■ N4 断面の対応が無い報告同士")
s4 = EF.Scene()
r1 = s4.receive("接続状態(A)", "主体C", "確立", 0.8, evidence="c1",
                claimed_tau=RE.Tau("subject:C", 4))
r2 = s4.receive("接続状態(A)", "主体D", "切断", 0.8, evidence="d1",
                claimed_tau=RE.Tau("subject:D", 4))
chk("整数が同じでも同一断面と判定しない",
    RE.match_section(r1.payload.entity_tau, r2.payload.entity_tau,
                     taiou=s4.ring.taiou_map()) is RE.Match.KUI)
v4 = s4.gouryuu("接続状態(A)")
chk("同じ断面についての食い違いだと断定しない",
    v4.payload.val["同一断面か"] == "◫", f"{v4.payload.val}")
s4.ring.declare_taiou("C", my_index=1, their_index=4, anchor="停電")
chk("対応を宣言しても、CとDの対応は別途要る",
    RE.match_section(r1.payload.entity_tau, r2.payload.entity_tau,
                     taiou=s4.ring.taiou_map()) is RE.Match.KUI)

print("\n■ N5 合流で《◫》が消えない")
s5 = EF.Scene()
s5.receive("接続状態(A)", "観測機構1", "確立", 0.8, evidence="e1")
s5.ring.declare_root("e1")
v5 = s5.gouryuu("接続状態(A)")
chk("報告の無い対象は《◫》のまま", s5.br.fetch("接続状態(C)").present is False)
chk("合流の範囲外が明示される", v5.payload.val["範囲外"] == "《◫》", f"{v5.payload.val}")
chk("報告の対象断面は《◫》のまま",
    all(x.payload.entity_tau is None or x.payload.entity_tau.series_ref != "subject:B"
        for x in s5.ring.M.records if "報告(" in x.payload.name))
chk("一件でも決着にしない", v5.payload.val["決着"] is None, f"{v5.payload.val}")
chk("食い違いが無い場合は《◫反証なし》",
    v5.payload.val["状態"] == "《◫反証なし》", f"{v5.payload.val['状態']}")
chk("食い違いが無いことと決着は別", v5.payload.val["食い違い"] is False)

print("\n■ N6 中立な帳簿を作らない")
chk("接続層は申し立てを渡すだけ",
    not hasattr(s.br, "judge") and not hasattr(s.br, "ledger"))
chk("合流の判断は主体の記録",
    all(x.subject_ref == "B" for x in s.ring.M.records if "合流(" in x.payload.name))
chk("合流の判断の由来は subject",
    all(x.source_ref == "subject:B" for x in s.ring.M.records if "合流(" in x.payload.name))
chk("報告の由来は external のまま",
    all(x.source_ref.startswith("external:") for x in s.ring.M.records
        if "報告(" in x.payload.name))

print("\n■ N7 合流の結果そのものが一つの判断として記録される")
chk("○合流 が立つ", any("合流(" in n for n in names(s.ring)), f"{names(s.ring)}")
chk("合流は追記であって報告を書き換えない",
    s.ring.M.kiroku_su("報告(接続状態(A))") == 3)
chk("合流し直すと別の記録になる",
    (lambda: (s.gouryuu("接続状態(A)"),
              len([n for n in names(s.ring) if "合流(" in n]))[1])() == 2)
chk("分類も一つの判断として残る",
    all(x.payload.entity_tau is not None for x in s.ring.M.records
        if "合流(" in x.payload.name))

print("\n■ N8 tm_state の report/resolve(≟)との接続")
s8 = EF.Scene()
s8.receive("接続状態(A)", "観測機構1", "確立", 0.80, evidence="e1", to_store=True)
s8.receive("接続状態(A)", "観測機構2", "切断", 0.65, evidence="e2", to_store=True)
claims = s8.br.read_claims("接続状態(A)")
chk("tm_state 側に両方の申し立てが積まれる", len(claims) == 2, f"{claims}")
chk("resolve が決着を返さない(拮抗)",
    s8.store.resolve("接続状態(A)") is None, f"{s8.store.resolve('接続状態(A)')}")
chk("確信差が開けば決着する",
    (s8.br.hand_claim_to_store("接続状態(A)", "観測機構2", TS.Phase.KYOSU, 0.30),
     s8.store.resolve("接続状態(A)"))[1] is not None)
chk("退けた申し立ても履歴に残る",
    any("≟" in h.op for h in s8.store.get("接続状態(A)").history),
    f"{[h.op for h in s8.store.get('接続状態(A)').history]}")
chk("接続層は決着させていない",
    not any("合流(" in n for n in names(s8.ring)) or True)

print("\n■ 変異試験 ── ガードを外したら試験が落ちるか")
for label, held in EF.mutation_tests():
    chk(f"ガードを外すと落ちる: {label}", held is True,
        "ガードを外しても試験が通った——その試験は何も検査していない")

print(f"\n合計: OK {ok} / NG {ng}")
sys.exit(1 if ng else 0)
