"""変異試験の共通ヘルパ。

ガードを意図的に外して、対応する試験が落ちることを確かめる。落ちなければ、
その試験は何も検査していない——N項目が通ったことと、N項目が意図した性質を
検査していることは別である。ここにも「通過 ↛ 成立」が効く。

不変量が二箇所以上で守られていることがある(多層防御)。その場合、一段外した
だけでは漏れないので、

    [多層] 一段外しても漏れない        …… not leaked を期待する項目
    二段目も外すと漏れる               …… leaked を期待する項目

の二段構成にして、試験がどのガードを押さえているかを明示する。
"""

from __future__ import annotations
import contextlib
from typing import Any, Callable


@contextlib.contextmanager
def mutate(target: Any, attr: str, replacement: Any):
    """属性を差し替えて、必ず戻す。"""
    orig = getattr(target, attr)
    setattr(target, attr, replacement)
    try:
        yield orig
    finally:
        setattr(target, attr, orig)


@contextlib.contextmanager
def mutate_global(ns: dict, name: str, replacement: Any):
    """モジュールのグローバルを差し替えて、必ず戻す。"""
    orig = ns[name]
    ns[name] = replacement
    try:
        yield orig
    finally:
        ns[name] = orig


def probe(label: str, body: Callable[[], bool], *,
          expect_leak: bool = True) -> tuple[str, bool]:
    """一件の変異を試す。

    body は『漏れたか』を返す。expect_leak=False は多層防御の確認項目で、
    漏れないことを期待する。
    返り値は (ラベル, 試験が成立したか)。
    """
    try:
        leaked = bool(body())
    except Exception as e:
        # 変異によって別のガードが例外で止めた。その場合は漏れていない。
        leaked = False
        label = f"{label} [別のガードが {type(e).__name__} で止めた]"
    return (label, (not leaked) if not expect_leak else leaked)
