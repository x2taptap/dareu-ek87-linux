# Changelog

Wszystkie istotne zmiany są opisane tutaj. Format oparty na
[Keep a Changelog](https://keepachangelog.com/pl/1.1.0/), wersjonowanie
[SemVer](https://semver.org/lang/pl/).

## [1.1.0] — 2026-12-07

### Dodane

- panel rysowania własnego wzoru (StreamingFrame, efekt 18),
- wysyłanie całych wierszy matrycy 6×17 (poprawia ostatnią kolumnę),
- polecenia `frame --key`, `frame --cell`, `frame --from-json`,
- `dareu-ek87 layout` z podglądem mapy klawiszy,
- `--version`, testy `unittest`, CI, dokumentacja `docs/`.

### Poprawione

- mapowanie matrycy: dziury przy Enter, RShift, Menu/RCtrl/strzałkach
  oraz przesunięty rząd F1–Pause,
- ponawianie komend po zapisie profilu,
- czytelniejsze komunikaty o uśpionym odbiorniku 2.4 GHz.

## [1.0.0] — 2026-10-18

### Dodane

- sterownik efektów, kolorów, jasności, prędkości i profili,
- obsługa kabla i odbiornika 2.4 GHz,
- panel WWW,
- reguła udev i instalator.

## [0.2.0] — 2026-09-18

### Dodane

- CLI, GUI, testy na symulatorze.

## [0.1.0] — 2026-08-17

### Dodane

- pierwszy szkic protokołu TG i transportu hidraw.
