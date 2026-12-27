"""時間数学エンジン (Temporal Mathematics Engine)

総論 v0.1 付録の Python 実装を、実行可能な .py として起こしたもの。
docx から抽出したテキストはインデントが潰れていたため、字句は原文のまま、
構造だけを復元したうえで、二点を改訂してある。

  改訂1 (①の三段分割): 旧 Ring.meirei は P から ●choice を直接返していた。
        これは Root(①) の ①op ↛ 成立 に反する(文書B §4)。
        ②判断 / ①外在要求 / ③結果の記録 に分けた。

  改訂2 (時間の四分離): 旧実装は Shinsu.tau と Ring.tau がどちらも裸の整数で、
        系統A(対象のメソッド)は対象自身の断面を、系統B(Ringの三段)は主体の
        カウンタを、同じ欄へ代入していた。Tau に系列識別を入れ、
        対象の時間展開(Shinsu)と、観測・記録の時間展開(Record)を分けた。

        対象の時間 ≠ 主体の時間 ≠ 記録の順序 ≠ 外部時計の時間
        どれも時間に関係するが、互いに代用できない。

構成(下から積み上げ):
  1. 真数体系コア ── ●○◫⊘、方向子、五律、|τ 切り出し
  2. 記述論の環 ── ③記録 → ②演算 → ①命令、M が次を変調する循環
  3. 実証デモ ── 破壊的代入(③省略) vs 関数型(③保持) = 法則6

時間数学の原則:
  - Layer3(存在論)が本体。ここでは Python が Layer0 実装。
  - 法則6: ●+(−●)=○ 消滅は0に還元されない。去数は履歴に残る。
  - 五律: ○→● は存在しない(復活なし)。○↺⇒◫✧→●' のみ(再生成)。
"""

from __future__ import annotations
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Any, Optional
import itertools


class IllegalFlow(Exception):
    """存在流カタログに載っていない時間流＝宇宙に存在しない流れ。
    『禁止』ではなく『その時間方向が無い』ことを表す。"""
    pass


# ============================================================
# 0. 断面 (Tau) ── 系列に属する指標であって、裸の整数ではない
# ============================================================

@dataclass(frozen=True, order=False)
class Tau:
    """断面。どの系列に属する値として記述されたかを保持する。

    Tau("entity:machine_01", 3) と Tau("subject:A", 3) は、整数部分が同じでも
    異なる断面である。系列をまたいだ大小比較は、対応関係が与えられない限り
    定義しない——定義してしまうと、対象の時間と主体の時間が再び一つになる。

    series_ref は主体の本人性を証明するものではない。
    どの系列に属する値として記述されたかを保持する識別子にすぎない。
    """
    series_ref: str
    index: int

    def __repr__(self):
        return f"τ{self.index}@{self.series_ref}"

    def _cmp_guard(self, other) -> None:
        if not isinstance(other, Tau):
            raise TypeError(f"Tau と {type(other).__name__} は比較できない")
        if self.series_ref != other.series_ref:
            raise IllegalFlow(
                f"{self!r} と {other!r} の大小比較は定義されていない: "
                f"系列が異なる({self.series_ref} / {other.series_ref})。"
                f"対応関係が与えられない限り、系列をまたいだ順序は無い")

    def __lt__(self, other): self._cmp_guard(other); return self.index < other.index
    def __le__(self, other): self._cmp_guard(other); return self.index <= other.index
    def __gt__(self, other): self._cmp_guard(other); return self.index > other.index
    def __ge__(self, other): self._cmp_guard(other); return self.index >= other.index

    def next(self) -> "Tau":
        """同じ系列の次の断面。系列は変えない。"""
        return Tau(self.series_ref, self.index + 1)


class Match(Enum):
    """≟ 照合の結果。真偽二値ではない。
    ◫ は『異なると確定した』ではなく『同一かどうかが分からない』である。"""
    ICCHI = "一致"
    FUICCHI = "不一致"
    KUI = "◫"

    def __bool__(self):
        # if match_section(...) と書いて ◫ を真偽に潰すのを防ぐ
        raise IllegalFlow(
            f"Match.{self.name} を真偽値として使えない。"
            "一致/不一致/◫ の三値であり、◫ は偽ではない")


def same_identifier(a: Tau, b: Tau,
                    route_a: Optional[str] = None, route_b: Optional[str] = None) -> bool:
    """構造上の識別子比較。機械的な一致だけを見る。

    《◫》は受け付けない——分からない断面は、識別子として比較できない。
    観測上の断面照合は match_section を使うこと。
    """
    if a is None or b is None:
        raise IllegalFlow(
            "識別子比較に《◫》は渡せない(分からない断面は識別子として比較できない)。"
            "観測上の照合には match_section を使うこと")
    return a == b and route_a == route_b


def match_section(a: Optional[Tau], b: Optional[Tau],
                  route_a: Optional[str] = None, route_b: Optional[str] = None,
                  taiou: Optional[dict] = None) -> Match:
    """観測上の断面照合。≟ の契約に従い、三値を返す。

      同じ観測枠・同じ断面   → 一致
      同じ系列で異なる断面   → 不一致
      異なる系列間の断面対応 → 対応関係がなければ◫
      片方の断面が不明      → ◫

    taiou は宣言された点対応 {(系列A, 添字A, 系列B): 添字B}。
    与えられていない限り、系列をまたいだ照合は◫である——不一致と確定してはいけない。

    点対応であって、オフセットではない。一点の対応を系列全体へ広げると、
    二主体の認識が歩調を揃えて進む前提を置いたことになる——そうは進まない。
    宣言された点から外れた組は、一致でも不一致でもなく◫である。
    """
    if a is None or b is None:
        return Match.KUI
    if route_a != route_b:
        # 観測枠が違う。同じ整数でも、同じ断面を見ているとは言えない
        return Match.KUI
    if a.series_ref == b.series_ref:
        return Match.ICCHI if a.index == b.index else Match.FUICCHI
    if taiou:
        # 宣言された点そのものだけを照合する。他の点は◫のまま。
        mapped = taiou.get((a.series_ref, a.index, b.series_ref))
        if mapped is not None:
            # 宣言と食い違う添字は、不一致と確定せず◫にする——
            # 一点の対応は、他の点について何も言わない。
            return Match.ICCHI if mapped == b.index else Match.KUI
    return Match.KUI


def same_section(a: Optional[Tau], b: Optional[Tau],
                 route_a: Optional[str] = None, route_b: Optional[str] = None) -> bool:
    """同一断面であることを『確認できた』ときだけ真。

    偽は『異なる断面であることが確定した』ではない——確認できなかった場合も偽になる。
    この区別が要るときは match_section を使うこと。
    """
    return match_section(a, b, route_a, route_b) is Match.ICCHI


# ============================================================
# 1. 真数体系コア (True-Number Core) ── Layer3 存在論
# ============================================================

class Phase(Enum):
    """存在位相。真数体系 ●○◫⊘。"""
    YUSU = "●"       # 有数 : 実存・因果参加
    KYOSU = "○"      # 去数 : 去存・履歴保持(消滅ではない)
    KUI = "◫"        # 空位 : potential場・創発母体
    KANZEN_MU = "⊘"  # 完全無: 存在流なし・名指された無


_entity_seq = itertools.count(1)
_UNSET = object()          # 「指定されなかった」と「《◫》と指定された」を区別する番人


def _add(a, b):
    if a is None:
        return b
    return a + b


