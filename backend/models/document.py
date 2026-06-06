"""
ComplianceIQ — Document & DocumentHistory Models
==================================================
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class SeverityLevel(str, PyEnum):
    CRITICAL = "critical"
    IMPORTANT = "important"
    INFORMATIONAL = "informational"


class DocumentStatus(str, PyEnum):
    RAW = "raw"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    regulator_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("regulators.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    source_document_id: Mapped[str | None] = mapped_column(
        String(200), nullable=True, index=True,
        comment="Original document ID from the regulator website",
    )
    pdf_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    pdf_path: Mapped[str | None] = mapped_column(Text, nullable=True, comment="Local file path")

    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus), default=DocumentStatus.RAW, nullable=False, index=True
    )

    # ── LLM-extracted fields ──
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[SeverityLevel | None] = mapped_column(
        Enum(SeverityLevel), nullable=True, index=True
    )
    effective_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    affected_industries: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    required_actions: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    penalty_risk: Mapped[str | None] = mapped_column(Text, nullable=True)
    analysis_metadata: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    published_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    document_number: Mapped[str | None] = mapped_column(String(200), nullable=True)
    document_type: Mapped[str | None] = mapped_column(String(100), nullable=True)

    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # ── Relationships ──
    regulator: Mapped["Regulator"] = relationship("Regulator", back_populates="documents")  # noqa: F821
    history: Mapped[list["DocumentHistory"]] = relationship(
        "DocumentHistory", back_populates="document", cascade="all, delete-orphan"
    )
    alerts: Mapped[list["Alert"]] = relationship(  # noqa: F821
        "Alert", back_populates="document", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Document(title={self.title[:50]}, status={self.status.value})>"


class DocumentHistory(Base):
    """Tracks changes / versions of a document across crawls."""
    __tablename__ = "document_history"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    change_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    previous_raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    diff_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    document: Mapped["Document"] = relationship("Document", back_populates="history")

    def __repr__(self) -> str:
        return f"<DocumentHistory(doc={self.document_id}, v={self.version})>"
