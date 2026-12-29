# pyselector/menu/bemenu.py

from __future__ import annotations

import logging
import shlex
from typing import TYPE_CHECKING
from typing import Any
from typing import TypeVar

from pyselector import constants
from pyselector.interfaces import Arg
from pyselector.menus import dmenu
from pyselector.menus._registry import register

if TYPE_CHECKING:
    from collections.abc import Callable


log = logging.getLogger(__name__)

T = TypeVar('T')
HOMEPAGE_BEMENU = 'https://github.com/Cloudef/bemenu'

SUPPORTED_ARGS: dict[str, Arg] = {
    'name': Arg('bemenu', 'bemenu', str),
    'url': Arg('url', HOMEPAGE_BEMENU, str),
    'prompt': Arg('-p', 'defines the prompt text to be displayed', str),
    'lines': Arg('-l', 'number of lines displayed vertically', int),
    'bottom': Arg('-b', 'places the menu at the bottom of the screen', bool),
    'selected_index': Arg('--index', 'automatically selects the item at the given index', int),
    'fn': Arg('--fn', 'defines the font used', str),
    'tb': Arg('--tb', 'defines the title background color', str),
    'tf': Arg('--tf', 'defines the title foreground color', str),
    'fb': Arg('--fb', 'defines the filter background color', str),
    'ff': Arg('--ff', 'defines the filter foreground color', str),
    'cb': Arg('--cb', 'defines the cursor background color', str),
    'cf': Arg('--cf', 'defines the cursor foreground color', str),
    'nb': Arg('--nb', 'defines the normal background color', str),
    'nf': Arg('--nf', 'defines the normal foreground color', str),
    'hb': Arg('--hb', 'defines the highlighted background color', str),
    'hf': Arg('--hf', 'defines the highlighted foreground color', str),
    'fbb': Arg('--fbb', 'defines the feedback background color', str),
    'fbf': Arg('--fbf', 'defines the feedback foreground color', str),
    'sb': Arg('--sb', 'defines the selected background color', str),
    'sf': Arg('--sf', 'defines the selected foreground color', str),
    'ab': Arg('--ab', 'defines the alternating background color', str),
    'af': Arg('--af', 'defines the alternating foreground color', str),
    'scb': Arg('--scb', 'defines the scrollbar background color', str),
    'scf': Arg('--scf', 'defines the scrollbar foreground color', str),
    'bdr': Arg('--bdr', 'defines the border color', str),
}


@register('bemenu')
class Bemenu(dmenu.Dmenu):
    def __init__(self, runner: Callable[..., Any] | None = None) -> None:
        super().__init__(runner)
        self.name = 'bemenu'
        self.command = 'bemenu'
        self.url = HOMEPAGE_BEMENU

    def _build_args(
        self,
        case_sensitive: bool = False,
        multi_select: bool = False,
        prompt: str = constants.PROMPT,
        **kwargs,
    ) -> list[str]:
        self.keybind.clear()

        args = shlex.split(self.command)
        args.extend(['-p', prompt])

        if kwargs.get('lines'):
            args.extend(['-l', str(kwargs.pop('lines'))])

        if kwargs.get('bottom'):
            args.append('-b')

        if not case_sensitive:
            args.append('-i')

        args.extend(self._build_fonts_and_ui(kwargs))

        if multi_select:
            log.debug('not supported in bemenu: %s', 'multi-select')

        selected_index = kwargs.pop('selected_index', 0)
        args.extend(['--index', str(selected_index)])

        for arg, value in kwargs.items():
            log.debug("'%s=%s' not supported in '%s'", arg, value, self.name)

        return args

    def _build_fonts_and_ui(self, kwargs: dict[str, Any]) -> list[str]:
        options = (
            'fn',
            'tb',
            'tf',
            'fb',
            'ff',
            'cb',
            'cf',
            'nb',
            'nf',
            'hb',
            'hf',
            'fbb',
            'fbf',
            'sb',
            'sf',
            'ab',
            'af',
            'scb',
            'scf',
            'bdr',
        )
        args: list[str] = []

        for key in options:
            if value := kwargs.pop(key, None):
                args.extend([f'--{key}', str(value)])

        return args

    def supported(self) -> str:
        return '\n'.join(f'{k:<10} {v.type.__name__.upper():<5} {v.help}' for k, v in SUPPORTED_ARGS.items())
