"""
ComplianceIQ — Regulator Model
===============================
Stores metadata for each monitored regulator (SEBI, RBI, MCA, etc.).
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class Regulator(Base):
    __tablename__ = "regulators"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    website_url: Mapped[str] = mapped_column(Text, nullable=False)
    circulars_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    crawl_enabled: Mapped[bool] = mapped_column(default=True, nullable=False)
    last_crawled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    crawl_frequency_hours: Mapped[int] = mapped_column(default=6, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # ── Relationships ──
    documents: Mapped[list["Document"]] = relationship(  # noqa: F821
        "Document", back_populates="regulator", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Regulator(code={self.code})>"
