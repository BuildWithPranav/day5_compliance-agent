"""
ComplianceIQ — WhatsApp Notification Service (via Twilio)
===========================================================
"""

from __future__ import annotations

from typing import Optional

from twilio.rest import Client as TwilioClient
from twilio.base.exceptions import TwilioRestException

from backend.config import settings
from backend.utils.logging import logger


class WhatsAppService:
    """Send compliance alerts via WhatsApp using Twilio Business API."""

    def __init__(self) -> None:
        self._client: Optional[TwilioClient] = None
        self._enabled = bool(
            settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN
        )

    @property
    def client(self) -> TwilioClient:
        if self._client is None:
            self._client = TwilioClient(
                settings.TWILIO_ACCOUNT_SID,
                settings.TWILIO_AUTH_TOKEN,
            )
        return self._client

    async def send_message(
        self,
        to: str,
        message: str,
        media_url: Optional[str] = None,
    ) -> dict:
        """
        Send a WhatsApp message.

        Args:
            to: WhatsApp number in format 'whatsapp:+919876543210'
            message: Text message content
            media_url: Optional media attachment URL

        Returns:
            dict with 'success', 'message_sid', 'error' keys
        """
        if not self._enabled:
            logger.warning("WhatsApp not configured, skipping message")
            return {"success": False, "error": "not_configured"}

        if not to.startswith("whatsapp:"):
            to = f"whatsapp:{to}"

        try:
            kwargs = {
                "from_": settings.TWILIO_WHATSAPP_FROM,
                "to": to,
                "body": message[:1600],  # WhatsApp message limit
            }
            if media_url:
                kwargs["media_url"] = [media_url]

            msg = self.client.messages.create(**kwargs)
            logger.info(f"WhatsApp message sent to {to}: {msg.sid}")
            return {"success": True, "message_sid": msg.sid}

        except TwilioRestException as e:
            logger.error(f"Twilio WhatsApp error: {e}")
            return {"success": False, "error": str(e)}
        except Exception as e:
            logger.error(f"WhatsApp send failed: {e}")
            return {"success": False, "error": str(e)}

    async def send_template_message(
        self,
        to: str,
        template_name: str,
        parameters: list[str],
    ) -> dict:
        """Send a WhatsApp template message (for pre-approved templates)."""
        if not self._enabled:
            return {"success": False, "error": "not_configured"}

        if not to.startswith("whatsapp:"):
            to = f"whatsapp:{to}"

        try:
            content_sid = template_name  # Twilio Content SID
            msg = self.client.messages.create(
                from_=settings.TWILIO_WHATSAPP_FROM,
                to=to,
                content_sid=content_sid,
                content_variables=json.dumps({"1": parameters[0]} if parameters else {}),
            )
            return {"success": True, "message_sid": msg.sid}

        except Exception as e:
            logger.error(f"WhatsApp template send failed: {e}")
            return {"success": False, "error": str(e)}


import json  # noqa: E402
