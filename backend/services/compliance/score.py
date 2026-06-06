"""
ComplianceIQ — Compliance Score Calculator
=============================================
Calculates a compliance score for each client based on:
- Overdue deadlines
- Unacknowledged critical alerts
- Missed filings
- Active regulatory actions
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select, case
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import async_session_factory
from backend.models.alert import Alert, AlertStatus
from backend.models.client import Client
from backend.models.deadline import Deadline, DeadlineStatus
from backend.utils.logging import logger


class ComplianceScoreCalculator:
    """
    Calculates and updates compliance scores for clients.
    Score is 0-100, where 100 is perfect compliance.
    """

    @staticmethod
    async def calculate_client_score(client_id: str) -> float:
        """Calculate compliance score for a single client."""
        import uuid

        async with async_session_factory() as session:
            client_uuid = uuid.UUID(client_id)

            # Count overdue deadlines
            overdue_result = await session.execute(
                select(func.count())
                .select_from(Deadline)
                .where(
                    Deadline.client_id == client_uuid,
                    Deadline.status == DeadlineStatus.OVERDUE,
                    Deadline.is_completed == False,  # noqa: E712
                )
            )
            overdue_count = overdue_result.scalar() or 0

            # Count due soon deadlines
            due_soon_result = await session.execute(
                select(func.count())
                .select_from(Deadline)
                .where(
                    Deadline.client_id == client_uuid,
                    Deadline.status == DeadlineStatus.DUE_SOON,
                    Deadline.is_completed == False,  # noqa: E712
                )
            )
            due_soon_count = due_soon_result.scalar() or 0

            # Count unacknowledged critical alerts
            critical_result = await session.execute(
                select(func.count())
                .select_from(Alert)
                .where(
                    Alert.client_id == client_uuid,
                    Alert.severity == "critical",
                    Alert.status.in_([
                        AlertStatus.PENDING,
                        AlertStatus.SENT,
                        AlertStatus.READ,
                    ]),
                )
            )
            critical_count = critical_result.scalar() or 0

            # Count unacknowledged important alerts
            important_result = await session.execute(
                select(func.count())
                .select_from(Alert)
                .where(
                    Alert.client_id == client_uuid,
                    Alert.severity == "important",
                    Alert.status.in_([AlertStatus.PENDING, AlertStatus.SENT]),
                )
            )
            important_count = important_result.scalar() or 0

            # Calculate score
            score = 100.0
            score -= min(overdue_count * 15, 60)      # Each overdue = -15, max -60
            score -= min(due_soon_count * 5, 20)       # Each due soon = -5, max -20
            score -= min(critical_count * 10, 30)       # Each unacked critical = -10, max -30
            score -= min(important_count * 2, 10)       # Each unacked important = -2, max -10
            score = max(0.0, score)

            # Update client score
            await session.execute(
                Client.__table__.update()
                .where(Client.id == client_uuid)
                .values(compliance_score=round(score, 1))
            )
            await session.commit()

            logger.info(f"Client {client_id[:8]} compliance score: {score}")
            return score

    @staticmethod
    async def calculate_all_scores() -> dict[str, float]:
        """Calculate scores for all active clients."""
        scores = {}

        async with async_session_factory() as session:
            result = await session.execute(
                select(Client).where(Client.is_active == True)  # noqa: E712
            )
            clients = result.scalars().all()

            for client in clients:
                score = await ComplianceScoreCalculator.calculate_client_score(
                    str(client.id)
                )
                scores[str(client.id)] = score

        return scores
