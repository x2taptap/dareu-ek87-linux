from __future__ import annotations

import unittest

from ek87 import protocol as p
from ek87.device import DareuKeyboard, DeviceError
from ek87.effects import percent_to_raw, raw_to_percent
from ek87.transport import HidrawInfo
from tests.fakes import FakeTransport


class DeviceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fake = FakeTransport()
        info = HidrawInfo("/dev/null", 0x260D, 0x0060, "Fake EK87")
        self.kb = DareuKeyboard(self.fake, pid=0x0060, info=info)  # type: ignore[arg-type]
        self.kb._identify()

    def test_identify_reads_metadata(self) -> None:
        snap = self.kb.snapshot()
        self.assertEqual(snap["product"]["firmware"], "1.2.0")
        self.assertEqual(snap["profiles"], [1, 2, 3])
        self.assertEqual(snap["profile"], 1)

    def test_regions_and_capabilities(self) -> None:
        snap = self.kb.snapshot()
        self.assertEqual([r["id"] for r in snap["regions"]], [0, 4])
        r0 = snap["regions"][0]
        self.assertEqual(r0["matrix"], [6, 17])
        self.assertTrue(r0["frame_capable"])
        self.assertTrue(r0["custom_color"])
        self.assertFalse(r0["speed_enabled"])

    def test_set_effect_and_brightness(self) -> None:
        self.kb.set_effect(4, 20, speed=7, colors=[(10, 20, 30)])
        self.kb.set_brightness(4, 250)
        self.kb.refresh()
        self.assertEqual(self.kb.regions[1].effect, 20)
        self.assertEqual(self.kb.regions[1].speed, 7)
        self.assertEqual(self.kb.regions[1].colors, [(10, 20, 30)])
        self.assertEqual(self.kb.regions[1].brightness, 250)
        self.assertEqual(raw_to_percent(250), 98)

    def test_send_frame_uses_whole_rows(self) -> None:
        self.fake.frames.clear()
        pixels = [["#FF0000"] * 17 for _ in range(6)]
        sent = self.kb.send_frame(0, pixels)
        self.assertEqual(sent, 6)
        self.assertEqual(len(self.fake.frames), 6)
        self.assertEqual(self.kb.get_effect(0).effect, p.FRAME_EFFECT)
        first = self.fake.frames[0]
        self.assertEqual(first[3], p.LED_FRAME)
        self.assertEqual(first[1], 57)
        self.assertEqual(first[10], 16)
        self.assertEqual(first[11:14], b"\xff\x00\x00")
        self.assertEqual(self.fake.frames[-1][7], p.FRAME_FLAG_FINAL)

    def test_send_frame_rejects_wrong_shape(self) -> None:
        with self.assertRaises(DeviceError):
            self.kb.send_frame(0, [["#000000"] * 16 for _ in range(6)])

    def test_brightness_helpers(self) -> None:
        self.assertEqual(percent_to_raw(100), 255)
        self.assertEqual(raw_to_percent(255), 100)


if __name__ == "__main__":
    unittest.main()
