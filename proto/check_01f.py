"""試作プログラム01-F の統合適合試験 ── 報告の受け取りと作用契約。

試験そのものに三つの条件を持たせる。

    前提確認  検査対象が実際に存在する
    正常系    正当な作用が通る
    異常系    禁止された作用が拒否される

280項目が通ったことと、280項目が意図した性質を検査していることは別である——
ここにも「通過 ↛ 成立」が効く。重要な不変量については、意図的にガードを外したとき
試験が失敗することも確認する(変異試験)。

  P1 すべての報告の入口は ○受領
  P2 報告種別で分岐する(内容から推定しない)
  P3 報告種別そのものを無条件には信用しない
  P4 種別不明は《◫報告種別》
  P5 成立条件を満たさない報告から ○環境判定 を生成しない
  P6 再起動をまたいだ事後検証は、当事者としてではなく観測者として
  P7 《◫同一断面》は ≟ による拮抗の確定ではない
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
import access_flow_01f as FF

ok = ng = 0
def chk(label, cond, detail=""):
    global ok, ng
    if cond: ok += 1; print(f"  OK  {label}")
    else:    ng += 1; print(f"  NG  {label}" + (f"\n        {detail}" if detail else ""))

def require(label, cond, detail=""):
    """前提確認。これが落ちたら、以降の試験は何も検査していない。"""
    global ok, ng
    if cond: ok += 1; print(f"  前提 {label}")
    else:    ng += 1; print(f"  NG  前提が成り立たない: {label}" + (f"\n        {detail}" if detail else ""))
    return cond

def names(r): return [x.payload.name for x in r.M.records]

print("■ 前提確認 ── 検査対象が実際に存在する")
require("ReportKind が在る", hasattr(RE, "ReportKind"))
require("ExternalReport が在る", hasattr(RE, "ExternalReport"))
require("Ring.juryo_report が在る", hasattr(RE.Ring, "juryo_report"))
require("七値の定義が参照できる", hasattr(RE, "KANKYO_R"),
        "環境判定の七値がどこにも定義されていない")
require("ReportKind に六種別が在る",
        {k.name for k in RE.ReportKind} >= {"KANKYO", "KOUDOU", "JOUTAI", "KIROKU", "KEISOKU"},
        f"{[k.name for k in RE.ReportKind]}")

print("\n■ P1 すべての報告の入口は ○受領")
s = FF.Scene()
I = s.request()
rep = FF.report(issuer="観測機構", recipient="B", request_ref=s.ring._I(I),
                kind=RE.ReportKind.KANKYO, payload="通過")
out = s.ring.juryo_report(rep)
require("juryo_report が Record の束を返す", isinstance(out, dict) and "受領" in out,
        f"{out!r}")
chk("○受領 が必ず立つ", out["受領"] is not None)
chk("○受領 の由来は発行側", out["受領"].source_ref == "external:観測機構",
    f"{out['受領'].source_ref}")
chk("○受領 の対象断面は《◫》(いつ発行されたかは分からない)",
    out["受領"].payload.entity_tau is None)
chk("○解釈 が続く", out.get("解釈") is not None, f"{sorted(out)}")
chk("受領と解釈は別の記録", out["受領"].record_id != out["解釈"].record_id)

print("\n■ P2 報告種別で分岐する(内容から推定しない)")
s2 = FF.Scene()
I2 = s2.request()
# 内容は七値の『通過』だが、種別は状態観測だと言っている
rep2 = FF.report("観測機構", "B", s2.ring._I(I2), RE.ReportKind.JOUTAI, "通過")
out2 = s2.ring.juryo_report(rep2)
chk("内容が七値でも、種別が状態観測なら環境判定を生成しない",
    out2.get("環境判定") is None, f"{sorted(out2)}")
chk("環境判定は《◫》のまま", s2.ring.outcome(I2) is None, f"{s2.ring.outcome(I2)!r}")
chk("状態観測として記録される", any("観測(" in n for n in names(s2.ring)), f"{names(s2.ring)}")
# 逆: 種別は環境判定だが内容が七値でない
s2b = FF.Scene()
I2b = s2b.request()
rep2b = FF.report("観測機構", "B", s2b.ring._I(I2b), RE.ReportKind.KANKYO, "確立")
out2b = s2b.ring.juryo_report(rep2b)
chk("種別が環境判定でも、内容が七値でなければ生成しない",
    out2b.get("環境判定") is None, f"{sorted(out2b)}")
chk("不適合が記録に残る", any("適合検査(" in n for n in names(s2b.ring)),
    f"{names(s2b.ring)}")
chk("不適合でも受領と解釈は残る",
    out2b["受領"] is not None and out2b.get("解釈") is not None)

print("\n■ P3 報告種別そのものを無条件には信用しない")
s3 = FF.Scene()
I3 = s3.request()
rep3 = FF.report("観測機構", "B", s3.ring._I(I3), RE.ReportKind.KANKYO, "通過")
out3 = s3.ring.juryo_report(rep3)
require("適合検査が走っている", out3.get("適合検査") is not None, f"{sorted(out3)}")
chk("適合した場合も検査の記録が残る",
    out3["適合検査"].payload.val.get("適合") is True, f"{out3['適合検査'].payload.val}")
chk("検査の由来は主体(発行側ではない)",
    out3["適合検査"].source_ref == "subject:B", f"{out3['適合検査'].source_ref}")
chk("適合して初めて ○環境判定 が立つ", out3.get("環境判定") is not None)
chk("環境判定の対象断面は《◫》", out3["環境判定"].payload.entity_tau is None)

print("\n■ P4 種別不明は《◫報告種別》")
s4 = FF.Scene()
rep4 = FF.report("観測機構", "B", None, None, {"なにか": 1})
out4 = s4.ring.juryo_report(rep4)
chk("○受領 は立つ", out4["受領"] is not None)
chk("種別が《◫》として記録される",
    out4["受領"].payload.val.get("報告種別") == "《◫報告種別》",
    f"{out4['受領'].payload.val}")
chk("受領・適合検査・解釈だけで止まる",
    set(out4) == {"受領", "適合検査", "解釈"}, f"{sorted(out4)}")
chk("適合検査は走り、不適合として残る",
    out4["適合検査"].payload.val["適合"] is False
    and "《◫報告種別》" in out4["適合検査"].payload.val["理由"],
    f"{out4['適合検査'].payload.val}")
chk("《◫》を既定の種別で埋めない",
    not any(("環境判定(" in n or "行動(" in n) for n in names(s4.ring)), f"{names(s4.ring)}")

print("\n■ P5 成立条件を満たさない報告から ○環境判定 を生成しない")
s5 = FF.Scene()
# 自分が持っていない委託についての環境判定
rep5 = FF.report("観測機構", "B", "X/I9:知らない要求", RE.ReportKind.KANKYO, "通過")
out5 = s5.ring.juryo_report(rep5)
chk("持っていない委託への環境判定を生成しない", out5.get("環境判定") is None,
    f"{sorted(out5)}")
chk("受領はする(届いたことは事実)", out5["受領"] is not None)
chk("成立条件を満たさない理由が記録に残る",
    out5.get("適合検査") is not None
    and out5["適合検査"].payload.val.get("適合") is False,
    f"{out5.get('適合検査') and out5['適合検査'].payload.val}")
chk("request_ref が無い環境判定も拒否",
    FF.Scene().ring.juryo_report(
        FF.report("観測機構", "B", None, RE.ReportKind.KANKYO, "通過")
    ).get("環境判定") is None)

print("\n■ P6 再起動をまたいだ事後検証")
prev = FF.Scene()
Ip = prev.request()
prev.hoyuu()
old_I = prev.ring._I(Ip)
succ = FF.restart(prev, "B'")
require("後継主体が立っている", succ.ring.subject_ref == "B'")
require("旧委託の効力は無い", old_I not in succ.ring.gaizai, f"{list(succ.ring.gaizai)}")
require("旧委託の記録は読める",
        any(old_I in n for n in names(succ.ring)), f"{names(succ.ring)}")
rep6 = FF.report("観測機構", "B", old_I, RE.ReportKind.KANKYO, "通過")
out6 = succ.ring.juryo_report(rep6)
chk("旧主体宛の報告でも ○受領 は立つ", out6["受領"] is not None,
    "届いたことまで無かったことにしている")
chk("当事者としての ○環境判定 は立たない", out6.get("環境判定") is None,
    f"{sorted(out6)}: 持っていない委託の結果を書き込んでいる")
chk("宛先が自分でないことが記録に残る",
    out6.get("適合検査") is not None
    and "宛先" in str(out6["適合検査"].payload.val), f"{out6.get('適合検査')}")
v6 = succ.jigo_kenshou_kansoku(old_I, out6)
chk("観測者としての事後検証は立つ", v6 is not None and "事後検証" in v6.payload.name,
    f"{v6!r}")
chk("事後検証の対象が『Bの判断』であることが記録される",
    v6.payload.val.get("対象") == f"判断_B", f"{v6.payload.val}")
chk("事後検証はB′の記録", v6.subject_ref == "B'")
chk("Bの判断は書き換わっていない",
    all(x.subject_ref == "B" for x in succ.ring.M.records
        if x.payload.name == "判断(保留)"))
chk("当時の可知性は《◫》のまま", v6.payload.val.get("当時の可知性") is None)

print("\n■ P7 《◫同一断面》は ≟ による拮抗の確定ではない")
import access_flow_01e as EF
s7 = EF.Scene()
s7.receive("接続状態(A)", "主体C", "確立", 0.8, evidence="c1",
           claimed_tau=RE.Tau("subject:C", 4))
s7.receive("接続状態(A)", "主体D", "切断", 0.8, evidence="d1",
           claimed_tau=RE.Tau("subject:D", 4))
s7.ring.declare_root("c1"); s7.ring.declare_root("d1")
v7 = s7.gouryuu("接続状態(A)")
require("同一断面かが◫", v7.payload.val["同一断面か"] == "◫", f"{v7.payload.val}")
chk("拮抗が『確定した』とは記録されない",
    v7.payload.val["状態"] != "≟確定", f"{v7.payload.val['状態']}")
chk("状態が《◫拮抗未確定》である",
    v7.payload.val["状態"] == "《◫拮抗未確定》",
    f"{v7.payload.val['状態']}: 同一断面が◫なのに拮抗を確定させている")
chk("決着はしていない", v7.payload.val["決着"] is None)
s7.ring.declare_taiou("C", my_index=1, their_index=4, anchor="停電")
s7.ring.declare_taiou("D", my_index=1, their_index=4, anchor="停電")
v7b = s7.gouryuu("接続状態(A)")
chk("両方の対応を宣言すれば同一断面が一致になる",
    v7b.payload.val["同一断面か"] == "一致", f"{v7b.payload.val['同一断面か']}")
chk("そのとき初めて拮抗が確定する", v7b.payload.val["状態"] == "≟",
    f"{v7b.payload.val['状態']}")

print("\n■ 変異試験 ── ガードを外したら試験が落ちるか")
for label, result in FF.mutation_tests():
    chk(f"ガードを外すと落ちる: {label}", result is True,
        "ガードを外しても試験が通った——その試験は何も検査していない")

print(f"\n合計: OK {ok} / NG {ng}")
sys.exit(1 if ng else 0)
