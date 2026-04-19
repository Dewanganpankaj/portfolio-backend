# ============================================================
# app/api/routes/misc.py
# Skills, analytics, GitHub, and health-check endpoints.
# ============================================================

import logging
from datetime import datetime, timedelta, timezone
from typing import List

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.models import ContactMessage, PageVisit, Project, Skill
from app.schemas.schemas import (
    AnalyticsSummary,
    GitHubRepo,
    SkillCreate,
    SkillResponse,
    SuccessResponse,
    TrackVisitRequest,
)
from app.services.github_service import fetch_github_profile, fetch_github_repos

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Misc"])


# ════════════════════════════════════════════════════════════
# HEALTH CHECK
# ════════════════════════════════════════════════════════════

@router.get("/health", tags=["Health"], summary="Health check")
async def health_check() -> dict:
    """
    Simple liveness probe.
    Returns 200 if the server is running and DB is reachable.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ════════════════════════════════════════════════════════════
# SKILLS
# ════════════════════════════════════════════════════════════

skills_router = APIRouter(prefix="/skills", tags=["Skills"])


@skills_router.get("/", response_model=List[SkillResponse], summary="List all skills")
async def list_skills(
    category: str = None,
    db: AsyncSession = Depends(get_db),
) -> List[SkillResponse]:
    query = select(Skill).where(Skill.is_active == True)  # noqa: E712
    if category:
        query = query.where(Skill.category == category)
    query = query.order_by(Skill.level.desc())
    result = await db.execute(query)
    return [SkillResponse.model_validate(s) for s in result.scalars().all()]


@skills_router.post(
    "/",
    response_model=SkillResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a skill",
)
async def create_skill(
    payload: SkillCreate,
    db: AsyncSession = Depends(get_db),
) -> SkillResponse:
    skill = Skill(name=payload.name, level=payload.level, category=payload.category)
    db.add(skill)
    await db.flush()
    return SkillResponse.model_validate(skill)


# ════════════════════════════════════════════════════════════
# ANALYTICS
# ════════════════════════════════════════════════════════════

analytics_router = APIRouter(prefix="/analytics", tags=["Analytics"])


@analytics_router.post(
    "/track",
    response_model=SuccessResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Track a page visit",
)
async def track_visit(
    payload: TrackVisitRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> SuccessResponse:
    """
    Called by the frontend on each page load to record a visit.
    Stores path, IP address, user agent, and referrer.
    """
    ip = request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or (
        request.client.host if request.client else None
    )
    visit = PageVisit(
        path=payload.path,
        ip_address=ip,
        user_agent=request.headers.get("user-agent"),
        referrer=payload.referrer,
    )
    db.add(visit)
    return SuccessResponse(message="Visit tracked.")


@analytics_router.get(
    "/summary",
    response_model=AnalyticsSummary,
    summary="Get analytics summary",
)
async def analytics_summary(db: AsyncSession = Depends(get_db)) -> AnalyticsSummary:
    """
    Returns high-level stats:
    - Total page visits
    - Visits today
    - Total & unread contacts
    - Total projects
    - Top 5 most visited pages
    """
    today_start = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    # Total visits
    total_visits = (
        await db.execute(select(func.count()).select_from(PageVisit))
    ).scalar_one()

    # Visits today
    visits_today = (
        await db.execute(
            select(func.count())
            .select_from(PageVisit)
            .where(PageVisit.visited_at >= today_start)
        )
    ).scalar_one()

    # Total contacts
    total_contacts = (
        await db.execute(select(func.count()).select_from(ContactMessage))
    ).scalar_one()

    # Unread contacts
    contacts_unread = (
        await db.execute(
            select(func.count())
            .select_from(ContactMessage)
            .where(ContactMessage.is_read == False)  # noqa: E712
        )
    ).scalar_one()

    # Total active projects
    total_projects = (
        await db.execute(
            select(func.count())
            .select_from(Project)
            .where(Project.is_active == True)  # noqa: E712
        )
    ).scalar_one()

    # Top 5 pages by visit count
    top_pages_result = await db.execute(
        select(PageVisit.path, func.count(PageVisit.id).label("count"))
        .group_by(PageVisit.path)
        .order_by(func.count(PageVisit.id).desc())
        .limit(5)
    )
    top_pages = [
        {"path": row.path, "count": row.count}
        for row in top_pages_result.all()
    ]

    return AnalyticsSummary(
        total_visits=total_visits,
        total_contacts=total_contacts,
        total_projects=total_projects,
        visits_today=visits_today,
        contacts_unread=contacts_unread,
        top_pages=top_pages,
    )


# ════════════════════════════════════════════════════════════
# GITHUB
# ════════════════════════════════════════════════════════════

github_router = APIRouter(prefix="/github", tags=["GitHub"])


@github_router.get(
    "/repos",
    response_model=List[GitHubRepo],
    summary="Fetch public GitHub repositories",
)
async def get_github_repos(
    limit: int = 10,
) -> List[GitHubRepo]:
    """
    Fetches public repos for the configured GITHUB_USERNAME.
    Results are sorted by most recently updated.
    """
    return await fetch_github_repos(limit=limit)


@github_router.get(
    "/profile",
    summary="Fetch GitHub profile info",
)
async def get_github_profile() -> dict:
    """
    Returns public GitHub profile data: name, bio, followers, repo count, etc.
    """
    profile = await fetch_github_profile()
    if not profile:
        return {"error": "GitHub profile not available. Check GITHUB_USERNAME in .env"}
    return profile
