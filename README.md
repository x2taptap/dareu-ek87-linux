<div align="center">

![Dareu EK87 PRO — Linux driver](docs/assets/banner.svg)

# dareu-ek87-linux

**Lighting control for the Dareu EK87 PRO on Linux** — CLI and browser panel, pure Python, no kernel module.

![status](https://img.shields.io/badge/status-beta-orange)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![platform](https://img.shields.io/badge/platform-linux-informational)
![license](https://img.shields.io/badge/license-MIT-green)

[Install](#install) · [Quick start](#quick-start) · [Custom patterns](#custom-per-key-patterns) · [Docs](#documentation) · [Polski](README.pl.md)

</div>

---

## Highlights

- 🎛️ **Browser control panel** — effects, colours, speed, brightness and profiles, no packages to install.
- 🎨 **Per-key drawing** — paint individual keys on a keyboard or raw 6×17 grid view and stream the result live.
- ⚡ **32 built-in effects** with custom or random colours, speed, brightness and Wave direction.
- 🔌 **USB cable and 2.4 GHz receiver** — the receiver `TargetId` is auto-detected.
- 🧰 **Scriptable** — `--json` output, a diagnostics command (`doctor`) and a hardware-free test suite.
- 🪶 **Zero runtime dependencies** — Python standard library and `hidraw` only.

The protocol (TG / `FwType 0`) was reverse-engineered from Dareu's public web configurator at <https://dr.dareu.com/>.

> Independent project, not affiliated with Dareu. Use at your own risk.

## Supported hardware

| Device | USB ID | Status |
|---|---|---|
| Dareu EK87 PRO | `260D:0060` | ✅ Tested (firmware 1.1.7) |
| 2.4 GHz receiver | `260D:0037` | ✅ Tested |
| Other TG-protocol models | various | ⚠️ Likely works — verify the matrix map |

See [`docs/COMPATIBILITY.md`](docs/COMPATIBILITY.md) for details.

## Install

```bash
git clone https://github.com/x2taptap/dareu-ek87-linux.git
cd dareu-ek87-linux
sudo ./install.sh
```

The installer:

1. creates a `dareu` group and adds the invoking `sudo` user to it;
2. installs a udev rule for vendor ID `260d`;
3. fixes permissions on devices that are already plugged in;
4. installs `dareu-ek87` to `/usr/local/bin`, plus an icon and a menu entry.

After being added to the group, **log out and back in** (or run `newgrp dareu`), then verify:

```bash
dareu-ek87 doctor
```

Already have access to `/dev/hidraw*`? Skip the installer:

```bash
pipx install .
# or run straight from the checkout
./bin/dareu-ek87 doctor
```

## Quick start

```bash
dareu-ek87 info                  # device state
dareu-ek87 effects --details     # effects and what each one supports
dareu-ek87 color 33FF88          # solid colour
dareu-ek87 set wave --color 00A0FF --direction backward --speed 6
dareu-ek87 brightness 60
dareu-ek87 profile 2             # switch profile
dareu-ek87 gui                   # open the browser panel
```

Red-only reactive typing:

```bash
dareu-ek87 set reactive --color FF0000
```

## Custom per-key patterns

```bash
dareu-ek87 frame --fill FF0000
dareu-ek87 frame --key Esc=FF0000 --key Space=00FF00 --key Enter=0000FF
dareu-ek87 frame --cell 3,13=FFFFFF
dareu-ek87 frame --from-json examples/polish-flag.json
dareu-ek87 frame --test          # calibration pattern
dareu-ek87 layout                # key → matrix cell map
```

The **Custom pattern** card in `dareu-ek87 gui` offers a keyboard or raw 6×17 grid view, a colour palette, draw / erase tools and live sending.

> **Note:** a pattern uses effect 18 and is held in the keyboard's RAM, so send it again after a power cycle. The `fill` packet is deliberately not used over 2.4 GHz because it can reset the receiver.

## Documentation

| Document | Contents |
|---|---|
| [`docs/PROTOCOL.md`](docs/PROTOCOL.md) | Packets, commands and frames |
| [`docs/MATRIX.md`](docs/MATRIX.md) | 6×17 matrix and calibration |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Modules and data flow |
| [`docs/COMPATIBILITY.md`](docs/COMPATIBILITY.md) | Hardware compatibility |
| [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) | Common problems |
| [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md) | Tests and development |

> Documentation is in English. The Polish overview is available in
> [`README.pl.md`](README.pl.md).

## Requirements

- Linux with `hidraw`
- Python 3.10+ (standard library only)
- Access to `/dev/hidraw*` (via the installer or the `dareu` group)

## Tests

```bash
python3 -m unittest discover -s tests -t . -v
python3 tests/selftest.py
```

No keyboard needed — the suite runs against the simulator in `tests/fakes.py`. CI covers Python 3.10–3.13.

## Uninstall

```bash
sudo ./install.sh --uninstall
```

Removes the udev rule, symlink, icon and menu entry. The `dareu` group is left in place.

## Acknowledgements

Built on Dareu's public configurator and community work:
[`mateusands/open-ek75`](https://github.com/mateusands/open-ek75),
[`ThePaladini/ba-key308-macos`](https://github.com/ThePaladini/ba-key308-macos),
[`KitsuneSemCalda/Dareu-EK75-OpenRGB-Compat`](https://github.com/KitsuneSemCalda/Dareu-EK75-OpenRGB-Compat).

## License

[MIT](LICENSE)
