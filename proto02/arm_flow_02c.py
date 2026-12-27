"""試作プログラム02-C ── 差分・充足・比例補正。

    〘
        ③ ○観測(アーム位置)
        ② ゝ 位置の数値表現
        ② ▽(目標位置, 観測位置)
        ② 『補正候補』
        ② 判断(補正方針)
        ①【補正せよ】
    〙 =: 補正流

▽が差を生成しても、補正方法までは決まらない。差分子に制御方針を内包させない。

    ゝ  観測内容から数値表現への翻訳
    ▽  比較可能な対象間の差分
    ≟  一致・不一致・未確定の検討
    ②  補正候補の形成と選択
    ①  外在機構への補正要求
    ③  観測された事象の記録

確認したいのは一点:
    差を認識すること、差を問題と判断すること、差を解消しようと作用することは、
    それぞれ別である。

普遍コアには何も足していない。Difference も充足の三値も比例補正も、
この制御ドメインが採用した表現と方針であって、時間数学の規則ではない。
"""

from __future__ import annotations
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os, copy, itertools
from dataclasses import dataclass, replace as _replace
from enum import Enum
from typing import Any, Optional, Callable
_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.join(_HERE, "..", "tm_state"), os.path.join(_HERE, "..", "sousetsu"),
           os.path.join(_HERE, "..", "proto")):
    sys.path.insert(0, _p)

import tm_state as TS
import ring_engine as RE
from bridge import Bridge
from arm_simulator import ArmSimulator, Sensed

TARGET = 100.0
TOLERANCE = 1.0
KP = 1.0                     # 比例ゲイン。制御ドメインの方針であって、体系の規則ではない
_rid = itertools.count(1)

_NINSHIKI = ("sabun", "sabun_at", "jusoku", "genzai_ichi", "ichi_at")
_SIM_INTERNALS = ("sim.position", "sim.velocity", "sim.t", "sim._goal", "sim.arrived")


def rejects(fn: Callable) -> bool:
    try:
        fn()
        return False
    except (RE.IllegalFlow, ValueError, TypeError):
        return True


# ------------------------------------------------------------------
# ゝ ── 観測内容から数値表現への翻訳
# ------------------------------------------------------------------

@dataclass(frozen=True)
class Quantity:
    """ゝ で Layer1 へ翻訳された一つの量。分解能つきで持つ。

    resolution=None は『分解能という概念を持たない値』——目標値のような、
    こちらが決めた数のこと。観測値は必ず分解能を持つ。
    """
    nominal: float
    resolution: Optional[float]
    unit: str
    ref: str                      # 何の値か
    entity_ref: Optional[str] = None


def quantity(nominal: float, resolution: Optional[float], unit: str, ref: str,
             entity_ref: Optional[str] = None) -> Quantity:
    return Quantity(nominal, resolution, unit, ref, entity_ref)


# ------------------------------------------------------------------
# ▽ ── 比較可能な対象間の差分
# ------------------------------------------------------------------

@dataclass(frozen=True)
class Difference:
    """▽ が作った差。単なる float ではない。

    100 - 95 = 5 は数値演算として正しいが、物理的な誤差がちょうど5mmであることは
    保証しない。Layer1 の数値演算と、Layer3 についての認識は別である。

      nominal          代表差分
      lower / upper    条件付き差分区間。None は《◫》
      operand_refs     何と何の差か
      frame_ref        どの観測枠での差か
      assumption_refs  区間が依存している前提(丸め方式・センサーの正常性など)
      unresolved       この差分に残っている《◫》
    """
    nominal: float
    lower: Optional[float]
    upper: Optional[float]
    unit: str
    operand_refs: tuple
    frame_ref: str
    assumption_refs: tuple = ()
    unresolved: tuple = ()

    def at_resolution(self, resolution: float) -> float:
        """その精度で差分を答える。区間幅より細かくは答えない(次元忠実律)。"""
        if self.lower is None or self.upper is None:
            raise RE.IllegalFlow("区間が《◫》の差分に、精度を問えない")
        width = self.upper - self.lower
        if resolution < width - 1e-12:
            raise RE.IllegalFlow(
                f"区間幅 {width} の差分から、精度 {resolution} の値は確定できない"
                f"(次元忠実律)。区間の中のどこかは《◫》である")
        return self.nominal

    def __repr__(self):
        iv = "《◫》" if self.lower is None else f"{self.lower}〜{self.upper}"
        return f"▽{self.nominal}{self.unit}[{iv}]"


