"""試作プログラム01-A の統合適合試験。

  J1 読み出しによって元の状態・履歴を変更しない
  J2 読み出しによって独立した観測根拠を増やさない
  J3 t とτを相互に代用しない
  J4 接続層が対象の実存や意味を捏造しない
  J5 過去のアクセスから現在の接続を導かない
  J6 後継主体が旧主体の効力を自動継承しない
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os, json, copy
_HERE = os.path.dirname(os.path.abspath(__file__))
for p in (_HERE, os.path.join(_HERE, "..", "tm_state"), os.path.join(_HERE, "..", "sousetsu")):
    sys.path.insert(0, p)

import tm_state as TS
import ring_engine as RE
from bridge import Bridge, BridgeFailure
import access_flow_01a as AF

ok = ng = 0
def chk(label, cond, detail=""):
    global ok, ng
    if cond: ok += 1; print(f"  OK  {label}")
    else:    ng += 1; print(f"  NG  {label}" + (f"\n        {detail}" if detail else ""))

print("■ J1 読み出しによって元の状態・履歴を変更しない")
st = AF.build_jotai()
before = json.dumps(st.to_dict(), sort_keys=True, default=str)
br = Bridge(st, for_subject="B")
got, scope = br.fetch_where("全部", lambda n, e: True)
_ = br.fetch("アクセス(a1,A,閲覧)")
_ = br.fetch("アクセス(a1,A,閲覧)")
after = json.dumps(st.to_dict(), sort_keys=True, default=str)
chk("保存データが読み出しで変わらない", before == after)
chk("履歴の件数が増えていない",
    all(len(e.history) == 2 for n, e in st._entities.items()),
    f"{[(n, len(e.history)) for n, e in st._entities.items()]}")

print("\n■ J2 読み出しによって独立した観測根拠を増やさない")
ring = RE.Ring("B")
root = "tmstate:Bの保存データ"
ring.declare_root(root)
tgt = [f for f in got if f.name.startswith("アクセス(a")]
for f in tgt:
    br.hand_to(ring, f, evidence_ref=root)
n1, k1 = ring.konkyo_su(tgt[0].name)
for f in tgt:                                   # もう一周読み直す
    br.hand_to(ring, f, evidence_ref=root)
n2, k2 = ring.konkyo_su(tgt[0].name)
chk("二周読んでも独立根拠数が増えない", (n1, k1) == (n2, k2) == (1, True),
    f"{n1},{k1} → {n2},{k2}")
chk("記録事象数のほうは増える",
    ring.M.kiroku_su(tgt[0].name) == 2, f"{ring.M.kiroku_su(tgt[0].name)}")
chk("二経路から取っても根拠は1",
    (lambda: (br.hand_to(ring, tgt[0], evidence_ref=root, route_ref="別経路"),
              ring.konkyo_su(tgt[0].name))[1])() == (1, True))

print("\n■ J3 t とτを相互に代用しない")
ring2 = RE.Ring("B")
ring2.declare_root(root)
rec = br.hand_to(ring2, tgt[0], evidence_ref=root)
chk("対象断面は《◫》(物理時刻で埋めない)", rec.payload.entity_tau is None,
    f"entity_tau={rec.payload.entity_tau!r}")
chk("物理時刻は t_received に別に入る", rec.t_received is not None)
chk("記録断面は主体の系列に属する", rec.recorded_tau.series_ref == "subject:B")
chk("t とτの対応は列として持つ(変換関数ではない)",
    isinstance(br.taiou(ring2), list) and len(br.taiou(ring2)) == 1,
    f"{br.taiou(ring2)}")
try:
    RE.match_section(rec.recorded_tau, RE.Tau("entity:x", rec.recorded_tau.index))
    chk("系列違いの照合は◫",
        RE.match_section(rec.recorded_tau,
                         RE.Tau("entity:x", rec.recorded_tau.index)) is RE.Match.KUI)
except Exception as e:
    chk("系列違いの照合は◫", False, f"{type(e).__name__}: {e}")

print("\n■ J4 接続層が対象の実存や意味を捏造しない")
st2 = AF.build_jotai()
br2 = Bridge(st2, for_subject="B")
n_before = len(st2._entities)
f = br2.fetch("存在しない名前")
chk("持っていない名前を読んでも実体が立たない", len(st2._entities) == n_before,
    f"{n_before} → {len(st2._entities)}: 読み出しで◫実体が生えている")
chk("未取得は《◫未取得》として返る", f.present is False and f.phase is None, f"{f!r}")
ring3 = RE.Ring("B")
try:
    br2.hand_to(ring3, f)
    chk("未取得を③記録しようとすると拒否される", False, "記録されてしまった")
except BridgeFailure as e:
    chk("未取得を③記録しようとすると拒否される", True)
chk("拒否されたので M は空のまま", len(ring3.M.records) == 0)
chk("接続層は意味を付けない",
    all(not hasattr(x, "meaning") for x in [f]) and f.value is None)

print("\n■ J5 過去のアクセスから現在の接続を導かない")
ring4, br4, st4 = AF.run(verbose=False)
genzai = br4.fetch("接続状態(A)")
chk("現在の接続は《◫未取得》", genzai.present is False)
h = [r for r in ring4.M.records if r.payload.name.startswith("判断(")][-1]
chk("判断に『現在の接続は◫』が入っている", h.payload.val["現在の接続"] is None,
    f"{h.payload.val}")
chk("過去の集計は3件のまま(現在へ流用していない)", h.payload.val["集計"] == 3)
chk("《◫》の断面は進まない",
    all(r.payload.entity_tau is None
        for r in ring4.M.records if r.payload.name.startswith("アクセス(")))

print("\n■ J6 後継主体が旧主体の効力を自動継承しない")
ring5, br5, st5 = AF.run(verbose=False)
ring5.declare_root("追加の根拠")
P = ring5.enzan(["読む", "待つ"])
I = ring5.itaku(ring5.handan(P))
d = json.loads(json.dumps(ring5.to_dict()))
d["subject_ref"] = "B'"                      # 後継主体として読み直す
succ = RE.Ring.from_dict(d)
chk("記録は継承される", len(succ.M.records) == len(ring5.M.records))
chk("記録は旧主体のものとして残る",
    all(r.subject_ref == "B" for r in succ.M.records),
    f"{ {r.subject_ref for r in succ.M.records} }")
chk("独立根拠の宣言は継承されない", succ.yurai == {},
    f"yurai={succ.yurai}: ψの宣言が自動で引き継がれている")
chk("外在要求(委託)は継承されない", succ.gaizai == {},
    f"gaizai={succ.gaizai}: 効力が自動で引き継がれている")
chk("後継主体の断面は別系列",
    succ.section().series_ref == "subject:B'" != ring5.section().series_ref)
chk("旧主体と後継主体の同じτを同一断面としない",
    RE.match_section(ring5.section(3), succ.section(3)) is RE.Match.KUI)
old_n, old_k = ring5.konkyo_su("アクセス(a1,A,閲覧)")
new_n, new_k = succ.konkyo_su("アクセス(a1,A,閲覧)")
chk("継承後は根拠数が未確定に戻る", new_k is False and old_k is True,
    f"旧({old_n},{old_k}) → 新({new_n},{new_k})")

print("\n■ 変異試験 ── ガードを外したら試験が落ちるか")
for label, held in AF.mutation_tests():
    chk(f"ガードを外すと落ちる: {label}", held is True,
        "ガードを外しても試験が通った——その試験は何も検査していない")

print(f"\n合計: OK {ok} / NG {ng}")
sys.exit(1 if ng else 0)
