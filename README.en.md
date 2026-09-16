# dareu-ek87-linux

Linux driver and web panel for the **Dareu EK87 PRO** RGB keyboard. Pure
Python, no runtime dependencies, no kernel module. Works over USB and the
2.4 GHz receiver.

The protocol was reverse-engineered from Dareu's public web configurator
(<https://dr.dareu.com/>, TG / `FwType 0`). This is an independent project,
not affiliated with Dareu.

> Polish documentation is the primary one: [`README.md`](README.md).

## Features

- read model, firmware, serial, profiles and LED regions;
- 32 effects, custom/random colours, speed, brightness;
- direction control for the Wave effect;
- keyboard-stored profiles;
- **per-key custom patterns** with a browser drawing panel;
- wired USB and 2.4 GHz dongle (automatic TargetId);
- `--json`, diagnostics and hardware-free tests.

## Install

```bash
git clone https://github.com/<YOUR_USER>/dareu-ek87-linux.git
cd dareu-ek87-linux
sudo ./install.sh
dareu-ek87 doctor
```

After the installer adds you to the `dareu` group, log out and back in (or use
`newgrp dareu`). Without the installer:

```bash
pipx install .
# or
./bin/dareu-ek87 doctor
```

## Usage

```bash
dareu-ek87 info
dareu-ek87 effects --details
dareu-ek87 color 33FF88
dareu-ek87 set wave --color 00A0FF --direction backward --speed 6
dareu-ek87 brightness 60
dareu-ek87 frame --test
dareu-ek87 frame --key Esc=FF0000 --key Space=00FF00
dareu-ek87 gui
```

## Documentation

- [`docs/PROTOCOL.md`](docs/PROTOCOL.md) — packet layout, commands, frames;
- [`docs/MATRIX.md`](docs/MATRIX.md) — 6×17 LED matrix and calibration;
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — modules and data flow;
- [`docs/COMPATIBILITY.md`](docs/COMPATIBILITY.md) — tested hardware;
- [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md);
- [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md).

## Tests

```bash
python3 -m unittest discover -s tests -t . -v
python3 tests/selftest.py
```

## License

MIT.