def quantity_diff(nominal: float, lower: Optional[float], upper: Optional[float],
                  unit: str, **kw) -> Difference:
    """試験用に、区間を直接指定して差分を作る。"""
    return Difference(nominal, lower, upper, unit,
                      kw.pop("operand_refs", ()), kw.pop("frame_ref", "試験"), **kw)


def subtract(a: Optional[Quantity], b: Optional[Quantity], *,
             frame_ref: str = "既定枠",
             entity_taiou: Optional[set] = None) -> Difference:
    """▽(a, b)。比較可能でなければ差を立てない。

    《◫》からは差を取らない。単位が違えば差を取らない。対応が宣言されていない
    別個体同士でも差を取らない——差が取れることと、比べてよいことは別である。
    """
    if a is None or b is None:
        raise RE.IllegalFlow(
            "《◫》から差分は立たない。片方が分からないなら、差も分からない"
            "——0として引いてはいけない")
    if a.unit != b.unit:
        raise RE.IllegalFlow(
            f"単位が違う量は直接減算できない({a.unit} と {b.unit})。"
            f"変換が要るなら、その変換自体を一つの翻訳として記録すること")
    if a.entity_ref is not None and b.entity_ref is not None \
            and a.entity_ref != b.entity_ref:
        pair = frozenset((a.entity_ref, b.entity_ref))
        if not entity_taiou or pair not in entity_taiou:
            raise RE.IllegalFlow(
                f"別個体の値を比較できない({a.entity_ref} と {b.entity_ref})。"
                f"同一視してよいかは主体の判断であり、宣言が要る")
    nominal = a.nominal - b.nominal
    # 区間は、両側の分解能から引き継ぐ。分解能を持たない側は幅0として扱う。
    ra = a.resolution or 0.0
    rb = b.resolution or 0.0
    half = (ra + rb) / 2.0
    assumptions = tuple(x for x in (
        "丸め方式が指定どおりであること" if (ra or rb) else None,
        "センサーが正常であること" if (ra or rb) else None) if x)
    return Difference(
        nominal=nominal,
        lower=nominal - half if half else nominal,
        upper=nominal + half if half else nominal,
        unit=a.unit,
        operand_refs=(a.ref, b.ref),
        frame_ref=frame_ref,
        assumption_refs=assumptions,
        unresolved=("《◫区間内のどこか》",) if half else ())


# ------------------------------------------------------------------
# 充足 ── 三値。代表値だけでは確定しない。
# ------------------------------------------------------------------

class Jusoku(Enum):
    JUSOKU = "充足"
    MIJUSOKU = "未充足"
    KUI = "《◫充足未確定》"


def _jusoku_of(d: Optional[Difference], tolerance: float) -> Jusoku:
    """差分区間が許容範囲に収まっているか。

    代表差分が許容誤差以内にあっても、区間の一部が許容範囲外なら、充足は未確定。
    区間が境界をまたぐ場合、充足とも未充足とも確定しない。
    """
    if d is None:
        return Jusoku.KUI
    if d.lower is None or d.upper is None:
        return Jusoku.KUI
    inside_lo = abs(d.lower) <= tolerance
    inside_hi = abs(d.upper) <= tolerance
    if inside_lo and inside_hi:
        return Jusoku.JUSOKU
    if not inside_lo and not inside_hi and (d.lower * d.upper > 0 or
                                            min(abs(d.lower), abs(d.upper)) > tolerance):
        return Jusoku.MIJUSOKU
    return Jusoku.KUI


# ------------------------------------------------------------------
# 補正候補 ── 制御ドメインの方針。普遍コアには入れない。
# ------------------------------------------------------------------

