"""
ComplianceIQ — Query/Q&A Endpoints
=====================================
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from backend.api.deps import get_current_user
from backend.models.user import User
from backend.schemas.query import QueryRequest, QueryResponse
from backend.services.rag.knowledge_base import ComplianceKnowledgeBase
from backend.services.rag.query_engine import ComplianceQueryEngine
from backend.utils.logging import logger

router = APIRouter(prefix="/ask", tags=["Query Engine"])

# Shared instances
_kb = ComplianceKnowledgeBase()
_engine = ComplianceQueryEngine(_kb)


@router.post("", response_model=QueryResponse)
async def ask_question(
    request: QueryRequest,
    current_user: User = Depends(get_current_user),
) -> QueryResponse:
    """
    Ask a natural language question about compliance regulations.
    Uses RAG (Retrieval Augmented Generation) to provide accurate,
    source-backed answers.
    """
    logger.info(f"Query received: {request.question[:80]}")
    response = await _engine.answer_query(request)
    return response
