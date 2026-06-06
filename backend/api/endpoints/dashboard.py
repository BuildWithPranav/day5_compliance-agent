"""
ComplianceIQ — Dashboard API Endpoints
========================================
Provides aggregated data for the frontend dashboard.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, case
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import get_current_user
from backend.database import get_db
from backend.models.alert import Alert, AlertStatus
from backend.models.client import Client
from backend.models.deadline import Deadline, DeadlineStatus
from backend.models.document import Document, SeverityLevel
from backend.models.regulator import Regulator
from backend.models.user import User
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


class DashboardStats(BaseModel):
    total_clients: int
    total_documents: int
    pending_alerts: int
    upcoming_deadlines: int
    overdue_deadlines: int
    avg_compliance_score: float
    critical_alerts: int
    documents_last_7_days: int


class RiskHeatmapItem(BaseModel):
    regulator: str
    critical: int
    important: int
    informational: int


class ComplianceTimelineItem(BaseModel):
    date: str
    count: int
    severity: str


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DashboardStats:
    """Get high-level dashboard statistics."""
    # Total clients
    total_clients = (await db.execute(
        select(func.count()).select_from(Client).where(Client.is_active == True)  # noqa: E712
    )).scalar() or 0

    # Total documents
    total_documents = (await db.execute(
        select(func.count()).select_from(Document)
    )).scalar() or 0

    # Pending alerts
    pending_alerts = (await db.execute(
        select(func.count()).select_from(Alert)
        .where(Alert.status.in_([AlertStatus.PENDING, AlertStatus.SENT]))
    )).scalar() or 0

    # Critical alerts
    critical_alerts = (await db.execute(
        select(func.count()).select_from(Alert)
        .where(Alert.severity == "critical", Alert.status != AlertStatus.ACTIONED)
    )).scalar() or 0

    # Upcoming deadlines (next 30 days)
    now = datetime.now(timezone.utc)
    thirty_days = now + timedelta(days=30)
    upcoming_deadlines = (await db.execute(
        select(func.count()).select_from(Deadline)
        .where(
            Deadline.due_date.between(now, thirty_days),
            Deadline.is_completed == False,  # noqa: E712
        )
    )).scalar() or 0

    # Overdue deadlines
    overdue_deadlines = (await db.execute(
        select(func.count()).select_from(Deadline)
        .where(
            Deadline.due_date < now,
            Deadline.is_completed == False,  # noqa: E712
        )
    )).scalar() or 0

    # Average compliance score
    avg_score = (await db.execute(
        select(func.avg(Client.compliance_score)).where(Client.is_active == True)  # noqa: E712
    )).scalar() or 100.0

    # Documents last 7 days
    seven_days_ago = now - timedelta(days=7)
    docs_last_7 = (await db.execute(
        select(func.count()).select_from(Document)
        .where(Document.created_at >= seven_days_ago)
    )).scalar() or 0

    return DashboardStats(
        total_clients=total_clients,
        total_documents=total_documents,
        pending_alerts=pending_alerts,
        upcoming_deadlines=upcoming_deadlines,
        overdue_deadlines=overdue_deadlines,
        avg_compliance_score=round(float(avg_score), 1),
        critical_alerts=critical_alerts,
        documents_last_7_days=docs_last_7,
    )


@router.get("/risk-heatmap", response_model=list[RiskHeatmapItem])
async def get_risk_heatmap(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[RiskHeatmapItem]:
    """Get risk heatmap data grouped by regulator and severity."""
    regulators = (await db.execute(select(Regulator))).scalars().all()
    heatmap: list[RiskHeatmapItem] = []

    for reg in regulators:
        docs_query = select(Document).where(Document.regulator_id == reg.id)
        docs = (await db.execute(docs_query)).scalars().all()

        critical = sum(1 for d in docs if d.severity == SeverityLevel.CRITICAL)
        important = sum(1 for d in docs if d.severity == SeverityLevel.IMPORTANT)
        informational = sum(1 for d in docs if d.severity == SeverityLevel.INFORMATIONAL)

        heatmap.append(RiskHeatmapItem(
            regulator=reg.code,
            critical=critical,
            important=important,
            informational=informational,
        ))

    return heatmap


@router.get("/recent-updates")
async def get_recent_updates(
    limit: int = Query(default=10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    """Get most recent regulatory updates."""
    result = await db.execute(
        select(Document)
        .where(Document.status == "processed")
        .order_by(Document.created_at.desc())
        .limit(limit)
    )
    documents = result.scalars().all()

    return [
        {
            "id": str(doc.id),
            "title": doc.title,
            "regulator": doc.regulator.code if doc.regulator else "Unknown",
            "severity": doc.severity.value if doc.severity else "informational",
            "published_date": doc.published_date.isoformat() if doc.published_date else None,
            "deadline": doc.deadline.isoformat() if doc.deadline else None,
            "summary": doc.summary[:200] if doc.summary else "",
        }
        for doc in documents
    ]


@router.get("/compliance-calendar")
async def get_compliance_calendar(
    client_id: Optional[str] = None,
    days: int = Query(default=30, ge=7, le=90),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    """Get upcoming deadlines for the compliance calendar."""
    import uuid as uuid_mod

    now = datetime.now(timezone.utc)
    end_date = now + timedelta(days=days)

    query = select(Deadline).where(
        Deadline.due_date.between(now, end_date),
        Deadline.is_completed == False,  # noqa: E712
    )

    if client_id:
        query = query.where(Deadline.client_id == uuid_mod.UUID(client_id))

    query = query.order_by(Deadline.due_date.asc())
    result = await db.execute(query)
    deadlines = result.scalars().all()

    return [
        {
            "id": str(dl.id),
            "title": dl.title,
            "due_date": dl.due_date.isoformat(),
            "status": dl.status.value,
            "client_id": str(dl.client_id),
            "days_remaining": (dl.due_date - now).days,
        }
        for dl in deadlines
    ]
