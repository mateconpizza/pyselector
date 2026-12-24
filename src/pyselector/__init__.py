"""
A module for selecting options from a list using various menu implementations.

Menus available:
- Rofi
- Dmenu
- Fzf

Usage:

from dataclasses import dataclass

from pyselector import Menu


@dataclass
class Item:
    name: str
    qty: int

    def __str__(self) -> str:
        return f'{self.name:<20} ({self.qty} available)'


def main() -> int:
    items = [
        Item('Mechanical Keyboard', 12),
        Item('Wireless Mouse', 8),
        Item('USB-C Hub', 5),
        Item('Monitor Stand', 3),
        Item('Headphones', 7),
    ]

    menu = Menu.get('fzf')

    selected, keycode = menu.select(
        items,
        prompt='Inventory> ',
        lines=10,
    )

    if selected is None:
        print('Selection cancelled')
        return 1

    print(f'Type:\t\t{type(selected)}')
    print(f'Selected:\t{selected.name}')
    print(f'Quantity:\t{selected.qty}')

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
"""

from __future__ import annotations

from pyselector.menus import REGISTRY
from pyselector.selector import Menu

for name, cls in REGISTRY.items():
    Menu.register(name, cls)
