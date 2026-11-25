# dareu-ek87-linux (PL)

> 🇬🇧 English version: [`README.md`](README.md)

![status](https://img.shields.io/badge/status-beta-orange)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

![Dareu EK87 PRO — Linux driver](docs/assets/banner.svg)

Sterownik podświetlenia **Dareu EK87 PRO** dla Linuksa — w całości w Pythonie,
bez zależności runtime i bez modułu jądra. Obsługuje kabel USB oraz odbiornik
2.4 GHz. Powstał przez reverse engineering publicznego konfiguratora
<https://dr.dareu.com/> (protokół TG / `FwType 0`).

> Projekt niezależny, niepowiązany z Dareu. Używaj na własną odpowiedzialność.

## Możliwości

- odczyt modelu, firmware, numeru seryjnego, profili i stref LED;
- 32 efekty fabryczne, kolory własne/losowe, prędkość, jasność;
- kierunek animacji dla efektu Fala;
- profile zapisane w pamięci klawiatury;
- **własny wzór per-key** — panel rysowania i `LED_FRAME`;
- panel WWW bez instalowania paczek;
- kabel i odbiornik 2.4 GHz (autodetekcja TargetId);
- `--json`, diagnostyka i testy bez sprzętu.

## Wspierany sprzęt

| Element | PID | Status |
|---|---|---|
| Dareu EK87 PRO | `260D:0060` | ✅ testowane (firmware 1.1.7) |
| Odbiornik 2.4 GHz | `260D:0037` | ✅ testowane |
| Inne modele TG | różne | ⚠️ prawdopodobnie, sprawdź mapę matrycy |

Szczegóły: [`docs/COMPATIBILITY.md`](docs/COMPATIBILITY.md).

## Instalacja

```bash
git clone https://github.com/x2taptap/dareu-ek87-linux.git
cd dareu-ek87-linux
sudo ./install.sh
```

Instalator:

1. tworzy grupę `dareu` i dodaje do niej użytkownika z `sudo`;
2. instaluje regułę udev (VID `260d`);
3. nadaje uprawnienia już podłączonym węzłom;
4. instaluje `dareu-ek87` w `/usr/local/bin`, ikonę i wpis w menu.

Po dodaniu do grupy **wyloguj się i zaloguj ponownie** albo użyj
`newgrp dareu`. Sprawdzenie:

```bash
dareu-ek87 doctor
```

Alternatywnie, bez instalatora (jeśli masz już uprawnienia do hidraw):

```bash
pipx install .
# lub
./bin/dareu-ek87 doctor
```

## Szybki start

```bash
dareu-ek87 info                  # stan urządzenia
dareu-ek87 effects --details     # efekty i ich możliwości
dareu-ek87 color 33FF88          # stały kolor
dareu-ek87 set wave --color 00A0FF --direction backward --speed 6
dareu-ek87 brightness 60
dareu-ek87 profile 2             # przełącz profil
dareu-ek87 frame --test          # własny wzór: test mapy
dareu-ek87 gui                   # panel w przeglądarce
```

Przykład reaktywnego świecenia tylko na czerwono:

```bash
dareu-ek87 set reactive --color FF0000
```

## Własny wzór

```bash
dareu-ek87 frame --fill FF0000
dareu-ek87 frame --key Esc=FF0000 --key Space=00FF00 --key Enter=0000FF
dareu-ek87 frame --cell 3,13=FFFFFF
dareu-ek87 frame --from-json wzor.json
dareu-ek87 frame --from-json examples/polish-flag.json
dareu-ek87 layout                # mapa klawisz → komórka
```

W panelu `dareu-ek87 gui` jest karta **„Własny wzór”**: widok klawiatury lub
surowej siatki 6×17, paleta kolorów, rysowanie i gumka, wysyłanie na żywo.

Ważne: wzór ustawia efekt 18 i jest trzymany w RAM klawiatury — po odłączeniu
zasilania wyślij go ponownie. Nie używamy pakietu „fill” przez 2.4 GHz, bo
potrafi zresetować odbiornik.

## Dokumentacja

| Dokument | Zawartość |
|---|---|
| [`docs/PROTOCOL.md`](docs/PROTOCOL.md) | pełny opis pakietów, komend i klatek |
| [`docs/MATRIX.md`](docs/MATRIX.md) | mapa 6×17 i kalibracja |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | moduły i przepływ danych |
| [`docs/COMPATIBILITY.md`](docs/COMPATIBILITY.md) | zgodność sprzętowa |
| [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) | typowe problemy |
| [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md) | testy i rozwój |

> Pełna dokumentacja techniczna jest po angielsku w [`docs/`](docs/); ten plik
> to polskie wprowadzenie do projektu.

## Wymagania

- Linux z `hidraw`;
- Python 3.10+ (tylko biblioteka standardowa);
- uprawnienia do `/dev/hidraw*` (instalator lub grupa `dareu`).

## Testy

```bash
python3 -m unittest discover -s tests -t . -v
python3 tests/selftest.py
```

Nie wymagają klawiatury — używają symulatora z `tests/fakes.py`. CI uruchamia
testy na Pythonie 3.10–3.13.

## Odinstalowanie

```bash
sudo ./install.sh --uninstall
```

Usuwa regułę udev, dowiązanie, ikonę i wpis w menu. Grupa `dareu` zostaje
w systemie.

## Podziękowania

Protokół został rozpoznany dzięki publicznemu konfiguratorowi Dareu oraz
projektom społeczności: [`mateusands/open-ek75`](https://github.com/mateusands/open-ek75),
[`ThePaladini/ba-key308-macos`](https://github.com/ThePaladini/ba-key308-macos),
[`KitsuneSemCalda/Dareu-EK75-OpenRGB-Compat`](https://github.com/KitsuneSemCalda/Dareu-EK75-OpenRGB-Compat).

## Licencja

[MIT](LICENSE).