@dataclass(frozen=True)
class Shinsu:
    """真数。一つの存在を、名前・位相・切り出した断面値で表す。

    断面値 val は |τ で切り出したときの Layer1 翻訳(● ゝ x)。
    ◫ と ⊘ は翻訳不能なので val=None(存在論翻訳表)。

    entity_tau に入るのは『対象について記述された断面』であって、
    全主体に共通する絶対断面ではない。AとBが同じ機械の停止について
    異なる断面を記録したとき、対象が二つあるとも、どちらかが誤っているとも
    限らない——断面の属する系列が違う可能性がある。
    entity_tau=None は《◫》——断面が無いのではなく、どの断面かが分からない。

    entity_id は個体の識別子。同名・同値でも、別に立てたものは別個体である。
    origin は発生系譜——再生成で生まれた個体から、旧個体へ遡るための参照。
    """
    name: str
    phase: Phase
    val: Any = None
    entity_tau: Optional[Tau] = _UNSET     # type: ignore[assignment]
    entity_id: str = ""
    origin: Optional[str] = None

    def __post_init__(self):
        if not self.entity_id:
            object.__setattr__(self, "entity_id", f"e{next(_entity_seq)}:{self.name}")
        if self.entity_tau is _UNSET:
            # 新しく立てた対象は、自分の系列をτ0から始める。
            # 断面不明として立てたいときは entity_tau=None を明示する。
            object.__setattr__(self, "entity_tau", Tau(f"entity:{self.entity_id}", 0))

    def __repr__(self):
        v = "" if self.val is None else f"={self.val}"
        t = "|◫" if self.entity_tau is None else f"|{self.entity_tau!r}"
        return f"{self.phase.value}{self.name}{v}{t}"

    def brief(self) -> str:
        """系列まで出すと読みにくいので、添字だけの短い表示。"""
        v = "" if self.val is None else f"={self.val}"
        t = "|◫" if self.entity_tau is None else f"|τ{self.entity_tau.index}"
        return f"{self.phase.value}{self.name}{v}{t}"

    # ── 方向子 (原始作用) ──
    # 五律により、存在する時間流のみメソッドとして提供する。

    def _advance(self) -> Optional[Tau]:
        """同一対象の時間展開に伴う断面更新。系列は変えない。
        断面が《◫》なら進めない——分からない断面の次は、やはり分からない。"""
        return None if self.entity_tau is None else self.entity_tau.next()

    def zeiraku(self) -> "Shinsu":
        """↻ 零落子: ●→○ 実存遷移(法則1)。有数専用。
        去数化しても消えない(法則6)——去数として履歴に残る。
        同一対象の位相遷移なので、entity_id と系列は引き継ぐ。"""
        if self.phase is not Phase.YUSU:
            raise IllegalFlow("↻ は有数専用(○x↻ は宇宙に存在しない)")
        return replace(self, phase=Phase.KYOSU, entity_tau=self._advance())

    def joushou(self, delta) -> "Shinsu":
        """⤊ 上昇子: ●に作用して断面値を上げる。これは ① 命令(操作)。
        |τ が進む = 別の時刻の断面。x=x+1 はこれ。"""
        if self.phase is not Phase.YUSU:
            raise IllegalFlow("⤊ は有数/空位に作用する")
        return replace(self, val=_add(self.val, delta), entity_tau=self._advance())

    @staticmethod
    def hatsumei(name: str, val=None) -> "Shinsu":
        """✧ 発明子: ◫✧→● 創発(法則3)。◫ 起点必須。
        ⊘ からの創発は存在しない(五律・起点制約)。"""
        return Shinsu(name, Phase.YUSU, val)


def fukkatsu_check(o: Shinsu) -> None:
    """○→● 復活は存在しない(五律・時間方向律)。
    あるのは再生成 ○↺⇒◫✧→●' のみ。"""
    raise IllegalFlow(
        f"{o} の復活(○→●)は宇宙に存在しない。"
        "再生成 ○↺⇒◫✧→●' のみが存在する(生成されるのは x ではなく x')")


def saiseisei(o: Shinsu, val=None) -> Shinsu:
    """○↺⇒◫✧→●' 再生成。去数の残響が空位を励起し、別物 x' を創発する。
    完全復元は禁止(＄戸愚兄子の不可逆性)。

    旧実装は o.tau + 1 として、新個体が旧個体の時間系列をそのまま継承していた。
    非継承原則に従い、新個体は自分の系列をτ0から始める——旧個体の断面がτ5
    だったとしても、新個体がτ6から始まる必然性は無い。
    旧個体との関係は origin(発生系譜)として保持する。
    """
    if o.phase is not Phase.KYOSU:
        raise IllegalFlow("再生成の起点は去数 ○ のみ")
    return Shinsu(o.name + "'", Phase.YUSU, val, origin=o.entity_id)


# ============================================================
# 2. 記述論の環 (Description-Theory Cycle)
#    実存 →③記録→ M →②演算→ P →①命令→ 実存
# ============================================================

_record_seq = itertools.count(1)


@dataclass(frozen=True)
class Record:
    """Mへの格納単位。主体が一つの記述を取り込んだ『事象』を担う。

    Shinsu が対象についての記述を担い、Record がそれを主体が取り込んだ事象を担う。
    payload はその時点で得られた Shinsu の不変なスナップショットである。
    後から対象断面が判明しても、旧Recordのpayloadは書き換えず、新しい記録として追加する。

      observed_tau  主体がいつ観測したか。《◫》でありうる。
      recorded_tau  観測内容がいつMに記録されたか。常に在る。
      record_seq    M内の追記順序。τは認識の断面であって記録件数ではないので、
                    同じ認識断面に複数の記録が成立しうる。順序はこちらで持つ。
      source_ref    報告の発行元。None は《◫》——どこから来たか分からない。
      route_ref     到達経路。発行元と経路が違っても、根拠が違うとは限らない。
      evidence_ref  元の観測根拠。None は《◫》。経路の同一性と根拠の同一性は別物で、
                    (source_ref, route_ref) が違うことから独立性は導けない——
                    同じログを二つのAPIから取れば経路は2でも根拠は1である。
      t_event       機構が報告する事象時刻。発行側の名乗りであって、こちらの観測ではない。
      t_received    受領側で観測された物理時刻。主体が自分の時計を持たなければ《◫》。
                    この二つを一つにすると、機構側の事象時刻と受領時刻が混線する——
                    遅れて届いた報告で、事象がいま起きたことになってしまう。
                    どちらも τ へ変換する普遍的な関数は設けない(ゝの逆算禁止)。
    """
    record_id: str
    subject_ref: str
    recorded_tau: Tau
    record_seq: int
    payload: Shinsu
    source_ref: Optional[str] = None
    route_ref: Optional[str] = None
    evidence_ref: Optional[str] = None
    observed_tau: Optional[Tau] = None
    t_event: Optional[float] = None
    t_received: Optional[float] = None

    def __repr__(self):
        src = self.source_ref or "◫"
        obs = "◫" if self.observed_tau is None else f"τ{self.observed_tau.index}"
        return (f"[{self.record_id}#{self.record_seq}] {self.payload.brief()} "
                f"(観測{obs} 記録τ{self.recorded_tau.index} 由来{src})")

    # Shinsu 側の読みをそのまま通す近道は置かない。
    # payload を経由させることで、対象の記述と記録事象を取り違えないようにする。
    @property
    def name(self) -> str:
        return self.payload.name


