# Architecture

The project is deliberately small and has no runtime dependencies. The whole
driver is a userspace layer on top of `/dev/hidraw*` — no kernel module is
required.

```
                  ┌──────────────────────────┐
                  │        ek87.cli          │
                  │  parser, commands, JSON  │
                  └───────┬──────────┬───────┘
                          │          │
              ┌───────────▼──┐   ┌───▼────────────┐
              │ ek87.gui     │   │ ek87.device    │
              │ HTTP + HTML  │   │ device logic   │
              └───────┬──────┘   └───┬────────┬────┘
                      │              │        │
                      │      ┌───────▼──┐  ┌──▼─────────┐
                      │      │ transport│  │ protocol   │
                      │      │ hidraw   │  │ packets    │
                      │      └───────┬──┘  └──┬─────────┘
                      │              │        │
                      │        /dev/hidraw*   │
                      │                       │
                ┌─────▼─────┐          ┌──────▼─────┐
                │ webui.html│          │ effects.py │
                │ drawing   │          │ layout.py  │
                └───────────┘          └────────────┘
```

## Modules

| File | Role |
|---|---|
| `ek87/protocol.py` | builds 64-byte reports, class/command constants, `frame_packet` |
| `ek87/transport.py` | `HIDIOCSFEATURE`/`HIDIOCGFEATURE`, report layout autodetection, hidraw enumeration |
| `ek87/device.py` | dongle detection, handshake, metadata reads, effects, brightness, frames |
| `ek87/effects.py` | effect names, effect capabilities, colours, conversions |
| `ek87/layout.py` | physical EK87 layout and key → matrix cell map |
| `ek87/cli.py` | the `dareu-ek87` command-line interface |
| `ek87/gui.py` | local HTTP server and panel API |
| `ek87/webui.html` | panel: effects, colours, pattern drawing |

## Data flow

1. `DareuKeyboard.open()` finds the 260D interface, probes the report layout,
   and then `_identify()`:
   - for the 2.4 GHz receiver it reads the slots (`0xA0`), picks the active one
     and sets the TargetId;
   - it reads the firmware, serial number, profiles, LED regions and current
     state.
2. `send_frame()` selects effect 18 (if needed) and sends one `LED_FRAME`
   packet per matrix row. These packets are SET-only — no ACK polling.
3. Reading the state (`refresh`) builds `RegionState` objects that feed the
   CLI/GUI and the JSON output.

## Design decisions

- **No hidapi/libusb** — direct `ioctl` calls on hidraw; works on every
  distribution with Python 3.10+ and needs no compilation.
- **64/65-byte autodetection** — different kernels treat report ID 0
  differently.
- **Command retries** — the firmware stops responding briefly after a profile
  write; `cmd()` retries 3 times, `open()` 4 times.
- **No fill packet** — over 2.4 GHz it can reset the receiver; we always send
  whole rows.
- **Matrix map separated from the UI** — `layout.py` is the single source of
  truth for the keyboard view and `--key`.

## Tests

`tests/selftest.py` is a fast smoke test against the simulator.
`tests/test_*.py` are `unittest` suites (protocol, effects, layout, device,
CLI). They need neither hardware nor permissions. CI runs both suites.
