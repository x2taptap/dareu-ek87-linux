"""Physical key layout of the Dareu EK87 PRO (6 x 17 LED matrix).

The firmware addresses LEDs row-major, packing each physical row from
column 0.  Labels below are used only for the drawing panel; the protocol
itself knows nothing about key names.

Each ``Key`` carries the *matrix column* it lights up (``cell``); the row is
the index in ``ROWS``.  Widths are in keyboard units (1u = a normal letter
key) and are used only for drawing the keyboard in the web panel.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Key:
    label: str
    cell: int
    width: float = 1.0
    gap: float = 0.0  # extra space inserted before this key (cosmetic)


def _letters(text: str, start: int) -> list[Key]:
    return [Key(ch, start + i) for i, ch in enumerate(text)]


ROWS: tuple[tuple[Key, ...], ...] = (
    # row 0 – function row (16 keys)
    tuple(
        [Key("Esc", 0)]
        + [Key(f"F{i}", i) for i in range(1, 13)]
        + [Key("PrtSc", 13, gap=0.5), Key("ScrLk", 14), Key("Pause", 15)]
    ),
    # row 1 – numbers (17 keys, all columns used)
    tuple(
        [Key("`", 0)]
        + [Key(str(i), i) for i in range(1, 10)]
        + [Key("0", 10), Key("-", 11), Key("=", 12), Key("Backspace", 13, width=2.0)]
        + [Key("Ins", 14, gap=0.5), Key("Home", 15), Key("PgUp", 16)]
    ),
    # row 2 – QWERTY (17 keys, all columns used)
    tuple(
        [Key("Tab", 0, width=1.5)]
        + _letters("QWERTYUIOP", 1)
        + [Key("[", 11), Key("]", 12), Key("\\", 13, width=1.5)]
        + [Key("Del", 14, gap=0.5), Key("End", 15), Key("PgDn", 16)]
    ),
    # row 3 – home row (13 keys)
    tuple(
        [Key("Caps", 0, width=1.75)]
        + _letters("ASDFGHJKL", 1)
        + [Key(";", 10), Key("'", 11), Key("Enter", 12, width=2.25)]
    ),
    # row 4 – bottom letter row (13 keys)
    tuple(
        [Key("LShift", 0, width=2.25)]
        + _letters("ZXCVBNM", 1)
        + [Key(",", 8), Key(".", 9), Key("/", 10)]
        + [Key("RShift", 11, width=2.75, gap=0.5), Key("Up", 12, gap=0.5)]
    ),
    # row 5 – modifiers and arrows (11 keys)
    tuple(
        [
            Key("LCtrl", 0, 1.25),
            Key("Win", 1, 1.25),
            Key("Alt", 2, 1.25),
            Key("Space", 3, 6.25),
            Key("RAlt", 4, 1.25),
            Key("Fn", 5, 1.25),
            Key("Menu", 6, 1.25, gap=0.5),
            Key("RCtrl", 7, 1.25),
            Key("Left", 8, gap=0.5),
            Key("Down", 9),
            Key("Right", 10),
        ]
    ),
)

MATRIX_ROWS = len(ROWS)
MATRIX_COLS = max(key.cell for row in ROWS for key in row) + 1

# label -> (row, column); useful for diagnostics and per-key addressing.
KEY_CELLS: dict[str, tuple[int, int]] = {
    key.label: (r, key.cell) for r, row in enumerate(ROWS) for key in row
}


def as_dict() -> dict:
    """Serialisable layout for the web panel."""
    return {
        "rows": [
            [
                {
                    "label": key.label,
                    "cell": key.cell,
                    "width": key.width,
                    "gap": key.gap,
                }
                for key in row
            ]
            for row in ROWS
        ],
        "matrix": [MATRIX_ROWS, MATRIX_COLS],
    }


__all__ = [
    "Key",
    "ROWS",
    "KEY_CELLS",
    "MATRIX_ROWS",
    "MATRIX_COLS",
    "as_dict",
]
