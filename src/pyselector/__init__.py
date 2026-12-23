"""
A module for selecting options from a list using various menu implementations.

Menus available:
- Rofi
- Dmenu
- Fzf

Usage:

options = ["a", "b", "c"]
menu = pyselector.Menu.rofi()
menu.keybind.add(
    key="alt-n",
    description="sort by recent",
    action=lambda: None,
    hidden=False,
)
selected_option, keycode = menu.prompt(options)
"""

from __future__ import annotations

from pyselector.menus import REGISTRY
from pyselector.selector import Menu

for name, cls in REGISTRY.items():
    Menu.register(name, cls)
