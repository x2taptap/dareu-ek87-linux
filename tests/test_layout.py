from __future__ import annotations

import unittest

from ek87 import layout
from ek87.cli import _paint_cell, _paint_key, _test_pattern


class LayoutTests(unittest.TestCase):
    def test_matrix_dimensions(self) -> None:
        self.assertEqual((layout.MATRIX_ROWS, layout.MATRIX_COLS), (6, 17))
        self.assertEqual([len(row) for row in layout.ROWS], [16, 17, 17, 13, 13, 11])

    def test_all_cells_unique(self) -> None:
        cells = {(r, key.cell) for r, row in enumerate(layout.ROWS) for key in row}
        self.assertEqual(len(cells), 87)

    def test_known_problem_keys(self) -> None:
        expected = {
            "Esc": (0, 1),
            "Pause": (0, 16),
            "Enter": (3, 13),
            "RShift": (4, 13),
            "Up": (4, 16),
            "Space": (5, 7),
            "Menu": (5, 12),
            "RCtrl": (5, 13),
            "Left": (5, 14),
            "Down": (5, 15),
            "Right": (5, 16),
        }
        for label, cell in expected.items():
            self.assertEqual(layout.KEY_CELLS[label], cell)

    def test_as_dict_contains_cells(self) -> None:
        data = layout.as_dict()
        self.assertEqual(data["matrix"], [6, 17])
        self.assertIn("cell", data["rows"][0][0])

    def test_test_pattern_uses_mapped_cells(self) -> None:
        pixels = _test_pattern()
        self.assertEqual(len(pixels), 6)
        self.assertTrue(all(len(row) == 17 for row in pixels))
        self.assertEqual(pixels[3][12], (0, 0, 0))  # hole before Enter
        self.assertNotEqual(pixels[3][13], (0, 0, 0))  # Enter
        self.assertEqual(pixels[4][11], (0, 0, 0))  # hole before RShift
        self.assertNotEqual(pixels[4][13], (0, 0, 0))  # RShift

    def test_paint_by_cell_and_key(self) -> None:
        pixels = [[None] * 17 for _ in range(6)]
        _paint_cell(pixels, "0,1=FF0000")
        _paint_key(pixels, "enter=00ff00")
        self.assertEqual(pixels[0][1], (255, 0, 0))
        self.assertEqual(pixels[3][13], (0, 255, 0))
        with self.assertRaises(ValueError):
            _paint_key(pixels, "nie-ma-takiego=FFFFFF")


if __name__ == "__main__":
    unittest.main()
