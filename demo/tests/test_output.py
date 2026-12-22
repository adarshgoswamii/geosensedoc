"""Recognizer contract tests that run without Tesseract or model downloads."""
import unittest

from ocr import parse_tsv

HEADER = "level\tpage_num\tblock_num\tpar_num\tline_num\tleft\ttop\twidth\theight\ttext\n"
WORD = "5\t1\t1\t1\t1\t0\t0\t40\t20\tPune\n"


class OutputTests(unittest.TestCase):
    def test_reject_ambiguous_columns(self):
        for data in (HEADER.rstrip() + "\ttext\n", HEADER + WORD.rstrip() + "\textra\n"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse_tsv(data)

    def test_invalid_line_identifiers_cannot_merge_unrelated_words(self):
        for value in ("", "0", "-1", "unknown"):
            row = WORD.replace("5\t1", f"5\t{value}", 1)
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_tsv(HEADER + row)
