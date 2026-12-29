"""Secure PDF validation, extraction via PyPDF, and minimal pure-Python PDF generator for sample reports."""
import io
import re
import uuid
from pathlib import Path
from typing import Tuple, List
from fastapi import HTTPException, UploadFile, status
from pypdf import PdfReader

from backend.config import settings

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/octet-stream",  # some browsers/clients send this; magic bytes verify strictly
}
PDF_MAGIC_BYTES = b"%PDF-"


def sanitize_filename(filename: str) -> str:
    name = Path(filename or "report.pdf").name
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip()
    if not name.lower().endswith(".pdf"):
        name += ".pdf"
    return name[:120]


async def validate_and_save_pdf(file: UploadFile) -> Tuple[str, str, int, Path]:
    """Validate uploaded PDF strictly (extension, MIME, size, magic bytes) and save under uploads/."""
    original_name = sanitize_filename(file.filename or "report.pdf")
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF (.pdf) medical report files are allowed.",
        )

    content_type = (file.content_type or "").lower().strip()
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file MIME type '{content_type}'. Please upload a valid PDF file.",
        )

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    raw_bytes = await file.read()
    file_size = len(raw_bytes)

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF file is empty.",
        )
    if file_size > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the maximum allowed size of {settings.MAX_UPLOAD_MB} MB.",
        )
    if not raw_bytes.startswith(PDF_MAGIC_BYTES):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file header. The file does not appear to be a genuine PDF document.",
        )

    stored_filename = f"{uuid.uuid4().hex}.pdf"
    upload_dir = settings.upload_path.resolve()
    target_path = (upload_dir / stored_filename).resolve()

    # Path traversal protection
    if upload_dir not in target_path.parents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file storage path.",
        )

    target_path.write_bytes(raw_bytes)
    return original_name, stored_filename, file_size, target_path


def extract_text_from_pdf(pdf_path: Path) -> Tuple[str, int]:
    """Extract text content and page count from a PDF file using PyPDF."""
    try:
        reader = PdfReader(str(pdf_path))
        if reader.is_encrypted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password-protected/encrypted PDFs cannot be analyzed automatically. Please upload an unencrypted PDF.",
            )
        pages_text: List[str] = []
        for idx, page in enumerate(reader.pages):
            txt = page.extract_text() or ""
            if txt.strip():
                pages_text.append(f"--- Page {idx + 1} ---\n{txt.strip()}")
        full_text = "\n\n".join(pages_text).strip()
        return full_text, len(reader.pages)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Failed to parse PDF document: {exc}",
        )


def _escape_pdf_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def generate_sample_pdf_bytes(title: str, lines: List[str]) -> bytes:
    """Create a genuine single-page PDF using only standard Python (readable by PyPDF and PDF viewers)."""
    commands = ["BT", "/F1 15 Tf", "50 760 Td", f"({_escape_pdf_text(title)}) Tj", "/F1 10 Tf", "0 -24 Td"]
    for line in lines:
        safe = _escape_pdf_text(line)
        commands.append(f"({safe}) Tj")
        commands.append("0 -14 Td")
    commands.append("ET")
    stream_data = "\n".join(commands).encode("latin-1", errors="replace")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /Resources << /Font << /F1 4 0 R >> >> /MediaBox [0 0 612 792] /Contents 5 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        f"5 0 obj\n<< /Length {len(stream_data)} >>\nstream\n".encode("latin-1")
        + stream_data
        + b"\nendstream\nendobj\n",
    ]

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for obj in objects:
        offsets.append(buf.tell())
        buf.write(obj)
    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("latin-1"))
    buf.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "latin-1"
        )
    )
    return buf.getvalue()
