"""Spatial regressions using synthetic Tesseract rows, without model files."""
import unittest

from ocr import find_locations, parse_tsv


def recognize(*entries):
    header = "level\tpage_num\tblock_num\tpar_num\tline_num\tleft\ttop\twidth\theight\ttext\n"
    rows = (f"5\t1\t1\t1\t1\t{x}\t{y}\t{w}\t{h}\t{text}\n" for text, x, y, w, h in entries)
    return find_locations(parse_tsv(header + "".join(rows)))


class SpatialTests(unittest.TestCase):
    def test_rejects_cross_column_match_and_keeps_next_valid_mention(self):
        locations = recognize(("New", 10, 5, 20, 10), ("Delhi", 680, 5, 25, 10),
                              ("New", 720, 6, 20, 10), ("Delhi", 744, 5, 25, 10))
        self.assertEqual(locations, [
            {"name": "New Delhi", "line": 1, "box": {"x": 720, "y": 5, "width": 49, "height": 11}},
        ])

    def test_same_line_id_does_not_override_disjoint_rows_or_reversed_boxes(self):
        for x, y in [(128, 20), (5, 1)]:
            with self.subTest(x=x, y=y):
                self.assertEqual(recognize(("New", 100, 1, 25, 10), ("Delhi", x, y, 25, 10)), [])

    def test_gap_threshold_scales_with_text_size(self):
        for scale in (1, 4):
            for gap, expected in [(30, 1), (31, 0)]:
                with self.subTest(scale=scale, gap=gap):
                    matches = recognize(("New", 0, 0, 20 * scale, 10 * scale),
                                        ("Delhi", (20 + gap) * scale, 0, 30 * scale, 10 * scale))
                    self.assertEqual(len(matches), expected)

    def test_repeated_locations_follow_recognizer_order(self):
        locations = recognize(("Mumbai", 0, 1, 50, 10), ("Pune", 55, 1, 35, 10),
                              ("Mumbai", 95, 1, 50, 10), ("New-Delhi", 150, 1, 60, 10))
        self.assertEqual([loc["name"] for loc in locations], ["Mumbai", "Pune", "Mumbai", "New Delhi"])
        self.assertEqual(locations[-1]["box"], {"x": 150, "y": 1, "width": 60, "height": 10})
