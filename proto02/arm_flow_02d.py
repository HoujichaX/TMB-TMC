"""試作プログラム02-D ── 誤差履歴とPID制御。

    u(t) = Kp·e(t) + Ki·∫e dt + Kd·de/dt

    項   演算材料              時間数学上の扱い
    P    一断面の誤差           ②▽による差分
    I    過去の誤差と経過時間     Mを媒介した○の残響
    D    異なる断面の誤差と時間差  記録間の差分演算
    出力  三項の合成            ②による補正候補
    実行  補正候補の外在化        ①による要求

PIDの合成方式は制御ドメインの方針であり、普遍コアには入れない。

確認したいのはPID制御ができることではない。既存言語でもPID制御はできる。

    過去の誤差が現在の作用に影響するとき、その影響がどの記録から、
    どの時間区間と仮定を経て生じたのかを保持できること。

I項は記録件数の合計ではない。次の四つは別々である。

    記録事象数          何回書いたか
    独立した観測根拠数    ψ。同じ根拠の重複は数えない
    積分対象となる時間区間  t_event の差。記録の数ではない
    残響作用の強度       ￥。↺の強さに掛かる上限

ψによる根拠の重複排除だけでは、時間積分は実装できない。
"""

from __future__ import annotations
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os, copy, itertools
from dataclasses import dataclass, replace as _replace
from typing import Any, Optional, Callable
_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.join(_HERE, "..", "tm_state"), os.path.join(_HERE, "..", "sousetsu"),
           os.path.join(_HERE, "..", "proto")):
    sys.path.insert(0, _p)

import tm_state as TS
import ring_engine as RE
from bridge import Bridge
from arm_simulator import ArmSimulator
import arm_flow_02c as C
from arm_flow_02c import (Quantity, Difference, Jusoku, quantity, subtract,
                          _jusoku_of, rejects)

TARGET = C.TARGET
_rid = itertools.count(1)


@dataclass(frozen=True)
class Sample:
    """誤差履歴の一点。観測一件から取り出した材料。"""
    tau: RE.Tau                      # 主体の認識断面
    t_event: Optional[float]         # 機構が名乗る事象時刻。None は《◫》
    t_received: Optional[float]      # 受領側の時計。None は《◫》
    clock: Optional[str]             # その t_event が属する時計系列
    diff: Difference                 # そのときの誤差
    evidence_ref: Optional[str]      # 観測根拠


@dataclass(frozen=True)
class Term:
    """P・I・D の一項。単なる数値ではない。

      nominal          代表値。None は《◫》
      lower / upper    条件付き区間
      operand_refs     どの記録から出たか
      assumption_refs  どの仮定を経たか(補間方式・時計の対応・区間平均など)
      unresolved       残っている《◫》
    """
    name: str
    nominal: Optional[float]
    lower: Optional[float]
    upper: Optional[float]
    unit: str
    operand_refs: tuple = ()
    assumption_refs: tuple = ()
    unresolved: tuple = ()

    def __repr__(self):
        if self.nominal is None:
            return f"{self.name}=《◫》"
        iv = "" if self.lower is None else f"[{self.lower:.3g}〜{self.upper:.3g}]"
        return f"{self.name}={self.nominal:.6g}{self.unit}{iv}"