@dataclass
class Memory:
    """M 記録固定場。③記録された去数 ○ が Record として蓄積する。
    記録しない去数は M に入らず環に乗らない(未来を動かさない)。"""
    records: list[Record] = field(default_factory=list)

    def kiroku(self, r: Record) -> Record:
        """③記録: Record を M へ取り込む。これが世界を環に取り込む入り口。
        追記のみ。既存の記録は書き換えない。"""
        if not isinstance(r, Record):
            raise IllegalFlow(
                "③記録できるのは Record のみ。Shinsu を直接入れると、"
                "対象の記述と、主体がそれを取り込んだ事象が、再び一つになる")
        if r.payload.phase is not Phase.KYOSU:
            raise IllegalFlow("③記録できるのは去数 ○ のみ(実存は世界が自発去数化してから)")
        self.records.append(r)
        return r

    def payloads(self, name: Optional[str] = None) -> list[Shinsu]:
        """記録されている対象の記述。記録事象そのものではない。"""
        return [r.payload for r in self.records if name is None or r.payload.name == name]

    # ---- 三つの計数を分ける ----
    # 同一根拠を3回記録した場合:
    #   記録事象数     3
    #   独立した観測根拠数  1
    #   残響作用の強度   作用方針による(￥で制限する)

    def kiroku_su(self, name: str) -> int:
        """記録事象の数。『何回書いたか』であって、『何件の根拠があるか』ではない。"""
        return sum(1 for r in self.records if r.payload.name == name)

    def kotai_su(self, name: str) -> int:
        """その名前で記録された個体の数。同名・同値でも別個体は別に数える。"""
        return len({r.payload.entity_id for r in self.records if r.payload.name == name})

    def keiro_su(self, name: str) -> int:
        """識別可能な出所・経路の組の数。独立した観測根拠の数ではない。

        同じログを二つのAPIから取れば 2 を返すが、根拠は 1 である。
        独立性を問うときは konkyo_su を使うこと。
        """
        return len({(r.source_ref, r.route_ref) for r in self.records
                    if r.payload.name == name and r.source_ref is not None})

    def by_entity(self, name: str) -> dict[str, list[Record]]:
        """その名前の記録を、対象個体ごとにまとめる。

        まとめる鍵は、発行側が名乗った個体識別である。名乗りが違えば別の束として残る
        ——同名(about が同じ)でも、無条件には統合しない。統合してよいかの判定は、
        主体が証拠をもって行う読みであって、この集計の仕事ではない。
        """
        out: dict[str, list[Record]] = {}
        for r in self.records:
            if r.payload.name == name:
                out.setdefault(r.payload.entity_id, []).append(r)
        return out

    def konkyo_su(self, name: str, yurai: Optional[dict] = None) -> tuple[int, bool]:
        """独立した観測根拠の数と、その独立性が確認できているか。

        報告の転載や中継を辿って、元の観測根拠まで到達してから数える。
        evidence_ref が異なるだけでは独立性の根拠にならない——由来関係が
        宣言されていなければ、第2要素は False(《◫》)であり、第1要素は下限である。

        yurai は由来関係 {evidence: 親evidence または None(根として宣言済み)}。
        ここに載っていない evidence は、独立かどうかが分からない。
        """
        yurai = yurai if yurai is not None else {}
        roots, unknown = set(), False
        for r in self.records:
            if r.payload.name != name:
                continue
            e = r.evidence_ref
            if e is None:
                unknown = True          # 元の観測根拠が分からない
                continue
            seen, cur = set(), e
            while True:
                if cur not in yurai:
                    unknown = True      # 由来関係が宣言されていない
                    break
                parent = yurai[cur]
                if parent is None:
                    roots.add(cur)      # 根として宣言されている
                    break
                if parent in seen:
                    raise IllegalFlow(f"由来関係が循環している: {e} → … → {parent}")
                seen.add(cur)
                cur = parent
        return len(roots), not unknown

    def zankyo(self, name: str, cap: Optional[float] = None,
               yurai: Optional[dict] = None) -> float:
        """↺ 残響: 同名の記録が M にどれだけ蓄積したか。
        ↺ = +Σηh(Layer1翻訳辞書)。履歴 h の足し算。

        数えるのは記録回数ではなく独立した観測根拠の数である——同じセンサーの
        報告を三回書いても、根拠が三件になったわけではない。
        cap は ￥(戸愚弟子)の飽和変調: ↺の強度に上限を掛ける。
        """
        n, _ = self.konkyo_su(name, yurai)
        w = float(n)
        return w if cap is None else min(w, float(cap))


@dataclass
class FocalField:
    """P 観測焦点場。②演算が作る、偏るが揺れる分布。
    観測は可能性を消さず偏らせるだけ。収束は①命令(行動)で起きる。"""
    dist: dict[str, float]
    konkyo_kakutei: bool = True   # 変調に使った根拠数が確定していたか

    def normalize(self) -> "FocalField":
        s = sum(self.dist.values()) or 1.0
        return FocalField({k: v / s for k, v in self.dist.items()}, self.konkyo_kakutei)

    def __repr__(self):
        items = ", ".join(f"●{k}[{v:.2f}]" for k, v in
                          sorted(self.dist.items(), key=lambda kv: -kv[1]))
        tail = "" if self.konkyo_kakutei else " 《◫根拠数未確定》"
        return f"『{items}』{tail}"


# ============================================================
# 2.5 外部からの報告 ── 受領作用契約
# ============================================================

# 環境判定として受け取れる値。これ以外は環境判定ではない。
KANKYO_R = frozenset({"通過", "拒否", "保留", "期限切れ", "重複", "判定不能", "機構エラー"})


class ReportKind(Enum):
    """報告種別。到達後の処理は、報告の内容ではなく種別で分岐する。

    内容から種別を推定してはいけない——『通過』という文字列が届いたことから、
    それが環境判定であることは導けない(報告の到達 ↛ 環境判定の通過)。

    種別そのものも発行側から与えられた情報であり、その正しさは無条件には
    保証されない。種別が言うとおりの成立条件を満たしているかは、受け取った側が
    適合検査で確かめる(文書B の作用契約適合検査を、読み側へ適用したもの)。
    """
    KANKYO = "環境判定"    # 七値との適合検査
    KOUDOU = "行動結果"    # 行動についての観測・解釈
    JOUTAI = "状態観測"    # 対象の状態についての認識
    KIROKU = "記録結果"    # 保存成立についての報告
    KEISOKU = "計測結果"   # L4の演算材料


@dataclass(frozen=True)
class ExternalReport:
    """外部から届いた一件の報告。

    report_kind=None は《◫報告種別》——種別が無いのではなく、分からない。
    既定の種別で埋めてはいけない。
    about は『何についての報告か』——対象の名前であって、値ではない。
    これを置かずに payload から記録の名前を作ると、値が同一性に混入する：
    値が変わるたびに別の対象として数えられ、名前で数えるψが断片化する。
    entity_ref は『どの個体についてか』——about とは別である。about="アーム位置" だけでは
    二台のアームを区別できない。名前・対象・痕跡・意味の四段を、ここでも分ける。

        about        何についての報告か
        entity_ref   対象個体の識別(発行側の主張)
        payload      観測された値
        evidence_ref 観測根拠
        report_id    記録事象

    entity_ref は発行側が名乗る識別であって、同一性の確定ではない——
    二件が同じ個体についてかどうかの判定は、常に主体が行う読み(Layer4)である。
    entity_tau は発行側が『自分のどの断面で』と言っている値。相手の系列に属する。
    """
    report_id: str
    issuer_ref: str
    recipient_ref: str
    request_ref: Optional[str]
    report_kind: Optional[ReportKind]
    payload: Any
    about: Optional[str] = None
    entity_ref: Optional[str] = None
    entity_tau: Optional[Tau] = None
    source_ref: Optional[str] = None
    route_ref: Optional[str] = None
    evidence_ref: Optional[str] = None
    t_issued: Optional[float] = None      # 発行側が名乗る事象時刻 → Record.t_event
    t_received: Optional[float] = None    # 受領側の時計の読み。無ければ《◫》

    def kind_label(self) -> str:
        return "《◫報告種別》" if self.report_kind is None else self.report_kind.value


