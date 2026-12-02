from __future__ import annotations

import contextlib
import io
import unittest

from ek87 import __version__, layout
from ek87.cli import _paint_key, build_parser, cmd_layout


class CliTests(unittest.TestCase):
    def test_version_flag(self) -> None:
        parser = build_parser()
        with self.assertRaises(SystemExit) as ctx, contextlib.redirect_stdout(io.StringIO()):
            parser.parse_args(["--version"])
        self.assertEqual(ctx.exception.code, 0)

    def test_parser_accepts_frame_key(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["frame", "--key", "Esc=FF0000"])
        self.assertEqual(args.key, ["Esc=FF0000"])

    def test_parser_accepts_layout(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["layout"])
        self.assertEqual(args.command, "layout")

    def test_parser_accepts_test_led(self) -> None:
        parser = build_parser()
        args = parser.parse_args(
            ["test-led", "--cell", "0,1", "--color", "FF0000", "--channels"]
        )
        self.assertEqual(args.cell, ["0,1"])
        self.assertEqual(args.color, "FF0000")
        self.assertTrue(args.channels)

    def test_parser_accepts_test_led_scan(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["test-led", "--scan-row", "0"])
        self.assertEqual(args.scan_row, 0)

    def test_layout_command_json(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["--json", "layout"])
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(cmd_layout(args), 0)
        self.assertIn('"matrix": [\n    6,\n    17', buffer.getvalue())

    def test_paint_key_is_case_insensitive(self) -> None:
        pixels = [[None] * layout.MATRIX_COLS for _ in range(layout.MATRIX_ROWS)]
        _paint_key(pixels, "rSHIFT=00FF00")
        self.assertEqual(layout.KEY_CELLS["RShift"], (4, 13))
        self.assertEqual(pixels[4][13], (0, 255, 0))

    def test_version_string(self) -> None:
        self.assertRegex(__version__, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
