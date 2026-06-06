"""
ComplianceIQ — Client Pydantic Schemas
========================================
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from backend.models.client import ClientTier, Industry


# ── Create ──
class ClientCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    phone: Optional[str] = None
    whatsapp_number: Optional[str] = None
    telegram_chat_id: Optional[str] = None
    industry: Industry
    tier: ClientTier = ClientTier.STARTER
    notes: Optional[str] = None
    metadata_: Optional[dict] = Field(default=None, alias="metadata")
    regulator_ids: Optional[list[uuid.UUID]] = []


# ── Update ──
class ClientUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    whatsapp_number: Optional[str] = None
    telegram_chat_id: Optional[str] = None
    industry: Optional[Industry] = None
    tier: Optional[ClientTier] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None
    metadata_: Optional[dict] = Field(default=None, alias="metadata")


# ── Read ──
class ClientRead(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    phone: Optional[str]
    whatsapp_number: Optional[str]
    telegram_chat_id: Optional[str]
    industry: Industry
    tier: ClientTier
    is_active: bool
    compliance_score: float
    metadata_: Optional[dict] = Field(None, alias="metadata")
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class ClientList(BaseModel):
    clients: list[ClientRead]
    total: int
