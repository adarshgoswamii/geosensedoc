"""OCR for two fixed synthetic documents and a small geographic gazetteer."""
import csv
from functools import lru_cache
import io
from pathlib import Path
import re
import subprocess
import unicodedata

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / ".models"
DOCUMENTS = {
    "dispatch-en": {"title": "Rail dispatch summary", "lang": "eng"},
    "dispatch-es": {"title": "Aviso de transporte", "lang": "spa"},
}
GAZETTEER = ["New Delhi", "Pune", "Mumbai", "Madrid", "Málaga", "Sevilla"]


def normalize(text):
    folded = unicodedata.normalize("NFKD", text.casefold())
    return "".join(character for character in folded if not unicodedata.combining(character))


def words(text):
    return re.findall(r"[^\W_]+", normalize(text), flags=re.UNICODE)


def enclosing_box(boxes):
    left = min(box["x"] for box in boxes)
    top = min(box["y"] for box in boxes)
    right = max(box["x"] + box["width"] for box in boxes)
    bottom = max(box["y"] + box["height"] for box in boxes)
    return {"x": left, "y": top, "width": right - left, "height": bottom - top}


def parse_tsv(data):
    """Parse word rows, including snippets without Tesseract page metadata."""
    return _parse_document(data)[0]


def _parse_document(data):
    """Group recognizer word rows by visual line and keep their pixel boxes."""
    reader = csv.DictReader(io.StringIO(data), delimiter="\t", quoting=csv.QUOTE_NONE)
    line_fields = ("page_num", "block_num", "par_num", "line_num")
    coordinates = {"x": "left", "y": "top", "width": "width", "height": "height"}
    required = {"level", "text", *line_fields, *coordinates.values()}
    if not required.issubset(reader.fieldnames or ()):
        raise ValueError("OCR output is missing TSV columns.")
    if len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError("OCR output contains duplicate TSV columns.")
    size = None
    lines = {}
    for row in reader:
        if row["level"] == "1":
            if size is not None or lines or row["page_num"] != "1":
                raise ValueError("Expected one leading OCR page for the sample image.")
            if any(row[field] is None for field in coordinates.values()):
                raise ValueError("Incomplete OCR page dimensions.")
            width, height = int(row["width"]), int(row["height"])
            if min(width, height) <= 0 or int(row["left"]) or int(row["top"]):
                raise ValueError("Invalid OCR page geometry.")
            size = {"width": width, "height": height}
            continue
        if row["level"] != "5":
            continue
        if None in row or any(row[field] is None for field in required):
            raise ValueError("OCR output contains an malformed word row.")
        text = row["text"].strip()
        if not text:
            continue
        key = tuple(int(row[field]) for field in line_fields)
        if min(key) < 1:
            raise ValueError("OCR word identifiers must be positive.")
        box = {name: int(row[column]) for name, column in coordinates.items()}
        if min(box["x"], box["y"]) < 0 or min(box["width"], box["height"]) <= 0:
            raise ValueError("Invalid OCR word geometry.")
        if size is not None and (
            key[0] != 1
            or box["x"] + box["width"] > size["width"]
            or box["y"] + box["height"] > size["height"]
        ):
            raise ValueError("OCR word lies outside the sample page.")
        lines.setdefault(key, []).append({"text": text, "box": box})
    return list(lines.values()), size


def find_locations(lines):
    entities = []
    for line_number, line in enumerate(lines, start=1):
        tokens = [(term, word["box"]) for word in line for term in words(word["text"])]
        terms = [term for term, _ in tokens]
        for name in GAZETTEER:
            pattern = words(name)
            for index in range(len(terms) - len(pattern) + 1):
                if terms[index:index + len(pattern)] == pattern:
                    boxes = [box for _, box in tokens[index:index + len(pattern)]]
                    entities.append({"name": name, "line": line_number, "box": enclosing_box(boxes)})
    return entities


@lru_cache(maxsize=len(DOCUMENTS))
def extract(document_id):
    document = DOCUMENTS[document_id]
    image = ROOT / "samples" / f"{document_id}.png"
    result = subprocess.run(
        ["tesseract", str(image), "stdout", "--tessdata-dir", str(MODELS),
         "-l", document["lang"], "--psm", "6", "-c", "tessedit_create_tsv=1"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=10,
        check=True,
    )
    lines, size = _parse_document(result.stdout)
    if size is None:
        raise ValueError("Missing OCR page dimensions.")
    # Both built-in samples contain text. Let a later request retry blank OCR.
    if not lines:
        raise ValueError("No text recognized in the sample.")
    return {
        "document": document["title"],
        "language": document["lang"],
        "size": size,
        "lines": [" ".join(word["text"] for word in line) for line in lines],
        "locations": find_locations(lines),
    }
