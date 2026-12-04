"""Local FastAPI server for the separately labeled OCR demonstration."""
import subprocess

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from ocr import DOCUMENTS, ROOT, extract

app = FastAPI(title="GeoSenseDoc demonstrator")
app.mount("/assets", StaticFiles(directory=ROOT / "static"), name="assets")


@app.get("/", response_class=FileResponse)
def index():
    return ROOT / "static" / "index.html"


@app.get("/samples/{document_id}", response_class=FileResponse)
def sample(document_id: str):
    if document_id not in DOCUMENTS:
        raise HTTPException(404, "Sample document not found.")
    return ROOT / "samples" / f"{document_id}.png"


@app.get("/api/documents/{document_id}")
def recognize(document_id: str):
    if document_id not in DOCUMENTS:
        raise HTTPException(404, "Sample document not found.")
    try:
        return extract(document_id)
    except (OSError, subprocess.SubprocessError, ValueError):
        raise HTTPException(503, "OCR is unavailable. Check Tesseract and run the model setup.") from None
