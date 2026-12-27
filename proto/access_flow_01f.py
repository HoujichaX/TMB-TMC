"""試作プログラム01-F ── 報告の受け取りと作用契約。

01-Dの late_arrival は、報告内容が七値に該当しなければ「通過」を生成し、
その内容を ○行動 へ回していた。これは三つの禁止逆算を含んでいた。

    報告の到達          ↛ 環境判定の通過
    七値に該当しない報告 ↛ 行動結果
    行動結果の報告      ↛ 行動の成立

01-Bで沈黙から「通過」を生成した件と同じ種類の違反で、今回は
『値の内容から報告種別を推定した』のが原因だった。

報告の内容ではなく、報告の種別で分岐する。種別そのものも発行側から与えられた
情報なので、その正しさは無条件には保証しない——受け取った側が適合検査を通す。

    ③ ○受領(report)          すべての報告の共通の入口。届いたことは事実
    ② 報告種別の検討          → ③ ○適合検査
    ② 報告内容の解釈          → ③ ○解釈
    ③ ○環境判定 / ○行動 / ○観測 …   成立条件を満たした場合にのみ
"""

from __future__ import annotations
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os, time, itertools
from typing import Any, Optional
_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.join(_HERE, "..", "tm_state"), os.path.join(_HERE, "..", "sousetsu")):
    sys.path.insert(0, _p)

import tm_state as TS
import ring_engine as RE
from bridge import Bridge, BridgeFailure
import access_flow_01a as AF
import access_flow_01b as BF

A_CHOICES = BF.A_CHOICES
_rid = itertools.count(1)


def report(issuer: str, recipient: str, request_ref: Optional[str],
           kind: Optional[RE.ReportKind], payload: Any,
           about: Optional[str] = None, **kw) -> RE.ExternalReport:
    """一件の外部報告を組む。種別を省略すると《◫報告種別》。

    about は『何についての報告か』。省略すると《◫対象》——値から対象を
    推測しない(推測すると、値が同一性に混入する)。
    """
    return RE.ExternalReport(
        report_id=f"rep{next(_rid)}", issuer_ref=issuer, recipient_ref=recipient,
        request_ref=request_ref, report_kind=kind, payload=payload, about=about,
        t_issued=kw.pop("t_issued", time.time()), **kw)


class Scene:
    """01-F の一場面。01-B の委託に、報告型を通した受領を足したもの。"""

    def __init__(self, subject: str = "B", ring: Optional[RE.Ring] = None,
                 store: Optional[TS.Store] = None):
        self.store = store if store is not None else AF.build_jotai()
        self.ring = ring if ring is not None else RE.Ring(subject)
        self.br = Bridge(self.store, for_subject=self.ring.subject_ref)

    def request(self) -> RE.Shinsu:
        P = self.ring.enzan(["観測を要求する", "待つ"])
        h = self.ring.handan(P, policy=lambda d: "観測を要求する")
        return self.ring.itaku(h)

    def hoyuu(self) -> str:
        P = self.ring.enzan(list(A_CHOICES))
        h = self.ring.handan(P, policy=lambda d: "保留")
        return h.payload.val

    # ---- 観測者としての事後検証(当事者としてではない) ----

    def jigo_kenshou_kansoku(self, old_I: str, juryo_out: dict) -> Optional[RE.Record]:
        """過去の委託について、新しく情報を得た主体として事後検証する。

        旧委託の効力を継承しないことと、旧主体宛の報告を現在の主体が観測できないことは
        別である。B′ は当事者として結果を書き込むのではなく、観測者として
        『Bの判断について、いま分かったこと』を記録する。

            B :  ○委託(B/I1) / ○判断(保留)
            B':  ○受領(旧主体宛の報告, B/I1) / ○解釈_B' / ○事後検証_B'(対象: Bの判断)
        """
        handan = [x for x in self.ring.M.records
                  if x.payload.name.startswith("判断(") and x.subject_ref != self.ring.subject_ref]
        if not handan:
            return None
        prev_subject = handan[-1].subject_ref
        self.ring.advance()
        o = RE.Shinsu(
            f"事後検証({old_I})", RE.Phase.KYOSU,
            val={"対象": f"判断_{prev_subject}",
                 "当事者か": False,          # 委託の効力は継承していない
                 "当時の判断": handan[-1].payload.val,
                 "いま分かったこと": juryo_out["受領"].payload.val["内容"],
                 "当時の可知性": None},      # 《◫》
            entity_tau=self.ring.section())
        return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")


