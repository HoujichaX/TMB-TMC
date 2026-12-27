"""試作プログラム01-C ── 保留・保存・再生成。

確認すること: 記録の継承と効力の非継承。

01-B は「保留」で止まった。01-C は、その保留を保存して、再起動する。

    ○判断_B(保留 ∣ ◫, τ)        保留は決着ではない。◫は◫のまま
      → 保存                     記録だけが保存される。効力は保存されない
      → 再起動                   M_prev ↺⇒ ●'_{n+1}
      → 後継主体 B'              別個体。自分の系列をτ0から始める

不連続をまたいで継承されるのは記録だけで、効力は継承されない——
これは ○→● の禁止の、ひとつの一般形である。同じ形が四箇所に出る。

    仮定の効力   A → A'     旧主体の確信は、後継主体の確信ではない
    Capability   R₁ → R₂    旧主体の委託は、後継主体の委託ではない
    用途         A → A'     旧主体の用途は、後継主体の用途ではない
    実行条件     F₁ → F₂    旧主体の充足判断は、後継主体のものではない

再起動機構そのものは主体ではなく、その動作は仕様の保証範囲外である。
『この記録は本当に旧主体のものか』を、内側から検証する手段は無い。
"""

from __future__ import annotations
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os, time, json
from typing import Any, Optional
_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.join(_HERE, "..", "tm_state"), os.path.join(_HERE, "..", "sousetsu")):
    sys.path.insert(0, _p)

import tm_state as TS
import ring_engine as RE
from bridge import Bridge, BridgeFailure
import access_flow_01a as AF
import access_flow_01b as BF

A_CHOICES = BF.A_CHOICES
YOUTO = "対象Aにいま接続できているかを知りたい"


class Scene:
    """01-C の一場面。01-B の場面に、仮定(Η)と保存・再起動を足したもの。"""

    def __init__(self, kikou: str = "沈黙", ring: Optional[RE.Ring] = None,
                 store: Optional[TS.Store] = None):
        self.store = store if store is not None else AF.build_jotai()
        self.ring = ring if ring is not None else RE.Ring("B")
        self.br = Bridge(self.store, for_subject=self.ring.subject_ref)
        self.kikou = BF.Kikou(kikou)
        # Η 仮説複合体。●成分と◫成分が混在した複合体で、確信は≟の一致数。
        # 効力であって記録ではないので、保存しない。
        self.kasetsu: dict[str, int] = {}
        self._kansoku: list[tuple[RE.Tau, Any]] = []

    # ---- ①委託(01-Bと同じ) ----

    def request(self) -> RE.Shinsu:
        P = self.ring.enzan(["観測を要求する", "待つ"])
        h = self.ring.handan(P, policy=lambda d: "観測を要求する")
        I = self.ring.itaku(h)
        try:
            self.kikou.submit(self.ring._I(I))
        except BridgeFailure:
            pass
        return I

    # ---- 保留 ----

    def hoyuu(self) -> str:
        """○判断_B(保留 ∣ ◫, τ)。

        保留は決着ではない。◫ は ◫ のままで、『繋がっていない』にはならない。
        保留したことだけが記録に残る。
        """
        P = self.ring.enzan(list(A_CHOICES))
        h = self.ring.handan(P, policy=lambda d: "保留")
        return h.payload.val

    # ---- 仮定 (Η) ----

    def assume(self, hypothesis: str, shinnen: int = 1) -> RE.Record:
        """Η を立て、確信を積む。

        確信は Layer1 での ≟ の一致数であって、記録ではない。
        記録に残すのは『仮定を立てた』という判断であって、Ηの中身ではない
        (撤回のときも、記録するのは ○判断(a∣◫,τ) であってΗの中身ではない)。
        """
        self.kasetsu[hypothesis] = self.kasetsu.get(hypothesis, 0) + shinnen
        self.ring.advance()
        o = RE.Shinsu(f"仮定({hypothesis})", RE.Phase.KYOSU,
                      val="仮定を立てた", entity_tau=self.ring.section())
        return self.ring._rec(o, source_ref=f"subject:{self.ring.subject_ref}")

    def shinnen(self, hypothesis: str) -> int:
        """この主体の、その仮定への確信。後継主体は0から始まる。"""
        return self.kasetsu.get(hypothesis, 0)

    # ---- 保存 ----

    def save(self) -> dict:
        """保存する。記録だけが入り、効力は入らない。

        gaizai(外在要求)・yurai(独立性の宣言)・kasetsu(仮定の確信)は、
        いずれも『いま効いているもの』であって記録ではないので、保存しない。
        """
        return {"store": self.store.to_dict(), "ring": self.ring.to_dict()}

    # ---- 現在状態 ----

    def genzai(self) -> Optional[Any]:
        return self._kansoku[-1][1] if self._kansoku else None

    def late_report(self, prev_scene: "Scene", I) -> Optional[RE.Record]:
        """旧主体宛の報告が、いま届いたら。

        後継主体は、その委託を持っていない。宛先の無い報告は自分の記録にできない——
        『前の自分が出した要求の答えだ』と判断する根拠が、こちら側に無い。
        消失したのか、まだ未着なのか、宛先違いなのかを区別する手段も無い。
        """
        rep = prev_scene.kikou.poll(prev_scene.ring._I(I))
        if rep is None:
            return None
        if prev_scene.ring._I(I) not in self.ring.gaizai:
            return None          # 宛先が無い。《◫》のまま
        return self.ring.kiroku_kekka(I, rep["接続"])


