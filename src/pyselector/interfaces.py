# interface.py
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from typing import Any
from typing import Protocol
from typing import TypeVar

from pyselector import constants

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from pyselector.colors import ColorMode
    from pyselector.key_manager import KeyManager

T = TypeVar('T')
PromptReturn = tuple[T | None, int]


@dataclass
class Arg:
    param: str
    help: str
    type: type


class MenuInterface(Protocol):
    name: str
    url: str
    keybind: KeyManager
    color_mode: ColorMode

    @property
    def command(self) -> str:
        """Returns the command to execute for the menu."""

    def select(
        self,
        items: Sequence[T],
        case_sensitive: bool = False,
        prompt: str = constants.PROMPT,
        preprocessor: Callable[[T], Any] = str,
        **kwargs,
    ) -> PromptReturn[T]:
        """Shows items in the menu and returns the selected item"""

    def select_many(
        self,
        items: Sequence[T],
        case_sensitive: bool = False,
        prompt: str = constants.PROMPT,
        preprocessor: Callable[[T], Any] = str,
        **kwargs,
    ) -> tuple[list[T], int]:
        """Shows items in the menu and returns the selected items"""

    def input(self, prompt: str = constants.PROMPT, **kwargs) -> str | None:
        """Shows a prompt in the menu and returns the user's input"""

    def confirm(
        self,
        question: str,
        options: Sequence[str] = ('Yes', 'No'),
        confirm_opts: Sequence[str] = ('Yes',),
        **kwargs,
    ) -> bool:
        """Prompt the user with a question and a list of options."""

    def supported(self) -> str:
        """Shows a list of supported arguments for the menu"""
