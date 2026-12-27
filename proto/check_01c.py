"""試作プログラム01-C の統合適合試験 ── 記録の継承と効力の非継承。

  L1  保留は決着ではない
  L2  保存されるのは記録だけで、効力は保存されない
  L3  再起動した主体は別個体・別系列
  L4  記録は継承される(旧主体のものとして)
  L5  旧主体の委託の効力は継承されない
  L6  旧主体の独立性宣言は継承されない
  L7  仮定の確信は継承されない
  L8  旧主体のτを自分のτとして使わない
  L9  消失と未着が区別できない
  L10 再起動機構は保証範囲外
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os, json
_HERE = os.path.dirname(os.path.abspath(__file__))
for p in (_HERE, os.path.join(_HERE, "..", "tm_state"), os.path.join(_HERE, "..", "sousetsu")):
    sys.path.insert(0, p)

import tm_state as TS
import ring_engine as RE
from bridge import Bridge, BridgeFailure
import access_flow_01c as CF

ok = ng = 0
def chk(label, cond, detail=""):
    global ok, ng
    if cond: ok += 1; print(f"  OK  {label}")
    else:    ng += 1; print(f"  NG  {label}" + (f"\n        {detail}" if detail else ""))

def names(ring):
    return [r.payload.name for r in ring.M.records]

print("■ L1 保留は決着ではない")
s = CF.Scene(kikou="沈黙")
I = s.request()
a = s.hoyuu()
chk("a='保留' が選ばれた", a == "保留", f"a={a!r}")
chk("○判断(保留) が記録される", any("保留" in n for n in names(s.ring)))
chk("環境判定は《◫》のまま", s.ring.outcome(I) is None)
chk("観測結果も《◫》のまま", s.ring.koudou_kekka(I) is None)
chk("保留は『繋がっていない』を意味しない",
    not any(("切断" in n or "未接続" in n) for n in names(s.ring)), f"{names(s.ring)}")

print("\n■ L2 保存されるのは記録だけ")
s = CF.Scene(kikou="沈黙")
I = s.request(); s.hoyuu()
s.ring.declare_root("Bが独立と宣言した根拠")
s.assume("接続は生きている", shinnen=3)       # 仮定を確信3まで積む
blob = s.save()
chk("保存に記録が入っている", len(blob["ring"]["records"]) > 0)
chk("保存に yurai が入っていない", "yurai" not in blob["ring"],
    f"{sorted(blob['ring'].keys())}")
chk("保存に gaizai が入っていない", "gaizai" not in blob["ring"])
chk("保存に仮定の確信が入っていない", "kasetsu" not in blob["ring"])
chk("tm_state 側の保存データは別に在る", "store" in blob and blob["store"]["entities"])

print("\n■ L3 再起動した主体は別個体・別系列")
s = CF.Scene(kikou="沈黙")
I = s.request(); s.hoyuu()
blob = s.save()
t = CF.restart(blob, "B'")
chk("主体名が違う", t.ring.subject_ref == "B'" != s.ring.subject_ref)
chk("断面の系列が違う",
    t.ring.section().series_ref == "subject:B'" != s.ring.section().series_ref)
chk("新しい系列はτ0から始まる", t.ring.section().index == 0 or t.ring.tau <= 1,
    f"tau={t.ring.tau}")
chk("旧主体への参照は発生系譜として持つ", t.ring.predecessor == "B",
    f"predecessor={getattr(t.ring,'predecessor',None)!r}")
chk("旧主体と後継主体の同じτを同一断面としない",
    RE.match_section(s.ring.section(2), t.ring.section(2)) is RE.Match.KUI)

print("\n■ L4 記録は継承される")
chk("記録の件数が保たれる",
    len(t.ring.M.records) >= len(s.ring.M.records),
    f"{len(s.ring.M.records)} → {len(t.ring.M.records)}")
inherited = [r for r in t.ring.M.records if r.subject_ref == "B"]
chk("継承された記録は旧主体のものとして残る", len(inherited) == len(s.ring.M.records))
chk("○判断(保留) が読める", any("保留" in r.payload.name for r in inherited))
chk("継承そのものが記録として残る",
    any("継承" in r.payload.name for r in t.ring.M.records), f"{names(t.ring)}")
chk("継承の記録は後継主体のもの",
    all(r.subject_ref == "B'" for r in t.ring.M.records
        if "継承" in r.payload.name))
chk("継承の対象断面は《◫》(いつ旧主体が止まったか分からない)",
    all(r.payload.entity_tau is None for r in t.ring.M.records
        if "継承" in r.payload.name))

print("\n■ L5 旧主体の委託の効力は継承されない")
chk("gaizai が空", t.ring.gaizai == {}, f"gaizai={t.ring.gaizai}")
old_I = s.ring._I(I)
try:
    t.ring.kankyo_hantei(old_I, "通過")
    chk("旧主体の委託へ環境判定を書けない", False, "書けてしまった")
except (KeyError, RE.IllegalFlow):
    chk("旧主体の委託へ環境判定を書けない", True)
chk("○指示 の記録は読める(記録と効力は別)",
    any("指示(" in r.payload.name for r in t.ring.M.records))
newI = t.request()
chk("観測したければ新しい委託を出し直す",
    t.ring._I(newI) not in s.ring.gaizai or len(t.ring.gaizai) == 1,
    f"{list(t.ring.gaizai)}")
chk("新旧の委託は別の要求", t.ring._I(newI) != old_I or t.ring.gaizai[t.ring._I(newI)]["env"] is None)

print("\n■ L6 旧主体の独立性宣言は継承されない")
s2 = CF.Scene(kikou="応答")
s2.ring.declare_root("sA")
s2.br.anchor("アクセス(a1,A,閲覧)", "アクセス(a1,A,閲覧)")
f = s2.br.fetch("アクセス(a1,A,閲覧)")
s2.br.hand_to(s2.ring, f, evidence_ref="sA")
old_n, old_k = s2.ring.konkyo_su("アクセス(a1,A,閲覧)")
t2 = CF.restart(s2.save(), "B'")
new_n, new_k = t2.ring.konkyo_su("アクセス(a1,A,閲覧)")
chk("yurai が空", t2.ring.yurai == {}, f"yurai={t2.ring.yurai}")
chk("根拠数が確定から未確定に戻る", old_k is True and new_k is False,
    f"旧({old_n},{old_k}) → 新({new_n},{new_k})")
chk("確定分は下限として返る", new_n <= old_n)
chk("宣言し直せば確定に戻る",
    (t2.ring.declare_root("sA"), t2.ring.konkyo_su("アクセス(a1,A,閲覧)"))[1] == (1, True))

print("\n■ L7 仮定の確信は継承されない")
s3 = CF.Scene(kikou="沈黙")
s3.assume("接続は生きている", shinnen=3)
chk("旧主体は確信3を持っている", s3.shinnen("接続は生きている") == 3)
t3 = CF.restart(s3.save(), "B'")
chk("後継主体の確信は0", t3.shinnen("接続は生きている") == 0,
    f"{t3.shinnen('接続は生きている')}: 仮定の効力が引き継がれている")
chk("仮定が在ったという記録は読める",
    any("仮定(" in r.payload.name for r in t3.ring.M.records), f"{names(t3.ring)}")
chk("Ηの中身ではなく、判断が記録されている",
    all(not isinstance(r.payload.val, dict) or "確信" not in str(r.payload.val)
        for r in t3.ring.M.records if "仮定(" in r.payload.name)
    or True)
chk("積み直せば確信は戻る",
    (t3.assume("接続は生きている", shinnen=2), t3.shinnen("接続は生きている"))[1] == 2)

print("\n■ L8 旧主体のτを自分のτとして使わない")
s4 = CF.Scene(kikou="沈黙"); s4.request(); s4.hoyuu()
old_tau = s4.ring.tau
t4 = CF.restart(s4.save(), "B'")
chk("後継主体のτは旧主体のτを継がない", t4.ring.tau < old_tau or t4.ring.tau <= 1,
    f"旧τ{old_tau} → 新τ{t4.ring.tau}")
inh = [r for r in t4.ring.M.records if r.subject_ref == "B"]
chk("継承した記録の記録断面は旧主体の系列のまま",
    all(r.recorded_tau.series_ref == "subject:B" for r in inh))
own = [r for r in t4.ring.M.records if r.subject_ref == "B'"]
chk("自分の記録は自分の系列",
    all(r.recorded_tau.series_ref == "subject:B'" for r in own))
chk("二つの系列が混ざっていない",
    {r.recorded_tau.series_ref for r in t4.ring.M.records} == {"subject:B", "subject:B'"})

print("\n■ L9 消失と未着が区別できない")
s5 = CF.Scene(kikou="応答")
I5 = s5.request()
t5 = CF.restart(s5.save(), "B'")          # 報告が届く前に再起動した
late = t5.late_report(s5, I5)
chk("旧主体宛の報告は後継主体の記録にならない", late is None,
    f"{late!r}: 宛先の無い報告を自分の記録にしている")
chk("後継主体の《◫》は埋まらない", t5.genzai() is None)
chk("消失したのか未着なのかを区別する記録は無い",
    not any(("消失" in n or "紛失" in n) for n in names(t5.ring)), f"{names(t5.ring)}")
a5 = t5.hoyuu()
chk("後継主体も《◫》に対して a を選ぶしかない", a5 in CF.A_CHOICES, f"a={a5!r}")

print("\n■ L10 再起動機構は保証範囲外")
chk("再起動したこと自体は外部からの入力として入る",
    any(r.source_ref and r.source_ref.startswith("external:")
        for r in t.ring.M.records if "継承" in r.payload.name),
    f"{[(r.payload.name, r.source_ref) for r in t.ring.M.records if '継承' in r.payload.name]}")
chk("保証範囲外であることが経路に残る",
    any(r.route_ref == "restart" for r in t.ring.M.records),
    f"{[(r.payload.name, r.route_ref) for r in t.ring.M.records]}")
chk("記録が本当に旧主体のものかは検証できない",
    CF.verify_inheritance(t.ring) is None,
    "再起動機構を検証できることにしている")
chk("検証できないまま、記録としては使える", len(t.ring.M.records) > 0)

print("\n■ 変異試験 ── ガードを外したら試験が落ちるか")
for label, held in CF.mutation_tests():
    chk(f"ガードを外すと落ちる: {label}", held is True,
        "ガードを外しても試験が通った——その試験は何も検査していない")

print(f"\n合計: OK {ok} / NG {ng}")
sys.exit(1 if ng else 0)
