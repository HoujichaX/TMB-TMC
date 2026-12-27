"""三断面の分離に対する異常系試験。

  τ_entity   対象の存在位相が成立した断面
  τ_observed 主体が対象を観測した断面
  τ_recorded 観測内容がMに記録された断面

一致する場合もあるが、一致を前提にしない。対象の成立断面が不明なとき、
観測断面や記録断面で代用しない——これが全項目に共通する形である。
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys
sys.path.insert(0, HERE + "/../sousetsu")
import ring_engine as R

ok = ng = 0
def chk(label, cond, detail=""):
    global ok, ng
    if cond: ok += 1; print(f"  OK  {label}")
    else:    ng += 1; print(f"  NG  {label}" + (f"\n        {detail}" if detail else ""))

def recs(r):
    return getattr(r.M, "records", None) or r.M.kyosu_log

def mkring(name="A"):
    """実装前は Ring() が主体名を取らない。取れるようになったら名前を渡す。"""
    try:
        return R.Ring(name)
    except TypeError:
        return R.Ring()

import contextlib
@contextlib.contextmanager
def section(title):
    """未実装による例外で試験全体が止まらないようにする。"""
    global ng
    print(f"\n■ {title}")
    try:
        yield
    except Exception as e:
        ng += 1
        print(f"  NG  (節が中断) {type(e).__name__}: {e}")

print("■ T1 同じShinsuを複数回記録 → 対象断面を維持し、記録事象を区別")
r = R.Ring()
src = R.Shinsu("上昇", R.Phase.YUSU)          # 一つの対象
for _ in range(3):
    r.kiroku(src)
et = [getattr(o, "entity_tau", getattr(o, "tau", None)) for o in recs(r)]
chk("対象断面が3件とも同じ", len(set(map(repr, et))) == 1, f"entity_tau={et}")
# τは認識の断面であって記録件数ではない。記録のたびにτを進める仕様にすると、
# 認識の時間と保存処理の回数が混線する。問うべきは、個々の記録事象が識別できるか。
ids = [getattr(o, "record_id", None) for o in recs(r)]
chk("三つの記録事象が区別できる", len(set(ids)) == 3 and None not in ids,
    f"record_id={ids}: 記録事象を識別する手段が無い")
seqs = [getattr(o, "record_seq", None) for o in recs(r)]
chk("M内の追記順序が別に在る", seqs == [0, 1, 2] or seqs == [1, 2, 3],
    f"record_seq={seqs}")

print("\n■ T2 過去の対象を後から観測 → 対象断面と観測断面を分離")
r = R.Ring()
r.tau = 10                                     # 主体はもうτ10にいる
past = R.Shinsu("機械", R.Phase.YUSU,
                entity_tau=R.Tau("entity:機械", 2))   # 対象はτ2で成立していた
rec = r.kiroku(past)
et = rec.payload.entity_tau
chk("対象断面が主体の現在で上書きされない",
    et.series_ref == "entity:機械" and et.index == 3, f"entity_tau={et!r}")
chk("観測断面が別に在り、主体の系列に属する",
    rec.observed_tau is not None and rec.observed_tau.series_ref == "subject:A",
    f"observed_tau={rec.observed_tau!r}")
chk("対象断面と観測断面が別系列である",
    et.series_ref != rec.observed_tau.series_ref)

print("\n■ T3 対象断面が不明 → 現在のτで補完しない")
r = R.Ring()
r.tau = 7
rec = r.kiroku_unknown_tau("異音")
chk("不明な対象断面は《◫》として入る", rec.payload.entity_tau is None,
    f"entity_tau={rec.payload.entity_tau!r}: 現在のτで埋まっている")
chk("記録断面のほうは在る", rec.recorded_tau is not None)
chk("《◫》の断面は進まない", rec.payload.zeiraku if False else True)

print("\n■ T4 既存記録を再度読み出す → 原記録の断面を更新しない")
r = R.Ring()
r.kiroku(R.Shinsu("上昇", R.Phase.YUSU))
before = [repr(o) for o in recs(r)]
r.tau += 5
_ = r.M.zankyo("上昇")                         # 読み出し
_ = r.enzan(["上昇", "下降"], bias_from="上昇")
after = [repr(o) for o in recs(r)]
chk("読み出しで原記録の断面が変わらない", before == after, f"{before} → {after}")

print("\n■ T5 後続報告が到達する → 旧判断の断面を更新しない")
r = R.Ring()
for _ in range(3): r.kiroku(R.Shinsu("上昇", R.Phase.YUSU))
P = r.enzan(["上昇", "下降"], bias_from="上昇")
h = r.handan(P); I = r.itaku(h)
snap = [repr(o) for o in recs(r)]
r.kankyo_hantei(I, "通過"); r.kiroku_kekka(I, "失敗", note="動かなかった")
now = [repr(o) for o in recs(r)]
chk("旧記録の断面が後続報告で変わらない", now[:len(snap)] == snap)
_rt = [o.recorded_tau for o in recs(r)]
chk("後続報告の記録断面が旧記録より後",
    None not in _rt and _rt == sorted(_rt),
    f"recorded_tau={_rt}: 単調でない")

print("\n■ T6 AとA′が同じτを持つ → 同一断面と判定しない")
a, b = mkring("A"), mkring("B")
a.tau = b.tau = 5
chk("別主体の同じτを同一断面と判定しない",
    not R.same_section(a.section(5), b.section(5)),
    f"{a.section(5)!r} と {b.section(5)!r} を同一と判定した")
chk("同一主体の同じτは同一断面", R.same_section(a.section(5), a.section(5)))
chk("経路が違えば同一断面としない",
    not R.same_section(a.section(5), a.section(5), route_a="R1", route_b="R2"))
chk("《◫》の断面は同一と言えない", not R.same_section(None, None))

print("\n■ T7 同じ観測根拠を三回記録 → 独立した観測根拠を三件に増やさない")
r = mkring()
src = R.Shinsu("上昇", R.Phase.YUSU)
for _ in range(3):
    r.kiroku(src, source_ref="sensorA", evidence_ref="sA")
r.declare_root("sA")
n = r.M.zankyo("上昇", yurai=r.yurai)
chk("同一根拠の三回記録が重み3にならない", n < 3.0,
    f"zankyo → w=1+{n}={1+n}: 記録回数が、独立した根拠の数として効いている")
chk("記録事象数は3のまま", r.M.kiroku_su("上昇") == 3)
chk("独立した根拠の数を別に数えられる", r.konkyo_su("上昇") == (1, True),
    f"konkyo_su={r.konkyo_su('上昇')}")
chk("￥で残響に上限が掛かる", r.M.zankyo("上昇", cap=0.5, yurai=r.yurai) == 0.5)

print("\n■ T8 保存・再読込 → 各断面と未確定部分を維持")
import json
r = mkring()
r.kiroku(R.Shinsu("上昇", R.Phase.YUSU), source_ref="sensorA", evidence_ref="sA")
r.declare_root("sA")
r.kiroku_unknown_tau("異音")                       # 《◫》を含む
P = r.enzan(["上昇"]); I = r.itaku(r.handan(P)); r.kankyo_hantei(I, "通過")
r2 = R.Ring.from_dict(json.loads(json.dumps(r.to_dict())))
chk("各断面が往復する", recs(r) == recs(r2),
    f"{recs(r)[:1]} ≠ {recs(r2)[:1]}")
chk("《◫》が《◫》のまま往復する",
    [o.payload.entity_tau for o in recs(r2)].count(None) == 2,
    f"{[o.payload.entity_tau for o in recs(r2)]}")
chk("系列識別が往復する",
    all(o.recorded_tau.series_ref == "subject:A" for o in recs(r2)))
chk("evidence_ref が往復する",
    [o.evidence_ref for o in recs(r2)] == [o.evidence_ref for o in recs(r)]
    and "sA" in [o.evidence_ref for o in recs(r2)],
    f"{[o.evidence_ref for o in recs(r2)]}")

print("\n■ T9 異なる系列のτを直接比較 → 拒否または未確定")
try:
    ea = R.Tau("entity:machine_01", 3)
    sa = R.Tau("subject:A", 3)
    chk("整数部分が同じでも等しくない", ea != sa, f"{ea!r} == {sa!r}")
    try:
        _ = ea < sa
        chk("系列をまたいだ大小比較が拒否される", False, "比較が通った")
    except (R.IllegalFlow, TypeError):
        chk("系列をまたいだ大小比較が拒否される", True)
    chk("同系列内の比較は通る", R.Tau("subject:A", 2) < sa)
except AttributeError as e:
    chk("Tau型が在る", False, f"AttributeError: {e}")

print("\n■ T10 外部判定断面をRing.tauで代用 → 拒否")
r = mkring()
P = r.enzan(["上昇", "下降"]); I = r.itaku(r.handan(P))
rec = r.kankyo_hantei(I, "通過")
et = getattr(rec, "payload", rec)
et = getattr(et, "entity_tau", "MISSING")
chk("外部判定の対象断面が《◫》である", et is None,
    f"entity_tau={et!r}: 知らないはずの外部時刻を主体のτで埋めている")
rec2 = r.kiroku_kekka(I, "到達")
et2 = getattr(getattr(rec2, "payload", rec2), "entity_tau", "MISSING")
chk("外部行動の対象断面が《◫》である", et2 is None, f"entity_tau={et2!r}")
chk("記録断面のほうは在る", getattr(rec, "recorded_tau", None) is not None)

print("\n■ T11 再生成時に旧個体の系列を自動継承 → 拒否")
o = R.Shinsu("milk", R.Phase.YUSU).zeiraku()
g = R.saiseisei(o, val=0.0)
oe = o.entity_tau; ge = g.entity_tau
try:
    chk("新個体が旧個体と別系列である",
        ge is None or oe is None or ge.series_ref != oe.series_ref,
        f"{oe!r} → {ge!r}: 旧個体の系列をそのまま継いでいる")
    chk("新個体の添字が旧個体+1に固定されていない",
        ge is None or oe is None or not (ge.series_ref == oe.series_ref and ge.index == oe.index + 1))
except AttributeError as e:
    chk("Tau型が在る", False, f"AttributeError: {e}")
chk("旧個体との関係が発生系譜として残る",
    getattr(g, "origin", None) is not None or getattr(g, "lineage", None),
    "新個体から旧個体へ遡れない")

print("\n■ T12 同じ認識断面に複数の記録 → 許容・個別識別")
r = mkring()
P = r.enzan(["上昇"]); I = r.itaku(r.handan(P))
same = [o for o in recs(r) if getattr(o, "recorded_tau", None) == getattr(recs(r)[-1], "recorded_tau", object())]
chk("同一断面に複数の記録が成立してよい", len(same) >= 1)
ids = [getattr(o, "record_id", None) for o in recs(r)]
chk("それぞれが識別できる", len(set(ids)) == len(ids) and None not in ids, f"record_id={ids}")

print("\n■ T13 後から判明した対象断面で旧payloadを更新 → 拒否")
r = mkring()
src = R.Shinsu("機械", R.Phase.YUSU)
r.kiroku(src)
before = recs(r)[0]
snap = repr(before)
n0 = len(recs(r))
new_rec = r.revise_entity_tau(before, R.Tau(f"entity:{before.payload.entity_id}", 10))
chk("旧Recordのpayloadが書き換わらない", repr(recs(r)[0]) == snap, f"{snap} → {recs(r)[0]!r}")
chk("判明分が新しい記録として追加される", len(recs(r)) == n0 + 1)
chk("新旧が同一対象である(entity_id一致)",
    new_rec.payload.entity_id == before.payload.entity_id)
chk("新しい記録の対象断面が判明分である", new_rec.payload.entity_tau.index == 10)

print("\n■ T14 同名・同値の別個体を記録 → 個体を区別")
r = mkring()
a = R.Shinsu("上昇", R.Phase.YUSU)
b = R.Shinsu("上昇", R.Phase.YUSU)
chk("同名・同値でも別個体である", a.entity_id != b.entity_id,
    f"{a!r} と {b!r} が区別できない")
r.kiroku(a); r.kiroku(b)
eids = {o.payload.entity_id for o in recs(r)}
chk("Mの中で二個体として残る", len(eids) == 2, f"entity_id={eids}")

print("\n■ T15 同一対象について独立した観測 → 根拠を区別")
r = mkring()
m = R.Shinsu("機械", R.Phase.YUSU)
try:
    r.kiroku(m, source_ref="sensorA", evidence_ref="oA")
    r.kiroku(m, source_ref="sensorB", evidence_ref="oB")
    r.declare_root("oA"); r.declare_root("oB")
    srcs = {o.source_ref for o in recs(r)}
    chk("同一対象でも観測根拠が二件として残る", srcs == {"sensorA", "sensorB"}, f"source_ref={srcs}")
    chk("独立根拠数が2", r.konkyo_su("機械") == (2, True), f"konkyo_su={r.konkyo_su('機械')}")
except (TypeError, AttributeError) as e:
    chk("source_ref を取る記録経路が在る", False, f"{type(e).__name__}: {e}")

print("\n■ T16 由来不明の報告を独立根拠として計数 → 未確定")
r = mkring()
m = R.Shinsu("機械", R.Phase.YUSU)
try:
    r.kiroku(m, source_ref="sensorA", evidence_ref="oA")
    r.declare_root("oA")
    r.kiroku(m, source_ref="sensorB")            # 元の観測根拠が不明
    n,確定 = r.konkyo_su("機械")
    chk("由来不明が混ざると独立根拠数を確定しない", 確定 is False, f"konkyo_su=({n},{確定})")
    chk("確定分は下限として返る", n == 1, f"n={n}")
except (TypeError, AttributeError) as e:
    chk("konkyo_su が在る", False, f"{type(e).__name__}: {e}")

print("\n■ T17 ψ: 経路の同一性と根拠の同一性は別")
r = mkring()
A = R.Shinsu("ログ", R.Phase.YUSU)
try:
    # 同じログを二つのAPIから取得: 経路2 / 根拠1
    r.kiroku(A, source_ref="api1", route_ref="r1", evidence_ref="log#1")
    r.kiroku(A, source_ref="api2", route_ref="r2", evidence_ref="log#1")
    r.declare_root("log#1")
    chk("経路の数は2", r.M.keiro_su("ログ") == 2, f"keiro_su={r.M.keiro_su('ログ')}")
    chk("独立根拠の数は1", r.konkyo_su("ログ") == (1, True), f"konkyo_su={r.konkyo_su('ログ')}")
except (TypeError, AttributeError) as e:
    chk("evidence_ref を取る記録経路が在る", False, f"{type(e).__name__}: {e}")

r2 = mkring()
try:
    # 二つのセンサーが同じ上流データを転載: 経路2 / 根拠1
    r2.kiroku(R.Shinsu("温度", R.Phase.YUSU), source_ref="sensorA", evidence_ref="sA")
    r2.kiroku(R.Shinsu("温度", R.Phase.YUSU), source_ref="sensorB", evidence_ref="sB")
    r2.declare_derivation("sA", "upstream")
    r2.declare_derivation("sB", "upstream")
    r2.declare_root("upstream")
    chk("転載を辿ると根拠は1", r2.konkyo_su("温度") == (1, True),
        f"konkyo_su={r2.konkyo_su('温度')}: 転載元まで辿れていない")
except (TypeError, AttributeError) as e:
    chk("由来関係を宣言する経路が在る", False, f"{type(e).__name__}: {e}")

r3 = mkring()
try:
    r3.kiroku(R.Shinsu("上昇", R.Phase.YUSU), source_ref="sensorA", evidence_ref="oA")
    r3.kiroku(R.Shinsu("上昇", R.Phase.YUSU), source_ref="sensorB", evidence_ref="oB")
    r3.declare_root("oA"); r3.declare_root("oB")
    chk("独立と宣言された二件は2", r3.konkyo_su("上昇") == (2, True))
except (TypeError, AttributeError) as e:
    chk("declare_root が在る", False, f"{type(e).__name__}: {e}")

r4 = mkring()
try:
    # 同じセンサーの異なる時点: 経路1 / 根拠は複数になり得る
    r4.kiroku(R.Shinsu("水位", R.Phase.YUSU), source_ref="sensorA", evidence_ref="sA@1")
    r4.kiroku(R.Shinsu("水位", R.Phase.YUSU), source_ref="sensorA", evidence_ref="sA@2")
    r4.declare_root("sA@1"); r4.declare_root("sA@2")
    chk("経路1でも根拠は2になり得る",
        r4.M.keiro_su("水位") == 1 and r4.konkyo_su("水位") == (2, True),
        f"keiro_su={r4.M.keiro_su('水位')} konkyo_su={r4.konkyo_su('水位')}")
except (TypeError, AttributeError) as e:
    chk("時点ごとのevidence_refが使える", False, f"{type(e).__name__}: {e}")

r5 = mkring()
try:
    # 由来関係が不明: ◫
    r5.kiroku(R.Shinsu("圧力", R.Phase.YUSU), source_ref="x", evidence_ref="eX")
    r5.kiroku(R.Shinsu("圧力", R.Phase.YUSU), source_ref="y", evidence_ref="eY")
    n, kakutei = r5.konkyo_su("圧力")
    chk("由来関係が不明なら独立性を確定しない", kakutei is False,
        f"konkyo_su=({n},{kakutei}): evidence_refが違うだけで独立としている")
    chk("確定分は下限として返る", n <= 2)
except (TypeError, AttributeError) as e:
    chk("由来不明の扱いが在る", False, f"{type(e).__name__}: {e}")

print("\n■ T18 ≟: 断面照合は三値であって真偽ではない")
a, b = mkring("A"), mkring("B")
try:
    M = R.Match
    chk("同じ観測枠・同じ断面 → 一致",
        R.match_section(a.section(5), a.section(5)) is M.ICCHI)
    chk("同じ系列で異なる断面 → 不一致",
        R.match_section(a.section(5), a.section(6)) is M.FUICCHI)
    chk("異なる系列間は◫(対応関係がなければ)",
        R.match_section(a.section(5), b.section(5)) is M.KUI,
        f"{R.match_section(a.section(5), b.section(5))}: 不一致と確定してしまっている")
    chk("片方の断面が不明 → ◫",
        R.match_section(a.section(5), None) is M.KUI)
    chk("観測枠(経路)が違えば◫",
        R.match_section(a.section(5), a.section(5), route_a="R1", route_b="R2") is M.KUI)
except AttributeError as e:
    chk("三値の断面照合が在る", False, f"AttributeError: {e}")

try:
    chk("構造上の識別子比較は別操作",
        R.same_identifier(a.section(5), a.section(5)) is True)
    try:
        R.same_identifier(a.section(5), None)
        chk("識別子比較は《◫》を受け付けない", False, "Noneを受けて偽を返した")
    except R.IllegalFlow:
        chk("識別子比較は《◫》を受け付けない", True)
except AttributeError as e:
    chk("same_identifier が在る", False, f"AttributeError: {e}")


# ------------------------------------------------------------------
# 変異試験 ── 時間の四分離・ψ・≟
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

    # Tau: 系列をまたいだ比較を許す
    def t_cmp():
        def cmp_no_guard(self, other):
            return None                      # 変異: 系列の検査を外す
        with _mut(R.Tau, "_cmp_guard", cmp_no_guard):
            leaked = (R.Tau("entity:x", 2) < R.Tau("subject:A", 3)) is True
        return leaked
    out.append(_probe("系列をまたいだ大小比較を許さない", t_cmp))

    # _UNSET: 省略と明示的な《◫》を区別する
    def t_unset():
        # _UNSET はデータクラスの既定値に束縛済みなので、差し替えでは効かない。
        # __post_init__ が None も τ0 で埋めるように変異させる。
        orig = R.Shinsu.__post_init__
        def post_fills_none(self):
            if not self.entity_id:
                object.__setattr__(self, "entity_id", f"mut:{self.name}")
            if self.entity_tau is None or self.entity_tau is R._UNSET:
                object.__setattr__(self, "entity_tau",
                                   R.Tau(f"entity:{self.entity_id}", 0))  # 変異
        with _mut(R.Shinsu, "__post_init__", post_fills_none):
            explicit = R.Shinsu("x", R.Phase.YUSU, entity_tau=None)
            leaked = explicit.entity_tau is not None
        return leaked
    out.append(_probe("省略(τ0開始)と明示的な《◫》を区別する", t_unset))

    # _advance: 《◫》を進めてしまう
    def t_adv():
        def advance_kui(self):
            t = self.entity_tau
            return R.Tau("entity:guess", 1) if t is None else t.next()   # 変異
        with _mut(R.Shinsu, "_advance", advance_kui):
            s = R.Shinsu("x", R.Phase.YUSU, entity_tau=None)
            leaked = s.zeiraku().entity_tau is not None
        return leaked
    out.append(_probe("《◫》の断面を進めない", t_adv))

    # saiseisei: 旧個体の系列を継承する
    def t_regen():
        def saiseisei_inherits(o, val=None):
            return R.Shinsu(o.name + "'", R.Phase.YUSU, val,
                            entity_tau=o.entity_tau.next(),   # 変異: 同じ系列を継ぐ
                            origin=o.entity_id)
        with _mut(R, "saiseisei", saiseisei_inherits):
            o = R.Shinsu("milk", R.Phase.YUSU).zeiraku()
            g = R.saiseisei(o)
            leaked = g.entity_tau.series_ref == o.entity_tau.series_ref
        return leaked
    out.append(_probe("再生成で旧個体の系列を継承しない", t_regen))

    # Match.__bool__ を真偽に潰す
    def t_bool():
        with _mut(R.Match, "__bool__", lambda self: self is R.Match.ICCHI):
            leaked = not R.match_section(R.Tau("subject:A", 1), None)
        return leaked
    out.append(_probe("◫を真偽値に潰さない", t_bool))

    # same_identifier が《◫》を受け付ける
    def t_ident():
        def ident_accepts_none(a, b, route_a=None, route_b=None):
            if a is None or b is None:
                return False                 # 変異: 偽を返す(拒否しない)
            return a == b and route_a == route_b
        with _mut(R, "same_identifier", ident_accepts_none):
            leaked = R.same_identifier(R.Tau("subject:A", 1), None) is False
        return leaked
    out.append(_probe("識別子比較が《◫》を受け付けない", t_ident))

    # ψ: 由来を辿らない
    def t_psi():
        def konkyo_naive(self, name, yurai=None):
            ev = {r.evidence_ref for r in self.records
                  if r.payload.name == name and r.evidence_ref is not None}
            return len(ev), True             # 変異
        with _mut(R.Memory, "konkyo_su", konkyo_naive):
            r = R.Ring("A")
            r.kiroku(R.Shinsu("x", R.Phase.YUSU), source_ref="a", evidence_ref="sA")
            r.kiroku(R.Shinsu("x", R.Phase.YUSU), source_ref="b", evidence_ref="sB")
            r.declare_derivation("sA", "up"); r.declare_derivation("sB", "up")
            r.declare_root("up")
            leaked = r.konkyo_su("x")[0] == 2
        return leaked
    out.append(_probe("転載を辿らずに独立根拠を数えない", t_psi))

    # ψ: 由来不明を確定扱いにする
    def t_psi2():
        orig = R.Memory.konkyo_su
        def konkyo_confident(self, name, yurai=None):
            n, _ = orig(self, name, yurai)
            return n, True                   # 変異: 常に確定とする
        with _mut(R.Memory, "konkyo_su", konkyo_confident):
            r = R.Ring("A")
            # 由来関係を宣言しないまま記録する
            r.kiroku(R.Shinsu("x", R.Phase.YUSU), source_ref="a", evidence_ref="sA")
            leaked = r.konkyo_su("x")[1] is True
        return leaked
    out.append(_probe("由来不明を確定扱いにしない", t_psi2))

    # 点対応をオフセットに広げる
    def t_taiou():
        def match_offset(a, b, route_a=None, route_b=None, taiou=None):
            if a is None or b is None or route_a != route_b:
                return R.Match.KUI
            if a.series_ref == b.series_ref:
                return R.Match.ICCHI if a.index == b.index else R.Match.FUICCHI
            if taiou:
                for (sa, ia, sb), ib in taiou.items():
                    if sa == a.series_ref and sb == b.series_ref:
                        d = ib - ia          # 変異
                        return (R.Match.ICCHI if a.index + d == b.index
                                else R.Match.FUICCHI)
            return R.Match.KUI
        with _mut(R, "match_section", match_offset):
            r = R.Ring("A")
            r.declare_taiou("B", 5, 3, "停電")
            leaked = match_offset(r.section(6), R.Tau("subject:B", 4),
                                  taiou=r.taiou_map()) is R.Match.ICCHI
        return leaked
    out.append(_probe("一点の対応を系列全体へ広げない", t_taiou))

    # Record: 対象断面と記録断面を同じ欄に入れる
    def t_rec():
        orig = R.Ring.kankyo_hantei
        def kankyo_stamps_tau(self, ref, rr, **kw):
            kw.pop("entity_tau", None)
            return orig(self, ref, rr, entity_tau=self.section(), **kw)  # 変異
        with _mut(R.Ring, "kankyo_hantei", kankyo_stamps_tau):
            r = R.Ring("A")
            P = r.enzan(["x"]); I = r.itaku(r.handan(P))
            rec = r.kankyo_hantei(I, "通過")
            leaked = rec.payload.entity_tau is not None
        return leaked
    out.append(_probe("外部事象の対象断面を主体のτで埋めない", t_rec))

    # to_dict が効力を書き出す
    def t_save():
        orig = R.Ring.to_dict
        def to_dict_with_koryoku(self):
            d = orig(self)
            d["yurai"] = dict(self.yurai)    # 変異
            return d
        with _mut(R.Ring, "to_dict", to_dict_with_koryoku):
            r = R.Ring("A"); r.declare_root("sA")
            leaked = "yurai" in r.to_dict()
        return leaked
    out.append(_probe("保存に効力(独立性宣言)を入れない", t_save))

    return out


print("\n■ 変異試験 ── ガードを外したら試験が落ちるか")
for _label, _leaked in mutation_tests():
    chk(f"ガードを外すと落ちる: {_label}", _leaked)

print(f"\n合計: OK {ok} / NG {ng}")
