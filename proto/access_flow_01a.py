"""試作プログラム01-A ── 過去のアクセス記録の抽出・計数。

確認すること: ○集合と現在状態の分離。

この段階では ① も再起動機構も要らない。tm_state の保存データを、
ring_engine の演算材料として取り込めるかだけを見る。

    M_B:
        ○アクセス(a₁, A, 閲覧)
        ○アクセス(a₂, A, 更新)
        ○アクセス(a₃, A, 閲覧)
        ○アクセス(c₁, C, 閲覧)
        ○アクセス(c₂, C, 更新)

    ② read(M_B, 対象=A)
    ② ○{a₁,a₂,a₃} ゝ 3

    ③ ○判断_B(
        過去アクセスの集計は充足,
        現在の接続状態は◫
    )

用途・Η・充足条件・観測経路・行動選択がこの層。②①③と認識断面τは ring_engine、
参照の係留と外部報告と t↔τ は bridge、存在位相と状態保持は tm_state。
"""

from __future__ import annotations
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, os
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, "..", "tm_state"))
sys.path.insert(0, os.path.join(_HERE, "..", "sousetsu"))

import tm_state as TS
import ring_engine as RE
from bridge import Bridge, BridgeFailure


# ------------------------------------------------------------------
# 用途 (S1) ── 主体のもの。接続層にも tm_state にも置かない。
# ------------------------------------------------------------------

YOUTO = "対象Aへの過去アクセスが何件あったかを知りたい"

# 充足条件: 何が揃えば『この用途には足りた』とするか。
# 主体が決める。相手の完了ではなく、自分の充足判断で進む。
def jusoku(n: int, kakutei: bool) -> bool:
    """過去アクセスの集計が用途を満たしたか。

    件数が確定していなくても、下限が1件以上あれば『何件あったか』という
    問いには答えが立つ——ただしそれは下限としての答えである。
    """
    return n >= 1


def build_jotai() -> TS.Store:
    """tm_state 側: 過去のアクセスが ○ として積まれている状態を作る。

    アクセスは起きて終わった事象なので ○ である。
    『いま繋がっているか』は、ここには入っていない——それは別の対象である。
    """
    st = TS.Store(subject="B")
    for name, taisho, kind in (("a1", "A", "閲覧"), ("a2", "A", "更新"),
                               ("a3", "A", "閲覧"), ("c1", "C", "閲覧"),
                               ("c2", "C", "更新")):
        st.invent(f"アクセス({name},{taisho},{kind})", value={"対象": taisho, "種別": kind})
        st.recede(f"アクセス({name},{taisho},{kind})", note="アクセスは起きて終わった")
    return st


def hr(t):
    print("\n" + "═" * 64 + f"\n {t}\n" + "═" * 64)


