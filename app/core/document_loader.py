import os
import re
import unicodedata
from pypdf import PdfReader
from docx import Document
from bs4 import BeautifulSoup

from app.config.settings import DOCUMENTS_DIR, SUPPORTED_DOC_EXTENSIONS

_DIGIT_TRANS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def normalize_arabic_text(text: str) -> str:
    """Normalize Arabic ligatures, broken mid-word spaces, and digits."""
    text = unicodedata.normalize("NFKC", text)
    # Remove kashida/tatweel and Private Use Area font glyphs
    text = text.replace("\u0640", "")
    text = re.sub(r"[\uE000-\uF8FF]", "", text)
    # Normalize all Arabic/Persian digits to ASCII digits
    text = text.translate(_DIGIT_TRANS)
    # Fix detached final letters (ة / ى) and tanween caused by PDF spacing
    text = re.sub(r"([\u0621-\u064A])\s+([ىة])(?=\s|$|[.,،؛:)\]])", r"\1\2", text)
    text = re.sub(r"([\u0621-\u064A])\s+([ًٌٍ])", r"\1\2", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _read_text_file(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return normalize_arabic_text(f.read())


def _read_pdf_file(path: str) -> str:
    reader = PdfReader(path)
    pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        raw_text = page.extract_text() or ""
        cleaned = normalize_arabic_text(raw_text)
        # Fix visually reversed multi-digit numbers in Gazette PDFs (e.g., 09 -> 90, 5202 -> 2025)
        cleaned = re.sub(r"\d{2,}", lambda m: m.group(0)[::-1], cleaned)
        if cleaned:
            pages.append(f"--- صفحة {page_number} ---\n{cleaned}")

    return "\n\n".join(pages).strip()


def _read_docx_file(path: str) -> str:
    document = Document(path)
    paragraphs = [paragraph.text for paragraph in document.paragraphs]
    return normalize_arabic_text("\n".join(paragraphs))


def _read_html_file(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f, "html.parser")
    return normalize_arabic_text(soup.get_text(separator="\n", strip=True))


def load_documents() -> list[dict]:
    """Read supported documents from the documents directory."""
    documents = []

    if not os.path.isdir(DOCUMENTS_DIR):
        return documents

    for filename in sorted(os.listdir(DOCUMENTS_DIR)):
        path = os.path.join(DOCUMENTS_DIR, filename)

        if not os.path.isfile(path):
            continue

        ext = os.path.splitext(filename)[1].lower()

        if ext not in SUPPORTED_DOC_EXTENSIONS:
            continue

        try:
            if ext == ".pdf":
                text = _read_pdf_file(path)
            elif ext == ".docx":
                text = _read_docx_file(path)
            elif ext in (".html", ".htm"):
                text = _read_html_file(path)
            else:
                text = _read_text_file(path)

            if not text.strip():
                print(f"WARNING: {filename} produced no extractable text")
                continue

            documents.append({
                "source": filename,
                "file_type": ext,
                "text": text,
            })

        except Exception as e:
            print(f"ERROR reading {filename}: {e}")
            continue

    return documents