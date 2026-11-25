# Development

## Requirements

- Python 3.10+ (no runtime dependencies),
- Linux with `/dev/hidraw*`,
- optional: `ruff` and `build` (`pip install -e '.[dev]'`).

## First run

```bash
git clone <repo> dareu-ek87-linux
cd dareu-ek87-linux
python3 -m unittest discover -s tests -t . -v
python3 tests/selftest.py
./bin/dareu-ek87 --help
```

The tests need no keyboard — they use `tests/fakes.py`.

## Test layout

| File | Scope |
|---|---|
| `tests/selftest.py` | fast smoke test of the whole flow |
| `tests/test_protocol.py` | packet and frame construction |
| `tests/test_effects.py` | effects, colours, brightness |
| `tests/test_layout.py` | key and matrix map |
| `tests/test_device.py` | simulated device and `send_frame` |
| `tests/test_cli.py` | parser and CLI helper functions |

## Adding a new effect

1. Add an entry to `EFFECTS` in `ek87/effects.py`.
2. Update `CUSTOM_COLOR_EFFECTS`, `NO_SPEED_EFFECTS` and
   `DIRECTION_EFFECTS` if applicable.
3. Add a test in `tests/test_effects.py`.
4. Check on hardware: `dareu-ek87 set <name> --color ...`.
5. Update `docs/PROTOCOL.md`.

## Matrix mapping

The map lives in `ek87/layout.py`. After a change:

```bash
dareu-ek87 layout
dareu-ek87 frame --test
python3 -m unittest discover -s tests -t . -v
```

If you have a different unit/model, follow `docs/MATRIX.md` and open an issue
with the PID, firmware and `frame --test` result.

## Style

- `ruff check .` (configuration in `pyproject.toml`),
- lines up to 100 characters (E501 disabled),
- type hints and `from __future__ import annotations`,
- CLI/GUI messages and documentation in English.

## Commits

Conventional Commits, for example:

```
feat(cli): add per-key pattern drawing
fix(device): retry after firmware flash write
docs: document LED matrix holes
test: cover dongle handshake
```
