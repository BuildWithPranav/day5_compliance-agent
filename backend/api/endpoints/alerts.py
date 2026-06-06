"""
ComplianceIQ — Alert Endpoints
================================
"""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import PaginationParams, get_current_user
from backend.database import get_db
from backend.models.alert import Alert, AlertStatus
from backend.models.user import User
from backend.schemas.alert import AlertList, AlertRead, AlertUpdate

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=AlertList)
async def list_alerts(
    client_id: Optional[uuid.UUID] = Query(None),
    severity: Optional[str] = Query(None),
    status_filter: Optional[AlertStatus] = Query(None, alias="status"),
    is_read: Optional[bool] = Query(None),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AlertList:
    """List alerts with filtering and pagination."""
    query = select(Alert)

    if client_id:
        query = query.where(Alert.client_id == client_id)
    if severity:
        query = query.where(Alert.severity == severity)
    if status_filter:
        query = query.where(Alert.status == status_filter)
    if is_read is not None:
        query = query.where(Alert.is_read == is_read)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    query = query.order_by(Alert.created_at.desc()).offset(pagination.offset).limit(pagination.limit)
    result = await db.execute(query)
    alerts = result.scalars().all()

    return AlertList(alerts=list(alerts), total=total)


@router.get("/{alert_id}", response_model=AlertRead)
async def get_alert(
    alert_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AlertRead:
    """Get a single alert."""
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.patch("/{alert_id}", response_model=AlertRead)
async def update_alert(
    alert_id: uuid.UUID,
    update_data: AlertUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AlertRead:
    """Update an alert (acknowledge, mark as read, etc.)."""
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()

    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    if update_data.status is not None:
        alert.status = update_data.status
    if update_data.is_read is not None:
        alert.is_read = update_data.is_read
        if update_data.is_read:
            from datetime import datetime, timezone
            alert.read_at = datetime.now(timezone.utc)
    if update_data.action_taken is not None:
        alert.action_taken = update_data.action_taken
    if update_data.action_notes is not None:
        alert.action_notes = update_data.action_notes

    await db.flush()
    await db.refresh(alert)
    return alert


@router.post("/dispatch", response_model=dict)
async def dispatch_alerts(
    current_user: User = Depends(get_current_user),
) -> dict:
    """Manually trigger alert dispatch."""
    from backend.services.notification.dispatcher import NotificationDispatcher

    dispatcher = NotificationDispatcher()
    count = await dispatcher.dispatch_pending_alerts()
    return {"dispatched": count}
