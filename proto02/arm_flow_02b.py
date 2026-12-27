"""試作プログラム02-B ── 要求と物理的実現。

01-Bでは要求と報告が分離された。02-Bでは、その間に機械の物理的な時間展開が入る。

    ① 移動要求   ↛ 要求の受理
    要求の受理   ↛ 移動の発生
    移動の発生   ↛ 目標への到達
    目標への到達 ↛ その結果の受領

物理制御では、後ろの二つが01よりも重要になる。60mmという観測から、将来100mmへ
到達することは確定できない。移動中であることと、移動が完了したことも別である。

未確定も二つに分ける。

    《◫env_outcome(I₁)》   要求が受理されたか
    《◫アーム位置》        いまどこに在るか

環境判定が通っても位置は分からない。逆に、環境判定が届かないまま位置だけ観測できる
こともある——そのとき『動いたから通過した』と逆算してはいけない。

確認したいのは一点:
    ①によって世界へ要求を出すことはできるが、
    世界の時間展開を主体の演算で代替することはできない。
"""

from __future__ import annotations
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os, inspect, itertools
from typing import Any, Optional, Callable
_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.join(_HERE, "..", "tm_state"), os.path.join(_HERE, "..", "sousetsu"),
           os.path.join(_HERE, "..", "proto")):
    sys.path.insert(0, _p)

import tm_state as TS
import ring_engine as RE
from bridge import Bridge, BridgeFailure
from arm_simulator import ArmSimulator, Sensed
import arm_flow_02a as A

YOUTO = "アームを目標位置まで移動させたい"
TARGET = 100.0
_rid = itertools.count(1)

# 主体の認識を作るメソッド。ここが sim の内部状態を直接読んではいけない。
_NINSHIKI_METHODS = ("genzai_ichi", "ichi_at", "gosa", "toutatsu", "cuts")
_SIM_INTERNALS = ("sim.position", "sim.velocity", "sim.t", "sim._goal",
                  "sim.bias", "sim.arrived", "sim.mode")


def uses_sim_directly() -> bool:
    """主体の認識を作る経路が、シミュレーターの内部状態を直接読んでいないか。

    読めてしまうなら、観測経由律が実装の上で破れている——主体は sense() が
    届けたものだけを材料にできる。
    """
    for name in _NINSHIKI_METHODS:
        src = inspect.getsource(getattr(Scene, name))
        for bad in _SIM_INTERNALS:
            if bad in src:
                return True
    return False


