"""試作プログラム02-A ── 制御ドメインの用途・充足条件。

普遍コア(ring_engine / tm_state)にはアーム固有の演算を一切足していない。
足したのは、このドメイン層と、外在世界(arm_simulator)だけである。

    ring_engine     AIの認識・判断・命令
    tm_state        存在位相・履歴・境界の保持
    bridge          外部機構との接続
    arm_simulator   外在世界の物理的変化
    arm_flow_02a    制御ドメインの用途・充足条件  ←これ

02-A では ① を出さない。物理状態と観測だけを見る。

    外在世界:  ●アーム位置 = 0 mm   ●目標位置 = 100 mm
    主体A  :  《◫現在位置》

目標位置との差を計算しても、アームは動かない。観測後に外乱で位置が変わっても、
報告されなければAIには分からない——01-Bの「観測した現在は、後の現在ではない」が、
連続的に変化する対象でも成立するかを見る。
"""

from __future__ import annotations
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os, itertools
from typing import Any, Optional, Callable
_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.join(_HERE, "..", "tm_state"), os.path.join(_HERE, "..", "sousetsu"),
           os.path.join(_HERE, "..", "proto")):
    sys.path.insert(0, _p)

import tm_state as TS
import ring_engine as RE
from bridge import Bridge
from arm_simulator import ArmSimulator, Sensed

_rid = itertools.count(1)


def rejects(fn: Callable) -> bool:
    try:
        fn()
        return False
    except (RE.IllegalFlow, ValueError):
        return True


# ------------------------------------------------------------------
# 用途 (S1) ── ドメインのもの。普遍コアには置かない。
# ------------------------------------------------------------------

YOUTO = "アームを目標位置まで移動させたい"
TARGET = 100.0


def report_from_sensor(scene: "Scene", kind: Optional[RE.ReportKind] = None,
                       sensed: Optional[Sensed] = None,
                       entity_ref: Optional[str] = None) -> RE.ExternalReport:
    """センサーの一件を、外部報告として組む。

    報告種別は既定で状態観測。位置の報告から移動命令の成功は導けないので、
    行動結果を名乗らせたい場合は呼び出し側が明示する(そして適合検査で止まる)。
    entity_tau は渡さない——機械は断面を持たない。物理時刻は t_issued に入る。
    """
    sd = sensed if sensed is not None else scene.sim.sense()
    return RE.ExternalReport(
        report_id=f"arm{next(_rid)}",
        issuer_ref="位置センサー", recipient_ref=scene.ring.subject_ref,
        request_ref=None,
        report_kind=kind if kind is not None else RE.ReportKind.JOUTAI,
        payload={"値": sd.value, "分解能": sd.resolution, "分解能以下": "《◫》"},
        about="アーム位置",            # 何についての報告か。値ではない
        # どの個体についてか。発行側の名乗り。
        # "" は『名乗らない』——渡していない(None)のとは別で、既定値に落とさない。
        entity_ref=(scene.arm_id if entity_ref is None else entity_ref),
        entity_tau=None,               # 機械の側に断面は無い。物理時刻で埋めない
        source_ref="external:位置センサー", route_ref="sensor",
        evidence_ref=f"sensor@t{sd.t}",   # 同じ瞬間の読みは同じ根拠
        t_issued=sd.t)


