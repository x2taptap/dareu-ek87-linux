"""Lighting effect tables used by Dareu TG firmware.

Source: js/lighting.js (TG_LIGHT_EFFECT_INDEX) from the official web driver.
"""

from __future__ import annotations

# id -> (key, English label, Polish label)
EFFECTS: dict[int, tuple[str, str, str]] = {
    0: ("Off", "Off", "Wyłączone"),
    1: ("Static", "Static", "Stały kolor"),
    2: ("Breathing", "Breathing", "Oddychanie"),
    3: ("Neon", "Neon", "Neon"),
    4: ("Reactive", "Reactive", "Reaktywny"),
    5: ("Wave", "Wave", "Fala"),
    6: ("Raindrop", "Raindrop", "Krople deszczu"),
    7: ("Gather", "Gather", "Zbieranie"),
    8: ("Ripple", "Ripple", "Rozchodzące się fale"),
    9: ("RunningLight", "Running light", "Biegnące światło"),
    10: ("Rotate", "Rotate", "Obrót"),
    11: ("Starlit", "Starlit", "Gwiazdy"),
    12: ("Heatup", "Heat up", "Nagrzewanie"),
    13: ("CustomFrame1", "Custom frame 1", "Własna klatka 1"),
    14: ("CustomFrame2", "Custom frame 2", "Własna klatka 2"),
    15: ("CustomFrame3", "Custom frame 3", "Własna klatka 3"),
    16: ("CustomFrame4", "Custom frame 4", "Własna klatka 4"),
    17: ("CustomFrame5", "Custom frame 5", "Własna klatka 5"),
    18: ("StreamingFrame", "Streaming frame", "Klatka strumieniowa"),
    19: ("Lap", "Lap", "Okrążenie"),
    20: ("RainbowW", "Rainbow wave", "Tęczowa fala"),
    21: ("LightWave", "Light wave", "Fala światła"),
    22: ("SteadyStream", "Steady stream", "Strumień"),
    23: ("StartUp", "Start up", "Start"),
    24: ("AreaReactive", "Area reactive", "Reaktywny obszar"),
    25: ("LineReactive", "Line reactive", "Reaktywna linia"),
    26: ("Waterfall", "Waterfall", "Wodospad"),
    27: ("Scanning", "Scanning", "Skanowanie"),
    28: ("Heartbeat", "Heartbeat", "Bicie serca"),
    29: ("Fluxay", "Fluxay", "Fluxay"),
    30: ("HeartBreath", "Heart breath", "Oddech serca"),
    31: ("MoonBreath", "Moon breath", "Oddech księżyca"),
    32: ("StarBreath", "Star breath", "Oddech gwiazd"),
}

# Firmware values are 0..255, the official UI shows 1..100 %.
BRIGHTNESS_MAX = 255
SPEED_MIN = 1
SPEED_MAX = 10

# Effects whose palette can be customised (Lighting.Region[0].CustomEffectList
# from products/0060/0060.json in the official web driver).
CUSTOM_COLOR_EFFECTS = {1, 2, 4, 5, 6, 9, 11, 19, 20, 21, 22, 24, 25, 27, 28}

# The official UI disables the speed slider for these effects
# (module/ledregion.html, SetEffectParamControllerStatus).
NO_SPEED_EFFECTS = {0, 1, 4, 6}

# Only the Wave effect exposes a direction toggle in the official UI.
DIRECTION_EFFECTS = {5}

# Wave direction values (flag byte). 0x00 = forward, 0x02 = backward.
DIRECTION_FORWARD = 0x00
DIRECTION_BACKWARD = 0x02

_DIRECTION_ALIASES = {
    "0": DIRECTION_FORWARD,
    "forward": DIRECTION_FORWARD,
    "do-przodu": DIRECTION_FORWARD,
    "do przodu": DIRECTION_FORWARD,
    "przod": DIRECTION_FORWARD,
    "przód": DIRECTION_FORWARD,
    "1": DIRECTION_BACKWARD,
    "2": DIRECTION_BACKWARD,
    "backward": DIRECTION_BACKWARD,
    "do-tylu": DIRECTION_BACKWARD,
    "do tyłu": DIRECTION_BACKWARD,
    "wstecz": DIRECTION_BACKWARD,
    "tyl": DIRECTION_BACKWARD,
    "tył": DIRECTION_BACKWARD,
}


def supports_custom_color(effect: int) -> bool:
    """Whether the effect accepts a custom colour (otherwise random/automatic)."""
    return effect in CUSTOM_COLOR_EFFECTS


def supports_speed(effect: int) -> bool:
    return effect in EFFECTS and effect not in NO_SPEED_EFFECTS


def supports_direction(effect: int) -> bool:
    return effect in DIRECTION_EFFECTS


def direction_name(flag: int) -> str:
    return "backward" if flag & DIRECTION_BACKWARD else "forward"


def parse_direction(value: str) -> int | None:
    """Map a friendly name or raw value to the Wave flag byte."""
    key = value.strip().lower().replace("_", "-")
    return _DIRECTION_ALIASES.get(key)


def effect_name(effect: int, lang: str = "pl") -> str:
    row = EFFECTS.get(effect)
    if not row:
        return f"Effect {effect}"
    key, en, pl = row
    return pl if lang == "pl" else en


def effect_key(effect: int) -> str:
    row = EFFECTS.get(effect)
    return row[0] if row else str(effect)


def find_effect(value: str) -> int | None:
    """Accept an id, the English key, or a (case-insensitive) name."""
    value = value.strip()
    if value.isdigit():
        n = int(value)
        return n if n in EFFECTS else None
    low = value.lower().replace("_", "").replace(" ", "")
    for eff, (key, en, pl) in EFFECTS.items():
        if low in (
            key.lower(),
            en.lower().replace(" ", ""),
            pl.lower().replace(" ", ""),
        ):
            return eff
    return None


def percent_to_raw(percent: float) -> int:
    percent = max(0.0, min(100.0, float(percent)))
    return int(round(percent * BRIGHTNESS_MAX / 100.0))


def raw_to_percent(raw: int) -> int:
    return int(round(raw * 100 / BRIGHTNESS_MAX))


def parse_color(text: str) -> tuple[int, int, int]:
    """Parse ``RRGGBB``, ``#RRGGBB`` or ``r,g,b`` into an RGB tuple."""
    text = text.strip().lstrip("#")
    if "," in text:
        parts = [int(p) for p in text.split(",")]
        if len(parts) != 3:
            raise ValueError("kolor musi mieć 3 składowe R,G,B")
        rgb = tuple(max(0, min(255, p)) for p in parts)
        return rgb  # type: ignore[return-value]
    if len(text) != 6:
        raise ValueError("kolor musi być w formacie RRGGBB")
    return (int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16))
