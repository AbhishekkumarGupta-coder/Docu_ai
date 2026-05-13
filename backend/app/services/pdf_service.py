"""PDF text extraction using pdfplumber."""
import io
import pdfplumber
from app.utils.text_utils import clean_text


def extract_text_from_pdf(pdf_bytes: bytes) -> dict:
    """Extract text from a PDF file.

    Returns:
        {
            "full_text": str,
            "pages": list[{"page_num": int, "text": str}],
            "page_count": int,
        }
    """
    pages = []
    full_text_parts = []

    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for i, page in enumerate(pdf.pages):
            raw = page.extract_text() or ""
            text = clean_text(raw)
            pages.append({"page_num": i + 1, "text": text})
            full_text_parts.append(text)

    return {
        "full_text": "\n\n".join(full_text_parts),
        "pages": pages,
        "page_count": len(pages),
    }
