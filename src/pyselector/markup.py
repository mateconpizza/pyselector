# markup.py
#
# https://docs.gtk.org/Pango/pango_markup.html

from __future__ import annotations

import logging
from dataclasses import dataclass
from dataclasses import fields
from enum import Enum
from enum import StrEnum
from html import escape
from typing import Any
from typing import TypeAlias

from pyselector import colors
from pyselector.colors import ColorMode
from pyselector.colors import ColorName

log = logging.getLogger(__name__)


def _ansi_color(text: str, color: ColorName | str | None, code: int, role: str) -> str:
    if not color:
        return text

    try:
        key = color if isinstance(color, ColorName) else ColorName(color)
    except ValueError:
        log.error("unknown %s color '%s'", role, color)
        return text

    rgb_seq = colors.SUPPORTED_COLORS.get(key)
    if not rgb_seq:
        return text

    return f'\033[{code};2;{rgb_seq}m{text}\033[0m'


def _ansi_foreground(text: str, color: ColorName | str | None) -> str:
    return _ansi_color(text, color, code=38, role='foreground')


def _ansi_background(text: str, color: ColorName | str | None) -> str:
    return _ansi_color(text, color, code=48, role='background')


class PangoMarkup:
    class FontVariant(StrEnum):
        NORMAL = 'normal'
        SMALL_CAPS = 'small-caps'
        ALL_SMALL_CAPS = 'all-small-caps'
        PETITE_CAPS = 'petite-caps'
        ALL_PETITE_CAPS = 'all-petite-caps'
        UNICASE = 'unicase'
        TITLE_CAPS = 'title-caps'

    class FontStyle(StrEnum):
        NORMAL = 'normal'
        OBLIQUE = 'oblique'
        ITALIC = 'italic'

    class FontWeight(StrEnum):
        ULTRALIGHT = 'ultralight'
        LIGHT = 'light'
        NORMAL = 'normal'
        BOLD = 'bold'
        ULTRABOLD = 'ultrabold'
        HEAVY = 'heavy'

    Weight: TypeAlias = FontWeight

    class FontSize(StrEnum):
        XX_SMALL = 'xx-small'
        X_SMALL = 'x-small'
        SMALL = 'small'
        MEDIUM = 'medium'
        LARGE = 'large'
        X_LARGE = 'x-large'
        XX_LARGE = 'xx-large'
        SMALLER = 'smaller'
        LARGER = 'larger'

    Size: TypeAlias = FontSize

    class FontScale(StrEnum):
        SUBSCRIPT = 'subscript'
        SUPERSCRIPT = 'superscript'
        SMALL_CAPS = 'small-caps'

    class FontStretch(StrEnum):
        ULTRA_CONDENSED = 'ultracondensed'
        EXTRA_CONDENSED = 'extracondensed'
        CONDENSED = 'condensed'
        SEMI_CONDENSED = 'semicondensed'
        NORMAL = 'normal'
        SEMI_EXPANDED = 'semiexpanded'
        EXPANDED = 'expanded'
        EXTRA_EXPANDED = 'extraexpanded'
        ULTRA_EXPANDED = 'ultraexpanded'

    Stretch: TypeAlias = FontStretch

    class Underline(StrEnum):
        NONE = 'none'
        SINGLE = 'single'
        DOUBLE = 'double'
        LOW = 'low'
        ERROR = 'error'

    class Gravity(StrEnum):
        SOUTH = 'south'
        EAST = 'east'
        NORTH = 'north'
        WEST = 'west'
        AUTO = 'auto'

    class GravityHint(StrEnum):
        NATURAL = 'natural'
        STRONG = 'strong'
        LINE = 'line'

    class Overline(StrEnum):
        NONE = 'none'
        SINGLE = 'single'

    class TextTransform(StrEnum):
        NONE = 'none'
        LOWERCASE = 'lowercase'
        UPPERCASE = 'uppercase'
        CAPITALIZE = 'capitalize'

    class Segment(StrEnum):
        WORD = 'word'
        SENTENCE = 'sentence'

    class BaselineShift(StrEnum):
        SUPERSCRIPT = 'superscript'
        SUBSCRIPT = 'subscript'

    class Show(StrEnum):
        NONE = 'none'
        SPACES = 'spaces'
        LINE_BREAKS = 'line-breaks'
        IGNORABLES = 'ignorables'


_NOT_PANGO = frozenset({'text', 'mode', 'sub'})


def _plain(self) -> str:
    return escape(self.text)


def _value(v: Any) -> str:
    if isinstance(v, ColorName):
        return v.hex
    return str(v.value if isinstance(v, Enum) else v)


@dataclass(frozen=True, slots=True)
class PangoSpan:
    text: str
    text_transform: PangoMarkup.TextTransform | None = None
    alpha: str | None = None
    background: str | None = None
    background_alpha: str | None = None
    baseline_shift: PangoMarkup.BaselineShift | None = None
    bgalpha: str | None = None
    bgcolor: str | None = None
    color: str | None = None
    face: str | None = None
    fallback: str | None = None
    fgalpha: str | None = None
    fgcolor: str | None = None
    font: str | None = None
    font_desc: str | None = None
    font_family: str | None = None
    font_features: str | None = None
    font_scale: PangoMarkup.FontScale | None = None
    font_size: PangoMarkup.FontSize | None = None
    font_stretch: PangoMarkup.FontStretch | None = None
    font_style: PangoMarkup.FontStyle | None = None
    font_variant: PangoMarkup.FontVariant | None = None
    font_weight: PangoMarkup.FontWeight | None = None
    foreground: str | None = None
    gravity: PangoMarkup.Gravity | None = None
    gravity_hint: PangoMarkup.GravityHint | None = None
    lang: str | None = None
    letter_spacing: str | None = None
    overline: PangoMarkup.Overline | None = None
    overline_color: str | None = None
    segment: PangoMarkup.Segment | None = None
    rise: str | None = None
    show: PangoMarkup.Show | None = None
    size: PangoMarkup.Size | None = None
    stretch: PangoMarkup.Stretch | None = None
    strikethrough: str | None = None
    strikethrough_color: str | None = None
    style: str | None = None
    sub: bool = False
    underline: PangoMarkup.Underline | None = None
    underline_color: str | None = None
    variant: str | None = None
    weight: PangoMarkup.Weight | None = None
    mode: ColorMode = ColorMode.NONE

    def __str__(self) -> str:
        match self.mode:
            case ColorMode.PANGO:
                return self._markup()
            case ColorMode.ANSI:
                return self._ansi()
            case _:
                return self.text

    def _ansi(self) -> str:
        text = self.text
        if isinstance(self.foreground, ColorName):
            text = _ansi_foreground(text, self.foreground)
        if isinstance(self.background, ColorName):
            text = _ansi_background(text, self.background)
        return text

    def _markup(self) -> str:
        attrs = ' '.join(
            f'{f.name}="{escape(_value(v), quote=True)}"'
            for f in fields(self)
            if f.name not in _NOT_PANGO and (v := getattr(self, f.name)) is not None
        )

        body = escape(self.text)

        if self.sub:
            body = f'<sub>{body}</sub>'

        return f'<span {attrs}>{body}</span>' if attrs else f'<span>{body}</span>'
