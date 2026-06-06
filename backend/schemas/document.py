"""
ComplianceIQ — Document Pydantic Schemas
==========================================
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from backend.models.document import DocumentStatus, SeverityLevel


class DocumentRead(BaseModel):
    id: uuid.UUID
    regulator_id: uuid.UUID
    title: str
    source_url: str
    source_document_id: Optional[str]
    pdf_url: Optional[str]
    status: DocumentStatus
    summary: Optional[str]
    severity: Optional[SeverityLevel]
    effective_date: Optional[datetime]
    deadline: Optional[datetime]
    affected_industries: Optional[list]
    required_actions: Optional[list]
    penalty_risk: Optional[str]
    published_date: Optional[datetime]
    document_number: Optional[str]
    document_type: Optional[str]
    version: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DocumentList(BaseModel):
    documents: list[DocumentRead]
    total: int


class DocumentAnalysisResult(BaseModel):
    """Structured output from the LLM analysis."""
    title: str
    summary: str
    severity: SeverityLevel
    effective_date: Optional[str]
    deadline: Optional[str]
    affected_industries: list[str]
    required_actions: list[str]
    penalty_risk: str
    document_type: Optional[str] = None
