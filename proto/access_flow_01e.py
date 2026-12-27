"""試作プログラム01-E ── 複数報告の合流。

確認すること: ψ・￥・≟・◫の保持。

複数の観測機構から、同じ対象について報告が届く。食い違うこともある。
合流とは、それらを一つの値に潰すことではない——潰すなら、保持してきた区別が
全部そこで消える。

    ψ  転載を辿って、独立した観測根拠の数を数える(報告件数ではない)
    ￥  残響の強度に上限を掛ける(記録は畳まない)
    ≟  食い違う申し立てを、拮抗のまま保持する(多数決で決めない)
    ◫  報告の無い範囲、断面の対応が無い組は、◫のまま

合流の結果そのものが、一つの判断として記録される——『分類も一つの判断として残す』。
中立な帳簿は作らない。合流は主体Bの判断であって、誰のものでもない事実ではない。
"""

from __future__ import annotations
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os, time
from typing import Any, Optional
_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.join(_HERE, "..", "tm_state"), os.path.join(_HERE, "..", "sousetsu")):
    sys.path.insert(0, _p)

import tm_state as TS
import ring_engine as RE
from bridge import Bridge, BridgeFailure
import access_flow_01a as AF


class Scene:
    """01-E の一場面。複数の観測機構からの報告を受ける主体B。"""

    def __init__(self, subject: str = "B", zankyo_cap: Optional[float] = None):
        self.store = AF.build_jotai()
        self.ring = RE.Ring(subject, zankyo_cap=zankyo_cap)
        self.br = Bridge(self.store, for_subject=subject)

    # ---- 報告の受領 ----

    def receive(self, taisho: str, source: str, claim: str, confidence: float,
                evidence: Optional[str] = None,
                claimed_tau: Optional[RE.Tau] = None,
                to_store: bool = False) -> RE.Record:
        """一件の報告を受ける。真偽は判定しない。

        claimed_tau は、報告者が『自分のどの断面で観測した』と言っている値。
        相手の系列に属するので、こちらの断面と直接は比較できない——
        対応が宣言されるまで《◫》である。

        to_store=True のときは tm_state 側へも申し立てとして渡す(≟で拮抗保持)。
        """
        self.ring.advance()
        o = RE.Shinsu(f"報告({taisho})", RE.Phase.KYOSU,
                      val={"主張": claim, "確信": confidence, "報告者": source},
                      entity_tau=claimed_tau)     # 省略なら《◫》
        rec = self.ring._rec(o, source_ref=f"external:{source}",
                             route_ref="report", evidence_ref=evidence,
                             t_received=time.time())
        if to_store:
            # tm_state 側は ≟ で拮抗のまま持つ。どちらが正しいかは決めない。
            ph = TS.Phase.YUSU if claim == "確立" else TS.Phase.KYOSU
            self.br.hand_claim_to_store(taisho, source, ph, confidence)
        return rec

    # ---- 合流 ----

    def gouryuu(self, taisho: str, margin: float = 0.2) -> RE.Record:
        """報告を突き合わせ、その結果を一つの判断として記録する。

        決着させるのは、食い違いが無く、かつ確信差が margin を超えるときだけ。
        それ以外は ≟ のまま——多数決では決めない。報告が2対1でも、
        少数側が反証・撤回されていない限り、拮抗である。
        """
        reports = [x for x in self.ring.M.records
                   if x.payload.name == f"報告({taisho})"]
        claims: dict[str, float] = {}
        for x in reports:
            c = x.payload.val["主張"]
            claims[c] = max(claims.get(c, 0.0), x.payload.val["確信"])

        n, kakutei = self.ring.konkyo_su(f"報告({taisho})")
        zankyo = self.ring.M.zankyo(f"報告({taisho})", cap=self.ring.zankyo_cap,
                                    yurai=self.ring.yurai)

        # 断面の対応: 報告者ごとに系列が違うので、対応が宣言されるまで同一断面と言えない。
        # 各報告の断面を、自分の系列の添字へ寄せてから比べる——報告者同士の対応ではなく、
        # 「どちらも自分のどの断面に対応すると読んだか」で見る。
        # 断面を名乗っていない報告が一件でもあれば、全体として《◫》。
        own = [self.ring.resolve_to_own(x.payload.entity_tau) for x in reports]
        if not reports or any(o is None for o in own):
            doitsu = "◫"
        elif len(set(own)) == 1:
            doitsu = "一致"
        else:
            doitsu = "不一致"

        kuichigai = len(claims) >= 2

        # 決着の判定。一件しか無くても決着にしない——反証の機会が無いだけである。
        # 同一断面が《◫》なら決着もしない——別の断面についての報告なら、
        # 確信差が開いていても、食い違っていたことにならない。
        ketchaku = None
        if kuichigai and kakutei and doitsu == "一致":
            top = sorted(claims.items(), key=lambda kv: -kv[1])
            if top[0][1] - top[1][1] > margin:
                ketchaku = top[0][0]

        # 《◫同一断面》 ↛ ≟による拮抗の確定。
        # 同じ断面についての報告なのかが分からなければ、拮抗そのものが確定しない——
        # 一方がτ3、他方がτ9についての報告で、その間に状態が変わったのかもしれない。
        if ketchaku:
            joutai = "決着"
        elif not kuichigai:
            joutai = "《◫反証なし》"       # 食い違いが無い。反証の機会が無いだけ
        elif doitsu == "一致":
            joutai = "≟"                   # 拮抗が確定した
        else:
            joutai = "《◫拮抗未確定》"      # 食い違ってはいるが、同じ断面についてかが◫

        self.ring.advance()
        o = RE.Shinsu(
            f"合流({taisho})", RE.Phase.KYOSU,
            val={"報告件数": len(reports),
                 "主張": dict(sorted(claims.items(), key=lambda kv: -kv[1])),
                 "独立根拠数": n, "根拠数の確定": kakutei,
                 "残響": zankyo,
                 "同一断面か": doitsu,
                 "食い違い": kuichigai,
                 "決着": ketchaku,
                 "状態": joutai,
                 "範囲外": "《◫》"},
            entity_tau=self.ring.section())
        return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")