def restart(prev: Scene, new_subject_ref: str) -> Scene:
    """保存・再起動して後継主体を立てる(01-C と同じ経路)。"""
    import json
    blob = {"store": prev.store.to_dict(), "ring": prev.ring.to_dict()}
    store = TS.Store.from_dict(json.loads(json.dumps(blob["store"])))
    ring = RE.Ring.from_dict(json.loads(json.dumps(blob["ring"]))).successor(new_subject_ref)
    return Scene(ring=ring, store=store)


# ------------------------------------------------------------------
# 変異試験 ── ガードを外したら試験が落ちるか
#
# 280項目が通ったことと、280項目が意図した性質を検査していることは別である。
# 重要な不変量については、意図的にガードを外して、試験が落ちることを確かめる。
# 落ちなければ、その試験は何も検査していない。
# ------------------------------------------------------------------

def _mutate(target, attr: str, replacement):
    """属性を差し替えて戻すための、小さな文脈管理。"""
    import contextlib
    @contextlib.contextmanager
    def ctx():
        orig = getattr(target, attr)
        setattr(target, attr, replacement)
        try:
            yield
        finally:
            setattr(target, attr, orig)
    return ctx()


def mutation_tests() -> list[tuple[str, bool]]:
    """各不変量について、ガードを外すと対応する検査が落ちることを確かめる。

    返すのは [(不変量の名前, 落ちたか)]。すべて True であるべき。
    """
    results: list[tuple[str, bool]] = []

    # 1. 適合検査だけを外しても漏れない——kankyo_hantei 内の七値チェックが止める。
    #    不変量が二箇所で守られていることの確認(多層防御)。
    def always_ok(self, rep):
        return True, {"名乗った種別": rep.kind_label(), "理由": "(変異: 検査を外した)"}
    with _mutate(RE.Ring, "_tekigou", always_ok):
        s = Scene(); I = s.request()
        try:
            out = s.ring.juryo_report(
                report("観測機構", "B", s.ring._I(I), RE.ReportKind.KANKYO, "確立"))
            leaked = out.get("環境判定") is not None
        except RE.IllegalFlow:
            leaked = False
        results.append(("[多層] 適合検査だけ外しても漏れない(二段目が止める)", not leaked))

    # 1b. 二段目も外すと漏れる。これで試験が _tekigou を実際に押さえていると分かる。
    orig_kh = RE.Ring.kankyo_hantei
    def no_seven_check(self, ref, r, *, t_event=None, t_received=None, entity_tau=None):
        I = self._I(ref)
        g = self.gaizai[I]
        self.advance()
        o = RE.Shinsu(f"環境判定({I},{r})", RE.Phase.KYOSU, val=r, entity_tau=entity_tau)
        g["env"] = r
        return self._rec(o, source_ref=f"external:{I}", route_ref="admission")
    try:
        RE.Ring.kankyo_hantei = no_seven_check
        with _mutate(RE.Ring, "_tekigou", always_ok):
            s = Scene(); I = s.request()
            out = s.ring.juryo_report(
                report("観測機構", "B", s.ring._I(I), RE.ReportKind.KANKYO, "確立"))
            leaked = out.get("環境判定") is not None
        results.append(("七値でない内容から環境判定を生成しない", leaked))
    finally:
        RE.Ring.kankyo_hantei = orig_kh

    # 2. 宛先検査を外すと、旧主体宛の報告を当事者として書き込める
    def no_recipient_check(self, rep):
        k = rep.report_kind
        if k is None:
            return False, {"理由": "《◫報告種別》"}
        if k in (RE.ReportKind.KANKYO, RE.ReportKind.KOUDOU):
            if rep.request_ref is None or rep.request_ref not in self.gaizai:
                return False, {"理由": "委託が無い"}
        if k is RE.ReportKind.KANKYO and rep.payload not in RE.KANKYO_R:
            return False, {"理由": "七値ではない"}
        return True, {"理由": "(変異: 宛先検査を外した)"}
    with _mutate(RE.Ring, "_tekigou", no_recipient_check):
        prev = Scene(); Ip = prev.request()
        # 宛先検査が無くても、委託が無ければ止まる——この変異だけでは漏れない
        out = prev.ring.juryo_report(
            report("観測機構", "別人", prev.ring._I(Ip), RE.ReportKind.KANKYO, "通過"))
        results.append(("宛先が自分でない報告を当事者として扱わない",
                        out.get("環境判定") is not None))

    # 3. Match.__bool__ のガードを外すと、◫が偽として通る
    orig_bool = RE.Match.__bool__
    try:
        RE.Match.__bool__ = lambda self: self is RE.Match.ICCHI
        collapsed = not RE.match_section(RE.Tau("subject:A", 1), None)
        results.append(("◫を真偽値に潰さない", collapsed))
    finally:
        RE.Match.__bool__ = orig_bool

    # 4. taiou を点対応からオフセットに戻すと、宣言していない点が一致する
    orig_match = RE.match_section
    def offset_match(a, b, route_a=None, route_b=None, taiou=None):
        if a is None or b is None:
            return RE.Match.KUI
        if route_a != route_b:
            return RE.Match.KUI
        if a.series_ref == b.series_ref:
            return RE.Match.ICCHI if a.index == b.index else RE.Match.FUICCHI
        if taiou:
            for (sa, ia, sb), ib in taiou.items():
                if sa == a.series_ref and sb == b.series_ref:
                    d = ib - ia
                    return RE.Match.ICCHI if a.index + d == b.index else RE.Match.FUICCHI
        return RE.Match.KUI
    try:
        RE.match_section = offset_match
        r = RE.Ring("A")
        r.declare_taiou("B", 5, 3, "停電")
        leaked = offset_match(r.section(6), RE.Tau("subject:B", 4),
                              taiou=r.taiou_map()) is RE.Match.ICCHI
        results.append(("一点の対応を系列全体へ広げない", leaked))
    finally:
        RE.match_section = orig_match

    # 5. konkyo_su の由来追跡を外すと、転載が独立根拠として数えられる
    orig_konkyo = RE.Memory.konkyo_su
    def naive_konkyo(self, name, yurai=None):
        ev = {r.evidence_ref for r in self.records
              if r.payload.name == name and r.evidence_ref is not None}
        return len(ev), True
    try:
        RE.Memory.konkyo_su = naive_konkyo
        r = RE.Ring("A")
        r.kiroku(RE.Shinsu("x", RE.Phase.YUSU), source_ref="api1", evidence_ref="sA")
        r.kiroku(RE.Shinsu("x", RE.Phase.YUSU), source_ref="api2", evidence_ref="sB")
        r.declare_derivation("sA", "上流"); r.declare_derivation("sB", "上流")
        r.declare_root("上流")
        leaked = r.konkyo_su("x")[0] == 2
        results.append(("転載を独立根拠として数えない", leaked))
    finally:
        RE.Memory.konkyo_su = orig_konkyo

    # 6. 効力の非継承。
    #    これまでは to_dict が gaizai を書き出さないという『欠落』で成り立っていた——
    #    successor を複製するよう変異させても、複製する元が無いだけで漏れなかった。
    #    保存側も一緒に変異させて、successor の明示的な空化が効いていることを確かめる。
    orig_to = RE.Ring.to_dict
    orig_from = RE.Ring.from_dict
    def to_dict_with_koryoku(self):
        d = orig_to(self)
        d["gaizai"] = {k: {"env": v["env"], "kekka": v["kekka"]}
                       for k, v in self.gaizai.items()}
        return d
    @classmethod
    def from_dict_with_koryoku(cls, d):
        r = orig_from.__func__(cls, d)
        for k, v in d.get("gaizai", {}).items():
            r.gaizai[k] = {"shinsu": None, "env": v["env"], "kekka": v["kekka"]}
        return r
    orig_succ = RE.Ring.successor
    def leaky_successor(self, new_subject_ref):
        succ = RE.Ring(new_subject_ref, self.zankyo_cap)
        succ.predecessor = self.subject_ref
        succ.M.records.extend(self.M.records)
        succ.gaizai = dict(self.gaizai)      # 変異: 明示的な空化を外す
        succ.yurai = dict(self.yurai)
        return succ
    try:
        RE.Ring.to_dict = to_dict_with_koryoku
        RE.Ring.from_dict = from_dict_with_koryoku
        prev = Scene(); Ip = prev.request(); prev.hoyuu()
        old_I = prev.ring._I(Ip)
        # まず、保存だけ変異させた状態では、successor の空化が止めることを確かめる
        held = restart(prev, "B'")
        stopped = old_I not in held.ring.gaizai
        results.append(("[多層] 保存が効力を運んでも successor が止める", stopped))
        RE.Ring.successor = leaky_successor
        succ = restart(prev, "B''")
        out = succ.ring.juryo_report(
            report("観測機構", "B''", old_I, RE.ReportKind.KANKYO, "通過"))
        leaked = out.get("環境判定") is not None
        results.append(("旧主体の委託の効力を継承しない", leaked))
    finally:
        RE.Ring.to_dict = orig_to
        RE.Ring.from_dict = orig_from
        RE.Ring.successor = orig_succ

    return results


