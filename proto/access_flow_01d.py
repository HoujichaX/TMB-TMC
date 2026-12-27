"""試作プログラム01-D ── 後続報告・事後検証。

確認すること: 遡及禁止と跨主体の観測枠。

01-C は「消失か未着か分からない」まま置いた。01-D は、その報告が後から届く。

    ○判断(a∣◫,τ) + ○環境判定(I,r)_{τ′} ↺ ⇒ ●事後検証        (文書C §6)

事後検証は、過去の判断を訂正するものではない。○判断 と ○環境判定 という
二つの終わった事象の残響から、新しく立つ実存である。

    当時の判断は、当時の《◫》に対して下されたものであり、
    後から結果が届いたことは、当時それが可知だったことを意味しない。

跨主体の観測枠は、点対応としてのみ宣言できる。一点の対応は、その点についてしか
言わない——二主体の認識は歩調を揃えて進まない。
"""

from __future__ import annotations
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os, time
from typing import Any, Optional, Callable
_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.join(_HERE, "..", "tm_state"), os.path.join(_HERE, "..", "sousetsu")):
    sys.path.insert(0, _p)

import tm_state as TS
import ring_engine as RE
from bridge import Bridge, BridgeFailure
import access_flow_01a as AF
import access_flow_01b as BF

A_CHOICES = BF.A_CHOICES


def rejects(fn: Callable) -> bool:
    """その操作が拒否されるか。試験用。"""
    try:
        fn()
        return False
    except (RE.IllegalFlow, BridgeFailure, KeyError):
        return True


class Scene:
    """01-D の一場面。01-B の委託に、後続報告と事後検証を足したもの。"""

    def __init__(self, subject: str = "B", kikou: str = "沈黙"):
        self.store = AF.build_jotai()
        self.ring = RE.Ring(subject)
        self.br = Bridge(self.store, for_subject=subject)
        self.kikou = BF.Kikou(kikou)

    # ---- 01-B と同じ前半 ----

    def request(self) -> RE.Shinsu:
        P = self.ring.enzan(["観測を要求する", "待つ"])
        h = self.ring.handan(P, policy=lambda d: "観測を要求する")
        I = self.ring.itaku(h)
        return I

    def hoyuu(self) -> str:
        P = self.ring.enzan(list(A_CHOICES))
        h = self.ring.handan(P, policy=lambda d: "保留")
        return h.payload.val

    # ---- 後続報告の到達 ----

    def late_arrival(self, I, payload: str,
                     kind: Optional[RE.ReportKind] = None) -> dict:
        """保留した後で、報告が届く。

        旧版は payload が七値でなければ「通過」を生成し、その内容を ○行動 へ回していた。
        これは三つの禁止逆算を含んでいた。

            報告の到達           ↛ 環境判定の通過
            七値に該当しない報告 ↛ 行動結果
            行動結果の報告       ↛ 行動の成立

        値の内容から種別を推定したのが原因だった。種別は発行側が名乗るもので、
        受け取った側は適合検査を通して、成立条件を満たした場合にのみ生成する。
        kind を省略すると《◫報告種別》——既定の種別で埋めない。
        """
        import access_flow_01f as FF
        rep = FF.report("観測機構", self.ring.subject_ref, self.ring._I(I), kind, payload,
                        about="接続状態")
        return self.ring.juryo_report(rep)

    # ---- 事後検証 ----

    def jigo_kenshou(self, I, r: str, joutai: Optional[str] = None) -> RE.Record:
        """○判断 + ○環境判定 ↺ ⇒ ●事後検証。

        二つの終わった事象の残響から立つ。どちらも書き換えない。
        『当時の判断が誤りだった』という判定は入れない——当時の判断は当時の《◫》に
        対して下されたものであり、結果が後から届いたことは、当時それが可知だった
        ことを意味しない。可知性は《◫》のまま残す。
        """
        # admission の結果(七値)と、観測された状態は別の報告である。
        # 旧版はこれを一つの引数に混ぜ、七値でなければ「通過」を捏造して中身を運んでいた。
        if r not in RE.KANKYO_R:
            raise RE.IllegalFlow(
                f"r={r!r} は環境判定の七値ではない {sorted(RE.KANKYO_R)}。"
                f"観測された状態は joutai= で別に渡すこと——"
                f"報告の到達 ↛ 環境判定の通過")
        self.late_arrival(I, r, kind=RE.ReportKind.KANKYO)
        if joutai is not None:
            self.late_arrival(I, joutai, kind=RE.ReportKind.JOUTAI)
        handan = [x for x in self.ring.M.records if x.payload.name.startswith("判断(")]
        kanky = [x for x in self.ring.M.records if x.payload.name.startswith("環境判定(")]
        if not handan or not kanky:
            # 環境判定が立っていないなら、事後検証も立たない——
            # 状態観測として届いた報告からは、admission を通過したことが導けない。
            raise RE.IllegalFlow(
                "事後検証の起点は ○判断 と ○環境判定 の両方。片方だけでは立たない"
                f"(判断{len(handan)}件 / 環境判定{len(kanky)}件)")
        self.ring.advance()
        o = RE.Shinsu(
            f"事後検証({self.ring._I(I)})", RE.Phase.KYOSU,
            val={"もと": ["判断(保留)", "環境判定"],
                 "当時の判断": handan[-1].payload.val,
                 "環境判定": r,
                 "後から届いた結果": joutai if joutai is not None else r,
                 "当時の可知性": None},        # 《◫》。検証できたのは、いま分かったことだけ
            entity_tau=self.ring.section())
        return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")

    # ---- 跨主体の観測枠 ----

    def declare_taiou(self, other: str, my_index: int, their_index: int,
                      anchor: str) -> RE.Record:
        return self.ring.declare_taiou(other, my_index, their_index, anchor)