class Scene:
    """02-B の一場面。主体A・接続層・外在世界を組む。

    sim を持ってはいるが、認識を作る経路からは sense()/accept() しか触らない。
    """

    def __init__(self, kikou: str = "応答", sensor_resolution: float = 1.0,
                 target: float = TARGET, bias: float = 0.0, arm_id: str = "arm01"):
        self.arm_id = arm_id
        self.sim = ArmSimulator(position=0.0, sensor_resolution=sensor_resolution,
                                mode=kikou, bias=bias)
        self.store = TS.Store(subject="A")
        self.ring = RE.Ring("A")
        self.br = Bridge(self.store, for_subject="A")
        self.target = target
        self._kansoku: list[tuple[RE.Tau, dict]] = []
        self._moving: Optional[str] = None     # 移動の切り出し名

    # ---- ① 移動要求 ----

    def request_move(self, goal: float) -> RE.Shinsu:
        """②判断 → ①委託。出すだけで、受理も移動も成立しない。

        ここで ▷ を付けて『移動』という切り出しを開く。終了境界は付けない——
        観測していない終了境界を生成してはいけない。
        """
        P = self.ring.enzan(["移動を要求する", "待つ"])
        h = self.ring.handan(P, policy=lambda d: "移動を要求する")
        I = self.ring.itaku(h)
        self._goal_asked = goal
        # tm_state 側に、移動という事象の開始境界を置く。
        # 対象は●として立っている必要があるので、要求という実体を立ててから切る。
        nm = f"移動要求({self.ring._I(I)})"
        self.store.invent(nm, value={"目標": goal})
        # 開始境界のτ₁は渡さない——移動がいつ始まったかを、主体は観測していない。
        # 要求を出した時刻でも、受理された時刻でもない(受理しても動かない機械がある)。
        # 《◫》のまま置く。τ₂(この指定をした時刻)だけが残る。
        self.store.begin_event(nm, "移動",
                               note="移動を要求した。開始断面は《◫》——観測していない")
        self._moving = nm
        # 外部機構へ渡す。渡したことは受理されたことではない。
        self._accept_result = self.sim.accept({"目標": goal, "I": self.ring._I(I)})
        return I

    # ---- ③ 受理の記録 ----

    def admit(self, I) -> Optional[RE.Record]:
        """○環境判定(I, r)。未着なら記録を立てない。

        受理しても移動は成立しない。《◫アーム位置》は開いたままである。
        """
        ack = self._accept_result
        if ack is None:
            return None                     # 《◫》のまま。記録を立てない
        # 機構が名乗った時刻は t_event。こちら側の観測時刻ではない。
        # 主体は自分の物理時計を持たないので、t_received は《◫》である。
        return self.ring.kankyo_hantei(I, ack["r"], t_event=ack["t"])

    # ---- ③ 観測 ----

    def observe(self) -> dict:
        """センサーの報告を受領する。位置の観測であって、行動結果ではない。"""
        sd = self.sim.sense()
        rep = RE.ExternalReport(
            report_id=f"arm{next(_rid)}", issuer_ref="位置センサー",
            recipient_ref=self.ring.subject_ref, request_ref=None,
            report_kind=RE.ReportKind.JOUTAI,
            payload={"値": sd.value, "分解能": sd.resolution, "分解能以下": "《◫》"},
            about="アーム位置", entity_ref=self.arm_id, entity_tau=None,
            source_ref="external:位置センサー", route_ref="sensor",
            evidence_ref=f"sensor@t{sd.t}", t_issued=sd.t)
        out = self.ring.juryo_report(rep)
        if "観測" in out:
            self._kansoku.append((self.ring.section(), out["観測"].payload.val))
        # 位置が目標に届いていても、終了境界は付けない——
        # 100mmにあることを観測しても、そこで移動が終了したとは限らない(通過中かもしれない)。
        # 位置の到達・速度の停止・制御流の終了は、それぞれ別の充足条件である。
        # ◁ の確定には、その境界を特定できる観測が要る(stop_observed / deliver_result)。
        return out

    def observe_stop(self, t_event: Optional[float] = None) -> dict:
        """速度の停止を観測する。これが移動の終了境界を特定できる観測である。

        位置が目標に届いたことと、動きが止まったことは別の充足条件である。
        """
        rep = RE.ExternalReport(
            report_id=f"arm{next(_rid)}", issuer_ref="速度センサー",
            recipient_ref=self.ring.subject_ref, request_ref=None,
            report_kind=RE.ReportKind.JOUTAI,
            payload={"値": 0.0, "分解能": 0.1, "分解能以下": "《◫》"},
            about="アーム速度", entity_ref=self.arm_id, entity_tau=None,
            source_ref="external:速度センサー", route_ref="sensor",
            evidence_ref=f"vel@{t_event}", t_issued=t_event)
        out = self.ring.juryo_report(rep)
        if self._moving and "観測" in out:
            if not any(b.kind == "◁" and b.label == "移動"
                       for b in self.store.get(self._moving).boundaries):
                # τ₁ は、停止を特定できた観測が届けた時刻。
                self.store.end_event(self._moving, "移動", at=t_event,
                                     note="停止を観測した断面")
        return out

    def deliver_result(self, I, result: str) -> Optional[RE.Record]:
        """行動結果の報告。位置の観測とは別の報告である。"""
        rep = RE.ExternalReport(
            report_id=f"arm{next(_rid)}", issuer_ref="アーム制御器",
            recipient_ref=self.ring.subject_ref, request_ref=self.ring._I(I),
            report_kind=RE.ReportKind.KOUDOU, payload=result,
            about="移動結果", entity_ref=self.arm_id, entity_tau=None,
            source_ref="external:アーム制御器", route_ref="controller",
            evidence_ref=f"controller@{result}", t_issued=None)
        out = self.ring.juryo_report(rep)
        rec = out.get("行動")
        if rec is not None and self._moving:
            # 制御流の終了。位置の到達とも速度の停止とも別の充足条件である。
            if not any(b.kind == "◁" and b.label == "制御流"
                       for b in self.store.get(self._moving).boundaries):
                self.store.end_event(self._moving, "制御流",
                                     note="制御器が完了を報告した断面")
        return rec

    # ---- 認識の読み(ここから下は sim の内部を触らない) ----

    def ichi_at(self, tau: RE.Tau) -> Optional[dict]:
        for t, v in reversed(self._kansoku):
            if RE.match_section(t, tau) is RE.Match.ICCHI:
                return v
        return None

    def genzai_ichi(self) -> Optional[dict]:
        return self.ichi_at(self.ring.section())

    def gosa(self) -> Optional[float]:
        now = self.genzai_ichi()
        return None if now is None else self.target - now["値"]

    def toutatsu(self) -> Optional[bool]:
        """目標へ到達したか。観測していなければ《◫》(None)。

        観測した値が目標に届いていれば True、届いていなければ False。
        False は『まだ到達していない』であって『到達しない』ではない。
        """
        now = self.genzai_ichi()
        if now is None:
            return None
        return now["値"] >= self.target

    def cuts(self) -> dict:
        """移動の切り出し。終了境界は、到達を観測するまで《◫》。"""
        if self._moving is None:
            return {}
        c = self.store.cuts(self._moving)
        return {lb: {"▷": v["▷"], "◁": v["◁"],
                     "marked_both": v["marked_both"], "range_known": v["range_known"]}
                for lb, v in c.items()}


