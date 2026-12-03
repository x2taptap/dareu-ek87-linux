# EK87 PRO LED matrix

The driver addresses LEDs by `(row, column)` — exactly the way the `LED_FRAME`
command (`0x04`) does. The matrix has **6 × 17** cells, but not all of them are
occupied: wide keys and gaps between key groups leave holes. That is why you
cannot paint "key by key" with a linear index.

## Map

Legend: `·` = no LED in this cell.

```
        c0     c1    c2   c3   c4   c5   c6   c7   c8   c9   c10  c11  c12  c13  c14  c15  c16
r0       Esc   ·     F1   F2   F3   F4   F5   F6   F7   F8   F9   F10  F11  F12  PrtSc ScrLk Pause
r1       `     1     2    3    4    5    6    7    8    9    0    -    =    Bksp Ins  Home PgUp
r2       Tab   Q     W    E    R    T    Y    U    I    O    P    [    ]    \    Del  End  PgDn
r3       Caps  A     S    D    F    G    H    J    K    L    ;    '    ·    Enter ·   ·    ·
r4       LShift Z    X    C    V    B    N    M    ,    .    /    ·    ·    RShift ·  ·   Up
r5       LCtrl Win   Alt  ·    ·    ·    ·    Space ·    RAlt ·   Fn   Menu RCtrl Left Down Right
```

The cases that caused the most trouble:

| Key | Cell |
|---|---|
| Esc | `(0, 0)` — column 1 is empty |
| Pause/Break | `(0, 16)` |
| Enter | `(3, 13)` — a hole at `(3, 12)` |
| Right Shift | `(4, 13)` |
| Up | `(4, 16)` |
| Space | `(5, 7)` — wide key, a single LED |
| Menu | `(5, 12)` |
| Right Ctrl | `(5, 13)` |
| Left / Down / Right | `(5, 14)`, `(5, 15)`, `(5, 16)` |

The full map lives in `ek87/layout.py` (`KEY_CELLS`). Terminal preview:

```bash
dareu-ek87 layout
dareu-ek87 --json layout
```

## Drawing

```bash
# whole matrix
dareu-ek87 frame --fill FF0000

# individual keys — by name
dareu-ek87 frame --key Esc=FF0000 --key Space=00FF00 --key Enter=0000FF

# raw cells
dareu-ek87 frame --cell 0,1=FF0000 --cell 3,13=00FF00

# test pattern (a different colour per row)
dareu-ek87 frame --test
```

In the web panel, select the **Custom pattern** card. The keyboard view uses
the same map; the **6×17 grid** view shows raw cells and is useful for
diagnostics.

## Calibrating another unit / PID

The map was established for the EK87 PRO (PID `0060`, firmware 1.1.7). Another
unit or another model with the same protocol may have different holes.
Procedure:

1. `dareu-ek87 frame --test` — each row has a different colour; note which
   keys are dark and which colour appears on the neighbouring key.
2. `dareu-ek87 frame --cell R,C=FFFFFF` — light a single cell to check which
   key actually lights up.
3. Fix `cell` in `ek87/layout.py` and run
   `python3 -m unittest discover -s tests -t .`.
4. Update this document.

For wide keys (Space, Enter, Shift) the firmware usually has **one** LED even
though the key spans several columns. Do not paint the whole range rigidly —
you need the exact cell.
