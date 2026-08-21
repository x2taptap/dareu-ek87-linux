from __future__ import annotations

import unittest

from ek87 import protocol as p


class ProtocolTests(unittest.TestCase):
    def test_build_header_and_payload(self) -> None:
        pkt = p.build(
            0x10,
            p.CLASS_LIGHTING,
            p.LED_EFFECT,
            profile=2,
            payload=[0, 1, 0, 4, 1, 234, 84, 19],
        )
        self.assertEqual(len(pkt), 64)
        self.assertEqual(pkt[0], 0x10)
        self.assertEqual(pkt[1], 8)
        self.assertEqual(pkt[2], p.CLASS_LIGHTING)
        self.assertEqual(pkt[3], p.LED_EFFECT)
        self.assertEqual(pkt[4], 2)
        self.assertEqual(pkt[6:14], bytes([0, 1, 0, 4, 1, 234, 84, 19]))

    def test_get_sets_high_bit(self) -> None:
        pkt = p.build(0, p.CLASS_DEVICE, p.DEV_FW_VER, get=True, size=3)
        self.assertEqual(pkt[3], 0x80)
        self.assertFalse(pkt[3] & 0x7F)

    def test_ack_mask_accepts_dongle_target(self) -> None:
        self.assertTrue(p.is_ack(bytes([0x12]) + bytes(63)))
        self.assertTrue(p.is_ack(bytes([0x02]) + bytes(63)))
        self.assertFalse(p.is_ack(bytes([0x00]) + bytes(63)))

    def test_frame_packet_full_row(self) -> None:
        colors = [(255, 0, 0)] * 17
        pkt = p.frame_packet(0x10, 1, 4, 0, colors, final=True, profile=1)
        self.assertEqual(pkt[2], p.CLASS_LIGHTING)
        self.assertEqual(pkt[3], p.LED_FRAME)
        self.assertEqual(pkt[1], p.REPORT_SIZE - 7)  # 6 + 3*17 = 57
        self.assertEqual(pkt[4], 1)
        self.assertEqual(pkt[6], 1)  # region
        self.assertEqual(pkt[7], 0x81)  # final flag
        self.assertEqual(pkt[8], 4)  # row
        self.assertEqual(pkt[9], 0)  # first column
        self.assertEqual(pkt[10], 16)  # last column
        self.assertEqual(pkt[11:14], b"\xff\x00\x00")

    def test_frame_packet_rejects_empty(self) -> None:
        with self.assertRaises(ValueError):
            p.frame_packet(0, 1, 0, 0, b"")

    def test_frame_packet_rejects_too_long(self) -> None:
        with self.assertRaises(ValueError):
            p.frame_packet(0, 1, 0, 0, [(0, 0, 0)] * 18)


if __name__ == "__main__":
    unittest.main()