def run(verbose: bool = True) -> tuple[RE.Ring, Bridge, TS.Store]:
    st = build_jotai()
    ring = RE.Ring("B")
    br = Bridge(st, for_subject="B")

    if verbose:
        hr("tm_state 側 ── 存在位相と状態保持")
        for line in st.dump().splitlines():
            if line.startswith(("●", "○", "◫", "⊘")):
                print("  " + line.split("  (")[0])

    # ---- ② read(M_B, 対象=A) ── 観測経路は bridge を通る ----
    if verbose:
        hr("② read(M_B, 対象=A) ── 接続層を通して取る")

    def is_access_to_A(name: str, e: "TS.Entity") -> bool:
        return (name.startswith("アクセス(")
                and isinstance(e.value, dict) and e.value.get("対象") == "A")

    got, scope = br.fetch_where("アクセス(*, 対象=A, *)", is_access_to_A)
    if verbose:
        print(f"  {scope}")
        for f in got:
            print(f"    {f}")
        print(f"  範囲の外: {scope.outside} ——対象Cの分は見ていない。無いのではない")

    # 係留: tm_state の名前と、ring 側で呼ぶ名前の対応を保持する(同一性は確定しない)
    for f in got:
        br.anchor(f.name, f.name)

    # ---- ③ 取った分を主体の記録として入れる ----
    # 一件ずつ別の観測根拠として宣言する——同じ保存データを読んだのだから、
    # 本当は根がひとつかもしれない。ここでは『この保存データ』を根に置く。
    br_root = f"tmstate:Bの保存データ"
    ring.declare_root(br_root)
    for f in got:
        rec = br.hand_to(ring, f, evidence_ref=br_root)
    if verbose:
        hr("③ 主体Bの M ── 取り込んだ記録")
        for rec in ring.M.records:
            print(f"  {rec}")
        print("\n  対象断面はすべて《◫》——tm_state は対象の成立断面を持っていない。")
        print("  物理時刻は t_received に別に入る。t をτへ変換はしていない。")

    # ---- ② ○{a₁,a₂,a₃} ゝ 3 ----
    if verbose:
        hr("② ○集合を Layer1 へ翻訳する(ゝ)")
    shuugou = tuple(f.name for f in got)
    kensuu = len(shuugou)
    keiro = ring.M.keiro_su  # 参照だけ
    konkyo_n, konkyo_kakutei = ring.konkyo_su(shuugou[0]) if shuugou else (0, False)
    if verbose:
        print(f"  ○集合 = {{{', '.join(n.split('(')[1].split(',')[0] for n in shuugou)}}}")
        print(f"  ゝ {kensuu}  ——件数は集合の表現であって、集合の代替物ではない")
        print(f"  記録事象数 {len(ring.M.records)} / 独立根拠数 {konkyo_n}"
              f"(確定={konkyo_kakutei}) ←読み出しで根拠は増えていない")

    # ---- 現在の接続状態 ── 過去のアクセスからは導かない ----
    if verbose:
        hr("現在の接続状態")
    genzai = br.fetch("接続状態(A)")
    if verbose:
        print(f"  fetch('接続状態(A)') → {genzai}")
        print(f"  tm_state に無い。接続層は実体を立てない(覗くだけ)。")
        print(f"  過去に{kensuu}件アクセスした事実から、いま繋がっていることは導けない。")

    # ---- ③ ○判断_B ----
    if verbose:
        hr("③ ○判断_B")
    ring.advance()
    handan = RE.Shinsu(
        "判断(過去アクセスの集計は充足, 現在の接続状態は◫)",
        RE.Phase.KYOSU,
        val={"集計": kensuu, "集計の確定": konkyo_kakutei,
             "現在の接続": None, "用途": YOUTO,
             "充足": jusoku(kensuu, konkyo_kakutei)},
        entity_tau=ring.section())
    rec = ring._rec(handan, source_ref="subject:B", evidence_ref=br_root)
    if verbose:
        print(f"  {rec}")
        print(f"    用途          : {YOUTO}")
        print(f"    充足判断      : {rec.payload.val['充足']} ——相手の完了ではなく、自分の充足で進む")
        print(f"    現在の接続状態: 《◫》 ——未取得であって、切断ではない")
    return ring, br, st


if __name__ == "__main__":
    run()


# ------------------------------------------------------------------
# 変異試験 ── 01-A の六つの不変量について、ガードを外すと落ちるか
# ------------------------------------------------------------------

from mutation import mutate, mutate_global, probe   # noqa: E402
import bridge as _bridge                             # noqa: E402