class Ring:
    """記述論の環。M が蓄積するから『履歴を持つ計算』になる。
    普通のサイバネティクス(各サイクル独立)と違い、過去が未来を動かす。

    Ring.tau は主体の認識断面であって、記録件数ではない。
    記録のたびに必ず進める仕様にすると、認識の時間と保存処理の回数が混線する。
    """

    def __init__(self, subject_ref: str = "A", zankyo_cap: Optional[float] = None):
        self.subject_ref = subject_ref
        self.M = Memory()
        self.tau = 0
        self.zankyo_cap = zankyo_cap      # ￥ 戸愚弟子: ↺の飽和変調
        # ψ: 観測根拠の由来関係。evidence -> 親evidence、または None(根として宣言済み)。
        # ここに載っていない evidence は、独立かどうかが分からない(《◫》)。
        # 独立性は主体が宣言するものであって、報告から導けるものではない。
        self.yurai: dict[str, Optional[str]] = {}
        # 再起動で立った主体なら、旧主体への参照。発生系譜であって、効力の継承ではない。
        self.predecessor: Optional[str] = None
        # 跨主体の断面対応。{(自分の系列, 添字, 相手の系列): 相手の添字}。
        # 点対応であって、オフセットではない。宣言した点だけが照合できる。
        self._taiou: dict[tuple[str, int, str], int] = {}
        # 外在化された要求。I -> {"shinsu": ●委託, "env": r or None, "kekka": … }
        # env/kekka が None なのは《◫》——判定や結果が無いのではなく、届いていない。
        self.gaizai: dict[str, dict] = {}

    # ---- 断面 ----

    def section(self, index: Optional[int] = None) -> Tau:
        """この主体の系列の断面。他主体の同じ整数とは別の断面である。"""
        return Tau(f"subject:{self.subject_ref}", self.tau if index is None else index)

    def advance(self) -> Tau:
        """認識を一段進める。記録のたびには進めない。"""
        self.tau += 1
        return self.section()

    # ---- ③ 記録 ----

    def _rec(self, payload: Shinsu, *, source_ref: Optional[str] = None,
             route_ref: Optional[str] = None, evidence_ref: Optional[str] = None,
             observed_tau: Optional[Tau] = _UNSET,
             t_event: Optional[float] = None,
             t_received: Optional[float] = None) -> Record:
        """Record を組んで M へ入れる。記録断面は常に『いまの認識断面』。"""
        if observed_tau is _UNSET:
            observed_tau = self.section()
        r = Record(record_id=f"m{next(_record_seq)}",
                   subject_ref=self.subject_ref,
                   recorded_tau=self.section(),
                   record_seq=len(self.M.records),
                   payload=payload,
                   source_ref=source_ref, route_ref=route_ref,
                   evidence_ref=evidence_ref,
                   observed_tau=observed_tau,
                   t_event=t_event, t_received=t_received)
        return self.M.kiroku(r)

    def kiroku(self, jitsuzon: Shinsu, *, source_ref: Optional[str] = None,
               route_ref: Optional[str] = None, evidence_ref: Optional[str] = None,
               t_received: Optional[float] = None) -> Record:
        """③ 世界を残す(実存→M)。●→○ は世界の自発遷移なので外で起こす。

        対象の断面は対象自身が持つ(entity_tau)。観測・記録の断面はこちらが付ける。
        同じ Shinsu を複数回記録しても、対象断面は維持され、記録事象は record_id で
        区別される——記録のたびにτを進めはしない。
        """
        o = jitsuzon.zeiraku()   # 世界の自発去数化 ●→○(法則1)
        return self._rec(o, source_ref=source_ref, route_ref=route_ref,
                         evidence_ref=evidence_ref, t_received=t_received)

    def kiroku_unknown_tau(self, name: str, val: Any = None, *,
                           source_ref: Optional[str] = None,
                           route_ref: Optional[str] = None,
                           evidence_ref: Optional[str] = None,
                           t_received: Optional[float] = None) -> Record:
        """③ 対象の成立断面が分からないまま記録する。

        観測断面や記録断面で代用しない——代用すると、いつ起きたか知らないことを
        知っているように書くことになる。entity_tau は《◫》で入る。
        """
        o = Shinsu(name, Phase.KYOSU, val, entity_tau=None)
        return self._rec(o, source_ref=source_ref, route_ref=route_ref,
                         evidence_ref=evidence_ref, t_received=t_received)

    def juryo(self, report_name: str, t_received: float, val: Any = None, *,
              source_ref: Optional[str] = None, route_ref: Optional[str] = None,
              evidence_ref: Optional[str] = None) -> Record:
        """③ 外部から届いた報告を受領として記録する。t と τ の対応はここに残る。

        物理時刻 t に受け取った報告を、主体の断面 τ で解釈した——その対応を
        一件の記録として持つだけで、t をτへ変換する普遍的な関数は設けない。
        対応が分からなければ◫である(ゝ の翻訳と、逆算禁止の構造に収まる)。

            ○受領(report)
                t_received   = 外部時計の値
                observed_tau = Tau("subject:B", 5)

        報告が外部で生成された断面(entity_tau)は、こちらには分からないので《◫》。
        """
        o = Shinsu(f"受領({report_name})", Phase.KYOSU, val, entity_tau=None)
        return self._rec(o, source_ref=source_ref or f"external:{report_name}",
                         route_ref=route_ref, evidence_ref=evidence_ref,
                         t_received=t_received)

    # ---- ψ: 観測根拠の由来 ----

    def declare_root(self, evidence: str) -> None:
        """この観測根拠を、独立した根として宣言する。

        独立性は主体の宣言であって、報告から導けるものではない——どこまで由来を
        知っているかは、主体の外からは確かめられない。宣言のない根拠は《◫》のまま。
        """
        if self.yurai.get(evidence) is not None and evidence in self.yurai:
            raise IllegalFlow(
                f"{evidence} は既に {self.yurai[evidence]} の転載として宣言されている。"
                f"宣言は上書きしない")
        self.yurai[evidence] = None

    def declare_derivation(self, child: str, parent: str) -> None:
        """この観測根拠は、あの観測根拠の転載・中継であると宣言する。"""
        if child == parent:
            raise IllegalFlow(f"{child} を自分自身の転載にはできない")
        if child in self.yurai and self.yurai[child] != parent:
            raise IllegalFlow(
                f"{child} の由来は既に {self.yurai[child]} として宣言されている。宣言は上書きしない")
        cur, seen = parent, {child}
        while cur in self.yurai and self.yurai[cur] is not None:
            if cur in seen:
                raise IllegalFlow(f"由来関係が循環する: {child} → {parent} → … → {cur}")
            seen.add(cur)
            cur = self.yurai[cur]
        self.yurai[child] = parent

    def konkyo_su(self, name: str) -> tuple[int, bool]:
        """ψ: 独立した観測根拠の数。宣言された由来関係を辿って根まで数える。"""
        return self.M.konkyo_su(name, self.yurai)

    # ---- 跨主体の観測枠: 断面の点対応 ----

    def declare_taiou(self, other_subject: str, my_index: int, their_index: int,
                      anchor: str) -> "Record":
        """自分の断面と、他主体の断面の対応を、一点だけ宣言する。

        anchor は、その対応の根拠——両者が同じものを観測したと自分が読んだ出来事。
        これは主体の判断であって事実ではない。Aが宣言した対応と、Bが宣言した対応は
        食い違いうるし、どちらかが必ず誤っているとも限らない。

        一点の宣言は、その点についてしか言わない。他の点の対応は《◫》のままである。
        対応を一律なオフセットとして広げる操作は用意しない。
        """
        key = (f"subject:{self.subject_ref}", my_index, f"subject:{other_subject}")
        if key in self._taiou and self._taiou[key] != their_index:
            raise IllegalFlow(
                f"τ{my_index}@{self.subject_ref} ↔ τ{self._taiou[key]}@{other_subject} "
                f"は既に宣言されている。対応の宣言は上書きしない——"
                f"読み直したなら、それを新しい判断として記録すること")
        self._taiou[key] = their_index
        self.advance()
        o = Shinsu(f"対応({self.subject_ref}τ{my_index}↔{other_subject}τ{their_index})",
                   Phase.KYOSU,
                   val={"根拠": anchor, "相手": other_subject,
                        "自分の断面": my_index, "相手の断面": their_index},
                   entity_tau=self.section())
        return self._rec(o, source_ref=f"subject:{self.subject_ref}")

    def resolve_to_own(self, tau: Optional[Tau]) -> Optional[int]:
        """相手の断面を、自分の系列の添字へ寄せる。宣言が無ければ None(《◫》)。

        これは対応の合成ではなく、宣言された点そのものの引き直しである——
        『相手のτkは、自分のτnに対応する』と自分が宣言した、その n を返す。
        自分の系列の断面はそのまま通す。

        二つの報告が、どちらも自分の同じ断面に対応すると宣言されているなら、
        その二つは(自分の読みとして)同じ瞬間についての報告である。端点を共有する
        二つの宣言を使っているだけで、未宣言の点へ広げてはいない。
        """
        if tau is None:
            return None
        if tau.series_ref == f"subject:{self.subject_ref}":
            return tau.index
        for (sa, ia, sb), ib in self._taiou.items():
            if sa == f"subject:{self.subject_ref}" and sb == tau.series_ref and ib == tau.index:
                return ia
        return None

    def taiou_map(self) -> dict:
        """match_section へ渡す点対応。宣言した分だけが入る。"""
        return dict(self._taiou)

    # ---- 受領作用契約: ○受領 → ②種別の検討 → ②内容の解釈 → ③○解釈 ----

    def _tekigou(self, rep: ExternalReport) -> tuple[bool, dict]:
        """報告が、その種別の成立条件を満たしているかを検査する。

        発行側が名乗った種別を、受け取った側が確かめる。検査するのは
        『その種別として扱える形をしているか』だけで、内容の真偽ではない。
        """
        k = rep.report_kind
        d: dict = {"名乗った種別": rep.kind_label()}
        if k is None:
            d["理由"] = "《◫報告種別》——種別が分からない。既定の種別で埋めない"
            return False, d
        if rep.recipient_ref != self.subject_ref:
            d["理由"] = f"宛先が自分ではない(宛先={rep.recipient_ref}, 自分={self.subject_ref})"
            return False, d
        if k in (ReportKind.KANKYO, ReportKind.KOUDOU):
            if rep.request_ref is None:
                d["理由"] = f"{k.value}には対応する委託が要るが、request_ref が《◫》"
                return False, d
            if rep.request_ref not in self.gaizai:
                d["理由"] = (f"{rep.request_ref} は自分が持っている委託ではない"
                            f"(効力は継承されない)")
                return False, d
        if k is ReportKind.KANKYO and rep.payload not in KANKYO_R:
            d["理由"] = f"環境判定を名乗るが、内容 {rep.payload!r} は七値ではない"
            return False, d
        d["理由"] = "成立条件を満たす"
        return True, d

    def juryo_report(self, rep: ExternalReport) -> dict[str, Record]:
        """③ 外部報告を受け取る。すべての報告の入口は ○受領 である。

            ③ ○受領(report)
            ② 報告種別の検討
            ② 報告内容の解釈
            ③ ○解釈(report)
            ③ ○環境判定 / ○行動 / ○観測 …  ←成立条件を満たした場合にのみ

        環境判定や行動の記録は、それぞれの成立条件を満たした場合にのみ生成する。
        内容から種別を推定しない——『通過』が届いたことから、委託が admission を
        通過したことは導けない。
        """
        if not isinstance(rep, ExternalReport):
            raise IllegalFlow("受領できるのは ExternalReport のみ")
        out: dict[str, Record] = {}
        src = rep.source_ref or f"external:{rep.issuer_ref}"

        # ③ ○受領 ── 届いたことは事実。種別が分からなくても、ここは必ず立つ。
        self.advance()
        out["受領"] = self._rec(
            Shinsu(f"受領({rep.report_id})", Phase.KYOSU,
                   val={"報告種別": rep.kind_label(), "発行元": rep.issuer_ref,
                        "宛先": rep.recipient_ref, "要求": rep.request_ref,
                        "内容": rep.payload},
                   entity_tau=None),          # 外部がいつ発行したかは分からない
            source_ref=src, route_ref=rep.route_ref or "report",
            evidence_ref=rep.evidence_ref,
            t_event=rep.t_issued, t_received=rep.t_received)

        # ② 報告種別の検討 → ③ 検査の記録。検査は主体が行うので由来は subject。
        tekigou, detail = self._tekigou(rep)
        out["適合検査"] = self._rec(
            Shinsu(f"適合検査({rep.report_id})", Phase.KYOSU,
                   val={"適合": tekigou, **detail}, entity_tau=self.section()),
            source_ref=f"subject:{self.subject_ref}")

        # ② 報告内容の解釈 → ③ ○解釈。解釈は常に残す。
        out["解釈"] = self._rec(
            Shinsu(f"解釈({rep.report_id})", Phase.KYOSU,
                   val={"読み": rep.payload, "適合": tekigou},
                   entity_tau=self.section()),
            source_ref=f"subject:{self.subject_ref}")

        if not tekigou:
            return out                      # ここで止める。何も生成しない

        k = rep.report_kind
        if k is ReportKind.KANKYO:
            out["環境判定"] = self.kankyo_hantei(rep.request_ref, rep.payload,
                                                t_event=rep.t_issued,
                                                t_received=rep.t_received)
        elif k is ReportKind.KOUDOU:
            out["行動"] = self.kiroku_kekka(rep.request_ref, str(rep.payload),
                                           t_event=rep.t_issued,
                                           t_received=rep.t_received)
        elif k is ReportKind.JOUTAI:
            # 対象の状態についての認識。委託と結びつけない——観測であって結果ではない。
            self.advance()
            out["観測"] = self._rec(
                Shinsu(f"観測({rep.about or '《◫対象》'})", Phase.KYOSU, val=rep.payload,
                       entity_tau=rep.entity_tau,    # 相手の系列。既定は《◫》
                       # 発行側が名乗った個体。名乗らなければ、この一件限りの個体として立つ
                       # ——勝手に既存の個体へまとめない。
                       entity_id=(f"claimed:{rep.entity_ref}" if rep.entity_ref else "")),
                source_ref=src, route_ref=rep.route_ref or "report",
                evidence_ref=rep.evidence_ref,
                t_event=rep.t_issued, t_received=rep.t_received)
        elif k is ReportKind.KIROKU:
            self.advance()
            out["記録結果"] = self._rec(
                Shinsu(f"記録結果({rep.report_id})", Phase.KYOSU, val=rep.payload,
                       entity_tau=None),
                source_ref=src, evidence_ref=rep.evidence_ref)
        elif k is ReportKind.KEISOKU:
            self.advance()
            out["計測"] = self._rec(
                Shinsu(f"計測({rep.about or rep.report_id})", Phase.KYOSU, val=rep.payload,
                       entity_tau=rep.entity_tau,
                       entity_id=(f"claimed:{rep.entity_ref}" if rep.entity_ref else "")),
                source_ref=src, evidence_ref=rep.evidence_ref)
        return out

    def t_tau_taiou(self) -> list[tuple[float, Optional[Tau]]]:
        """記録に残っている t と τ の対応。普遍的な変換ではなく、観測された対応の列。
        同じ t が別のτに対応することも、対応が無い記録もある。"""
        return [(r.t_received, r.observed_tau)
                for r in self.M.records if r.t_received is not None]

    def t_event_tau(self) -> list[tuple[float, Optional[Tau]]]:
        """機構が名乗った事象時刻と、こちらの観測断面の対応。

        t_received との差が、遅延である——が、その差を遅延と読むこと自体が
        『機構の時計とこちらの時計が合っている』という前提に依存する。
        """
        return [(r.t_event, r.observed_tau)
                for r in self.M.records if r.t_event is not None]

    def revise_entity_tau(self, old: Record, entity_tau: Tau,
                          note: str = "") -> Record:
        """後から対象断面が判明した場合。旧Recordは書き換えず、新しい記録を追加する。

        payload は frozen なので、そもそも書き換えられない。新しい payload は
        同じ entity_id を持つ——同一対象についての、別の断面の記述である。
        """
        if not isinstance(old, Record):
            raise IllegalFlow("対象断面の判明は、既存の Record に対してのみ")
        new_payload = replace(old.payload, entity_tau=entity_tau)
        self.advance()
        return self._rec(new_payload, source_ref=old.source_ref,
                         route_ref=old.route_ref)

    # ---- ② 演算 ----

    def enzan(self, candidates: list[str], bias_from: Optional[str] = None) -> FocalField:
        """M の残響で焦点場の分布を作る(M→P)。

        変調に使うのは独立した観測根拠の数であって、記録回数ではない。
        由来不明の報告が混ざっていると根拠数が確定しないので、その旨を場に持たせる。
        """
        base = {c: 1.0 for c in candidates}
        kakutei = True
        if bias_from:
            n, kakutei = self.M.konkyo_su(bias_from, self.yurai)
            w = 1.0 + self.M.zankyo(bias_from, cap=self.zankyo_cap, yurai=self.yurai)
            if bias_from in base:
                base[bias_from] = w
        return FocalField(base, kakutei).normalize()

    # ------------------------------------------------------------------
    # ① ── 旧実装は P から直接 ●choice を返していた。これは Root(①) の
    #      ①op ↛ 成立 に反する(文書B §4)。記述論 v0.1 の環が P ──①命令──→ 実存
    #      と直接描いていた名残で、文書B が後から Layer2 を挟んだ。
    # ------------------------------------------------------------------

    def meirei(self, P: FocalField) -> Shinsu:
        """旧① 命令。P から実存を直接作っていた。もう通さない。"""
        raise IllegalFlow(
            "①命令が実存を直接生成する流れは無い(Root(①): ①op ↛ 成立)。"
            "handan(②判断) → itaku(①外在要求) → kankyo_hantei / kiroku_kekka(③記録) "
            "の三段を使うこと")

    def handan(self, P: FocalField, policy=None) -> Record:
        """② 焦点場から行動候補を一つ選び、○判断(a∣◫,τ) として記録する。

        返すのは ○判断 の Record であって ●a ではない。選択は外在要求の成立ではない。
        判断は主体の内部事象なので、その対象断面は主体の系列に属する。
        policy は選択方式。max(P.dist) は既定の選択方式であって体系の規則ではない。
        """
        if not P.dist:
            raise IllegalFlow("②判断: 焦点場が空である(候補が無い)")
        policy = policy or (lambda d: max(d, key=d.get))
        a = policy(P.dist)
        if a not in P.dist:
            raise IllegalFlow(f"②判断: 選択 {a!r} が焦点場の候補に無い")
        self.advance()
        h = Shinsu(f"判断({a})", Phase.KYOSU, val=a, entity_tau=self.section())
        return self._rec(h, source_ref=f"subject:{self.subject_ref}")

    def itaku(self, h: Record) -> Shinsu:
        """① ○判断 を外在要求として出す。●委託(I) という通信実存が立つ。

        立つのは『要求が外に出た』という実存であって、行動の結果ではない。
        同時に《◫env_outcome(I)》が開く——判定済み/処理中/未着/消失 が区別できない
        以上、ここを None 以外で埋めてはいけない。
        外在化(●委託)と記録(○指示)を分ける: 返すのは●、Mへ入るのは○である。
        """
        payload = h.payload if isinstance(h, Record) else h
        if payload.phase is not Phase.KYOSU or not payload.name.startswith("判断("):
            raise IllegalFlow(
                f"①外在要求の起点は ○判断 のみ({payload!r} が渡された)。"
                "焦点場や実存から直接は出せない")
        a = payload.val
        self.advance()
        # 委託の識別子は主体で修飾する。後継主体は gaizai が空から始まるので、
        # 主体名が無いと旧主体の I1 と同じ名前になり、継承した記録の中で
        # どちらの委託への指示だったかが読めなくなる。
        I = f"{self.subject_ref}/I{len(self.gaizai) + 1}:{a}"
        itaku = Shinsu(f"委託({I})", Phase.YUSU, val=a, entity_tau=self.section())
        self.gaizai[I] = {"shinsu": itaku, "env": None, "kekka": None}
        # ○指示 を記録する。指示という事象は終わっている。結果は終わっていない。
        # 委託と指示は同じ認識断面に乗るが、record_id で区別される。
        self._rec(Shinsu(f"指示({I})", Phase.KYOSU, val=a, entity_tau=self.section()),
                  source_ref=f"subject:{self.subject_ref}")
        return itaku

    def _I(self, ref) -> str:
        """●委託 でも I 文字列でも受ける。"""
        if isinstance(ref, Shinsu):
            name = ref.name
            if name.startswith("委託(") and name.endswith(")"):
                return name[3:-1]
            raise IllegalFlow(f"{ref!r} は委託ではない")
        return ref

    def outcome(self, ref):
        """《◫env_outcome(I)》の中身。None は《◫》——無いのではなく、届いていない。"""
        return self.gaizai[self._I(ref)]["env"]

    def koudou_kekka(self, ref):
        """行動結果。None は《◫》。環境判定が通っても、ここは埋まらない。"""
        return self.gaizai[self._I(ref)]["kekka"]

    def kankyo_hantei(self, ref, r: str, *, t_event: Optional[float] = None,
                      t_received: Optional[float] = None,
                      entity_tau: Optional[Tau] = None) -> Record:
        """③ 外部機構の判定 r を ○環境判定(I,r) として記録する。

        r が『通過』でも行動の成功ではない。環境が通したことと、行動が成ったことは
        別の事象であり、別の記録として残る(五履歴の非圧縮)。
        外部機構は主体ではないので関係子は掛けない——@ で入り ③ で帰るだけ。

        判定が外部で成立した断面は、こちらには分からない。既定で《◫》である——
        主体の Ring.tau で代用してはいけない。外部時計の読みがあれば t_received
        に入る。t をτへ変換する普遍的な関数は設けない(対応が分からなければ◫)。
        """
        if r not in KANKYO_R:
            raise IllegalFlow(f"○環境判定: r={r!r} は定義された値ではない {sorted(KANKYO_R)}")
        I = self._I(ref)
        g = self.gaizai[I]
        if g["env"] is not None:
            raise IllegalFlow(f"○環境判定({I}) は既にある。記録は上書きしない")
        self.advance()
        o = Shinsu(f"環境判定({I},{r})", Phase.KYOSU, val=r, entity_tau=entity_tau)
        g["env"] = r
        return self._rec(o, source_ref=f"external:{I}", route_ref="admission",
                         t_event=t_event, t_received=t_received)

    def kiroku_kekka(self, ref, result: str, note: str = "", *,
                     t_event: Optional[float] = None,
                     t_received: Optional[float] = None,
                     entity_tau: Optional[Tau] = None) -> Record:
        """③ 観測された行動結果を ○行動(I,result) として記録する。

        M への追記である。過去の ○判断 も ○環境判定 も書き換えない——結果が届いた
        からといって、当時その判断が誤りだったことにはならない。
        環境判定が未着でも記録できる(『判定なしで実行』は許された a の一つである)。
        行動が外部で成立した断面も、既定で《◫》である。
        """
        I = self._I(ref)
        g = self.gaizai[I]
        if g["kekka"] is not None:
            raise IllegalFlow(f"○行動({I}) は既にある。記録は上書きしない")
        self.advance()
        o = Shinsu(f"行動({I},{result})", Phase.KYOSU, val=result, entity_tau=entity_tau)
        g["kekka"] = result
        rec = self._rec(o, source_ref=f"external:{I}",
                        t_event=t_event, t_received=t_received)
        if note:
            # 解釈は主体の内部事象。行動と同じ認識断面に乗るが、別の記録である。
            self._rec(Shinsu(f"解釈({I})", Phase.KYOSU, val=note,
                             entity_tau=self.section()),
                      source_ref=f"subject:{self.subject_ref}")
        return rec

    # ---- 再起動: M_prev ↺⇒ ●'_{n+1} ----

    def successor(self, new_subject_ref: str) -> "Ring":
        """旧主体の記録から、後継主体を立てる。

        「Eという軸」§6: AIの tc はセッションごとに断たれ、次のセッションは
        M_prev ↺⇒ ●'_{n+1} として立ち上がる。後継主体は旧主体ではない——
        残響から立った別個体であり、自分の系列をτ0から始める。

        継承されるもの   記録(旧主体のものとして)、旧主体への参照(predecessor)
        継承されないもの 効力(gaizai)、独立性の宣言(yurai)、認識断面(tau)

        不連続をまたいで継承されるのは記録だけで、効力は継承されない——
        これは ○→● の禁止の、ひとつの一般形である。
        """
        if new_subject_ref == self.subject_ref:
            raise IllegalFlow(
                f"後継主体に同じ名前 {new_subject_ref!r} は使えない(非可逆則)。"
                f"再起動で立つのは別個体であり、旧主体そのものではない")
        succ = Ring(new_subject_ref, self.zankyo_cap)
        succ.predecessor = self.subject_ref
        # 効力を明示的に空にする。
        # これまでは to_dict が gaizai/yurai を書き出さないという『欠落』で
        # 非継承が成り立っていた——複製する元が無いだけで、保証ではなかった。
        # 将来 to_dict がそれらを書き出すようになっても、ここで止まる。
        succ.gaizai = {}
        succ.yurai = {}
        succ._taiou = {}
        # 記録はそのまま引き継ぐ。subject_ref も recorded_tau の系列も書き換えない——
        # 書き換えると、旧主体が記録したことを後継主体が記録したことにしてしまう。
        succ.M.records.extend(self.M.records)
        # 継承したこと自体を、後継主体の記録として残す。
        # 旧主体がいつ止まったかは分からないので、対象断面は《◫》。
        # 再起動機構は主体ではなく、その動作は仕様の保証範囲外なので external から入る。
        succ._rec(Shinsu(f"継承({self.subject_ref})", Phase.KYOSU,
                         val={"件数": len(self.M.records)}, entity_tau=None),
                  source_ref=f"external:restart:{self.subject_ref}",
                  route_ref="restart")
        return succ

    # ---- 保存・再読込 ----

    def to_dict(self) -> dict:
        """保存するのは記録だけ。効力は保存しない。

        yurai(ψの独立性宣言)と gaizai(外在要求)を意図的に書き出さない。
        不連続をまたいで継承されるのは記録だけで、効力は継承されない——
        後継主体は旧主体の記録を読めるが、旧主体が『これは独立した根拠だ』と
        宣言したことや、旧主体が出した委託の効力までは引き継がない。
        読み直した側は、根拠数が《◫》に戻るところから始める。
        """
        def tau(t): return None if t is None else {"series_ref": t.series_ref, "index": t.index}
        return {"format": "ring/2", "subject_ref": self.subject_ref, "tau": self.tau,
                "zankyo_cap": self.zankyo_cap,
                "records": [{"record_id": r.record_id, "subject_ref": r.subject_ref,
                             "recorded_tau": tau(r.recorded_tau), "record_seq": r.record_seq,
                             "source_ref": r.source_ref, "route_ref": r.route_ref,
                             "evidence_ref": r.evidence_ref,
                             "observed_tau": tau(r.observed_tau),
                             "t_event": r.t_event, "t_received": r.t_received,
                             "payload": {"name": r.payload.name, "phase": r.payload.phase.value,
                                         "val": r.payload.val,
                                         "entity_tau": tau(r.payload.entity_tau),
                                         "entity_id": r.payload.entity_id,
                                         "origin": r.payload.origin}}
                            for r in self.M.records]}

    @classmethod
    def from_dict(cls, d: dict) -> "Ring":
        if d.get("format") != "ring/2":
            raise IllegalFlow(f"未知のセーブ形式: {d.get('format')}")
        def tau(x): return None if x is None else Tau(x["series_ref"], x["index"])
        r = cls(d["subject_ref"], d.get("zankyo_cap"))
        r.tau = d["tau"]
        for x in d["records"]:
            p = x["payload"]
            payload = Shinsu(p["name"], Phase(p["phase"]), p["val"],
                             entity_tau=tau(p["entity_tau"]),
                             entity_id=p["entity_id"], origin=p["origin"])
            r.M.records.append(Record(
                record_id=x["record_id"], subject_ref=x["subject_ref"],
                recorded_tau=tau(x["recorded_tau"]), record_seq=x["record_seq"],
                payload=payload, source_ref=x["source_ref"], route_ref=x["route_ref"],
                evidence_ref=x.get("evidence_ref"),
                observed_tau=tau(x["observed_tau"]),
                t_event=x.get("t_event"), t_received=x["t_received"]))
        return r
