import subprocess
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pyselector import constants
from pyselector import helpers
from pyselector.constants import UserCancel
from pyselector.key_manager import KeybindError
from pyselector.menus.fzf import FZF_INTERRUPTED_CODE
from pyselector.menus.fzf import Fzf
from pyselector.menus.fzf import FzfError


@pytest.fixture
def runner() -> Mock:
    return Mock()


@pytest.fixture
def fzf(monkeypatch: pytest.MonkeyPatch, runner: Mock) -> Fzf:
    monkeypatch.setattr(helpers, 'check_command', lambda *_: 'fzf')
    return Fzf(runner=runner)


def completed(
    stdout: bytes = b'',
    returncode: int = 0,
) -> subprocess.CompletedProcess[bytes]:
    return subprocess.CompletedProcess(
        args=['fzf'],
        returncode=returncode,
        stdout=stdout,
    )


# _build_args


def test_build_args_defaults(fzf: Fzf) -> None:
    idx = 3
    args = fzf._build_args(selected_index=idx)

    assert args == [
        'fzf',
        '--ansi',
        f'--prompt={constants.PROMPT}',
        '-i',
        '--no-preview',
        '--bind',
        f'load:pos({idx+1})',
        '--delimiter',
        '\t',
        '--with-nth',
        '2..',
    ]


def test_build_args_options(fzf: Fzf) -> None:
    idx = 3
    args = fzf._build_args(
        case_sensitive=True,
        multi_select=True,
        prompt='Search> ',
        cycle=True,
        preview=True,
        height='40%',
        mesg='Select an item',
        selected_index=idx,
    )

    assert args == [
        'fzf',
        '--ansi',
        '--prompt=Search> ',
        '+i',
        '--cycle',
        '--height=40%',
        '--multi',
        '--header=Select an item',
        '--bind',
        f'load:pos({idx+1})',
        '--delimiter',
        '\t',
        '--with-nth',
        '2..',
    ]