def hr(t):
    print("\n" + "═" * 64 + f"\n {t}\n" + "═" * 64)


def _show(out: dict):
    for k in ("受領", "適合検査", "解釈", "環境判定", "行動", "観測", "記録結果", "計測"):
        if k in out:
            print(f"    {k:6s} {out[k]}")


def run():
    hr("内容から種別を推定しない")
    s = Scene(); I = s.request()
    print("  内容は七値の『通過』だが、種別は『状態観測』だと言っている報告:")
    out = s.ring.juryo_report(
        report("観測機構", "B", s.ring._I(I), RE.ReportKind.JOUTAI, "通過"))
    _show(out)
    print(f"    環境判定 = {s.ring.outcome(I)!r}  ←《◫》のまま。生成しない")

    s2 = Scene(); I2 = s2.request()
    print("\n  種別は『環境判定』だが、内容が七値でない報告:")
    out2 = s2.ring.juryo_report(
        report("観測機構", "B", s2.ring._I(I2), RE.ReportKind.KANKYO, "確立"))
    _show(out2)
    print(f"    適合検査の理由: {out2['適合検査'].payload.val['理由']}")

    hr("種別不明は《◫報告種別》")
    s4 = Scene()
    out4 = s4.ring.juryo_report(report("観測機構", "B", None, None, {"なにか": 1}))
    _show(out4)
    print(f"    生成されたもの: {[k for k in out4 if k not in ('受領','適合検査','解釈')]}"
          f"  ←既定の種別で埋めない")

    hr("適合した場合")
    s3 = Scene(); I3 = s3.request()
    out3 = s3.ring.juryo_report(
        report("観測機構", "B", s3.ring._I(I3), RE.ReportKind.KANKYO, "通過"))
    _show(out3)
    print(f"    環境判定 = {s3.ring.outcome(I3)!r}  ←適合して初めて立つ")

    hr("再起動をまたいだ事後検証")
    prev = Scene(); Ip = prev.request(); prev.hoyuu()
    old_I = prev.ring._I(Ip)
    succ = restart(prev, "B'")
    print(f"  旧主体Bの委託 {old_I} について、報告がいま届いた。")
    out6 = succ.ring.juryo_report(
        report("観測機構", "B", old_I, RE.ReportKind.KANKYO, "通過"))
    _show(out6)
    print(f"    適合検査の理由: {out6['適合検査'].payload.val['理由']}")
    v6 = succ.jigo_kenshou_kansoku(old_I, out6)
    print(f"\n  観測者としての事後検証:")
    print(f"    {v6}")
    for k, v in v6.payload.val.items():
        print(f"      {k}: {v!r}")

    hr("変異試験 ── ガードを外したら試験が落ちるか")
    for label, fell in mutation_tests():
        print(f"  {'落ちた  ' if fell else '通った！'} {label}")


if __name__ == "__main__":
    run()
