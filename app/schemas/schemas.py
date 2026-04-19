# ============================================================
# app/schemas/schemas.py
# Pydantic v2 schemas for request validation and response shaping.
# These are the "contracts" between frontend and backend.
# ============================================================

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


# ────────────────────────────────────────────────────────────
# Contact
# ────────────────────────────────────────────────────────────

class ContactCreate(BaseModel):
    """
    Schema for POST /api/contact
    Validates the contact form submission from the frontend.
    """
    name: str = Field(..., min_length=2, max_length=120, description="Sender's full name")
    email: EmailStr = Field(..., description="Sender's email address")
    subject: Optional[str] = Field(None, max_length=255)
    message: str = Field(..., min_length=10, max_length=2000, description="Message body")

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Name cannot be blank")
        return v.strip()

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Message cannot be blank")
        return v.strip()


class ContactResponse(BaseModel):
    """Response schema returned after a successful contact submission."""
    id: int
    name: str
    email: str
    subject: Optional[str]
    message: str
    created_at: datetime
    is_read: bool

    model_config = {"from_attributes": True}


class ContactListResponse(BaseModel):
    """Paginated list of contact messages (admin use)."""
    total: int
    items: List[ContactResponse]


# ────────────────────────────────────────────────────────────
# Project
# ────────────────────────────────────────────────────────────

class ProjectCreate(BaseModel):
    """Schema for POST /api/projects — create a new project."""
    title: str = Field(..., min_length=2, max_length=255)
    description: str = Field(..., min_length=10)
    tech_stack: List[str] = Field(default_factory=list)
    live_url: Optional[str] = Field(None, max_length=512)
    github_url: Optional[str] = Field(None, max_length=512)
    category: str = Field(default="other", pattern="^(genai|java|fullstack|other)$")
    is_featured: bool = False

    @field_validator("live_url", "github_url", mode="before")
    @classmethod
    def strip_url(cls, v):
        return v.strip() if v else None


class ProjectUpdate(BaseModel):
    """Schema for PATCH /api/projects/{id} — partial update."""
    title: Optional[str] = None
    description: Optional[str] = None
    tech_stack: Optional[List[str]] = None
    live_url: Optional[str] = None
    github_url: Optional[str] = None
    category: Optional[str] = None
    is_featured: Optional[bool] = None
    is_active: Optional[bool] = None


class ProjectResponse(BaseModel):
    """Full project response sent to the frontend."""
    id: int
    title: str
    description: str
    tech_stack: List[str]
    live_url: Optional[str]
    github_url: Optional[str]
    category: str
    is_featured: bool
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("tech_stack", mode="before")
    @classmethod
    def parse_tech_stack(cls, v):
        """DB stores tech_stack as a comma-separated string; parse into list."""
        if isinstance(v, str):
            return [t.strip() for t in v.split(",") if t.strip()]
        return v


class ProjectListResponse(BaseModel):
    total: int
    items: List[ProjectResponse]


# ────────────────────────────────────────────────────────────
# Skill
# ────────────────────────────────────────────────────────────

class SkillCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    level: int = Field(..., ge=0, le=100)
    category: str = Field(default="tool", pattern="^(language|framework|ai|tool)$")


class SkillResponse(BaseModel):
    id: int
    name: str
    level: int
    category: str
    is_active: bool

    model_config = {"from_attributes": True}


# ────────────────────────────────────────────────────────────
# Analytics
# ────────────────────────────────────────────────────────────

class TrackVisitRequest(BaseModel):
    """Sent by the frontend to record a page visit."""
    path: str = Field(..., max_length=255)
    referrer: Optional[str] = Field(None, max_length=512)


class AnalyticsSummary(BaseModel):
    """Summary stats returned by GET /api/analytics/summary."""
    total_visits: int
    total_contacts: int
    total_projects: int
    visits_today: int
    contacts_unread: int
    top_pages: List[dict]


# ────────────────────────────────────────────────────────────
# GitHub
# ────────────────────────────────────────────────────────────

class GitHubRepo(BaseModel):
    name: str
    full_name: str
    description: Optional[str]
    html_url: str
    stargazers_count: int
    forks_count: int
    language: Optional[str]
    topics: List[str]
    updated_at: str


# ────────────────────────────────────────────────────────────
# Generic Responses
# ────────────────────────────────────────────────────────────

class SuccessResponse(BaseModel):
    success: bool = True
    message: str


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    detail: Optional[str] = None
