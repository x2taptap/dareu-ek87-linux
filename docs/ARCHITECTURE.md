# Architektura

Projekt jest celowo mały i nie ma zależności runtime. Cały sterownik to warstwa
userspace nad `/dev/hidraw*` — nie trzeba instalować modułu jądra.

```
                  ┌──────────────────────────┐
                  │        ek87.cli          │
                  │  parser, komendy, JSON   │
                  └───────┬──────────┬───────┘
                          │          │
              ┌───────────▼──┐   ┌───▼────────────┐
              │ ek87.gui     │   │ ek87.device    │
              │ HTTP + HTML  │   │ logika urządzenia│
              └───────┬──────┘   └───┬────────┬────┘
                      │              │        │
                      │      ┌───────▼──┐  ┌──▼─────────┐
                      │      │ transport│  │ protocol   │
                      │      │ hidraw   │  │ pakiety    │
                      │      └───────┬──┘  └──┬─────────┘
                      │              │        │
                      │        /dev/hidraw*   │
                      │                       │
                ┌─────▼─────┐          ┌──────▼─────┐
                │ webui.html│          │ effects.py │
                │ rysowanie │          │ layout.py  │
                └───────────┘          └────────────┘
```

## Moduły

| Plik | Rola |
|---|---|
| `ek87/protocol.py` | budowa 64-bajtowych raportów, stałe klas/komend, `frame_packet` |
| `ek87/transport.py` | `HIDIOCSFEATURE`/`HIDIOCGFEATURE`, autodetekcja układu raportu, enumeracja hidraw |
| `ek87/device.py` | wykrywanie dongla, handshake, odczyt metadanych, efekty, jasność, klatki |
| `ek87/effects.py` | nazwy efektów PL/EN, możliwości efektów, kolory, przeliczniki |
| `ek87/layout.py` | fizyczny układ EK87 i mapa klawisz → komórka matrycy |
| `ek87/cli.py` | interfejs `dareu-ek87` |
| `ek87/gui.py` | lokalny serwer HTTP i API panelu |
| `ek87/webui.html` | panel: efekty, kolory, rysowanie wzoru |

## Przepływ danych

1. `DareuKeyboard.open()` znajduje interfejs 260D, sprawdza układ raportu,
   a następnie `_identify()`:
   - jeśli to odbiornik 2.4 GHz, odczytuje sloty (`0xA0`), wybiera aktywny
     i ustawia TargetId;
   - odczytuje firmware, numer seryjny, profile, strefy LED i aktualny stan.
2. `send_frame()` ustawia efekt 18 (jeśli trzeba) i wysyła po jednym pakiecie
   `LED_FRAME` na wiersz matrycy. Pakiety są SET-only — bez pollowania ACK.
3. Odczyt stanu (`refresh`) składa `RegionState`, które trafia do CLI/GUI oraz
   do JSON-a.

## Decyzje projektowe

- **Bez hidapi/libusb** — bezpośrednie `ioctl` na hidraw; działa na każdej
  dystrybucji z Pythonem 3.10+ i nie wymaga kompilacji.
- **Autodetekcja 64/65 bajtów** — różne jądra inaczej traktują report ID 0.
- **Ponawianie komend** — firmware po zapisie profilu przez chwilę nie
  odpowiada; `cmd()` ma 3 próby, `open()` 4 próby.
- **Brak pakietu fill** — na 2.4 GHz potrafi zresetować odbiornik; zawsze
  wysyłamy wiersze.
- **Mapa matrycy oddzielona od UI** — `layout.py` jest jedynym źródłem prawdy
  dla widoku klawiatury i `--key`.

## Testy

`tests/selftest.py` to szybki test dymny na symulatorze. `tests/test_*.py` to
testy `unittest` (protokół, efekty, mapa, urządzenie, CLI). Nie wymagają
sprzętu ani uprawnień. CI uruchamia oba zestawy.
