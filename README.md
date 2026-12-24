<div align="center">

![Python](https://img.shields.io/badge/python-3670A0?style=Flat&logo=python&logoColor=ffdd54)
[![Hatch project](https://img.shields.io/badge/%F0%9F%A5%9A-Hatch-4051b5.svg)](https://github.com/pypa/hatch)
[![linting - Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/charliermarsh/ruff/main/assets/badge/v0.json)](https://github.com/charliermarsh/ruff)
[![code style - Black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![types - Mypy](https://img.shields.io/badge/types-Mypy-blue.svg)](https://github.com/python/mypy)
[![License - MIT](https://img.shields.io/badge/license-MIT-9400d3.svg)](https://spdx.org/licenses/)

</div>

# pyselector

`pyselector` is a Python library for interactive item selection through external menu and launcher applications.

## Installation

**Using uv:**

```
uv add pyselector
```

**Using pip:**

```
pip install pyselector
```

### Requirements

- **Runtime:** Python **≥ 3.11**
- **Menu / Launcher** _(at least one supported application must be installed)_:
  - [`fzf`](https://github.com/junegunn/fzf)
  - [`Rofi`](https://github.com/davatorium/rofi)
  - [`dmenu`](https://tools.suckless.org/dmenu/)
  - [`bemenu`](https://github.com/Cloudef/bemenu)

### Usage

See [examples](./examples/example.py) for a complete runnable script.

<details>
<summary><strong>Example</strong></summary>

```py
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
```

</details>
