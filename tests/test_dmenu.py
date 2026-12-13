import logging
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pyselector import constants
from pyselector import helpers
from pyselector.menus.dmenu import Dmenu


@pytest.fixture
def runner() -> Mock:
    return Mock(return_value=(None, 1))



@pytest.fixture
def dmenu(monkeypatch: pytest.MonkeyPatch, runner: Mock) -> Dmenu:
    monkeypatch.setattr(helpers, 'check_command', lambda *_: 'dmenu')
    return Dmenu(runner=runner)


def test_build_args_defaults(dmenu: Dmenu) -> None:
    args = dmenu._build_args()

    assert args == ['dmenu', '-p', constants.PROMPT, '-i']


def test_build_args_case_sensitive(dmenu: Dmenu) -> None:
    args = dmenu._build_args(case_sensitive=True)

    assert args == ['dmenu', '-p', constants.PROMPT]


def test_build_args_with_lines_and_bottom(dmenu: Dmenu) -> None:
    args = dmenu._build_args(lines=10, bottom=True)

    assert args == ['dmenu', '-p', constants.PROMPT, '-l', '10', '-b', '-i']


def test_build_args_fonts_and_colors(dmenu: Dmenu) -> None:
    args = dmenu._build_args(
        fn='monospace-10',
        nb='#000000',
        nf='#ffffff',
        sb='#333333',
        sf='#eeeeee',
    )

    assert args == [
        'dmenu',
        '-p',
        constants.PROMPT,
        '-i',
        '-fn',
        'monospace-10',
        '-nb',
        '#000000',
        '-nf',
        '#ffffff',
        '-sb',
        '#333333',
        '-sf',
        '#eeeeee',
    ]


