"""接続層 (Bridge) ── tm_state と ring_engine を、統合せずに接続する。

二つのエンジンは設計思想が違う。

    tm_state     存在位相・状態保持・系譜・境界・保存データ。時間は物理時刻 t。
    ring_engine  ②演算・①委託・③記録・主体の認識断面 τ。

どちらかの内部に相手を組み込むと、tm_state に主体の認識断面を持たせるか、
ring_engine に物理時刻による状態管理を再実装するかになる。そうせずに、
独立性を保ったまま、この層を通して相互作用させる。

接続層は第三の記録主体ではない。中立な帳簿も、独自の意味判定も持たない。

    行うこと                行わないこと
    ──────────────────────  ──────────────────────────────
    外部報告の受け渡し      報告内容の真偽判定
    名前・識別子の対応保持  実体の同一性の無条件確定
    t とτの対応保持        t からτへの普遍的変換
    取得範囲の明示          未取得部分の補完
    データ形式の翻訳        主体の用途や意味の決定

接続層が失敗した場合も、それ自体が外部機構の失敗として扱われる——
接続層は主体ではないので、その失敗は『主体の拒否』ではなく『機構エラー』である。
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable, Optional
import time
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tm_state"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sousetsu"))

import tm_state as TS            # noqa: E402
import ring_engine as RE         # noqa: E402


class BridgeFailure(Exception):
    """接続層の失敗。主体の判断ではなく、外部機構の失敗として扱う。
    捕まえた側は r='機構エラー' として記録する——『無かった』にしてはいけない。"""
    pass


@dataclass(frozen=True)
class Scope:
    """取得範囲の明示。何を取りに行って、何を取らなかったか。

    未取得部分は補完しない。外側は《◫》であって、空ではない。
    """
    asked: str                      # 何を要求したか(述語の説明)
    taken: tuple[str, ...]          # 実際に取れた名前
    outside: str = "《◫範囲外》"    # 範囲の外は◫。無いのではなく、見ていない
    t_taken: float = field(default_factory=time.time)

    def __repr__(self):
        return f"範囲[{self.asked}] 取得{len(self.taken)}件 外側{self.outside}"


@dataclass(frozen=True)
class Fetched:
    """接続層が渡す一件。翻訳はするが、意味は付けない。

    phase/value は tm_state の持ち物をそのまま渡す。
    entity_tau を付けないのは、tm_state が対象の断面を持っていないからである——
    物理時刻 t を断面τとして渡すと、t とτを代用したことになる。
    """
    name: str
    phase: Optional[str]            # "●" "○" "◫" "⊘"、または None(未取得)
    value: Any
    t_last: Optional[float]         # 最後の履歴の物理時刻。τではない
    present: bool                   # tm_state がその名前を持っていたか
    lineage: tuple[str, ...] = ()
    lineage_complete: Optional[bool] = None

    def __repr__(self):
        if not self.present:
            return f"《◫未取得:{self.name}》"
        return f"{self.phase}{self.name}" + ("" if self.value is None else f"={self.value}")


class Bridge:
    """一つの主体のための接続層。中立ではない——誰のための接続かを持つ。

    『中立な記録係は存在しない』(会話流仕様)。接続層も例外ではないので、
    どの主体のために何を取りに行ったかを、その主体の記録として残させる。
    """

    def __init__(self, store: "TS.Store", for_subject: str):
        self.store = store
        self.for_subject = for_subject
        # 名前・識別子の対応。保持するだけで、同一性を確定はしない——
        # 同一性の判定は、どんなに細かくても、常に主体が行う読み(Layer4)である。
        self.keiryu: dict[str, str] = {}
        # 取得範囲の記録。接続層の帳簿ではなく、主体へ渡すための明細。
        self.scopes: list[Scope] = []

    # ---- 名前・識別子の対応 ----

    def anchor(self, tm_name: str, ring_name: str) -> None:
        """係留: tm_state 側の名前と、ring 側で呼ぶ名前を対応づける。

        対応を保持するだけで、両者が同じ実体であることを確定はしない。
        確定するのは主体であり、独立に反証可能な証拠(ハッシュ・署名)を要する。
        """
        if tm_name in self.keiryu and self.keiryu[tm_name] != ring_name:
            raise BridgeFailure(
                f"{tm_name} は既に {self.keiryu[tm_name]} へ係留されている。"
                f"対応を黙って付け替えない(付け替えるなら、主体がそう判断した記録を残すこと)")
        self.keiryu[tm_name] = ring_name

    def resolve(self, tm_name: str) -> Optional[str]:
        """係留先。無ければ None——対応が分からないのであって、無関係ではない。"""
        return self.keiryu.get(tm_name)

    # ---- 読み出し ----

    def _peek(self, name: str) -> Optional["TS.Entity"]:
        """tm_state を、実体を立てずに覗く。

        Store.get は _get_or_create なので、持っていない名前を読むと◫で実体を
        立ててしまう。接続層が対象を捏造しないために、存在確認を先に行う。
        """
        return self.store._entities.get(name)

    def fetch(self, name: str) -> Fetched:
        """一件を取る。持っていなければ《◫未取得》——『無い』とは言わない。"""
        e = self._peek(name)
        if e is None:
            return Fetched(name, None, None, None, present=False)
        return Fetched(name, e.phase.value, e.value,
                       e.history[-1].t if e.history else None,
                       present=True,
                       lineage=tuple(sorted(e.lineage)),
                       lineage_complete=e.lineage_complete)

    def fetch_where(self, asked: str, pred: Callable[[str, "TS.Entity"], bool]) -> tuple[list[Fetched], Scope]:
        """述語に合う分を取り、取得範囲を添えて返す。

        範囲の外は補完しない。返り値の Scope が『どこまで見たか』を持つ——
        主体はこれを読んで、外側を《◫》として扱う。
        """
        taken = [n for n, e in self.store._entities.items() if pred(n, e)]
        sc = Scope(asked=asked, taken=tuple(sorted(taken)))
        self.scopes.append(sc)
        return [self.fetch(n) for n in sorted(taken)], sc

    # ---- 主体の環への受け渡し ----

    def hand_to(self, ring: "RE.Ring", f: Fetched, *,
                evidence_ref: Optional[str] = None,
                route_ref: str = "bridge") -> "RE.Record":
        """取った一件を、主体の③記録として渡す。

        対象の断面は《◫》で渡す。tm_state は対象の成立断面を持っていないので、
        物理時刻や主体のτで代用すれば、知らないことを知っているように書くことになる。
        物理時刻は t_received として別に入る——t をτへ変換はしない。
        """
        if not f.present:
            raise BridgeFailure(
                f"《◫未取得:{f.name}》は③記録できない。"
                f"取れなかったことを『○{f.name}』として記録すると、"
                f"届かない⇒無い という捏造になる")
        return ring.kiroku_unknown_tau(
            f.name, f.value,
            source_ref=f"bridge:{self.for_subject}",
            route_ref=route_ref,
            evidence_ref=evidence_ref or f"tmstate:{f.name}",
            t_received=f.t_last)

    def hand_report(self, ring: "RE.Ring", report_name: str, payload: Any, *,
                    t_received: Optional[float] = None,
                    evidence_ref: Optional[str] = None) -> "RE.Record":
        """外部報告を主体へ渡す。内容の真偽は判定しない。

        真偽を判定すると、接続層が第三の記録主体になる。渡すだけにする。
        """
        return ring.juryo(report_name, t_received if t_received is not None else time.time(),
                          payload, source_ref=f"bridge:{self.for_subject}",
                          route_ref="bridge", evidence_ref=evidence_ref)

    def hand_failure(self, ring: "RE.Ring", itaku_ref, reason: str) -> "RE.Record":
        """接続層の失敗を、外部機構の失敗として主体へ渡す。

        接続層は主体ではないので、この失敗は『主体の拒否』ではない。
        ○環境拒否 ≠ ○主体拒否 の区別を、ここで潰さない。
        """
        return ring.kankyo_hantei(itaku_ref, "機構エラー")

    def hand_claim_to_store(self, name: str, source: str,
                            claimed_phase: "TS.Phase", confidence: float) -> "TS.Entity":
        """外部からの申し立てを tm_state へ渡す。真偽は判定しない。

        tm_state 側は report/resolve(≟)で、食い違う申し立てを拮抗のまま保持する。
        接続層は『誰がどう言ったか』を渡すだけで、どちらが正しいかを決めない——
        決めるなら、それは接続層が第三の記録主体になったということである。
        """
        return self.store.report(name, source, claimed_phase, confidence)

    def read_claims(self, name: str) -> dict:
        """その対象について積まれている申し立て。決着していなければ、そのまま返す。"""
        return dict(self.store._pending.get(name, {}))

    # ---- t とτの対応 ----

    def taiou(self, ring: "RE.Ring") -> list[tuple[float, Optional["RE.Tau"]]]:
        """記録に残っている t とτの対応。変換関数ではなく、観測された対応の列。"""
        return ring.t_tau_taiou()