def hr(t):
    print("\n" + "═" * 64 + f"\n {t}\n" + "═" * 64)


def _show(v: RE.Record):
    d = v.payload.val
    print(f"    報告{d['報告件数']}件 主張={d['主張']}")
    print(f"    独立根拠={d['独立根拠数']}(確定={d['根拠数の確定']}) 残響={d['残響']}")
    print(f"    同一断面か={d['同一断面か']}  食い違い={d['食い違い']}  "
          f"決着={d['決着']!r}  状態={d['状態']}")


def run():
    hr("2対1でも決着させない")
    s = Scene()
    for src, claim, conf, ev in (("観測機構1", "確立", 0.80, "o1"),
                                 ("観測機構2", "切断", 0.65, "o2"),
                                 ("観測機構3", "確立", 0.70, "o3")):
        s.receive("接続状態(A)", src, claim, conf, evidence=ev)
        s.ring.declare_root(ev)
    v = s.gouryuu("接続状態(A)")
    _show(v)
    print(f"  少数側(切断)は消えていない。確信差 0.80-0.65=0.15 < margin 0.2 で拮抗。")

    hr("転載は独立根拠にならない")
    s2 = Scene()
    for src, ev in (("API1", "sA"), ("API2", "sB")):
        s2.receive("接続状態(A)", src, "確立", 0.8, evidence=ev)
    s2.ring.declare_derivation("sA", "上流")
    s2.ring.declare_derivation("sB", "上流")
    s2.ring.declare_root("上流")
    _show(s2.gouryuu("接続状態(A)"))
    print(f"  経路は{s2.ring.M.keiro_su('報告(接続状態(A))')}でも、独立根拠は1。"
          f"一致していても2件分の重みにしない。")

    hr("￥で飽和しても、記録は畳まれない")
    s3 = Scene(zankyo_cap=2.0)
    for i, ev in enumerate(("e1", "e2", "e3", "e4"), 1):
        s3.receive("接続状態(A)", f"観測機構{i}", "確立", 0.8, evidence=ev)
        s3.ring.declare_root(ev)
    _show(s3.gouryuu("接続状態(A)"))
    print(f"  独立根拠4に対して残響2.0。記録は4件のまま残る。")

    hr("断面の対応が無い報告同士")
    s4 = Scene()
    s4.receive("接続状態(A)", "主体C", "確立", 0.8, evidence="c1",
               claimed_tau=RE.Tau("subject:C", 4))
    s4.receive("接続状態(A)", "主体D", "切断", 0.8, evidence="d1",
               claimed_tau=RE.Tau("subject:D", 4))
    _show(s4.gouryuu("接続状態(A)"))
    print(f"  両者とも『自分のτ4で観測した』と言っているが、整数が同じでも同一断面ではない。")
    print(f"  同じ断面についての食い違いなのかどうかが、そもそも《◫》。")

    hr("tm_state の ≟ との接続")
    s8 = Scene()
    s8.receive("接続状態(A)", "観測機構1", "確立", 0.80, evidence="e1", to_store=True)
    s8.receive("接続状態(A)", "観測機構2", "切断", 0.65, evidence="e2", to_store=True)
    print(f"  tm_state の申し立て: {s8.br.read_claims('接続状態(A)')}")
    print(f"  resolve()          : {s8.store.resolve('接続状態(A)')!r}  ←拮抗のまま")
    s8.br.hand_claim_to_store("接続状態(A)", "観測機構2", TS.Phase.KYOSU, 0.30)
    print(f"  機構2が0.30へ下方修正: resolve() = {s8.store.resolve('接続状態(A)')!r}")
    print(f"  履歴(退けた分も残る):")
    for h in s8.store.get("接続状態(A)").history:
        print(f"    {h.op}  {h.note}")


