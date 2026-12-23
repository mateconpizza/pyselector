# colors.py
#
# https://pypi.org/project/python-xlib/

from __future__ import annotations

import logging
from enum import Enum
from enum import StrEnum
from enum import auto
from functools import lru_cache

logger = logging.getLogger(__name__)


class ColorMode(Enum):
    NONE = auto()
    PANGO = auto()
    ANSI = auto()


class ColorName(StrEnum):
    FOREGROUND = 'foreground'
    BACKGROUND = 'background'
    BLACK = 'black'
    GREY = 'grey'
    DARK_RED = 'dark_red'
    RED = 'red'
    DARK_GREEN = 'dark_green'
    GREEN = 'green'
    DARK_YELLOW = 'dark_yellow'
    YELLOW = 'yellow'
    DARK_BLUE = 'dark_blue'
    BLUE = 'blue'
    DARK_MAGENTA = 'dark_magenta'
    MAGENTA = 'magenta'
    DARK_CYAN = 'dark_cyan'
    CYAN = 'cyan'
    LIGHT_GREY = 'light_grey'
    WHITE = 'white'

    @property
    def hex(self) -> str:
        """The color from X resources, or its fallback."""
        resource, fallback = PALETTE[self]
        return load_colors().get(resource, fallback)


# name: (X resource, fallback)
PALETTE: dict[ColorName, tuple[str, str]] = {
    ColorName.FOREGROUND: ('*.color15', '#ffffff'),
    ColorName.BACKGROUND: ('*.color0', '#000000'),
    ColorName.BLACK: ('*.color0', '#000000'),
    ColorName.GREY: ('*.color8', '#7f7f7f'),
    ColorName.DARK_RED: ('*.color1', '#cd0000'),
    ColorName.RED: ('*.color9', '#ff0000'),
    ColorName.DARK_GREEN: ('*.color2', '#00cd00'),
    ColorName.GREEN: ('*.color10', '#00ff00'),
    ColorName.DARK_YELLOW: ('*.color3', '#cdcd00'),
    ColorName.YELLOW: ('*.color11', '#ffff00'),
    ColorName.DARK_BLUE: ('*.color4', '#0000ee'),
    ColorName.BLUE: ('*.color12', '#5c5cff'),
    ColorName.DARK_MAGENTA: ('*.color5', '#cd00cd'),
    ColorName.MAGENTA: ('*.color13', '#ff00ff'),
    ColorName.DARK_CYAN: ('*.color6', '#00cdcd'),
    ColorName.CYAN: ('*.color14', '#00ffff'),
    ColorName.LIGHT_GREY: ('*.color7', '#e5e5e5'),
    ColorName.WHITE: ('*.color15', '#ffffff'),
}


@lru_cache
def load_colors() -> dict[str, str]:
    """X resources, or an empty dict if X11 isn't available."""
    from Xlib.display import Display
    from Xlib.error import DisplayError
    from Xlib.Xatom import RESOURCE_MANAGER
    from Xlib.Xatom import STRING

    try:
        display = Display()
    except DisplayError:
        logger.debug('no X11 display, using fallback colors')
        return {}

    try:
        prop = display.screen().root.get_full_property(RESOURCE_MANAGER, STRING)
    finally:
        display.close()

    if prop is None:
        return {}

    pairs = (line.split(':', 1) for line in prop.value.decode(errors='replace').splitlines())
    return {kv[0].strip(): kv[1].strip() for kv in pairs if len(kv) == 2}  # noqa: PLR2004


_HEX_RGB_LEN = 6
_HEX_RGB_STR_LEN = _HEX_RGB_LEN + 1  # '#' + RRGGBB
_RGB_CHANNELS = 3


def rgb(color: str) -> str:
    if len(color) == _HEX_RGB_STR_LEN and color.startswith('#'):
        hex_digits = color[1:]
        if len(hex_digits) == _HEX_RGB_LEN:
            try:
                values = bytes.fromhex(hex_digits)
            except ValueError:
                values = b''
            if len(values) == _RGB_CHANNELS:
                return ';'.join(map(str, values))

    from PIL import ImageColor

    return ';'.join(map(str, ImageColor.getcolor(color, 'RGB')))


def _getter(name: ColorName) -> staticmethod[..., str]:
    resource, fallback = PALETTE[name]

    def get(default: str = fallback) -> str:
        return load_colors().get(resource, default)

    return staticmethod(get)


class Color:
    foreground = _getter(ColorName.FOREGROUND)
    background = _getter(ColorName.BACKGROUND)
    black = _getter(ColorName.BLACK)
    grey = _getter(ColorName.GREY)
    dark_red = _getter(ColorName.DARK_RED)
    red = _getter(ColorName.RED)
    dark_green = _getter(ColorName.DARK_GREEN)
    green = _getter(ColorName.GREEN)
    dark_yellow = _getter(ColorName.DARK_YELLOW)
    yellow = _getter(ColorName.YELLOW)
    dark_blue = _getter(ColorName.DARK_BLUE)
    blue = _getter(ColorName.BLUE)
    dark_magenta = _getter(ColorName.DARK_MAGENTA)
    magenta = _getter(ColorName.MAGENTA)
    dark_cyan = _getter(ColorName.DARK_CYAN)
    cyan = _getter(ColorName.CYAN)
    light_grey = _getter(ColorName.LIGHT_GREY)
    white = _getter(ColorName.WHITE)


def _supported(name: ColorName) -> str:
    resource, fallback = PALETTE[name]
    try:
        return rgb(load_colors().get(resource, fallback))
    except ValueError:  # a format PIL can't parse
        return rgb(fallback)


@lru_cache
def _supported_colors() -> dict[ColorName, str]:
    return {name: _supported(name) for name in ColorName}


def __getattr__(attr: str) -> dict[ColorName, str]:
    if attr == 'SUPPORTED_COLORS':
        return _supported_colors()
    err = f'module {__name__!r} has no attribute {attr!r}'
    raise AttributeError(err)