def test_build_args_input(fzf: Fzf, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level('DEBUG'):
        args = fzf._build_args(input=True)

    assert '--print-query' in args
    assert "'input=True' not supported" not in caplog.text


# _prepare


def test_prepare(fzf: Fzf) -> None:
    items = ['alpha', 'beta', 'gamma']

    lines, lookup = fzf._prepare(items, str)

    assert lines == [
        '0\talpha',
        '1\tbeta',
        '2\tgamma',
    ]
    assert lookup == {
        0: 'alpha',
        1: 'beta',
        2: 'gamma',
    }


def test_prepare_with_preprocessor(fzf: Fzf) -> None:
    items = [
        SimpleNamespace(name='alpha'),
        SimpleNamespace(name='beta'),
    ]

    lines, lookup = fzf._prepare(items, lambda item: item.name)

    assert lines == ['0\talpha', '1\tbeta']
    assert lookup[0] is items[0]
    assert lookup[1] is items[1]


def test_prepare_duplicates(fzf: Fzf) -> None:
    items = ['alpha', 'alpha', 'alpha']

    lines, lookup = fzf._prepare(items, str)

    assert lines == [
        '0\talpha',
        '1\talpha',
        '2\talpha',
    ]
    assert lookup == {0: 'alpha', 1: 'alpha', 2: 'alpha'}


def test_prepare_empty(fzf: Fzf) -> None:
    lines, lookup = fzf._prepare([], str)

    assert lines == []
    assert lookup == {}


# _run


def test_run(fzf: Fzf, runner: Mock) -> None:
    runner.return_value = completed(b'0\talpha\n1\tbeta\n')

    output, code = fzf._run(['fzf'], ['0\talpha', '1\tbeta'])

    assert output == ['0\talpha', '1\tbeta']
    assert code == 0

    assert runner.call_args.args[0] == ['fzf']
    assert runner.call_args.kwargs['input'] == b'0\talpha\n1\tbeta'
    assert runner.call_args.kwargs['check'] is False


def test_run_error(fzf: Fzf, runner: Mock) -> None:
    runner.return_value = completed(returncode=2)

    with pytest.raises(FzfError, match='exit code 2'):
        fzf._run(['fzf'], [])


# select


def test_select(fzf: Fzf, runner: Mock) -> None:
    runner.return_value = completed(b'1\tbeta\n')

    selected, code = fzf.select(['alpha', 'beta'])

    assert selected == 'beta'
    assert code == 0


def test_select_multi(fzf: Fzf, runner: Mock) -> None:
    runner.return_value = completed(b'0\talpha\n2\tgamma\n')

    selected, code = fzf.select_many(
        ['alpha', 'beta', 'gamma'],
    )

    assert selected == ['alpha', 'gamma']
    assert code == 0


def test_select_cancelled(fzf: Fzf, runner: Mock) -> None:
    runner.return_value = completed(returncode=1)

    selected, code = fzf.select(['alpha', 'beta'])

    assert selected is None
    assert code == UserCancel(1)


def test_select_keybind(fzf: Fzf, runner: Mock) -> None:
    key = SimpleNamespace(
        bind='ctrl-x',
        code=42,
        hidden=True,
        description='test shortcut',
    )
    fzf.keybind = SimpleNamespace(  # ty: ignore[invalid-assignment]
        current=[key],
        get_by_bind=lambda _: key,
    )

    runner.return_value = completed(b'ctrl-x\n1\tbeta\n')

    selected, code = fzf.select(['alpha', 'beta'])

    assert selected == 'beta'
    assert code == 42


def test_select_many_single_pick_returns_list(fzf: Fzf, runner: Mock) -> None:
    runner.return_value = completed(b'1\tbeta\n')

    selected, code = fzf.select_many(['alpha', 'beta'])

    assert selected == ['beta']
    assert code == 0


@pytest.mark.parametrize('returncode', [1, FZF_INTERRUPTED_CODE])
def test_select_many_cancelled(fzf: Fzf, runner: Mock, returncode: int) -> None:
    runner.return_value = completed(returncode=returncode)

    selected, code = fzf.select_many(['alpha', 'beta'])

    assert selected == []
    assert code == UserCancel(1)


def test_select_many_empty_output(fzf: Fzf, runner: Mock) -> None:
    runner.return_value = completed(b'')

    selected, code = fzf.select_many(['alpha', 'beta'])

    assert selected == []
    assert code == UserCancel(1)


def test_select_many_maps_lines_to_objects(fzf: Fzf, runner: Mock) -> None:
    runner.return_value = completed(b'0\titem-1\n2\titem-3\n')

    selected, code = fzf.select_many([1, 2, 3], preprocessor=lambda i: f'item-{i}')

    assert selected == [1, 3]
    assert code == 0


def test_select_many_duplicate_labels(fzf: Fzf, runner: Mock) -> None:
    runner.return_value = completed(b'1\tsame\n')

    selected, _ = fzf.select_many([1, 2], preprocessor=lambda _: 'same')

    assert selected == [2]


# confirm


@pytest.mark.parametrize(
    ('stdout', 'returncode', 'expected'),
    [
        (b'0\tYes\n', 0, True),
        (b'1\tNo\n', 0, False),
        (b'', 1, False),
    ],
)
def test_confirm(
    fzf: Fzf,
    runner: Mock,
    stdout: bytes,
    returncode: int,
    expected: bool,
) -> None:
    runner.return_value = completed(stdout, returncode)

    result = fzf.confirm('Continue?')

    assert result is expected


# _resolve_code


def test_resolve_code_unknown_keybind(fzf: Fzf) -> None:
    def raise_error(_: str) -> None:
        msg = 'unknown keybind'
        raise KeybindError(msg)

    fzf.keybind = SimpleNamespace(  # ty: ignore[invalid-assignment]
        current=[],
        get_by_bind=raise_error,
    )

    assert fzf._resolve_code('unknown', 0) == 0


# input


def test_input(
    fzf: Fzf,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = Mock(return_value=('twitch', 0))
    monkeypatch.setattr(helpers, 'run', run)

    result = fzf.input(prompt='Search> ')

    assert result == 'twitch'

    args = run.call_args.args[0]
    assert '--print-query' in args
    assert '--prompt=Search> ' in args
