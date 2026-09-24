# Polityka bezpieczeństwa

## Obsługiwane wersje

Najnowsze wydanie z gałęzi `main`.

## Zgłaszanie

Jeśli znajdziesz problem bezpieczeństwa (np. możliwość zdalnego sterowania
panelem WWW, błąd uprawnień udev, nieoczekiwany zapis do firmware), otwórz
prywatne zgłoszenie przez GitHub Security Advisories albo napisz do
maintainera. Nie publikuj exploita przed poprawką.

## Zakres

Projekt komunikuje się wyłącznie z lokalnym `/dev/hidraw*` i nie wysyła danych
do sieci. Panel WWW domyślnie nasłuchuje na `127.0.0.1` i nie ma
uwierzytelniania — nie wystawiaj go publicznie.

## Bezpieczne testowanie

- nie wysyłaj komend DFU/reset na nieznanym sprzęcie,
- rób kopię stanu (`dareu-ek87 --json info`) przed eksperymentami,
- nie używaj `--host 0.0.0.0` w sieci publicznej.