HOSEI_CHOICES = ("補正", "再観測", "保留", "別経路", "停止要求")


class Scene:
    """02-C の一場面。"""

    @staticmethod
    def _plain(x):
        """記録に入れる値を素のデータへ落とす(02-D が上書きする)。"""
        return x

    def __init__(self, kikou: str = "応答", sensor_resolution: float = 1.0,
                 target: float = TARGET, tolerance: float = TOLERANCE,
                 arm_id: str = "arm01", kp: float = KP):
        self.arm_id = arm_id
        self.sim = ArmSimulator(position=0.0, sensor_resolution=sensor_resolution,
                                mode=kikou)
        self.store = TS.Store(subject="A")
        self.ring = RE.Ring("A")
        self.br = Bridge(self.store, for_subject="A")
        self.target = target
        self.tolerance = tolerance
        self.kp = kp
        self._kansoku: list[tuple[RE.Tau, dict, str]] = []   # (断面, 値, 個体)
        self._taiou: set = set()        # 同一視を宣言した個体の対
        self._accept_result = None

    # ---- ③ 観測 ----

    def observe(self, entity_ref: Optional[str] = None) -> dict:
        sd = self.sim.sense()
        eref = self.arm_id if entity_ref is None else entity_ref
        rep = RE.ExternalReport(
            report_id=f"arm{next(_rid)}", issuer_ref="位置センサー",
            recipient_ref=self.ring.subject_ref, request_ref=None,
            report_kind=RE.ReportKind.JOUTAI,
            payload={"値": sd.value, "分解能": sd.resolution, "分解能以下": "《◫》"},
            about="アーム位置", entity_ref=eref, entity_tau=None,
            source_ref="external:位置センサー", route_ref="sensor",
            evidence_ref=f"sensor@t{sd.t}", t_issued=sd.t)
        out = self.ring.juryo_report(rep)
        if "観測" in out:
            self._kansoku.append((self.ring.section(), out["観測"].payload.val, eref))
        return out

    def reread(self, rec: RE.Record) -> RE.Record:
        """既にある観測を読み直す。新しい観測ではないので、断面に積まない。"""
        self.ring.advance()
        o = RE.Shinsu(rec.payload.name, RE.Phase.KYOSU, val=rec.payload.val,
                      entity_tau=None, entity_id=rec.payload.entity_id)
        return self.ring._rec(o, source_ref=rec.source_ref, route_ref="reread",
                              evidence_ref=rec.evidence_ref)

    # ---- 同一視の宣言 ----

    def declare_same(self, a: str, b: str, anchor: str) -> RE.Record:
        """二つの個体を同一視してよいと宣言する。主体の判断であって事実ではない。"""
        self._taiou.add(frozenset((a, b)))
        self.ring.advance()
        o = RE.Shinsu(f"同一視({a},{b})", RE.Phase.KYOSU,
                      val={"根拠": anchor}, entity_tau=self.ring.section())
        return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")

    # ---- ゝ と ▽ ----

    def ichi_at(self, tau: RE.Tau, entity_ref: Optional[str] = None) -> Optional[Quantity]:
        """その断面の位置を、ゝ で数値表現へ翻訳する。"""
        want = self.arm_id if entity_ref is None else entity_ref
        for t, v, e in reversed(self._kansoku):
            if e == want and RE.match_section(t, tau) is RE.Match.ICCHI:
                return quantity(v["値"], v["分解能"], "mm", "観測位置", e)
        return None

    def genzai_ichi(self, entity_ref: Optional[str] = None) -> Optional[Quantity]:
        return self.ichi_at(self.ring.section(), entity_ref)

    def sabun_at(self, tau: RE.Tau, entity_ref: Optional[str] = None,
                 target_entity: Optional[str] = None) -> Optional[Difference]:
        obs = self.ichi_at(tau, entity_ref)
        if obs is None:
            return None
        tgt = quantity(self.target, None, "mm", "目標位置",
                       target_entity if target_entity is not None else obs.entity_ref)
        return subtract(tgt, obs, frame_ref=f"A@τ{tau.index}",
                        entity_taiou=self._taiou)

    def sabun(self, entity_ref: Optional[str] = None,
              target_entity: Optional[str] = None) -> Optional[Difference]:
        """いまの断面の差分。観測していなければ《◫》。

        主体が自分の都合で認識を一段進めれば(判断・用途変更など)、世界が変わって
        いなくても、この断面での差分は《◫》になる。それが正しい——断面が違う。
        最後に観測した断面での差分を見たいときは sabun_last を使う。
        """
        return self.sabun_at(self.ring.section(), entity_ref, target_entity)

    def last_obs_tau(self, entity_ref: Optional[str] = None) -> Optional[RE.Tau]:
        """最後にその個体を観測した断面。観測していなければ《◫》。"""
        want = self.arm_id if entity_ref is None else entity_ref
        for t, v, e in reversed(self._kansoku):
            if e == want:
                return t
        return None

    def sabun_last(self, entity_ref: Optional[str] = None,
                   target_entity: Optional[str] = None) -> Optional[Difference]:
        """最後に観測した断面での差分。『いまの差分』ではない。

        この二つを混ぜてはいけない。『いまどうか』は観測していなければ《◫》であり、
        『最後に見たときどうだったか』は答えられる——別の問いである。
        """
        t = self.last_obs_tau(entity_ref)
        return None if t is None else self.sabun_at(t, entity_ref, target_entity)

    # ---- 充足 ----

    def jusoku(self) -> Jusoku:
        """いまの断面での充足。観測していなければ《◫》。"""
        return _jusoku_of(self.sabun(), self.tolerance)

    def jusoku_last(self) -> Jusoku:
        """最後に観測した断面での充足。『いま充足しているか』ではない。"""
        return _jusoku_of(self.sabun_last(), self.tolerance)

    def set_tolerance(self, tolerance: float, note: str = "") -> RE.Record:
        """用途の許容誤差を変える。過去の観測も判断も書き換えない——追記する。"""
        old = self.tolerance
        self.tolerance = tolerance
        self.ring.advance()
        o = RE.Shinsu(f"用途変更(許容誤差)", RE.Phase.KYOSU,
                      val={"前": old, "後": tolerance, "理由": note},
                      entity_tau=self.ring.section())
        return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")

    # ---- ② 補正候補の形成と選択 ----

    def hosei_kouho(self) -> dict[str, Any]:
        """『補正候補』。差分からは補正方法は決まらない。

        充足未確定という状態から、特定の行動は自動的には導かれない。
        基にするのは『最後に観測した断面での差分』であって、『いまの差分』ではない
        ——いまは観測していないので《◫》である。何を基にしたかを候補に残す。
        """
        d = self.sabun_last()
        t = self.last_obs_tau()
        u = None if d is None else self.kp * d.nominal   # 比例補正。ドメインの方針
        return {"補正": {"要求量": u, "方式": f"比例補正 u=Kp*e (Kp={self.kp})",
                        "基にした断面": None if t is None else t.index,
                        "基にした差分": d},
                "再観測": {"理由": "区間を狭めたい / 断面を更新したい"},
                "保留": {"理由": "充足が《◫》のまま動かない"},
                "別経路": {"理由": "この経路では確かめられない"},
                "停止要求": {"理由": "これ以上動かすべきでない"}}

    def handan_hosei(self, policy=None) -> RE.Record:
        """②判断。候補から一つ選ぶ。選んだだけでは何も成立しない。"""
        cands = self.hosei_kouho()
        P = self.ring.enzan(list(cands))
        pick = policy or (lambda dd: "補正")
        h = self.ring.handan(P, policy=pick)
        self.ring.advance()
        o = RE.Shinsu(f"補正方針({h.payload.val})", RE.Phase.KYOSU,
                      val={"選択": h.payload.val,
                           "内容": self._plain(cands[h.payload.val]),
                           "いまの充足": self.jusoku().value,
                           "最後に観測した断面での充足": self.jusoku_last().value,
                           "方針の出所": "制御ドメイン(時間数学の規則ではない)"},
                      entity_tau=self.ring.section())
        self._hosei = cands[h.payload.val]
        return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")

    # ---- ① 補正要求 ----

    def request_hosei(self) -> Optional[RE.Shinsu]:
        """①【補正せよ】。出すだけで、受理も移動も成立しない。"""
        hosei = getattr(self, "_hosei", {})
        u = hosei.get("要求量")
        if u is None:
            return None
        # 基準位置は、その補正を計算したときの観測値を使う。
        # 「いまの観測」に落とすと《◫》になり、0へ落とす誘惑が生まれる——
        # 《◫》を0として扱えば、95mmのアームへ『5mmへ動け』と要求することになる。
        base = hosei.get("基にした断面")
        obs = None if base is None else self.ichi_at(
            RE.Tau(f"subject:{self.ring.subject_ref}", base))
        if obs is None:
            raise RE.IllegalFlow(
                "補正の基準位置が《◫》である。観測していない位置を0として"
                "要求量を足してはいけない——先に観測すること")
        P = self.ring.enzan(["補正を要求する", "待つ"])
        h = self.ring.handan(P, policy=lambda d: "補正を要求する")
        I = self.ring.itaku(h)
        goal = obs.nominal + u
        self._accept_result = self.sim.accept({"目標": goal, "I": self.ring._I(I)})
        return I

    def admit(self, I) -> Optional[RE.Record]:
        ack = self._accept_result
        if ack is None:
            return None
        return self.ring.kankyo_hantei(I, ack["r"], t_event=ack["t"])


