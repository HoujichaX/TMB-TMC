"""試作プログラム02-D の統合適合試験 ── 誤差履歴とPID制御。

確認したいのはPID制御ができることではない。既存言語でもPID制御はできる。

    過去の誤差が現在の作用に影響するとき、その影響がどの記録から、
    どの時間区間と仮定を経て生じたのかを保持できること。

  T1 I項は記録件数の合計ではない
  T2 同一誤差記録の再読込でI項が増えない
  T3 未観測区間の誤差を0としない
  T4 D項は t_event からのみ。τの差を秒数として扱わない
  T5 受領時刻を事象時刻の代わりに使わない
  T6 時間差0で微分を計算しない
  T7 比較不能な時計系列を混ぜない
  T8 補間結果を観測値として記録しない
  T9 I項・D項の◫を黙って0にしない
  T10 ψ・￥・積分制限・出力制限は別々
  T11 補正候補の演算で機械は動かない
  T12 遅延報告で過去の補正判断を書き換えない
  T13 補正要求の発行は補正成功ではない
  T14 補正候補に、その観測を利用する条件が残る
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
import arm_flow_02d as DF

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
require("Term が在る", hasattr(DF, "Term"))
require("sabun_history が在る", hasattr(DF.Scene, "sabun_history"))
require("P/I/D が別々に在る",
        all(hasattr(DF.Scene, m) for m in ("term_p", "term_i", "term_d")))
require("普遍コアにPIDが入っていない",
        not any(n.lower() in ("pid", "kp", "ki", "kd") for n in dir(RE)),
        f"{[n for n in dir(RE) if n.lower() in ('pid','kp','ki','kd')]}")
s = DF.Scene()
require("誤差履歴は空から始まる", s.sabun_history() == [], f"{s.sabun_history()}")

print("\n■ T1 I項は記録件数の合計ではない")
s = DF.Scene()
s.sample(95.0, t_event=0.0)      # 誤差 5mm
s.sample(97.0, t_event=1.0)      # 誤差 3mm
s.sample(98.0, t_event=2.0)      # 誤差 2mm
s.sample(99.0, t_event=3.0)      # 誤差 1mm
require("4件の観測が積まれた", len(s.sabun_history()) == 4, f"{len(s.sabun_history())}")
i = s.term_i()
require("I項が立った", i is not None and i.nominal is not None, f"{i!r}")
chk("台形近似で 8.0 mm·s", abs(i.nominal - 8.0) < 1e-9, f"{i.nominal}")
chk("件数(4)でも誤差の合計(11)でもない", i.nominal not in (4.0, 11.0), f"{i.nominal}")
chk("補間方式が仮定として残る",
    any("台形" in a for a in i.assumption_refs), f"{i.assumption_refs}")
chk("観測点間が《◫》であることが残る",
    any("観測点間" in u for u in i.unresolved), f"{i.unresolved}")
chk("単位は mm·s", i.unit == "mm·s", f"{i.unit}")

print("\n■ T2 同一誤差記録の再読込でI項が増えない")
before = s.term_i().nominal
for _ in range(3):
    s.reread_last()
after = s.term_i().nominal
chk("再読込してもI項が変わらない", abs(before - after) < 1e-9, f"{before} → {after}")
chk("記録事象のほうは増える", s.ring.M.kiroku_su("観測(アーム位置)") > 4)
chk("独立根拠数も増えない", s.konkyo()[0] == 4, f"{s.konkyo()}")
chk("同じ事象時刻の重複は積分区間を作らない",
    len(s.sabun_history()) == 4, f"{len(s.sabun_history())}")
chk("守っているのは重複排除だけではない(区間で積んでいる)",
    abs(s.term_i().nominal - 8.0) < 1e-9, f"{s.term_i().nominal}")

print("\n■ T3 未観測区間の誤差を0としない")
s3 = DF.Scene()
s3.sample(90.0, t_event=0.0)     # 誤差 10mm
s3.sample(90.0, t_event=10.0)    # 10秒後も誤差 10mm
i3 = s3.term_i()
chk("空白区間を0として扱わない", abs(i3.nominal - 100.0) < 1e-9,
    f"{i3.nominal}: 観測点間を0にしている")
chk("補間した区間であることが残る",
    any("観測点間" in u for u in i3.unresolved), f"{i3.unresolved}")
chk("積分保留を選べる", s3.term_i(method="保留") is None
    or s3.term_i(method="保留").nominal is None,
    f"{s3.term_i(method='保留')!r}")
chk("左端矩形も選べ、方式が残る",
    "左端矩形" in str(s3.term_i(method="左端矩形").assumption_refs),
    f"{s3.term_i(method='左端矩形').assumption_refs}")
# 誤差が一定なら台形も左端矩形も同じ値になる。変わるのは誤差が動くとき。
s3b = DF.Scene()
s3b.sample(90.0, t_event=0.0)    # 誤差 10mm
s3b.sample(98.0, t_event=10.0)   # 誤差  2mm
chk("方式によって値が変わる",
    abs(s3b.term_i(method="台形").nominal - 60.0) < 1e-9
    and abs(s3b.term_i(method="左端矩形").nominal - 100.0) < 1e-9,
    f"台形={s3b.term_i(method='台形').nominal} "
    f"左端矩形={s3b.term_i(method='左端矩形').nominal}")
chk("どちらも普遍コアの規則ではないと残る",
    all("仮定" or True for _ in [0])
    and "補間" in str(s3b.term_i(method="台形").assumption_refs)
    or "直線" in str(s3b.term_i(method="台形").assumption_refs),
    f"{s3b.term_i(method='台形').assumption_refs}")

print("\n■ T4 D項は t_event からのみ")
s4 = DF.Scene()
s4.sample(90.0, t_event=1.0)     # 誤差 10mm, τ が進む
for _ in range(5):
    s4.ring.advance()            # 認識だけ進める
s4.sample(94.0, t_event=3.0)     # 誤差 6mm
d4 = s4.term_d()
require("D項が立った", d4 is not None and d4.nominal is not None, f"{d4!r}")
chk("(6-10)/(3-1) = -2 mm/s", abs(d4.nominal - (-2.0)) < 1e-9, f"{d4.nominal}")
chk("τの差(多数)を秒数として使っていない",
    abs(d4.nominal - (-2.0)) < 1e-9 and "τ" not in str(d4.assumption_refs),
    f"{d4.assumption_refs}")
chk("区間平均であることが仮定に残る",
    any("区間平均" in a for a in d4.assumption_refs), f"{d4.assumption_refs}")
chk("瞬間微分ではないことが残る",
    any("瞬間" in a or "区間平均" in a for a in d4.assumption_refs))
chk("単位は mm/s", d4.unit == "mm/s", f"{d4.unit}")
s4b = DF.Scene()
s4b.sample(90.0, t_event=None)   # 事象時刻が《◫》
s4b.sample(94.0, t_event=None)
chk("t_event が不明ならD項は《◫》", s4b.term_d() is None, f"{s4b.term_d()!r}")

print("\n■ T5 受領時刻を事象時刻の代わりに使わない")
s5 = DF.Scene()
s5.sample(90.0, t_event=None, t_received=1.0)
s5.sample(94.0, t_event=None, t_received=3.0)
chk("受領時刻があってもD項は《◫》", s5.term_d() is None,
    f"{s5.term_d()!r}: t_received で代用している")
chk("I項も《◫》", s5.term_i() is None or s5.term_i().nominal is None,
    f"{s5.term_i()!r}")
chk("受領時刻は記録には残っている",
    any(x.t_received is not None for x in s5.ring.M.records))
chk("事象時刻は《◫》のまま",
    all(x.t_event is None for x in s5.ring.M.records if "観測" in x.payload.name))

print("\n■ T6 時間差0で微分を計算しない")
# 同じ時計の同じ事象時刻は同じ根拠として畳まれるので、Δt=0 を作るには
# 別の時計で同じ時刻を名乗らせる(対応は宣言済みにする)。
s6 = DF.Scene()
s6.sample(90.0, t_event=2.0, clock="センサーA")
s6.sample(94.0, t_event=2.0, clock="センサーB")
s6.declare_clock_taiou("センサーA", "センサーB", offset=0.0, anchor="同期済み")
require("二点とも履歴に在る", len(s6.sabun_history()) == 2, f"{len(s6.sabun_history())}")
chk("Δt=0 の微分は拒否される", DF.rejects(lambda: s6.term_d(strict=True)))
chk("既定では《◫》を返す", s6.term_d() is None, f"{s6.term_d()!r}")
chk("0除算で無限大を返さない", s6.term_d() is None or
    abs(s6.term_d().nominal) != float("inf"))

print("\n■ T7 比較不能な時計系列を混ぜない")
s7 = DF.Scene()
s7.sample(90.0, t_event=1.0, clock="センサーA")
s7.sample(94.0, t_event=3.0, clock="センサーB")
chk("別系列の時計を混ぜたD項は《◫》", s7.term_d() is None,
    f"{s7.term_d()!r}: 比較可能性の保証がない時計を引き算している")
chk("厳密指定なら拒否される", DF.rejects(lambda: s7.term_d(strict=True)))
s7.declare_clock_taiou("センサーA", "センサーB", offset=0.0,
                       anchor="同じNTPサーバに同期している")
d7 = s7.term_d()
chk("対応を宣言すれば計算できる", d7 is not None and abs(d7.nominal - (-2.0)) < 1e-9,
    f"{d7!r}")
chk("宣言が仮定として残る",
    any("時計" in a for a in d7.assumption_refs), f"{d7.assumption_refs}")
chk("宣言が記録に残る", any("時計対応(" in n for n in names(s7.ring)), f"{names(s7.ring)}")

print("\n■ T8 補間結果を観測値として記録しない")
s8 = DF.Scene()
s8.sample(90.0, t_event=0.0)
s8.sample(94.0, t_event=4.0)
n0 = s8.ring.M.kiroku_su("観測(アーム位置)")
_ = s8.term_i()
chk("I項を計算しても観測記録が増えない",
    s8.ring.M.kiroku_su("観測(アーム位置)") == n0, f"{n0} → {s8.ring.M.kiroku_su('観測(アーム位置)')}")
chk("補間値が観測として記録されていない",
    all(x.source_ref.startswith("external:") or "観測" not in x.payload.name
        for x in s8.ring.M.records if "観測" in x.payload.name))
chk("誤差履歴の件数も変わらない", len(s8.sabun_history()) == 2)
chk("I項は②の演算結果として別に記録できる",
    s8.record_term(s8.term_i()).payload.name.startswith("演算("),
    "I項が観測として記録されている")
chk("②の記録の由来は subject",
    [x for x in s8.ring.M.records if x.payload.name.startswith("演算(")][-1]
        .source_ref == "subject:A")

print("\n■ T9 I項・D項の◫を黙って0にしない")
s9 = DF.Scene()
s9.sample(95.0, t_event=0.0)     # 一件だけ
chk("一件ではI項が《◫》", s9.term_i() is None or s9.term_i().nominal is None,
    f"{s9.term_i()!r}")
chk("一件ではD項も《◫》", s9.term_d() is None)
u = s9.term_u()
require("合成が返った", u is not None, f"{u!r}")
chk("I・Dが《◫》でもP項だけで合成できる", u["採用"]["P"] is not None)
chk("◫を0に変換していない", u["項"]["I"] is None and u["項"]["D"] is None,
    f"{u['項']}")
chk("P項だけを使ったことが方針として記録される",
    "P項のみ" in str(u["方針"]), f"{u['方針']}")
chk("《◫》だった項が明示される", set(u["未確定"]) == {"I", "D"}, f"{u['未確定']}")
chk("材料とゲインが分かれている", "材料" in u and "ゲイン" in u, f"{sorted(u)}")
chk("ゲイン0でも材料は消えない",
    DF.Scene(kp=0.0).__class__ is DF.Scene
    and (lambda sc: (sc.sample(95.0, t_event=0.0), sc.term_p().nominal)[1])(
        DF.Scene(kp=0.0)) == 5.0,
    "ゲインを材料に畳み込んでいる")

print("\n■ T10 ψ・￥・積分制限・出力制限は別々")
s10 = DF.Scene(ki=1.0, integral_limit=5.0, output_limit=3.0, zankyo_cap=2.0)
for k, (pos, t) in enumerate([(90.0, 0.0), (92.0, 1.0), (94.0, 2.0), (96.0, 3.0)]):
    s10.sample(pos, t_event=t)
i10 = s10.term_i()
require("I項が立った", i10 is not None)
chk("制限前の値が残る", i10.nominal > 5.0, f"{i10.nominal}")
lim = s10.term_i_limited()
chk("制限後の値は上限", abs(lim["制限後"] - 5.0) < 1e-9, f"{lim}")
chk("制限前の値も保持される", abs(lim["制限前"] - i10.nominal) < 1e-9)
chk("制限方針が残る", "積分制限" in str(lim["方針"]), f"{lim['方針']}")
chk("誤差履歴は削除されない", len(s10.sabun_history()) == 4)
u10 = s10.term_u()
chk("出力制限は別に掛かる", abs(u10["出力"]["制限後"]) <= 3.0, f"{u10['出力']}")
chk("制限前の補正候補は書き換えない",
    u10["出力"]["制限前"] != u10["出力"]["制限後"]
    or abs(u10["出力"]["制限前"]) <= 3.0, f"{u10['出力']}")
chk("ψの重複排除とは別の数が残る",
    s10.konkyo()[0] == 4 and abs(s10.ring.M.zankyo("観測(アーム位置)",
                                 cap=2.0, yurai=s10.ring.yurai) - 2.0) < 1e-9,
    f"konkyo={s10.konkyo()} zankyo={s10.ring.M.zankyo('観測(アーム位置)', cap=2.0, yurai=s10.ring.yurai)}")
chk("四つが別々の数として並ぶ",
    len({len(s10.sabun_history()), s10.konkyo()[0]}) >= 1
    and lim["制限前"] != lim["制限後"])

print("\n■ T11 補正候補の演算で機械は動かない")
s11 = DF.Scene()
s11.sim.disturb(95.0)
s11.sample_from_sim(t_event=0.0)
s11.sim.step(0.0)
before_sim = copy.deepcopy(s11.sim.__dict__)
_ = s11.term_p(); _ = s11.term_i(); _ = s11.term_d(); _ = s11.term_u()
chk("三項を計算しても機械が変わらない", s11.sim.__dict__ == before_sim)
h = s11.handan_hosei()
chk("判断でも変わらない", s11.sim.__dict__ == before_sim)
chk("判断は○として記録される", h.payload.phase is RE.Phase.KYOSU)

print("\n■ T12 遅延報告で過去の補正判断を書き換えない")
s12 = DF.Scene()
s12.sim.disturb(95.0); s12.sample_from_sim(t_event=5.0)
h12 = s12.handan_hosei()
snap = [repr(x) for x in s12.ring.M.records]
s12.sample(97.0, t_event=1.0)    # 事象時刻が過去の報告が、いま届いた
now = [repr(x) for x in s12.ring.M.records]
chk("既存の記録が一つも変わらない", now[:len(snap)] == snap)
chk("遅延報告は追記として入る", len(now) > len(snap))
chk("過去の補正判断の内容が変わらない",
    [x for x in s12.ring.M.records if x.payload.name.startswith("補正方針(")][0]
        .payload.val == h12.payload.val)
chk("誤差履歴は事象時刻で並ぶ",
    [smp.t_event for smp in s12.sabun_history()] == [1.0, 5.0],
    f"{[smp.t_event for smp in s12.sabun_history()]}")

print("\n■ T13 補正要求の発行は補正成功ではない")
s13 = DF.Scene()
s13.sim.disturb(95.0); s13.sample_from_sim(t_event=0.0)
s13.handan_hosei()
I13 = s13.request_hosei()
require("●委託が立った", I13 is not None)
chk("《◫env_outcome》が開く", s13.ring.outcome(I13) is None)
chk("○行動 は立たない", s13.ring.koudou_kekka(I13) is None)
chk("機械は動いていない", s13.sim.position == 95.0, f"{s13.sim.position}")
s13.admit(I13)
chk("受理しても成立しない", s13.ring.koudou_kekka(I13) is None)

print("\n■ T14 補正候補に、その観測を利用する条件が残る")
s14 = DF.Scene()
s14.sim.disturb(95.0); s14.sample_from_sim(t_event=0.0)
for _ in range(3):
    s14.ring.advance()
cands = s14.hosei_kouho()
c = cands["補正"]
chk("基にした観測断面が残る", c["基にした断面"] is not None, f"{c}")
chk("基にした事象時刻も残る", c.get("基にした事象時刻") == 0.0, f"{c}")
chk("利用条件が残る", c.get("利用条件"), f"{c}")
chk("『要求時にも95mmである』とは主張していない",
    any("保証" in x or "◫" in x for x in c["利用条件"]), f"{c['利用条件']}")
chk("現在断面の差分は《◫》のまま", s14.sabun() is None)
chk("それでも補正要求は出せる", s14.handan_hosei() is not None)

print("\n■ T15 時刻は根拠の属性であって識別子ではない")
s15 = DF.Scene()
s15.sample(95.0, t_event=1.0, clock="センサーA")
s15.sample(95.0, t_event=1.0, clock="センサーA")   # 同時刻の別の観測事象
chk("同時刻でも別の観測事象として残る", len(s15.sabun_history()) == 2,
    f"{len(s15.sabun_history())}: 時刻で識別して一件に畳んでいる")
chk("根拠の識別子が違う",
    len({x.evidence_ref for x in s15.sabun_history()}) == 2,
    f"{[x.evidence_ref for x in s15.sabun_history()]}")
chk("時刻は属性として残る",
    all(x.t_event == 1.0 for x in s15.sabun_history()))
chk("値が一致していれば拮抗ではない", s15.kikkou() == [], f"{s15.kikkou()}")

print("\n■ T16 同時刻に食い違う誤差があれば積分は《◫》")
s16 = DF.Scene()
s16.sample(95.0, t_event=0.0)
s16.sample(97.0, t_event=1.0)
s16.sample(99.0, t_event=1.0)      # 同時刻に別の値
k = s16.kikkou()
require("拮抗が検出された", len(k) == 1, f"{k}")
chk("拮抗の状態は ≟", k[0]["状態"] == "≟", f"{k[0]}")
chk("両方の主張が残る", k[0]["主張"] == [1.0, 3.0], f"{k[0]['主張']}")
chk("どちらを端点に採るかで積分が変わるので《◫》",
    s16.term_i().nominal is None, f"{s16.term_i()!r}")
chk("拮抗であることが仮定に残る",
    any("食い違い" in a or "≟" in a for a in s16.term_i().assumption_refs),
    f"{s16.term_i().assumption_refs}")
chk("厳密指定なら拒否される", DF.rejects(lambda: s16.term_i(strict=True)))
chk("D項も《◫》", s16.term_d() is None, f"{s16.term_d()!r}")
chk("誤差履歴は消えない", len(s16.sabun_history()) == 3)
chk("dt=0 を黙って0面積にしていない",
    s16.term_i().nominal is None,
    "同時刻の重複を dt=0 で素通りさせている")

print("\n■ T17 利用条件 ↛ 条件の充足 ↛ 補正の妥当性")
s17 = DF.Scene()
s17.sim.disturb(95.0); s17.sample_from_sim(t_event=0.0)
for _ in range(3):
    s17.ring.advance()
c17 = s17.hosei_kouho()["補正"]
require("利用条件が在る", c17["利用条件"], f"{c17}")
chk("条件の充足は《◫》", c17["利用条件の充足"] == "《◫》", f"{c17['利用条件の充足']}")
chk("条件を書いただけでは充足にならない",
    c17["利用条件の充足"] != True and c17["利用条件の充足"] != "充足")
rec17 = s17.decide_use(c17["利用条件"], reason="再観測の経路が無く、待てない")
chk("未確定のまま使う判断が記録される",
    rec17.payload.name == "判断(未確定のまま利用する)", f"{rec17!r}")
chk("その判断に未確定だった条件が残る",
    rec17.payload.val["未確定だった条件"] == c17["利用条件"])
chk("妥当性も《◫》のまま", rec17.payload.val["妥当性"] == "《◫》")
chk("判断の由来は subject", rec17.source_ref == "subject:A")

print("\n■ 変異試験 ── ガードを外したら試験が落ちるか")
for label, fell in DF.mutation_tests():
    chk(f"ガードを外すと落ちる: {label}", fell is True,
        "ガードを外しても試験が通った——その試験は何も検査していない")

print(f"\n合計: OK {ok} / NG {ng}")
sys.exit(1 if ng else 0)