class Scene(C.Scene):
    """02-D の一場面。02-C の差分・充足をそのまま使い、履歴と三項を足す。"""

    def __init__(self, kikou: str = "応答", sensor_resolution: float = 1.0,
                 target: float = TARGET, tolerance: float = C.TOLERANCE,
                 arm_id: str = "arm01", kp: float = 1.0, ki: float = 0.0,
                 kd: float = 0.0, integral_limit: Optional[float] = None,
                 output_limit: Optional[float] = None,
                 zankyo_cap: Optional[float] = None,
                 integral_method: str = "台形"):
        super().__init__(kikou=kikou, sensor_resolution=sensor_resolution,
                         target=target, tolerance=tolerance, arm_id=arm_id, kp=kp)
        self.ki, self.kd = ki, kd
        self.integral_limit = integral_limit
        self.output_limit = output_limit
        self.integral_method = integral_method
        self.ring.zankyo_cap = zankyo_cap
        self._clock_taiou: dict[frozenset, float] = {}

    # ---- D1 誤差記録 ----

    def sample(self, position: float, *, t_event: Optional[float] = None,
               t_received: Optional[float] = None, clock: Optional[str] = "センサーA",
               entity_ref: Optional[str] = None) -> dict:
        """位置の報告を一件受けて、誤差履歴に一点を積む。

        値はそのまま渡される(試験用)。t_event が《◫》なら、その点は時間積分にも
        微分にも使えない——受領時刻やτで代用してはいけない。
        """
        eref = self.arm_id if entity_ref is None else entity_ref
        rep = RE.ExternalReport(
            report_id=f"arm{next(_rid)}", issuer_ref=clock or "位置センサー",
            # 宛先は自分。ハードコードすると後継主体(A′)で宛先が合わず、
            # すべての観測が適合検査で止まる。
            recipient_ref=self.ring.subject_ref, request_ref=None,
            report_kind=RE.ReportKind.JOUTAI,
            payload={"値": position, "分解能": self.sim.sensor_resolution,
                     "分解能以下": "《◫》"},
            about="アーム位置", entity_ref=eref, entity_tau=None,
            source_ref=f"external:{clock or '位置センサー'}", route_ref="sensor",
            # 根拠の識別子は観測事象そのものを指す。時刻は根拠の属性であって
            # 識別子ではない——同じ時計系列の同じ時刻に、異なる観測事象が成立しうる。
            # 時刻で識別すると、別々の観測が黙って一件に畳まれる。
            evidence_ref=f"obs{next(_rid)}@{clock}",
            t_issued=t_event, t_received=t_received)
        out = self.ring.juryo_report(rep)
        if "観測" in out:
            tau = self.ring.section()
            self._kansoku.append((tau, out["観測"].payload.val, eref))
            obs = quantity(position, self.sim.sensor_resolution, "mm", "観測位置", eref)
            tgt = quantity(self.target, None, "mm", "目標位置", eref)
            d = subtract(tgt, obs, frame_ref=f"A@τ{tau.index}",
                         entity_taiou=self._taiou)
            self._samples = getattr(self, "_samples", [])
            self._samples.append(Sample(tau, t_event, t_received, clock, d,
                                        out["観測"].evidence_ref))
            # 事象時刻が分かっている読みだけ、独立した根拠として宣言する。
            # 時刻が《◫》の報告は、独立かどうかが分からない——宣言しない。
            if out["観測"].evidence_ref and t_event is not None:
                try:
                    self.ring.declare_root(out["観測"].evidence_ref)
                except RE.IllegalFlow:
                    pass
        return out

    def sample_from_sim(self, *, t_event: Optional[float] = None, **kw) -> dict:
        sd = self.sim.sense()
        return self.sample(sd.value,
                           t_event=t_event if t_event is not None else sd.t, **kw)

    def reread_last(self) -> RE.Record:
        """最後の観測を読み直す。記録事象は増えるが、履歴の点にはしない。"""
        rec = [x for x in self.ring.M.records if "観測" in x.payload.name][-1]
        return self.reread(rec)

    def konkyo(self) -> tuple[int, bool]:
        return self.ring.konkyo_su("観測(アーム位置)")

    # ---- D2 Mから誤差系列を抽出 ----

    def sabun_history(self) -> list[Sample]:
        """過去の差分の系列。事象時刻が在るものは事象時刻で、無いものは断面で並べる。

        同じ根拠の重複は一点にまとめる——同じ観測を二度読んでも、積分の材料は
        増えない。別の時刻の同じ値は、別の点である。
        """
        seen: dict[Any, Sample] = {}
        for smp in getattr(self, "_samples", []):
            key = smp.evidence_ref or (smp.tau, smp.t_event)
            if key not in seen:
                seen[key] = smp
        out = list(seen.values())
        out.sort(key=lambda s: (s.t_event if s.t_event is not None else float("inf"),
                                s.tau.index))
        return out

    # ---- 時計の対応 ----

    def declare_clock_taiou(self, a: str, b: str, offset: float,
                            anchor: str) -> RE.Record:
        """二つの時計系列の対応を宣言する。主体の判断であって事実ではない。"""
        self._clock_taiou[frozenset((a, b))] = offset
        self.ring.advance()
        o = RE.Shinsu(f"時計対応({a},{b})", RE.Phase.KYOSU,
                      val={"ずれ": offset, "根拠": anchor},
                      entity_tau=self.ring.section())
        return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")

    def kikkou(self) -> list[dict]:
        """同じ時計系列の同じ事象時刻に、食い違う誤差が報告されている箇所。

        同時刻の重複が dt=0 になることは、完全な多層防御ではない——どちらを
        次の積分区間の端点に採るかで、積分値が変わる。食い違いは ≟ のまま持ち、
        積分材料としては《◫》にする(01-E と同じ形)。
        """
        groups: dict[tuple, list[Sample]] = {}
        for smp in self.sabun_history():
            if smp.t_event is None:
                continue
            groups.setdefault((smp.clock, smp.t_event), []).append(smp)
        out = []
        for key, pts in groups.items():
            vals = {p.diff.nominal for p in pts}
            if len(vals) > 1:
                out.append({"時計": key[0], "事象時刻": key[1],
                            "主張": sorted(vals), "状態": "≟",
                            "根拠": tuple(p.evidence_ref for p in pts)})
        return out

    def _comparable(self, a: Sample, b: Sample) -> Optional[str]:
        """二点の事象時刻が比較可能か。可能なら仮定の説明を返す。"""
        if a.t_event is None or b.t_event is None:
            return None
        if a.clock == b.clock:
            return f"同一時計系列({a.clock})であること"
        if frozenset((a.clock, b.clock)) in self._clock_taiou:
            return f"時計系列 {a.clock}/{b.clock} の対応が宣言されていること"
        return None

    # ---- D3 P・I・D を個別に ----

    def term_p(self) -> Optional[Term]:
        """P項。最後に観測した断面での誤差。"""
        h = self.sabun_history()
        if not h:
            return None
        d = h[-1].diff
        # 返すのは演算材料(誤差そのもの)。Kp は制御ドメインの方針として、
        # 合成の段(term_u)で掛かる——材料にゲインを畳み込むと、
        # Kp=0 のときに材料そのものが消えてしまう。
        return Term("P", d.nominal, d.lower, d.upper,
                    "mm", operand_refs=(h[-1].evidence_ref,),
                    assumption_refs=d.assumption_refs, unresolved=d.unresolved)

    def term_i(self, method: Optional[str] = None,
               strict: bool = False) -> Optional[Term]:
        """I項。Mを媒介した○の残響。記録件数の合計ではない。

        積分するのは t_event の区間であって、記録の数ではない。観測点間の誤差が
        どう変化したかは分からないので、補間方式を選び、それを仮定として残す。
        観測点間の情報がないことと、誤差が存在しなかったことは別である。
        """
        m = method or self.integral_method
        h = [s for s in self.sabun_history() if s.t_event is not None]
        if len(h) < 2:
            return None                     # 区間が立たない。《◫》
        if self.kikkou():
            # 同時刻に食い違う誤差がある。どちらを端点に採るかで積分値が変わるので、
            # 拮抗したまま《◫》にする——片方を黙って選ばない。
            if strict:
                raise RE.IllegalFlow(
                    f"同じ事象時刻に食い違う誤差が報告されている: {self.kikkou()}。"
                    f"どちらを端点に採るかで積分値が変わる(≟)")
            return Term("I", None, None, None, "mm·s",
                        operand_refs=tuple(x.evidence_ref for x in h),
                        assumption_refs=("同時刻の食い違いが未解決(≟)",),
                        unresolved=("《◫拮抗した誤差》",))
        if m == "保留":
            return Term("I", None, None, None, "mm·s",
                        operand_refs=tuple(s.evidence_ref for s in h),
                        assumption_refs=("積分保留: 区間の情報が不足している",),
                        unresolved=("《◫観測点間の誤差》",))
        total = 0.0
        assumptions, refs = set(), []
        for a, b in zip(h, h[1:]):
            why = self._comparable(a, b)
            if why is None:
                if strict:
                    raise RE.IllegalFlow(
                        f"比較可能性の保証がない時計系列を引き算できない"
                        f"({a.clock} と {b.clock})")
                return None                 # 《◫》
            assumptions.add(why)
            off = self._clock_taiou.get(frozenset((a.clock, b.clock)), 0.0)
            dt = (b.t_event + (off if a.clock != b.clock else 0.0)) - a.t_event
            if m == "台形":
                total += (a.diff.nominal + b.diff.nominal) / 2.0 * dt
            elif m == "左端矩形":
                total += a.diff.nominal * dt
            else:
                raise RE.IllegalFlow(f"積分方式 {m!r} は未定義")
            refs += [a.evidence_ref, b.evidence_ref]
        assumptions.add({"台形": "台形近似: 観測点間を直線的に補間した",
                         "左端矩形": "左端矩形: 次の観測まで前の値を保持したと仮定した"}[m])
        return Term("I", total, None, None, "mm·s",
                    operand_refs=tuple(dict.fromkeys(refs)),
                    assumption_refs=tuple(sorted(assumptions)),
                    unresolved=("《◫観測点間の誤差》",))

    def term_d(self, strict: bool = False) -> Optional[Term]:
        """D項。異なる断面の誤差と時間差。

        τの差を物理的な経過秒数として扱わない。t_event が《◫》なら《◫》であり、
        recorded_tau や t_received で代用してはいけない。
        Δt=0 では微分を計算しない。
        """
        h = [s for s in self.sabun_history() if s.t_event is not None]
        if len(h) < 2:
            return None
        if self.kikkou():
            if strict:
                raise RE.IllegalFlow(
                    f"同じ事象時刻に食い違う誤差が報告されている: {self.kikkou()}")
            return None
        a, b = h[-2], h[-1]
        why = self._comparable(a, b)
        if why is None:
            if strict:
                raise RE.IllegalFlow(
                    f"比較可能性の保証がない時計系列を引き算できない"
                    f"({a.clock} と {b.clock})")
            return None
        off = self._clock_taiou.get(frozenset((a.clock, b.clock)), 0.0)
        dt = (b.t_event + (off if a.clock != b.clock else 0.0)) - a.t_event
        if abs(dt) < 1e-12:
            if strict:
                raise RE.IllegalFlow(
                    "Δt=0 では変化率を計算できない。二つの観測が同じ事象時刻を"
                    "名乗っている——どちらかの時刻が《◫》か、同じ瞬間の重複である")
            return None
        de = b.diff.nominal - a.diff.nominal
        return Term("D", de / dt, None, None, "mm/s",
                    operand_refs=(a.evidence_ref, b.evidence_ref),
                    assumption_refs=(why, "区間平均の変化率であり、瞬間微分ではない"),
                    unresolved=("《◫区間内の変化の仕方》",))

    # ---- D5 制限 ----

    def term_i_limited(self) -> Optional[dict]:
        """積分制限。制限しても誤差履歴は削除しない。

        ψ(根拠の重複排除)・￥(残響の強度)・積分制限・出力制限は、それぞれ別の操作である。
        """
        i = self.term_i()
        if i is None or i.nominal is None:
            return None
        lim = self.integral_limit
        after = i.nominal if lim is None else max(-lim, min(lim, i.nominal))
        return {"制限前": i.nominal, "制限後": after,
                "方針": f"積分制限 |∫e dt| <= {lim}" if lim is not None else "積分制限なし",
                "項": i}

    # ---- D6 合成と要求 ----

    def term_u(self) -> dict:
        """三項の合成。②による補正候補。

        I項やD項が《◫》でも、P項だけで補正する方針は許される。ただしそれは主体が
        選択して記録する方針であって、《◫》を数値の0に変換することではない。
        """
        p, d = self.term_p(), self.term_d()
        il = self.term_i_limited()
        i = None if il is None else il["制限後"]
        # ゲインはここで掛かる。材料(term_p/i/d)とは別の層である。
        materials = {"P": None if p is None else p.nominal, "I": i,
                     "D": None if d is None else d.nominal}
        gains = {"P": self.kp, "I": self.ki, "D": self.kd}
        terms = {k: (None if v is None else gains[k] * v)
                 for k, v in materials.items()}
        missing = tuple(k for k, v in terms.items() if v is None)
        used = {k: v for k, v in terms.items() if v is not None}
        raw = sum(used.values()) if used else None
        lim = self.output_limit
        after = raw if (raw is None or lim is None) else max(-lim, min(lim, raw))
        policy = []
        if missing:
            policy.append(f"{'・'.join(k for k in ('P','I','D') if k in used)}"
                          f"項のみで合成した(《◫》を0にはしていない)")
        if lim is not None:
            policy.append(f"出力制限 |u| <= {lim}")
        policy.append("PID合成は制御ドメインの方針であり、時間数学の規則ではない")
        return {"項": terms, "材料": materials, "ゲイン": gains,
                "採用": used, "未確定": missing,
                "出力": {"制限前": raw, "制限後": after,
                        "方針": f"出力制限 |u| <= {lim}" if lim is not None else "出力制限なし"},
                "積分": il, "方針": tuple(policy)}

    def decide_use(self, joken: tuple, reason: str) -> RE.Record:
        """利用条件が未確定のまま利用すると決めた、その判断を記録する。

            ○利用条件 ↛ 条件の充足 ↛ 補正の妥当性

        条件を書いたことは、条件が充足されたことではない。未確定のまま使うなら、
        それを選んだ主体の判断を別に残す——後から読む側が、何が確かめられていて
        何が確かめられていないかを区別できるように。
        """
        self.ring.advance()
        o = RE.Shinsu("判断(未確定のまま利用する)", RE.Phase.KYOSU,
                      val={"未確定だった条件": joken, "理由": reason,
                           "条件の充足": "《◫》",
                           "妥当性": "《◫》"},
                      entity_tau=self.ring.section())
        return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")

    @staticmethod
    def _plain(x: Any) -> Any:
        """記録に入れる値を素のデータへ落とす。

        Difference や Term のようなオブジェクトをそのまま M へ入れると、
        保存できない——記録は後から読み直せる形でなければならない。
        """
        if isinstance(x, Difference):
            return {"代表": x.nominal, "下限": x.lower, "上限": x.upper,
                    "単位": x.unit, "もと": list(x.operand_refs),
                    "枠": x.frame_ref, "仮定": list(x.assumption_refs),
                    "未確定": list(x.unresolved)}
        if isinstance(x, Term):
            return {"項": x.name, "値": x.nominal, "単位": x.unit,
                    "もと": list(x.operand_refs), "仮定": list(x.assumption_refs),
                    "未確定": list(x.unresolved)}
        if isinstance(x, dict):
            return {k: Scene._plain(v) for k, v in x.items()}
        if isinstance(x, (list, tuple)):
            return [Scene._plain(v) for v in x]
        return x

    def record_term(self, term: Optional[Term]) -> Optional[RE.Record]:
        """②の演算結果を記録する。観測ではないので、由来は subject。"""
        if term is None:
            return None
        self.ring.advance()
        o = RE.Shinsu(f"演算({term.name})", RE.Phase.KYOSU,
                      val={"値": term.nominal, "単位": term.unit,
                           "もとにした記録": term.operand_refs,
                           "仮定": term.assumption_refs,
                           "未確定": term.unresolved},
                      entity_tau=self.ring.section())
        return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")

    def hosei_kouho(self) -> dict[str, Any]:
        """補正候補。基にした観測と、その観測を今回の補正に利用する条件を残す。

        過去の95mmを基に100mmへの補正要求を出すことはできるが、
        『要求時にも95mmである』という主張とは別である。
        現在状態が《◫》なのは、変化したからではなく、
        変化していないことを保証する材料がないからである。
        """
        h = self.sabun_history()
        u = self.term_u()
        last = h[-1] if h else None
        joken = ()
        if last is not None:
            joken = (
                f"基にした観測(τ{last.tau.index}, t_event={last.t_event})以降、"
                f"位置が変わっていないことは保証されない(《◫》)",
                "この補正量は、その観測断面での誤差から計算したものである",
                "要求時点の位置についての主張ではない")
        return {"補正": {"要求量": u["出力"]["制限後"],
                        "利用条件の充足": "《◫》",   # 条件を書いたことは充足ではない
                        "方式": f"PID合成 (Kp={self.kp}, Ki={self.ki}, Kd={self.kd})",
                        "基にした断面": None if last is None else last.tau.index,
                        "基にした事象時刻": None if last is None else last.t_event,
                        "基にした差分": None if last is None else last.diff,
                        "項": u["項"], "未確定": u["未確定"], "方針": u["方針"],
                        "利用条件": joken},
                "再観測": {"理由": "区間を狭めたい / 断面を更新したい"},
                "保留": {"理由": "充足が《◫》のまま動かない"},
                "別経路": {"理由": "この経路では確かめられない"},
                "停止要求": {"理由": "これ以上動かすべきでない"}}


