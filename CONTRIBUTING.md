# Współpraca

Dzięki za zainteresowanie projektem! Najbardziej przydatne są zgłoszenia ze
sprzętem: PID, firmware, wynik `dareu-ek87 info` i `dareu-ek87 frame --test`.

## Zgłaszanie błędów

Użyj szablonu issue. Dołącz:

```bash
uname -a
python3 --version
lsusb | grep -i 260d
dareu-ek87 doctor
dareu-ek87 info
```

Nie publikuj numerów seryjnych, jeśli nie chcesz — nie są potrzebne.

## Pull requesty

1. Zrób fork i gałąź (`fix/...`, `feat/...`).
2. Uruchom testy:

   ```bash
   python3 -m unittest discover -s tests -t . -v
   python3 tests/selftest.py
   ```

3. Dodaj test dla nowej logiki (bez sprzętu, na `tests/fakes.py`).
4. Zaktualizuj docs/CHANGELOG, jeśli zmiana jest widoczna dla użytkownika.
5. Opisz w PR, jaki sprzęt był testowany.

## Zasady

- brak zależności runtime poza biblioteką standardową,
- kod i nazwy po angielsku, komunikaty CLI/GUI po polsku,
- Conventional Commits,
- nie commituj `__pycache__`, `.venv`, danych prywatnych.

## Bezpieczeństwo

Sterownik zapisuje ustawienia do firmware. Testuj nowe komendy na własnym
sprzęcie i nie wysyłaj nieznanych komend DFU/reset.