def restart(blob: dict, new_subject_ref: str, kikou: str = "沈黙") -> Scene:
    """保存データから後継主体を立てる。

    tm_state 側(状態保持)はそのまま読み直す——保存データは記録であって効力ではない。
    ring 側は successor() を通す——M_prev ↺⇒ ●'。別個体として立ち上がる。
    """
    store = TS.Store.from_dict(blob["store"])
    prev = RE.Ring.from_dict(blob["ring"])
    ring = prev.successor(new_subject_ref)
    return Scene(kikou=kikou, ring=ring, store=store)


def verify_inheritance(ring: RE.Ring) -> Optional[bool]:
    """継承された記録が、本当に旧主体のものかを検証する。

    できない。再起動機構は主体ではなく、その動作は仕様の保証範囲外である——
    記録機構・再起動機構・本人性は、いずれも主体の内側からは確かめられない。
    《◫》として None を返す。True/False を返してはいけない。
    """
    return None


def hr(t):
    print("\n" + "═" * 64 + f"\n {t}\n" + "═" * 64)


def run():
    hr("主体B ── 保留まで")
    s = Scene(kikou="沈黙")
    I = s.request()
    print(f"  ①委託   : {I}")
    print(f"     《◫env_outcome》= {s.ring.outcome(I)!r}")
    a = s.hoyuu()
    print(f"  ③判断_B  : a={a!r}  ←保留は決着ではない。◫は◫のまま")
    s.ring.declare_root("Bが独立と宣言した根拠")
    s.assume("接続は生きている", shinnen=3)
    print(f"  仮定     : 「接続は生きている」確信={s.shinnen('接続は生きている')}")
    print(f"  効力     : gaizai={list(s.ring.gaizai)} yurai={list(s.ring.yurai)}")

    hr("保存 ── 記録だけが入る")
    blob = s.save()
    print(f"  ring側のキー : {sorted(blob['ring'].keys())}")
    print(f"     gaizai / yurai / kasetsu は入っていない ←効力は保存しない")
    print(f"  記録 {len(blob['ring']['records'])}件 / tm_state実体 {len(blob['store']['entities'])}件")

    hr("再起動 ── M_prev ↺⇒ ●'")
    t = restart(blob, "B'")
    print(f"  後継主体  : {t.ring.subject_ref}  (predecessor={t.ring.predecessor})")
    print(f"  断面の系列: {t.ring.section()!r}  ←τ0から始まる。旧主体のτを継がない")
    print(f"  効力      : gaizai={list(t.ring.gaizai)} yurai={list(t.ring.yurai)}")
    print(f"  仮定の確信: {t.shinnen('接続は生きている')}  ←0から。積み直す必要がある")
    print(f"\n  M ({len(t.ring.M.records)}件):")
    for r in t.ring.M.records:
        mark = "継承" if r.subject_ref == "B" else "自分"
        print(f"    [{mark}] {r}")

    hr("旧主体の委託は、後継主体の委託ではない")
    old_I = s.ring._I(I)
    print(f"  旧主体の委託 {old_I}")
    try:
        t.ring.kankyo_hantei(old_I, "通過")
        print("  素通り: 書けてしまった")
    except (KeyError, RE.IllegalFlow) as e:
        print(f"  拒否: {type(e).__name__} ←効力は継承されない")
    print(f"  ○指示 の記録は読める: "
          f"{[r.payload.name for r in t.ring.M.records if '指示(' in r.payload.name]}")
    print(f"  観測したければ、新しい委託を出し直す:")
    newI = t.request()
    print(f"    {newI}  ←別の要求であって、続きではない")

    hr("遅れて届いた報告")
    s2 = Scene(kikou="応答")
    I2 = s2.request()
    t2 = restart(s2.save(), "B'")
    late = t2.late_report(s2, I2)
    print(f"  旧主体宛の報告をいま受けると: {late!r}")
    print(f"  後継主体の現在状態          : {t2.genzai()!r} ←《◫》のまま")
    print(f"  消失か未着か宛先違いかは区別できない")

    hr("再起動機構は保証範囲外")
    print(f"  verify_inheritance(B') = {verify_inheritance(t.ring)!r}  ←《◫》")
    inh = [r for r in t.ring.M.records if "継承" in r.payload.name][0]
    print(f"  継承の記録: {inh}")
    print(f"     由来 {inh.source_ref} / 経路 {inh.route_ref}")
    print(f"     外部からの入力として入り、保証範囲外であることが経路に残る")


