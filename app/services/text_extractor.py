import io
from typing import Tuple


def extract_text(file_bytes: bytes, filename: str) -> Tuple[str, str]:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext == "pdf":
        return _from_pdf(file_bytes), "pdf"
    elif ext == "txt":
        return _from_txt(file_bytes), "txt"
    elif ext == "docx":
        return _from_docx(file_bytes), "docx"
    else:
        raise ValueError(f"Unsupported file type: .{ext}. Allowed: pdf, txt, docx")


def _from_pdf(file_bytes: bytes) -> str:
    import pdfplumber
    parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            text = page.extract_text()
            if text and text.strip():
                parts.append(f"[Page {i}]\n{text.strip()}")
    result = "\n\n".join(parts)
    if not result.strip():
        raise ValueError("No extractable text found in PDF.")
    return result


def _from_txt(file_bytes: bytes) -> str:
    try:
        text = file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        text = file_bytes.decode("latin-1")
    if not text.strip():
        raise ValueError("TXT file is empty.")
    return text.strip()


def _from_docx(file_bytes: bytes) -> str:
    from docx import Document
    doc = Document(io.BytesIO(file_bytes))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    result = "\n\n".join(paragraphs)
    if not result.strip():
        raise ValueError("DOCX file contains no text.")
    return result