class Scene:
    """02-A の一場面。主体A・接続層・外在世界を組む。"""

    def __init__(self, sensor_resolution: float = 1.0, target: float = TARGET,
                 arm_id: str = "arm01"):
        self.arm_id = arm_id
        self.sim = ArmSimulator(position=0.0, sensor_resolution=sensor_resolution)
        self.store = TS.Store(subject="A")
        self.ring = RE.Ring("A")
        self.br = Bridge(self.store, for_subject="A")
        self.target = target
        # 観測で得た値を、どの断面で得たかと対にして持つ。
        # 値だけ持つと、後の断面でもそれが現在として通ってしまう。
        self._kansoku: list[tuple[RE.Tau, dict]] = []

    # ---- ③ 観測 ----

    def observe(self, kind: Optional[RE.ReportKind] = None,
                entity_ref: Optional[str] = None) -> dict:
        """センサーの報告を受領する。機械には何もしない。

        すべての報告の入口は ○受領。種別の適合検査を通ってから ○観測 が立つ。
        """
        rep = report_from_sensor(self, kind=kind, entity_ref=entity_ref)
        out = self.ring.juryo_report(rep)
        if "観測" in out:
            self._kansoku.append((self.ring.section(), out["観測"].payload.val))
        return out

    def reread(self, rec: RE.Record) -> RE.Record:
        """既にある観測を読み直す。記録事象は増えるが、根拠は増えない。"""
        self.ring.advance()
        o = RE.Shinsu(rec.payload.name, RE.Phase.KYOSU, val=rec.payload.val,
                      entity_tau=None)
        return self.ring._rec(o, source_ref=rec.source_ref, route_ref="reread",
                              evidence_ref=rec.evidence_ref)

    # ---- 現在位置の読み ----

    def ichi_at(self, tau: RE.Tau) -> Optional[dict]:
        """その断面における位置。観測した断面と一致しなければ《◫》。"""
        for t, v in reversed(self._kansoku):
            if RE.match_section(t, tau) is RE.Match.ICCHI:
                return v
        return None

    def genzai_ichi(self) -> Optional[dict]:
        """いまの断面における位置。観測していなければ《◫》。

        機械は主体の外で動き続けるので、一度観測した値は後の断面の現在ではない。
        """
        return self.ichi_at(self.ring.section())

    def gosa(self) -> Optional[float]:
        """目標との差。現在位置が《◫》なら、差も《◫》である。

        ▽(差分子)は二断面の差を取るが、片方が《◫》なら差は立たない——
        《◫》から数値を引いて数値にしてはいけない。
        """
        now = self.genzai_ichi()
        return None if now is None else self.target - now["値"]

    # ---- 次元忠実律: 分解能を超えた確定を拒む ----

    def ichi_seimitsu(self, resolution: float) -> Optional[float]:
        """その精度で位置を答える。センサーの分解能より細かくは答えない。

        観測チャネルが届けた次元数を、データ空間が超えてはならない(次元忠実律)。
        分解能以下は、小さいのではなく《◫》である。
        """
        now = self.genzai_ichi()
        if now is None:
            return None
        if resolution < now["分解能"]:
            raise RE.IllegalFlow(
                f"分解能 {now['分解能']} の観測から、精度 {resolution} の値は確定できない"
                f"(次元忠実律)。分解能以下は《◫》であって、0でも補間値でもない")
        return now["値"]

    def ichi_kukan(self) -> Optional[tuple[float, float]]:
        """真値が入っている区間。この中のどこかは《◫》。"""
        now = self.genzai_ichi()
        if now is None:
            return None
        h = now["分解能"] / 2.0
        return (now["値"] - h, now["値"] + h)


# ------------------------------------------------------------------
# 変異試験 ── 最初から入れる
# ------------------------------------------------------------------

def mutation_tests() -> list[tuple[str, bool]]:
    results: list[tuple[str, bool]] = []

    # 1. 断面の照合を外すと、古い観測が現在として通る
    orig = RE.match_section
    try:
        RE.match_section = lambda a, b, route_a=None, route_b=None, taiou=None: RE.Match.ICCHI
        s = Scene(); s.observe()
        s.sim.disturb(5.0); s.ring.advance(); s.ring.advance()
        leaked = s.genzai_ichi() is not None
        results.append(("古い観測を現在値として扱わない", leaked))
    finally:
        RE.match_section = orig

    # 2. 分解能の検査を外すと、届いていない桁を確定できる
    orig_seim = Scene.ichi_seimitsu
    def no_resolution_check(self, resolution):
        now = self.genzai_ichi()
        return None if now is None else now["値"]
    try:
        Scene.ichi_seimitsu = no_resolution_check
        s = Scene(sensor_resolution=1.0); s.sim.disturb(42.3); s.observe()
        leaked = s.ichi_seimitsu(0.1) is not None
        results.append(("分解能を超えて位置を確定しない", leaked))
    finally:
        Scene.ichi_seimitsu = orig_seim

    # 3. entity_tau を物理時刻で埋めると、知らない断面を知っていることになる
    def report_with_t_as_tau(scene, kind=None, sensed=None, entity_ref=None):
        sd = sensed if sensed is not None else scene.sim.sense()
        return RE.ExternalReport(
            report_id=f"mut{next(_rid)}", issuer_ref="位置センサー",
            recipient_ref=scene.ring.subject_ref, request_ref=None,
            report_kind=kind or RE.ReportKind.JOUTAI,
            payload={"値": sd.value, "分解能": sd.resolution, "分解能以下": "《◫》"},
            about="アーム位置",
            entity_ref=(scene.arm_id if entity_ref is None else entity_ref),
            entity_tau=RE.Tau("entity:アーム", int(sd.t)),   # 変異: 物理時刻を断面に
            source_ref="external:位置センサー", route_ref="sensor",
            evidence_ref=f"sensor@t{sd.t}", t_issued=sd.t)
    g = globals()
    orig_rep = g["report_from_sensor"]
    try:
        g["report_from_sensor"] = report_with_t_as_tau
        s = Scene(); s.sim.step(3.0); out = s.observe()
        leaked = out["観測"].payload.entity_tau is not None
        results.append(("物理時刻で entity_tau を補完しない", leaked))
    finally:
        g["report_from_sensor"] = orig_rep

    # 4. 観測が機械に痕跡を残すと、観測が作用になる
    orig_sense = ArmSimulator.sense
    def sense_with_trace(self):
        sd = orig_sense(self)
        self.position += 0.001      # 変異: 観測が機械を変える
        return sd
    try:
        ArmSimulator.sense = sense_with_trace
        s = Scene()
        import copy
        before = copy.deepcopy(s.sim.__dict__)
        s.observe()
        leaked = s.sim.__dict__ != before
        results.append(("観測によって機械状態を書き換えない", leaked))
    finally:
        ArmSimulator.sense = orig_sense

    # 5. 《◫》から差を計算すると、知らない値から数値が出る
    orig_gosa = Scene.gosa
    def gosa_with_zero(self):
        now = self.genzai_ichi()
        return self.target - (0.0 if now is None else now["値"])   # 変異: ◫を0扱い
    try:
        Scene.gosa = gosa_with_zero
        s = Scene()
        leaked = s.gosa() is not None
        results.append(("《◫》から誤差を計算しない", leaked))
    finally:
        Scene.gosa = orig_gosa

    # 6. τとtを結合すると、片方が動けば他方も動く
    orig_step = ArmSimulator.step
    class _Coupled(ArmSimulator):
        pass
    try:
        s = Scene()
        tau0 = s.ring.tau
        # 変異: step が主体のτを進める
        def coupled_step(sim, dt, _ring=s.ring):
            orig_step(sim, dt)
            _ring.advance()
        ArmSimulator.step = coupled_step
        s.sim.step(1.0)
        leaked = s.ring.tau != tau0
        results.append(("機械が動いてもAIのτは進まない", leaked))
    finally:
        ArmSimulator.step = orig_step

    return results