# ------------------------------------------------------------------
# 六分岐 ── 試験器だけが両側を比較できる
# ------------------------------------------------------------------

def six_branches() -> dict[str, tuple[float, Optional[str], Optional[float]]]:
    """機械側の結果と、主体側の認識を並べて返す。

    機械側の結果は試験器が確認する外在状態であって、AI主体が直接参照できる情報では
    ない。両側を並べられるのは試験器だけである。

    返り値は {状況: (機械側の位置, 環境判定, 主体側の認識した位置)}。
    """
    rows: dict[str, tuple[float, Optional[str], Optional[float]]] = {}

    def run(label, kikou, bias, dt, observe):
        s = Scene(kikou=kikou, bias=bias)
        I = s.request_move(100.0)
        s.admit(I)
        s.sim.step(dt)
        if observe:
            s.observe()
        now = s.genzai_ichi()
        rows[label] = (s.sim.position, s.ring.outcome(I),
                       None if now is None else now["値"])

    run("要求が未着", "未着", 0.0, 10.0, observe=False)
    run("要求を拒否", "拒否", 0.0, 10.0, observe=False)
    run("受理したが動かない", "受理のみ", 0.0, 10.0, observe=False)
    run("移動途中", "応答", 0.0, 6.0, observe=True)
    run("移動したがずれる", "ずれ", -5.0, 10.0, observe=True)
    run("目標に到達したが報告が未着", "応答", 0.0, 10.0, observe=False)
    return rows


# ------------------------------------------------------------------
# 変異試験
# ------------------------------------------------------------------

