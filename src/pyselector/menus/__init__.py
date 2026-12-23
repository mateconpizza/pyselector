from __future__ import annotations

from importlib import import_module
from pkgutil import iter_modules

from pyselector.menus._registry import REGISTRY
from pyselector.menus._registry import STYLES
from pyselector.menus._registry import Style

# Import every menu module so its @register decorator runs
for module in iter_modules(__path__):
    if not module.name.startswith('_'):
        import_module(f'{__name__}.{module.name}')


def _by_style(style: Style) -> frozenset[str]:
    return frozenset(name for name, s in STYLES.items() if s == style)


PLAIN_MENUS = _by_style('plain')
MARKUP_MENUS = _by_style('markup')
ANSI_MENUS = _by_style('ansi')
SUPPORTED = frozenset(REGISTRY)
