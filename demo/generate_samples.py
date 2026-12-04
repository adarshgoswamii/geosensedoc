"""Render the synthetic source documents used by the OCR regression tests."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
DOCUMENTS = {
    "dispatch-en": [
        "Rail dispatch summary",
        "Depart from Pune on Monday.",
        "Transfer equipment in Mumbai.",
        "Final delivery: New Delhi.",
    ],
    "dispatch-es": [
        "Aviso de transporte",
        "El envío sale de Madrid.",
        "La entrega final es en Málaga.",
        "La revisión se realiza en Sevilla.",
    ],
}

for document, lines in DOCUMENTS.items():
    canvas = Image.new("RGB", (1080, 390), "#fffefe")
    draw = ImageDraw.Draw(canvas)
    for index, text in enumerate(lines):
        size = 37 if index == 0 else 33
        draw.text((54, 48 + index * 77), text, fill="#1c292c", font=ImageFont.truetype(FONT, size))
    canvas.save(ROOT / "samples" / f"{document}.png", optimize=True)