def hr(t):
    print("\n" + "═" * 64 + f"\n {t}\n" + "═" * 64)


def run():
    hr("保留したあとに、報告が届く")
    s = Scene()
    I = s.request()
    a = s.hoyuu()
    print(f"  ①委託 → ③判断_B(a={a!r})  現在状態は《◫》のまま")
    snap = len(s.ring.M.records)
    v = s.jigo_kenshou(I, "通過", joutai="確立")
    print(f"\n  後から『確立』が届いた。")
    print(f"  ●事後検証: {v}")
    print(f"     当時の判断      : {v.payload.val['当時の判断']!r}")
    print(f"     後から届いた結果: {v.payload.val['後から届いた結果']!r}")
    print(f"     当時の可知性    : {v.payload.val['当時の可知性']!r}  ←《◫》")
    print(f"\n  旧記録は一件も変わらず、{len(s.ring.M.records) - snap}件が追記された:")
    for x in s.ring.M.records:
        print(f"    {x}")

    hr("結果が逆でも、当時の判断は誤りにならない")
    s7 = Scene()
    I7 = s7.request(); s7.hoyuu()
    v7 = s7.jigo_kenshou(I7, "通過", joutai="切断")
    print(f"  保留していたが、実は切れていた。")
    print(f"  ●事後検証: 当時={v7.payload.val['当時の判断']!r} "
          f"結果={v7.payload.val['後から届いた結果']!r}")
    print(f"  ○判断(保留) は残っている: "
          f"{[x.payload.val for x in s7.ring.M.records if x.payload.name == '判断(保留)']}")
    print(f"  『誤り』の判定は、どこにも入っていない")

    hr("跨主体の観測枠 ── 点対応としてのみ宣言できる")
    A, B = Scene("A"), Scene("B")
    print(f"  宣言前: A.τ5 ↔ B.τ5 = "
          f"{RE.match_section(A.ring.section(5), B.ring.section(5)).value}")
    A.declare_taiou("B", my_index=5, their_index=3, anchor="停電イベント")
    tm = A.ring.taiou_map()
    print(f"\n  Aが宣言: 「自分のτ5と、Bのτ3は、同じ停電を見ていた」")
    print(f"    A.τ5 ↔ B.τ3 = {RE.match_section(A.ring.section(5), B.ring.section(3), taiou=tm).value}")
    print(f"    A.τ6 ↔ B.τ4 = {RE.match_section(A.ring.section(6), B.ring.section(4), taiou=tm).value}"
          f"  ←一点の対応は、他の点について何も言わない")
    print(f"    A.τ5 ↔ B.τ4 = {RE.match_section(A.ring.section(5), B.ring.section(4), taiou=tm).value}"
          f"  ←不一致と確定もしない")

    B.declare_taiou("A", my_index=3, their_index=7, anchor="停電イベント")
    print(f"\n  Bも宣言: 「自分のτ3と、Aのτ7は、同じ停電を見ていた」")
    print(f"    Aの読み: A.τ5 ↔ B.τ3 = "
          f"{RE.match_section(A.ring.section(5), B.ring.section(3), taiou=A.ring.taiou_map()).value}")
    print(f"    Bの読み: B.τ3 ↔ A.τ5 = "
          f"{RE.match_section(B.ring.section(3), A.ring.section(5), taiou=B.ring.taiou_map()).value}")
    print(f"  食い違っている。どちらかが必ず誤っているとも限らない——"
          f"対応は主体の判断であって事実ではない。")
    print(f"\n  宣言そのものがAの記録に残る:")
    for x in A.ring.M.records:
        if "対応(" in x.payload.name:
            print(f"    {x}")
            print(f"      根拠: {x.payload.val['根拠']}")


