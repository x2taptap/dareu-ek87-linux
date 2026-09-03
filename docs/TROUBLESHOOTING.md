# Rozwiązywanie problemów

## `Permission denied` przy `/dev/hidrawN`

```bash
ls -l /dev/hidraw*
sudo ./install.sh
```

Po dodaniu do grupy `dareu` wyloguj się i zaloguj ponownie albo użyj:

```bash
newgrp dareu
```

Jeśli używasz systemd-logind, reguła zawiera `TAG+="uaccess"` — zwykle wystarczy
ponownie podłączyć odbiornik. Regułę można sprawdzić przez:

```bash
udevadm test /sys/class/hidraw/hidraw10
```

## `Nie znaleziono klawiatury Dareu`

- `lsusb | grep -i 260d` — powinno być `260d:0037` (odbiornik) lub
  `260d:0060` (klawiatura po kablu);
- `dareu-ek87 probe`, `dareu-ek87 doctor`;
- wskaż interfejs ręcznie: `dareu-ek87 --device /dev/hidraw10 info`;
- **odbiornik 2.4 GHz usypia** — naciśnij dowolny klawisz i spróbuj ponownie.

## `brak odpowiedzi z klawiatury (timeout)`

Firmware po zapisie profilu przez chwilę nie odpowiada. Sterownik ponawia
komendy automatycznie. Jeśli błąd wraca, odczekaj sekundę lub obudź klawiaturę.

## Klawiatura nie reaguje na zmiany

- sprawdź jasność: `dareu-ek87 brightness 100`;
- odśwież stan: `dareu-ek87 info`;
- po zmianie profilu urządzenie może chwilę zapisywać dane;
- odłącz i podłącz zasilanie, aby firmware wczytał profil z pamięci.

## Własny wzór nie świeci

- efekt 18 musi być obsługiwany przez strefę (`dareu-ek87 info`);
- wzór jest RAM-only — po power cycle wyślij go ponownie;
- sprawdź mapę: `dareu-ek87 layout`, `dareu-ek87 frame --test`;
- pojedyncze diody: `dareu-ek87 frame --cell R,C=FFFFFF`.

## Panel nie startuje

- port zajęty: `dareu-ek87 gui --port 9000`;
- brak przeglądarki: `dareu-ek87 gui --no-browser` i otwórz URL ręcznie;
- dostęp z sieci: `--host 0.0.0.0` tylko w zaufanej sieci (panel nie ma
  autoryzacji).

## Urządzenie zajęte

Oficjalne oprogramowanie (Windows w VM, web driver w Chrome) może trzymać
interfejs HID. Zamknij je i spróbuj ponownie.
