"""Recognizer contract tests that run without Tesseract or model downloads."""
import unittest

from unittest.mock import patch

from ocr import extract, parse_tsv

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


PAGE = "1\t1\t0\t0\t0\t0\t0\t40\t20\t\n"


@patch("ocr.subprocess.run")
class ExtractionTests(unittest.TestCase):
    def setUp(self):
        extract.cache_clear()
        self.addCleanup(extract.cache_clear)

    def test_use_page_dimensions_instead_of_fixture_constants(self, run):
        run.return_value.stdout = HEADER + PAGE + WORD
        self.assertEqual(extract("dispatch-en")["size"], {"width": 40, "height": 20})

    def test_require_one_valid_page_before_words(self, run):
        for rows in (WORD, PAGE + PAGE + WORD, WORD + PAGE,
                     PAGE.replace("40", "0") + WORD, "1\t1\n" + WORD):
            run.return_value.stdout = HEADER + rows
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                extract("dispatch-en")

    def test_reject_invalid_word_geometry_and_foreign_pages(self, run):
        for box in ("-1 0 40 20", "0 -1 40 20", "0 0 0 20", "0 0 40 -1",
                    "1 0 40 20", "0 1 40 20"):
            row = WORD.replace("0\t0\t40\t20", box.replace(" ", "\t"))
            run.return_value.stdout = HEADER + PAGE + row
            with self.subTest(box=box), self.assertRaises(ValueError):
                extract("dispatch-en")
        run.return_value.stdout = HEADER + PAGE + WORD.replace("5\t1", "5\t2", 1)
        with self.assertRaises(ValueError):
            extract("dispatch-en")

    def test_retry_blank_recognition_then_cache_success_even_without_places(self, run):
        run.return_value.stdout = HEADER + PAGE + WORD.replace("Pune", " ")
        with self.assertRaises(ValueError):
            extract("dispatch-en")
        run.return_value.stdout = HEADER + PAGE + WORD.replace("Pune", "Rail")
        result = extract("dispatch-en")
        self.assertEqual(result["lines"], ["Rail"])
        self.assertEqual(result["locations"], [])
        self.assertEqual(extract("dispatch-en"), result)
        self.assertEqual(run.call_count, 2)