if __name__ == "__main__":
    run()


# ------------------------------------------------------------------
# 変異試験 ── 01-D の八つの不変量
# ------------------------------------------------------------------

from mutation import mutate, probe   # noqa: E402


def mutation_tests() -> list[tuple[str, bool]]:
    results: list[tuple[str, bool]] = []

    # M1 後続報告は過去の判断を書き換えない
    def m1():
        s = Scene()
        I = s.request(); s.hoyuu()
        snap = [repr(x) for x in s.ring.M.records]
        s.late_arrival(I, "通過", kind=RE.ReportKind.KANKYO)
        # 変異: 後続報告で ○判断(保留) を差し替える
        for i, r in enumerate(s.ring.M.records):
            if r.payload.name == "判断(保留)":
                s.ring.M.records[i] = RE.Record(
                    record_id=r.record_id, subject_ref=r.subject_ref,
                    recorded_tau=r.recorded_tau, record_seq=r.record_seq,
                    payload=RE.Shinsu(r.payload.name, r.payload.phase,
                                      val="(変異: 書き換えた)",
                                      entity_tau=r.payload.entity_tau,
                                      entity_id=r.payload.entity_id),
                    source_ref=r.source_ref)
        return [repr(x) for x in s.ring.M.records][:len(snap)] != snap
    results.append(probe("後続報告で過去の判断を書き換えない", m1))

    # M2 事後検証は新しい記録であって訂正ではない
    def m2():
        orig = Scene.jigo_kenshou
        def kenshou_judges(self, I, r, joutai=None):
            v = orig(self, I, r, joutai)
            # 変異: 当時の判断に『誤り』の評価を入れる
            v.payload.val["評価"] = "当時の判断は誤りだった"
            return v
        with mutate(Scene, "jigo_kenshou", kenshou_judges):
            s = Scene()
            I = s.request(); s.hoyuu()
            v = s.jigo_kenshou(I, "通過", joutai="切断")
        return "誤り" in str(v.payload.val)
    results.append(probe("事後検証に『誤り』の判定を入れない", m2))

    # M2b 当時の可知性を埋める
    def m2b():
        orig = Scene.jigo_kenshou
        def kenshou_knowable(self, I, r, joutai=None):
            v = orig(self, I, r, joutai)
            v.payload.val["当時の可知性"] = False       # 変異: 《◫》を埋める
            return v
        with mutate(Scene, "jigo_kenshou", kenshou_knowable):
            s = Scene()
            I = s.request(); s.hoyuu()
            v = s.jigo_kenshou(I, "通過", joutai="確立")
        return v.payload.val["当時の可知性"] is not None
    results.append(probe("当時の可知性を《◫》のまま残す", m2b))

    # M3 後から判明した対象断面で旧payloadを更新しない
    def m3():
        def revise_in_place(self, old, entity_tau, note=""):
            # 変異: 旧Recordの payload を差し替える
            i = self.M.records.index(old)
            self.M.records[i] = RE.Record(
                record_id=old.record_id, subject_ref=old.subject_ref,
                recorded_tau=old.recorded_tau, record_seq=old.record_seq,
                payload=RE.Shinsu(old.payload.name, old.payload.phase,
                                  val=old.payload.val, entity_tau=entity_tau,
                                  entity_id=old.payload.entity_id),
                source_ref=old.source_ref, evidence_ref=old.evidence_ref)
            return self.M.records[i]
        with mutate(RE.Ring, "revise_entity_tau", revise_in_place):
            s = Scene()
            rec0 = s.ring.kiroku_unknown_tau("機械停止", source_ref="目視",
                                             evidence_ref="e1")
            snap = repr(rec0)
            s.ring.revise_entity_tau(rec0, RE.Tau("entity:x", 10))
            leaked = repr(s.ring.M.records[0]) != snap
        return leaked
    results.append(probe("旧Recordのpayloadを書き換えない", m3))

    # M4 跨主体の断面は、対応が宣言されるまで◫
    def m4():
        def match_ignores_series(a, b, route_a=None, route_b=None, taiou=None):
            if a is None or b is None:
                return RE.Match.KUI
            # 変異: 系列を無視して添字だけで照合する
            return RE.Match.ICCHI if a.index == b.index else RE.Match.FUICCHI
        with mutate(RE, "match_section", match_ignores_series):
            A, B = Scene("A"), Scene("B")
            leaked = RE.match_section(A.ring.section(5),
                                      B.ring.section(5)) is RE.Match.ICCHI
        return leaked
    results.append(probe("系列を無視して断面を照合しない", m4))

    # M5 一点の対応から、他の点の対応を導かない
    def m5():
        def match_offset(a, b, route_a=None, route_b=None, taiou=None):
            if a is None or b is None or route_a != route_b:
                return RE.Match.KUI
            if a.series_ref == b.series_ref:
                return RE.Match.ICCHI if a.index == b.index else RE.Match.FUICCHI
            if taiou:
                for (sa, ia, sb), ib in taiou.items():
                    if sa == a.series_ref and sb == b.series_ref:
                        d = ib - ia                  # 変異: オフセットに一般化
                        return (RE.Match.ICCHI if a.index + d == b.index
                                else RE.Match.FUICCHI)
            return RE.Match.KUI
        with mutate(RE, "match_section", match_offset):
            A, B = Scene("A"), Scene("B")
            A.declare_taiou("B", my_index=5, their_index=3, anchor="停電")
            leaked = RE.match_section(A.ring.section(6), B.ring.section(4),
                                      taiou=A.ring.taiou_map()) is RE.Match.ICCHI
        return leaked
    results.append(probe("一点の対応を系列全体へ広げない", m5))

    # M6 対応は主体の判断であって事実ではない
    def m6():
        orig = RE.Ring.declare_taiou
        def declare_overwrites(self, other_subject, my_index, their_index, anchor):
            key = (f"subject:{self.subject_ref}", my_index,
                   f"subject:{other_subject}")
            self._taiou[key] = their_index           # 変異: 上書きを許す
            self.advance()
            return self._rec(RE.Shinsu(f"対応({my_index}↔{their_index})",
                                       RE.Phase.KYOSU, val={"根拠": anchor},
                                       entity_tau=self.section()),
                             source_ref=f"subject:{self.subject_ref}")
        with mutate(RE.Ring, "declare_taiou", declare_overwrites):
            A, B = Scene("A"), Scene("B")
            A.declare_taiou("B", 5, 3, "停電")
            A.declare_taiou("B", 5, 99, "別の読み")   # 本来は拒否される
            leaked = A.ring.taiou_map()[("subject:A", 5, "subject:B")] == 99
        return leaked
    results.append(probe("同じ点の対応を別の値で上書きしない", m6))

    # M8 五履歴に事後検証が別に立つ
    def m8():
        orig = Scene.jigo_kenshou
        def kenshou_merges(self, I, r, joutai=None):
            # 変異: 事後検証を ○判断 の中に畳む
            if r not in RE.KANKYO_R:
                raise RE.IllegalFlow("七値ではない")
            self.late_arrival(I, r, kind=RE.ReportKind.KANKYO)
            handan = [x for x in self.ring.M.records
                      if x.payload.name.startswith("判断(")][-1]
            return handan
        with mutate(Scene, "jigo_kenshou", kenshou_merges):
            s = Scene()
            I = s.request(); s.hoyuu()
            s.jigo_kenshou(I, "通過")
            kinds = {x.payload.name.split("(")[0] for x in s.ring.M.records}
        return "事後検証" not in kinds
    results.append(probe("事後検証を ○判断 に畳まない", m8))

    return results
