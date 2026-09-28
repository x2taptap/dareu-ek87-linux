# Protokół HID (TG / FwType 0)

Ten dokument opisuje warstwę, którą sterownik wysyła do klawiatury. Została
odtworzona z publicznego konfiguratora Dareu (`https://dr.dareu.com/`) oraz
weryfikowana na EK87 PRO (PID `0x260D:0x0060`, firmware 1.1.7). Nie jest to
dokumentacja oficjalna.

## Transport

Konfiguracja odbywa się przez **HID feature report**:

- rozmiar: 64 bajty danych,
- report ID: `0` (przewód i odbiornik 2.4 GHz),
- na Linuksie wywołanie `ioctl(HIDIOCSFEATURE)` wymaga bufora z wiodącym
  bajtem report ID, więc sterownik wysyła 65 bajtów: `0x00` + 64 bajty pakietu;
- niektóre jądra zwracają odpowiedź również z wiodącym bajtem report ID —
  `ek87.transport` wykrywa oba układy automatycznie.

Interfejs vendora ma `usage_page = 0xFF00`; wybór właściwego `/dev/hidraw*`
odbywa się przez próbę odczytu firmware, a nie przez numer interfejsu.

## Pakiet

```
offset  pole          znaczenie
0       status        request: TargetId (0 = urządzenie, 0x10… = slot dongla)
                      reply:   status, młodszy nibble == 2 oznacza OK
1       size          długość ładunku (SET) / oczekiwana długość (GET)
2       class         klasa komendy
3       command       bit 7 = 1 dla GET, 0 dla SET
4       profile       numer profilu (1-based, 0 = brak)
5       reserved      zawsze 0
6…      payload       dane, liczby wielobajtowe big-endian
```

Odpowiedź jest przyjmowana, gdy `(reply[0] & 0x0F) == 0x02`. Klasy:

| Wartość | Klasa |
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

## Komendy używane przez sterownik

### Device (klasa 0)

| Cmd | Kierunek | Ładunek | Odpowiedź |
|---|---|---|---|
| `0x80` | GET | — | firmware major/minor/patch |
| `0x82` | GET | — | 16-bajtowy numer seryjny |
| `0xA0` | GET | — | stan slotów odbiornika |

`0xA0` zwraca: liczbę slotów, a potem trójki `{status, PID hi, PID lo}`.
Slot `i` ma TargetId `(i + 1) << 4`; status `1` oznacza aktywne połączenie.

### Lighting (klasa 3)

| Cmd | Kierunek | Ładunek | Odpowiedź |
|---|---|---|---|
| `0x80` | GET | — | wielopakietowa lista stref LED |
| `0x81` | GET | `region` | typ, FPS, `rows`, `cols`, liczba i lista efektów |
| `0x82` | GET | `region` | efekt, flag, speed, liczba kolorów, RGB… |
| `0x02` | SET | `region, effect, flag, speed, count, RGB…` | — |
| `0x83` | GET | `region` (size 2) | jasność 0–255 |
| `0x03` | SET | `region, brightness` | — |
| `0x04` | SET-only | klatka wzoru | brak odpowiedzi |

Wielopakietowe odczyty: pierwszy GET ma `size=1` i zwraca całkowitą długość
w bajcie 6; kolejne GET-y mają ładunek `[total, offset]` i zwracają do 48
bajtów danych od bajtu 8.

### Profile (klasa 5)

| Cmd | Kierunek | Ładunek | Odpowiedź |
|---|---|---|---|
| `0x80` | GET | — | wielopakietowa lista profili |
| `0x83` | GET | — | aktywny profil w bajcie 4 |
| `0x03` | SET | profil w bajcie 4 | — |

## Efekty

Pełna tabela znajduje się w `ek87/effects.py`. Identyfikatory odpowiadają
oficjalnemu konfiguratorowi (`TG_LIGHT_EFFECT_INDEX`):

| ID | Efekt | ID | Efekt |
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

- `flag` to kierunek animacji: `0x00` = do przodu, `0x02` = do tyłu.
  Oficjalny konfigurator udostępnia go tylko dla efektu Fala.
- `speed` w UI ma zakres 1–10; firmware przechowuje też 0.
- `colors` to lista RGB. Pusta lista oznacza paletę automatyczną/losową.
- Jasność jest bajtem 0–255; UI pokazuje procent (`round(value * 100 / 255)`).

## StreamingFrame (własny wzór)

1. Ustaw efekt 18 dla wybranej strefy (`0x02`).
2. Wyślij po jednym pakiecie na wiersz matrycy, komendą `0x04` (SET-only):

```
payload[0]      region
payload[1]      flagi: 0x01, w ostatnim pakiecie całej klatki 0x81
payload[2]      wiersz 0..5
payload[3]      pierwsza kolumna
payload[4]      ostatnia kolumna (włącznie)
payload[5…]     R,G,B dla kolejnych kolumn
size            = 6 + 3 × liczba_diod
```

Wiersz EK87 ma 17 diod; 5 bajtów nagłówka + 51 bajtów RGB mieści się w raporcie
64-bajtowym, więc cały wiersz idzie w jednym pakiecie.

Uwagi:

- pakiet „wypełnij całą strefę” (`flagi=0x03`) **nie** jest używany — na
  odbiorniku 2.4 GHz potrafi zresetować urządzenie;
- klatka jest trzymana w RAM: przeżywa wyłączenie podświetlenia, ale nie
  odłączenie zasilania;
- efekt 18 jest zapisywany w profilu, więc po ponownym połączeniu trzeba
  ponowić klatkę.

## Dongle 2.4 GHz

1. Otwórz interfejs odbiornika (`0x260D:0x0037`).
2. `GET 0xA0` zwraca listę slotów.
3. Wybierz pierwszy slot ze statusem `1`; ustaw TargetId `(slot + 1) << 4`.
4. Wszystkie kolejne komendy wyglądają tak samo jak po kablu.

Odbiornik odpowiada na `0xA0` nawet gdy klawiatura śpi (status `0`), ale
prawdziwe komendy wymagają aktywnych klawiszy — naciśnij dowolny klawisz, aby
obudzić klawiaturę.

## Źródła

- publiczny konfigurator: `https://dr.dareu.com/`, pliki `js/device/tgdevice.js`,
  `js/lighting.js`, `pages/subpage/tg/module/ledregion.html`;
- profile produktów: `https://dr.dareu.com/products/<PID>/<PID>.json`;
- projekty społeczności: `mateusands/open-ek75`,
  `ThePaladini/ba-key308-macos`, `KitsuneSemCalda/Dareu-EK75-OpenRGB-Compat`.
