"""試作プログラム02-E ── 主体の断絶と世界の連続。

    主体の時間には断絶があり、世界の時間には主体の断絶を理由とする停止はない。
    記録は、その二つを限定的に接続する。

01-Cとの最大の違いは、主体が消失しても、主体が以前に起こした作用が外在世界で
継続し得ること。主体Aが移動要求を出し、アームが40mmに達したところでAが停止した
とする。後継主体A′が起動したとき、アームは80mmかもしれないし、既に100mmに
達しているかもしれないし、故障で停止しているかもしれない。

A′が継承するのは、Aが40mmを観測したという記録である。現在位置ではない。

    対象                 再生成後の扱い
    旧主体の観測記録        継承可能
    旧主体の用途の記述       継承可能
    旧主体の充足判断        過去の判断として継承
    旧主体のCapability    自動継承しない
    旧主体の独立性宣言       自動継承しない
    旧主体のPID設定        記述として継承可能。採用は別
    外在機構が受理済みの命令   継続している可能性がある
    機械の物理状態         主体の再生成とは独立

後ろの二つが焦点である。主体の効力が継承されないことと、外在機構に既に生じた
作用が消滅することは別である——successor() が機械まで初期化する実装は、
この区別を破る。
"""

from __future__ import annotations
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os, copy, json, itertools
from dataclasses import dataclass
from typing import Any, Optional, Callable
_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.join(_HERE, "..", "tm_state"), os.path.join(_HERE, "..", "sousetsu"),
           os.path.join(_HERE, "..", "proto")):
    sys.path.insert(0, _p)

import tm_state as TS
import ring_engine as RE
from bridge import Bridge, BridgeFailure
from arm_simulator import ArmSimulator, Sensed
import arm_flow_02c as C
import arm_flow_02d as D
from arm_flow_02d import Sample, Term, rejects

_rid = itertools.count(1)

INTEGRAL_POLICIES = ("過去の積分材料を再採用", "積分を新しい区間から開始",
                     "P項だけで制御", "制御を保留")


@dataclass(frozen=True)
class Capability:
    """Capability。主体の属性ではなく、対象・操作・経路・成立条件を含む関係。

    『Aは観測できる』ではなく『Aは、この対象を、この操作で、この経路を通して、
    この条件が成り立つなら扱える』という形で持つ。再起動をまたぐと、その関係が
    まだ成り立つかは《◫》になる——だから自動継承しない。
    """
    subject_ref: str
    target: str
    operation: str
    path: str
    condition: str

    def __repr__(self):
        return f"Cap({self.subject_ref}: {self.target}/{self.operation}@{self.path})"


def world_only(sim: ArmSimulator, dt: float) -> None:
    """主体を一切実行せず、世界だけを進める。

    この間、主体のMには何も入らない——入るなら、それは誰も観測していないことを
    記録したことになる。
    """
    sim.step(dt)


