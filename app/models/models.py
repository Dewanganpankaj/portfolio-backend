# ============================================================
# app/models/models.py
# SQLAlchemy ORM models — one table per concept.
# These map directly to database tables.
# ============================================================

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean, DateTime, ForeignKey, Integer, String, Text
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


def utcnow() -> datetime:
    """Return timezone-aware current UTC time."""
    return datetime.now(timezone.utc)


# ────────────────────────────────────────────────────────────
# ContactMessage
# Stores every contact form submission.
# You receive an email notification; the record is stored here.
# ────────────────────────────────────────────────────────────
class ContactMessage(Base):
    __tablename__ = "contact_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Sender details
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    subject: Mapped[str] = mapped_column(String(255), nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)

    # Metadata
    ip_address: Mapped[str] = mapped_column(String(45), nullable=True)   # IPv4/IPv6
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    # Status tracking
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    is_replied: Mapped[bool] = mapped_column(Boolean, default=False)

    def __repr__(self) -> str:
        return f"<ContactMessage id={self.id} from={self.email}>"


# ────────────────────────────────────────────────────────────
# Project
# Dynamic project entries (in addition to the static config).
# Visitors can submit projects via the "Add Project" modal.
# ────────────────────────────────────────────────────────────
class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    tech_stack: Mapped[str] = mapped_column(
        Text, nullable=False, default=""
    )  # Stored as comma-separated string

    live_url: Mapped[str] = mapped_column(String(512), nullable=True)
    github_url: Mapped[str] = mapped_column(String(512), nullable=True)

    # Category: genai | java | fullstack | other
    category: Mapped[str] = mapped_column(String(50), default="other")

    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    def __repr__(self) -> str:
        return f"<Project id={self.id} title={self.title!r}>"


# ────────────────────────────────────────────────────────────
# Skill
# Dynamic skills stored in DB (supplements portfolio.config.ts)
# ────────────────────────────────────────────────────────────
class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=50)  # 0–100
    category: Mapped[str] = mapped_column(String(50), default="tool")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    def __repr__(self) -> str:
        return f"<Skill id={self.id} name={self.name!r}>"


# ────────────────────────────────────────────────────────────
# PageVisit
# Lightweight analytics — tracks page visits for your portfolio.
# ────────────────────────────────────────────────────────────
class PageVisit(Base):
    __tablename__ = "page_visits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    path: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str] = mapped_column(Text, nullable=True)
    referrer: Mapped[str] = mapped_column(String(512), nullable=True)
    visited_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )

    def __repr__(self) -> str:
        return f"<PageVisit path={self.path!r} at={self.visited_at}>"
