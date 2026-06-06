"""
ComplianceIQ — Telegram Notification Service
==============================================
"""

from __future__ import annotations

from typing import Optional

import httpx

from backend.config import settings
from backend.utils.logging import logger


class TelegramService:
    """Send compliance alerts via Telegram Bot API."""

    def __init__(self) -> None:
        self._enabled = bool(settings.TELEGRAM_BOT_TOKEN)
        self._base_url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}"

    async def send_message(
        self,
        chat_id: str,
        message: str,
        parse_mode: str = "Markdown",
    ) -> dict:
        """Send a Telegram message."""
        if not self._enabled:
            logger.warning("Telegram not configured, skipping message")
            return {"success": False, "error": "not_configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    f"{self._base_url}/sendMessage",
                    json={
                        "chat_id": chat_id,
                        "text": message[:4096],  # Telegram message limit
                        "parse_mode": parse_mode,
                    },
                )
                response.raise_for_status()
                result = response.json()
                logger.info(f"Telegram message sent to {chat_id}")
                return {"success": True, "message_id": result.get("result", {}).get("message_id")}

        except Exception as e:
            logger.error(f"Telegram send failed: {e}")
            return {"success": False, "error": str(e)}

    async def send_alert(
        self,
        chat_id: str,
        title: str,
        message: str,
        severity: str,
        deadline: Optional[str] = None,
    ) -> dict:
        """Send a formatted compliance alert via Telegram."""
        severity_emoji = {"critical": "🚨", "important": "⚠️", "informational": "ℹ️"}
        emoji = severity_emoji.get(severity, "📋")

        text = (
            f"{emoji} *ComplianceIQ Alert — {severity.upper()}*\n\n"
            f"*{title}*\n\n"
            f"{message}"
        )

        if deadline:
            text += f"\n\n📅 *Deadline:* {deadline}"

        return await self.send_message(chat_id, text)