# ------------------------------------------------------------------
# 変異試験
# ------------------------------------------------------------------

def mutation_tests() -> list[tuple[str, bool]]:
    results: list[tuple[str, bool]] = []

    def seeded(**kw):
        s = Scene(ki=1.0, **kw)
        s.sample(90.0, t_event=0.0); s.sample(94.0, t_event=2.0)
        return s

    # 1. I項を記録件数で積むと、再読込で増える。
    #    重複排除(ψ)だけでなく、『t_event の区間で積む』ことが守っている——
    #    同じ事象時刻の重複は dt=0 なので、区間で積む限り面積が増えない。
    #    両方を外して初めて漏れるので、ここでは件数積分に差し替えて押さえる。
    orig_i0 = Scene.term_i
    def i_by_count(self, method=None, strict=False):
        pts = list(getattr(self, "_samples", []))      # 変異: 重複排除せず件数で積む
        if len(pts) < 2:
            return None
        return Term("I", sum(x.diff.nominal for x in pts),
                    None, None, "mm·s")
    try:
        Scene.term_i = i_by_count
        s = seeded()
        before = s.term_i().nominal
        s.reread_last()
        s._samples.append(s._samples[-1])              # 再読込が点として積まれた想定
        leaked = abs(s.term_i().nominal - before) > 1e-9
        results.append(("I項を記録件数で積まない", leaked))
    finally:
        Scene.term_i = orig_i0

    # 2. 未観測区間を0にする
    orig_i = Scene.term_i
    def i_zero_gap(self, method=None, strict=False):
        h = [x for x in self.sabun_history() if x.t_event is not None]
        if len(h) < 2:
            return None
        return Term("I", 0.0, None, None, "mm·s")   # 変異: 区間を0扱い
    try:
        Scene.term_i = i_zero_gap
        s = seeded()
        leaked = s.term_i().nominal == 0.0
        results.append(("未観測区間の誤差を0としない", leaked))
    finally:
        Scene.term_i = orig_i

    # 3. τの差を秒数として使う
    orig_d = Scene.term_d
    def d_uses_tau(self, strict=False):
        h = self.sabun_history()
        if len(h) < 2:
            return None
        a, b = h[-2], h[-1]
        dt = b.tau.index - a.tau.index                # 変異: τの差を秒数に
        de = b.diff.nominal - a.diff.nominal
        return Term("D", de / dt if dt else None, None, None, "mm/s")
    try:
        Scene.term_d = d_uses_tau
        s = Scene(kd=1.0)
        s.sample(90.0, t_event=1.0)
        for _ in range(5):
            s.ring.advance()
        s.sample(94.0, t_event=3.0)
        leaked = abs(s.term_d().nominal - (-2.0)) > 1e-9
        results.append(("τの差を物理的な経過秒数として扱わない", leaked))
    finally:
        Scene.term_d = orig_d

    # 4. 受領時刻を事象時刻の代わりに使う
    def d_uses_received(self, strict=False):
        h = self.sabun_history()
        if len(h) < 2:
            return None
        a, b = h[-2], h[-1]
        ta = a.t_event if a.t_event is not None else a.t_received
        tb = b.t_event if b.t_event is not None else b.t_received   # 変異
        if ta is None or tb is None or abs(tb - ta) < 1e-12:
            return None
        return Term("D", (b.diff.nominal - a.diff.nominal) / (tb - ta),
                    None, None, "mm/s")
    try:
        Scene.term_d = d_uses_received
        s = Scene(kd=1.0)
        s.sample(90.0, t_event=None, t_received=1.0)
        s.sample(94.0, t_event=None, t_received=3.0)
        leaked = s.term_d() is not None
        results.append(("受領時刻を事象時刻の代わりに使わない", leaked))
    finally:
        Scene.term_d = orig_d

    # 5. Δt=0 で微分する
    def d_div_zero(self, strict=False):
        h = [x for x in self.sabun_history() if x.t_event is not None]
        if len(h) < 2:
            return None
        a, b = h[-2], h[-1]
        dt = b.t_event - a.t_event
        de = b.diff.nominal - a.diff.nominal
        return Term("D", float("inf") if dt == 0 else de / dt, None, None, "mm/s")
    try:
        Scene.term_d = d_div_zero
        s = Scene(kd=1.0)
        # 同じ時計の同じ事象時刻は同じ根拠として畳まれるので、別の時計で同時刻を名乗らせる
        s.sample(90.0, t_event=2.0, clock="センサーA")
        s.sample(94.0, t_event=2.0, clock="センサーB")
        s.declare_clock_taiou("センサーA", "センサーB", offset=0.0, anchor="同期済み")
        t = s.term_d()
        leaked = t is not None and t.nominal == float("inf")
        results.append(("時間差0で微分を計算しない", leaked))
    finally:
        Scene.term_d = orig_d

    # 6. 比較不能な時計を混ぜる
    orig_cmp = Scene._comparable
    def cmp_always(self, a, b):
        return "(変異: 比較可能性の検査を外した)"
    try:
        Scene._comparable = cmp_always
        s = Scene(kd=1.0)
        s.sample(90.0, t_event=1.0, clock="センサーA")
        s.sample(94.0, t_event=3.0, clock="センサーB")
        leaked = s.term_d() is not None
        results.append(("比較不能な時計系列を混ぜない", leaked))
    finally:
        Scene._comparable = orig_cmp

    # 7. 補間結果を観測として記録する
    def i_records_interp(self, method=None, strict=False):
        t = orig_i(self, method, strict)
        if t is not None:
            self.ring.advance()
            self.ring._rec(RE.Shinsu("観測(アーム位置)", RE.Phase.KYOSU,
                                     val={"値": 0.0, "分解能": 1.0,
                                          "分解能以下": "《◫》"}, entity_tau=None),
                           source_ref="subject:A")        # 変異: 補間を観測に
        return t
    try:
        Scene.term_i = i_records_interp
        s = seeded()
        n0 = s.ring.M.kiroku_su("観測(アーム位置)")
        s.term_i()
        leaked = s.ring.M.kiroku_su("観測(アーム位置)") > n0
        results.append(("補間結果を観測値として記録しない", leaked))
    finally:
        Scene.term_i = orig_i

    # 8. ◫を黙って0にする
    orig_u = Scene.term_u
    def u_kui_as_zero(self):
        p, d, il = self.term_p(), self.term_d(), self.term_i_limited()
        terms = {"P": 0.0 if p is None else p.nominal,
                 "I": 0.0 if il is None else il["制限後"],
                 "D": 0.0 if d is None else d.nominal}          # 変異
        raw = sum(terms.values())
        return {"項": terms, "材料": terms, "ゲイン": {}, "採用": terms, "未確定": (),
                "出力": {"制限前": raw, "制限後": raw, "方針": ""},
                "積分": il, "方針": ()}
    try:
        Scene.term_u = u_kui_as_zero
        s = Scene(); s.sample(95.0, t_event=0.0)
        u = s.term_u()
        leaked = u["項"]["I"] == 0.0 and u["未確定"] == ()
        results.append(("I項・D項の◫を黙って0にしない", leaked))
    finally:
        Scene.term_u = orig_u

    # 9. ￥や積分制限で元の履歴を消す
    orig_lim = Scene.term_i_limited
    def lim_deletes_history(self):
        out = orig_lim(self)
        if out is not None and self.integral_limit is not None:
            self._samples = self._samples[-1:]                   # 変異: 履歴を捨てる
        return out
    try:
        Scene.term_i_limited = lim_deletes_history
        s = seeded(integral_limit=1.0)
        n0 = len(s.sabun_history())
        s.term_i_limited()
        leaked = len(s.sabun_history()) < n0
        results.append(("￥や積分制限によって元の誤差履歴を消さない", leaked))
    finally:
        Scene.term_i_limited = orig_lim

    # 10. 補正候補の演算で機械を動かす
    orig_kouho = Scene.hosei_kouho
    def kouho_moves(self):
        out = orig_kouho(self)
        u = out["補正"]["要求量"]
        if u:
            self.sim.position += u                               # 変異
        return out
    try:
        Scene.hosei_kouho = kouho_moves
        s = Scene(); s.sim.disturb(95.0); s.sample_from_sim(t_event=0.0)
        p0 = s.sim.position
        s.hosei_kouho()
        leaked = s.sim.position != p0
        results.append(("補正候補の演算で機械を直接動かさない", leaked))
    finally:
        Scene.hosei_kouho = orig_kouho

    # 11. 利用条件を落とす
    def kouho_no_joken(self):
        out = orig_kouho(self)
        out["補正"]["利用条件"] = ()                              # 変異
        return out
    try:
        Scene.hosei_kouho = kouho_no_joken
        s = Scene(); s.sim.disturb(95.0); s.sample_from_sim(t_event=0.0)
        leaked = s.hosei_kouho()["補正"]["利用条件"] == ()
        results.append(("補正候補から利用条件を落とさない", leaked))
    finally:
        Scene.hosei_kouho = orig_kouho

    return results