if __name__ == "__main__":
    run()


# ------------------------------------------------------------------
# 変異試験 ── 01-E の八つの不変量
# ------------------------------------------------------------------

from mutation import mutate, probe   # noqa: E402


def mutation_tests() -> list[tuple[str, bool]]:
    results: list[tuple[str, bool]] = []

    def three_reports(scene):
        for src, claim, conf, ev, idx in (("C1", "確立", 0.80, "o1", 4),
                                          ("C2", "切断", 0.65, "o2", 5),
                                          ("C3", "確立", 0.70, "o3", 6)):
            scene.receive("接続状態(A)", src, claim, conf, evidence=ev,
                          claimed_tau=RE.Tau(f"subject:{src}", idx))
            scene.ring.declare_root(ev)
            scene.ring.declare_taiou(src, my_index=1, their_index=idx,
                                     anchor="同じ停電")
        return scene

    # N1 食い違う報告を多数決で潰さない
    def n1():
        orig = Scene.gouryuu
        def gouryuu_majority(self, taisho, margin=0.2):
            v = orig(self, taisho, margin)
            reports = [x for x in self.ring.M.records
                       if x.payload.name == f"報告({taisho})"]
            counts: dict = {}
            for x in reports:
                c = x.payload.val["主張"]
                counts[c] = counts.get(c, 0) + 1
            top = max(counts, key=counts.get)       # 変異: 多数決で決める
            v.payload.val["決着"] = top
            v.payload.val["状態"] = "決着"
            return v
        with mutate(Scene, "gouryuu", gouryuu_majority):
            s = three_reports(Scene())
            v = s.gouryuu("接続状態(A)")
        return v.payload.val["決着"] is not None
    results.append(probe("食い違う報告を多数決で潰さない", n1))

    # N2 転載された報告が独立根拠として数えられない
    def n2():
        def konkyo_naive(self, name, yurai=None):
            ev = {r.evidence_ref for r in self.records
                  if r.payload.name == name and r.evidence_ref is not None}
            return len(ev), True                    # 変異: 由来を辿らない
        with mutate(RE.Memory, "konkyo_su", konkyo_naive):
            s = Scene()
            s.receive("接続状態(A)", "API1", "確立", 0.8, evidence="sA")
            s.receive("接続状態(A)", "API2", "確立", 0.8, evidence="sB")
            s.ring.declare_derivation("sA", "上流")
            s.ring.declare_derivation("sB", "上流")
            s.ring.declare_root("上流")
            leaked = s.ring.konkyo_su("報告(接続状態(A))")[0] == 2
        return leaked
    results.append(probe("転載を独立根拠として数えない", n2))

    # N3 ￥で残響に上限が掛かっても、記録は残る
    def n3():
        orig = Scene.gouryuu
        def gouryuu_folds(self, taisho, margin=0.2):
            v = orig(self, taisho, margin)
            # 変異: 飽和した分の記録を畳んで捨てる
            keep = [x for x in self.ring.M.records
                    if x.payload.name != f"報告({taisho})"]
            reports = [x for x in self.ring.M.records
                       if x.payload.name == f"報告({taisho})"][:2]
            self.ring.M.records[:] = keep + reports
            return v
        with mutate(Scene, "gouryuu", gouryuu_folds):
            s = Scene(zankyo_cap=2.0)
            for i, ev in enumerate(("e1", "e2", "e3", "e4"), 1):
                s.receive("接続状態(A)", f"観測機構{i}", "確立", 0.8, evidence=ev)
                s.ring.declare_root(ev)
            n0 = s.ring.M.kiroku_su("報告(接続状態(A))")
            s.gouryuu("接続状態(A)")
            leaked = s.ring.M.kiroku_su("報告(接続状態(A))") < n0
        return leaked
    results.append(probe("￥で飽和しても記録を畳まない", n3))

    # N4 断面の対応が無い報告同士を、同一断面と断定しない
    def n4():
        orig = Scene.gouryuu
        def gouryuu_assumes_same(self, taisho, margin=0.2):
            v = orig(self, taisho, margin)
            v.payload.val["同一断面か"] = "一致"      # 変異: 対応が無くても一致と断定
            v.payload.val["状態"] = "≟"
            return v
        with mutate(Scene, "gouryuu", gouryuu_assumes_same):
            s = Scene()
            s.receive("接続状態(A)", "主体C", "確立", 0.8, evidence="c1",
                      claimed_tau=RE.Tau("subject:C", 4))
            s.receive("接続状態(A)", "主体D", "切断", 0.8, evidence="d1",
                      claimed_tau=RE.Tau("subject:D", 4))
            s.ring.declare_root("c1"); s.ring.declare_root("d1")
            v = s.gouryuu("接続状態(A)")
            leaked = v.payload.val["同一断面か"] == "一致"
        return leaked
    results.append(probe("対応の無い断面を同一と断定しない", n4))

    # N4b 《◫同一断面》から拮抗を確定させない
    def n4b():
        orig = globals()["_jusoku_dummy"] if False else None
        def gouryuu_confirms(self, taisho, margin=0.2):
            reports = [x for x in self.ring.M.records
                       if x.payload.name == f"報告({taisho})"]
            claims = {x.payload.val["主張"]: x.payload.val["確信"] for x in reports}
            self.ring.advance()
            o = RE.Shinsu(f"合流({taisho})", RE.Phase.KYOSU,
                          val={"報告件数": len(reports), "主張": claims,
                               "独立根拠数": 0, "根拠数の確定": False, "残響": 0.0,
                               "同一断面か": "◫", "食い違い": len(claims) >= 2,
                               "決着": None, "状態": "≟",   # 変異: ◫でも≟と確定
                               "範囲外": "《◫》"},
                          entity_tau=self.ring.section())
            return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")
        with mutate(Scene, "gouryuu", gouryuu_confirms):
            s = Scene()
            s.receive("接続状態(A)", "C", "確立", 0.8, evidence="c1")
            s.receive("接続状態(A)", "D", "切断", 0.8, evidence="d1")
            v = s.gouryuu("接続状態(A)")
            leaked = (v.payload.val["同一断面か"] == "◫"
                      and v.payload.val["状態"] == "≟")
        return leaked
    results.append(probe("《◫同一断面》から拮抗を確定させない", n4b))

    # N5 合流で《◫》が消えない
    def n5():
        orig = Scene.gouryuu
        def gouryuu_drops_kui(self, taisho, margin=0.2):
            v = orig(self, taisho, margin)
            v.payload.val["範囲外"] = "なし"           # 変異: 範囲外を空にする
            return v
        with mutate(Scene, "gouryuu", gouryuu_drops_kui):
            s = Scene()
            s.receive("接続状態(A)", "観測機構1", "確立", 0.8, evidence="e1")
            s.ring.declare_root("e1")
            v = s.gouryuu("接続状態(A)")
            leaked = v.payload.val["範囲外"] != "《◫》"
        return leaked
    results.append(probe("合流で《◫範囲外》を消さない", n5))

    # N6 中立な帳簿を作らない
    def n6():
        orig = Scene.gouryuu
        def gouryuu_neutral(self, taisho, margin=0.2):
            v = orig(self, taisho, margin)
            # 変異: 合流の判断を『誰のものでもない』記録にする
            i = self.ring.M.records.index(v)
            self.ring.M.records[i] = RE.Record(
                record_id=v.record_id, subject_ref="(中立)",
                recorded_tau=v.recorded_tau, record_seq=v.record_seq,
                payload=v.payload, source_ref="ledger:neutral")
            return self.ring.M.records[i]
        with mutate(Scene, "gouryuu", gouryuu_neutral):
            s = Scene()
            s.receive("接続状態(A)", "観測機構1", "確立", 0.8, evidence="e1")
            s.ring.declare_root("e1")
            v = s.gouryuu("接続状態(A)")
            leaked = v.subject_ref != "B" or not v.source_ref.startswith("subject:")
        return leaked
    results.append(probe("合流を『誰のものでもない』記録にしない", n6))

    # N7 合流の結果そのものが一つの判断として記録される
    def n7():
        def gouryuu_no_record(self, taisho, margin=0.2):
            reports = [x for x in self.ring.M.records
                       if x.payload.name == f"報告({taisho})"]
            # 変異: 計算するだけで記録しない
            return type("R", (), {"payload": type("P", (), {
                "val": {"報告件数": len(reports)}})()})()
        with mutate(Scene, "gouryuu", gouryuu_no_record):
            s = Scene()
            s.receive("接続状態(A)", "観測機構1", "確立", 0.8, evidence="e1")
            s.gouryuu("接続状態(A)")
            leaked = not any("合流(" in x.payload.name for x in s.ring.M.records)
        return leaked
    results.append(probe("合流の結果を記録しないことがない", n7))

    # N8 tm_state の ≟ を潰さない
    def n8():
        import tm_state as _TS
        def resolve_majority(self, name, margin=0.2, eps=1e-9):
            claims = self._pending.get(name, {})
            if not claims:
                return None
            # 変異: 確信差を見ずに、最大の申し立てを採る
            best = max(claims.items(), key=lambda kv: kv[1][1])
            return best[1][0]
        with mutate(_TS.Store, "resolve", resolve_majority):
            s = Scene()
            s.receive("接続状態(A)", "観測機構1", "確立", 0.80, evidence="e1",
                      to_store=True)
            s.receive("接続状態(A)", "観測機構2", "切断", 0.65, evidence="e2",
                      to_store=True)
            leaked = s.store.resolve("接続状態(A)") is not None
        return leaked
    results.append(probe("確信差を見ずに決着させない(≟を潰さない)", n8))

    return results
