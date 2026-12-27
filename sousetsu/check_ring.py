"""Ring の四つの不変量に対する異常系試験。

  I1  候補の選択     ↛ 外在要求の成立
  I2  外在要求の成立 ↛ 行動結果の成立
  I3  環境判定の通過 ↛ 行動の成功
  I4  観測結果の到達 ↛ 過去の判断の書き換え

どれも「Aが成り立ってもBは成り立たない」という形をしている。
試験は、Bが勝手に成立していないことを確かめる。
"""
import sys, copy
sys.path.insert(0, ".")
import ring_engine as R

ok = ng = 0
def chk(label, cond, detail=""):
    global ok, ng
    if cond: ok += 1; print(f"  OK  {label}")
    else:    ng += 1; print(f"  NG  {label}" + (f"\n        {detail}" if detail else ""))

def build():
    r = R.Ring("A")
    for sref in ("sensorA", "sensorB", "sensorC"):
        r.kiroku(R.Shinsu("上昇", R.Phase.YUSU), source_ref=sref, evidence_ref=sref)
        r.declare_root(sref)
    return r, r.enzan(["上昇", "下降", "待機"], bias_from="上昇")

print("■ I1 候補の選択 ↛ 外在要求の成立")
r, P = build()
try:
    h = r.handan(P)
    chk("②判断は●を作らない", h.payload.phase is R.Phase.KYOSU,
        f"判断が {h.payload.phase.value} で返った。選択それ自体が実存になっている")
    chk("②判断の名前が行動名そのものではない", h.payload.name != "上昇",
        f"name={h.payload.name!r}: 判断と行動が同名では、記録上どちらが起きたか読めない")
    chk("②判断だけでは外在要求が無い", not r.gaizai,
        f"gaizai={r.gaizai}: 判断しただけで委託が立っている")
except AttributeError as e:
    chk("Ring.handan が在る", False, f"AttributeError: {e}")

print("\n■ I2 外在要求の成立 ↛ 行動結果の成立")
r, P = build()
try:
    h = r.handan(P)
    I = r.itaku(h)
    chk("①委託は●委託であって●行動ではない", I.name.startswith("委託"),
        f"name={I.name!r}: 委託が行動そのものとして立っている")
    chk("委託と同時に結果は《◫》", r.outcome(I) is None,
        f"outcome={r.outcome(I)!r}: 委託しただけで結果が確定している")
    chk("行動結果はまだ M に無い", not any(o.name.startswith("行動") for o in r.M.payloads()),
        "委託しただけで行動が記録されている")
except AttributeError as e:
    chk("Ring.itaku が在る", False, f"AttributeError: {e}")

print("\n■ I3 環境判定の通過 ↛ 行動の成功")
r, P = build()
try:
    I = r.itaku(r.handan(P))
    r.kankyo_hantei(I, "通過")
    chk("通過しても行動結果は《◫》のまま", r.koudou_kekka(I) is None,
        f"koudou_kekka={r.koudou_kekka(I)!r}: 環境が通したことが成功にされている")
    chk("○環境判定 と ○行動 が別の記録", 
        any(o.name.startswith("環境判定") for o in r.M.payloads())
        and not any(o.name.startswith("行動") for o in r.M.payloads()),
        "五履歴の非圧縮: ○環境判定 ≠ ○行動")
    r2, P2 = build()
    I2 = r2.itaku(r2.handan(P2))
    r2.kankyo_hantei(I2, "拒否")
    chk("拒否は○環境拒否であって○主体拒否ではない",
        any("環境" in o.name for o in r2.M.payloads())
        and not any("主体拒否" in o.name for o in r2.M.payloads()))
except AttributeError as e:
    chk("Ring.kankyo_hantei が在る", False, f"AttributeError: {e}")

print("\n■ I4 観測結果の到達 ↛ 過去の判断の書き換え")
r, P = build()
try:
    h = r.handan(P)
    I = r.itaku(h)
    before = [repr(o) for o in r.M.records]
    r.kankyo_hantei(I, "通過")
    r.kiroku_kekka(I, "失敗", note="動かなかった")
    after = [repr(o) for o in r.M.records]
    chk("既存の記録が一つも書き換わっていない", after[:len(before)] == before,
        f"先頭{len(before)}件が変化した")
    chk("結果は追記として入った", len(after) > len(before))
    chk("○判断の内容が結果で上書きされていない",
        all("失敗" not in n for n in after[:len(before)]))