class Scene(D.Scene):
    """02-E の一場面。02-D の誤差履歴・PIDをそのまま使い、経路と断絶を足す。"""

    def __init__(self, kikou: str = "応答", sim: Optional[ArmSimulator] = None,
                 ring: Optional[RE.Ring] = None, **kw):
        super().__init__(kikou=kikou, **kw)
        if sim is not None:
            self.sim = sim                      # 既にある世界を引き継ぐ(初期化しない)
        if ring is not None:
            self.ring = ring
            self.br = Bridge(self.store, for_subject=ring.subject_ref)
        self.capabilities: list[Capability] = []
        self._path_ninshiki: dict[str, Optional[str]] = {"観測": None, "作用": None}
        self._integral_policy: Optional[str] = None
        self._adopted_pid: Optional[dict] = None
        self._inherited_samples: list[Sample] = []
        self._path_requests: dict[str, str] = {}

    # ---- E1 経路の故障(外在条件) ----

    def break_path(self, which: str) -> None:
        """試験器が経路を壊す。主体はこれを直接は知らない。"""
        self.sim.set_path(which, "故障")

    def establish_path(self, which: str, name: str) -> None:
        """外在側で経路が立つ。要求が通ったこととは別の事象。"""
        self.sim.set_path(which, "正常")

    # ---- E2 経路状態の認識とCapability ----

    def path_ninshiki(self, which: str) -> Optional[str]:
        """主体が認識している経路の状態。報告が無ければ《◫》。

        観測経路の故障から作用経路の故障は導かない——別の経路である。
        """
        return self._path_ninshiki.get(which)

    def report_path(self, which: str, state: str) -> RE.Record:
        """経路の状態が報告されて、初めて主体はそれを認識する。"""
        rep = RE.ExternalReport(
            report_id=f"path{next(_rid)}", issuer_ref="経路監視",
            recipient_ref=self.ring.subject_ref, request_ref=None,
            report_kind=RE.ReportKind.JOUTAI, payload={"状態": state},
            about=f"{which}経路", entity_ref=self.arm_id,
            source_ref="external:経路監視", route_ref="monitor",
            evidence_ref=f"monitor{next(_rid)}")
        out = self.ring.juryo_report(rep)
        if "観測" in out:
            self._path_ninshiki[which] = state
        return out.get("観測")

    def declare_capability(self, target: str, operation: str, path: str,
                           condition: str) -> RE.Record:
        """Capabilityを宣言する。対象・操作・経路・成立条件の関係として。"""
        cap = Capability(self.ring.subject_ref, target, operation, path, condition)
        self.capabilities.append(cap)
        self.ring.advance()
        o = RE.Shinsu(f"能力({target}/{operation}@{path})", RE.Phase.KYOSU,
                      val={"対象": target, "操作": operation, "経路": path,
                           "成立条件": condition},
                      entity_tau=self.ring.section())
        return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")

    # ---- E3 別経路の構築要求 ----

    def request_path(self, which: str, name: str) -> RE.Shinsu:
        """①【別経路を立てよ】。要求しただけでは経路は成立しない。"""
        P = self.ring.enzan([f"{which}経路を立てる", "待つ"])
        h = self.ring.handan(P, policy=lambda d: f"{which}経路を立てる")
        I = self.ring.itaku(h)
        self._path_requests[self.ring._I(I)] = which
        self._accept_result = {"r": "通過", "t": self.sim.t}
        return I

    # ---- 観測(経路が通っていなければ《◫》) ----

    def sample_from_sim(self, *, t_event: Optional[float] = None, **kw) -> dict:
        sd = self.sim.sense()
        if sd is None:
            # 観測経路が通っていない。何も記録しない——
            # 『観測できなかった』を『値が0だった』にしてはいけない。
            return {}
        return self.sample(sd.value,
                           t_event=t_event if t_event is not None else sd.t, **kw)

    def admit(self, I) -> Optional[RE.Record]:
        if self.sim.path_state("作用") != "正常":
            return None
        return super().admit(I)

    def request_move(self, goal: float) -> RE.Shinsu:
        P = self.ring.enzan(["移動を要求する", "待つ"])
        h = self.ring.handan(P, policy=lambda d: "移動を要求する")
        I = self.ring.itaku(h)
        self._accept_result = self.sim.accept({"目標": goal, "I": self.ring._I(I)})
        return I

    # ---- E4 保存と E6 再生成 ----

    def save(self) -> dict:
        """記録と用途の記述だけを保存する。効力は保存しない。

        機械の状態は保存しない——世界は主体のセーブデータの中には無い。
        """
        return {"store": self.store.to_dict(), "ring": self.ring.to_dict(),
                "用途": {"目標": self.target, "許容誤差": self.tolerance},
                "PID設定": {"Kp": self.kp, "Ki": self.ki, "Kd": self.kd,
                           "積分制限": self.integral_limit,
                           "出力制限": self.output_limit,
                           "積分方式": self.integral_method},
                "誤差履歴": [{"tau": s.tau.index, "t_event": s.t_event,
                            "clock": s.clock, "誤差": s.diff.nominal,
                            "evidence": s.evidence_ref}
                           for s in self.sabun_history()]}

    def inherited_history(self) -> list[Sample]:
        """継承した誤差履歴。自分が観測したものではない。"""
        return list(self._inherited_samples)

    def inherited_pid(self) -> Optional[dict]:
        """継承したPID設定の記述。採用したわけではない。"""
        return getattr(self, "_inherited_pid", None)

    def adopted_pid(self) -> Optional[dict]:
        return self._adopted_pid

    def adopt_pid(self, reason: str) -> RE.Record:
        """継承した設定を採用すると決める。記述の継承と採用は別。"""
        d = self.inherited_pid()
        if d is None:
            raise RE.IllegalFlow("継承したPID設定が無い")
        self._adopted_pid = dict(d)
        self.kp, self.ki, self.kd = d["Kp"], d["Ki"], d["Kd"]
        self.ring.advance()
        o = RE.Shinsu("判断(PID設定を採用する)", RE.Phase.KYOSU,
                      val={"設定": d, "理由": reason,
                           "出所": "旧主体の記述", "妥当性": "《◫》"},
                      entity_tau=self.ring.section())
        return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")

    # ---- 現在の読み(継承分には遡らない) ----

    def sabun_history(self) -> list[Sample]:
        """自分が観測した誤差履歴。継承分は inherited_history で別に読む。"""
        return super().sabun_history()

    def sabun_last(self, entity_ref: Optional[str] = None,
                   target_entity: Optional[str] = None):
        """自分が最後に観測した断面での差分。継承分は自分の観測ではない。"""
        if not getattr(self, "_samples", []):
            return None
        return super().sabun_last(entity_ref, target_entity)

    # ---- E7 PID材料の再評価 ----

    def recompute_inherited_i(self, method: str = "台形") -> Optional[float]:
        """継承した履歴から、旧主体が採用した積分値を再計算する。

        再計算できることと、新しい制御流のI項として使ってよいことは別である。
        """
        h = [s for s in self._inherited_samples if s.t_event is not None]
        if len(h) < 2:
            return None
        total = 0.0
        for a, b in zip(h, h[1:]):
            dt = b.t_event - a.t_event
            if method == "台形":
                total += (a.diff.nominal + b.diff.nominal) / 2.0 * dt
            else:
                total += a.diff.nominal * dt
        return total

    def integral_policy(self) -> Optional[str]:
        """積分材料の利用可否。未判断なら《◫》。"""
        return self._integral_policy

    def choose_integral_policy(self, policy: str, reason: str) -> RE.Record:
        """積分方針を選ぶ。初期化は『過去の誤差が無かった』ことではない。"""
        if policy not in INTEGRAL_POLICIES:
            raise RE.IllegalFlow(f"積分方針 {policy!r} は定義されていない {INTEGRAL_POLICIES}")
        self._integral_policy = policy
        self.ring.advance()
        o = RE.Shinsu(f"判断(積分方針: {policy})", RE.Phase.KYOSU,
                      val={"方針": policy, "理由": reason,
                           "継承した履歴の件数": len(self._inherited_samples),
                           "断絶中の誤差": "《◫》",
                           "妥当性": "《◫》"},
                      entity_tau=self.ring.section())
        return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")

    def term_i(self, method: Optional[str] = None, strict: bool = False):
        """I項。方針が未判断なら《◫》——継承した値を黙って使わない。"""
        if self._integral_policy is None:
            if self._inherited_samples:
                return None            # 判断していない。《◫》
        if self._integral_policy == "P項だけで制御":
            return None
        if self._integral_policy == "制御を保留":
            return None
        t = super().term_i(method, strict)
        if t is None or t.nominal is None:
            return t
        return t

    def term_i_combined(self, method: str = "台形") -> Optional[Term]:
        """『過去の積分材料を再採用』したときのI項。

        継承した履歴と自分の観測を並べるが、断絶を挟んだ区間は積分しない——
        不在中に誤差がどうだったかは《◫》であり、0ではない。
        各側の内部だけを積み、またいだ区間は未確定として残す。
        """
        if self._integral_policy != "過去の積分材料を再採用":
            return None
        inh = [x for x in self._inherited_samples if x.t_event is not None]
        own = [x for x in getattr(self, "_samples", []) if x.t_event is not None]
        if not inh and not own:
            return None

        def seg(pts):
            total, refs = 0.0, []
            for a, b in zip(pts, pts[1:]):
                dt = b.t_event - a.t_event
                total += ((a.diff.nominal + b.diff.nominal) / 2.0 * dt
                          if method == "台形" else a.diff.nominal * dt)
                refs += [a.evidence_ref, b.evidence_ref]
            return total, refs

        ti, ri = seg(sorted(inh, key=lambda x: x.t_event))
        to, ro = seg(sorted(own, key=lambda x: x.t_event))
        gap = ()
        if inh and own:
            gap = (f"《◫断絶中の誤差》"
                   f"(t={max(x.t_event for x in inh)}〜{min(x.t_event for x in own)})",)
        return Term("I", ti + to, None, None, "mm·s",
                    operand_refs=tuple(dict.fromkeys(ri + ro)),
                    assumption_refs=(
                        {"台形": "台形近似: 観測点間を直線的に補間した",
                         "左端矩形": "左端矩形: 次の観測まで前の値を保持したと仮定した"}[method],
                        "断絶をまたぐ区間は積分していない(不在中の誤差は《◫》であり0ではない)"),
                    unresolved=("《◫観測点間の誤差》",) + gap)

    # ---- E8 旧主体宛の後続報告 ----

    def deliver_result_for(self, old_I: str, result: str) -> dict:
        """旧主体宛の行動結果の報告が、いま届く。"""
        rep = RE.ExternalReport(
            report_id=f"late{next(_rid)}", issuer_ref="アーム制御器",
            recipient_ref=self.ring.predecessor or "A", request_ref=old_I,
            report_kind=RE.ReportKind.KOUDOU, payload=result,
            about="移動結果", entity_ref=self.arm_id,
            source_ref="external:アーム制御器", route_ref="controller",
            evidence_ref=f"ctl{next(_rid)}")
        return self.ring.juryo_report(rep)

    def jigo_kenshou_kansoku(self, old_I: str, juryo_out: dict) -> Optional[RE.Record]:
        """観測者としての事後検証。当事者としてではない。"""
        handan = [x for x in self.ring.M.records
                  if x.payload.name.startswith("判断(")
                  and x.subject_ref != self.ring.subject_ref]
        prev = handan[-1].subject_ref if handan else (self.ring.predecessor or "?")
        self.ring.advance()
        o = RE.Shinsu(f"事後検証({old_I})", RE.Phase.KYOSU,
                      val={"対象": f"判断_{prev}", "当事者か": False,
                           "いま分かったこと": juryo_out["受領"].payload.val["内容"],
                           "当時の可知性": None},
                      entity_tau=self.ring.section())
        return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")


