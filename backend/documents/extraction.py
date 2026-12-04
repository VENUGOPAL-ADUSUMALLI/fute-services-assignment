"""File validation and text extraction for TXT and text-based PDF uploads."""
import logging
from io import BytesIO

from django.conf import settings
from pypdf import PdfReader
from pypdf.errors import PyPdfError

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {"txt": "text/plain", "pdf": "application/pdf"}


class DocumentValidationError(Exception):
    """Raised for any user-facing upload problem. Message is safe to return."""


def _extension(filename):
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def _extract_txt(raw):
    for encoding in ("utf-8-sig", "utf-16", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise DocumentValidationError("The text file could not be decoded as UTF-8, UTF-16 or Latin-1.")


def _extract_pdf(raw):
    try:
        reader = PdfReader(BytesIO(raw))
        if reader.is_encrypted:
            raise DocumentValidationError("Encrypted PDF files are not supported.")
        pages = [page.extract_text() or "" for page in reader.pages]
    except DocumentValidationError:
        raise
    except (PyPdfError, ValueError, TypeError, KeyError) as exc:
        logger.info("PDF parsing failed: %s", exc)
        raise DocumentValidationError("The PDF file is corrupted or could not be parsed.") from exc
    return "\n".join(pages)


def extract_text(uploaded_file):
    """
    Validate an uploaded file and return (content_type, raw_bytes, extracted_text).
    Raises DocumentValidationError with a clear message on any problem.
    """
    ext = _extension(uploaded_file.name)
    if ext not in ALLOWED_EXTENSIONS:
        raise DocumentValidationError("Unsupported file type. Upload a .txt or text-based .pdf file.")
    if uploaded_file.size == 0:
        raise DocumentValidationError("The uploaded file is empty.")
    if uploaded_file.size > settings.MAX_UPLOAD_BYTES:
        limit_kb = settings.MAX_UPLOAD_BYTES // 1024
        raise DocumentValidationError(f"File is too large. Maximum size is {limit_kb} KB.")

    raw = uploaded_file.read()
    text = _extract_txt(raw) if ext == "txt" else _extract_pdf(raw)
    text = text.replace("\x00", "").strip()

    if not text:
        raise DocumentValidationError(
            "No text could be extracted. Scanned or image-only PDFs are not supported (no OCR)."
        )
    if len(text) > settings.MAX_EXTRACTED_CHARS:
        raise DocumentValidationError(
            f"Extracted text exceeds the limit of {settings.MAX_EXTRACTED_CHARS} characters."
        )
    return ALLOWED_EXTENSIONS[ext], raw, text
