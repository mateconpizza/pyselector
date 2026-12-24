# dmenu.py
from __future__ import annotations

import logging
import shlex
from functools import cached_property
from typing import TYPE_CHECKING
from typing import Any
from typing import TypeVar

from pyselector import constants
from pyselector import helpers
from pyselector.colors import ColorMode
from pyselector.interfaces import Arg
from pyselector.key_manager import KeyManager
from pyselector.menus._registry import register

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from pyselector.interfaces import PromptReturn

log = logging.getLogger(__name__)

T = TypeVar('T')
HOMEPAGE_DMENU = 'https://tools.suckless.org/dmenu'

SUPPORTED_ARGS: dict[str, Arg] = {
    'name': Arg('dmenu', 'dmenu', str),
    'url': Arg('url', HOMEPAGE_DMENU, str),
    'prompt': Arg('-p', 'defines the prompt to be displayed to the left of the input field', str),
    'lines': Arg('lines', 'dmenu lists items vertically, with the given number of lines', int),
    'bottom': Arg('bottom', 'dmenu appears at the bottom of the screen', bool),
    'fn': Arg('fn', 'defines the font or font set used', str),
    'nb': Arg('nb', 'defines the normal background color', str),
    'nf': Arg('nf', 'defines the normal foreground color', str),
    'sb': Arg('sb', 'defines the selected background color', str),
    'sf': Arg('sf', 'defines the selected foreground color', str),
    '-n': Arg('n', 'preselected item starting from 0', str),
}


@register('dmenu')
class Dmenu:
    def __init__(self, runner: Callable[..., Any] | None = None) -> None:
        self.name = 'dmenu'
        self.url = HOMEPAGE_DMENU
        self.keybind = KeyManager()
        self._runner = runner if runner is not None else helpers.run
        self.color_mode = ColorMode.NONE

    @property
    def command(self) -> str:
        return helpers.check_command(self.name, self.url)

    def _build_fonts_and_ui(self, kwargs: dict[str, Any]) -> list[str]:
        fonts_and_ui: list[str] = []

        if kwargs.get('fn'):
            fonts_and_ui.extend(['-fn', kwargs.pop('fn')])

        if kwargs.get('nb'):
            fonts_and_ui.extend(['-nb', kwargs.pop('nb')])

        if kwargs.get('nf'):
            fonts_and_ui.extend(['-nf', kwargs.pop('nf')])

        if kwargs.get('sb'):
            fonts_and_ui.extend(['-sb', kwargs.pop('sb')])

        if kwargs.get('sf'):
            fonts_and_ui.extend(['-sf', kwargs.pop('sf')])

        return fonts_and_ui

    def _build_args(
        self,
        case_sensitive: bool = False,
        multi_select: bool = False,
        prompt: str = constants.PROMPT,
        **kwargs,
    ) -> list[str]:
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
            log.debug('not supported in dmenu: %s', 'multi-select')

        for key in self.keybind.current:
            log.debug('key=%s not supported in dmenu', key)

        selected_index = kwargs.pop('selected_index', 0)
        if self.supports_preselect:
            args.extend(['-n', str(selected_index)])
        elif selected_index:
            log.debug('ignoring selected_index: dmenu does not support preselect')

        if kwargs:
            for arg, value in kwargs.items():
                log.debug("'%s=%s' not supported", arg, value)

        self.keybind.clear()

        return args

    def input(self, prompt: str = constants.PROMPT, **kwargs) -> str | None:
        args = self._build_args(prompt=prompt, input=True, **kwargs)
        selected, _ = self._runner(args, [], lambda: None)
        return selected

    def select(
        self,
        items: Sequence[T],
        case_sensitive: bool = False,
        prompt: str = constants.PROMPT,
        preprocessor: Callable[[T], Any] = str,
        **kwargs,
    ) -> PromptReturn[T]:
        selected, code = self.select_many(items, case_sensitive, prompt, preprocessor, **kwargs)
        return (selected[0] if selected else None), code

    def select_many(
        self,
        items: Sequence[T],
        case_sensitive: bool = False,
        prompt: str = constants.PROMPT,
        preprocessor: Callable[[T], Any] = str,
        **kwargs,
    ) -> tuple[list[T], int]:
        """Ctrl+Return marks an item, Return confirms the last one."""
        helpers.check_type(items)

        args = self._build_args(case_sensitive, False, prompt, **kwargs)
        lines, lookup = self._prepare(items, preprocessor)
        output, code = self._runner(args, lines, str)

        if not output or code == constants.UserCancel(1):
            return [], code

        # dict.fromkeys drops repeated picks and keeps their order
        selected = [lookup[line] for line in dict.fromkeys(output.splitlines()) if line in lookup]

        if not selected:  # user typed text that isn't a row
            log.debug('result is empty')
            return [], constants.UserCancel(1)

        return selected, code

    def _prepare(self, items: Sequence[T], preprocessor: Callable[..., Any]) -> tuple[list[str], dict[str, T]]:
        lines: list[str] = []
        lookup: dict[str, T] = {}
        for item in items:
            text = str(preprocessor(item))
            line, n = text, 1
            while line in lookup:  # duplicate (or collides with an earlier suffix)
                n += 1
                line = f'{text} ({n})'
            lines.append(line)
            lookup[line] = item
        return lines, lookup

    def confirm(
        self,
        question: str,
        options: Sequence[str] = ('Yes', 'No'),
        confirm_opts: Sequence[str] = ('Yes',),
        **kwargs,
    ) -> bool:
        selected, _ = self.select(items=options, prompt=question, **kwargs)
        if not selected:
            return False
        return selected in confirm_opts

    @cached_property
    def supports_preselect(self) -> bool:
        # https://tools.suckless.org/dmenu/patches/preselect/
        args = [
            *shlex.split(self.command),
            '-n',
            '0',
            '-v',
        ]

        try:
            _, code = self._runner(args, [], str, quiet=True)
        except OSError as exc:
            log.debug('failed to detect dmenu preselect support: %s', exc)
            return False

        supported = code == 0
        log.debug('dmenu preselect supported: %s', supported)
        return supported

    def supported(self) -> str:
        return '\n'.join(f'{k:<10} {v.type.__name__.upper():<5} {v.help}' for k, v in SUPPORTED_ARGS.items())