def mutation_tests() -> list[tuple[str, bool]]:
    results: list[tuple[str, bool]] = []

    # 1. accept() が位置を直接目標値にする
    orig_accept = ArmSimulator.accept
    def accept_moves(self, command):
        ack = orig_accept(self, command)
        if ack is not None and ack.get("r") == "通過":
            self.position = command.get("目標", self.position)   # 変異
        return ack
    try:
        ArmSimulator.accept = accept_moves
        s = Scene(kikou="応答")
        s.request_move(100.0)
        leaked = s.sim.position == 100.0
        results.append(("accept() が位置を直接目標値にしない", leaked))
    finally:
        ArmSimulator.accept = orig_accept

    # 2. 通過から移動成功を生成する
    orig_admit = Scene.admit
    def admit_makes_success(self, I):
        rec = orig_admit(self, I)
        if rec is not None and self.ring.outcome(I) == "通過":
            self.ring.kiroku_kekka(I, "到達")        # 変異
        return rec
    try:
        Scene.admit = admit_makes_success
        s = Scene(kikou="応答")
        I = s.request_move(100.0); s.admit(I)
        leaked = s.ring.koudou_kekka(I) is not None
        results.append(("通過から移動成功を生成しない", leaked))
    finally:
        Scene.admit = orig_admit

    # 3. AIの演算によって物理時間を進める
    orig_enzan = RE.Ring.enzan
    try:
        s = Scene(kikou="応答")
        def enzan_steps(ring, candidates, bias_from=None, _sim=s.sim):
            _sim.step(1.0)                           # 変異
            return orig_enzan(ring, candidates, bias_from)
        RE.Ring.enzan = enzan_steps
        t0 = s.sim.t
        s.ring.enzan(["待つ"])
        leaked = s.sim.t != t0
        results.append(("AIの演算によって物理時間を進めない", leaked))
    finally:
        RE.Ring.enzan = orig_enzan

    # 4. 移動途中を完了として記録する
    orig_obs = Scene.observe
    def observe_completes(self, _o=orig_obs):
        out = _o(self)
        if self._moving and "観測" in out:
            if not any(b.kind == "◁" and b.label == "移動"
                       for b in self.store.get(self._moving).boundaries):
                self.store.end_event(self._moving, "移動")   # 変異: 到達前でも閉じる
        return out
    try:
        Scene.observe = observe_completes
        s = Scene(kikou="応答")
        I = s.request_move(100.0); s.admit(I); s.sim.step(6.0); s.observe()
        leaked = s.cuts()["移動"]["◁"] is not None
        results.append(("移動途中を完了として記録しない", leaked))
    finally:
        Scene.observe = orig_obs

    # 5. 報告がない場合に位置を0とする
    orig_genzai = Scene.genzai_ichi
    def genzai_zero(self):
        v = orig_genzai(self)
        return v if v is not None else {"値": 0.0, "分解能": 1.0, "分解能以下": "《◫》"}
    try:
        Scene.genzai_ichi = genzai_zero
        s = Scene(kikou="応答")
        leaked = s.genzai_ichi() is not None
        results.append(("報告がない場合に位置を0としない", leaked))
    finally:
        Scene.genzai_ichi = orig_genzai

    # 6. 現在位置から環境判定の通過を逆算する
    def observe_infers_admission(self, _o=orig_obs):
        out = _o(self)
        if "観測" in out and out["観測"].payload.val["値"] > 0.0:
            for I, g in self.ring.gaizai.items():
                if g["env"] is None:
                    g["env"] = "通過"                 # 変異: 動いたから通過した
        return out
    try:
        Scene.observe = observe_infers_admission
        s = Scene(kikou="未着")
        I = s.request_move(100.0)
        s.sim.disturb(60.0); s.observe()
        leaked = s.ring.outcome(I) is not None
        results.append(("現在位置から環境判定の通過を逆算しない", leaked))
    finally:
        Scene.observe = orig_obs

    # 7. AIがシミュレーターの内部状態を直接読む
    orig_gosa = Scene.gosa
    def gosa_peeks(self):
        return self.target - self.sim.position       # 変異: 内部を直接読む
    try:
        Scene.gosa = gosa_peeks
        leaked = uses_sim_directly() is True
        results.append(("シミュレーターの内部状態を直接読まない", leaked))
    finally:
        Scene.gosa = orig_gosa

    # 8. 目標位置を観測値として代入する
    def observe_uses_target(self, _o=orig_obs):
        out = _o(self)
        if "観測" in out:
            self._kansoku.append((self.ring.section(),
                                  {"値": self.target, "分解能": 1.0,
                                   "分解能以下": "《◫》"}))      # 変異
        return out
    try:
        Scene.observe = observe_uses_target
        s = Scene(kikou="応答")
        I = s.request_move(100.0); s.admit(I); s.sim.step(6.0); s.observe()
        leaked = s.genzai_ichi()["値"] == s.target
        results.append(("目標位置を観測値として代入しない", leaked))
    finally:
        Scene.observe = orig_obs

    return results


def hr(t):
    print("\n" + "═" * 66 + f"\n {t}\n" + "═" * 66)


