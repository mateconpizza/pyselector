# constants.py
from __future__ import annotations

from typing import NewType

# icons
BULLET = '\u2022'

# others
PROMPT = 'PySelector> '

# return codes
UserConfirms = NewType('UserConfirms', int)
UserCancel = NewType('UserCancel', int)
