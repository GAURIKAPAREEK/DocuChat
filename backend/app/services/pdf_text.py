"""
PDF se text nikalne ka helper, OCR fallback ke saath.

Problem: kuch PDF pages image hote hain (text nahi), ya unka font encoding
toota hota hai (text garbled nikalta hai). Aise pages ko image banakar
OCR se padhte hain.
"""
import io
import re

import pymupdf
import pytesseract
from PIL import Image
from langchain_core.documents import Document

from app.core.logger import logger

MIN_CHARS = 80          # isse kam text -> page lagbhag khali maano
OCR_DPI = 200
_WORD = re.compile(r"[A-Za-z]{3,}")
_SANE_WORD = re.compile(r"^(?:[A-Z][a-z]+|[a-z]+|[A-Z]+)$")


def _looks_garbled(text: str) -> bool:
    """Toote font encoding ka text pehchano (jaise '9aliG 8Qtil', '1atiRQalit\\')."""
    stripped = text.strip()
    if not stripped:
        return True

    # Latin-Extended jaise ajeeb characters (ƨ, Ƿ, ǁ ...) = toota Arabic encoding
    weird = sum(1 for c in stripped if "\u0180" <= c <= "\u024f")
    if weird / len(stripped) > 0.03:
        return True

    words = _WORD.findall(stripped)
    if len(words) >= 8:
        sane = sum(1 for w in words if _SANE_WORD.match(w))
        if sane / len(words) < 0.75:
            return True
    return False


def _needs_ocr(text: str) -> bool:
    return len(text.strip()) < MIN_CHARS or _looks_garbled(text)


def _ocr_page(page) -> str:
    pix = page.get_pixmap(dpi=OCR_DPI)
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    return pytesseract.image_to_string(img)


def load_pdf_pages(path: str, filename: str, document_id: str):
    """
    Har page ke liye ek Document (metadata: page, source, document_id).
    Jis page ka text khali ya garbled ho, uska OCR hota hai.
    """
    docs = []
    with pymupdf.open(path) as pdf:
        for i, page in enumerate(pdf):
            text = page.get_text()
            method = "text"
            if _needs_ocr(text):
                try:
                    ocr_text = _ocr_page(page)
                    # OCR tabhi lo jab usne kuch kaam ka nikala ho
                    if len(ocr_text.strip()) >= len(text.strip()) * 0.5 or not text.strip():
                        text, method = ocr_text, "ocr"
                except Exception as e:
                    logger.error(f"OCR failed on page {i} of {filename}: {e}")
            logger.info(f"{filename} page {i}: {method}, {len(text.strip())} chars")
            if text.strip():
                docs.append(Document(
                    page_content=text,
                    metadata={"page": i, "source": filename, "document_id": document_id},
                ))
    return docs