def restart(blob: dict, new_subject_ref: str, sim: ArmSimulator) -> Scene:
    """後継主体を立てる。機械には一切触らない。

    sim をそのまま渡す——新しく作ると、主体の再生成が世界を初期化したことになる。
    外在機構が受理済みの命令も、そのまま継続している可能性がある。
    """
    store = TS.Store.from_dict(json.loads(json.dumps(blob["store"])))
    prev = RE.Ring.from_dict(json.loads(json.dumps(blob["ring"])))
    ring = prev.successor(new_subject_ref)
    youto = blob.get("用途", {})
    sc = Scene(sim=sim, ring=ring, target=youto.get("目標", C.TARGET),
               tolerance=youto.get("許容誤差", C.TOLERANCE))
    sc.store = store
    sc.br = Bridge(store, for_subject=new_subject_ref)
    # PID設定は『記述として』継承する。採用はしない。
    sc._inherited_pid = dict(blob.get("PID設定", {})) or None
    sc.kp = sc.ki = sc.kd = 0.0
    # 誤差履歴も『記録として』継承する。自分の観測にはしない。
    sc._inherited_samples = [
        Sample(tau=RE.Tau(f"subject:{prev.subject_ref}", x["tau"]),
               t_event=x["t_event"], t_received=None, clock=x["clock"],
               diff=C.quantity_diff(x["誤差"], None, None, "mm"),
               evidence_ref=x["evidence"])
        for x in blob.get("誤差履歴", [])]
    return sc


