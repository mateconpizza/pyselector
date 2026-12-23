# pyselector/_registry.py

from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Literal
from typing import TypeVar

if TYPE_CHECKING:
    from collections.abc import Callable

    from pyselector.interfaces import MenuInterface

Style = Literal['plain', 'markup', 'ansi']
T = TypeVar('T', bound='type[MenuInterface]')

REGISTRY: dict[str, type[MenuInterface]] = {}
STYLES: dict[str, Style] = {}


def register(name: str, style: Style = 'plain') -> Callable[[T], T]:
    def decorator(cls: T) -> T:
        if name in REGISTRY:
            err = f'menu {name!r} already registered'
            raise ValueError(err)
        REGISTRY[name] = cls
        STYLES[name] = style
        return cls

    return decorator
