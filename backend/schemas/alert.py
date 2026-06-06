"""
ComplianceIQ — Alert Pydantic Schemas
=======================================
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from backend.models.alert import AlertChannel, AlertStatus


class AlertRead(BaseModel):
    id: uuid.UUID
    client_id: uuid.UUID
    document_id: uuid.UUID
    title: str
    message: str
    severity: str
    channel: AlertChannel
    status: AlertStatus
    is_read: bool
    action_taken: Optional[str]
    action_notes: Optional[str]
    sent_at: Optional[datetime]
    read_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AlertList(BaseModel):
    alerts: list[AlertRead]
    total: int


class AlertUpdate(BaseModel):
    status: Optional[AlertStatus] = None
    is_read: Optional[bool] = None
    action_taken: Optional[str] = None
    action_notes: Optional[str] = None
