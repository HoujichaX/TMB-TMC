"""試作プログラム01-D の統合適合試験 ── 遡及禁止と跨主体の観測枠。

  M1 後続報告は過去の判断を書き換えない
  M2 事後検証は新しい記録であって、訂正ではない
  M3 後から判明した対象断面で旧payloadを更新しない
  M4 跨主体の断面は、対応が宣言されるまで◫
  M5 一点の対応から、他の点の対応を導かない
  M6 対応は主体の判断であって、事実ではない
  M7 事後検証は『当時の判断が誤りだった』を意味しない
  M8 五履歴に事後検証が別に立つ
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
import access_flow_01d as DF

ok = ng = 0
def chk(label, cond, detail=""):
    global ok, ng
    if cond: ok += 1; print(f"  OK  {label}")
    else:    ng += 1; print(f"  NG  {label}" + (f"\n        {detail}" if detail else ""))

def names(r): return [x.payload.name for x in r.M.records]

print("■ M1 後続報告は過去の判断を書き換えない")
s = DF.Scene()
I = s.request(); s.hoyuu()
snap = [repr(x) for x in s.ring.M.records]
s.late_arrival(I, "通過", kind=RE.ReportKind.KANKYO)
now = [repr(x) for x in s.ring.M.records]
chk("既存の記録が一つも変わらない", now[:len(snap)] == snap)
chk("後続報告は追記として入った", len(now) > len(snap))
h = [x for x in s.ring.M.records if x.payload.name == "判断(保留)"][0]
chk("○判断(保留) はそのまま残る", h.payload.val == "保留")
chk("保留の対象断面が後続報告で動いていない",
    h.payload.entity_tau is not None and h.payload.entity_tau.index < s.ring.tau)

print("\n■ M2 事後検証は新しい記録であって訂正ではない")
s2 = DF.Scene()
I2 = s2.request(); s2.hoyuu()
before_n = len(s2.ring.M.records)
v = s2.jigo_kenshou(I2, "通過", joutai="確立")
chk("●事後検証 が立つ", v is not None and "事後検証" in v.payload.name, f"{v!r}")
chk("旧記録は一件も消えていない", len(s2.ring.M.records) > before_n)
chk("○判断(保留) に『誤り』の印が付いていない",
    not any("誤り" in str(x.payload.val) for x in s2.ring.M.records))
chk("事後検証は ○判断 と ○環境判定 の残響から立つ",
    v.payload.val.get("もと") == ["判断(保留)", "環境判定"], f"{v.payload.val}")
chk("事後検証の対象断面は主体の系列", v.payload.entity_tau.series_ref == "subject:B")

print("\n■ M3 後から判明した対象断面で旧payloadを更新しない")
s3 = DF.Scene()
rec0 = s3.ring.kiroku_unknown_tau("機械停止", source_ref="目視", evidence_ref="e1")
snap0 = repr(rec0)
rec1 = s3.ring.revise_entity_tau(rec0, RE.Tau(f"entity:{rec0.payload.entity_id}", 10))
chk("旧Recordがそのまま残る", repr(s3.ring.M.records[0]) == snap0)
chk("判明分は別の記録", rec1.record_id != rec0.record_id)
chk("同一対象である", rec1.payload.entity_id == rec0.payload.entity_id)
chk("旧記録の断面は《◫》のまま", s3.ring.M.records[0].payload.entity_tau is None)

print("\n■ M4 跨主体の断面は、対応が宣言されるまで◫")
A, B = DF.Scene("A"), DF.Scene("B")
chk("宣言前は◫",
    RE.match_section(A.ring.section(5), B.ring.section(5)) is RE.Match.KUI)
chk("taiou が空でも◫",
    RE.match_section(A.ring.section(5), B.ring.section(5),
                     taiou=A.ring.taiou_map()) is RE.Match.KUI)
A.declare_taiou(B.ring.subject_ref, my_index=5, their_index=3, anchor="停電イベント")
chk("宣言した点は一致",
    RE.match_section(A.ring.section(5), B.ring.section(3),
                     taiou=A.ring.taiou_map()) is RE.Match.ICCHI,
    f"{RE.match_section(A.ring.section(5), B.ring.section(3), taiou=A.ring.taiou_map())}")
chk("宣言そのものが記録に残る",
    any("対応(" in n for n in names(A.ring)), f"{names(A.ring)}")

print("\n■ M5 一点の対応から、他の点の対応を導かない")
tm = A.ring.taiou_map()
chk("別の点は◫(オフセットに一般化しない)",
    RE.match_section(A.ring.section(6), B.ring.section(4), taiou=tm) is RE.Match.KUI,
    f"τ6↔τ4 が {RE.match_section(A.ring.section(6), B.ring.section(4), taiou=tm).value} "
    f"になっている: 一点の対応を系列全体へ広げている")
chk("宣言した点とずれた組も◫(不一致と確定しない)",
    RE.match_section(A.ring.section(5), B.ring.section(4), taiou=tm) is RE.Match.KUI,
    f"τ5↔τ4 が {RE.match_section(A.ring.section(5), B.ring.section(4), taiou=tm).value} "
    f"になっている: 対応が無い組を不一致と断定している")
A.declare_taiou(B.ring.subject_ref, my_index=6, their_index=4, anchor="復電イベント")
chk("二点目を宣言すれば、その点も一致",
    RE.match_section(A.ring.section(6), B.ring.section(4),
                     taiou=A.ring.taiou_map()) is RE.Match.ICCHI)
chk("三点目は依然として◫",
    RE.match_section(A.ring.section(7), B.ring.section(5),
                     taiou=A.ring.taiou_map()) is RE.Match.KUI)

print("\n■ M6 対応は主体の判断であって事実ではない")
B.declare_taiou(A.ring.subject_ref, my_index=3, their_index=7, anchor="停電イベント")
chk("Aの対応とBの対応が食い違いうる",
    RE.match_section(A.ring.section(5), B.ring.section(3),
                     taiou=A.ring.taiou_map()) is RE.Match.ICCHI
    and RE.match_section(B.ring.section(3), A.ring.section(5),
                         taiou=B.ring.taiou_map()) is RE.Match.KUI,
    "両者の読みが一致することを前提にしている")
chk("対応は宣言した主体の記録として残る",
    all(x.subject_ref == "A" for x in A.ring.M.records if "対応(" in x.payload.name))
chk("対応の根拠(anchor)が記録に残る",
    any("停電イベント" in str(x.payload.val) for x in A.ring.M.records))
chk("同じ点の対応を別の値で宣言し直せない",
    DF.rejects(lambda: A.declare_taiou(B.ring.subject_ref, 5, 99, "別の読み")))

print("\n■ M7 事後検証は『当時の判断が誤りだった』を意味しない")
s7 = DF.Scene()
I7 = s7.request(); s7.hoyuu()
v7 = s7.jigo_kenshou(I7, "通過", joutai="切断")          # 保留していたが、実は切れていた
chk("結果が逆でも ○判断(保留) は残る",
    any(x.payload.val == "保留" for x in s7.ring.M.records
        if x.payload.name == "判断(保留)"))
chk("事後検証に『誤り』の判定が入っていない",
    "誤" not in str(v7.payload.val), f"{v7.payload.val}")
chk("当時の◫は◫だったまま",
    s7.ring.M.records[1].payload.name.startswith("指示(")
    and all(x.payload.entity_tau is None for x in s7.ring.M.records
            if x.payload.name.startswith("環境判定(")))
chk("検証できたのは『いま分かったこと』であって当時の可知性ではない",
    v7.payload.val.get("当時の可知性") is None, f"{v7.payload.val}")

print("\n■ M8 五履歴に事後検証が別に立つ")
s8 = DF.Scene()
I8 = s8.request(); s8.hoyuu()
s8.jigo_kenshou(I8, "通過", joutai="確立")
kinds = {n.split("(")[0] for n in names(s8.ring)}
for k in ("判断", "指示", "受領", "適合検査", "解釈", "環境判定", "観測", "事後検証"):
    chk(f"○{k} が独立して残る", k in kinds, f"{sorted(kinds)}")
# 状態の報告は ○観測 であって ○行動 ではない。
# ○行動 は、行動結果の報告が届いたときだけ立つ。
chk("状態観測から ○行動 を立てない", "行動" not in kinds, f"{sorted(kinds)}")
import access_flow_01f as FF
s8b = DF.Scene()
I8b = s8b.request()
s8b.late_arrival(I8b, "通過", kind=RE.ReportKind.KANKYO)
out8b = s8b.ring.juryo_report(
    FF.report("観測機構", "B", s8b.ring._I(I8b), RE.ReportKind.KOUDOU, "到達"))
chk("行動結果の報告が届けば ○行動 が立つ", out8b.get("行動") is not None,
    f"{sorted(out8b)}")
chk("そのときも ○観測 とは別の記録",
    out8b["行動"].payload.name.startswith("行動("))
ids = [x.record_id for x in s8.ring.M.records]
chk("すべて別の記録事象", len(set(ids)) == len(ids))

print("\n■ 変異試験 ── ガードを外したら試験が落ちるか")
for label, held in DF.mutation_tests():
    chk(f"ガードを外すと落ちる: {label}", held is True,
        "ガードを外しても試験が通った——その試験は何も検査していない")

print(f"\n合計: OK {ok} / NG {ng}")
sys.exit(1 if ng else 0)