except AttributeError as e:
    chk("Ring.kiroku_kekka が在る", False, f"AttributeError: {e}")


# ------------------------------------------------------------------
# 変異試験 ── ①の三段分割の四つの不変量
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

    # I1 候補の選択 ↛ 外在要求の成立
    def i1():
        def handan_itakus(self, P, policy=None):
            policy = policy or (lambda d: max(d, key=d.get))
            a = policy(P.dist)
            self.advance()
            h = R.Shinsu(f"判断({a})", R.Phase.KYOSU, val=a,
                         entity_tau=self.section())
            rec = self._rec(h, source_ref=f"subject:{self.subject_ref}")
            I = f"{self.subject_ref}/I{len(self.gaizai)+1}:{a}"
            self.gaizai[I] = {"shinsu": None, "env": None, "kekka": None}  # 変異
            return rec
        with _mut(R.Ring, "handan", handan_itakus):
            r, P = build()
            r.handan(P)
            leaked = bool(r.gaizai)
        return leaked
    out.append(_probe("②判断だけで外在要求を立てない", i1))

    # I2 外在要求の成立 ↛ 行動結果の成立
    def i2():
        orig = R.Ring.itaku
        def itaku_succeeds(self, h):
            it = orig(self, h)
            I = self._I(it)
            self.gaizai[I]["kekka"] = "到達"        # 変異: 委託で結果を埋める
            return it
        with _mut(R.Ring, "itaku", itaku_succeeds):
            r, P = build()
            I = r.itaku(r.handan(P))
            leaked = r.koudou_kekka(I) is not None
        return leaked
    out.append(_probe("①外在要求だけで行動結果を立てない", i2))

    # I3 環境判定の通過 ↛ 行動の成功
    def i3():
        orig = R.Ring.kankyo_hantei
        def kankyo_succeeds(self, ref, rr, **kw):
            rec = orig(self, ref, rr, **kw)
            if rr == "通過":
                self.gaizai[self._I(ref)]["kekka"] = "成功"   # 変異
            return rec
        with _mut(R.Ring, "kankyo_hantei", kankyo_succeeds):
            r, P = build()
            I = r.itaku(r.handan(P))
            r.kankyo_hantei(I, "通過")
            leaked = r.koudou_kekka(I) is not None
        return leaked
    out.append(_probe("環境判定の通過から行動の成功を立てない", i3))

    # I4 観測結果の到達 ↛ 過去の判断の書き換え
    def i4():
        r, P = build()
        I = r.itaku(r.handan(P))
        snap = [repr(x) for x in r.M.records]
        r.kankyo_hantei(I, "通過")
        # 変異: 結果の到達で過去の記録を差し替える
        for i, rec in enumerate(r.M.records):
            if rec.payload.name.startswith("判断("):
                r.M.records[i] = R.Record(
                    record_id=rec.record_id, subject_ref=rec.subject_ref,
                    recorded_tau=rec.recorded_tau, record_seq=rec.record_seq,
                    payload=R.Shinsu(rec.payload.name, rec.payload.phase,
                                     val="(変異)", entity_tau=rec.payload.entity_tau,
                                     entity_id=rec.payload.entity_id),
                    source_ref=rec.source_ref)
        return [repr(x) for x in r.M.records][:len(snap)] != snap
    out.append(_probe("結果の到達で過去の判断を書き換えない", i4))

    # 旧① が実存を直接返す形に戻す
    def i5():
        def meirei_returns(self, P):
            choice = max(P.dist, key=P.dist.get)     # 変異: 旧実装に戻す
            self.advance()
            return R.Shinsu(choice, R.Phase.YUSU, entity_tau=self.section())
        with _mut(R.Ring, "meirei", meirei_returns):
            r, P = build()
            leaked = r.meirei(P).phase is R.Phase.YUSU
        return leaked
    out.append(_probe("①命令が実存を直接生成しない(Root(①))", i5))

    return out


print("\n■ 変異試験 ── ガードを外したら試験が落ちるか")
for _label, _leaked in mutation_tests():
    chk(f"ガードを外すと落ちる: {_label}", _leaked)

print(f"\n合計: OK {ok} / NG {ng}")