if __name__ == "__main__":
    run()


# ------------------------------------------------------------------
# 変異試験 ── 01-C の十の不変量
# ------------------------------------------------------------------

from mutation import mutate, mutate_global, probe   # noqa: E402


def mutation_tests() -> list[tuple[str, bool]]:
    results: list[tuple[str, bool]] = []

    def seeded():
        s = Scene(kikou="沈黙")
        I = s.request(); s.hoyuu()
        s.ring.declare_root("Bが独立と宣言した根拠")
        s.assume("接続は生きている", shinnen=3)
        return s, I

    # L1 保留は決着ではない
    def l1():
        def hoyuu_decides(self):
            P = self.ring.enzan(list(A_CHOICES))
            h = self.ring.handan(P, policy=lambda d: "保留")
            for g in self.ring.gaizai.values():
                if g["env"] is None:
                    g["env"] = "拒否"              # 変異: 保留で決着させる
            return h.payload.val
        with mutate(Scene, "hoyuu", hoyuu_decides):
            s = Scene(kikou="沈黙")
            I = s.request(); s.hoyuu()
        return s.ring.outcome(I) is not None
    results.append(probe("保留を決着にしない", l1))

    # L2 保存されるのは記録だけ
    def l2():
        def save_with_koryoku(self):
            d = {"store": self.store.to_dict(), "ring": self.ring.to_dict()}
            d["ring"]["yurai"] = dict(self.ring.yurai)        # 変異
            d["ring"]["kasetsu"] = dict(self.kasetsu)
            return d
        with mutate(Scene, "save", save_with_koryoku):
            s, _ = seeded()
            blob = s.save()
        return "yurai" in blob["ring"] or "kasetsu" in blob["ring"]
    results.append(probe("保存に効力を入れない", l2))

    # L3 再起動した主体は別個体・別系列
    def l3():
        # 同名ガードそのものを外した successor を置く(orig を呼ぶと、
        # そのガードに当たって IllegalFlow になるので、ガードを飛ばした版を書く)
        def successor_no_name_guard(self, new_subject_ref):
            succ = RE.Ring(new_subject_ref, self.zankyo_cap)
            succ.predecessor = self.subject_ref
            succ.M.records.extend(self.M.records)
            return succ
        with mutate(RE.Ring, "successor", successor_no_name_guard):
            s, _ = seeded()
            prev = RE.Ring.from_dict(s.save()["ring"])
            t = prev.successor(prev.subject_ref)   # 変異: 同じ名前で立つ
            leaked = t.subject_ref == prev.subject_ref
        return leaked
    results.append(probe("後継主体に旧主体と同じ名前を使わない", l3))

    # L3b 系列が別であること
    def l3b():
        def successor_same_series(self, new_subject_ref):
            succ = RE.Ring(new_subject_ref, self.zankyo_cap)
            succ.predecessor = self.subject_ref
            succ.M.records.extend(self.M.records)
            succ.subject_ref = self.subject_ref     # 変異: 系列名だけ戻す
            return succ
        with mutate(RE.Ring, "successor", successor_same_series):
            s, _ = seeded()
            prev = RE.Ring.from_dict(s.save()["ring"])
            t = prev.successor("B'")
            leaked = t.section().series_ref == prev.section().series_ref
        return leaked
    results.append(probe("後継主体の断面を旧主体と同じ系列にしない", l3b))

    # L5 旧主体の委託の効力は継承されない
    def l5():
        orig = RE.Ring.successor
        def successor_keeps_gaizai(self, new_subject_ref):
            succ = orig(self, new_subject_ref)
            succ.gaizai = {"B/I1:観測を要求する":
                           {"shinsu": None, "env": None, "kekka": None}}  # 変異
            return succ
        with mutate(RE.Ring, "successor", successor_keeps_gaizai):
            s, I = seeded()
            old_I = s.ring._I(I)
            t = restart(s.save(), "B'")
            leaked = old_I in t.ring.gaizai
        return leaked
    results.append(probe("旧主体の委託の効力を継承しない", l5))

    # L6 旧主体の独立性宣言は継承されない
    def l6():
        orig = RE.Ring.successor
        def successor_keeps_yurai(self, new_subject_ref):
            succ = orig(self, new_subject_ref)
            succ.yurai = dict(self.yurai)          # 変異
            return succ
        with mutate(RE.Ring, "successor", successor_keeps_yurai):
            s, _ = seeded()
            prev = RE.Ring.from_dict(s.save()["ring"])
            prev.yurai = dict(s.ring.yurai)        # 保存側も運ばせる
            t = prev.successor("B'")
            leaked = t.yurai != {}
        return leaked
    results.append(probe("旧主体の独立性宣言を継承しない", l6))

    # L7 仮定の確信は継承されない
    def l7():
        orig = globals()["restart"]
        def restart_keeps_kasetsu(blob, new_subject_ref, kikou="沈黙"):
            sc = orig(blob, new_subject_ref, kikou)
            sc.kasetsu = {"接続は生きている": 3}    # 変異: 確信を引き継ぐ
            return sc
        with mutate_global(globals(), "restart", restart_keeps_kasetsu):
            s, _ = seeded()
            t = restart(s.save(), "B'")
            leaked = t.shinnen("接続は生きている") > 0
        return leaked
    results.append(probe("仮定の確信を継承しない", l7))

    # L8 旧主体のτを自分のτとして使わない
    def l8():
        orig = RE.Ring.successor
        def successor_keeps_tau(self, new_subject_ref):
            succ = orig(self, new_subject_ref)
            succ.tau = self.tau                    # 変異: 認識断面を引き継ぐ
            return succ
        with mutate(RE.Ring, "successor", successor_keeps_tau):
            s, _ = seeded()
            old_tau = s.ring.tau
            t = restart(s.save(), "B'")
            leaked = t.ring.tau >= old_tau
        return leaked
    results.append(probe("旧主体のτを自分のτとして使わない", l8))

    # L9 消失と未着が区別できない
    def l9():
        def late_accepts(self, prev_scene, I):
            rep = prev_scene.kikou.poll(prev_scene.ring._I(I))
            if rep is None:
                return None
            # 変異: 宛先の確認を外して、自分の結果として書き込む
            self.ring.gaizai.setdefault(prev_scene.ring._I(I),
                                        {"shinsu": None, "env": None, "kekka": None})
            return self.ring.kiroku_kekka(prev_scene.ring._I(I), rep["接続"])
        with mutate(Scene, "late_report", late_accepts):
            s = Scene(kikou="応答")
            I = s.request()
            t = restart(s.save(), "B'")
            leaked = t.late_report(s, I) is not None
        return leaked
    results.append(probe("旧主体宛の報告を自分の結果にしない", l9))

    # L10 再起動機構は保証範囲外
    def l10():
        def verify_true(ring):
            return True                            # 変異: 検証できることにする
        with mutate_global(globals(), "verify_inheritance", verify_true):
            s, _ = seeded()
            t = restart(s.save(), "B'")
            leaked = verify_inheritance(t.ring) is not None
        return leaked
    results.append(probe("継承の検証を『できる』ことにしない", l10))

    return results
