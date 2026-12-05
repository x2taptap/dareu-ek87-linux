# Hardware compatibility

## Confirmed

| Item | Value |
|---|---|
| Keyboard | Dareu EK87 PRO |
| Keyboard PID | `0x260D:0x0060` (`Model: TK51CF`) |
| 2.4 GHz receiver | `0x260D:0x0037` (`USB 2.4G Receiver`) |
| Tested firmware | 1.1.7 |
| Protocol | TG / `FwType 0`, 64-byte feature report |
| LED regions | `1` — key matrix, `6 × 17` |
| Effects reported by firmware | 22 (including StreamingFrame 18) |

Live testing covered: reading metadata, setting effects, colour, speed,
brightness and profile, and sending a custom frame (`LED_FRAME`).

## Likely compatible

Any Dareu keyboard with `FwType 0` and a 64-byte report may use the same
protocol. The `ek87/data/products.json` database contains 185 models from
Dareu's public catalogue. Before use, check the PID in `dareu-ek87 info` and
the map in `docs/MATRIX.md` — other models may have a different matrix.

## Known hardware defects

- **Esc LED red channel on some units.** On at least one EK87 PRO the red
  channel of the Esc LED (matrix cell `0,0`) is dead: pure red lights nothing,
  white appears cyan, while green and blue work normally. This is a fault in
  the LED itself, not a driver bug — static colours that contain red will look
  wrong on that key. `test-led --cell 0,0 --channels` reproduces it.

## Limitations

- Configuration through the 2.4 GHz receiver works, but the receiver sleeps
  with the keyboard; press any key before sending a command.
- A custom pattern frame lives in the keyboard's RAM — it must be sent again
  after a power cycle.
- `LED_CMD_CUSTOM` (8) and effects 13–17 are not used because they are not
  implemented in the public web driver for this model.
- There is no firmware update or keymap support — only backlighting.
