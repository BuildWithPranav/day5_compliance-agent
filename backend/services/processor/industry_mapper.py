"""
ComplianceIQ — Industry Mapper Service
========================================
Maps regulatory documents to affected industries and determines
which clients should be alerted.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.alert import Alert, AlertChannel, AlertStatus
from backend.models.client import Client, ClientRegulatorMapping, Industry
from backend.models.deadline import Deadline, DeadlineStatus
from backend.models.document import Document, SeverityLevel
from backend.models.regulator import Regulator
from backend.database import async_session_factory
from backend.utils.logging import logger


# ── Industry keyword mapping ──
INDUSTRY_KEYWORDS: dict[str, list[str]] = {
    "NBFC": [
        "nbfc", "non-banking financial", "microfinance", "housing finance",
        "asset finance", "loan company", "deposit taking",
    ],
    "Stock Brokers": [
        "stock broker", "broker", "trading", "stock exchange", "securities",
        "demat", "depository", "clearing", "settlement",
    ],
    "Listed Companies": [
        "listed company", "listed entity", "disclosure", "corporate governance",
        "board", "annual report", "quarterly result", "shareholder",
    ],
    "Insurance Companies": [
        "insurance", "life insurance", "general insurance", "health insurance",
        "irdai", "premium", "claim settlement", "solvency",
    ],
    "Pharmaceutical Exporters": [
        "pharma", "pharmaceutical", "drug", "export", "dgft", "fda",
        "clinical trial", "api", "formulation",
    ],
    "Manufacturing": [
        "manufacturing", "factory", "industrial", "production", "epr",
        "pollution", "environmental", "hazardous waste",
    ],
}


class IndustryMapper:
    """Maps documents to industries and creates alerts for affected clients."""

    async def map_document_to_clients(self, document: Document) -> list[Client]:
        """
        Given a processed document, find all clients that should be notified.
        """
        async with async_session_factory() as session:
            affected_industries = document.affected_industries or []

            # If no industries were extracted by the LLM, try keyword matching
            if not affected_industries and document.raw_text:
                affected_industries = self._keyword_match_industries(document.raw_text)

            if not affected_industries:
                logger.info(f"No affected industries for document {document.id}")
                return []

            # Find clients in affected industries
            result = await session.execute(
                select(Client).where(
                    Client.is_active == True,  # noqa: E712
                    Client.industry.in_([
                        Industry(industry) for industry in affected_industries
                        if industry in [e.value for e in Industry]
                    ]),
                )
            )
            clients = result.scalars().all()

            # Also check clients that have this regulator mapped
            regulator_result = await session.execute(
                select(ClientRegulatorMapping)
                .join(Regulator)
                .where(
                    Regulator.id == document.regulator_id,
                    ClientRegulatorMapping.is_active == True,  # noqa: E712
                )
            )
            mapped_client_ids = {m.client_id for m in regulator_result.scalars().all()}

            # Add mapped clients that aren't already in the list
            if mapped_client_ids:
                additional = await session.execute(
                    select(Client).where(
                        Client.id.in_(mapped_client_ids),
                        Client.is_active == True,  # noqa: E712
                    )
                )
                existing_ids = {c.id for c in clients}
                for c in additional.scalars().all():
                    if c.id not in existing_ids:
                        clients.append(c)

            logger.info(
                f"Document {document.id[:8]} mapped to {len(clients)} clients "
                f"(industries: {affected_industries})"
            )
            return clients

    async def create_alerts_and_deadlines(
        self, document: Document, clients: list[Client]
    ) -> list[Alert]:
        """Create alerts and deadlines for affected clients."""
        alerts: list[Alert] = []

        async with async_session_factory() as session:
            for client in clients:
                try:
                    # Determine alert channel based on severity and client config
                    channel = self._determine_channel(document.severity)

                    alert = Alert(
                        client_id=client.id,
                        document_id=document.id,
                        title=self._generate_alert_title(document),
                        message=self._generate_alert_message(document, client),
                        severity=document.severity.value if document.severity else "informational",
                        channel=channel,
                        status=AlertStatus.PENDING,
                    )
                    session.add(alert)
                    alerts.append(alert)

                    # Create deadline if one exists
                    if document.deadline:
                        deadline = Deadline(
                            client_id=client.id,
                            document_id=document.id,
                            title=f"Compliance deadline: {document.title[:200]}",
                            description=document.summary,
                            due_date=document.deadline,
                            status=self._determine_deadline_status(document.deadline),
                        )
                        session.add(deadline)

                except Exception as e:
                    logger.error(
                        f"Failed to create alert for client {client.id}: {e}"
                    )
                    continue

            await session.commit()

        logger.info(f"Created {len(alerts)} alerts for document {document.id[:8]}")
        return alerts

    @staticmethod
    def _keyword_match_industries(text: str) -> list[str]:
        """Fallback keyword-based industry matching."""
        text_lower = text.lower()
        matched = []
        for industry, keywords in INDUSTRY_KEYWORDS.items():
            if any(kw in text_lower for kw in keywords):
                matched.append(industry)
        return matched

    @staticmethod
    def _determine_channel(severity: Optional[SeverityLevel]) -> AlertChannel:
        """Determine notification channel based on severity."""
        if severity == SeverityLevel.CRITICAL:
            return AlertChannel.WHATSAPP
        elif severity == SeverityLevel.IMPORTANT:
            return AlertChannel.EMAIL
        return AlertChannel.DASHBOARD

    @staticmethod
    def _generate_alert_title(document: Document) -> str:
        severity_emoji = {
            "critical": "🚨",
            "important": "⚠️",
            "informational": "ℹ️",
        }
        emoji = severity_emoji.get(document.severity.value if document.severity else "", "📋")
        return f"{emoji} {document.title}"

    @staticmethod
    def _generate_alert_message(document: Document, client: Client) -> str:
        parts = [
            f"Dear {client.name},",
            "",
            f"A new regulatory update from {document.regulator.code if document.regulator else 'Regulator'} "
            f"has been identified that may affect your organization.",
            "",
            f"**{document.title}**",
        ]

        if document.summary:
            parts.extend(["", document.summary[:500]])

        if document.deadline:
            parts.extend(["", f"📅 **Deadline:** {document.deadline.strftime('%d %B %Y')}"])

        if document.required_actions:
            parts.extend(["", "**Required Actions:**"])
            for i, action in enumerate(document.required_actions[:5], 1):
                parts.append(f"  {i}. {action}")

        if document.penalty_risk:
            parts.extend(["", f"⚠️ **Penalty Risk:** {document.penalty_risk[:200]}"])

        parts.extend(["", "---", "ComplianceIQ — AI Compliance Monitoring"])
        return "\n".join(parts)

    @staticmethod
    def _determine_deadline_status(due_date: datetime) -> DeadlineStatus:
        """Determine deadline status based on proximity."""
        now = datetime.now(timezone.utc)
        days_until = (due_date - now).days

        if days_until < 0:
            return DeadlineStatus.OVERDUE
        elif days_until <= 7:
            return DeadlineStatus.DUE_SOON
        return DeadlineStatus.UPCOMING
