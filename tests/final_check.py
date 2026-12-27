# -*- coding: utf-8 -*-
"""最終確認: 三つのガード + 系譜 + 境界を、まとめて軋ませる。"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + "/../tm_state")
import sys, json, time; sys.path.insert(0, HERE + "/../tm_state")
from tm_state import Store, Phase, TMError

ok = fail = 0
def expect_reject(label, fn):
    global ok, fail
    try:
        fn(); print(f"  NG  素通りした: {label}"); fail += 1
    except TMError:
        print(f"  OK  拒否: {label}"); ok += 1
def expect_pass(label, fn):
    global ok, fail
    try:
        fn(); print(f"  OK  通る: {label}"); ok += 1
    except TMError as e:
        print(f"  NG  拒否された: {label} → {e}"); fail += 1

s = Store("t")
s.invent("A"); s.recede("A")
s.invent("P", "元"); s.invent("Q"); s.invent("R")
s.invent("M1"); s.recede("M1")
s.invent("live")

print("■ §10.5 の三つのガード")
expect_reject("○に invent", lambda: s.invent("A"))
expect_reject("既存●を new_name にした combine", lambda: s.combine("Q", "R", "P"))
expect_reject("flag_risk 未登録で materialize_risk", lambda: s.materialize_risk("N1"))
expect_reject("○に materialize_risk", lambda: s.materialize_risk("M1"))
expect_pass("flag_risk → materialize_risk の正しい順序",
            lambda: (s.flag_risk("N2", 0.3), s.materialize_risk("N2")))
expect_pass("◫を new_name にした combine", lambda: s.combine("Q", "R", "QR"))

print("\n■ 既存の非合法構文(回帰)")
expect_reject("○に ↻ (零落子は●のみ)", lambda: s.recede("A"))
expect_reject("●に ↺ (残響子は○のみ)", lambda: s.echo("live", "x"))
s.seal("sealed", hard=True)
expect_reject("⊘に ✧", lambda: s.invent("sealed"))
expect_reject("硬い不在の unseal", lambda: s.unseal("sealed"))
expect_reject("p=1 の flag_risk", lambda: s.flag_risk("bad", 1.0))

print("\n■ ▷/◁ 事象子")
expect_reject("◫に ▷", lambda: s.begin_event("nothing", "c"))
expect_reject("⊘に ▷", lambda: s.begin_event("sealed", "c"))
expect_pass("●に ▷", lambda: s.begin_event("live", "c1"))
expect_reject("同じ切り出しに ▷ 二度", lambda: s.begin_event("live", "c1"))
expect_pass("▷なしの ◁ (終了だけ観測)", lambda: s.end_event("live", "c2"))
expect_pass("○に ▷ (去ったものを後から切り出す)", lambda: s.begin_event("A", "c3"))

print("\n■ ○の鎖")
s.echo("A", "A2"); s.recede("A2"); s.echo("A2", "A3")
lin, comp = s.lineage("A3")
assert lin == {"A", "A2"} and comp, (lin, comp)
print(f"  OK  A3 の系譜 = {sorted(lin)} 完全={comp}"); ok += 1
n, c = s.lineage_count("A3")
assert (n, c) == (2, True)
print(f"  OK  ゝ {n} (完全={c}) ——集合は変わらない: {sorted(s.lineage('A3')[0])}"); ok += 1

print("\n■ ○の鎖: 異常系")
expect_reject("自己参照 ○a↺→●a", lambda: s.echo("A3", "A3"))
s.recede("A3")
expect_reject("循環 系譜内の名前へ戻る", lambda: s.echo("A3", "A2"))

t = Store(subject="anc")
t.invent("anc"); t.recede("anc")
t.echo("anc", "pA"); t.echo("anc", "pB")
t.combine("pA", "pB", "merged")
lin, comp = t.lineage("merged")
assert lin == {"anc"} and comp, (lin, comp)
print(f"  OK  ↭の合流で同じ祖先を重複計数しない: 系譜={sorted(lin)} ゝ{t.lineage_count('merged')[0]}"); ok += 1

u = Store(subject="inc")
u.invent("x0"); u.recede("x0")
u._entities["x0"].lineage_complete = False      # 旧形式から読んだ想定
u.echo("x0", "x1"); u.recede("x1"); u.echo("x1", "x2")
assert u.lineage("x2")[1] is False
print("  OK  《◫系譜》は派生先へ伝播する(不完全な祖先からは完全にならない)"); ok += 1
u.invent("y"); u.recede("y"); u.echo("y", "y2")
u.combine("x2", "y2", "mix")
assert u.lineage("mix")[1] is False
print("  OK  《◫系譜》は↭の合流でも伝播する(片方が不完全なら合流も不完全)"); ok += 1

v = Store.from_dict(json.loads(json.dumps(u.to_dict())))
assert v.lineage("x2") == u.lineage("x2") and v.lineage("y2") == u.lineage("y2")
print("  OK  保存・再読込で lineage_complete が変化しない"); ok += 1

print("\n■ 境界の二つの断面")
w = Store(subject="検査員")
w.invent("機械")
now = time.time()
w.begin_event("機械", "稼働", "ログから特定", at=now - 3600)   # 事後の特定
w.begin_event("機械", "異音", "いつからか不明")                # τ₁未確定
c = w.cuts("機械")
assert c["稼働"]["▷"]["τ1"] is not None and c["稼働"]["▷"]["τ2"] >= now
print("  OK  対象の境界断面τ₁と、境界を指定した断面τ₂が別々に残る"); ok += 1
assert c["異音"]["▷"] is not None and c["異音"]["▷"]["τ1"] is None
print("  OK  『指定したがτ₁未確定』と『未指定』が区別される"); ok += 1
assert c["稼働"]["marked_both"] is False and c["稼働"]["range_known"] is False
w.end_event("機械", "稼働", at=now)
assert w.cuts("機械")["稼働"]["range_known"] is True
print("  OK  区間として読めるのは、両側が指定され両側のτ₁が確定したときだけ"); ok += 1
w2 = Store.from_dict(json.loads(json.dumps(w.to_dict())))
assert w2.cuts("機械") == w.cuts("機械")
print("  OK  保存・再読込で両方の断面が保たれる"); ok += 1
d = w.to_dict()
for x in d["entities"]:
    for b in x.get("boundaries", ()):
        b["t"] = b.pop("t_marked"); b.pop("t_target")      # 旧形式へ落とす
w3 = Store.from_dict(d)
assert w3.cuts("機械")["稼働"]["▷"]["τ1"] is None
print("  OK  旧形式のτ₁は《◫》で入る(τ₂で代用しない)"); ok += 1


# ------------------------------------------------------------------
# 変異試験 ── tm_state 側のガード
# ------------------------------------------------------------------

import contextlib


@contextlib.contextmanager
def _mut(target, attr, replacement):
    orig = getattr(target, attr)
    setattr(target, attr, replacement)
    try:
        yield orig
    finally:
        setattr(target, attr, orig)


def _probe(label, body):
    try:
        leaked = bool(body())
    except Exception as e:
        leaked = False
        label = f"{label} [別のガードが {type(e).__name__} で止めた]"
    return label, leaked


def mutation_tests():
    out = []

    # §10.5 bug 1: invent() の ○ からの再発明ガード
    def m1():
        orig = Store.invent
        def invent_no_kyosu_guard(self, name, value=None, note="", **kw):
            e = self._get_or_create(name)
            if e.phase == Phase.YUSU:
                raise TMError("●からの再発明は無効")
            frm = e.phase                       # 変異: ○ガードを外す
            e.phase = Phase.YUSU
            e.value = value
            e._log("✧", note or "発明", frm, e.phase)
            return e
        with _mut(Store, "invent", invent_no_kyosu_guard):
            s = Store(subject="mut")
            s.invent("A"); s.recede("A")
            s.invent("A")
            leaked = s._entities["A"].phase == Phase.YUSU
        return leaked
    out.append(_probe("○からの再発明を許さない(法則6)", m1))

    # §10.5 bug 2: combine() の new_name 上書きガード
    def m2():
        orig = Store.combine
        def combine_no_guard(self, a, b, new_name, value=None):
            ne = self._get_or_create(new_name)
            frm = ne.phase                      # 変異: ◫ガードを外す
            ne.phase = Phase.YUSU
            ne.value = value
            ne.links |= {a, b}
            ne._log("↭", "合相", frm, ne.phase)
            return ne
        with _mut(Store, "combine", combine_no_guard):
            s = Store(subject="mut")
            s.invent("P", value="元の値"); s.invent("Q"); s.invent("R")
            s.combine("Q", "R", "P", value="OVERWRITTEN")
            leaked = s._entities["P"].value == "OVERWRITTEN"
        return leaked
    out.append(_probe("既存の●○を new_name として上書きしない", m2))

    # §10.5 bug 3: materialize_risk() の二段ガード
    def m3():
        def materialize_no_guard(self, name, note="", **kw):
            e = self._get_or_create(name)
            frm = e.phase                       # 変異: flag_risk と ○ のガードを外す
            e.phase = Phase.YUSU
            e.risk_p = 1.0
            e._log("@", note or "リスク実現", frm, e.phase)
            return e
        with _mut(Store, "materialize_risk", materialize_no_guard):
            s = Store(subject="mut")
            s.materialize_risk("N")             # flag_risk 未登録
            leaked = s._entities["N"].phase == Phase.YUSU
        return leaked
    out.append(_probe("flag_risk 未登録のリスクを実現させない", m3))

    # 系譜: 自己参照
    def m4():
        orig = Store.echo
        def echo_no_self_guard(self, name, new_name, value=None, note="", **kw):
            e = self._get_or_create(name)
            if e.phase != Phase.KYOSU:
                raise TMError("↺ は○にのみ")
            ne = self._get_or_create(new_name)   # 変異: 自己参照・循環ガードを外す
            frm = ne.phase
            ne.phase = Phase.YUSU
            ne.value = value
            ne.lineage = set(e.lineage) | {name}
            ne.lineage_complete = e.lineage_complete
            ne._log("↺", note or "残響", frm, ne.phase)
            return ne
        with _mut(Store, "echo", echo_no_self_guard):
            s = Store(subject="mut")
            s.invent("a"); s.recede("a")
            s.echo("a", "a")
            leaked = "a" in s._entities["a"].lineage
        return leaked
    out.append(_probe("系譜に自分自身を入れない(非可逆則)", m4))

    # 系譜: ↭ の合流で偽の確定を作る
    def m5():
        orig = Store.combine
        def combine_no_lineage(self, a, b, new_name, value=None):
            ne = orig(self, a, b, new_name, value)
            ne.lineage = set()                   # 変異: 系譜を引き継がない
            ne.lineage_complete = True
            return ne
        with _mut(Store, "combine", combine_no_lineage):
            s = Store(subject="mut")
            s.invent("anc"); s.recede("anc")
            s.echo("anc", "pA"); s.echo("anc", "pB")
            s.combine("pA", "pB", "merged")
            lin, comp = s.lineage("merged")
            leaked = lin == set() and comp is True   # 空集合+完全=偽の確定
        return leaked
    out.append(_probe("↭の合流で偽の確定(空集合+完全)を作らない", m5))

    # 境界: τ₁ と τ₂ を一つにする
    def m6():
        orig = Store._mark
        def mark_single_tau(self, name, kind, label, note, at=None):
            # 変異: 指定時刻を対象の境界断面として埋める
            return orig(self, name, kind, label, note, time.time())
        with _mut(Store, "_mark", mark_single_tau):
            s = Store(subject="mut")
            s.invent("機械")
            s.begin_event("機械", "異音", "いつからか不明")   # at を渡していない
            c = s.cuts("機械")["異音"]
            leaked = c["▷"]["τ1"] is not None
        return leaked
    out.append(_probe("指定時刻を対象の境界断面として埋めない", m6))

    # 境界: 両側指定を区間確定と同一視する
    def m7():
        orig = Store.cuts
        def cuts_conflates(self, name):
            c = orig(self, name)
            for lb, v in c.items():
                v["range_known"] = v["marked_both"]   # 変異: 両側指定＝区間確定
            return c
        with _mut(Store, "cuts", cuts_conflates):
            s = Store(subject="mut")
            s.invent("機械")
            s.begin_event("機械", "移動", "開始断面は◫")
            s.end_event("機械", "移動", at=10.0)
            c = s.cuts("機械")["移動"]
            leaked = c["range_known"] is True and c["▷"]["τ1"] is None
        return leaked
    out.append(_probe("両側指定を区間の確定と同一視しない", m7))

    return out


print("\n■ 変異試験 ── ガードを外したら試験が落ちるか")
for _label, _leaked in mutation_tests():
    if _leaked:
        ok += 1
        print(f"  OK  ガードを外すと落ちる: {_label}")
    else:
        fail += 1
        print(f"  NG  ガードを外しても試験が通った: {_label}")

print(f"\n合計: OK {ok} / NG {fail}")

sys.exit(1 if fail else 0)
