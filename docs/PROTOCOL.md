# HID protocol (TG / FwType 0)

This document describes the layer the driver sends to the keyboard. It was
reconstructed from Dareu's public configurator (`https://dr.dareu.com/`) and
verified on the EK87 PRO (PID `0x260D:0x0060`, firmware 1.1.7). It is not
official documentation.

## Transport

Configuration happens through **HID feature reports**:

- size: 64 data bytes,
- report ID: `0` (both cable and 2.4 GHz receiver),
- on Linux the `ioctl(HIDIOCSFEATURE)` call expects a buffer with a leading
  report-ID byte, so the driver sends 65 bytes: `0x00` + 64 packet bytes;
- some kernels also return the reply with a leading report-ID byte —
  `ek87.transport` detects both layouts automatically.

The vendor interface has `usage_page = 0xFF00`; the right `/dev/hidraw*` is
selected by probing the firmware read rather than by interface number.

## Packet

```
offset  field         meaning
0       status        request: TargetId (0 = device, 0x10… = dongle slot)
                      reply:   status, low nibble == 2 means OK
1       size          payload length (SET) / expected length (GET)
2       class         command class
3       command       bit 7 = 1 for GET, 0 for SET
4       profile       profile number (1-based, 0 = none)
5       reserved      always 0
6…      payload       data, multi-byte numbers are big-endian
```

A reply is accepted when `(reply[0] & 0x0F) == 0x02`. Classes:

| Value | Class |
|---|---|
| 0 | `DEVICE` |
| 1 | `KEY` |
| 2 | `BUTTON` |
| 3 | `LIGHTING` |
| 4 | `SENSOR` |
| 5 | `PROFILE` |
| 6 | `MACRO` |
| 7 | `POWER` |
| 13 | `MAGNETIC_AXIS` |

## Commands used by the driver

### Device (class 0)

| Cmd | Direction | Payload | Reply |
|---|---|---|---|
| `0x80` | GET | — | firmware major/minor/patch |
| `0x82` | GET | — | 16-byte serial number |
| `0xA0` | GET | — | receiver slot state |

`0xA0` returns the number of slots followed by triples
`{status, PID hi, PID lo}`. Slot `i` has TargetId `(i + 1) << 4`; status `1`
means an active connection.

### Lighting (class 3)

| Cmd | Direction | Payload | Reply |
|---|---|---|---|
| `0x80` | GET | — | multi-packet list of LED regions |
| `0x81` | GET | `region` | type, FPS, `rows`, `cols`, effect count and list |
| `0x82` | GET | `region` | effect, flag, speed, colour count, RGB… |
| `0x02` | SET | `region, effect, flag, speed, count, RGB…` | — |
| `0x83` | GET | `region` (size 2) | brightness 0–255 |
| `0x03` | SET | `region, brightness` | — |
| `0x04` | SET-only | pattern frame | no reply |

Multi-packet reads: the first GET uses `size=1` and returns the total length
in byte 6; subsequent GETs carry the payload `[total, offset]` and return up to
48 data bytes starting at byte 8.

### Profiles (class 5)

| Cmd | Direction | Payload | Reply |
|---|---|---|---|
| `0x80` | GET | — | multi-packet profile list |
| `0x83` | GET | — | active profile in byte 4 |
| `0x03` | SET | profile in byte 4 | — |

## Effects

The full table lives in `ek87/effects.py`. The identifiers match the official
configurator (`TG_LIGHT_EFFECT_INDEX`):

| ID | Effect | ID | Effect |
|---|---|---|---|
| 0 | Off | 17 | CustomFrame5 |
| 1 | Static | 18 | StreamingFrame |
| 2 | Breathing | 19 | Lap |
| 3 | Neon | 20 | RainbowW |
| 4 | Reactive | 21 | LightWave |
| 5 | Wave | 22 | SteadyStream |
| 6 | Raindrop | 23 | StartUp |
| 7 | Gather | 24 | AreaReactive |
| 8 | Ripple | 25 | LineReactive |
| 9 | RunningLight | 26 | Waterfall |
| 10 | Rotate | 27 | Scanning |
| 11 | Starlit | 28 | Heartbeat |
| 12 | Heatup | 29 | Fluxay |
| 13–17 | CustomFrame1–5 | 30 | HeartBreath |
| | | 31 | MoonBreath |
| | | 32 | StarBreath |

- `flag` is the animation direction: `0x00` = forward, `0x02` = backward.
  The official configurator only exposes it for the Wave effect.
- `speed` ranges from 1–10 in the UI; the firmware also stores 0.
- `colors` is a list of RGB triples. An empty list means an
  automatic/random palette.
- Brightness is a 0–255 byte; the UI shows a percentage
  (`round(value * 100 / 255)`).

## StreamingFrame (custom pattern)

1. Set effect 18 for the selected region (`0x02`).
2. Send one packet per matrix row with command `0x04` (SET-only):

```
payload[0]      region
payload[1]      flags: 0x01, 0x81 in the last packet of the whole frame
payload[2]      row 0..5
payload[3]      first column
payload[4]      last column (inclusive)
payload[5…]     R,G,B for consecutive columns
size            = 6 + 3 × LED count
```

An EK87 row has 17 LEDs; 5 header bytes + 51 RGB bytes fit in a 64-byte
report, so a whole row travels in a single packet.

Notes:

- the "fill the whole region" packet (flags `0x03`) is **not** used — it can
  reset the device through the 2.4 GHz receiver;
- the frame lives in RAM: it survives a backlight-off, but not a power cycle;
- effect 18 is saved in the profile, so the frame must be re-sent after
  reconnecting.

## 2.4 GHz dongle

1. Open the receiver interface (`0x260D:0x0037`).
2. `GET 0xA0` returns the slot list.
3. Pick the first slot with status `1`; set TargetId `(slot + 1) << 4`.
4. All following commands look the same as over a cable.

The receiver answers `0xA0` even while the keyboard sleeps (status `0`), but
real commands require active keys — press any key to wake the keyboard.

## Sources

- public configurator: `https://dr.dareu.com/`, files
  `js/device/tgdevice.js`, `js/lighting.js`,
  `pages/subpage/tg/module/ledregion.html`;
- product profiles: `https://dr.dareu.com/products/<PID>/<PID>.json`;
- community projects: `mateusands/open-ek75`,
  `ThePaladini/ba-key308-macos`,
  `KitsuneSemCalda/Dareu-EK75-OpenRGB-Compat`.
