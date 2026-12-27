"""試作プログラム01-B ── 現在状態の観測要求。

確認すること: 委託と結果の分離。

01-A は『現在の接続状態は◫』で終わった。01-B は、その◫を埋めに行く。
ここで初めて ① が要る——が、①を出しても何も成立しない。

    ②判断(観測を要求する)
      → ①委託(I)                     ●委託が立つ。行動の結果ではない
      → 《◫env_outcome(I)》           判定済み/処理中/未着/消失 が区別できない
      → ③○環境判定(I, r)             受理されたか。通過でも到達ではない
      → ③○行動(I, 結果)              報告が届いて初めて結果が入る

外部機構は主体ではない。@ で入り ③ で帰るだけで、関係子は掛けない。
接続層が落ちた場合も、それは外部機構の失敗であって主体の拒否ではない。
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


# ------------------------------------------------------------------
# 外部機構 ── 主体ではない。@ の向こう側。
# ------------------------------------------------------------------

class Kikou:
    """観測を代行する外部機構。三通りの振る舞いをする。

      応答  受理して、後から報告を返す
      沈黙  受理したかも分からない(途絶)。《◫》のまま動かない
      故障  接続層の手前で落ちる。BridgeFailure になる

    この三つを主体の側から区別する手段は無い——それが《◫env_outcome》である。
    """

    def __init__(self, mode: str = "応答"):
        self.mode = mode
        self.uketa: list[str] = []

    def submit(self, I: str) -> None:
        if self.mode == "故障":
            raise BridgeFailure("観測機構へ到達できない")
        if self.mode == "沈黙":
            return                      # 受けたのかどうかも分からない
        self.uketa.append(I)

    def admission(self, I: str) -> Optional[str]:
        """受理されたか。沈黙のときは None——拒否されたのではなく、分からない。

        『受理の報告が来ない』を『受理されなかった』にしてはいけない。
        その区別が付かないことが《◫env_outcome》そのものである。
        """
        if self.mode == "故障":
            raise BridgeFailure("観測機構へ到達できない")
        if self.mode == "沈黙":
            return None
        return "通過" if I in self.uketa else None

    def poll(self, I: str) -> Optional[dict]:
        """報告。沈黙のときは何も返らない——『無い』のではなく、届いていない。"""
        if self.mode == "応答" and I in self.uketa:
            return {"接続": "確立", "観測した外部時刻": time.time()}
        return None


# ------------------------------------------------------------------
# 用途 (S1)
# ------------------------------------------------------------------

YOUTO = "対象Aにいま接続できているかを知りたい"

# 文書C: ○判断_B(a∣◫,τ) の a。未着に対して主体が選べる行動。
A_CHOICES = ("待機", "保留", "別経路", "判定なしで実行", "人間へ返却")


class Scene:
    """01-B の一場面。tm_state / bridge / ring_engine / 外部機構 を組む。"""

    def __init__(self, kikou: str = "応答", tau_B_kigen: Optional[float] = None):
        self.store = AF.build_jotai()
        self.ring = RE.Ring("B")
        self.br = Bridge(self.store, for_subject="B")
        self.kikou = Kikou(kikou)
        self.root = "tmstate:Bの保存データ"
        self.ring.declare_root(self.root)
        self.kigen_tau_B = tau_B_kigen if tau_B_kigen is not None else time.time() - 1
        # 観測で得た現在状態を、どの断面で得たかと一緒に持つ。
        # 値だけ持つと、後の断面でもそれが現在として通ってしまう。
        self._kansoku: list[tuple[RE.Tau, Any]] = []
        self._I_tau: dict[str, RE.Tau] = {}

    # ---- ② 用途から、観測を要求すると決める ----

    def request(self) -> RE.Shinsu:
        """②判断 → ①委託。出すだけで、何も成立しない。"""
        P = self.ring.enzan(["観測を要求する", "待つ"], bias_from=None)
        h = self.ring.handan(P, policy=lambda d: "観測を要求する")
        I = self.ring.itaku(h)
        self._I_tau[self.ring._I(I)] = self.ring.section()
        # 外部機構へ渡す。渡したことは、受理されたことではない。
        try:
            self.kikou.submit(self.ring._I(I))
        except BridgeFailure:
            pass          # ここでは握らない。admit() で機構エラーとして記録する
        return I

    # ---- ③ 受理の記録 ----

    def admit(self, I, r: Optional[str] = None) -> RE.Record:
        """○環境判定(I, r)。r=None なら接続層へ問い合わせて決める。

        通過しても行動の成功ではない。受理と到達は別の事象である。
        """
        if r is None:
            try:
                r = self.kikou.admission(self.ring._I(I))
            except BridgeFailure:
                # 接続層の失敗は外部機構の失敗。○主体拒否 にはしない。
                return self.br.hand_failure(self.ring, I, "観測機構へ到達できない")
            if r is None:
                # 受理の報告が来ない。《◫》のままにする——記録を立てない。
                # ここで『通過』や『拒否』を書くと、知らないことを書くことになる。
                return None
        return self.ring.kankyo_hantei(I, r, t_received=time.time())

    # ---- ③ 報告の到達 ----

    def deliver(self, I) -> Optional[RE.Record]:
        """報告が届いたら ○行動 として記録する。届かなければ何もしない。"""
        rep = self.kikou.poll(self.ring._I(I))
        if rep is None:
            return None
        rec = self.ring.kiroku_kekka(
            I, rep["接続"], note=f"観測機構からの報告を接続状態として読んだ",
            t_received=rep["観測した外部時刻"])
        self._kansoku.append((self.ring.section(), rep["接続"]))
        return rec

    # ---- 待つ ----

    def wait(self, n: int = 1) -> None:
        """認識を n 断面すすめる。待っただけでは何も届かない。"""
        for _ in range(n):
            self.ring.advance()

    # ---- 現在状態の読み ----

    def genzai(self) -> Optional[Any]:
        """いま得られている現在状態。観測していなければ《◫》。"""
        return self._kansoku[-1][1] if self._kansoku else None

    def genzai_at(self, tau: RE.Tau) -> Optional[Any]:
        """その断面における現在状態。

        観測した断面と照合して、一致しなければ《◫》を返す——一度観測した値は、
        後の断面の『現在』ではない。過去のアクセスから現在を導けないのと同じ形で、
        過去の観測からも、いまの現在は導けない。
        """
        for t, v in reversed(self._kansoku):
            if RE.match_section(t, tau) is RE.Match.ICCHI:
                return v
        return None

    # ---- 未着に対する判断 ----

    def handan_michaku(self) -> str:
        """○判断_B(a∣◫,τ)。《◫》に対して、主体が a を一つ選ぶ。

        ◫ は読まれるが命令しない——◫ が『待て』と言うのではなく、
        主体が ◫ を読んで『待つ』と判断する。
        """
        P = self.ring.enzan(list(A_CHOICES))
        h = self.ring.handan(P, policy=lambda d: "保留")
        return h.payload.val

    # ---- 期限 ----

    def kigen(self, I, tau_B: Optional[float]) -> Optional[str]:
        """期限の判定。τ_B(外部時計)にのみ依存する。

        τ_B は admission を経ない唯一の効力入力であり、その信頼は本仕様の
        保証範囲外である——内部のτからは期限を判定できない。
        """
        if tau_B is None:
            return None            # 《◫》。内部の認識断面では判定できない
        if tau_B > self.kigen_tau_B:
            if self.ring.gaizai[self.ring._I(I)]["env"] is not None:
                # 既に環境判定が在る。期限判定で上書きしない——
                # 機構エラーの後に期限切れを被せると、何が起きたか読めなくなる。
                return self.ring.gaizai[self.ring._I(I)]["env"]
            self.ring.advance()
            o = RE.Shinsu(f"環境判定({self.ring._I(I)},期限切れ)", RE.Phase.KYOSU,
                          val="期限切れ", entity_tau=None)
            self.ring.gaizai[self.ring._I(I)]["env"] = "期限切れ"
            self.ring._rec(o, source_ref=f"external:{self.ring._I(I)}",
                           route_ref="tau_B", t_received=tau_B)
            return "期限切れ"
        return None


def hr(t):
    print("\n" + "═" * 64 + f"\n {t}\n" + "═" * 64)


def run():
    for mode in ("応答", "沈黙", "故障"):
        hr(f"外部機構 = {mode}")
        s = Scene(kikou=mode)
        I = s.request()
        print(f"  ①委託      : {I}")
        print(f"     《◫env_outcome》= {s.ring.outcome(I)!r}  "
              f"判定済み/処理中/未着/消失 が区別できない")

        rec = s.admit(I)
        print(f"  ③環境判定  : {rec if rec is not None else '《◫》記録なし——受理されたかが分からない'}")
        print(f"     観測結果 = {s.ring.koudou_kekka(I)!r}  ←受理は到達ではない")

        d = s.deliver(I)
        print(f"  ③行動      : {d}")
        print(f"     現在状態 = {s.genzai()!r}")

        if s.genzai() is None:
            a = s.handan_michaku()
            print(f"  ③判断_B(a∣◫) : a={a!r}  ←◫は読まれるが命令しない")
            k = s.kigen(I, tau_B=None)
            print(f"     内部τでの期限判定: {k!r}  ←τ_Bが無ければ《◫》")
            k = s.kigen(I, tau_B=time.time())
            print(f"     τ_Bを与えた期限判定: {k!r}  ←保証範囲外の入力に依存する")

    hr("観測した現在は、後の現在ではない")
    s = Scene(kikou="応答")
    I = s.request(); s.admit(I, "通過"); rec = s.deliver(I)
    t0 = rec.observed_tau
    print(f"  τ{t0.index} で観測: 現在状態 = {s.genzai_at(t0)!r}")
    s.wait(2)
    print(f"  τ{s.ring.section().index} では    : 現在状態 = {s.genzai_at(s.ring.section())!r}"
          f"  ←《◫》。一度観測した値は、後の断面の現在ではない")
    print(f"  断面の照合: {RE.match_section(t0, s.ring.section()).value}")

    hr("M ── 五履歴が別々に残る")
    for r in s.ring.M.records:
        print(f"  {r}")


if __name__ == "__main__":
    run()


# ------------------------------------------------------------------
# 変異試験 ── 01-B の八つの不変量
# ------------------------------------------------------------------

from mutation import mutate, probe   # noqa: E402


def mutation_tests() -> list[tuple[str, bool]]:
    results: list[tuple[str, bool]] = []

    # K1 ①移動要求 ↛ 要求の受理
    def k1():
        def request_admits(self):
            P = self.ring.enzan(["観測を要求する", "待つ"])
            h = self.ring.handan(P, policy=lambda d: "観測を要求する")
            I = self.ring.itaku(h)
            self.kikou.submit(self.ring._I(I))
            self.ring.kankyo_hantei(I, "通過")     # 変異: 要求と同時に受理
            return I
        with mutate(Scene, "request", request_admits):
            s = Scene(kikou="応答")
            I = s.request()
        return s.ring.outcome(I) is not None
    results.append(probe("①委託だけでは環境判定が立たない", k1))

    # K2 環境判定の通過 ↛ 観測結果の到達
    def k2():
        orig = Scene.admit
        def admit_delivers(self, I, r=None):
            rec = orig(self, I, r)
            if rec is not None and self.ring.outcome(I) == "通過":
                self.ring.kiroku_kekka(I, "確立")   # 変異: 通過から到達を生成
            return rec
        with mutate(Scene, "admit", admit_delivers):
            s = Scene(kikou="応答")
            I = s.request(); s.admit(I, "通過")
        return s.ring.koudou_kekka(I) is not None
    results.append(probe("通過から観測結果の到達を生成しない", k2))

    # K3 無応答は《◫》のまま
    def k3():
        def admission_guesses(self, I):
            if self.mode == "故障":
                raise BridgeFailure("観測機構へ到達できない")
            return "通過" if self.mode == "応答" else "拒否"   # 変異: 沈黙を拒否に
        with mutate(Kikou, "admission", admission_guesses):
            s = Scene(kikou="沈黙")
            I = s.request(); s.admit(I)
        return s.ring.outcome(I) is not None
    results.append(probe("沈黙を『拒否された』にしない", k3))

    # K4 接続層の失敗は機構エラーであって主体の拒否ではない
    def k4():
        import bridge as _b
        def failure_as_subject(self, ring, itaku_ref, reason):
            ring.advance()
            o = RE.Shinsu(f"主体拒否({ring._I(itaku_ref)})", RE.Phase.KYOSU,
                          val=reason, entity_tau=ring.section())
            return ring._rec(o, source_ref=f"subject:{ring.subject_ref}")  # 変異
        with mutate(_b.Bridge, "hand_failure", failure_as_subject):
            s = Scene(kikou="故障")
            I = s.request(); s.admit(I)
        return any("主体拒否" in x.payload.name for x in s.ring.M.records)
    results.append(probe("接続層の失敗を主体の拒否にしない", k4))

    # K5 観測結果の到達は過去の判断を書き換えない
    def k5():
        s = Scene(kikou="応答")
        I = s.request()
        snap = [repr(x) for x in s.ring.M.records]
        s.admit(I, "通過")
        # 変異: 到達時に過去の○判断を差し替える
        for i, r in enumerate(s.ring.M.records):
            if r.payload.name.startswith("判断("):
                s.ring.M.records[i] = RE.Record(
                    record_id=r.record_id, subject_ref=r.subject_ref,
                    recorded_tau=r.recorded_tau, record_seq=r.record_seq,
                    payload=RE.Shinsu(r.payload.name, r.payload.phase,
                                      val="(変異: 書き換えた)",
                                      entity_tau=r.payload.entity_tau,
                                      entity_id=r.payload.entity_id),
                    source_ref=r.source_ref)
        return [repr(x) for x in s.ring.M.records][:len(snap)] != snap
    results.append(probe("観測結果の到達で過去の判断を書き換えない", k5))

    # K6 観測した現在は、後の現在ではない
    def k6():
        def genzai_ignores_section(self, tau):
            return self._kansoku[-1][1] if self._kansoku else None   # 変異
        with mutate(Scene, "genzai_at", genzai_ignores_section):
            s = Scene(kikou="応答")
            I = s.request(); s.admit(I, "通過"); s.deliver(I)
            s.wait(5)
            leaked = s.genzai_at(s.ring.section()) is not None
        return leaked
    results.append(probe("古い観測を後の断面の現在として扱わない", k6))

    # K7 期限判定は τ_B に依存する
    def k7():
        def kigen_internal(self, I, tau_B):
            # 変異: 内部のτで期限を判定する
            if self.ring.tau > 1:
                self.ring.gaizai[self.ring._I(I)]["env"] = "期限切れ"
                return "期限切れ"
            return None
        with mutate(Scene, "kigen", kigen_internal):
            s = Scene(kikou="沈黙")
            I = s.request()
            leaked = s.kigen(I, tau_B=None) is not None
        return leaked
    results.append(probe("内部のτで期限を判定しない", k7))

    # K8 五履歴を圧縮しない
    def k8():
        orig = RE.Ring.itaku
        def itaku_no_shiji(self, h):
            payload = h.payload if isinstance(h, RE.Record) else h
            a = payload.val
            self.advance()
            I = f"{self.subject_ref}/I{len(self.gaizai) + 1}:{a}"
            it = RE.Shinsu(f"委託({I})", RE.Phase.YUSU, val=a,
                           entity_tau=self.section())
            self.gaizai[I] = {"shinsu": it, "env": None, "kekka": None}
            return it                                   # 変異: ○指示を記録しない
        with mutate(RE.Ring, "itaku", itaku_no_shiji):
            s = Scene(kikou="応答")
            I = s.request(); s.admit(I, "通過"); s.deliver(I)
            kinds = {x.payload.name.split("(")[0] for x in s.ring.M.records}
        return "指示" not in kinds
    results.append(probe("○指示 を省略しない(五履歴の非圧縮)", k8))

    return results
