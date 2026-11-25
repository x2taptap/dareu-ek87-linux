# Changelog

All notable changes are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versioning
follows [SemVer](https://semver.org/).

## [1.1.0] — 2026-12-07

### Added

- custom pattern drawing panel (StreamingFrame, effect 18),
- sending whole 6×17 matrix rows (fixes the last column),
- `frame --key`, `frame --cell` and `frame --from-json` commands,
- `dareu-ek87 layout` with a key map preview,
- `--version`, `unittest` suites, CI and the `docs/` documentation.

### Fixed

- matrix mapping: holes around Enter, RShift, Menu/RCtrl/arrows and the
  shifted F1–Pause row,
- command retries after a profile write,
- clearer messages about the sleeping 2.4 GHz receiver.

## [1.0.0] — 2026-10-18

### Added

- effects, colours, brightness, speed and profile driver,
- cable and 2.4 GHz receiver support,
- web panel,
- udev rule and installer.

## [0.2.0] — 2026-09-18

### Added

- CLI, GUI and simulator tests.

## [0.1.0] — 2026-08-17

### Added

- first draft of the TG protocol and hidraw transport.