# ============================================================
# 3. 実証デモ ── 破壊的代入 vs 関数型 = 法則6
# ============================================================

def hakaiteki_dainyu(x: int, n: int) -> int:
    """ノイマン型: x = x + 1 を n 回。③記録を省く。
    古い値は上書きされ消滅(法則6違反・履歴なし)。"""
    for _ in range(n):
        x = x + 1          # 古い x はどこにも残らない＝○にならず消える
    return x


def kansuugata(x0: int, n: int) -> tuple[int, list[Record]]:
    """関数型/イミュータブル: ③記録を保つ。
    各ステップの古い断面を ○ として M に残す(法則6準拠・履歴完全保持)。

    同一対象の時間展開なので、○ は entity_id と系列を引き継いで進む。
    記録のたびに主体の認識断面を進めてはいない——record_seq が順序を持つ。
    """
    r = Ring("x-demo")
    cur = Shinsu("x", Phase.YUSU, x0)
    for _ in range(n):
        r.kiroku(cur, source_ref="x-demo:自分の計算",
                 evidence_ref=f"x@τ{cur.entity_tau.index}")   # 内部で ●→○ して記録
        cur = cur.joushou(1)                            # ●x|τt ⤊(+1)→ ●x|τt+1
    return cur.val, r.M.records


