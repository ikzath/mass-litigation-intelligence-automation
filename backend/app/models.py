import uuid
from datetime import UTC, date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config import settings
from app.db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(UTC)


class Case(Base):
    __tablename__ = "cases"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    claimant_name: Mapped[str | None] = mapped_column(String)
    claimant_email: Mapped[str | None] = mapped_column(String)
    data_controller: Mapped[str | None] = mapped_column(String)
    data_processors: Mapped[list] = mapped_column(JSON, default=list)
    breach_type: Mapped[str | None] = mapped_column(String)
    data_categories: Mapped[list] = mapped_column(JSON, default=list)
    incident_date: Mapped[date | None] = mapped_column(Date)
    notified_date: Mapped[date | None] = mapped_column(Date)
    jurisdiction: Mapped[str | None] = mapped_column(String)
    claimed_damages_eur: Mapped[float | None] = mapped_column(Float)
    legal_basis: Mapped[str | None] = mapped_column(String)
    representation: Mapped[str | None] = mapped_column(String)
    summary: Mapped[str | None] = mapped_column(Text)

    # Triage output (the AI's assessment)
    merit_score: Mapped[int | None] = mapped_column(Integer)
    recommendation: Mapped[str | None] = mapped_column(String)
    flags: Mapped[list] = mapped_column(JSON, default=list)
    llm_source: Mapped[str] = mapped_column(String, default="heuristic")

    # Human-in-the-loop review (a lawyer's judgment, which may override the AI)
    review_status: Mapped[str] = mapped_column(String, default="pending")
    reviewer_note: Mapped[str | None] = mapped_column(Text)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by: Mapped[str | None] = mapped_column(String)

    documents: Mapped[list["Document"]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    chunks: Mapped[list["Chunk"]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"))
    filename: Mapped[str] = mapped_column(String)
    content_text: Mapped[str] = mapped_column(Text, default="")
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    case: Mapped[Case] = relationship(back_populates="documents")


class Chunk(Base):
    __tablename__ = "chunks"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"))
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    ord: Mapped[int] = mapped_column(Integer, default=0)
    page: Mapped[int] = mapped_column(Integer, default=1)
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(settings.embed_dim))

    case: Mapped[Case] = relationship(back_populates="chunks")


class Entity(Base):
    """A node in the portfolio knowledge graph, deduplicated across cases."""

    __tablename__ = "entities"
    __table_args__ = (UniqueConstraint("type", "normalized_key", name="uq_entity_type_key"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    type: Mapped[str] = mapped_column(String)  # claimant, controller, processor, incident, ...
    name: Mapped[str] = mapped_column(String)
    normalized_key: Mapped[str] = mapped_column(String, index=True)


class Relationship(Base):
    """A directed edge between two entities, attributed to a case."""

    __tablename__ = "relationships"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    source_id: Mapped[str] = mapped_column(ForeignKey("entities.id", ondelete="CASCADE"))
    target_id: Mapped[str] = mapped_column(ForeignKey("entities.id", ondelete="CASCADE"))
    rel_type: Mapped[str] = mapped_column(String)  # AFFECTED_BY, CONTROLLED_BY, USES, ...
    case_id: Mapped[str | None] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"))


class AuditLog(Base):
    """Append-only record of every mutating / LLM action (GDPR accountability)."""

    __tablename__ = "audit_log"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    action: Mapped[str] = mapped_column(String)
    target_type: Mapped[str] = mapped_column(String)
    target_id: Mapped[str | None] = mapped_column(String)
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
