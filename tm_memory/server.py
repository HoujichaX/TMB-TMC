# -*- coding: utf-8 -*-
"""
tm-memory: 時間数学(TM)による、AI向けの「消さない」記録層 (MCPサーバー)

既存の記憶(上書き・削除する辞書)との違い:
  - 消さない:  去ったもの・撤回したものは○として残り、履歴(history)が全部残る
  - 決めない:  食い違う報告は≟(未解決)のまま保持する。平均しない、先着で採用しない
  - 観測者ごと: subject(観測者)ごとに別の記録を持つ。「言及なし」と「否定」を区別する
  - 非合法構文: 去ったものの再発明など、構造上できない操作はエラーにする

保存先: 環境変数 TM_MEMORY_PATH (既定 ~/.tm_memory.json)
"""
from __future__ import annotations
import json, os, tempfile
from pathlib import Path
from typing import Optional
from mcp.server.fastmcp import FastMCP
from tm_state import Store, Phase, TMError, Absence, Meaning

PATH = Path(os.environ.get("TM_MEMORY_PATH", str(Path.home() / ".tm_memory.json")))
mcp = FastMCP("tm-memory")
_PH = {"●": Phase.YUSU, "○": Phase.KYOSU, "◫": Phase.KUI, "⊘": Phase.MU,
       "YUSU": Phase.YUSU, "KYOSU": Phase.KYOSU, "KUI": Phase.KUI, "MU": Phase.MU}


def _load() -> dict[str, Store]:
    if not PATH.exists():
        return {}
    data = json.loads(PATH.read_text(encoding="utf-8"))
    return {k: Store.from_dict(v) for k, v in data["stores"].items()}


def _save(stores: dict[str, Store]) -> None:
    PATH.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(PATH.parent), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"format": "tm_memory/1", "stores": {k: s.to_dict() for k, s in stores.items()}},
                  f, ensure_ascii=False, indent=1)
    os.replace(tmp, PATH)


def _view(e) -> dict:
    return {"name": e.name, "phase": e.phase.value, "meaning": e.meaning.value,
            "absence": e.absence.value, "reading": e.reading, "in_memory": e.in_memory,
            "value": e.value, "reinforcement": e.reinforcement, "reinforcement_cap": e.reinforcement_cap,
            "risk_p": e.risk_p,
            # ○の鎖: 集合として返す。lineage_complete=false は《◫系譜》(祖先が無いのではなく不明)
            "lineage": sorted(e.lineage), "lineage_complete": e.lineage_complete,
            # ▷/◁ の切り出し: 片側だけなら、もう片側は◫(境界が無いのではなく未確定)
            "cuts": sorted({b.label for b in e.boundaries}),
            "last": e.history[-1].note if e.history else ""}


def _do(subject: str, fn) -> dict:
    """読み込み→操作→保存。非合法構文は保存せずエラーを返す(記録は壊さない)。"""
    stores = _load()
    st = stores.setdefault(subject, Store(subject))
    try:
        out = fn(st)
    except TMError as err:
        return {"ok": False, "illegal_operation": str(err)}
    _save(stores)
    return {"ok": True, **(out if isinstance(out, dict) else {})}


# ---------------------------------------------------------------- 書き込み
@mcp.tool()
def tm_invent(name: str, value: Optional[str] = None, subject: str = "default") -> dict:
    """✧ 新しいものを現れさせる(◫→●)。完全無(⊘)からは創れない。Create a new existing thing (◫→●)."""
    return _do(subject, lambda s: _view(s.invent(name, value)))


@mcp.tool()
def tm_record(name: str, note: str = "", subject: str = "default") -> dict:
    """〔〕 出来事を記録だけする(意味は付けない)。既にあるものへは、履歴にメモが追記される。Record without assigning meaning."""
    return _do(subject, lambda s: _view(s.record(name, note)))


@mcp.tool()
def tm_recede(name: str, note: str = "", subject: str = "default") -> dict:
    """↻ 去らせる/撤回する(●→○)。消えるのではなく、履歴を持ったまま○として残る。Retire without deleting (●→○)."""
    return _do(subject, lambda s: _view(s.recede(name, note)))


@mcp.tool()
def tm_echo(name: str, new_name: str, value: Optional[str] = None, subject: str = "default") -> dict:
    """↺ ○から、似て非なる新しい●を生む(元のものそのものではない)。Revive as a NEW entity, not the same one."""
    return _do(subject, lambda s: _view(s.echo(name, new_name, value)))


@mcp.tool()
def tm_observe(name: str, reading: str = "", subject: str = "default") -> dict:
    """＊ これに意味が付いた(注目に値する)ことを記録し、その『読み』を残す。Mark as significant with a reading."""
    return _do(subject, lambda s: _view(s.observe(name, reading or None)))


