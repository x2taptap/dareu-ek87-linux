"""Lighting effect tables used by Dareu TG firmware.

Source: js/lighting.js (TG_LIGHT_EFFECT_INDEX) from the official web driver.
"""

from __future__ import annotations

# id -> (key, English label)
EFFECTS: dict[int, tuple[str, str]] = {
    0: ("Off", "Off"),
    1: ("Static", "Static"),
    2: ("Breathing", "Breathing"),
    3: ("Neon", "Neon"),
    4: ("Reactive", "Reactive"),
    5: ("Wave", "Wave"),
    6: ("Raindrop", "Raindrop"),
    7: ("Gather", "Gather"),
    8: ("Ripple", "Ripple"),
    9: ("RunningLight", "Running light"),
    10: ("Rotate", "Rotate"),
    11: ("Starlit", "Starlit"),
    12: ("Heatup", "Heat up"),
    13: ("CustomFrame1", "Custom frame 1"),
    14: ("CustomFrame2", "Custom frame 2"),
    15: ("CustomFrame3", "Custom frame 3"),
    16: ("CustomFrame4", "Custom frame 4"),
    17: ("CustomFrame5", "Custom frame 5"),
    18: ("StreamingFrame", "Streaming frame"),
    19: ("Lap", "Lap"),
    20: ("RainbowW", "Rainbow wave"),
    21: ("LightWave", "Light wave"),
    22: ("SteadyStream", "Steady stream"),
    23: ("StartUp", "Start up"),
    24: ("AreaReactive", "Area reactive"),
    25: ("LineReactive", "Line reactive"),
    26: ("Waterfall", "Waterfall"),
    27: ("Scanning", "Scanning"),
    28: ("Heartbeat", "Heartbeat"),
    29: ("Fluxay", "Fluxay"),
    30: ("HeartBreath", "Heart breath"),
    31: ("MoonBreath", "Moon breath"),
    32: ("StarBreath", "Star breath"),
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
    "fwd": DIRECTION_FORWARD,
    "1": DIRECTION_BACKWARD,
    "2": DIRECTION_BACKWARD,
    "backward": DIRECTION_BACKWARD,
    "back": DIRECTION_BACKWARD,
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


def effect_name(effect: int) -> str:
    row = EFFECTS.get(effect)
    if not row:
        return f"Effect {effect}"
    return row[1]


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
    for eff, (key, name) in EFFECTS.items():
        if low in (
            key.lower(),
            name.lower().replace(" ", ""),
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
            raise ValueError("colour must have 3 components: R,G,B")
        rgb = tuple(max(0, min(255, p)) for p in parts)
        return rgb  # type: ignore[return-value]
    if len(text) != 6:
        raise ValueError("colour must be in RRGGBB format")
    return (int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16))
