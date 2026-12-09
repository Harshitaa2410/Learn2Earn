"""PDF validation, text extraction, and chunking utilities."""

import io
import os
import re
from typing import List, Tuple

import pdfplumber
from PyPDF2 import PdfReader

MAX_PDF_BYTES = 10 * 1024 * 1024  # 10 MB


def validate_pdf_upload(file_storage) -> Tuple[bool, str]:
    """Validate uploaded file extension, size, and PDF magic header."""
    if not file_storage or not file_storage.filename:
        return False, "Please select a PDF file to upload."

    filename = file_storage.filename.strip()
    _, ext = os.path.splitext(filename.lower())
    if ext != ".pdf":
        return False, "Only PDF files (.pdf) are allowed."

    stream = file_storage.stream
    pos = stream.tell()
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    stream.seek(0)

    if size == 0:
        stream.seek(pos)
        return False, "The uploaded PDF file is empty."
    if size > MAX_PDF_BYTES:
        stream.seek(pos)
        return False, "PDF file exceeds the 10 MB size limit."

    header = stream.read(5)
    stream.seek(0)
    if header != b"%PDF-":
        return False, "Invalid PDF file signature. Please upload a valid PDF document."

    return True, ""


def clean_extracted_text(raw_text: str) -> str:
    """Normalize whitespace and remove noisy control characters."""
    if not raw_text:
        return ""
    text = raw_text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text_from_pdf(file_storage) -> str:
    """Extract text from a PDF file stream using pdfplumber with PyPDF2 fallback."""
    file_bytes = file_storage.read()
    file_storage.stream.seek(0)

    extracted_pages: List[str] = []

    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    extracted_pages.append(page_text)
    except Exception:
        extracted_pages = []

    if not extracted_pages:
        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            for page in reader.pages:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    extracted_pages.append(page_text)
        except Exception as exc:
            raise ValueError(f"Could not read text from PDF: {exc}") from exc

    cleaned = clean_extracted_text("\n\n".join(extracted_pages))
    if len(cleaned) < 40:
        raise ValueError(
            "Very little readable text was found in this PDF (it may be scanned images). "
            "Please upload a text-based PDF or paste your notes directly."
        )
    return cleaned


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 150) -> List[str]:
    """Split text into overlapping chunks along sentence boundaries."""
    cleaned = clean_extracted_text(text)
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    chunks: List[str] = []
    current = ""

    for sentence in sentences:
        if len(current) + len(sentence) + 1 <= chunk_size:
            current = f"{current} {sentence}".strip()
        else:
            if current:
                chunks.append(current)
                tail = current[-overlap:] if overlap > 0 else ""
                current = f"{tail} {sentence}".strip()
            else:
                chunks.append(sentence[:chunk_size])
                current = sentence[chunk_size - overlap :] if len(sentence) > chunk_size else ""

    if current.strip():
        chunks.append(current.strip())

    return chunks
