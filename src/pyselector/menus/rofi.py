# menus.rofi.py
from __future__ import annotations

import logging
import shlex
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
HOMEPAGE_ROFI = 'https://github.com/davatorium/rofi'
ROFI_RETURN_CODE_START = 10

LOCATION = {
    'upper-left': 1,
    'left': 8,
    'bottom-left': 7,
    'upper-center': 2,
    'center': 0,
    'bottom-center': 6,
    'upper-right': 3,
    'right': 4,
    'bottom-right': 5,
}

SUPPORTED_ARGS = {
    'name': Arg('rofi', 'rofi', str),
    'url': Arg('', HOMEPAGE_ROFI, str),
    'markup': Arg('-markup-rows', 'enable markup in rows', bool),
    'prompt': Arg('-p', 'set prompt', str),
    'lines': Arg('-l', 'set number of lines', int),
    'mesg': Arg('-mesg', 'set message', str),
    'location': Arg('-location', f'Specify where the window should be located. {tuple(LOCATION.keys())}', int),
    'width': Arg('-width', 'set width in percentage', str),
    'height': Arg('-height', 'set height in percentage', str),
    'theme': Arg('-theme', 'Path to the new theme file format. This overrides the old theme settings', str),
    'filter': Arg('-filter', 'Filter the list by setting text in input bar to filter', str),
}


def location(direction: str = 'center') -> str:
    """
    Specify where the window should be located. The numbers map to the
    following locations on screen:

        1 2 3
        8 0 4
        7 6 5

    Default: 0
    """
    try:
        return str(LOCATION[direction])
    except KeyError as e:
        msg = 'location %s not found.\nchosse from %s'
        raise KeyError(msg, e, list(LOCATION.keys())) from e


@register('rofi', style='markup')
class Rofi:
    """
    A Python wrapper for the rofi application, which provides a simple and
    efficient way to display a list of items for user selection.

    This class provides a convenient interface for building and executing rofi commands,
    allowing customization of various settings such as case sensitivity, multi-select,
    prompt message, and more

    Methods:
        select(items=None, case_sensitive=False, multi_select=False, prompt="PySelector> ", **kwargs):
        Displays a rofi selection window with the specified items and settings,
        returns the selected item(s) and return code.
    """

    def __init__(self, runner: Callable[..., PromptReturn] | None = None) -> None:
        self.name = 'rofi'
        self.url = HOMEPAGE_ROFI
        self.keybind = KeyManager()
        self.keybind.code_count = ROFI_RETURN_CODE_START
        self._runner = runner if runner is not None else helpers.run
        self.color_mode = ColorMode.PANGO

    @property
    def command(self) -> str:
        return helpers.check_command(self.name, self.url)

    def _build_dimensions(self, kwargs) -> list[str]:
        dimensions: list[str] = []
        w = kwargs.pop('width', None)
        h = kwargs.pop('height', None)

        if not w and not h:
            return dimensions

        if w:
            dimensions.append(f'width: {w};')
        if h:
            dimensions.append(f'height: {h};')

        return shlex.split("-theme-str 'window {" + ' '.join(dimensions) + "}'")

    def _build_mesg(self, kwargs) -> list[str]:
        messages: list[str] = []
        m = kwargs.pop('mesg', None)

        if m:
            messages.extend(shlex.split(shlex.quote(m)))

        for key in self.keybind.current:
            if not key.hidden:
                messages.append(f'{constants.BULLET} Use <{key.bind}> {key.description}')

        if len(messages) == 0:
            return messages

        result = '\n'.join(messages)
        return shlex.split(f'-mesg {shlex.quote(result)}')

    def _build_title_markup(self, kwargs) -> list[str]:
        markup = 'true' if kwargs.pop('title_markup', False) else 'false'
        return shlex.split(f"-theme-str 'textbox {{ markup: {markup};}}'")

    def _build_keybinds(self, args: list[str]) -> None:
        if len(self.keybind.current) == 0:
            return

        for key in self.keybind.current:
            args.extend(shlex.split(f'-kb-custom-{key.id} {key.bind}'))

    def _build_args(
        self,
        case_sensitive: bool = False,
        multi_select: bool = False,
        prompt: str = constants.PROMPT,
        **kwargs,
    ) -> list[str]:
        args = shlex.split(self.command)
        args.extend(['-dmenu', '-sync'])
        args.extend(['-p', prompt])
        args.extend(['-l', str(kwargs.pop('lines', 10))])

        if kwargs.get('theme'):
            args.extend(['-theme', kwargs.pop('theme')])

        args.append('-markup-rows')

        if kwargs.get('filter'):
            args.extend(['-filter', kwargs.pop('filter')])

        if kwargs.get('location'):
            direction = kwargs.pop('location')
            args.extend(['-location', location(direction)])

        if multi_select:
            args.append('-multi-select')

        self._build_keybinds(args)
        args.append('-case-sensitive' if case_sensitive else '-i')
        args.extend(self._build_dimensions(kwargs))
        args.extend(self._build_mesg(kwargs))
        args.extend(self._build_title_markup(kwargs))

        selected_index = kwargs.pop('selected_index', 0)
        args.extend(
            [
                '-selected-row',
                str(selected_index),
            ]
        )

        for arg, value in kwargs.items():
            log.debug("'%s=%s' not supported in '%s'", arg, value, self.name)
        return args

    def select(
        self,
        items: Sequence[T],
        case_sensitive: bool = False,
        prompt: str = constants.PROMPT,
        preprocessor: Callable[[T], Any] = str,
        **kwargs,
    ) -> PromptReturn[T]:
        selected, code = self._select(items, case_sensitive, False, prompt, preprocessor, **kwargs)
        return (selected[0] if selected else None), code

    def select_many(
        self,
        items: Sequence[T],
        case_sensitive: bool = False,
        prompt: str = constants.PROMPT,
        preprocessor: Callable[[T], Any] = str,
        **kwargs,
    ) -> tuple[list[T], int]:
        return self._select(items, case_sensitive, True, prompt, preprocessor, **kwargs)

    def _select(
        self,
        items: Sequence[T],
        case_sensitive: bool,
        multi_select: bool,
        prompt: str,
        preprocessor: Callable[[T], Any],
        **kwargs,
    ) -> tuple[list[T], int]:
        helpers.check_type(items)

        args = self._build_args(case_sensitive, multi_select, prompt, **kwargs)
        args.extend(['-format', 'i'])  # rofi prints the row index
        output, code = self._runner(args, items, preprocessor)

        if not output or code == constants.UserCancel(1):
            return [], code

        # -1 means the user typed text that isn't in the list
        indexes = [int(line) for line in output.split() if int(line) >= 0]

        if not indexes:
            log.debug('result is empty')
            return [], constants.UserCancel(1)

        return [items[i] for i in indexes], code

    def input(self, prompt: str = constants.PROMPT, **kwargs) -> str | None:
        args = self._build_args(prompt=prompt, input=True, **kwargs)
        selected, _ = self._runner(args, [], lambda: None)
        return selected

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

    def supported(self) -> str:
        return '\n'.join(f'{k:<10} {v.type.__name__.upper():<5} {v.help}' for k, v in SUPPORTED_ARGS.items())