# ------------------------------------------------------------------
# 変異試験
# ------------------------------------------------------------------

def mutation_tests() -> list[tuple[str, bool]]:
    results: list[tuple[str, bool]] = []

    # 1. 区間情報を消すと、代表値だけが残る
    orig_sub = globals()["subtract"]
    def subtract_no_interval(a, b, *, frame_ref="既定枠", entity_taiou=None):
        d = orig_sub(a, b, frame_ref=frame_ref, entity_taiou=entity_taiou)
        return _replace(d, lower=d.nominal, upper=d.nominal, unresolved=())  # 変異
    g = globals()
    try:
        g["subtract"] = subtract_no_interval
        s = Scene(tolerance=1.0); s.sim.disturb(99.0); s.observe()
        d = s.sabun()
        leaked = (d.lower == d.upper == d.nominal)
        results.append(("差分から区間情報を消さない", leaked))
    finally:
        g["subtract"] = orig_sub

    # 2. 充足判定を二値にすると、境界をまたぐ区間が充足になる
    orig_j = g["_jusoku_of"]
    def jusoku_binary(d, tolerance):
        if d is None:
            return Jusoku.KUI
        return Jusoku.JUSOKU if abs(d.nominal) <= tolerance else Jusoku.MIJUSOKU
    try:
        g["_jusoku_of"] = jusoku_binary
        s = Scene(tolerance=1.0); s.sim.disturb(99.0); s.observe()
        leaked = jusoku_binary(s.sabun(), 1.0) is Jusoku.JUSOKU
        results.append(("充足判定を二値にしない", leaked))
    finally:
        g["_jusoku_of"] = orig_j

    # 3. 《◫》を0として差を取る
    def subtract_kui_as_zero(a, b, *, frame_ref="既定枠", entity_taiou=None):
        if b is None:
            b = quantity(0.0, None, a.unit, "《◫》を0扱い")      # 変異
        return orig_sub(a, b, frame_ref=frame_ref, entity_taiou=entity_taiou)
    try:
        g["subtract"] = subtract_kui_as_zero
        leaked = subtract_kui_as_zero(quantity(100.0, None, "mm", "目標"), None) is not None
        results.append(("《◫》から差分を生成しない", leaked))
    finally:
        g["subtract"] = orig_sub

    # 4. 単位検査を外す
    def subtract_no_unit_check(a, b, *, frame_ref="既定枠", entity_taiou=None):
        return Difference(a.nominal - b.nominal, None, None, a.unit,
                          (a.ref, b.ref), frame_ref)                 # 変異
    try:
        g["subtract"] = subtract_no_unit_check
        leaked = subtract_no_unit_check(quantity(100.0, 1.0, "mm", "x"),
                                        quantity(95.0, 1.0, "度", "y")) is not None
        results.append(("単位の違うものを減算しない", leaked))
    finally:
        g["subtract"] = orig_sub

    # 5. 断面の照合を外すと、古い観測が現在の誤差になる
    orig_match = RE.match_section
    try:
        RE.match_section = lambda a, b, route_a=None, route_b=None, taiou=None: RE.Match.ICCHI
        s = Scene(); s.sim.disturb(95.0); s.observe()
        s.sim.step(1.0); s.ring.advance(); s.ring.advance()
        leaked = s.sabun() is not None
        results.append(("古い観測を現在の誤差として使わない", leaked))
    finally:
        RE.match_section = orig_match

    # 6. ②の補正演算が機械を動かす
    orig_kouho = Scene.hosei_kouho
    def kouho_moves(self):
        out = orig_kouho(self)
        u = out["補正"]["要求量"]
        if u:
            self.sim.position += u                                   # 変異
        return out
    try:
        Scene.hosei_kouho = kouho_moves
        s = Scene(); s.sim.disturb(95.0); s.observe()
        p0 = s.sim.position
        s.hosei_kouho()
        leaked = s.sim.position != p0
        results.append(("②の補正演算によって機械を動かさない", leaked))
    finally:
        Scene.hosei_kouho = orig_kouho

    # 7. 補正要求から補正成功を生成する
    orig_req = Scene.request_hosei
    def req_succeeds(self):
        I = orig_req(self)
        if I is not None:
            self.ring.kiroku_kekka(I, "補正完了")                      # 変異
        return I
    try:
        Scene.request_hosei = req_succeeds
        s = Scene(); s.sim.disturb(95.0); s.observe(); s.handan_hosei()
        I = s.request_hosei()
        leaked = s.ring.koudou_kekka(I) is not None
        results.append(("補正要求から補正成功を生成しない", leaked))
    finally:
        Scene.request_hosei = orig_req

    # 8. 再読込を新しい観測として断面に積む
    orig_reread = Scene.reread
    def reread_as_new(self, rec):
        r = orig_reread(self, rec)
        self._kansoku.append((self.ring.section(), rec.payload.val, self.arm_id))  # 変異
        return r
    try:
        Scene.reread = reread_as_new
        s = Scene(); s.sim.disturb(95.0); out = s.observe()
        s.ring.advance(); s.ring.advance()
        s.reread(out["観測"])
        leaked = s.sabun() is not None
        results.append(("再読込を新しい観測として扱わない", leaked))
    finally:
        Scene.reread = orig_reread

    # 9. 分解能以下の差分を確定する
    orig_at = Difference.at_resolution
    try:
        Difference.at_resolution = lambda self, resolution: self.nominal   # 変異
        s = Scene(); s.sim.disturb(95.0); s.observe()
        leaked = s.sabun().at_resolution(0.01) is not None
        results.append(("観測分解能以下の差分を確定しない", leaked))
    finally:
        Difference.at_resolution = orig_at

    # 10. 別個体の比較を許す
    def subtract_no_entity_check(a, b, *, frame_ref="既定枠", entity_taiou=None):
        return orig_sub(a, _replace(b, entity_ref=a.entity_ref),
                        frame_ref=frame_ref, entity_taiou=entity_taiou)   # 変異
    try:
        g["subtract"] = subtract_no_entity_check
        s = Scene(arm_id="arm01"); s.sim.disturb(95.0); s.observe(entity_ref="arm02")
        leaked = s.sabun(entity_ref="arm02", target_entity="arm01") is not None
        results.append(("未対応の別個体の値を比較しない", leaked))
    finally:
        g["subtract"] = orig_sub

    return results


