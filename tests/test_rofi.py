import logging
from unittest.mock import Mock

import pytest

from pyselector import helpers
from pyselector.constants import PROMPT
from pyselector.constants import UserCancel
from pyselector.menus.rofi import Rofi


@pytest.fixture
def runner() -> Mock:
    return Mock(return_value=(None, 1))


@pytest.fixture
def rofi(monkeypatch: pytest.MonkeyPatch, runner: Mock) -> Rofi:
    monkeypatch.setattr(helpers, 'check_command', lambda *_: 'rofi')
    return Rofi(runner=runner)


def test_select(rofi: Rofi, runner: Mock) -> None:
    runner.return_value = ('1', 0)

    selected, code = rofi.select(['alpha', 'beta', 'gamma'])

    assert selected == 'beta'
    assert code == 0

    args, items, preprocessor = runner.call_args.args

    assert items == ['alpha', 'beta', 'gamma']
    assert preprocessor is str
    assert args[-2:] == ['-format', 'i']


def test_select_multi(rofi: Rofi, runner: Mock) -> None:
    runner.return_value = ('0\n2', 0)

    selected, code = rofi.select_many(
        ['alpha', 'beta', 'gamma'],
    )

    assert selected == ['alpha', 'gamma']
    assert code == 0


def test_select_cancelled(rofi: Rofi, runner: Mock) -> None:
    runner.return_value = ('', 1)

    selected, code = rofi.select(['alpha', 'beta'])

    assert selected is None
    assert code == UserCancel(1)


def test_select_invalid_index(rofi: Rofi, runner: Mock) -> None:
    runner.return_value = ('-1', 0)

    selected, code = rofi.select(['alpha', 'beta'])

    assert selected is None
    assert code == UserCancel(1)


def test_select_many_invalid_index(rofi: Rofi, runner: Mock) -> None:
    runner.return_value = ('-1', 0)

    selected, code = rofi.select_many(['alpha', 'beta'])

    assert selected == []
    assert code == UserCancel(1)


@pytest.mark.parametrize(
    ('response', 'expected'),
    [
        ('0', True),
        ('1', False),
        ('', False),
    ],
)
def test_confirm(
    rofi: Rofi,
    runner: Mock,
    response: str,
    expected: bool,
) -> None:
    runner.return_value = (response, 0 if response else 1)

    result = rofi.confirm('Continue?')

    assert result is expected


def test_build_args_defaults(rofi: Rofi) -> None:
    args = rofi._build_args()

    assert args == [
        'rofi',
        '-dmenu',
        '-sync',
        '-p',
        PROMPT,
        '-l',
        '10',
        '-markup-rows',
        '-i',
        '-theme-str',
        'textbox { markup: false;}',
        '-selected-row',
        '0',
    ]


def test_build_args_case_sensitive(rofi: Rofi) -> None:
    args = rofi._build_args(case_sensitive=True)

    assert '-case-sensitive' in args
    assert '-i' not in args


def test_build_args_multi_select(rofi: Rofi) -> None:
    args = rofi._build_args(multi_select=True)

    assert '-multi-select' in args


def test_build_args_options(rofi: Rofi) -> None:
    args = rofi._build_args(
        case_sensitive=True,
        multi_select=True,
        prompt='Search> ',
        lines=5,
        theme='/tmp/custom.rasi',  # noqa: S108
        markup=True,
        filter='zelda',
        location='bottom-right',
        width='80%',
        height='60%',
        mesg='Choose a game',
        title_markup=True,
        selected_index=0,
    )

    assert args == [
        'rofi',
        '-dmenu',
        '-sync',
        '-p',
        'Search> ',
        '-l',
        '5',
        '-theme',
        '/tmp/custom.rasi',  # noqa: S108
        '-markup-rows',
        '-filter',
        'zelda',
        '-location',
        '5',
        '-multi-select',
        '-case-sensitive',
        '-theme-str',
        'window {width: 80%; height: 60%;}',
        '-mesg',
        'Choose a game',
        '-theme-str',
        'textbox { markup: true;}',
        '-selected-row',
        '0',
    ]


def test_build_args_message_multiline(rofi: Rofi) -> None:
    args = rofi._build_args(mesg='First line\nSecond line')

    assert args[args.index('-mesg') + 1] == 'First line\nSecond line'


def test_build_args_unsupported(
    rofi: Rofi,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.DEBUG):
        args = rofi._build_args(unknown='value')

    assert "'unknown=value' not supported in 'rofi'" in caplog.text
    assert args[:3] == ['rofi', '-dmenu', '-sync']


def test_build_args_invalid_location(rofi: Rofi) -> None:
    with pytest.raises(KeyError):
        rofi._build_args(location='invalid')