@mcp.tool()
def tm_remember(name: str, subject: str = "default") -> dict:
    """M 記憶として残す。以後それを↺で戻すと、最初から＊で現れる。Mark as remembered."""
    return _do(subject, lambda s: _view(s.remember(name)))


@mcp.tool()
def tm_attend(name: str, subject: str = "default") -> dict:
    """⊚ 注視する。＊が？(希薄化)へ薄れるのを止める。Attend: keeps significance from fading."""
    return _do(subject, lambda s: _view(s.attend(name)))


@mcp.tool()
def tm_tick(dilution_threshold: int = 3, subject: str = "default") -> dict:
    """時間を1刻み進める。注視されないまま閾値を超えた＊は？へ薄れる。Advance time; unattended ＊ fade to ？."""
    return _do(subject, lambda s: (s.tick(dilution_threshold), {"ticked": True})[1])


@mcp.tool()
def tm_cap_reinforcement(name: str, cap: int, subject: str = "default") -> dict:
    """￥ 同じものへの確信強化(tm_observeの連打)に上限を設ける。上限を超えた分は履歴には残るが、
    読み(reading)は更新されない。AIが自分自身の過去の発言を繰り返し参照して、根拠なく
    確信度だけが増幅し続けるのを止めるためのもの。"""
    return _do(subject, lambda s: _view(s.cap_reinforcement(name, cap)))


@mcp.tool()
def tm_flag_risk(name: str, p: float, note: str = "", subject: str = "default") -> dict:
    """@ まだ起きていない外部リスクを、確率p(0<p<1)で先に登録する。『既に起きた事実についての
    食い違う報告』(tm_report)とは別に、『まだ起きていない、起きるかもしれない外部要因』を持つための
    もの(外部APIの仕様変更、依存ライブラリの廃止予定、担当者の異動予定など)。"""
    return _do(subject, lambda s: _view(s.flag_risk(name, p, note)))


@mcp.tool()
def tm_materialize_risk(name: str, note: str = "", subject: str = "default") -> dict:
    """@ 登録していたリスクが実際に起きた(p=1の外生イベントになった)ことを記録する。
    系内の推論から生成されたのではなく、外から割り込んだ事実として扱う。"""
    return _do(subject, lambda s: _view(s.materialize_risk(name, note)))


@mcp.tool()
def tm_report(name: str, source: str, phase: str, confidence: float, subject: str = "default") -> dict:
    """≟ ある情報源からの主張を『仮説として』預かる。phaseは ●○◫⊘ のいずれか、confidenceは0〜1。
    即採用しない。tm_resolveで比較する。Hold a claim from a source without adopting it."""
    if phase not in _PH:
        return {"ok": False, "illegal_operation": f"phaseは ●○◫⊘ のいずれか: {phase}"}
    return _do(subject, lambda s: (s.report(name, source, _PH[phase], confidence), {"pending": True})[1])


@mcp.tool()
def tm_resolve(name: str, margin: float = 0.2, subject: str = "default") -> dict:
    """≟ 預かった主張を比べる。確信の差がmargin未満なら決着させず未解決のまま保持する(平均しない)。
    差があれば最有力を採用し、却下した出典も履歴に残す。"""
    def f(s):
        r = s.resolve(name, margin)
        return {"resolved": r is not None, "phase": r.value if r else None, **_view(s.get(name))}
    return _do(subject, f)


@mcp.tool()
def tm_seal(name: str, hard: bool, reason: str = "", subject: str = "default") -> dict:
    """@ アクセス不能にする。hard=false: 軟い不在(待てば/直せば戻る)。hard=true: 硬い不在⊘(自力では戻せない)。"""
    return _do(subject, lambda s: _view(s.seal(name, hard, reason)))


@mcp.tool()
def tm_unseal(name: str, value: Optional[str] = None, subject: str = "default") -> dict:
    """軟い不在を解消する。硬い不在⊘はここでは戻せない(エラーになる)。"""
    return _do(subject, lambda s: _view(s.unseal(name, value)))


@mcp.tool()
def tm_chapter(label: str, subject: str = "default") -> dict:
    """ここから先の履歴を、この章・場面・セッションとして区切る。"""
    return _do(subject, lambda s: (s.begin_chapter(label), {"chapter": label})[1])


@mcp.tool()
def tm_begin_event(name: str, label: str, note: str = "", at: float | None = None,
                   subject: str = "default") -> dict:
    """▷ ある対象について、一つの切り出しの『開始境界』を指定する。
    対象の発生・生成を意味しない——既に●として観測されているものに、どこからを一件と見るかを付ける。
    同じ対象に、別のlabelで何通りでも切り出せる(粒度は用途ごとに変えてよい)。
    at は『対象の境界断面』τ₁(unix秒)。省略すると《◫》——指定はしたが、どの断面かは未確定。
    『境界を指定した断面』τ₂ は常に別に記録される。過去の開始を後から特定した場合、
    at を渡さないと、当時から認識されていたのか後から判明したのかが区別できなくなる。
    Mark the START boundary of one cut; does NOT create or change the target."""
    return _do(subject, lambda s: _view(s.begin_event(name, label, note, at)))


