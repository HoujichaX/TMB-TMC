"""試作プログラム01-B の統合適合試験 ── 委託と結果の分離。

  K1 委託しただけでは結果は《◫》
  K2 環境判定の通過 ↛ 観測結果の到達
  K3 無応答は《◫》のまま(「無い」にならない)
  K4 接続層の失敗は機構エラーであって主体の拒否ではない
  K5 観測結果の到達は過去の判断を書き換えない
  K6 観測した現在は、後の現在ではない
  K7 期限判定は τ_B に依存し、仕様の保証範囲外
  K8 五履歴を圧縮しない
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
import access_flow_01b as BF

ok = ng = 0
def chk(label, cond, detail=""):
    global ok, ng
    if cond: ok += 1; print(f"  OK  {label}")
    else:    ng += 1; print(f"  NG  {label}" + (f"\n        {detail}" if detail else ""))

def names(ring):
    return [r.payload.name for r in ring.M.records]

print("■ K1 委託しただけでは結果は《◫》")
s = BF.Scene(kikou="応答")
I = s.request()
chk("●委託が立つ", I.phase is RE.Phase.YUSU and I.name.startswith("委託("))
chk("環境判定は《◫》", s.ring.outcome(I) is None, f"{s.ring.outcome(I)!r}")
chk("観測結果は《◫》", s.ring.koudou_kekka(I) is None)
chk("現在状態はまだ取れていない", s.genzai() is None)
chk("Mに○指示は在るが○観測結果は無い",
    any(n.startswith("指示(") for n in names(s.ring))
    and not any(n.startswith("行動(") for n in names(s.ring)))

print("\n■ K2 環境判定の通過 ↛ 観測結果の到達")
s = BF.Scene(kikou="応答")
I = s.request()
s.admit(I, "通過")
chk("通過しても観測結果は《◫》のまま", s.ring.koudou_kekka(I) is None,
    f"{s.ring.koudou_kekka(I)!r}: 受理が到達にされている")
chk("現在状態もまだ《◫》", s.genzai() is None)
rec = s.deliver(I)
chk("報告が届いて初めて結果が入る", s.ring.koudou_kekka(I) is not None)
chk("○環境判定 と ○行動 が別の記録",
    sum(1 for n in names(s.ring) if n.startswith("環境判定(")) == 1
    and sum(1 for n in names(s.ring) if n.startswith("行動(")) == 1)

print("\n■ K3 無応答は《◫》のまま")
s = BF.Scene(kikou="沈黙")
I = s.request()
s.wait(3)                                   # 三断面またぐ
chk("環境判定は《◫》のまま", s.ring.outcome(I) is None)
chk("観測結果は《◫》のまま", s.ring.koudou_kekka(I) is None)
chk("『接続していない』という記録は立っていない",
    not any("接続" in n and ("無" in n or "切断" in n) for n in names(s.ring)),
    f"{names(s.ring)}")
a = s.handan_michaku()
chk("未着に対する判断が a の中から選ばれる",
    a in {"待機", "保留", "別経路", "判定なしで実行", "人間へ返却"}, f"a={a!r}")
chk("○判断 は記録されるが、○環境判定 は増えない",
    any(n.startswith("判断(") for n in names(s.ring))
    and not any(n.startswith("環境判定(") for n in names(s.ring)))

print("\n■ K4 接続層の失敗は機構エラー")
s = BF.Scene(kikou="故障")
I = s.request()
r = s.admit(I, None)                        # 接続層が落ちる
chk("r='機構エラー' として記録される", s.ring.outcome(I) == "機構エラー",
    f"{s.ring.outcome(I)!r}")
chk("○環境拒否 であって ○主体拒否 ではない",
    not any("主体拒否" in n for n in names(s.ring)))
chk("由来が external である(主体の判断ではない)",
    [x for x in s.ring.M.records if x.payload.name.startswith("環境判定(")][0]
        .source_ref.startswith("external:"))
chk("機構エラーでも観測結果は《◫》", s.ring.koudou_kekka(I) is None)

print("\n■ K5 観測結果の到達は過去の判断を書き換えない")
s = BF.Scene(kikou="応答")
I = s.request()
snap = [repr(x) for x in s.ring.M.records]
s.admit(I, "通過"); s.deliver(I)
now = [repr(x) for x in s.ring.M.records]
chk("既存の記録が一つも変わらない", now[:len(snap)] == snap)
chk("結果は追記として入った", len(now) > len(snap))
h = [x for x in s.ring.M.records if x.payload.name.startswith("判断(")]
chk("○判断 の内容が結果で上書きされていない",
    all("現在の接続" not in str(x.payload.val) or x.payload.val.get("現在の接続") is None
        for x in h if isinstance(x.payload.val, dict)))

print("\n■ K6 観測した現在は、後の現在ではない")
s = BF.Scene(kikou="応答")
I = s.request(); s.admit(I, "通過"); rec = s.deliver(I)
kansoku_tau = rec.observed_tau
chk("観測結果は得られている", s.genzai() is not None)
s.wait(2)
chk("後の断面では、現在状態はまた《◫》",
    s.genzai_at(s.ring.section()) is None,
    "一度観測した値が、後の断面でもそのまま現在として通っている")
chk("観測した断面と、いまの断面は別",
    RE.match_section(kansoku_tau, s.ring.section()) is RE.Match.FUICCHI,
    f"{RE.match_section(kansoku_tau, s.ring.section())}")
chk("報告の対象断面は《◫》(外部がいつ観測したかは分からない)",
    rec.payload.entity_tau is None)

print("\n■ K7 期限判定は τ_B に依存する")
s = BF.Scene(kikou="沈黙", tau_B_kigen=1000.0)   # 期限は外部時計の1000
I = s.request()
chk("内部のτでは期限を判定できない", s.kigen(I, tau_B=None) is None,
    "外部時計なしで期限を判定している")
chk("期限内のτ_Bでは期限切れにならない", s.kigen(I, tau_B=500.0) is None)
chk("τ_B が与えられれば判定できる", s.kigen(I, tau_B=2000.0) == "期限切れ")
chk("τ_B の信頼は保証範囲外として記録に残る",
    any(x.route_ref == "tau_B" for x in s.ring.M.records
        if x.payload.name.startswith("環境判定(")),
    f"{[(x.payload.name, x.route_ref) for x in s.ring.M.records]}")
chk("期限切れも環境判定の一値であって、主体の断念ではない",
    s.ring.outcome(I) == "期限切れ")

print("\n■ K8 五履歴を圧縮しない")
s = BF.Scene(kikou="応答")
I = s.request(); s.admit(I, "通過"); s.deliver(I)
kinds = {n.split("(")[0] for n in names(s.ring)}
for k in ("判断", "指示", "環境判定", "行動", "解釈"):
    chk(f"○{k} が独立して残る", k in kinds, f"{sorted(kinds)}")
ids = [x.record_id for x in s.ring.M.records]
chk("すべて別の記録事象", len(set(ids)) == len(ids))

print("\n■ 変異試験 ── ガードを外したら試験が落ちるか")
for label, held in BF.mutation_tests():
    chk(f"ガードを外すと落ちる: {label}", held is True,
        "ガードを外しても試験が通った——その試験は何も検査していない")

print(f"\n合計: OK {ok} / NG {ng}")
sys.exit(1 if ng else 0)
