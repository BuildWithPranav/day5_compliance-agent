"""
ComplianceIQ — Document Endpoints
====================================
"""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import PaginationParams, get_current_user
from backend.database import get_db
from backend.models.document import Document, DocumentStatus, SeverityLevel
from backend.models.user import User
from backend.schemas.document import DocumentList, DocumentRead

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.get("", response_model=DocumentList)
async def list_documents(
    status_filter: Optional[DocumentStatus] = Query(None, alias="status"),
    severity: Optional[SeverityLevel] = Query(None),
    regulator_id: Optional[uuid.UUID] = Query(None),
    search: Optional[str] = Query(None),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentList:
    """List documents with filtering and pagination."""
    query = select(Document)

    if status_filter:
        query = query.where(Document.status == status_filter)
    if severity:
        query = query.where(Document.severity == severity)
    if regulator_id:
        query = query.where(Document.regulator_id == regulator_id)
    if search:
        query = query.where(Document.title.ilike(f"%{search}%"))

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Apply pagination
    query = query.order_by(Document.created_at.desc()).offset(pagination.offset).limit(pagination.limit)
    result = await db.execute(query)
    documents = result.scalars().all()

    return DocumentList(documents=list(documents), total=total)


@router.get("/{document_id}", response_model=DocumentRead)
async def get_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentRead:
    """Get a single document by ID."""
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    return doc


@router.post("/process", response_model=dict)
async def trigger_processing(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Trigger document processing for pending documents."""
    from backend.services.processor.document_analyzer import DocumentAnalyzer
    from backend.services.processor.industry_mapper import IndustryMapper

    analyzer = DocumentAnalyzer()
    processed = await analyzer.process_pending_documents(limit=limit)

    mapper = IndustryMapper()
    total_alerts = 0
    for doc in processed:
        clients = await mapper.map_document_to_clients(doc)
        alerts = await mapper.create_alerts_and_deadlines(doc, clients)
        total_alerts += len(alerts)

    return {
        "processed": len(processed),
        "alerts_created": total_alerts,
    }
