"""
ComplianceIQ — PDF Text Extraction Utilities
===============================================
"""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path
from typing import Optional

import aiofiles
import httpx
from PyPDF2 import PdfReader

from backend.utils.logging import logger


async def download_pdf(url: str, timeout: int = 60) -> Optional[bytes]:
    """Download a PDF from a URL."""
    try:
        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": "ComplianceIQ/1.0"},
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.content
    except Exception as e:
        logger.error(f"Failed to download PDF from {url}: {e}")
        return None


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    """Extract text from PDF bytes using PyPDF2."""
    try:
        reader = PdfReader(io_bytes(pdf_bytes))
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text.strip())
        return "\n\n".join(text_parts)
    except Exception as e:
        logger.error(f"Failed to extract text from PDF: {e}")
        return ""


async def save_and_extract_pdf(url: str, save_dir: str = "/tmp/compliance_pdfs") -> dict:
    """Download a PDF, save it, and extract text."""
    save_path = Path(save_dir)
    save_path.mkdir(parents=True, exist_ok=True)

    pdf_bytes = await download_pdf(url)
    if not pdf_bytes:
        return {"success": False, "error": "download_failed", "text": "", "path": ""}

    filename = url.split("/")[-1] or "document.pdf"
    file_path = save_path / filename

    async with aiofiles.open(file_path, "wb") as f:
        await f.write(pdf_bytes)

    text = extract_text_from_pdf_bytes(pdf_bytes)
    if not text.strip():
        # Try pdfplumber as fallback
        text = _extract_with_pdfplumber(pdf_bytes)

    return {
        "success": bool(text.strip()),
        "text": text,
        "path": str(file_path),
        "size_bytes": len(pdf_bytes),
    }


def _extract_with_pdfplumber(pdf_bytes: bytes) -> str:
    """Fallback extraction using pdfplumber."""
    try:
        import pdfplumber
        import io

        text_parts = []
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text.strip())
        return "\n\n".join(text_parts)
    except Exception as e:
        logger.error(f"pdfplumber extraction failed: {e}")
        return ""


def io_bytes(data: bytes):
    """Create a BytesIO from bytes (lazy import helper)."""
    import io

    return io.BytesIO(data)
