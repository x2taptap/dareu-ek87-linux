# Zgodność sprzętowa

## Potwierdzone

| Element | Wartość |
|---|---|
| Klawiatura | Dareu EK87 PRO |
| PID klawiatury | `0x260D:0x0060` (`Model: TK51CF`) |
| Odbiornik 2.4 GHz | `0x260D:0x0037` (`USB 2.4G Receiver`) |
| Firmware testowany | 1.1.7 |
| Protokół | TG / `FwType 0`, 64-bajtowy feature report |
| Strefy LED | `1` — matryca klawiszy, `6 × 17` |
| Efekty zgłaszane przez firmware | 22 (w tym StreamingFrame 18) |

Testy na żywo obejmowały: odczyt metadanych, ustawianie efektów, koloru,
prędkości, jasności, profilu oraz wysyłanie własnej klatki (`LED_FRAME`).

## Prawdopodobnie zgodne

Każda klawiatura Dareu z `FwType 0` i 64-bajtowym raportem może używać tego
samego protokołu. Baza `ek87/data/products.json` zawiera 185 modeli z
publicznego katalogu Dareu. Przed użyciem sprawdź PID w `dareu-ek87 info` i
mapę w `docs/MATRIX.md` — inne modele mogą mieć inną matrycę.

## Ograniczenia

- Konfiguracja przez odbiornik 2.4 GHz działa, ale odbiornik usypia razem z
  klawiaturą; przed komendą naciśnij dowolny klawisz.
- Klatka własnego wzoru jest w RAM klawiatury — po odłączeniu zasilania trzeba
  ją wysłać ponownie.
- Nie używamy `LED_CMD_CUSTOM` (8) ani efektów 13–17, bo to nie jest
  zaimplementowane w publicznym web driverze dla tego modelu.
- Nie obsługujemy aktualizacji firmware ani zmiany keymap — tylko podświetlenie.