def test_build_args_unsupported_options(
    dmenu: Dmenu,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(dmenu, 'keybind', SimpleNamespace(current=['ctrl-a']))

    with caplog.at_level(logging.DEBUG):
        args = dmenu._build_args(
            multi_select=True,
            unsupported='value',
        )

    assert args == ['dmenu', '-p', constants.PROMPT, '-i']
    assert 'not supported in dmenu: multi-select' in caplog.text
    assert 'key=ctrl-a not supported' in caplog.text
    assert "'unsupported=value' not supported" in caplog.text


def test_build_fonts_and_ui(dmenu: Dmenu) -> None:
    kwargs = {
        'fn': 'monospace-10',
        'nb': '#000000',
        'nf': '#ffffff',
        'sb': '#333333',
        'sf': '#eeeeee',
        'unsupported': 'value',
    }

    result = dmenu._build_fonts_and_ui(kwargs)

    assert result == [
        '-fn',
        'monospace-10',
        '-nb',
        '#000000',
        '-nf',
        '#ffffff',
        '-sb',
        '#333333',
        '-sf',
        '#eeeeee',
    ]
    assert kwargs == {'unsupported': 'value'}


@pytest.mark.parametrize(
    ('kwargs', 'expected'),
    [
        ({'fn': 'monospace'}, ['-fn', 'monospace']),
        ({'nb': '#000000'}, ['-nb', '#000000']),
        ({'nf': '#ffffff'}, ['-nf', '#ffffff']),
        ({'sb': '#333333'}, ['-sb', '#333333']),
        ({'sf': '#eeeeee'}, ['-sf', '#eeeeee']),
        ({}, []),
    ],
)
def test_build_fonts_and_ui_individual(
    dmenu: Dmenu,
    kwargs: dict[str, str],
    expected: list[str],
) -> None:
    assert dmenu._build_fonts_and_ui(kwargs) == expected
    assert kwargs == {}

def test_prepare(dmenu: Dmenu) -> None:
    items = ['alpha', 'beta', 'gamma']

    lines, lookup = dmenu._prepare(items, str)

    assert lines == ['alpha', 'beta', 'gamma']
    assert lookup == {
        'alpha': 'alpha',
        'beta': 'beta',
        'gamma': 'gamma',
    }


def test_prepare_with_preprocessor(dmenu: Dmenu) -> None:
    items = [
        SimpleNamespace(name='alpha'),
        SimpleNamespace(name='beta'),
    ]

    lines, lookup = dmenu._prepare(items, lambda item: item.name)

    assert lines == ['alpha', 'beta']
    assert lookup['alpha'] is items[0]
    assert lookup['beta'] is items[1]


def test_prepare_duplicates(dmenu: Dmenu) -> None:
    items = ['alpha', 'alpha', 'alpha']

    lines, lookup = dmenu._prepare(items, str)

    assert lines == ['alpha', 'alpha (2)', 'alpha (3)']
    assert lookup == {
        'alpha': 'alpha',
        'alpha (2)': 'alpha',
        'alpha (3)': 'alpha',
    }


def test_prepare_suffix_collision(dmenu: Dmenu) -> None:
    items = ['alpha', 'alpha (2)', 'alpha']

    lines, lookup = dmenu._prepare(items, str)

    assert lines == ['alpha', 'alpha (2)', 'alpha (3)']
    assert list(lookup) == lines


def test_prepare_empty(dmenu: Dmenu) -> None:
    lines, lookup = dmenu._prepare([], str)

    assert lines == []
    assert lookup == {}

def test_select(dmenu: Dmenu, runner: Mock) -> None:
    runner.return_value = ('beta', 0)

    selected, code = dmenu.select(['alpha', 'beta'])

    assert selected == 'beta'
    assert code == 0

    args, items, preprocessor = runner.call_args.args
    assert items == ['alpha', 'beta']
    assert preprocessor is str
    assert args[:2] == ['dmenu', '-p']

def test_select_cancelled(dmenu: Dmenu, runner: Mock) -> None:
    runner.return_value = (None, 1)

    selected, code = dmenu.select(['alpha', 'beta'])

    assert selected is None
    assert code == 1

def test_select_invalid_result(dmenu: Dmenu, runner: Mock) -> None:
    runner.return_value = ('unknown', 0)

    selected, code = dmenu.select(['alpha', 'beta'])

    assert selected is None
    assert code == constants.UserCancel(1)

def test_select_many(dmenu: Dmenu, runner: Mock) -> None:
    runner.return_value = ('alpha\ngamma', 0)

    selected, code = dmenu.select_many(['alpha', 'beta', 'gamma'])

    assert selected == ['alpha', 'gamma']
    assert code == 0

    args, items, preprocessor = runner.call_args.args
    assert items == ['alpha', 'beta', 'gamma']
    assert preprocessor is str
    assert args[:2] == ['dmenu', '-p']


def test_select_many_keeps_pick_order_without_duplicates(dmenu: Dmenu, runner: Mock) -> None:
    runner.return_value = ('beta\nalpha\nbeta', 0)

    selected, code = dmenu.select_many(['alpha', 'beta'])

    assert selected == ['beta', 'alpha']
    assert code == 0


def test_select_many_skips_unknown_lines(dmenu: Dmenu, runner: Mock) -> None:
    runner.return_value = ('alpha\nunknown', 0)

    selected, code = dmenu.select_many(['alpha', 'beta'])

    assert selected == ['alpha']
    assert code == 0


def test_select_many_cancelled(dmenu: Dmenu, runner: Mock) -> None:
    runner.return_value = (None, 1)

    selected, code = dmenu.select_many(['alpha', 'beta'])

    assert selected == []
    assert code == 1


def test_select_many_invalid_result(dmenu: Dmenu, runner: Mock) -> None:
    runner.return_value = ('unknown', 0)

    selected, code = dmenu.select_many(['alpha', 'beta'])

    assert selected == []
    assert code == constants.UserCancel(1)


def test_select_many_maps_lines_to_objects(dmenu: Dmenu, runner: Mock) -> None:
    items = [1, 2, 3]
    runner.return_value = ('item-1\nitem-3', 0)

    selected, _ = dmenu.select_many(items, preprocessor=lambda i: f'item-{i}')

    assert selected == [1, 3]

@pytest.mark.parametrize(
    ('response', 'expected'),
    [
        ('Yes', True),
        ('No', False),
        (None, False),
    ],
)
def test_confirm(
    dmenu: Dmenu,
    runner: Mock,
    response: str | None,
    expected: bool,
) -> None:
    runner.return_value = (response, 0 if response else 1)

    result = dmenu.confirm('Continue?')

    assert result is expected

def test_input(dmenu: Dmenu, runner: Mock) -> None:
    runner.return_value = ('twitch channel', 0)

    result = dmenu.input(prompt='Search> ')

    assert result == 'twitch channel'
    runner.assert_called_once()

    args, items, _ = runner.call_args.args
    assert items == []
    assert args[args.index('-p') + 1] == 'Search> '
