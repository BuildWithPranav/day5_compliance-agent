"""
ComplianceIQ — Deadline Endpoints
====================================
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import PaginationParams, get_current_user
from backend.database import get_db
from backend.models.deadline import Deadline, DeadlineStatus
from backend.models.user import User
from backend.schemas.alert import AlertRead  # Reuse pattern
from pydantic import BaseModel

router = APIRouter(prefix="/deadlines", tags=["Deadlines"])


class DeadlineRead(BaseModel):
    id: uuid.UUID
    client_id: uuid.UUID
    document_id: uuid.UUID
    title: str
    description: Optional[str]
    due_date: datetime
    status: DeadlineStatus
    is_completed: bool
    completed_at: Optional[datetime]
    completion_notes: Optional[str]
    reminder_sent_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class DeadlineList(BaseModel):
    deadlines: list[DeadlineRead]
    total: int


class DeadlineUpdate(BaseModel):
    is_completed: Optional[bool] = None
    completion_notes: Optional[str] = None
    status: Optional[DeadlineStatus] = None


@router.get("", response_model=DeadlineList)
async def list_deadlines(
    client_id: Optional[uuid.UUID] = Query(None),
    status_filter: Optional[DeadlineStatus] = Query(None, alias="status"),
    upcoming_only: bool = Query(False),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DeadlineList:
    """List deadlines with filtering and pagination."""
    query = select(Deadline)

    if client_id:
        query = query.where(Deadline.client_id == client_id)
    if status_filter:
        query = query.where(Deadline.status == status_filter)
    if upcoming_only:
        query = query.where(
            Deadline.due_date >= datetime.now(timezone.utc),
            Deadline.is_completed == False,  # noqa: E712
        )

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    query = query.order_by(Deadline.due_date.asc()).offset(pagination.offset).limit(pagination.limit)
    result = await db.execute(query)
    deadlines = result.scalars().all()

    return DeadlineList(deadlines=list(deadlines), total=total)


@router.patch("/{deadline_id}", response_model=DeadlineRead)
async def update_deadline(
    deadline_id: uuid.UUID,
    update_data: DeadlineUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DeadlineRead:
    """Update a deadline (mark as completed, etc.)."""
    result = await db.execute(select(Deadline).where(Deadline.id == deadline_id))
    deadline = result.scalar_one_or_none()

    if not deadline:
        raise HTTPException(status_code=404, detail="Deadline not found")

    if update_data.is_completed is not None:
        deadline.is_completed = update_data.is_completed
        if update_data.is_completed:
            deadline.completed_at = datetime.now(timezone.utc)
            deadline.status = DeadlineStatus.COMPLETED
    if update_data.completion_notes is not None:
        deadline.completion_notes = update_data.completion_notes
    if update_data.status is not None:
        deadline.status = update_data.status

    await db.flush()
    await db.refresh(deadline)
    return deadline
