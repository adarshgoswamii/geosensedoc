import unittest

from ocr import find_locations, parse_tsv, extract

HEADER = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"


class OCRTests(unittest.TestCase):
    def test_rejects_plain_text_or_incomplete_word_rows(self):
        with self.assertRaises(ValueError):
            parse_tsv("This is plain OCR text without columns.")
        with self.assertRaises(ValueError):
            parse_tsv(HEADER + "5\t1\t1\t1\t1\t1\t20\t10\n")

    def test_multitoken_place_has_union_of_word_boxes(self):
        data = HEADER + (
            "5\t1\t1\t1\t1\t1\t20\t10\t19\t7\t91\tNew\n"
            "5\t1\t1\t1\t1\t2\t43\t12\t22\t8\t90\tDelhi.\n"
            "5\t1\t1\t1\t2\t1\t21\t30\t37\t7\t89\tMALAGA!\n"
        )
        self.assertEqual(find_locations(parse_tsv(data)), [
            {"name": "New Delhi", "line": 1, "box": {"x": 20, "y": 10, "width": 45, "height": 10}},
            {"name": "Málaga", "line": 2, "box": {"x": 21, "y": 30, "width": 37, "height": 7}},
        ])

    def test_matches_tokens_in_one_line_and_excludes_substrings(self):
        data = HEADER + (
            "5\t1\t1\t1\t1\t1\t20\t10\t20\t7\t91\tNew\n"
            "5\t1\t1\t1\t2\t1\t20\t24\t22\t7\t91\tDelhi\n"
            "5\t1\t1\t1\t3\t1\t20\t36\t30\t7\t91\tMadridista\n"
        )
        self.assertEqual(find_locations(parse_tsv(data)), [])

    def test_real_ocr_on_english_and_spanish_fixtures(self):
        expectations = {
            "dispatch-en": {
                "lines": ["Rail dispatch summary", "Depart from Pune on Monday.",
                          "Transfer equipment in Mumbai.", "Final delivery: New Delhi."],
                "places": {"Pune", "Mumbai", "New Delhi"},
            },
            "dispatch-es": {
                "lines": ["Aviso de transporte", "El envío sale de Madrid.",
                          "La entrega final es en Málaga.", "La revisión se realiza en Sevilla."],
                "places": {"Madrid", "Málaga", "Sevilla"},
            },
        }
        for document, expected in expectations.items():
            with self.subTest(document=document):
                result = extract(document)
                self.assertEqual(result["lines"], expected["lines"])
                self.assertEqual({location["name"] for location in result["locations"]}, expected["places"])
                for location in result["locations"]:
                    box = location["box"]
                    self.assertGreater(box["width"], 0)
                    self.assertGreater(box["height"], 0)
                    self.assertLessEqual(box["x"] + box["width"], result["size"]["width"])
                    self.assertLessEqual(box["y"] + box["height"], result["size"]["height"])


if __name__ == "__main__":
    unittest.main()