@mcp.tool()
def tm_end_event(name: str, label: str, note: str = "", at: float | None = None,
                 subject: str = "default") -> dict:
    """◁ ある対象について、一つの切り出しの『終了境界』を指定する。
    対象の消滅・○化を意味しない。▷が無くても指定できる(終了だけを観測した場合、開始境界は◫のまま)。
    at は『対象の境界断面』τ₁(unix秒)。省略すると《◫》。τ₂ は常に別に記録される。
    Mark the END boundary of one cut; independent of the start boundary."""
    return _do(subject, lambda s: _view(s.end_event(name, label, note, at)))


@mcp.tool()
def tm_cuts(name: str, subject: str = "default") -> dict:
    """ある対象に付いた切り出しを、labelごとに返す。片側しか無い切り出しは、
    もう片側が◫(境界が無いのではなく、観測していない)。
    各側は二つの断面を持つ: tau1=対象の境界断面(nullなら《◫》)、tau2=境界を指定した断面。
    marked_both は両側が指定されたか、range_known は加えて両側のτ₁が確定したか。
    tau2 > tau1 なら事後の特定、tau2 < tau1 なら予告である。"""
    st = _load().get(subject)
    if st is None or name not in st._entities:
        return {"found": False, "note": "このsubjectは、それを観測していない(言及なし)"}
    cuts = st.cuts(name)
    return {"found": True, "name": name, "cuts": {
        lb: {"begin": None if c["▷"] is None else {"tau1": c["▷"]["τ1"], "tau2": c["▷"]["τ2"]},
             "end": None if c["◁"] is None else {"tau1": c["◁"]["τ1"], "tau2": c["◁"]["τ2"]},
             "marked_both": c["marked_both"],
             "range_known": c["range_known"], "observer": c["observer"]}
        for lb, c in cuts.items()}}


@mcp.tool()
def tm_lineage(name: str, subject: str = "default") -> dict:
    """○の鎖(系譜)を集合として返し、その件数をLayer1の数値へ翻訳する。
    件数は集合の表現であって、集合の代替物ではない。complete=false のときは、
    返した件数は下限であって総数ではない(《◫系譜》——遡れないのではなく、分からない)。"""
    st = _load().get(subject)
    if st is None or name not in st._entities:
        return {"found": False, "note": "このsubjectは、それを観測していない(言及なし)"}
    lin, complete = st.lineage(name)
    n, _ = st.lineage_count(name)
    return {"found": True, "name": name, "lineage": sorted(lin),
            "count": n, "complete": complete,
            "note": "" if complete else "countは下限。系譜の全体は未確定(◫)"}


# ---------------------------------------------------------------- 読み出し(保存はしない)
@mcp.tool()
def tm_query(subject: str = "default", phase: Optional[str] = None, name_contains: Optional[str] = None,
             unresolved_only: bool = False) -> dict:
    """記録の一覧。phaseで●○◫⊘を絞れる。unresolved_only=trueで、決着していない≟だけ返す。"""
    st = _load().get(subject)
    if st is None:
        return {"subject": subject, "entities": [], "unresolved": []}
    unresolved = [{"name": n, "claims": {src: {"phase": p.value, "confidence": c} for src, (p, c) in b.items()}}
                  for n, b in st._pending.items() if b]
    if unresolved_only:
        return {"subject": subject, "unresolved": unresolved}
    ents = [_view(e) for e in st._entities.values()
            if (phase is None or e.phase == _PH.get(phase)) and (not name_contains or name_contains in e.name)]
    return {"subject": subject, "entities": ents, "unresolved": unresolved}


@mcp.tool()
def tm_history(name: str, subject: str = "default") -> dict:
    """あるものの履歴を全部返す(削除は一切されていない)。理由・却下された主張・撤回の経緯がここにある。"""
    st = _load().get(subject)
    e = st._entities.get(name) if st else None
    if e is None:
        return {"found": False, "note": "このsubjectは、それを観測していない(言及なし)"}
    return {"found": True, **_view(e), "history": [
        {"op": h.op, "note": h.note, "from": h.from_phase.value if h.from_phase else None,
         "to": h.to_phase.value if h.to_phase else None} for h in e.history]}


@mcp.tool()
def tm_diff(name: str, subjects: list[str]) -> dict:
    """同じものを、複数の観測者(subject)がどう持っているか並べる。混ぜない・平均しない。
    『言及なし』(その観測者は観測していない)と『否定』(⊘/○)は別。"""
    stores = _load()
    out = {}
    for sub in subjects:
        st = stores.get(sub)
        e = st._entities.get(name) if st else None
        out[sub] = _view(e) if e else {"state": "言及なし(未観測)"}
    return {"name": name, "by_subject": out}


if __name__ == "__main__":
    mcp.run()