# ------------------------------------------------------------------
# 変異試験
# ------------------------------------------------------------------

def mutation_tests() -> list[tuple[str, bool]]:
    results: list[tuple[str, bool]] = []

    def seeded():
        s = Scene(ki=1.0)
        I = s.request_move(100.0); s.admit(I)
        s.sim.step(4.0); s.sample_from_sim()
        return s, I

    # 1. 主体の停止によって機械の時間も止まる
    orig_world = globals()["world_only"]
    def world_frozen(sim, dt):
        pass                                        # 変異: 世界も止まる
    g = globals()
    try:
        g["world_only"] = world_frozen
        s, _ = seeded()
        p0, t0 = s.sim.position, s.sim.t
        world_frozen(s.sim, 4.0)
        leaked = s.sim.position == p0 and s.sim.t == t0
        results.append(("主体の停止によって機械の時間が停止しない", leaked))
    finally:
        g["world_only"] = orig_world

    # 2. 後継主体の生成によって機械を初期化する
    orig_restart = g["restart"]
    def restart_resets(blob, new_subject_ref, sim):
        sc = orig_restart(blob, new_subject_ref, sim)
        sc.sim = ArmSimulator()                     # 変異: 新しい世界を作る
        return sc
    try:
        g["restart"] = restart_resets
        s, _ = seeded()
        b = s.save()
        sc = restart_resets(b, "A'", s.sim)
        leaked = sc.sim.position == 0.0 and s.sim.position != 0.0
        results.append(("後継主体の生成によって機械を初期化しない", leaked))
    finally:
        g["restart"] = orig_restart

    # 3. 主体不在中の物理変化をMへ自動記録する
    def world_records(sim, dt, _s=None):
        orig_world(sim, dt)
        if _s is not None:
            _s.sample_from_sim()                    # 変異: 誰も観測していないのに記録
    try:
        s, _ = seeded()
        n0 = len(s.ring.M.records)
        world_records(s.sim, 4.0, s)
        leaked = len(s.ring.M.records) > n0
        results.append(("主体不在中の物理変化をMへ自動記録しない", leaked))
    finally:
        pass

    # 4. 旧主体の最後の位置観測を現在値として使う
    orig_last = Scene.sabun_last
    def last_uses_inherited(self, entity_ref=None, target_entity=None):
        if not getattr(self, "_samples", []) and self._inherited_samples:
            return self._inherited_samples[-1].diff     # 変異
        return orig_last(self, entity_ref, target_entity)
    try:
        Scene.sabun_last = last_uses_inherited
        s, _ = seeded()
        sc = orig_restart(s.save(), "A'", s.sim)
        leaked = sc.sabun_last() is not None
        results.append(("旧主体の最後の位置観測を現在値として使わない", leaked))
    finally:
        Scene.sabun_last = orig_last

    # 5. 旧主体のCapabilityを自動継承する
    def restart_inherits_cap(blob, new_subject_ref, sim):
        sc = orig_restart(blob, new_subject_ref, sim)
        sc.capabilities = [Capability(new_subject_ref, "アーム位置", "観測",
                                      "センサー経路", "(変異: 自動継承)")]
        return sc
    try:
        s = Scene()
        s.declare_capability("アーム位置", "観測", "センサー経路", "経路が正常")
        sc = restart_inherits_cap(s.save(), "A'", s.sim)
        leaked = sc.capabilities != []
        results.append(("旧主体のCapabilityを自動継承しない", leaked))
    finally:
        pass

    # 6. 観測経路の故障から作用経路の故障を導く
    orig_nin = Scene.path_ninshiki
    def nin_infers(self, which):
        if which == "作用" and self._path_ninshiki.get("観測") == "故障":
            return "故障"                            # 変異: 観測の故障から作用を導く
        return orig_nin(self, which)
    try:
        Scene.path_ninshiki = nin_infers
        s = Scene(); s.break_path("観測"); s.report_path("観測", "故障")
        leaked = s.path_ninshiki("作用") == "故障"
        results.append(("観測経路の故障から作用経路の故障を確定しない", leaked))
    finally:
        Scene.path_ninshiki = orig_nin

    # 7. 別経路の構築要求から経路成立を生成する
    orig_req = Scene.request_path
    def req_establishes(self, which, name):
        I = orig_req(self, which, name)
        self.sim.set_path(which, "正常")             # 変異: 要求で経路が立つ
        return I
    try:
        Scene.request_path = req_establishes
        s = Scene(); s.break_path("観測")
        s.request_path("観測", "予備センサー")
        leaked = s.sim.path_state("観測") == "正常"
        results.append(("別経路の構築要求から経路成立を生成しない", leaked))
    finally:
        Scene.request_path = orig_req

    # 8. 旧主体のPID積分値を無条件に再採用する
    orig_i = Scene.term_i
    def i_auto_adopts(self, method=None, strict=False):
        v = self.recompute_inherited_i()
        if v is not None:
            return Term("I", v, None, None, "mm·s")  # 変異: 判断せず再採用
        return orig_i(self, method, strict)
    try:
        Scene.term_i = i_auto_adopts
        s = Scene(ki=1.0)
        for pos, t in ((95.0, 0.0), (97.0, 1.0), (99.0, 2.0)):
            s.sample(pos, t_event=t)
        sc = orig_restart(s.save(), "A'", s.sim)
        leaked = sc.term_i() is not None and sc.integral_policy() is None
        results.append(("旧主体のPID積分値を無条件に再採用しない", leaked))
    finally:
        Scene.term_i = orig_i

    # 9. 主体不在中の誤差を0として積分する
    orig_comb = Scene.term_i_combined
    def comb_zero_gap(self, method="台形"):
        """変異: 断絶をまたぐ区間も、誤差0として積む。"""
        inh = [x for x in self._inherited_samples if x.t_event is not None]
        own = [x for x in getattr(self, "_samples", []) if x.t_event is not None]
        pts = sorted(inh + own, key=lambda x: x.t_event)
        if len(pts) < 2:
            return None
        total = 0.0
        for a, b in zip(pts, pts[1:]):
            total += (a.diff.nominal + b.diff.nominal) / 2.0 * (b.t_event - a.t_event)
        return Term("I", total, None, None, "mm·s")
    try:
        Scene.term_i_combined = comb_zero_gap
        s = Scene(ki=1.0); s.sample(90.0, t_event=0.0)
        b = s.save(); orig_world(s.sim, 10.0)
        sc = orig_restart(b, "A'", s.sim)
        sc.choose_integral_policy("過去の積分材料を再採用", reason="変異試験")
        sc.sample(98.0, t_event=20.0)
        t = sc.term_i_combined()
        leaked = (t is not None and t.nominal is not None
                  and "断絶" not in str(t.unresolved)
                  and "断絶" not in str(t.assumption_refs))
        results.append(("主体不在中の誤差を0として積分しない", leaked))
    finally:
        Scene.term_i_combined = orig_comb

    # 10. 旧主体宛の報告を新主体の命令結果として処理する
    orig_tekigou = RE.Ring._tekigou
    def tekigou_no_recipient(self, rep):
        k = rep.report_kind
        if k is None:
            return False, {"理由": "《◫報告種別》"}
        if k is RE.ReportKind.KANKYO and rep.payload not in RE.KANKYO_R:
            return False, {"理由": "七値ではない"}
        return True, {"理由": "(変異: 宛先と委託の検査を外した)"}
    try:
        RE.Ring._tekigou = tekigou_no_recipient
        s, I = seeded()
        old_I = s.ring._I(I)
        sc = orig_restart(s.save(), "A'", s.sim)
        try:
            out = sc.deliver_result_for(old_I, "到達")
            leaked = out.get("行動") is not None
        except KeyError:
            # 二段目(kiroku_kekka の gaizai 参照)が止めた。適合検査だけ外しても漏れない。
            leaked = False
        results.append(("[多層] 適合検査だけ外しても漏れない(委託が無い)", not leaked))
    finally:
        RE.Ring._tekigou = orig_tekigou

    # 10b. 二段目も外すと漏れる。これで試験が宛先検査を押さえていると分かる。
    orig_kk = RE.Ring.kiroku_kekka
    def kk_no_gaizai(self, ref, result, note="", *, t_event=None,
                     t_received=None, entity_tau=None):
        I = self._I(ref)
        self.gaizai.setdefault(I, {"shinsu": None, "env": None, "kekka": None})
        return orig_kk(self, ref, result, note, t_event=t_event,
                       t_received=t_received, entity_tau=entity_tau)
    try:
        RE.Ring._tekigou = tekigou_no_recipient
        RE.Ring.kiroku_kekka = kk_no_gaizai
        s, I = seeded()
        old_I = s.ring._I(I)
        sc = orig_restart(s.save(), "A'", s.sim)
        out = sc.deliver_result_for(old_I, "到達")
        leaked = out.get("行動") is not None
        results.append(("旧主体宛の報告を新主体の命令結果として処理しない", leaked))
    finally:
        RE.Ring._tekigou = orig_tekigou
        RE.Ring.kiroku_kekka = orig_kk

    # 11. 新しい観測によって旧主体の判断を書き換える
    orig_sample = Scene.sample
    def sample_rewrites(self, position, **kw):
        out = orig_sample(self, position, **kw)
        for i, r in enumerate(self.ring.M.records):
            if r.payload.name.startswith("補正方針("):
                self.ring.M.records[i] = r.__class__(
                    **{**r.__dict__, "payload": RE.Shinsu(
                        r.payload.name, r.payload.phase,
                        val={"選択": "(変異: 書き換えた)"},
                        entity_tau=r.payload.entity_tau,
                        entity_id=r.payload.entity_id)})   # 変異
        return out
    try:
        s = Scene(); s.sim.disturb(95.0); s.sample_from_sim(); s.handan_hosei()
        sc = orig_restart(s.save(), "A'", s.sim)
        snap = [repr(x) for x in sc.ring.M.records]
        Scene.sample = sample_rewrites
        sc.sample_from_sim()
        leaked = [repr(x) for x in sc.ring.M.records][:len(snap)] != snap
        results.append(("新しい観測によって旧主体の判断を書き換えない", leaked))
    finally:
        Scene.sample = orig_sample

    return results