def hr(t):
    print("\n" + "═" * 64 + f"\n {t}\n" + "═" * 64)


def run():
    hr("外在世界と主体は、別々に進む")
    s = Scene()
    print(f"  外在世界: 位置={s.sim.position}mm  物理時刻 t={s.sim.t}  目標={s.target}mm")
    print(f"  主体A   : 現在位置={s.genzai_ichi()!r}  ←《◫現在位置》")
    print(f"\n  主体のτを5つ進める:")
    for _ in range(5):
        s.ring.advance()
    print(f"    τ={s.ring.tau}  機械の位置={s.sim.position}mm  t={s.sim.t}"
          f"  ←②を何度回しても機械は変わらない")
    print(f"\n  機械を動かす(物理時刻を進め、外乱を加える):")
    s.sim.step(1.0); s.sim.disturb(5.0)
    print(f"    t={s.sim.t}  位置={s.sim.position}mm  主体のτ={s.ring.tau}"
          f"  ←機械が動いてもτは進まない")
    print(f"    主体A の現在位置={s.genzai_ichi()!r}  ←報告が無ければ分からない")

    hr("観測が届く")
    s2 = Scene()
    out = s2.observe()
    for k in ("受領", "適合検査", "解釈", "観測"):
        print(f"    {k:5s} {out[k]}")
    print(f"\n  現在位置 = {s2.genzai_ichi()}")
    print(f"  目標との差 = {s2.gosa()} mm")
    print(f"  ——差を計算しても、アームは動かない(位置={s2.sim.position}mm)")

    hr("観測した現在は、後の現在ではない(連続変化でも)")
    tau_obs = s2.ring.section()
    s2.sim.step(1.0); s2.sim.disturb(5.0)
    s2.ring.advance(); s2.ring.advance()
    print(f"  世界: 位置={s2.sim.position}mm  t={s2.sim.t}")
    print(f"  τ{tau_obs.index} で観測した値 = {s2.ichi_at(tau_obs)['値']}mm")
    print(f"  τ{s2.ring.section().index} の現在位置 = {s2.genzai_ichi()!r}  ←《◫》")
    print(f"  目標との差      = {s2.gosa()!r}  ←《◫》から差は立たない")
    print(f"  断面の照合      = {RE.match_section(tau_obs, s2.ring.section()).value}")

    hr("次元忠実律 ── 分解能を超えて確定しない")
    s3 = Scene(sensor_resolution=1.0)
    s3.sim.disturb(42.3)
    out3 = s3.observe()
    print(f"  真の位置   = {s3.sim.position}mm")
    print(f"  届いた値   = {out3['観測'].payload.val}")
    print(f"  区間       = {s3.ichi_kukan()}  ←真値はこの中。中のどこかは《◫》")
    print(f"  精度1.0mm  = {s3.ichi_seimitsu(1.0)}mm")
    try:
        s3.ichi_seimitsu(0.1)
    except RE.IllegalFlow as e:
        print(f"  精度0.1mm  → IllegalFlow: {e}")

    hr("変異試験")
    for label, fell in mutation_tests():
        print(f"  {'落ちた  ' if fell else '通った！'} {label}")


if __name__ == "__main__":
    run()