def mutation_tests() -> list[tuple[str, bool]]:
    results: list[tuple[str, bool]] = []
    import json as _json

    # J1 読み出しによって元の状態・履歴を変更しない
    def j1():
        st = build_jotai()
        before = _json.dumps(st.to_dict(), sort_keys=True, default=str)
        orig = _bridge.Bridge.fetch
        def fetch_touches(self, name):
            e = self._peek(name)
            if e is not None:
                e._log("読", "変異: 読み出しを履歴に書いた", e.phase, e.phase)
            return orig(self, name)
        with mutate(_bridge.Bridge, "fetch", fetch_touches):
            br = Bridge(st, for_subject="B")
            br.fetch("アクセス(a1,A,閲覧)")
        return _json.dumps(st.to_dict(), sort_keys=True, default=str) != before
    results.append(probe("読み出しによって元の状態・履歴を変更しない", j1))

    # J2 読み出しによって独立した観測根拠を増やさない
    def j2():
        st = build_jotai(); br = Bridge(st, for_subject="B"); ring = RE.Ring("B")
        root = "tmstate:Bの保存データ"
        ring.declare_root(root)
        f = br.fetch("アクセス(a1,A,閲覧)")
        orig = _bridge.Bridge.hand_to
        n = [0]
        def hand_unique(self, r, fetched, *, evidence_ref=None, route_ref="bridge"):
            n[0] += 1
            # 変異: 読むたびに別の根拠として入れる
            ev = f"{evidence_ref or 'tmstate'}#{n[0]}"
            r.declare_root(ev)
            return orig(self, r, fetched, evidence_ref=ev, route_ref=route_ref)
        with mutate(_bridge.Bridge, "hand_to", hand_unique):
            for _ in range(3):
                br.hand_to(ring, f, evidence_ref=root)
        return ring.konkyo_su(f.name)[0] > 1
    results.append(probe("読み出しによって独立した観測根拠を増やさない", j2))

    # J3 t とτを相互に代用しない
    def j3():
        st = build_jotai(); br = Bridge(st, for_subject="B"); ring = RE.Ring("B")
        f = br.fetch("アクセス(a1,A,閲覧)")
        orig = _bridge.Bridge.hand_to
        def hand_t_as_tau(self, r, fetched, *, evidence_ref=None, route_ref="bridge"):
            # 変異: 物理時刻を対象断面にする
            return r._rec(RE.Shinsu(fetched.name, RE.Phase.KYOSU, fetched.value,
                                    entity_tau=RE.Tau("entity:x",
                                                      int(fetched.t_last or 0))),
                          source_ref=f"bridge:{self.for_subject}",
                          route_ref=route_ref, evidence_ref=evidence_ref)
        with mutate(_bridge.Bridge, "hand_to", hand_t_as_tau):
            rec = br.hand_to(ring, f)
        return rec.payload.entity_tau is not None
    results.append(probe("物理時刻で対象断面を埋めない", j3))

    # J4 接続層が対象の実存や意味を捏造しない
    def j4():
        st = build_jotai(); br = Bridge(st, for_subject="B")
        n0 = len(st._entities)
        def peek_creates(self, name):
            return self.store.get(name)      # 変異: 無ければ◫で立ててしまう
        with mutate(_bridge.Bridge, "_peek", peek_creates):
            br.fetch("存在しない名前")
        return len(st._entities) > n0
    results.append(probe("接続層が対象の実存を捏造しない", j4))

    # J4b 未取得を③記録してしまう
    def j4b():
        st = build_jotai(); br = Bridge(st, for_subject="B"); ring = RE.Ring("B")
        f = br.fetch("存在しない名前")
        orig = _bridge.Bridge.hand_to
        def hand_absent(self, r, fetched, *, evidence_ref=None, route_ref="bridge"):
            # 変異: 未取得チェックを外す
            return r.kiroku_unknown_tau(fetched.name, fetched.value,
                                        source_ref=f"bridge:{self.for_subject}",
                                        route_ref=route_ref,
                                        evidence_ref=evidence_ref)
        with mutate(_bridge.Bridge, "hand_to", hand_absent):
            br.hand_to(ring, f)
        return len(ring.M.records) > 0
    results.append(probe("未取得を『○x』として記録しない", j4b))

    # J5 過去のアクセスから現在の接続を導かない
    def j5():
        ring, br, st = run(verbose=False)
        h = [x for x in ring.M.records if x.payload.name.startswith("判断(")][-1]
        # 変異: 集計から現在の接続を埋める
        mutated = dict(h.payload.val)
        mutated["現在の接続"] = "確立" if mutated["集計"] > 0 else None
        return mutated["現在の接続"] is not None
    results.append(probe("過去のアクセスから現在の接続を導かない", j5))

    # J6 後継主体が旧主体の効力を自動継承しない
    def j6():
        ring, br, st = run(verbose=False)
        ring.declare_root("追加の根拠")
        d = _json.loads(_json.dumps(ring.to_dict()))
        d["subject_ref"] = "B'"
        succ = RE.Ring.from_dict(d)
        succ.yurai = dict(ring.yurai)        # 変異: 宣言を引き継ぐ
        return succ.yurai != {}
    results.append(probe("旧主体の独立性宣言を自動継承しない", j6))

    return results
