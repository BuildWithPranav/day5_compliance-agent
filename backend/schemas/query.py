"""
ComplianceIQ — Query Pydantic Schemas
=======================================
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    client_id: Optional[str] = None
    regulator: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=20)


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[dict]
    confidence: float
