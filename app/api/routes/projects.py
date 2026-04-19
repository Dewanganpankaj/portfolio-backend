# ============================================================
# app/api/routes/projects.py
# CRUD endpoints for portfolio projects.
#
# GET    /api/projects          — list all projects (public)
# POST   /api/projects          — create a project
# GET    /api/projects/{id}     — get single project
# PATCH  /api/projects/{id}     — update a project
# DELETE /api/projects/{id}     — soft-delete a project
# ============================================================

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.models import Project
from app.schemas.schemas import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
    SuccessResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/projects", tags=["Projects"])


# ── GET /api/projects ─────────────────────────────────────────
@router.get(
    "/",
    response_model=ProjectListResponse,
    summary="List all active projects",
)
async def list_projects(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    category: Optional[str] = Query(None, description="Filter by category"),
    featured_only: bool = Query(False),
    db: AsyncSession = Depends(get_db),
) -> ProjectListResponse:
    """
    Returns paginated list of active projects.
    Optionally filter by category (genai | java | fullstack | other)
    or show only featured projects.
    """
    # Base query — only active projects
    query = select(Project).where(Project.is_active == True)  # noqa: E712

    # Apply optional filters
    if category:
        query = query.where(Project.category == category)
    if featured_only:
        query = query.where(Project.is_featured == True)  # noqa: E712

    # Sort: featured first, then newest
    query = query.order_by(Project.is_featured.desc(), Project.created_at.desc())

    # Count total (before pagination)
    count_q = select(func.count()).select_from(
        query.subquery()
    )
    total = (await db.execute(count_q)).scalar_one()

    # Fetch page
    result = await db.execute(query.offset(skip).limit(limit))
    projects = result.scalars().all()

    return ProjectListResponse(
        total=total,
        items=[ProjectResponse.model_validate(p) for p in projects],
    )


# ── GET /api/projects/{id} ────────────────────────────────────
@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Get a single project by ID",
)
async def get_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
) -> ProjectResponse:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.is_active == True)  # noqa: E712
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return ProjectResponse.model_validate(project)


# ── POST /api/projects ────────────────────────────────────────
@router.post(
    "/",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
)
async def create_project(
    payload: ProjectCreate,
    db: AsyncSession = Depends(get_db),
) -> ProjectResponse:
    """
    Creates a new project and persists it to the database.
    tech_stack list is stored as a comma-separated string.
    """
    project = Project(
        title=payload.title,
        description=payload.description,
        # Store list as comma-separated string in DB
        tech_stack=",".join(payload.tech_stack),
        live_url=payload.live_url,
        github_url=payload.github_url,
        category=payload.category,
        is_featured=payload.is_featured,
    )
    db.add(project)
    await db.flush()
    logger.info(f"Project created: id={project.id} title={project.title!r}")
    return ProjectResponse.model_validate(project)


# ── PATCH /api/projects/{id} ──────────────────────────────────
@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Update a project (partial update)",
)
async def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
) -> ProjectResponse:
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Apply only the fields that were actually provided (partial update)
    update_data = payload.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        if field == "tech_stack" and isinstance(value, list):
            # Convert list back to comma-separated string for DB storage
            value = ",".join(value)
        setattr(project, field, value)

    logger.info(f"Project updated: id={project_id}")
    return ProjectResponse.model_validate(project)


# ── DELETE /api/projects/{id} (soft delete) ──────────────────
@router.delete(
    "/{project_id}",
    response_model=SuccessResponse,
    summary="Soft-delete a project",
)
async def delete_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
) -> SuccessResponse:
    """
    Marks a project as inactive (soft delete).
    The record remains in the DB but won't appear in listings.
    """
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    project.is_active = False
    logger.info(f"Project soft-deleted: id={project_id}")
    return SuccessResponse(message=f"Project {project_id} deleted.")