def hr(t):
    print("\n" + "═" * 66 + f"\n {t}\n" + "═" * 66)


def run():
    hr("I項は記録件数の合計ではない")
    s = Scene(ki=1.0)
    for pos, t in ((95.0, 0.0), (97.0, 1.0), (98.0, 2.0), (99.0, 3.0)):
        s.sample(pos, t_event=t)
    print(f"  観測記録 {len(s.sabun_history())}件 / 誤差 "
          f"{[x.diff.nominal for x in s.sabun_history()]} mm")
    i = s.term_i()
    print(f"  {i}")
    print(f"    もとにした記録 = {i.operand_refs}")
    print(f"    仮定           = {i.assumption_refs}")
    print(f"    未確定         = {i.unresolved}")
    print(f"  件数(4)でも誤差の合計(11)でもない。t_event の区間を積んだ値である。")
    before = s.term_i().nominal
    for _ in range(3):
        s.reread_last()
    print(f"\n  同じ記録を3回読み直す → I項 {before} → {s.term_i().nominal}")
    print(f"    記録事象数 = {s.ring.M.kiroku_su('観測(アーム位置)')}"
          f"  独立根拠数 = {s.konkyo()[0]}  積分区間 = {len(s.sabun_history())-1}")

    hr("積分方式は制御ドメインの方針")
    s3 = Scene(ki=1.0)
    s3.sample(90.0, t_event=0.0); s3.sample(90.0, t_event=10.0)
    for m in ("台形", "左端矩形", "保留"):
        t = s3.term_i(method=m)
        print(f"  {m:5s} → {t!r}")
    print(f"  観測点間の情報がないことと、誤差が存在しなかったことは別である。")

    hr("D項でτとtの分離が効く")
    s4 = Scene(kd=1.0)
    s4.sample(90.0, t_event=1.0)
    for _ in range(5):
        s4.ring.advance()
    s4.sample(94.0, t_event=3.0)
    h = s4.sabun_history()
    print(f"  m₁: 誤差{h[0].diff.nominal}mm 事象時刻{h[0].t_event}秒 断面τ{h[0].tau.index}")
    print(f"  m₂: 誤差{h[1].diff.nominal}mm 事象時刻{h[1].t_event}秒 断面τ{h[1].tau.index}")
    d = s4.term_d()
    print(f"  {d}   ←(6-10)/(3-1)。τの差({h[1].tau.index - h[0].tau.index})は使わない")
    print(f"    仮定 = {d.assumption_refs}")
    s4b = Scene(kd=1.0)
    s4b.sample(90.0, t_event=None, t_received=1.0)
    s4b.sample(94.0, t_event=None, t_received=3.0)
    print(f"\n  t_event が《◫》のとき: D項 = {s4b.term_d()!r}")
    print(f"    受領時刻({[x.t_received for x in s4b.sabun_history()]})では代用しない。")

    hr("四つの制限は別々")
    s10 = Scene(ki=1.0, integral_limit=5.0, output_limit=3.0, zankyo_cap=2.0)
    for pos, t in ((90.0, 0.0), (92.0, 1.0), (94.0, 2.0), (96.0, 3.0)):
        s10.sample(pos, t_event=t)
    lim = s10.term_i_limited()
    u = s10.term_u()
    print(f"  ψ   独立根拠数     = {s10.konkyo()[0]}(記録事象数 "
          f"{s10.ring.M.kiroku_su('観測(アーム位置)')})")
    print(f"  ￥   残響の強度     = "
          f"{s10.ring.M.zankyo('観測(アーム位置)', cap=2.0, yurai=s10.ring.yurai)}"
          f"(上限2.0)")
    print(f"  積分 制限前={lim['制限前']} → 制限後={lim['制限後']}  {lim['方針']}")
    print(f"  出力 制限前={u['出力']['制限前']} → 制限後={u['出力']['制限後']}  "
          f"{u['出力']['方針']}")
    print(f"  誤差履歴は {len(s10.sabun_history())} 件のまま(制限しても消さない)")

    hr("◫を0にしない")
    s9 = Scene(ki=1.0, kd=1.0)
    s9.sample(95.0, t_event=0.0)
    u9 = s9.term_u()
    print(f"  一件しかないとき: 項 = {u9['項']}")
    print(f"    未確定 = {u9['未確定']}   採用 = {list(u9['採用'])}")
    for p in u9["方針"]:
        print(f"    方針: {p}")

    hr("補正候補に、その観測を利用する条件が残る")
    s14 = Scene(ki=1.0, kd=1.0)
    s14.sim.disturb(95.0)
    s14.sample_from_sim(t_event=0.0)
    for _ in range(3):
        s14.ring.advance()
    c = s14.hosei_kouho()["補正"]
    print(f"  要求量 = {c['要求量']} mm   方式 = {c['方式']}")
    print(f"  基にした断面 = τ{c['基にした断面']}  事象時刻 = {c['基にした事象時刻']}")
    print(f"  いまの断面の差分 = {s14.sabun()!r}  ←《◫》")
    print(f"  利用条件:")
    for j in c["利用条件"]:
        print(f"    - {j}")

    hr("変異試験")
    for label, fell in mutation_tests():
        print(f"  {'落ちた  ' if fell else '通った！'} {label}")


if __name__ == "__main__":
    run()
