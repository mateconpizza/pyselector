# helpers.ey

from __future__ import annotations

import logging
import shutil
import subprocess
from typing import TYPE_CHECKING
from typing import Any
from typing import Protocol
from typing import TypeVar

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

from pyselector.exc import ExecutableNotFoundError

logger = logging.getLogger(__name__)

T = TypeVar('T')


class Menu(Protocol):
    name: str
    url: str
    command: str


def check_command(m: Menu) -> str:
    command = shutil.which(m.name)
    if not command:
        msg = f'Executable for menu {m.name!r} not found in $PATH: {m.command!r} - ({m.url})'
        raise ExecutableNotFoundError(msg)
    return command


def check_type(items: Sequence[T]) -> None:
    items_type = type(items).__name__
    if not isinstance(items, (tuple, list)):
        msg = f'items must be a tuple or list, got a {items_type}.'
        raise ValueError(msg)


def run(
    args: list[str],
    items: Sequence[T],
    preprocessor: Callable[..., Any],
    *,
    quiet: bool = False,
) -> tuple[str | None, int]:
    logger.debug('executing: %s', args)

    # args is a list and no shell is used; items go through stdin, not args
    with subprocess.Popen(  # noqa: S603
        args,
        stdout=subprocess.PIPE,
        stdin=subprocess.PIPE,
        stderr=subprocess.DEVNULL if quiet else None,
        text=True,
    ) as proc:
        input_items = '\n'.join(map(preprocessor, items))
        selected, _ = proc.communicate(input=input_items)
        return_code = proc.wait()

    if not selected:
        return None, return_code

    return selected.rstrip('\n'), return_code
