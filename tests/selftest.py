#!/usr/bin/env python3
"""Self-test with a simulated keyboard (no hardware, no special permissions).

Run:  python3 tests/selftest.py
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ek87 import layout  # noqa: E402
from ek87 import protocol as p  # noqa: E402
from ek87.cli import _paint_cell, _test_pattern  # noqa: E402
from ek87.device import DareuKeyboard  # noqa: E402
from ek87.effects import (  # noqa: E402
    find_effect,
    parse_color,
    parse_direction,
    percent_to_raw,
    raw_to_percent,
    supports_custom_color,
    supports_direction,
    supports_speed,
)
from ek87.transport import HidrawInfo  # noqa: E402
from tests.fakes import FakeTransport  # noqa: E402


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)
    print(f"  ok: {message}")


def main() -> int:
    print("1) pakiety")
    pkt = p.build(
        0x10, p.CLASS_LIGHTING, p.LED_EFFECT, profile=2, payload=[0, 1, 0, 4, 1, 234, 84, 19]
    )
    check(len(pkt) == 64 and pkt[0] == 0x10 and pkt[1] == 8, "nagłówek 64 B")
    check(pkt[2] == p.CLASS_LIGHTING and pkt[3] == p.LED_EFFECT, "klasa/komenda")
    check(pkt[4] == 2 and pkt[6:14] == bytes([0, 1, 0, 4, 1, 234, 84, 19]), "payload")
    check(p.is_ack(bytes([0x12]) + bytes(63)), "ACK z targetem 0x10")

    print("2) narzędzia")
    check(find_effect("Static") == 1 and find_effect("20") == 20, "nazwy efektów")
    check(find_effect("tęczowa fala") == 20, "polska nazwa efektu")
    check(parse_color("#EA5413") == (234, 84, 19), "kolor hex")
    check(percent_to_raw(100) == 255 and raw_to_percent(255) == 100, "jasność 0-100")
    check(parse_direction("do tyłu") == 2 and parse_direction("forward") == 0, "kierunek")
    check(supports_custom_color(4) and not supports_custom_color(3), "kolor per efekt")
    check(not supports_speed(4) and supports_speed(5), "prędkość per efekt")
    check(supports_direction(5) and not supports_direction(4), "kierunek per efekt")
    check([len(row) for row in layout.ROWS] == [16, 17, 17, 13, 13, 11], "układ klawiszy EK87")
    check(layout.MATRIX_ROWS == 6 and layout.MATRIX_COLS == 17, "matryca 6×17")
    check(
        len({(r, k.cell) for r, row in enumerate(layout.ROWS) for k in row}) == 87,
        "unikalne komórki matrycy",
    )
    for label, expected in (
        ("Esc", (0, 1)),
        ("Pause", (0, 16)),
        ("Enter", (3, 13)),
        ("RShift", (4, 13)),
        ("Up", (4, 16)),
        ("Menu", (5, 12)),
        ("RCtrl", (5, 13)),
        ("Left", (5, 14)),
        ("Down", (5, 15)),
        ("Right", (5, 16)),
    ):
        check(layout.KEY_CELLS[label] == expected, f"mapa klawisza {label}")
    pixels = [[None] * 17 for _ in range(6)]
    _paint_cell(pixels, "0,0=FF0000")
    _paint_cell(pixels, "5,10=#00FF00")
    check(pixels[0][0] == (255, 0, 0) and pixels[5][10] == (0, 255, 0), "malowanie komórek")
    test_pixels = _test_pattern()
    check(
        len(test_pixels) == 6
        and all(len(row) == 17 for row in test_pixels)
        and test_pixels[0][0] == (0, 0, 0)
        and test_pixels[0][1] != (0, 0, 0),
        "wzór testowy",
    )
    check(
        test_pixels[3][12] == (0, 0, 0)
        and test_pixels[3][13] != (0, 0, 0)
        and test_pixels[4][11] == (0, 0, 0)
        and test_pixels[4][13] != (0, 0, 0),
        "wzór testowy omija dziury w matrycy",
    )

    print("3) symulowane urządzenie")
    info = HidrawInfo("/dev/null", 0x260D, 0x0060, "Fake EK87")
    kb = DareuKeyboard(FakeTransport(), pid=0x0060, info=info)  # type: ignore[arg-type]
    kb._identify()
    snap = kb.snapshot()
    check(snap["product"]["firmware"] == "1.2.0", "wersja firmware")
    check(snap["profiles"] == [1, 2, 3] and snap["profile"] == 1, "profile")
    check([r["id"] for r in snap["regions"]] == [0, 4], "strefy LED")
    r0 = snap["regions"][0]
    check(r0["effect"] == 1 and r0["speed"] == 4, "efekt początkowy")
    check(r0["custom_color"] and not r0["speed_enabled"], "możliwości efektu statycznego")
    check(r0["brightness"] == raw_to_percent(200), "jasność odczytana")
    check(r0["matrix"] == [6, 17] and r0["fps"] == 60, "atrybuty strefy")
    check(r0["frame_capable"], "strefa obsługuje własny wzór")

    kb.set_effect(4, 20, speed=7, colors=[(10, 20, 30)])
    kb.set_brightness(4, 250)
    kb.refresh()
    check(kb.regions[1].effect == 20 and kb.regions[1].speed == 7, "zapis efektu")
    check(kb.regions[1].colors == [(10, 20, 30)], "zapis koloru")
    check(kb.regions[1].brightness == 250, "zapis jasności")
    check(kb.regions[0].effect == 1, "druga strefa nietknięta")

    kb.set_effect(4, 4, flag=2, speed=5, colors=[(255, 0, 0)])
    kb.refresh()
    r4 = kb.regions[1].to_dict()
    check(r4["effect"] == 4 and r4["flag"] == 2, "reaktywny + kierunek")
    check(r4["direction"] == "backward" and r4["direction_enabled"] is False, "kierunek w stanie")
    check(r4["colors"] == [[255, 0, 0]] and r4["custom_color"], "reaktywny tylko czerwony")
    check(not r4["speed_enabled"], "reaktywny bez prędkości")

    kb.set_effect(4, 4, flag=2, speed=5, colors=[])
    kb.refresh()
    check(kb.regions[1].colors == [], "kolory losowe (pusta lista)")

    print("4) własny wzór (StreamingFrame)")
    fake = kb.t
    fake.frames.clear()
    pixels = [["#FF0000"] * 17 for _ in range(6)]
    sent = kb.send_frame(0, pixels)
    check(sent == 6 and len(fake.frames) == 6, "6 pakietów klatki (cały wiersz)")
    check(kb.get_effect(0).effect == p.FRAME_EFFECT, "efekt StreamingFrame ustawiony")
    first, last = fake.frames[0], fake.frames[-1]
    check(first[2] == p.CLASS_LIGHTING and first[3] == p.LED_FRAME, "klasa/komenda klatki")
    check(first[1] == 57 and last[1] == 57, "rozmiar 6+3n")
    check(
        first[6] == 0
        and first[7] == p.FRAME_FLAG_NORMAL
        and first[8] == 0
        and first[9] == 0
        and first[10] == 16,
        "wiersz 0, kolumny 0-16",
    )
    check(first[11:14] == b"\xff\x00\x00", "kolor pierwszej diody")
    check(
        [f[7] for f in fake.frames[:-1]] == [p.FRAME_FLAG_NORMAL] * 5
        and last[7] == p.FRAME_FLAG_FINAL,
        "flaga końcowa tylko w ostatnim pakiecie",
    )
    check(last[8] == 5 and last[9] == 0 and last[10] == 16, "ostatni wiersz i kolumna 16")
    check(all(not (f[3] & 0x80) for f in fake.frames), "pakiety tylko SET (bez ACK)")

    print("\nWszystkie testy przeszły.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