def hr(t):
    print("\n" + "═" * 60 + f"\n {t}\n" + "═" * 60)


if __name__ == "__main__":
    hr("1. 真数体系コア ── 五律の実証")
    milk = Shinsu("milk", Phase.YUSU, val=1.0)
    print(f"実存: {milk}")
    o_milk = milk.zeiraku()
    print(f"↻ 零落(●→○): {o_milk} ← 消滅でなく去数。val(履歴)は残る(法則6)")
    print(f"   同一対象なので entity_id と系列は同じ: {milk.entity_id}")

    print("\n○→● 復活を試みる(存在しないはず):")
    try:
        fukkatsu_check(o_milk)
    except IllegalFlow as e:
        print(f"  IllegalFlow: {e}")

    regen = saiseisei(o_milk, val=0.0)
    print(f"\n再生成 ○↺⇒◫✧→●': {regen} ← 元のmilkではなく milk'(別物・不可逆)")
    print(f"   新しい系列をτ0から始める(旧個体のτ{o_milk.entity_tau.index}+1 を継がない)")
    print(f"   旧個体との関係は発生系譜 origin={regen.origin}")

    print("\n○x↻ を試みる(↻は有数専用・存在しない流れ):")
    try:
        o_milk.zeiraku()
    except IllegalFlow as e:
        print(f"  IllegalFlow: {e}")

    print("\n系列をまたいだ断面の比較を試みる:")
    try:
        _ = Tau("entity:machine_01", 3) < Tau("subject:A", 3)
    except IllegalFlow as e:
        print(f"  IllegalFlow: {e}")

    hr("2. 記録回数 ≠ 独立した観測根拠の数")
    print("同じ『上昇』を三回記録する。由来の違いで、焦点場の傾きが変わる。\n")

    r_same = Ring("A")
    src = Shinsu("上昇", Phase.YUSU)
    for _ in range(3):
        r_same.kiroku(src, source_ref="sensorA", evidence_ref="sA")   # 同じセンサーの報告を三回
    r_same.declare_root("sA")
    n, kakutei = r_same.konkyo_su("上昇")
    print(f"  同一根拠を三回: 記録事象数={r_same.M.kiroku_su('上昇')} "
          f"独立根拠数={n}(確定={kakutei}) 残響={r_same.M.zankyo('上昇', yurai=r_same.yurai)}")
    print(f"    {r_same.enzan(['上昇','下降','待機'], bias_from='上昇')}")

    r_indep = Ring("A")
    for sref in ("sensorA", "sensorB", "sensorC"):
        r_indep.kiroku(Shinsu("上昇", Phase.YUSU), source_ref=sref, evidence_ref=sref)
        r_indep.declare_root(sref)
    n, kakutei = r_indep.konkyo_su("上昇")
    print(f"\n  独立に三件  : 記録事象数={r_indep.M.kiroku_su('上昇')} "
          f"独立根拠数={n}(確定={kakutei}) 残響={r_indep.M.zankyo('上昇', yurai=r_indep.yurai)}")
    print(f"    {r_indep.enzan(['上昇','下降','待機'], bias_from='上昇')}")

    r_unk = Ring("A")
    r_unk.kiroku(Shinsu("上昇", Phase.YUSU), source_ref="sensorA", evidence_ref="sA")
    r_unk.declare_root("sA")
    r_unk.kiroku(Shinsu("上昇", Phase.YUSU), source_ref="sensorB")   # 元の観測根拠が不明
    n, kakutei = r_unk.konkyo_su("上昇")
    print(f"\n  由来不明が混ざる: 独立根拠数={n}(確定={kakutei}) ←下限であって総数ではない")
    print(f"    {r_unk.enzan(['上昇','下降','待機'], bias_from='上昇')}")

    r_relay = Ring("A")
    for sref, ev in (("api1", "sA"), ("api2", "sB")):
        r_relay.kiroku(Shinsu("上昇", Phase.YUSU), source_ref=sref,
                       route_ref=sref, evidence_ref=ev)
    r_relay.declare_derivation("sA", "upstream")   # 二つのAPIは同じ上流の転載
    r_relay.declare_derivation("sB", "upstream")
    r_relay.declare_root("upstream")
    n, kakutei = r_relay.konkyo_su("上昇")
    print(f"\n  転載が二経路: 経路数={r_relay.M.keiro_su('上昇')} "
          f"独立根拠数={n}(確定={kakutei}) ←経路は2でも根拠は1")
    print(f"    {r_relay.enzan(['上昇','下降','待機'], bias_from='上昇')}")

    r_cap = Ring("A", zankyo_cap=2.0)
    for sref in ("sensorA", "sensorB", "sensorC"):
        r_cap.kiroku(Shinsu("上昇", Phase.YUSU), source_ref=sref, evidence_ref=sref)
        r_cap.declare_root(sref)
    print(f"\n  ￥で飽和(cap=2.0): 独立根拠数=3 残響={r_cap.M.zankyo('上昇', cap=2.0, yurai=r_cap.yurai)} "
          f"←↺の強度に上限が掛かる")

    hr("3. 記述論の環 ── ②判断 / ①外在要求 / ③記録")
    ring = Ring("A")
    for sref in ("sensorA", "sensorB", "sensorC"):
        ring.kiroku(Shinsu("上昇", Phase.YUSU), source_ref=sref, evidence_ref=sref)
        ring.declare_root(sref)
    P1 = ring.enzan(["上昇", "下降", "待機"], bias_from="上昇")
    print(f"② 焦点場: {P1}")

    print("\n旧① 命令で直接収束させてみる(もう存在しない流れ):")
    try:
        ring.meirei(P1)
    except IllegalFlow as e:
        print(f"  IllegalFlow: {e}")

    h = ring.handan(P1)
    print(f"\n② 判断: {h}\n     選んだ。だが●ではない(選択は成立ではない)")

    I = ring.itaku(h)
    print(f"① 外在要求: {I}\n     出した。結果は《◫{ring.outcome(I)}》のまま")

    e = ring.kankyo_hantei(I, "通過", t_received=1765700000.0)
    print(f"③ 環境判定: {e}\n     通った。だが行動結果は《◫{ring.koudou_kekka(I)}》のまま")
    print(f"     対象断面は《◫》——外部がいつ判定したかは、こちらには分からない。"
          f"外部時計の読みは t_received={e.t_received} に別に入る")

    k = ring.kiroku_kekka(I, "到達", note="指定階で扉が開いた")
    print(f"③ 行動結果: {k}\n     ここで初めて行動が記録される")

    print(f"\nM の中身({len(ring.M.records)}件・すべて追記、一つも書き換えなし):")
    for rec in ring.M.records:
        print(f"  {rec}")
    print("\n  委託と指示、行動と解釈は同じ認識断面に乗るが、record_id で区別される"
          "\n  ——τは認識の断面であって、記録件数ではない。")

    hr("4. 後から対象断面が判明する")
    r2 = Ring("検査員")
    rec0 = r2.kiroku_unknown_tau("機械停止", source_ref="現場の目視")
    print(f"  いつ止まったか分からないまま記録: {rec0}")
    rec1 = r2.revise_entity_tau(rec0, Tau(f"entity:{rec0.payload.entity_id}", 10))
    print(f"  ログから断面が判明:            {rec1}")
    print(f"  旧Recordは書き換わっていない:   {r2.M.records[0]}")
    print(f"  同一対象である(entity_id一致): "
          f"{rec0.payload.entity_id == rec1.payload.entity_id}")

    hr("5. 実証デモ ── 破壊的代入 vs 関数型(法則6)")
    n = 5
    print("破壊的代入(ノイマン型・③記録を省く):")
    r1 = hakaiteki_dainyu(0, n)
    print(f"  x = {r1}  履歴: なし(古い値は全て上書きで消滅＝法則6違反)")

    print("\n関数型(③記録を保つ):")
    r2v, log = kansuugata(0, n)
    print(f"  x = {r2v}  履歴:")
    for rec in log:
        print(f"    {rec}")
    print(f"  ○ が {len(log)} 個 M に残った(消えた値が全て去数として保持＝法則6準拠)")
    print(f"  対象断面τは同じ系列を進み、記録順序は record_seq が持つ")

    print("\n→ 同じ x=x+1 を n 回。結果の値は同じ。")
    print("  違いは『環の③記録区間を保つか省くか』。それが履歴の有無を分ける。")
    print("  法則6という一本の刃が、計算パラダイムを二分する。")
