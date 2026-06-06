"""
ComplianceIQ — Notification Dispatcher
========================================
Orchestrates multi-channel notification delivery with priority routing,
rate limiting, and delivery tracking.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import async_session_factory
from backend.models.alert import Alert, AlertChannel, AlertStatus
from backend.models.notification import NotificationChannel, NotificationHistory, NotificationStatus
from backend.services.notification.whatsapp import WhatsAppService
from backend.services.notification.email import EmailService
from backend.services.notification.telegram import TelegramService
from backend.utils.logging import logger


class NotificationDispatcher:
    """
    Central dispatcher for all outbound notifications.
    Routes alerts to the appropriate channel(s) based on severity
    and client preferences. Tracks delivery status.
    """

    def __init__(self) -> None:
        self.whatsapp = WhatsAppService()
        self.email = EmailService()
        self.telegram = TelegramService()

    async def dispatch_pending_alerts(self, limit: int = 100) -> int:
        """Process all pending alerts and send notifications."""
        sent_count = 0

        async with async_session_factory() as session:
            result = await session.execute(
                select(Alert)
                .where(Alert.status == AlertStatus.PENDING)
                .order_by(Alert.created_at.asc())
                .limit(limit)
            )
            alerts = result.scalars().all()

            logger.info(f"Dispatching {len(alerts)} pending alerts")

            for alert in alerts:
                try:
                    await self._dispatch_single_alert(session, alert)
                    sent_count += 1
                except Exception as e:
                    logger.error(f"Failed to dispatch alert {alert.id}: {e}")

            await session.commit()

        logger.info(f"Dispatched {sent_count}/{len(alerts)} alerts")
        return sent_count

    async def _dispatch_single_alert(
        self, session: AsyncSession, alert: Alert
    ) -> None:
        """Dispatch a single alert to the appropriate channel."""
        # Load client info
        from backend.models.client import Client
        client_result = await session.execute(
            select(Client).where(Client.id == alert.client_id)
        )
        client = client_result.scalar_one_or_none()
        if not client:
            logger.warning(f"Client {alert.client_id} not found for alert {alert.id}")
            return

        # Determine channels based on severity
        channels = self._get_channels_for_severity(alert.severity, client)

        for channel in channels:
            result = await self._send_to_channel(
                channel=channel,
                client=client,
                alert=alert,
            )

            # Record notification history
            history = NotificationHistory(
                client_id=client.id,
                alert_id=alert.id,
                channel=NotificationChannel(channel),
                recipient=self._get_recipient(channel, client),
                subject=alert.title,
                body=alert.message,
                status=NotificationStatus.SENT if result.get("success") else NotificationStatus.FAILED,
                error_message=result.get("error"),
                provider_response=result,
                sent_at=datetime.now(timezone.utc) if result.get("success") else None,
            )
            session.add(history)

        # Update alert status
        alert.status = AlertStatus.SENT
        alert.sent_at = datetime.now(timezone.utc)

    async def _send_to_channel(
        self,
        channel: str,
        client: "Client",  # noqa: F821
        alert: Alert,
    ) -> dict:
        """Send an alert through a specific channel."""
        if channel == "whatsapp":
            return await self.whatsapp.send_message(
                to=client.whatsapp_number or "",
                message=alert.message,
            )
        elif channel == "email":
            return await self.email.send_compliance_alert(
                to_email=client.email,
                client_name=client.name,
                alert_title=alert.title,
                alert_message=alert.message,
                severity=alert.severity,
                deadline=None,
            )
        elif channel == "telegram":
            return await self.telegram.send_alert(
                chat_id=client.telegram_chat_id or settings.TELEGRAM_CHAT_ID,
                title=alert.title,
                message=alert.message,
                severity=alert.severity,
            )
        else:
            return {"success": False, "error": f"Unknown channel: {channel}"}

    @staticmethod
    def _get_channels_for_severity(severity: str, client: "Client") -> list[str]:  # noqa: F821
        """Determine notification channels based on severity and client config."""
        channels = ["dashboard"]  # Always add to dashboard

        if severity == "critical":
            if client.whatsapp_number:
                channels.append("whatsapp")
            channels.append("email")
            if client.telegram_chat_id:
                channels.append("telegram")
        elif severity == "important":
            channels.append("email")
        else:
            channels.append("email")

        return channels

    @staticmethod
    def _get_recipient(channel: str, client: "Client") -> str:  # noqa: F821
        """Get the recipient identifier for a channel."""
        if channel == "whatsapp":
            return client.whatsapp_number or ""
        elif channel == "email":
            return client.email
        elif channel == "telegram":
            return client.telegram_chat_id or ""
        return "dashboard"