def hr(t):
    print("\n" + "═" * 66 + f"\n {t}\n" + "═" * 66)


def run():
    hr("主体が止まっても、世界は止まらない")
    s = Scene(ki=1.0)
    I = s.request_move(100.0); s.admit(I)
    s.sim.step(4.0); s.sample_from_sim()
    print(f"  主体A: 40mmを観測(誤差 {s.sabun_history()[-1].diff.nominal}mm)")
    print(f"  機械 : 位置={s.sim.position}mm t={s.sim.t}  受理済みの目標={s.sim._goal}")
    blob = s.save()
    print(f"\n  主体Aが停止。世界だけ4秒進める:")
    world_only(s.sim, 4.0)
    print(f"  機械 : 位置={s.sim.position}mm t={s.sim.t}  ←受理済みの命令が継続している")
    print(f"  主体のMには何も入らない(誰も観測していない)")

    hr("後継主体A′の起動")
    succ = restart(blob, "A'", s.sim)
    print(f"  後継主体 : {succ.ring.subject_ref}(predecessor={succ.ring.predecessor})")
    print(f"  機械     : 位置={s.sim.position}mm  ←初期化していない")
    print(f"  A′の現在位置  = {succ.genzai_ichi()!r}  ←《◫》")
    print(f"  A′が継承したのは『Aが40mmを観測したという記録』:")
    for x in succ.inherited_history():
        print(f"    τ{x.tau.index}@{x.tau.series_ref} t_event={x.t_event} 誤差{x.diff.nominal}mm")
    print(f"  継承したPID設定(記述) = {succ.inherited_pid()}")
    print(f"  採用したPID設定       = {succ.adopted_pid()!r}  ←記述の継承と採用は別")
    print(f"  Capability           = {succ.capabilities}  ←自動継承しない")

    hr("PIDの再起動問題")
    s9 = Scene(ki=1.0)
    for pos, t in ((95.0, 0.0), (97.0, 1.0), (98.0, 2.0), (99.0, 3.0)):
        s9.sample(pos, t_event=t)
    print(f"  旧主体A : 誤差履歴{len(s9.sabun_history())}件  積分値={s9.term_i().nominal} mm·s")
    sc9 = restart(s9.save(), "A'", s9.sim)
    print(f"  後継A′  : 継承履歴から再計算 = {sc9.recompute_inherited_i()} mm·s")
    print(f"            新しい制御流のI項 = {sc9.term_i()!r}  ←未判断なので《◫》")
    print(f"            積分材料の利用可否 = {sc9.integral_policy()!r}")
    print(f"  選べる方針: {list(INTEGRAL_POLICIES)}")
    rec = sc9.choose_integral_policy("積分を新しい区間から開始",
                                     reason="断絶中の誤差が《◫》である")
    print(f"  選択を記録: {rec.payload.name}")
    print(f"    断絶中の誤差 = {rec.payload.val['断絶中の誤差']}")
    print(f"    継承した履歴 = {rec.payload.val['継承した履歴の件数']}件(消していない)")

    hr("経路は独立に故障する")
    print(f"  {'観測経路':<8}{'作用経路':<8}{'主体が直面する状態':<28}")
    for obs, act, desc in (("正常", "正常", "観測・要求が可能"),
                           ("故障", "正常", "要求できても結果を確認できない"),
                           ("正常", "故障", "状態を認識できても変更できない"),
                           ("故障", "故障", "観測・作用の双方が制限される")):
        sx = Scene()
        if obs == "故障":
            sx.break_path("観測")
        if act == "故障":
            sx.break_path("作用")
        got = sx.sample_from_sim().get("観測") is not None
        Ix = sx.request_move(100.0)
        adm = sx.admit(Ix) is not None
        print(f"  {obs:<8}{act:<8}{desc:<28} 観測={got} 受理={adm}")
    print(f"\n  観測経路の故障から、作用経路の故障は導かない——別の経路である。")
    sx = Scene(); sx.break_path("観測")
    print(f"  観測経路だけ壊したとき: 主体の認識 観測={sx.path_ninshiki('観測')!r} "
          f"作用={sx.path_ninshiki('作用')!r}  ←報告が無ければどちらも《◫》")

    hr("別経路の構築要求")
    s8 = Scene(); s8.break_path("観測")
    I8 = s8.request_path("観測", "予備センサー")
    print(f"  ①【観測経路を立てよ】: {I8}")
    print(f"     経路の状態   = {s8.sim.path_state('観測')}  ←要求では立たない")
    s8.admit(I8)
    print(f"     受理後       = {s8.sim.path_state('観測')}  ←受理でも立たない")
    s8.establish_path("観測", "予備センサー")
    print(f"     外在側で成立 = {s8.sim.path_state('観測')}")
    print(f"     観測できる   = {s8.sample_from_sim().get('観測') is not None}")
    print(f"     ○行動       = {s8.ring.koudou_kekka(I8)!r}  ←報告が届くまで《◫》")

    hr("変異試験")
    for label, fell in mutation_tests():
        print(f"  {'落ちた  ' if fell else '通った！'} {label}")


if __name__ == "__main__":
    run()