def hr(t):
    print("\n" + "═" * 66 + f"\n {t}\n" + "═" * 66)


def run():
    hr("差分には区間が残る")
    s = Scene(sensor_resolution=1.0)
    s.sim.disturb(95.0)
    s.observe()
    d = s.sabun()
    print(f"  目標100mm・観測{s.genzai_ichi().nominal}mm・分解能1mm")
    print(f"    代表差分       = {d.nominal} mm")
    print(f"    条件付き差分区間 = {d.lower}〜{d.upper} mm")
    print(f"    依存している前提 = {d.assumption_refs}")
    print(f"    残っている《◫》  = {d.unresolved}")
    print(f"  100 - 95 = 5 は数値演算として正しいが、")
    print(f"  物理的な誤差がちょうど5mmであることは保証しない。")
    try:
        d.at_resolution(0.1)
    except RE.IllegalFlow as e:
        print(f"\n  精度0.1mmを求めると → IllegalFlow: {e}")

    hr("充足は三値 ── 代表値だけでは確定しない")
    for pos, tol in ((99.0, 1.0), (100.0, 1.0), (95.0, 1.0)):
        sx = Scene(tolerance=tol); sx.sim.disturb(pos); sx.observe()
        dx = sx.sabun()
        print(f"  観測{pos:5.1f}mm 許容±{tol}mm → 区間{dx.lower:5.2f}〜{dx.upper:5.2f} "
              f"代表{dx.nominal:5.2f} → {sx.jusoku().value}")
    print(f"\n  99.0mm の場合、代表差分1.0mmは許容範囲以内だが、")
    print(f"  区間0.5〜1.5mmが境界をまたぐので、充足とも未充足とも確定しない。")

    hr("用途を変えても、過去の記録は変わらない")
    s7 = Scene(tolerance=1.0); s7.sim.disturb(99.0); s7.observe()
    print(f"  許容±1.0mm → {s7.jusoku_last().value}(最後に観測した断面での充足)")
    n0 = len(s7.ring.M.records)
    s7.set_tolerance(2.0, note="治具を替えたので許容を緩めた")
    print(f"  許容±2.0mm → {s7.jusoku_last().value}")
    print(f"  いまの断面での充足 → {s7.jusoku().value}"
          f"  ←用途変更でτが進んだので、いまは観測していない")
    print(f"  記録は {n0} → {len(s7.ring.M.records)} 件(追記のみ)")
    print(f"  観測値はそのまま: "
          f"{[x.payload.val['値'] for x in s7.ring.M.records if '観測' in x.payload.name]}")

    hr("差を認識する / 問題と判断する / 解消しようと作用する")
    s8 = Scene(); s8.sim.disturb(95.0); s8.observe()
    print(f"  ① 差を認識   : {s8.sabun()}  充足={s8.jusoku().value}")
    print(f"     (観測した断面では {s8.sabun_last()} / {s8.jusoku_last().value})")
    print(f"  ② 候補を形成 : {list(s8.hosei_kouho())}")
    print(f"     ——充足未確定から、特定の行動は自動的には導かれない")
    p0 = s8.sim.position
    h = s8.handan_hosei()
    print(f"  ② 判断       : {h.payload.val['選択']!r} "
          f"({h.payload.val['内容'].get('方式', '')})")
    print(f"     機械の位置 = {s8.sim.position}mm(判断では動かない。p0={p0})")
    I = s8.request_hosei()
    print(f"  ① 補正要求   : {I}")
    print(f"     《◫env_outcome》={s8.ring.outcome(I)!r}  機械={s8.sim.position}mm")
    s8.admit(I)
    print(f"  ③ 環境判定   : {s8.ring.outcome(I)!r}  機械={s8.sim.position}mm")
    print(f"     ○行動 = {s8.ring.koudou_kekka(I)!r}  ←受理は補正の成立ではない")
    s8.sim.step(1.0)
    print(f"  物理時間が1秒 : 機械={s8.sim.position}mm  主体の差分={s8.sabun()!r}")
    print(f"     ←動いても、観測するまで差分は《◫》")

    hr("変異試験")
    for label, fell in mutation_tests():
        print(f"  {'落ちた  ' if fell else '通った！'} {label}")


if __name__ == "__main__":
    run()
