from __future__ import annotations

import logging

import pytest

from pyselector import colors
from pyselector import markup
from pyselector.colors import ColorName
from pyselector.markup import PangoMarkup
from pyselector.markup import PangoSpan


@pytest.fixture
def colores(monkeypatch):
    palette = {
        ColorName.GREEN: '0;255;0',
        ColorName.DARK_CYAN: '0;139;139',
        ColorName.RED: '255;0;0',
    }
    monkeypatch.setattr(colors, '_supported_colors', lambda: palette)


# ANSI colors


@pytest.mark.parametrize(
    ('color', 'expected'),
    [
        (ColorName.GREEN, '\033[38;2;0;255;0mhello\033[0m'),
        ('green', '\033[38;2;0;255;0mhello\033[0m'),
    ],
)
def test_ansi_foreground(colores, color, expected):
    assert markup._ansi_foreground('hello', color) == expected


def test_ansi_background(colores):
    result = markup._ansi_background('hello', ColorName.GREEN)

    assert result == '\033[48;2;0;255;0mhello\033[0m'


def test_ansi_color_without_color():
    assert markup._ansi_color('hello', None, 38, 'foreground') == 'hello'
    assert markup._ansi_color('hello', '', 38, 'foreground') == 'hello'


def test_ansi_unknown_color(caplog):
    with caplog.at_level(logging.ERROR, logger='pyselector.markup'):
        result = markup._ansi_foreground('hello', 'unknown-color')

    assert result == 'hello'
    assert "unknown foreground color 'unknown-color'" in caplog.text


def test_ansi_unsupported_color(monkeypatch):
    monkeypatch.setattr(colors, '_supported_colors', dict)

    assert markup._ansi_foreground('hello', ColorName.GREEN) == 'hello'


# Pango markup


def test_span_default():
    assert str(PangoSpan('hello', markup=True)) == '<span>hello</span>'


def test_span_with_single_attribute():
    span = PangoSpan('hello', foreground='#008B8B', markup=True)

    assert str(span) == '<span foreground="#008B8B">hello</span>'


def test_span_with_multiple_attributes():
    span = PangoSpan(
        'hello',
        font_style=PangoMarkup.FontStyle.ITALIC,
        font_weight=PangoMarkup.FontWeight.BOLD,
        underline=PangoMarkup.Underline.SINGLE,
        markup=True,
    )

    assert str(span) == ('<span font_style="italic" font_weight="bold" underline="single">hello</span>')


def test_span_with_subscript():
    span = PangoSpan('H2O', sub=True, markup=True)

    assert str(span) == '<span><sub>H2O</sub></span>'


def test_span_without_markup():
    span = PangoSpan(
        'hello',
        foreground='#008B8B',
        weight=PangoMarkup.Weight.BOLD,
        markup=False,
    )

    assert str(span) == 'hello'


def test_span_with_str_enum():
    span = PangoSpan(
        'hello',
        style=PangoMarkup.FontStyle.ITALIC,
        weight=PangoMarkup.Weight.BOLD,
        markup=True,
    )

    result = str(span)

    assert 'style="italic"' in result
    assert 'weight="bold"' in result


# ANSI rendering through PangoSpan


def test_span_ansi_foreground(colores):
    span = PangoSpan(
        'hello',
        markup=False,
        ansi=True,
        foreground=ColorName.GREEN,
    )

    assert str(span) == '\033[38;2;0;255;0mhello\033[0m'


def test_span_ansi_background(colores):
    span = PangoSpan(
        'hello',
        markup=False,
        ansi=True,
        background=ColorName.RED,
    )

    assert str(span) == '\033[48;2;255;0;0mhello\033[0m'


def test_span_ansi_does_not_mutate_text(colores):
    span = PangoSpan(
        'hello',
        markup=False,
        ansi=True,
        foreground=ColorName.GREEN,
    )

    first = str(span)
    second = str(span)

    assert first == second
    assert span.text == 'hello'


# Validation


def test_span_markup_and_ansi_are_mutually_exclusive(caplog):
    span = PangoSpan('hello', markup=True, ansi=True)

    with (
        caplog.at_level(logging.ERROR, logger='pyselector.markup'),
        pytest.raises(ValueError, match='mutually exclusive'),
    ):
        str(span)

    assert 'markup and ansi are mutually exclusive' in caplog.text
