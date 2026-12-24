# example.py

from __future__ import annotations

import argparse
import os
from dataclasses import dataclass

from pyselector import Menu
from pyselector import colors
from pyselector.markup import PangoMarkup
from pyselector.markup import PangoSpan


@dataclass
class Item:
    name: str
    qty: int
    _mode: colors.ColorMode

    def __str__(self) -> str:
        name = PangoSpan(
            f'{self.name:<20}',
            size=PangoMarkup.Size.LARGE,
            foreground=colors.ColorName.CYAN,
            weight=PangoMarkup.FontWeight.BOLD,
            mode=self._mode,
        )

        quantity = PangoSpan(
            f'({self.qty} available)',
            size=PangoMarkup.Size.SMALL,
            foreground=colors.ColorName.LIGHT_GREY,
            mode=self._mode,
        )

        return f'{name} {quantity}'


def print_item(item: Item) -> None:
    print(f'Type:\t\t{type(item)}')
    print(f'Selected:\t{item.name}')
    print(f'Quantity:\t{item.qty}')


def setup_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument('--menu', choices=sorted(Menu.registered()), default='rofi')
    parser.add_argument('--multi', action='store_true', help='enable multiple selection')
    parser.add_argument(
        '--color',
        choices=('always', 'never'),
        default='never' if os.getenv('NO_COLOR') else 'always',
        help='colorize menu entries (default: %(default)s)',
    )
    return parser.parse_args()


def main() -> int:
    args = setup_args()
    menu = Menu.get(args.menu)
    color = menu.color_mode if args.color == 'always' else colors.ColorMode.NONE

    items = [
        Item('Mechanical Keyboard', 12, color),
        Item('Wireless Mouse', 8, color),
        Item('USB-C Hub', 5, color),
        Item('Monitor Stand', 3, color),
        Item('Headphones', 7, color),
    ]

    menu.keybind.add(
        bind='alt-s',
        description='sort by quantity',
        action=lambda: items.sort(key=lambda item: item.qty),
        hidden=False,
    )

    menu.keybind.add(
        bind='alt-r',
        description='reverse order',
        action=items.reverse,
    )

    while True:
        select = menu.select_many if args.multi else menu.select

        selected, keycode = select(
            items,
            prompt='Inventory> ',
            lines=10,
        )

        if keycode in menu.keybind.keys:
            menu.keybind.get_by_code(keycode).action()
            continue

        if selected is None:
            print('Selection cancelled')
            return 1

        if args.multi:
            for item in selected:
                print_item(item)
        else:
            print_item(selected)

        return 0


if __name__ == '__main__':
    raise SystemExit(main())
