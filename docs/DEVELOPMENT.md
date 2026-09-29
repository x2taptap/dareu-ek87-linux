# Rozwój projektu

## Wymagania

- Python 3.10+ (bez zależności runtime),
- Linux z `/dev/hidraw*`,
- opcjonalnie: `ruff` i `build` (`pip install -e '.[dev]'`).

## Pierwsze uruchomienie

```bash
git clone <repo> dareu-ek87-linux
cd dareu-ek87-linux
python3 -m unittest discover -s tests -t . -v
python3 tests/selftest.py
./bin/dareu-ek87 --help
```

Testy nie wymagają klawiatury — używają `tests/fakes.py`.

## Struktura testów

| Plik | Zakres |
|---|---|
| `tests/selftest.py` | szybki test dymny całego przepływu |
| `tests/test_protocol.py` | budowa pakietów, klatki |
| `tests/test_effects.py` | efektory, kolory, jasność |
| `tests/test_layout.py` | mapa klawiszy i Matrycy |
| `tests/test_device.py` | symulowane urządzenie i `send_frame` |
| `tests/test_cli.py` | parser i pomocnicze funkcje CLI |

## Dodawanie nowego efektu

1. Dodaj wpis do `EFFECTS` w `ek87/effects.py`.
2. Zaktualizuj `CUSTOM_COLOR_EFFECTS`, `NO_SPEED_EFFECTS`,
   `DIRECTION_EFFECTS`, jeśli dotyczy.
3. Dodaj test w `tests/test_effects.py`.
4. Sprawdź na sprzęcie: `dareu-ek87 set <nazwa> --color ...`.
5. Zaktualizuj `docs/PROTOCOL.md`.

## Mapowanie matrycy

Mapa jest w `ek87/layout.py`. Po zmianie:

```bash
dareu-ek87 layout
dareu-ek87 frame --test
python3 -m unittest discover -s tests -t . -v
```

Jeśli masz inny egzemplarz/model, postępuj według `docs/MATRIX.md` i dodaj
zgłoszenie z PID, firmware i wynikiem `frame --test`.

## Styl

- `ruff check .` (konfiguracja w `pyproject.toml`),
- linie do 100 znaków (E501 wyłączone),
- type hints i `from __future__ import annotations`,
- komunikaty CLI/GUI po polsku; kod i nazwy po angielsku.

## Commity

Konwencja Conventional Commits, np.:

```
feat(cli): add per-key pattern drawing
fix(device): retry after firmware flash write
docs: document LED matrix holes
test: cover dongle handshake
```
