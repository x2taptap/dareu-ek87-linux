# Matryca LED EK87 PRO

Sterownik adresuje diody przez `(wiersz, kolumna)` — dokładnie tak, jak robi to
komenda `LED_FRAME` (`0x04`). Matryca ma **6 × 17** komórek, ale nie wszystkie
są zajęte: szerokie klawisze i przerwy między grupami klawiszy zostawiają
dziury. Dlatego nie można malować „klawisz po klawiszu” indeksem.

## Mapa

Legenda: `·` = brak diody w tej komórce.

```
        c0     c1    c2   c3   c4   c5   c6   c7   c8   c9   c10  c11  c12  c13  c14  c15  c16
r0       ·     Esc   F1   F2   F3   F4   F5   F6   F7   F8   F9   F10  F11  F12  PrtSc ScrLk Pause
r1       `     1     2    3    4    5    6    7    8    9    0    -    =    Bksp Ins  Home PgUp
r2       Tab   Q     W    E    R    T    Y    U    I    O    P    [    ]    \    Del  End  PgDn
r3       Caps  A     S    D    F    G    H    J    K    L    ;    '    ·    Enter ·   ·    ·
r4       LShift Z    X    C    V    B    N    M    ,    .    /    ·    ·    RShift ·  ·   Up
r5       LCtrl Win   Alt  ·    ·    ·    ·    Space ·    RAlt ·   Fn   Menu RCtrl Left Down Right
```

Kluczowe przypadki, które sprawiały najwięcej problemów:

| Klawisz | Komórka |
|---|---|
| Esc | `(0, 1)` — kolumna 0 jest pusta |
| Pause/Break | `(0, 16)` |
| Enter | `(3, 13)` — dziura w `(3, 12)` |
| Prawy Shift | `(4, 13)` |
| Up | `(4, 16)` |
| Spacja | `(5, 7)` — szeroki klawisz, jedna dioda |
| Menu | `(5, 12)` |
| Prawy Ctrl | `(5, 13)` |
| Left / Down / Right | `(5, 14)`, `(5, 15)`, `(5, 16)` |

Pełna mapa jest w `ek87/layout.py` (`KEY_CELLS`). Podgląd z terminala:

```bash
dareu-ek87 layout
dareu-ek87 --json layout
```

## Rysowanie

```bash
# cała matryca
dareu-ek87 frame --fill FF0000

# pojedyncze klawisze — po nazwie
dareu-ek87 frame --key Esc=FF0000 --key Space=00FF00 --key Enter=0000FF

# surowe komórki
dareu-ek87 frame --cell 0,1=FF0000 --cell 3,13=00FF00

# wzór testowy (każdy rząd inny kolor)
dareu-ek87 frame --test
```

W panelu WWW wybierz kartę **„Własny wzór”**. Widok klawiatury korzysta z tej
samej mapy; widok **Siatka 6×17** pokazuje surowe komórki i jest przydatny do
diagnostyki.

## Kalibracja innej sztuki / innego PID

Mapa została ustalona dla EK87 PRO (PID `0060`, firmware 1.1.7). Inny egzemplarz
lub inny model z tym samym protokołem może mieć inne dziury. Procedura:

1. `dareu-ek87 frame --test` — każdy rząd ma inny kolor; zobacz, które klawisze
   są ciemne i który kolor pojawia się na sąsiednim klawiszu.
2. `dareu-ek87 frame --cell R,C=FFFFFF` — zapal pojedynczą komórkę, aby
   sprawdzić, który klawisz faktycznie się świeci.
3. Popraw `cell` w `ek87/layout.py` i uruchom `python3 -m unittest discover -s tests -t .`.
4. Zaktualizuj ten dokument.

Przy szerokich klawiszach (Spacja, Enter, Shift) firmware zwykle ma **jedną**
diodę, mimo że klawisz zajmuje kilka kolumn. Nie należy malować całego zakresu
na sztywno — trzeba znać dokładną komórkę.
