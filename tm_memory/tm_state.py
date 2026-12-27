# -*- coding: utf-8 -*-
"""
tm_state.py — 時間数学(Temporal Mathematics)に基づく、AIエージェント用の
「消えない・誤魔化さない」状態管理ライブラリ

既存の状態管理(ただの辞書・設定の上書き・ベクトルDBのマージ)が持たない3つの区別を、
ネイティブに表現する:

  1. 「0」と「⊘」の区別:
     一時的な不在(◫_S的、待てば戻る)と、絶対的な不在(⊘_S的、戻る手段が無い)を
     同じ "None" に潰さない。

  2. 矛盾する複数ソースの情報を、平均・上書きで溶かさない:
     決着しない場合は ◫(未解決)のまま保持し、無理に1つの値へ確定させない。

  3. 消えたものは消えない(法則6: ●+(−●)=○):
     どんな遷移も履歴(history)に追記されるだけで、削除は一切起きない。
     「前は無かった(⊘)」と「有ったが去った(○)」はAPI上も型として区別される。

本体の真数体系(●有数・○去数・◫空位・⊘完全無)・方向子(⤋⤊↻↺✧↭↯)・法則1,2,3,5は
「時間数学 原始作用カタログ」「原始体系論文草案 v1.2」に基づく。
軟い不在/硬い不在は、本セッションで導出した⊘の主体相対化の拡張。
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional
import time


class Phase(Enum):
    YUSU = "●"       # 有数:実存・因果参加
    KYOSU = "○"      # 去数:存在後離脱・履歴保持(0ではない)
    KUI = "◫"        # 空位:potential場・まだ無いが創発しうる
    MU = "⊘"         # 完全無:非構造・創発禁止(この主体にとって絶対的な不在)


class Meaning(Enum):
    """Layer4: 意味位相。法則S1(有意味化)・S2(意味希薄化)・S3(注視増幅)に対応。
    ＊だけがエージェントの「能動的な注意」を要求する候補。？は素通りしてよい。
    """
    NONE = "n/a"       # まだ観測すらされていない
    SIGNIFICANT = "＊"  # 有意味:新規・注視に値する
    DILUTED = "？"      # 希薄化:繰り返しのため、もう個別の注視を要しない(アラート疲れ)


class Absence(Enum):
    """⊘・◫に付随する、不在の性質。phaseとは独立した軸。"""
    NONE = "n/a"              # 不在ではない(●か、解決済み)
    SOFT = "軟い不在"          # 主体自身の①(手段)でいずれ回復しうる
    HARD = "硬い不在"          # 回復の①が別の主体・別の層にあり、自力では回復不能


class TMError(Exception):
    """非合法構文(方向子の適用対象違反)。
    冷蔵庫モデル概要の非合法構文チェックに基づく:
      ○x↻ (去数に零落子は不可)
      ●x↺ (有数に残響は不可)
      ⊘✧→●x (完全無からの創発は禁止)
    """


@dataclass
class HistoryEntry:
    t: float
    op: str          # 適用された方向子、または操作名
    note: str
    from_phase: Optional[Phase]
    to_phase: Optional[Phase]


@dataclass
class Boundary:
    """▷/◁ が付けた、一つの切り出しの片側。対象そのものは変えない。

    二つの断面が関係する。この二つを一つにまとめてはいけない——
    まとめると、後から判明した境界が、当時から認識されていたように見える。
      t_target (τ₁): 対象の境界断面。この切り出しが指している、対象側の時点。
                     None は《◫》——境界が無いのではなく、どの断面かが未確定。
      t_marked (τ₂): 境界を指定した断面。この指定という事象が起きた時点。常に在る。
    τ₂ < τ₁ なら予告、τ₂ > τ₁ なら事後の特定、τ₂ ≈ τ₁ ならその場での切り出し。
    """
    kind: str        # "▷"(開始) または "◁"(終了)
    label: str       # この切り出しの名前。同じ対象に複数の切り出しを持てる
    t_marked: float
    note: str
    observer: str    # 誰の切り出しか
    t_target: Optional[float] = None


@dataclass
class Entity:
    name: str
    phase: Phase = Phase.KUI          # 初期状態は◫(まだ無いが、ありうる)
    value: Any = None
    decay_pressure: int = 0           # ⤋の蓄積(崩壊圧)
    growth_pressure: int = 0          # ⤊の蓄積(上昇圧)
    absence: Absence = Absence.NONE   # ⊘/◫のとき、不在の性質
    history: list[HistoryEntry] = field(default_factory=list)
    links: set[str] = field(default_factory=set)  # ↭で結ばれた相手(↯で切れる)
    # --- ○の鎖(系譜): ↺で遡れる先行実体の集合。タリーではなく集合として持つ ---
    # 「Eという軸」§4.3: 別々の(しかし鎖として繋がった)Eが寄り集まっている。
    # lineage_complete=False は《◫系譜》——祖先が無いのではなく、分からない。
    # True が保証するのは、この実装が管理する○の鎖の範囲に限る。
    # 外在世界における祖先の不在までは保証しない(@の向こう側は観測経由律の外)。
    lineage: set[str] = field(default_factory=set)
    lineage_complete: bool = True
    # --- ▷/◁ 事象子: この対象に付いた切り出しの境界。位相とは独立した軸 ---
    boundaries: list[Boundary] = field(default_factory=list)
    # --- Layer4: 意味位相 ---
    meaning: Meaning = Meaning.NONE
    in_memory: bool = False           # M(x): 記憶として残っているか
    ticks_unattended: int = 0         # 直近で⊚(注視)を受けずに経過したtick数
    reading: Optional[str] = None     # 最後に観測された時の「読み」(＊の中身)
    # --- 拡張仕様書 Extension A/C: ￥(飽和変調)・@(外生リスク) ---
    reinforcement: int = 0            # 同じ対象が繰り返し確信/強化された回数
    reinforcement_cap: Optional[int] = None  # ￥: これを超える強化は、履歴には残るが効果を持たない
    risk_p: Optional[float] = None    # @のリスクとしての確率(p<1)。実現すればp=1の@事象になる

    def _log(self, op: str, note: str, frm: Optional[Phase], to: Optional[Phase]):
        self.history.append(HistoryEntry(time.time(), op, note, frm, to))

    def __repr__(self):
        if self.lineage or not self.lineage_complete:
            inner = ",".join(sorted(self.lineage))
            if not self.lineage_complete:
                inner = (inner + ",◫") if inner else "◫"
            return f"{self.phase.value}{self.name}{{{inner}}}"
        return f"{self.phase.value}{self.name}"


class Store:
    """一主体分の状態空間。e^{(S)} に相当。"""

    def __init__(self, subject: str):
        self.subject = subject
        self._entities: dict[str, Entity] = {}
        # 複数ソースからの未決着な仮説。name -> {source: (claimed_phase, confidence)}
        self._pending: dict[str, dict[str, tuple[Phase, float]]] = {}
        # 章/場面の区切り [(開始時刻, ラベル)]。履歴は時刻で章に割り当てられる(履歴自体は汚さない)。
        self._chapters: list[tuple[float, str]] = []

    def begin_chapter(self, label: str) -> None:
        """以後の出来事を、この章/場面に属するものとして区切る。"""
        self._chapters.append((time.time(), label))

    # ---- 内部ヘルパ ----
    def _get_or_create(self, name: str) -> Entity:
        if name not in self._entities:
            self._entities[name] = Entity(name=name)
        return self._entities[name]

    def get(self, name: str) -> Entity:
        return self._get_or_create(name)

    # ---- 方向子の実行 ----

    def invent(self, name: str, value: Any = None) -> Entity:
        """✧ 発明子: ◫ → ●。⊘からは創発できない(非合法)。"""
        e = self._get_or_create(name)
        if e.phase == Phase.MU:
            raise TMError(f"⊘✧→●{name} は禁止: 完全無からの創発はできない")
        if e.phase == Phase.YUSU:
            # 既に実存しているものへの発明は、同一実体への再発明にはならない。
            raise TMError(f"●{name}✧ は無効: 発明は◫からのみ")
        if e.phase == Phase.KYOSU:
            # ○からの再発明は、時間方向律(○→●は宇宙に存在しない)への抜け道になる。
            # 制御された例外(echo/restore_exact/delayed_reexcite)を経由させる。
            raise TMError(f"○{name}✧ は無効: 去数からは発明できない(法則6)。"
                          f"echo(↺)/restore_exact/delayed_reexcite の、"
                          f"前提条件を持つ例外経路を使うこと")
        frm = e.phase
        e.phase = Phase.YUSU
        e.value = value
        e.absence = Absence.NONE
        e.decay_pressure = 0
        e.growth_pressure = 0
        e._log("✧", f"発明: {frm.value}→●", frm, Phase.YUSU)
        return e

    def decay(self, name: str, n: int = 1) -> Entity:
        """⤋ 崩壊子: ●にのみ適用。物理的劣化の圧力を蓄積する(位相はまだ変わらない)。"""
        e = self._get_or_create(name)
        if e.phase != Phase.YUSU:
            raise TMError(f"{e.phase.value}{name}⤋ は無効: 崩壊子は●にのみ適用できる")
        e.decay_pressure += n
        e._log("⤋" * n, f"崩壊圧+{n} (累計{e.decay_pressure})", e.phase, e.phase)
        return e

    def grow(self, name: str, n: int = 1) -> Entity:
        """⤊ 上昇子: ●にのみ適用。成長・増価の圧力を蓄積する。"""
        e = self._get_or_create(name)
        if e.phase != Phase.YUSU:
            raise TMError(f"{e.phase.value}{name}⤊ は無効: 上昇子は●にのみ適用できる")
        e.growth_pressure += n
        e._log("⤊" * n, f"上昇圧+{n} (累計{e.growth_pressure})", e.phase, e.phase)
        return e

    def recede(self, name: str, note: str = "") -> Entity:
        """↻ 零落子: ● → ○。去数は0ではなく、履歴を保持したまま去る。"""
        e = self._get_or_create(name)
        if e.phase != Phase.YUSU:
            raise TMError(f"{e.phase.value}{name}↻ は無効: 零落子は●にのみ適用できる(法則5)")
        frm = e.phase
        e.phase = Phase.KYOSU
        e._log("↻", note or "零落: ●→○(消滅ではなく去数化)", frm, Phase.KYOSU)
        return e

    def echo(self, name: str, new_name: str, value: Any = None) -> Entity:
        """↺ 残響子: ○ → 新しい●。非可逆則により、元の●とは別の実体が生まれる。
        生_d(消_d(●x)) = ●'x ≠ ●x

        元の実体がM(記憶)に蓄積されている場合、法則S4(記憶残響: M(○x↺)⇒P(＊y))に従い、
        生成される新実体は、観測(observe)を経ずに最初から＊(有意味)で立ち上がる
        ——「出来合いの」既知パターンとして扱われる、という意味。
        """
        e = self._get_or_create(name)
        if e.phase != Phase.KYOSU:
            raise TMError(f"{e.phase.value}{name}↺ は無効: 残響子は○にのみ適用できる(法則6)")
        if new_name == name:
            # 非可逆則: ↺の行き先は元の実体ではない。同じ名前に戻すと、
            # 系譜が自分自身を含み「遡れる先行実体の集合」でなくなる。
            raise TMError(f"○{name}↺→●{name} は無効: 残響の行き先は元の実体ではない(非可逆則)。"
                          f"別の名前を使うこと")
        if new_name in e.lineage:
            # 循環: a→b→a。名前で引く表である以上、同名への回帰は系譜を閉路にする。
            raise TMError(f"○{name}↺→●{new_name} は無効: {new_name} は {name} の系譜に既にある。"
                          f"系譜は閉路を持たない(○{new_name}の残響として立った実体へは戻れない)")
        new_e = self._get_or_create(new_name)
        if new_e.phase == Phase.MU:
            raise TMError(f"⊘{new_name} への↺残響は禁止: 完全無は創発禁止")
        frm = new_e.phase
        new_e.phase = Phase.YUSU
        new_e.value = value
        # ○の鎖を集合として蓄積する(合体ではなく集合。二重に入れても増えない)
        new_e.lineage = set(e.lineage) | {name}
        new_e.lineage_complete = e.lineage_complete
        if e.in_memory:
            new_e.meaning = Meaning.SIGNIFICANT
            new_e._log("S4", f"M({name}↺)⇒P(＊{new_name}): 記憶残響により出来合いの候補として生成",
                       frm, Phase.YUSU)
        else:
            new_e._log("↺", f"{name}の残響により生成(非可逆: {name}そのものではない)", frm, Phase.YUSU)
        e._log("↺⇒", f"{new_name}へ残響", e.phase, e.phase)
        return new_e

    # ---- Layer4: 意味位相(P1・M1・S1・S2・S3) ----

    def record(self, name: str, note: str = "") -> Entity:
        """〔〕: 記録だけ残す(意味は付けない)。◫なら●として現れ、既に●ならメモが履歴に追記される。"""
        e = self._get_or_create(name)
        if e.phase == Phase.KUI:
            frm = e.phase
            e.phase = Phase.YUSU
            e._log("〔〕", note or "記録", frm, Phase.YUSU)
        else:
            e._log("〔〕", note or "記録", e.phase, e.phase)
        return e

    def observe(self, name: str, reading: Optional[str] = None) -> Entity:
        """P1+S1: 有数xが主観像として観測され、意味を帯びる(＊)。
        これは「新規として、律儀に注視された」ことを意味する——アラートで言えば、
        初めてオペレータ(やエージェント)が中身を読んで判断したことに相当する。

        ￥(戸愚弟子・飽和変調、拡張仕様書Extension A/C「最優先採用」): 同じ対象への
        繰り返しの確信強化(observe/attendの連打)を、reinforcement_capで頭打ちにする。
        上限を超えた分は履歴には残るが、readingを上書きしない——「何度も自分に言い聞かせた」
        ことと「新しい確信が加わった」ことを、記録上区別するため。これが無いと、
        AIが自分自身の過去の確信を繰り返し参照して、根拠なく確信度だけが増幅し続ける
        (循環 ↻∘↺ の暴走)のを止められない。
        """
        e = self._get_or_create(name)
        e.meaning = Meaning.SIGNIFICANT
        e.ticks_unattended = 0
        e.reinforcement += 1
        if e.reinforcement_cap is not None and e.reinforcement > e.reinforcement_cap:
            e._log("P1+S1￥", f"強化{e.reinforcement}回目: 上限{e.reinforcement_cap}超過につき"
                   f"履歴にのみ残し、readingは更新しない(飽和)", e.phase, e.phase)
            return e
        if reading:
            e.reading = reading
        e._log("P1+S1", reading or "観測により有意味化(＊)", e.phase, e.phase)
        return e

    def cap_reinforcement(self, name: str, cap: int) -> Entity:
        """￥ 今後のobserve()による確信強化に上限を設ける。"""
        e = self._get_or_create(name)
        e.reinforcement_cap = cap
        e._log("￥", f"強化の上限を{cap}に設定(以後はここで頭打ち)", e.phase, e.phase)
        return e

    def remember(self, name: str) -> Entity:
        """M1: ●x → M(x)。実存経験を記憶として残す。以後、この実体からの↺はS4経路を取る。"""
        e = self._get_or_create(name)
        e.in_memory = True
        e._log("M1", "記憶M(x)として記録", e.phase, e.phase)
        return e

    def attend(self, name: str) -> Entity:
        """S3: ⊚＊x。注視により意味の希薄化(S2)を押しとどめる。"""
        e = self._get_or_create(name)
        e.ticks_unattended = 0
        if e.meaning == Meaning.DILUTED:
            e.meaning = Meaning.SIGNIFICANT
        e._log("S3", "注視(⊚)により意味を保持/回復", e.phase, e.phase)
        return e

    def tick(self, dilution_threshold: int = 2):
        """時間を1刻み進める。S2(意味希薄化): ＊のまま⊚(attend)を受けずに
        dilution_threshold回を超えて経過した実体は、？(無意味・アラート疲れ)へ希薄化する。
        これは全実体に対して毎tick呼ぶことを想定する——注視(S3)が無ければ、
        希薄化(S2)は無抵抗に進行する、という本セッションの結論をそのまま実装したもの。
        """
        for e in self._entities.values():
            if e.meaning == Meaning.SIGNIFICANT:
                e.ticks_unattended += 1
                if e.ticks_unattended > dilution_threshold:
                    e._log("S2", f"⊚なしで{e.ticks_unattended}tick経過→意味希薄化(＊→？)",
                           e.phase, e.phase)
                    e.meaning = Meaning.DILUTED

    def combine(self, name_a: str, name_b: str, new_name: str, value: Any = None) -> Entity:
        """↭ 合相子: ●+● → 新しい●。両者はlinksで結ばれる(↯で切れる)。"""
        a, b = self._get_or_create(name_a), self._get_or_create(name_b)
        if a.phase != Phase.YUSU or b.phase != Phase.YUSU:
            raise TMError(f"↭ は無効: {name_a},{name_b} の両方が●でなければならない")
        new_e = self._get_or_create(new_name)
        if new_e.phase != Phase.KUI:
            # crystallize/delayed_reexcite と同じ制約: 合相の行き先は◫のみ。
            # これが無いと、既存の●○を黙って上書きできてしまう。
            raise TMError(f"↭ は無効: new_name={new_name} は既に "
                          f"{new_e.phase.value} である。合相の行き先は◫のみ")
        frm = new_e.phase
        new_e.phase = Phase.YUSU
        new_e.value = value
        # 両親の系譜を集合として合流させる。同じ祖先を複数経路から継承しても、
        # 集合なので重複しない。親(name_a,name_b)自身は●のままで○になっていないため、
        # ○の鎖には入れない——入れるのは、親が去数化してからである。
        # 片方でも系譜が不完全なら、合流した系譜も不完全(《◫系譜》は伝播する)。
        new_e.lineage = set(a.lineage) | set(b.lineage)
        new_e.lineage_complete = a.lineage_complete and b.lineage_complete
        new_e.links |= {name_a, name_b}
        a.links.add(new_name)
        b.links.add(new_name)
        new_e._log("↭", f"{name_a}+{name_b} の合相で生成", frm, Phase.YUSU)
        return new_e

    def sever(self, new_name: str, note: str = "") -> Entity:
        """↯ 断相子: ↭で生成された関係を断つ。実体は○化する。"""
        e = self._get_or_create(new_name)
        if not e.links:
            raise TMError(f"↯{new_name} は無効: 結ばれた関係が無い")
        return self.recede(new_name, note or "↯断相: 関係の断裂")

    # ---- ⊘の主体相対化: 軟い不在/硬い不在 ----

    def seal(self, name: str, hard: bool, reason: str = "") -> Entity:
        """主体にとってアクセス不能にする(@外生事象を想定: 停電・HDD撤去・死亡等)。
        hard=False: 軟い不在(自分の①でいずれ回復しうる)。位相は◫のまま、absenceだけ立てる。
        hard=True : 硬い不在(⊘_S)。この主体にとっては絶対的な不在として扱う。
        """
        e = self._get_or_create(name)
        e.absence = Absence.HARD if hard else Absence.SOFT
        if hard:
            frm = e.phase
            e.phase = Phase.MU
            e._log("@(外生)", f"硬い不在化(⊘_{self.subject}): {reason}", frm, Phase.MU)
        else:
            e._log("@(外生)", f"軟い不在化(◫_{self.subject}寄り): {reason}", e.phase, e.phase)
        return e

    def unseal(self, name: str, value: Any = None) -> Entity:
        """軟い不在の解消(自力でアクセス回復)。硬い不在(⊘)からの直接回復は不可——
        ⊘からは✧経由でしか新しい●は生まれない(非合法例⊘✧禁止はinventが担保)。"""
        e = self._get_or_create(name)
        if e.absence == Absence.HARD:
            raise TMError(f"{name} は硬い不在(⊘_{self.subject}): 自力では回復できない。"
                           f"別の主体の①による解除(seal以前の層への委譲)が必要")
        prev = e.absence
        e.absence = Absence.NONE
        if prev != Absence.NONE:
            if value is not None:
                e.value = value
            e._log("unseal", f"{prev.value}を解消(自力で回復)" + (f": {value}" if value is not None else ""),
                   e.phase, e.phase)
        return e  # ◫のままなら、invent()で●化するのは呼び出し側の判断。

    # ---- @: 外生的記述子とリスク(拡張仕様書Extension C「最優先採用」) ----
    # @は系内因果から生成されない非正規イベントで、起きた後にのみ書ける。
    # risk_pは、まだ起きていない段階での「様態スコープの潜在」(p<1)——
    # ◫(系内から✧で創発しうる潜在)と対になる「系外から割り込みうる潜在」。

    def flag_risk(self, name: str, p: float, note: str = "") -> Entity:
        """まだ起きていない外生リスクを、確率p(<1)で登録する(◫のまま、risk_pだけ立てる)。
        FMEA/フォルトツリーのような「起きるかもしれない外部事象」を、
        report()(=既に起きたことについての食い違う主張)とは別に持つための窓口。"""
        e = self._get_or_create(name)
        if not (0 < p < 1):
            raise TMError(f"flag_risk: pは0<p<1でなければならない(p=1は実現済みのため@として書く): {p}")
        e.risk_p = p
        e._log("@(risk)", f"外生リスクとして登録(p={p}): {note}", e.phase, e.phase)
        return e

    def materialize_risk(self, name: str, note: str = "") -> Entity:
        """登録していたリスクが実際に起きた(p=1の@事象になった)。系内因果からの生成ではないので、
        ◫✧(発明)ではなく@として扱う——invent()を使わず、ここで直接●化する。"""
        e = self._get_or_create(name)
        if e.phase == Phase.MU:
            raise TMError(f"⊘{name}@ は禁止: 完全無からの創発は、外生イベントでも禁止")
        if e.risk_p is None:
            # 「前段の登録→後段の確定」の二段操作。前段を飛ばせてはいけない。
            raise TMError(f"{name}@ は無効: flag_riskで登録していないリスクは実現できない")
        if e.phase == Phase.KYOSU:
            raise TMError(f"○{name}@ は無効: 去数からの実現はできない。"
                          f"echo(↺)/restore_exact/delayed_reexcite を使うこと")
        frm = e.phase
        e.phase = Phase.YUSU
        e.risk_p = 1.0
        e._log("@", f"外生イベントとして実現(p=1): {note}", frm, Phase.YUSU)
        return e

    # ---- 多主体の矛盾報告: ≟による保留、平均化しない ----

    def report(self, name: str, source: str, claimed_phase: Phase, confidence: float):
        """他ソースからの報告を、無条件の事実として即採用しない。
        仮説として保持し、resolve()が呼ばれるまで実体の位相は変えない。

        同一ソースからの二度目の報告は、辞書としては上書きするが、
        上書きされる前の報告を黙って消さない——entityのhistoryに追記してから上書きする
        (Geminiのレビューで指摘された欠落を修正)。
        """
        e = self._get_or_create(name)
        bucket = self._pending.setdefault(name, {})
        if source in bucket:
            prev_phase, prev_conf = bucket[source]
            e._log("≟(報告更新)",
                   f"{source}の報告を更新: {prev_phase.value}(確信{prev_conf})→"
                   f"{claimed_phase.value}(確信{confidence})。旧報告は履歴に保持",
                   e.phase, e.phase)
        bucket[source] = (claimed_phase, confidence)

    def resolve(self, name: str, margin: float = 0.2, eps: float = 1e-9) -> Optional[Phase]:
        """≟: 保留中の報告を比較する。
        最有力と次点の確信差がmargin未満なら、断面整合律に従い未解決(◫)のまま保持し、
        どちらの報告も採用しない(平均も取らない)。差があれば採用し、履歴に出典を残す。

        epsは浮動小数点の丸め誤差を吸収するための許容値。例えば0.70-0.50は数学的には
        margin=0.20とちょうど等しいが、浮動小数点では0.19999999999999996になり、
        epsが無いと「境界ちょうど」のケースが不安定に拮抗判定されてしまう
        (Geminiのレビューで指摘された境界値バグの修正)。
        """
        reports = self._pending.get(name)
        if not reports:
            return None
        ranked = sorted(reports.items(), key=lambda kv: kv[1][1], reverse=True)
        top_source, (top_phase, top_conf) = ranked[0]
        e = self._get_or_create(name)
        # 比べる相手は「食い違う主張」だけ。同じ位相を主張する報告は、拮抗ではなく一致(補強)。
        conflicting = [(src, (ph, conf)) for src, (ph, conf) in ranked[1:] if ph != top_phase]
        agreeing = [src for src, (ph, _) in ranked[1:] if ph == top_phase]
        if conflicting:
            _, (_, second_conf) = conflicting[0]
            if (top_conf - second_conf) < (margin - eps):
                e._log("≟(未解決)", f"食い違う主張が拮抗({ranked}): ◫のまま保持、平均化しない",
                       e.phase, e.phase)
                self._pending[name] = reports  # 保留継続
                return None
        frm = e.phase
        e.phase = top_phase
        rejected = [(src, ph.value, conf) for src, (ph, conf) in conflicting]
        e._log("≟(採用)",
               f"{top_source}の報告(確信{top_conf})を採用。一致: {agreeing}。却下: {rejected}(履歴に残す)",
               frm, top_phase)
        self._pending.pop(name, None)
        return top_phase

    # ---- ▷/◁ 事象子: 境界の指定(実体を生成・消滅・上書きしない) ----

    def _mark(self, name: str, kind: str, label: str, note: str,
              at: Optional[float] = None) -> Entity:
        e = self._get_or_create(name)
        if e.phase in (Phase.KUI, Phase.MU):
            # 境界指定で実体を立ててはいけない。観測していないものを切り出せない(次元忠実律)。
            raise TMError(f"{kind}{name}[{label}] は無効: 対象が {e.phase.value} である。"
                          f"境界の指定は実体を生成しない——先に●として観測されている必要がある")
        if any(b.kind == kind and b.label == label for b in e.boundaries):
            raise TMError(f"{kind}{name}[{label}] は無効: その切り出しの{kind}は既にある。"
                          f"過去の境界を上書きしない(別の切り出しなら別のlabelを使う)")
        now = time.time()
        e.boundaries.append(Boundary(kind, label, now, note, self.subject, at))
        when = "τ₁未確定(《◫》)" if at is None else (
            "事後の特定" if at < now else ("予告" if at > now else "その場"))
        e._log(kind, note or f"切り出し[{label}]の{'開始' if kind == '▷' else '終了'}境界を指定"
                             f"(対象の位相は変えない / {when})", e.phase, e.phase)
        return e

    def begin_event(self, name: str, label: str, note: str = "",
                    at: Optional[float] = None) -> Entity:
        """▷ 切り出しの開始境界を指定する。対象の発生や生成を意味しない。
        at は対象の境界断面τ₁。省略すると《◫》——指定はしたが、どの断面かは未確定。"""
        return self._mark(name, "▷", label, note, at)

    def end_event(self, name: str, label: str, note: str = "",
                  at: Optional[float] = None) -> Entity:
        """◁ 切り出しの終了境界を指定する。対象の消滅や○化を意味しない。
        ▷が無くても指定できる(終了だけを観測した場合。開始境界は《◫》のまま)。"""
        return self._mark(name, "◁", label, note, at)

    def cuts(self, name: str) -> dict[str, dict]:
        """この対象に付いた切り出しを、labelごとに返す。
        片側しか無い切り出しは、もう片側が《◫》——境界が無いのではなく、未確定。"""
        e = self._get_or_create(name)
        out: dict[str, dict] = {}
        for b in e.boundaries:
            c = out.setdefault(b.label, {"▷": None, "◁": None, "observer": b.observer})
            # 指定の有無(キーが埋まるか)と、τ₁の確定(t_targetがNoneでないか)は別物
            c[b.kind] = {"τ1": b.t_target, "τ2": b.t_marked, "note": b.note}
        for label, c in out.items():
            c["marked_both"] = c["▷"] is not None and c["◁"] is not None
            # 区間として読めるのは、両側が指定され、かつ両側のτ₁が確定しているときだけ
            c["range_known"] = bool(
                c["marked_both"]
                and c["▷"]["τ1"] is not None and c["◁"]["τ1"] is not None)
        return out

    # ---- ○の鎖: 集合として読む / Layer1へ翻訳して数える ----

    def lineage(self, name: str) -> tuple[set[str], bool]:
        """○{a,b,c} の集合そのものを返す。第2要素は、その集合が全部かどうか。
        Falseなら《◫系譜》——これ以上遡れないのではなく、遡れるかが分からない。"""
        e = self._get_or_create(name)
        return set(e.lineage), e.lineage_complete

    def lineage_count(self, name: str) -> tuple[int, bool]:
        """ゝ: 集合をLayer1の数値へ翻訳する。○{a,b,c} ゝ 3。
        集合自体は変わらない(3は集合の表現であって、集合の代替物ではない)。
        第2要素がFalseなら、返り値は下限であって総数ではない。"""
        e = self._get_or_create(name)
        return len(e.lineage), e.lineage_complete

    def fold(self, name: str, op: str, summary: str) -> int:
        """【明示的な例外】履歴のうち op が一致する細部を畳み、1行の痕跡(fold)に置き換える。
        「何も削除しない」原則の唯一の例外で、不可逆。畳んだ件数と要約は痕跡として残る
        (細部は去るが、去ったこと自体は○として残る)。呼び出し側が意図して許可した種類にだけ使う。
        """
        e = self._get_or_create(name)
        keep = [h for h in e.history if h.op != op]
        n = len(e.history) - len(keep)
        if n == 0:
            return 0
        e.history = keep
        e._log("fold", f"{n}件の「{op}」を畳んだ(不可逆の圧縮): {summary}", e.phase, e.phase)
        return n

    # ---- 監査ログ: 何も削除しない ----

    def dump(self) -> str:
        lines = [f"=== Store(subject={self.subject}) ==="]
        for name, e in self._entities.items():
            absence_tag = f" [{e.absence.value}]" if e.absence != Absence.NONE else ""
            meaning_tag = f" {e.meaning.value}" if e.meaning != Meaning.NONE else ""
            mem_tag = " M" if e.in_memory else ""
            lin = ",".join(sorted(e.lineage)) + ("" if e.lineage_complete else ",◫")
            lineage_tag = f" ○{{{lin.lstrip(',')}}}" if (e.lineage or not e.lineage_complete) else ""
            cut_tag = ""
            if e.boundaries:
                parts = []
                for label, c in self.cuts(name).items():
                    def mk(side, sym):
                        if c[side] is None:
                            return "◫"                     # 誰も切り出していない
                        return sym if c[side]["τ1"] is not None else sym + "◫"
                    parts.append(f"{mk('▷','▷')}{label}{mk('◁','◁')}")
                cut_tag = " " + " ".join(parts)
            lines.append(f"{e.phase.value}{name}{absence_tag}{meaning_tag}{mem_tag}{lineage_tag}{cut_tag}  "
                          f"(⤋{e.decay_pressure} ⤊{e.growth_pressure} links={sorted(e.links)})")
            for h in e.history:
                lines.append(f"    - {h.op:8s} {h.note}")
        if self._pending:
            lines.append("--- 未解決の仮説 ---")
            for name, reports in self._pending.items():
                lines.append(f"  {name}: {reports}")
        return "\n".join(lines)

    # ---- セーブ/ロード(JSON): 履歴・未解決仮説ごと、何も落とさず永続化する ----

    def to_dict(self) -> dict:
        def ent(e: Entity) -> dict:
            return {
                "name": e.name, "phase": e.phase.value, "value": e.value,
                "decay_pressure": e.decay_pressure, "growth_pressure": e.growth_pressure,
                "absence": e.absence.value, "links": sorted(e.links),
                "lineage": sorted(e.lineage), "lineage_complete": e.lineage_complete,
                "boundaries": [{"kind": b.kind, "label": b.label, "t_marked": b.t_marked,
                                "t_target": b.t_target,
                                "note": b.note, "observer": b.observer} for b in e.boundaries],
                "meaning": e.meaning.value, "in_memory": e.in_memory,
                "ticks_unattended": e.ticks_unattended, "reading": e.reading,
                "reinforcement": e.reinforcement, "reinforcement_cap": e.reinforcement_cap,
                "risk_p": e.risk_p,
                "history": [{"t": h.t, "op": h.op, "note": h.note,
                             "from": h.from_phase.value if h.from_phase else None,
                             "to": h.to_phase.value if h.to_phase else None}
                            for h in e.history],
            }
        return {
            "format": "tm_state/2",
            "subject": self.subject,
            "entities": [ent(e) for e in self._entities.values()],
            "chapters": [[t, lb] for t, lb in self._chapters],
            "pending": {n: {s: [ph.value, c] for s, (ph, c) in r.items()}
                        for n, r in self._pending.items()},
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Store":
        fmt = d.get("format")
        if fmt not in ("tm_state/1", "tm_state/2"):
            raise TMError(f"未知のセーブ形式: {fmt}")
        # tm_state/1 には系譜が記録されていない。その数だけ○を生成して移行してはならない——
        # 個々の履歴が残っていない以上、対応は◫(lineage_complete=False)である。
        P = {p.value: p for p in Phase}
        A = {a.value: a for a in Absence}
        M = {m.value: m for m in Meaning}
        s = cls(d["subject"])
        for x in d["entities"]:
            e = Entity(name=x["name"], phase=P[x["phase"]], value=x["value"],
                       decay_pressure=x["decay_pressure"], growth_pressure=x["growth_pressure"],
                       absence=A[x["absence"]], links=set(x["links"]),
                       lineage=set(x.get("lineage", ())),
                       lineage_complete=bool(x.get("lineage_complete", False)),
                       boundaries=[Boundary(b["kind"], b["label"],
                                            b.get("t_marked", b.get("t", 0.0)), b["note"],
                                            b.get("observer", d["subject"]),
                                            # 旧形式はτ₂しか持たない。τ₁は《◫》であって、
                                            # τ₂で代用してはいけない(指定時点を境界断面と偽ることになる)
                                            b.get("t_target"))
                                   for b in x.get("boundaries", ())],
                       meaning=M[x["meaning"]], in_memory=x["in_memory"],
                       ticks_unattended=x["ticks_unattended"], reading=x.get("reading"),
                       reinforcement=x.get("reinforcement", 0), reinforcement_cap=x.get("reinforcement_cap"),
                       risk_p=x.get("risk_p"))
            e.history = [HistoryEntry(h["t"], h["op"], h["note"],
                                      P[h["from"]] if h["from"] else None,
                                      P[h["to"]] if h["to"] else None)
                         for h in x["history"]]
            s._entities[e.name] = e
        s._chapters = [(t, lb) for t, lb in d.get("chapters", [])]
        s._pending = {n: {src: (P[ph], c) for src, (ph, c) in r.items()}
                      for n, r in d["pending"].items()}
        return s

    def save(self, path: str) -> None:
        import json
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=1)

    @classmethod
    def load(cls, path: str) -> "Store":
        import json
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))
