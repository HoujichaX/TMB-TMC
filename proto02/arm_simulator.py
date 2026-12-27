"""外在世界 ── 主体の演算とは独立に状態が変化する機械。

この模擬器は時間数学を知らない。●も○も断面も持たず、物理量と物理時刻だけを持つ。
主体の τ を進めても、ここは一切動かない。ここが動いても、主体の τ は進まない。

    AIが①を発行した後、機械はAIの次の②を待たずに変化する。
    反対に、AIが②を何度実行しても、外在作用が成立しなければ機械は変化しない。

この非対称が、02で検証したいことの全部である。

センサーは分解能を持つ。分解能以下は、小さいのではなく《◫》——観測チャネルが
届けていない次元を、データ空間が持ってはいけない(次元忠実律)。

この模擬器が置いている前提(保証ではなく、前提として明示しておくもの):

  非破壊観測   sense() は対象に一切作用しない。実世界では観測機構自体が対象に
               作用する場合があり、そのときは観測と付随する外在作用を別々に
               記述する必要がある(⁂見るだけ / 〆繋ぐ の区別)。
               ここでは ⁂ だけを持つ機構として扱う。
  丸めと正常性  value は position を分解能で丸めた値であり、区間 value±分解能/2 は
               『この丸め方式のもとで、センサーが正常なら』真値を含む区間である。
               分解能は測定の正確性(校正ずれ・故障・系統誤差)までは保証しない。
               センサーの正常性は、この模擬器の外から与えられる前提である。
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Sensed:
    """センサーが届けた一件。量子化された値と、その分解能。

    値そのものではなく『分解能つきの値』が届く。分解能以下を確定させると、
    観測チャネルが届けた次元数を、データ空間が超えることになる。
    """
    t: float              # 外部時計の値。主体の断面τではない
    value: float          # 分解能で量子化された値
    resolution: float     # この値が持つ刻み

    def interval(self) -> tuple[float, float]:
        """真値が入っている区間。この中のどこかは《◫》。"""
        h = self.resolution / 2.0
        return (self.value - h, self.value + h)


class ArmSimulator:
    """一次元のアーム。位置と速度と物理時刻を持つ。

    主体からは sense() でしか読めず、sense() は何も変えない。
    動かすには accept() で命令を受理させる必要があり、受理するかどうかは
    こちらの都合で決まる——要求が届いたことは、実現したことではない。
    """

    MODES = ("応答", "未着", "拒否", "受理のみ", "ずれ")

    def __init__(self, position: float = 0.0, sensor_resolution: float = 1.0,
                 max_speed: float = 10.0, mode: str = "応答",
                 bias: float = 0.0):
        if mode not in self.MODES:
            raise ValueError(f"mode={mode!r} は {self.MODES} のいずれかで")
        self.t = 0.0
        self.position = position
        self.velocity = 0.0
        self.sensor_resolution = sensor_resolution
        self.max_speed = max_speed
        self.mode = mode
        self.bias = bias            # 到達位置のずれ。機械側の都合
        self._goal: Optional[float] = None
        self._accepted: list[dict] = []
        self._paths: dict[str, str] = {"観測": "正常", "作用": "正常"}

    # ---- 物理的な時間経過 ----

    def step(self, dt: float) -> None:
        """物理時刻を dt だけ進める。主体の τ とは無関係に進む。

        移動はここで起きる。accept() では起きない——要求を受け付けることと、
        物理的に動くことは別の事象である。目標が設定されていなければ、
        受理済みでも位置は変わらない。
        """
        if dt < 0:
            raise ValueError("物理時刻は巻き戻らない")
        self.t += dt
        if self._goal is None:
            self.position += self.velocity * dt
            return
        goal = self._goal + self.bias       # 機械側のずれ込み
        d = goal - self.position
        move = min(abs(d), self.max_speed * dt)
        self.position += move * (1.0 if d > 0 else -1.0 if d < 0 else 0.0)

    def disturb(self, delta: float) -> None:
        """外乱。主体に報告されない変化。"""
        self.position += delta

    # ---- 経路 ----
    # 観測経路と作用経路は独立に故障する。観測できないことから、作用できないことは
    # 導けない。経路の状態は外在条件であって、主体がそれを知るには報告か観測が要る。

    def path_state(self, which: str) -> str:
        """その経路の状態。試験器が設定・確認する外在条件。"""
        return self._paths.get(which, "正常")

    def set_path(self, which: str, state: str) -> None:
        if which not in ("観測", "作用"):
            raise ValueError(f"経路は観測/作用のいずれか({which!r})")
        if state not in ("正常", "故障", "◫"):
            raise ValueError(f"経路の状態は 正常/故障/◫ のいずれか({state!r})")
        self._paths[which] = state

    # ---- 観測 ----

    def sense(self) -> Optional[Sensed]:
        """読むだけ。位置も速度も物理時刻も変えない。

        分解能で量子化した値を返す。分解能以下の桁は、そもそも届かない。
        """
        if self.path_state("観測") != "正常":
            return None          # 観測経路が通っていない。《◫》であって0ではない
        r = self.sensor_resolution
        q = round(self.position / r) * r
        # 観測は機械に何の痕跡も残さない。読まれた回数すら数えない——
        # 数えると、機械が『観測されたこと』を覚えることになり、観測が作用になる。
        # 観測した回数は、観測した側(主体のM)が持つ。
        return Sensed(t=self.t, value=q, resolution=r)

    # ---- 命令の受理 ----

    def accept(self, command: dict) -> Optional[dict]:
        """①の要求を受ける。受理するかどうかはこちらが決める。

        ここでは位置を一切変えない。受理は『要求を受け付けた』という事象であって、
        移動ではない。移動は step() での時間展開によって起きる。
        accept() が位置を目標値にしてしまうと、要求と物理的実現の区別が消える。

        返り値は {"r": 環境判定の値, "t": 機構が名乗る時刻}、または None
        (未着——受理したかも分からない)。主体が物理時刻を知る経路は、機構が
        名乗ったこの値か、センサーが届けた値だけである——内部を覗いて知ってはいけない。
        """
        if self.path_state("作用") != "正常":
            return None                     # 作用経路が通っていない。《◫》
        if self.mode == "未着":
            return None                     # 届いたかどうかも分からない
        self._accepted.append(dict(command))
        if self.mode == "拒否":
            return {"r": "拒否", "t": self.t}     # 受けたが拒否した。目標は設定しない
        if self.mode == "受理のみ":
            return {"r": "通過", "t": self.t}     # 受理した。だが目標は設定しない
        self._goal = command.get("目標")           # 応答 / ずれ
        return {"r": "通過", "t": self.t}

    def arrived(self) -> bool:
        """目標(ずれ込み後)に到達しているか。試験器だけが使う——主体は使わない。"""
        if self._goal is None:
            return False
        return abs(self.position - (self._goal + self.bias)) < 1e-9
