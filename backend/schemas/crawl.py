"""
ComplianceIQ — Crawl Pydantic Schemas
=======================================
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class CrawlRequest(BaseModel):
    regulator_codes: Optional[list[str]] = None  # None = crawl all enabled
    force: bool = False


class CrawlStatus(BaseModel):
    regulator: str
    status: str
    documents_found: int
    new_documents: int
    updated_documents: int
    errors: list[str]
    duration_seconds: float
