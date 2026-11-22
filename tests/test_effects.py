from __future__ import annotations

import unittest

from ek87.effects import (
    BRIGHTNESS_MAX,
    EFFECTS,
    find_effect,
    parse_color,
    parse_direction,
    percent_to_raw,
    raw_to_percent,
    supports_custom_color,
    supports_direction,
    supports_speed,
)


class EffectsTests(unittest.TestCase):
    def test_catalogue_is_complete(self) -> None:
        self.assertEqual(len(EFFECTS), 33)
        self.assertEqual(EFFECTS[0][0], "Off")
        self.assertEqual(EFFECTS[32][0], "StarBreath")

    def test_find_effect_by_name_and_id(self) -> None:
        self.assertEqual(find_effect("Static"), 1)
        self.assertEqual(find_effect("20"), 20)
        self.assertEqual(find_effect("rainbow wave"), 20)
        self.assertEqual(find_effect("no-such-effect"), None)

    def test_parse_color(self) -> None:
        self.assertEqual(parse_color("#EA5413"), (234, 84, 19))
        self.assertEqual(parse_color("EA5413"), (234, 84, 19))
        self.assertEqual(parse_color("255,0,128"), (255, 0, 128))
        with self.assertRaises(ValueError):
            parse_color("xyz")

    def test_brightness_conversion(self) -> None:
        self.assertEqual(percent_to_raw(0), 0)
        self.assertEqual(percent_to_raw(100), BRIGHTNESS_MAX)
        self.assertEqual(raw_to_percent(0), 0)
        self.assertEqual(raw_to_percent(255), 100)
        self.assertEqual(raw_to_percent(percent_to_raw(75)), 75)

    def test_direction_aliases(self) -> None:
        self.assertEqual(parse_direction("forward"), 0)
        self.assertEqual(parse_direction("backward"), 2)
        self.assertEqual(parse_direction("2"), 2)
        self.assertIsNone(parse_direction("sideways"))

    def test_effect_capabilities(self) -> None:
        self.assertTrue(supports_custom_color(4))
        self.assertFalse(supports_custom_color(3))
        self.assertTrue(supports_speed(5))
        self.assertFalse(supports_speed(4))
        self.assertTrue(supports_direction(5))
        self.assertFalse(supports_direction(4))


if __name__ == "__main__":
    unittest.main()
