"""
ComplianceIQ — Client & ClientRegulatorMapping Models
======================================================
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class Industry(str, PyEnum):
    NBFC = "NBFC"
    STOCK_BROKERS = "Stock Brokers"
    LISTED_COMPANIES = "Listed Companies"
    INSURANCE = "Insurance Companies"
    PHARMA = "Pharmaceutical Exporters"
    MANUFACTURING = "Manufacturing"
    OTHER = "Other"


class ClientTier(str, PyEnum):
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    whatsapp_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    telegram_chat_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    industry: Mapped[Industry] = mapped_column(Enum(Industry), nullable=False)
    tier: Mapped[ClientTier] = mapped_column(
        Enum(ClientTier), default=ClientTier.STARTER, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    compliance_score: Mapped[float] = mapped_column(default=100.0, nullable=False)

    # Extra metadata (CIN, GSTIN, registration numbers, etc.)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # ── Relationships ──
    regulator_mappings: Mapped[list["ClientRegulatorMapping"]] = relationship(
        "ClientRegulatorMapping", back_populates="client", cascade="all, delete-orphan"
    )
    alerts: Mapped[list["Alert"]] = relationship(  # noqa: F821
        "Alert", back_populates="client", cascade="all, delete-orphan"
    )
    deadlines: Mapped[list["Deadline"]] = relationship(  # noqa: F821
        "Deadline", back_populates="client", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Client(name={self.name}, industry={self.industry.value})>"


class ClientRegulatorMapping(Base):
    """Maps which regulators are relevant for which client."""
    __tablename__ = "client_regulator_mappings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    client_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False
    )
    regulator_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("regulators.id", ondelete="CASCADE"), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # ── Relationships ──
    client: Mapped["Client"] = relationship("Client", back_populates="regulator_mappings")
    regulator: Mapped["Regulator"] = relationship("Regulator")  # noqa: F821

    def __repr__(self) -> str:
        return f"<ClientRegulatorMapping(client={self.client_id}, regulator={self.regulator_id})>"
