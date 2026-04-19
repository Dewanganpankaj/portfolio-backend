# ============================================================
# app/api/routes/contact.py
# Contact form endpoints.
#
# POST /api/contact  — submit a message (public, rate-limited)
# GET  /api/contact  — list all messages (admin use)
# ============================================================

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.models import ContactMessage
from app.schemas.schemas import (
    ContactCreate,
    ContactListResponse,
    ContactResponse,
    SuccessResponse,
)
from app.services.email_service import send_contact_notification

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/contact", tags=["Contact"])


# ── Helper: extract client IP ─────────────────────────────────
def _get_client_ip(request: Request) -> Optional[str]:
    """
    Extracts the real client IP, honouring X-Forwarded-For
    when behind a reverse proxy (Nginx, Vercel, Render, etc.).
    """
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # X-Forwarded-For can be a comma-separated list; take the first
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else None


# ── POST /api/contact ─────────────────────────────────────────
@router.post(
    "/",
    response_model=SuccessResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a contact message",
    description=(
        "Validates the form, saves it to the database, "
        "and sends an email notification to the portfolio owner "
        "plus a confirmation email to the sender."
    ),
)
async def submit_contact(
    payload: ContactCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> SuccessResponse:
    """
    Steps:
    1. Validate payload (handled by Pydantic schema)
    2. Save message to DB
    3. Send owner notification email (async, non-blocking)
    4. Send visitor confirmation email
    5. Return success response
    """
    ip = _get_client_ip(request)
    logger.info(f"Contact form submission from {payload.email} (IP: {ip})")

    # ── Step 1: Persist to database ───────────────────────────
    contact = ContactMessage(
        name=payload.name,
        email=payload.email,
        subject=payload.subject,
        message=payload.message,
        ip_address=ip,
    )
    db.add(contact)
    await db.flush()  # Get the ID without full commit yet
    contact_id = contact.id
    logger.info(f"Contact message saved with ID={contact_id}")

    # ── Step 2: Send emails ───────────────────────────────────
    # This is fire-and-forget style — we don't let email failure
    # cause the API to return an error to the user.
    email_sent = await send_contact_notification(
        name=payload.name,
        email=payload.email,
        message=payload.message,
        subject=payload.subject,
        ip=ip,
    )

    if email_sent:
        logger.info(f"Emails dispatched for contact ID={contact_id}")
    else:
        logger.warning(
            f"Email dispatch failed for contact ID={contact_id}. "
            "Check email config in .env"
        )

    return SuccessResponse(
        success=True,
        message="Your message has been received! I'll get back to you within 24 hours. 🚀",
    )


# ── GET /api/contact ──────────────────────────────────────────
@router.get(
    "/",
    response_model=ContactListResponse,
    summary="List all contact messages",
    description="Returns paginated contact messages. Add authentication before exposing in production.",
)
async def list_contacts(
    skip: int = 0,
    limit: int = 20,
    unread_only: bool = False,
    db: AsyncSession = Depends(get_db),
) -> ContactListResponse:
    """
    Admin endpoint to view all received contact messages.
    Supports pagination (skip/limit) and unread filter.

    ⚠️  Add authentication middleware before using this in production.
    """
    # Build query
    query = select(ContactMessage).order_by(ContactMessage.created_at.desc())

    if unread_only:
        query = query.where(ContactMessage.is_read == False)  # noqa: E712

    # Count total
    count_result = await db.execute(
        select(func.count()).select_from(ContactMessage)
    )
    total = count_result.scalar_one()

    # Fetch page
    result = await db.execute(query.offset(skip).limit(limit))
    messages = result.scalars().all()

    return ContactListResponse(
        total=total,
        items=[ContactResponse.model_validate(m) for m in messages],
    )


# ── PATCH /api/contact/{id}/read ──────────────────────────────
@router.patch(
    "/{contact_id}/read",
    response_model=SuccessResponse,
    summary="Mark a contact message as read",
)
async def mark_as_read(
    contact_id: int,
    db: AsyncSession = Depends(get_db),
) -> SuccessResponse:
    result = await db.execute(
        select(ContactMessage).where(ContactMessage.id == contact_id)
    )
    contact = result.scalar_one_or_none()

    if not contact:
        raise HTTPException(status_code=404, detail="Contact message not found")

    contact.is_read = True
    return SuccessResponse(message=f"Contact {contact_id} marked as read.")
