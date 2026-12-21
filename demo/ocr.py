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
    """Group recognizer word rows by visual line and keep their pixel boxes."""
    reader = csv.DictReader(io.StringIO(data), delimiter="\t", quoting=csv.QUOTE_NONE)
    line_fields = ("page_num", "block_num", "par_num", "line_num")
    coordinates = {"x": "left", "y": "top", "width": "width", "height": "height"}
    required = {"level", "text", *line_fields, *coordinates.values()}
    if not required.issubset(reader.fieldnames or ()):
        raise ValueError("OCR output is missing TSV columns.")
    lines = {}
    for row in reader:
        if row["level"] != "5":
            continue
        if any(row[field] is None for field in required):
            raise ValueError("OCR output contains an incomplete word row.")
        text = row["text"].strip()
        if not text:
            continue
        key = tuple(row[field] for field in line_fields)
        lines.setdefault(key, []).append({
            "text": text,
            "box": {name: int(row[column]) for name, column in coordinates.items()},
        })
    return list(lines.values())


def adjacent(left, right):
    """Check visual continuity for the demo's left-to-right documents."""
    if left is right:  # Two normalized tokens from one OCR word, e.g. New-Delhi.
        return True
    overlap = min(left["y"] + left["height"], right["y"] + right["height"]) - max(left["y"], right["y"])
    gap = right["x"] - (left["x"] + left["width"])
    return (overlap > 0 and right["x"] >= left["x"]
            and gap <= 3 * max(left["height"], right["height"]))


def find_locations(lines):
    entities = []
    patterns = [(name, words(name)) for name in GAZETTEER]
    for line_number, line in enumerate(lines, start=1):
        tokens = [(term, word["box"]) for word in line for term in words(word["text"])]
        terms = [term for term, _ in tokens]
        for index in range(len(tokens)):
            for name, pattern in patterns:
                end = index + len(pattern)
                if terms[index:end] != pattern:
                    continue
                boxes = [box for _, box in tokens[index:end]]
                if all(adjacent(a, b) for a, b in zip(boxes, boxes[1:])):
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
    lines = parse_tsv(result.stdout)
    return {
        "document": document["title"],
        "language": document["lang"],
        "size": {"width": 1080, "height": 390},
        "lines": [" ".join(word["text"] for word in line) for line in lines],
        "locations": find_locations(lines),
    }