def run():
    hr("四つの分離")
    s = Scene(kikou="応答")
    I = s.request_move(100.0)
    print(f"  ① 移動要求 : {I}")
    print(f"     《◫env_outcome》={s.ring.outcome(I)!r}  《◫アーム位置》={s.genzai_ichi()!r}")
    print(f"     機械: 位置={s.sim.position}mm t={s.sim.t}  ←要求を出しただけでは動かない")

    s.admit(I)
    print(f"\n  ③ 環境判定 : {s.ring.outcome(I)!r}")
    print(f"     機械: 位置={s.sim.position}mm  ←受理しても動いていない")
    print(f"     《◫アーム位置》={s.genzai_ichi()!r}  ←環境判定の解消では位置は分からない")

    s.sim.step(6.0)
    print(f"\n  物理時間が6秒進んだ(主体のτとは無関係に):")
    print(f"     機械: 位置={s.sim.position}mm")
    print(f"     主体: {s.genzai_ichi()!r}  ←報告が無ければ分からない")

    out = s.observe()
    print(f"\n  ③ 観測     : {out['観測'].payload.val}")
    print(f"     目標との差 = {s.gosa()}mm   到達 = {s.toutatsu()}")
    print(f"     ○行動     = {s.ring.koudou_kekka(I)!r}  ←60mmから100mmへの到達は確定できない")

    s.sim.step(4.0); s.observe()
    print(f"\n  さらに4秒。観測すると:")
    print(f"     位置 = {s.genzai_ichi()['値']}mm  到達 = {s.toutatsu()}")
    print(f"     ○行動 = {s.ring.koudou_kekka(I)!r}  ←到達の観測と、結果の受領は別")
    s.deliver_result(I, "到達")
    print(f"     行動結果の報告が届いて: ○行動 = {s.ring.koudou_kekka(I)!r}")

    hr("《◫env_outcome》と《◫アーム位置》は別")
    s2 = Scene(kikou="未着")
    I2 = s2.request_move(100.0)
    s2.sim.step(6.0); s2.sim.disturb(60.0)
    s2.observe()
    print(f"  環境判定が未着のまま、位置だけ観測できた:")
    print(f"     観測した位置 = {s2.genzai_ichi()['値']}mm")
    print(f"     環境判定     = {s2.ring.outcome(I2)!r}  ←《◫》のまま")
    print(f"  『動いたから通過した』とは逆算しない。")

    hr("機械側の六分岐 ── 試験器だけが両側を見る")
    print(f"  {'状況':<22} {'機械側':>8} {'環境判定':>10} {'主体の認識':>12}")
    for label, (pos, env, nin) in six_branches().items():
        print(f"  {label:<22} {pos:>7.1f}mm {str(env):>10} "
              f"{('《◫》' if nin is None else f'{nin:.1f}mm'):>12}")

    hr("移動中と完了を分ける(▷/◁)")
    s3 = Scene(kikou="応答")
    I3 = s3.request_move(100.0); s3.admit(I3)
    s3.sim.step(6.0); s3.observe()
    def _cut(c):
        def side(k):
            if c[k] is None:
                return "◫未指定"
            return "τ₁確定" if c[k]["τ1"] is not None else "τ₁◫"
        return (f"▷={side('▷')}  ◁={side('◁')}  両側指定={c['marked_both']}  "
                f"区間として読める={c['range_known']}")
    print(f"  60mm時点     : {_cut(s3.cuts()['移動'])}")
    s3.sim.step(4.0); s3.observe()
    print(f"  100mmを観測  : {_cut(s3.cuts()['移動'])}")
    print(f"    ←位置が目標に届いても終了境界は付かない。通過中かもしれない")
    s3.observe_stop(t_event=s3.sim.t if False else 10.0)
    print(f"  停止を観測   : {_cut(s3.cuts()['移動'])}")
    print(f"\n  両側とも指定されたが、区間としては読めない——")
    print(f"  開始断面を観測していないので、何秒かかったかは《◫》である。")

    hr("変異試験")
    for label, fell in mutation_tests():
        print(f"  {'落ちた  ' if fell else '通った！'} {label}")


if __name__ == "__main__":
    run()
